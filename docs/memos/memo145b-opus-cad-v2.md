# Memo 145b: Opus bench rig, version 2

STATE: not run. Side branch (`claude/project-thread-n36n2e`); neither `fy state` nor `fy test` was run on it, and CONVENTIONS has no row for `cad/spine_bench_opus/`. Both are due before any merge.

## Decision summary

- Joe reviewed version 1 on 2026-12-22 and asked for a version 2 in a separate Fusion file. It fixes every fault from that review that the bench can fix. Version 1 and Joe's model are unchanged.
- The side stop straps no longer block forward bend: it stops at 12.75 deg (version 1: 6.72; range 12.74).
- Two forward straps at +/-15 mm replace the midline one. They resist up to about 21 N m of side roll. The cost: 11.7 deg forward when also bent fully sideways.
- Every bolt in our own aluminium parts sits at 1.5 d or more from an edge (version 1: 0.5 d at worst by the same check).
- Each vertebra is one print with the canal filled; under 0.7 % of its surface is thinner than 2 mm (version 1: 4.7 and 5.9 %).
- Every cable end and strap lands on a flat 10 mm aluminium frame plate. Hand estimate at the forward stop: 136 MPa, against about 276 MPa yield for 6061-T6.
- Built in Fusion on 2026-12-22 and saved as "Freyja L45 Bench (Opus v2)" in the project "Freyja": 172 of 172 parts match the offline volumes within 0.01 %, one body each, no timeline errors, 410 s. The pivot is a ball joint without limits, so dragging L4 there passes the stops and the cables do not follow. The collision check was run offline only.
- Nothing here changes `l45_layout.json`. **Its side strap anchors still carry the fault**, and any other build that uses them will stop at 6.7 deg.
- **Two findings go beyond this model:** the bench cannot reach its stops on locked cables, and each left and right cable pair needs something to balance it in side bend. See "Findings on the test plan and the drive".
- What would change this: memo 144's cable positions, if Joe accepts them. The outlines in `design_v2.py` then need adjusting before a rebuild.

![The whole rig](memo145-assets/v2-whole.png)
![The joint from behind](memo145-assets/v2-joint.png)

## Checks

`review_checks.py` was written first and fails on version 1 in all three parts; version 2 passes.

| Check | Version 1 | Version 2 | Rule |
|---|---|---|---|
| Pure forward bend before a strap is taut | 6.72 deg | 12.75 deg | 12.74 deg range |
| Side limit at 0 / 6 / 11 deg forward | 4.31 / 0.45 / 0 deg | 4.31 / 4.42 / 4.70 deg | 4.3 deg, 0.3 deg early allowed |
| Least bolt edge distance | 0.50 d | 1.5 d | 1.5 d |
| L4 / L5 print surface under 2 mm | 4.67 / 5.89 % | 0.62 / 0.52 % | under 1 % |

`check.py` now draws the straps between their seats in every pose. Over 23 poses nothing touches except the spinous pads at the back stop, which is their job. Least clearances over the range: L4 to L5 print 1.91 mm at the seven poses measured (version 1: 0.69), stop fin to its slot 0.89 mm, cup plate to dome plate 0.19 mm.

## Findings on the test plan and the drive

Found while answering Joe's question about the unequal back and front levers (`locked_cables.py`).

1. **The bench cannot bend far on locked cables.** Record 0056 tightens six cables against fixed adjusters. Bending forward, a back cable reaches its 8336 N breaking load at 0.73 deg (1.0 deg at 0.7 x the rope modulus); back 1.88 deg, side 1.57 deg. So B3 (drive to each stop, 100 times) and C1 (+/-3 deg on the cables at preload) cannot run as written. The unequal levers are not the cause: any locked pair does this. Phase A, on the centre tie, is unaffected. The likely fix is a hand-turned stepped pulley (0.57) on the fixture that lets one pair out as it takes the other in.
2. **Side bend sets the left and right cable of a pair against each other.** At 4.3 deg one back cable needs 0.67 mm more and the other 0.68 mm less; the front pair the same. On one pulley they would fight, and it adds up over the levels. A balance bar or a loop over an idler would share the load. A text search of the round 3 spec, the drive report (memo 137) and the construction report (memo 144) found none. Memo 144's wider back pair (13 mm) would raise it to about 1 mm.
3. Forward bend alone is matched: back 10.77 mm out, front 6.20 mm in, 0.06 mm from the 0.57 pulley at worst.

## Sketch: hand-turned shafts and pivoting bars

![Sketch of the hand-turned shafts](memo145-assets/hand-shaft-sketch.png)

`sketch_drive.py` draws it under version 2. It is a sketch: the bearings, locks and riser bolts are not worked out, nothing is sized, and record 0056 is unchanged.

- **Forward-back shaft.** One rocker, back arm 48.8 mm and front arm 28.4 mm. It turns 12.7 deg, the same as the joint. With 28.4 mm the front pair stays within 0.024 mm of matched over the range; at 27.8 mm it would end 0.14 mm loose, because on the bench the cables also slant between L5 and the rocker. On the robot the turn is too large for a rocker and needs the round sectors of memo 137.
- **Side shaft.** The side cables need their own: 2.33 mm out and 2.34 mm in at 4.3 deg. Two equal arms. This is a second shaft, which finding 1 did not say.
- **Pivoting bars**, one under each back and front pair, tilt by the side bend angle whatever the spacing.

