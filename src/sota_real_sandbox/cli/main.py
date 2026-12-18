"""命令行入口。

- ``info``：路径、服务端、固定负载、已发现方案与已产出的指标；
- ``run [method ...]``：对本地配置（``config.local.env``）中的沙盒服务跑性能 + 隔离评测；
- ``report``：汇总 ``methods/*/results/metrics.json`` 到 ``docs/metrics/raw/{summary,ranking}.json``。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import traceback
from pathlib import Path

from sota_real_sandbox import __version__
from sota_real_sandbox.bench.runner import run_backend
from sota_real_sandbox.config import SERVICE_ENDPOINTS, local_config_file
from sota_real_sandbox.metrics import ranking
from sota_real_sandbox.paths import (
    data_dir,
    docs_dir,
    method_outputs_dir,
    method_results_dir,
    methods_dir,
    metrics_dir,
    repo_root,
    shared_outputs_dir,
    weights_dir,
)
from sota_real_sandbox.registry import collect_metrics as _collect_method_metrics
from sota_real_sandbox.registry import get_backend, list_methods
from sota_real_sandbox.workloads import load as load_workloads


def collect_metrics(root: Path | None = None) -> dict:
    """汇总 methods/<method>/results/metrics.json；兼容扁平指标与 MethodResult 两种格式。"""
    raw = _collect_method_metrics(root)
    methods: dict[str, object] = {}
    for name, payload in raw.items():
        if isinstance(payload, dict) and isinstance(payload.get("metrics"), dict):
            methods[name] = payload
        else:
            methods[name] = {
                "method": name,
                "dataset": "",
                "metrics": payload,
                "artifacts": {},
                "notes": "旧格式：扁平指标",
            }
    return {"version": __version__, "methods": methods}


def write_summary(root: Path | None = None) -> Path:
    summary = collect_metrics(root)
    target = metrics_dir() / "summary.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    flat = {name: item.get("metrics", {}) for name, item in summary["methods"].items()}
    rank = {"dataset": next((item.get("dataset") for item in summary["methods"].values() if item.get("dataset")), ""),
            "ranking": ranking(flat)}
    (metrics_dir() / "ranking.json").write_text(
        json.dumps(rank, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return target


def cmd_info(_: argparse.Namespace) -> int:
    print(f"sota_real_sandbox {__version__}")
    print(f"repo   : {repo_root()}")
    print(f"data   : {data_dir()}")
    print(f"methods: {methods_dir()}")
    print(f"outputs: {shared_outputs_dir()}")
    print(f"docs   : {docs_dir()}")
    print(f"weights: {weights_dir()}")
    print(f"local  : {local_config_file()}")
    for name, endpoint in SERVICE_ENDPOINTS.items():
        print(f"{name:<12}: {endpoint}")
    try:
        ws = load_workloads()
        print(f"workloads: {ws.dataset} ({len(ws.items)} 项)")
    except Exception as exc:
        print(f"workloads: 不可用（{exc}）")
    for info in list_methods():
        print(f"method: {info.name:<12} stage={info.stage} status={info.status} ({info.display_name})")
    produced = collect_metrics()["methods"]
    print(f"metrics: {', '.join(produced) if produced else '（尚未产出 metrics.json）'}")
    return 0


def cmd_report(_: argparse.Namespace) -> int:
    target = write_summary()
    print(f"wrote {target.relative_to(repo_root())}")
    print(f"wrote {(metrics_dir() / 'ranking.json').relative_to(repo_root())}")
    return 0


def _write_result(result, raw: dict) -> None:
    out = method_outputs_dir(result.method)
    out.mkdir(parents=True, exist_ok=True)
    metrics_text = json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n"
    raw_text = json.dumps(raw, ensure_ascii=False, indent=2) + "\n"
    (out / "metrics.json").write_text(metrics_text, encoding="utf-8")
    (out / "raw.json").write_text(raw_text, encoding="utf-8")
    archive = method_results_dir(result.method)
    archive.mkdir(parents=True, exist_ok=True)
    (archive / "metrics.json").write_text(metrics_text, encoding="utf-8")
    (archive / "raw.json").write_text(raw_text, encoding="utf-8")


def _write_failure(name: str, dataset: str, exc: BaseException) -> None:
    out = method_outputs_dir(name)
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "method": name,
        "dataset": dataset,
        "metrics": {},
        "artifacts": {},
        "notes": f"FAILED: {type(exc).__name__}: {exc}",
    }
    (out / "metrics.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (out / "raw.json").write_text(
        json.dumps({"method": name, "error": traceback.format_exc()}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def cmd_run(args: argparse.Namespace) -> int:
    discovered = [info.name for info in list_methods()]
    names = args.methods or discovered
    unknown = [name for name in names if name not in discovered]
    if unknown:
        print(f"未知方案：{', '.join(unknown)}；可选：{', '.join(discovered)}")
        return 2

    workloads = load_workloads()
    print(f"dataset: {workloads.dataset}（{len(workloads.items)} 项固定负载）")
    failures = 0
    for name in names:
        print(f"===== {name} =====", flush=True)
        try:
            backend = get_backend(name)
            result, raw = asyncio.run(run_backend(name, backend, workloads))
            _write_result(result, raw)
            metrics = result.metrics
            print(
                "  isolation={} score, cold={} ms, exec={} ms, teardown={} ms".format(
                    metrics.get("isolation_score", "?"),
                    metrics.get("cold_create_median_ms", "?"),
                    metrics.get("exec_median_ms", "?"),
                    metrics.get("teardown_median_ms", "?"),
                ),
                flush=True,
            )
            print(f"  saved -> methods/{name}/outputs/metrics.json", flush=True)
        except Exception as exc:
            failures += 1
            traceback.print_exc()
            _write_failure(name, workloads.dataset, exc)
            print(
                f"  FAILED {type(exc).__name__}: {exc} -> methods/{name}/outputs/metrics.json",
                flush=True,
            )
    print(f"done, failures={failures}; 下一步：sota-real-sandbox report")
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sota-real-sandbox", description="沙盒运行时 SOTA 评测 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="打印路径、服务端、固定负载、已发现方案与已产出指标")
    info.set_defaults(func=cmd_info)

    run = sub.add_parser("run", help="对沙盒服务跑性能 + 隔离评测")
    run.add_argument("methods", nargs="*", help="默认全部已发现方案")
    run.set_defaults(func=cmd_run)

    report = sub.add_parser("report", help="汇总 methods/*/results/metrics.json 到 docs/metrics/raw/")
    report.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
