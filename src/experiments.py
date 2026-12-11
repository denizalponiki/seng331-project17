"""Independent replications, confidence intervals and scenario comparisons."""
from .config import SimulationConfig

def run_replications(config: SimulationConfig, seeds: list[int]):
    """Return one summarized result per independent seed."""
    raise NotImplementedError("TODO: implement replications")

def confidence_interval(values, confidence: float = 0.95):
    """Return mean, lower, upper and half-width using independent run means."""
    raise NotImplementedError("TODO: implement confidence intervals")

def run_scenarios():
    """Compare baseline and specified changes, one factor at a time."""
    raise NotImplementedError("TODO: implement sensitivity analysis")
