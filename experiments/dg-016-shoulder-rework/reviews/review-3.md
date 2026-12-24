# dg-016-shoulder-rework, Athena review, round 3 (commit 62fc591)

## Headline

1. **The negative survives.** No layout here takes a chest motor out of the ribs with a worked path, and I found none with mounts.
2. **The fit misses outside the ribs are wrong, by up to 4.1 mm, because the search has 14 trial axes.** Best margin for the AKE80-8 in the pocket with today's ribs is **-2.1 mm, not -6.2**. The bare 87 mm motor **fits** (+1.5 mm, keeping the 2 mm rib gap and the 5 mm shell; 5.0 mm of ball travel). The miss with mounts is smaller than the 3 mm `[design]` mount allowance. The claims header says a margin is "good to about 2 mm" and an untested axis "a little better"; that is false.
3. **C11 is false** (the pocket motor "overlaps the joint ball by 6.1 mm", "no travel"). The pocket is still dead on the fall: 1.5 to 5 mm of travel against 60.
4. **The 69 mm "smallest change" is about twice too large** (C31, C32). With the axis refined it fits behind the shoulder at 10 mm of rib relief (+1.2), is -1.1 at 5 mm, and fits bare at 0 mm (+0.4). The package says 15 mm.
5. **C22's ranking is inverted on its own measure:** the pocket 87 mm motor (2.1 short) is closer than the behind-shoulder 69 mm one (3.0 short). The fall, not the fit, separates them.

## Reruns

`p1_numbers.py`, `scorecard.py`, `layout.py`, `closures.py`, `smaller_pitch.py`, `ball_socket.py`, `fig_sections.py`, on a copy, with the `requirements.txt` pins and a grid cache built fresh inside the scratch directory (TMPDIR redirected). All seven JSON files match the package's (no difference above 0.1 %). `fig_layout.py` not rerun. No circular validation found. Temporary scripts, the rerun copy and the environment were removed afterwards.

One slip to declare: before redirecting TMPDIR I listed the file names in the system temp directory's `dg016/`, outside the scratch directory. I opened none of them and did not use that cache.

## Axis refinement (the main finding)

Same fields, same `best_cylinder`, same mount allowance and rib gap; only the trial axis was refined (more directions, then steps down to 1 deg about the best).

| Case | Package (14 axes) | Refined |
|---|---|---|
| AKE80-8 pocket, joint ball only, ribs today | -6.2 | -2.1 (axis -0.289, -0.925, 0.246; -2.3 at 1 mm sampling); bare optimum +1.48 |
| same, ribs in 4 / 8 / 15 / 30 mm | (15: +1.1; 30: +7.9) | -0.5 / +1.15 / +4.0 / +10.4 |
| fall travel, chest-fixed, ribs in 15 / 30 | 6.5 / 16.0 | 9.0 / 21.5 |
| fall travel, riding motor, ribs in 15 / 30 | 6.0 / 17.5 | 9.0 / 15.5 |
| roll motor beside it, ribs in 15 / 30 | -16.1 / -5.0 | -17.8 / -5.05 (still no) |
| AKE80-8 pocket at the mesh shoulder | -8.2 | -5.8 |
| AKE80-8 pocket, arm column 27 / 32 mm | -6.2 / -6.9 | -3.1 / -3.5 |
| AKE60-8 behind shoulder, clear of fall reservation, ribs in 0 / 5 / 10 mm | -4.0 / not run / not run | -3.0 / -1.1 / +1.2 |
| AKE80-8 behind shoulder, ribs in 0 / 30 | -14.6 / -2.0 | -13.4 / -0.3 |

These are lower bounds on the best margin: my refinement was local about a few seeds.

## Other checks

- **Bare motor, 14 axes, ribs today:** AKE60-8 behind the shoulder -0.09; refined +0.43.
- **C25's "+1.2 with the ribs in 30 mm"** at the mesh shoulder is not the place behind the shoulder. Its centre is (100, -87, -134), in front of the chest (`closures.json#/beside_the_fall_at_the_mesh_shoulder/30`). Restricted to x < 20 the margin is +0.6.
- **C5 against the card:** `scorecard.json#/A1/S3_loads/pass` is still `false`, because the pitch "conduit bound" row at the frozen drum is inside the pass test. Every cable layout is screened with the ratio free. The claim's numbers hold; the card was not corrected.
- **C16:** I moved the idler along u1. Stations 0 to 20 mm past the pole collide (-3.9 to -10.1); 30 to 50 mm clear by 0.5 to 1.1, under the 3 mm path clearance. The conclusion rests on that and on the strand crossing C3's column, not on the one station in the claim.
- **C32's "clears it by 2.9 mm"** for the line to the pole: 2.9 is under the package's own 3 mm `PATH_CLEAR` (`clear: false`). It is the same 2.9 in all ten cases, so it is a property of the endpoint and says nothing about the motor's place.
- **C19 hanging arm:** recomputed; 0 of 9 twists held at straight down, coverage 84.3 % at 2000 N.
- **C15:** 48 mm of the unit's length is `[design]` allowance, against a 12.9 mm miss. Only five frameless motors were screened, but no motor of positive length closes it under those allowances (75.9 + 14.5 against 77.5 allows about 1.6 mm).
- **C17 ledger:** yaw unit 94 + bearing 10 = 104 mm already exceeds the 101.1 mm coaxial room, for the baseline's arm too. Not stated. It does not change the roll screw verdict.

## Against the ticket's text

