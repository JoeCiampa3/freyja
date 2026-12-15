---
schema: roadmap-node/2
id: rm.v1-trunk-modes-decided
title: "Walking spine mode chosen and recorded from a Harmonia fit: which spine axes move in gait and which are held, by software or by blocks"
short: Walk spine mode
parent: rm.v1-spine-actuation
blocked_by: [rm.v1-spine-concept, rm.v1-placement-trunk]
estimate_days: 0.5
tags: ["region:spine", "phase:spec", "stage2"]
done_when:
  type: decision
  record: decisions/0005-trunk-modes.md
---
Rewritten by roadmap brief 5. The spine is fully actuated in v1 (Joe, 2026-12-13); this record says which parts of it move during walking and which are held, chosen from the trunk placement fit rather than before it. The dg-003 draft of record 0005 (PR 100) predates Harmonia and is discarded; the record is written fresh. The sizing half of the old title is answered by record 0049 (rm.v1-spine-load-basis), so rm.v1-stage2-closed no longer waits on this leaf.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): moved here from the walking-loads branch; it is a spine decision, and the walking loads come from the controller.
