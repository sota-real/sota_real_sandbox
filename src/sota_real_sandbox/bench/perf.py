"""性能负载：创建、执行、文件 IO、并发、销毁、沙箱池。

所有平台跑同一份 workload 清单（见 ``data/raw/workloads.json``），
计时均为**端到端**（包含 SDK / 服务端控制面往返）。
"""

from __future__ import annotations

import asyncio
import time

from ..methods.base import Backend, SandboxHandle
from ..metrics import summarize
from ..workloads import WorkloadSet

POOL_MARKER = "/tmp/sota_pool_marker"


async def _close_all(handles: list[SandboxHandle]) -> None:
    await asyncio.gather(*(h.close() for h in handles), return_exceptions=True)


async def run(backend: Backend, workloads: WorkloadSet) -> dict:
    r: dict = {"platform": backend.label, "image": backend.image, "dataset": workloads.dataset}

    cold = workloads.get("cold_create")
    if cold:
        samples = []
        for _ in range(cold.params["repeats"]):
            t0 = time.perf_counter()
            h = await backend.create()
            samples.append(time.perf_counter() - t0)
            await h.close()
        r["cold_create_s"] = summarize(samples)

    exec_latency = workloads.get("exec_latency")
    file_io = workloads.get("file_io")
    throughput = workloads.get("exec_throughput")
    h = await backend.create()
    try:
        if exec_latency:
            samples = []
            for _ in range(exec_latency.params["repeats"]):
                res = await h.exec(exec_latency.params["command"])
                samples.append(res.seconds)
            r["exec_latency_s"] = summarize(samples)

        if file_io:
            payload = "x" * file_io.params["bytes"]
            writes, reads, verified = [], [], []
            for i in range(file_io.params["rounds"]):
                path = f"/tmp/sota_bench_io_{i}.txt"
                t0 = time.perf_counter()
                await h.write_text(path, payload)
                writes.append(time.perf_counter() - t0)
                t0 = time.perf_counter()
                data = await h.read_text(path)
                reads.append(time.perf_counter() - t0)
                verified.append(len(data) == len(payload))
            r["file_write_s"] = summarize(writes)
            r["file_read_s"] = summarize(reads)
            r["file_1mib_verified"] = all(verified)

        if throughput:
            n = throughput.params["repeats"]
            t0 = time.perf_counter()
            for _ in range(n):
                await h.exec(throughput.params["command"])
            total = time.perf_counter() - t0
            r["exec_20_total_s"] = round(total, 6)
            r["exec_20_avg_s"] = round(total / n, 6)
    finally:
        await h.close()

    concurrent = workloads.get("concurrent_create")
    if concurrent:
        n = concurrent.params["n"]
        t0 = time.perf_counter()
        created = await asyncio.gather(*(backend.create() for _ in range(n)), return_exceptions=True)
        r["concurrent_create_5_s"] = round(time.perf_counter() - t0, 6)
        handles = [x for x in created if isinstance(x, SandboxHandle)]
        await _close_all(handles)
        errors = [x for x in created if isinstance(x, BaseException)]
        if errors:
            raise errors[0]

    teardown = workloads.get("teardown")
    if teardown:
        samples = []
        for _ in range(teardown.params["repeats"]):
            h = await backend.create()
            t0 = time.perf_counter()
            await h.close()
            samples.append(time.perf_counter() - t0)
        r["teardown_s"] = summarize(samples)

    pool_wl = workloads.get("pool")
    if pool_wl:
        size, rounds = pool_wl.params["size"], pool_wl.params["rounds"]
        t0 = time.perf_counter()
        created = await asyncio.gather(*(backend.create() for _ in range(size)), return_exceptions=True)
        r["pool_warm_3_s"] = round(time.perf_counter() - t0, 6)
        pool = [x for x in created if isinstance(x, SandboxHandle)]
        errors = [x for x in created if isinstance(x, BaseException)]
        if errors:
            await _close_all(pool)
            raise errors[0]

        r["pool_ids"] = [x.id for x in pool]
        acquires, samples, markers = [], [], []
        try:
            for i in range(rounds):
                t0 = time.perf_counter()
                h = pool.pop(0)
                acquires.append(time.perf_counter() - t0)
                res = await h.exec(f"echo {i} >> {POOL_MARKER}; wc -l < {POOL_MARKER}")
                samples.append(res.seconds)
                try:
                    markers.append(int(res.stdout.strip().splitlines()[-1]))
                except (ValueError, IndexError):
                    markers.append(-1)
                pool.append(h)
        finally:
            await _close_all(pool)

        r["pool_acquire_s"] = summarize(acquires)
        r["pool_exec_s"] = summarize(samples)
        r["pool_marker_counts"] = markers
        r["pool_reuse_ok"] = len(set(r["pool_ids"])) == size and max(markers or [0]) == size

    return r
