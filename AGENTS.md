# AGENTS.md — 维护手册（给下一次接手这个项目的 AI）

> **系列**：`sota_real` 系列的 **sandbox（沙盒运行时）** 方向。
>
> **这个项目是什么**：`sota_real_sandbox` 是「**在固定负载下评测沙盒服务**」的长期实验台。它不绑定任何平台，
> 目标是持续找到并维护「**当前时间点上各维度最优**」的沙盒方案：隔离、创建/执行速度、文件 IO、并发、资源、许可。
>
> **你的任务**：找到比现有基线更好的方案 → 在同一客户端、同一份负载、同一口径下实测 → 更新根 README 的
> 汇总榜单与单方案报告。不做「参考 demo / 博客数字搬运」，不写「未验证的更好」。

---

## 1 铁律

1. **所有数字必须来自本机同负载运行**（`data/processed/workloads.json`），不引用参考 demo、论文或博客指标。
2. **跑不通就写「未实测」**，并写清卡在哪（服务不可达 / 凭据 / SDK / 网络 / 镜像 / 配额）。不允许编造，
   也不允许拿另一个平台或另一台机器的数字替代。
3. **计时口径写清楚**：端到端还是纯函数？是否含预处理 / 镜像拉取？取几次、用中位数还是最小值？
   服务方案必须标「端到端」，不能与本地进程内调用横比。
4. **比较前必须先对齐**：所有方案都转成 `MethodResult`（`src/sota_real_sandbox/types.py`），
   使用同一套指标与隔离评分（`src/sota_real_sandbox/metrics/`）。
5. **不破坏已验证结论**：改代码后跑 `pytest tests -q`、`report` 与 `make_figures.py`，确认历史数字没漂；
   历史文档只修链接，不改结论。
6. **凭据合规**：key / 密码 / IP / 端口只放本地 `config.local.env`（已 gitignore）或环境变量；
   仓库里只留 `config.example.env`（占位符）。
   不要在任何报告、日志、截图里贴出密钥。
7. **不擅自改动** `docs/metrics/raw/` 与 `methods/*/results/` 里的历史证据；需要替换时在 README
   §变更记录写一行。

---

## 2 项目地图

| 路径 | 职责 |
|---|---|
| `README.md` | **汇总报告（主文档）**：结论、按维度榜单、带图对比、限制 |
| `docs/overview.md` | **项目概况**：目标 / 任务定义 / 固定负载 / 评测口径 / 复现 / 目录 |
| `docs/io_contract.md` | **契约**：输入 / 输出 / 指标字段 / 隔离权重 / 失败约定 |
| `methods/<name>/` | **每个方案一个自包含文件夹（唯一事实来源）**：`method.json + adapter.py + README.md + paper/ + results/ + data/` |
| `docs/appendix/README.md` | 附录索引：落选 / 未实测方案（方案本体仍在 `methods/<name>/`） |
| `docs/upstream/README.md` | 上游资料索引：服务端版本、上游链接、参考 demo、许可 |
| `docs/figures/` | `compare_*.svg` 对比图，`INDEX.md` 由脚本生成 |
| `docs/metrics/raw/` | `summary.json` + `ranking.json`（由 `report` 从 `methods/*/results/metrics.json` 生成） |
| `src/.../config.py` | 服务端地址、凭据、隔离探针 |
| `src/.../paths.py` | 统一路径与环境变量（含 `methods_dir()`、`method_outputs_dir()` 等） |
| `src/.../registry.py` | 方案发现：扫描 `methods/*/method.json`、按路径加载 `adapter.py` 与 `BACKEND` |
| `src/.../methods_base.py` | 共享基类：`Backend` / `SandboxHandle` / `ExecResult` |
| `src/.../types.py` | `MethodResult`：所有方案的统一出口 |
| `src/.../workloads.py` | 固定负载加载与校验 |
| `src/.../bench/` | `perf.py` 性能负载、`isolation.py` 隔离探针、`runner.py` 折算 |
| `src/.../metrics/` | 指标 schema、统计、隔离评分、排名 |
| `src/.../cli/main.py` | `sota-real-sandbox {info,run,report}` |
| `scripts/fetch_data.py` | 校验 `SOURCES.json`（当前无外部数据） |
| `scripts/build_dataset.py` | 校验 `workloads.json` → `data/processed/` |
| `scripts/make_figures.py` | 生成 SVG 对比图 + 索引 + 链接自检 |
| `data/raw/` `data/processed/` | 原始 / 构建后的固定负载（共享） |
| `config.example.env` `config.local.env` | 配置模板（入库）/ 本地真实凭据（gitignore，根目录共享） |
| `outputs/` `weights/` `third_party/` | 跨方案共享缓存 / 权重 / 第三方源码（均不入库） |

---

## 3 五步工作流

### 第 1 步：负载

