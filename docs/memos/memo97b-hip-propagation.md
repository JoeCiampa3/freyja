STATE: base bf309cae24a8 | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3538/3578 | dirty no

# Memo 97b: adr-0039 D2 propagated on Joe's PC, and fall_room's right-half ray

## Decision summary

- **What it means for Freyja.** The Windows rebuild reproduces memo 97 to the last printed digit. The hip is registered on the mesh, the bodies agree at the hip plane, and nothing above the pelvis moved. Every committed envelope product on this branch is now Windows-built and every generator downstream of the caches has been rerun. The PR is ready to merge except for two things: the cache push (I could not authenticate `gh`) and one test fixture (question 1).
- **Numbers that matter**, memo 97 (cloud) beside each:
  - thigh shear **58.44 mm, 8.32 deg** (58.44, 8.32); thigh **6.4433 l** (6.4433), pelvis **5.5640 l** (5.5640); closure **+0.022%** (+0.022%, gate 0.5%).
  - hip D4 quantities **+0.0 / -0.2 / -0.4 mm**, flag down (+0.04 / -0.22 / -0.44; limit 5 mm). `hip_registration.json` is byte-identical.
  - spine modules **unmoved**: `reservations_result.json` and `reserved/` byte-identical (pelvis station 57 mm, thorax 133 mm).
  - thorax and arm values: **none moved** in nine analyses and the characterization.
  - fall room with Joe's right-half ray: **back reading (a) 20 → 40 kN** (room 61.95 → 56.28 mm against the 57 mm stroke at 20 kN, short by 0.72 mm); **buttock reading (b) 20 → 10 kN** (105.63 → 116.29 mm against 113 mm).
- **Decisions for Joe:**
  1. `test_fall_room.py::test_g5_every_other_value_is_unchanged` is red: its fixture holds the pre-ruling room values. Recommend moving the fixture to the new `room.json`, as you ruled in memo 96b. The session's permission check refused to let me do it, so it is yours to run or approve (finding 3).
  2. Push the cache: run `gh auth login`, then `python tools/fy envelope cache push`. The tag will be `envelope-cache-d06247595f10`. Recommend doing it before the merge, because cloud sessions need it.
  3. The back now needs the 40 kN cap on the support-vertex ray. It misses 20 kN by 0.72 mm, inside one voxel. Recommend reading the back's room as marginal at 20 kN, not as settled at 40.
- **What would change this:** a cloud pull of `envelope-cache-d06247595f10` whose sha256s do not check, or a fall_room build on that cache that differs from this `room.json` beyond float noise.

## Findings

1. **The Windows build reproduces memo 97. Only the inputs hashes differ.**
   - Every ledger value is identical to the cloud build. The leg ledgers' hash moved ff8b352beb1c → 525cdd39e786, the trunk's 9846bfb1480d → fc556080a119, and the arms' stayed c201287211a2.
   - The cause is in `trial.inputs_hash`: since memo 97, `legs_hash_extra` puts `reg.hip_target` (the computed hip-plane section centroid) into the hash as a float, and its last bits differ between platforms. I did not confirm that bit by bit. It is the only float in the hash's JSON that memo 97 added.
   - Gates: 35 PASS, 0 FAIL. Gates products differ by float noise and the gates hash (01483c5bb413 → 7c0f65362ec1).
   - trunk, trunk-joints, offsets, corridor and free changed hashes only. hjc_lateral, hjc_ap and sculpt_stance_statics are byte-identical.
2. **No thorax or arm value moved** (prompt step 6; memo 97 expected none). Every output was compared leaf by leaf with its committed copy (numbers within 1e-9 relative counted equal):
   - axis_search, demand, packaging and the upper-arm characterization: inputs hashes, the thorax cache sha256 and float noise only.
   - yaw_room, yaw_elbow_room, yaw_concepts and the flexion clearance: byte-identical.
   - shoulder room: three numbers in its G-B1 chain moved, all adr-0039 D2's removal of the 11.85 mm trunk slide:
     - `shear_above_hip_mm` y -11.85 → 0.0;
     - `thorax_origin_xyz_mm` y -11.85 → 0.0;
     - `conformed_mm` y -204.92 → -193.07 (= -193.07 - 11.85 before).
   - The thorax cache is 197 bytes larger (46520695 → 46520892), as a Windows build.
   - fall arc: cache and hash fields only.
