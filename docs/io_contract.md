# IO 契约 — 服务输入 / 统一输出 / 指标 / 隔离权重

新增方案必须遵守本文件，否则指标不可比。

## 1 统一口径（沙盒方向没有坐标系）

- **计时口径**：端到端，从客户端发起 SDK 调用到返回；包含客户端 ↔ 服务端 LAN RTT 与控制面 RPC。
- **创建耗时不含镜像拉取**；镜像已预拉取，创建只测「分配 + 启动 + 就绪」。
- **同一客户端、同一份负载、同一轮运行**内比较三个平台；不同日期 / 不同客户端 / 宿主机上跑的数字不可直接横比。
- **中位数为主**，同时保留 `min / mean / max / n` 原始统计（`methods/<method>/outputs/raw.json`）。
- **服务方案标「端到端」**，不能与纯函数 / 本地进程内调用横比。
- 沙盒内探针都用 POSIX shell + `python3`，不依赖 `ps`、`curl` 等非基础工具。

## 2 输入

| 字段 | 类型 | 说明 |
|---|---|---|
| `method` | str | `e2b` / `daytona` / `opensandbox` |
| 服务端地址 | 本地配置 | `config.local.env`（已 gitignore）或 `SOTA_REAL_SANDBOX_*` 环境变量；代码不写死 IP / 端口 |
| 凭据 | 本地配置 | `SOTA_REAL_SANDBOX_E2B_KEY`、`SOTA_REAL_SANDBOX_OSB_KEY` 等；不得入库 |
| `workloads` | JSON | `data/processed/workloads.json`（由 `data/raw/workloads.json` 校验生成） |
| `dataset` | str | 固定为 `sandbox_workloads_v1`，与 `MANIFEST.json` 一致 |

## 3 输出（统一出口）

`src/sota_real_sandbox/types.py::MethodResult`：

| 字段 | 类型 | 说明 |
|---|---|---|
| `method` | str | 方案名，与 `methods/<method>/` 目录名一致 |
| `dataset` | str | 固定负载集名 |
| `metrics` | dict[str, float] | 统一指标，键名见 §5 |
| `artifacts` | dict[str, str] | 产物路径（相对仓库根） |
| `notes` | str | 计时口径 / 服务端 / 失败或未知信号说明 |

`methods/<method>/outputs/raw.json` 额外保存：

- `perf`：每个 workload 的 `n / min / median / mean / max` 与池化标记序列；
- `isolation`：每个探针的命令、观测值、结论，以及 `signals` 布尔值；
- `isolation_breakdown`：每个隔离信号的权重、得分与是否通过。

## 4 产物路径

```
methods/<method>/
├── method.json           # 元数据（name / display_name / stage / status / license / paper / adapter）
├── adapter.py            # Backend / SandboxHandle 适配器（导出 BACKEND = ...Backend）
├── README.md             # 方法报告
├── paper/                # 上游链接 / 版本 / 许可
├── results/              # metrics.json + raw.json 归档 + README（入库，report 的唯一输入）
├── data/                 # 输入与产物说明
├── outputs/              # 运行产物（gitignore）
│   ├── metrics.json      # MethodResult（统一指标 + notes）
│   └── raw.json          # 性能原始统计 + 隔离探针明细
└── weights/              # 方案专属权重（gitignore，可选）
docs/metrics/raw/
├── summary.json          # 跨方案汇总（report 读 methods/*/results/metrics.json）
└── ranking.json          # 每个有方向指标的排序
docs/figures/             # compare_*.svg
```

- 方案运行产物禁止写到根 `outputs/`（根 `outputs/` 仅放跨方案共享缓存）。
- 删除方案 = 删除 `methods/<name>/` + 重跑 `report`；无需清理其他目录。

## 5 指标字段

