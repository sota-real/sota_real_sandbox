"""命令行入口：``sota-real-sandbox {info,run,report}``。

- ``info``：路径、服务端、固定负载与已产出的方案；
- ``run [method ...]``：对本地配置（``config.local.env``）中的沙盒服务跑性能 + 隔离评测；
- ``report``：汇总 ``outputs/*/metrics.json`` 到 ``docs/metrics/raw/{summary,ranking}.json``。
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
from sota_real_sandbox.methods import BACKENDS, ORDER, get_backend
from sota_real_sandbox.metrics import ranking
from sota_real_sandbox.paths import (
    data_dir,
    docs_dir,
    metrics_dir,
    outputs_dir,
    repo_root,
    weights_dir,
)
from sota_real_sandbox.workloads import load as load_workloads


def collect_metrics(outputs: Path | None = None) -> dict:
    """汇总 outputs/<method>/metrics.json；兼容扁平指标与 MethodResult 两种格式。"""
    root = outputs or outputs_dir()
    methods: dict[str, object] = {}
    if root.is_dir():
        for child in sorted(root.iterdir()):
            metrics_file = child / "metrics.json"
            if not (child.is_dir() and metrics_file.is_file()):
                continue
            payload = json.loads(metrics_file.read_text(encoding="utf-8"))
            if isinstance(payload.get("metrics"), dict):
                methods[child.name] = payload
            else:
                methods[child.name] = {
                    "method": child.name,
                    "dataset": "",
                    "metrics": payload,
                    "artifacts": {},
                    "notes": "旧格式：扁平指标",
                }
    return {"version": __version__, "methods": methods}


def write_summary(outputs: Path | None = None) -> Path:
    summary = collect_metrics(outputs)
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
    print(f"outputs: {outputs_dir()}")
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
    methods = collect_metrics()["methods"]
    print(f"methods: {', '.join(methods) if methods else '（尚未产出 metrics.json）'}")
    return 0


def cmd_report(_: argparse.Namespace) -> int:
    target = write_summary()
    print(f"wrote {target.relative_to(repo_root())}")
    print(f"wrote {(metrics_dir() / 'ranking.json').relative_to(repo_root())}")
    return 0


def _write_result(result, raw: dict) -> None:
    out = outputs_dir() / result.method
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out / "raw.json").write_text(json.dumps(raw, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _write_failure(name: str, dataset: str, exc: BaseException) -> None:
    out = outputs_dir() / name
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
    names = args.methods or list(ORDER)
    unknown = [name for name in names if name not in BACKENDS]
    if unknown:
        print(f"未知方案：{', '.join(unknown)}；可选：{', '.join(BACKENDS)}")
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
            print(f"  saved -> outputs/{name}/metrics.json", flush=True)
        except Exception as exc:
            failures += 1
            traceback.print_exc()
            _write_failure(name, workloads.dataset, exc)
            print(f"  FAILED {type(exc).__name__}: {exc} -> outputs/{name}/metrics.json", flush=True)
    print(f"done, failures={failures}; 下一步：sota-real-sandbox report")
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sota-real-sandbox", description="沙盒运行时 SOTA 评测 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    info = sub.add_parser("info", help="打印路径、服务端、固定负载与已产出方案")
    info.set_defaults(func=cmd_info)

    run = sub.add_parser("run", help="对沙盒服务跑性能 + 隔离评测")
    run.add_argument("methods", nargs="*", help=f"默认全部：{' '.join(ORDER)}")
    run.set_defaults(func=cmd_run)

    report = sub.add_parser("report", help="汇总 outputs/*/metrics.json 到 docs/metrics/raw/")
    report.set_defaults(func=cmd_report)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
