STATE: base 5546bd643df1 | brief architecture sha256:0d8d38617168, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3435/3551 | dirty no

# Memo 98b: agent team brief 2, Part B (Agents tab, Heimdall, hand-over)

Branch `claude/agent-team-part-b` (code, prompt, CLAUDE.md, CONVENTIONS, this memo); the audit is on `audit/1`. Hephaestus, run as a
Remote Control session on Joes-Mega-Comp (Ryzen 9 5950X, 32 logical CPUs, 32 GB), in worktrees `..\freyja-partb` and `..\freyja-audit1`.
Joe's checkout was not touched. Brief `docs/briefs/architecture/agent-team-brief2.md`, sha256 `0d8d38617168` (checked).

## Decision summary

**Part B is done and all three gates pass.** The Agents tab shows the real toy goal and the first audit. Heimdall's first audit ran from
the fixed prompt, wrote one file on `audit/1`, and its ranked table parses with no problems. CLAUDE.md and CONVENTIONS now carry the
team.

| Item | Result | Reference |
|---|---|---|
| G-B1 tab renders the toy goal | fixture: 24 API tests and 20 browser checks pass; real `origin/exp/daedalus-dg-000-toy`: 0 problems, phase j2-awaiting-joe, 3 rounds, 4 approaches, 3 findings, every link on the ref; screenshots below | brief: fixture and real branch |
| G-B2 audit on `audit/1` | 1 commit, `git diff --stat origin/main...origin/audit/1`: `docs/audits/audit1-baseline.md`, 55 lines, nothing else; 10 ranked findings, 0 high | brief: ranked, only `docs/audits/` |
| G-B3 hand-over text | T10 paragraph byte-equal to the brief's line 76, right after Tracks; 2 tests fail on main's files and pass on these | brief: verbatim, every row |
| Heimdall run | 4.2 min, 40 tool calls, Sonnet 5.5 | none set |
| `wait-idle.ps1` on the PC | exit 0 at 1.9% CPU (32 s); exit 1 after one check with `-Threshold 0 -LimitHours 0.01` (32 s) | T6: 0 when idle, 1 on giving up |
| `fy test` | 15 red: main's 14 plus `test_testkit`'s probe test, which also fails on main on this PC (finding 1) | prompt: 14 expected |

Decisions for Joe:
1. **Merge `audit/1`.** It changes only `docs/audits/`. Recommended: merge it, so audit 2 has a previous audit to compare against.
2. **Heimdall's cadence.** Recommended: a scheduled cloud task on Sonnet, twice weekly (Monday and Thursday mornings), with
   `docs/agents/heimdall-prompt.md` verbatim as its prompt.
3. **The tracer misses `os.path.isfile` on this PC's Python 3.13** (finding 1). Recommended: a short Hephaestus brief to fix
   `tools/testkit`, and one `fy test --all` on the PC afterwards.
4. **`docs/agents/reports/`**, a row in brief 1's T11, has no row: no brief creates that path. Recommended: drop it from the list.

What would change this: Heimdall missing a rule his prompt states plainly. He already did once (finding 2). If audit 2 does it too, the
parser should enforce the ordering rule instead of trusting the prompt.

## Findings

1. **A new red test on this PC: the tracer does not record `os.path.isfile` as an existence probe.** The test is
   `tests/test_testkit.py::test_the_tracer_records_reads_writes_listings_and_existence_probes`. It fails with a `KeyError` on `data.txt`
   (the `isfile` probe), and it fails the same way untraced in main's own checkout, so it is not this branch's. The venv's Python is
   3.13.17. On Windows, `os.path.isfile` has been a native call since Python 3.12, so a tracer that hooks `os.stat` never sees it. I
   infer that cause from the symptom and have not traced it.
   - Consequence: a test whose outcome depends on `os.path.isfile(x)` will be reused when `x` appears or disappears. That is a trace hole
     by CONVENTIONS section 7.
   - I did not fix it: it is outside Part B, and `tools/testkit` is in every record's base key. Owner: a Hephaestus brief.
2. **Heimdall broke one stated rule: rank 8 is out of order.** The prompt says sort by criterion first. His rank 8 (criterion 1, low)
   sits after ranks 5 to 7 (criterion 3). Everything else follows the format: 6 columns, ranks 1 to 10, criteria and severities and
   owners from the fixed sets. `parse_audit` checks only what makes the table readable, not the ordering, so the tab shows it as written.
   I did not edit the audit; it is Heimdall's.
