# 共享汇总图

README 与 `docs/overview.md` 引用的图都放这里；由 `python scripts/make_figures.py` 从
`docs/metrics/raw/summary.json` 生成，并自动写 `INDEX.md`。

## 当前图件

| 文件 | 内容 |
|---|---|
| `compare_latency_ms.svg` | 冷创建 / 单次执行 / 销毁 / 池内执行中位数 |
| `compare_scale_ms.svg` | 并发创建 5 个 / 池预热 3 个 / 1 MiB 写 / 1 MiB 读 |
| `compare_isolation_score.svg` | 隔离强度评分（0–100） |

## 命名约定

| 前缀 | 用途 |
|---|---|
| `compare_latency_*` | 延迟类对比 |
| `compare_scale_*` | 并发 / 规模类对比 |
| `compare_isolation_*` | 隔离 / 安全类对比 |

## 规则

1. 方案顺序固定为 **E2B → Daytona → OpenSandbox**，配色在各图间保持一致；
2. 每个面板独立缩放，图注写清「面板是什么、越低/越高越好」；
3. 改图后跑 `python scripts/make_figures.py`，确认 README 没有断链；
4. 中间过程图不要放这里，放 `methods/<name>/outputs/`。
