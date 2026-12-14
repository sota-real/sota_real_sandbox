from __future__ import annotations

from sota_real_sandbox.metrics import ISOLATION_WEIGHTS, isolation_score, ranking, summarize


def test_summarize():
    stats = summarize([1.0, 2.0, 3.0])
    assert stats["n"] == 3
    assert stats["median"] == 2.0
    assert stats["min"] == 1.0


def test_isolation_score_full_marks():
    score, breakdown = isolation_score({key: True for key in ISOLATION_WEIGHTS})
    assert score == 100.0
    assert len(breakdown) == len(ISOLATION_WEIGHTS)


def test_isolation_score_unknown_counts_as_zero():
    score, _ = isolation_score({key: None for key in ISOLATION_WEIGHTS})
    assert score == 0.0


def test_ranking_respects_direction():
    methods = {
        "a": {"isolation_score": 90.0, "exec_median_ms": 30.0},
        "b": {"isolation_score": 70.0, "exec_median_ms": 5.0},
    }
    result = ranking(methods, ["isolation_score", "exec_median_ms"])
    assert result["isolation_score"][0] == "a"
    assert result["exec_median_ms"][0] == "b"