3. **Heimdall's rank 5 is machine-dependent, not drift.** It says CLAUDE.md's "3 files" disagree with STATE.md's "5 files" untraceable.
   main's STATE.md was written in the cloud, where the browser tests are untraceable. On this PC, `fy state` reports 3: test_roadmap_refs_query,
   test_testkit_untraceable and test_thread_validate. CLAUDE.md is right for the PC and STATE.md for the cloud. The fix is a
   wording one: name the machine in CLAUDE.md. That is Joe's text.
4. **`git for-each-ref` is not in the tracer's list of git subcommands.** By CONVENTIONS section 7, a test that runs it in the repo is
   untraceable. The tab lists refs with `for-each-ref`, as the prompt asked. The real-branch G-B1 test therefore uses `goal_doc` and
   `show_doc` only, which run `log`, `show` and `rev-parse`; the fixture tests run `for-each-ref` in repos the test makes, which the tracer
   ignores. All three new test files stay traceable. Adding `for-each-ref` to `deps.GIT_HEAD` would be correct, since `show-ref` already
   keys every ref, but it changes the base key, so I left it.
5. **Heimdall's prompt could not be byte-checked after the run.** I passed the file's text with `Checkout path:
   C:\Users\<user>\Documents\code\freyja-audit1` appended. The subagent's transcript file holds 0 lines here, so I cannot show that the prompt
   he received equals the file. The audit header names the prompt file and the model (Sonnet 5.5). In the cloud task the prompt is
   the task's fixed text, so this gap is specific to the hand run.
6. **The audit checkout has no `.venv`.** Heimdall ran `fy roadmap validate` and `fy thread validate` with `../freyja/.venv`, outside his
   checkout, and said so. The cloud task needs its own environment setup (`pip install -r requirements.txt`) before those two commands.

## G-B1: the Agents tab

- **The route.** The brief says a page "at `/agents/`". The app is a hash-routed single page, so I read that as the app's agents route:
  - pages `#/agents` (the list), `#/agents/<goal id>` and `#/agents/file?ref=&path=`;
  - a nav entry, Agents, after Files;
  - read-only API routes `/api/ui/agents`, `/api/ui/agents/goal?id=` and `/api/ui/agents/show?ref=&path=` (`tools/ui/agentsview.py`).
- **The data.**
  - The list comes from `git for-each-ref` over `refs/remotes/origin/exp/daedalus-*` and `refs/remotes/origin/audit/*`.
  - Files are read with `git show <ref>:<path>`, and links are checked with `git rev-parse --verify <ref>:<path>`.
  - Age is the ref's committer date.
  - `agentsview._git` refuses any subcommand outside for-each-ref, show, rev-parse, log and rev-list.
- **The status check.** `tools/agents/status.check` is split so that `status.problems_of(dict, goal, exists)` is the shared check. The
  tab and `fy agents status-check` give identical problems; a test asserts it. A status that fails is rendered, with the problems in a
  banner and missing links marked.
- **Links at a ref.** The file view reads the working tree only, so links open `#/agents/file`, which renders Markdown through the app's
  renderer and pretty-prints JSON. `tools/ui` still imports neither mujoco nor adsk; a test checks `agentsview.py` and `server.py`.
- **Audits.** For each `audit/*` ref, the newest `docs/audits/audit<N>-*.md` by N, its top ten rows, the total, the format problems, and
  whether `origin/main` already contains it (open or merged).
- **`fy agents fetch`** runs `git fetch origin` with the two refspecs only and prints new, updated (old..new) or unchanged for each ref.
  A test shows it fetches neither main nor an unrelated branch.
- **No fetch.** The app test pushes to origin after the clone, then calls all three routes. `.git/FETCH_HEAD` is unchanged, and the new
  commit and branch stay unseen.
- **The real app**, served from this worktree (`fy ui --port 8799`), with screenshots from headless Edge:
  - ![The Agents list](memo98b-assets/agents-list.png)
  - ![The toy goal](memo98b-assets/agents-goal-dg-000-toy.png)
  - The first list screenshot showed raw backticks in the audit's cells. Commit 6f37766 renders them as code; the screenshot above was
    taken after it.

