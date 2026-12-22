# Memo 137: how each spine axis gets its drive (dg-008-spine-drive)

STATE: base e6706adc808f | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests not run | dirty yes (cloud; `fy state --no-run`. Overnight rules: targeted tests only. `pytest experiments/dg-008-spine-drive/tests`: 19 passed)

## Decision summary

**What it means for Freyja.** Joe's idea was that each spine axis ends in a shaft with the spine's cables pre-tensioned on it, so a motor
only has to turn the shaft and can sit anywhere. Half of that holds. What each shaft asks of its drive is now known and checked. "Anywhere"
is true for the twist motor and not for the two bend motors. And the bend shafts' mount under the pelvis plate is not a working design
yet: the parts fit as solids, but four things in it fail. Draft record 0057 is in the package, status proposed, not for acceptance yet.

**The numbers that matter.**

| | This run | Reference |
|---|---|---|
| Forward-back shaft, rated torque | 253 N m (167 everyday) | round 3's drive row: 173 N m at a larger radius, holds only |
| Side shaft, rated torque | 179 N m (109 everyday) | not sized before |
| Twist, rated torque | 45.4 N m (25.5 everyday) | 30.2 N m recomputed against memo 124's 29.3; ticket said recompute |
| Play allowed at a bend shaft | about 2 arcmin | from adr-0056's 0.05 deg per level |
| Open cable run a bend motor may sit away, worst-case friction | 313 mm forward-back, 192 mm side | pelvis cavity 130 mm, abdomen frame 147 mm, chest 338 mm |
| Bearings on the bend shafts (two 6905) | factor 0.6 to 1.4 | bar 1.5; need 11.5 and 8.0 kN static |
| Cable life on a sector that fits | months to about a year at 200 deep bends a day | 10 years asked; formula is outside its range for 4 mm cable |

**Decisions for Joe** (each with my recommendation):

1. **Is a 2 arcmin play budget at the bend shafts the right bar?** It comes from holding 0.05 deg per vertebra at the drive. It rules
   out conduits and chest motors for the bends and leaves nothing for a gearbox's backlash. Recommend: keep it until the pivot bench
   (record 0056) measures the column's own stick-slip, then reset the drive bar from that.
2. **Next step for the bend drives: motor on the shaft, or a cable link?** A motor (with its reducer) directly on each shaft removes
   the link, its six heavy cables, its stretch and the bearing overload, and lets the side shaft sit where its tendons turn 11 degrees
   instead of 62. Recommend: make "actuator on the shaft, in the pelvis" the lead for Harmonia's spine fit-outs and treat a link as the
   fallback.
3. **Cable life: who settles it?** Recommend: add a bend-fatigue count to the pivot bench's phase C (the tendon over a 45 mm radius),
   and until then treat tendon ends as parts to be replaced.

**What would change the conclusion.** A measured friction at the pivots well below 0.15 (pulls and torques drop by up to 39 % on the
side axis); a bench result showing the 4 mm cable survives small sectors; hip actuator positions on main (record 0010's proposed pelvis
cans leave no room for these shafts); a relaxed lost-motion bar.

![The three drives and how far a motor may sit](../../experiments/dg-008-spine-drive/package/figures/summary.png)

In the picture, the side-bend panel shows the shaft below the tendons; in the fitted position it is 70 mm forward and the tendons must turn to reach it.

Full detail: `experiments/dg-008-spine-drive/report.md`, claims in `package/claims.md` (C1 to C27), draft record `package/0057-spine-drive-interface.md`, score table `package/score.md`.

## Results, ranked

1. **Loads at each shaft (solid).** Set by returning from a full bend against pivot friction, not by holding. Drive pull 3675 N
   forward-back and 3263 N side before the 1.5 factor; friction is 17 % and 63 % of that. Rated torque, stroke, speed, power and play
   per axis are in draft 0057 D2. Claims C1 to C10, C16: all upheld.
2. **Twist drive from the chest (good, parts not sized).** A 50 mm sector on the front of the lower piece clears the ribs by 10.8 mm; one
   2.38 mm steel cable a side; conduit up to 434 mm with 90 degrees of bend at worst-case friction. Long runs are soft (3.7 degrees of
   stretch at 2.7 m). No chest motor position exists to route to. C22 weakened on reproducibility only.
