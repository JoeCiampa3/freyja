---
schema: roadmap-node/2
id: rm.v1-thread-budgets
title: "Volume budgets in the thread: each segment's provided volume against its claims and reservations for fall protection"
short: Volume budget
parent: rm.v1-ariadne-system-model
blocked_by: [rm.v1-thread-store, rm.v1-volume-extracted]
stub: true
tags: ["stage3"]
---
0036 requires every segment to carry its fall case or reserve the mass and space for it. Hands and head are v1 placeholders with fixed interfaces only, so they carry no reservation. Mass is a thread budget today (Stage 3a); volume is not, so a volume reservation would be prose. This puts it in each segment's budget as a number, on the same mechanism: claims against a provision, with reserved claims for hardware that does not exist yet.
