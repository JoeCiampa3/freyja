# Audit 5: experiments on main

Base: origin/main at 9a5d80ba82bc. Previous audit: docs/audits/audit2-open-carryovers.md (newest on main); audit/4 (`docs/audits/audit4-carryovers-and-timings.md`, base e52fd3c4c08a) and audit/3 are on origin, not merged; audit/4 was read as the baseline for comparison. Nightly log: absent.
Auditor: Heimdall (Opus 5.5), from docs/agents/heimdall-prompt.md.

## Summary

- 22 findings, none high. 51 commits since audit 4's base (memos 127 to 134: body-mesh skin, spine model 130 to 130d, human gait references 131 and 134, roadmap pass 3, adr-0058).
- None of audit 4's 18 findings is fixed. None got worse except the `CLAUDE.md` untraceable count, now 3 against 7 in `docs/STATE.md`.
- New, rank 8: `CONVENTIONS.md:73` says `experiments/<id>/` is never on `main` except through a Hephaestus integration brief. Three goals (281 files) are on `main`, and the new `tools/skeleton/spine_model.py` builds `data/skeleton/spine_model.json` from round 3's package scripts and data. The spine-model brief allowed the read. The rule and the practice disagree, and Joe should pick one.
- New, rank 15: memo 132 found the committed `spine_model.json`, `spine_skin.json` and `spine_diff.json` disagree with the fitted meshes on Joe's PC (11 known reds). No rebuild has landed.
- New, low: memo 134 commits two absolute Windows paths. Memo 131's summary heading is not the one the app reads.
- Generators agree with main: roadmap, thread, DIGEST and ENVELOPE rebuilt in a scratch clone changed nothing. `docs/STATE.md` (frontier 27, written from a dirty tree at 7979949ad790) is 11 commits behind; the roadmap now has frontier 25. Criterion 4 not reached.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/allowances.yaml` (seg.head_neck to seg.foot shell-skin rows) | Typed ledger volumes stale for 5 of 7 segments (audit 3 Detail 1). `git log e52fd3c4c08a..HEAD -- bodyplan/allowances.yaml` empty. | medium | Joe |
| 2 | 1 | `data/envelope/column_result.json`, `hip_registration.json`, `trunk_offsets.json` | `generated_by` present, `inputs` absent (CONVENTIONS 4). Unchanged. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | First two carry neither banner key; last two `inputs` only. Unchanged since audit 1. | medium | Hephaestus brief |
| 4 | 1 | `analysis/yaw_room.py:72`, `analysis/shoulder_fall_arc.py:77` | Station `"293.4"` and `MEMO70_LENGTHS_MM` still typed copies of k-dependent ledger lengths. No commit on either file since e52fd3c4c08a. | low | Hephaestus brief |
| 5 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml` | Ceilings and demands typed from `data/drives/jnt.shoulder.json`; record `active`. Unchanged; correct today. | low | Hephaestus brief |
| 6 | 1 | `sim/scripts/gait_spatiotemporal.py:61`, `sim/scripts/retarget.py:32` | Winter fractions 0.530 and 0.491, no edition or page; `0.491 = 0.530 - 0.039` only in a comment. Unchanged (audit 4 Detail 6). | low | Hephaestus brief |
| 7 | 1 | `data/envelope/reference_densities.json:3` | `note` says edition and page are blank; lines 5-6 hold `"5"` and `"71"`. Unchanged since audit 1. | low | Hephaestus brief |
| 8 | 2 | `CONVENTIONS.md:73`, `tools/skeleton/spine_model.py:38-50` | Row: experiments "never on `main` except through a Hephaestus integration brief". `git ls-files experiments` = 281 files in 3 goals; main generator reads 9 package scripts. See Detail 8. | medium | Joe |
| 9 | 2 | `tools/state/__init__.py:180` | `_xfails` matches only `pytest.mark.xfail` decorators; `tests/test_bias.py` `@GAIN_ORDER_XFAIL` still missing. STATE lists 4 xfails; full runs count 5. Unchanged. | medium | Hephaestus brief |
| 10 | 2 | `docs/briefs/architecture/workbench-brief1.md:39`, `docs/audits/audit2-open-carryovers.md`, `docs/memos/memo98b-agent-team-part-b.md` | `git grep -l` on Joe's Windows username still prints these 3 files. Unchanged. | low | Joe |
| 11 | 2 | `docs/memos/memo134-standing-knee-reference.md:18,123` | Absolute paths `D:\Migration\C\Users\Joe\Documents\camargo_raw_dir` and `C:\Users\Joe\Documents\camargo_raw_dir` in a tracked memo (CONVENTIONS Determinism). New in memo 134. | low | Joe |
| 12 | 2 | `docs/memos/memo131-human-knee-hip-heel-reference.md:5` | Heading `## Summary for Joe`; `tools/ui/home.py:20` and `library.py` read `## Decision summary` (CLAUDE.md rule 6). Library shows no summary for memo 131 (memo 132 finding 3). | low | Joe |
| 13 | 2 | `experiments/dg-006-spine-column-r2/reviews/review-2.md:171` | Absolute path `/home/user/freyja-athena-...` in an unedited Athena review. Unchanged. | low | no action |
| 14 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 15 | 3 | `data/skeleton/spine_model.json`, `spine_skin.json`, `spine_diff.json` | Memo 132 finding 4: gitignored fitted meshes hash differently from the inputs these record (discs `5740fbbb6fcd` vs `5c7ab4dc7df0`); 11 known reds in 4 spine test files; not rebuilt. See Detail 15. | medium | Hephaestus brief |
| 16 | 3 | `CLAUDE.md:21` | "A no-op still runs the 3 files the tracer cannot follow"; `docs/STATE.md` now lists 7 untraceable files (was 5 at audit 4). | low | Hephaestus brief |
| 17 | 3 | `CLAUDE.md:23` | `--all` "1165 s with 12 workers ... memo 99b". Memo 126c: 1329.8 s, 228 files, 8 workers; memo 132: fresh worktree 240 files 1443.6 s at 4 workers. See Detail 17. | low | Hephaestus brief |
| 18 | 3 | `CLAUDE.md:11` | "Current Ariadne brief: `docs/briefs/ariadne/actuator-map-brief.md`", finished at PR #88. Unchanged; architecture line (`roadmap-brief6.md`) is current. | low | Joe |
| 19 | 3 | `docs/STATE.md:3` | `base 7979949ad790`, `dirty yes`, branch `claude/roadmap-pass3`, "frontier 27"; 11 commits behind base; committed `roadmap/state.json` has 25 frontier nodes. | low | Joe |
| 20 | 5 | `sim/scripts/ankle_gain.py:259,362` | Inline ISB-to-model turn `np.array([off[0], -off[2], off[1]])`, a copy of `registry.ISB_TO_SEGMENT`. Unchanged; no new copy in the 51 commits. | low | Hephaestus brief |
| 21 | 5 | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `sim/scripts/validation/sprint1/*.py` (3), `tools/run_viewer.py` | Stem named in no tracked file outside itself, memos, briefs and audits. Same 6 as audit 4. All 10 new code files are referenced. | low | Joe |
| 22 | 5 | `experiments/dg-007-spine-column-r3/package/r2/package/` | 14 files byte-identical to `experiments/dg-006-spine-column-r2/package/`, vendored for Athena's self-contained package (7423799). Unchanged. | low | no action |

