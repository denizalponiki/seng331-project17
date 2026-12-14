"""Replay actual completed SimPy visits as a time-sampled 2D station animation."""
from bisect import bisect_right
from math import ceil
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import Rectangle
from .contracts import RunResult, STAGES


def frame_state(result: RunResult, time: float) -> dict:
    """Vehicle IDs in queues and service at time t, using half-open intervals."""
    waiting = {stage: [] for stage in STAGES}
    serving = {stage: [] for stage in STAGES}
    for visit in result.visits:
        if visit.queued_at <= time < visit.started_at:
            waiting[visit.stage].append((visit.queued_at, visit.vehicle_id))
        elif visit.started_at <= time < visit.ended_at:
            serving[visit.stage].append((visit.started_at, visit.vehicle_id))
    return {
        "waiting": {s: [i for _, i in sorted(waiting[s])] for s in STAGES},
        "serving": {s: [i for _, i in sorted(serving[s])] for s in STAGES},
        "arrivals": sum(v.arrived_at <= time for v in result.vehicles),
        "approved": sum(v.departed_at <= time and v.outcome != "rejected" for v in result.vehicles),
        "rejected": sum(v.departed_at <= time and v.outcome == "rejected" for v in result.vehicles),
    }


def animate_station(result: RunResult, max_frames: int = 100, interval: int = 180):
    """Return a Matplotlib animation; queue display is capped, counts are exact."""
    if max_frames < 2 or interval <= 0:
        raise ValueError("Need at least two frames and a positive interval")
    fig, ax = plt.subplots(figsize=(11, 6))
    times = [result.observation_end*i/(max_frames-1) for i in range(max_frames)]
    labels = {"registration":"Registration", "emissions":"Emissions",
              "brake":"Brake / suspension", "adjustment":"Shared adjustment"}
    colors = {"registration":"#2563eb", "emissions":"#0891b2",
              "brake":"#7c3aed", "adjustment":"#d97706"}
    def draw(i):
        time = times[i]
        state = frame_state(result, time)
        ax.clear()
        ax.set(xlim=(0, 12), ylim=(0, 8))
        ax.axis("off")
        ax.set_title(f"Vehicle inspection station | t = {time:.1f} min", fontsize=15, fontweight="bold")
        ax.text(0.2, 7.4, f"Arrived: {state['arrivals']}     Approved: {state['approved']}     Rejected: {state['rejected']}     On site: {state['arrivals']-state['approved']-state['rejected']}", fontsize=11)
        for j, stage in enumerate(STAGES):
            y = 6.3-j*1.65
            queue = state["waiting"][stage]
            busy = state["serving"][stage]
            cap = result.capacities[stage]
            ax.text(0.2,y+0.4,labels[stage],fontsize=11,fontweight="bold")
            ax.text(0.2,y-0.12,f"Waiting: {len(queue)}",fontsize=10)
            for k, vid in enumerate(queue[:12]):
                x=2.8+k*0.35
                ax.add_patch(Rectangle((x,y-0.12),0.29,0.35,facecolor=colors[stage],edgecolor="white"))
                ax.text(x+0.145,y+0.055,str(vid),ha="center",va="center",fontsize=5,color="white")
            if len(queue)>12:
                ax.text(7.1,y+0.05,f"+{len(queue)-12}",fontsize=9)
            ax.annotate("",xy=(8.0,y+0.05),xytext=(7.55,y+0.05),arrowprops={"arrowstyle":"->","color":"#64748b"})
            for k in range(cap):
                x=8.1+k*0.85
                occupied=k<len(busy)
                ax.add_patch(Rectangle((x,y-0.3),0.75,0.72,facecolor=colors[stage] if occupied else "#e2e8f0",edgecolor="#64748b"))
                ax.text(x+0.375,y+0.06,str(busy[k]) if occupied else "Free",ha="center",va="center",fontsize=8,color="white" if occupied else "#334155")
            ax.text(11.8,y+0.05,f"{len(busy)}/{cap}",ha="right",fontsize=10)
        ax.text(0.2,0.18,"Actual trace replay | vehicle IDs shown | service slots illustrative | time sampled",fontsize=9,color="#475569")
    animation=FuncAnimation(fig,draw,frames=len(times),interval=interval,repeat=False)
    plt.close(fig)
    return animation
