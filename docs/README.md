# 文档索引

根目录 [README.md](../README.md) 是**汇总报告**；共享文档放本目录，每个方案的文档与代码在 `methods/<name>/` 自包含目录里。

| 文档 | 内容 |
|---|---|
| [../README.md](../README.md) | **汇总报告**：结论、按用途分档、性能 / 隔离结果、复现、限制 |
| [overview.md](overview.md) | **项目概况**：目标 / 任务定义 / 固定负载 / 评测口径 / 复现 / 目录 |
| [io_contract.md](io_contract.md) | 输入 / 输出 / 指标字段 / 隔离权重 / 失败约定 |
| [../methods/e2b/](../methods/e2b/) | E2B（Firecracker 微虚机） |
| [../methods/daytona/](../methods/daytona/) | Daytona（容器级沙箱） |
| [../methods/opensandbox/](../methods/opensandbox/) | OpenSandbox（容器级沙箱） |
| [appendix/](appendix/) | 落选 / 未实测方案索引 |
| [upstream/](upstream/) | 服务端版本、上游链接、参考 demo、许可 |
| [figures/](figures/) | 共享对比图与 `INDEX.md` |
| [metrics/raw/](metrics/raw/) | 跨方案汇总 `summary.json` + `ranking.json` |
| [papers/](papers/) | 背景论文 |

维护规则与评测契约见根目录 [AGENTS.md](../AGENTS.md)。