3. **fall_room: Joe's right-half ray is in.** `test_g5_every_other_value_is_unchanged` stays red.
   - The fix (commit bf309ca):
     - `right_half_ray` cuts the section's region at the midplane and uses the library's own `Section.chebyshev` and `Section.ray`.
     - The pelvis and thorax caches are read with their inputs hash checked against the ledger's, and are declared in `INPUTS_DECL`, so their bytes are in `room.json`'s inputs hash.
     - The origin and depth name the cache file, its sha256 and the station as their source.
   - The caches reproduce the ledgers' Chebyshev circles within 0.005 mm at every station checked (4 pelvis, 12 thorax), so the cache frame is the ledger frame.
   - Ray origins, both at station 70 mm (buttock) and 100 mm (back), against the committed file (built before memo 97, whole-section centre):
     - buttock (-1.66, -53.58) → (12.84, -79.61) mm, depth 110.63 → 121.29 mm;
     - back (1.19, -61.82) → (0.19, -85.82) mm, depth 98.45 → 99.51 mm.
   - The right-half circle is bounded by the midplane, so its centre sits about 26 mm further lateral than the old whole-section centre.
   - Caps that change: back reading (a) 20 → 40 kN; buttock reading (b) and its "modules elsewhere" variant 20 → 10 kN. The hip and knee caps do not change. Every moved number is in the appendix.
   - The g5 fixture (`tests/fixtures/falls/room_pre_t1.json`) holds the pre-ruling values, so g5 fails. You ruled in memo 96b that this fixture follows a regenerated `room.json`. I wrote a script that would do exactly that (new values, banner keys and the two pre-T1 "mesh SJC x" rows kept, format checked), and the session's permission check refused it as changing a test's expected values. Left red: decision 1.
4. **A consequence of finding 3: `room.json`'s inputs hash now needs the gitignored caches.** In a clone without `data/envelope/cache/pelvis.npz` and `thorax.npz`, `fall_room.inputs_hash` raises FileNotFoundError. So `test_analysis_inputs_hash`'s fall_room cases (currency and G-H1) error there instead of passing. The prompt asked for the cache in the hash, and a cloud session pulls the cache anyway. If you would rather the hash stay computable without it, the alternative is to record the sha256s in the output (as shoulder_room does) and keep them out of the hash.
5. **The test runner at 20 workers.**
   - The first full `fy test` (all 201 files fresh: the PATH change invalidated every record) ran out of memory on this 32 GB PC. `numpy._core._exceptions._ArrayMemoryError` appeared in 10 files (envelope_labels 18 errors, envelope_reserve, yaw_concepts, shoulder_room, fall_arc, demand, rerun, analysis_inputs_hash, elbow clearance, yaw_elbow_room), and others failed by knock-on.
   - Result: 3379 passed, 43 failed, 25 errors, 25 skipped, 2161.8 s.
   - At 8 workers every one of those files passed. I had set 20 from a session note (memo 98b ran 199 files at 20 in 626 s). Memo 99b's `--all` used 12, and I now recommend 12 for a fresh full run on this PC.
6. **`tests/test_testkit.py` hung under the traced runner, twice** (the numbers are from another session that looked into the stall):
   - In the 20-worker run its pytest process wrote 35 passing tests at 18:38, then blocked on `test_git_rev_list_is_keyed_like_log`, using 3.2 s of CPU over about 30 minutes, with no git or gpg child alive. You had it killed at about 19:10, and it reports `FAIL no tests (2161.3 s)`, exit 4294967295.
   - It also ended abnormally in the run before (the session ended mid-run): `FAIL … 31 passed`, no failure count.
   - Untraced and alone it passes (97 tests, 58.9 s). In my 8-worker rerun, traced, it passed (97 tests, 87.1 s).
   - The runner has no per-file timeout, so a stall lasts until someone kills it. Not changed (no brief asks).
