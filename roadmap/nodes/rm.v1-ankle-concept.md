---
schema: roadmap-node/2
id: rm.v1-ankle-concept
title: "Ankle actuation concept chosen and recorded: actuated DOF, mechanism, placement and governing load case"
short: Ankle concept
parent: rm.v1-ankle-actuation
blocked_by: [rm.v1-body-plans-placement]
estimate_days: 3.0
tags: ["region:foot", "phase:spec"]
done_when:
  type: decision
  record: decisions/0016-ankle-actuation-concept.md
---
Spike. If the ankle needs its own load-basis bracket like the knee, add rm.v1-ankle-load-basis under rm.v1-ariadne-walk-loads.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the research draft (dg-004) was sized at 1.6 m/s. At review it moves to the 1.4 m/s basis (record 0050) and the controller's walking loads (rm.v1-walk-load-basis).

Roadmap pass 3 (memo 132, Joe 2026-12-18): waits on Harmonia placement. The ankle concept is more meaningful once the run knows where the neighbouring actuators sit, so it is rerun through Harmonia; earlier research on it is kept as fit-out candidates.