## Since the previous audit

Against audit 4 (`origin/audit/4`, not merged), the last audit run:

- Rank 1 (allowances typed ledger volumes): still open (now rank 1).
- Rank 2 (3 envelope JSONs without `inputs`): still open (now rank 2).
- Rank 3 (4 envelope JSONs without banner keys): still open (now rank 3).
- Rank 4 (k-dependent constants in two analyses): still open (now rank 4).
- Rank 5 (torque-ceiling requirement copies): still open (now rank 5).
- Rank 6 (two Winter fractions): still open (now rank 6).
- Rank 7 (`reference_densities.json` note): still open (now rank 7).
- Rank 8 (`fy state` xfail list misses named markers): still open (now rank 9); `git log e52fd3c4c08a..HEAD -- tools/state/__init__.py` empty.
- Rank 9 (Windows username in 3 files): still open (now rank 10).
- Rank 10 (dg-006 review absolute path): still open (now rank 13).
- Rank 11 (`bench/` row): still open (now rank 14).
- Rank 12 (CLAUDE.md untraceable count): changed: STATE now lists 7 untraceable files (was 5); CLAUDE.md still says 3 (now rank 16).
- Rank 13 (CLAUDE.md `--all` timing): still open; memo 132 adds a 1443.6 s fresh run at 4 workers (now rank 17).
- Rank 14 (stale Ariadne brief line): still open (now rank 18). CLAUDE.md's architecture line moved to `roadmap-brief6.md` (d7a3631) and is current.
- Rank 15 (STATE behind main): changed: STATE was rewritten at 7979949ad790 (d7a3631) from a dirty tree on `claude/roadmap-pass3`, and is again behind, by 11 commits (now rank 19).
- Rank 16 (`ankle_gain.py` rotation copy): still open (now rank 20).
- Rank 17 (6 unreferenced scripts): still open (now rank 21).
- Rank 18 (dg-007 vendored r2 package): still open (now rank 22).

