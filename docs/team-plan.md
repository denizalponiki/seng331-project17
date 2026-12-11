# Team plan

| Workstream | Owner | Branch | First target |
|---|---|---|---|
| Simulation engine and routing | Abdullah | feature/simulation-engine | Dec 13 |
| Metrics, monitoring and visualization | Ahmet | feature/metrics-visualization | Dec 14 |
| Statistical experiments, integration and verification | Deniz | feature/statistical-analysis | Dec 14 |

Abdullah: implement the SimPy model, FCFS resources, shared adjustment, attempts, arrival cutoff and trace emission. Verify deterministic routing cases.

Ahmet: agree trace instrumentation with Abdullah, compute queue wait and time-weighted metrics, outcome rates and Q(t)/B(t) plots. Use small artificial traces for tests while the engine is in development.

Deniz: implement independent replications, t confidence intervals and replication sizing; compare scenarios and coordinate test/integration work. Own final notebook assembly but each member supplies their section and explanations.

All: review event graph and assumptions, interpret outputs, rehearse and present together. Each member should be able to explain their own code. Optional animation only if required outputs are ready.

## Timeline
- Dec 11–12: review contract, learn SimPy basics, start work in assigned branches.
- Dec 13: working engine and trace; integrate and review.
- Dec 14: metrics, plots, experiments and statistical checks.
- Dec 15: full notebook assembly, actual results, clean restart/run all, demo rehearsal.
- Dec 16: final review and submission before 23:59.

## Workflow
Pull main before starting. Use a feature branch; open PR to main with a clear summary, relevant tests and issue references. Another member reviews before merge. Do not claim completion before testing. Keep notebook edits coordinated with Deniz.