| Back pair spacing | Travel each way at 4.3 deg | Extra tension if not shared, bench cable lengths |
|---|---|---|
| +/-9 mm (today) | 0.67 mm | about 8.6 kN |
| +/-13 mm (memo 144, proposed) | 0.97 mm | about 12.4 kN |

- **Cost.** Shared pairs no longer resist side bend. Side stiffness on locked shafts falls from about 382 to 322 N m/deg at L4/5 (16 %), so record 0056's side prediction (377) would need restating.
- **On the robot** the side bend of all nine levels adds up: 31.4 deg each way (spec table). At full side bend a bar would tilt about 33 deg and each cable shift about 4.9 mm at +/-9 or 7.1 mm at +/-13. A loop of cable over a small wheel suits that better than a bar.

## What changed

- **Frame plates.** One flat plate a vertebra, parallel to the pivot plates as on Joe's bench. Bushes, straps, stop parts, tower and riser all bolt to or seat in them.
- **Clamping.** Four M3 screws run from each pivot plate through the print into the frame plate, so the centre tube is clamped metal to metal.
- **Back stop.** A 4 mm fin under L4 meets a pad in a slotted aluminium block on L5; the block also carries L5's two back cable mouths.
- **Lever.** A cross-shaped hub with four 20 x 40 extrusions, after Joe's rig.
- Both front cable mouths use the layout's larger setback (5.25 mm).

## Still weak

- The frame plates are 10 mm. In the column the next joint leaves 5 mm, so this load path suits the bench and is not yet a design for the robot.
- The side straps sit 46 mm out from the centre, outside the bone shape. The prints look less like bone than version 1's.
- Stresses are beam formulas on the plate sections with holes; no stress concentration, no FEA. The print itself was not re-estimated.
- The cup still thins to about 0.02 mm at the back of its mouth. The load cell reads the squeeze in phase A only.
- Load cell, disc springs, extrusions, screws and cable fittings are generic envelopes.

## Tolerances chosen

1.5 d is the low end of the usual rule Joe named. The 2 mm wall and 1 % share were set before version 2 was built: about five 0.4 mm print lines, with room for edges and screw tips. The 0.3 deg strap allowance is record 0056's stop tolerance. None was changed to pass.

## Addendum: version 2 in the body mesh, and what it buys beyond phase A (2026-12-23)

`body_fit.py` moves the body mesh and the fitted bones into the bench frame with the layout's own transform and measures the 113 parts that belong
in a body (fixture, phase A tie, cable ends and adjusters left out). Results in `body_fit.json`; picture in `memo145-assets/body-fit.png`.
Geometry only, neutral pose, surface sampled about every 2 mm.

- **L4 comes out through the back skin by up to 11.1 mm** (frame plate back edge, x -74.5 against skin at about -63). The printed stub is 9.6 mm
  out, the forward strap pads 6.9, the stop fin 6.0. L5's stub is 0.7 mm out and its frame plate 0.7 mm inside.
- The fitted bone tips are 8.8 mm (L4) and 14.4 mm (L5) under the skin, at x -59.2 and -60.8; L3's is 5.2 mm. So L4 reaches 15 mm further back
  than its bone. I set the plate and strap positions without checking the skin: my mistake.
- With 5 mm of cover L4's back edge has to come in about 16 mm. The forward straps then sit near x -51 instead of -64, which raises their load by about
  a quarter for the same stop moment (load goes as 1 / lever).
- Sideways there is no skin problem, but the ears stand up to 34 mm outside the bone (side straps at z +/-46), room the spine allowance does not have.
- L4's forward strap ends stand up into the space of L3's spinous process, so this strap layout does not stack from level to level.

Reuse for the cable phases of record 0056 (unchanged). Corrected in memo 145c: on memo 144's cable positions the dome plate and cup plate carry the cable ears, so they are reusable only if cut to the new outline.

| Needed for | Parts |
|---|---|
| A and later | dome plate, cup, cup plate, tubes, base, riser, lever, weights, indicator |
| A only | centre tie, its springs and seats |
| B and C, positions not settled (memo 144) | frame plates, printed vertebrae, bushes, cables, terminals |
| B3 (stops) and C1 (wear), not designed | the two hand shafts; a motor for C1 |

B1, B2, B4 and B5 can run on fixed adjusters inside the small angle found above; B3 and C1 cannot.

One correction to my wheel idea: a wheel that fits between the two cables of a pair is at most 18 to 26 mm across, against the 100 mm (50 mm bend
radius) the spine spec asks of a 4 mm cable. A short pivoting arm with the cable ends pinned to it does the same job without bending the cable. Not sized.

Bones in the picture: BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 Japan; pelvis NIH 3D (Visible Human female); see `data/skeleton/ATTRIBUTION.md`.
