# Agent team brief 2 (for Claude Code): the team on threads, cloud sessions and Remote Control

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `docs/briefs/architecture/agent-team-brief1.md`. This brief replaces brief 1's Part A and amends its Part B; brief 1's Decisions 1 to 7 and 9 to 11 stand unless a decision below changes them. Then `docs/briefs/experiments/hip-packing-search-brief.md` and, on branch `exp/hippack-opus`, the memos under `experiments/hip-packing/memos/`: that run is the only evidence so far of what an unattended research lane returns.

Architecture track. Written 2026-12-08 from the planning thread "Design the multi-agent Claude team", in which Joe made the decisions listed below. Nothing from brief 1 was built (no `docs/agents/`, no `tools/agents/`), so nothing is undone. Two parts, a checkpoint each. Tags: Delegate throughout.

## Why brief 1 changed

Brief 1 assumed a local `claude` CLI driven by a Python driver on two machines, with a lock file on the primary and an inbox file as the notification. Work now runs differently:

- A **coordinator** (the project chat) dispatches work into **threads**. It summarises and dispatches; it decides nothing. It is the lead brief 1 declined to build, and it costs nothing to keep.
- Each thread is a **cloud session**: its own Linux container (4 CPUs, 15 GB measured 2026-12-06), its own branch, its own PR. Containers are reclaimed when idle and nothing survives that is not pushed.
- Work that cannot leave Joe's PC runs there through **Remote Control** (RC): a Claude Code session on the PC with his tools and his checkout, started from a thread. The PC is now Joes-Mega-Comp (Ryzen 9 5950X, 16 cores / 32 threads). A full `fy test` there takes about 18 min against about 60 min in the cloud.
- Decisions reach Joe as cards and messages in the thread, with a phone notification. The inbox file is not needed.
- Scheduled cloud tasks exist (one-shot and recurring), so a nightly or weekly role needs no Task Scheduler entry unless it must run on the PC.

What is lost is enforcement. Brief 1's driver enforced Athena's isolation and the loop's termination in code. On threads, both would rest on what goes into messages. Part A puts the enforcement back with a small amount of code: the package builder, the verdict file and the status file.

## Decisions this brief makes (Joe approves them by committing it)

