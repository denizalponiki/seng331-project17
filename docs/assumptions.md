# Modeling assumptions

## Assignment parameters (given)
| Input | Value |
|---|---|
| Interarrival time | Exponential, mean 4 min |
| Registration | Triangular (2, 3, 5) min; 2 clerks |
| Emissions test | Normal (8, 1.5) min; 2 lanes |
| Brake/suspension test | Uniform (6, 10) min; 2 lanes |
| Adjustment | Exponential, mean 15 min; 1 shared mechanic |
| First-attempt failure | Emissions 0.15, brake 0.10 |
| Re-test failure | 0.20 at either test; a second failure rejects the vehicle |

## Team modeling choices (not given in the assignment)
- Time unit: minutes. The station is empty at time 0; the first arrival occurs after the first sampled interarrival time.
- Arrivals are accepted strictly before 480 minutes; every admitted vehicle is then served until the system drains. Time-weighted metrics use the whole observation period, including this overtime.
- One unlimited FCFS queue per resource group. The adjustment bay is shared by both tests and remembers which test the vehicle must repeat.
- Attempts are counted separately for each test, so a vehicle can be re-tested once at emissions and once at brake.
- Service times and pass/fail outcomes are independent samples. There is no travel time between stations, no breaks and no other repair types.
- Non-positive emissions samples are resampled. Python's `random.triangular` takes (low, high, mode), i.e. (2, 5, 3).
- Pre-inspection scenario: only the first-attempt failure probabilities are halved (0.075 and 0.05); the re-test probability stays 0.20.
- Statistics: 30 independent pilot days, 95% Student t intervals and an absolute half-width target beta = 1 minute for each mean queue delay; sensitivity scenarios use 30 independent days each.
- A day with no visits to a stage has an undefined mean for that stage; it is excluded and counted, never replaced by zero.
- Each stage's queue visits within a day are pooled (re-tests included). Confidence intervals are computed across independent day means, not individual vehicles.
