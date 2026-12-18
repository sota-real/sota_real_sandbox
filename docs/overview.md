# 项目概况 — sota_real_sandbox

> 本页说明**这个项目是什么、用什么负载、怎么评测与复现、目录怎么组织**。
> 当前结论、完整榜单与图像证据在根目录汇总报告：[../README.md](../README.md)。

## 1 定位

`sota_real` 系列中的 **sandbox（沙盒运行时）** 方向。

这个实验台要回答的工程问题是：**在固定负载与同一客户端下，E2B / Daytona / OpenSandbox 谁在创建、执行、
文件 IO、并发、销毁、隔离上更适合哪类场景**。它不绑定某一个平台，按「速度 / 隔离 / 资源 / 覆盖 / 许可」
分维度维护当前时间点的最优，而不是把所有指标压成一个总分。

## 2 任务定义

- **输入**：服务端地址与凭据（本地 `config.local.env`）；固定负载清单 `data/raw/workloads.json`。
- **输出**：每个平台一份 `MethodResult`，包含统一指标（毫秒、评分、布尔）和原始明细
  `methods/<method>/outputs/raw.json`。
- **真值**：沙盒方向没有标注真值；用**确定性探针**代替：`echo` / `python3 -c` / 1 MiB 读写校验 /
  `/proc` 扫描 / 网络访问 / 权限与 cgroup 读取。同一负载在三个平台上应产生可解释的结果。
- **约束**：服务必须可达；IP / 端口 / 凭据写在本地 `config.local.env`（已 gitignore）；创建耗时不含镜像拉取；
  计时为端到端，包含 SDK / 控制面 RPC。
  OpenSandbox 截至 2026-12-11 **没有 Kubernetes 后端**，本项目只评测其 server + 容器运行时部署形态，
  不覆盖 K8s 原生调度 / 多节点编排。

## 3 数据（固定负载）

| 负载集 | 规模 | 内容 | 说明 |
|---|---|---|---|
| `sandbox_workloads_v1` | 7 项 | 创建 / 执行 / 文件 IO / 并发 / 销毁 / 池化 | 自建、随仓库分发，无外部数据 |

- 来源：`data/raw/workloads.json`（人工定义，所有平台共用）；`data/raw/SOURCES.json` 的 `items` 为空。
- 构建：`python scripts/build_dataset.py` → `data/processed/workloads.json` + `MANIFEST.json`。
- 许可：本项目自建，随仓库以 Apache-2.0 分发。
- 预览图不适用（没有图像样本）；对比图见 `docs/figures/compare_*.svg`。

## 4 评测口径

| 指标 | 定义 | 方向 | 备注 |
|---|---|---|---|
| `isolation_score` | 9 个布尔隔离信号按固定权重折算为 0–100 | ↑ | 主指标；权重见 [io_contract.md](io_contract.md) §5 |
| `cold_create_median_ms` | 创建后立即销毁，3 次中位数 | ↓ | 不含镜像拉取 |
| `exec_median_ms` | 同一沙箱内 7 次执行的耗时中位数 | ↓ | 含 SDK / 控制面 RPC |
| `exec_20_avg_ms` | 连续 20 次 `true` 的平均耗时 | ↓ | 反映稳态吞吐 |
| `file_write_1mib_median_ms` | 写 1 MiB 文本的 3 轮中位数 | ↓ | 每轮校验读回内容 |
| `file_read_1mib_median_ms` | 读 1 MiB 文本的 3 轮中位数 | ↓ | 同上 |
| `concurrent_create_5_ms` | 并发创建 5 个的总耗时 | ↓ | `asyncio.gather` |
| `teardown_median_ms` | 销毁耗时中位数 | ↓ | 3 次 |
| `pool_warm_3_ms` | 预热 3 个的总耗时 | ↓ | 池化收益的上界 |
| `pool_exec_median_ms` | 池内 9 次执行的中位数 | ↓ | 池化后的真实单命令成本 |
| `root_writable` / `uid` | 根盘是否可写 / 运行用户 | ↓ / — | 安全信号，已计入隔离分 |
| `visible_mem_gb` / `nproc` | 沙箱内可见内存 / CPU | — | 资源视图，只记录 |

