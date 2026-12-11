"""Unit tests for replication orchestration and interval calculations."""
import pytest

from src import experiments
from src.config import SimulationConfig
from src.contracts import STAGES


def test_known_student_t_interval():
    result = experiments.confidence_interval([1, 2, 3, 4, 5])
    assert result["mean"] == pytest.approx(3)
    assert result["half_width"] == pytest.approx(1.963243, rel=1e-5)
    assert result["lower"] == pytest.approx(1.036757, rel=1e-5)
    assert result["upper"] == pytest.approx(4.963243, rel=1e-5)


def test_missing_observations_and_small_sample():
    result = experiments.confidence_interval([None, float("nan"), 5])
    assert result["n"] == 1
    assert result["excluded"] == 2
    assert result["mean"] == 5
    assert result["half_width"] is None


def test_constant_sample():
    result = experiments.confidence_interval([2, 2, 2])
    assert result["lower"] == result["upper"] == 2


def test_invalid_confidence():
    with pytest.raises(ValueError):
        experiments.confidence_interval([1, 2], 1)


def test_distinct_seeds_and_summary_contract(monkeypatch):
    calls = []

    def fake_run(config, seed):
        calls.append(seed)
        return seed

    def fake_summary(seed):
        return {"mean_wait_by_stage": dict.fromkeys(STAGES, float(seed))}

    monkeypatch.setattr(experiments, "run_simulation", fake_run)
    monkeypatch.setattr(experiments, "summarize", fake_summary)
    runs = experiments.run_replications(SimulationConfig(), [1, 2, 3])
    assert calls == [1, 2, 3]
    assert [run["seed"] for run in runs] == calls
    intervals = experiments.queue_confidence_intervals(runs)
    assert set(intervals) == set(STAGES)
    assert all(item["mean"] == 2 for item in intervals.values())
    with pytest.raises(ValueError):
        experiments.run_replications(SimulationConfig(), [1, 1])