3. **Bend shafts under S1 with lever-matched sectors (fits as solids, not a working mount).** 3.0 mm clear with the link sectors on.
   Open: side tendons 62 degrees out of the sector's plane (two guides each, 3.4 kN, not designed); the link sector is drawn 12 mm wide
   and needs about 19 mm; bearings; tendon factor; side fall order. C11, C12, C23 weakened.
4. **Open cable link to a pelvis-carried motor (passes on friction only).** Needs three 3.18 mm cables a strand at 2.1 kN preload. No
   complete route: both free places are on the column's side of the shafts, where the link's pull adds to the tendons' on the bearings.
   At half the play budget the side run is 96 mm against 130 mm needed. C18 weakened.

## What failed and why

- **Sectors at the cable maker's 25-diameter rule (87.7 and 50 mm):** no position for both shafts; shaft at 1.47 of allowable; hub at
  1.22 of its rating (C10 to C12).
- **Rocker with pinned cable ends:** the cable end swings 10.8 to 19.7 mm sideways against a 1 mm bar (C15).
- **Conduit straight off a bend shaft:** 51 and 31 mm of run at 90 degrees of bend, worst case; and no conduit in the maker data takes
  a 3.18 mm cable (C18, review 3).
- **Bend motor in the chest:** the route crosses nine moving levels. A conduit misses the bar 3 to 11 times, and passing would take a
  110 to 117 mm input sector, larger than the one that already has no room. An open route through the column was not laid out. Closed
  for a link at the shaft; a reducer at the shaft is the only lever left (C19).
- **Dyneema links:** not ruled out, not relied on; the two creep figures read disagree (C21).

## Promising, and the next check

- **Actuator on the shaft in the pelvis.** Next check: Harmonia fit-out with a real actuator outline on each shaft, hip actuators placed.
- **A chain or strap leader over the sector** (ideas.md) would remove the cable-life warning. Next check: one leader on the pivot bench.
- **A holding brake on each bend shaft** would carry walking (86 and 31 N m) without motor current or link stretch.

## Cost of each negotiable crossed

None crossed. Frozen items respected: adr-0056, the V1 spine, the 6905 pair on the twist joint (the twist sector sits below the sleeve),
no outsourced parts, no motor chosen, nothing under `bodyplan/` or `decisions/` touched. Draft 0057 stays in the package.

Levers found (not pulled, and not yet added to `docs/levers.md`, to stay out of files other overnight runs edit; add at integration):
the 0.05 deg drive bar (reach scales with it); a reducer at the shaft (reopens distance, must itself hold 2 arcmin); side preload
300 N to 540 N (stops slack in walking, raises pivot friction); bearings above the 6905 (11.5 / 8.0 kN static); three back and two
side tendons (factor 4 in moving cases, and fixes the side fall order); 200 bends a day and 10 years as the life count.

