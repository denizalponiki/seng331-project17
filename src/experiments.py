"""Bağımsız günlük simülasyonlar ve Student t dağılımına dayalı güven aralıkları."""
from dataclasses import replace
from math import ceil, isfinite, sqrt
from statistics import mean, stdev

from scipy.stats import t

from .config import SimulationConfig
from .contracts import STAGES
from .metrics import summarize
from .simulation import run_simulation


def run_replications(config: SimulationConfig, seeds: list[int]) -> list[dict]:
    """Her tekrarın özetini ve sonucu yeniden üretmek için kullanılan rastgele sayı tohumunu saklar."""
    seeds = list(seeds)
    if not seeds or len(set(seeds)) != len(seeds):
        raise ValueError("Provide nonempty, distinct replication seeds.")
    return [
        {**summarize(run_simulation(config, seed)), "seed": seed}
        for seed in seeds
    ]


def confidence_interval(values, confidence: float = 0.95) -> dict:
    """Bağımsız tekrar ortalamaları için iki taraflı güven aralığını hesaplar.

    Tanımsız ve sonlu olmayan değerleri dışarıda bırakıp sayar. En az iki geçerli gözlem gerekir."""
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
    """Her istasyon için güven aralığını hesaplar. İstasyona araç gelmeyen tekrarları ayrı sayar ve hesaba katmaz."""
    return {
        stage: confidence_interval(
            (run["mean_wait_by_stage"][stage] for run in replications), confidence
        )
        for stage in STAGES
    }


def estimate_replication_count(pilot_runs: list[dict], beta: float = 1.0,
                               confidence: float = 0.95) -> dict:
    """Pilot çalışmadaki t kritik değeri ve standart sapmayla gereken tekrar sayısını tahmin eder.

    Hesapta geçerli kuyruk ortalamalarının oranını dikkate alır. Pilot varyansının sıfır çıkması ek tekrar gerekmediğini göstermez."""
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
    """Pilot çalışmayla nihai tekrar sayısını önceden belirler.

    İki aşamada farklı rastgele sayı tohumları kullanılır. Nihai güven aralıklarına pilot verileri dahil edilmez.
    Hedeflenen hassasiyete ulaşılamayan durumlar ayrıca raporlanır."""
    if pilot_n < 2 or max_final_runs < pilot_n:
        raise ValueError("Require 2 <= pilot_n <= max_final_runs")
    if not isfinite(beta) or beta <= 0 or not 0 < confidence < 1:
        raise ValueError("Invalid beta or confidence")
    pilot = run_replications(config, list(range(seed_start, seed_start + pilot_n)))
    plan = estimate_replication_count(pilot, beta, confidence)
    # Pilot veriler yetersizse üst sınırı kullan ve ilgili istasyonu işaretle.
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
    """Temel senaryoyu ve her seferinde tek bir etkenin değiştiği senaryoları oluşturur."""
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
    """Performans ortalamalarını hesaplarken her güne eşit ağırlık verir."""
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
    """Her senaryoyu farklı tohumlarla çalıştırıp performans ölçütlerini ve kuyruklara ait güven aralıklarını döndürür."""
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
