# Audit 4: carry-overs and stale timings

Base: origin/main at e52fd3c4c08a. Previous audit: docs/audits/audit2-open-carryovers.md (newest on main); audit/3 (`docs/audits/audit3-stale-copies.md`, base e591e856d780) is on origin, not merged, and was read as the baseline for comparison. Nightly log: absent.
Auditor: Heimdall (Opus 5.5), from docs/agents/heimdall-prompt.md.

## Summary

- 18 findings, none high. 79 commits since audit 3's base (memos 121 to 128: spine rounds 2 and 3, the Harmonia board, signed spine gait, roadmap pass 2, the workbench window, the walk reference). Most new code is UI and the Tauri shell; it adds no provenance gap.
- None of audit 3's 15 findings is fixed. One changed for the better: `CLAUDE.md`'s architecture brief line now names a live brief (`body-mesh-brief1.md`, Joe, 8cbbffa). One got worse: Joe's Windows username is now in 3 tracked files (adds `workbench-brief1.md:39`).
- New: `gait_spatiotemporal.py` (memo 128) types a second Winter stature fraction (0.530) beside `retarget.py`'s 0.491, both cited without edition or page, the relation between them kept only in a comment (rank 6).
- New timing evidence: memo 126c measured a full rerun at 1329.8 s (228 files, 8 workers) and 5 untraceable files; `CLAUDE.md` still says 1165 s bound by `test_shoulder_packaging` and 3 untraceable files (ranks 12, 13).
- `docs/STATE.md` was last written at 9f8164900a07, 4 merges (21 commits) behind the base; it names `workbench-brief1.md` as the architecture brief (rank 15).
- Generators agree with main: roadmap, thread, DIGEST and ENVELOPE rebuilt in a scratch clone changed nothing. Criterion 4 not reached; memo 126c reports the PC's nightly ended in a `MemoryError`, which this audit cannot see.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/allowances.yaml` (seg.head_neck to seg.foot shell-skin rows) | Typed ledger volumes still stale for 5 of 7 segments, e.g. head_neck `(3.7893 - 2.9681) l` vs ledger 3.7866/2.9659. `git log e591e856d780..HEAD -- bodyplan/allowances.yaml` empty. Audit 3 Detail 1. | medium | Joe |
| 2 | 1 | `data/envelope/column_result.json`, `hip_registration.json`, `trunk_offsets.json` | `generated_by` present, `inputs` absent (CONVENTIONS 4). Unchanged. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | First two have neither banner key; last two `inputs` only. Unchanged since audit 1. | medium | Hephaestus brief |
| 4 | 1 | `analysis/yaw_room.py:72`, `analysis/shoulder_fall_arc.py:77` | Station `"293.4"` and `MEMO70_LENGTHS_MM` 185.9/176.4/166.9 still typed copies of k-dependent ledger lengths. `git log e591e856d780..HEAD` on both files: empty. | low | Hephaestus brief |
| 5 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml` | Ceilings 64.0/73.2/24.1/25.4 and demands 15.99/18.30/6.02/6.34 N m typed from `data/drives/jnt.shoulder.json`; record now `active` (019545a, Joe), so the copy is live. Correct today. | low | Hephaestus brief |
| 6 | 1 | `sim/scripts/gait_spatiotemporal.py:61`, `sim/scripts/retarget.py:32` | `SUBJECT_FLOOR_FRACTION = 0.530` (new, memo 128) and `SUBJECT_LEG_FRACTION = 0.491`: Winter fractions, no edition/page; `0.491 = 0.530 - 0.039` lives only in a comment. See Detail 6. | low | Hephaestus brief |
| 7 | 1 | `data/envelope/reference_densities.json:3` | `note`: "edition and page are blank until Joe fills them"; lines 5-6 hold `"edition": "5"`, `"page": "71"`. Unchanged since audit 1. | low | Hephaestus brief |
| 8 | 2 | `tools/state/__init__.py:180` | `_xfails` still matches only `pytest.mark.xfail` decorators; `tests/test_bias.py:63` `@GAIN_ORDER_XFAIL` (strict) missing. STATE lists 4 xfails; memo 126c's full run counted 5. | medium | Hephaestus brief |
| 9 | 2 | `docs/briefs/architecture/workbench-brief1.md:39`, `docs/audits/audit2-open-carryovers.md`, `docs/memos/memo98b-agent-team-part-b.md` | `git grep -l` on Joe's Windows username prints 3 files (was 2). The brief line is an absolute path to the CLI (`C:\Users\<user>\.local\bin\claude.exe`); brief authored by Joe (e7d7a32). | low | Joe |
| 10 | 2 | `experiments/dg-006-spine-column-r2/reviews/review-2.md:171` | Absolute path `/home/user/freyja-athena-dg-006-spine-column-r2-r2` in a tracked file (CONVENTIONS Determinism). Athena reviews are committed unedited, so the line is the record. | low | no action |
| 11 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 12 | 3 | `CLAUDE.md:21` | "A no-op still runs the 3 files the tracer cannot follow"; `docs/STATE.md` lists 5 untraceable files; memo 126c:13 "Untraceable files: 5 (were 6)". | low | Hephaestus brief |
| 13 | 3 | `CLAUDE.md:23` | `--all` "1165 s with 12 workers ... at memo 99b ... bound by test_shoulder_packaging.py". Memo 126c:12 measured 1329.8 s, 228 files, 8 workers; memo 114 split the bounding file. See Detail 13. | low | Hephaestus brief |
| 14 | 3 | `CLAUDE.md:11` | "Current Ariadne brief: `docs/briefs/ariadne/actuator-map-brief.md`", finished at PR #88 (2bcf9f6). The architecture line (`:12`) was updated by Joe to `body-mesh-brief1.md` (8cbbffa) and is current. | low | Joe |
| 15 | 3 | `docs/STATE.md:3` | `STATE: base 9f8164900a07`; `git rev-list --count 9f8164900a07..e52fd3c4c08a` = 21 (4 merges, PRs 141, 145, 139). STATE's architecture brief is `workbench-brief1.md`; CLAUDE.md names `body-mesh-brief1.md`. | low | Joe |
| 16 | 5 | `sim/scripts/ankle_gain.py:259,362` | Inline ISB-to-model turn `np.array([off[0], -off[2], off[1]])`, a copy of `registry.ISB_TO_SEGMENT`'s rotation. Unchanged. No new copy found in the 79 commits. | low | Hephaestus brief |
| 17 | 5 | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `sim/scripts/validation/sprint1/*.py` (3), `tools/run_viewer.py` | Stem named in no tracked file outside itself, memos, briefs and audits. Same 6 as audit 3. All 10 code files added since audit 3 are referenced. | low | Joe |
| 18 | 5 | `experiments/dg-007-spine-column-r3/package/r2/package/` | 14 files byte-identical (`cmp`) to `experiments/dg-006-spine-column-r2/package/`, 3.8 MB; vendored on purpose with hashes for Athena's self-contained package (7423799). | low | no action |

## Since the previous audit

Against audit 3 (`origin/audit/3`, not merged), the last audit run:

- Rank 1 (allowances typed ledger volumes): still open (now rank 1).
- Rank 2 (3 envelope JSONs without `inputs`): still open (now rank 2).
- Rank 3 (4 envelope JSONs without banner keys): still open (now rank 3).
- Rank 4 (k-dependent constants in two analyses): still open (now rank 4).
- Rank 5 (torque-ceiling requirement copies): changed: the record is now `active` (019545a, authored by Joe); still open (now rank 5).
- Rank 6 (`reference_densities.json` note): still open (now rank 7).
- Rank 7 (`fy state` xfail list misses named markers): still open (now rank 8).
- Rank 8 (Windows username in 2 files): changed: 3 files, adds `docs/briefs/architecture/workbench-brief1.md:39` (now rank 9).
- Rank 9 (`bench/` row): still open (now rank 11).
- Rank 10 (CLAUDE.md untraceable count): still open, line moved 19 to 21; STATE now says 5 (now rank 12).
- Rank 11 (CLAUDE.md `--all` timing): still open, line moved 21 to 23; a newer figure exists, memo 126c (now rank 13).
- Rank 12 (stale "Current brief" lines): changed: architecture line fixed by Joe (8cbbffa); the Ariadne line is still stale (now rank 14).
- Rank 13 (STATE behind main): changed: STATE was rewritten at 9f8164900a07 (fc6974f, 6cab119) and is again behind, by 21 commits (now rank 15).
- Rank 14 (`ankle_gain.py` rotation copy): still open (now rank 16).
- Rank 15 (6 unreferenced scripts): still open (now rank 17).

Audit 2 (the newest on main) was superseded by audit 3's comparison: its open rows are all carried in audit 3's list above.

Commits from e591e856d780 (audit 3's base) to e52fd3c4c08a: 79 (`git rev-list --count e591e856d780..e52fd3c4c08a`). From audit 2's base ca212b13e985: `git rev-list --count ca212b13e985..e52fd3c4c08a` = 207.

## Detail

2. Reproduce: Python loop over `git ls-files 'data/*.json' 'data/**/*.json'`, `json.load` each, print those lacking `generated_by` or `inputs`. 12 files, the same 12 as audit 3: the 3 of rank 2, the 4 of rank 3, and 5 that CONVENTIONS lists as authored or transcribed (not filed). The 2 new generated benchmarks, `sim/benchmarks/walk_spatiotemporal.json` (`inputs sha256:ce989853752d`) and `spine_gait_signed.json` (`sha256:1fd9fd1bd2f5`), carry both keys and have CONVENTIONS rows. The `sim/runs/*/summary.json` files lack both keys by design (run records, CONVENTIONS section on runs); not filed.

