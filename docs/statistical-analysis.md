# Statistical analysis — draft implementation notes

## Independent replications (#7)
Each replication is a new finite operating day. Its seed is distinct. Use one mean waiting time per day and queue; repeated visits within a day are included by the metrics module. The Student t interval is mean ± t_(1-alpha/2,n-1) * s/sqrt(n). Exclude and count undefined daily means (no visits); those intervals estimate the conditional mean among days with at least one visit.

## Replication sizing (#8)
The initial proposal is 30 independent pilot days, 95% confidence, beta = 1 minute (absolute half-width). For each queue estimate the number of valid runs by ceil((t_pilot * s_pilot / beta)^2). Inflate by the reciprocal of the observed valid-run fraction, retain at least the pilot sample size, and use the maximum of the four estimates. This is a planning estimate, not a guaranteed minimum.

Run a fresh independent confirmation sample of that size, capped at 10,000 final days to bound runtime. Report the final sample size, excluded runs and achieved half-width for every queue, and whether beta was met. If precision is not met, say so; use a larger separately planned confirmation study if time permits. Do not present the pilot or synthetic fixtures as final results. These settings are proposed team choices, not mandated by the instructor.

## Sensitivity analysis (#9)
Compare five scenarios: baseline (2 emissions lanes, 1 mechanic, first-failure probabilities 15% and 10%), 1 emissions lane, 3 emissions lanes, 2 mechanics, and pre-inspection (7.5% and 5%). Re-test failure remains 20% throughout. All other inputs remain unchanged. Use distinct, reproducible seeds per scenario; report average day-level delays, queue lengths, utilization, system times by outcome and rejection rates. Queue confidence intervals are also returned. Defaults are 30 replications per scenario; increase where justified. Interpret actual outputs, not hypothetical numbers.

## How to run after integration
From repository root:
```python
from src.config import SimulationConfig
from src.experiments import run_precision_study, run_scenarios

precision = run_precision_study(SimulationConfig())
comparison = run_scenarios()
```

Unit tests: `python -m pytest tests/test_experiments.py -q`.
The integration run requires completed simulation and metrics modules. The statistical code is AI-assisted draft work and should be reviewed by the team before submission.
