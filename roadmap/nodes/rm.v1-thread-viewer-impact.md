---
schema: roadmap-node/2
id: rm.v1-thread-viewer-impact
title: "Impact preview and what-if in the viewer: choose an address or an edit and see the work items, generated outputs and status changes it would cause, with nothing written"
short: Impact preview
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-api, rm.v1-thread-viewer-files]
estimate_days: 1.0
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. The endpoint and the page over `fy thread impact`: from any address, the work items and generated outputs that depend on it; from an edit typed as `address=YAML value`, the in-memory what-if with the outputs that would change, the work status changes, and any errors and new warnings the edit would cause (`unsourced-consumption`, say). The edit goes through the library's own parser. The request is a POST with the token even though it writes nothing, because it costs two builds; one runs at a time, with a time limit.

Gate (from the thread-sources brief's G5, restated in the viewer's brief): the root is byte-identical after the request, on a sourced load case with a stamped active consumer as well as on the real store.
