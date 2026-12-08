# Tracer probes brief 1 (for Claude Code): close two trace holes in tools/testkit

Architecture track. Written 2026-12-08 from memo 98b (findings 1 and 4) and Joe's go in the thread "Build the agent team, Part A". One
session, one checkpoint. Tags: Delegate. Runs **on Joe's PC**, because the hole shows only on Windows (Python 3.13.17 in the repo `.venv`);
the cloud's Linux Python passes the failing test.

Read `CLAUDE.md`, `CONVENTIONS.md` (section 7, the dependency records and trace holes), `docs/STATE.md`, `docs/memos/memo98b-agent-team-part-b.md`,
then `tools/testkit/trace.py` and `tools/testkit/deps.py`.

## The two holes

1. **`os.path` probes that skip `os.stat` on Windows.** The tracer records existence probes by wrapping `os.stat` and `os.lstat`
   (`trace.py`, `install`). Since Python 3.12, Windows' `ntpath` calls native helpers for `isfile`, `isdir`, `exists`, `islink` and
   `isjunction` (`nt._path_isfile` and the others). Those helpers never reach the wrapper, so the probe is lost. Pathlib methods that call
   these helpers are lost the same way.
   - Symptom: `tests/test_testkit.py::test_the_tracer_records_reads_writes_listings_and_existence_probes` fails on the PC with a `KeyError`
     on `data.txt`, the `os.path.isfile` probe. It fails the same way on main (memo 98b, finding 1).
   - Consequence: a test whose outcome depends on `os.path.isfile(x)` (or the others) is reused when `x` appears or disappears. That is a
     trace hole by CONVENTIONS section 7.
2. **`git for-each-ref` is not a traced git subcommand.** `deps.GIT_HEAD` lists `rev-parse`, `log`, `show` and `rev-list`. A test that runs
   `git for-each-ref` in the repo is untraceable today (memo 98b, finding 4). `tools/ui/agentsview.py` runs it. Its output is fully keyed
   by `show-ref`, which the GIT_HEAD branch already hashes.

## Tasks

**T1. Record the native `os.path` probes.** Wrap the `os.path` functions in `trace.install`, the same way as `os.stat`:
`isfile`, `isdir`, `exists`, `lexists`, `islink`, and `isjunction` where it exists. Wrap them on both `os.path` and the `ntpath` and
`posixpath` modules, so that a module that imported a function before installation is still covered where possible. Record them as `["p", path, exists]`, with the
truth value of an existence probe: for `isfile` and `isdir`, record whether the path exists, not the function's own result, so that the
record's meaning matches the `os.stat` probes. Say in the memo which reading you chose and why.
- Test first, on every platform. A traced child calls each wrapped function on one present and one absent path, through `os.path` and
  through `pathlib`. The test asserts every probe and its value.
- The existing failing test must pass on the PC.
- If one of these functions cannot be wrapped (C-level callers such as `importlib` internals), list it in the memo as a remaining hole. Do
  not over-record by recording imports' own probes, which the tracer already handles.

**T2. Trace `git for-each-ref`.** Add `for-each-ref` to `deps.GIT_HEAD`, and add a test in the style of the existing git-subcommand tests.
This changes the base key of every record, so every file reruns once. Say so in the commit message.

**T3. One `fy test --all` on the PC**, after T1 and T2. The brief asks for it, because the tracer changed. Report its wall clock beside
CLAUDE.md's figure, and update CLAUDE.md's timing line for this PC if the brief's rule allows. CLAUDE.md lets Code update timing figures a
memo measures.

**Checkpoint.** A memo with the probes recorded before and after, the test counts, the `--all` wall clock, any remaining holes, and
`fy state`. Then stop. Joe assigns the memo number at dispatch.

## Stop and ask before

Changing what a record keys beyond the two holes above, adding a dependency, or changing a test's expectation to make it pass.
