# 原始数据

本项目的「数据」是**固定评测负载**，不是图片 / 文本数据集：

| 文件 | 内容 |
|---|---|
| `workloads.json` | 创建 / 执行 / 文件 IO / 并发 / 销毁 / 池化的参数清单（所有平台共用） |
| `SOURCES.json` | 外部数据来源登记；本方向暂无外部数据集，`items` 为空 |

`SOURCES.json` 仍按模板格式保留：将来若引入公开压测数据，逐条记录 `id / url / path / bytes / sha256 / license`，
`path` 相对 `data/`。保密数据不得进入本目录。

校验与构建：

```bash
python scripts/fetch_data.py --check
python scripts/build_dataset.py   # 校验 workloads.json -> data/processed/MANIFEST.json
```
