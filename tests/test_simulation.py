"""Verification tests for the simulation engine (issues #1-#3)."""
from collections import Counter
from dataclasses import replace

import pytest

from src.config import SimulationConfig
from src.contracts import STAGES
from src.simulation import run_simulation


def stages_of(result, vehicle_id):
    visits = sorted((v for v in result.visits if v.vehicle_id == vehicle_id),
                    key=lambda v: v.started_at)
    return [v.stage for v in visits]


def forced(failures):
    """failures: set of (stage, attempt) that fail for every vehicle."""
    return lambda vehicle_id, stage, attempt: (stage, attempt) in failures


SINGLE = [1.0]  # one vehicle, arriving at t=1


@pytest.mark.parametrize("failures, expected_route, expected_outcome", [
    (set(), ["registration", "emissions", "brake"], "direct_pass"),
    ({("emissions", 1)},
     ["registration", "emissions", "adjustment", "emissions", "brake"], "retest_pass"),
    ({("emissions", 1), ("emissions", 2)},
     ["registration", "emissions", "adjustment", "emissions"], "rejected"),
    ({("brake", 1)},
     ["registration", "emissions", "brake", "adjustment", "brake"], "retest_pass"),
    ({("brake", 1), ("brake", 2)},
     ["registration", "emissions", "brake", "adjustment", "brake"], "rejected"),
    ({("emissions", 1), ("brake", 1)},
     ["registration", "emissions", "adjustment", "emissions", "brake", "adjustment", "brake"],
     "retest_pass"),
    ({("emissions", 1), ("brake", 1), ("brake", 2)},
     ["registration", "emissions", "adjustment", "emissions", "brake", "adjustment", "brake"],
     "rejected"),
])
def test_deterministic_routing(failures, expected_route, expected_outcome):
    result = run_simulation(SimulationConfig(), seed=1, failure_decider=forced(failures),
                            arrival_times=SINGLE)
    assert result.arrivals == 1
    assert stages_of(result, 1) == expected_route
    assert result.vehicles[0].outcome == expected_outcome


def test_rejection_after_emissions_skips_brake_and_no_third_attempt():
    always_fail = lambda *_: True
    result = run_simulation(SimulationConfig(), seed=3, failure_decider=always_fail,
                            arrival_times=[1.0, 2.0, 3.0])
    for vehicle in result.vehicles:
        route = Counter(stages_of(result, vehicle.vehicle_id))
        assert route["emissions"] == 2 and route["brake"] == 0
        assert route["adjustment"] == 1
        assert vehicle.outcome == "rejected"


def test_single_vehicle_times_are_consistent():
    result = run_simulation(SimulationConfig(), seed=5, failure_decider=forced(set()),
                            arrival_times=SINGLE)
    vehicle = result.vehicles[0]
    visits = sorted(result.visits, key=lambda v: v.started_at)
    assert vehicle.arrived_at == 1.0
    assert all(v.started_at == v.queued_at for v in visits)  # nobody else in the way
    assert vehicle.departed_at == visits[-1].ended_at
    reg = visits[0].ended_at - visits[0].started_at
    brake = visits[2].ended_at - visits[2].started_at
    assert 2 <= reg <= 5 and 6 <= brake <= 10
    assert result.observation_end == 480.0  # cutoff, since it left well before


def test_shared_mechanic_serves_one_at_a_time():
    # Two vehicles both fail emissions and brake once; one mechanic.
    result = run_simulation(SimulationConfig(), seed=7,
                            failure_decider=forced({("emissions", 1), ("brake", 1)}),
                            arrival_times=[0.5, 0.6, 0.7, 0.8])
    adjust = sorted((v for v in result.visits if v.stage == "adjustment"),
                    key=lambda v: v.started_at)
    for earlier, later in zip(adjust, adjust[1:]):
        assert later.started_at >= earlier.ended_at - 1e-9


def test_no_arrivals_at_or_after_cutoff():
    config = replace(SimulationConfig(), arrival_cutoff=10.0)
    result = run_simulation(config, seed=1, arrival_times=[1.0, 9.99, 10.0, 11.0])
    assert result.arrivals == 2
    assert all(v.arrived_at < 10.0 for v in result.vehicles)


