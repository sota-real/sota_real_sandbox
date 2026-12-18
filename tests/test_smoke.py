from __future__ import annotations

import json

from sota_real_sandbox import __version__
from sota_real_sandbox.cli.main import collect_metrics, main
from sota_real_sandbox.paths import (
    data_dir,
    docs_dir,
    method_outputs_dir,
    method_results_dir,
    methods_dir,
    repo_root,
    shared_outputs_dir,
)
from sota_real_sandbox.registry import list_methods
from sota_real_sandbox.types import MethodResult


def test_version():
    assert __version__


def test_paths_point_into_repo():
    root = repo_root()
    assert (root / "README.md").is_file()
    assert data_dir().is_dir()
    assert docs_dir().is_dir()
    assert methods_dir().is_dir()
    assert shared_outputs_dir().is_dir()
    assert method_outputs_dir("demo") == methods_dir() / "demo" / "outputs"
    assert method_results_dir("demo") == methods_dir() / "demo" / "results"


def test_method_result_roundtrip():
    result = MethodResult(method="demo", dataset="tiny", metrics={"isolation_score": 90.0}, notes="smoke")
    payload = result.to_dict()
    assert payload["metrics"]["isolation_score"] == 90.0
    assert payload["notes"] == "smoke"


def _make_method(root, name: str, payload: object) -> None:
    method = root / name
    (method / "results").mkdir(parents=True)
    (method / "method.json").write_text(
        json.dumps({"name": name, "display_name": name, "status": "candidate", "license": "MIT"}),
        encoding="utf-8",
    )
    (method / "adapter.py").write_text("def run():\n    return None\n", encoding="utf-8")
    (method / "results" / "metrics.json").write_text(json.dumps(payload), encoding="utf-8")


def test_collect_metrics(tmp_path):
    payload = MethodResult(method="demo", dataset="tiny", metrics={"isolation_score": 88.0}).to_dict()
    _make_method(tmp_path, "demo", payload)
    summary = collect_metrics(tmp_path)
    assert summary["methods"]["demo"]["metrics"]["isolation_score"] == 88.0


def test_collect_metrics_legacy_flat(tmp_path):
    _make_method(tmp_path, "demo", {"isolation_score": 77.0})
    summary = collect_metrics(tmp_path)
    assert summary["methods"]["demo"]["metrics"]["isolation_score"] == 77.0


def test_cli_info(capsys):
    assert main(["info"]) == 0
    out = capsys.readouterr().out
    assert "sota_real_sandbox" in out
    for info in list_methods():
        assert info.name in out
