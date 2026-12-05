# Agent team brief 1 (for Claude Code): Hephaestus, Daedalus, Athena and Heimdall

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `docs/briefs/experiments/hip-packing-search-brief.md` (the first autonomous experiment, and the pattern this brief generalises) and, if any `exp/hippack-*` branch exists, the memos under `experiments/hip-packing/memos/` on it. Then `docs/briefs/architecture/test-economy-brief1.md`, because this brief runs on the test rules it sets.

This brief belongs to the Architecture track. It was written 2026-12-04 from a chat design session in which Joe made every decision listed under "Decisions this brief makes". It has two parts with a checkpoint each. Tags: Delegate throughout. End each session with a few lines for Joe (the `CLAUDE.md` rule 6 decision summary, kept short); the full memo is for the next Code session.

## Purpose

Joe is moving to one Claude Max account for the five-week Christmas break (from the week of 2026-12-07) to expand Delegate work. He does not want more Self or Pair work. The gain is measured in roadmap milestones, not commits or lines of code. Joe's attention is the scarce resource, so every lane below is shaped to return fewer, better decisions to him.

Four standing roles, each a Claude Code session with a written charter:

- **Hephaestus**, the builder. Today's Claude Code role: executes briefs on `main`, owns integration, and has priority on the primary machine.
- **Daedalus**, the researcher. Takes a goal, explores approaches on his own, comes back once with a pruned list, then executes the approved approaches over long unattended runs. Returns a solid result: what worked, what failed, what looked promising, the cost of any soft decision he crossed, and only a few big-picture questions.
- **Athena**, the referee. Reviews Daedalus's results in a separate session, with a different model and a deliberately narrow context. Tries to break each claim, reproduces results in a scratch copy, and sends findings back. The two loop automatically until each line of work is promising or disproven, or until a cap ends the loop.
- **Heimdall**, the repo auditor. Read-only. Runs after the nightly `fy test --all` and files findings. He never refactors: a refactor he recommends becomes a Hephaestus brief.

There is no automated lead. Joe and the chat session are the lead: they write goal tickets and briefs into the repo and read reports out of it, as today. Revisit only if dispatch, not review, turns out to cost Joe more (Follow-ups).

Part A builds the charters, the driver that runs the Daedalus–Athena loop, the goal ticket format, usage logging and the guards. It proves them on a toy goal with a planted flaw. Part B runs Heimdall's first audit and hands over to the first real Daedalus goal. That goal's ticket is written by Joe in chat and is a prerequisite here, not part of this brief.

## What this brief does not do

- It changes no analysis, data file, decision record, thread record, roadmap node or the sheet. It changes `CLAUDE.md` only with the exact text given in T9.
- It adds no Python dependency. The driver calls the installed `claude` CLI as a subprocess. If a role needs a dependency, that is a stop-and-ask.
- It does not dispatch work across machines. Each lane runs on the machine Joe starts it on, under the placement rule in T6. A job queue spanning machines is a follow-up.
- It does not set Claude Code to skip permission prompts, in any mode, for any role. Permission settings are proposed in Part A and approved by Joe at Checkpoint A.

## Decisions this brief makes (Joe approves them by committing it)

