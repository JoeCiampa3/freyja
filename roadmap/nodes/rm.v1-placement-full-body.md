---
schema: roadmap-node/2
id: rm.v1-placement-full-body
title: "The leading body plans placed in every segment and ranked, so no part is sized in an empty segment"
short: Place full body
parent: rm.v1-body-plans-placement
blocked_by: [rm.v1-placement-trunk, rm.v1-body-plans-every-segment]
estimate_days: 2.0
tags: ["region:whole-body", "phase:sim"]
done_when:
  type: metric
  record: bodyplan/derived/level1.json
  pointer: /placed/missing
  op: "=="
  value: 0
---
Body plans brief 2, memo 136: every distinct content of every segment has a run and all the body plans are ranked. It says placed and ranked, not that anything fits.
