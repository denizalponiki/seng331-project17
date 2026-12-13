"""Simulation engine for the vehicle inspection station (issues #1-#3).

Flow of one vehicle (all times in minutes):
    arrival -> registration -> emissions -> brake/suspension -> approved departure
A first failure at emissions or brake sends the vehicle to the single shared
adjustment bay and then back to the queue of the test it failed. A second
failure at the same test rejects the vehicle, which departs immediately.
Attempts are counted separately for each test.

The engine also records the trace agreed in docs/architecture.md:
every service visit (Visit), one VehicleResult per admitted vehicle and a
Snapshot after every change of a queue, busy count or system population.
"""
from __future__ import annotations

import random
from typing import Callable, Iterable

import simpy

from .config import SimulationConfig
from .contracts import STAGES, RunResult, Snapshot, VehicleResult, Visit

# Signature of an optional outcome override used by deterministic tests:
# (vehicle_id, stage, attempt) -> True if the test fails.
FailureDecider = Callable[[int, str, int], bool]

TESTS = ("emissions", "brake")


class _Station:
    """Holds the SimPy resources, the random stream and the trace being recorded."""

    def __init__(self, config: SimulationConfig, seed: int,
                 failure_decider: FailureDecider | None):
        self.config = config
        self.rng = random.Random(seed)
        self.failure_decider = failure_decider
        self.env = simpy.Environment()
        self.capacities = {
            "registration": config.registration_clerks,
            "emissions": config.emissions_lanes,
            "brake": config.brake_lanes,
            "adjustment": config.mechanics,
        }
        for stage, capacity in self.capacities.items():
            if capacity < 1:
                raise ValueError(f"{stage} capacity must be at least 1")
        # simpy.Resource serves requests first come, first served.
        self.resources = {stage: simpy.Resource(self.env, capacity=capacity)
                          for stage, capacity in self.capacities.items()}
        # Current state, mirrored in the history after every change.
        self.queues = dict.fromkeys(STAGES, 0)
        self.busy = dict.fromkeys(STAGES, 0)
        self.in_system = 0
        self.arrivals = 0
        self.visits: list[Visit] = []
        self.vehicles: list[VehicleResult] = []
        self.history: list[Snapshot] = []
        self._record()  # initial all-zero state at t=0

    # ----- trace helpers -------------------------------------------------
    def _record(self) -> None:
        """Append a snapshot of the state *after* a change (dicts are copied)."""
        self.history.append(Snapshot(self.env.now, dict(self.queues),
                                     dict(self.busy), self.in_system))

    # ----- random variates -----------------------------------------------
    def service_time(self, stage: str) -> float:
        c, rng = self.config, self.rng
        if stage == "registration":
            # random.triangular takes (low, high, mode).
            return rng.triangular(c.registration_min, c.registration_max,
                                  c.registration_mode)
        if stage == "emissions":
            # Normal(8, 1.5); non-positive samples are resampled.
            while True:
                duration = rng.normalvariate(c.emissions_mean, c.emissions_std)
                if duration > 0:
                    return duration
        if stage == "brake":
            return rng.uniform(c.brake_min, c.brake_max)
        if stage == "adjustment":
            return rng.expovariate(1.0 / c.adjustment_mean)
        raise ValueError(stage)

    def test_fails(self, vehicle_id: int, stage: str, attempt: int) -> bool:
        if self.failure_decider is not None:
            return bool(self.failure_decider(vehicle_id, stage, attempt))
        c = self.config
        first = c.emissions_failure if stage == "emissions" else c.brake_failure
        probability = first if attempt == 1 else c.retest_failure
        return self.rng.random() < probability

    # ----- processes -----------------------------------------------------
    def serve(self, vehicle_id: int, stage: str):
        """Queue for one unit of a resource group, get served, release it."""
        queued_at = self.env.now
        self.queues[stage] += 1
        self._record()
        with self.resources[stage].request() as request:
            yield request
            started_at = self.env.now
            self.queues[stage] -= 1
            self.busy[stage] += 1
            self._record()
            yield self.env.timeout(self.service_time(stage))
            self.busy[stage] -= 1
            self._record()
        self.visits.append(Visit(vehicle_id, stage, queued_at, started_at, self.env.now))

    def vehicle(self, vehicle_id: int):
        arrived_at = self.env.now
        self.in_system += 1
        self._record()

        yield from self.serve(vehicle_id, "registration")

        outcome = "direct_pass"
        for stage in TESTS:
            attempt = 1
            while True:
                yield from self.serve(vehicle_id, stage)
                if not self.test_fails(vehicle_id, stage, attempt):
                    break  # passed this test, go to the next one
                if attempt == 2:
                    outcome = "rejected"  # second failure of the same test
                    break
                # First failure: shared mechanic, then back to the same test.
                yield from self.serve(vehicle_id, "adjustment")
                attempt = 2
                outcome = "retest_pass"
            if outcome == "rejected":
                break

        self.in_system -= 1
        self._record()
        self.vehicles.append(VehicleResult(vehicle_id, arrived_at, self.env.now, outcome))

    def arrivals_process(self, arrival_times: Iterable[float] | None):
        """Admit vehicles strictly before the cutoff (first one after one interval)."""
        cutoff = self.config.arrival_cutoff
        if arrival_times is None:
            def times():
                t = 0.0
                while True:
                    t += self.rng.expovariate(1.0 / self.config.arrival_mean)
                    yield t
            source = times()
        else:
            source = iter(sorted(arrival_times))
        for t in source:
            if t >= cutoff:
                break
            yield self.env.timeout(t - self.env.now)
            self.arrivals += 1
            self.env.process(self.vehicle(self.arrivals))


