# Snapshot propagation brief (for Claude Code): regenerate everything the 2026-12-06 snapshot made stale, and report what moved

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives. Then read:
- adr-0039, all of it (new: the hip joint centre's lateral offset and the hip registration);
- PR 82's commit messages, newest first (`git log main..claude/project-thread-kmadfb`);
- the upper-arm characterization brief and adr-0045 (for the rework item in T4).

This brief belongs to the Ariadne track. It runs on Joe's Windows machine, on the branch `claude/project-thread-kmadfb` (PR 82), because several outputs are checked byte for byte and a cloud run on Linux already disagreed with them. It has one group and one checkpoint. It closes no roadmap leaf and selects nothing.

Tag: Delegate. End the session with the decision summary of `CLAUDE.md` rule 6, kept short.

## Purpose

Joe's `fy build` (commit 2a301b9) moved three snapshot values and nothing else:

| Key | Old | New | Cause |
|---|---|---|---|
| `thigh_right_pos_y` | -0.0924306730461 | -0.0878 | adr-0039: HJC lateral 87.8 mm (Hara 2016) |
| `thigh_left_pos_y` | 0.0924306730461 | 0.0878 | mirrored |
| `elbow_flexion` | 150 | 157 | 'MuJoCo Reference'!G91, Joe's 2026-10-31 sheet edit (Magermans, hair combing), first built now |

A cloud `fy test` on that commit (plus the follow-up 42169c1) ran 95 files and reused 88: 1668 passed, 31 failed, 10 errors in 22 files; a second run, stopped partway, found a 23rd (`test_double_support`, see T0). This brief regenerates the stale outputs on Windows, reports every number that moved, and leaves PR 82 mergeable or names exactly what still blocks it.

## What this brief does not do

- It edits no decision record, roadmap node or sheet cell, changes no tolerance, and stamps nothing. `work.upper-arm-characterization` stays stale until Joe stamps it (T4).
- It does not change `tools/envelope/register.py` or `hipcheck.py`: adr-0039 Decision 2 (mesh-native registration at the hip) is separate work with its own brief.
- It does not touch the model template or `pre_processor`.

## Ground rules

- Regenerate only through each output's own generator (`python analysis/<name>.py`, `fy envelope <cmd>` with the arguments its header records, `fy run`, `fy runs digest|envelope`). Never hand-edit a generated file.
- For every regenerated file, compare against its committed version and classify each changed value: **noise** (|Δ| ≤ 1e-9 relative, or a hash, banner or `inputs` key), **hip** (follows from the HJC lateral move), **elbow** (follows from elbow flexion 157), or **unexplained**. An unexplained change is a finding: report it with the number and stop before committing that file (`CLAUDE.md` rule 4).
- A test that fails after its generator was rerun is a finding, not something to make pass.

## T0. Baseline

1. On `claude/project-thread-kmadfb`, run `python tools/fy test --all`, not plain `fy test`. Record files run and failed. Compare the failing set with the cloud run's 23 files (below).

   Why `--all`: a **TRACE HOLE**, found in the cloud. `tests/test_double_support.py` loads the model with `mujoco.MjModel.from_xml_path`, which opens `sim/models/freyja.xml` from MuJoCo's C code. The tracer (`tools/testkit/trace.py`) records reads through Python's `open` audit event, so it never sees that read. After commit 2a301b9 changed the model, the first cloud `fy test` reused this file as "passed on identical inputs"; a later run reran it only because an unrelated external key changed, and it failed. 25 test files under `tests/` and `checks/` call `from_xml_path`, so after any model change plain `fy test` can reuse stale passes. Report this in the memo as a finding for the test-economy track with the list of affected files. Do not fix the tracer in this brief.
2. Check out `main` in a separate worktree and run `fy test` there on the files that failed before this branch existed in the cloud (`test_analysis_inputs_hash[shoulder_demand]`, `test_foot_split`, `test_retarget`, `test_shoulder_axis_search`, `test_shoulder_demand`, `test_state`, `test_testkit`, `test_testkit_untraceable`). Report which fail on main on Windows. Those are not this PR's; name them and leave them.

## T1. Envelope caches

`data/envelope/cache/*.npz` is gitignored. If a generator in T2 needs a cache that is absent or older than its inputs, rebuild it with `fy envelope build` and say how long it took.

## T2. Regenerate the stale outputs, in this order

`shoulder_axis_search`, `shoulder_demand`, `shoulder_room`, `shoulder_fall_arc`, `yaw_room`, `yaw_elbow_room`, `elbow_flexion_clearance`, `fall_room`, then the envelope's committed groin poses (`test_envelope_foreign`: the command in the file's header), then the upper-arm characterization file (`test_characterization_file` gf2). After each one, run its own test file only.

