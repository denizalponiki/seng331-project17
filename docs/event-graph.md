# Event graph

![Event graph](event-graph.svg)

The graph uses Schruben's event-graph notation: each node is an event, the braces under a node are the state changes made when it occurs, and each arc schedules the event at its head. A label on an arc is the time delay (no label means delay 0). A wavy mark with a condition in parentheses means the arc is only followed if the condition is true at the moment the source event occurs. The same figure is embedded in `Project17.ipynb`.

## State variables
| Symbol | Meaning |
|---|---|
| Q_R, Q_E, Q_B, Q_A | Vehicles waiting at registration, emissions, brake, adjustment |
| B_R, B_E, B_B, B_A | Busy units (capacities 2, 2, 2, 1) |
| N | Vehicles in the system |
| k_E, k_B | Per-vehicle attempt counters for each test |
| target | Test (E or B) a vehicle in adjustment must repeat |

## Events
| Event | State change | Scheduled events (delay; condition) |
|---|---|---|
| Run | all Q, B, N = 0 | Arrive (t_a) |
| Arrive | N++, Q_R++ | Arrive (t_a; t + t_a < 480), Start Reg (0; B_R < 2) |
| Start Reg | Q_R−−, B_R++ | End Reg (t_R ~ Tri(2,3,5)) |
| End Reg | B_R−− | Start Reg (0; Q_R > 0), Join Emis (0) |
| Join Emis | Q_E++ | Start Emis (0; B_E < 2) |
| Start Emis | Q_E−−, B_E++ | End Emis (t_E ~ Normal(8,1.5), resampled if ≤ 0) |
| End Emis | B_E−−, k_E++ | Start Emis (0; Q_E > 0), Join Brake (0; pass), Join Adj (0; fail and k_E = 1), Reject (0; fail and k_E = 2) |
| Join Brake | Q_B++ | Start Brake (0; B_B < 2) |
| Start Brake | Q_B−−, B_B++ | End Brake (t_B ~ U(6,10)) |
| End Brake | B_B−−, k_B++ | Start Brake (0; Q_B > 0), Approve (0; pass), Join Adj (0; fail and k_B = 1), Reject (0; fail and k_B = 2) |
| Join Adj | Q_A++, store target | Start Adj (0; B_A < 1) |
| Start Adj | Q_A−−, B_A++ | End Adj (t_A ~ Exp(15)) |
| End Adj | B_A−− | Start Adj (0; Q_A > 0), Join Emis (0; target = E), Join Brake (0; target = B) |
| Approve | N−−, approved++ | — |
| Reject | N−−, rejected++ | — |

A test fails when U < p, with U ~ U(0,1): p_E = 0.15 and p_B = 0.10 on the first attempt and 0.20 on the re-test. Arrivals stop at 480 minutes and the simulation ends when no events remain (all admitted vehicles have departed).

## Mapping to the SimPy code
SimPy expresses the same logic with processes instead of explicit events: `serve()` in `src/simulation.py` performs Join (queue +1), Start (when the `simpy.Resource` request is granted) and End (after the service timeout, releasing the unit, which lets the next waiting request start). The routing loop in `vehicle()` implements the pass / first-failure / second-failure arcs, and `arrivals_process()` implements the self-scheduling Arrive arc with the 480-minute condition.
