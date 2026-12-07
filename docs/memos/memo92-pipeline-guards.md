STATE: base dcf051eb147c | brief architecture sha256:e5018ff61b80, ariadne sha256:5120f9bec732 | snapshot sha256:830c0525744a | tests 3327/3337 | dirty yes

`fy state` ran 26 files (420 passed, 1 skipped) and reused 2917 tests in 160 files, 162.4 s; over the whole suite 3327 passed, 0 failed, 10 skipped. Dirty: this memo, untracked when `fy state` ran, plus `CLAUDE.md` and `docs/STATE.md`, all committed with it.

# Memo 92: pipeline guards (memo 91 findings 2, 3, 4, 5, 6, 7, 8 and the post-stamp gs5 failure)

Brief: `docs/briefs/architecture/pipeline-guards-brief1.md`, sha256 e5018ff61b80 (checked, matched), on `claude/pipeline-guards` from `main` 7bae22c, Joe's Windows machine, 6 logical CPUs. Eight commits, one per task.

## Decision summary

**All eight guards are in, each with a mutation test that fails the guard with a message naming the file and the numbers. None fired on `main`: the current tree is consistent. One committed result changed, as the brief allowed: 14 `at_s_mm` values in `data/shoulder/fall_arc.json`.** One consequence the brief did not name: `data/shoulder/packaging.json` had to be regenerated for its `inputs` hash (no values moved).
- The generators that rerun the registration (`shoulder_room`, `shoulder_fall_arc`, `fall_room`) now compare the live origins with the cache's, to 1e-6 mm per coordinate. On main the largest difference is 0.0 mm. With a 4.63 mm lateral shift (the memo 91 case) the guard stops all three; without the guard `fall_room` completes silently (the test fails with "DID NOT RAISE").
- `fy test` to a redirected cp1252 stdout no longer crashes. The full run of 184 files (3288 passed, 3204.5 s, 4 workers) wrote its summary and exited 1 for the one real failure (gs5, T8's target). Memo 91: summary lost, exit 1 whatever the result.
- The pre-commit hook now refuses a commit whose thread inputs are unstaged. It names the files; it does not build from the index (reason in T3).
- `fy state` carries a `Stale records:` line. On this tree it reports 1: `sim/benchmarks/walk_reference.json` (snapshot 492fe816e6d8, now 830c0525744a), which is pinned on purpose.
- Envelope products: 32 tracked files, 46 recorded hashes, 0 problems on main. Memo 91 found 9 stale; the guard would have caught all of them.
- gs5 on main 7bae22c: the old test fails; the rewritten file passes 22 of 22.

Decisions for Joe:
1. `walk_reference.json` is flagged stale by T4 and will be on every `fy state` until it is refreshed or exempted. Recommend leave it pinned and accept the line; a baseline refresh is its own task.
2. T3 also refuses a commit when a needed thread input is untracked (brief says "tracked file"). Recommend keep it: an untracked new record is the same silent disagreement.
3. Add `fy thread index-check` to CLAUDE.md's command list? Recommend yes; I did not, because CLAUDE.md changes only when you ask.
4. Extend T1 to the forearm and hand caches? They have no registration-derived origin I could check (see T1). Recommend no until D2 changes the registration.

A finding that would change the conclusion: a guard that passes on main only because it is vacuous. One is: the upper-arm cache check (T1) compares against (0,0,0), which does not depend on the registration, so it can only catch a cache written with a different convention.

# Findings first

1. **No guard fired on main.** T1 differences 0.0 mm; T6 0 problems in 32 files; T8 the new gs5 passes; T4 reports only the pinned `walk_reference.json`.
2. **T5 moved 14 committed values** (table below). Memo 91's rebuild had put 23 rows on noise values (commit dd31524); all 23 now read 0.0.
3. **T5 needed a `packaging.json` regeneration** (hash only; 3 tests failed on the stale hash before it). See T5.
4. **The T1 cache-dependent mutation tests skip in a clone without `data/envelope/cache/`.** On this machine they ran.
5. **I wrote the T1 guard before its test.** Rule 1 says test first. I put the guard back in a stash to show the failure afterwards (T1).

# Per task

## T2: the test report survives a console that cannot encode the log (commit d71d603)

Changed: `tools/testkit/__init__.py` gets `backslashreplace(stream)` and `say(text, file)` (a print that falls back to escaping on `UnicodeEncodeError`; `sys.stdout` is looked up at call time); `build_generated` defaults to `say`. `tools/testkit/runner.py`: `Runner(root, say=None, jobs=None)`; `_report` writes `trace-holes.txt` before any console line, then the failure dump, the TRACE HOLE lines, the FAILED lines and the summary. `tools/fy/cli.py::run_tests` calls `backslashreplace` on stdout and stderr. `register-nightly.ps1` needs no change: its command already runs `python -X utf8`.

Mutation / test: 5 new tests in `tests/test_testkit.py` (93 pass in the file) drive a failing suite whose assertion message holds U+00B1 and U+FFFD (built with `chr()`) against a strict cp1252 stream. Before the implementation: 4 failed, 1 passed (`AttributeError: ... backslashreplace`). After: summary and TRACE HOLE lines survive, the holes file exists before the report, and `cli.run_suite`'s exit code follows the result. Guard on main: none; it is a crash fix.

Real run: the full-suite run after T2 went to a redirected cp1252 stdout, ended with its summary line and exit 1 for the single gs5 failure.

## T8: gs5 checks each work item's current stamp only (commit 0a17f8c)

Changed: `tests/test_thread_csv.py` has helpers `current_stamp_rows` and `stamp_mismatches`; `test_gs5_every_recorded_hash_still_matches` reads `store.stamps[work][-1]` plus the CAD sidecars, and keeps the every-address-resolves assertion. Two fixture tests on `fixture.generate(root, 0)`, work.thigh-cad:
- `test_t8_an_old_stamp_whose_hashes_no_longer_match_does_not_fail_when_the_newest_matches`;
- `test_t8_changing_an_input_the_newest_stamp_consumes_fails_naming_the_address_and_both_hashes`. Output of the mutation (thigh_right_mass 9.49 to 9.50): `work.thigh-cad stamp 20261001-1000: snapshot#/thigh_right_mass recorded 536e69a01f89, now 587eb2ad1fa7`.

Result on main: in a scratch worktree of 7bae22c the old gs5 fails (it reads the superseded `20261130-1340.json` of work.upper-arm-characterization), and the rewritten `tests/test_thread_csv.py` gives 22 passed. The worktree is removed.

Other readers of all stamps, left alone: `tests/test_ui_address.py::committed_addresses` reads every stamp's addresses but compares the app's hash with the build's hash, not with the recorded one, so a restamp cannot turn it red. `tests/test_ui_why.py` reads only the baseline stamp.

## T7: the 157 test says what the snapshot says (commit 7bb2d7d)

Changed: `tests/test_envelope_joint_poses.py`, the old `test_157_degrees_is_past_the_models_limit_and_is_posed_there_not_at_150` is now `test_the_elbow_limit_the_snapshot_and_the_mechanism_end_are_all_157_and_the_pose_there_differs_from_150`. It asserts the model limit, `snap()["elbow_flexion"]` and the mechanism end in `data/characterization/inputs/upper_arm.yaml` are all 157, keeps the 150-vs-157 transform comparison (7.0 degrees) and asserts the two poses differ.

Mutation: setting the mechanism end to 150 makes it fail (reverted). 14 pass in the file. Guard on main: none.

## T6: every tracked envelope product records the current inputs hash (commit 5cb2be3)

New `tests/test_envelope_product_hashes.py`, 10 tests. It walks `git ls-files data/envelope` (not png/obj/stl) and recomputes the hash each product should record:
- ledgers and sections CSVs against the ledger's own `inputs_sha256_12`;
- `.out` files ("segment X (inputs H)") against the segment's ledger;
- free ledgers with `occupancy.inputs_hash` (registry dir `base/components` if present, else `base`; trunk frame offset from `frames.model_to_segment_mm`);
- `trunk_bodies.json` and `arm_bodies.json` against `trial.inputs_hash(...)` = 5082ffd500dc;
- `trunk_registration.json` against `trunk._inputs_hash(...)` = de2d44ddecec;
- a file with a hash and no rule fails the test (the "unknown product" mutation).

Covered on main: **32 files, 46 recorded hashes, 0 problems.**

| Family | Files | Which |
|---|---|---|
| ledger | 20 | yaml and `_sections.csv` of abdomen, foot_R, forearm_R, hand_R, head_neck, pelvis, shank_R, thigh_R, thorax, upper_arm_R |
| gates | 2 | `arm_bodies.json`, `trunk_bodies.json` |
| free ledger | 4 | `corridor/free/{abdomen,thorax}.yaml`, `examples/thigh_foreign/free/thigh_R.yaml`, `free/thigh_R.yaml` |
| worked example `.out` | 5 | `examples/thigh_components_{colliding,feasible,outside}.out`, `examples/thigh_foreign/pod_{colliding,feasible}.out` |
| trunk registration | 1 | `trunk_registration.json` |

Ledger hashes: legs 7b7577eedb0f, trunk 85952f7b919e, arms f15d689ec839. Free: corridor abdomen 29cbaa3be237, corridor thorax d9365e2f8082, examples/thigh_foreign cd117f15281d, free/thigh_R b8684d22db73.

Skipped: `components/cad/*` (a CAD sidecar hash, covered by the CAD tests). Exempt, each in the test with its reason: `data/envelope/v2_check.json` (records mesh-file hashes only; its numbers were not regenerated in memo 91) and `sim/benchmarks/walk_reference.json` (pinned to an older snapshot and model on purpose).

Mutations (on a temp copy of the tracked files), all fail naming file and hashes:
- thigh_R ledger and CSV hash set to 000000000000: 5 `.out` files and 2 free ledgers fail, e.g. `records inputs 7b7577eedb0f, but ledger data/envelope/thigh_R.yaml's inputs_sha256_12 is 000000000000` and `records inputs b8684d22db73, but the hash recomputed ... is b025127cee3a`;
- a sections CSV banner changed;
- corridor free margin 5.0 to 6.0;
- `thigh_right_pos_y` moved by 4.6 mm: `trunk_bodies` and `arm_bodies` (5082ffd500dc vs 16102632425d);
- Dumas table `reference_length_mm.thorax` +1: `trunk_registration`;
- an unknown product carrying a hash.

Beyond the brief's wording: the gates products (`trunk_bodies`, `arm_bodies`) and `trunk_registration` are recomputed from the mesh, snapshot and ANSUR ratios, not read against a ledger. It is cheap and they are exactly the kind of product memo 91 found stale.

## T4: `fy state` lists records made on another model or snapshot (commit 74901d0)

Changed: `tools/state/__init__.py` gets `stale_records(root, meta)` and `stale_line(root, meta)`; `generate` inserts one line `Stale records: N (...)` after the Model sha256 line (the STATE line is unchanged; with no `snapshot.meta.json` it says "not checked"). It reads the latest run record per scenario, the tracked `gait_extract.json` and the pinned `walk_reference.json`, and not the untracked `gait.json`. Runs and the extract are judged by model hash, `walk_reference.json` by snapshot hash.

Mutation / tests: 5 new tests in `tests/test_state.py` (53 pass) make a record with a foreign model hash, a foreign snapshot hash, a matching one and a missing meta, and assert the line. On this tree: `Stale records: 1 ... sim/benchmarks/walk_reference.json snapshot sha256:492fe816e6d8, current sha256:830c0525744a`. That is the one record the cloud already knew to be pinned; it is the only one on main. `docs/STATE.md` is 117 lines against the limit of 119.

## T3: the pre-commit hook refuses a commit whose thread inputs are not staged (commit 6c10d4c)

Design choice: refuse, not build from the index. The build reads many repo files by path and by address; building from the index would need a `checkout-index` scratch tree and would hide the disagreement instead of naming it.

Changed: `.githooks/pre-commit` runs `"$PY" tools/fy thread index-check` first, inside `if [ -d thread ]`. New `tools/thread/readset.py`: `read_set` is a superset of what the build reads: `FIXED_DIRS` (thread/records, thread/stamps, decisions, roadmap/nodes), `FIXED_FILES` (params/snapshot.csv, sim/models/freyja.xml, checks/joint_polarity.yaml, sim/scripts/pre_processor.py) and every file named by an address in records, stamps or `b.sources`; generated outputs are excluded. `unstaged` = (git diff names + untracked, not ignored) intersect the read set. `cmd_index_check` in `tools/thread/cli.py` prints "have unstaged changes or are not tracked yet ... Stage them (git add), or stash them" and returns 1. The `.githooks/` row of `CONVENTIONS.md` section 2 is updated in the same commit (rule 7).

Mutation / tests: 4 new tests in `tests/test_thread_hook.py` (8 pass) in a throwaway repo: a commit with an unstaged input is refused, names the file, and leaves HEAD and the generated outputs unchanged; staged inputs, unrelated unstaged files and unrelated untracked files do not block; a valid untracked new record blocks; the read set holds the expected files. Guard on main: none (the tree's thread inputs are all committed).

Beyond the brief: the untracked-record case (decision 2).

## T5: the seam's `at_s_mm` is the smallest s within 1e-9 mm of the least distance (commit a7acc3e)

Changed: `analysis/shoulder_fall_arc.py` gets `SEAM_TIE_MM = 1e-9` and `seam_least(samples)` returning (least, smallest s with v - least <= tol). `run()` collects `seam_samples` of (s, v) from the rest sample, the clear steps and the clear-bisection mids. The `binds_at_rest` branch is unchanged. The tolerance is the brief's, not mine.

Tests (3 new in `tests/test_shoulder_fall_arc.py`): plateau noise gives the same `at_s_mm` (0.0) for two noise patterns where the old rule differed (old rule: `old(noise(60)) > old(noise(30)) > 0`); a real 3 mm dip still wins, 5e-10 is a tie and 2e-9 is not; the least value is unchanged.

`data/shoulder/fall_arc.json` regenerated (7 min 7 s). **14 `at_s_mm` moved; nothing else changed.** All 14 are path A-A, i = 0, state off, and flat from rest (path_min_mm equals rest_mm); each moves to 0.0:

| Scenario | Row | at_s_mm before (mm) | after |
|---|---|---|---|
| sideways | 78 | 26.25 | 0.0 |
| sideways | 96 | 26.58 | 0.0 |
| sideways | 114 | 19.79 | 0.0 |
| sideways | 120 | 71.93 | 0.0 |
| lateral | 186 | 24.0 | 0.0 |
| lateral | 192 | 87.76 | 0.0 |
| lateral | 204 | 26.58 | 0.0 |
| lateral | 210 | 97.62 | 0.0 |
| lateral | 222 | 27.35 | 0.0 |
| lateral | 228 | 100.82 | 0.0 |
| lateral | 240 | 26.25 | 0.0 |
| lateral | 246 | 97.16 | 0.0 |
| lateral | 258 | 23.36 | 0.0 |
| lateral | 264 | 86.87 | 0.0 |

("Row" is the 0-based index into `rows` in `fall_arc.json`; every changed key is `rows[i].paths.A-A.seam.at_s_mm`.) The plateaus have path_min equal to rest at 4.93 mm (c = 25) and 2.70 mm (c = 35). Of the 23 rows memo 91's rebuild had put on noisy values, all 23 read 0.0 now; 9 already did.

Consequence not named in the brief: `data/shoulder/packaging.json` reads `fall_arc.json` by address. After regenerating only `fall_arc.json`, `fy test` failed 3 tests on the stale hash (`test_analysis_inputs_hash[shoulder_packaging]`, `test_shoulder_packaging` g2 and g6; 33 files, 703 passed, 3 failed, 1324 s). I regenerated `packaging.json` (16 min 58 s): only its `inputs` hash moved, sha256:e0200840492a to d04a2e54eb5e, 1 leaf, no values.

## T1: the generators that rerun the registration check the caches against it (commit dcf051e)

Changed: new `tools/envelope/liveorigin.py`, `TOL_MM = 1e-6`. `live_origins(inp, reg, tm)`: pelvis, abdomen, thorax, head_neck from `bodies.PLANES` as `(xs, tm.shear_hjc[1], sheet[upper plane])`; thigh_R, shank_R, foot_R as `(xs, ys, trial.segment_geometry(...)[2])`; upper_arm_R = (0, 0, 0). `check(label, cached, live, tol)` raises `StopAndAsk` naming the segment, both vectors, the difference, the limit and the rebuild instruction.
- `analysis/shoulder_room.py`: `conformed_sjc(root, arm_ledger, cache_origins=None)` checks after building `tm`; `envelope_sjc(root, thorax_meta, arm_ledger, other_metas=None)` passes the thorax origin plus others; `build` passes `{ARM: A.meta}`. `shoulder_fall_arc` is guarded through its existing `sr.envelope_sjc(...)` call.
- `analysis/fall_room.py`: `conformed_mesh(root, hip_origins=None)` checks `{"pelvis": ..., "thigh_R": hip["thigh"]}` from `hip_registration.json#/origins_conformed_mm`; `build` passes it.
- `tools/envelope/README.md` gets a `liveorigin.py` bullet.

Tests (14 in `tests/test_envelope_liveorigin.py`):
- on main, the live origin set, the hip report and every on-disk cache agree; largest difference 0.0 mm;
- per-coordinate limit: 0.9e-6 passes, 1.1e-6 fails; noise of 1.1e-13 passes; an unknown segment is an error;
- mutations with a 4.63 mm lateral shift: the thorax cache for `shoulder_room` and for `shoulder_fall_arc`, the upper-arm cache for `shoulder_room`, the hip report's pelvis and thigh for `fall_room`. Each raises `StopAndAsk` with the message above.

Mistake: I wrote the guard before the test. To recover the red state I stashed the guard; the `fall_room` mutation test then failed with "DID NOT RAISE StopAndAsk", i.e. `fall_room` completes silently on the shifted origin, which is memo 91's finding. The other tests' red state I did not reproduce.

Limit of the guard: the upper-arm check compares with (0,0,0) and the registration does not move it, so it only catches a cache written under another convention. The forearm and hand caches are not checked (decision 4). Cache-dependent tests skip without `data/envelope/cache/`.

# What `fy test` ran and reused

Each commit ran `python tools/fy test` first. The first run after T2 reran every file (testkit change, as the prompt said).

| Commit | Files run | Passed | Skipped | Reused | Time |
|---|---|---|---|---|---|
| T2 d71d603 (full run, changed-mode, all 184 files) | 184 | 3288 | 10 (+1 xfailed) | 0 | 3204.5 s (4 workers; 1 failed: gs5, T8's target) |
| T8 0a17f8c | 27 | 524 | 1 | 2777 in 157 files | 193.5 s |
| T7 7bb2d7d | 27 | 516 | 1 | 2785 in 157 | 207.5 s |
| T6 5cb2be3 | 28 | 552 | 1 | 2759 in 157 | 214.2 s |
| T4 74901d0 | 27 | 528 | 1 | 2788 in 158 | 199.9 s |
| T3 6c10d4c | 37 | 729 | 1 | 2591 in 148 | 228.6 s |
| T5 a7acc3e (after `fall_arc.json` only) | 33 | 703 | 3 | | 1324 s, 3 failed (stale packaging hash) |
| T5 a7acc3e (after `packaging.json`) | 26 | 483 | 2 | 2839 in 159 | 373.0 s |
| T1 dcf051e | 39 | 820 | 6 (+1 xfailed) | 2511 in 147 | 1383.4 s |
| `fy state` (this memo) | 26 | 420 (3327 over the suite) | 1 (10 over the suite) | 2917 in 160 | 162.4 s |

No run reported a TRACE HOLE.

I did not run a literal `fy test --all`: the T2 run was the changed-mode run, which reran all 184 files because the testkit changed, so I did not update the timing figures in `CLAUDE.md`. The 3204.5 s is not comparable with the 2957 s of memo 88 (4 workers here; 6 there, and 2951 s with 4).

# Tolerances

- 1e-6 mm per coordinate (T1, mine). The live and cached origins on main are 0.0 mm apart; a rebuild's rounding is about 1e-13 mm (memo 91: fields within 1.1e-13); the smallest registration move that matters is a snapshot edit, millimetres. 1e-6 sits far from both. Not tuned toward a result: tests show 0.9e-6 passes and 1.1e-6 fails.
- 1e-9 mm (T5, set by the brief).
- 1e-13 noise amplitude in the T5 demo test (a test input, not a check tolerance).

# My own mistakes

- T1 guard written before its test (above).
- Shell heredocs collapsed backslash escapes five times (`tests/test_testkit.py`, `tools/testkit/__init__.py`, `tools/testkit/runner.py`, `tests/test_thread_hook.py`, `tests/test_envelope_product_hashes.py`); each cost a SyntaxError and a fix. Unicode test inputs are built from `chr()` so the files stay ASCII.
- T6: I assumed at least 40 files; the real count is 32, and the test says `>= 32`.
- T6: my first snapshot-lateral mutation did not touch `trunk_registration.json` (it hashes heights and the Dumas table); split into its own Dumas-table mutation.
- T3: a comment I added contained the literal "thread build" and broke `test_the_hook_text_builds_the_thread_after_the_roadmap...`, which finds that text with `hook.index`; reworded. My first untracked-record test passed for the wrong reason (an invalid record failed the build); fixed with a valid copy under a new id.
- T5: my first noise pattern made the old rule choose the same stroke for both variants, so the demo proved nothing; replaced.
- T5: I regenerated only `fall_arc.json` first and let `fy test` find the stale packaging hash (3 failures, 1324 s) instead of reading the consumers by address first.

# Questions for Joe

The four decisions above. Beyond them, nothing blocks the merge. The new gs5 does not retire the question of whether a restamp should supersede or delete old stamps; I left that alone.
