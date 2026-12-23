---
schema: roadmap-node/2
id: rm.v1-proto-walk-1p4
title: "Prototype controller ramps to 1.4 m/s and walks 20 m at that speed without a fall, holding the foot-contact rules set before the run"
short: Proto walk 1.4
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-walk-0p5]
estimate_days: 3.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_walk-1p4.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). 1.4 m/s is the sizing speed (record 0050). This milestone's walks feed rm.v1-controller-walk-loads and unblock rm.v1-control-architecture.
