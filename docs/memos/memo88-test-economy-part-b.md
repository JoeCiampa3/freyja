STATE: base ef962f7b1bb0 | brief architecture sha256:78150ee4e14d, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests 3212/3216 | dirty yes

**About this line.**
- **Dirty:** this memo, untracked when `fy state` ran, and `docs/STATE.md`.
- **The test count** is `fy state` on the records at ef962f7: 3212 passed, 4 skipped, 1 xfailed; the strict xfail is not in the count, as before.
  - It ran 30 files: the 23 untraceable ones, and the 7 that list `docs/memos`, because this memo was new and untracked. 440 passed, 1 skipped, in 164 s.
  - It reused the other 151 files from the checkpoint's 4-worker `fy test --all` (2776 tests; 10461 s saved by the records' count).

# Memo 88: test economy brief 1, Part B: traced dependency records

Brief: `docs/briefs/architecture/test-economy-brief1.md` with Amendment 1, Part B (T4 to T10), Checkpoint B. Its sha256 is 78150ee4e14d..., LF only. The prompt gave no hash prefix.

All timings are on Joe's primary machine: i5-8600K, 6 logical CPUs (no SMT), 16 GB, Windows, the repo `.venv` (Python 3.11.9, pytest 9.1.1). The prompt did not answer whether the 32-thread machine was free, so every gate ran on the primary, as the brief's fallback allows.

**What did not change.** No analysis result, committed data file, tolerance or assertion about Freyja. No dependency. No thread record, roadmap node or stamp.

**Commits:**
- **e2eeb27, AA2.** G6's docstring gives the measured build time.
- **0a999d3, T4.** The tracer.
- **b6cf5ff, T5.** The records and `fy test --changed`.
- **c85ea21, T6 and T9.** `fy state` on the records; CONVENTIONS section 7.
- **7bcd61e, T7.** `register-nightly.ps1`.
- **7b374a2, a fix.** `FY_NO_TRACE` no longer reaches the runner that testkit's and state's tests start (finding 6).
- **5497a49, Joe's merge** (ADR 0022, agent-team-brief1). It is not mine. Every number below from 2026-12-05 is on top of it.
- **ef962f7, T8.** The `inputs` marker retired; `--rerun-cached` became an alias of `--all`.
- **T10: not committed. I am holding it for your decision** (decision 2).
- **Then this memo with `docs/STATE.md`.**

## Decision summary

Nothing about Freyja changed; this is about how long Code waits on tests.

**The tracer is sound and costs nothing.** G-B4 broke 10 randomly drawn files, one at a time, and ran every test file the selection skipped: 24147 tests in 12876 s, 0 failures. G-B5 found 0 outcome differences against the old full run. Tracing changed the full run's wall time by −1.2% (gate: at most +5%).

**The selection is still too wide for the cheap-commit gates, for two reasons I can name.**
- 23 test files cannot be traced: they start a browser, PowerShell or `cmd`, which the tracer cannot follow. They run on every `fy test`.
- Any commit that adds, removes or renames a tracked file (every memo commit) reruns every traceable test file that runs git: 11 of them. Before T8 that included arm independence, because the marker's plugin itself ran git. T8 removed that, so a memo commit now costs about 5 minutes, not about 34.

So the two cheap-commit gates fail:

| Number | Value | Reference |
|---|---|---|
| G-B4 soundness: perturbations / trace holes | **10 / 0**; 24147 unselected tests run | gate: 0 holes |
| G-B5 equivalence: outcome differences | **0** of 3229 node ids | gate: 0 |
| G-B6 tracer overhead, full-run wall | **−1.2%** (3051 s traced, 3087 s untraced) | gate: ≤ +5% |
| G-B1 no-op `fy test` | **24 files, 171 s** | gate: 0 files, ≤ 15 s |
| G-B2 memo-only commit | **41 files**, 1135 s summed, about 5 min wall | gate: ≤ 25 files |
| Full `fy test --all`, wall | **2957 s** at 6 workers, **2951 s** at 4 | T0: 3335 s; old full run: 3274 s |
| Packaging G6 inside the full run | **2010 s** at 6 workers, **1691 s** at 4 | memo 87: 1527 s in the suite, 992 s alone |

