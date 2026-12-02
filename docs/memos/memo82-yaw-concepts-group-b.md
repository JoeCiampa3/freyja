STATE: base 51589bb17553 | brief architecture sha256:cbb8d3e98538, ariadne sha256:3afc5a6228a8 | snapshot sha256:492fe816e6d8 | tests 3116/3120 | dirty yes

(dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. `fy state` reported the full suite run on this tree content without repeating it (tree key c861b645302f): 3091 passed, 29 skipped in 912.61 s under `fy test`; 3116/3120 as `fy state` counts; one strict xfail, G-A2.)

# Memo 82: yaw concept brief, Amendment 1: B0, then Group B: yaw concepts in the humerus's coaxial room

Brief: `docs/briefs/ariadne/yaw-concept-brief.md`, sha256 `3afc5a6228a8…`, matching the prompt's 3AFC5A6228A8 (LF, committed at 1d8a228). B0, then Group B with Amendment 1, Checkpoint B.

You answered three method questions this session (2026-12-02):
- reducers live in `catalog/reducers/` under a new `reducer-spec/v1`, with a citation per value, checked against the repeated peak where published and the rated torque where not;
- web motors go into `catalog/actuators/`, with `packaging.json` regenerated;
- the output shaft's shear stress is σ_y/√3 from 240 MPa.

Nothing changed in the model, sheet, template, `pre_processor`, `tools/envelope/`, any registry, decision record, roadmap node or thread record. Nothing is stamped. No catalog file you wrote was edited, except the rows and the entry count you approved in `catalog/actuators/_INDEX.md` (question 4).

Commits:
- 62c7488: B0, memo 81's STATE line.
- 0307a0d: the candidates.
- 1f63432: B-E1.
- 51589bb: the screen.
- Then this memo with `docs/STATE.md`.

## Decision summary

- **No yaw concept passes at the basis (180 deg/s with 1 kg, 540 deg/s unloaded) in any box.** At Ø44, the closest is the K032050 frameless motor on a CSF-8 100:1 strain wave: worst u **2.47**, the reducer's rated torque (5.92 N·m needed against 2.4; +147 %).
- **The trade, at the basis:**

| Yaw box (Group A, baseline) | Best concept, or closest failure | Worst u (row) | Length, mass | Best off-axis cylinder left for the elbow at its lower end |
|---|---|---|---|---|
| Ø30 × 113.7 mm | none fits: the narrowest reducer is Ø32 (GP 32 HP) | n/a | n/a | n/a |
| Ø38 × 105.7 mm | K032100 + GP 32 HP 33:1 (2 stages), f 0.5 | 2.52 (motor peak, T_rep = T_cont) | 95.9 mm, 298 g | Ø36 × 37 mm (150 to 187 mm below the SJC) |
| Ø44 × 100.7 mm | K032050 + CSF-8-100-1U-F, f 0.5 | 2.47 (reducer continuous) | 80.4 mm, 190 g | Ø44 × 42 mm (130 to 172 mm) |

- **One concept passes the loaded row alone:** K032100 on a GP 32 HP 103:1 (3 stages), in the Ø32 box only (102.6 of 112.7 mm, 333 g).
  - At 180 deg/s with 1 kg, every row passes; the worst is the reducer peak at **0.94**.
  - At 540 deg/s unloaded it fails on **speed alone**: 21,060 rpm at the gear input against maxon's 8000 rpm (u **2.63**), and 1.72 on the motor.
  - Speed scales linearly, so it would pass an unloaded row of about **205 deg/s** (memo arithmetic: 540 / 2.63).
- **Why nothing fits:**
  - The 540 deg/s row puts 21.5 rad/s on yaw, so an 8000 rpm input caps the ratio near **37**.
  - At N ≈ 30 to 37 the motor needs about **0.30 to 0.36 N·m continuous** (T_rep = T_cont, adr-0009 D6) at 6,000 to 7,500 rpm in ≤ Ø44 × 50 to 56 mm. That is **5.2 to 7.1 N·m per metre** of active length, against **2.3 to 2.5** for the K032 stacks and 5.4 for CubeMars' 14 mm RI30.
  - The reducer must rate **5.92 N·m** continuous within Ø44 × ≤ 56 mm. Only the GP 32 HP's 3-stage rows do (8 N·m, 55.0 mm), and only in the Ø32 box: half of 112.7 is 56.3, while half of the Ø34 box's 109.7 is 54.85.
