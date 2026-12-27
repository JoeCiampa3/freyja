# Athena review 3: dg-017-human-shoulder, commit 10f1f6c81a13

## What was run

Scratch venv (Python 3.13.18, numpy 2.4.6, scipy 1.17.1), package copied inside the scratch directory; originals not touched.

- Rerun, identical to the stored JSON: joint_centre, paths, rhythm, cone, girdle_loads, gimbal_loads, drive_check, check_hinge, check_all, `hinge.py 110`, check_fit (hinge seed 2, fixed u1), `fit.py hinge free 10 0 40x52x26` seeds 1-4, `fit.py fixed u1 25 0 none 1`, `fit.py fixed free 60 0 none 2 0`. The two stale check files of round 2 no longer differ (checked for hinge-2 and fixed-u1).
- Not rerun: ball_moving.py (imports dg-016 code, absent), build_room/build_cage/extract_recordings (inputs absent).
- New runs: C21 seeds 2 and 3 (hinge and fixed); motors.py, 9 new seeds or cases, two of them with 45 mm side-fall travel; muscles.py, 2 seeds; cage_motors.py seeds 1 and 5.
- Own code: gimbal loads with the fitted axis offsets included, and on 3 x 1000 strokes per span and load; all 317 pose pairs >= 80 deg for the collarbone, riding mass 1 and 3 kg; rule gradient on the 799 directions; locked-hinge travel on all 799; the C14 rope run with 2 mm radius; C18 motors against the no-hardware zones.

## Findings

**1. The load harness ignores where the axes are (C15).** `gimbal_loads.run` uses only the pitch axis's direction; both axes pass through the shoulder centre. So "memo 166's layout asks 14 and 16 N m" equals today's by construction and is not a computation of that layout. With c1, c2 included, the `fixed-u1` re-fit (the package's stand-in for memo 166) asks 14.8 and 16.8 N m (40-80 deg strokes: roll 123 % of rated). The hinge layout's offsets are small: 11.8 / 18.2 / 24.2 N m, pitch hold 9.3 against today's 8.7 (claim "within 0.3"). No conclusion flips.

**2. Sample size (C15).** The 400-stroke numbers reproduce exactly. On 3 x 2000 strokes per load: hinge 24.3-24.8 N m, 213-217 deg/s; roll 18.2-19.3 N m, 239-242 deg/s; pitch 12.2-13.8 N m (claim 11). Roll motor 90-96 % of rated.

**3. C17's numbers are at zero side-fall travel, and do not say so.** Every stored motor case has travel 0. With 45 mm, one seed each: one AKE60-8 needs 38.9 mm (claim 25), one AKE80-8 55.3 mm (claim 46). The negative result is stronger with the fall counted; the "goes in with 25 mm" figure is not usable for a layout that must survive the fall the ticket names. At travel 0 the claim now holds: new seeds give 47.6, 46.1, 46.5 (one AKE80-8), 73.4 with 0.6 mm overlap (two), 25.4 and 25.1 (one AKE60-8), 39.6 (two), long drives 40.5 and 43.5.

