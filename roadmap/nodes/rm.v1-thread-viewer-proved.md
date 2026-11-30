---
schema: roadmap-node/2
id: rm.v1-thread-viewer-proved
title: "Thread viewer checked on the real store: a moved input traced to its stale work items and the files behind them from the page alone, and every record, edge and dossier link resolving"
short: Viewer proved
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-graph, rm.v1-thread-viewer-record, rm.v1-thread-viewer-files, rm.v1-thread-viewer-impact, rm.v1-thread-viewer-stale, rm.v1-thread-viewer-linked]
estimate_days: 0.5
tags: ["stage3"]
done_when:
  type: manual
---
Joe's acceptance, not Code's. On the real store, after the upper arm's characterization file is stamped, apply an in-memory what-if to a snapshot input and to a record, then answer from the viewer without opening the repo: which work items go stale, which values moved, which file holds each, and what it does to the segment's mass budget. Then walk the `reallocation` fixture (a part moved between segments) the same way, and open the 300-record fixture once to judge the graph at scale.

The link check over every committed dossier is an automated gate in the API leaf; this leaf confirms it against the real store. If Joe cannot answer one of the questions from the page, that is a finding for a follow-up leaf, not a reason to sign off.
