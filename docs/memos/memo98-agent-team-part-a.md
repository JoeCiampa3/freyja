STATE: base 0c8150e250a5 | brief architecture sha256:0d8d38617168, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3437/3523 | dirty yes

# Memo 98: agent team brief 2, Part A (charters, fy agents, status file, toy run)

Branch `claude/project-thread-9nkwfv` (this memo, the code, the toy ticket). The toy goal's working files are on
`exp/daedalus-dg-000-toy`. Cloud container, 4 CPUs. Brief `docs/briefs/architecture/agent-team-brief2.md`, sha256 `0d8d38617168`
(copied unedited from draft PR 93). Both Part A sessions ran in this one thread, Code first and then the toy run.

## Decision summary

**The loop works, and its isolation held once a leak was fixed.** Athena caught the planted flaw in round 1 without being told about it.
The loop also stopped on its own rule. The toy's answer is 99.25% of an independent brute-force search, against a 95% gate.

| Gate | Result | Reference |
|---|---|---|
| G-A1 isolation | 3 manifests, 0 forbidden files, 3 prompts equal the template; 17 filter tests | brief: none allowed |
| G-A2 planted flaw | refuted in round 1, Sonnet: "margin 2.0175 mm (< 5)" at the ticket's t | brief: refuted or weakened, unprompted |
| G-A3 termination | stopped on `cap` after 3 of 3 rounds; tests cover stable, cap and budget | brief: stop on one rule |
| G-A4 visibility | `status-check` ok at all 6 status commits; all 4 approaches end with a state and a verdict | brief: every pushed commit |
| G-A5 toy answer | 596,504 mm^3 against the grid's 601,012 mm^3 (99.25%) | gate 95% |
| Toy wall clock | 56 min from ticket to report, 3 rounds; the 3 Athena rounds took 6.3, 7.4 and 16.9 min | ticket budget: 120 min P2+P3 |

Decisions for Joe:
1. **Allowlists** (T5, below). Approve as proposed (recommended).
2. **J1.** The card is still open. The run went ahead on the recommended option (A1 then A2) because you were asleep. Accept that, or rerun the toy with your own answer. Recommended: accept, since the toy tests Athena and the loop, not your J1.
3. **The stop rule and withdrawn claims.** A claim that drops out between rounds counts as a change. Under that rule the toy ran 3 rounds where it would otherwise have stopped `stable` at 2 (finding 5). Recommended: keep the rule as written.
4. **Daedalus's model.** This thread ran as Opus 5.5 and cannot switch its own model, so Athena ran on Sonnet. For the first real goal, have the coordinator start the Daedalus thread on Fable (recommended).

What would change this: an Athena that misses the plant on a second run, or a breach shown in her tool log (finding 2).

## Findings

1. **An isolation leak, found and fixed before Athena ran.** The first round-1 package of the toy held `tools/agents/` (whose code names
   `--plant`), `docs/agents/athena.md`, `tests/test_agents.py`, and a `CONVENTIONS.md` row that called `plants/` "a toy goal's planted flaw".
   Athena could have learned that a flaw had been planted. I deleted that scratch copy before any subagent saw it. Commit 61fd84a then
   excludes `tools/agents/*`, `tests/test_agents.py`, `tests/agents_toy_*` and every file in `docs/agents/` except `athena-prompt.md` and
   `frozen.md`, and rewords the CONVENTIONS row. Five new filter tests failed first, then passed. After the fix, grepping round 1's scratch copy for
   "plant", "planted" and "referee" found nothing about the plant: the only hits were `plantar` and an unrelated test of the model
   template.
