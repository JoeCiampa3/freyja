STATE: base 3d1a797ffb88 | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3522/3555 | dirty no

# Memo 99b: tracer probes, Joe's rulings on memo 99 (F1 demand g7, F2 the trace-hole rule)

Branch `claude/tracer-probes`, continuing memo 99. Hephaestus, in a VS Code session in Joe's main checkout on Joe's PC (Ryzen 9 5950X, 32
logical CPUs), Python 3.13.17 in the repo `.venv`. The prompt carried Joe's rulings on memo 99's three decisions: 1 yes (F1), 2 yes (F2,
on this branch, so the testkit base key moves once before merge), 3 no change. Every `fy test` run started after `tools/agents/wait-idle.ps1`
exited 0 (CPU 1.8 to 8.9 % over 30 s each time), and every run used 12 workers (`PYTEST_XDIST_AUTO_NUM_WORKERS=12`).

## Decision summary

**Both rulings are in and `fy test --all` is clean.** It reports main's 14 known reds and nothing else. The demand g7 test passes, and the
run printed **no `TRACE HOLE`**.

| Item | Result | Reference |
|---|---|---|
| `fy test --all` | 3523 passed, 14 failed, 18 skipped in 199 files; **1165.2 s at 12 workers** | memo 99: 3521 / 15 / 18, 1223.1 s at 20 workers |
| Critical path, `test_shoulder_packaging.py` | **1161.5 s** under `--all` | memo 99: 1219.6 s at 20 workers; 1062 s at 12 earlier today (the prompt) |
| The 14 failures | main's 14, the same node ids as memo 99 | memo 99: the same 14 plus demand g7 |
| Demand g7 under `FY_TEST_ALL=1` | before: 1 failed, 21 passed; after: 22 passed | memo 99 finding 1 |
| `TRACE HOLE` lines | 0 | memo 99: 1, demand g7, which F1 and F2 each remove |
| `fy test` after F2 (base key moved) | 199 files ran, 0 reused; 3516 / 14 / 25; 1214.8 s | memo 99 T1: 1218.8 s at 20 workers |

At 12 workers the suite finished 58 s sooner than at 20. The packaging file was also 58 s faster, and it sets the wall clock. So 12
workers is not slower for this suite, and on these two runs it is faster. That is one run each, and memo 99's two 20-worker `fy test` runs
spread over 15 s, so the difference is about four times that spread.

Decisions for Joe:
1. **The four other `all_only` tests that compare a fresh build byte for byte with a committed file** (list below). All four passed in
   this `--all`. Each would fail the way demand g7 did if its committed file were rebuilt on another platform and its floats differed in
   their last bits. Recommended: give them F1's change, in one brief.
2. **A stale `trace-holes.txt` (finding 1).** The runner writes it only when an `--all` finds holes and never removes it. After this clean
   `--all` the file still holds memo 99's hole, in the old wording. Recommended: remove it at the start of every `--all`, a two-line change
   to `runner.py` with a test. It moves the base key again, so it belongs on this branch before merge if you want the key to move once.
3. **Merge `claude/tracer-probes`.** It is pushed. The cloud thread opens the PR and runs `tests/test_testkit.py` on Linux.

What would change this: a `TRACE HOLE` in a nightly `--all` on a test the held record had as passed. Under F2's rule that is a real hole.

## Findings

1. **`trace-holes.txt` outlives the run that wrote it.** `runner._report` writes `.fy-cache/trace-holes.txt` only when `res.holes` is
   non-empty, and nothing deletes it. After this `--all`, which found no hole, the file still holds memo 99's run, dated 16:08 and in
   the old wording ("it passed there"). `last-all.json` was rewritten at 17:18. A reader who opens the file after a clean `--all` sees a
   hole that no longer exists. CONVENTIONS section 7 says holes are "written to `.fy-cache/trace-holes.txt`", which does not say whether a
   clean run empties it. I did not fix it: it is outside F2, and fixing it moves the base key again (decision 2).
