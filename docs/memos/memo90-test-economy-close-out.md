STATE: base e708b6e2fe3f | brief architecture sha256:686e416885e1, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests not run | dirty yes

The suite result is pending tonight's `fy test --all`, which rewrites every record under the new keys (AC0). Dirty: this memo, untracked when `fy state --no-run` ran, CLAUDE.md's figures and `docs/STATE.md`, all committed with it.

# Memo 90: test economy brief 1, Amendment 3, close-out

## Decision summary

Amendment 3 landed in full: AC1 to AC4, and AC5 for 6 of the 8 runrecord files. The brief is closed. Everything below is projected
from the records with memo 89's replay script, not measured; the next session measures it on the nightly's records.

What it means for Freyja: an idle `fy test` should now cost seconds, not minutes. A memo commit still costs about 2.5 minutes, nearly all
of it the UI files that read every memo (follow-up 1, the thread-viewer track).

| Number | Now (projected) | Reference |
|---|---|---|
| Files the tracer cannot follow | 3 | memo 89: 13 claimed, 24 in fact (finding 1) |
| No-op `fy test` | 3 files, 12 s wall at 4 workers | memo 89: 13 files, 133 s; G-C1b ≤ 3 files, ≤ 60 s |
| Memo-only commit | 26 files, 151 s wall | memo 89: 37 files, 345 s; G-C1 ≤ 5 files, ≤ 60 s |
| Replay of 30 commits, median | 15.3 % of the suite | memo 89: 22.2 %; G-C2 ≤ 20 % |
| Replay, worst | 100 % (8 commits; 86.4 % if added paths do not count, finding 2) | memo 89: 100 % |
| Test time this session | about 2120 s | AC0 cap: 2700 s |

Decisions for Joe (none blocks anything):
1. test_gate and test_snapshot still run git on every commit, through pre_processor's own `git log`, not runrecord (finding 3).
   Together they take 10.5 s at T0. Recommend leaving them; if a later brief wants them, a test-only monkeypatch of
   `pre_processor.pre_processor_commit` would change no assertion.
2. Deleting or renaming any test file selects every file (finding 2). Recommend recording it and doing nothing: such commits are rare.

What would change the conclusion: a `TRACE HOLE` in tonight's log, or a measured no-op above about 60 s.

## Findings

1. **Memo 89 was wrong about the PowerShell entries, and the mistake was mine.**
   - On Windows, subprocess joins an argv with `list2cmdline` before the audit event. The tracer's `split_windows` did not undo that
     escaping, so no allow-list entry with a quote in its arguments could match.
   - That is every PowerShell entry: ui-profile-processes and dump-dom-inline-page. Neither admitted a child after AB4.
   - Memo 89's table and G-C1b counted the 10 app_page UI files and test_landmark_picker as admitted. In fact they stayed untraceable
     for "child process: powershell". Memo 89's 13-file floor was 24 files (the 13, the 10 app_page files and test_landmark_picker), and its 133 s understated.
   - I found it in AC1, when the records still showed the PowerShell reason. Fixed in 8d11a7c with a round-trip test (red 3, then
     green).
2. **Pytest's collection probes every entry of tests/.**
   - Each record holds about 520 probes of `tests/test_*` paths, and of junk paths such as `tests/README.md/pyvenv.cfg`. These come
     from pytest's virtual-environment check on each entry it meets.
   - Deleting or renaming a test file therefore changes a probe in every record, and every file runs. That is correct by the rules,
     and rare.
   - Adding a test file selects nothing extra in practice: a record made before the file existed holds no probe of it.
   - The replay cannot tell those cases apart, because it applies records made after each commit. Its 8 commits at 100 % are 8 commits
     that add a test file.
   - Counting probes only on deleted paths, the worst commit is 86.4 % (shoulder code commits that add analysis modules) and the median
     is unchanged at 15.3 %. The true worst is between those two.
3. **AC5 covers 6 of the 8 files.**
   - test_bias, test_gait, test_scenario_tilt, test_scenarios, test_simrun and test_sweep reach git only through
     `runrecord.git_state(repo)`. A module-scoped autouse fixture in the new `tests/runrecord_help.py` points `runrecord.REPO` at a
     one-commit repository in a temporary directory. Module scope is needed because test_bias and test_scenarios simulate in
     `setUpClass`.
   - No assertion changed. test_simrun's 40-hex regex holds for the fixture's commit; test_sweep checks only that the keys exist.
   - After the run, the six records hold no git key and no temporary path.
   - test_gate and test_snapshot run `git log -1 --format=%H -- pre_processor.py` in sim/scripts, from
     `pre_processor.pre_processor_commit`. Runrecord's repo root does not reach that call, so AC5's mechanism does not apply. I made no
     change there.

## What landed

