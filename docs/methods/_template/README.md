# `<method>` — 单方案报告模板

> 复制本文件夹为 `docs/methods/<method>/`，替换占位符；`paper/`、`results/`、`data/` 一并复制。

> **一句话**：TODO（它是什么、在本项目的定位、一个关键数字）。

| | |
|---|---|
| 论文 | TODO（arXiv / 会议）· [PDF](paper/) |
| 代码 | TODO（仓库链接） |
| 权重 | TODO（大小 / 来源 / 许可） |
| 输入 | TODO |
| 输出 | TODO |
| 适配器 | `src/sota_real_<direction>/methods/<method>.py` |

## 方法

TODO：3–6 句讲清核心思路，以及本适配器做了哪些对齐 / 反变换 / 过滤。

## 实测

| 数据集 | `<primary_metric>` | `<secondary_metric>` | 推理 | 资源 |
|---|---:|---:|---:|---:|
| `<dataset>` | TODO | TODO | TODO | TODO |

- 计时口径：TODO（纯推理 / 端到端；是否含预处理）。
- 原始指标：`results/metrics.json`（由 `outputs/<method>/metrics.json` 归档）。
- 对比图：`docs/figures/compare_<id>_<variant>.png`（复制后替换为实际文件）。

*图 TODO：说明这张图证明了什么。*

## 优点 / 局限

**优点**

- TODO

**局限**

- TODO（失败模式写具体样本 id 与现象）

## 适用场景

TODO：什么条件下选它，什么条件下不要选。

## 复现

```bash
# TODO：下载权重 / 起服务 / 运行命令
PYTHONPATH=src uv run python -m sota_real_<direction>.cli.main run <method>
```

## 已知问题

- TODO