## Athena's final verdicts (round 3, unedited)

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical: 3148 / 3675 / 3931 N, x1.5 5292 / 5569. |
| C2 | upheld | Rerun identical: 1464 / 1843 / 2013 and 2007 / 3263 / 4074 N, factored values too. |
| C3 | upheld | 17 % and 63 % follow from C1 and C2; the 24.99 mm friction radius is carried and unverifiable here. |
| C4 | upheld | Rerun identical: 43.94 / 14.88 / 13.89 mm, totals 57.07 / 20.43 / 31.4 deg; first-order, as labelled. |
| C5 | upheld | 152 rows left out, confirmed by rerun; the uncovered pose is stated as untested. |
| C6 | upheld | Rerun identical: 1893 / 2390 and 918 / 1080 N and the shaft torques. |
| C7 | upheld | mujoco rerun identical: 30.2 thorax-carried, 26.2 as built, 25.5 sizing set. |
| C8 | upheld | 1.26 rad/s, 9.24 N m, 12.0 W and 8.13 / 9.91 reproduce; now labelled an estimate with its omissions. |
| C9 | upheld | Rerun identical: torques, strokes, 2.23 / 0.90 rad/s, powers at expected and bound friction. |
| C10 | upheld | Rerun identical: 322.3 / 488.5 and 163.2 / 268.0 N m. |
| C11 | weakened | Not reproducible; the 12 mm link disc (4 grooves at a 3.0 pitch for 3.18 cable) does not hold C17's three cables: 6 grooves overlap the bearing by 4 mm, 3 shared grooves are marginal and undesigned. |
| C12 | weakened | Bearing result holds (1.42 / 1.30; 0.6 to 0.9 linked); shaft ratios use 30 / 60 mm for 39 / 69 mm centres and omit the link: 0.85 tendons alone, 0.91 linked, still passing. |
| C13 | upheld | Rerun identical: 3.76 (3.60), 2.56 (2.05), 4.15, 4.49. |
| C14 | upheld | Cycle counts and 114-170 / 169-253 mm radii reproduce; order of magnitude only, as stated. |
| C15 | upheld | r(1 - cos) gives 19.65 and 10.78 mm against 1 mm. |
| C16 | upheld | 2.2, 1.9 and 12 arcmin follow from the bar and radii. |
| C17 | upheld | 3.88, 5.82, 4.22, 5.62, 4.38 reproduce, with equal sharing assumed and stated. |
| C18 | weakened | Friction runs reproduce (313 / 192 mm), but conduit rows have no part that fits, the input sector for them is not the one room-fitted, and at half the play budget the side run (96 mm) misses the pelvis (130 mm). |
| C19 | weakened | "Not shown to work" holds; the 45 deg figures are below the column's own 57 deg of bend, and the 90 deg lever (R 117 mm) exceeds the A2 sector that already had no position. |
| C20 | upheld | Rerun identical efficiencies; loss extrapolated from 33 N and conduit mu unsourced, as stated in C18; no conduit part exists for this cable. |
| C21 | upheld | Strain 0.17 to 0.68 %, 5 to 21 months, stiffness ratio 0.50 and 834 / 156 mm reproduce; the DM20 quotation is now correct. |
| C22 | weakened | Forces, factors, reach and 3.7 deg of give reproduce; the sector clearances cannot be rerun from the export and no chest route or motor position exists. |
| C23 | weakened | Break and hub torques hold; "shaft at 306 N m" is about 298 at the 69 mm centres and 278 with the link pull; the front pair's 432 N m (1.11 x hub) in an extension fall is omitted. |
| C24 | upheld | "Promising not met" and "Disproven shown for no axis" agree with the rerun; shaft still passes with the link (0.91); the list of what the mount needs omits the link sector's width. |
| C25 | upheld | Rerun identical: side 22 of 58 holds, all moves, 10 of 12 walking; forward-back 2 and 4; 540 and 1632 N. |
| C26 | upheld | 0.51 and 0.28 mm reproduce. |
| C27 | upheld | Rerun identical: 5600-13900, 32000-83000, 89000-237000 bends; same order-of-magnitude caveat as C14. |

Rounds: 1: 10 upheld, 9 weakened, 5 refuted. 2: 17 / 7 / 3. 3: 21 / 6 / 0. Stopped on the cap of 3. Round 3's findings are accepted
and not fixed in the package (`responses/response-3.md`): link sector width, shaft moment span (0.85 to 0.91 of allowable, still
passing), no conduit part for 3.18 mm cable, the chest lever, the side run at half the play budget.

## My mistakes

- Took a helper's room result without checking what it had modelled: a 20 mm side shaft with no bearings. Athena caught it in round 1.
- Wrote "turned over guides" for a 62 degree out-of-plane tendon without designing a guide. Round 2.
- Left the link's pull off the bearings, then shared it equally between them. Rounds 1 and 2.
- Hardcoded two pass flags in the scorer. Round 1.
- Did not vendor dg-007's geometry code, which the ticket's lessons asked for, so `room.py` never ran in the referee's copy.
- Wrote some tests after the code they cover.
- "Cable life at walking cycles" is not done: the spine is locked in gait, so walking cycles tension without bending, and no cycle
  count or tension-fatigue data were read.

## Questions for Joe

The three decisions above. Plus: (4) should the side preload go from 300 N to 540 N in the pivot bench plan? Recommend yes as a test
point. (5) Should the hip actuator positions (record 0010) be settled before the spine mount is drawn? Recommend yes: they compete for
the same space.

## Run facts

Daedalus on Fable 5.2; three Opus helpers in P2 (room, twist loads, sources); Athena on Sonnet, 3 rounds, about 5 minutes each. P1
13 of 45 min; P2 + P3 about 130 of 240 min (`fy agents verdicts`). Branch `claude/project-thread-he1d85`. Ticket sha256 6af859bde139.
J1 was answered by Daedalus under Joe's standing rule of 2026-12-09. Every maker and literature number read this run is a fetch summary.
Pictures: `package/figures/summary.png`, `drive_forward_back.png`, `drive_side.png`, `drive_twist.png`, `reach.png`, `room_pelvis_side.png`.
