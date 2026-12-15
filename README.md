# SENG 331 — Project 17

Periodic Vehicle Inspection Station with Re-Test Loop. Finite-day discrete-event simulation in SimPy.

## Run and verify
Python 3.11 or 3.12 recommended. From repository root:

```bash
python -m pip install -r requirements.txt
python -m pytest -q
jupyter notebook Project17.ipynb
```

Alternatively open Project17.ipynb in Google Colab and Run all. The notebook includes actual simulation code, an event graph, performance tables, Q(t)/B(t) plots, confidence intervals, sensitivity analysis and the optional trace-driven 2D replay. The first cell installs dependencies. Download the executed notebook from the successful Actions run or save the executed Colab notebook.

## Reference verification
Commit 83395a3 passed 41 tests and executed all notebook cells. A 30-day pilot estimated 5,344 confirmation replications; all four final marginal 95% queue-delay intervals met beta = 1 minute. The baseline is a finite intake day plus drain, not steady state. The final notebook explicitly embeds plots even in a headless runner.

See docs/architecture.md, docs/assumptions.md and docs/statistical-analysis.md for methodology. The event graph (Schruben notation) is in docs/event-graph.md and docs/event-graph.svg; verified reference outputs are in results/reference-results.md. AI tools were used during development, as disclosed in the notebook.
