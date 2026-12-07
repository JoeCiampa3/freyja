STATE: base 81f359c1c3a0 | brief architecture sha256:e5018ff61b80, ariadne sha256:5120f9bec732 | snapshot sha256:a5b1487ee863 | tests 3230/3373 | dirty yes

`fy state` ran 48 files (806 passed, 49 failed, 24 errors, 15 skipped, 1 xfailed; 2771 s on 4 workers) and reused 2479 tests in 143 files; over the suite 3230 of 3373 passed. The `fy test` before it ran 124 files and reused 1257 tests (2956 s). Every red file is classified in finding 5. Dirty: this memo, `docs/STATE.md`, the trunk-bodies pin fix and the regenerated thread/ and roadmap/ files, all committed with it.

# Memo 96: the k re-closure and the sculpt stance, propagated (adr-0040 D4 and D6)

On `claude/project-thread-rycmbb`, in a cloud container (Linux, 4 workers), on main 821d8b6: Joe's sheet build b2ea456 and his envelope build 821d8b6, with the cache he pushed as `envelope-cache-8c43950839ef` (pulled, 10 files, 267.9 MB, every sha256 checked). Memo number 96: 91 to 93 and 95 are on main, 94 is reserved for the actuator map (PR 88, open).

## Decision summary

**The propagation is done wherever a generator would run, and the stance change shows up where it should: the standing lumbar hold triples.** The snapshot moved in two ways. k is re-closed on the trunk tilts (1.050349 → 1.054395, every scaled length +0.385%), and the design stance now takes the sculpt's trunk tilts (abdomen 16.6°, thorax 3.8°, head and neck 2.5°).