1. 需要新负载时，改 `data/raw/workloads.json`，在 `KINDS` 支持的类型内加参数；
2. 跑 `python scripts/build_dataset.py`，确认 `data/processed/MANIFEST.json` 有逐项记录；
3. 固定负载必须**可复现、确定性、无外部依赖**；不要引入需要联网下载的大数据集；
4. 如果确实引入外部数据，按 `data/raw/SOURCES.json` 记录 `url / bytes / sha256 / license`，并跑
   `python scripts/fetch_data.py --check`。

### 第 2 步：方案

1. 新建 `methods/<name>/`（`<name>` 必须 snake_case，与 `method.json.name` 一致），写 `method.json`；
2. 在 `methods/<name>/adapter.py` 实现 `Backend` / `SandboxHandle`（继承 `sota_real_sandbox.methods_base`）：
   `create / exec / write_text / read_text / close`，并导出 `BACKEND = <Backend 子类>`；
3. 服务端差异（代理地址、认证、镜像）放在适配器或 `config.py`，不要散落在 bench 代码里；
4. `registry.py` 自动发现，无需在中央注册表登记；
5. 复现命令写进该方案 `methods/<name>/README.md`。

### 第 3 步：指标

1. 所有方案用**同一套** `bench/perf.py` + `bench/isolation.py`；
2. 原始统计写 `methods/<method>/outputs/raw.json`，统一指标写 `methods/<method>/outputs/metrics.json`；
3. 归档到 `methods/<name>/results/{metrics,raw}.json`（`run` 会自动写入，入库）；
4. 跑 `sota-real-sandbox report` 从 `methods/*/results/metrics.json` 生成 `docs/metrics/raw/{summary,ranking}.json`。

### 第 4 步：图

1. `python scripts/make_figures.py` 会从 `summary.json` 生成：
   - `compare_latency_ms.svg`：冷创建 / 执行 / 销毁 / 池内执行；
   - `compare_scale_ms.svg`：并发创建 / 池预热 / 1 MiB 读写；
   - `compare_isolation_score.svg`：隔离评分；
2. 方案顺序（E2B → Daytona → OpenSandbox）与配色在所有图里保持一致；
3. 图注写清「每个面板是什么、越低/越高越好」，不要只写文件名。

### 第 5 步：报告

1. 根 `README.md` = 汇总报告：结论、按用途分档、环境与方法、性能、隔离、分析、限制；
2. `docs/overview.md` = 项目概况；
3. 每个方案 `methods/<name>/README.md` 写：定位 / 方法 / 实测 / 优缺点 / 适用 / 复现 / 已知问题；
4. 更新 `docs/README.md`、`docs/upstream/README.md` 与 `docs/metrics/raw/README.md` 的索引。

---

## 4 目录与命名契约（强制）

### 4.1 方案文件夹 = 唯一事实来源

```
methods/<name>/
├── method.json      # 元数据（name / display_name / stage / status / license / paper / adapter）
├── adapter.py       # Backend 适配器（导出 BACKEND = ...Backend）
├── README.md        # 定位 / 方法 / 实测 / 优缺点 / 适用 / 复现 / 已知问题
├── paper/           # 上游链接、版本、许可（不要求 PDF）
├── results/         # metrics.json + raw.json + README（入库，report 的唯一输入）
├── data/            # README（输入 + outputs 产物路径）
├── outputs/         # 运行产物（.gitignore，paths.method_outputs_dir 自动建）
└── weights/         # 方案专属权重（.gitignore，可选，paths.method_weights_dir）
```

- **命名**：目录名与 `method.json.name` 一致，必须匹配 `^[a-z][a-z0-9_]*$`（snake_case）。
- **`method.json` 字段**：
  - 必填：`name`（= 目录名）、`display_name`、`status`（`leaderboard` | `candidate` | `appendix`）、`license`；
  - 可选：`stage`（默认 `main`）、`paper`（相对路径）、`adapter`（默认 `adapter.py`）。
- **落选 / 未实测**：不另建目录，直接用 `status: "appendix"` 并保留完整 `methods/<name>/`。
- **共享 vs 专属**：共享 `data/` / `docs/` / `scripts/` / `src/` 公共代码；方案专属的代码 / 文档 / 论文 / 指标归档 / 产物 / 权重全部在 `methods/<name>/`；
  方案专属运行产物禁止写到根 `outputs/`（根 `outputs/` 仅放跨方案共享缓存）。
- **删除方案**：删掉 `methods/<name>/` → 重跑 `report` → 删根 README 榜单行；无其他位置需要清理。

### 4.2 图表命名

| 前缀 | 含义 |
|---|---|
| `compare_latency_ms` | 创建 / 执行 / 销毁 / 池内执行延迟 |
| `compare_scale_ms` | 并发、池预热、1 MiB 文件 IO |
| `compare_isolation_score` | 隔离强度评分 |

### 4.3 指标命名

- 用 `snake_case`，带单位后缀：`cold_create_median_ms`、`exec_20_avg_ms`、`visible_mem_gb`；
- 方向（越大越好 / 越小越好 / 只记录）写在 `docs/io_contract.md` §5，不要靠猜；
- 布尔指标写 `1.0 / 0.0`。