6. `sim/scripts/gait_spatiotemporal.py:59-61`: "Hip (greater trochanter) height / stature, Winter, Biomechanics and Motor Control of Human Movement (the segment-length figure retarget.py's SUBJECT_LEG_FRACTION comes from: 0.491 = 0.530 - 0.039, the ankle's height). Only the hip-to-floor sensitivity uses it." `sim/scripts/retarget.py:32`: `SUBJECT_LEG_FRACTION = 0.491  # ... thigh 0.245 + shank 0.246 (Winter, ...)`. Neither names the edition or figure page, though `data/envelope/reference_densities.json` already records Winter ed. 5, p. 71 for Table 4.1. Two typed values from one figure, one home missing (CONVENTIONS section 1). The 0.530 feeds only the hip-to-floor sensitivity of the walk reference (`walk_spatiotemporal.json` `hip_to_floor_leg`); the 0.491 scales every retargeted Camargo subject. No wrong number found; the risk is a later edit to one without the other.

13. `CLAUDE.md:23`: "1165 s with 12 workers ... at memo 99b, 1223 s with 20 at memo 99, each bound by `test_shoulder_packaging.py`'s own time". `docs/memos/memo126c-workbench-after-checkpoint-b.md:12`: "The full rerun: 4106 passed, 25 skipped, 5 xfailed in 228 files, 1329.8 s at 8 workers." Memo 113c measured 1255.3 s (214 files, 12 workers). Memo 114 split `test_shoulder_packaging` (963 s to 433 s on 4 cloud cores). CLAUDE.md:14 lets Code update timing figures when a memo measures new ones; none has since memo 99b. Worker counts differ (8 vs 12), so 1329.8 s is not a like-for-like regression.

