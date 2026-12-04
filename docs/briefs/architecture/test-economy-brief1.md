# Test economy brief 1 (for Claude Code): run only what a change can affect

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then memo 61 (`docs/memos/memo61-repo-review-and-test-speed.md`, where `tools/testkit` came from) and memo 76 finding 12. Then read the code this brief rewrites: `tools/testkit/__init__.py`, `tools/testkit/plugin.py`, `tools/fy/cli.py` (`run_tests`, `QUICK_GLOBS`, `UI_GLOBS`), `tools/state/__init__.py` (`suite_results`, `_run_pytest`), `tests/conftest.py`, `checks/conftest.py`, `tests/input_sets.py` and `.githooks/pre-commit`.

This brief belongs to the Architecture track. It is written 2026-12-04 from a chat review of the suite; Joe accepted its three recommendations (decisions 1 to 3 below) before it was written. It has three parts with a checkpoint each. Tags: Delegate throughout. End each session with a few lines for Joe (the `CLAUDE.md` rule 6 decision summary, kept short); the full memo is for the next Code session.

## Purpose

Testing now costs more of a working day than the work. On 2026-12-03 the commit messages alone record about 10,700 s of suite runs (13 runs: full suites of 1032, 1154, 1359, 1437, 1954 and 2105 s, quick suites of 117 to 346 s), before counting `fy state` and reruns after failures. Joe got almost nothing done that day. The suite was 488 s at memo 61; it is 1000 to 2100 s now.

Three causes, each measured or traced to a line of code:

1. **The trigger rule runs the full suite on nearly every commit.** `CLAUDE.md` rule 1 runs the full suite whenever a staged file leaves the "bridge set", a Stage 3b list of CAD paths. Almost every Ariadne commit leaves it, and so does a commit that only moves CLAUDE.md's current-brief line. `--quick` is a fixed list of file globs, not the tests the change affects.
2. **Reuse is all-or-nothing.** `fy state` reuses the last full run only while the tree key, a hash of every tracked file, is unchanged. One byte anywhere reruns everything. The pre-commit hook rewrites `roadmap/STATUS.md` and `roadmap/state.json` after the suite has run, so `fy state` runs the full suite again on code that just passed (memo 76 finding 12).
3. **A few tests run whole production analyses.** A chat-side run of this repo at 906db5d (Linux, 2 logical CPUs, no envelope cache and no Camargo arrays, so the cache-dependent rebuilds skipped) timed 3105 tests in 2111 s summed. 2913 tests took under 0.5 s and 44 took over 10 s. The ten slowest files were 68% of the time and the slowest twenty 85%. The slowest were builds: `test_shoulder_packaging.py` G1 150 s, `test_analysis_inputs_hash.py` gh1[yaw_concepts] 142 s, `test_shoulder_demand.py` G7 109 s, `test_envelope_reserve.py` 325 s over four tests and `test_shoulder_rerun.py` gb2 100 s. On Joe's machine the cache-dependent rebuilds add more: packaging G6 alone was about 17 of the 35 minutes at dbbf7b2.

The same chat run traced which repo files each test file opened, using a Python audit hook. Replayed over the last 40 commits, a selection by traced reads would have run about 20 of 179 test files (about 120 s summed) for a memo-only commit, about 46 (about 480 s) for a decision-record commit and about 30 (about 760 s) for a shoulder code commit. The memo-only floor is almost entirely the UI tests, which read the live repo. Those are underestimates for the shoulder commits, because the cache-dependent rebuilds were skipped there.

This brief makes three changes:

- **Part A** stops the immediate bleeding: it fixes the double run, adds an interim trigger rule and tests the thread-oversubscription hypothesis.
- **Part B** replaces the hand-written `inputs` marker and the whole-tree key with traced, per-test-file dependency records. "The suite passes on this tree" then means "every test file passed on byte-identical versions of everything it read". `fy test --changed` runs only the rest. A scheduled from-scratch `fy test --all` is the ground truth.
- **Part C** makes the heavy tests cheaper: it moves the UI tests' live-repo checks into one file, lets a rebuild test pass on the generator's own attested build instead of building again, and shrinks the analysis-scale tests.