---

## 5 接入一个新方案的 checklist

- [ ] 读官方 README / 文档，确认服务端地址、认证、镜像、许可；
- [ ] 新建 `methods/<name>/`（snake_case），写齐 `method.json`；
- [ ] 在 `methods/<name>/adapter.py` 实现 `Backend` / `SandboxHandle` 并导出 `BACKEND`；
- [ ] 用同一份 `workloads.json` 跑全量，写 `methods/<name>/outputs/{metrics,raw}.json`，归档到 `methods/<name>/results/{metrics,raw}.json`；
- [ ] 写齐 `methods/<name>/{README.md, paper/, results/, data/}`；
- [ ] 更新根 `README.md` 榜单与按用途分档；
- [ ] 更新 `docs/README.md`、`docs/upstream/README.md` 与 `docs/metrics/raw/README.md`；
- [ ] `pytest tests -q` 全绿、`report` 生成 `summary.json` 与 `ranking.json`；
- [ ] `python scripts/make_figures.py` 无 broken link；
- [ ] 确认没有密钥、`config.local.env` 进入待提交列表。

---

## 6 评测契约（判定「更好」的唯一标准）

每次实验必须报全：

| 维度 | 指标 | 备注 |
|---|---|---|
| 隔离 | `isolation_score` + 9 个信号明细 | 主指标；未知信号按未通过计 |
| 速度 | 冷创建 / 单次执行 / 20 次平均 / 销毁 / 池内执行 | 端到端，注明是否含镜像拉取 |
| 文件 IO | 1 MiB 写 / 读中位数 + 校验 | 注明传输路径 |
| 并发 | 并发创建 5 个总耗时 | 只测到 5 个，写清局限 |
| 资源 | 可见内存 / nproc / cgroup / 根盘 | 服务方案必须报 |
| 覆盖 | 支持哪些操作 / 输入 | 写清本负载的局限 |
| 失败模式 | 哪个探针失败 / 哪个平台不可达 | 写具体命令与现象 |
| 许可 | SDK / 服务 / 镜像 | 商用限制必须写 |

**判定规则**：新方案要「更好」，必须满足

1. 至少一个维度**显著优势**：隔离分 +10，或延迟快 ≥ 2×，或覆盖了此前不支持的输入类型；
2. 其他维度**不回退 > 10%**；
3. 在全部固定负载上都成立（不能只在一个负载上成立）。

不满足的方案只能写进「特定场景备选」，不能进 README §0 榜单。

---

## 7 常见坑

| 坑 | 说明 |
|---|---|
| 拿参考 demo 的数字当真 | 参考 demo 在服务宿主机上跑；本项目从远程客户端跑，包含 LAN RTT |
| 把 `localhost` 当服务端 | Daytona 返回 `proxy.localhost:30011`，远程客户端必须改写为服务端主机 |
| 只报一个指标 | 隔离强但慢 10 倍，不能叫「更好」；按用途分档 |
| 计时口径混用 | 创建含镜像拉取 / 不含镜像拉取不能混；端到端不能与本地函数横比 |
| 镜像不同 | E2B base / Daytona python / OpenSandbox python:3.12-slim，文件 IO 受工具链影响 |
| 把 OpenSandbox 当 K8s 后端 | 截至 2026-12-11 OpenSandbox 没有 Kubernetes 后端，只覆盖 server + 容器运行时 |
| 未知信号当通过 | 探针失败一律按 0 分，并在 `notes` 写明 |
| 方案产物写到根 outputs/ | 必须用 `paths.method_outputs_dir(name)`；根 `outputs/` 只放共享缓存 |
| 方案名带 `-` / `.` | 目录名与 `method.json.name` 必须 snake_case（`^[a-z][a-z0-9_]*$`） |
| 密钥入库 | 只放 `config.local.env`；`config.example.env` 只留占位符 |
| 图断链 | 移动文档后跑 `scripts/make_figures.py` 自检 |
| 擅自改历史 | 旧结论只修链接，不改数字；新结论另起一行 |

---

## 8 交付物 checklist（一轮实验结束）

- [ ] `README.md`：结论、按用途分档、环境、性能、隔离、分析、复现、限制
- [ ] `docs/overview.md`：目标 / 固定负载 / 评测口径 / 复现 / 目录
- [ ] `docs/io_contract.md`：输入 / 输出 / 指标字段 / 隔离权重
- [ ] `methods/<name>/`：`method.json + adapter.py + README.md + paper/ + results/ + data/` 齐全
- [ ] `docs/metrics/raw/{summary,ranking}.json` 与 README 数字一致
- [ ] `docs/figures/`：三张对比图，README 已引用
- [ ] `pytest tests -q` 全绿；`python scripts/make_figures.py` 无 broken link
- [ ] 没有 `config.local.env`、密钥进入待提交列表（`methods/*/outputs/` 与 `methods/*/weights/` 已忽略）
