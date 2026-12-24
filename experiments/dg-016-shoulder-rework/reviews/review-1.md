# dg-016-shoulder-rework, Athena review, round 1 (commit 21f0a52)

## Headline

1. **The lead layout does not exist on a two-sided body.** C20's roll motor crosses the midline by 7.8 mm (11.7 mm with its mount). The right roll motor and its left mirror overlap by 10.5 mm bare, 15.5 mm with mounts. No check in the package looks at the other side.
2. **C21's pitch "path" is not a cable path.** It is one straight line from the motor's centre to the joint centre (`layout.py`, the `pp is None` branch; `pitch_path.clear` is `null` in the JSON). The roll span ends at the pole idler that C16 says is 10.1 mm inside the arm's sweep.
3. **C23 was never computed, and its stated reason is false.** C15, C16 and C21 bind on the arm's sweep.
4. **The S4 fall row checks only axial travel.** adr-0025 D7/D8(b) also reserves a 15.3 degree rotation about the sternal pivot.
5. **The negative stands:** no layout takes a chest motor out of the ribs with a worked path. It is the positive content (the lead layout) that fails.

## What I ran

- Reran `p1_numbers.py`, `scorecard.py`, `layout.py` and `ball_socket.py` on a copy of the package, with numpy 2.4.6, scipy 1.17.1, matplotlib 3.11.1 and pyyaml 6.0.3 (the `requirements.txt` pins), and a fresh grid cache. All four JSON outputs match the package's (no difference above 0.1 %). The figure scripts were not rerun.
- My own checks used the package's `geom.py`, `scorecard.py` and `layout.py` functions and the repo's load screen. They were temporary scripts, removed afterwards; each is described where used.
- No circular validation found. `ball_socket`'s LP cross-check agrees in 40 of 40 poses.

## Checks behind the verdicts

**Mirrored parts (C20, C22).** Lead roll motor: centre (92.1, -38.5, -143.6), axis (0.899, -0.328, 0.292), y = 0 is the midline. I mirrored the cylinder in y and took the signed distance: -10.5 mm bare, -15.5 mm with the card's mount allowance. The pitch motor is clear (+123 mm). I then reran the roll search with the field also limited to the motor's own side (y < 0), pitch motor held where C20 puts it: no placement; best margin -1.9 mm (4 mm lattice, radius 250 mm). A different pitch station might free one. That was not searched.

**Lead paths (C21).**
- Pitch: `spans` is `[span(c_p, hub)]`, motor centre to joint centre. No drum, no tangent, no idler. The quoted 9.4 mm and 123.7 mm are properties of that line.
- Roll: the span leaves from the motor's outer radius (43.5 mm), not the 12.5 mm drum or the stepped idler, which have no position or volume. It ends at `idler_c`, which is C16's infeasible idler.
- "Both cables go slack" is a typed constant (`slack_in_a_side_fall_mm: 45.0`). For the 45 mm axial stroke it is right in sign (end-to-end distance changes -23.7 mm pitch, -33.6 mm roll). For the D7 rotation cases it is wrong: rotating the joint 15.3 degrees about the pivot, over 24 directions, changes those distances by -35.2 to +34.9 mm (pitch) and -29.1 to +27.1 mm (roll). These are centre-to-end proxies, since no tangent geometry exists. A closed cable asked to lengthen by about 30 mm is not slack.

**Rotation fall mode (S4; C2, C11, C13, C21).** The joint ball alone, rotated about the pivot, reaches the 2 mm rib gap at 13.8 degrees against 15.3 reserved, in 4 of 24 directions. This affects the baseline too, and the package does not report it.

**Axial stroke arithmetic (C2, C12, C15).** adr-0025 D7(c) reads "57 mm along the force, which is 60 mm along the member at a = 0.95". The package compares travel along the member (`-uc`) with 57. The right comparison is 45.0 vs 60 mm along the member, or 42.8 mm along the force. Then: cap 26.3 kN, not 25.0; C12's "70 kN" is about 74; C15's longest rider is 77.5 mm, not 80.5.

**Arm column (C23).** `scorecard.py#R_ARM_COLUMN` = 22 mm. I reran with 27 and 32 mm (upper arm +10 and +20 mm on diameter, if the hard column grows with it):

| column radius | pitch line | roll span | pole idler | AKE80-8 pocket |
|---|---|---|---|---|
| 22 | 9.4 | 5.2 | -9.3 | -6.2 |
| 27 | 6.3 | 1.8 | -14.3 | -6.2 |
| 32 | 3.4 | **-1.6** | -19.3 | -6.9 |

