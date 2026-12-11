"""Simulation engine — implementation owned by the simulation workstream."""
from .config import SimulationConfig
from .contracts import RunResult

def run_simulation(config: SimulationConfig, seed: int) -> RunResult:
    """Generate arrivals, serve resources, route re-tests and return the agreed trace."""
    raise NotImplementedError("TODO: implement SimPy model")
