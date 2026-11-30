---
schema: roadmap-node/2
id: rm.v1-fall-case-arm-backward
title: "The arm's backward fall case written into the thread as a proposed record, citing the shoulder-concept record that owns the arm's arc in both directions"
short: Arm backward
parent: rm.v1-fall-load-cases
blocked_by: [rm.v1-fall-cases-recorded, rm.v1-shoulder-concept]
estimate_days: 0.25
tags: ["region:arm", "phase:spec", "stage3"]
done_when:
  type: manual
signed_off: true
---
Delegate. The record is `lc.fall-hand-arm-backward`:
- zone `hand-arm`;
- direction: backward arrest on one arm, no sharing;
- energy 430 J, basis "assumed equal to the forward case" (adr-0008 D6(c); adr-0025 D7(f));
- `zone_in: seg.thorax` and `contact_in: seg.upper_arm` (adr-0025 D7(h); adr-0045 Amendments 2026-11-29);
- `independent_source_required: true`;
- evidence adr-0025 D7(f) and adr-0008 D6(c);
- status proposed.

In the same commit, lc.fall-hand-arm moves its housing to `zone_in: seg.thorax` and gains `contact_in: seg.upper_arm`, with adr-0025 D7(h) as evidence. The brief is `docs/briefs/ariadne/upper-arm-characterization-brief.md`, Amendment 2, T7e.

The energy gap stays open: no committed script reproduces adr-0008 D5's forward band or its heel-pivot backward check. That is T2 of `docs/briefs/ariadne/fall-inputs-brief.md`, still held. The record says so in its `notes`.
