# 统一格式数据

`python scripts/build_dataset.py` 会校验 `data/raw/workloads.json`，并生成：

| 文件 | 内容 |
|---|---|
| `workloads.json` | 校验 / 补默认值后的固定负载清单（评测代码实际读取它） |
| `MANIFEST.json` | 构建日期、原始文件大小、逐项负载与步骤记录 |

本目录由脚本生成，不要手工改；改负载请改 `data/raw/workloads.json` 后重跑构建。
