---
schema: roadmap-node/2
id: rm.v1-proto-stand
title: "Prototype controller holds quiet stance and recovers from fore-aft and lateral pushes without stepping, keeping the centre of pressure inside the feet, against thresholds set before the run"
short: Proto stand
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-harness]
estimate_days: 3.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_stand.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). Ankle and hip strategies only. Stance duration and push sizes come from the brief; the acceptance protocol (record 0033, not yet written) is a guide, not a gate.
