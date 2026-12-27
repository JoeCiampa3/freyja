# Athena review 2: dg-017-human-shoulder, commit 337d1324

## What was run

Scratch venv (Python 3.13, numpy 2.4.6, scipy 1.17.1), package copied under the scratch directory; the originals were not overwritten.

- Rerun, identical to the stored files: joint_centre, paths, rhythm, cone, girdle_loads, gimbal_loads, drive_check, check_hinge, check_all, `hinge.py 110`, `fit.py hinge free 10 0 40x52x26 2`, `fit.py fixed u1 25 0 none 1`, `cage_motors.py BBB 2`, `check_fit.py hinge-...-2`.
- Not rerun: `ball_moving.py` (dg-016 code absent), `build_room.py`, `build_cage.py` (envelope cache), `extract_recordings.py` (raw recordings).
- New runs of the package's scripts: motors.py (10 new seeds), muscles.py (9 new seeds), cage_motors.py (seeds 9, 10, 11), fit.py for the 25 mm case (seeds 2 and 3, hinge and fixed).
- My own checks: gimbal loads on 2000 + 1000 + 1000 strokes and on 40-80 deg strokes; rhythm.py's slope over all 799 directions; a harder fixed-base search (popsize 20, 150 iterations, 2 x 1200 Nelder-Mead, 4 seeds); the straight rope run of C14; rib dent per part; C18's passing seeds against the moving parts and no-hardware zones.

## Findings

**1. C17's negative result is false again.** `motors.py hinge-free-10-0-40x52x26-2 SS 0 <seed> 80`, nothing changed: seed 5 gives **39.6 mm** (skin 0, overlap 0.5), seed 3 gives 43.8, seed 2 47.6, seed 4 52.9. The claim is "46 mm or more". The package ran one seed (46.1). The other C17 figures hold: one AKE60-8 gives 25.1-25.4 mm in four of six new seeds (41 in two), long drives 38.6-41.9 mm. The search spread (25 to 41 mm on one motor) means no "no way was found" figure here is a floor.

Also: every `S`/`SS` placement is an AKE60-8 (catalog: 5 N m rated, 12.5 peak, 180 rpm). Roll needs 10.9 N m at 2:1 (218 % of rated, rms 7.5 = 150 %). None of the riding-motor dents comes with a drive check; roll would need about 4.4:1 or more, with its wheels unplaced. drive_check.py covers only AKE80-8.

**2. C15's comparison is false for speed.** The stored gimbal_loads.json has hinge 206 deg/s, roll 236, pitch 388.5. "24.1 N m, 206 deg/s and 39 W, more than either other axis" holds for torque and power only. On 4000 strokes the hinge reaches 24.8 N m and 216 deg/s, roll 19.3 N m, pitch 13.5.

**3. C16 covers only 80-175 deg strokes.** On the larger 80-175 sample roll's motor is at 96 % of rated (claim "at most 91"), hinge speed 80 % (claim 76). On 600 strokes of 40-80 deg at the same 180 deg/s peak (my extension; a short stroke at full peak speed is a high acceleration) roll needs 25.8 N m at the joint, 15.3 at the motor = 128 % of rated (peak rating 30 is not exceeded); hinge 30.4 N m. No ticket or package text says which strokes are required. Rotor inertia is omitted (AKE80-8 1472 g cm2; about 0.4 N m on roll, my estimate).

**4. C21 understates the skin cost.** Same commands, seeds 1-3, on all 799 directions, like for like: hinge 8.3, 11.9, 12.7 mm; fixed 7.4, 6.9, 7.2. The hinge is worse by 1 to 6 mm, not "no better", and seeds 1 and 2 lose 0.6 and 0.5 % of directions. The distance gain is robust (22-26, 43-48, 34-41 mm against 58, 67-70, 113).

**5. Two stored files in `data/check/` are stale.** `fixed-u1-25-0-none-1.json` and `hinge-free-10-0-40x52x26-1.json` do not come from the stored fits: rerun gives fixed skin 8.2 (stored 8.7), rib dent 14.1 (13.4), side fall at 45 mm 37.1 (37.6); seed 1 skin 2.8 (stored 4.0), dent 17.5 (15.4), 0 % lost when locked (0.5). The `-2` file, on which C12, C19 and C20 rest, reproduces exactly.

