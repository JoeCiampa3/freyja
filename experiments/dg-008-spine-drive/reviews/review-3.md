# Athena review 3: dg-008-spine-drive (commit e6706adc808fd710ff01f9c16ac040860f4ed042)

## What was rerun

- In a scratch copy of the export: `vendor.py --check`, `loads.py`, `twist_loads.py`, `interface.py`, `routes.py`, `score.py`,
  `figures.py`. No difference from the committed package (`diff -rq`, `__pycache__` excluded). 19 tests pass.
- `room.py` not run: `inputs/meshes/` absent, and it imports `meshlib` and reads data from `experiments/dg-007-spine-column-r3/`, which
  is not in the export. The ticket says to vendor other-goal code before round 1. Third round, still not done. Every clearance in C11 and
  C22 is read from committed JSON, not reproduced.
- Own checks: shaft stress with the link's pull and at the real bearing centres; axial space for the link's input sector from `room.py`'s
  dimensions; conduit parts against `inputs/maker/cable.md`; the chest conduit's bend against `travel_mm`.
- Not verifiable here: adr-0056 values (other branch) and every `fetch-summary` number. One figure inspected (`drive_side.png`).

## Findings

**1. The link's input sector in the room model is not the one the link claims need (C11).** `room.py` `link_t` 12 mm is "four 3.18 mm
grooves at 3 mm pitch". A 3.18 mm cable does not go into grooves at 3.0 mm pitch, and C17 rejects two cables a strand in favour of three.
The axial space between the tendon sector face and the bearing face is 15 mm on both shafts (forward-back 15 to 30 mm from centre; side 6
to 21 mm).
- Strands in separate grooves, the package's own convention: 6 grooves, at least 19.1 mm of cable alone. Overlaps the fitted bearing by at
  least 4.1 mm on each shaft.
- Both strands sharing 3 grooves (geometrically possible: about 84 deg of arc each): 9.5 mm of cable; at 3.5 mm pitch about 10.2 mm plus
  two flanges. Marginal in 12 mm, not designed.
Neither is modelled. The fitted bearings are also the 6905s that C12 fails.

**2. Shaft stress uses the wrong moment span (C12, C23).** `interface.py` uses `w * span / 4` with span 30 / 60 / 90, but in `room.py`
`span` is the clear distance: bearing centres are 39 / 69 / 99 mm. At 69 mm, forward-back is 0.85 of allowable, not 0.83. Adding the
link's 5569 N at 21 mm off mid-span: 0.90 to 0.91 toward the pelvis zones (side 0.58 to 0.59). The shaft still passes. It reaches
allowable at about 278 N m, not the 306 N m of C23.

**3. No conduit in the repo's maker data can carry the conduit rows (C18, C19, C20).** `cable.md` lists housings of ID 1.3 to 3.0 mm, the
only force rating being 1000 N on a 1.5 mm cable (KIPP). The bend links are 3 x 3.18 mm per strand at about 1.34 kN per cable. A 3.18 mm
cable does not fit a 3.0 mm ID. Every "conduit" reach for the bends is for an unsourced part. S5 in `score.py` is a hard-coded `True` for
the module only; idlers, equaliser and conduit are not scored.

**4. The chest lever is weaker than it reads (C19).** The column adds 57.07 deg of bend in full flexion, which is where the governing
3931 N occurs. A conduit of "45 deg of bend" from the chest is therefore not available in that pose, so the "R 75 at 45 deg passes at
expected friction" and "R 83 mm" figures do not apply to it. At 90 deg the needed R_in is 117 mm (side 110). `room.py` found no position
for A2, whose back sector is R 87.7. A 117 mm radius disc was not measured and is unlikely to exist.

**5. The play budget is spent entirely by the link (C18).** With half the budget left for the motor's reducer and coupling, the runs halve:
side 96 mm at the bound against 130 mm to the pelvis cavity (forward-back 156 mm, still over 147). C18 says the whole budget is spent; it
does not say the side result then fails.

**6. Outside the claim list.** Draft 0057 says the bend motors "have to ride on the pelvis". The package does not show that: no pelvis
route passes the bearings (C12), none is complete (C18), and the chest is "not shown", not disproven (C19). The ticket's "cable life at
walking cycles" (S3) is still untested: no walking cycle count, and `data/duty.json`, cited by the proposal, does not exist. No axis meets
"Promising" for the bends; "Disproven" is shown for none. Both are stated correctly in C24.

## Against earlier rounds

The refuted items of review 2 are now addressed in the text: side tendon guides declared undesigned (C11), offset bearing sharing and
bound friction (C12, rechecked), pelvis zones on the column side (C18), and the DM20 quotation (C21).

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
