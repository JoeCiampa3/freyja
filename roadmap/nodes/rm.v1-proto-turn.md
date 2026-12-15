---
schema: roadmap-node/2
id: rm.v1-proto-turn
title: "Prototype controller walks the acceptance course's turn and turns 180 degrees in place without a fall, against thresholds set before the run"
short: Proto turn
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-walk-1p4]
estimate_days: 3.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_turn.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). The acceptance course is an out-and-back with a turn at the far end (roadmap README section 7). Unblocks the task loads, whose turning case comes from these runs.