def trace_tables(result: RunResult) -> dict[str, list[dict]]:
    """Flatten the raw trace into plain rows (one list per table).

    Useful for analysis outside the metrics module, e.g. ``pandas.DataFrame(rows)``.
    Snapshot rows have one column per stage queue and busy count.
    """
    visits = [{"vehicle_id": v.vehicle_id, "stage": v.stage, "queued_at": v.queued_at,
               "started_at": v.started_at, "ended_at": v.ended_at,
               "wait": v.started_at - v.queued_at, "service": v.ended_at - v.started_at}
              for v in result.visits]
    vehicles = [{"vehicle_id": v.vehicle_id, "arrived_at": v.arrived_at,
                 "departed_at": v.departed_at, "system_time": v.departed_at - v.arrived_at,
                 "outcome": v.outcome}
                for v in result.vehicles]
    history = [{"time": s.time, "in_system": s.in_system,
                **{f"queue_{stage}": s.queues[stage] for stage in STAGES},
                **{f"busy_{stage}": s.busy[stage] for stage in STAGES}}
               for s in result.history]
    return {"visits": visits, "vehicles": vehicles, "history": history}


def export_trace_csv(result: RunResult, folder) -> list:
    """Write visits.csv, vehicles.csv and history.csv to ``folder``; return the paths."""
    import csv
    from pathlib import Path

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, rows in trace_tables(result).items():
        path = folder / f"{name}.csv"
        with path.open("w", newline="", encoding="utf-8") as handle:
            if rows:
                writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                writer.writeheader()
                writer.writerows(rows)
        paths.append(path)
    return paths


def run_simulation(config: SimulationConfig, seed: int, *,
                   failure_decider: FailureDecider | None = None,
                   arrival_times: Iterable[float] | None = None) -> RunResult:
    """Simulate one finite operating day and return the agreed trace.

    Arrivals stop at ``config.arrival_cutoff``; every admitted vehicle is then
    allowed to finish. ``failure_decider`` and ``arrival_times`` are optional
    overrides used only by deterministic verification tests.
    """
    station = _Station(config, seed, failure_decider)
    station.env.process(station.arrivals_process(arrival_times))
    station.env.run()  # runs until no events remain, i.e. the system has drained
    observation_end = max(config.arrival_cutoff, station.env.now)
    if observation_end > station.env.now:
        station.env.run(until=observation_end)  # idle time up to the cutoff
    station._record()  # final snapshot at observation_end
    return RunResult(
        arrivals=station.arrivals,
        observation_end=observation_end,
        capacities=dict(station.capacities),
        visits=station.visits,
        vehicles=sorted(station.vehicles, key=lambda v: v.vehicle_id),
        history=station.history,
    )
