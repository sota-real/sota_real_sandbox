# 数据与产物

本方案不单独复制数据；输入与产物统一由仓库的 `data/` 与 `outputs/` 管理。

| 类型 | 路径 |
|---|---|
| 输入数据 | `data/processed/<dataset>/...` |
| 运行产物 | `outputs/<method>/...` |
| 归档指标 | `docs/methods/<method>/results/metrics.json` |

数据来源与格式见 [docs/overview.md](../../../overview.md)；坐标 / 字段约定见 [docs/io_contract.md](../../../io_contract.md)。
