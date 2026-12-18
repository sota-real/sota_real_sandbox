# OpenSandbox · 数据与产物

本方案不单独复制数据；输入负载由仓库的 `data/` 共享，运行产物写 `methods/opensandbox/outputs/`。

| 类型 | 路径 |
|---|---|
| 输入负载 | `data/processed/workloads.json`（`sandbox_workloads_v1`） |
| 运行产物 | `methods/opensandbox/outputs/{metrics,raw}.json` |
| 归档指标 | `methods/opensandbox/results/{metrics,raw}.json` |
| 计分规则 | `docs/io_contract.md` §5–§6 |

数据来源与格式见 [docs/overview.md](../../../docs/overview.md)；指标 / 输出约定见 [docs/io_contract.md](../../../docs/io_contract.md)。
