# Proposed modeling assumptions — team review required

- Time unit: minutes. Empty initial system at time 0.
- Vehicle arrivals follow exponential interarrival times with mean 4 minutes; first arrival occurs after the first sampled interval.
- Accept arrivals strictly before 480 minutes, then complete all admitted vehicles. All time-weighted metrics use the entire observation period including any overtime. Report overtime separately if useful.
- Single unlimited FCFS queue per resource group; adjustment is shared across tests.
- Independent service samples and Bernoulli outcomes; no extra travel time, no breaks, no additional repair types.
- Emissions normal distribution: resample non-positive durations. Python random.triangular takes low, high, mode (2, 5, 3).
- Failure probabilities: emissions first 0.15, brake first 0.10, either re-test 0.20. Pre-inspection scenario halves only first-attempt probabilities.
- Start with 30 independent runs per scenario; confidence level 95%; proposed absolute beta = 1 minute for queue-delay means. Review precision and computational cost with the team.
- If a run has no visits to a stage, flag the undefined mean and state how it is handled, rather than substituting zero.
- Pool each stage's queue visits within a run, including re-tests. Compute confidence intervals across independent run means, not individual vehicles.
- These operational/experiment choices supplement the assignment; they are not instructor-specified. Verify course AI policy and demo dates separately.
