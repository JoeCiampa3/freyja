---
schema: roadmap-node/2
id: rm.v1-proto-walk-0p5
title: "Prototype controller walks straight at the 0.5 m/s acceptance speed for 10 m without a fall, holding the foot-contact rules set before the run"
short: Proto walk 0.5
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-step]
estimate_days: 3.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_walk-0p5.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). First walking milestone, at the acceptance speed of the root.
