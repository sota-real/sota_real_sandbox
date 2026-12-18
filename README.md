# sota_real_sandbox — 沙盒运行时 SOTA 实验（2026-12-11）

> 在固定负载与统一口径下，对同一内网宿主机上的 **E2B / Daytona / OpenSandbox** 三类沙盒服务做
> 创建、执行、文件 IO、并发、销毁、池化与隔离实测，并按用途维护「当前时间点各维度最优」的结论。
>
> 项目概况见 [docs/overview.md](docs/overview.md)，维护手册与评测契约见 [AGENTS.md](AGENTS.md)。

本项目由 `sota_real_template` 复制而来（已去除模板 `.git`），按「固定数据 + 统一 `MethodResult` + 方案自包含目录 `methods/<name>/`」组织。
当前结论全部来自本机于 **2026-12-11** 对上述服务的实测；参考 demo 未随仓库分发，本报告不引用其数字。

---

## 0 结论（按维度，先看这张表）

| 维度 | 最优 | E2B | Daytona | OpenSandbox |
|---|---|---:|---:|---:|
| 隔离强度（0–100） | **E2B** | **100** | 80 | 65 |
| 冷创建中位数 | **E2B** | **136.6 ms** | 617.2 ms | 1261.6 ms |
| 单次执行中位数 | **Daytona** | 70.4 ms | **50.5 ms** | 357.3 ms |
| 连续 20 次执行平均 | **E2B** | **38.2 ms** | 66.9 ms | 249.7 ms |
| 1 MiB 写 / 读中位数 | **E2B** | **151.8 / 59.6 ms** | 427.1 / 578.3 ms | 176.2 / 227.4 ms |
| 并发创建 5 个 | **E2B** | **544.5 ms** | 1015.5 ms | 3486.3 ms |
| 销毁中位数 | **E2B** | **35.5 ms** | 91.4 ms | 446.7 ms |
| 池预热 3 个 / 池内执行 | **E2B / Daytona** | 174.4 / 30.0 ms | 721.0 / **29.7 ms** | 2185.4 / 274.0 ms |

一句话选型：

- **要强隔离 + 快、能接受固定内存开销** → **E2B**（独立内核、非 root、只读根盘、LAN 不可达，100 分）。
- **要执行快、常驻成本低、可接受容器级隔离与 LAN 暴露** → **Daytona**（执行中位数最快，共享宿主内核）。
- **要部署简单、内存限额明确、能接受 root + 可写根盘** → **OpenSandbox**（建议先做非 root / 只读根盘 / 网络策略加固）。

> OpenSandbox 截至 2026-12-11 **没有 Kubernetes 后端**；如果部署前提是 K8s 原生调度 / 多节点编排，
> 需要另选方案或等待上游支持。

> 注意：本次是从**远程客户端**经内网访问内网宿主机上的服务，所有延迟都包含客户端到服务端的 LAN RTT，
> 绝对值不能与「在服务宿主机上跑」的参考 demo 数字直接横比；三者之间的相对排序才是本报告的结论。

---

## 1 按用途分档

| 用途 | 首选 | 备选 | 理由 |
|---|---|---|---|
| 不可信代码 / 多租户执行 | **E2B** | Daytona（需加固网络） | E2B 独立内核 + 非 root + 只读根盘 + LAN 不可达；其余两者共享宿主内核 |
| 高频小命令 / 交互式工具 | **Daytona** 或 **E2B** | OpenSandbox（仅适合少次长任务） | Daytona 单次中位数 50.5 ms，E2B 连续 20 次平均 38.2 ms；OpenSandbox 每条命令约 250–360 ms |
| 需要频繁创建 / 销毁 | **E2B** | Daytona | 冷创建 136.6 ms vs 617.2 ms vs 1261.6 ms；销毁 35.5 ms vs 91.4 ms |
| 单沙箱内存可控 | **OpenSandbox** | E2B | OpenSandbox 默认 cgroup 2 GiB、可见内存 377 GiB；E2B 客户机内存仅 484 MB |
| 批量文件搬运 | **E2B** | OpenSandbox | Daytona 的 1 MiB 上传/下载走多段 HTTP，在远程客户端上中位数 427 / 578 ms |
| 常驻池化服务 | 三者均可 | — | 池化后获取≈0 ms，真正瓶颈变成池内执行：E2B / Daytona ≈30 ms，OpenSandbox ≈274 ms |