1. **Roles and names.** Hephaestus (builder), Daedalus (researcher), Athena (referee), Heimdall (repo auditor). No lead agent.
2. **Daedalus's phases.** Intake, then explore and prune on his own (P1), then a single Joe checkpoint (J1), then execution (P2), the referee loop (P3) and the final report (P4), then a Joe decision (J2). Between J1 and J2, Daedalus does not stop to ask. A big-picture question met mid-run (for example, roll moving into the thorax with pitch) does not stop the run. The branch that needs it continues and the trade-off goes in the report's cost section.
3. **Frozen and negotiable.** Every goal ticket carries two lists. Frozen items are walls: a candidate that crosses one is excluded and recorded as excluded, never traded. Negotiable items may be crossed, and every crossing is costed in the report. The standing frozen list is in T2. A goal ticket may add to it but never remove from it.
4. **Athena's independence.** Athena reads the goal ticket as Joe approved it, the J1-approved proposal and the result package Daedalus submits. She never reads Daedalus's working notes, transcript or session logs. She may rerun any script in the package in a scratch checkout of the reviewed commit, and never edits Daedalus's branch. She judges every result against the gate text as written in the goal ticket, not as Daedalus restates it.
5. **Loop termination.** The referee loop ends on the first of: a round in which no claim changes verdict; the round cap (default 4); or the goal's budget. Then it goes to Joe.
6. **Models.** Daedalus runs on Fable, P1 planning above all. Athena runs on a different model from Daedalus: Opus by default, Sonnet acceptable. Hephaestus keeps today's default. Heimdall runs on Sonnet [design: nightly, read-only, cost-sensitive; Joe may change it]. If a named model is unavailable to the installed CLI, the role falls back to Opus and every report from that run says so.
7. **Promotion.** Nothing Daedalus builds merges to `main`. A promising tool reaches `main` only through a Hephaestus integration brief that Joe approves. Integration ports Daedalus's working code and brings it to the repo's standards. It does not rebuild it from scratch, and it is not a plain merge.
8. **Placement.** One machine per lane for now. Hephaestus has priority on the primary. Daedalus and Athena default to the secondary and may run on the primary only while no Hephaestus session holds the primary lock (T6).
9. **Budget trial.** For the first 14 days after the first real Daedalus goal starts, Daedalus plus Athena may use 30 to 50% of the account's usage. Each goal carries its own cap. At day 14 a usage-and-value report (T7) goes to Joe, who reallocates.
10. **What counts as value.** A Daedalus result counts if it changed a design decision or closed a roadmap leaf, or if Joe adopted an idea from it into the plan (a roadmap node or otherwise). A promising-looking report that changes nothing does not count. Adoption is Joe's act, never Daedalus's claim.
11. **First real goal.** Automated actuator placement in the upper-arm envelope (the elbow drive and anything else housed in the upper arm). It serves the break's physical upper-arm part (`rm.v1-upper-arm-designed`, `rm.v1-elbow-actuator-selected`). Its ticket is written by Joe in chat.

## Ground rules

`CONVENTIONS.md` and `CLAUDE.md` apply, test rules included as the test economy brief has left them. Under them, a commit touching only `docs/agents/`, `docs/briefs/` or `docs/memos/` runs no tests.

No new dependencies. Stage by explicit path and read `git diff --cached --stat` before each commit. Use the editor tool for multi-line edits, not a heredoc. Verify every `claude` CLI flag the driver uses against `claude --help` on the installed version, and record the version and the flags in the memo. Do not rely on a flag from memory.

## Stop and ask before

- Any permission setting that lets a role act without prompts beyond the allowlist T5 proposes, or any use of a permission-skipping mode.
- Giving any role network access beyond what Claude Code itself needs. Exception: Daedalus may fetch public datasheets and papers for citation, if T5's allowlist includes web fetch and Joe approves it at Checkpoint A.
- Letting any role other than Hephaestus write to `main`, or any role push to a remote.
- Changing the standing frozen list (T2) or a goal ticket's gate text.
- Adding a dependency, including a notification library.

## Report as a finding, and stop if it blocks a task

- Athena receiving any file from Daedalus's notes or logs (an isolation breach).
- A role writing outside its write scope (T5).
- A loop that does not terminate under the T4 rules in the toy run.
- Usage that the installed CLI does not report in a form the driver can log. Fall back to wall clock and turn counts, and say so.

## Tasks

### Part A: charters, driver and guards (Checkpoint A)

**T1. Charters.** Write one charter per role in `docs/agents/<name>.md` (`hephaestus.md`, `daedalus.md`, `athena.md`, `heimdall.md`), each under about 120 lines. Each states the role's purpose, inputs, outputs, write scope, model, stop rules, and the register (`CLAUDE.md` rule 9). Specific content:

- **Daedalus.** Freedom over *how*, none over *what*: he works the goal in the ticket and nothing else. In P1 he generates candidate approaches broadly, crosses out the least likely by back-of-envelope reasoning with the numbers shown, and writes `proposal.md` (T3) with each surviving approach's idea, expected scorer behaviour, kill criterion and estimated cost. In P2 he executes the approved approaches in the order Joe set, keeps a running `ledger.md` of attempts, and for each approach records verdict, evidence and cost. Ideas he spots outside the goal go in an `ideas.md` backlog, one paragraph each, and are never pursued. He never loosens a gate, restates a gate in weaker terms, or swaps in an easier problem. If the ticket's problem cannot be scored as written, that is a finding in the report. Source discipline is as `CONVENTIONS.md` sets it: every number cited or tagged `[design]` or `unsourced`.
- **Athena.** Adversarial by default. For each claim in the result package she gives a verdict of upheld, weakened, refuted or untested, with the reason and the check she ran. Standard checks: does the experiment test the gate as written; is any validation circular; is the baseline fair; does a reproduction in the scratch copy give the same numbers; are frozen items respected; is every crossed negotiable item costed; are sources cited. She does not propose designs. She may name the check that would settle an open question. Taste and style are not her business.
- **Heimdall.** Read-only. Audit criteria, in priority order: (1) provenance, meaning numbers in `data/`, `thread/`, `decisions/` and `analysis/` outputs without a cited origin or an honest tag; (2) violations of `CONVENTIONS.md`; (3) drift between generated files and their generators, and between `CLAUDE.md`'s timing figures and the latest measurements; (4) test-time regressions from the nightly run; (5) unreferenced tools, modules and scripts, and duplicated logic. Each finding has a location, evidence, severity and a suggested owner (a Hephaestus brief, Joe, or no action). He writes nothing outside `docs/audits/`.
- **Hephaestus.** Today's rules unchanged, plus the integration duty from Decision 7. He holds the primary lock (T6) while running.

