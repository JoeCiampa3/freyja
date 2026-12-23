---
schema: roadmap-node/2
id: rm.v1-toe-in-model
title: "Snapshot change applied once and the model checks passing: toe body and hinge, foot box from anatomical landmarks, standing posture and vertical-stack scaling, the nine new joint ranges, and the pelvis-frame offset applied in the retargeting if Joe adopts it"
short: Snapshot change
parent: rm.v1-ariadne-walk-loads
blocked_by: [rm.v1-toe-joint-decided, rm.v1-hip-stop-pelvis-pose, rm.v1-segment-scaling, rm.v1-stage2g-brief]
estimate_days: 3.0
tags: ["region:foot", "phase:sim", "stage2"]
done_when:
  type: manual
signed_off: true
---
The model and sheet change every Stage 2 decision implies, done once so the three-speed gait run is repeated once, at rm.v1-stage2-closed. Brief: docs/briefs/ariadne/stage2g-brief.md; sheet contract: docs/briefs/ariadne/stage2g-sheet-spec.md. Part A (code, template, tests and the frame experiment) needs no sheet edit and can start once ADRs 0001, 0004 and 0038 are accepted; Part B needs the edited sheet and the ROM values. The estimate is the roadmap's cap; the run adds about 33 minutes of machine time. Manual: Joe signs off after Checkpoint B.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the work landed at memo 25 (Checkpoint B: toe, ANSUR foot, design stance and scaling in the tracked model). The blocker on rm.v1-rom-gaps-filled is dropped: eight of its nine values went in with that change, and the last (shoulder adduction) does not touch this one. Awaits Joe's sign-off.