---

## 2 评测环境与方法

| 项 | 值 |
|---|---|
| 客户端 | Linux 7.0.0-48-generic，Python 3.12.15 |
| 服务端 | 内网宿主机：E2B 自建 embed 栈、Daytona `v0.187.0`、OpenSandbox server `release-1.2.1`（实际地址 / 端口 / 凭据见本地 `config.local.env`，不入库） |
| 客户端 SDK | `e2b==2.64.0`、`daytona-sdk==0.187.0`、`opensandbox==1.3.0` |
| 沙箱镜像 | E2B `base`；Daytona `python`（默认快照）；OpenSandbox `python:3.12-slim` |
| 计时口径 | **端到端**（SDK / 服务端控制面 RPC），创建**不含镜像拉取**；中位数为主，同时保留最小值 |
| 采样 | 冷创建 3 次；单沙箱执行 7 次；文件 IO 3 轮；销毁 3 次；并发与池化各 1 轮（9 次借还） |
| 测试方式 | 同一客户端进程内顺序跑三组，避免相互干扰；每轮用 `asyncio.gather` 并发创建 |
| 运行日期 | 2026-12-11 |

固定负载见 [data/raw/workloads.json](data/raw/workloads.json)（7 项），所有平台跑同一份清单。
Daytona 默认返回的 toolbox 代理是 `proxy.localhost:30011`，远程客户端不可达；适配器会把它改写为
服务端主机上的 toolbox 端口（见 [methods/daytona/README.md](methods/daytona/README.md)）。

---

## 3 性能结果

### 3.1 创建、销毁、并发、池化

| 指标（ms） | E2B | Daytona | OpenSandbox |
|---|---:|---:|---:|
| 冷创建中位数 | **136.6** | 617.2 | 1261.6 |
| 冷创建最小值 | **102.8** | 615.8 | 1170.3 |
| 并发创建 5 个（总耗时） | **544.5** | 1015.5 | 3486.3 |
| 销毁中位数 | **35.5** | 91.4 | 446.7 |
| 池预热 3 个（总耗时） | **174.4** | 721.0 | 2185.4 |
| 池内执行中位数 | 30.0 | **29.7** | 274.0 |

![创建/执行/销毁/池内执行延迟](docs/figures/compare_latency_ms.svg)

*图 1：四个延迟维度，每个面板独立缩放；数值越低越好。*

### 3.2 命令执行与文件 IO

| 指标（ms） | E2B | Daytona | OpenSandbox |
|---|---:|---:|---:|
| 单次执行中位数 | 70.4 | **50.5** | 357.3 |
| 单次执行最小值 | 48.1 | **31.6** | 264.2 |
| 连续 20 次执行平均 | **38.2** | 66.9 | 249.7 |
| 1 MiB 写入中位数 | **151.8** | 427.1 | 176.2 |
| 1 MiB 读取中位数 | **59.6** | 578.3 | 227.4 |
| 1 MiB 读写校验 | 通过 | 通过 | 通过 |

![并发与文件 IO](docs/figures/compare_scale_ms.svg)

*图 2：并发创建、池预热、1 MiB 读写；数值越低越好。*

### 3.3 沙箱池

池大小 3、9 次借还，每次向沙箱内追加一行并读取累计行数：

| 指标 | E2B | Daytona | OpenSandbox |
|---|---:|---:|---:|
| 预热 3 个（ms） | **174.4** | 721.0 | 2185.4 |
| 单次获取（本地 pop，ms） | ≈0 | ≈0 | ≈0 |
| 池内执行中位数（ms） | 30.0 | **29.7** | 274.0 |
| 标记行数序列 | 1,1,1,2,2,2,3,3,3 | 1,1,1,2,2,2,3,3,3 | 1,1,1,2,2,2,3,3,3 |
| 复用 3 个实例 | 通过 | 通过 | 通过 |

三者都正确复用了 3 个实例、文件状态持续累积。池化把创建成本移出关键路径后，OpenSandbox 的瓶颈变成
每条命令约 274 ms 的控制面往返，适合「少次长任务、批量合并命令」。

---

## 4 隔离结果

两两沙箱 A/B 测试：A 写标记 / 起 HTTP 服务 / 开进程，B 检查可见性；再读身份、能力、内核与资源视图。

