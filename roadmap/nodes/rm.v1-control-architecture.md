---
schema: roadmap-node/2
id: rm.v1-control-architecture
title: "Control architecture recorded: the layers from operator command to joint torque, what each layer does and where it runs, their rates and interfaces, and whether any layer is learned"
short: Control arch
parent: rm.v1-mind
estimate_days: 3.0
tags: ["region:whole-body", "phase:spec"]
done_when:
  type: decision
  record: decisions/0030-control-architecture.md
blocked_by: [rm.v1-proto-walk-1p4]
---
Open decision, and the one the rest of Mind waits on: estimation, balance and gait each decompose differently under a whole-body QP, MPC, capture-point stepping or a learned layer. The controller sets the rate it needs; rm.v1-comms-architecture sets what the bus delivers; whichever record is written second checks the other and notes any mismatch. Cognitive architecture is outside this tree.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): written from what the prototype controller (rm.v1-controller-prototype) teaches, so it waits on the prototype's 1.4 m/s walk. It no longer gates the prototype; it still gates the v1 stack (interface, estimation, balance, gait, compute, operator interface).