1. **Lanes.** Hephaestus is any thread executing a brief (today's Code role, unchanged). Daedalus is one thread per goal, on branch `exp/daedalus-<id>`. Athena is not a thread: Daedalus starts her as a fresh-context subagent (Decision 3). Heimdall is a scheduled cloud task.
2. **Placement.** Cloud by default for every role. The PC, through RC, only for what cannot leave it: Fusion and the CAD bridge, anything needing the Camargo processed arrays, envelope cache builds that feed a `fy envelope cache push`, Windows-only verdicts, and compute that needs more than 4 cores for longer than about an hour. Brief 1's primary lock and secondary machine are dropped. What survives of the lock: at most one heavy job on the PC at a time, gated by the idle check in T6, and every RC session works in its own worktree, never in Joe's main checkout.
3. **Athena's isolation.** Daedalus runs a round by calling `fy agents package <goal-id>`, which commits nothing, writes a scratch detached checkout of the branch head with `ledger.md`, `responses/`, `ideas.md` and every session log removed, writes a manifest of what the checkout contains, and prints Athena's prompt from the fixed template `docs/agents/athena-prompt.md` with only the goal id, commit and paths filled in. Daedalus passes that prompt to the subagent verbatim, on the model the ticket names for Athena. The prompt and the manifest are committed beside each review, so Heimdall and Joe can check they were verbatim and that the checkout held nothing forbidden. Athena writes only `review-N.md` in the scratch checkout; Daedalus copies it onto the branch unedited.
4. **Termination.** `review-N.md` ends with a verdict table in a fixed format (claim id, verdict: upheld, weakened, refuted, untested). `fy agents verdicts <goal-id>` parses the tables and reports `stable` (no verdict changed between the last two rounds), `cap` (the ticket's round cap reached) or `continue`. Daedalus's charter requires him to run it after each round and to stop on `stable` or `cap`. The wall-clock budget is checked the same way from the status file.
5. **Models.** Daedalus on Fable; Athena on Opus by default, Sonnet acceptable, never the same model as Daedalus; Heimdall on Sonnet; Hephaestus on the thread's default. A thread that cannot run the named model says so in its first status update and in the report.
6. **Visibility.** Every goal keeps `experiments/<id>/status.json` (`agent-status/1`, T4) current on its branch, pushed at least at every phase change and every round. The workbench gets an Agents tab that renders it (Part B). Until the tab exists, the coordinator summarises from the same file.
7. **Memo numbers.** As `CLAUDE.md` rule 6 now says: the dispatcher assigns them. A goal's memos live under `experiments/<id>/memos/` and are numbered within the goal, so they never collide with `docs/memos/`.
8. **Usage.** No per-thread usage meter is available to a session. The status file logs wall clock, rounds and turns per phase. Joe notes the account's weekly usage percentage at the start of the trial and on days 7 and 14; the day-14 report divides it by lane using wall clock as the weight and says that this is an estimate. Brief 1's 30 to 50% trial allocation (Decision 9) and its value rule (Decision 10) stand.

## What this brief does not do

It changes no analysis, data file, decision record, thread record, roadmap node or the sheet. It adds no dependency. It sets no role to skip permission prompts. It does not touch Joe's main checkout on the PC.

## Stop and ask before

- Any permission mode that skips prompts, or an allowlist beyond what T5 proposes.
- Letting any role other than a Hephaestus thread open a PR against `main`.
- Changing `docs/agents/frozen.md` or a goal ticket's gate text.
- Adding a dependency, including one for CPU sampling (T6 uses what Windows ships).

## Report as a finding, and stop if it blocks a task

- A subagent cannot be started with a model override, or starts with any of Daedalus's context. Then Athena falls back to a separate thread dispatched by the coordinator with only the printed prompt; say so and measure G-A1 that way.
- A forbidden file in an Athena manifest.
- A loop that does not stop under Decision 4 in the toy run.
- A cloud container reclaimed mid-run with work unpushed.

## Tasks

### Part A: charters, package builder, status file, toy run (Checkpoint A)

**T1. Charters.** As brief 1 T1, in `docs/agents/<name>.md`, with these changes. Daedalus: push the branch at every phase change and at least hourly; never write outside `experiments/<id>/`; run Athena only through `fy agents package` and stop on `fy agents verdicts`. Athena: her charter is the prompt template's preamble and nothing else from Daedalus reaches her. Heimdall: inputs are `main` and the newest `docs/audits/` file; the nightly log lives on the PC and is used only if a run has pushed a summary (it does not today; say so in the audit). Hephaestus: today's rules, plus brief 1's integration duty.

**T2. Frozen list.** As brief 1 T2, unchanged.

**T3. Goal ticket.** As brief 1 T3, with `machine:` replaced by `placement:` (`cloud`, or `pc` with the reason from Decision 2), and an `athena_model:` field.

**T4. The status file.** Schema `docs/schemas/agent-status-1.schema.json`. Fields: `goal`, `title`, `phase` (`p1-explore`, `j1-awaiting-joe`, `p2-execute`, `p3-review`, `p4-report`, `j2-awaiting-joe`, `closed`), `placement`, `models` (per role), `approaches` (each: `id`, `title`, one-line `idea`, `state`: `proposed`, `pruned`, `approved`, `running`, `promising`, `disproven`, `abandoned`; `why` in one line; `athena`: the latest verdict or null; `links`: repo-relative paths), `findings` (each: one plain-language line, its verdict, links), `questions` (Joe's big-picture questions, at most five), `rounds`, `clock` (wall-clock minutes and turns per phase), `updated_commit`. No timestamps (rule 2); the commit stands in for time. `fy agents status-check <goal-id>` validates it; Daedalus runs it before every push.

**T5. Commands.** `tools/agents/` with `fy agents package`, `fy agents verdicts`, `fy agents status-check`, and `fy agents new <goal-id>` (creates the branch layout from the ticket). Tests in `tests/test_agents.py`: the package filter removes a planted `ledger.md`, `responses/` and a log; the prompt printed equals the template with only the named fields filled; the verdict parser returns `stable`, `cap` and `continue` on canned reviews; the status schema accepts the example and rejects a missing phase. Propose each role's permission allowlist in the memo; Joe approves it at Checkpoint A.

**T6. The PC idle gate.** `tools/agents/wait-idle.ps1`: samples total CPU with `Get-Counter` (30 s average) and checks for a running `fy test --all`; if CPU is above a threshold (default 25%) or the nightly is running, it sleeps 5 minutes and checks again, up to a limit (default 3 h), then exits non-zero. Every RC job prompt calls it first. It uses `$PSScriptRoot`, no absolute paths. It is the same check Joe asked for by hand on 2026-12-08.

**T7. The toy run.** As brief 1 T8 (largest cylinder in the upper-arm envelope at shell t, with the t = 2 mm flaw planted in the first package by `fy agents package --plant`), run in the cloud as a real Daedalus thread, with Joe answering J1 by card.

**Checkpoint A.** Memo with G-A1 to G-A5, the models actually used, the allowlists, the toy run's wall clock and rounds. `fy state`, stop.

### Part B: Agents tab, Heimdall, hand-over (Checkpoint B)

**T8. Agents tab.** A page in `tools/ui` at `/agents/`. It lists every `exp/daedalus-*` remote-tracking branch and renders its `status.json`: the approaches as a table with state and Athena's verdict, the findings as plain lines, the questions, and links into the existing file and memo views (`git show <ref>:<path>`). It also lists open `audit/*` branches with their newest audit's top findings. It reads remote-tracking refs as they are and shows each ref's commit date as the age; it runs no `git fetch` (the app writes nothing). A separate `fy agents fetch` does the fetch. Tests use a fixture repository with two goal branches.

**T9. Heimdall.** Write `docs/agents/heimdall-prompt.md`, the fixed prompt for a recurring cloud task. Do not create the task; propose its cadence in the memo (twice weekly to start). His first audit runs once by hand in this session and writes `docs/audits/audit1-baseline.md` on `audit/1`.

**T10. CLAUDE.md and CONVENTIONS.** In the commit that closes Part B, replace brief 1 T9's paragraph with this one, after the Tracks paragraph:

> Agents. Sessions run as one of four roles with charters in `docs/agents/`: Hephaestus (builder, the default for a brief), Daedalus (researcher, one thread per goal, goals in `docs/briefs/daedalus/`, branches `exp/daedalus-*`, status in `experiments/<id>/status.json`), Athena (referee, a subagent Daedalus starts only through `fy agents package`) and Heimdall (read-only auditor, `docs/audits/`). Read your charter after this file. A Remote Control session on Joe's PC works in its own worktree and starts heavy work only after `tools/agents/wait-idle.ps1`. Nothing on an `exp/daedalus-*` branch merges to main except through a Hephaestus integration brief.

Add the layout rows brief 1 T11 lists, with `.fy-cache/agents/` dropped and `experiments/<id>/status.json` added (rule 7).

**Checkpoint B.** Memo with G-B1 to G-B3 and the audit's top ten. `fy state`, stop. The first real goal (brief 1 Decision 11, its ticket written with Joe) starts after this.

## Gate criteria

- **G-A1 Isolation.** Every round's manifest in the toy run lists no `ledger.md`, `responses/`, `ideas.md` or log, and the committed prompt equals the template with only the named fields filled. A test plants each forbidden file and shows the filter removes it.
- **G-A2 The planted flaw.** As brief 1 G-A2: Athena's round-1 review marks the t = 2 mm claim refuted or weakened and names shell thickness, unprompted. If she misses it, rerun once on the other permitted model and report both. Either miss is the most important finding this brief can produce.
- **G-A3 Termination.** Tests cover `stable`, `cap` and the wall-clock budget; the toy run stops on one and the memo says which.
- **G-A4 Visibility.** The toy goal's `status.json` passes `status-check` at every pushed commit, and its final state lists every approach with a state and a verdict.
- **G-A5 The toy answer.** As brief 1 G-A6 (within 5% of an independent grid search written as a test helper).
- **G-B1** The Agents tab renders the toy goal from the fixture and from the real branch.
- **G-B2** The audit exists on `audit/1`, ranked, with no file outside `docs/audits/` changed.
- **G-B3** `CLAUDE.md` carries T10's paragraph verbatim; `CONVENTIONS.md` carries every row.

## Budget

Part A: two sessions (code and tests; the toy run). Part B: one session. All cloud except a single RC check of `wait-idle.ps1` on the PC, which can ride on the next scheduled PC run.

## Prerequisites for Joe

1. Point `CLAUDE.md`'s `Current architecture brief` line at this file in the prompt that starts the session.
2. Answer the toy run's J1 card, and approve the allowlists at Checkpoint A.
3. Note the account's weekly usage percentage on the trial's day 0, 7 and 14.
4. Write the first real goal ticket with the planning thread before it starts.

## Follow-ups (record only; do not act)

1. `fy integrate`: merge several branches, regenerate the tracked generated files, renumber memos, run `fy test` once. Build it if parallel Hephaestus lanes produce more than one hand-resolved merge a week.
2. A nightly-summary push from the PC so Heimdall can read test-time regressions.
3. Several Daedalus goals in parallel once the first has a J2 verdict.
