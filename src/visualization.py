"""Produce step plots for all resource groups and queues."""
from typing import Any
import matplotlib.pyplot as plt
import pandas as pd
from .contracts import RunResult, STAGES

STAGE_LABELS = {
    "registration": "Registration Desk",
    "emissions": "Emissions Test",
    "brake": "Brake & Suspension Test",
    "adjustment": "Adjustment Bay",
}


def plot_state_history(
    result: RunResult,
    save_prefix: str | None = None,
) -> tuple[plt.Figure, plt.Figure]:
    """Return Q(t) and B(t) step plot figures for all 4 stages."""
    sorted_hist = sorted(result.history, key=lambda s: s.time)
    t_end = result.observation_end

    # --- Q(t) Grafikleri (4 Kuyruk) ---
    fig_q, axes_q = plt.subplots(2, 2, figsize=(14, 9), sharex=True)
    axes_q = axes_q.flatten()

    for idx, stage in enumerate(STAGES):
        ax = axes_q[idx]
        times = [s.time for s in sorted_hist] + [t_end]
        values = [s.queues.get(stage, 0) for s in sorted_hist]
        values.append(values[-1] if values else 0)

        ax.step(times, values, where="post", linewidth=1.5, color="#1f77b4")
        ax.fill_between(times, values, step="post", alpha=0.2, color="#1f77b4")
        ax.set_title(f"Q(t) - {STAGE_LABELS[stage]}", fontsize=11, fontweight="bold")
        ax.set_xlabel("Time (minutes)")
        ax.set_ylabel("Vehicles in Queue")
        ax.grid(True, linestyle="--", alpha=0.5)

    fig_q.suptitle("Time-Dependent Queue Lengths Q(t)", fontsize=14, fontweight="bold")
    fig_q.tight_layout()

    # --- B(t) Grafikleri (4 Kaynak Grubu) ---
    fig_b, axes_b = plt.subplots(2, 2, figsize=(14, 9), sharex=True)
    axes_b = axes_b.flatten()

    for idx, stage in enumerate(STAGES):
        ax = axes_b[idx]
        times = [s.time for s in sorted_hist] + [t_end]
        values = [s.busy.get(stage, 0) for s in sorted_hist]
        values.append(values[-1] if values else 0)
        cap = result.capacities.get(stage, 1)

        ax.step(times, values, where="post", linewidth=1.5, color="#ff7f0e")
        ax.fill_between(times, values, step="post", alpha=0.2, color="#ff7f0e")
        ax.axhline(cap, color="red", linestyle="--", linewidth=1, label=f"Capacity ({cap})")
        ax.set_title(f"B(t) - {STAGE_LABELS[stage]}", fontsize=11, fontweight="bold")
        ax.set_xlabel("Time (minutes)")
        ax.set_ylabel("Busy Servers")
        ax.set_ylim(-0.1, cap + 0.5)
        ax.legend(loc="upper right")
        ax.grid(True, linestyle="--", alpha=0.5)

    fig_b.suptitle("Time-Dependent Busy Servers B(t)", fontsize=14, fontweight="bold")
    fig_b.tight_layout()

    if save_prefix:
        fig_q.savefig(f"{save_prefix}_Qt.png", dpi=300, bbox_inches="tight")
        fig_b.savefig(f"{save_prefix}_Bt.png", dpi=300, bbox_inches="tight")

    return fig_q, fig_b


def create_baseline_tables(metrics: dict[str, Any]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Jupyter Notebook için istasyon bazlı ve sistem geneli özet tabloları oluşturur."""
    stage_rows = []
    for stage in STAGES:
        stage_rows.append({
            "Stage": STAGE_LABELS[stage],
            "Avg Queue Delay (min)": round(metrics["avg_queue_delay"].get(stage, 0.0), 3),
            "Time-Avg Queue Length": round(metrics["avg_queue_length"].get(stage, 0.0), 3),
            "Server Utilization (%)": round(metrics["server_utilization"].get(stage, 0.0) * 100, 2),
        })
    stage_df = pd.DataFrame(stage_rows)

    counts = metrics["outcome_counts"]
    summary_rows = [
        {"Metric": "Total Arrivals", "Value": counts["arrivals"]},
        {"Metric": "Overall Avg System Time (min)", "Value": round(metrics["avg_system_time"], 3)},
        {"Metric": "Direct Pass Avg Time (min)", "Value": round(metrics["direct_pass_avg_time"], 3)},
        {"Metric": "Re-Test Pass Avg Time (min)", "Value": round(metrics["retest_pass_avg_time"], 3)},
        {"Metric": "Rejected Avg Time (min)", "Value": round(metrics["rejected_avg_time"], 3)},
        {"Metric": "Rejection Rate (%)", "Value": round(metrics["rejection_rate"] * 100, 2)},
        {"Metric": "Time-Avg Vehicles in System", "Value": round(metrics["avg_system_population"], 3)},
    ]
    summary_df = pd.DataFrame(summary_rows)

    return stage_df, summary_df
