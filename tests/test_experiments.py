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


def make_summary(value):
    """Synthetic test fixture, not a real simulation result."""
    return {
        "mean_wait_by_stage": dict.fromkeys(STAGES, value),
        "mean_queue_by_stage": dict.fromkeys(STAGES, value),
        "utilization_by_stage": dict.fromkeys(STAGES, 0.5),
        "mean_system_time": value,
        "mean_number_in_system": value,
        "rejection_rate": 0.05,
        "mean_system_time_by_outcome": {
            "direct_pass": value, "retest_pass": value, "rejected": None
        },
    }


def test_pilot_sizing_and_undefined_stage():
    runs = [make_summary(v) for v in (1, 2, 3, 4, 5)]
    plan = experiments.estimate_replication_count(runs)
    assert plan["required_runs"] == 20
    assert all(n == 20 for n in plan["required_by_stage"].values())
    for run in runs:
        run["mean_wait_by_stage"]["adjustment"] = None
    plan = experiments.estimate_replication_count(runs)
    assert plan["required_runs"] is None
    assert plan["required_by_stage"]["adjustment"] is None


def test_precision_study_separate_samples_and_cap(monkeypatch):
    calls = []

    def fake_replications(config, seeds):
        calls.append(seeds)
        return [make_summary(float(i)) for i in range(len(seeds))]

    monkeypatch.setattr(experiments, "run_replications", fake_replications)
    result = experiments.run_precision_study(
        SimulationConfig(), pilot_n=5, beta=0.1, max_final_runs=10
    )
    assert len(calls[0]) == 5
    assert len(calls[1]) == 10
    assert not set(calls[0]) & set(calls[1])
    assert result["cap_limited"]
    assert not result["all_precision_met"]


def test_precision_study_constant_sample(monkeypatch):
    monkeypatch.setattr(experiments, "run_replications",
                        lambda config, seeds: [make_summary(2.0) for _ in seeds])
    result = experiments.run_precision_study(SimulationConfig(), pilot_n=5)
    assert result["final_n"] == 5
    assert result["all_precision_met"]


def test_invalid_precision_parameters():
    with pytest.raises(ValueError):
        experiments.run_precision_study(SimulationConfig(), pilot_n=1)
    with pytest.raises(ValueError):
        experiments.estimate_replication_count([make_summary(1), make_summary(2)], beta=0)


def test_scenario_configs_only_change_intended_factors():
    from dataclasses import asdict
    configs = experiments.scenario_configs()
    base = asdict(configs["baseline"])
    expected = {
        "emissions_1": {"emissions_lanes": 1},
        "emissions_3": {"emissions_lanes": 3},
        "mechanics_2": {"mechanics": 2},
        "preinspection": {"emissions_failure": 0.075, "brake_failure": 0.05},
    }
    assert set(configs) == {"baseline", *expected}
    for name, changes in expected.items():
        assert asdict(configs[name]) == {**base, **changes}


def test_scenario_comparison_seed_disjointness(monkeypatch):
    seeds_seen = []

    def fake_replications(config, seeds):
        seeds_seen.extend(seeds)
        return [make_summary(float(i)) for i in range(len(seeds))]

    monkeypatch.setattr(experiments, "run_replications", fake_replications)
    results = experiments.run_scenarios(replications=5)
    assert len(results) == 5
    assert len(seeds_seen) == len(set(seeds_seen)) == 25
    assert results["baseline"]["summary"]["mean_system_time"] == 2
    assert results["baseline"]["summary"]["mean_system_time_by_outcome"]["rejected"] is None
    assert results["preinspection"]["queue_intervals"]["registration"]["n"] == 5
