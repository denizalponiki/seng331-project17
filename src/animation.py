"""Presentation-quality replay of actual SimPy vehicle visits.

Positions are schematic, not a physical traffic model. Queue counts, vehicle
IDs, service intervals and exit counters come from RunResult, not invented
animation events.
"""
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.patches import FancyBboxPatch, Rectangle, FancyArrowPatch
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



# Dark control-room palette, with persistent colors for individual vehicles.
_BG = "#0b1424"
_PANEL = "#132238"
_EDGE = "#30445d"
_WHITE = "#eaf2fa"
_MUTED = "#a5b7cd"
_CYAN = "#4cd5e8"
_GREEN = "#53dfa0"
_ORANGE = "#f6b95e"
_RED = "#fb7185"
_CARS = ("#38bdf8", "#a78bfa", "#34d399", "#fbbf24", "#fb7185", "#60a5fa", "#2dd4bf")


def _box(ax, x, y, w, h, fill=_PANEL, edge=_EDGE, radius=.13, lw=1):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle=f"round,pad=0,rounding_size={radius}",
                               facecolor=fill,edgecolor=edge,linewidth=lw))


def _text(ax, x, y, text, size=10, color=_WHITE, weight="normal", ha="left"):
    ax.text(x,y,str(text),fontsize=size,color=color,fontweight=weight,
            ha=ha,va="center",fontfamily="DejaVu Sans")


def _car(ax, x, y, vid, scale=1.0):
    """Top-view vehicle icon, preserving ID and color throughout its route."""
    w,h=.43*scale,.66*scale
    color=_CARS[(vid-1)%len(_CARS)]
    # Body, tires, front/rear glass, headlights.
    for wx in (x+.01*scale,x+w-.08*scale):
        for wy in (y+.12*scale,y+h-.23*scale):
            _box(ax,wx,wy,.07*scale,.13*scale,"#070d16","#070d16",.015*scale,0)
    _box(ax,x+.035*scale,y,w-.07*scale,h,color,"#dbeafe",.09*scale,.45)
    _box(ax,x+.085*scale,y+.40*scale,w-.17*scale,.15*scale,"#20334b","#20334b",.035*scale,0)
    _box(ax,x+.085*scale,y+.075*scale,w-.17*scale,.10*scale,"#20334b","#20334b",.025*scale,0)
    for lx in (x+.09*scale,x+w-.13*scale):
        ax.add_patch(Rectangle((lx,y+h-.065*scale),.04*scale,.035*scale,color="#f8fafc",lw=0))
    _text(ax,x+w/2,y+.29*scale,vid,6.4*scale,"#071321","bold","center")


def _arrow(ax, start, end, color=_CYAN, dashed=False, rad=0):
    ax.add_patch(FancyArrowPatch(start,end,arrowstyle="-|>",mutation_scale=12,
                               color=color,linewidth=1.4,linestyle="--" if dashed else "-",
                               connectionstyle=f"arc3,rad={rad}",shrinkA=0,shrinkB=0))


def _kpi(ax,x,y,w,title,value,accent):
    _box(ax,x,y,w,1.00)
    _box(ax,x+.15,y+.16,.055,.68,accent,accent,.025,0)
    _text(ax,x+.32,y+.72,title.upper(),8.2,_MUTED,"bold")
    _text(ax,x+.32,y+.32,value,19,accent,"bold")


