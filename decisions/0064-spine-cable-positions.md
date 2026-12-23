---
id: adr-0064
status: proposed
date: 2026-12-23
links: [adr-0056]
---
## Context

adr-0056 (accepted; on branch `claude/spine-pivot-cad`, not yet on `main`) fixes the L4/5 bench article. Its D2 draws the six tendons where spine round 3 (dg-007, memo 124) put them: back pair 9 mm either side of the mid-line on a 48.80 mm lever, front pair on 27.82 mm, one each side on 31.30 mm. D2 also records that the L4 bosses stand 11.7 to 17.7 mm outside the bone against a 10 mm allowance, and builds them as drawn.

dg-013-spine-construction (memo 144, `experiments/dg-013-spine-construction/report.md`) measured that reach over the whole column (18.5 mm at worst, at L2) and found that slimming the boss alone leaves 17.0 mm. The tendons have to move toward the pivot. It also found that the back pair at 9 mm is what makes the spinous stop pads overlap the back bosses at eight of nine levels.

Joe's calls:
- 2026-12-23, on memo 144: the cable bosses may reach 12 mm (bosses only); replace the L4/5 cable positions in adr-0056; one more spine round before the column goes to CAD.
- 2026-12-23, on memo 147 (the cable life study, branch `claude/project-thread-he1d85`): move the cables in as memo 144 proposes, and keep the pelvis drive pulleys large.

This record is written by Code from those calls and stays `proposed` until Joe sets it. It changes rules in adr-0056's Decision section, so it is a new record (CONVENTIONS, amending an accepted decision record).

## Decision

**D1 The boss allowance.** A tendon boss, with its bush and the plate ear that holds it, may reach 12.0 mm outside the bone. Every other spine part keeps the 10 mm allowance. Reach is the 3D distance from the boss surface to the fitted bone meshes, as `conlib` measures it in dg-013.

**D2 The column's tendon positions** [design: dg-013 option `sturdy_12`, `package/data/frontier.json`]. The front lever is 0.49 of the back lever at every level (round 3: 0.57), so one shaft with two radii still drives both pairs. The back pair sits 13 mm either side of the mid-line at every level (round 3: 9 mm). The front pair sits 6 mm either side, 9 mm at L5/S1.

| Level | Back lever (mm) | Front lever (mm) | Side lever (mm) |
|---|---|---|---|
| T9/10 | 35.05 | 17.17 | 20.35 |
| T10/11 | 34.15 | 16.73 | 19.90 |
| T11/12 | 33.92 | 16.62 | 20.20 |
| T12/L1 | 35.76 | 17.52 | 21.45 |
| L1/2 | 37.45 | 18.35 | 20.95 |
| L2/3 | 39.61 | 19.41 | 23.30 |
| L3/4 | 40.84 | 20.01 | 24.55 |
| L4/5 | 41.25 | 20.21 | 29.30 |
| L5/S1 | 39.65 | 19.43 | 31.60 |

Each figure is good to about 1 mm: the search used a 1.0 mm cap on the change in back lever between neighbouring levels, and without that cap the smallest passing allowance moves by about 1 mm (memo 144, referee round 3). Only the L4/5 row is fixed for cutting. The other rows are the column's working layout until the next spine round, which waits on the hips and spine base study (dg-015) because that study may change the bottom of the spine.

**D3 The bench article (amends adr-0056 D2).** The tendon row of adr-0056 D2 reads: six 4 mm 7x19 AISI 316, swaged; back pair 13 mm either side of the mid-line on a 41.25 mm lever; front pair on 20.21 mm; one each side on 29.30 mm. D2's third settlement (the L4 bosses built as drawn at 11.7 to 17.7 mm) is replaced by D1. D2's first settlement (spinous pads separated in height because they overlap the back bosses by 2.1 mm) is no longer needed at 13 mm, and CAD confirms that before it is dropped. Every other row of adr-0056 D2 stands.

**D4 The bush seat.** The bush sits in an ear of the 5 mm 6061 end plate with a round outline and a wall of at least 1.5 mm round the 8 mm bush, in place of a printed boss. The ear's arm from the plate, and the arms of the back ears round the canal, are not designed: they are the next spine round's work, and for the bench they are settled in CAD as bench deviations, as adr-0056 D2 already allows.

**D5 The drive pulleys.** The pelvis forward-back shaft keeps a 45.4 mm back radius. Its front radius becomes 22.2 mm (0.49 x 45.4; memo 137 had 25.9 mm). The pair does not shrink to the L5/S1 levers (39.65 / 19.43 mm). Source: memo 147, Joe 2026-12-23.

## Consequences

- adr-0056 D4's back preload follows the levers. The standing balance on the new levers gives 846.7 N for the back pair (423.4 N a tendon; adr-0056 has 940.9 and 470.5) with the front pair and each side unchanged at 1400 N and 300 N [derived: dg-013 `colsolve.solve`]. The squeeze becomes 2847 N (adr-0056: 2941 N), 3.2 % lower. Phase A runs on the centre tie and is not affected by tendon positions; it can stay at 2941 N, which is inside D6 B1's +/-5 % of either figure. Phase B's B1 set point is 2847 N +/-5 %, with 423.4 N on each back tendon. That is the project coordinator's pick of 2026-12-23, not yet Joe's own word; it is his to confirm when he sets this record.
- adr-0056's D5 (b) predictions (its Amendments table: stiffness, first slack, holding moment at neutral) were computed on the old levers and are stale for phase B. The spine pivot CAD brief computes them again from this record's L4/5 row before any phase B test counts. Stiffness scales with lever squared: forward-back about 0.67 and side about 0.88 of the old figure at L4/5 [derived: dg-013 `frontier.json`, kept].
- The `Freyja L45 Bench` layout and the build pack on `claude/spine-pivot-cad` draw the old positions. No phase B cable part, bush seat or tendon tube is cut from them.
- Column cable factor at worst 4.37 against the bar of 4.0 (round 3: 4.63). Bosses beyond the 10 mm line take 0.001 l. Nearest boss to the back skin 12.9 mm (bar 5 mm).
- Rated torque at the forward-back shaft rises from 253 to 294 N m with the pulleys kept large, and the front cable pulls about 18 % harder (memo 147). Cables are a service part and the bench counts bends (Joe, memo 147).
- Not solved by this record, on any layout: three cable mouths lack room for the flare, the flare's bell (up to 4.7 mm) is in no reach figure, four M3 clamp screws do not fit on the plate faces from T9 to L2, and the head nod check of round 3 fails.
- adr-0056 gets an Amendments line pointing here. That line is added on the branch that holds adr-0056, since the file is not on `main`.
- Harmonia's spine allowance in `bodyplan/` is not changed by this record: the 0.001 l is below what its bookkeeping resolves.

## Rejected options, and why each one died

- *Hold the bosses to 10 mm.* It needs a 1.0 mm ear wall or no bush, neither strength-checked, and leaves the cables 1 % over the bar (4.04 to 4.07) with 0.57 to 0.64 of the stiffness.
- *Move the whole spine allowance to 12 mm.* 0.273 l of Harmonia's room for a need that is 0.001 l.
- *Keep round 3's positions and slim the boss.* 17.0 mm with a bare tube.
- *Shrink the drive pulleys with the levers (39.6 / 19.4 mm).* The front cable's estimated life falls from 20k to 33k bends to 12k to 20k (memo 147).
