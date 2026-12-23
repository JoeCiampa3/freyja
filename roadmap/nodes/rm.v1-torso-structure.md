---
schema: roadmap-node/2
id: rm.v1-torso-structure
title: "Torso structure from the pelvis to the head mount designed, fabricated and verified against its load envelope"
short: Torso and head
parent: rm.v1-skeletal
blocked_by: [rm.v1-upper-arm-validated, rm.v1-spine-concept, rm.v1-ariadne-task-loads, rm.v1-envelope-built, rm.v1-trial-rig-concept, rm.v1-ariadne-body-plans]
stub: true
tags: ["region:torso"]
superseded_by: rm.v1-thorax-structure
---
Thoracic and cervical joints are rigid in v1, so this is one rigid assembly: abdomen, thorax, shoulder mounts, neck, and the head mount with routing for the head harness. The shoulder, battery and compute placements join the blockers when it is expanded. The trial rig's harness hardpoint is a final interface decided in rm.v1-trial-rig-concept, so this waits on it; if the record places the hardpoint on the pelvis instead, add the same edge to rm.v1-pelvis-structure.

Fall zones (adr-0044 D3): this node owns the back zone (backward, 540 J) and the chest zone (forward, 540 J, adr-0044 D1). The record that designs their stroke home sets mechanism, cap and reserved stroke under adr-0044 D2, and an adr-0037 Revisions entry points to it.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): retired and split into rm.v1-neck-structure, rm.v1-head-structure, rm.v1-thorax-structure and rm.v1-abdomen-structure. The thorax takes the back and chest fall zones.
