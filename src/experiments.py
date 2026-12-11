"""Independent finite-day replications and Student t confidence intervals."""
from math import isfinite, sqrt
from statistics import mean, stdev

from scipy.stats import t

from .config import SimulationConfig
from .contracts import STAGES
from .metrics import summarize
from .simulation import run_simulation


def run_replications(config: SimulationConfig, seeds: list[int]) -> list[dict]:
    """Return one summary per independent seed; retain seed for reproducibility."""
    seeds = list(seeds)
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Provide nonempty, distinct replication seeds.")
    return [
        {**summarize(run_simulation(config, seed)), "seed": seed}
        for seed in seeds
    ]


def confidence_interval(values, confidence: float = 0.95) -> dict:
    """Two-sided Student t interval for the mean of independent run means.

    Undefined (None or non-finite) observations are excluded and counted.
    At least two valid observations are needed to estimate uncertainty.
    """
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    observations = list(values)
    valid = [float(x) for x in observations if x is not None and isfinite(float(x))]
    n = len(valid)
    result = {
        "n": n, "excluded": len(observations) - n,
        "mean": mean(valid) if n else None,
        "lower": None, "upper": None, "half_width": None,
        "confidence": confidence,
    }
    if n >= 2:
        half_width = float(t.ppf((1 + confidence) / 2, n - 1)) * stdev(valid) / sqrt(n)
        result.update(
            lower=result["mean"] - half_width,
            upper=result["mean"] + half_width,
            half_width=half_width,
        )
    return result


def queue_confidence_intervals(replications: list[dict], confidence: float = 0.95) -> dict:
    """Compute an interval for each stage across independent replication means.

    If a stage receives no visits in a run, its mean is undefined. The resulting
    interval describes runs with defined stage means; excluded counts are reported.
    """
    return {
        stage: confidence_interval(
            (run["mean_wait_by_stage"][stage] for run in replications), confidence
        )
        for stage in STAGES
    }


def run_scenarios():
    """Compare baseline and specified changes, one factor at a time."""
    raise NotImplementedError("TODO: implement sensitivity analysis (issue #9)")