2. **The `all_only` grep (Joe's request).** Every `all_only` test in `tests/` and `checks/`. "Byte vs committed" marks the pattern F1 removed
   from demand g7. I changed only demand g7.

   | File | Test | Byte vs committed | Output |
   |---|---|---|---|
   | `tests/test_shoulder_demand.py` | `test_g7_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise` | changed by F1 | `data/shoulder/demand.json` |
   | `tests/test_shoulder_rerun.py` | `test_ga6_two_builds_are_byte_identical_and_equal_the_committed_file` | **yes** | `data/shoulder/yaw_concepts.json` |
   | `tests/test_yaw_concepts.py` | `test_gb4_two_builds_are_byte_identical_and_equal_the_committed_file` | **yes** | `data/shoulder/yaw_concepts.json` |
   | `tests/test_yaw_elbow_room.py` | `test_two_builds_are_byte_identical_and_equal_the_committed_file` | **yes** | `data/shoulder/yaw_elbow_room.json` |
   | `tests/test_yaw_room.py` | `test_ga5_two_builds_are_byte_identical_and_equal_the_committed_file` | **yes** | `data/shoulder/yaw_room.json` |
   | `tests/test_drives_shoulder.py` | `test_g10_two_builds_are_byte_identical` | no: two builds only | `data/drives/jnt.shoulder.json` |
   | `tests/test_fall_room.py` | `test_g3_two_runs_are_byte_identical` | no: two builds only | `data/falls/room.json` |

   - **One related test is not `all_only`.** `tests/test_fall_room.py::test_g3_the_committed_output_is_a_fresh_build` compares the
     committed `data/falls/room.json` byte for byte with the `outputs` fixture.
   - That fixture is the committed file when its attestation holds, so the comparison is then trivial. It is a fresh build under `--all`,
     or when the attestation does not hold.
   - In that case `rebuild_or_attest` inside the fixture accepts float noise, and the test then demands the bytes. A cross-platform build
     would fail it.
   - It passed in this `--all`.
   - It belongs with decision 1.

   The yaw_room and yaw_elbow_room tests also need the gitignored envelope cache, which this PC has.

## F1: demand g7 within float noise (commit 9101f73)

- `tests/test_shoulder_demand.py`: the two builds still compare byte for byte (`assert a == b`, CONVENTIONS section 7, one platform).
- The build compares with the committed `data/shoulder/demand.json` through `attest.json_differences(committed, build)`, and the test
  fails on any difference beyond noise. These are the bounds `rebuild_or_attest` uses (`NOISE_REL` 1e-9, `NOISE_ABS` 1e-12), so **no new
  tolerance**.
- The test is renamed `test_g7_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise`. The module docstring and an
  `from testkit import attest` import change with it.
- This relaxes an expectation, so the evidence is the before and after runs, as the prompt asked: `FY_TEST_ALL=1`,
  `python tools/fy test tests/test_shoulder_demand.py`, untraced.
  - **Before:** 1 failed, 21 passed, 130.1 s. The first difference shown is `difference_Nm` 4.440892099e-16 built here against
    2.498001805e-16 committed: memo 99's finding, reproduced.
  - **After:** 22 passed, 128.5 s.
- `fy test` for the commit: 35 files ran and 2897 tests in 164 files were reused; 640 passed, 14 failed (main's 14), 3 skipped; 195.3 s.
- The F2 test was stashed during this run so that F1's commit holds only F1.

## F2: a trace hole is a failure of a test the held record had as passed (commit a39e142)

- **`tools/testkit/runner.py`, `run()`, `--all`.**
  - Beside `res.prior` (the held records' reads), the runner now captures `res.prior_passed`: per held file, the node ids whose recorded
    outcome is `passed`. It does this before `_run` rewrites the records.
  - A failure is a hole only when its node id is in that set. A test the held record has as skipped, or failed, or does not have at all, is
    no hole, and its failure prints as any other `FAILED` line. ("Failed" cannot actually occur: a record with a failure never holds,
    because `deps.reason` says "failed at its last run".)
  - The file now says "its file's record held on this tree and recorded it passed". That is true of every line it can now write.
  - The console line, `TRACE HOLE <node> (the record's reads are in ...)`, made no claim about passing and is unchanged.
- **CONVENTIONS section 7**'s trace-hole sentence now says the same, in the same commit (rule 7).
- **Test first:** `tests/test_testkit.py::test_all_reports_a_hole_only_for_a_test_the_held_record_has_passed`.
  - The fixture is a file `tests/test_e.py` whose record holds. It holds three cases:
    - (a) `test_held`, recorded passed, which fails once the unkeyed `FY_UNKEYED_TEST_VAR` is `e`;
    - (b) `test_all_only`, skipped unless `FY_TEST_ALL=1` and failing when it runs;
    - (c) `test_new`, defined only when the variable is `e`, so absent from the record.
  - The test asserts:
    - the held record's outcomes;
    - that `--changed` reuses the file with the variable set;
    - all three failing under `--all`;
    - `res.holes` equal to (a) alone;
    - the console's `TRACE HOLE` lines (one);
    - `FAILED` lines for (b) and (c);
    - the file's `TRACE HOLE` line, with its new wording.
  - On the old runner it failed: `res.holes` held all three. After the change, `test_testkit.py`: 97 passed, 58.5 s.
- `fy test` for the commit: **199 files ran**. 186 ran because the base changed, 9 had failed at their last run, 3 are untraceable, and 1
  is the test file itself. 0 reused; 3516 passed, 14 failed (main's 14), 25 skipped; 1214.8 s. `test_shoulder_packaging.py` took 1098.7 s.

## `fy test --all` (after F1 and F2)

- 3523 passed, 14 failed, 18 skipped in 199 files; **1165.2 s at 12 workers**; no `TRACE HOLE`.
  - Memo 99 had 3554 tests. The one new test is F2's.
- The 14 are main's 14, by node id:
  - test_bias ×2, characterization_file, drives_shoulder, shoulder_packaging, thread_csv, thread_hook;
  - ui_graph ×3, ui_impact ×2, ui_why ×2.
- Every `all_only` file in the table above passed. Each file's time under `--all`:
  - shoulder_demand: 22 passed, 297.7 s;
  - shoulder_rerun: 38 passed, 670.5 s;
  - yaw_elbow_room: 234.6 s;
  - yaw_concepts: 113.6 s;
  - yaw_room: 107.6 s;
  - fall_room: 19.5 s;
  - drives_shoulder: its g10 passed, and its one failure is main's g6.
- **Wall clock against memo 99.** This run took 1165.2 s at 12 workers; memo 99 took 1223.1 s at 20.
  - `test_shoulder_packaging.py` took 1161.5 s here, against 1219.6 s in memo 99.
  - The suite ends 3.7 s after that file. The file is the whole critical path, as in memo 99.
  - The prompt's earlier same-day figure for this file at 12 workers was 1062 s; this run's 1161.5 s is 99.5 s above it. Under plain
    `fy test` (not `--all`) the file took 1098.7 s (F2's run) and 193.6 s (F1's run, where it reran only for its known failure). Its
    `--all` and full-run time therefore spreads about 100 s at 12 workers.
- `last-all.json` holds HEAD a39e142 and 3555 outcomes; demand g7's new node id is recorded as passed.
- **CLAUDE.md's `--all` timing line** now reads 1165 s with 12 workers at memo 99b, and keeps 1223 s with 20 at memo 99. It is its own
  commit, 3d1a797 (CLAUDE.md lets Code update timing figures a memo measures).
  - Its `fy test`: 30 files ran (18 read CLAUDE.md, 9 failed at their last run, 3 untraceable), and 3006 tests in 169 files were reused.
  - 533 passed, 14 failed (main's 14), 2 skipped; 161.9 s.

- `fy state`, with this memo staged: 33 files ran (539 tests) and 3016 tests in 166 files were reused; 523 passed, 14 failed (main's
  14), 2 skipped; 160.2 s. The 3 untraceable files are unchanged: roadmap_refs_query, testkit_untraceable and thread_validate.

## My mistakes

- **My first F1 run used the system `python`, which has no pytest.** It failed at import, before any test ran. I reran with
  `.venv\Scripts\python.exe`. Every number above comes from the `.venv` runs.
- **Like memo 99, this session ran in Joe's main checkout, not in a worktree.** Joe's `.fy-cache` now holds the records from this run.

## Questions for Joe

1. Give the four other byte-vs-committed `all_only` tests, and `test_fall_room.py::test_g3_the_committed_output_is_a_fresh_build`,
   F1's float-noise comparison (decision 1)?
2. Clear `trace-holes.txt` at the start of every `--all`, on this branch before merge (finding 1, decision 2)?
3. Merge `claude/tracer-probes` once the cloud thread's Linux run of `tests/test_testkit.py` passes?
