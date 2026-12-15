---
schema: roadmap-node/2
id: rm.v1-proto-step
title: "Prototype controller recovers by stepping from pushes too large for stance recovery, against thresholds set before the run"
short: Proto step
parent: rm.v1-controller-prototype
blocked_by: [rm.v1-proto-stand]
estimate_days: 3.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_step.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). Capture-point or DCM stepping. The push set extends milestone 2's past where stance recovery fails.
