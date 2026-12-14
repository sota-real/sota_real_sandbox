# E2B — Firecracker 微虚机沙箱

> **一句话**：隔离强度满分（100）、创建/销毁最快，代价是客户机资源小（484 MB / 2 核）且默认无法访问宿主机 LAN。

| | |
|---|---|
| 官网 / 文档 | <https://e2b.dev/> · <https://e2b.dev/docs> |
| 代码 | <https://github.com/e2b-dev/e2b>（Apache-2.0） |
| 服务端 | 内网宿主机（API / envd proxy 端口见本地配置），自建 embed 栈 |
| 镜像 | `base` |
| 客户端 | `e2b==2.64.0` |
| 适配器 | `src/sota_real_sandbox/methods/e2b.py` |
| 原始指标 | [results/metrics.json](results/metrics.json) · [results/raw.json](results/raw.json) |

## 方法

E2B 用 Firecracker 微虚机为每个沙箱提供**独立内核**，默认非 root、只读根盘、无宿主 LAN 访问。适配器通过
E2B Python SDK 连接 `api_url`，执行/文件操作走 `sandbox_url`（envd proxy），统一包装为
`E2BHandle.exec / write_text / read_text / close`。计时为端到端，包含 SDK 与 envd RPC 往返，不含镜像拉取。

## 实测（2026-12-11，远程客户端经内网访问）

| 指标 | 值 |
|---|---:|
| 隔离评分 | **100 / 100** |
| 冷创建中位数 / 最小值 | **136.6 / 102.8 ms** |
| 单次执行中位数 / 最小值 | 70.4 / 48.1 ms |
| 连续 20 次执行平均 | **38.2 ms** |
| 1 MiB 写 / 读中位数 | **151.8 / 59.6 ms** |
| 并发创建 5 个 | **544.5 ms** |
| 销毁中位数 | **35.5 ms** |
| 池预热 3 个 / 池内执行 | **174.4 / 30.0 ms** |
| 可见内存 / nproc | 0.46 GiB / 2 |
| PID 1 / 内核 | `systemd` / `6.1.177+`（独立） |
| 运行用户 / 根盘 | uid 1000 `user` / 只读 |
| `CapEff` / `Seccomp` | `0` / `0` |
| 宿主机 LAN | 不可达 |

- 计时口径：端到端（SDK + envd RPC），创建不含镜像拉取；中位数为主，原始 `n/min/mean/max` 见 `results/raw.json`。
- 隔离 9 项全部通过：跨沙箱文件/进程/网络隔离、宿主机文件与 Docker socket 不可见、LAN 不可达、非 root、
  只读根盘、独立内核。

## 优点 / 局限

**优点**

- 三者中唯一的独立内核 + 非 root + 只读根盘 + LAN 不可达，隔离面最完整。
- 创建、销毁、并发创建、池预热最快；连续 20 次执行平均 38.2 ms，稳态吞吐最好。
- 1 MiB 文件读写最快（151.8 / 59.6 ms）。

**局限**

- 单次执行中位数 70.4 ms，略慢于 Daytona（50.5 ms）；首次执行有明显会话建立开销（`min 48.1 / max` 见 raw）。
- 客户机资源小：可见内存 484 MB、2 核，不适合重负载任务。
- 默认无法访问宿主机 LAN；需要访问内网服务时要额外配置网络。
- 冷创建 136.6 ms 高于参考 demo 在宿主机上的值，差异来自远程客户端 LAN RTT 与宿主负载。

## 适用场景

- 执行**不可信代码**、多租户隔离要求高的场景；
- 需要频繁创建 / 销毁、对创建延迟敏感的场景；
- 任务本身轻量（内存 < 484 MB、CPU ≤ 2 核），或能接受小客户机。

不适合：需要大内存 / 多核、需要直接访问宿主机 LAN 服务、需要可写根盘的任务。

## 复现

```bash
cp config.example.env config.local.env    # 填本地 IP / 端口 / SOTA_REAL_SANDBOX_E2B_KEY
python scripts/build_dataset.py
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main run e2b
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main report
```

## 已知问题

- 远程客户端上 E2B 的所有调用都包含 LAN RTT，绝对值不能与服务宿主机上的参考 demo 直接比较。
- `Seccomp: 0` 是实测值；E2B 的隔离主要依赖微虚机边界，不依赖 seccomp。
- 若 E2B 服务端地址或 proxy 端口变化，改 `SOTA_REAL_SANDBOX_E2B_API` / `SOTA_REAL_SANDBOX_E2B_PROXY`。
