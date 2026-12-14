# 运行产物

每个方案一个目录：

```
outputs/<method>/
├── metrics.json     # MethodResult（统一指标 + notes）
└── raw.json         # 性能原始统计 + 隔离探针明细
```

- 本目录默认不入库（见 `.gitignore`）；
- 报告引用的证据请归档到 `docs/methods/<method>/results/` 与 `docs/figures/`；
- 统一指标字段见 [docs/io_contract.md](../docs/io_contract.md) §5。
