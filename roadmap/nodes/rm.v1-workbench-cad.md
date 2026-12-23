---
schema: roadmap-node/2
id: rm.v1-workbench-cad
title: "CAD pane: every bound part's binding, sidecar and canonical STL in 3D in the CAD frame, with its drift and work status, and `fy cad status`, `pull` and `push` run from the pane"
short: CAD pane
parent: rm.v1-workbench
blocked_by: [rm.v1-workbench-actions]
estimate_days: 2.0
done_when:
  type: manual
---
The app already shows the sidecar and places the part on the body page (rm.v1-thread-viewer-data, rm.v1-thread-viewer-body); this adds the part on its own in 3D and the bridge commands. `pull` and `push` need Fusion running with its MCP server, and the pane says so when it is not. Manual: Joe signs off after a pull of `part.arm.upper_member` from the pane.