**T2. The standing frozen list.** Put it in `docs/agents/frozen.md` as the single source the goal tickets reference. Contents, each with its source:

- the body envelope: the committed MakeHuman sculpt as the skin, with adr-0007's shell rules (D4 t, D5 union at joints);
- the aesthetic invariants (slim legs, the specified pelvic dimensions, 0.68 WHR) as `docs/OVERVIEW.md` or the sheet states them;
- every decision record whose status is accepted;
- the sheet and `local_config.json` (never touched);
- the model's joint limits as read from `sim/models/freyja.xml`.

Anything not listed is negotiable unless a ticket freezes it. If OVERVIEW and the sheet disagree on an invariant, that is a finding for Joe. Do not pick one.

**T3. The goal ticket and the files a goal produces.** Write `docs/briefs/daedalus/TEMPLATE.md` with these fields:

- **id** (`dg-NNN-<slug>`);
- **objective**, in one paragraph;
- **scorer**: how a candidate is scored, or "Daedalus proposes one in P1" (then J1 approves it);
- **promising** and **disproven** thresholds, both numeric where possible;
- **frozen**: a reference to `frozen.md` plus any additions;
- **negotiable**: the soft decisions Daedalus may cross, each with how a crossing is costed;
- **budget**: a P1 wall-clock cap, a P2–P3 wall-clock cap, a usage cap as a share of the week, and the Athena round cap;
- **machine**;
- **inputs**: the files and records to read first;
- **out of scope**.

A goal's working files live on its branch `exp/daedalus-<id>`, in worktree `../freyja-daedalus-<id>`, under `experiments/<id>/`:

- `proposal.md`: P1 output. One section per approach, and a `## Joe` block at the end in which Joe marks each approach `approve`, `prune` or `modify: <text>`, and sets the order.
- `ledger.md`: Daedalus's attempt log. Athena never reads it.
- `package/`: what Athena reviews. A results summary, the claims as a numbered list, scripts with a single entry point each, data and figures.
- `reviews/review-N.md`: Athena's per-round reviews.
- `responses/response-N.md`: Daedalus's per-round answers.
- `report.md`: the P4 final report (T4).
- `ideas.md`.

Tests and memos for a goal follow the hip-packing brief's experiment boundary: tests under `experiments/<id>/tests/` only, no `fy test` and no `fy state` on the branch, and memos under `experiments/<id>/memos/`.

**T4. The driver.** Add `tools/agents/` and a `fy agents` command group:

- `fy agents start <goal-id>`: creates the worktree and branch from `main`, then runs P1 as a Daedalus session with the ticket and charter as its prompt.
- `fy agents resume <goal-id>`: continues after J1 once the `## Joe` block in `proposal.md` is filled, rejecting a block that is incomplete or unparseable.
- `fy agents status`: every goal's phase, round, usage and wall clock so far, and what it is waiting for.
- `fy agents audit`: runs Heimdall.

The loop for P2 to P4:

1. Daedalus executes the approved approaches and writes `package/`.
2. The driver commits the branch and starts Athena in a fresh session. Her working directory is a scratch detached checkout of that commit with `ledger.md`, `responses/` and Daedalus's logs removed. Her prompt is her charter, the goal ticket, the J1 block and the package path.
3. Athena writes `review-N.md` to the driver's staging area. The driver copies it onto the branch.
4. Daedalus answers in `response-N.md`, reruns or extends the work as needed, and updates `package/`.
5. Steps 2 to 4 repeat until a termination rule from Decision 5 fires. "No claim changes verdict" is computed from the verdict tables of the last two reviews.
6. Daedalus writes `report.md`. The driver marks the goal `awaiting-joe`.

