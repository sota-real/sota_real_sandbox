# Daytona · 上游资料

| 资料 | 链接 | 许可 |
|---|---|---|
| 官网 / 文档 | <https://www.daytona.io/> · <https://www.daytona.io/docs> | — |
| 代码 | <https://github.com/daytonaio/daytona> | Apache-2.0 |
| Python SDK | PyPI `daytona-sdk==0.187.0` | Apache-2.0 |

- 服务端 `v0.187.0`：API / Dex / toolbox proxy 端口见本地配置。
- 认证未使用 Dashboard API Key，改用 Dex 授权码流换 JWT + 组织 ID（等价 SDK `jwt_token`）。
- 参考 demo（未随仓库分发）在服务宿主机上运行，不含客户端 LAN RTT；
  本项目从远程客户端跑，绝对值更高，不能直接横比。
