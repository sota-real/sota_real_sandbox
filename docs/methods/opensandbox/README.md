# OpenSandbox — 容器级沙箱

> **一句话**：部署简单、cgroup 内存限额明确（2 GiB），但默认 root + 可写根盘 + 保留 Docker capabilities +
> 可达宿主 LAN，隔离评分 65；每条命令固定约 250–360 ms 控制面开销。

| | |
|---|---|
| 官网 / 文档 | <https://open-sandbox.ai> |
| 代码 | <https://github.com/opensandbox-group/OpenSandbox>（Apache-2.0） |
| 服务端 | 内网宿主机（地址 / 端口见本地配置），server `release-1.2.1` |
| 镜像 | `python:3.12-slim` |
| 客户端 | `opensandbox==1.3.0` |
| 适配器 | `src/sota_real_sandbox/methods/opensandbox.py` |
| 原始指标 | [results/metrics.json](results/metrics.json) · [results/raw.json](results/raw.json) |

## 方法

OpenSandbox 由 server 统一管理沙箱生命周期：创建时走 Docker 创建容器 + 注入 execd + 健康检查；执行命令时
SDK 先请求 server 解析 endpoint，再代理到容器内 execd。适配器通过 `Sandbox.create(image, connection_config)` +
`commands.run` / `files.write_files` / `files.read_file` / `destroy` 统一包装为 `OSBHandle`，计时为端到端。

参考 demo 中的 `OSB_DOMAIN` 是 demo 的本地地址（demo 跑在服务宿主机上）；本项目改为内网服务端地址，
可用 `SOTA_REAL_SANDBOX_OSB_DOMAIN` 覆盖。

## 实测（2026-12-11，远程客户端经内网访问）

| 指标 | 值 |
|---|---:|
| 隔离评分 | 65 / 100 |
| 冷创建中位数 / 最小值 | 1261.6 / 1170.3 ms |
| 单次执行中位数 / 最小值 | 357.3 / 264.2 ms |
| 连续 20 次执行平均 | 249.7 ms |
| 1 MiB 写 / 读中位数 | 176.2 / 227.4 ms |
| 并发创建 5 个 | 3486.3 ms |
| 销毁中位数 | 446.7 ms |
| 池预热 3 个 / 池内执行 | 2185.4 / 274.0 ms |
| 可见内存 / nproc | 377.41 GiB / 384 |
| cgroup 内存上限 | **2 GiB** |
| PID 1 / 内核 | `bootstrap.sh` / `7.0.0-29-generic`（共享宿主） |
| 运行用户 / 根盘 | **uid 0 `root`** / **可写** |
| `CapEff` / `Seccomp` | **`0x800405fb`** / `2` |
| 宿主机 LAN | **可达（200）** |

- 计时口径：端到端（SDK → server → execd），创建不含镜像拉取；中位数为主，原始统计见 `results/raw.json`。
- 隔离失分项：LAN 可达（-15）、root（-10）、根盘可写（-5）、共享宿主内核（-5）；其余 5 项通过。

## 优点 / 局限

**优点**

- 部署最简单：一个 server + 标准镜像即可；单沙箱 cgroup 内存上限明确（2 GiB），资源可控。
- 启用 seccomp=2（Docker 默认），比 Daytona 的 `Seccomp: 0` 多一层系统调用过滤。
- 1 MiB 文件写/读（176.2 / 227.4 ms）快于 Daytona，读略慢于 E2B。
- 文件 / 进程 / 网络命名空间隔离通过，宿主机文件与 Docker socket 不可见。

**局限**

- 默认 **root + 可写根盘 + Docker 默认 capabilities**（`0x800405fb`），不可信代码风险最高。
- 默认可达宿主 LAN；需要额外 `networkPolicy` / egress 限制。
- 每条命令多一跳 server → execd，单次 357.3 ms、连续 20 次平均 249.7 ms；池化后仍需约 274 ms。
- 冷创建 1.26 s、销毁 446.7 ms，频繁创建 / 销毁场景最慢。
- 共享宿主内核。
- **没有 Kubernetes 后端**：截至 2026-12-11，OpenSandbox 未提供 K8s 后端；本项目的部署与评测均基于
  server + 容器运行时，不覆盖 K8s 原生调度 / 多节点编排。

## 适用场景

- 可信代码或内网工具、需要快速搭一套沙箱服务；
- 需要明确单沙箱内存限额、能接受 root 与可写根盘（或自行加固）；
- 「少次长任务」、可批量合并命令，避免高频小命令。

不适合：直接执行不可信代码而不做加固；高频小命令；对创建延迟敏感的场景；需要 Kubernetes 原生部署 /
多节点编排的场景（当前无 K8s 后端）。

## 复现

```bash
cp config.example.env config.local.env    # 填本地 IP / 端口 / SOTA_REAL_SANDBOX_OSB_KEY
python scripts/build_dataset.py
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main run opensandbox
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main report
```

## 已知问题

- **没有 Kubernetes 后端**（截至 2026-12-11）：只支持 server + 容器运行时形态；不能直接作为 K8s 原生
  沙箱后端使用，需要 K8s 编排时应另选方案或等待上游支持。
- 默认 root + 可写根盘 + LAN 可达；上生产前至少补：非 root 用户、只读根盘、网络策略 / egress 限制。
- 单命令固定成本约 250–360 ms，来自 server 解析 endpoint 再代理到 execd；高频命令建议批量合并。
- 服务端地址必须填内网服务端地址，不能用 demo 里的本地地址。
- 镜像 `python:3.12-slim` 与 E2B / Daytona 不同，文件 IO 与执行延迟受镜像工具链影响。
