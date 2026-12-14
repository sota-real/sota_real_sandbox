# OpenSandbox · 上游资料

| 资料 | 链接 | 许可 |
|---|---|---|
| 官网 / 文档 | <https://open-sandbox.ai> | — |
| 代码 | <https://github.com/opensandbox-group/OpenSandbox> | Apache-2.0 |
| Python SDK | PyPI `opensandbox==1.3.0` | Apache-2.0 |

- 服务端 `release-1.2.1`，地址 / 端口见本地 `config.local.env`。
- 参考 demo（未随仓库分发）在服务宿主机上运行，不含客户端 LAN RTT；
  本项目从远程客户端跑，绝对值更高，不能直接横比。
- 官方默认配置为 root + 可写根盘 + Docker 默认 capabilities；上生产前需要加固。
- 截至 2026-12-11，OpenSandbox **没有 Kubernetes 后端**；本项目只覆盖 server + 容器运行时部署形态。