Decisions for you, each with my recommendation:
1. **The git key** (finding 2). Recommend: let the tracer record each git command's arguments, and key each command by what it reads instead of by the whole tracked-file list. Under the brief's stop-and-ask list, narrowing what counts as read is yours to approve.
2. **T10, CLAUDE.md's final rule 1.** Its text says `fy test` "runs nothing when none did", which G-B1 measured as false: a no-op runs 23 files in about 3 minutes. Under T10 a memo commit costs about 5 minutes and a no-op about 3, against `--quick`'s 4 under the interim rule. T10 would also be sounder than the interim rule, which before a commit runs the changed files, the files that import a changed module, and `--quick`. That misses a test that reads a changed data file without importing anything changed. Recommend: commit T10 now as written, with the Commands text below, which states the real floor. Taking decisions 1 and 3 later lowers that floor without changing the rule. If you prefer to wait for them, keep T3's rule meanwhile.
3. **The untraceable floor** (finding 1). Recommend:
   - move test_testkit's one `cmd /c echo` test into its own file (160 s of 601 s);
   - approve, as a named list with a recorded reason for each, the browser, `taskkill` and `powershell` children of the UI tests as reading no repo file. The browser reads only what the traced test process serves it.
4. **AA3, the worker cap.** Four workers were no slower than six: 2951 s against 2957 s. Each file did 27% less work, and G6 ran 16% faster. So by the amendment the primary is memory-bound at six. I have not changed anything. Recommend: in `testkit.workers()`, make the default min(logical CPUs − 2, 12), at least 1. That gives 4 on the primary and leaves the 32-thread machine at 12, where nothing was measured.
5. **The 38 CRLF files in your working copy** (finding 4). Recommend: a plain `git checkout` of them, by you or by me on your word.

What would change the conclusion:
- a trace hole in the nightly `--all`;
- a memo commit that still selects more than 25 files after decisions 1 and 3;
- a second 4-worker run more than 5% slower than the 6-worker one (I ran one of each).

## Gates

### G-B1. No-op cost: fails
After the 01:04 refresh (below), `fy test` on an unchanged tree selected 24 files and took 171 s; the gate is 0 files and at most 15 s.
- 23 are the untraceable files (finding 1). They run on every call, by the selection rule (CONVENTIONS section 7).
- The 24th was test_bias, because `.fy-cache/inputs.json` changed. T8 has since removed the last reader of that file.
- After T8 the floor is the 23 untraceable files: 601 s summed. test_testkit is the longest at 160 s, so the wall time stays about 170 s at 6 workers.

The brief's gate assumes a no-op selects nothing. While any file is untraceable it cannot: the rule that keeps unknown reads sound is the rule that reruns them.

### G-B2. Memo-only commit: fails
Measured in the main clone at ef962f7 (after T8), on the records of the 4-worker `--all`. I wrote a one-line probe memo and staged it, as a commit would. I ran both builds and recorded the selection, then unstaged and deleted the memo and rebuilt. The tree and the index were clean before and after.

The selection was 41 files, 1135 s summed at the 4-worker run's per-file times. The longest is test_gait at 194 s, so the wall time is about 5 minutes. By reason:
- **23 untraceable** (finding 1).
- **11 because the tracked-file list changed** (finding 2): test_gait, test_scenarios, test_bias, test_roadmap_cli, test_thread_cli, test_simrun, test_gate, test_sweep, test_snapshot, test_scenario_tilt and test_roadmap_pins.
- **7 because they list `docs/memos`**: test_state, test_thread_hook, test_ui_address, test_ui_body, test_ui_repo, test_ui_search and test_ui_thread_api.

Two earlier measurements:
- The same probe in the scratch worktree at 5497a49, before T8 (records from the 01:04 refresh), selected 48 files. That included the 5 files then keyed by the marker's own `git ls-files` (arm independence among them) and the worktree's own artifacts.
- An untracked memo, which changes no git key, adds only the files that list `docs/memos`.

What would bring it to the gate:
- Decision 1 removes the 11.
- Decision 3 removes most of the 23.
- T11 (Part C) moves the 5 UI files' real-repo tests into one file.

