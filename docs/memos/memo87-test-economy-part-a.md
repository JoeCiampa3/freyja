STATE: base 0ab873efb053 | brief architecture sha256:e6a332bcaad6, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests 3209/3213 | dirty yes

**About this line.**
- **Dirty:** this memo, untracked when `fy state` ran, and `docs/STATE.md`.
- **The test count** is the full `fy test` run at e375bf5 (3209 passed, 4 skipped, 1 xfailed, 0 failed, 3286 s), reported by `fy state` without running it again. This is G-A1's demonstration: 0ab873e, committed through the hook between that run and `fy state`, holds only the T0 CSV under `docs/memos/`. The strict xfail is not in the count, as before.
- **Nothing was skipped on unchanged inputs:** T2 changed `tools/testkit/`, which is in every `inputs` key, so all 25 ran.

# Memo 87: test economy brief 1, Part A: the baseline, the thread-pinning test, builds before the suite, the interim rule

Brief: `docs/briefs/architecture/test-economy-brief1.md`, Part A (T0 to T3), Checkpoint A. The prompt named the brief and gave no hash prefix, so I checked none (its sha256 is e6a332bcaad6..., LF only). All timings are on Joe's primary machine: Intel i5-8600K, 6 physical cores, 6 logical CPUs (no SMT), 16 GB RAM, Windows, the repo `.venv` (Python 3.11.9, pytest 9.1.1, numpy 2.4.6 on OpenBLAS 0.3.31). The 32-thread machine was not reachable from this session, so every number is from the primary.

**What did not change.** No analysis result, committed data file, tolerance or test assertion about Freyja. No dependency. Nothing in `tools/ui/`, the thread, the roadmap or the envelope. No thread record, roadmap node or stamp.

**Commits:**
- **efa20a3, T2.** `fy test` (every mode) and `fy state` (unless `--no-run`) run `fy roadmap build` and `fy thread build` in-process first; `--no-build` skips them. G-A1's fixture test.
- **e375bf5, T3.** CLAUDE.md rule 1 replaced by the brief's interim text, the Commands sentence replaced, the current architecture brief line pointed at this brief.
- **T1: no commit.** Pinning the BLAS and OpenMP threads did not make the suite 10% faster, so by the brief nothing changed.
- **0ab873e, T0.** `docs/memos/memo87-assets/t0-durations.csv`. It is also the hooked commit of G-A1's demonstration.
- **Then this memo with `docs/STATE.md`.**

## Decision summary

Nothing about Freyja changed; this is about how long Code waits on tests. **The suite costs 55.6 minutes with every test run, and two files set that floor.** The double run that `fy state` used to make after a commit is gone (G-A1, below). The thread-oversubscription hypothesis is wrong on this machine.

| Number | Value | Reference |
|---|---|---|
| Full suite, every test (`--rerun-cached`), wall | **3335 s** (55.6 min), 3195 passed, 4 skipped, 1 xfailed, 0 failed | CLAUDE.md: 2421 s (memo 66, 14 CPUs), 2870 s (memo 61, 6 CPUs, another job running) |
| Summed test time (setup + call + teardown) | **11153 s** over 3200 tests in 179 files; top 10 files 67.5%, top 20 82.2% | the brief's chat run: 2111 s summed, 68% and 85% |
| Packaging G6, the slowest test | **1527 s** in the suite, **992 s** alone | its docstring: "about 4 minutes on one worker" |
| BLAS/OpenMP threads pinned to 1 | suite 3296 s (**-1.2%**); G6 alone 993 s (+0.1%) | T1's bar for a change: 10% |
| `fy state` after `fy test` and a hooked commit | **8.0 s**, reported the run, did not rerun | 3286 s for the `fy test` it reused; memo 76: a third full run, 911 s |
| What T2 adds to every `fy test` | 1.3 s (both builds, in-process) | a rerun of the suite |

