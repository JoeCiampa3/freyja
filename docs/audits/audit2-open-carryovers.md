# Audit 2: open carry-overs and the workbench

Base: origin/main at ca212b13e985. Previous audit: docs/audits/audit1-baseline.md. Nightly log: absent.
Auditor: Heimdall (Opus 5.5), from docs/agents/heimdall-prompt.md.

## Summary

- 12 findings, none high. 56 commits since audit 1 (memos 97 to 106b, the CAD workbench, the Agents tab). No wrong number found.
- Generators agree with main: `fy roadmap build`, `fy thread build`, `fy cad workbench`, `fy runs digest` and `fy runs envelope`, run in a scratch clone at the base commit, changed 0 tracked files (Detail 9). No drift in generated files.
- Fixed since audit 1: the untraceable-file count (CLAUDE.md and STATE now both say 3), the stale `walk_reference.json` (STATE: 0 stale, check PASS), and the `--all` timing line (now memo 99b's 1165 s).
- Still open, unchanged: the 8 envelope JSONs missing `inputs` or `generated_by` (ranks 1, 2), the 13 roadmap warnings (rank 6), the `bench/` row, the 7 unreferenced scripts, the `DEG` duplicate, the `reference_densities.json` note.
- New: Joe's absolute clone path in `cad/workbench/README.md` (rank 5; the repo is public); `tools/cad/workbench.py` carries its own model-to-ISB rotation beside the one CONVENTIONS names (rank 10); CLAUDE.md's memo-only timing still says "not yet measured" though memo 99b measured it (rank 8); both "Current brief" lines name briefs whose PRs merged (rank 9).
- Criterion 4 not reached (no nightly summary pushed). STATE says the last `fy test --all` record is at a39e142cbcdd, 39 commits behind its base.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `data/envelope/corridor_result.json`, `hip_registration.json`, `reservations_result.json`, `trunk_offsets.json` | `generated_by` present, `inputs` absent (CONVENTIONS 4); writers `tools/envelope/cli.py:166,187,256,305` set `generated_by` only. All four rewritten since audit 1. See Detail 1. | medium | Hephaestus brief |
| 2 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | Same loop: first two have neither key, last two `inputs` only. Unchanged since audit 1; `leg_R_trial.json` was regenerated at memo 106b and still lacks both. | medium | Hephaestus brief |
| 3 | 1 | `analysis/yaw_room.py:72`, `analysis/shoulder_fall_arc.py:76` | k-dependent figures typed in analysis code: station `"293.8"` (ledger length 293.81) and `MEMO70_LENGTHS_MM` 186.2/176.7/167.2, each hand-moved at every k change (memos 96, 104b, 106). See Detail 3. | low | Hephaestus brief |
| 4 | 1 | `data/envelope/reference_densities.json:3` | `note` says "edition and page are blank until Joe fills them"; lines 5-6 hold `"edition": "5"`, `"page": "71"`. Unchanged since audit 1. | low | Hephaestus brief |
| 5 | 2 | `cad/workbench/README.md:14` | Absolute path in a tracked file: `` (`C:\Users\<user>\Documents\code\freyja`) ``. CLAUDE.md rule 2 forbids absolute paths in tracked artifacts; the repo is public, so it also publishes a username. | medium | Hephaestus brief |
| 6 | 2 | `roadmap/nodes/rm.v1-thread-viewer-*.md` | `fy roadmap validate`: `0 errors, 13 warnings; 215 nodes`; `grep -c done-out-of-order` = 13, all against `rm.v1-upper-arm-characterized`. Unchanged since audit 1. | medium | Joe |
| 7 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | `ls bench`: No such file or directory; `git ls-files bench` empty. Unchanged since audit 1. | low | no action |
| 8 | 3 | `CLAUDE.md:20` | "about 26 files in about 2.5 minutes (151 s projected at memo 90; not yet measured)". Memo 99b:141-142 measured a memo-staged `fy state`: 33 files ran, 160.2 s (and 30 files, 161.9 s, at :138-139). | low | Hephaestus brief |
| 9 | 3 | `CLAUDE.md:9-10` | Both "Current brief" lines name finished briefs: `actuator-map-brief.md` (PR #88 merged, 2bcf9f6) and `tracer-probes-brief1.md` (PR #97 merged, edaf0c4). Memos 104-106b ran from prompts, not briefs. See Detail 8. | low | Joe |
| 10 | 5 | `tools/cad/workbench.py:200` | `to_isb` returns `[v[0], v[2], -v[1]]`, the inverse of `tools/envelope/registry.py:263` `ISB_TO_SEGMENT`; CONVENTIONS:52 says tools/cad's frame conversion goes through `registry.isb_to_segment`. See Detail 10. | medium | Hephaestus brief |
| 11 | 5 | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `sim/scripts/retarget_report.py`, `sim/scripts/validation/sprint1/*.py` (3), `tools/run_viewer.py` | Stem named in no tracked file outside `docs/memos/`, `docs/briefs/`, `docs/audits/`. Same 7 as audit 1; no new orphan among the files added since. See Detail 11. | low | Joe |
| 12 | 5 | `analysis/arm_speed_sources.py:39` | `DEG = math.pi / 180.0` beside `tools/cad/units.py` `RAD_PER_DEG`. Unchanged since audit 1; `tests/test_metrics.py:20` has a second `DEG` (test code, not filed separately). | low | Hephaestus brief |

## Since the previous audit

- Rank 1 (4 envelope JSONs without `inputs`): still open (now rank 1). Same loop output; `cli.py` writers unchanged in shape.
- Rank 2 (4 envelope JSONs without `generated_by`/`inputs`): still open (now rank 2).
- Rank 3 (13 roadmap warnings): still open (now rank 6). `fy roadmap validate` prints the same 13.
- Rank 4 (`bench/` row): still open (now rank 7).
- Rank 5 (CLAUDE.md 3 untraceable files vs STATE 5): fixed. `docs/STATE.md` now lists 3 (`test_roadmap_refs_query`, `test_testkit_untraceable`, `test_thread_validate`), matching `CLAUDE.md:19`.
- Rank 6 (`walk_reference.json` stale): fixed. Its `snapshot_sha256` is `933100a9c2a0`, equal to STATE's snapshot; STATE: `Stale records: 0`, `check.sim.walk_reference | advisory | PASS` (rewritten in 51e7cf5).
- Rank 7 (CLAUDE.md `--all` figure lags): changed: the `--all` line now cites memo 99b's 1165 s (3d1a797); the memo-only line is still a memo 90 projection, filed as rank 8.
- Rank 8 (`reference_densities.json` note): still open (now rank 4).
- Rank 9 (7 unreferenced scripts): still open (now rank 11).
- Rank 10 (`DEG` duplicate): still open (now rank 12).

Commits from 2cf91696686a to ca212b13e985: 56 (`git rev-list --count 2cf91696686a..ca212b13e985`).

## Detail

1. Reproduce: a Python loop over `git ls-files 'data/*.json' 'data/**/*.json'`, json-load each, print those whose top-level dict lacks `generated_by` or `inputs`. Output (13 files): the 4 of rank 1 (`gen -`), the 4 of rank 2, and 5 that CONVENTIONS lists as authored or transcribed (`body_density.json`, `dumas2015_table1_female.json`, `reference_densities.json`, `data/makehuman/mhm_sources.json`, `ruler_measures.json`), not filed. `hip_registration.json` was rewritten by 6de9e15 (adr-0039 D2-D4) and memos 104/106 rebuilt the others; each rebuild is a chance to ship a stale file that no hash would flag. Medium, not high: no wrong value was shown.

3. `analysis/yaw_room.py:72`: `SECTION_STATIONS = [...] + ["293.8"]`, comment "255.8149 + the authored 38 mm top at k 1.052736 (memo 106); 294.2 at k 1.054395, 291.2 before the adr-0040 D6 k re-closure". The comment says it is checked against `length_mm`, so a miss fails loudly. `analysis/shoulder_fall_arc.py:76-77`: `MEMO70_LENGTHS_MM = {15.0: 186.2, 25.0: 176.7, 35.0: 167.2}`, with the memo 96 values in a comment. Both are values another file holds (the ledger, memo 70's method at the current k), retyped by hand at each k change (CONVENTIONS section 1). `git grep -c "1\.052736\|1\.054395" -- tests` adds 48 pinned test lines, which are pins by Joe's ruling (memo 96b) and not filed. Low: guarded, but each k change costs a hand pass.

8. `git log --oneline --grep="#88\|#97"` prints `2bcf9f6 Merge pull request #88` (actuator map, memo 94) and `edaf0c4 Merge pull request #97` (tracer probes, memo 99b). `CLAUDE.md:12` lets Code change these lines only when a prompt or brief names a new current brief, so no session broke a rule; the lines are just stale. A session told "run the current brief" would re-run finished work. `docs/STATE.md` hashes both briefs every run.

9. Not a finding; the evidence for "no drift". `git clone` of the checkout to `/tmp/fyc`, checkout ca212b13e985, then `python tools/fy roadmap build` ("215 nodes | frontier 26 | errors 0"), `python tools/fy thread build` ("74 files, 0 changed"), `python tools/fy cad workbench` ("params.json unchanged, PARAMS.md unchanged, ...obj unchanged", 15 points within 4.55e-13 mm), `python tools/fy runs digest`, `python tools/fy runs envelope`. `git status --porcelain` in the scratch clone: empty. scipy was pip-installed into the container's Python for `fy cad workbench`; nothing in the repo changed.

10. `tools/cad/workbench.py:200-203`: `def to_isb(v): return [v[0], v[2], -v[1]]` (model x anterior, y left, z up to ISB x anterior, y up, z right). `tools/envelope/registry.py:263`: `ISB_TO_SEGMENT = [[1,0,0],[0,0,-1],[0,1,0]]`, (a, b, c) to (a, -c, b): the same rotation, inverted. `CONVENTIONS.md:52` lists for `tools/cad/` "the frame conversion through `tools/envelope/registry.isb_to_segment`". A third inline copy is `sim/scripts/ankle_gain.py:259,362` (`np.array([off[0], -off[2], off[1]])`, ISB to model). No wrong number today (the workbench points check to 4.55e-13 mm); a sign change in one copy would not reach the others. Medium: it breaks a convention that names one route.

11. Reproduce: for each tracked `.py` under `tools/`, `analysis/`, `sim/scripts/`, `sim/controllers/`, `checks/`, `cad/`, search all tracked text files except `docs/memos/`, `docs/briefs/`, `docs/audits/` for the stem with `\b` boundaries. Hits: the 7 files of rank 11 plus `checks/test_*.py`, which pytest collects (not orphans). The new files since audit 1 (`analysis/hjc_ap.py`, `tools/cad/workbench.py`, `cad/workbench/FreyjaWorkbench/*.py`, `tools/ui/agentsview.py`) are all referenced.

## Not reached

- Criterion 4 (test-time regressions from the nightly run): `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed. `docs/STATE.md` reports `last fy test --all: at a39e142cbcdd; HEAD is 39 commits ahead`; whether the nightly task is running on Joe's PC cannot be seen from here.
- `fy test`, `fy state` and `fy build` were not run. The generator rebuilds of Detail 9 ran in a scratch clone outside this checkout; the envelope, shoulder, drives and characterization generators were not rerun (they need the envelope cache, ~266 MB, not pulled).
- `fy roadmap validate` and `fy thread validate` ran with the container's system Python (no `.venv`); thread: 36 records, 2 work items, errors 0, warnings 0. `git status --porcelain` stayed empty.
- Thread records: no commit since audit 1 touched `thread/records/`, so no `active` set by Code. Provenance of `decisions/0047` was read and is cited throughout; other decisions and records were only sampled for empty `source:` keys (the `lc.*` records' `source:` is a mapping, not empty).
- No search of `git log -p` for hand edits to generated files; the clean rebuild covers roadmap, thread, workbench, DIGEST and ENVELOPE only.
- The 15 failing tests in `docs/STATE.md` are main's known reds (memo 106b) and are not re-reported. Memo 106b findings 2 and 3 (platform-dependent elbow contact point and power-balance residual) are already open with Joe and not re-filed.
