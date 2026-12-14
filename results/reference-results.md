# Reference simulation results

Source: successful GitHub Actions run 49373522685, commit 83395a3, executed notebook artifact 16799812980.

## Precision study
30 pilot days; 5,344 independent confirmation days; 95% marginal Student t intervals, beta = 1 min.
| Queue | Mean delay (min) | Lower | Upper | Half-width |
|---|---:|---:|---:|---:|
| Registration | 0.384217 | 0.379784 | 0.388649 | 0.004433 |
| Emissions | 38.128050 | 37.618616 | 38.637483 | 0.509433 |
| Brake | 3.812119 | 3.742676 | 3.881562 | 0.069443 |
| Adjustment | 29.295185 | 28.613855 | 29.976515 | 0.681330 |

All targets met, no undefined queue means excluded in final sample.

## Sensitivity (30 independent days per scenario)
| Scenario | System time (min) | Rejection (%) | Emissions delay (min) | Brake delay (min) | Adjustment delay (min) |
|---|---:|---:|---:|---:|---:|
| Baseline | 78.86 | 5.45 | 34.56 | 4.19 | 33.00 |
| 1 emissions lane | 334.21 | 5.52 | 265.32 | 0.09 | 9.67 |
| 3 emissions lanes | 64.76 | 4.91 | 2.62 | 22.10 | 49.97 |
| 2 mechanics | 75.91 | 5.39 | 40.19 | 3.39 | 1.59 |
| Pre-inspection | 64.72 | 2.39 | 33.61 | 5.15 | 6.48 |

These are descriptive sample results, not statistical significance tests or cost optimization.
