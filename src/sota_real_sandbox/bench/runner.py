"""把「性能 + 隔离」原始结果折算成统一的 ``MethodResult``。"""

from __future__ import annotations

from ..config import SERVICE_ENDPOINTS
from ..methods_base import Backend
from ..metrics import isolation_score, ms
from ..types import MethodResult
from ..workloads import WorkloadSet
from . import isolation, perf


def _median(block: dict) -> float | None:
    return block.get("median") if block else None


def _min(block: dict) -> float | None:
    return block.get("min") if block else None


def _add(metrics: dict[str, float], key: str, value: float | None) -> None:
    if value is not None:
        metrics[key] = round(float(value), 3)


async def run_backend(name: str, backend: Backend, workloads: WorkloadSet) -> tuple[MethodResult, dict]:
    perf_raw = await perf.run(backend, workloads)
    iso_raw = await isolation.run(backend)

    score, breakdown = isolation_score(iso_raw["signals"])
    passed = sum(1 for item in breakdown if item["value"] is True)
    failed = len(breakdown) - passed

    metrics: dict[str, float] = {}
    _add(metrics, "cold_create_median_ms", ms(_median(perf_raw.get("cold_create_s", {}))))
    _add(metrics, "cold_create_min_ms", ms(_min(perf_raw.get("cold_create_s", {}))))
    _add(metrics, "exec_median_ms", ms(_median(perf_raw.get("exec_latency_s", {}))))
    _add(metrics, "exec_min_ms", ms(_min(perf_raw.get("exec_latency_s", {}))))
    _add(metrics, "exec_20_avg_ms", ms(perf_raw.get("exec_20_avg_s")))
    _add(metrics, "file_write_1mib_median_ms", ms(_median(perf_raw.get("file_write_s", {}))))
    _add(metrics, "file_read_1mib_median_ms", ms(_median(perf_raw.get("file_read_s", {}))))
    _add(metrics, "concurrent_create_5_ms", ms(perf_raw.get("concurrent_create_5_s")))
    _add(metrics, "teardown_median_ms", ms(_median(perf_raw.get("teardown_s", {}))))
    _add(metrics, "pool_warm_3_ms", ms(perf_raw.get("pool_warm_3_s")))
    _add(metrics, "pool_exec_median_ms", ms(_median(perf_raw.get("pool_exec_s", {}))))
    if "file_1mib_verified" in perf_raw:
        _add(metrics, "file_1mib_verified", 1 if perf_raw["file_1mib_verified"] else 0)
    if "pool_reuse_ok" in perf_raw:
        _add(metrics, "pool_reuse_ok", 1 if perf_raw["pool_reuse_ok"] else 0)

    signals = iso_raw["signals"]
    if signals.get("rootfs_readonly") is not None:
        _add(metrics, "root_writable", 0 if signals["rootfs_readonly"] else 1)
    _add(metrics, "uid", signals.get("uid"))
    _add(metrics, "visible_mem_gb", signals.get("visible_mem_gb"))
    _add(metrics, "nproc", signals.get("nproc"))
    _add(metrics, "isolation_score", score)
    _add(metrics, "isolation_passed_signals", passed)
    _add(metrics, "isolation_failed_signals", failed)

    unknown = [item["label"] for item in breakdown if item["value"] is None]
    endpoint = ", ".join(f"{key}={value}" for key, value in SERVICE_ENDPOINTS[name].items())
    note = (
        "计时为端到端（SDK/控制面 RPC），创建不含镜像拉取；"
        "隔离分 0–100，权重见 docs/io_contract.md；"
        f"服务端 {endpoint}"
    )
    if unknown:
        note += f"；未知信号：{', '.join(unknown)}"

    raw = {
        "method": name,
        "dataset": workloads.dataset,
        "perf": perf_raw,
        "isolation": iso_raw,
        "isolation_breakdown": breakdown,
    }
    result = MethodResult(
        method=name,
        dataset=workloads.dataset,
        metrics=metrics,
        artifacts={"raw": f"methods/{name}/outputs/raw.json", "metrics": f"methods/{name}/outputs/metrics.json"},
        notes=note,
    )
    return result, raw