@pytest.mark.parametrize("seed", [1, 2, 3, 42, 2026])
def test_conservation_and_bounds_random_day(seed):
    result = run_simulation(SimulationConfig(), seed=seed)
    counts = Counter(v.outcome for v in result.vehicles)
    # Every admitted vehicle leaves with exactly one result.
    assert len(result.vehicles) == result.arrivals > 0
    assert len({v.vehicle_id for v in result.vehicles}) == result.arrivals
    assert sum(counts.values()) == result.arrivals
    assert all(v.arrived_at < 480.0 for v in result.vehicles)
    assert result.observation_end == max(480.0, max(v.departed_at for v in result.vehicles))
    assert set(result.capacities) == set(STAGES)

    history = result.history
    first, last = history[0], history[-1]
    assert first.time == 0 and first.in_system == 0
    assert all(x == 0 for x in first.queues.values()) and all(x == 0 for x in first.busy.values())
    assert last.time == result.observation_end and last.in_system == 0
    assert all(x == 0 for x in last.queues.values()) and all(x == 0 for x in last.busy.values())

    times = [s.time for s in history]
    assert times == sorted(times)
    for snap in history:
        assert set(snap.queues) == set(STAGES) and set(snap.busy) == set(STAGES)
        assert all(q >= 0 for q in snap.queues.values())
        assert all(0 <= snap.busy[s] <= result.capacities[s] for s in STAGES)
    # Population matches queues + busy at the settled (last) state of each timestamp.
    settled = {snap.time: snap for snap in history}
    for snap in settled.values():
        assert snap.in_system == sum(snap.queues.values()) + sum(snap.busy.values())
    # Snapshots must not share mutable dictionaries.
    assert len({id(s.queues) for s in history}) == len(history)

    for visit in result.visits:
        assert visit.queued_at <= visit.started_at <= visit.ended_at
    per_vehicle = Counter((v.vehicle_id, v.stage) for v in result.visits)
    assert all(per_vehicle[key] <= 2 for key in per_vehicle)  # no third attempts
    assert all(per_vehicle[(i, "registration")] == 1 for i in range(1, result.arrivals + 1))


def test_reproducible_with_same_seed():
    a = run_simulation(SimulationConfig(), seed=11)
    b = run_simulation(SimulationConfig(), seed=11)
    assert a.vehicles == b.vehicles and a.visits == b.visits


def test_failure_rates_close_to_parameters():
    """Rough check that the Bernoulli outcomes follow the configured probabilities."""
    first = {"emissions": [0, 0], "brake": [0, 0]}
    for seed in range(40):
        result = run_simulation(SimulationConfig(), seed=seed)
        counts = Counter((v.vehicle_id, v.stage) for v in result.visits)
        for vehicle in result.vehicles:
            vid = vehicle.vehicle_id
            if counts[(vid, "emissions")]:
                first["emissions"][0] += 1
                first["emissions"][1] += counts[(vid, "emissions")] == 2
            if counts[(vid, "brake")]:
                first["brake"][0] += 1
                first["brake"][1] += counts[(vid, "brake")] == 2
    assert first["emissions"][1] / first["emissions"][0] == pytest.approx(0.15, abs=0.03)
    assert first["brake"][1] / first["brake"][0] == pytest.approx(0.10, abs=0.03)


def test_invalid_capacity():
    with pytest.raises(ValueError):
        run_simulation(replace(SimulationConfig(), mechanics=0), seed=1)


def test_baseline_resources_and_service_time_ranges():
    result = run_simulation(SimulationConfig(), seed=8)
    assert result.capacities == {"registration": 2, "emissions": 2, "brake": 2, "adjustment": 1}
    for visit in result.visits:
        service = visit.ended_at - visit.started_at
        if visit.stage == "registration":
            assert 2 <= service <= 5
        elif visit.stage == "brake":
            assert 6 <= service <= 10
        else:
            assert service > 0  # emissions resampled if non-positive; adjustment exponential


def test_mean_interarrival_close_to_four_minutes():
    gaps = []
    for seed in range(30):
        arrivals = sorted(v.arrived_at for v in run_simulation(SimulationConfig(), seed).vehicles)
        gaps += [b - a for a, b in zip([0.0] + arrivals, arrivals)]
    assert sum(gaps) / len(gaps) == pytest.approx(4.0, rel=0.08)


def test_raw_trace_export(tmp_path):
    from src.simulation import export_trace_csv, trace_tables

    result = run_simulation(SimulationConfig(), seed=4)
    tables = trace_tables(result)
    assert len(tables["visits"]) == len(result.visits)
    assert len(tables["vehicles"]) == result.arrivals
    assert len(tables["history"]) == len(result.history)
    paths = export_trace_csv(result, tmp_path)
    assert sorted(p.name for p in paths) == ["history.csv", "vehicles.csv", "visits.csv"]
    assert all(p.stat().st_size > 0 for p in paths)
