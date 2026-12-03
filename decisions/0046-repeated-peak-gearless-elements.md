---
id: adr-0046
status: accepted
date: 2026-12-03
links: [adr-0009, adr-0025, adr-0008]
---
## Context

adr-0009 D6 sets T_rep = T_cont wherever a datasheet gives no repeated-peak rating, and its Consequences call that "the heaviest [design] rule in the record and the first thing vendor data or the bench should replace". The rule applies to every catalog element alike.

Memo 84 (the arm speed source brief, Group B) shows it now decides the shoulder's yaw actuator. At the sourced basis (180 deg/s with 1 kg; 331.8 deg/s unloaded), 183 of 195 concepts bind on the motor's peak row at the loaded swing, and the closest concepts fail only there and on defaults. The K032100 on a 3-stage GP 32 HP 51:1 asks 0.209 N·m of its motor at the loaded swing: 1.75 × its continuous rating, and 0.75 × Parker's printed peak.

The rule's reason in adr-0009 is that T_cont is "the only torque the vendor states the unit carries without limit, and no fraction of T_pk has a source". That reason holds for anything with gear teeth, a screw or a fatigue-rated bearing, whose damage accumulates per cycle at a torque the datasheet does not state. It does not hold for a gearless electromagnetic element, a frameless motor kit above all. Such an element has two limits on a repeated torque and no third:
- the current it can carry before the magnets demagnetise or the iron saturates, which is what the datasheet peak (T_mom, adr-0009 D6) states;
- heat, which adr-0009 already checks in its thermal row, against T_cont, with every case continuous unless D5(a)'s conditions are met.

A frameless kit has no bearings of its own; the bearings it runs in are separate elements of a built-up actuator (adr-0009 D2(d)) and keep their own rows. Joe approved this rule in chat on 2026-12-03, in preference to waiting on Parker for a duty rating a frameless kit is unlikely to carry.

## Decision

**D1 The default for gearless elements.** For a catalog element that is electromagnetic and has no gear stage, screw or bearing of its own (a frameless motor kit, stator and rotor only), where the datasheet gives no T_rep: T_rep = T_mom. This amends adr-0009 D6's first "where the datasheet is silent" default for those elements only. Every other element keeps T_rep = T_cont, including integrated actuators whose datasheet shows a gear stage (the CubeMars AK series), and every reducer (`reducer-spec/v1`, which states its own rule: the repeated peak where published, else the rated torque).

**D2 The thermal row carries the swings.** D1 holds only with adr-0009's thermal row in force for the element. Every case that loads it enters that row as continuous (adr-0009 D5(a)), so a swing case is taken as back-to-back swings with no rest. Its RMS is adr-0009 D3(c)'s pooled RMS over the case's trials, mapped to the element's coordinates (D2). A screen that uses D1 also reports, as information, the largest single-trial RMS of each case.

**D3 Mounting.** T_cont is the vendor's, at the mounting and ambient it states. Where the design's mounting differs from the vendor's (a frameless stator in a CFRP housing, which conducts heat far worse than the aluminium walls Parker assumes), the thermal row is provisional and is reported as such until a thermal model or a bench record replaces it.

**D4 What decides the class.** An element is gearless when its catalog entry says so: the `category` of a frameless kit, or a datasheet that shows no gearing. A screen that cannot tell stops and asks.

## Consequences

- The motor-peak rows of every frameless kit in the yaw and packaging screens move from T_cont to T_mom. Memo 84's 51:1 concept passes its motor-peak row at about 0.75, and its remaining rows are the hold and the thermal row.
- The hold of a static case still loads the motor's thermal row unless a brake or a self-locking stage carries it; that choice belongs to the concept (memo 84's S-H), not to this record.
- The CubeMars AK units, and the RI115 built-up option's gear stage, are unchanged.
- adr-0009's Consequences line on T_rep stands for geared elements. For gearless ones, the thermal row is now what a vendor's duty data or a bench record should replace first, together with D3's mounting.
- Open: a thermal model of a frameless stator in the arm's housing; the bench (rm.v1-actuator-bench) is the first place it can be measured.

## Rejected options, and why each one died

- *A fraction of T_pk as T_rep, for every element.* Still unsourced, as adr-0009 says.
- *Waiting for Parker's duty rating.* A frameless kit's per-cycle limits are the ones D1 names; the vendor would restate them.
- *Dropping the peak row for gearless elements.* The magnet's current limit is a real per-cycle limit, and T_mom states it.
- *Applying D1 to integrated gearmotors.* Their per-cycle limit is the gear's, which the datasheet does not state.