7. **The cache is not published.** `gh` is not logged in on this PC, so `fy envelope cache push` was not run. `fy envelope cache key` reports `envelope-cache-d06247595f10: the local cache matches the committed ledgers`. Until it is pushed, a cloud session cannot pull the caches these products were built from.
8. **Stale record, left as the prompt says:** `sim/benchmarks/walk_reference.json` was made on snapshot 492fe816e6d8, and the current snapshot is a5b1487ee863. It needs the gait rerun on this PC that memo 96 listed. No run, gait or sweep was started.

## What ran (Joe's PC, 32 logical CPUs, the repo `.venv`)

| Step | Time |
|---|---|
| `fy envelope build` | 230.5 s |
| `fy envelope gates` | 251.1 s (the prompt expected about 15 min) |
| `fy envelope hip` | 95.4 s |
| `trunk` / `trunk-joints` / `offsets` / `corridor` / `free --segment thigh_R` | 5.9 / 4.1 / 2.4 / 20.1 / 32.5 s |
| `fy envelope reserve` | 17.0 s |
| `hjc_lateral` / `hjc_ap` / `sculpt_stance_statics` | 1.0 / 1.0 / 0.8 s |
| `fall_room` (after the fix) | 5.4 s |
| `shoulder_axis_search` / `shoulder_demand` / `shoulder_room` | 46.6 / 44.9 / 235.9 s |
| `shoulder_fall_arc` / `shoulder_packaging` | 508.8 / 511.1 s |
| `yaw_room` / `yaw_elbow_room` / `yaw_concepts` / `elbow_flexion_clearance` | 16.6 / 38.4 / 7.2 / 44.8 s |
| `fy characterize upper_arm` | 1.8 s |
| the thigh worked examples (5 `check` outputs and the foreign free ledger) | 40.6 s |
| `fy test`, 20 workers, all fresh | 2161.8 s (out of memory, finding 5) |
| `fy test`, 8 workers, the red files | 780.7 s |
| `fy test` before commit 0da41cf / bf309ca | 200.2 / 185.3 s |
| `fy state` | 193.5 s (188.7 s of tests) |

The thigh worked examples (`data/envelope/examples/thigh_components_*.out`, `thigh_foreign/pod_*.out`, `thigh_foreign/free/thigh_R.yaml`) were not in the prompt's list. `test_envelope_product_hashes` (9), `test_envelope_occupancy_cli` (1) and `test_envelope_foreign` (1) failed on them because they recorded the cloud leg hash. I regenerated them with the commands their tests use; only their hash lines changed.

## Tests

`fy state` on bf309ca: 3538 of 3578 passed. It ran 559 tests in 33 files (541 passed, 15 failed, 3 skipped) and reused 3019 tests in 168 files. Three files are untraceable and run every time. Every red file, by cause:

- **The rework queue until Joe stamps** work.upper-arm-cad and work.upper-arm-characterization (both stale; `Thread: 36 records | 2 work items | rework 2`), as on main: characterization_file gf5, thread_csv gs5, thread_hook (1), ui_graph (3), ui_impact (2), ui_why (2). 10 tests.
- **On main already** (memo 97): shoulder_packaging g5 (delta_theta_res 13.36 against adr-0025's 8.68), drives_shoulder g6 (the roll loop's preload, memo 96c), test_bias (2, memo 96 finding 7). 4 tests.
- **This memo's decision 1:** fall_room g5 (1 test).

test_envelope_arm_independence passed (3 tests, 628 s), as in memo 97.

## Mistakes

