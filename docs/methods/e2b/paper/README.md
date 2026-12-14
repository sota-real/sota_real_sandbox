# E2B · 上游资料

| 资料 | 链接 | 许可 |
|---|---|---|
| 官网 / 文档 | <https://e2b.dev/> · <https://e2b.dev/docs> | — |
| 代码 | <https://github.com/e2b-dev/e2b> | Apache-2.0 |
| Python SDK | <https://github.com/e2b-dev/e2b/tree/main/packages/python-sdk> | Apache-2.0 |
| 微虚机 | <https://github.com/firecracker-microvm/firecracker> | Apache-2.0 |

- 本项目使用 `e2b==2.64.0`，连接自建 embed 栈（API / envd proxy 端口见本地配置）。
- 参考 demo（未随仓库分发）在服务宿主机上运行，不含客户端 LAN RTT；
  本项目从远程客户端跑，绝对值更高，不能直接横比。
