---
schema: roadmap-node/2
id: rm.v1-thread-viewer-stale
title: "Stale trace in the viewer: the rework queue, and for any work item each moved address with its stamped value beside the current one, the stamp history and the record that changed"
short: Stale trace
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-api, rm.v1-thread-viewer-record]
estimate_days: 1.0
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. What `fy thread why` and `thread/STATUS.md` say, as a page. A badge counts rework the way the roadmap viewer's Problems tab does: stale, drifted and unknown work items, `unsourced-consumption` warnings, OVER budgets, proposed records that active work cites, and errors.

For a work item: each moved address with the stamped and the current value side by side, whole and not clipped (as `why` shows them), with both hashes; the baseline stamp and whether it is pinned; the full stamp history with note and author; and a link to the record whose change moved the address (for a snapshot address, the snapshot key with its sheet source). The page never stamps or pins. It shows the `fy thread stamp` or `fy cad stamp` command for the item, copyable, because stamping stays a deliberate act (CLAUDE.md rule 2). Gates are in the brief.
