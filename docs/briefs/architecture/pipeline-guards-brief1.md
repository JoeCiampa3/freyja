# Pipeline guards brief 1 (for Claude Code): close the silent failures memo 91 found

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then memo 91 (`docs/memos/memo91-snapshot-propagation.md`), whose findings this brief closes, then `docs/briefs/architecture/test-economy-brief1.md` (where `tools/testkit` came from).

This brief belongs to the Architecture track. It was written 2026-12-06 in chat after memo 91; Joe asked for these items in one brief. It runs after PR 82 (adr-0039) has merged, on a branch from `main`. One checkpoint, at the end. Tags: Delegate throughout.

## Purpose

Memo 91 found ways the pipeline produces or keeps wrong numbers without anything failing:

- **Finding 2.** `analysis/shoulder_room.py`, `analysis/shoulder_fall_arc.py` and `analysis/fall_room.py` rerun the envelope registration live from `params/snapshot.csv` (`trial.make_registration`) but read caches and `data/envelope/hip_registration.json` built on an older snapshot. Their only consistency check compares the cache's `inputs_sha256_12` with its ledger's, and both were old and equal. On the stale caches `fall_room` moved every station by 4.63 mm and no test failed. Those numbers were written into a brief as "expected".
- **Finding 3.** `fy test` crashes after the run when stdout is redirected on Windows: `runner._report` prints U+FFFD to a cp1252 stdout. The summary, the failure dump, every `TRACE HOLE` line and `trace-holes.txt` are lost, and the exit code is 1 whatever the result. The nightly writes to `nightly.log` the same way.
- **Finding 4.** The pre-commit hook (`.githooks/pre-commit`) builds the thread from the working tree, not the index, so a commit with an unstaged input commits thread outputs that disagree with the committed inputs.
- **Finding 6.** `fy state --no-run` does not report run or gait records made on another model. Only `fy runs envelope` notices.
- **Finding 7.** `shoulder_fall_arc`'s `seam/at_s_mm` is an argmin over a plateau flat to 5.3e-15 mm, so envelope rounding decides it. 20 rows moved by 19.7 to 52.1 mm on a rebuild that changed no geometry.
- **Finding 8.** Nine tracked envelope products embed cache or ledger hashes, and no test checks them against the current ledgers. After a rebuild they stay stale silently.
- **Finding 5, the test part.** `tests/test_envelope_joint_poses.py::test_157_degrees_is_past_the_models_limit_and_is_posed_there_not_at_150` still passes, but its premise has been false since `elbow_flexion` became 157.
- **After the stamp (found in the cloud, PR 85's merge, 2026-12-06).** `tests/test_thread_csv.py::test_gs5_every_recorded_hash_still_matches` fails on `main` (2a3ba9d) since Joe stamped `work.upper-arm-characterization` (04a25bc). It checks the hashes of every stamp on record, including the superseded `thread/stamps/work.upper-arm-characterization/20261130-1340.json`, whose four recorded hashes (`snapshot#/elbow_flexion`, `data/envelope/forearm_R.yaml#/inputs_sha256_12`, `data/envelope/upper_arm_R.yaml#/inputs_sha256_12`, `data/falls/room.json#/zones/shoulder/sources`) no longer match because the propagation changed them. The new stamp `20261206-1856.json` matches. So any restamp after an input changes turns this test red permanently.

## What this brief does not do

- It changes no geometry, no registration (adr-0039 D2 is its own brief, later), no tolerance in an existing check and no committed result, except `data/shoulder/fall_arc.json`'s `seam/at_s_mm` under T5.
- It adds no dependency.
- It does not amend adr-0045. Joe or Claude in chat writes that amendment on its own.

## Ground rules

- `CLAUDE.md` rules apply: test first, one commit per task with the test output, explicit-path staging.
- Every guard gets a mutation test: break the input the guard protects and show the guard fails with a message naming the file and the numbers.
- A guard that fires on the current `main` is a finding. Report it with the numbers and stop; do not loosen the guard.

## T1. Live registration against the caches (finding 2)

In each of `shoulder_room`, `shoulder_fall_arc` and `fall_room`, after the live registration is built and before any value is computed, compare:
- each cache's `origin_xyz` with the origin the live registration gives that segment;
- for `fall_room`, `hip_registration.json`'s `origins_conformed_mm` with the live registration's pelvis and thigh origins.

Raise the generator's `StopAndAsk` when any coordinate differs by more than 1e-6 mm, naming the segment, both vectors and the difference. 1e-6 mm sits well above the 1.1e-13 mm rebuild noise memo 91 measured and far below the 4.63 mm error it would have caught. Put the comparison in one shared helper, not three copies. The mutation test shifts a fixture cache's origin by 4.63 mm laterally and expects `StopAndAsk` from each generator.

## T2. Encoding-safe reporting (finding 3)

Make every console write in `tools/testkit` (the runner's report, the summary, `TRACE HOLE` lines, the nightly's log) survive a stdout that cannot encode the text: write with `errors="backslashreplace"` or reconfigure the stream once at start. Write `trace-holes.txt` and the records before any console output, so a print failure loses nothing. The test runs the reporter with a cp1252 stream and a log holding `±` and `�`, and checks that the summary and a `TRACE HOLE` line both appear and the exit code follows the result. Check `register-nightly.ps1` too, and say in the memo whether it needed a change.

## T3. The hook builds what is committed (finding 4)

Make the pre-commit hook refuse a commit when a tracked file that the thread build reads has unstaged changes, naming those files, and say to stage or stash them. Building the thread from the index is the alternative; prefer the refusal unless it turns out to be the simpler change, and say which you chose and why. The test makes a temporary repo with the hook, leaves a thread input modified and unstaged, and expects the commit to be refused.

## T4. Stale run records in `fy state` (finding 6)

`fy state` (with or without `--no-run`) lists every latest run record and gait record whose `model_sha256` differs from the current model's (`params/snapshot.meta.json`), and every pinned benchmark (`sim/benchmarks/walk_reference.json`) whose snapshot differs, with both hashes. It reports and never fails. Add the count to `docs/STATE.md`'s generated text. The test uses a fixture run record with a wrong model hash.

## T5. Seam tie rule (finding 7)

In `shoulder_fall_arc`, take `seam/at_s_mm` as the smallest `s` whose seam distance is within 1e-9 mm of the minimum. The tolerance is fixed here, not tuned: memo 91 measured a 5.3e-15 mm spread, and any value from 1e-14 to 1e-3 mm gives the same answer. Regenerate `data/shoulder/fall_arc.json` and report every `at_s_mm` that moves (`path_min_mm` and `rest_mm` must not move; if one does, stop). Add a test that rebuilds the value from two caches differing only by rounding noise and gets the same `at_s_mm`.

## T6. Envelope product hashes (finding 8)

Add one test that walks every tracked file under `data/envelope/` (and `examples/thigh_foreign/`) carrying an inputs hash of a ledger or cache, and checks each recorded hash against the current tracked ledger's `inputs_sha256_12`. The test reads tracked files only, so it runs in a fresh clone with no caches. Start from memo 91 finding 8's nine files and the products it checked and found current; list in the memo every file the test covers. The two historical files memo 91 left stale (`data/envelope/v2_check.json`, `sim/benchmarks/walk_reference.json`) are exempted by name, each with its reason in the test.

## T7. The 157-degree test (finding 5)

Rewrite `test_157_degrees_is_past_the_models_limit_and_is_posed_there_not_at_150` so that its name and its assertions match the snapshot: the model's elbow flexion limit, `snapshot#/elbow_flexion` and adr-0045's mechanism end are all 157, and the pose at 157 differs from the pose at 150. Keep its 150-versus-157 transform check.

## T8. gs5 checks the current stamp only (after the stamp)

Change `test_gs5_every_recorded_hash_still_matches` so that it checks, for each work item, only the stamp the build treats as current (`store.stamps[work][-1]`, the one `tools/thread/build.py` takes as the baseline), plus the CAD sidecars as now. A superseded stamp is history: its hashes are expected to go stale and must not fail the test. Keep the second assertion (every address resolves) as it is. Do not delete or edit any stamp file. Two tests, both on a fixture thread (`fy thread fixture`), not the live repo: a work item with an old stamp whose hashes no longer match and a new stamp whose hashes do must pass; changing an input the newest stamp consumes must fail, naming the address and both hashes. Confirm the rewritten test passes on `main`. If any other test reads all stamps in the same way, name it in the memo and leave it.

## Checkpoint

Write the next free `docs/memos/memoN-pipeline-guards.md` (or the number the prompt gives). For each task: what changed, the mutation test and its output, and any guard that fired on `main`. Then the T5 change table, the T6 file list, the T8 result on `main`, and what `fy test` ran and reused. Run `fy state`, push, and stop.
