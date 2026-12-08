STATE: base 2d1ab503c88c | brief architecture sha256:e5018ff61b80, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3371/3457 | dirty yes

# Memo 96c: Joe's "go" items, and PR 88 merged into PR 92

Same branch as memos 96 and 96b (`claude/project-thread-rycmbb`, PR 92), cloud container, 2 test workers.

## Decision summary

**Every item Joe said go to on 2026-12-08 is done.** Three things happened after that:
- The rebuilt arm field (k 1.054395) cost the Ø45 yaw-in-arm box its length.
- It moved the lateral fall's contact row.
- Merging PR 88 shows the roll cable loop needs 288.5 N of preload against the chosen 280 N.

| Number | Now | Before |
|---|---|---|
| r_box from 120 to 170 mm (lateral skin binds) | 22.1 mm | 22.5 mm (Ø45 needs 22.5) |
| S-D45 box, overall | 81.55 to 119.0 mm, 37.45 mm long, 0 concepts | 80.33 to 178.0 mm, 97.67 mm, 12 concepts |
| Ledger inscribed radius at 120 / 130 mm (G-A2) | 31.85 / 31.37 mm, gate passes | 19.21 / 21.11 mm (memo 81's pinholes) |
| Lateral fall, worst \|M\| at gamma 45 | 674.16 N m | 642.76 N m (memo 74: 643) |
| Lateral fall, governing gamma-0 moment | 60 N m | 120 N m |
| Roll loop preload needed after eta_cap | 288.5 N, 63 of 18988 samples slack at 280 N | 279.4 N (memo 94b), taut at 280 N |

Joe's decisions:
- **Roll preload**: decided on his card ("Wait for the CAD placement"). The preload stays 280 N and test_drives_shoulder g6 stays red until he places the spine modules and the map is rerun.
  - The drum radius (19.67 mm, was 20.15) and bend (164.1°, was 167.6°) that moved come from the provisional "modules on" placement. Joe plans to redo that placement.
- **S-D45**: decided on his card ("Record it as empty").

The demand tie fix also needs checking on Joe's PC: Windows and Linux should now print the same D2 poses.

What would change the conclusions:
- A spine-module placement that changes the chest reserve moves the roll preload requirement again.
- A re-sculpt of the arm (adr-0042) moves r_box.

## What changed

1. **Retarget hash.** test_retarget's rigid-trunk hash is 9576b383433ba79f, from Joe's PC run with the Camargo data. It was 1d8bdf9e30782a49. It is skipped in the cloud (no Camargo data).
2. **Shoulder demand ties.** `analysis/shoulder_demand.py` treats static maxima within float noise as ties. The noise is attest's 1e-9 relative and 1e-12 absolute, the repo's existing rule, so no tolerance was chosen. The search order breaks the tie (`first_max`, `beats`).
   - The D2 |M| maximum is a ridge of poses equal to about 1e-10.
   - Windows picked axial −95° / phi 34° and Linux −75° / 54°, so the printed pose depended on the platform.
   - Now (design payload) it is axial −99.6°, entry A1. Values move by at most 1e-9 relative: 12.11157713 → 12.11157712 N m.
   - Changed poses: D2 design/nominal/none M and sphere M, design axis 3, nominal and none sphere axis 3, and D4 axis 3.
   - New test: `test_a_static_maximum_that_ties_within_float_noise_takes_the_first_pose`.
   - Not verified on Windows: I have no Windows machine. Joe's next `fy test` on the PC shows it.
3. **Yaw room cut point.**
   - `data/shoulder/inputs/yaw_room.yaml` has `zones/pinch_station` = 120 mm, typed with Joe's source of 2026-12-08.
   - `analysis/yaw_room.py` reads it instead of the ledger's `pinch_stations`. That list is empty on the rebuilt ledger: memo 81's pinhole is gone.
   - It stops and asks if the station is not a profile station.
   - New test: `test_the_pinch_station_is_an_authored_input_not_the_ledgers_list`.
   - yaw_room, yaw_elbow_room and yaw_concepts reran on the new characterization file. yaw_room reads the elbow's governing moment from it: 316.53 N m, was 317.75.
4. **G-A2.**
   - memo 81 finding 1's strict xfail is removed, as its reason says ("Remove when the arm cache's pinholes are fixed and the ledger rebuilt"). It was XPASSing.
   - memo 75's region-held disc is re-recorded at 9.46 / 0.0 mm at 100 / 110 (was 3.23 / 14.14). The region field moved with the rebuild.
   - No tolerance changed.
5. **S-D45** (Joe's card: record as empty).
   - The lateral skin is 0.4 mm closer to the tube axis from 120 to 185 mm: r_skin 23.6 against 24.0.
   - So r_box is 22.1 to 22.2 mm there, under the 22.5 mm a 45 mm box needs.
   - Every K044 stack plus reducer plus the 8 mm allowance is longer than 37.45 mm, so the block holds no concept.
   - The tests pin the new box and the empty block. The K044 mutation test checks that the edit moves the hash and nothing else.
   - The Group A baseline boxes (Ø30 to Ø44) are each about 3 mm longer: Ø44 103.45 mm, was 100.67. Concepts are 468, was 453, and still none pass. memo 84's fraction-rule block has 237 concepts, was 195 (test_shoulder_rerun re-pinned).
6. **Characterization.**
   - `tools/characterization/geometry.strip_empty_ends` drops zero-area sections at either end of the ledger and reports them (`report.empty_end_rows_mm`, [0.0] now).
   - An empty row between two sections is kept, so its nan still stops the run.
   - New test: `test_an_empty_end_section_is_skipped_and_an_interior_one_is_kept`.
   - `fy characterize upper_arm` reran (2 s). The pins it moved:
     - joint station 36 → 38 mm;
     - the elbow bracket's last row 291.2 → 294.2;
     - the shoulder bracket offsets (6, −4) → (8, −2);
     - hw_lat at 40 mm 34.3 → 33.78;
     - volume 0.8346 → 0.8351 l (also in test_ui_data);
     - the lateral fall's worst |M| 642.8 → 674.16 N m.
   - The ledger's mesh length against the sheet now uses adr-0042's 2026-12-08 amendment tolerance, 6e-3 relative. It is 254.81 against 256.22 mm, the accepted 1.0055 stretch. It was held at 0.1 mm.
   - Finding, the fall moment: the lateral contact sits on the first ledger row with lateral skin, station 40. With the joint station at 38 that row is 2 mm below the SJC instead of 4, so the gamma-0 moment halves (30 kN × 2 mm) and the gamma-45 one rises 4.9%. The rating moment follows the 10 mm station grid, not the anatomy. Worth a look when the fall contact is next revised. No change made.
7. **PR 88 merged in** (main 2bcf9f6). The only textual conflict was the generated `docs/STATE.md`, kept ours and regenerated.
   - PR 88's `drives/jnt.shoulder.yaml` addressed the Bowden drum radius and bend under the key `r_cap=29.33|mu=0.10`. PR 92's k re-closure renamed that key to `r_cap=28.55|mu=0.10`, so the drive file did not validate. The 4 addresses now name the new key; the quantity and meaning are unchanged.
   - `fy drive map jnt.shoulder` reran: 188 trials, power balance worst 6.9e-13.
   - Roll: r_drum 19.672 mm (was 20.147), bend 164.14° (was 167.55°), r_cap 28.546 (was 29.326).
   - Pitch: r_drum 16.766 (was 17.368), bend 230.90° (was 228.18°).
   - The roll loop after eta_cap needs 288.50 N (was 279.39); the pair check without eta_cap needs 274.07 N (was 265.42). At Joe's 280 N, 63 of 18988 loaded/unloaded samples go slack. So test_drives_shoulder `test_g6_the_roll_loop_stays_taut_through_the_conduit_after_eta_cap` is red.
   - I did not change the preload: it is a design value (CLAUDE.md rule 3). Joe chose to wait for his CAD placement (card, 2026-12-08).

## Tests

- The work commit (a1f561d):
  - `fy test` ran 57 files and reused 2222 tests in 134. Result: 1108 passed, 22 failed, 25 skipped, 1773 s.
  - The new reds were the yaw rooms being stale against the characterization file, and three pins. They were fixed and rerun directly: yaw room, elbow room and concepts, test_ui_data, test_shoulder_rerun, test_analysis_inputs_hash, test_characterization_* (127 passed; 1 failed, gf5, the stamp).
- The merge (2d1ab50): `fy test` ran 60 files and reused 2343 tests in 136; 1093 passed, 14 failed, 7 skipped in 642 s. The 14 are the known reds below plus test_drives_shoulder g6.
- Still red and known (memo 96b):
  - test_bias (memo 96 finding 7);
  - test_shoulder_packaging's adr-0025 r_c (spine modules, Joe's CAD);
  - the rework-queue tests until Joe stamps work.upper-arm-characterization and work.upper-arm-cad: test_characterization_file gf5, test_ui_graph, test_ui_impact, test_ui_why, test_thread_hook, test_thread_csv.
- New red: test_drives_shoulder g6 (the roll preload, item 7).

## My mistakes

- I reran yaw_room before rerunning the characterization, which it reads. The first `fy test` caught the yaw outputs as stale, and I reran them.
- Memo 96 listed yaw_room as "blocked on the new arm ledger". It did not say that the committed yaw files were still on the old arm. The S-D45 loss and the r_box shift therefore come from the k re-closure, not from the pinch-input change. The pinch input only names the zone split.

## For Joe

1. After the spine-module CAD placement: rerun `fy envelope reserve`, the packaging analysis and `fy drive map jnt.shoulder`, then revisit the roll preload.
2. On the PC: `python tools/fy test` once after pulling, to see that the D2 tie poses now match Linux. test_shoulder_demand and test_analysis_inputs_hash[shoulder_demand] should pass on Windows.
3. The stamps (work.upper-arm-characterization, work.upper-arm-cad) when you are content with the characterization above.
4. Later, separate: the Windows testkit tracer KeyError (a lower-cased temp path).
