"""固定评测负载（本项目里的「数据集」）。

沙盒方向没有外部数据集：评测集就是一份**固定、可复现的负载清单**，
定义在 ``data/raw/workloads.json``，经 ``scripts/build_dataset.py`` 校验后
写入 ``data/processed/MANIFEST.json``。所有平台跑同一份清单。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .paths import processed_dir, raw_dir

KINDS = {
    "cold_create": {"repeats": 3},
    "exec_latency": {"command": "python3 -c 'print(1)'", "repeats": 7},
    "exec_throughput": {"command": "true", "repeats": 20},
    "file_io": {"bytes": 1024 * 1024, "rounds": 3},
    "concurrent_create": {"n": 5},
    "teardown": {"repeats": 3},
    "pool": {"size": 3, "rounds": 9},
}


@dataclass(frozen=True)
class Workload:
    id: str
    kind: str
    params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class WorkloadSet:
    dataset: str
    items: tuple[Workload, ...]

    def get(self, kind: str) -> Workload | None:
        for item in self.items:
            if item.kind == kind:
                return item
        return None

    def require(self, kind: str) -> Workload:
        item = self.get(kind)
        if item is None:
            raise ValueError(f"负载清单缺少 kind={kind}")
        return item


def _validate_item(index: int, raw: dict) -> Workload:
    if not isinstance(raw, dict):
        raise ValueError(f"items[{index}] 必须是对象")
    wid = raw.get("id")
    kind = raw.get("kind")
    if not isinstance(wid, str) or not wid:
        raise ValueError(f"items[{index}] 缺少 id")
    if kind not in KINDS:
        raise ValueError(f"items[{index}] 未知 kind={kind!r}，可选：{sorted(KINDS)}")
    params = {key: raw[key] for key in raw if key not in {"id", "kind"}}
    merged = {**KINDS[kind], **params}
    if kind in {"exec_latency", "exec_throughput"} and not merged.get("command"):
        raise ValueError(f"items[{index}] ({kind}) 需要 command")
    for key in merged:
        if key in {"command", "note"}:
            continue
        if not isinstance(merged[key], int) or merged[key] <= 0:
            raise ValueError(f"items[{index}] ({kind}) 参数 {key} 必须是正整数")
    return Workload(id=wid, kind=kind, params=merged)


def parse(payload: dict) -> WorkloadSet:
    dataset = payload.get("dataset")
    if not isinstance(dataset, str) or not dataset:
        raise ValueError("workloads.json 缺少 dataset")
    items = payload.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("workloads.json 的 items 必须是非空数组")
    workloads = tuple(_validate_item(i, item) for i, item in enumerate(items))
    kinds = [item.kind for item in workloads]
    if len(kinds) != len(set(kinds)):
        raise ValueError(f"同一 kind 只能出现一次：{kinds}")
    return WorkloadSet(dataset=dataset, items=workloads)


def load(path: Path | None = None) -> WorkloadSet:
    """优先读 processed（构建产物），缺失时退回 raw。"""
    if path is not None:
        target = path
    else:
        target = processed_dir() / "workloads.json"
        if not target.is_file():
            target = raw_dir() / "workloads.json"
    if not target.is_file():
        raise FileNotFoundError(f"找不到 {target}；请先填写固定负载清单")
    return parse(json.loads(target.read_text(encoding="utf-8")))