All in mm. The idler column is my own construction (largest sweep margin over 24 azimuths), so it reads -9.3 where the package reads -10.1. The roll span falls below the 3 mm `PATH_CLEAR` at +10 and goes into the sweep at +20.

**Pocket, other units (C10).** Every `PITCH_UNITS` entry at all 14 axes: AKE80-8 -6.2, AK60-6 -11.1, AK80-9 -18.5, AK70-10 -19.6, AK60-39 -25.8, AK10-9 -37.4 mm; the AKE60-8 +0.7. C10 holds. The proposal's "60 mm frameless with a stage" variant was not put on the card; `p1_numbers.json`'s screen at ratios up to 6 passes no small frameless unit, so I do not count this against C10.

**C11 and C13 at today's ribs.** The AKE80-8 at its "best place" already overlaps the joint ball by 6.1 mm and the wall by 6.2 mm. "0 mm of travel" is that overlap at rest, not a measured loss of stroke. The general point rests on the placements that do fit: 6.5 mm (15 mm relief), 16.0 mm (30 mm), 8.0 mm (AKE60-8). Only straight travel along the member was computed. The ticket's "could curve round the motor" was not tested.

**C24.** `STEP_RATIO` = 2 ([design]) caps the AKE60-8's roll ratio at 3.52. The package's own `p1_numbers.json` passes it at ratio 4.11 to 4.41 (u 0.938, efficiency 0.95). At ratio 4.37 I get u = 1.029 at efficiency 0.866 and 1.121 at 0.795. So the shortfall is about 3 to 12 % in u, not "demand at 72 %". Pitch holds: u 1.485 at any ratio up to 6.

**C1.** The largest sphere is 44.8 mm, its centre 22.1 mm from the joint centre. The farthest point of the 28.94 mm ball is 22.1 + 28.9 = 51.1 mm from that centre, so the ball is not inside it (6.3 mm out). The script takes a single maximum; nothing tests "only one pocket".

**C3.** `p1_numbers.json#/axis_least_angle_deg/collarbone_line` is 0.45 degrees. The 59.9 degrees is for the medial half-line only (`-uc`). As worded ("the collarbone line") it contradicts the proposal's own kill row.

**C6.** `drives/jnt.shoulder.yaml` (pitch `bend`) includes "the bend at P of memo 86's placement", and memo 86 rescreens each candidate at it. adr-0025's 2026-11-29 (5) is superseded on this point, so "the conduit's bend at the collarbone pivot is not placed" is stale. It is also in `scorecard.py` card A1's S1 reason. The other two reasons hold (both capstans read `r_max_mm`; memo 94b says pitch stays open).

**C17.** Length does block: even without the elbow, 124.2 + 10 + 94 = 228 mm against 101 mm. "Not diameter" is false by the package's own `by_arm_diameter`: the 58 mm roll tube has 0 mm of coaxial room today, 12 mm at +10 and 106 mm at +20. The elbow's 100 to 130 mm is an estimate, not tagged in the claim.

**C15.** One transmission shape only: motor in line with the screw, roll pulley 22 mm. "Smallest" and "43.7 mm too long" hold for that shape. Neither a motor beside the screw nor a smaller pulley was run, though the load and length arithmetic depends on both.

**C19 and C22, ball and socket.** The hanging arm is blocked at all 9 twists for the 6-cable winding layout (checked). But six is not the best winding layout: 8 cables give 86.5 % at 2000 N and 87.4 % at 2733 N, and hold 5 to 6 of 9 twists of the hanging arm. `drum_n6_r28` gives 88.3 % at 2733 N. So "at most 86 %" is false by the package's own JSON. The 2802 W is computed at a flat 2000 N on every cable against the gimbal's demand torques, so it is not like for like; the median pose needs 928 N.

## Against the ticket's text

- **Yaw is in the objective and no layout works out its path.** It appears only as a 94 mm unit in the A5 ledger. adr-0025's 2026-11-29 (2) calls yaw a custom actuator with an open concept. By the ticket's rule, no layout can be "promising" on that alone.
- **"What a fall does":** rotation modes missing (above). "What the motor and joint then take" (Joe 1) has no claim; `scorecard.json` has a mount force from a 5 mm [design] stop distance and nothing for the joint.
- **"Disproven ... how far each misses and the smallest change that would close it":** the misses are given; no smallest closing change is claimed.
- **"Pursue, park or drop" per candidate:** no claim states it.
- **+10 and +20 mm line:** computed for A5 only.
- **Frozen items:** no accepted record, skin or joint limit is changed. The rib relief (C12) and the arm specs (C24) are reported apart and costed.

