import pytest
from src.contracts import RunResult, Snapshot, VehicleResult, Visit
from src.metrics import calculate_time_weighted_average, summarize
from src.visualization import create_baseline_tables, plot_state_history


def _sample_run_result() -> RunResult:
    visits = [
        Visit(vehicle_id=1, stage="registration", queued_at=0.0, started_at=2.0, ended_at=5.0),
        Visit(vehicle_id=2, stage="registration", queued_at=1.0, started_at=5.0, ended_at=8.0),
        Visit(vehicle_id=1, stage="emissions", queued_at=5.0, started_at=5.0, ended_at=13.0),
    ]
    vehicles = [
        VehicleResult(vehicle_id=1, arrived_at=0.0, departed_at=20.0, outcome="direct_pass"),
        VehicleResult(vehicle_id=2, arrived_at=1.0, departed_at=41.0, outcome="retest_pass"),
        VehicleResult(vehicle_id=3, arrived_at=2.0, departed_at=32.0, outcome="rejected"),
        VehicleResult(vehicle_id=4, arrived_at=3.0, departed_at=23.0, outcome="direct_pass"),
    ]
    history = [
        Snapshot(
            time=0.0,
            queues={"registration": 0, "emissions": 0, "brake": 0, "adjustment": 0},
            busy={"registration": 0, "emissions": 0, "brake": 0, "adjustment": 0},
            in_system=0,
        ),
        Snapshot(
            time=2.0,
            queues={"registration": 1, "emissions": 0, "brake": 0, "adjustment": 0},
            busy={"registration": 2, "emissions": 1, "brake": 0, "adjustment": 1},
            in_system=4,
        ),
        Snapshot(
            time=6.0,
            queues={"registration": 0, "emissions": 0, "brake": 0, "adjustment": 0},
            busy={"registration": 0, "emissions": 0, "brake": 0, "adjustment": 0},
            in_system=0,
        ),
    ]
    return RunResult(
        arrivals=4,
        observation_end=10.0,
        capacities={"registration": 2, "emissions": 2, "brake": 2, "adjustment": 1},
        visits=visits,
        vehicles=vehicles,
        history=history,
    )


def test_time_weighted_average():
    # t=0..2 -> 0, t=2..6 -> 1 (alan=4), t=6..10 -> 0 => 4 / 10 = 0.4
    assert calculate_time_weighted_average([(0.0, 0.0), (2.0, 1.0), (6.0, 0.0)], 10.0) == pytest.approx(0.4)


def test_summarize_metrics():
    result = _sample_run_result()
    metrics = summarize(result)

    # Registration waits: (2-0)=2, (5-1)=4 -> avg = 3.0
    assert metrics["avg_queue_delay"]["registration"] == pytest.approx(3.0)
    assert metrics["avg_queue_delay"]["emissions"] == pytest.approx(0.0)

    # System times: 20, 40, 30, 20 -> avg = 27.5
    assert metrics["avg_system_time"] == pytest.approx(27.5)
    assert metrics["direct_pass_avg_time"] == pytest.approx(20.0)
    assert metrics["retest_pass_avg_time"] == pytest.approx(40.0)
    assert metrics["rejected_avg_time"] == pytest.approx(30.0)
    assert metrics["rejection_rate"] == pytest.approx(0.25)

    # Time-weighted: t=2..6 (dt=4) over T=10
    assert metrics["avg_queue_length"]["registration"] == pytest.approx(0.4)
    assert metrics["avg_system_population"] == pytest.approx(1.6)  # 4 * 4 / 10
    assert metrics["server_utilization"]["registration"] == pytest.approx(0.4)  # (2*4 / 10) / 2
    assert metrics["server_utilization"]["adjustment"] == pytest.approx(0.4)    # (1*4 / 10) / 1


def test_visualization_and_tables():
    result = _sample_run_result()
    metrics = summarize(result)
    stage_df, summary_df = create_baseline_tables(metrics)

    assert len(stage_df) == 4
    assert len(summary_df) == 7

    fig_q, fig_b = plot_state_history(result)
    assert fig_q is not None
    assert fig_b is not None