**4. C3.** Seven strokes reproduce. On all 317 pose pairs >= 80 deg: 27.3 N m, 68 deg/s, 17.9 W empty; 32.5 N m, 55 deg/s, 20.3 W with 1 kg (the claim's "19 W" is low by about 1 W). All of it assumes 1 kg riding on the collarbone, an untagged assumption; gimbal_loads.py assumes 3 kg riding, and at 3 kg the same strokes give 34.0-35.8 N m empty, 37.3-39.2 with 1 kg.

**5. Small errors.** C6's "9 mm" reaching is 8.4 in hinge-110.json. human_shoulder.yaml still has no AK10-9 entry (98 x 61.7 mm, used by hinge.py). C14's "straight run is clear" is computed by no package script; I computed it (48.8 mm to the tangent point, both tangents, 2 mm radius, no hit on turning wheels, roll wheel or arm over 289 poses): it holds.

## Against the ticket (not claims)

- "Promising" is not met. The layout needs the ribs in 18.6 mm (58.5 with 45 mm of side fall), a skin that moves with the blade, and three motors with no place in today's body; C18's fit is in an empty cage, with no rope route from there to the hinge. That is more than one named concession.
- The "Disproven" branch asks for the best few layouts, how far each misses in numbers, and the smallest change that closes it. claims.md and requirements.md give one chosen layout and no such table.
- Scorer items absent: hinge bearings, turning wheels at the hinge crossing, motor-to-hinge ropes, roll's path, serviceability. C14 says so for part of this.
- The requirements rank (blade hinge first) rests on the 12-person path, on which the hinge is fitted; on the one man the two-hinge collarbone wins (1/7/7 against 13/15/14). The package states this.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical: 18 recordings, 153.4-163.6 mm; 12-person path 140.5-176.4 mm about the pivot. |
| C2 | upheld | 6.7 and 1.7 mm reproduce; rig 158.9 matches memo 154's script; ANSUR figure stays unchecked and is flagged so. |
| C3 | upheld | Rerun identical (25.9/30.8 N m, 64/52 deg/s, 14.9/17.2 W, 19.55 N m hold) at the stated 1 kg riding; wider power is 20 W not 19, and 3 kg riding adds 6-9 N m. |
| C4 | weakened | AK10-9 size is an outside number used in hinge.py with no yaml entry; immaterial to any claim. |
| C5 | upheld | paths.py rerun identical: 23/26/36, 1/7/7, 46/74/101, 25/44/59, tilted 23/31/36 and 11/16/11. |
| C6 | upheld | hinge.py 110 rerun identical, two of three seeds, 84.3 mm; in-sample; "9" is 8.4. |
| C7 | upheld | Misses reproduce; gradient on the required directions <= 1.14 except the hanging pole itself (arm azimuth undefined, hinge near 0); neighbour pairs 1.06. |
| C8 | upheld | cone.py identical: 95.7 to 81.9 (blade), 93.5 (two hinges). |
| C9 | upheld | Fit and check_all reruns identical: 2.1 mm (2.4 like for like), none lost, 28.7 deg; fixed 8.3 mm, 33/47/80 and 17/22/40. |
| C10 | upheld | All four seeds refit identically; 2.3/2.1/5.5/2.3 mm, like for like 3.5/2.4/6.0/4.1, dent 16.1-18.6, none lost. |
| C11 | upheld | Fixed free 60 mm rerun 6.0 mm; locked hinge geometry 3.3-5.9 mm at 4.0-7.7 deg. |
| C12 | upheld | check_fit identical: 2.8 mm, 0 ml overlap, 18.0 mm, 42 directions; shares the room fields. |
| C13 | upheld | 18.6 mm reproduces; holds at zero side-fall travel only (C19 gives the fall). |
| C14 | upheld | check_hinge identical (0 ml); my separate rope-run check is clear. |
| C15 | weakened | Hinge, roll, pitch figures reproduce, but the "memo 166 layout 14/16" is today's harness with the offsets dropped (14.8/16.8 with them), pitch hold differs 0.6 not 0.3, and pitch reaches 12-14 N m on larger samples. |
| C16 | upheld | drive_check identical; my 1000-per-span samples give roll 90-96 %, hinge torque 66-68 % and speed to 81 %; 40-80 deg 115-117 %. Rotor inertia (about 3 %) omitted. |
| C17 | weakened | Holds at zero side-fall travel (new seeds agree), which the claim does not state; with 45 mm, AKE60-8 needs 38.9 mm not 25 and AKE80-8 55 not 46. |
| C18 | upheld | Seeds 1 and 5 rerun at 0.4 mm (the wheel alone); 5 of 8 stored pass; map reaches 330 mm; passing motors clear the zones where the zone lattice reaches (up to 27 % of one motor lies below it). |
| C19 | upheld | check_fit: 58.5 mm hinge, 37.1 mm fixed at 45 mm; memo 166b's table gives 31. |
| C20 | upheld | 94 deg, 89.3 % thinned, 92.0 % on 799, 4.0 deg. |
| C21 | upheld | My seeds 2, 3: 22-26/43-48/34-41 against 58/67-70/113; skin 8.3/11.9/12.7 against 7.4/6.9/7.2 like for like; 0.6 and 0.5 % lost. Note the fit keeps the room and scores a point 25 mm inboard. |
| C22 | untested | Stored files aggregate to 23.0-85.1 against 24.9-83.2 %, but ball_moving.py cannot run without dg-016's code. |
