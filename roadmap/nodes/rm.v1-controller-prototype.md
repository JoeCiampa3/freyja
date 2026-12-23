---
schema: roadmap-node/2
id: rm.v1-controller-prototype
title: "Prototype whole-body controller in simulation on the current model: stands, recovers from pushes, walks straight up to 1.4 m/s, turns and holds payload poses, each milestone passed against thresholds set before its run"
short: Ctrl prototype
parent: rm.v1-mind
tags: ["region:whole-body", "phase:sim"]
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). A prototype, not the v1 controller: it reads the full simulator state (no estimator, no sensor models), runs on the development PC, and is walked up over time toward rm.v1-balance, rm.v1-gait and rm.v1-sim-acceptance, whose scope it does not have to meet. It starts on the model as it is and waits on nothing; the control architecture record (rm.v1-control-architecture) is written from what it teaches.

Every milestone:
- Its pass thresholds are written in the controller brief before its run (roadmap README section 8: thresholds are never set by whoever does the work).
- The scenario runner writes `sim/benchmarks/proto_<milestone>.json` (generated; the controller brief adds its CONVENTIONS row), with `passed` 1 or 0 beside the measured values; the leaf's criterion reads `/passed`.
- A viewer recording of the passing run, and one recording of each problem hit (for example the centre of pressure leaving the foot), are referenced from the memo (Joe, 2026-12-15: visuals in every review).

Approach suggested (coordinator, 2026-12-15): classical first, a DCM or MPC planner over a QP whole-body controller; learned layers later, with domain randomisation.
