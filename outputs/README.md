# 跨方案共享缓存

本目录仅用于**跨方案共用的缓存 / 中间产物**（默认不入库，见 `.gitignore`）。

- 方案自己的运行产物写到 `methods/<name>/outputs/`（`paths.method_outputs_dir(name)`，已 gitignore）：

  ```
  methods/<method>/outputs/
  ├── metrics.json     # MethodResult（统一指标 + notes）
  └── raw.json         # 性能原始统计 + 隔离探针明细
  ```

- 跑完 `run` 后 `metrics.json` / `raw.json` 会自动归档到 `methods/<method>/results/`（入库）；
- 报告引用的证据在 `methods/<method>/results/` 与 `docs/figures/`；
- 统一指标字段见 [docs/io_contract.md](../docs/io_contract.md) §5。
