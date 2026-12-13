"""Compute performance metrics from the simulation trace."""
from typing import Any
import numpy as np
from .contracts import RunResult, STAGES


def calculate_time_weighted_average(
    points: list[tuple[float, float]], observation_end: float
) -> float:
    """Kesikli olay zaman serisi için zamana bağlı ortalama: (1/T) * sum(val * dt)."""
    if not points or observation_end <= 0:
        return 0.0

    sorted_pts = sorted(points, key=lambda x: x[0])
    area = 0.0

    for i in range(len(sorted_pts) - 1):
        t_curr, val_curr = sorted_pts[i]
        t_next, _ = sorted_pts[i + 1]
        dt = max(0.0, t_next - t_curr)
        area += val_curr * dt

    t_last, val_last = sorted_pts[-1]
    if observation_end > t_last:
        area += val_last * (observation_end - t_last)

    return area / observation_end


def summarize(result: RunResult) -> dict[str, Any]:
    """Return queue waits, time-weighted occupancy, utilization and vehicle outcomes."""
    # --- 1. Kuyruk Bekleme Süreleri (Issue #4) ---
    waits_by_stage: dict[str, list[float]] = {stage: [] for stage in STAGES}
    for visit in result.visits:
        if visit.stage in waits_by_stage:
            waits_by_stage[visit.stage].append(visit.started_at - visit.queued_at)

    mean_wait_by_stage = {
        stage: float(np.mean(waits)) if waits else None
        for stage, waits in waits_by_stage.items()
    }

    # --- 2. Sistemde Kalış Süreleri ve Çıktı Grupları (Issue #4) ---
    all_sys_times: list[float] = []
    outcome_times: dict[str, list[float]] = {
        "direct_pass": [],
        "retest_pass": [],
        "rejected": [],
    }

    for v in result.vehicles:
        sys_time = v.departed_at - v.arrived_at
        all_sys_times.append(sys_time)
        if v.outcome in outcome_times:
            outcome_times[v.outcome].append(sys_time)

    total_completed = len(result.vehicles)
    rejected_count = len(outcome_times["rejected"])
    rejection_rate = (rejected_count / result.arrivals) if result.arrivals > 0 else None

    # --- 3. Zamana Bağlı Kuyruk Uzunlukları, Popülasyon ve Kullanım Oranı (Issue #5) ---
    t_end = result.observation_end
    mean_queue_by_stage: dict[str, float] = {}
    utilization_by_stage: dict[str, float] = {}

    for stage in STAGES:
        q_points = [(snap.time, float(snap.queues.get(stage, 0))) for snap in result.history]
        b_points = [(snap.time, float(snap.busy.get(stage, 0))) for snap in result.history]

        mean_queue_by_stage[stage] = calculate_time_weighted_average(q_points, t_end)
        avg_busy = calculate_time_weighted_average(b_points, t_end)
        cap = result.capacities.get(stage, 1)
        utilization_by_stage[stage] = (avg_busy / cap) if cap > 0 else 0.0

    sys_pop_points = [(snap.time, float(snap.in_system)) for snap in result.history]
    mean_number_in_system = calculate_time_weighted_average(sys_pop_points, t_end)

    return {
        "mean_wait_by_stage": mean_wait_by_stage,
        "mean_system_time": float(np.mean(all_sys_times)) if all_sys_times else None,
        "mean_system_time_by_outcome": {
            outcome: float(np.mean(times)) if times else None
            for outcome, times in outcome_times.items()
        },
        "arrivals": result.arrivals,
        "outcome_counts": {
            "direct_pass": len(outcome_times["direct_pass"]),
            "retest_pass": len(outcome_times["retest_pass"]),
            "rejected": rejected_count,
            "total_completed": total_completed,
        },
        "rejection_rate": rejection_rate,
        "mean_queue_by_stage": mean_queue_by_stage,
        "mean_number_in_system": mean_number_in_system,
        "utilization_by_stage": utilization_by_stage,
    }
