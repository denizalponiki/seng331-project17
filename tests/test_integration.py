import pytest
from src.config import SimulationConfig
from src.contracts import STAGES
from src.simulation import run_simulation
from src.metrics import summarize
from src.visualization import create_baseline_tables
from src.experiments import run_replications, queue_confidence_intervals, run_scenarios, run_precision_study

def test_real_modules_end_to_end():
    cfg = SimulationConfig()
    result = run_simulation(cfg, 42)
    s = summarize(result)
    assert s["arrivals"] == len(result.vehicles)
    assert set(s["mean_wait_by_stage"]) == set(STAGES)
    for stage in STAGES:
        visits = [v for v in result.visits if v.stage == stage]
        assert s["mean_queue_by_stage"][stage] == pytest.approx(sum(v.started_at-v.queued_at for v in visits)/result.observation_end)
        assert s["utilization_by_stage"][stage] == pytest.approx(sum(v.ended_at-v.started_at for v in visits)/(result.observation_end*result.capacities[stage]))
    assert s["mean_number_in_system"] == pytest.approx(sum(v.departed_at-v.arrived_at for v in result.vehicles)/result.observation_end)
    assert len(create_baseline_tables(s)[0]) == 4
    runs = run_replications(cfg, [101,102,103])
    assert set(queue_confidence_intervals(runs)) == set(STAGES)
    assert len(run_scenarios(cfg, replications=3)) == 5
    p = run_precision_study(cfg, pilot_n=3, max_final_runs=5)
    assert p["final_n"] <= 5
