---
schema: roadmap-node/2
id: rm.v1-placement-trunk
title: "The leading trunk body plans placed in the thorax, abdomen and pelvis around the spine column, and ranked by placed fit"
short: Place trunk
parent: rm.v1-body-plans-placement
blocked_by: [rm.v1-placement-one-segment, rm.v1-spine-column, rm.v1-cage-zones]
estimate_days: 2.0
tags: ["region:torso", "phase:sim"]
done_when:
  type: metric
  record: bodyplan/derived/level1.json
  pointer: /placed/trunk_missing
  op: "=="
  value: 0
---
Body plans brief 2, memo 136: every distinct content of the thorax, abdomen and pelvis has a run and `bodyplan/PLACEMENT.md` ranks the body plans by placed fit. It says placed and ranked, not that anything fits. The walking spine mode (rm.v1-trunk-modes-decided) is chosen from this fit.
