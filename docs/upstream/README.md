# 上游资料与链接

集中记录各沙盒服务的**官方文档、代码、版本与许可**，以及本地参考 demo。逐方案的论文 / 资料在 `methods/<name>/paper/README.md`。

| 方案 | 服务端地址 | 版本 | 上游仓库 | 许可 | 本地资料 |
|---|---|---|---|---|---|
| E2B | 内网宿主机（api / envd proxy 端口见本地配置） | SDK `2.64.0` | <https://github.com/e2b-dev/e2b> | Apache-2.0 | [methods/e2b/paper/README.md](../../methods/e2b/paper/README.md) |
| Daytona | 内网宿主机（API / Dex / toolbox 端口见本地配置） | server `v0.187.0`，SDK `0.187.0` | <https://github.com/daytonaio/daytona> | Apache-2.0 | [methods/daytona/paper/README.md](../../methods/daytona/paper/README.md) |
| OpenSandbox | 内网宿主机（server 端口见本地配置） | server `release-1.2.1`，SDK `1.3.0` | <https://github.com/opensandbox-group/OpenSandbox> | Apache-2.0 | [methods/opensandbox/paper/README.md](../../methods/opensandbox/paper/README.md) |

> **后端形态**：截至 2026-12-11，OpenSandbox **没有 Kubernetes 后端**；本项目只评测其 server + 容器运行时
> 部署形态，不覆盖 K8s 原生调度 / 多节点编排。

## 参考 demo（未随仓库分发）

实现阶段曾用服务宿主机上的 `sandbox-bench` 参考 demo 对照适配方式与端点；该目录未随仓库分发，已删除。
本报告所有数字均来自本项目在远程客户端上的实测，不引用 demo 的数字。

**差异说明**：参考 demo 在服务宿主机上运行；本项目从远程客户端经内网访问，所有延迟包含 LAN RTT，
且把 OpenSandbox 的 domain 从 demo 的本地地址改成本地配置的服务端地址、为 Daytona 增加了
`proxy.localhost` → 服务端主机名的改写。因此绝对值不能与 demo 报告直接横比。

## 规则

1. 官方 README 如复制进来，必须**逐字**，并在顶部注明来源与日期；
2. 许可与商用限制必须在方案 `README.md` 与 `paper/README.md` 同时写明；
3. 端点、版本变化时更新本页与 `config.example.env` / `config.local.env`。

输入 / 输出 / 指标口径见 [../io_contract.md](../io_contract.md)。
