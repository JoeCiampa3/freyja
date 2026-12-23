---
schema: roadmap-node/2
id: rm.v1-volume-extracted
title: "Available volume extracted for every segment, and the hip and trunk registration questions settled"
short: Volume extracted
parent: rm.v1-ariadne-body-envelope
blocked_by: [rm.v1-envelope-method]
tags: ["region:whole-body"]
---
ADR 0007 (accepted 2026-10-26) fixes the method. The extraction itself is built and committed (rm.v1-envelope-built); what stays open is the D11 list that structure design cannot ignore: the hip registration, the trunk's x offset, and the arm joint anchors (rm.v1-arm-joint-anchors-decision). D7 is an observation with no re-sculpt of the trunk; the arms are re-sculpted to the sheet's lengths under adr-0042 (rm.v1-arm-sculpt-v3) and then take the 8% stretch gate, with the upper arm's fallback recorded there. Memo 43 showed that the elbow anchor is not fixed by the bisector cut: the node is a skin vertex 4.0 mm under the lateral skin and about 30 mm lateral of the section centre line, so the arm anchors are a leaf.

The v2 spine module reservation was retired by roadmap brief 5: the spine is fully actuated in v1 and lives in Harmonia as the spine column (rm.v1-spine-column, memo 115). Hands and head are v1 placeholders swapped whole in v2, with only the wrist and neck interfaces fixed, so no volume is reserved for them.

Dependents wait on the leaves they consume, not on this node as a whole; rm.v1-thread-budgets keeps the whole-node edge because it needs every number final.
