---
schema: roadmap-node/2
id: rm.v1-thread-viewer
title: "System-model viewer in the roadmap viewer's app: dependency graph with each relationship's documentation, impact preview, stale trace, and every dossier and file one click away"
short: Thread viewer
parent: rm.v1-ariadne-system-model
blocked_by: [rm.v1-bridge-tooling, rm.v1-upper-arm-characterized]
tags: ["stage3"]
---
Waits until the first characterization and the first sidecar exist, so the schema has met a real part before a UI is built on it. Best built while Joe is in Fusion on rm.v1-upper-arm-designed. Read-only, like the roadmap viewer. Until then, each dossier carries a Mermaid neighbourhood graph. It later becomes a pane of rm.v1-workbench.

Expanded 2026-11-30. The two blockers stay on this node, so the whole subtree waits for the upper arm's characterization and nothing below is ready before then. If the brief should be written earlier, move the blockers onto the leaves that need the real part (a one-line edit each).

Track: Architecture. The viewer is repo tooling beside the roadmap viewer (`tools/roadmap/`), so its brief goes in `docs/briefs/architecture/` and runs beside the Ariadne track rather than in its brief slot. The thread's data, schemas and edge registry stay Ariadne's, and nothing in this subtree changes them.

Constraints for the brief:
- Reads generated thread outputs (`graph.json`, `derived/`, `dossiers/`, `STATUS.md`) and tracked files, and writes nothing. Same server and the same Host, Origin, token and Content-Security-Policy gate as the roadmap viewer. A second page, not a second server.
- No new dependency and no new vendored JavaScript: d3 and marked cover it. Mermaid is not vendored. The dossier's Mermaid fence stays for anyone reading the Markdown, and the page draws the neighbourhood itself from the record's derived document.
- The address is the unit of navigation. Every `source#pointer` shown anywhere is a link that resolves to its value and hash, and every relative link in every committed dossier resolves inside the app.
- The edge registry is the documentation. Each relationship's text is `edge_types[].doc` from `graph.json`, shown beside the instance (the mass claim arithmetic on a `housed_in` edge, the consumed address and hash on a `consumes` edge). Nothing is documented per edge by hand and no edge type is added.
- Budgets render generically over `graph.budgets`, so the volume budget (rm.v1-thread-budgets) appears without a viewer change.
- Pane-ready for rm.v1-workbench: routes live under `/thread`, state lives in the URL hash, and the page owns nothing of the window beyond its own root element.
- Impact and what-if run in process through `tools/thread` (`impact.impact`, `impact.whatif`) and write nothing; a test proves the root is byte-identical before and after. Import versus shelling out to `fy thread impact --json` is the brief's decision. Recommended: import. The thread-sources brief held a warm build under 2 s, and a what-if is two builds.
- Scale: the real store is 36 records now and will reach a few hundred before v1 ends. The page stays usable at 300, using the fixture generator for the test store.
