---
schema: roadmap-node/2
id: rm.v1-placement-one-segment
title: "One segment's fit-out placed with the envelope oracle and stored as a run keyed by its inputs, rerun only when an input changes"
short: Place one
parent: rm.v1-body-plans-placement
blocked_by: [rm.v1-placement-brief]
estimate_days: 2.0
tags: ["region:torso", "phase:sim"]
done_when:
  type: metric
  record: bodyplan/derived/level1.json
  pointer: /placed/segments
  op: ">="
  value: 1
---
Body plans brief 2, memo 136: the runs are `bodyplan/placements/pl.<hash>.json` (placement-run/1), the first the shank, checked against record 0016's own placement. Met when the board reads at least one segment with a run.