Commits from e52fd3c4c08a (audit 4's base) to 9a5d80ba82bc: 51 (`git rev-list --count e52fd3c4c08a..9a5d80ba82bc`).

## Detail

2. Reproduce: Python loop over tracked JSON under `data/`, `sim/benchmarks/`, `analysis/`, `thread/`, `bodyplan/`, `experiments/` (runs excluded), `json.load` each, print those lacking `generated_by` or `inputs`. Under `data/` the same 12 as audit 4 print, plus `data/makehuman/mhm_sources.json`, which was edited at 5453121 but is the authored pin manifest of `analysis/makehuman_fetch.py` (existing since 303a52c; not filed). Every new generated file carries both keys: `sim/benchmarks/walk_kinematics.json`, `walk_static_knee.json`, `sim/models/freyja_skin.json`, `data/skeleton/spine_model.json`, `spine_skin.json`, `spine_diff.json`. The new authored input `data/skeleton/inputs/lumbopelvic_rhythm.yaml` gives `{value, unit, source}` for every number, cites Esola 1996 and Tojima 2016 with section, and tags its three extrapolation rules `[design]`.

8. `CONVENTIONS.md:73`: "`experiments/<id>/` | only on a goal's branch `exp/daedalus-<id>`, never on `main` except through a Hephaestus integration brief". `git ls-files experiments | cut -d/ -f2 | sort | uniq -c`: 42 dg-005-spine-column, 82 dg-006-spine-column-r2, 157 dg-007-spine-column-r3 (merged with PRs 122, 130, 139, research PRs). `tools/skeleton/spine_model.py:38-50` sets `R3 = "experiments/dg-007-spine-column-r3/package"` and lists 9 package scripts (`springlib.py`, `build_spring_model.py`, `column.py`, ...) plus round 2 data as `CODE_INPUTS` and `SOLVER_DATA` of `data/skeleton/spine_model.json`; `tools/ui/spineview.py:34` serves round 3's `SOLVER_JS` to the app. `docs/briefs/architecture/spine-model-brief1.md:111` allowed reading the package "read-only", so this was authorised, but CONVENTIONS was not edited to say so (CLAUDE.md rule 7). Consequence: a result on `main` now depends on research code that no integration brief reviewed, and a later edit to a package under `experiments/` changes `spine_model.json`'s inputs hash. Joe's call: amend the row, or move the functions into `tools/skeleton/` (the brief's other option).

15. `docs/memos/memo132-roadmap-pass3.md:51`: "The gitignored fitted meshes under `cad/workbench/mesh/skeleton/` do not hash as the committed `data/skeleton/spine_model.json`, `spine_skin.json` and `spine_diff.json` record. Examples: `freyja-skeleton-discs.obj` is `5740fbbb6fcd` here, against `5c7ab4dc7df0` committed; the femurs, lumbar and pelvis meshes also differ." 11 tests fail in `test_spine_model.py` (4), `test_spine_skin.py` (3), `test_spine_diff.py` (3), `test_spine_view.py` (1), also in main's nightly at 0a80fc5. Memo 134 (newest) still reports 4371/4383. `git log 7979949ad790..HEAD -- data/skeleton/` is empty, so no rebuild has landed. The tests are known reds and are not re-reported; the finding is that three committed generated files disagree with their inputs on the only machine that has those inputs, so the spine pane's numbers cannot be reproduced. Not checked here: the meshes are gitignored and absent from this checkout. Memo 132 recommended one PC session running `fy skeleton spine-model` and `spine-diff`, committing only if the numbers do not move.

17. `CLAUDE.md:23`: "1165 s with 12 workers ... at memo 99b, 1223 s with 20 at memo 99, each bound by `test_shoulder_packaging.py`'s own time". Newer: memo 126c:12, 1329.8 s, 228 files, 8 workers; memo 132:65, a fresh worktree with no records, 240 files, 4329 passed, 12 failed, 1443.6 s at 4 workers (not `--all`, but every file ran). Memo 114 split the bounding file. Worker counts differ, so neither is a like-for-like regression. CLAUDE.md:14 lets Code update timing figures when a memo measures new ones; none has since memo 99b.

Scratch rebuild (the evidence for "no drift", not a finding): `git clone /home/user/freyja /tmp/fyc`, checkout 9a5d80ba82bc, `fy roadmap build` ("269 nodes | frontier 25 | errors 0"), `fy thread build` ("74 files, 0 changed"), `fy runs digest`, `fy runs envelope`, `fy bodyplan build`: `git status --porcelain` shows only `bodyplan/STATUS.md` and `bodyplan/derived/level0.json`, both from the centre-of-mass part ("no model was read ... mujoco missing"; every changed `level0.json` line differs only in `com_shift_mm`), the same container gap as audits 3 and 4.

## Not reached

- Criterion 4: `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed. Memo 132 reports main's nightly `--all` at 0a80fc5 had 32 failures at 12 workers, 20 of which did not recur at 4 workers; not checkable from here.
- `fy test`, `fy state` and `fy build` were not run. `fy bodyplan build`'s centre-of-mass part not checked (no mujoco). The skeleton, skin, envelope, shoulder, drives and gait generators (`gait_kinematics.py`, `gait_static.py`) not rerun: the fitted meshes, envelope cache and raw Camargo archives are not in the container.
- `fy roadmap validate` (0 errors, 0 warnings, 269 nodes) and `fy thread validate` (36 records, 2 work items, rework 1, errors 0, warnings 0) ran; `git status --porcelain` stayed clean.
- No thread record status changed since audit 4. No new xfail marker was added since e52fd3c4c08a; the new skips are data-presence `skipif`s.
- `experiments/` was checked for absolute paths, duplicates and its use by `main`, not for the provenance of its research numbers (Athena referees those).
- Memo 134's testkit observation (setting `CAMARGO_RAW_DIR` changes the shared key, so all 241 files reran) is a test-time matter and is not filed.
- The known reds and parked xfails in `docs/STATE.md` and memos 132 and 134 are not re-reported as tests.
