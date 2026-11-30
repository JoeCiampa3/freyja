---
schema: roadmap-node/2
id: rm.v1-thread-viewer-record
title: "Record page renders any dossier with working links: relations as chips, evidence and sourcing, budgets, work history and decisions, each cited item one click away"
short: Record page
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-api]
estimate_days: 1.5
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. The dossier Markdown rendered through the roadmap viewer's marked configuration (raw HTML escaped, link targets restricted), with its relative links rewritten to in-app routes. Relation values are chips that navigate. The Mermaid fence is replaced by a link to the graph focused on the record. The Work section lists the item's stamps, marks the baseline, and marks pinned stamps. The Evidence section links each cited decision clause or literature row to the file at that place, and shows its admissibility and reason as the dossier states them.

The authored YAML sits beside the generated view with each labelled, because authored versus generated is the repo's central distinction and the page should never blur it; the generated banner stays visible. The links from a record to the roadmap nodes that mention it are wired in rm.v1-thread-viewer-linked. Gates are in the brief.
