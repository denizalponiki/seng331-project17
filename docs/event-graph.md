# Event graph — initial design for team review

This is a draft event specification, not a finalized diagram. Render the reviewed graph and embed it in the submission notebook.

```mermaid
flowchart TD
    A[Vehicle arrival] -->|schedule next arrival after Exp mean 4 if before cutoff| A
    A -->|join registration queue| R[Registration start]
    R -->|Triangular 2,3,5 min| RE[Registration end]
    RE -->|join emissions queue| E[Emissions start]
    E -->|positive Normal 8,1.5 min| EE[Emissions end]
    EE -->|pass| B[Brake start]
    EE -->|first failure: store target emissions| M[Adjustment start]
    EE -->|second failure| X[Rejected departure]
    B -->|Uniform 6,10 min| BE[Brake end]
    BE -->|pass| P[Approved departure]
    BE -->|first failure: store target brake| M
    BE -->|second failure| X
    M -->|Exp mean 15 min| ME[Adjustment end]
    ME -->|target emissions: rejoin queue| E
    ME -->|target brake: rejoin queue| B
    RE -.->|if registration queue nonempty| R
    EE -.->|if emissions queue nonempty| E
    BE -.->|if brake queue nonempty| B
    ME -.->|if adjustment queue nonempty| M
```

## State changes and event conditions
For each stage, a join increments its waiting count. A service-start event requires a waiting vehicle and an available unit; decrement waiting, increment busy, schedule end after sampled service duration. A service-end event decrements busy and enables the next queued vehicle, then routes the completed vehicle. Arrival increments the system population; approved/rejected departure decrements it. Re-test attempt counts are stage-specific. The shared adjustment queue retains the failed-test target for each vehicle. Update the history at each change.

The team should check the exact event graph notation expected in class; diagram labels are a draft and must be reviewed for scheduling semantics.