- I committed the merge of main (b376248: a conflict in the generated `docs/STATE.md`, resolved to main's copy and regenerated by `fy state`) before running `fy test`. Rule 1 asks for it before every commit, merges included. Every later commit ran it first.
- I ran the first full `fy test` at 20 workers and it ran out of memory: about 36 minutes for a run whose reds were mostly the machine (finding 5).
- One multi-line edit to `analysis/fall_room.py` (the docstring, the import and the declaration) went through a Python heredoc with exact-match asserts, against rule 1's "editor tool". A grep confirmed that it applied, and every later edit used the editor.

## Questions for Joe

1. The g5 fixture: move it to the new `room.json` (as in memo 96b), or keep it and change what g5 guards?
2. Will you push the cache (`gh auth login`, then `python tools/fy envelope cache push`), or should a later session do it once `gh` is signed in?
3. `room.json`'s hash now needs the caches present (finding 4). Keep that, or move the cache sha256s into the output and out of the hash?

## Appendix: every room number that moved in `data/falls/room.json`

Committed (built before memo 97, on the cloud ledgers ba5326486ef3 / c0badc04c210) against this build. Hip and knee moved through adr-0039 D2; buttock and back through the ruling, and through D2's voxel phase. Not listed: the inputs hash (994d4139b6a9 → 1af968e87ea7), the source records' hash fields and their `value_mm` (each equal to a `skin_depth_mm` or `hw_*` row below), and the two reading (a) labels. One occupant changed: beside the buttock's midline ray, the nearest module is now part.spine.m3, not m2 (gap 33.33 → 33.64 mm). The pelvis modules moved 1.03 mm to the right (memo 97 finding 5), and m2 and m3 sit about equally far from that ray. "v0" etc. are the zone's `variants` in order.

| Leaf | Committed | Now |
|---|---|---|
| back/ray_origin_mm x | 1.19 | 0.19 |
| back/ray_origin_mm y | -61.82 | -85.82 |
| back/reading_a/beside_the_ray/gap_mm | 14.75 | 38.75 |
| back/reading_a/claim_released_kg | 0.15 | 0.0 |
| back/reading_a/lowest_cap_kN | 20 | 40 |
| back/reading_a/room_mm | 61.95 | 56.28 |
| back/reading_a/s_res_mm | 57 | 29 |
| back/reading_a/skin_to_occupant_mm | 71.95 | 66.28 |
| back/reading_b/room_mm | 93.45 | 94.51 |
| back/shell t3 / t5 / t8 / t10 reading_a_mm | 63.95 / 61.95 / 58.95 / 56.95 | 58.28 / 56.28 / 53.28 / 51.28 |
| back/shell t3 / t5 / t8 / t10 reading_b_mm | 95.45 / 93.45 / 90.45 / 88.45 | 96.51 / 94.51 / 91.51 / 89.51 |
| back/skin_depth_mm | 98.45 | 99.51 |
| back/v1 (modules elsewhere, support-vertex ray) gap_mm | 33.82 | 57.82 |
| back/v1 room_mm | 93.45 | 94.51 |
| back/vertex_minus_ledger_mm | 2.8 | 0.74 |
| buttock/ray_origin_mm x | -1.66 | 12.84 |
| buttock/ray_origin_mm y | -53.58 | -79.61 |
| buttock/reading_a/beside_the_ray/gap_mm | 4.25 | 29.25 |
| buttock/reading_a/room_mm | 97.62 | 82.79 |
| buttock/reading_a/skin_to_occupant_mm | 107.62 | 92.79 |
| buttock/reading_b/claim_released_kg | 0.15 | 0.25 |
| buttock/reading_b/lowest_cap_kN | 20 | 10 |
| buttock/reading_b/room_mm | 105.63 | 116.29 |
| buttock/reading_b/s_res_mm | 57 | 113 |
| buttock/shell t5 / t10 cheb_r_mm | 96.58 / 91.63 | 96.63 / 91.6 |
| buttock/shell t3 / t5 / t8 / t10 reading_a_mm | 99.62 / 97.62 / 94.62 / 92.62 | 84.79 / 82.79 / 79.79 / 77.79 |
| buttock/shell t3 / t5 / t8 / t10 reading_b_mm | 107.63 / 105.63 / 102.63 / 100.63 | 118.29 / 116.29 / 113.29 / 111.29 |
| buttock/skin_depth_mm | 110.63 | 121.29 |
| buttock/v0 (midline hw_post) gap_mm | 33.33 | 33.64 |
| buttock/v0 room_mm | 14.72 | 14.3 |
| buttock/v0 skin_to_occupant_mm | 24.72 | 24.3 |
| buttock/v1 (modules elsewhere, support-vertex ray) claim_released_kg | 0.15 | 0.25 |
| buttock/v1 lowest_cap_kN | 20 | 10 |
| buttock/v1 room_mm | 105.63 | 116.29 |
| buttock/v1 s_res_mm | 57 | 113 |
| buttock/v2 (modules elsewhere, midline) room_mm | 83.63 | 83.21 |
| buttock/vertex_minus_ledger_mm | 0.62 | 4.46 |
| hip/reading_a/room_mm | 34.95 | 34.27 |
| hip/reading_a/skin_to_occupant_mm | 44.95 | 44.27 |
| hip/reading_b/room_mm | 157.61 | 157.96 |
| hip/shell t10 cheb_r_mm | 90.26 | 90.15 |
| hip/shell t3 / t5 / t8 / t10 reading_a_mm | 36.95 / 34.95 / 31.95 / 29.95 | 36.27 / 34.27 / 31.27 / 29.27 |
| hip/shell t3 / t5 / t8 / t10 reading_b_mm | 159.61 / 157.61 / 154.61 / 152.61 | 159.96 / 157.96 / 154.96 / 152.96 |
| hip/skin_depth_mm | 162.61 | 162.96 |
| hip/v0 (contact vertex's own x) room_mm | 26.21 | 25.54 |
| hip/v0 skin_to_occupant_mm | 36.21 | 35.54 |
| hip/v1 (modules not in the pelvis) room_mm | 157.61 | 157.96 |
| hip/v2 (10 mm below the HJC plane) room_mm | 158.61 | 158.69 |
| hip/v3 (HJC node, pelvis frame) room_mm | 70.78 | 70.76 |
| hip/v3 skin_to_node_mm | 75.78 | 75.76 |
| hip/v4 (HJC node, thigh frame) room_mm | 82.75 | 70.98 |
| hip/v4 skin_to_node_mm | 87.75 | 75.98 |
| hip/v5 (thigh hw_lat at station 0) room_mm | 82.66 | 70.89 |
| hip/v5 skin_to_node_mm | 87.66 | 75.89 |
| hip/vertex_minus_ledger_mm | 0.65 | 0.3 |
| knee/reading_a/room_mm and reading_b/room_mm | 51.08 | 51.03 |
| knee/shank_top_hw_ant_mm | 56.11 | 56.08 |
| knee/shell t3 / t5 / t8 / t10 cheb_r_mm | 43.58 / 41.55 / 38.57 / 36.52 | 43.66 / 41.68 / 38.64 / 36.63 |
| knee/shell t3 / t5 / t8 / t10 reading_b_mm | 53.08 / 51.08 / 48.08 / 46.08 | 53.03 / 51.03 / 48.03 / 46.03 |
| knee/skin_depth_mm | 56.08 | 56.03 |
| knee/thigh_min_inscribed_t5 r_mm | 41.55 | 41.68 |
| knee/v0 (cheb_r_t5 at the row) room_mm and skin_to_node_mm | 41.55 | 41.68 |
| knee/v1 (shank top hw_ant) room_mm | 51.11 | 51.08 |
| knee/v1 skin_to_node_mm | 56.11 | 56.08 |
| knee/vertex_minus_ledger_mm | 0.34 | 0.39 |

## Addendum (2026-12-09, Joe's rulings, applied in the cloud)

1. Decision 1, approved: `tests/fixtures/falls/room_pre_t1.json` now holds the regenerated `room.json`'s values, keeping its own banner keys and its two pre-T1 "mesh SJC x" rows, as in memo 96b. The diff is the moved numbers in this memo's appendix and the two reading (a) labels. `test_fall_room.py`: 21 passed, 1 skipped, on the pulled cache.
2. Decision 2, done by Joe: `envelope-cache-d06247595f10` is published (2026-12-09 00:28 UTC). A cloud session pulled it (10 files, 267.5 MB, every sha256 checked) to run step 1.
3. Decision 3, Joe: the back's room is read as **marginal at 20 kN** (0.72 mm short of the 57 mm stroke, inside one voxel), not as settled at 40 kN.
4. Question 3 had no answer, so the default holds: `room.json`'s inputs hash keeps the pelvis and thorax caches, and a clone needs the cache to compute it (`fy envelope cache pull`).