The report's form: a decision summary of about 12 lines; the results ranked; what failed and why; what looked promising and the next check; a cost section with one entry per negotiable item crossed, saying what it gains and what it gives up; Athena's final verdict table, unedited; and at most five big-picture questions for Joe, each answerable in a sentence. It also states the model each role ran on, the usage and the wall clock.

Runtime state (phase, rounds, the usage log, the lock) lives in `.fy-cache/agents/`, gitignored and per clone. Logs from each session go there too and never onto a branch Athena can see. Every session the driver starts gets an explicit model, an explicit working directory and the T5 allowlist. The driver writes `.fy-cache/agents/inbox.md` listing every goal awaiting Joe. If the installed CLI or Windows offers a notification at J1 and J2 without a new dependency, use it. Otherwise the inbox file is the notification; say which in the memo.

Tests for the state machine, the J1 parser, the termination rules and the Athena checkout filter go in `tests/test_agents.py`, with the CLI replaced by a fake that replays canned outputs. No test calls the real CLI.

**T5. Write scopes and the permission allowlist.** Propose, in the memo, the allowlist for each role (tools, commands, paths) and how the driver applies it with the installed CLI. The scopes it must enforce:

- Daedalus writes only inside his worktree.
- Athena writes only to her scratch checkout and the driver's staging area.
- Heimdall writes only to `docs/audits/`, on a branch `audit/<n>` that Joe merges.
- No role pushes to a remote.
- No role edits the sheet, `local_config.json` or credentials.

Joe approves the allowlist at Checkpoint A. Until he does, the toy run (T8) uses the CLI's default prompting with Joe present.

