# Roadmap brief 6 (for Claude Code on Joe's PC): roadmap pass 3, spine first and outside in

Hephaestus, architecture track. Memo number: **132**. Read `CLAUDE.md`, `CONVENTIONS.md`, `docs/STATE.md` and `roadmap/README.md` (sections 2, 4 and 10) first.

## Purpose

On 2026-12-18 Joe changed the build order. Two reasons drove it.

- **Harmonia changed the approach.** The plan used to be one segment at a time: take the upper arm through Ariadne to a finished, tested part, then repeat for every other segment. With Harmonia, the plan is now outside in. First get a rough component set for every segment, then let Harmonia optimise where things go. No segment is designed on its own ahead of that.
- **The upper arm can't go first any more.** What it houses (shoulder yaw and roll, the elbow drive) is one of Harmonia's choices. The spine can go first instead. Anatomy fixes its size, shape and position, so building it to the current design closes no path. If the design changes later, a new column replaces it in the same volume without a whole-body redesign. The ribcage is anatomical for the same reason.

The node edits were written and checked in the cloud against main `0a80fc5` (`fy roadmap validate`: 0 errors, 0 warnings). They come to you as one patch, so you apply them rather than re-author them. The changes:

1. **Segment structure design waits on Harmonia instead of the upper arm.** Eight segment stubs drop `rm.v1-upper-arm-validated`: foot, forearm, head, neck, pelvis, shank, thigh and abdomen. Each now waits on `rm.v1-provisional-design-rules` and `rm.v1-ariadne-body-plans` directly.
2. **The benchmark moves from the upper arm to the spine.** This is the first check of Ariadne's predictions against a built part.
   - New leaf `rm.v1-spine-pivot-benchmark`. It compares record 0056's predictions with the single spine pivot bench.
   - `rm.v1-upper-arm-benchmark` is retired with `superseded_by`.
   - Five actuator-qualification and detailing nodes and `rm.v1-other-part-traces` swap `rm.v1-upper-arm-validated` for the new benchmark: hip module, ankle, knee, shoulder, spine.
3. **The concept work is parked behind Harmonia placement.** The hip, knee and ankle concept nodes, the shoulder design review and `rm.v1-upper-arm-designed` now wait on `rm.v1-body-plans-placement`. The earlier concept research predates Harmonia. It will be rerun through Harmonia, and its results are kept as fit-out candidates.
4. **The thorax is expanded.** It becomes an interior node with two child stubs:
   - `rm.v1-ribcage-frame`: anatomical, does not wait on Harmonia or the upper arm, and reserves pads for the mounts;
   - `rm.v1-thorax-mounts`: shoulder mounts, back and chest fall zones, and the compute and battery hardpoints. It takes over the old thorax blockers.
5. **New Skeletal stub `rm.v1-spine-structure`.** This is the column in final form. It spans the thorax and the abdomen, so it is its own node rather than a child of either. `rm.v1-spine-joint-trial` waits on it.
6. **New leaf `rm.v1-spine-drive-interface` (decision record 0057, reserved, not written here).** It records how each spine axis takes its drive. Joe's lead: a drive shaft with the cables pre-tensioned on it, so the motors can sit anywhere. `rm.v1-spine-concept` waits on it.
7. **Prose updates.** The sector and node prose changes to match:
   - `roadmap/README.md`: an "Amended 2026-12-18" bullet, plus the Loop-first and Rules-and-the-mill bullets;
   - nodes: `rm.v1-skeletal`, `rm.v1-upper-arm-structure`, `rm.v1-upper-arm-load-tested` and `rm.v1-provisional-design-rules`.

Your job:

- apply the patch and check it;
- run one `fy test`;
- commit;
- write memo 132.

## Inputs

- `roadmap-pass3-nodes.patch` at the clone root. Joe or the cloud thread puts it there. It is not tracked, so delete it after applying.
  - 33 files: 5 new node files, 27 edited node files, and `roadmap/README.md`.
  - Its sha256 begins `8147de6ab9ce`.
- This brief, at `docs/briefs/architecture/roadmap-brief6.md`.

## Out of scope

- **No new node work.** Don't write any node beyond the patch, and don't edit a node the patch does not touch. If a node looks wrong to you, say so in the memo; do not change it.
- **No decision records.** Don't write any, 0057 included.
- **No `signed_off` changes and no stamps.**
- **No runs.** No sim, gait, envelope or Harmonia run, and no envelope cache push.

## T1. Apply and check

1. Run `tools/agents/wait-idle.ps1`. Then make a worktree on a new branch `claude/roadmap-pass3` from the latest `origin/main`.
2. Check the memo number. If `docs/memos/memo132-*` already exists on main or on any local branch, take the next free number and say so in the memo.
3. Check `sha256sum roadmap-pass3-nodes.patch`. On a mismatch, look for CRLF line endings, report the actual hash, and stop if it still differs.
4. Run `git apply --check`, then `git apply`. If it does not apply cleanly, stop and report: main has moved under it. Do not hand-merge.
5. `python tools/fy roadmap validate` must report **0 errors, 0 warnings, 269 nodes**.
6. Run `python tools/fy roadmap build` and read `roadmap/STATUS.md`. The cloud dry run on `0a80fc5` gave:
   - done 73, in_progress 21, ready 18, expandable 9, blocked 126, not_started 22;
   - superseded 16, nodes 269.

   Main before the patch was: ready 22, blocked 119, not_started 21, superseded 15, 265 nodes.
   - If main has moved past `0a80fc5`, a difference may come from those commits. Check by building main alone first, then compare.
   - A difference the patch causes is a finding: report the numbers and stop.
7. Spot checks:
   - `rm.v1-hip-architecture-adr`, `rm.v1-knee-concept-adr`, `rm.v1-ankle-concept` and `rm.v1-shoulder-design-review` read `blocked`.
   - `rm.v1-thorax-structure` is interior.
   - `grep -l "rm.v1-upper-arm-validated" roadmap/nodes/*.md` lists exactly six files:
     - `rm.v1-upper-arm-validated` itself, and `rm.v1-upper-arm-fabricated`;
     - three superseded nodes: lsj-actuators-qualified, torso-structure and upper-arm-benchmark;
     - prose only: provisional-design-rules.

     List them in the memo.

## T2. Test, commit, memo

1. Run `python tools/fy test` once. Only the roadmap, thread and UI files should run.
   - Report what it ran and reused.
   - Any failure is a finding: report it with the output. Do not change a test or a tolerance.
2. Commit:
   - stage the 32 node files and `roadmap/README.md` by explicit path, plus the generated roadmap outputs (`roadmap/STATUS.md`, `roadmap/state.json`) and the brief;
   - run `fy thread index-check` first, and read `git diff --cached --stat`;
   - message: `Roadmap pass 3: spine first, outside in (benchmark to spine pivot, thorax split, concepts wait on Harmonia)`, with fy test's numbers.
3. Update CLAUDE.md's `Current architecture brief` line to `docs/briefs/architecture/roadmap-brief6.md`.
4. Write `docs/memos/memo132-roadmap-pass3.md`. Keep it plain; Joe reads the summary and the decisions. It contains:
   - the STATE line;
   - a decision summary of about 10 lines: what changed and why (the two reasons above, in plain words), the before and after counts, and whether every expected number matched;
   - any finding;
   - fy test's numbers.
5. Run `python tools/fy state`. Commit the memo, CLAUDE.md and `docs/STATE.md`, then push the branch. If `gh` is available, open a PR to main; if not, say so and Joe opens it.
