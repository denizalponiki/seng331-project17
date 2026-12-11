"""Compute performance metrics from the simulation trace."""
from .contracts import RunResult

def summarize(result: RunResult) -> dict:
    """Return queue waits, time-weighted occupancy, utilization and vehicle outcomes."""
    raise NotImplementedError("TODO: implement metrics")