| 检查项 | E2B | Daytona | OpenSandbox |
|---|---|---|---|
| 跨沙箱文件 | 隔离 | 隔离 | 隔离 |
| 宿主机探针文件 / Docker socket | 均不可见 | 均不可见 | 均不可见 |
| 跨沙箱进程 | 隔离 | 隔离 | 隔离 |
| 跨沙箱网络（127.0.0.1:18099） | 不可达 | 不可达 | 不可达 |
| 访问宿主机 LAN 的沙盒服务 | **不可达** | 可达（200） | 可达（200） |
| PID 1 | `systemd` | `daytona` | `bootstrap.sh` |
| 内核 | **6.1.177+（独立）** | 7.0.0-29（宿主） | 7.0.0-29（宿主） |
| 运行用户 | uid 1000 `user` | uid 1000 `daytona` | **uid 0 `root`** |
| CapEff / Seccomp | `0` / `0` | `0` / `0` | **`0x800405fb`** / `2` |
| 根文件系统 | **只读** | **只读** | **可写** |
| 可见内存 / nproc | 484 MB / 2 | 377.41 GiB / 384 | 377.41 GiB / 384 |
| cgroup 内存上限 | unknown | max | **2 GiB** |
| 隔离评分（0–100） | **100** | 80 | 65 |

![隔离强度评分](docs/figures/compare_isolation_score.svg)

*图 3：按 `docs/io_contract.md` 的固定权重折算；未知信号按未通过计。*

关键差异：

1. **E2B 是唯一有独立内核的**（Firecracker 微虚机，PID 1 为 systemd，内核 6.1.177+），默认非 root、只读根盘、
   LAN 不可达，隔离面最完整；代价是客户机内存只有 484 MB、可见 2 核。
2. **Daytona 是容器级隔离**：文件 / 进程 / 网络命名空间相互隔离，根盘只读、非 root，但共享宿主内核，
   且默认可达宿主 LAN（`Seccomp: 0`）。
3. **OpenSandbox 是普通容器**：默认 root、根盘可写、保留 Docker 默认 capabilities（`0x800405fb`），
   启用 seccomp=2，LAN 可达。用于不可信代码前建议补非 root、只读根盘、`networkPolicy` / egress 限制。

---

## 5 分析

- **创建速度与隔离强度正相关**：E2B 用预构建微虚机快照把「启动内核」的成本摊到模板阶段；OpenSandbox 每次创建
  都要走 Docker 创建容器 + 注入 execd + 健康检查，最慢（1.26 s）。
- **执行延迟取决于控制面路径**：Daytona / E2B 的 SDK 直接与沙箱内 agent 通信；OpenSandbox 要经 server 解析
  endpoint 再代理到 execd，固定多一跳，单次约 250–360 ms，连续 20 次平均 249.7 ms。
- **文件 IO 受传输路径影响**：E2B 的文件 API 与 OpenSandbox 的 execd 传输在 60–230 ms 量级；Daytona 的
  1 MiB 上传/下载走多段 HTTP，在远程客户端上明显更慢（427 / 578 ms）。
- **池化是最高性价比优化**：三者池化后获取≈0 ms，直接把创建成本移出关键路径；OpenSandbox 池化后仍需为每条
  命令付约 274 ms，建议批量合并命令。
- **隔离不能只看「能不能跑」**：E2B 的独立内核、只读根盘、非 root、LAN 不可达更接近「不可信代码执行」；
  Daytona / OpenSandbox 更适合可信代码或内网工具，后者默认配置需要额外加固。

---

## 6 数据（固定评测负载）

本方向没有外部数据集：评测对象是沙盒服务，评测集是固定负载清单。

| 负载 | 参数 | 说明 |
|---|---|---|
| `cold_create` | 3 次 | 创建后立即销毁，不含镜像拉取 |
| `exec_latency` | 7 次 | `python3 -c 'print(1)'` |
| `exec_throughput` | 20 次 | 连续 `true`，统计平均单次成本 |
| `file_io_1mib` | 3 轮 | 1 MiB 文本写 + 读，校验长度 |
| `concurrent_create_5` | 5 个 | `asyncio.gather` 同时创建 |
| `teardown` | 3 次 | 创建后单独计时销毁 |
| `pool_3x9` | 3 个 × 9 次 | 预热 3 个、借还 9 次，验证复用与状态累积 |

