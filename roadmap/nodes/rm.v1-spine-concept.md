---
schema: roadmap-node/2
id: rm.v1-spine-concept
title: "Spine concept recorded as an accepted ADR: the column, its joints and their ranges, the actuators and how they drive it, the stops and blocks, and its fit in the torso shown in Harmonia"
short: Spine concept
parent: rm.v1-spine-actuation
blocked_by: [rm.v1-envelope-method, rm.v1-trunk-offset-decided, rm.v1-spine-load-basis, rm.v1-spine-design-review, rm.v1-spine-pivot-bench, rm.v1-spine-drive-interface]
estimate_days: 2.0
tags: ["region:spine", "phase:spec"]
done_when:
  type: decision
  record: decisions/0017-spine-concept.md
---
Replaces rm.v1-lsj-concept and rm.v1-spine-reservation-decided (roadmap brief 5). Joe writes the record after the Daedalus review (rm.v1-spine-design-review). Decision 0017 was reserved for the lumbosacral concept and never written, so it is reused. The walking spine mode (rm.v1-trunk-modes-decided) now follows this record, not the reverse.

Blocks the pelvis and torso structures, the harness and the battery, which the V2 spine reservation used to block.

Roadmap pass 2 (memo 125, approved by Joe 2026-12-15): the record waits on the single-pivot test (rm.v1-spine-pivot-bench), not on the complete bench, so the pelvis, thorax and abdomen designs can start after the proof of concept (Joe chose this). The complete bench (rm.v1-spine-bench) then gates the spine actuators' qualification and the spine trial.
