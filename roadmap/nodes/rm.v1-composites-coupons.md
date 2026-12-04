---
schema: roadmap-node/2
id: rm.v1-composites-coupons
title: "Coupons and test tubes made to the recipe and tested against its thresholds, with fibre fraction and void content measured, and the allowables entered as a stock entry"
short: CFRP coupons
parent: rm.v1-composites-qualified
blocked_by: [rm.v1-composites-recipe, rm.v1-composites-tooling, rm.v1-load-rig]
estimate_days: 2.0
tags: ["phase:bench"]
done_when:
  type: manual
---
The allowables go into catalog/ as a stock entry with the test record cited, as adr-0019 D5 reads them. If the recipe chooses outsourced testing, rm.v1-load-rig comes off this node's blockers. Manual: no bench record format exists yet.
