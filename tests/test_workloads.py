from __future__ import annotations

import pytest

from sota_real_sandbox.workloads import load, parse


def test_repo_workloads_load():
    ws = load()
    assert ws.dataset == "sandbox_workloads_v1"
    kinds = {item.kind for item in ws.items}
    assert {"cold_create", "exec_latency", "file_io", "pool"} <= kinds


def test_defaults_applied():
    ws = parse({"dataset": "x", "items": [{"id": "c", "kind": "cold_create"}]})
    assert ws.require("cold_create").params["repeats"] == 3


def test_unknown_kind_rejected():
    with pytest.raises(ValueError, match="未知 kind"):
        parse({"dataset": "x", "items": [{"id": "c", "kind": "nope"}]})


def test_duplicate_kind_rejected():
    with pytest.raises(ValueError, match="同一 kind"):
        parse({"dataset": "x", "items": [{"id": "a", "kind": "teardown"}, {"id": "b", "kind": "teardown"}]})


def test_negative_param_rejected():
    with pytest.raises(ValueError, match="正整数"):
        parse({"dataset": "x", "items": [{"id": "c", "kind": "cold_create", "repeats": 0}]})