## Checks that would settle the open points

- Every placement and path run with the mirrored side as an obstacle.
- Tangent-to-tangent cable geometry with each idler placed, its length evaluated over q1, q2, the axial stroke and the 15.3 degree rotation.
- A yaw path on the same card.
- `scorecard.py` and `layout.py` at column radii of 27 and 32 mm.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 44.8 / 22.1 mm reproduce; ball is not inside the sphere (51.1 > 44.8 mm); "only one pocket" is not tested |
| C2 | weakened | 45.0 mm reproduces; compared with 57 mm along the force instead of 60 mm along the member; cap is 26.3 kN, not 25.0 |
| C3 | weakened | 25.98 deg, 32.2 to 50.2 mm, 20.8 % reproduce; collarbone line is 0.45 deg from a required direction, 59.9 is its medial half only |
| C4 | weakened | 0.794 / 0.860 l and 1690 / 2340 g reproduce; memo 148's -8.2 mm is not in the copy, untested |
| C5 | upheld | rerun: u 0.689 / 1.111 pitch, 0.760 / 0.953 roll; preload 283.4 vs 280 N in the drive file |
| C6 | weakened | capstan radius and single pull cable confirmed; the pivot bend is placed (memo 86, drive file), so that reason is stale |
| C7 | upheld | rerun: u 0.853, 0.871, 1.029; efficiencies are assumed, as stated |
| C8 | upheld | rerun: 1.104, 0.972, 0.722, 0.769, 0.751; load screen only, the stepped idler has no place or volume |
| C9 | upheld | 0.380 l and 1140 g against 0.794 to 0.860 l and 1690 to 2340 g; motors only, pitch and roll only |
| C10 | upheld | rerun -6.2 / -14.5 mm; all other pitch units at 14 axes are worse (-11.1 to -37.4 mm) |
| C11 | weakened | "0 mm" is a motor already 6.1 mm inside the ball at rest; fitting cases give 6.5 to 16 mm, straight travel only |
| C12 | weakened | fits, travel and litres reproduce; the 70 kN cap uses member travel as force stroke (about 74 kN) |
| C13 | weakened | 0 / 6.0 / 17.5 mm reproduce; the 0 is again a rest overlap; straight travel only, no rotation or curved channel |
| C14 | upheld | recomputed 0.99 / 0.51 mm, 16.5 deg, 1.7 mm; zero differential follows from symmetry; the 2 mm take-up is not designed |
| C15 | weakened | 124.2 mm and 31 of 50 reproduce; stroke limit should be 60 mm (46.7 over); only an in-line motor at a 22 mm pulley was tried |
| C16 | upheld | rerun -10.1 mm, 0 of 24 azimuths; holds for the [design] 22 mm column and one station along u1 |
| C17 | weakened | length blocks (228 mm without the elbow vs 101 mm); "not diameter" is false, the 58 mm tube has 0 mm coaxial room today |
| C18 | upheld | rerun identical: 6 / 11 / 12.5 % plain, 57 / 84 / 86 % winding; stated as a search result |
| C19 | weakened | 127 to 159 mm, 2802 vs 287 W and the hanging-arm failure reproduce for six cables; 8 cables do better; power is not like for like |
| C20 | refuted | roll motor overlaps its left-side mirror by 10.5 mm (15.5 with mounts); no own-side roll place with that pitch motor (-1.9 mm) |
| C21 | refuted | pitch span is motor centre to joint centre; roll span ends at C16's infeasible idler; cables lengthen about 30 mm in rotation falls |
| C22 | weakened | the negative stands; the ranked lead layout collides with its mirror; "at most 86 %" is false (87.4 to 88.3 % in the JSON) |
| C23 | refuted | never computed; C15, C16, C21 bind on the arm sweep; at a 32 mm column the roll span goes -1.6 mm into it |
| C24 | weakened | pitch 1.485 and the +0.7 mm fit hold; roll 1.395 is set by the [design] step ratio, u is 1.03 to 1.12 at ratio 4.37 |
| C25 | weakened | -8.2 mm and 52.0 mm reproduce; "does not move the verdict" was tested on the pocket and ball travel only, not C20 or C21 |