## G-B2: the first audit (`audit/1`, commit 303a52c, base `2cf91696686a`)

The ranked list, as written by Heimdall, with owners:

| Rank | Crit. | Location | Finding | Sev. | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `data/envelope/corridor_result.json`, `hip_registration.json`, `reservations_result.json`, `trunk_offsets.json` | `generated_by` but no `inputs` key (CONVENTIONS 4) | medium | Hephaestus brief |
| 2 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | one or both banner keys missing | medium | Hephaestus brief |
| 3 | 2 | `roadmap/nodes/rm.v1-thread-viewer-*.md` | 13 `done-out-of-order` warnings behind `rm.v1-upper-arm-characterized` | medium | Joe |
| 4 | 2 | `CONVENTIONS.md:35` | the `bench/` row names a directory that does not exist | low | no action |
| 5 | 3 | `CLAUDE.md:17` | "3 files" against STATE.md's 5 untraceable (finding 3: depends on the machine) | medium | Hephaestus brief |
| 6 | 3 | `sim/benchmarks/walk_reference.json` | stale against snapshot a5b1487ee863; its check SKIPs | medium | Joe |
| 7 | 3 | `CLAUDE.md:19` | full-run figure 2951 s (memo 88) against memo 92's 3204.5 s | low | Hephaestus brief |
| 8 | 1 | `data/envelope/reference_densities.json` | its note says edition and page are blank; they hold 5 and 71 | low | Hephaestus brief |
| 9 | 5 | 7 scripts, e.g. `tools/run_viewer.py`, `analysis/diag_arm_anchors_b.py` | named nowhere outside memos and briefs | low | Joe |
| 10 | 5 | `analysis/arm_speed_sources.py:39` | its own `DEG` beside `tools/cad/units.py`'s `RAD_PER_DEG` | low | Hephaestus brief |

- The audit header says `Nightly log: absent`. "Not reached" lists criterion 4, and states that no build was run and that provenance in
  decisions and records was only sampled.
- No finding was acted on. Line numbers in CLAUDE.md refer to main's copy; T10 inserts two lines above them on this branch.

## G-B3: CLAUDE.md and CONVENTIONS (commit 5546bd6)

- **CLAUDE.md.** The T10 paragraph sits right after Tracks. `cmp` against the brief's line 76, with `> ` stripped, is equal. Nothing else
  changed: brief 1's T9 paragraph was never added, and the Current brief lines are unchanged.
- **CONVENTIONS rows**, checked by `tests/test_agents.py::test_g_b3_conventions_carries_every_agent_row`:

| Row | Where |
|---|---|
| `docs/agents/` | Part A |
| `docs/briefs/daedalus/` | Part A |
| `tools/agents/` | Part A; `fy agents fetch` added here |
| `experiments/<id>/` with `status.json` | Part A |
| `docs/audits/` | new: authored by Heimdall on `audit/<n>`, its prompt, Joe merges |
| the Agents tab | added to the `tools/ui/` row |
| `.fy-cache/agents/` | dropped by brief 2 |
| `docs/agents/reports/` | not added (decision 4) |

The frozen/negotiable paragraph is from Part A.

## T9: Heimdall's prompt and the proposed cadence

`docs/agents/heimdall-prompt.md` is a preamble, then the prompt. The prompt covers:
- **Where to work.** A given path, or, for the scheduled task, a new `audit/<n>`. `<n>` is one past the largest N among main's audit
  files and origin's audit branches.
- **What to read first,** including the previous audit.
- **Inputs.** Read-only commands; of the fy commands, only the two validators. It states that criterion 4 cannot be reached until a
  nightly summary is pushed.
- **The five criteria,** in the charter's order, with the places to look for each.
- **What a finding needs:** location, evidence, severity and owner, each from a fixed set where one applies.
- **The ranking rule.**
- **The audit file's layout,** with the `## Ranked findings` table that `parse_audit` reads.
- **The finish.** It checks its own write scope, commits the one file, and refuses to push if the diff names anything outside
  `docs/audits/`.

A test parses the prompt's own example table and checks the criterion 4 sentence.