**6. What held up under attack.** Fixed base with the harder search: 6.1 mm at 60 mm axis freedom (two seeds), 7.8 at 25, 12.0 at the hinge's own 10 mm. So C9's and C11's hinge advantage is not a search artefact. C14's "clear" straight run was not computed by check_hinge.py; I computed it (both tangents to the 24 mm rope circle, 48.8 mm, no hit on turning wheels, roll wheel or arm over 195 poses, as a zero-thickness line). C18's five passing seeds clash 0 mm with the carried parts over hinge travel; about a quarter of one motor lies below the no-hardware-zone lattice (z < -190 mm) and is unchecked against zones.

## Against the ticket (not claims)

- "Promising" is not met: C14 itself says hinge bearings, turning wheels, roll's path and rope twist are not designed, and no motor-to-hinge rope route exists.
- requirements.md ranks the blade hinge first on the 12-person path alone. On the one man's path the two-hinge collarbone is 1, 7, 7 mm against the blade hinge's 13, 15, 14. Rank 1 versus 2 depends on the source, and the hinge is fitted on the paths it is scored on (four free parameters; the collarbone pivot is fixed).
- The scorer asks for torque, speed and power at every actuator for memo 166's layout too; gimbal_loads.json has today's joint and the hinge only.
- The hinge layout needs the ribs in by 18.6 mm and the shoulder skin allowed to move with the blade; both are concessions.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 18 recordings, 153.4-163.6 mm; I get 140.5-176.4 mm for the 12-person path about the package's pivot; model-rigidity caveat is stated. |
| C2 | upheld | 6.7 and 1.7 mm reproduce; the 185.8 tip vertex is unchanged in sculpt v3; ANSUR figure is flagged as recalled and stays unchecked. |
| C3 | upheld | girdle_loads rerun identical: 25.9/30.8 N m, 64/52 deg/s, 14.9/17.2 W, 19.55 N m hold. |
| C4 | weakened | AKE60-8 (69 x 25, used for C17) and AK10-9 sizes, and the 158.9 mm rig joint, are outside numbers with no yaml entry. |
| C5 | upheld | paths.py rerun identical: 23/26/36, 1/7/7, 46/74/101, 25/44/59, tilted 23/31/36 and 11/16/11. |
| C6 | upheld | hinge.py 110 rerun byte-identical, two of three seeds at cost 35.33; in-sample. |
| C7 | weakened | Misses reproduce and no jump on required directions, but slope reaches 1.14 deg/deg, not 1.06 (no script computes 1.06); 19 deg jump across the medial plane, outside the required set. |
| C8 | upheld | cone.py rerun identical: 95.7 to 81.9 (blade), 93.5 (two hinges). |
| C9 | upheld | fit reruns identical; check_all identical on 799: 2.1 mm, 0 % lost, 28.7 deg; fixed 8.3. |
| C10 | upheld | check_all: 2.3, 2.1, 5.5, 2.3 mm (3.5, 2.4, 6.0, 4.1 like for like), dent 16.1-18.6, none lost. |
| C11 | upheld | My harder fixed search gives 6.1 mm; locked hinge geometry 3.3-5.9 mm at 4.0-7.7 deg. |
| C12 | upheld | check_fit seed 2 identical: 2.8 mm, 0 ml overlap, 18.0 mm; shares the room fields. |
| C13 | upheld | Per part: turning wheels at the inner end 18.9 mm, pitch wheel alone 14.6. |
| C14 | upheld | check_hinge identical; I checked the straight run separately and it is clear (zero-thickness line). |
| C15 | weakened | "206 deg/s, more than either other axis" is false: roll 236, pitch 388.5. Torque, power and hold figures stand. |
| C16 | weakened | Within rating on 80-175 deg strokes, but roll is 96 % not 91 % on a larger sample, and 128 % of rated on 40-80 deg strokes at the same peak speed. |
| C17 | refuted | Package's motors.py, new seed: both motors on the carrier at 39.6 mm (claim "46 or more"); the motor used also cannot carry roll at 2:1. |
| C18 | upheld | Seed 2 identical; new seeds 10 passes, 9 and 11 fail; passing seeds clear the carried parts. Empty cage only, as stated. |
| C19 | upheld | check_fit: hinge 58.5 mm; fixed reruns at 37.1 (stored 37.6 is stale). The 166b figure of 31 was not checked. |
| C20 | weakened | 94 deg and 4.0 deg reproduce, but on all 799 directions 92 % are within wheel travel; 89 % is the thinned set. |
| C21 | weakened | Distance gain holds over three seeds; skin is worse than fixed (8.3-12.7 against 6.9-7.4 mm), not merely no better, with 0.5-0.6 % lost in two seeds. |
| C22 | untested | Stored JSONs aggregate to 23-85 against 25-83 %, but ball_moving.py cannot run without dg-016's code. |