**判定规则**：新方案要「更好」，需在某一维度显著优势（隔离分 +10，或延迟快 ≥ 2×，或覆盖此前不支持的输入），
且其他维度不回退 > 10%，并在全部固定负载上成立。完整定义见 [io_contract.md](io_contract.md) 与
[../AGENTS.md](../AGENTS.md) §6。

## 5 流水线与统一对象

```
data/raw/workloads.json ──build──► data/processed/{workloads,MANIFEST}.json
                                      │
                                      ├─► E2B ───────┐
                                      ├─► Daytona ───┤ 同一份 perf + isolation 探针
                                      └─► OpenSandbox┘
                                                      │
                                              MethodResult（统一指标）
                                                      │
                              methods/<method>/outputs/{metrics,raw}.json
                                                      │
                              methods/<method>/results/{metrics,raw}.json（归档）
                                                      │
                              docs/metrics/raw/{summary,ranking}.json + docs/figures/
```

所有方案统一转换为 `MethodResult`（见 `src/sota_real_sandbox/types.py`），再使用同一套指标与渲染。

## 6 目录结构

```
sota_real_sandbox/
├── README.md                 # 汇总报告（先看这个）
├── AGENTS.md                 # 维护手册 / 评测契约 / checklist
├── config.example.env        # 模板配置（占位符，可提交）
├── config.local.env          # 本地 IP / 端口 / 凭据（gitignore）
├── methods/                  # 每个方案一个自包含文件夹
│   ├── e2b/                  # method.json + adapter.py + README.md + paper/ + results/ + data/ + outputs/
│   ├── daytona/
│   └── opensandbox/
├── docs/
│   ├── overview.md           # 本页
│   ├── io_contract.md        # 输入 / 输出 / 指标 / 隔离权重契约
│   ├── README.md             # 文档索引
│   ├── appendix/             # 落选 / 未实测（索引）
│   ├── upstream/             # 服务端版本、上游链接、参考 demo（索引）
│   ├── figures/              # compare_*.svg + INDEX.md
│   ├── metrics/raw/          # summary.json + ranking.json
│   └── papers/               # 背景论文
├── data/raw/  data/processed/
├── src/sota_real_sandbox/
│   ├── config.py             # 服务端地址、凭据、探针
│   ├── paths.py  registry.py  types.py  workloads.py  methods_base.py
│   ├── bench/                # perf / isolation / runner
│   ├── metrics/              # schema / 统计 / 评分 / 排名
│   └── cli/main.py           # sota-real-sandbox {info,run,report}
├── tests/
├── scripts/                  # fetch_data / build_dataset / make_figures
└── outputs/  weights/  third_party/   # 共享缓存 / 权重 / 第三方源码（不入库）
```

## 7 复现

```bash
uv sync --extra dev
cp config.example.env config.local.env   # 填本地 IP / 端口 / 凭据
python scripts/build_dataset.py
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main run
PYTHONPATH=src uv run python -m sota_real_sandbox.cli.main report
python scripts/make_figures.py
PYTHONPATH=src uv run pytest tests -q
```

## 8 相关文档

| 想了解 | 读这份 |
|---|---|
| 当前哪个方案最好 | [../README.md](../README.md) |
| 输入 / 输出 / 指标 / 隔离权重 | [io_contract.md](io_contract.md) |
| 某个方案的做法、实测、局限 | [../methods/](../methods/) |
| 落选 / 未实测方案 | [appendix/](appendix/) |
| 服务端版本与上游资料 | [upstream/](upstream/) |
| 怎么继续找更好的方案 | [../AGENTS.md](../AGENTS.md) |

## 9 许可

- 本项目代码 Apache-2.0；
- E2B / Daytona / OpenSandbox 均为 Apache-2.0（见 [upstream/](upstream/)）；
- 固定负载为本项目自建，随仓库分发。
