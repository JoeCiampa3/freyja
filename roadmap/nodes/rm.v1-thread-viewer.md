---
schema: roadmap-node/2
id: rm.v1-thread-viewer
title: "The repo made visible in one local app: a front door with what changed and what needs Joe, the thread's dependency graph with each relationship's documentation, impact, lineage and stale trace, the body with its parts in place, and every record, decision, memo and file one click away"
short: Thread viewer
parent: rm.v1-ariadne
blocked_by: [rm.v1-bridge-tooling, rm.v1-upper-arm-characterized]
tags: ["stage3"]
---
Brief: `docs/briefs/architecture/thread-viewer-brief1.md`, three parts with a checkpoint each. Part A (api, home, files) is the front door, and on its own leaves a working app. Part B (graph, record, stale, impact) is the thread viewer this node first named. Part C (library, data, body, linked) adds the decisions, memos, briefs and schemas, the data views and the 3D body. Read-only toward the repo, served beside the roadmap viewer on one port, and later a pane of rm.v1-workbench.

Widened 2026-11-30 at Joe's request: the repo had grown too large to see, so the viewer covers the whole repo, not only the system model. It was re-parented from rm.v1-ariadne-system-model to rm.v1-ariadne beside rm.v1-workbench, because it is an enabler: the system model is complete without it, and nothing on the v1 path may block on it. Its blockers are the first characterization and the first sidecar, so the schema met a real part before a UI was built on it; both are done.
