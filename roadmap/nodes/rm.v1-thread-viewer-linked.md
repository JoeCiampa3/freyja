---
schema: roadmap-node/2
id: rm.v1-thread-viewer-linked
title: "Roadmap viewer and thread viewer link both ways: a node whose done_when reads a work item opens that item, and a record's roadmap references open their nodes"
short: Viewer links
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-record]
estimate_days: 0.5
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. The one leaf that edits the roadmap viewer (`tools/roadmap/viewer/` and its tests), kept separate so the roadmap viewer's own tests are the gate for it: they pass unchanged except for the links this leaf adds. A leaf with `done_when.type: work` shows its work item's status and a link to the item's record page. A record's References section links each `roadmap/nodes/` mention to `/#/node/<id>`. `fy roadmap serve --thread <query>` opens the thread page at a record, as `--focus` does for a node. No new route is needed beyond what the API leaf serves.