- 清单：[data/raw/workloads.json](data/raw/workloads.json)；
- 构建产物与逐项记录：[data/processed/MANIFEST.json](data/processed/MANIFEST.json)；
- 外部数据登记：[data/raw/SOURCES.json](data/raw/SOURCES.json)（当前 `items` 为空）。

---

## 7 方案与产物

| 方案 | 形态 | 适配器 | 单方案报告 | 原始指标 |
|---|---|---|---|---|
| E2B | Firecracker 微虚机 | `methods/e2b/adapter.py` | [methods/e2b/](methods/e2b/README.md) | [results/metrics.json](methods/e2b/results/metrics.json) |
| Daytona | 容器级沙箱 | `methods/daytona/adapter.py` | [methods/daytona/](methods/daytona/README.md) | [results/metrics.json](methods/daytona/results/metrics.json) |
| OpenSandbox | 容器级沙箱 | `methods/opensandbox/adapter.py` | [methods/opensandbox/](methods/opensandbox/README.md) | [results/metrics.json](methods/opensandbox/results/metrics.json) |

机器可读汇总：

- [docs/metrics/raw/summary.json](docs/metrics/raw/summary.json)：三方案全部指标与计时口径；
- [docs/metrics/raw/ranking.json](docs/metrics/raw/ranking.json)：每个有方向指标的从好到差排序。

---

## 8 复现

```bash
cd sota_real_sandbox
uv sync --extra dev

# 1) 本地配置：复制 config.example.env 为 config.local.env，填 IP / 端口 / 凭据
#    config.local.env 已被 .gitignore 忽略，不会进入仓库
cp config.example.env config.local.env

# 2) 校验并构建固定负载
python scripts/build_dataset.py

# 3) 全量实测（默认 e2b daytona opensandbox）
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main run

# 4) 汇总 + 图 + 自检
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main report
python scripts/make_figures.py
PYTHONPATH=src uv run pytest tests -q
```

只跑单个平台：`... run daytona`；结果写 `methods/<method>/outputs/{metrics,raw}.json`，并自动归档到
`methods/<method>/results/{metrics,raw}.json`。

---

## 9 限制

- **远程客户端**：本次从客户端机器经内网访问内部服务宿主机，所有延迟包含 LAN RTT；与服务宿主机上跑的参考
  demo 绝对值不可直接比较（demo 不含客户端到服务端的网络往返）。
- **样本量小**：创建 3 次、执行 7 次、IO 3 轮、销毁 3 次；宿主负载波动会放大中位数差异，报告同时保留最小值。
- **镜像不同**：E2B `base`、Daytona `python`、OpenSandbox `python:3.12-slim`，文件 IO 与执行延迟受镜像内工具链影响。
- **并发只测到 5 个**；未覆盖长时任务、GPU、快照恢复、原生池组件。
- **OpenSandbox 没有 K8s 后端**：截至 2026-12-11，OpenSandbox 未提供 Kubernetes 后端；本次只覆盖其
  server + 容器运行时部署形态，不覆盖 K8s 原生调度 / 多节点编排。若需要 K8s，需要额外自建或等待上游支持。
- **隔离结论基于默认配置**；Daytona / OpenSandbox 可通过非 root、只读根盘、seccomp、网络策略进一步加固，未在本次范围。
- **Daytona 代理改写**：远程客户端上 `proxy.localhost:30011` 不可达，适配器按 `DAYTONA_API` 主机名改写；
  若服务端网络拓扑变化，需要设置 `SOTA_REAL_SANDBOX_DAYTONA_TOOLBOX_PROXY`。

---

## 10 变更记录

| 日期 | 变更 |
|---|---|
| 2026-12-11 | 从 `sota_real_template` 复制并去 `.git`；接入内网服务宿主机的 E2B / Daytona / OpenSandbox，完成首轮性能 + 隔离实测 |
| 2026-12-18 | 目录重构：方案代码 / 文档 / 结果迁入自包含目录 `methods/<name>/`，新增 `registry.py` 自动发现；历史数字未变，仅更新产物路径 |

---

## 11 许可

- 本项目代码 Apache-2.0（[LICENSE](LICENSE)）；
- 对比方案：E2B、Daytona、OpenSandbox 均为 Apache-2.0（以各自上游仓库为准，见 [docs/upstream/README.md](docs/upstream/README.md)）；
- 数据：无外部数据集；固定负载为本项目自建，随仓库分发。