## What this brief does not do

- It changes no analysis result, committed data file, tolerance or test assertion about Freyja. A test whose cost is cut keeps its assertion. If the cut needs a weaker assertion, that is a stop-and-ask (rule 3).
- It adds no dependency. pytest-testmon was considered and rejected: by its own documentation it tracks Python code, not the data files (YAML, JSON, npz) that most of these tests depend on.
- It does not delete any test except as T12 allows. It does not touch `tools/ui/` behaviour, the thread, the roadmap or the envelope beyond what a task names.

## Ground rules

`CONVENTIONS.md` section 9 and `CLAUDE.md` apply, with the waiver below.

**Test-run waiver for this brief (overrides `CLAUDE.md` rule 1 for this brief only, on Joe's instruction).** Almost every commit here touches `tools/testkit/`, `tools/fy/` or `tools/state/`. Before each commit run, in order: `python tools/fy roadmap build`, `python tools/fy thread build`, `python -m pytest tests/test_testkit.py tests/test_fy.py tests/test_state.py`, then the test files the task added or changed, then `python tools/fy test --quick`. Each commit message names the waiver and gives the results with their times. The full suite runs once per checkpoint: through `fy state` at Checkpoint A, and as `fy test --all` at Checkpoints B and C.

No new dependencies. Stage by explicit path and read `git diff --cached --stat` before each commit. Use the editor tool for multi-line edits, not a heredoc. Where the hook adds generated files to a commit, name them in the commit message.

## Stop and ask before

- Weakening, removing or skipping any assertion in a test outside `tests/test_testkit.py`, `tests/test_fy.py` and `tests/test_state.py`, even to make it faster.
- Changing a resolution, sample count or grid in an analysis's production path (`analysis/`, `tools/envelope/`) rather than in a test's own synthetic input.
- Treating any class of test as always-reused (never selected), or any path as never read.
- Changing `CLAUDE.md` beyond the exact texts this brief gives.

## Report as a finding, and stop if it blocks a task

- Any test that passes under `fy test --changed` (reused) and fails under `fy test --all` on the same tree. That is a trace hole, and it is the most serious finding this brief can produce.
- Any test whose result depends on something the tracer cannot see: an environment variable not in the inventory, a network call, the clock, a file outside the repo that is not recorded, or execution order.
- A generator that is not deterministic: two builds of the same inputs differ.

## Gate criteria

All timings on Joe's primary machine (6 logical CPUs unless stated), wall time, as `fy` reports them.

### Part A

- **G-A1.** `fy state` run immediately after a `fy test` that passed on the same working tree, followed by a commit through the hook, reports that run and does not rerun the suite. Shown by a test in `tests/test_state.py` that builds a fixture repo, plus one real demonstration timed in the memo.
- **G-A2.** The T0 baseline table is in the memo: wall time of the full suite, the per-file summed time of the top 25 files, and the top 25 single tests.
- **G-A3.** The thread-oversubscription measurement (T1) is in the memo with the decision taken and its numbers.

### Part B

- **G-B1. No-op cost.** `fy test --changed` on a tree with no change since the last run selects 0 files and finishes in at most 15 s.
- **G-B2. Memo-only commit.** Adding one new memo selects at most 25 test files before Part C, and at most 5 after it (G-C1).
- **G-B3. The double run is gone structurally.** After `fy test --changed` and a commit whose hook rewrote `roadmap/STATUS.md`, `fy state` runs only the test files that read `roadmap/STATUS.md` or `roadmap/state.json`, and the memo names them.
- **G-B4. Soundness by perturbation.** Run this on the 32-thread machine with `PYTEST_XDIST_AUTO_NUM_WORKERS=12` where available, else on the primary. Pick 10 repo files, chosen by a seeded random draw and recorded, from the files that at least one test reads: 4 `.py` under `tools/` or `analysis/`, 3 `.yaml`, 2 `.json` and 1 `.md` read by a thread or roadmap test. Do this in a scratch worktree, never in the working copy. For each file:
  1. Break it so a reader must notice, e.g. truncate it to half its bytes.
  2. Record the selection that `fy test --changed` makes.
  3. Run every test file that was not selected, with no reuse.
  4. Every one of those must pass. A failure is a trace hole: report it and stop.
- **G-B5. Equivalence.** `fy test --all` and the last full run under the old machinery give the same pass, fail, skip and xfail set on the same tree. Any difference is listed and explained.
- **G-B6. Tracer overhead.** `fy test --all` with tracing is at most 5% slower than with tracing off on the same tree.

### Part C

- **G-C1.** A memo-only commit selects at most 5 test files and finishes `fy test --changed` in at most 60 s.
- **G-C2.** Rerun the last 30 first-parent commits before this brief's base as a replay. For each commit, compute the selection from the dependency records of the parent tree and the summed per-file time from the T0 table. Report the median and the worst case. Gate: median at most 20% of the full suite's summed time.
- **G-C3.** Every byte-identical rebuild test passes on an attestation, without building, when the generator was last run on the current inputs. It builds fresh when it was not, and always under `--all`. Shown for packaging G6 with both timings.
- **G-C4.** No single test over 30 s under `fy test --changed` except a rebuild test that has no matching attestation. The memo lists every test that was over 30 s at T0 with its new time, or the reason it could not be cut.

## Tasks

### Part A: stop the bleeding (Checkpoint A)

**T0. Baseline.** Nothing is committed; the numbers go in the memo.
1. Run the full suite with `--rerun-cached --durations=0` after `fy roadmap build` and `fy thread build`, on 6 logical CPUs and, if Joe has it free, on the 32-thread machine.
2. Record the wall time, the per-file summed time (setup, call and teardown) of every file, and the top 25 single tests.
3. Then run `tests/test_shoulder_packaging.py::test_g6_a_fresh_build_is_byte_identical_to_the_committed_build` alone, serially.
4. This table is the reference for G-C2 and G-C4. Keep it as `docs/memos/memoN-assets/t0-durations.csv`.

**T1. Thread oversubscription.** The G6 docstring says one build takes about 4 minutes on one worker; inside the suite it took about 17. The hypothesis: 6 to 12 xdist workers each start a multithreaded BLAS or OpenMP pool and fight for the cores.
1. Measure the full suite with `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS` all set to 1, and without them. Also measure G6 alone both ways.
2. If the pinned suite is at least 10% faster, make `fy test` and `fy state` set the three variables in the environment they pass to pytest, only when the run is parallel, and only with `setdefault` so an explicit value wins.
3. Test this with a fixture in `tests/test_fy.py`.
4. If the pinned suite is not faster, record that and change nothing. Either way G-A3 records the numbers.

**T2. Builds before the suite.** `fy test` (every mode) and `fy state` (whenever it runs the suite) run `fy roadmap build` and `fy thread build` in-process first. A failure of either stops the run with its error. `--no-build` skips them. This removes memo 76 finding 12 at its source. Tests in `tests/test_fy.py` and `tests/test_state.py` (G-A1).

**T3. Interim trigger rule.** Replace the whole of rule 1 in `CLAUDE.md` with the text below, exactly as written. Joe approves it by committing this brief. It holds until T10 replaces it.

> 1. Tests first: write the test, watch it fail, then implement. One commit per task, with the test output in the message. While iterating run only the affected test file. Before each commit run the test files the task added or changed and every test file that imports a module the task changed, then `fy test --quick`. A commit whose staged files are all under `docs/briefs/`, `docs/memos/` or `docs/STATE.md`, or that changes only CLAUDE.md's `Current ... brief` lines, runs no tests. The full suite runs once per checkpoint, through `fy state`, and not again in the same session on a tree it has passed on. A merge runs `fy test --quick` on the merged tree. Say in the commit message which rule applied and the numbers. Stage files by explicit path, never `git add -A`; read `git diff --cached --stat` before committing and name any file that is not part of the task; confirm an edit applied before you commit it. Make multi-line edits with the editor tool, not a shell heredoc (heredocs have been dropped silently on this setup).

In the Commands section, delete the sentence that begins "The hook rebuilds it on commit; also run `python tools/fy thread build` before `python tools/fy test`" and the "Likewise run python tools/fy roadmap build first" sentence after it. Replace them with: `` `fy test` and `fy state` run `fy roadmap build` and `fy thread build` first (`--no-build` skips them). ``

**Checkpoint A.** Write the memo with G-A1 to G-A3 and the T0 table. Run `fy state` and stop.

### Part B: traced dependency records (Checkpoint B)

**T4. The tracer.** Add it to `tools/testkit/` and register it through the existing plugin, active in every `fy test` and `fy state` run.

What it attributes to a test file:
- Everything that happens while that file is being collected or while one of its tests runs: setup, call and teardown, module-scoped fixtures included.
- Anything read outside those windows (session fixtures, conftest set-up) goes to a **shared** record that is part of every file's key.

What it records:
- **Reads.** Every file opened under the repo root, through the `open` audit event, which also covers imports. Normalise compiled caches to their `.py`, compare paths case-insensitively on Windows, and record each read as repo-relative POSIX. Gitignored files count as reads too (the envelope cache, the processed gait arrays, `sim/local_config.json`). Record each repo read by content sha256.
- **Reads outside the repo.** A file outside the repo, the venv and the standard library (the Camargo raw directory) is recorded by its absolute path, size and modification time. That record lives only in `.fy-cache`, never in a tracked file.
- **Directory listings.** `os.listdir`, `os.scandir` and `glob.glob` events record the directory and a hash of its sorted entry names.
- **Existence probes.** Python raises no audit event for `os.stat`, so `HAS_CACHE`-style checks are invisible to the audit hook. In test processes, wrap `os.stat` and `os.lstat` while tracing to record existence probes under the repo as (path, exists) pairs.
- **Subprocesses.** For a child Python process, put a small shim on its `PYTHONPATH` through `tools/testkit/` and an environment variable naming the parent's record. The shim installs the same hook and appends the child's reads to that record. A `git` child whose working directory is inside the repo adds the list of tracked files (`git ls-files -z`, hashed) to the file's record. Any other child process marks the file **untraceable**. An untraceable file is always selected, and the memo lists every one.
- **Environment.** List every environment variable read anywhere in `tools/`, `analysis/`, `sim/scripts/`, `tests/` and `checks/` (today `CAMARGO_RAW_DIR` and `COMSPEC`). Their values become part of the shared key.

Hash cache: hashes are memoised on (path, size, mtime_ns) in `.fy-cache/hashes.json`, so an unchanged npz is not hashed again. Under xdist the workers trace and attach their records to reports, and the controller alone writes `.fy-cache`, as the plugin does today. Tests in `tests/test_testkit.py` for each kind of record, including a child process and an existence probe that flips.

**T5. The record and `fy test --changed`.**

The store: `.fy-cache/deps.json` (schema `fy-deps/1`, gitignored, per clone). For each test file it holds:
- its reads, listings, probes, external reads and untraceable flag;
- the shared key;
- the Python version and the hash of `requirements.txt`, `pytest.ini`, both conftests and `tools/testkit/`;
- the outcome of each of its node ids;
- its own summed duration.

When a record is written: a file's record is replaced only when the file ran whole, with no `-k`, `-m` or `--deselect` narrowing it, and the run was not stopped early.

When a file is selected (it reruns when any of these holds):
- it has no record, or any test in it failed or errored at its last run (a skip is reusable, because the reads and probes behind its condition are in the record);
- it is untraceable;
- its own file changed;
- any recorded read, listing, probe or external file differs, or the shared key or the environment key differs.

What the run prints:
- every selected file, with the first reason that selected it;
- the files reused, as "N files, M tests reused: passed on identical inputs";
- the summed seconds the reuse saved, from the durations.

Deselected files are not collected at all. The selection is passed to pytest as file targets, so their imports cost nothing. Selected files are given to xdist in descending order of recorded duration, so the longest start first.

`fy test` with no mode becomes `--changed`. `fy test --all` runs everything fresh, ignores every record, and rewrites them all. `fy test <file>` and `--serial` behave as today.

Tests in `tests/test_testkit.py` and `tests/test_fy.py` on a fixture repo.

**T6. `fy state` on records.** `suite_results` stops using the tree key.
- It runs `fy test --changed`. The suite result is then the union of the records, which must all be passes on the current tree.
- `docs/STATE.md` reports, on separate lines, the tests run now, the tests reused (with files and counts), the untraceable files, and how many commits HEAD is ahead of the last `--all` run. That run records its HEAD; no timestamp.
- `--rerun` becomes `--all`, and `--no-run` is unchanged.
- The STATE line keeps its form, with reused tests counted as passed, as memo 61 decided for cached ones.
- `last_full.json` and `tree_key` are removed once nothing reads them.

**T7. `fy test --all` as ground truth, scheduled.**
- `--all` writes `.fy-cache/last-all.json`: HEAD, the tree key and the full outcome set.
- When an incremental record had reported a pass that `--all` now fails, it prints `TRACE HOLE` with the node id and the record's reads. That is the finding the Ground rules name.
- Add `tools/testkit/register-nightly.ps1`, which registers a Windows Task Scheduler task. The task runs `fy test --all` in the clone the script sits in, at a time Joe passes (default 02:30), with the repo `.venv`, and writes its output to `.fy-cache/nightly.log`. Use `$PSScriptRoot` and no absolute paths.
- Code never runs the script. Joe runs it once per machine (Prerequisites).

**T8. Retire the `inputs` marker.** The records cover everything the marker did, and more narrowly (memo 61 finding 5 goes away). Remove `@pytest.mark.inputs`, `tests/input_sets.py` and `--rerun-cached`; keep `--rerun-cached` as an accepted alias of `--all` that prints one line saying so. Do this only after G-B4 and G-B5 pass, in its own commit.

**T9. CONVENTIONS section 7.** Replace the paragraph that begins "A test result is reused only on a hash match" with a description of the records, the selection rule, the shared key, the untraceable class and `--all` as ground truth. Its first sentence stays: reuse is only on a hash match, never on elapsed time. This edit is in the same commit as T6 (rule 7).

**T10. Final trigger rule.** Replace the whole of rule 1 in `CLAUDE.md` with the text below, exactly as written, in the commit that closes Part B. Joe approves it by committing this brief.

> 1. Tests first: write the test, watch it fail, then implement. One commit per task, with the test output in the message. While iterating run only the affected test file. Before every commit, merges included, run `python tools/fy test` (it runs only the test files whose recorded inputs changed, and runs nothing when none did). At a checkpoint `fy state` does the same and reports what it reused. The from-scratch run is `fy test --all`: it runs nightly where Joe has scheduled it, and in a session only when a brief asks for it or a `TRACE HOLE` was reported. Say in the commit message what `fy test` ran and reused, with the numbers. Stage files by explicit path, never `git add -A`; read `git diff --cached --stat` before committing and name any file that is not part of the task; confirm an edit applied before you commit it. Make multi-line edits with the editor tool, not a shell heredoc (heredocs have been dropped silently on this setup).

Rewrite the Commands section's test lines to describe `fy test`, `fy test --all`, `fy test <file>`, `--quick` and `--ui` (both kept as conveniences, required by no rule) and `fy state`, with the timings measured in this brief. Remove the bridge-set wording and the `inputs` wording.

**Checkpoint B.** Write the memo with G-B1 to G-B6, the untraceable list, the environment-variable inventory and the perturbation draw (seed, files, selections, results). Run `fy test --all`, then `fy state`, and stop.

### Part C: cheaper heavy tests (Checkpoint C)

**T11. One file for the UI's live-repo tests.** Several `tests/test_ui_*.py` files each hold a test or two that run against the real repo (for example `test_ui_repo.py` near line 207 and `test_ui_home.py` near line 100). Because records are per file, each of those makes its whole file read every memo. Move every test that reads the real repo into `tests/test_ui_real_repo.py`, unchanged; the rest stay on their fixtures. Do the same for any other file that G-B2's selection shows reading `docs/memos/` only through one or two real-repo tests. Moving a test unchanged is not a removal. G-C1.

**T12. Rebuild attestations.** Every byte-identical rebuild test (G6 of the packaging tests, G7 of the demand tests, the room, yaw room, yaw-elbow room, fall-arc, fall-room, yaw-concepts and axis-search rebuilds, and any other `tests/*.py` test that builds a committed output and compares bytes; list them all in the memo) does today's work a second time. Code already built the output when it regenerated the file.

- **The attestation.** When an `analysis/` generator writes its committed output through its own CLI, testkit's tracer, started by the generator, records an attestation in `.fy-cache/attest/<output path>.json`. It holds the generator's reads, keyed as in T4, and the sha256 of the bytes it wrote.
- **`testkit.rebuild_or_attest(output, build)`.** Pass when an attestation exists, its every read matches the current tree, and its output sha equals the committed file's sha. Report "attested". Otherwise build, compare as today and, on a match, write the attestation. Under `--all` always build. The rebuild tests use this helper.
- **Determinism stays checked fresh.** A test that builds twice to prove determinism keeps building twice, and moves to `--all` only.
- **The helper's own trace keeps selection honest.** The helper hashes the attestation's reads, so the test's own record carries them and selects the test whenever those inputs change. Tests in `tests/test_testkit.py` with a toy generator, including a stale attestation and a committed file edited by hand. G-C3.

**T13. Analysis-scale tests on test-scale inputs.** For every test over 30 s at T0 that is not a rebuild test, and whose claim does not depend on the production resolution, give it synthetic or reduced inputs of its own. This covers the "a value moves the output" tests (packaging G1, inputs-hash gh1, shoulder-rerun gb2) and the envelope-reserve tests. The rule:
- Keep the assertion as it is.
- State in the memo, for each test, why the claim holds at the reduced scale.
- Change no production default.

A test whose claim is about the production numbers themselves is left as is and listed (stop and ask, if cutting it would weaken it). G-C4.

**T14. Profile the three heaviest builds.**
1. Profile the packaging build, the fall-arc build and the slowest envelope build from T0 with `cProfile`.
2. Report the five hottest functions of each, with their share of the time.
3. Make a change only if it is a pure refactor whose output is proven byte-identical by the build comparison. Anything else is a finding with an estimate of the gain.

**Checkpoint C.** Write the memo with G-C1 to G-C4, the attestation list, the T13 table (test, before, after, why the claim holds) and the T14 profiles. Run `fy test --all`, then `fy state`, and stop.

## Budget

Part A is one session. Parts B and C are one session each. If Part B's tracer cannot meet G-B4 after one rework, stop and report rather than widen what it treats as untraceable.

## Amendments to CONVENTIONS (each lands with its task)

Section 7's reuse paragraph (T9). Section 2's layout row for `tools/testkit/` and for `.fy-cache/` (gitignored, per clone: `deps.json`, `hashes.json`, `last-all.json`, `attest/`, `nightly.log`), in the commit that creates them.

## Decisions this brief makes (Joe approves them by committing it)

1. Traced per-file dependency records are the gate for every commit, merge and checkpoint. A from-scratch `fy test --all`, nightly where scheduled, is the ground truth, and a reused pass that `--all` fails is a reportable finding.
2. The tracer is built in `tools/testkit`, not with pytest-testmon or any other new dependency.
3. A byte-identical rebuild test may pass on the generator's attestation for the current inputs. Fresh rebuilds and determinism checks run under `--all`.
4. The `inputs` marker and the bridge set are retired. `--quick` and `--ui` stay as conveniences that no rule requires.
5. CLAUDE.md rule 1 is replaced by T3's text now and by T10's text at the end of Part B.

## Prerequisites for Joe

1. Point `CLAUDE.md`'s `Current architecture brief` line at this file in the prompt that starts the session (Code updates the line).
2. After Checkpoint B, run `tools/testkit/register-nightly.ps1` once on each machine you want nightly runs on (the 32-thread machine at least), and leave that machine on overnight.
3. For T0 and G-B4, have the 32-thread machine free if you can; the gates fall back to the primary if not.

## Follow-ups (record only; do not act)

1. Whether this work gets a roadmap leaf (an enabler under Ariadne or Workshop) is Joe's call.
2. The Ariadne brief running in parallel will hit CLAUDE.md rule 1 changing under it. Its commits follow whichever rule 1 is committed at the time.
3. Selection at single-test granularity, rather than per file, is a possible later refinement. It needs module-fixture reads attributed to every test that uses the fixture, and it is not worth the soundness risk until per-file selection has run cleanly for some weeks.

## Amendment 1 (2026-12-04, after memo 87)

**Rulings.** Joe signs off Checkpoint A: G-A1 to G-A3 are met as memo 87 reports them, and T1's no-change decision stands. Part B proceeds as written, with the additions below. Memo 87's three questions are answered by AA1 and AA2; the third, whether the 32-thread machine is free, is answered in the prompt that starts the Part B session, and the gates fall back to the primary as written if it is not.

**AA1. `tests/test_envelope_arm_independence.py` is in Part C's scope** (memo 87 decision 2 and finding 6). It is the largest file at T0 (2162 s) and was on none of this brief's lists only because the chat run that wrote them had no envelope cache.

- **The mutation test** (`test_mutation_the_bounding_box_origin_fails_the_above`, 768 s at T0) shows that the bit-identity test would catch a broken bounding-box origin. Its claim is about the test, not about Freyja's numbers, so it moves to a small body of its own under T13 with no further argument. The memo shows that it still fails when the origin is broken, and passes when it is not.
- **The two bit-identity cases** (`[displaced]` and `[scaled]`) are judged under T13. The memo states whether the arms' independence from every leg output is a property of the algorithm, which a coarse or synthetic body proves, or a claim about the production bodies. If it is the first, they move to the reduced body, with the argument written out. If it is the second, they stay as they are and are listed; Part B's records already limit them to runs where the envelope code or the cache changed.
- G-C4's list includes all three tests.

**AA2. G6's docstring.** In `tests/test_shoulder_packaging.py`, correct G6's "about 4 minutes on one worker" to the measured figure: memo 87 measured 992 s alone and 1527 s inside the suite on the primary. This is a factual correction to a comment and changes no assertion, so the stop-and-ask on test files does not apply to it. Make it in Part B, in its own commit, and run that file's fast tests only (`-k "not g6"`), naming this amendment.

**AA3. A four-worker run at Checkpoint B** (memo 87 finding 3). Memory pressure is the leading guess for G6's slowdown inside the suite (+54%), and it is unmeasured. After the checkpoint's `fy test --all` at the default worker count, run `fy test --all` once more on the primary with `PYTEST_XDIST_AUTO_NUM_WORKERS=4`, on the same tree, and report both wall times and G6's time in each. It may run unattended. The memo then gives one of two conclusions:

- **Four workers are no slower than six.** The primary is memory-bound at six. Propose the worker cap that fits the measurement (a change to `testkit.workers()`) as a decision for Joe. Do not make the change.
- **Four workers are slower.** The hypothesis is dropped, and nothing changes.

No dependency and no memory instrumentation are added for this.

**AA4. Memo 87 findings 7 and 8 stay with their tasks.** T9 rewrites CONVENTIONS section 7's reuse paragraph, including its two sentences about memos and dossier line references, which have been wrong since 5fc150c. T10 rewrites CLAUDE.md's test timings with this brief's measurements, including T0's 3335 s on 6 logical CPUs.
