# Athena review 1: dg-017-human-shoulder, commit aadabb2e

## What was run

Scratch venv from requirements.txt (numpy 2.4.6, scipy 1.17.1), copies of the package under `_athena/`.

- Byte-identical on rerun: joint_centre, paths, rhythm, cone, girdle_loads, gimbal_loads, drive_check, check_hinge. `hinge.py 110` gives the same axis, point, misses and two-of-three seeds. `fit.py hinge free 10 0 40x52x26 2`, `fit.py fixed u1 25 0 none 1` and `fit.py hinge free 25 0 none 1` give the same numbers.
- Stored layouts re-evaluated on all 799 required directions (the package scores 72; check_fit 42). check_fit repeated on 107.
- Not rerunnable: `ball_moving.py` (needs `experiments/dg-016-shoulder-rework/`, not in the export) and `build_room.py` (envelope cache). The memo 166b "31 mm" is read from the memo, not recomputed.

## Findings that change a decision

**1. The hinge's speed is under-sampled (C15, C16).** gimbal_loads.py takes 90 strokes of 80 to 100 deg from a 15 deg thinned set, seed 0. The same `run`, `stroke` and 1.75x slow-down rule, on 500 strokes drawn from all 799 required directions:

| arm, stroke | hinge speed max, deg/s | share of strokes over 150 rpm at 3.33:1 (270 deg/s) |
|---|---|---|
| empty, 80-100 | 326 | 0.6 % |
| empty, 100-180 | 346 | 1.0 % |
| 1 kg, 80-100 | 265 | 0 % |
| 1 kg, 100-180 | 281 | 0.2 % |

The claim is 205 (empty) and 166 (1 kg). 346 deg/s is 192 motor rpm: 128 % of the 150 rpm rating and just under the 195 rpm no-load speed. Hinge torque reaches 27.7 N m (claim 24). Roll's motor reaches 96 % of rated torque with 1 kg (claim 83 %).

**2. rhythm.py's rule is discontinuous overhead (C7, C15).** The elevation-plane angle is undefined with the arm straight up, but the rule depends on it. At elevation 150, 170 and 179 the hinge angle runs from 0 to -80.7 deg as the plane goes from -90 to 0 deg (+90 gives -42.6). That is the whole hinge travel for a near-zero arm movement. 13 required directions are above 150 deg and 4 above 170. A stroke passing near the pole without the slow-down rule asks the hinge for over 1300 deg/s.

**3. The "no motor on the moving part" result is a search artefact (C17).** The package's own `muscles.py ... R 0 2` (nothing changed, one more seed) gives a 33.6 mm rib dent, overlap 0.4, skin 0, against "42 mm or more". The 69 mm flat motor with the axis tilt cap, slide and radius relaxed gives 25.0 mm (one seed, overlap 0.5), against 48. That pose is tilted about 70 deg, so it needs turning wheels, as the muscle drives already do. 25 mm equals the package's fixed-joint figure.

**4. The fixed-base comparison is under-searched (C11).** `fit.py fixed free 25 0 none N 0`, N = 2..5: 7.8, 11.6, 8.0, 7.9 mm; limit 35: 7.7. A larger DE (pop 25, 150 iterations) with limit 45: 6.5 mm; limit 60: 6.0 mm, rib dent 3.7 to 4.4, 26 deg margin, no directions lost. "Best found 8.3" is beaten. Separately, the winning hinge geometry with the base locked (same `v`, `Fit(False)`) gives 3.4, 6.5 and 3.3 mm of skin (seeds 2, 1, 3) with no directions lost on 72, at 2.6, 8.6 and 9.1 deg arm-to-pitch-axis. So the axis placement does buy the skin. What the moving base buys is the 26 deg margin that makes that axis admissible.

## Other checks

