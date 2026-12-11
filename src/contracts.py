"""Agreed interfaces for parallel development. All times are in minutes."""
from dataclasses import dataclass
from typing import Literal

Stage = Literal["registration", "emissions", "brake", "adjustment"]
Outcome = Literal["direct_pass", "retest_pass", "rejected"]
STAGES = ("registration", "emissions", "brake", "adjustment")

@dataclass(frozen=True)
class Visit:
    vehicle_id: int
    stage: Stage
    queued_at: float
    started_at: float
    ended_at: float

@dataclass(frozen=True)
class VehicleResult:
    vehicle_id: int
    arrived_at: float
    departed_at: float
    outcome: Outcome

@dataclass(frozen=True)
class Snapshot:
    time: float
    queues: dict[str, int]
    busy: dict[str, int]
    in_system: int

@dataclass
class RunResult:
    arrivals: int
    observation_end: float
    capacities: dict[str, int]
    visits: list[Visit]
    vehicles: list[VehicleResult]
    history: list[Snapshot]
