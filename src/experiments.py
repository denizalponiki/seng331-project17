"""Independent finite-day replications and Student t confidence intervals."""
from dataclasses import replace
from math import ceil, isfinite, sqrt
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


def estimate_replication_count(pilot_runs: list[dict], beta: float = 1.0,
                               confidence: float = 0.95) -> dict:
    """Estimate a common final sample size from independent pilot runs.

    Use the pilot t critical value and sample standard deviation. Adjust the
    requested number of runs for the observed fraction of defined queue means.
    A zero observed variance is not evidence that no further runs are needed.
    """
    if not isfinite(beta) or beta <= 0:
        raise ValueError("beta must be positive and finite")
    if not 0 < confidence < 1 or len(pilot_runs) < 2:
        raise ValueError("Need at least two pilot runs and a valid confidence level")
    pilot_n = len(pilot_runs)
    per_stage = {}
    for stage in STAGES:
        values = [run["mean_wait_by_stage"][stage] for run in pilot_runs]
        valid = [float(x) for x in values if x is not None and isfinite(float(x))]
        n = len(valid)
        if n < 2:
            per_stage[stage] = None
            continue
        critical = float(t.ppf((1 + confidence) / 2, n - 1))
        needed_valid = max(2, ceil((critical * stdev(valid) / beta) ** 2))
        per_stage[stage] = max(pilot_n, ceil(needed_valid * pilot_n / n))
    estimable = [x for x in per_stage.values() if x is not None]
    return {
        "beta": beta, "confidence": confidence, "pilot_n": pilot_n,
        "required_by_stage": per_stage,
        "required_runs": max(estimable) if len(estimable) == len(STAGES) else None,
    }


def run_precision_study(config: SimulationConfig, pilot_n: int = 30,
                        beta: float = 1.0, confidence: float = 0.95,
                        max_final_runs: int = 10000, seed_start: int = 10000) -> dict:
    """Use a pilot to plan a fresh, fixed-size confirmation sample.

    Pilot and final seeds do not overlap. Final confidence intervals exclude
    pilot data. Report any unmet precision rather than repeatedly checking and
    stopping on the same final data (which can affect nominal CI coverage).
    """
    if pilot_n < 2 or max_final_runs < pilot_n:
        raise ValueError("Require 2 <= pilot_n <= max_final_runs")
    if not isfinite(beta) or beta <= 0 or not 0 < confidence < 1:
        raise ValueError("Invalid beta or confidence")
    pilot = run_replications(config, list(range(seed_start, seed_start + pilot_n)))
    plan = estimate_replication_count(pilot, beta, confidence)
    # If a stage cannot be estimated from the pilot, use the cap and flag it.
    requested = plan["required_runs"]
    final_n = min(requested, max_final_runs) if requested is not None else max_final_runs
    final_start = seed_start + pilot_n
    final = run_replications(config, list(range(final_start, final_start + final_n)))
    intervals = queue_confidence_intervals(final, confidence)
    met = {stage: item["half_width"] is not None and item["half_width"] <= beta
           for stage, item in intervals.items()}
    return {
        "plan": plan, "final_n": final_n, "max_final_runs": max_final_runs,
        "cap_limited": requested is None or requested > max_final_runs,
        "pilot_intervals": queue_confidence_intervals(pilot, confidence),
        "intervals": intervals, "precision_met_by_stage": met,
        "all_precision_met": all(met.values()), "pilot_runs": pilot, "final_runs": final,
    }


def scenario_configs(base: SimulationConfig | None = None) -> dict:
    """Baseline and all assignment-specified one-factor changes."""
    base = SimulationConfig() if base is None else base
    return {
        "baseline": base,
        "emissions_1": replace(base, emissions_lanes=1),
        "emissions_3": replace(base, emissions_lanes=3),
        "mechanics_2": replace(base, mechanics=2),
        "preinspection": replace(base, emissions_failure=base.emissions_failure / 2,
                                 brake_failure=base.brake_failure / 2),
    }


def _mean_defined(values):
    valid = [float(x) for x in values if x is not None and isfinite(float(x))]
    return mean(valid) if valid else None


def summarize_scenario(replications: list[dict]) -> dict:
    """Average run-level performance metrics; each independent day weighs equally."""
    result = {}
    for key in ("mean_system_time", "mean_number_in_system", "rejection_rate"):
        result[key] = _mean_defined(run[key] for run in replications)
    for key in ("mean_wait_by_stage", "mean_queue_by_stage", "utilization_by_stage"):
        result[key] = {
            stage: _mean_defined(run[key][stage] for run in replications)
            for stage in STAGES
        }
    result["mean_system_time_by_outcome"] = {
        outcome: _mean_defined(run["mean_system_time_by_outcome"][outcome]
                               for run in replications)
        for outcome in ("direct_pass", "retest_pass", "rejected")
    }
    return result


def run_scenarios(base: SimulationConfig | None = None, replications: int = 30,
                  confidence: float = 0.95, seed_start: int = 1000000) -> dict:
    """Run each scenario with distinct seeds and return metrics and queue CIs."""
    if replications < 2 or not 0 < confidence < 1:
        raise ValueError("Need at least two replications and a valid confidence level")
    results = {}
    for index, (name, config) in enumerate(scenario_configs(base).items()):
        start = seed_start + index * replications
        runs = run_replications(config, list(range(start, start + replications)))
        results[name] = {
            "config": config, "replications": runs,
            "summary": summarize_scenario(runs),
            "queue_intervals": queue_confidence_intervals(runs, confidence),
        }
    return results