Scratch rebuild (the evidence for "no drift", not a finding): `git clone /home/user/freyja /tmp/fyc`, checkout e52fd3c4c08a, `python tools/fy roadmap build` ("265 nodes | frontier 31 | errors 0"), `fy thread build` ("74 files, 0 changed"), `fy runs digest`, `fy runs envelope`: `git status --porcelain` empty. `fy bodyplan build` changed `bodyplan/STATUS.md` and `level0.json` only by dropping the centre-of-mass line ("no model was read ... mujoco missing"), the same container gap as audit 3.

## Not reached

- Criterion 4: `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed. Memo 126c (finding 2, decision 2) reports that the PC's nightly log ends in a `MemoryError` in `deps.py` line 89, and that the last `--all` record in that clone (at e591e856d780) held 10 failures, not investigated; both are Joe's open questions in that memo and cannot be checked from here.
- `fy test`, `fy state` and `fy build` were not run. `fy bodyplan build`'s centre-of-mass part and `fy cad workbench` not checked (no mujoco, no scipy in the container). Envelope, shoulder, drives, characterization, skeleton and the new `gait_spatiotemporal.py extract` generators not rerun (envelope cache, raw meshes and processed Camargo arrays not present).
- `fy roadmap validate` (0 errors, 0 warnings, 265 nodes) and `fy thread validate` (36 records, 2 work items, rework 1, errors 0, warnings 0) ran; `git status --porcelain` stayed clean.
- Thread records and requirements: the only status change since audit 3 is 019545a, the 13 `req.upper_arm.*` records set `active`, authored by Joe at his request (memo 120b); not a Code violation.
- `experiments/` (dg-006, dg-007; about 240 files) was checked only for absolute paths, duplicates and xfails, not for the provenance of its research numbers: Athena referees those, and nothing there enters `main`'s results except through a Hephaestus integration brief.
- `tools/workbench/` (Rust) and the new UI JavaScript were checked for references and frame or unit duplicates only. `vendor/mujoco.wasm` (5.9 MB) is recorded in `vendor/VENDORED.md` and the CONVENTIONS row; no size rule covers it.
- The known reds and parked xfails in `docs/STATE.md` and memos 126c and 128 are not re-reported. Memo 126c's open decision on `tests/test_ui_harmonia.py` (untraceable, not in `allow.py`; `grep test_ui_harmonia tools/testkit/allow.py` empty) is Joe's and is not filed.