def _stage(ax,x,y,w,h,stage,label,number,state,result,time):
    queue=state["waiting"][stage]
    busy=state["serving"][stage]
    cap=result.capacities[stage]
    accent=_ORANGE if stage=="adjustment" else _CYAN
    _box(ax,x,y,w,h)
    _text(ax,x+.19,y+h-.25,number,9,accent,"bold")
    _text(ax,x+.60,y+h-.25,label,11,_WHITE,"bold")
    _text(ax,x+w-.19,y+h-.25,f"{len(busy)}/{cap} BUSY",8.0,_ORANGE if len(busy)==cap else _GREEN,"bold","right")
    ax.plot([x+.18,x+w-.18],[y+h-.47,y+h-.47],color=_EDGE,lw=.8)
    _text(ax,x+.18,y+h-.67,f"FIFO QUEUE   {len(queue)} waiting",8.5,_MUTED,"bold")
    # Up to eight visible cars; the true queue count is always displayed.
    visible=min(8,len(queue))
    for i in range(8):
        cx=x+.20+i*.49
        _box(ax,cx,y+h-1.48,.45,.70,"#0d192b","#283d55",.06,.6)
        if i<visible:
            _car(ax,cx+.025,y+h-1.43,queue[i],.92)
    if len(queue)>8:
        _text(ax,x+w-.19,y+h-1.68,f"+{len(queue)-8} more in queue",8,_ORANGE,"bold","right")
    elif not queue:
        _text(ax,x+.20,y+h-1.68,"No vehicles waiting",8,_MUTED)
    else:
        _text(ax,x+.20,y+h-1.68,"Queue order: left to right",7.8,_MUTED)
    _text(ax,x+.18,y+.91,"SERVICE BAYS",8,_MUTED,"bold")
    slot_w=(w-.36-.10*(cap-1))/cap
    active={v.vehicle_id:v for v in result.visits if v.stage==stage and v.started_at<=time<v.ended_at}
    for i in range(cap):
        sx=x+.18+i*(slot_w+.10)
        occupied=i<len(busy)
        _box(ax,sx,y+.13,slot_w,.64,"#1e3448" if occupied else "#0d192b",
             accent if occupied else _EDGE,.07,.9)
        if occupied:
            vid=busy[i]
            visit=active[vid]
            frac=(time-visit.started_at)/(visit.ended_at-visit.started_at)
            _car(ax,sx+.08,y+.18,vid,.72)
            _text(ax,sx+.47,y+.53,f"#{vid}",8,_WHITE,"bold")
            _text(ax,sx+slot_w-.07,y+.53,f"{frac:.0%}",7.5,accent,"bold","right")
            bw=max(0,slot_w-.57)
            _box(ax,sx+.47,y+.29,bw,.07,"#0b1424","#0b1424",.025,0)
            if frac>0 and bw>0:
                _box(ax,sx+.47,y+.29,bw*frac,.07,accent,accent,.025,0)
        else:
            _text(ax,sx+slot_w/2,y+.46,"AVAILABLE",7.5,_GREEN,"bold","center")
            _text(ax,sx+slot_w/2,y+.26,f"Bay {i+1}",7,_MUTED,ha="center")