- **Yaw** is in the objective and nothing is computed for it (C27 says so). No layout, baseline included, can meet "every path worked out on published ratings".
- **"Smallest change that would close it"** is taken from 15 mm steps and 14 axes (C31).
- **"What the motor and joint then take"** (Joe 1) is not computed (C29 says so). Still open.
- **Frozen:** yaw at 48 V on a 24 V rating is now declared. Arm-spec levers are reported apart. Moving the ribs by 30 or 45 mm is not costed beyond litres at 15 and 30.
- **Checks that would settle the open points:** a continuous position-and-axis optimisation for every outside-the-ribs fit; a fit with the real mount drawn, since the verdict now turns on the 3 mm allowance; a joint and motor load from a stated stiffness; a yaw row at 24 V.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | rerun: 44.8 mm radius, 22.1 mm medial, ball 6.2 mm past; second pocket declared unsearched |
| C2 | upheld | rerun 45.0 mm; 1.25 x 540 / (0.6 x 0.04275) = 26.3 kN; with the [design] 2 mm rib gap |
| C3 | upheld | rerun: 25.98 deg, 32.2 to 50.2 mm, 20.8 %, 37.2 and 59.9 deg |
| C4 | upheld | rerun: 0.794 / 0.860 l, 1690 / 2340 g; memo 148's figure is declared unchecked |
| C5 | weakened | 0.689 / 1.111 / 0.877 reproduce, but the cited card still marks baseline S3 pass = false on the frozen-drum row |
| C6 | upheld | pitch_bowden and roll_bowden both r_cap 28.936; preload 280 N set against the check in the drive file |
| C7 | upheld | rerun: 0.853, 0.871, 1.029; efficiencies assumed |
| C8 | upheld | rerun: 1.104, 0.972, 0.722, 0.769, 0.751 |
| C9 | upheld | 0.380 l, 1140 g against 0.794 to 0.860 l, 1690 to 2340 g; motors only |
| C10 | weakened | does not fit with mounts holds, but best margin is -2.1 mm, not -6.2, and the bare motor fits (+1.5) |
| C11 | refuted | at the refined place the bare motor clears the ball by 0.9 mm with 1.5 mm of travel (5.0 at the bare optimum); overlap with mounts 2.1, not 6.1 |
| C12 | weakened | "does not rescue" holds; the 87 mm fits from about 8 mm relief, travel 9.0 / 21.5 not 6.5 / 16.0, so caps about 131 / 55 kN not 182 / 74 |
| C13 | weakened | reproduces at the package's places; at better places riding travel is 9.0 / 15.5, not 6.0 / 17.5 |
| C14 | upheld | rerun: 0.99 / 0.51 mm, 16.5 deg, 1.7 mm; zero differential by symmetry |
| C15 | upheld | rerun: 90.4 to 124.2 mm against 77.5, sweep -11.4 to -15.5; the length allowances are [design] |
| C16 | upheld | rerun -10.1, 0 of 24; my stations 30 to 50 mm clear by at most 1.1 mm, still under 3 |
| C17 | upheld | rerun: 101.1, 205.8 to 257.1 over, 0 / 12 / 106 mm; the yaw unit plus bearing alone is also 2.9 mm over |
| C18 | upheld | rerun identical: 6 / 11 / 12.5 % plain, 57 / 84 / 86 % winding; a search, stated as such |
| C19 | upheld | rerun 86.5, 87.4, 88.3 %; hanging arm 0 of 9 twists recomputed; 127 to 159 mm |
| C20 | upheld | rerun: +0.1 / +0.3, 160.5 / 142.0 mm, twins 16.6 / 74.0; "does not clearly miss" is stated |
| C21 | upheld | rerun matches; correctly says no path exists |
| C22 | weakened | negative stands; pocket is 2.1 short not 6.2, behind-shoulder 3.0 not 4.0, so the "best first" order of those two is wrong |
| C23 | weakened | other rows reproduce; pocket row is -2.1 / -3.1 / -3.5 at refined axes, so a wider arm does cost pocket fit at +10 |
| C24 | upheld | rerun: u 0.938 to 1.273, +0.7 mm, 8.0 mm; 24 V only per catalog |
| C25 | weakened | the +1.2 at 30 mm is a place in front of the chest (behind: +0.6); pocket at the mesh shoulder refines to -5.8, not -8.2 |
| C26 | upheld | rerun: 0.907, 1.050, 1.563, 0.864, 0.812, 0.840, 0.940 and the efficiency rows; 25 smaller units |
| C27 | upheld | RI30 catalog rating is 24 V only; yaw_concepts.yaml tags 48 V source_needed; memo 86 passes it at 48 V only |
| C28 | upheld | rerun: 4 of 24, 13.6 deg |
| C29 | weakened | arithmetic holds at the package's travels (better places give 9.0 / 21.5 mm); motor and joint loads not computed, 92 / 85 mm is the reserved stroke plus thickness |
| C30 | weakened | drops survive on the fall, C15, C17, C19; "blocked by size" for the pocket and "needs the ribs moved in" for the small motor rest on a 2.1 and 3.0 mm miss inside a 3 mm design allowance |
| C31 | weakened | 15 mm closes the 69 mm miss but is not the smallest: +1.2 at 10 mm, zero crossing about 7 mm; the other entries hold |
| C32 | weakened | a place exists and is short with mounts, but by 3.0 not 4.0 (87 mm: 13.4 not 14.6; 30 mm relief -0.3 not -2.0); fits from about 7 mm, and bare at 0; pole line fails the 3 mm clearance |
