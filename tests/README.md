# Verification plan
- Model: force pass, emissions fail then pass, emissions fail twice, brake fail then pass, brake fail twice, both stages re-tested. Confirm proper queues, shared mechanic, correct outcome and no third attempts.
- Conservation: admitted = direct_pass + retest_pass + rejected after drain; queue/busy counts nonnegative; busy <= capacity; population = sum(queues) + sum(busy) at settled timestamps.
- Metrics: hand-calculate piecewise constant areas and compare; include repeat visits, zero waits and an empty stage.
- Experiments: check known sample t interval, independent seeds, required half-width and scenario changes only to intended parameters.
- Final: run pytest and restart/run all notebook cells in a clean environment.