def render_station_frame(result: RunResult,time: float,ax=None,arrival_cutoff=480.0):
    """Draw the facility at simulation time t; return the axis."""
    if ax is None:
        _,ax=plt.subplots(figsize=(14,8),dpi=90,facecolor=_BG)
        ax.figure.subplots_adjust(left=.015,right=.985,bottom=.02,top=.98)
    time=max(0.0,min(float(time),result.observation_end))
    state=frame_state(result,time)
    ax.clear()
    ax.set(xlim=(0,16),ylim=(0,9.15),aspect="equal")
    ax.set_facecolor(_BG)
    ax.figure.set_facecolor(_BG)
    ax.axis("off")
    _text(ax,.25,8.83,"VEHICLE INSPECTION STATION",18,_WHITE,"bold")
    _text(ax,.26,8.48,"SENG 331 / PROJECT 17   •   DISCRETE-EVENT SIMULATION",8.5,_MUTED,"bold")
    phase="INTAKE OPEN" if time<arrival_cutoff else ("DRAINING" if time<result.observation_end else "COMPLETE")
    _text(ax,15.75,8.83,f"T + {time:06.1f} min",17,_CYAN,"bold","right")
    _text(ax,15.75,8.48,phase,9,_GREEN if phase!="DRAINING" else _ORANGE,"bold","right")
    onsite=state["arrivals"]-state["approved"]-state["rejected"]
    for x,title,value,accent in [(0.25,"Arrivals",state["arrivals"],_CYAN),
        (4.15,"Approved",state["approved"],_GREEN),(8.05,"Rejected",state["rejected"],_RED),
        (11.95,"On site",onsite,_ORANGE)]:
        _kpi(ax,x,7.21,3.78,title,value,accent)
    # Main route left to right. Dashed amber links indicate return loops, not physical transit.
    y=4.18; w=4.65; h=2.78
    _stage(ax,.25,y,w,h,"registration","REGISTRATION","01",state,result,time)
    _stage(ax,5.67,y,w,h,"emissions","EMISSIONS","02",state,result,time)
    _stage(ax,11.09,y,w,h,"brake","BRAKE / SUSPENSION","03",state,result,time)
    _arrow(ax,(4.93,5.55),(5.63,5.55))
    _arrow(ax,(10.35,5.55),(11.05,5.55))
    _stage(ax,5.67,.79,w,h,"adjustment","SHARED ADJUSTMENT","04",state,result,time)
    _arrow(ax,(7.48,4.15),(7.48,3.60),_ORANGE,True)
    _arrow(ax,(8.20,3.60),(8.20,4.15),_ORANGE,True)
    _arrow(ax,(13.40,4.15),(10.36,2.40),_ORANGE,True,-.08)
    _arrow(ax,(10.36,1.93),(14.05,4.15),_ORANGE,True,.10)
    _box(ax,.25,.79,4.65,2.78)
    _text(ax,.46,3.31,"ROUTING / RETEST POLICY",10,_WHITE,"bold")
    _arrow(ax,(.50,2.95),(1.14,2.95))
    _text(ax,1.30,2.95,"Normal route",9,_MUTED)
    _arrow(ax,(.50,2.59),(1.14,2.59),_ORANGE,True)
    _text(ax,1.30,2.59,"First failure: adjust and return",8.8,_MUTED)
    _text(ax,.50,2.16,"PASS",8,_GREEN,"bold")
    _text(ax,1.30,2.16,"Leave after final test",8.8,_MUTED)
    _text(ax,.50,1.78,"FAIL 2",8,_RED,"bold")
    _text(ax,1.30,1.78,"Reject after second failure",8.8,_MUTED)
    _text(ax,.50,1.32,"Car color follows vehicle ID.",8.2,_MUTED)
    _text(ax,.50,1.07,"Bay locations are illustrative.",8.2,_MUTED)
    # Exit panel is below brake; leave left portion clear for re-test arrows.
    _box(ax,11.40,.79,4.34,1.03)
    _text(ax,11.62,1.52,"EXIT RESULTS",9,_WHITE,"bold")
    _text(ax,11.62,1.12,f"PASS  {state['approved']}",11,_GREEN,"bold")
    _text(ax,15.51,1.12,f"REJECT  {state['rejected']}",11,_RED,"bold","right")
    # Replay timeline.
    _box(ax,.26,.37,15.48,.10,"#24364e","#24364e",.04,0)
    total=max(result.observation_end,1e-9)
    if time>0:
        _box(ax,.26,.37,15.48*time/total,.10,_CYAN,_CYAN,.04,0)
    if 0<arrival_cutoff<total:
        cut=.26+15.48*arrival_cutoff/total
        ax.plot([cut,cut],[.31,.53],color=_ORANGE,lw=1.5)
    _text(ax,.26,.15,"00:00  |  trace-based, time-sampled replay",7.4,_MUTED)
    _text(ax,15.74,.15,f"End {result.observation_end:.1f} min  •  amber marker: arrival cutoff",7.4,_MUTED,ha="right")
    return ax


def animate_station(result: RunResult, max_frames: int = 120, interval: int = 130,
                    arrival_cutoff: float = 480.0):
    """Return a playable Matplotlib animation with real trace state and counters."""
    if max_frames<2 or interval<=0:
        raise ValueError("Need at least two frames and a positive interval")
    fig,ax=plt.subplots(figsize=(14,8),dpi=72,facecolor=_BG)
    fig.subplots_adjust(left=.015,right=.985,bottom=.02,top=.98)
    times=[result.observation_end*i/(max_frames-1) for i in range(max_frames)]
    def draw(i):
        render_station_frame(result,times[i],ax,arrival_cutoff)
    animation=FuncAnimation(fig,draw,frames=len(times),interval=interval,repeat=False)
    plt.close(fig)
    return animation
