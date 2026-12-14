from src.animation import frame_state
from src.config import SimulationConfig
from src.simulation import run_simulation
from src.contracts import STAGES

def test_animation_matches_settled_trace():
    result = run_simulation(SimulationConfig(), 42)
    for t, snap in list({s.time:s for s in result.history}.items())[::10]:
        frame = frame_state(result,t)
        for stage in STAGES:
            assert len(frame["waiting"][stage]) == snap.queues[stage]
            assert len(frame["serving"][stage]) == snap.busy[stage]
        assert frame["arrivals"]-frame["approved"]-frame["rejected"] == snap.in_system
    end = frame_state(result,result.observation_end)
    assert end["approved"]+end["rejected"] == result.arrivals


def test_presentation_frame_renders():
    import matplotlib.pyplot as plt
    from src.animation import render_station_frame
    result = run_simulation(SimulationConfig(), 42)
    ax = render_station_frame(result, result.observation_end * 0.65)
    ax.figure.canvas.draw()
    labels = [t.get_text() for t in ax.texts]
    assert "VEHICLE INSPECTION STATION" in labels
    assert "SHARED ADJUSTMENT" in labels
    assert "EXIT RESULTS" in labels
    plt.close(ax.figure)
