---
schema: roadmap-node/2
id: rm.v1-controller-walk-loads
title: "Walking loads at 0.5 and 1.4 m/s taken from the prototype controller, extracted per joint into the envelope and the thread's load cases in the format the actuator maps read"
short: Ctrl walk loads
parent: rm.v1-ariadne-walk-loads
blocked_by: [rm.v1-proto-walk-1p4, rm.v1-toe-in-model, rm.v1-rom-gaps-filled]
estimate_days: 2.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: artifact
  path: thread/records/lc.walk-ctrl-1p4.yaml
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). The prototype controller's straight walks (rm.v1-proto-walk-0p5, rm.v1-proto-walk-1p4) are run long enough for the stride count record 0054 will need, and their joint torques, speeds and powers go through the same extraction the dataset gait used, so the envelope (`sim/runs/ENVELOPE.md`) and the actuator maps read them without change. Two load cases are written, `lc.walk-ctrl-0p5` and `lc.walk-ctrl-1p4`; the criterion reads the second, written last.

The dataset envelope stays in the repo as a reference; any difference larger than its agreement bands is reported in the memo as a finding, not tuned away.
