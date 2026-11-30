---
schema: roadmap-node/2
id: rm.v1-thread-viewer-files
title: "Every file a record cites opens in the app and every address shows its value and hash: YAML, JSON, CSV and Markdown, sidecar parameters, decisions and memos"
short: File viewer
parent: rm.v1-thread-viewer
blocked_by: [rm.v1-thread-viewer-api]
estimate_days: 1.0
tags: ["stage3"]
done_when:
  type: manual
---
Delegate. The client half of the file reader. Text viewers with line numbers, and a JSON-pointer highlight so `cad/sidecars/part.arm.upper_member.json#/mass_properties/mass_kg` opens the file at that value. A CSV address (CONVENTIONS section 3: first-column key, then header) shows the table with the cell marked. An address popover shows the resolved value and its hash from the server's resolver, never a second implementation of the grammar. Decisions render with their `D<n>` clause anchors, so an evidence entry lands on the clause it cites. Binary files show name, size and sha256 only.

The popover is also the entry point for rm.v1-thread-viewer-impact. Gates are in the brief.
