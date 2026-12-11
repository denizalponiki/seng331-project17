"""Assignment parameters; operational assumptions are in docs/assumptions.md."""
from dataclasses import dataclass

@dataclass(frozen=True)
class SimulationConfig:
    arrival_mean: float = 4.0
    registration_clerks: int = 2
    emissions_lanes: int = 2
    brake_lanes: int = 2
    mechanics: int = 1
    registration_min: float = 2.0
    registration_mode: float = 3.0
    registration_max: float = 5.0
    emissions_mean: float = 8.0
    emissions_std: float = 1.5
    brake_min: float = 6.0
    brake_max: float = 10.0
    adjustment_mean: float = 15.0
    emissions_failure: float = 0.15
    brake_failure: float = 0.10
    retest_failure: float = 0.20
    arrival_cutoff: float = 480.0  # Proposed assumption, minutes
