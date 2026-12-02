---
schema: roadmap-node/2
id: rm.v1-thread-viewer-stale
title: "Stale trace in the app: a rework count on every page, and for any work item each moved address with stamped and current values side by side, the commits that moved it, and the stamp history"
short: Stale trace
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-record]
estimate_days: 1.0
tags: ["stage3"]
done_when:
  type: manual
signed_off: true
---
Delegate. Part B, T11 of the brief. The page never stamps; it shows the command. Gate G-B5, checked against `fy thread why --json` on the reallocation fixture. Manual until Joe signs off Checkpoint B.