| Number | Now | Reference |
|---|---|---|
| Standing lsj_fe torque (stand_static) | 16.15 N m | 5.04 before; sculpt statics predicted 16.30 (memo 95) |
| Standing knee torque | 0.79 N m | 3.60 before |
| Model vertex in the sculpt stance (G6) | −0.17 mm | limit 3 mm; −6.3 mm before the re-closure (memo 95) |
| Abdomen tilt placed in the sculpt | 16.87° | sheet 16.6°; MC SD 3.7° |
| Shoulder demand, D2 design-payload peak | 12.11 N m | 12.07 (+0.39%, k) |
| Shoulder ball radius R_B | 28.55 mm | 29.33 (−0.78 mm: the arm's field top moved 36 → 38 mm) |

**Six things need Joe**, each with my recommendation:
1. **Abdomen tilt 16.6 or 16.9** (card already posted). Recommend keeping 16.6 and widening the sheet-vs-placement check to 0.1 of the MC SD (0.37°). The 0.3° costs 0.19 mm of height.
2. **Arm stretch 1.0055 / 1.0036 against adr-0042 D3's 1e-3** (card posted). Recommend accepting: about 1.4 mm, inside the error bar and the 8% gate. The alternative is a v3 re-sculpt of the arms.
3. **The spine modules jumped** (finding 1). `fy envelope reserve` re-optimised the thorax arrangement (station 119 → 133 mm, lateral layout changed) after the thorax grew 0.4%. Every "modules in the thorax" result moved with it: the chest pitch packaging goes from 8 of 10 candidates fitting to 0 of 10, and the fall arc's lateral stroke under 40 kN drops from a median 13.7 to 2.4 mm. Recommend pinning the arrangement as an authored input, so that a sub-percent geometry change cannot relocate hardware. Then rerun reserve, room, fall arc and packaging.
4. **Tests that reproduce a decision's printed numbers at the old k** (finding 3): adr-0008's segment values, adr-0025's keep-out, and memo 70's and memo 84's tables. That is 18 tests in 7 files. Recommend moving the pins to the new values, with the old value in a comment, as I did for the envelope pins (finding 4), plus an Amendments line on adr-0008.
5. **The new arm ledger blocks two generators** (finding 2). yaw_room and yaw_elbow_room stop: the ledger now lists 0 pinch stations, because memo 81's pinhole at station 120 is gone. `fy characterize upper_arm` stops because the ledger's station 0 is now empty and its centre reads nan. Recommend giving yaw_room its pinch station as an authored input (120 mm, memo 81), and letting the characterization skip an empty end row.
6. **The legs are no longer independent of the arms** (finding 5). On the new snapshot, displacing the arm vertices changes the thigh volume. main fails this too. Recommend a short follow-up to find which arm vertices now enter the thigh field.

What would change the conclusion: a gait rerun (Joe's PC) where the sagittal hip or knee rows move by more than a few percent. Standing is the only load case where the stance enters directly.

## Findings

1. **The spine-module arrangement is a discontinuous optimum, and every "modules on" result depends on it.**
   - `fy envelope reserve` places three Ø90 × 81.5 modules at the largest skin margin that fits.
   - The thorax arrangement moved:
     - margin 13.5 mm at station 133 mm (was station 119);
     - module poses: (32.7, −2.3, −119), (68.7, −92.3, −119), (68.7, 87.7, −119) → (32.9, 2.9, −133), (68.9, −87.1, −133), (80.9, 86.9, −133) mm.
   - The pelvis arrangement moved only by its +0.22 mm x shift.
   - Consequences:
     - The M4 on-state capsule radius at c = 25 goes from 8.68 to 13.36 mm, which feeds the packaging keep-out.
     - Chest pitch with the modules on: the best fit margin is negative for every candidate (8 of 10 were positive, best +7.5 mm; now best −2.1 mm), and the AKE90-8 has no verified placement.
     - Chest roll is unaffected (all on-state margins about +8.15 mm).
     - Chest yaw with the modules on: 2 candidates now fit (AK60-39 +6.2, AKE60-8 +8.2), where none did before. 5 (the AKE90-8, both RI115s and both RO100s) have no verified placement.
     - Fall arc: lateral A-B and A-A paths with the modules on under 40 kN: 19 → 50 flagged rows, median available stroke 13.7 → 2.4 mm, minimum 9.5 → 0.0 mm. Forward P-A rows now bind on the thorax skin, not on spine module m2.
     - Fall room, shoulder zone: the variant with the modules in the thorax loses its occupant. Room on the model ray goes 144.1 → 193.1 mm (nothing named on the ray), and on the mesh ray 53.4 → 165.1 mm.
   - With the modules elsewhere ("off"), everything moves by the k scale only.
2. **The arm ledger on the new k blocks two generators.**
   - The upper arm's mesh SJC moved (15.51, −192.33, 1349.24) → (15.56, −193.07, 1349.36) mm with the trunk registration. mesh_length_mm went 255.234 → 254.813 against the sheet's 256.218 (stretch 1.00552).
   - The field top above the SJC went from 36 to 38 mm. With it:
     - the ledger's station 0 is now empty (area 0, centre nan);
     - the pinhole memo 81 found at stations 120 and 130 is gone: cheb_r 21.66 → 36.75 and 23.71 → 36.06 mm. That leaves `pinch_stations: []`.
   - yaw_room needs exactly one pinch station to cut its zones (StopAndAsk). yaw_elbow_room imports it.
   - `fy characterize upper_arm` stops on the nan: "a ledger cell reads 'nan', not a finite number".
   - Both files stay at their old inputs. test_yaw_room (5), test_yaw_elbow_room (2), test_characterization_file and _geometry (2 failed, 24 errors), and two test_analysis_inputs_hash cases fail on this.
   - I changed `analysis/yaw_room.py`'s distal-row constant 291.2 → 294.2 (the ledger's new length_mm), which the script checks. It is needed whichever way the pinch is ruled.
3. **Tests that reproduce printed decision or memo values at the old k** (left red for Joe's ruling, rule 3):
   - test_shoulder_demand (2): adr-0008's upper-arm length 255.2 → 256.2; the design elbow static torque 5.000 → 5.020 N m (tolerance 0.005).
   - test_characterization_loads (8): the same adr-0008 rows (design 5.020, nominal 3.460, none 1.901 N m); inertia 0.00088 against tolerance 0.0005; swing rows 0.33 → 0.34 and 1.33 → 1.34; the lateral row's skin 34.3 → 33.78 mm.
   - test_shoulder_rerun (2): memo 84's screen utilisations, e.g. AK10-9 v2 1|direct 0.7135 → 0.7172 and 1.1798 → 1.1879.
   - test_shoulder_packaging (2):
     - the packaging brief's 360/720 demand row (8.7, 20.5, 27.4) → (8.7, 20.7, 27.6);
     - adr-0025's keep-out r_c 8.68 → 13.36 mm. This one is finding 1, not k.
   - test_fall_room (3): the mesh-SJC ray x −5.12 → −5.07 mm (tolerance 0.01), and a test that every other value is unchanged.
   - test_shoulder_fall_arc G1 (1): |SJC − P| 186.50 against memo 70's 185.8 (tolerance 0.1). That is exactly 185.79 × k_new/k_old. The output records `pass: false`.
   - test_envelope_frames (1): the authored examples `pelvis_box_*_poses.csv` carry tx = 10 + the model's HJC x, written as 56.7188 mm. The snapshot now gives 56.9373 mm (+0.22, k). An authored file, so I left it to you.
4. **Pins I moved, each with its old value in a comment** (all k-derived; listed for review, because rule 3 makes each one Joe's to see):

   | Test | Old | New |
   |---|---|---|
   | test_envelope_register: k | 1.0504 | 1.05439 |
   | test_envelope_register: lateral departure from Dumas × k | 4.63 | 88·k − 87.8 = 4.99 |
   | test_envelope_dumas_cuts: abdomen length | 127.092 | 127.582 mm |
   | checks/test_mjcf_checks: stature chain | — | −3.398 mm |
   | checks/test_mjcf_checks: CoM | — | 55.635% |
   | test_hjc_lateral: z residual | 1.26 | 1.35 |
   | test_envelope_offsets | — | snapshot-read lengths; HJC z from thigh_right_pos_z; rise 9.70 |
   | test_envelope_trunk: zero-pose vertex | — | 1696.602 (shortfall 3.398; identity now subtracts the trunk cos losses) |
   | test_envelope_corridor | — | −56.937, −35.31, 27.837 |
   | test_envelope_occupancy_cli: rod margins | — | 16.63 / −8.19 |
   | test_sculpt_stance_statics: plumb stance | — | 5.056 / 3.893 / 3.615 / 0.30 / 0.389 |
   | test_envelope_arm_bodies | — | 256.2179; slab overrun 79.02 |
   | test_envelope_foreign: placement | — | 101.9373, −57.8, −73.0587 (follows the HJC) |
   | test_envelope_trunk_bodies: head and neck sheet length | 265.738185 | 266.761886 mm |
   | test_envelope_trunk_bodies: SJC plane (lateral / below CJC / ahead) | 192.329 / 77.569 / 13.814 | 193.070 / 77.868 / 13.867 mm |
   | test_envelope_trunk_bodies: the neck's pinch station | 170 | 180 mm (the minimum moved one station) |
   | test_envelope_trunk_bodies: Dumas cross-check | 178 × 328.759 / 313 | 178 × 330.026 / 313 |

   - test_envelope_product_hashes: the three mutation tests now read the hash the committed product records, instead of pinning d9365e2f8082, 5082ffd500dc and de2d44ddecec. These pins move with every sheet change.
   - The strict xfails removed because they now pass:
     - G6 in test_envelope_trunk_joints;
     - SHEET_PENDING in test_stand_trunk_tilts. That test's tolerance check then fails on 16.9 vs 16.6 (decision 1).
5. **Every red file in the final `fy test`, by cause:**
   - Decisions 1 and 2: test_stand_trunk_tilts (1) and test_envelope_arm_bodies (2).
   - Finding 1 (spine modules): test_shoulder_packaging's adr-0025 r_c (1).
   - Finding 2 (arm ledger): test_yaw_room (5), test_yaw_elbow_room (2), test_characterization_file (3 failed, 11 errors), test_characterization_geometry (1 failed, 13 errors) and test_analysis_inputs_hash (2).
   - Finding 3 (old-k decision numbers): 18 tests in 7 files.
   - The rework queue: work.upper-arm-cad and work.upper-arm-characterization are stale until your stamp. That is test_ui_graph (3), test_ui_impact (2), test_ui_why (2), test_thread_hook (1) and test_thread_csv (1).
   - This environment: test_retarget (1), because the processed Camargo data is absent.
   - test_bias (2): finding 7.
   - test_ui_render (1): `test_g_b8_frames_at_300_records`, the frame-timing test that fails under 4-worker load and passes alone (as on PR 91).
   - **test_envelope_arm_independence (1), a new finding.** Displacing the arm vertices (brief 11 Part B, `displaced`) now changes the thigh volume (6444133.39 mm³ against the undisplaced build). The leg build is no longer independent of the arms on this snapshot. The test reads only the snapshot and the mesh, both from main 821d8b6, so main fails it too. `scaled` still passes. Not investigated further: it needs a look at which arm vertices enter the thigh field under the new HJC and k.
6. **The landmark CJC and the model-stack CJC still differ by 11.3 mm in x** in the sculpt stance: 12.4 against 23.7, where memo 95 had 10.7. G1 to G6 all pass. The gap is the thorax tilt applied to the sheet's stack versus where the landmarks put C7. It is reported in memo 95 and not new.
7. **test_bias** (from the earlier runs in this thread): with the tilted trunk, the PD-hold ankle torque ordering by gain flipped (held kp1000 1.31 < kp2000 1.64 N m). It is reported, not quarantined.
8. **The gates products carry the Linux hash** (ec18bdedbb76). T6 compares that hash on Windows only, so Joe should rerun `fy envelope gates` on his PC and commit before merging.

## What ran

- Envelope, regenerated:
  - `fy envelope gates`: 882 s.
  - `fy envelope trunk`, `trunk-joints`, `offsets`, `hip`, `corridor` and `free`.
  - `fy envelope reserve`: 27 s.
  - The thigh examples.
  - `analysis/hjc_lateral.py` and `analysis/sculpt_stance_statics.py`.
- Analyses:
  - First pass: shoulder_axis_search 40 s, shoulder_demand 47 s, shoulder_room 181 s, shoulder_fall_arc 350 s, shoulder_packaging 804 s, yaw_concepts 7 s, elbow_flexion_clearance 48 s, fall_room 4 s.
  - Second pass, after reserve: room 187 s, fall arc 631 s, packaging 620 s, fall room 5 s, yaw concepts 7 s.
- Runs, on a clean worktree of 821d8b6:
  - stand_static 1 s, hold_pose 27 s and rom_sweep 9 s, all completed;
  - `fy runs digest` and `fy runs envelope`.
  - rom_sweep moves +0.4% (k) everywhere, +0.8% on the inertia-dominated rows. The gait rows leave ENVELOPE.md as stale (recorded for another model).

## Joe's PC steps

1. `python tools/fy envelope gates`, then commit (finding 8).
2. `python tools/fy gait walk_treadmill --write-extract --workers 6` and `python tools/fy gait walk_treadmill_sculpt` (Camargo data), then `fy runs envelope`.
3. Decide items 1 to 5 above. I make the code and pin changes in the cloud once you rule.
4. Stamp work.upper-arm-cad and work.upper-arm-characterization only after the characterization can be regenerated (item 5).
5. PR 88 (actuator map) reads demand.json, which moves +0.39% here. Whichever merges second must regenerate the map.