| Commit | Item | What |
|---|---|---|
| 8d11a7c | AC1 | run_page, the viewer harness behind dump_dom, and test_roadmap_viewer_ui's page inline d3, marked, logic.js and app.js. ui-browser covers all 17 browser files; dump-dom-inline-page covers the 3 dump_dom files. Plus the split_windows fix (finding 1). |
| 2a37699 | AC2 | PATH is keyed by `shutil.which` of `deps.PATH_EXES` (git, python, 6 browser names, powershell, taskkill, cmd, fyedit). |
| 2b3a594 | AC3 | A listing by `importlib.metadata` is the record's `metadata` field, keyed by its `.dist-info`, `.egg-info` and `.pth` names only. |
| d8465c7 | AC4 | `check-ignore` is keyed by the paths it names, their index entries, each `.gitignore` from the top down to the path, `info/exclude` and `core.excludesFile` (else the XDG `git/ignore`); with `--stdin` it stays unkeyed. `rev-list` is keyed like `log`. |
| e708b6e | AC5 | The six run-summary files stamp from a fixture repo (finding 3). |

CONVENTIONS section 7 changed with AC2, AC3 and AC4 (rule 7). Every commit ran the waiver set, all green:
- the builds;
- `--quick`'s files, test_testkit, test_fy, test_state and test_testkit_untraceable;
- the changed test files.

The sets were 73 to 79 files, 298 to 396 s.

The untraceable files are now test_roadmap_refs_query (cmd, fyedit), test_thread_validate (a `-I` child) and test_testkit_untraceable
(on purpose).

## The projections

Script: `.fy-cache/test-economy-c/replay_ac6.py`, a copy of memo 89's `replay.py`. It reads records only and runs no tests. The changes:
- The floor is what the AC records leave untraceable: the 3 files above.
- **Which record each file uses.** A file's current record is used where it is in the AC3 format. That holds for 79 of 182 files, the
  ones this session's runs refreshed. The rest use Part B's records, minus their listings of sys.path directories, which AC3 turns into
  metadata keys. That is an approximation I chose:
  - "upper" drops only the root and the shim;
  - "lower" also drops tools, tests, analysis, sim/scripts, checks and tools/fy.
  
  The no-op and memo projections are identical under both, because a memo adds no file to a sys.path directory. The figures above are
  "upper".
- **Git classes.** check-ignore selects when a `.gitignore` on its path changes, and rev-list is "always". The six AC5 files have no
  git key. An old-format record that ran git is still "always": that is test_gate and test_snapshot.
- **Metadata keys** select on an added or deleted `.dist-info`, `.egg-info` or `.pth`.

**No-op: 3 files, 20 s summed, 12 s wall at 4 workers.** T0's per-file seconds exclude process start and the roadmap and thread builds,
which `fy test` runs first. The measured figure will be higher by those, probably 20 to 40 s; that is an estimate, not a measurement.

**Memo-only commit: 26 files, 596 s summed, 151 s wall.** All 7 memo commits in the window give 26:
- the 3 untraceable files;
- the 19 UI files that read the memos (follow-up 1), the longest being test_ui_graph;
- test_state and test_thread_hook, through their reads or git;
- test_gate and test_snapshot, through git.

G-C1's 5 files are out of reach without follow-up 1.

The per-commit lines are in `.fy-cache/test-economy-c/replay_ac6-upper.out`, `-lower.out` and `-deletions.out`.

## Test time

The ledger (`.fy-cache/test-economy-c/ledger.tsv`) has 2101 s for this session:
- AC1: 644 s (the waiver twice: before and after the split fix);
- AC2: 310 s;
- AC3: 378 s;
- AC4: 362 s;
- AC5: 407 s.

About 20 s more went on unlogged `-k` runs of single tests: red runs and the AC4 debugging. The total is about 2120 s of 2700. There
were no full runs.

## My mistakes

- Memo 89's PowerShell claim (finding 1).
- **AC4's first test had a bug.** `(home / "ex").write_text(...) or git(...)` never ran the `git config`, because `write_text` returns a
  count. I took it for a key failure until a direct probe of the key showed the key was right. It cost about 2 minutes.
- **AC5's fixture was function-scoped at first.** That would have left the `setUpClass` runs on the real repo. I caught it from the T0
  setup times before running.
- **Python heredocs for one-line edits to tracked files.** I applied single-line replacements with a Python heredoc: CONVENTIONS.md in
  AC4 and the six import lines in AC5. Each asserted that its target occurred exactly once, and I read `git diff --stat` before staging.
  Rule 1 asks for the editor tool for multi-line edits. These were single lines, but the editor tool would have been the safer habit.

## Follow-ups (record only; not acted on)

1. The UI files that read every memo through the real repo (memo 89 finding 2): narrow what `App` reads on a start that does not ask
   for memos. Thread-viewer track. This is 19 of the memo-only commit's 26 files.
2. T13 and T14, with AA1's ruling on arm independence.
3. test_gait_extract's ENVELOPE.md comparison could use an attestation if `fy runs envelope` ever writes one.
4. New here: test_gate and test_snapshot through `pre_processor_commit` (finding 3), and pytest's probes of tests/ entries (finding 2).

## After the nightly (next session)

1. Read `.fy-cache/nightly.log` and report any failure or `TRACE HOLE`.
2. Measure one no-op `fy test` and one staged probe memo, as memo 88 did.
3. Replace CLAUDE.md's projected figures with the measured ones, in one commit with the numbers in its message.
