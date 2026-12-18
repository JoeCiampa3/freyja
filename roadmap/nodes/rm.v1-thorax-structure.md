---
schema: roadmap-node/2
id: rm.v1-thorax-structure
title: "Thorax structure designed, fabricated and verified against its load envelope: the ribcage frame, the shoulder mounts and the back and chest fall zones"
short: Thorax
parent: rm.v1-skeletal
tags: ["region:torso"]
---
Roadmap pass 2 (memo 125, approved by Joe 2026-12-15). Split from rm.v1-torso-structure (Joe). Not blocked by the trial rig concept: the load rig's harness hugs her form and needs no hardpoint on the structure. Roadmap pass 3 (memo 132, Joe 2026-12-18): expanded into rm.v1-ribcage-frame, which follows the anatomical ribcage and does not wait on Harmonia or the upper arm, and rm.v1-thorax-mounts, which holds everything that does; the blockers moved to those children. The spine column is its own node, rm.v1-spine-structure, since it spans the thorax and abdomen. Earlier text: the shoulder, battery and compute placements join the blockers when it is expanded. Fall zones (adr-0044 D3): this node owns the back zone (backward, 540 J) and the chest zone (forward, 540 J, adr-0044 D1). The record that designs their stroke home sets mechanism, cap and reserved stroke under adr-0044 D2, and an adr-0037 Revisions entry points to it. The fall load-case records still name rm.v1-torso-structure, which points here.
