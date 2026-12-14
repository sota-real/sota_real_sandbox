"""统计、隔离评分与排名。"""

from __future__ import annotations

import statistics

from .schema import ISOLATION_WEIGHTS, METRIC_SCHEMA


def summarize(values: list[float]) -> dict:
    if not values:
        return {}
    return {
        "n": len(values),
        "min": round(min(values), 6),
        "median": round(statistics.median(values), 6),
        "mean": round(statistics.fmean(values), 6),
        "max": round(max(values), 6),
    }


def ms(seconds: float | None) -> float | None:
    return None if seconds is None else round(seconds * 1000, 3)


def isolation_score(signals: dict) -> tuple[float, list[dict]]:
    """按固定权重把布尔信号折算成 0–100 分；未知信号记 0 分。"""
    breakdown: list[dict] = []
    score = 0.0
    for key, (weight, label) in ISOLATION_WEIGHTS.items():
        value = signals.get(key)
        ok = value is True
        points = weight if ok else 0.0
        score += points
        breakdown.append(
            {
                "signal": key,
                "label": label,
                "value": value,
                "weight": weight,
                "points": points,
            }
        )
    return round(score, 1), breakdown


def direction(metric: str) -> str:
    return METRIC_SCHEMA.get(metric, {}).get("direction", "none")


def ranking(methods: dict[str, dict], metrics: list[str] | None = None) -> dict[str, list[str]]:
    """对每个有方向的指标给出「从好到差」的方案顺序。缺失值排最后。"""
    names = list(methods)
    keys = metrics or [key for key, meta in METRIC_SCHEMA.items() if meta["direction"] != "none"]
    result: dict[str, list[str]] = {}
    for key in keys:
        if direction(key) == "none":
            continue
        present = [name for name in names if isinstance(methods[name].get(key), (int, float))]
        missing = [name for name in names if name not in present]
        reverse = direction(key) == "up"
        ordered = sorted(present, key=lambda name: methods[name][key], reverse=reverse)
        result[key] = ordered + missing
    return result
