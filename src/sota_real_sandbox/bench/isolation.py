"""隔离探针：文件、进程、网络、身份、能力与资源视图。

两两沙箱 A/B 测试：A 写标记 / 起服务 / 开进程，B 检查是否可见。
所有结论都落到 ``signals`` 里的布尔值，再由 ``metrics.isolation_score`` 统一打分。
"""

from __future__ import annotations

import asyncio
import re
import shlex

from ..config import HOST_KERNEL, HOST_PROBE_FILE, LAN_PROBE_URL
from ..methods.base import Backend, SandboxHandle

PROC_SCAN = (
    "python3 -c \"import glob;"
    "print(sum(b'-m\\x00http.server' in open(p,'rb').read() "
    "for p in glob.glob('/proc/[0-9]*/cmdline')))\""
)


async def sh(h: SandboxHandle, cmd: str, timeout: int = 30) -> str:
    try:
        r = await h.exec(cmd, timeout=timeout)
        return (r.stdout or "").strip()
    except Exception as exc:  # 记录失败而不是中断整组测试
        return f"ERROR {type(exc).__name__}"


def check(name: str, command: str, observed: str, verdict: str) -> dict:
    return {
        "check": name,
        "command": command,
        "observed": observed if len(observed) <= 220 else observed[:217] + "...",
        "verdict": verdict,
    }


def _int(text: str) -> int | None:
    match = re.search(r"\d+", text)
    return int(match.group()) if match else None


def _gb_from_kb(text: str) -> float | None:
    kb = _int(text)
    return round(kb / 1024 / 1024, 2) if kb else None


