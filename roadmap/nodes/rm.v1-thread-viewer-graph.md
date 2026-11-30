---
schema: roadmap-node/2
id: rm.v1-thread-viewer-graph
title: "Dependency graph page shows records by kind with their authored relations, each relationship's documentation and instance one click away, and the neighbourhood of any record"
short: Graph page
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-api]
estimate_days: 2.0
tags: ["stage3"]
done_when:
  type: manual
---
Pair, because layout and legibility are judged by eye and Joe sets the look.

- Authored edges only by default. Derived edges are inverses and would double every line; a toggle shows them.
- Records are coloured by status, with a work item's work status, an OVER mark from the budgets and an unsourced mark from the sourcing field drawn on the node, never by colour alone.
- Clicking a record focuses its neighbourhood, capped at the same 25 nodes the dossier uses so a dense record stays readable.
- Clicking an edge opens its panel: the registry's documentation, the two ends, and the instance's own data (the claim arithmetic on `housed_in`, the consumed address and hash on `consumes`).
- Routes carry the focus and the open edge in the URL hash, so a link to a record or an edge is shareable; keyboard movement follows the roadmap viewer's arrows; light and dark themes follow it too.
- Scale is tested at 300 records from the fixture generator, not only on the real store.

Manual: Joe signs off after using it on the real store.
