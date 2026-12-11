# SENG 331 — Project 17

Periodic Vehicle Inspection Station with Re-Test Loop — a discrete-event simulation using Python and SimPy.

**Status:** Initial project scaffold; simulation, metrics and experiments are not implemented yet. No results are claimed. The initial planning and scaffolding were AI-assisted; the team is responsible for implementation, verification and explaining its work.

## Setup (Python 3.11 or 3.12 recommended)
From the repository root:
```bash
python -m venv .venv
```
On Windows PowerShell:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
Alternatively use `.venv\Scripts\python.exe -m pip install -r requirements.txt` if activation is blocked. Open the folder in VS Code, select the virtual environment as the Python interpreter and notebook kernel. Install Microsoft's Python and Jupyter extensions if needed.

## Structure
- `src/config.py` — baseline parameters and scenario settings
- `src/contracts.py` — shared data interface
- `src/simulation.py` — vehicle flow and SimPy model (TODO)
- `src/metrics.py` and `src/visualization.py` — measurements and plots (TODO)
- `src/experiments.py` — replications and scenarios (TODO)
- `docs/` — design, assumptions, event graph draft and team plan
- `tests/` — verification plan and future tests
- `Project17.ipynb` — shared submission template (TODO)

Read [architecture](docs/architecture.md) and [team plan](docs/team-plan.md) before coding. Work on separate feature branches and open pull requests into main. Do not edit the notebook concurrently. Run `python -m pytest` once tests exist.

## Deliverable
One commented, runnable Jupyter notebook with the event graph, SimPy implementation, all required metrics, experiments and conclusions. Class presentation is shared. Target final integration December 15; Teams deadline December 16, 2026, 23:59. Verify demo dates with the instructor.

Optional animation only after mandatory work is complete.