Decisions for you, each with my recommendation:
1. **Part B as written.** Nothing in Part A argues against it. Recommend: go. Part B's longest-first ordering (T5) matters more than the brief says: the wall time (3335 s) is 1.54 × its lower bound for 6 workers, max(longest file 2162 s, summed 11153 s / 6 = 1859 s) = 2162 s (finding 2).
2. **`tests/test_envelope_arm_independence.py`: 2162 s, the largest file, and not on the brief's lists.** The chat run skipped it (it needs the envelope cache). It is not a byte-for-byte rebuild test, so T12 does not cover it, and its claim (moving the arms leaves every leg output bit-identical) may be about the production bodies, which would put it outside T13. Recommend: name it in Part C's scope, as a T13 candidate to judge, so that it is not left as the floor by default.
3. **G6's in-suite slowdown (+54%, 1527 s against 992 s) is not explained.** Not SMT (there is none) and not BLAS threads (T1). Memory pressure on 16 GB with six workers holding voxel caches is my leading guess, unmeasured. Recommend: no action now. T12's attestation removes G6 from `--changed` runs, and the nightly `--all` runs it on the 32-thread machine.

What would change the conclusion: a second unpinned run more than 10% slower than T0 (I ran one of each; finding 5), or a 32-thread measurement in which pinning helps.

## Gates

