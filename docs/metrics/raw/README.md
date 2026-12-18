# 跨方案汇总指标

这里放**机器可读**的跨方案汇总，由 `sota-real-sandbox report` 生成：

```
docs/metrics/raw/summary.json   # 三方案全部指标 + notes
docs/metrics/raw/ranking.json   # 每个有方向指标的从好到差排序
```

## summary.json 结构

```json
{
  "version": "0.1.0",
  "methods": {
    "<method>": {
      "method": "<method>",
      "dataset": "sandbox_workloads_v1",
      "metrics": {"isolation_score": 100.0, "cold_create_median_ms": 136.6},
      "artifacts": {"raw": "methods/<method>/outputs/raw.json", "metrics": "methods/<method>/outputs/metrics.json"},
      "notes": "计时口径 / 服务端 / 未知信号"
    }
  }
}
```

## ranking.json 结构

```json
{
  "dataset": "sandbox_workloads_v1",
  "ranking": {
    "<metric>": ["<最好的方案>", "<次之>", "<最后>"]
  }
}
```

## 规则

- report 的唯一输入是 `methods/<method>/results/metrics.json`（方案专属归档，不要只留汇总）；
- 历史证据不要覆盖；重跑后用根 README §变更记录 写一行；
- 没有本机实测的方案不写数字，只写「未实测」；
- 指标方向以 `docs/io_contract.md` §5 为准，缺少方向或只记录的指标不进 ranking。
