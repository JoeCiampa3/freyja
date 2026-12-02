---
schema: roadmap-node/2
id: rm.v1-thread-viewer-body
title: "Body page in 3D: the model's skeleton at the zero pose, each segment clickable and coloured by status, budget or fall cases, CAD parts in place on both sides and interface frames with their error bars"
short: Body page
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-home]
estimate_days: 2.5
tags: ["stage3"]
done_when:
  type: manual
signed_off: true
---
Pair for the look. Part C, T17 and T18 of the brief: body poses from the model XML (checked against MuJoCo in a test), three.js from the landmark picker's vendored copy, frames only through `registry.isb_to_segment`. Section rings where the envelope ledgers allow; no skin until a registered mesh is a tracked output. Amendment 4 (2026-12-01) sets the look: the rings are the body (no invented capsules), the trunk and head are drawn, and the graph's night sky, gold and light rule are shared. Gates G-C7 to G-C9, G-C13 and G-C14. Manual until Joe signs off Checkpoint C.
