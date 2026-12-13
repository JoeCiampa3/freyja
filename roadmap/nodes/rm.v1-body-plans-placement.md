---
schema: roadmap-node/2
id: rm.v1-body-plans-placement
title: "Level 1: the leading body plans' parts placed together in each segment with the envelope oracle, results stored as runs keyed by their inputs"
short: Level 1 placing
parent: rm.v1-ariadne-body-plans
blocked_by: [rm.v1-body-plans-level0]
tags: ["region:torso", "phase:sim"]
---
Body plans brief 2. Placement results are stored runs keyed by a hash of their inputs, recomputed only when a fit-out or split they used changes; no test rebuilds a placement (brief 1's test cost rules). Expanded into five steps by roadmap brief 5; the paused Daedalus part-placement goals restart at rm.v1-placement-optimized.