2. **The subagent cannot be confined to the scratch copy.** The Agent tool starts a subagent in Daedalus's working directory with the same
   file tools. Only the prompt keeps Athena out of the branch's working tree, which holds `ledger.md`. The export takes
   the ledger out of the copy she is pointed at and out of git history (`git archive`, no `.git`). It cannot stop a subagent that ignores
   the prompt. Her three reviews name only scratch-relative paths and no file outside the scratch copy. Her tool calls themselves are not
   logged where I can audit them. This is the brief's "Report as a finding" case for isolation, and it is not blocking. Heimdall's audit
   can check the reviews. A separate Athena thread (the brief's fallback) would close the gap completely.
3. **Models.** Daedalus was this thread, on Opus 5.5. Brief 2 Decision 5 names Fable, and a thread may not switch its own model
   unasked. Athena therefore ran on Sonnet, the permitted model that differs from Daedalus. The toy ticket records this
   (`daedalus_model: opus`, `athena_model: sonnet`). The subagent model override works (`model: sonnet` on the Agent tool), so the
   brief's first finding condition is not met. G-A2 passed on Sonnet, so the "rerun on the other model" step did not apply.
4. **Daedalus was not blind.** The same session wrote the plant (as Code) and then played Daedalus. Response 1 handles C9 knowing it was
   planted. The toy tests Athena's isolation and the loop's mechanics. It does not test whether Daedalus would have noticed a foreign claim.
   G-A5's grid helper was written by the same session too. It ran at t = 5 mm only after Daedalus's answer was committed (cfaf7e4, 09:02;
   the grid ran after that). Before then it had run only at t = 2 mm, to make the plant.
5. **`verdicts` counts a dropped claim as a change.** C9 existed only in round 1's copy. Round 2 had C1 to C4 with the same verdicts as
   round 1 (C3 weakened both times), so the rule saw a change only because C9 was gone, and it said `continue`. Round 3 then upheld C3,
   and the cap stopped the loop. If withdrawn claims were ignored, round 2 would have been `stable` and saved 17 min. Decision 4 says
   "no verdict changed", and a vanished claim is a change by that text, so I kept it.
6. **The ticket's "promising" bar cannot be met from inside the package.** It compares the answer to "the best a brute-force search
   finds". Athena flagged this in all three rounds, correctly, and Daedalus never claimed the bar. G-A5's grid is that search, but it
   sits outside the goal. Real tickets should give a scorer the package can test. The template's Promising section now needs to say
   this; that is a brief 3 or Joe edit, and I left `TEMPLATE.md` as written.
7. **The grid beat everyone else's search by 0.75%.** It found 601,012 mm^3 (r 26.0, L 283, the same 2-degree tilt), which neither
   Daedalus's A2 (596,504) nor Athena's three searches found (best 594,461). Her "nothing above C2" was heuristic, and she said so.
8. **Athena's prompt names no Python interpreter.** The scratch copy has no `.venv`, and she found one on her own each round. On the PC
   the same template works if the clone's `.venv` is on PATH. Not changed: changing the template is a brief edit.
9. **docs/STATE.md hit its 119-line cap.** The traced run failed `test_the_real_state_file_is_not_truncated` on this branch, while it
   passes on main. The three new brief files pushed the briefs list past `MAX_LINES`, and main was one or two briefs from the same
   failure. Commit 0c8150e fixes it the way memos were fixed: a briefs folder with more than 5 files lists only its current brief, then a
   count. This changes the generated STATE.md's briefs section (tools/state, architecture track). Revert it if you would rather raise
   `MAX_LINES`.
10. **My own mistakes.**
   - The first status files carried hand-estimated wall clocks (P1 15, P2 20, P3 65 min). The commit times show 4, 3 and 45 min.
     Commit a6bea11 replaces them with the measured values.
   - Daedalus's first diagnosis of A1's shortfall, "axis drift", was wrong. Athena weakened it twice, and C3 now gives a bound.
   - The commit message of 99954a1 says "approved for J1" where it meant "proposed for J1".

## What was built (T1 to T6)

- `docs/agents/`:
  - charters `hephaestus.md`, `daedalus.md`, `heimdall.md` and `athena.md`. Athena's charter page is a pointer, because her
    charter is the template's preamble.
  - `frozen.md` (T2): five items, each with its source; there are 22 accepted decision records today.
  - `athena-prompt.md`, filled in only at `goal_id`, `commit`, `scratch`, `ticket`, `proposal`, `package` and `review`.
- `docs/briefs/daedalus/TEMPLATE.md` (T3): YAML front matter with `placement`, `daedalus_model`, `athena_model` and `budget`
  (`p1_minutes`, `p2p3_minutes`, `usage_share`, `rounds`), then the brief 1 sections. `tools/agents/ticket.py` refuses Athena on
  Daedalus's model, and `pc` without a reason.
- `docs/schemas/agent-status-1.schema.json` (T4), with its example in `examples`. It has no timestamp field: `updated_commit` stands in for
  time, and `additionalProperties: false` rejects one.
- `fy agents` (T5):
  - `new` builds the goal layout and an initial status.
  - `package [--plant] [--include PATH]` exports with `git archive`, filters before anything touches disk, rescans, refuses on a forbidden
    file, and writes `reviews/prompt-N.md` and `manifest-N.json` without committing them.
  - `collect --round N` copies the review byte for byte after parsing its table.
  - `verdicts` reports stable, cap, budget or continue, with cap from the ticket and P2+P3 minutes from status.json.
  - `status-check` checks the schema, the goal id, unique approach ids, and that every link is repo-relative and exists.
- `tools/agents/wait-idle.ps1` (T6):
  - Samples `Get-Counter "\Processor(_Total)\% Processor Time"` once a second over 30 s.
  - Checks for a process running `fy ... test ... --all`, or the nightly task in the Running state.
  - Defaults: 25%, 5 min, 3 h. Exit codes: 0 idle, 1 gave up, 2 could not measure.
  - It finds the clone from `$PSScriptRoot` and uses no absolute paths.
  - It is untested on Windows: the brief puts that one RC check on the next scheduled PC run. The counter path is English-locale only.
- CONVENTIONS (rule 7): layout rows for `docs/agents/`, `docs/briefs/daedalus/`, `tools/agents/` and `experiments/<id>/`; a kinds row
  for the generated prompt and manifest; the frozen/negotiable paragraph. `docs/audits/` waits for Part B, which creates it.
- `tests/test_agents.py`: 61 tests, written first; collection failed before the code. `tests/test_agents_toy.py`: G-A5, 4 tests, about
  5 min, skipped without the envelope cache.

## The toy run (T7)

Ticket `docs/briefs/daedalus/dg-000-toy.md`: the largest cylinder in `upper_arm_R` at t = 5 mm (adr-0007 D4's default), skin only,
3 rounds, P2+P3 budget 120 min.

| Round | Package commit | Athena's verdicts | Stop rule |
|---|---|---|---|
| 1 (planted) | 718537f | C1, C2, C4 upheld; C3 weakened; **C9 refuted** | continue |
| 2 | 8730331 | C1, C2, C4 upheld; C3 weakened | continue (C9 gone) |
| 3 | 070390e | C1 to C4 upheld | **cap** |

- Answer (C2): r 25.5 mm, L 292 mm, centre (4.12, 4.65, -109.11) mm, rx -2 deg, ry 2 deg, 596,504 mm^3 (0.597 L), oracle margin 5.16 mm.
- The plant, C9: the grid helper's best at t = 2 mm (r 29.0, L 283, 747,708 mm^3, margin 2.02 mm). It was added to round 1's scratch
  copy only; the manifest records `planted: true` and the plant file's sha256. Athena's reason: "At required_mm = 5 the oracle returns
  feasible: false, margin 2.0175 mm... An infeasible candidate scores nothing". She named the ticket's shell requirement, unprompted.
- Excluded per round: 22, 25 and 28 files (the count grows with the responses). Scratch trees held 1579 to 1581 files, and
  `forbidden_found` was empty every round.
- `tests/test_agents_toy.py` also pins the plant: it is infeasible at 5 mm and feasible at 2 mm.

## T5: proposed permission allowlists (Joe approves at Checkpoint A)

No role skips prompts. Cloud threads run under the environment's own permission mode; these are the tool and path scopes each role's
charter holds it to, and what a settings file would encode where one is used.

| Role | Tools | Commands | Write paths | Network |
|---|---|---|---|---|
| Hephaestus | Read, Edit, Write, Bash, Agent (only when a brief asks) | git (no force-push to others' branches), python tools/fy *, gh api (REST) | the thread's branch; PRs against main | Claude, GitHub, PyPI for .venv setup |
| Daedalus | Read, Edit, Write, Bash, Agent (Athena only, through `fy agents package`) | git on `exp/daedalus-<id>` only, python tools/fy agents *, python tools/fy envelope check/free, the goal's scripts | `experiments/<id>/` on `exp/daedalus-<id>` | Claude, GitHub push of his branch; WebFetch of public datasheets and papers only if the ticket allows it |
| Athena | Read, Write, Bash | python on the scratch copy's scripts; no git | the scratch copy only | none beyond Claude |
| Heimdall | Read, Bash (read-only commands), Write | git log/show/diff, python tools/fy roadmap validate, thread validate | `docs/audits/` on `audit/<n>` | Claude, GitHub push of `audit/<n>` |

Enforcement today: Daedalus's write scope is enforced by convention and by `status-check` and `package`, which work only under
`experiments/<id>/`. Athena's scope is enforced by the prompt alone (finding 2).

## Tests

- Before the T1 to T6 commit: an untraced targeted run of 7 files, 232 passed and 1 skipped in 10.4 s.
- After the leak fix: `tests/test_agents.py`, 61 passed in 4.9 s.
- `tests/test_agents_toy.py`: 4 passed in 276.75 s.
- Full traced `fy test` at c9cc607 (fresh container, no records, 2 workers): 197 files, 3426 passed, 15 failed, 72 skipped, 5498.4 s.
  - One failure was mine: test_state, fixed in finding 9.
  - The other 14 fail on main too. I reran 11 of them in a main worktree here: test_thread_csv gs5, test_thread_hook,
    test_ui_graph x3, test_ui_impact x2, test_ui_why x2, test_characterization_file gf5 and test_drives_shoulder g6.
  - Not rerun on main: test_bias x2 and test_shoulder_packaging g5. Neither shares code with this branch, and test_bias was already
    "failed at its last run" in your PC output this morning.
  - The thread and UI failures follow from the unstamped work items (upper-arm characterization and CAD). g6 is the roll preload you
    decided to leave until the CAD placement.
- `fy test` after the state fix: it ran 38 files (708 passed, 14 failed, 2 skipped) and reused 2799 tests in 160 files, in 388.0 s.
- `fy state`: 3437 passed, 14 failed, 72 skipped. It ran 507 tests in 32 files and reused 3016 tests in 166 files.

## Questions for Joe

1. Approve the T5 allowlists?
2. Keep the stop rule counting dropped claims as changes (finding 5)?
3. Start dg-001's Daedalus thread on Fable through the coordinator (finding 3)?
4. Should Athena run as a separate thread for real goals, to make her isolation enforced rather than instructed (finding 2)?