- C1: clavicle length and AC-to-joint distance are constant to 0.02 mm in all 18 recordings (rigid model links), so only one model angle can move the distance. Range 153.4 to 163.6 reproduces. The 12-person path, on the other hand, needs a radius of 140.6 to 176.4 mm about the package's own pivot.
- C2: the 17 mm is unsourced and `acr` is computed but never used. With 0 mm the width route gives 1.5 mm too far out, not 19. ANSUR II 365/1626 appears in no cited file.
- C3: the seven strokes reproduce. All pose pairs of 80 deg or more (elevation 0 to 150, plane 0 to 90, same function) give 27.3 / 32.5 N m, 68 / 55 deg/s and 16.4 / 18.7 W, so "at most" is slightly exceeded. Hold 19.55 N m reproduces at 1 kg riding (21.2 at 2 kg). The hinge harness assumes 3 kg riding.
- C4: `human_shoulder.yaml` has no ANSUR, Zhang or motor-rating entry, although joint_centre.py says its inputs are cited there. "Collarbone length" is cited as "several studies found by search".
- C5, C6: reproduce. C6 is in-sample (fitted and scored on the same paths, and the "12-person" path contains the one man's plane term, `Human.group`). The hinge had four free parameters; the collarbone's pivot was fixed.
- C9: holds on 799 directions for seed 2 (2.4 mm, 0 % lost, 36.4 deg). Against the one-man path it is worse than memo 166 reaching (24.6 vs 22.6) and overhead (41.6 vs 33.1).
- C10: on 799 directions seed 1 gives 5.1 mm and loses 0.6 % of directions; seed 3 loses 0.6 %. Without the carried-skin allowance the range is 2.6 to 6.8 mm.
- C13: the 18.5 mm comes from roll's turning wheels (the part 73 to 89 mm along the pitch axis). The pitch wheel itself needs 13.1. Seeds 1 and 3 need 13.4 and 12.4.
- C14: geometry reproduces; the crossing point is 16.6 mm under the skin shell and 24.5 mm outside the ribs. No turning wheel, rope twist over 81 deg of hinge travel, or hinge bearing is modelled.
- C18: seed 2 reproduces (0.4). But the lattice ends 190 mm below the joint, one motor sits at z = -169, and 25 to 29 % of its surface points are outside it. `mode="nearest"` then extrapolates the rib and spine fields. No overlap with the carried parts over hinge travel.
- C21: the 13/37/19 and 7.7 come from a re-fit with a 30 mm limit, not the chosen layout. Its skin (7.7; 8.3 on 799) is worse than the fixed joint's 7.1 (7.4), and 14.4 without the carried-skin allowance. Neither is stated. The chosen layout unchanged, with the joint 25 mm in, misses by 29/59/50.
- C22: hinge beats fixed in three of four variant pairs at 2000 N (76.2 vs 74.5, 80.0 vs 76.8, 25.6 vs 24.9) and loses only the single-seed 8-cable pair (81.2 vs 83.2). Seed spread is up to 7 points. At 1000 N it gives 69.8 vs 50.9. The kill line (95 %) is missed either way.

## Against the ticket (not claims)

- Stage 1 asks to check Joe's own picture of the anatomy and say where it holds. I found no such section in the package.
- Stage 2 asks for requirements ranked by how much motion each part buys. There is no ranked list.
- "Promising" needs every power path and part placed. Roll's ropes, hinge bearings and the motor-to-hinge routes are not, so it is not met.
- The proposal says the same skin rule is applied to every layout. The hinge rows get an extra carried-skin allowance (`skin_static` is the like-for-like number).

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 153.4-163.6 reproduces, but from rigid model links; the 12-person path spans 140.6-176.4 mm, so no general sphere. |
| C2 | weakened | "19" rests on an unsourced 17 mm offset (without it 1.5 mm); "34" is the mesh rig alone. |
| C3 | weakened | Seven strokes reproduce; other strokes of 80 deg or more give 32.5 N m, 68 deg/s, 18.7 W; "no power" needs a brake. |
| C4 | refuted | ANSUR II, Zhang and motor ratings are outside numbers with no entry in the yaml. |
| C5 | upheld | paths.py rerun is identical; pivot held at one point. |
| C6 | upheld | hinge.py rerun identical, two of three seeds; in-sample. |
| C7 | weakened | Misses reproduce, but the rule jumps 0 to -81 deg with the arm overhead, so it cannot run as written. |
| C8 | upheld | cone.py identical: 95.7 to 81.9 (blade), 93.5 (two hinges). |
| C9 | upheld | Seed 2 holds on all 799 directions (2.4 mm, 0 % lost); the fixed row reproduces. |
| C10 | weakened | On 799 directions: up to 5.1 mm (6.8 like-for-like) and seeds 1 and 3 lose 0.6 % of directions. |
| C11 | weakened | Fixed base reaches 6.0 to 7.7 mm, not 8.3; the hinge geometry locked gives 3.4 mm, admissible only if the 26 deg margin is dropped. |
| C12 | upheld | check_fit on 107 directions: 2.8 mm, 0 ml overlap, 18.4 mm; shares room fields. |
| C13 | weakened | 18.5 reproduces but is roll's turning wheels (pitch wheel 13.1); other seeds 12.4-13.4. |
| C14 | weakened | Tube clearance and 4.7 mm crossing reproduce; the rope path over "one pair of turning wheels" is not modelled. |
| C15 | refuted | Hinge needs up to 346 deg/s and 27.7 N m, not 205 and 24; 24 is also not "as much as" roll's 16.7. |
| C16 | refuted | Hinge motor reaches 192 rpm against 150 rated on required strokes; roll 96 % torque, not 83 %. |
| C17 | refuted | Package's muscles.py, new seed: 33.6 mm (not 42 or more); relaxed 69 mm flat motor: 25.0 mm (not 48). |
| C18 | untested | A quarter of one motor's surface lies outside the lattice in the passing seed, so ribs and spine there are extrapolated. |
| C19 | upheld | check_fit: 57.4 vs 37.6 mm at 45 mm travel; 31 is as memo 166b states. |
| C20 | upheld | check_fit on 107 directions: 89 deg, 87 %, 2.6 deg. |
| C21 | weakened | It is a re-fit, not the chosen layout (that gives 29/59/50); its skin is worse than fixed (14.4 vs 7.1 like-for-like). |
| C22 | weakened | Own data shows the moving socket ahead in 3 of 4 pairs; "no improvement" rests on one single-seed pair; dg-016 code absent, not rerun. |
