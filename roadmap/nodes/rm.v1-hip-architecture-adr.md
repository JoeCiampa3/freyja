---
schema: roadmap-node/2
id: rm.v1-hip-architecture-adr
title: "Hip actuation architecture recorded as an accepted ADR"
short: Hip arch ADR
parent: rm.v1-hip-actuation
blocked_by: [rm.v1-body-plans-placement]
estimate_days: 0.5
tags: ["region:pelvis", "phase:spec"]
done_when:
  type: decision
  record: decisions/0010-hip-actuation-architecture.md
---
Open decision: earlier hip-module work is an input, not a commitment. The answer lives in the record, not in this title.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the research draft (dg-001) was sized at 1.6 m/s. At review it moves to the 1.4 m/s basis (record 0050) and the controller's walking loads (rm.v1-walk-load-basis).

Roadmap pass 3 (memo 132, Joe 2026-12-18): waits on Harmonia placement. The hip concept is more meaningful once the run knows where the neighbouring actuators sit, so it is rerun through Harmonia; earlier research on it is kept as fit-out candidates.