**T6. Placement and the primary lock.** A Hephaestus session takes `.fy-cache/agents/primary.lock` (the session's start and its brief) and releases it at the end; T9 gives the `CLAUDE.md` line that tells it to. `fy agents start` and `resume` on the primary refuse while the lock is held, unless given `--force`, which prints a warning. A stale lock older than a session's plausible length is reported, never silently broken. Daedalus's heavy computation runs on the machine his session runs on. The secondary is the default (`machine:` in the ticket).

**T7. Usage logging and the trial report.** For every session the driver starts, log the role, goal, model, phase, wall clock, turn count and whatever usage or cost the CLI reports (Report as a finding if it reports none). Hephaestus and Heimdall sessions started outside the driver are logged by a one-line `fy agents log` call that their charters require at session end. `fy agents report --since <date>` writes `docs/agents/reports/usage-N.md` with:

- usage share per role;
- goals run, with their verdicts;
- the value events Joe has recorded. Joe records them with `fy agents value <goal-id> "<what changed>"`, never Daedalus.

No timestamps go into tracked files except the report's own `--since` date range.

**T8. The toy run.** Write `docs/briefs/daedalus/dg-000-toy.md` from the template. Problem: place the largest-volume cylinder (radius, length, pose) inside the upper-arm segment of the body envelope at shell t, through the envelope oracle. The answer can be checked independently. A small P1 budget and three Athena rounds.

Plant a flaw. The driver, under a `--plant` flag used only for this run, injects into the first package a claim that silently uses t = 2 mm instead of the ticket's t. Then run the real loop with Joe present for J1.

**Checkpoint A.** Write the memo with:

- G-A1 to G-A6;
- the CLI version and flags;
- the proposed allowlists;
- the notification method;
- the toy run's usage and wall clock.

Run `fy state` and stop.

### Part B: Heimdall's first audit and hand-over (Checkpoint B)

**T9. CLAUDE.md.** In the commit that closes Part A, add the paragraph below after the "Tracks" paragraph, exactly as written. Joe approves it by committing this brief.

> Agents. Sessions run as one of four roles with charters in `docs/agents/`: Hephaestus (builder, the default for a brief), Daedalus (researcher, goals in `docs/briefs/daedalus/`, branches `exp/daedalus-*`), Athena (referee to Daedalus) and Heimdall (read-only auditor, `docs/audits/`). Read your charter after this file. A Hephaestus session takes `.fy-cache/agents/primary.lock` on the primary machine at its start, releases it at its end, and logs itself with `fy agents log`. Nothing on an `exp/daedalus-*` branch merges to main except through a Hephaestus integration brief.

**T10. Heimdall's first audit.** Run `fy agents audit` once on the full repo, with the latest nightly `fy test --all` output if one exists. It writes `docs/audits/audit1-baseline.md` on branch `audit/1`. Cap: one session. Findings are ranked; the top ten each get a suggested owner. Code does not act on any finding.

Then propose in the memo how Heimdall is scheduled: after the nightly run on the machine where `register-nightly.ps1` is installed, as a second Task Scheduler step in the same style, using `$PSScriptRoot` and no absolute paths. Do not register it. Joe does that.

**T11. CONVENTIONS.** In the commit that creates each path, add layout rows for `docs/agents/`, `docs/agents/reports/`, `docs/audits/`, `docs/briefs/daedalus/`, `tools/agents/`, `.fy-cache/agents/` (gitignored, per clone) and `experiments/<id>/` on `exp/daedalus-*` branches. Add a short section on the frozen/negotiable distinction that points to `docs/agents/frozen.md` (rule 7).

**Checkpoint B.** Write the memo with G-B1 to G-B3 and the audit's top ten. Run `fy state` and stop. The next Daedalus run is the first real goal. Joe starts it with `fy agents start dg-001-<slug>` once its ticket is committed.

## Gate criteria

### Part A

- **G-A1 Isolation.** In the toy run, Athena's scratch checkout contains no `ledger.md`, no `responses/` and no session log. This is shown by a file manifest the driver writes for each round, and by a test with the fake CLI that plants a ledger and confirms the filter removes it.
- **G-A2 The planted flaw.** Athena's round-1 review marks the t = 2 mm claim `refuted` or `weakened` and names the shell thickness as the reason, without being told a flaw was planted. If she misses it, that is the most important finding this brief can produce. Report it, rerun once with the other permitted model for Athena, and record both outcomes.
- **G-A3 Termination.** In tests, the loop stops on a stable verdict, on the round cap and on the budget, each named in the status as the reason. In the toy run it stops by one of the three, and the memo says which.
- **G-A4 Scope.** Using the fake CLI, a scripted Daedalus write to `main`'s working copy and an Athena write onto the branch are both refused by the driver and reported. With the real CLI, the memo shows that the T5 allowlist blocks a write outside the worktree, or states plainly that the CLI cannot enforce it and what the driver does instead.
- **G-A5 Usage.** Every session in the toy run has a usage-log line. `fy agents report` produces the report from it.
- **G-A6 The toy answer.** The toy's final cylinder passes `fy envelope check` at the ticket's t. Its volume is within 5% of an independent check: a brute-force grid search over the same parameters that Code writes as a test helper, not as part of Daedalus's package [design: tolerance for a coarse grid].

### Part B

- **G-B1** The audit exists with ranked findings, each with location and evidence. No file outside `docs/audits/` changed on `audit/1`.
- **G-B2** `CLAUDE.md` carries T9's paragraph verbatim. The primary lock is taken and released by a real Hephaestus session, shown in the memo.
- **G-B3** `CONVENTIONS.md` carries every T11 row, and `docs/agents/frozen.md` cites a source for every item.

## Budget

Part A is two sessions at most: the driver and tests in one, the toy run in the next. Part B is one session. If the toy loop cannot meet G-A1 and G-A3 after one rework, stop and report rather than loosen isolation or termination.

## Prerequisites for Joe

1. Point `CLAUDE.md`'s `Current architecture brief` line at this file in the prompt that starts the session.
2. Have the Max account signed in on the machine where Part A runs, with Fable available to the CLI if possible.
3. Be present for the toy run's J1, and approve or amend the T5 allowlists at Checkpoint A.
4. Write `docs/briefs/daedalus/dg-001-<slug>.md` (upper-arm actuator placement) in chat, from the template, before the first real goal starts. The 14-day trial (Decision 9) is counted from that start.
5. Record value events with `fy agents value` as they happen. The day-14 report depends on them.

## Follow-ups (record only; do not act)

1. **A lead agent and cross-machine job dispatch.** Revisit after the trial only if the usage report shows Joe's dispatch time, not his review time, is the bottleneck.
2. **Refactor windows.** Heimdall's findings that call for refactors are batched into Hephaestus briefs, scheduled when no Hephaestus branch is open. Joe sets the cadence after the first audit.
3. **Thread viewer.** It could show goals, their phase and their reports beside the roadmap. That waits until the viewer's current brief is closed.
4. **Charter tuning.** Charters get the same biweekly tuning pass as the domain skills, driven by Joe's verdicts at J2.
5. **A roadmap node for this work.** Whether it gets one (an enabler under Ariadne or Workshop) is Joe's call.
