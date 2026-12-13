# Roadmap brief 5 (for Claude Code on Joe's PC): roadmap pass 1, with the upper-arm restamp

Hephaestus, architecture track. Memo number: **119**. Read `CLAUDE.md`, `CONVENTIONS.md`, `docs/STATE.md` and `roadmap/README.md` (sections 2, 4, 7 and 10) first.

## Purpose

Joe reviewed and approved a set of roadmap changes on 2026-12-13 (Claude Doc "Roadmap pass 1: draft node changes"). They bring the roadmap in line with the work done since memo 100. The changes:

- 1.6 m/s walking is retired from sizing (record 0050).
- The lumbosacral (LSJ) nodes become spine nodes. The spine is fully actuated in v1, and software or blocks hold any part of it the controller does not use yet.
- The V2 spine reservation and the B2 hip transmission branch are retired.
- The trunk-modes leaf is reworded to wait on a Harmonia fit.
- New nodes record recent work, and Harmonia Level 1 placement is broken into five steps.

The upper-arm characterization work item also gets restamped. That clears the 13 thread-viewer `done-out-of-order` warnings.

The node edits were written and checked in the cloud against main `783775f`. They come to you as one patch, so you apply them rather than re-author them. Your job is to:

- apply the patch and check it;
- restamp;
- run one `fy test`;
- commit;
- write memo 119.

## Inputs

- `roadmap-brief5-nodes.patch`: Joe puts it at the clone root. It is not tracked; delete it after applying. 47 files: 19 new node files, 27 edited node files, and `roadmap/README.md`. Its sha256 begins `7556cc36eb25`.

## Out of scope

- Writing any node beyond the patch, or editing a node the patch does not touch. If a node looks wrong to you, say so in the memo; do not change it.
- `signed_off` on any node (README section 10). Joe sets `signed_off: true` himself on `rm.v1-body-plans-every-segment` afterwards.
- Any decision record. Records 0013 and 0017 are reserved by the new nodes and are not written here.
- `work.upper-arm-cad`. It is stale since 2026-10-27 and needs the CAD redone, not a restamp.
- No envelope cache push, no sim, gait or envelope run.

## T1. Apply and check the node changes

1. Run `tools/agents/wait-idle.ps1`, then make a worktree on a new branch `claude/roadmap-brief5` from the latest `origin/main`. It must contain PR 120 (`783775f` or later).
2. Check `sha256sum roadmap-brief5-nodes.patch`. On a mismatch, look for CRLF line endings, report the actual hash, and stop if it still differs. Then run `git apply --check`, then `git apply`. If it does not apply cleanly, stop and report: main has moved under it. Do not hand-merge.
3. `python tools/fy roadmap validate` must report **0 errors, 13 warnings, 227 nodes**. The 13 warnings are the thread-viewer `done-out-of-order` ones, which T2 clears.
4. `python tools/fy roadmap build`, then read `roadmap/STATUS.md`. The cloud dry run gave:
   - done 63, in_progress 18, ready 19, expandable 9, blocked 99, not_started 19;
   - superseded 12, nodes 227.

   A different count is a finding: report the numbers and stop.

## T2. Restamp the upper-arm characterization

Joe authorizes this stamp (CLAUDE.md rule 2): this brief is the prompt that says so.

1. `python tools/fy thread why work.upper-arm-characterization`. Every moved address should trace to one of these:
   - memo 106's authored 38 mm upper-arm top (`stations/*`, `length_mm`, the sections CSV, `inputs_sha256_12`);
   - records 0047 and 0048 and their mass and inertia propagation (`snapshot#/forearm_right_*`, `hand_right_*`, `upper_arm_right_*`);
   - the fall room and clearance files that follow from those.

   If an address moved for any other reason, stop and report it.
2. `python tools/fy thread stamp work.upper-arm-characterization --note "restamp after memos 106-117 (roadmap brief 5)" --by Joe`.
3. `python tools/fy thread build`, then `python tools/fy roadmap build`.
   - The roadmap should report **done 65, ready 20, blocked 96, 0 errors, 0 warnings**.
   - `rm.v1-upper-arm-char-file` should be done.
   - `thread/STATUS.md` should list only `work.upper-arm-cad` as stale.

