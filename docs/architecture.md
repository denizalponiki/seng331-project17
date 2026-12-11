# Architecture and interface

The model consists of four FCFS resource groups. Each vehicle visits registration, emissions and brake/suspension in that order. A first failure at either test sends it to the same shared adjustment bay and then back to that test's queue. A second failure at the same test causes rejection. Attempts are tracked separately for each test; passing emissions after a re-test does not remove the brake re-test opportunity.

## Dependency direction
```text
config + contracts -> simulation -> RunResult -> metrics + visualization
                                           -> experiments (via summarize)
                                           -> final notebook
```
Simulation must not depend on metrics or experiments. Agree on changes to contracts before changing them.

## Trace contract
- Every completed service visit, including repeat visits, has its own Visit. Queue delay = started_at - queued_at.
- The engine owns trace collection; the metrics owner agrees on instrumentation with the engine owner. Snapshot dictionaries are copied, not shared mutable objects.
- Record an initial all-zero state at t=0, a snapshot at every queue/busy/population change (after the change), and a final snapshot at observation_end. Same-time changes are allowed; the last state at a timestamp applies until the next timestamp.
- All admitted vehicles have exactly one VehicleResult. Vehicle time = departed_at - arrived_at. A vehicle passing after at least one re-test is retest_pass, otherwise direct_pass; rejection overrides both.
- Capacities use exactly STAGES keys, as do snapshot dictionaries.
- Stop arrivals at the configured cutoff and drain the finite system. observation_end = max(cutoff, last departure). Include all admitted vehicles in outcome statistics.
- Do not return fake values or silently replace undefined means with zero. A queue with no visits has an undefined mean; report it and handle explicitly in replication analysis.

## Summary contract (agree before development)
summarize(result) returns a dictionary with:
- mean_wait_by_stage, mean_queue_by_stage, utilization_by_stage (fraction 0–1), each keyed by STAGES
- mean_system_time, mean_system_time_by_outcome (keys direct_pass, retest_pass, rejected)
- mean_number_in_system, rejection_rate (fraction), arrivals, outcome_counts
- Keep raw visits and histories in RunResult for plots and verification.

Time averages are areas of piecewise-constant states divided by observation_end, not simple averages of event samples. B(t) is the number of busy units; utilization divides its area by capacity times observation_end.

## Design check
At baseline, arrival rate is 15 vehicles/hour and emissions workload is 17.25 expected tests/hour against nominal capacity of 15/hour. This suggests overload in a continuous steady-state interpretation; use finite-day experiments and report this limitation. Do not claim stationary steady-state confidence intervals.
