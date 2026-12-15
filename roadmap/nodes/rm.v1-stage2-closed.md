---
schema: roadmap-node/2
id: rm.v1-stage2-closed
title: "Stage 2 decisions applied, loads regenerated once at the final snapshot, and the repo tagged stage2-closed"
short: Stage 2 closed
parent: rm.v1-ariadne-walk-loads
blocked_by: [rm.v1-hip-stop-pelvis-pose, rm.v1-toe-joint-decided, rm.v1-spine-load-basis, rm.v1-walk-speed-decided, rm.v1-rom-gaps-filled, rm.v1-toe-in-model, rm.v1-gait-0p5]
estimate_days: 2.0
tags: ["region:whole-body", "phase:sim", "stage2"]
done_when:
  type: manual
superseded_by: rm.v1-walk-load-basis
---
Includes memo12's decision 2 (masking method A's low-load first and last stance frames) and its lists of sentences to change in docs/OVERVIEW.md and adr-0001. Manual because the git tag is not a file the evaluator reads.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): retired. The Stage 2 model change landed at memo 25; the tag was never made, and the walking loads now come from the controller (rm.v1-controller-walk-loads, rm.v1-walk-load-basis).