## T3. Test, commit, memo

1. Run `python tools/fy test` once, after T1 and T2. Only the roadmap, thread and UI files should run.
   - Report what it ran and reused.
   - Any failure is a finding: report it with the output. Do not change a test or a tolerance to make it pass.
   - In the cloud, `tests/test_ui_library.py::test_a_memos_date_is_its_first_commit...` fails on main itself, before this patch, because of the time zone (memo 76's date). Note whether it fails on your PC too.
2. Commit 1 (T1): the 46 node files and `roadmap/README.md` by explicit path, plus the generated roadmap outputs the hook stages. Message: `Roadmap brief 5: roadmap pass 1 (1.6 m/s retired, LSJ -> spine, B2 retired, Level 1 placement, recent work)`, with fy test's numbers.
3. Run `python tools/fy test` again. It should run nothing and reuse everything. Then make commit 2 (T2): the new stamp file under `thread/stamps/work.upper-arm-characterization/` plus the generated thread and roadmap outputs. Message: `stamped work.upper-arm-characterization`. Run `fy thread index-check` before both commits.
4. Read `git diff --cached --stat` before each commit, and name any file that is not part of the task.
5. Update CLAUDE.md's `Current architecture brief` line to `docs/briefs/architecture/roadmap-brief5.md`. Joe places the brief there before the session.
6. Write `docs/memos/memo119-roadmap-pass1.md`:
   - the STATE line;
   - a plain decision summary of about 10 lines: what changed on the roadmap, the before and after counts (main: done 56, ready 18, blocked 100, 220 nodes, 13 warnings), and whether every expected number above matched;
   - any finding;
   - fy test's numbers.

   Run `python tools/fy state`, commit the memo and `docs/STATE.md`, push the branch, and open a PR to main.

## What the patch does (for checking, not re-authoring)

- **Retired with `superseded_by` (12).** Nodes are never deleted (README section 8).
  - `hip-b2-transmission`, `b2-selected`, `b2-cable-drive-study`, `b2-parallelogram-study` and `hip-cable-adr` go to `hip-architecture-adr`.
  - `hip-yaw-selected` goes to the new `hip-actuators-selected` (record 0013 reused).
  - `spine-reservation-decided` goes to `spine-concept`.
  - The five `lsj-*` nodes go to their `spine-*` replacements.
  - Retired nodes lose the blockers that are themselves retired, as the validator requires.
- **New (19).**
  - Spine (6): `spine-actuation` (interior), `spine-design-review`, `spine-concept` (record 0017), `spine-actuator-map`, `spine-actuators-qualified` (stub), `spine-joint-trial` (stub).
  - Hip (1): `hip-actuators-selected`.
  - Loads (2): `spine-load-basis` (0049), `walk-speed-decided` (0050).
  - Done work (5): `hip-line-ap-decided` (0048), `cad-workbench`, `cage-zones`, `body-plans-every-segment` (manual), `spine-column`.
  - Level 1 (5): `placement-brief`, `placement-one-segment`, `placement-trunk`, `placement-full-body`, `placement-optimized`. `body-plans-placement` loses `stub` and becomes their parent.
- **Edited.**
  - `freyja-v1`: 1.4 m/s; the full-spine sentence.
  - `ariadne-walk-loads`, `gait-0p5`: 1.6 m/s retired.
  - `trunk-modes-decided`: new title, blocked by `spine-concept` and `placement-trunk`.
  - `stage2-closed`: waits on `spine-load-basis` and `walk-speed-decided` instead of `trunk-modes-decided`.
  - `hip-module-detailed`, `pelvis-structure`, `torso-structure`, `lower-body-assembled`, `harness`, `battery`: blockers rewired, LSJ wording replaced.
  - `volume-extracted`, `thread-budgets`: the v2 spine reservation removed from their text.
  - `composites-recipe`: its record moves from 0046, which is now taken by the repeated-peak record, to 0051.
  - `roadmap/README.md`: a dated amendment bullet in section 7's decisions.