`tests/test_double_support.py::test_polygon_outside_distance_single_and_double_support` has no generator: line 142 pins `0.1343 ± 0.001` m ("the right foot's spot, 134 mm from the left foot's inner edge"), and the cloud got 0.1256 m. The feet sit closer by twice the 4.63 mm hip move, 9.26 mm, while the pinned distance fell by 8.7 mm. Work out from the model whether the 8.7 mm follows from the hip move alone. If it does, report the new value and ask Joe before changing the pinned constant (`CLAUDE.md` rule 3). If it does not, it is a finding.

Expected, from the cloud run, so a match is not a finding: `data/falls/room.json`'s hip and knee rows move by about 4.63 mm laterally (`vertex_minus_ledger_mm` 0.51 → -4.12 and -3.44 → -8.07 among them): **hip**. `shoulder_demand` and `shoulder_axis_search` changed by floating-point noise only on Linux.

## T3. Runs

Run `fy state --no-run` and list every run record and gait record it reports as stale against the new model. Rerun those scenarios with `fy run <scenario>` (and `fy gait` where the processed Camargo data is present), then `fy runs digest` and `fy runs envelope`. Report the change in each joint's worst case in `sim/runs/ENVELOPE.md`, old against new; the hip ab/adduction rows are expected to fall by roughly 5% (adr-0039 Consequences, an estimate, not a gate).

## T4. The rework item

`work.upper-arm-characterization` is stale on `snapshot#/elbow_flexion` (150 → 157). Run `fy thread why work.upper-arm-characterization` and `fy thread impact snapshot#/elbow_flexion`, and report what the 7 degrees change in the characterization file and its consumers. Do not stamp. The tests that expect an empty rework queue (`test_thread_hook`, `test_thread_csv` gs5, `test_ui_why`, `test_ui_graph`, `test_ui_impact`, `test_characterization_file` gf5) are expected to keep failing until Joe stamps; confirm that is their only cause.

## Checkpoint

Write the next free `docs/memos/memoN-snapshot-propagation.md`: the per-output change table (file, key, old, new, class), the run envelope changes, the rework item's impact, the T0 comparison with main, and the list of anything still failing with its cause. Commit each regenerated output with its test output (`CLAUDE.md` rule 1), run `fy state`, push to the PR branch, and stop. Joe then decides the stamp and the merge.

Cloud runs' 23 failing files on 42169c1: test_analysis_inputs_hash, test_characterization_file, test_double_support (found on a second run; see T0), test_elbow_flexion_clearance, test_envelope_foreign, test_envelope_joint_poses, test_fall_room, test_foot_split, test_gait_extract, test_retarget, test_shoulder_axis_search, test_shoulder_demand, test_shoulder_room, test_state, test_testkit, test_testkit_untraceable, test_thread_csv, test_thread_hook, test_ui_graph, test_ui_impact, test_ui_why, test_yaw_elbow_room, test_yaw_room. (`test_gait_extract`'s tracked-envelope test is memo 39's known failure.)
