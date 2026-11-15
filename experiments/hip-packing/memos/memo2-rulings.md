Branch `exp/hippack-opus` | base 140aed970206 (main) | tests: 36 passed, 0 failed (`experiments/hip-packing/tests`, 43 s)

# Memo 2: Joe's rulings on memo 1, applied

## Decision summary

- **The spine reservation is out of the search** (Joe, 2026-11-15: the spine's actuation is further down the line and may sit in the abdomen or thorax). Logged here and in
  `hippack/scoring.py` (`SPINE_RESERVATION = False`). The reserved-space term stays; with no modules it is zero. Its mutation test and the oracle-agreement test still run against
  the three modules (`ctx_spine`), so switching it back on is one flag. Memo 1's pocket finding (1.97 of 2.30 l of the upper thigh swept into a module) no longer constrains
  the search; it stays on record as the cost of that reservation if it ever returns to the pelvis.
- **Every bearing row is now sourced** from NTN "Ball and Roller Bearings", CAT.No.2203/E (Joe's copy, `catalog/bearings/ntn-catalog.pdf`, kept out of git through the clone's
  `.git/info/exclude`: 14 MB). All 28 dimensions agree with memo 1's; ratings moved, most upward (table below). No row is `unsourced` any more.
- **Budget for Checkpoint B**: 45 min per family (Joe: for now; a 16-core machine arrives in a few days).
- **Open**: family A's M2 placement, explained below; Checkpoint B waits on Joe's answer for family A only.

## Bearing ratings: memo 1 (recollection, unsourced) against NTN CAT.No.2203/E

| Row | NTN | C kN memo 1 / NTN | C0 kN memo 1 / NTN | PDF page |
|---|---|---|---|---|
| 608 | 608 | 3.45 / 3.70 | 1.37 / 1.40 | 124 |
| 6000 | 6000 | 4.75 / 5.05 | 1.96 / 1.96 | 110 |
| 6001 | 6001JRX | 5.40 / 5.65 | 2.36 / 2.39 | 110 |
| 6002 | 6002 | 5.85 / 6.20 | 2.85 / 2.84 | 110 |
| 6003 | 6003 | 6.37 / 7.55 | 3.25 / 3.35 | 110 |
| 6004 | 6004 | 9.95 / 10.4 | 5.00 / 5.05 | 110 |
| 6005 | 6005 | 11.9 / 11.2 | 6.55 / 5.85 | 111 |
| 6006 | 6006 | 13.8 / 14.7 | 8.30 / 8.30 | 111 |
| 6008 | 6008 | 17.8 / 18.6 | 11.6 / 11.5 | 112 |
| 6010 | 6010 | 22.9 / 24.2 | 15.6 / 16.6 | 112 |
| 6012 | 6012 | 30.7 / 32.5 | 23.2 / 23.2 | 112 |
| 6014 | 6014 | 39.7 / 42.0 | 31.0 / 31.0 | 113 |
| 6204 | 6204 | 13.5 / 14.2 | 6.55 / 6.65 | 110 |
| 61804 to 61814 | 6804JR to 6814 | 4.03 to 12.4 / 4.45 to 13.4 | 2.32 to 13.2 / 2.47 to 11.9 | 110 to 113 |
| 61904 to 61908 | 6904 to 6908 | 6.37 to 13.8 / 7.05 to 13.5 | 3.65 to 10.0 / 3.70 to 8.90 | 110 to 112 |
| 7003B | 7003 (no 7003B listed) | 6.24 / 7.95 | 3.35 / 3.85 | 129 |
| 7204B | 7204B | 13.3 / 14.7 | 7.65 / 7.70 | 129 |
| 7204B DB | 7204B DB | 21.6 / 23.9 | 15.3 / 15.4 | 129 |
| NU204ET | NU204EA | 25.1 / 32.5 | 22.0 / 24.7 | 148 |
| HK2016 | HK2016F | 10.5 / 12.5 | 15.5 / 19.2 | 299 |
| HK3016 | 7E-HK3016C | 13.0 / 18.1 | 22.0 / 30.0 | 300 |

Largest moves: HK3016 C +39%, NU204 C +29%, 61814 C0 -10%. The geometry the search sees (d, D, B) did not change, so no score moves; only the reported ratings and masses
(within 0.02 kg per row). Method: `pdftotext -layout` (MiKTeX's, not a repo dependency) on the PDF, each row read with its table header on the same page; the PDF page is the
viewer's page number, not the catalogue's printed B-page.

## Family A, M2: what I built and why

The chain of every family is pelvis -> J1 -> link 1 -> J2 -> link 2 -> J3 (rotation about the thigh's long axis) -> thigh. In family A, J1 and J2 are the anteromedial and
anterolateral transverse axes, and each AKH70 drives the other's joint by a cable that crosses one joint over an idler coaxial with it: that crossing is what couples the two
motors into the 45/45 differential.

"Link 2" is a femoral yoke inside the top of the thigh: it flexes and adducts with the thigh but does not twist with it. The thigh shell twists around it on the J3 bearing. So
M2 on link 2 is inside the thigh in space, but it is not on the part that rotates internally and externally.

I put M2 there and not on the thigh proper because a cable from the thigh proper to J1's drum would cross two joints: J2 and the rotation joint J3. Crossing J3 means an idler
on the thigh's long axis, and the cable's length then also changes with rotation, which couples the rotation joint into the differential: M2's angle would depend on flexion,
adduction and rotation, and the rotation actuator would have to hold against the differential's cable tension. The builder supports one crossing per drive, and I judged the
second crossing a worse design, not just more work. It is a choice I made for you, so the question stands:

- **(a) keep M2 on link 2** (built; my recommendation: the differential stays two-axis, the rotation drive stays decoupled);
- **(b) M2 on the thigh proper**, crossing J2 and J3: a 3x3 coupled drive, conditioning checked on all three axes. It needs the builder to carry two crossings per drive; it may pack differently because
  the thigh proper has more room than the yoke at depth;
- **(c) reorder the chain**, rotation first at the pelvis: then the thigh-mounted M2 crosses one joint, but rotation would turn about a pelvis-fixed axis, which at 90 deg
  of flexion is no longer the thigh's long axis, so the decomposition and the range each joint needs change. I do not recommend it.

## Not modelled (every memo)

Loads and strength; the battery, electronics and the pelvis torque box; the left leg (only the mirror of the right's pelvis-fixed parts); fasteners, wiring and assembly access;
machinability on the DMC2 beyond the minimum wall; skin over the sweep (neutral only); the spine's actuation (now out of the pelvis by ruling).

## My mistakes

- Memo 1 tagged the bearings `unsourced` correctly, but I had used recollected SKF values; NTN's differ by up to 39%. Had a design depended on them, that would have been wrong.
- The NTN catalogue has no 7003B; memo 1's catalogue carried Joe's designation without that check.