What would remain are test_state, test_thread_hook and the new UI file, within G-C1's 5.

### G-B3. The double run is gone structurally
Shown structurally by `tests/test_state.py::test_g_b3_after_a_hook_rewrote_the_roadmaps_files_fy_state_runs_only_the_files_that_read_them` (T6; it passes, in T8's run of test_state). It repeats memo 76 finding 12's sequence in a fixture repo:
1. `fy test --no-build` runs on a stale `roadmap/state.json`.
2. The commit's hook rewrites it.
3. `fy state` then runs only the file whose record read it and reuses the other.

In this repo the files whose records read `roadmap/STATUS.md` or `roadmap/state.json` are 20:
- 14 untraceable UI files, which run anyway;
- test_ui_repo, test_ui_thread_api, test_ui_address, test_ui_search, test_ui_body and test_characterization_geometry.

Since T2, `fy test` builds first, so a normal commit's hook rewrites nothing and `fy state` reruns none of them: after T8's commit the hook reported "0 changed".

### G-B4. Soundness by perturbation: passes
Seed 88, drawn from the files at least one test reads. Left out of the draw:
- generated files, which the builds rewrite before the selection;
- the shared base: requirements.txt, pytest.ini, the conftests and tools/testkit, which select every file by construction;
- test files themselves.

The pools held 120 `.py` files (under tools/ or analysis/), 145 `.yaml`, 78 `.json`, and 623 `.md` read by a thread or roadmap test.

Each file was truncated to half its bytes, the two builds were run, and the selection was recorded. Every file not selected then ran, untraced, with no reuse. The file was restored from its saved bytes, the builds were rerun, and the worktree was checked clean.

| k | file | selected | unselected files run | tests | time |
|---|---|---|---|---|---|
| 1 | tools/envelope/corridor.py | 39 | 142 | 2663 | 1515 s |
| 2 | tools/cad/component.py | 41 | 140 | 2550 | 1509 s |
| 3 | tools/envelope/__init__.py | 83 | 98 | 1887 | 200 s |
| 4 | tools/ui/repo.py | 39 | 142 | 2633 | 1521 s |
| 5 | data/shoulder/inputs/yaw_concepts.yaml | 40 | 141 | 2581 | 721 s |
| 6 | catalog/brakes/ogura-mcnb-3t.yaml | 40 | 141 | 2595 | 1496 s |
| 7 | thread/records/seg.foot.yaml | 60 | 121 | 2088 | 1483 s |
| 8 | data/ansur2/ratios.json | 45 | 136 | 2518 | 1427 s |
| 9 | docs/schemas/thread-graph-1.schema.json | 41 | 140 | 2484 | 1517 s |
| 10 | roadmap/nodes/rm.v1-walk-trial.md | 59 | 122 | 2148 | 1486 s |

- Total: 24147 tests, 12876 s, 0 failures. Each selection took at most 3.2 s.
- Two builds failed as they should: the thread build on k = 7 and the roadmap build on k = 10, each on the truncated file. A real `fy test` stops at a failed build before any test runs; G-B4 went on, to measure the selection.
- The worktree was a scratch one at 5497a49, under the system temp directory, never the working copy.
- The baseline on the untouched worktree selected 36 files, every one for a reason that holds in the main clone too:
  - 23 untraceable;
  - 5 that read `.fy-cache/inputs.json` (gone since T8);
  - 3 that read `sim/local_config.json`, which I did not copy;
  - 5 that read `.git/HEAD`.
- Selected files are left out of each run; a file selected for a baseline reason is never tested for the perturbation. So G-B4 covers at most 145 of the 181 files.

### G-B5. Equivalence: passes
On the same tree, 7bcd61e:
- the old machinery (`pytest -n 6 --dist loadfile tests checks --rerun-cached`): 3224 passed, 4 skipped, 1 xfailed, 3274 s wall;
- `fy test --all`: 3224 passed, 4 skipped, 1 xfailed in 181 files, 3459 s.

Over all 3229 node ids, 0 outcomes differ. The old run's extra "23 subtests" are pytest's subtest reports, not node ids.

### G-B6. Tracer overhead: passes
On the same tree (7b374a2) and the same records, untraced first, so both runs started the files in the same order:

| | untraced | traced | difference |
|---|---|---|---|
| Wall time | 3087 s | 3051 s | −1.2% |
| Summed per-file time | 17823 s | 18204 s | +2.1% |

The results were identical in every one of the 181 files. My first pair was invalid; see mistakes.

## Checkpoint runs and AA3
Both runs were on ef962f7 with the tree clean, back to back and unattended. `--durations=25` added each file's slowest tests to its log; it does not narrow a run.

| | `fy test --all`, 6 workers | `PYTEST_XDIST_AUTO_NUM_WORKERS=4 fy test --all` |
|---|---|---|
| Result | 3212 passed, 4 skipped, 1 xfailed, 181 files, 0 trace holes | the same |
| Wall time | **2957 s** | **2951 s** |
| Summed per-file time | 16145 s | 11741 s (−27%) |
| Packaging G6 (`test_g6_a_fresh_build_is_byte_identical_to_the_committed_build`, call) | **2010 s** | **1691 s** (−16%) |
| arm independence (the longest file) | 2950 s | 2499 s |
| shoulder packaging (the file) | 2490 s | 2094 s |

- **The test count.** 3212 is 12 fewer than G-B5's 3224, by T8: it removed 14 tests of the retired skip from test_testkit and added 2.
- **Wall time** is set by arm independence at both counts. At 4 workers it finished sooner, but the other files then had fewer slots.
- **G6** took 1527 s in the suite at T0 and 992 s alone (memo 87). It now takes 2010 s at 6 workers: more files run beside it now that nothing is skipped on unchanged inputs.

By AA3: four workers are no slower, so decision 4 proposes a cap, and I have not changed it.

The data for this memo is in `.fy-cache/test-economy-b/` in Joe's clone (not tracked): the drivers, every run's output, and the records before and after.

## Findings

1. **23 untraceable files** set G-B1's floor. All are untraceable because they start a child process the tracer cannot follow:

   | Child process | Files |
   |---|---|
   | msedge, powershell and taskkill (the UI browser tests) | 18 |
   | powershell alone | 3: landmark_picker, roadmap_viewer, roadmap_viewer_ui |
   | cmd | test_testkit (its `cmd /c echo` test), and test_roadmap_refs_query (cmd and fyedit) |
   | a Python child started with `-I` | test_thread_validate |

   Times from the last run: test_testkit 160 s; test_ui_graph 49 s, render 47 s, impact 42 s, library 38 s, linked 38 s; the other 17 under 25 s each. 601 s summed.
2. **The git key.**
   - The brief keys every file that started any git process on `git ls-files -z`, and the tracer records only the directory a git process ran in, not its arguments.
   - So any added, removed or renamed tracked file reruns every such file.
     - Before T8 that was 36 files, 4885 s summed, arm independence 2240 s of it: the marker's plugin ran `git ls-files` itself. Your merge 5497a49 added two files, and the refresh after it ran 65 files in 2248 s, mostly for this reason.
     - After T8 it is 32 files, 1873 s summed. 14 of them are untraceable anyway, which leaves 18: the 11 that G-B2 lists for this reason, and the 7 that it lists for `docs/memos`, which also run git.
   - The same key does not follow what those commands read: `rev-parse HEAD`, `diff HEAD` (sim/scripts/runrecord.py), `log` (roadmap/refs.py, roadmap/notify.py, pre_processor.py), `status` (tools/ui/repo.py), `show` (runs_report.py, float_diag.py) and `config user.name`. A commit that only edits files changes HEAD and the log but not the key.
   - A static check found no traceable test that asserts on the real repo's HEAD, log or dirty state, so this is not a hole that G-B4 could have found. But it is unsound in principle.
   - Proposed fix: record the git argv. Key `ls-files <pathspec>` by the list under that pathspec; key `rev-parse`, `log`, `show`, `diff` and `status` by HEAD, the index and the status of the paths they name; key `config` by the config files. Decision 1.
3. **The environment inventory**, `deps.ENV_VARS`, 9 variables: CAMARGO_RAW_DIR, COMSPEC, EDITOR, FREYJA_CREDENTIALS, FREYJA_EDITOR, FREYJA_SHEET_KEY, FUSION_MCP_PORT, PATH, VISUAL. Each is hashed and no value is stored.
   - PATH is in it, so running `fy test` from Git Bash and then from PowerShell reruns every file.
   - The runner's own control variables (FY_TRACE, FY_RESULT, FY_NO_TRACE) are not in it. That let G-B6's `FY_NO_TRACE=1` reach the runners that testkit's and state's own tests start, and fail 12 tests. Fixed in 7b374a2, where the tests now isolate themselves.
4. **38 tracked files are CRLF in your working copy** although `.gitattributes` says `eol=lf` (`git ls-files --eol`: `i/lf w/crlf`). `git status` is clean, so nothing shows it.
   - Where they are: 9 sim/archive CSVs, 4 data/makehuman files, 3 notebooks, 3 sprint1 validation scripts, 3 tests, 2 memos, 2 sim/scripts files, and others.
   - The records hash bytes, so a fresh checkout of the same commit selects every file that reads one of them; that is what first made G-B4's baseline select all 181.
   - It is against rule 8. A plain checkout fixes it; decision 5.
5. **Timing flake.** test_ui_search's cold-build test measured p95 464.3 ms against its 450 ms limit (3 × 150 ms) with 6 files running at once. It passed alone and on the next `--quick`. The tolerance is unchanged (rule 3).
6. **Memo-only selection, the part that is the memos.** 7 traceable files list `docs/memos`: test_state, test_thread_hook and five UI files (address, body, repo, search, thread_api). T11 moves the UI files' real-repo tests into one file. The other UI files that read memos are untraceable and run anyway.

## My mistakes
- **Rule 1's order, T4 and T5:** I wrote the code before the tests.
- **A heredoc dropped backslashes** in T7's test lines. I fixed it with the editor tool before committing, and the T7 message says so.
- **The first G-B6 pair was confounded.** 111 files had no record before the traced run, so the two runs started the files in different orders, and arm independence started late. It showed +18.6% for a +2.7% summed difference and cost about 2 hours.
- **G-B4's setup broke three times before the valid run.**
  - It copied `.git/*` reads into a worktree, where `.git` is a file.
  - It did not copy the `__pycache__` directories, so the recorded listings differed.
  - It did not account for finding 4.

  One started run was aborted; its output is not used. In my first message after the restart I also said G-B4 had started when its setup had already failed.

## Proposed T10 Commands text (for decision 2)
The test lines of CLAUDE.md's Commands section would read as below. The rest of the section is unchanged.

> - Test: `python tools/fy test` (offline). It builds the roadmap and the thread first. It then runs each test file in its own traced pytest process, `testkit.workers()` at a time, longest first, and runs only the files whose recorded inputs changed; the rest are reused.
>   - A no-op still runs the 23 files the tracer cannot follow: about 3 minutes, 171 s at memo 88.
>   - A memo-only commit runs about 40 files in about 5 minutes (memo 88, G-B2).
>   - `python tools/fy test --all` runs every file fresh and rewrites the records. It is the nightly run (`tools/testkit/register-nightly.ps1`), and a session runs it only when a brief asks or a `TRACE HOLE` was reported. It takes about 50 minutes on 6 logical CPUs: 2957 s at memo 88 with 6 workers, 2951 s with 4. T0 measured 3335 s at memo 87 under the old machinery.
>   - `fy test <file>`, `--serial`, `-n` or `--pdb` run one pytest directly, untraced, and write no record. `--rerun-cached` is an alias of `--all`.
> - `python tools/fy test --quick` (CAD, thread, roadmap, UI, envelope registry and conventions files, about 4 minutes: 233 s at memo 88 on 6 logical CPUs) and `python tools/fy test --ui` (the app's and the roadmap viewer's files, about 90 s at memo 79) are kept as conveniences; no rule requires them.
> - State: `python tools/fy state` makes `fy test`'s selection on the records and reports what it reused. `--all` runs every file, and `--no-run` runs nothing. Model checks: `python tools/fy check`.

The bridge-set and `inputs` wording goes.

## Questions for Joe
- Decisions 1 to 5 above.
- `.fy-cache/inputs.json` is left in your clone, unread since T8. Delete it, or leave it?