**G-A1: met.** Two parts.
- *The fixture test* (`tests/test_state.py::test_g_a1_fy_state_after_a_passing_fy_test_and_a_hooked_commit_reports_that_run`). A repo with a real roadmap (tools/roadmap's fixture generator, 20 nodes), a two-file suite that registers testkit, and a pre-commit hook that rebuilds and stages the roadmap's files as `.githooks/pre-commit` does. It edits a node's title, runs `fy test`, commits through the hook, then runs `fy state` with `_run_pytest` replaced by a failure. `fy state` reports the run. The control (`..._control_without_the_builds_...`) does the same with `fy test --no-build`: the hook rewrites `roadmap/state.json` and the last-full-run record no longer matches, which is memo 76 finding 12 reproduced. Both pass; both failed before T2.
- *The real demonstration*, on this repo:
  1. `python tools/fy test` on e375bf5, clean tree. Its builds changed nothing. 3209 passed, 4 skipped, 1 xfailed, 0 failed, **3286 s** wall. The last-full-run record was written with tree key 3816a1e194c6.
  2. 0ab873e committed through the hook (the T0 CSV). The hook rebuilt the roadmap and the thread, and the record still matched the tree.
  3. `python tools/fy state` with this memo untracked: **8.0 s**, rc 0. `docs/STATE.md` says "reported from the last full run, not run again ... (tree key 3816a1e194c6 ...)".

  Before T2, the same sequence ran the suite a second time whenever the hook's rebuild changed a byte (memo 76: 911 s).

**G-A2: met.** The T0 table is below and in `docs/memos/memo87-assets/t0-durations.csv`: one row per file and one per test, with `seconds` (setup + call + teardown) from T0 and `seconds_pinned` from T1's pinned run (3379 rows).

**G-A3: met.** T1 below: the pinned suite was 1.2% faster and G6 alone 0.1% slower, both well inside the 10% bar, so nothing changed.

## T0: the baseline

At 4c424c6 (the base; clean tree), after `fy roadmap build` and `fy thread build` (neither changed a file):

    python tools/fy test --rerun-cached --durations=0 --durations-min=0 -p no:cacheprovider --junitxml=<scratch>

Six workers (`-n 6 --dist loadfile`). **3335 s wall** (pytest's own figure 3333.79 s); 3195 passed, 4 skipped, 1 xfailed (the strict yaw-room xfail), 0 failed. The machine did not sleep: the keep-awake request was refused by the app's settings, but pytest's clock and the shell's agree to 1.2 s.

On the committed tree at 4c424c6 the whole suite therefore passes. Memo 86 left that open: its run had T7's new schema file untracked and failed two `test_ui_schemas.py` tests.

Distribution of the 3200 tests: 2597 under 0.5 s, 129 over 10 s, 41 over 30 s.

**Top 25 files by summed time:**

| s | cum. % | tests | file |
|---:|---:|---:|---|
| 2162.1 | 19.4 | 3 | tests/test_envelope_arm_independence.py |
| 1870.7 | 36.2 | 21 | tests/test_shoulder_packaging.py |
| 599.9 | 41.5 | 29 | tests/test_shoulder_fall_arc.py |
| 549.6 | 46.5 | 24 | tests/test_shoulder_room.py |
| 511.8 | 51.1 | 22 | tests/test_envelope_labels.py |
| 492.9 | 55.5 | 37 | tests/test_shoulder_rerun.py |
| 473.7 | 59.7 | 37 | tests/test_analysis_inputs_hash.py |
| 322.5 | 62.6 | 5 | tests/test_yaw_elbow_room.py |
| 314.2 | 65.4 | 7 | tests/test_envelope_reserve.py |
| 232.5 | 67.5 | 20 | tests/test_shoulder_demand.py |
| 224.4 | 69.5 | 27 | tests/test_gait.py |
| 213.6 | 71.4 | 12 | tests/test_envelope_occupancy_cli.py |
| 208.7 | 73.3 | 30 | tests/test_roadmap_fixture.py |
| 185.7 | 75.0 | 3 | tests/test_bias.py |
| 165.3 | 76.5 | 31 | tests/test_testkit.py |
| 160.0 | 77.9 | 31 | tests/test_shoulder_axis_search.py |
| 132.6 | 79.1 | 10 | tests/test_roadmap_viewer.py |
| 126.2 | 80.2 | 27 | tests/test_scenarios.py |
| 122.1 | 81.3 | 10 | tests/test_envelope_foreign.py |
| 98.5 | 82.2 | 24 | tests/test_elbow_flexion_clearance.py |
| 96.9 | 83.1 | 11 | tests/test_envelope_frames.py |
| 93.5 | 83.9 | 10 | tests/test_envelope_field.py |
| 90.7 | 84.7 | 18 | tests/test_yaw_concepts.py |
| 83.1 | 85.5 | 14 | tests/test_yaw_room.py |
| 72.6 | 86.1 | 2 | tests/test_landmark_picker.py |

**Top 25 single tests** (setup + call + teardown; a module fixture's build is in its first test's setup):

| s | test |
|---:|---|
| 1527.2 | test_shoulder_packaging.py::test_g6_a_fresh_build_is_byte_identical_to_the_committed_build |
| 988.7 | test_envelope_arm_independence.py::test_moving_the_arms_leaves_every_leg_output_bit_identical[displaced] |
| 767.7 | test_envelope_arm_independence.py::test_mutation_the_bounding_box_origin_fails_the_above |
| 588.7 | test_shoulder_fall_arc.py::test_g6_the_committed_output_is_a_fresh_build |
| 536.3 | test_shoulder_room.py::test_gb5_a_fresh_build_is_byte_identical_to_the_committed_file |
| 405.6 | test_envelope_arm_independence.py::test_moving_the_arms_leaves_every_leg_output_bit_identical[scaled] |
| 322.2 | test_analysis_inputs_hash.py::test_gh1_unread_edits_leave_the_hash_and_read_edits_move_it[yaw_concepts] |
| 303.2 | test_yaw_elbow_room.py::test_two_builds_are_byte_identical_and_equal_the_committed_file |
| 289.7 | test_shoulder_packaging.py::test_g1_a_catalog_value_and_a_demand_value_move_the_output |
| 230.9 | test_shoulder_demand.py::test_g7_two_builds_are_byte_identical_and_equal_the_committed_file |
| 185.6 | test_bias.py::HoldBias::test_the_held_ankle_torque_falls_as_the_gain_rises |
| 182.2 | test_shoulder_rerun.py::test_gb2_the_inputs_files_rule_moves_exactly_the_frameless_rows_of_the_real_screen |
| 123.3 | test_shoulder_axis_search.py::test_v6_a_fresh_build_equals_the_committed_file_byte_for_byte |
| 104.9 | test_shoulder_rerun.py::test_gb1_the_committed_screen_at_180_331p8_reproduces_memo_84s_scratch_table |
| 96.8 | test_envelope_foreign.py::test_the_committed_outputs_of_the_foreign_example_are_what_the_cli_prints |
| 93.5 | test_envelope_reserve.py::test_the_free_numbers_take_the_modules_and_their_clearance_out_of_the_inner_volume |
| 92.2 | test_envelope_reserve.py::test_the_registry_of_reserved_modules_is_valid_and_in_the_model_frame |
| 91.8 | test_analysis_inputs_hash.py::test_gh3_editing_the_backward_energy_moves_only_the_backward_family |
| 90.4 | test_elbow_flexion_clearance.py::test_a_fresh_build_equals_the_committed_file_byte_for_byte |
| 82.4 | test_envelope_occupancy_cli.py::test_the_committed_free_ledger_of_the_thigh_is_what_the_cli_writes |
| 74.5 | test_yaw_room.py::test_ga5_two_builds_are_byte_identical_and_equal_the_committed_file |
| 72.6 | test_landmark_picker.py::test_only_faces_whose_vertices_are_all_in_the_body_are_kept |
| 71.9 | test_testkit.py::test_passes_are_recorded_and_skipped_under_xdist |
| 71.7 | test_roadmap_viewer.py::test_viewer_logic_passes_in_a_real_browser_engine |
| 65.0 | test_roadmap_viewer_ui.py::test_the_interface_behaves_in_a_real_browser_engine |

(All under `tests/`.) Against the brief's chat run (Linux, 2 CPUs, no envelope cache), the tests it named all take longer here, inside a 6-worker suite: packaging G1 290 s (chat 150 s), gh1[yaw_concepts] 322 s (142 s), demand G7 231 s (109 s), shoulder-rerun gb2 182 s (100 s), envelope-reserve 314 s over 7 tests (325 s over 4).

**G6 alone, serially:** 992.3 s (call), `1 passed in 994.30s`.

## T1: thread oversubscription

Each run below was a whole run on the same tree (4c424c6), one after another. The pinned runs had `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` all set to 1 in the environment `fy test` and its workers inherit.

| Run | Unpinned | Pinned | Change |
|---|---:|---:|---:|
| Full suite, `--rerun-cached`, 6 workers, wall | 3335 s | 3296 s | -1.2% |
| Summed test time | 11153 s | 10883 s | -2.4% |
| Packaging G6 inside the suite | 1527.2 s | 1541.2 s | +0.9% |
| Packaging G6 alone, serial | 992.3 s | 993.4 s | +0.1% |

**Decision: no change** (the brief's rule: at least 10% faster, or nothing). Same outcomes both ways: 3195 passed, 4 skipped, 1 xfailed.

Why the hypothesis fails here: numpy uses OpenBLAS, whose pool only matters inside BLAS calls, and G6 alone takes the same time pinned or not. So G6 is not spending its time in multithreaded BLAS. It is slower in the suite than alone, but not because of BLAS threads (finding 3).

## Findings

1. **Part A's G-A1 holds on the real repo** (above): `fy state` reported the `fy test` run after a hooked commit.
2. **The wall time is set by scheduling, not by the total work.** Six workers, summed 11153 s: the ideal is 1859 s per worker. The longest file alone is 2162 s, so no schedule beats 2162 s. T0 took 3335 s, 1.54 × that bound. `--dist loadfile` hands out files in collection order (alphabetical), so `test_shoulder_packaging.py` (1871 s) starts late, behind the `test_envelope_*` and `test_roadmap_*` files. T5's longest-first ordering addresses exactly this. Estimate: on this machine, about 2200 to 2400 s for the same work, without any test getting cheaper. That is an estimate from the bound, not a measurement.
3. **G6 is 54% slower inside the suite than alone, and it is not BLAS threads or SMT.** 1527 s against 992 s. The CPU has 6 physical cores and no SMT. My leading hypothesis is memory pressure: 16 GB, six workers, several of them building voxel bodies at once. I did not measure memory. If true, the 32-thread machine (12 workers) has the same exposure per worker only if its memory per worker is no larger.
4. **G6's docstring is four times off.** It says one build takes "about 4 minutes on one worker"; alone it takes 992 s (16.5 min). The test file is outside this task, so I left it.
5. **One run per arm.** T1's comparison is one unpinned and one pinned run of the suite, run back to back (unpinned first, so the pinned run had a warmer file cache, if anything favouring it). A 1.2% difference is inside the run-to-run spread I would expect; it is not evidence that pinning helps.
6. **The `test_envelope_arm_independence.py` file (2162 s, 3 tests, 552 s of it in its module fixture) is the largest file and is on none of the brief's lists.** See decision 2.
7. **CONVENTIONS section 7's last two sentences have been wrong since before memo 61 wrote them.** They say a memo citing a thread record moves the dossiers' line references at the next thread build. Since 5fc150c (2026-10-18), the thread build reads references from `roadmap/nodes/` only (`tools/thread/refs.py`, `BUILD_DIRS`); memos are read only by the live `fy thread refs`. So a memo commit changes no generated file. T9 replaces that paragraph in Part B; I did not edit it now.
8. **CLAUDE.md's `--rerun-cached` timing is out of date.** It says about 40 minutes (2421 s at memo 66 on 14 logical CPUs). T0 measured 3335 s on 6. CLAUDE.md lets Code update timing figures, but this brief makes any CLAUDE.md change beyond its own texts a stop-and-ask, and T10 rewrites the test lines with this brief's timings. So I left it for T10.
9. **What T2 costs.** Both builds in-process: 1.3 s. As two separate `fy` commands: 1.2 s and 0.9 s. Every `fy test`, including `fy test <file>`, now pays this unless given `--no-build`.

## Tolerances and choices

No numeric tolerance was chosen. Judgment calls:
- **T0 doubled as T1's unpinned run.** Same tree, same command except `--junitxml`. A third full run would have cost another 55 min; the result (-1.2%) is far enough from the 10% bar that I did not think a repeat could change the decision.
- **`build_generated` lives in `tools/testkit`**, the package `fy test` and `fy state` already share, and runs the two builds through their own CLIs' `main` so that the messages and exit codes are the ones the hook shows. A root without `roadmap/nodes/` skips the roadmap build, as the hook skips the thread's when there is no `thread/`; that keeps `fy state`'s fixture repos (no roadmap) working.
- **`fy state` is silent about a successful build** and prints the build's lines to stderr only when one fails, so that the STATE line stays the first line of its output, as the existing tests and Joe's reading expect. `fy test` prints the build lines.
- **`fy test <file>` builds too.** The brief says "every mode". It costs 1.3 s.
- **The tests that only inspect pytest's argv stub the builds** (`_no_builds` in `tests/test_fy.py`), so that the suite never rewrites the real repo's generated files while other workers read them.
- **The memo-only and STATE commits ran no tests.** The waiver's list is for commits that touch tooling. These two commits touch only `docs/memos/` and `docs/STATE.md`, the class T3's rule exempts, and the tree they commit is the one the G-A1 `fy test` passed on (the memo is outside the tree key).
- **The T0 CSV keeps every test, not only the top 25** (3379 rows, 394 KB), because T11 moves tests between files and G-C2 will need per-file sums recomputed from per-test times.

## My mistakes

- **I wrote `testkit.build_generated` before its tests**, against rule 1's order. Its two tests passed on their first run; the `fy` and `fy state` tests did fail first (39 of 42).
- **My first G-A1 test asserted on `roadmap/STATUS.md`**, but a node's title reaches only `roadmap/state.json`. I caught it in a scratch run of the roadmap fixture before the test's first run, and the assertions name `state.json`.
- **My G-A1-solo timing script printed the exit code of `date`, not of pytest** (`rc=0` both times). pytest's own lines show `1 passed` both times, so the result stands.
- **Commit messages were written to a scratch file through a shell heredoc**, which CLAUDE.md warns has been dropped silently here. I checked each commit's body length afterwards (32 and 21 lines); both are whole.

## Questions for Joe

1. Decision 2: is `test_envelope_arm_independence.py` in Part C's scope?
2. Should someone correct G6's docstring (finding 4)? It is a test file, so not mine to touch under this brief.
3. Is the 32-thread machine available for G-B4 and for T0's second measurement in the Part B session?
