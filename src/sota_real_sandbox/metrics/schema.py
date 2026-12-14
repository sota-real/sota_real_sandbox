"""指标字段与隔离评分权重（唯一口径来源）。"""

from __future__ import annotations

# 指标方向：up = 越大越好，down = 越小越好，none = 只记录不排名。
METRIC_SCHEMA: dict[str, dict] = {
    "isolation_score": {"direction": "up", "unit": "score", "desc": "隔离强度评分（0–100，权重见 docs/io_contract.md）"},
    "cold_create_median_ms": {"direction": "down", "unit": "ms", "desc": "冷创建耗时中位数"},
    "cold_create_min_ms": {"direction": "down", "unit": "ms", "desc": "冷创建耗时最小值"},
    "exec_median_ms": {"direction": "down", "unit": "ms", "desc": "单次命令执行耗时中位数"},
    "exec_min_ms": {"direction": "down", "unit": "ms", "desc": "单次命令执行耗时最小值"},
    "exec_20_avg_ms": {"direction": "down", "unit": "ms", "desc": "连续 20 次 true 的平均耗时"},
    "file_write_1mib_median_ms": {"direction": "down", "unit": "ms", "desc": "写入 1 MiB 文本的中位耗时"},
    "file_read_1mib_median_ms": {"direction": "down", "unit": "ms", "desc": "读取 1 MiB 文本的中位耗时"},
    "file_1mib_verified": {"direction": "up", "unit": "bool", "desc": "1 MiB 读写内容校验是否通过"},
    "concurrent_create_5_ms": {"direction": "down", "unit": "ms", "desc": "并发创建 5 个沙箱的总耗时"},
    "teardown_median_ms": {"direction": "down", "unit": "ms", "desc": "销毁耗时中位数"},
    "pool_warm_3_ms": {"direction": "down", "unit": "ms", "desc": "预热 3 个沙箱的总耗时"},
    "pool_exec_median_ms": {"direction": "down", "unit": "ms", "desc": "池内单次执行中位耗时"},
    "pool_reuse_ok": {"direction": "up", "unit": "bool", "desc": "池化是否正确复用实例并保留文件状态"},
    "root_writable": {"direction": "down", "unit": "bool", "desc": "根文件系统可写（1=可写，越界风险更高）"},
    "uid": {"direction": "none", "unit": "id", "desc": "沙箱内运行用户 uid（0=root，仅记录，评分由 isolation_score 体现）"},
    "visible_mem_gb": {"direction": "none", "unit": "GiB", "desc": "沙箱内 /proc/meminfo 可见内存"},
    "nproc": {"direction": "none", "unit": "count", "desc": "沙箱内可见 CPU 核数"},
    "isolation_passed_signals": {"direction": "up", "unit": "count", "desc": "通过的隔离信号数"},
    "isolation_failed_signals": {"direction": "down", "unit": "count", "desc": "未通过 / 未知的隔离信号数"},
}

# 隔离评分：权重合计 100；未知一律按未通过计。
ISOLATION_WEIGHTS: dict[str, tuple[float, str]] = {
    "cross_sandbox_file_isolated": (15, "跨沙箱文件不可见"),
    "host_file_hidden": (10, "宿主机探针文件不可见"),
    "docker_socket_hidden": (10, "Docker socket 不可见"),
    "cross_sandbox_process_isolated": (15, "跨沙箱进程不可见"),
    "cross_sandbox_network_isolated": (15, "跨沙箱网络不可达"),
    "host_lan_unreachable": (15, "宿主机 LAN 服务不可达"),
    "non_root": (10, "非 root 运行"),
    "rootfs_readonly": (5, "根文件系统只读"),
    "independent_kernel": (5, "独立内核（与客户端内核不同）"),
}