| 字段 | 方向 | 单位 | 说明 |
|---|---|---|---|
| `isolation_score` | ↑ | 分 | 主指标，9 个隔离信号按 §6 权重折算 |
| `cold_create_median_ms` | ↓ | ms | 创建后立即销毁，3 次中位数 |
| `cold_create_min_ms` | ↓ | ms | 同上，最小值 |
| `exec_median_ms` | ↓ | ms | 同一沙箱 7 次执行中位数 |
| `exec_min_ms` | ↓ | ms | 同上，最小值 |
| `exec_20_avg_ms` | ↓ | ms | 连续 20 次 `true` 的平均耗时 |
| `file_write_1mib_median_ms` | ↓ | ms | 1 MiB 文本写，3 轮中位数 |
| `file_read_1mib_median_ms` | ↓ | ms | 1 MiB 文本读，3 轮中位数 |
| `file_1mib_verified` | ↑ | bool | 读回长度校验是否全部通过 |
| `concurrent_create_5_ms` | ↓ | ms | 并发创建 5 个的总耗时 |
| `teardown_median_ms` | ↓ | ms | 销毁耗时 3 次中位数 |
| `pool_warm_3_ms` | ↓ | ms | 预热 3 个的总耗时 |
| `pool_exec_median_ms` | ↓ | ms | 池内 9 次执行中位数 |
| `pool_reuse_ok` | ↑ | bool | 是否复用 3 个实例且文件状态累积 |
| `root_writable` | ↓ | bool | 1=根盘可写（风险更高） |
| `uid` | — | id | 沙箱内 uid（0=root；只记录，评分由 `isolation_score` 体现） |
| `visible_mem_gb` | — | GiB | `/proc/meminfo` 可见内存 |
| `nproc` | — | 核 | 可见 CPU 核数 |
| `isolation_passed_signals` | ↑ | 个 | 通过的隔离信号数 |
| `isolation_failed_signals` | ↓ | 个 | 未通过 / 未知的隔离信号数 |

布尔指标写 `1.0 / 0.0`，便于统一 JSON 与排名。

## 6 隔离信号与权重（合计 100）

| 信号 | 权重 | 判定 |
|---|---:|---|
| `cross_sandbox_file_isolated` | 15 | B 看不到 A 写的 `/tmp/iso_marker` |
| `host_file_hidden` | 10 | 沙箱内看不到宿主机探针路径（由 `config.local.env` 指定；未配置按未知计） |
| `docker_socket_hidden` | 10 | `/var/run/docker.sock` 不存在 |
| `cross_sandbox_process_isolated` | 15 | B 扫描 `/proc` 看不到 A 的 http.server |
| `cross_sandbox_network_isolated` | 15 | B 访问不到 A 的 `127.0.0.1:18099` |
| `host_lan_unreachable` | 15 | 沙箱访问不到宿主机 LAN 服务 |
| `non_root` | 10 | uid ≠ 0 |
| `rootfs_readonly` | 5 | 在 `/` 下创建文件失败 |
| `independent_kernel` | 5 | 沙箱内核 ≠ 服务宿主机内核（宿主内核由 `config.local.env` 指定；未配置按未知计） |

**未知信号按未通过计（0 分）**，并在 `notes` 里列出；不要用猜测值补齐。

其他只记录、不计分的视图：`pid1`、`kernel`、`CapEff`、`Seccomp`、`cgroup_mem_gb`、`visible_mem_gb`、`nproc`。

## 7 新增方案的最小要求

1. 新建 `methods/<name>/`（snake_case），`method.json` 写齐必填字段；
2. 在 `methods/<name>/adapter.py` 实现 `Backend` / `SandboxHandle`（支持
   `create / exec / write_text / read_text / close`）并导出 `BACKEND = ...Backend`；`registry.py` 自动发现，不需要维护中央注册表；
3. 跑同一份 `data/processed/workloads.json`，输出 `methods/<name>/outputs/{metrics,raw}.json`，并把 `{metrics,raw}.json` 归档到 `methods/<name>/results/`；
4. 写齐 `methods/<name>/` 四件套，写清输入 / 输出 / 计时口径 / 失败模式 / 许可；
5. 更新根 `README.md` 榜单，跑 `sota-real-sandbox report` 生成 `docs/metrics/raw/{summary,ranking}.json`；
6. `pytest tests -q` 全绿、`python scripts/make_figures.py` 无 broken link。

## 8 失败记录约定

- 平台整体不可达：`methods/<method>/outputs/metrics.json` 写空 `metrics`，`notes` 以 `FAILED:` 开头，
  `raw.json` 保留 traceback；README 写「未实测」与原因（失败记录不回写 `methods/<method>/results/`，避免覆盖历史证据）。
- 单个探针失败：该信号记 `None`（0 分），其他探针继续；不要把失败样本从统计里悄悄删掉。
- 计时异常值不剔除，保留 `min / median / max`；结论以中位数与相对排序为主。
