---
schema: roadmap-node/2
id: rm.v1-proto-harness
title: "Prototype controller loop running on the MuJoCo model: full simulator state in, joint torques out, a scenario runner that writes a result file and a viewer recording, and a PD-hold smoke run standing 10 s"
short: Proto harness
parent: rm.v1-controller-prototype
estimate_days: 2.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: sim/benchmarks/proto_harness.json
  pointer: /passed
  op: ==
  value: 1
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). The seam every later milestone attaches to. Torque commands go through the model's actuators as they are today; actuator limits from the selection records arrive later through rm.v1-actuator-models.