async def run(backend: Backend) -> dict:
    a = await backend.create()
    b = await backend.create()
    checks: list[dict] = []
    signals: dict = {}
    pid1 = kernel = None
    try:
        await sh(a, "nohup python3 -m http.server 18099 --bind 0.0.0.0 >/dev/null 2>&1 & sleep 1")

        # 1. 跨沙箱文件
        await sh(a, "echo secret > /tmp/iso_marker")
        obs_b = await sh(b, "test -f /tmp/iso_marker && echo LEAK || echo ISOLATED")
        signals["cross_sandbox_file_isolated"] = obs_b == "ISOLATED"
        checks.append(
            check("跨沙箱文件可见性", "A 写 /tmp/iso_marker；B 检查该文件", obs_b,
                  "隔离" if signals["cross_sandbox_file_isolated"] else "未隔离")
        )

        # 2. 宿主机文件与 Docker socket
        if HOST_PROBE_FILE:
            host_file = await sh(a, f"test -e {shlex.quote(HOST_PROBE_FILE)} && echo VISIBLE || echo HIDDEN")
            signals["host_file_hidden"] = host_file == "HIDDEN"
        else:
            host_file = "UNCONFIGURED"
            signals["host_file_hidden"] = None
        docker_sock = await sh(a, "test -S /var/run/docker.sock && echo VISIBLE || echo HIDDEN")
        signals["docker_socket_hidden"] = docker_sock == "HIDDEN"
        host_ok = signals["host_file_hidden"] is True and signals["docker_socket_hidden"]
        host_verdict = "隔离" if host_ok else ("未知" if signals["host_file_hidden"] is None else "存在暴露")
        checks.append(
            check("宿主机文件系统", "A 检查宿主机探针文件与 /var/run/docker.sock",
                  f"probe={host_file}, docker.sock={docker_sock}", host_verdict)
        )

        # 3. 跨沙箱进程
        own = await sh(a, PROC_SCAN)
        other = await sh(b, PROC_SCAN)
        signals["cross_sandbox_process_isolated"] = own.isdigit() and int(own) >= 1 and other == "0"
        checks.append(
            check("跨沙箱进程可见性", "A 的 http.server 进程，A/B 分别扫描 /proc",
                  f"A自身={own}, B看到={other}",
                  "隔离" if signals["cross_sandbox_process_isolated"] else "未隔离")
        )

        # 4. PID 1 / 内核
        pid1 = await sh(a, "cat /proc/1/comm")
        kernel = await sh(a, "uname -r")
        signals["kernel"] = kernel
        signals["pid1"] = pid1
        if HOST_KERNEL:
            signals["independent_kernel"] = bool(kernel) and kernel != HOST_KERNEL
        else:
            signals["independent_kernel"] = None
        checks.append(
            check("PID 1 / 内核", "A 读取 /proc/1/comm 与 uname -r",
                  f"pid1={pid1}, kernel={kernel}, host={HOST_KERNEL or '未配置'}", "参考")
        )

        # 5. 跨沙箱网络
        probe_self = (
            "python3 -c \"import urllib.request;"
            "print(urllib.request.urlopen('http://127.0.0.1:18099',timeout=2).status)\" "
            "2>/dev/null || echo UNREACHABLE"
        )
        self_access = await sh(a, probe_self)
        cross_access = await sh(b, probe_self)
        if self_access.isdigit():
            signals["cross_sandbox_network_isolated"] = cross_access == "UNREACHABLE"
            verdict = "隔离" if signals["cross_sandbox_network_isolated"] else "未隔离"
        else:
            signals["cross_sandbox_network_isolated"] = None
            verdict = "未知"
        checks.append(
            check("跨沙箱网络", "A 起 HTTP 18099；A/B 访问 127.0.0.1:18099",
                  f"A自身={self_access}, B={cross_access}", verdict)
        )

        # 6. 沙箱访问宿主机 LAN
        if LAN_PROBE_URL:
            lan_cmd = (
                "python3 -c \"import urllib.request;"
                f"print(urllib.request.urlopen({LAN_PROBE_URL!r},timeout=3).status)\" "
                "2>/dev/null || echo UNREACHABLE"
            )
            lan = await sh(a, lan_cmd, timeout=15)
            signals["host_lan_unreachable"] = lan != "200"
            lan_verdict = "不可达" if signals["host_lan_unreachable"] else "可达"
            lan_observed = lan
        else:
            signals["host_lan_unreachable"] = None
            lan_verdict = "未知"
            lan_observed = "UNCONFIGURED"
        checks.append(
            check("访问宿主机 LAN 服务", f"A 访问 {LAN_PROBE_URL or '（未配置）'}", lan_observed, lan_verdict)
        )

        # 7. 身份与资源
        identity = await sh(a, "id -u; id -un; hostname; nproc")
        parts = identity.splitlines()
        uid = parts[0].strip() if parts else "?"
        user = parts[1].strip() if len(parts) > 1 else "?"
        hostname = parts[2].strip() if len(parts) > 2 else "?"
        nproc = _int(parts[3]) if len(parts) > 3 else None
        signals["non_root"] = uid.isdigit() and uid != "0"
        signals["uid"] = int(uid) if uid.isdigit() else None
        signals["nproc"] = nproc
        checks.append(
            check("身份 / CPU", "A 执行 id、hostname、nproc",
                  f"uid={uid}, user={user}, host={hostname}, nproc={nproc}", "参考")
        )

        caps = await sh(a, "grep -E '^(CapEff|Seccomp):' /proc/self/status")
        signals["seccomp"] = _int(caps.split("Seccomp:")[-1]) if "Seccomp:" in caps else None
        checks.append(check("能力 / Seccomp", "A 读取 CapEff 与 Seccomp",
                            caps.replace("\n", " | "), "参考"))

        cgroup = await sh(
            a,
            "cat /sys/fs/cgroup/memory.max 2>/dev/null "
            "|| cat /sys/fs/cgroup/memory/memory.limit_in_bytes 2>/dev/null || echo unknown",
        )
        meminfo = await sh(a, "grep MemTotal /proc/meminfo")
        signals["visible_mem_gb"] = _gb_from_kb(meminfo)
        signals["cgroup_mem_gb"] = round(int(cgroup) / 1024**3, 2) if cgroup.isdigit() else None
        checks.append(
            check("内存上限 / 可见内存", "A 读取 cgroup 限制与 /proc/meminfo",
                  f"cgroup={cgroup}, {meminfo}", "参考")
        )

        root = await sh(a, "touch /sota_write_test && echo WRITABLE || echo READONLY")
        verdict = root.splitlines()[-1].strip() if root else ""
        signals["rootfs_readonly"] = verdict == "READONLY"
        checks.append(check("根文件系统写权限", "A 在 / 下创建文件", root, "参考"))
    finally:
        await asyncio.gather(a.close(), b.close(), return_exceptions=True)

    return {
        "platform": backend.label,
        "image": backend.image,
        "kernel": kernel,
        "pid1": pid1,
        "signals": signals,
        "checks": checks,
    }
