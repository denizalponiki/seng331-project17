"""Produce step plots for all resource groups and queues."""
from .contracts import RunResult

def plot_state_history(result: RunResult):
    """Return Q(t) and B(t) figures; optionally add system population."""
    raise NotImplementedError("TODO: implement plots")
