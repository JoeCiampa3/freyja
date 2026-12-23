---
schema: roadmap-node/2
id: rm.v1-ariadne-walk-loads
title: "Level-walking loads at 0.5 and 1.4 m/s, taken from the whole-body controller walking the current model, accepted as the v1 sizing basis"
short: Walk loads
parent: rm.v1-ariadne
---

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the loads come from the prototype whole-body controller (rm.v1-controller-prototype), not from the Stage 2 dataset pipeline. Stage 2 never closed: its model change landed at memo 25 (Checkpoint B), but the repo was never tagged, so rm.v1-stage2-closed held eight downstream nodes. It and rm.v1-knee-load-basis are retired in favour of rm.v1-controller-walk-loads and rm.v1-walk-load-basis (record 0054). The dataset pipeline (`fy gait`) stays in the repo and may serve as a check on the controller's numbers; the roadmap does not depend on it. If the controller cannot deliver the loads, this branch is amended then.

The walking spine mode (rm.v1-trunk-modes-decided) moved to rm.v1-spine-actuation.
