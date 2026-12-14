# Daytona — 容器级沙箱

> **一句话**：单次执行中位数最快（50.5 ms）、根盘只读且非 root，但共享宿主内核、默认可达宿主 LAN，隔离评分 80。

| | |
|---|---|
| 官网 / 文档 | <https://www.daytona.io/> · <https://www.daytona.io/docs> |
| 代码 | <https://github.com/daytonaio/daytona>（Apache-2.0） |
| 服务端 | 内网宿主机（API / Dex / toolbox proxy 端口见本地配置），`v0.187.0` |
| 镜像 | `python`（默认快照） |
| 客户端 | `daytona-sdk==0.187.0` |
| 适配器 | `src/sota_real_sandbox/methods/daytona.py` |
| 原始指标 | [results/metrics.json](results/metrics.json) · [results/raw.json](results/raw.json) |

## 方法

Daytona 是容器级沙箱：文件 / 进程 / 网络命名空间隔离，根盘只读、非 root，但共享宿主机内核。适配器做两件事：

1. **认证**：未使用 Dashboard API Key，走 Dex 授权码流换 JWT + 组织 ID，等价 SDK 的 `jwt_token` 认证；
2. **代理改写**：服务端返回的 toolbox 代理是 `proxy.localhost:30011`，远程客户端不可达；适配器把它改写为
   服务端主机上的 toolbox 端口（可用 `SOTA_REAL_SANDBOX_DAYTONA_TOOLBOX_PROXY` 覆盖）。

执行/文件操作统一包装为 `DaytonaHandle.exec / write_text / read_text / close`，计时为端到端。

## 实测（2026-12-11，远程客户端经内网访问）

| 指标 | 值 |
|---|---:|
| 隔离评分 | 80 / 100 |
| 冷创建中位数 / 最小值 | 617.2 / 615.8 ms |
| 单次执行中位数 / 最小值 | **50.5 / 31.6 ms** |
| 连续 20 次执行平均 | 66.9 ms |
| 1 MiB 写 / 读中位数 | 427.1 / 578.3 ms |
| 并发创建 5 个 | 1015.5 ms |
| 销毁中位数 | 91.4 ms |
| 池预热 3 个 / 池内执行 | 721.0 / **29.7 ms** |
| 可见内存 / nproc | 377.41 GiB / 384 |
| PID 1 / 内核 | `daytona` / `7.0.0-29-generic`（共享宿主） |
| 运行用户 / 根盘 | uid 1000 `daytona` / 只读 |
| `CapEff` / `Seccomp` | `0` / `0` |
| 宿主机 LAN | **可达（200）** |

- 计时口径：端到端（SDK + toolbox RPC），创建不含镜像拉取；中位数为主，原始统计见 `results/raw.json`。
- 隔离失分项：宿主机 LAN 可达（-15）、共享宿主内核（-5）；其余 7 项通过。

## 优点 / 局限

**优点**

- 单次执行中位数 50.5 ms，三者中最快；池内执行 29.7 ms，与 E2B 基本持平。
- 根盘只读、非 root、无 capabilities，容器内部权限控制较好。
- 常驻成本低：可见内存 377 GiB、384 核，适合重负载任务。
- 文件 / 进程 / 网络命名空间隔离通过。

**局限**

- 共享宿主内核；隔离强度低于 E2B 的微虚机。
- 默认可达宿主 LAN（本次 LAN 健康检查返回 200），用于不可信代码前需要网络策略加固。
- `Seccomp: 0`（实测值），未启用 seccomp 过滤。
- 1 MiB 文件上传/下载走多段 HTTP，远程客户端上中位数 427 / 578 ms，明显慢于 E2B / OpenSandbox。
- 冷创建 617 ms、销毁 91 ms，频繁创建场景不如 E2B。

## 适用场景

- 高频小命令、交互式工具、可信代码执行；
- 需要较大内存 / 多核、且能接受容器级隔离；
- 服务与应用在同一内网，LAN 暴露可接受或已配置网络策略。

不适合：执行不可信代码且无法加固网络、需要强内核隔离的场景。

## 复现

```bash
cp config.example.env config.local.env    # 填本地 IP / 端口 / Daytona 账号（按实际环境覆盖）
python scripts/build_dataset.py
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main run daytona
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main report
```

## 已知问题

- 远程客户端上 `proxy.localhost:30011` 不可达，适配器按 `DAYTONA_API` 主机名改写；服务端拓扑变化时需覆盖
  `SOTA_REAL_SANDBOX_DAYTONA_TOOLBOX_PROXY`。
- Dex 授权码流依赖 `DAYTONA_USER` / `DAYTONA_PASSWORD`；账号变更时登录会失败，CLI 会写 `FAILED` 并保留 traceback。
- 文件 IO 数字包含客户端到服务端的 LAN 传输时间，不能当作沙箱内磁盘吞吐。
- 创建参数使用 `auto_stop_interval=10`（分钟），与参考 demo 一致；长任务需调整。
