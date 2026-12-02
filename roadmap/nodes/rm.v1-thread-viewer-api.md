---
schema: roadmap-node/2
id: rm.v1-thread-viewer-api
title: "One server for the roadmap and the repo: the roadmap viewer composed unchanged, the tracked-file index with each file's kind and history, the whitelisted reader and address resolution through the thread's own resolver, all read-only"
short: Viewer server
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-brief]
estimate_days: 2.0
tags: ["stage3"]
done_when:
  type: manual
signed_off: true
---
Delegate. Part A, T0 to T3 of the brief: `tools/ui/`, `fy ui`, the index, the file reader, history and the address and peek routes. Gates G-A1 to G-A6. Manual until Joe signs off Checkpoint A's gate table.