Proposed cadence. Twice weekly, Monday and Thursday at 07:00 Eastern, as a recurring scheduled cloud task on Sonnet:
- The task's prompt is the file's prompt section verbatim, with no path appended.
- Its environment needs `pip install -r requirements.txt` before the validators (finding 6).

The run is cheap: 4.2 min wall clock and 40 tool calls for the baseline. Weekly would suffice once the findings stabilise. Twice
weekly is the brief's starting point and gives Joe a fresh list before each planning cycle. I did not create the task.

## The PC idle gate (T6's RC check)

Run from `..\freyja-partb` while nothing heavy ran. A `fy ui` server was idle in the background.

```
> powershell -NoProfile -ExecutionPolicy Bypass -File tools\agents\wait-idle.ps1
wait-idle (freyja-partb): idle: CPU 1.9% over 30 s (threshold 25%), fy test --all not running
exit 0 after 32 s

> powershell -NoProfile -ExecutionPolicy Bypass -File tools\agents\wait-idle.ps1 -Threshold 0 -LimitHours 0.01
wait-idle (freyja-partb): busy (CPU 1.6% over 30 s is above 0%); gave up after 0.01 h
exit 1 after 32 s
```

`Get-Counter` worked with the English counter path on this PC. The second run gave up after one check, because 0.01 h (36 s) is less
than one 5-minute sleep.

## Tests and timing

The worktree's records were copied from the main clone's `.fy-cache/`. All runs used 20 workers
(`PYTEST_XDIST_AUTO_NUM_WORKERS=20`); the default on this PC is 12 (`MAX_WORKERS`).

| Run | Files run | Passed | Failed | Reused | Time |
|---|---|---|---|---|---|
| T8 | all 199 | 3432 | 15 | 0 (records' PATH key differed) | 626.3 s |
| T9 | 36 | 684 | 15 | 2846 tests in 163 files | 203.1 s |
| T8 follow-up | 40 | 722 | 15 | 2808 tests in 159 files | 185.0 s |
| T10 | 34 | 674 | 15 | 2858 tests in 165 files | 184.8 s |
| `fy state` (final, memo staged) | 32 | 3435 in total | 15 | 2949 tests in 167 files | |

- At T8, every file reran because I called the venv's python directly, so the PATH key differed from the main clone's records.
- 101 skipped against the cloud's 72: this worktree has no envelope cache, which Part B does not need.
- The 15 failures are main's 14 listed in the prompt plus finding 1.
- The 199-file run took 626 s at 20 workers. CLAUDE.md quotes about 50 min for `fy test --all` on the old 6-CPU machine. This run was
  not `--all`: it skipped the build-twice tests and rewrote no records. So I did not change CLAUDE.md's figures. The nightly on this PC
  will measure `--all`.

Wall clock: 12:44 to about 13:35 EST, about 51 min, including the 4.2 min audit and about 20 min of `fy test` runs.

## My mistakes

- **Two multi-line edits by shell heredoc,** against CLAUDE.md rule 1: the `fy agents fetch` insertion in `tools/agents/cli.py` and the
  list updates in `tests/test_ui_static.py`. Both applied, as `grep` and `git diff` confirmed before commit. All later edits used the
  editor.
- **A `<rev>:<path>^{blob}` peel** in `show_doc`. Git reads everything after the colon as the path, so every show answered 404. The
  real-branch test caught it before commit; the fix peels the resolved object id.
- **The page test assumed the models' key order.** The server sorts JSON keys. The page now orders roles Daedalus, then Athena.
- **The first `fy test` reused nothing** because of how I invoked Python. It cost about 10 min, not a wrong result.

## Questions for Joe

1. Merge `audit/1`? It touches only `docs/audits/audit1-baseline.md`.
2. Create Heimdall's scheduled task at the proposed cadence (Monday and Thursday, Sonnet, the prompt verbatim)?
3. Brief a fix for the tracer's `os.path.isfile` probe on Python 3.13 (finding 1), and add `for-each-ref` to the traced git subcommands
   in the same change (finding 4)?
4. Drop `docs/agents/reports/` from the CONVENTIONS rows (decision 4)?
5. Make `parse_audit` report criteria out of order as a format problem (finding 2), or keep the parser to what makes the table readable?
6. Still open from Checkpoint A, not decided here: Athena as a separate thread.