- **Other numbers:**
  - The arm's inertia about axis 3 is **0.150 kg·m²** (elbow 89°, 1 kg) and 0.0048 kg·m² with the elbow straight.
  - The 103:1 concept reflects 0.0082 kg·m²: 5.5 % of the first, **1.7 ×** the second.
  - B-E1: from 100 mm below the SJC, the elbow keeps Ø44 × 71 mm, Ø30 × 97 mm or Ø20 × 120 mm off axis, 14 to 23 mm posterior and medial of axis 3. Every run ends where M3 cuts, 171 to 230 mm below the SJC.
- **Decisions for you** (recommendation first):
  1. **The unloaded row** (adr-0025 D4(e)), which is unsourced.
     - Recommended: **source an arm speed before lowering it** (adr-0025's Open list: Valevicius 2019).
     - If no source comes, about 205 deg/s unloaded admits the 103:1 concept in the Ø32 box.
     - At 540 deg/s no catalog combination within Ø44 works. Yaw then needs a custom reducer with an input above about 21,000 rpm at 103:1, or about 5.9 N·m continuous within Ø44 × ≤ 50 mm at ratio ≤ 37, or a motor near 6 N·m/m.
  2. **Whether a box wider than Ø44 may be screened** (Amendment 1, decision 8, stopped at Ø44).
     - Group A's profile holds Ø45.0 from 84 to 144 mm below the SJC.
     - Parker's K044 (44.40 to 44.48 mm O.D.) would then fit, at 0.36 N·m continuous for its 25.4 mm stack: 2.6 × the K032100's 0.14.
     - Recommended: **yes, as a sensitivity row**, in the next brief.
  3. **Sign off the gate table** below.
- **What would change this:**
  - a sourced or lower unloaded speed row;
  - a vendor T_rep for the motors (every motor peak row sits on T_rep = T_cont);
  - a reducer rated about 6 N·m in a 32 mm envelope at ≤ 50 mm and ratio ≤ 37;
  - M3's definition, which trims the boxes' lower ends.

## Gates (Group B)

| Gate | Result | Numbers |
|---|---|---|
| G-B1 transmission | pass | 250 random (T, ω, N, η): T_m = T/(Nη) and ω_m = Nω to ≤ 1e-9; P_m η = P_out to 1e-9 relative. The committed rows of 200 concepts equal the closed form to their printed precision (1e-5 N·m, 0.1 rpm). |
| G-B2 catalog values | pass | Every screened motor's id, O.D., length, mass, rotor inertia and rated torque, and every reducer row's ratio, rated and repeated-peak torque, length, mass and envelope, equal their entries. Doubling GP 42 C's 3.5:1 rated torque moves the inputs hash and the rows of exactly the concepts using that row. |
| G-B3 no extrapolation | pass | A synthetic motor with one 20 mm stack in a 200 mm box is screened at 20 mm and its own torque (u to 1e-4); one stack gives no stack line. The K032 line is [derived, vendor points] and never enters the screen. |
| G-B4 hashing, determinism | pass | G-H1 runs on `yaw_concepts` and `yaw_elbow_room`: unread edits leave the hash and every read address moves it. A catalog note and a Markdown body line leave it. Two builds are byte-identical and equal the committed file, for both scripts. |
| G-B5 off-axis synthetic | pass | Tube R 40, t 5, a coaxial plug of 10 mm and a box keep-out x ≥ −30 over stations 180 to 200. The Ø20 cylinder runs 79 mm from s0 = 100 (analytic 80) and 24 mm from s0 = 160 (25), with offsets inside the 20 to 25 mm annulus; Ø30 has no length; the free volume is 0.3689 l against 0.3735 l analytic (−1.2 %, tolerance 5 %); the harness fits. |

Joe signs off this table.

## The screen

### Demand (by address, `data/shoulder/demand.json`, axis 3)

| Row | Swing peak, N·m | T_out_pk = 1.25 × | Static (1 kg) | T_out_cont = 1.25 × | ω_out, rad/s |
|---|---|---|---|---|---|
| 180 deg/s, 1 kg (basis) | 6.0102 | 7.5128 | 4.7392 | 5.9240 | 7.171 |
| 540 deg/s, unloaded (basis) | 5.7587 | 7.1983 | 4.7392 | 5.9240 | 21.513 |
| 360 deg/s, 1 kg (information) | 9.8252 | 12.2814 | 4.7392 | 5.9240 | 14.342 |

- The swing peak is the largest |τ| on axis 3 over the row's 94 trials (`/D3/trials`).
- The summary `/D4/3/swing_peak_1kg_Nm` uses the same definition: the script checks it at 360 and 720 deg/s (equal to 1e-9). So the 180 deg/s row is read, not interpolated (the amendment's stop condition does not trigger).
- ω_out is `/D4/3/D1_peak_speed_rad_s`, the worst over R; the swing trials themselves peak at 6.40 and 19.20 rad/s.

### Candidates

| Kind | Entries | Fit in a box ≤ Ø44 |
|---|---|---|
| Frameless motors | 24 in the catalog (21 CubeMars RI and RO, three K032) | 5: CubeMars RI20 (Ø25) and RI30 (Ø38); K032050/100/200 (Ø31.78, 34.9 / 47.6 / 73.0 mm) |
| Reducers | CSF-8-1U-F (3 ratios), GP 32 HP (9), GP 42 C (12) | all by diameter. GP 32 HP 2-stage (48.3 mm) in Ø32 to Ø44 at f 0.5; GP 32 HP 3-stage (55.0 mm) in Ø32 only; CSF-8 (envelope 43.4 mm, 45.5 long) in Ø44 at f 0.5; GP 42 C 1-stage (41.0 mm) in Ø42 and Ø44 at f 0.5; GP 42 C 2-stage (55.5 mm) in none |

- 195 concepts are screened; 0 pass at the basis.
- Every failing row of the closest three per box is in `yaw_concepts.json#/per_box`.

### Closest failures, every failing basis row (u − 1, in %)

| Box | Concept | 180 deg/s, 1 kg | 540 deg/s, unloaded |
|---|---|---|---|
| Ø32 | K032100 + GP 32 HP 51:1, f 0.5 | motor cont +37.6, motor peak +74.5 | motor cont +37.6, motor peak +67.2, reducer speed +31.6 |
| Ø32 | K032100 + GP 32 HP 103:1, f 0.5 (worst u 2.63; the one that passes the loaded row) | none | reducer speed +163.3, motor speed +71.9 |
| Ø34 to Ø42 | K032100 + GP 32 HP 33:1, f 0.5 | motor cont +99.1, motor peak +152.5, reducer cont +48.1, reducer peak +87.8 | motor cont +99.1, motor peak +141.9, reducer cont +48.1, reducer peak +80.0 |
| Ø44 | K032050 + CSF-8 100:1, f 0.5 | motor cont +5.8, motor peak +34.2, reducer cont +146.8, reducer peak +56.5 | the same, plus motor speed +64.3, reducer speed +141.7 |
| Ø44 | K032100 + CSF-8 100:1, f 0.5 | reducer cont +146.8, reducer peak +56.5 | the same, plus motor speed +67.7, reducer speed +141.7 |

### The requirement (candidate-free; `yaw_concepts.json#/requirement`)

At f = 0.5, the basis rows' larger torque, T_rep = T_cont:

| Box | Motor length | N | η | Motor continuous needed | Motor speed | N·m per m of motor length |
|---|---|---|---|---|---|---|
| Ø32 × 112.7 | 56.3 mm | 30 | 0.85 / 0.7 | 0.295 / 0.358 N·m | 6,163 rpm | 5.23 / 6.35 |
| Ø32 × 112.7 | 56.3 mm | 50 | 0.85 / 0.7 | 0.177 / 0.215 | 10,272 | 3.14 / 3.81 |
| Ø32 × 112.7 | 56.3 mm | 100 | 0.85 / 0.7 | 0.088 / 0.107 | 20,544 | 1.57 / 1.91 |
| Ø44 × 100.7 | 50.3 mm | 30 | 0.85 / 0.7 | 0.295 / 0.358 | 6,163 | 5.85 / 7.11 |
| Ø44 × 100.7 | 50.3 mm | 50 | 0.85 / 0.7 | 0.177 / 0.215 | 10,272 | 3.51 / 4.26 |
| Ø44 × 100.7 | 50.3 mm | 100 | 0.85 / 0.7 | 0.088 / 0.107 | 20,544 | 1.76 / 2.13 |

- Candidates, rated torque per length / per mass:

| Motor | N·m/m | N·m/kg |
|---|---|---|
| K032050 | 2.29 | 1.14 |
| K032100 | 2.52 | 1.00 |
| K032200 | 2.47 | 0.69 |
| RI30 | 5.43 | 1.90 |
| RI20 | 1.66 | 1.20 |

- Lengths are the kits' derived lengths, including end turns and commutation.
- A higher ratio lowers the torque but raises the speed past every reducer's 8000 to 8500 rpm input.
- **The K032 stack line** [derived, vendor points; not screened]: rated 0.00315 N·m/mm from 12.7 to 25.4 mm and 0.00236 from 25.4 to 50.8 mm. Stall 0.00472 and 0.00354.

### Per passing concept

None at the basis. For the loaded-only pass (K032100 + GP 32 HP 103:1, Ø32, f 0.5, stations 80.33 to 182.9):

| | |
|---|---|
| Mass | 333 g |
| Length | 102.6 mm (44.3 to 146.9 mm below the SJC) |
| Reflected inertia | N² (J_rotor 6.3 + J_gear 1.5 g·cm²) = 0.0082 kg·m²: 5.5 % of the arm's 0.150 (elbow 89°, 1 kg), 1.7 × its 0.0048 (elbow 0) |
| Back-drive torque | not published (maxon) |
| At 360 deg/s, 1 kg (information) | worst u 1.76, reducer speed |
| Left for the elbow, at s0 = 150 | Ø36 × 37 mm, or Ø20 × 70 mm, or Ø16 × 80 mm |
| Elbow demand, for comparison | 5.00 N·m static, 6.33 N·m at S3, 2.95 rad/s |

### The output path and below the pinch

- Every Group A box begins at the yaw stage's lower face (44.3 mm below the SJC), so no box needs a shaft past a narrower station to reach the stage.
- A concept wholly below the pinch zone (from 94 mm below the SJC) would need a solid shaft of **6.51 mm** at T_out_pk 7.51 N·m and τ = 240/√3 = 138.6 MPa [source needed]. Its path's narrowest box radius is 22.52 mm (84 mm below the SJC): **it fits.**

## B-E1: what a yaw box leaves the elbow, off axis 3 (`data/shoulder/yaw_elbow_room.json`)

The longest cylinder parallel to axis 3, from s0 to the elbow zone (230.2 mm below the SJC); length in mm, all runs starting at s0.

| s0 below the SJC | Free volume (l) | Ø16 | Ø20 | Ø24 | Ø30 | Ø36 | Ø40 | Ø44 |
|---|---|---|---|---|---|---|---|---|
| 100 | 0.303 | 130.2 | 120 | 111 | 97 | 87 | 79 | 71 |
| 110 | 0.269 | 120.2 | 110 | 101 | 87 | 77 | 69 | 62 |
| 120 | 0.236 | 110.2 | 100 | 91 | 77 | 67 | 59 | 52 |
| 130 | 0.204 | 100.2 | 90 | 81 | 67 | 57 | 49 | 42 |
| 140 | 0.174 | 90.2 | 80 | 71 | 57 | 47 | 39 | 32 |
| 150 | 0.144 | 80.2 | 70 | 61 | 47 | 37 | 29 | 22 |
| 160 | 0.117 | 70.2 | 60 | 51 | 37 | 27 | 19 | 12 |

- **Offsets.** Each cylinder's axis lies posterior and medial of axis 3: Ø16 at (−19.3 anterior, +11.2 medial), 22.4 mm off; Ø30 at (−14.3, +14.2), 20.2 mm; Ø44 at (−9.8 to −10.3, +9.7 to +10.2), 14.2 mm.
- **Where the runs end.** M3, which is anterior, ends every run: from 171 mm (Ø44) to the elbow zone (Ø16).
- **The harness** fits beside the chosen cylinder at every station, at the first candidate in every row: medial for Ø16, posterior for Ø20 to Ø30, lateral for Ø32 and up.
- **Not accounted for:** the column below s0 is not subtracted (Amendment 1). Its route past M3 is open.

## Findings

1. **No concept passes at the basis in any box.** The trade table leads the summary.
   - The binding rows are the motor's continuous rating (with T_rep = T_cont, the peak too), the reducer's rated torque, and, at the 540 deg/s row, the input speed.
2. **The unloaded 540 deg/s row is what fails the one loaded-passing concept, on speed alone.**
   - K032100 + GP 32 HP 103:1 in the Ø32 box passes every row at 180 deg/s with 1 kg (worst 0.94).
   - At 540 deg/s unloaded the gear input would turn at 21,060 rpm against 8000, and the motor at 21,060 against its 12,253 rpm at 48 V (derived from K_e).
   - The unloaded torques pass. Since speed is linear in the row, about 205 deg/s unloaded passes it (memo arithmetic).
3. **No strain-wave set fits.**
   - CSF-8, the only CSF-mini size within Ø44, rates 0.9 / 1.8 / 2.4 N·m at 30 / 50 / 100 against 5.92 needed (+147 % to +558 %). Its repeated peaks are 1.8 / 3.3 / 4.8 N·m against 7.51.
   - CSF-11 is Ø54. Strain-wave is out for a coaxial yaw at ≤ Ø44 with these torques.
4. **The motor's T_rep = T_cont default (adr-0009 D6) sets every motor-peak row.**
   - The K032 datasheet's peak is twice its continuous torque (p. 9). A vendor T_rep would halve the peak rows, but the continuous rows still fail by 38 % or more except at 103:1.
5. **Parker's K044 misses the Ø44 box by 0.48 mm** (A 44.40 to 44.48 mm, p. 14). It is not entered, because it fits no box the amendment allows.
   - Group A's profile holds a box of Ø45.0 from 84 to 144 mm below the SJC (r_box 22.52 at 120 to 160).
   - The K044's 25.4 mm stack gives 0.36 N·m continuous (p. 6 and p. 10): the strongest small motor found. Decision 2.
6. **The Ø34 boxes miss the 3-stage GP 32 HP by 0.15 mm.** It fits only at f = 0.5 in the Ø32 box (55.0 ≤ 56.3). At Ø34, half of 109.67 is 54.83.
7. **The 103:1 concept's reflected inertia is 1.7 × the arm's own about axis 3 with the elbow straight** (0.0082 against 0.0048 kg·m²), and 5.5 % of it at elbow 89° with 1 kg. A yaw controller would see the arm's effective inertia change about thirtyfold with elbow angle.
8. **Datasheet quality.**
   - Parker p. 6 and p. 9 disagree on the K032 peak torques (0.26 / 0.45 / 0.73 against 0.16 / 0.28 / 0.46 N·m); the model page is kept.
   - p. 9 prints the K032100 and K032200 7Y peak currents equal to their continuous ones, and K032100's thermal time constant as 1.4 min against 9.74 for its siblings. Both are kept as printed, in `suspect_fields`.
   - maxon gives "max. efficiency" with no speed or temperature, and "intermittent" torque, entered as the momentary limit. No repeated peak is published, so its rows check against the continuous torque (your ruling).
   - HD gives efficiency only as curves (p. 178). The entry leaves it null, and the screen uses 0.7 [source_needed]. p. 177's worked example (77 % for CSF-8-100 at 1000 rpm, 20 °C) does not match the curve read by eye.
9. **`tests/test_ui_schemas.py` compares the app's tracked files with a disk glob** (rule 9: a path you use).
   - A new schema file fails G-C5 and the schema-page test until it is staged, because `tools/ui` lists only `git ls-files`.
   - The candidates commit's full suite had these 2 failures; after staging, the file passed 6 of 6. The test, or the app, should agree on untracked files.
10. **The actuator index's title still reads "CubeMars actuator catalog: index"** with three Parker rows in it. I changed only the count line and the rows (question 4).
11. **Every concept length adds motor and reducer with no allowance** for a coupling, bearing or the reducer's 13 mm input shaft (CSF-8, counted inside its 45.5 mm) or output shaft (maxon, beyond L1). The lengths are optimistic by those parts.

## What every number is

- **Read by address:**
  - the demand rows (`demand.json`);
  - the arm's mass properties (`snapshot#/{upper_arm,forearm,hand}_right_*`) with the payload and the elbow range;
  - the boxes, profile, stage face and σ_y (`yaw_room.json`);
  - the off-axis room (`yaw_elbow_room.json`);
  - the 48 V bus (`packaging.yaml`);
  - the inputs file's 15 entries.
- **Catalog values** are read value by value as `texts`: front matter for the motors, YAML for the reducers.
- **Computed:**
  - `yaw_concepts.py`: the screen, the requirement, the stack line, the inertia, the output path;
  - `yaw_elbow_room.py`: B-E1, on `yaw_room.load()`'s Room.
- **Outputs:**
  - `data/shoulder/yaw_concepts.json` (707 KB, cache-free, 2.6 s);
  - `data/shoulder/yaw_elbow_room.json` (57 s);
  - `data/shoulder/packaging.json`, regenerated (4 min 5 s): 1034 to 1100 screen rows, no existing row or verdict changed, no new row passes.

## Tolerances and choices

- **From the brief:**
  - the factors 1.25;
  - f = 0.3 / 0.4 / 0.5;
  - N = 10 to 100;
  - η 0.7 / 0.85 where uncited;
  - the boxes Ø30 to Ø44;
  - the B-E1 grid;
  - G-B1's 1e-9;
  - G-B5's one voxel.
- **From you:**
  - the reducer schema and its peak rule;
  - motors in `catalog/actuators/` with `packaging.json` regenerated;
  - τ = σ_y/√3.
- **Mine:**
  - **The candidate set.** CSF-8 is the one strain-wave size that fits. maxon's two gearheads hold every 1- and 2-stage ratio and the 3-stage ratio nearest each of 50, 80 and 100; 4-stage rows are omitted as longer than any half box. The K032 is one frame in three stacks, so the stack rule has vendor points. That is at most three web motors and three reducers per box class.
  - **The motors' 7Y winding**, the lowest K_e.
  - **The speed limit at 48 V** = min(12,500 rpm, 48 / (√2 K_e)), with K_e in Vrms/krpm lead to lead.
  - **T_cont** = Parker's rated torque T_r, below its stall T_cs (the conservative of the two).
  - **K032 lengths** = stack + 1.3 mm tolerance + end turns 6.4 + commutation 14.5 mm.
  - **CSF-8's envelope** = its square flange's diagonal, 43.42 mm.
  - **Which B-E1 row a concept reads:** the first s0 at or below its lower end.
  - **"Best" off-axis cylinder:** the largest D² L.
  - **The arm's inertia:** a 1° elbow grid.
  - **B-E1's candidate order:** the largest least clearance first, up to 400 tried.
  - **The reducer speed row** uses the average input speed where no maximum is published (maxon's 8000 rpm continuous).

## My mistakes

- **CONVENTIONS rows.** The B-E1 commit (1f63432) did not add its rows to CONVENTIONS section 2. I added them in the screen commit (51589bb) and its message says so: a rule 7 miss for one commit.
- **A wait that could not fire.** I backgrounded the B-E1 commit's suite with a shell `&` and first waited on a condition a clean run could not meet. I replaced the wait; the run itself was unaffected.
- **Test-first, partly.** `tests/test_catalog_reducers.py` was written before the entries but not run before them, so I never watched it fail. The other new test files failed at collection or import first.
- **Two of my own tests were wrong first:**
  - B-E1's address test compared a value printed to 0.001 mm exactly;
  - the G-B2 mutation first targeted GP 42 C's 36:1 row, which fits no box. I caught that one before running.
- **The G-H1 helper changed twice.** This brief changed `tests/test_analysis_inputs_hash.py`'s G-H1 helper twice: first for a CSV whose every row is read (memo 81 finding 8), now for a snapshot address's one-token pointer. The older scripts take the old branches and pass.
- **The candidates commit has no clean full run of its own.** Its full suite failed 2 tests on the untracked schema (finding 9), and I committed after rerunning only that file (6 passed), not the whole suite. The next commit's full suite (3073 passed) includes it.

## Questions for Joe

1. **Sign off the Group B gate table?**
2. **The unloaded row (decision 1):** source a speed first (recommended), lower it to about 205 deg/s, or keep 540 and open a custom-reducer or custom-motor study?
3. **A Ø45 sensitivity box with the K044 (decision 2):** yes, in the next brief (recommended), or hold Ø44?
4. **`catalog/actuators/_INDEX.md`'s title** names CubeMars only: retitle it "Actuator catalog: index"? It is your file.
5. **The UI schema test's tracked-versus-disk mismatch** (finding 9): fix the test or the app, under which brief?

## Timings

| Run | Result |
|---|---|
| B0, `fy test --quick` | 1427 passed, 1 skipped, 218.37 s |
| Candidates, `fy test` | 3062 passed, 29 skipped, 1 xfailed, 2 failed (finding 9), 912.02 s; `--quick` 1425 passed, 2 failed, 219.74 s; `tests/test_ui_schemas.py` after staging 6 passed, 8.33 s |
| B-E1, `fy test` | 3073 passed, 29 skipped, 1 xfailed, 984.71 s; `--quick` 1427 passed, 227.51 s |
| Screen, `fy test` | 3091 passed, 29 skipped, 1 xfailed, 912.61 s; `--quick` 1427 passed, 217.44 s |
| Builds | `shoulder_packaging.py` 4 min 5 s; `yaw_elbow_room.py` 57 s; `yaw_concepts.py` 2.6 s |
