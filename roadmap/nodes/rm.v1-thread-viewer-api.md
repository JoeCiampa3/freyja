---
schema: roadmap-node/2
id: rm.v1-thread-viewer-api
title: "Thread API served beside the roadmap's: graph, record documents, rework queue, address resolution and a whitelisted file reader, read-only and tested without a socket"
short: Viewer API
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-brief]
estimate_days: 2.0
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. The server half, under `/api/thread/`, mounted on the existing app so one process and one gate serve both viewers.

- The graph: `graph.json` as written, with its `inputs` hash.
- A record: its derived document, its authored YAML, its dossier Markdown and, for a work item, its stamps newest first.
- The rework queue and problems, as `thread/STATUS.md` states them.
- Address resolution: a `source#pointer` resolves to its value and hash through `tools/thread`'s own resolver, so the grammar has one home.
- A file reader limited to a whitelist (the brief fixes it): no traversal, no symlink escape, a size cap, text only. Binary files such as STL and STEP answer with name, size and sha256, because meshes belong to the workbench's CAD pane.
- A `thread-changed` event on the existing event stream when a generated output changes, found by the same mtime-and-size signature the roadmap backend uses.
- Staleness is said, not hidden: when a thread input (a record, a stamp, a decision, the snapshot, the model) is newer than `graph.json`, the response says the outputs are behind and that `fy thread build` fixes it.

Gates are in the brief. Expected among them: every relative link in every committed dossier resolves to a served route or file; a path outside the whitelist and any traversal attempt answer 404; the root is byte-identical after every request; an unbuilt or broken thread yields a problem the page can show, never a blank page. Manual until Joe signs off the memo's gate table.
