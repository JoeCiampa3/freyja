STATE: base 88c448ad14e2 | brief architecture sha256:e5018ff61b80, ariadne sha256:5120f9bec732 | snapshot sha256:a5b1487ee863 | tests 3253/3373 | dirty yes

`fy test` on these changes ran all 191 files (records lost to a worker restart): 3252 passed, 27 failed, 24 errors in 3517 s. The 27 included the arm-independence file, which had started before its edit. `fy state` then ran 19 files (272 passed, 26 failed, 24 errors; arm independence 3 passed in 2656 s) and reused 3040 tests in 172 files; over the suite 3253 of 3373 passed.

The red files and their causes:
- test_yaw_room, test_yaw_elbow_room, test_characterization_file, test_characterization_geometry and two test_analysis_inputs_hash cases: the arm ledger (item 3).
- test_shoulder_packaging's r_c: the spine modules (item 1).
- test_ui_graph, test_ui_impact, test_ui_why, test_thread_hook and test_thread_csv: the rework queue, until Joe's stamp.
- test_retarget: the Camargo processed data is absent in the cloud.
- test_bias: memo 96 finding 7.

# Memo 96b: Joe's rulings on memo 96, applied

Same branch as memo 96 (`claude/project-thread-rycmbb`, PR 92), cloud container, 4 workers.

## Decision summary

**Joe's rulings of 2026-12-07/08 on memo 96 are applied. Every test that failed only because a printed number predates the k re-closure now carries the new number, with the printed one beside it.**
- The two tolerance rulings are applied: the sheet-vs-placement tilt check is 0.37°, and the arm stretch is accepted.
- The arm-independence failure was float noise, not an arm reaching the legs. It is now compared within the repo's noise rule.

| Number | Now | Printed before |
|---|---|---|
| Elbow static torque, design / nominal / none (adr-0008) | 5.02 / 3.46 / 1.90 N m | 5.00 / 3.45 / 1.89 |
| Fall arc G1, \|SJC − P\| at c = 15 / 25 / 35 (memo 70) | 186.5 / 177.0 / 167.5 mm | 185.8 / 176.3 / 166.8 |
| Thigh volume, arms displaced minus baseline | 1 ulp (6444133.393847958 vs …957 mm³) | bit-identical required |
| Example pelvis box infeasible margin (memo 55) | −11.75 mm | −11.64 |

Still open, and Joe's:
- **Item 1 (spine modules).** Joe will place them himself in CAD by fitting primitives in the mesh. Until then test_shoulder_packaging's adr-0025 r_c pin (13.36 against 8.68 mm) stays red. It is the only red that item causes.
- **Item 3 (arm ledger).** Explained to Joe; it waits on his go. Two changes are proposed:
  - yaw_room's pinch station becomes an authored input (120 mm, memo 81);
  - the characterization skips an empty end section.
- **PC steps:** `fy envelope gates`, `fy gait walk_treadmill --write-extract`, `fy gait walk_treadmill_sculpt`, then `fy runs envelope`.

## What changed

1. **Old-k decision numbers** (Joe: "fine with me"), each with the printed value in a comment:
   - test_shoulder_demand: the arm lengths 256.2 / 260.4 mm (were 255.2 / 259.4) and the G1 torques. The same G1 reference moves in `data/shoulder/inputs/demand.yaml`, with its source naming adr-0008's new Amendments line. `analysis/shoulder_demand.py` reran (56 s); its G1 now passes. Only the gate block and the inputs banner changed. The downstream analyses stay current, by test_analysis_inputs_hash.
   - test_characterization_loads:
     - ADR_0008 5.02 / 3.46 / 1.90;
     - INERTIA 0.047 / 0.097 / 0.148 (was 0.046 / 0.097 / 0.147);
     - SWING S2 (0.34, 5.4, 1.47) and S3 (1.34, 6.4, 2.95);
     - the lateral contact's skin depth 33.78 (was 34.3).
   - test_shoulder_rerun: memo 84's table recomputed on the new k. The Bowden keys are now r_cap 28.55 with bends 151.54 / 61.54 (were 29.33, 151.62 / 61.62). One row had to split: the AK10-9 v2 and v3 on the pitch Bowden now differ at 540 deg/s (1.0699 against 1.0629), where memo 84 printed both as 1.0586.
   - test_shoulder_packaging: the 360/720 demand row is (8.7, 20.7, 27.6), (12.1, 31.5, 42.5), (4.8, 9.9, 9.0).
   - test_fall_room: R1's SJC x −5.07 (memo 68 −5.12). The frozen fixture `tests/fixtures/falls/room_pre_t1.json` was updated as on 79ce0e4: a script set each leaf whose fixture value equalled the previously committed room.json (821d8b6) to the new value. That was 140 leaves. The 12 leaves that already differed (the two mesh-SJC rows the test strips, and the banner) were left as they were.
   - `analysis/shoulder_fall_arc.py`: MEMO70_LENGTHS_MM became 186.5 / 177.0 / 167.5. The script reran (755 s), and G1 passes.
   - test_envelope_frames:
     - the six authored trunk example pose files carry the model's HJC x 56.9373 mm (was 56.7188), header comments included;
     - memo 55's margins are pelvis box 37.11 / −11.75, thorax box 17.94 / −33.96, union 39.35 with an overrun of 36.94 (were 37.12 / −11.64, 17.51 / −34.40, 39.42 / 37.32).
   - decisions/0008: an Amendments line with the new D2, D3 and D7 figures.
2. **Abdomen tilt** (card: keep 16.6, widen the check). test_stand_trunk_tilts compares the sheet's tilts with the placement to 0.37°, which is 0.1 of the MC SD of 3.7°. It was 0.05°, the rounding of a value typed to one decimal.
3. **Arm stretch** (card: accept). test_envelope_arm_bodies accepts a stretch within 6e-3 (it was 1e-3) and a conform effect under 0.02 l (it was 0.01). decisions/0042 has an Amendments line.
4. **Arm independence** (card: compare within float noise).
   - The baseline thigh volume is 6444133.393847957 mm³ and the displaced one is 6444133.393847958: a 1.5e-16 relative difference. No feature changed.
   - Why it happens:
     - 470 right-arm vertices lie in the thigh's z band, so the hand sets the thigh grid's x-y extent. trial.build_segment snaps the lower bounds to the lattice and pads the upper bounds unsnapped.
     - Moving the hand therefore changes the grid's size but not its phase, so no voxel changes.
     - `field.volume` sums a differently shaped array, and the last bit moves.
   - The test now compares every leg output within `attest.NOISE_REL` (1e-9 relative) and `NOISE_ABS`.
   - The mutation test, which shows the old bounding box does reach the legs, now requires a difference beyond that noise. That makes it stricter.
