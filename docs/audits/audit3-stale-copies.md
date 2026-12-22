# Audit 3: stale copies and a blind xfail list

Base: origin/main at e591e856d780. Previous audit: docs/audits/audit2-open-carryovers.md. Nightly log: absent.
Auditor: Heimdall (Opus 5.5), from docs/agents/heimdall-prompt.md.

## Summary

- 15 findings, none high. 128 commits since audit 2 (memos 107 to 120b: Harmonia, the skeleton fits, record 0048, the spine loads, the first requirement records).
- Five of audit 2's twelve are fixed: the 13 roadmap warnings (now 0), the absolute path in `cad/workbench/README.md`, the workbench's private ISB rotation, the `DEG` duplicate and the memo-only timing line.
- New, and the one that touches numbers: `bodyplan/allowances.yaml` types ledger skin and inner volumes for the shell-skin masses; the memo 113b ledger rebuild moved 5 of the 7 limb segments and the typed copies did not follow (rank 1). The mass error is under 1 g per segment today. Nothing ties the copy to the ledger.
- New: `fy state`'s xfail list reads only `@pytest.mark.xfail` decorators, so the strict xfail in `tests/test_bias.py`, applied through a named marker, is missing from `docs/STATE.md` (rank 7). STATE lists 4 xfails; there are 5.
- New drift in `CLAUDE.md`: it says 3 untraceable files where STATE says 6, and the `--all` line still says `test_shoulder_packaging` bounds the run, though memo 114 split that file.
- Still open: the 7 envelope JSONs without `inputs` or `generated_by`, the k-dependent constants typed into two analyses (moved by hand again at memo 113b), the stale "Current brief" lines, 6 unreferenced scripts.
- Generators agree with main: roadmap, thread, DIGEST and ENVELOPE rebuilt in a scratch clone changed nothing (Detail 13). Criterion 4 not reached.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/allowances.yaml` (seg.head_neck to seg.foot shell-skin rows) | Sources type ledger volumes, e.g. head_neck `(3.7893 - 2.9681) l`; ledger now 3.7866 / 2.9659 after bde6080 (memo 113b). 5 of 7 segments stale. See Detail 1. | medium | Joe |
| 2 | 1 | `data/envelope/column_result.json`, `hip_registration.json`, `trunk_offsets.json` | `generated_by` present, `inputs` absent (CONVENTIONS 4). `column_result.json` is new (78ce5bc, memo 115) and repeats the gap. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `data/envelope/v2_prediction.json`, `leg_R_trial.json`, `v2_check.json`, `sculpt_attribution.json` | First two have neither key; last two `inputs` only. Unchanged since audit 1. | medium | Hephaestus brief |
| 4 | 1 | `analysis/yaw_room.py:72`, `analysis/shoulder_fall_arc.py:77` | Station `"293.4"` (ledger `length_mm: 293.42`) and `MEMO70_LENGTHS_MM` 185.9/176.4/166.9 retyped again at k 1.051120 in 7183b64 (memo 113b): third hand pass. | low | Hephaestus brief |
| 5 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml` | `rationale` and a `source` note type ceilings 64.0/73.2/24.1/25.4 and demands 15.99/18.30/6.02/6.34 N m, copies of `data/drives/jnt.shoulder.json#/ports` (pitch 15.9917, roll -18.3043). Correct today. | low | Hephaestus brief |
| 6 | 1 | `data/envelope/reference_densities.json:3` | `note`: "edition and page are blank until Joe fills them"; lines 5-6 hold `"edition": "5"`, `"page": "71"`. Unchanged since audit 1. | low | Hephaestus brief |
| 7 | 2 | `tools/state/__init__.py:180` | `_xfails` matches only `pytest.mark.xfail` decorators; `tests/test_bias.py:63` uses `@GAIN_ORDER_XFAIL` (strict, :36). STATE lists 4 xfails, source has 5. See Detail 7. | medium | Hephaestus brief |
| 8 | 2 | `docs/audits/audit2-open-carryovers.md`, `docs/memos/memo98b-agent-team-part-b.md` | `git grep -l` on Joe's Windows username prints these two files (the repo is public). The README copy was removed in 636ddb3. Joe's open question whether to leave them. | low | Joe |
| 9 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 10 | 3 | `CLAUDE.md:19` | "A no-op still runs the 3 files the tracer cannot follow"; `docs/STATE.md`: "untraceable, run every time: 6 files" (adds `test_landmark_picker`, `test_roadmap_viewer`, `test_roadmap_viewer_ui`, `test_testkit_share`). | low | Hephaestus brief |
| 11 | 3 | `CLAUDE.md:21` | `--all` "about 20 minutes ... each bound by test_shoulder_packaging.py's own time". Memo 114:15 split it (963 s to 433 s cloud); memo 113c:91 measured 1255.3 s, all 214 files, 12 workers. See Detail 11. | low | Hephaestus brief |
| 12 | 3 | `CLAUDE.md:9-10` | Both "Current brief" lines name finished briefs: `actuator-map-brief.md` (PR #88, 2bcf9f6) and `roadmap-brief5.md` (PR #123 merged, 08677e8). | low | Joe |
| 13 | 3 | `docs/STATE.md:3` | `STATE: base 63f36a120b22`, 4 commits behind the base; says `Roadmap: 228 nodes`, `fy roadmap validate` now prints 229. 4eeddca and e591e85 committed without `fy state`. | low | Joe |
| 14 | 5 | `sim/scripts/ankle_gain.py:259,362` | Inline ISB-to-model turn `np.array([off[0], -off[2], off[1]])`, a third copy of `registry.ISB_TO_SEGMENT`'s rotation; the workbench copy (audit 2 rank 10) now goes through the registry. | low | Hephaestus brief |
| 15 | 5 | `analysis/diag_arm_anchors_b.py`, `sim/scripts/frame_offset_diag.py`, `sim/scripts/validation/sprint1/*.py` (3), `tools/run_viewer.py` | Stem named in no tracked file outside memos, briefs and audits. 6 of audit 2's 7; `retarget_report.py` is now named in `decisions/0050`. No new orphan among added files. | low | Joe |

## Since the previous audit

- Rank 1 (4 envelope JSONs without `inputs`): changed: `corridor_result.json` deleted (5a23445, memo 115), `reservations_result.json` deleted (78ce5bc), `column_result.json` added with the same gap. Now rank 2.
- Rank 2 (4 envelope JSONs without `generated_by`/`inputs`): still open (now rank 3).
- Rank 3 (k-dependent figures typed in analysis code): still open (now rank 4); moved by hand again in 7183b64.
- Rank 4 (`reference_densities.json` note): still open (now rank 6).
- Rank 5 (absolute path in `cad/workbench/README.md`): fixed (636ddb3). The username survives in two other files (now rank 8).
- Rank 6 (13 roadmap warnings): fixed. `fy roadmap validate`: `0 errors, 0 warnings; 229 nodes`.
- Rank 7 (`bench/` row): still open (now rank 9).
- Rank 8 (CLAUDE.md memo-only timing): fixed (b9996dc): the line now cites memo 99b's 160.2 s and 161.9 s.
- Rank 9 (stale "Current brief" lines): still open (now rank 12); changed: the architecture line moved to `roadmap-brief5.md`, which has also finished.
- Rank 10 (workbench `to_isb` private rotation): fixed. `tools/cad/workbench.py:206` returns `np.asarray(v) @ registry.ISB_TO_SEGMENT`. Its third copy in `ankle_gain.py` remains (now rank 14).
- Rank 11 (7 unreferenced scripts): changed: 6 remain (now rank 15).
- Rank 12 (`DEG` duplicate): fixed. `analysis/arm_speed_sources.py:27` imports `RAD_PER_DEG` from `cad.units`.

Commits from ca212b13e985 to e591e856d780: 128 (`git rev-list --count ca212b13e985..e591e856d780`).

## Detail

1. Reproduce: for each `data/envelope/<seg>.yaml, (a - b) l` in `bodyplan/allowances.yaml`, read `skin_volume_l` and `inner_volume_l.t5` from that ledger. Typed against ledger: head_neck 3.7893/2.9681 vs 3.7866/2.9659; upper_arm_R 1.1115/0.8351 vs 1.111/0.8346; forearm_R 0.6288/0.4265 vs 0.6275/0.4257; thigh_R 6.4315/5.5819 vs 6.4231/5.5739; shank_R 2.4762/1.9425 vs 2.4731/1.9402; hand_R and foot_R match. The ledgers were rebuilt in bde6080 (memo 113b, k 1.051120); the allowances' rows date from memo 110. The wall volume changes by at most 0.0008 l (thigh: 0.8496 vs 0.8492 l), so each `mass_kg` is off by under 1 g; the rows are `confidence: estimate`. The finding is the mechanism: a typed copy of a generated number with no hash, in a file that feeds the board's mass and centre-of-mass lines. Owner Joe, since allowances are his numbers (CONVENTIONS row for `bodyplan/allowances.yaml`); the alternative is a Hephaestus brief to compute shell-skin mass from the ledger.

2. Reproduce: a Python loop over `git ls-files 'data/*.json' 'data/**/*.json'`, json-load each, print those lacking `generated_by` or `inputs`. 12 files: the 3 of rank 2 (`gen -`), the 4 of rank 3, and 5 that CONVENTIONS lists as authored or transcribed (`body_density.json`, `dumas2015_table1_female.json`, `reference_densities.json`, `data/makehuman/mhm_sources.json`, `ruler_measures.json`), not filed. All of `data/skeleton/*.json`, `data/drives/*.json`, `data/shoulder/*.json`, `data/characterization/*.json`, `bodyplan/derived/level0.json` and `cad/workbench/params.json` carry both keys.

7. `tools/state/__init__.py:169-180`: `_xfails` walks the AST and accepts a decorator only when it is an `ast.Attribute` with `attr == "xfail"` or a call whose `func.attr == "xfail"`. `tests/test_bias.py:36` binds `GAIN_ORDER_XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError, reason=(... owner Joe; remove when the hold's gain dependence is explained; review 2027-01-09))` and `:63` applies it as `@GAIN_ORDER_XFAIL`, an `ast.Name`. `docs/STATE.md` "Known failing (xfail)" lists `test_agents_toy`, `test_drives_shoulder`, `test_shoulder_packaging`, `test_yaw_room`: 4. Memo 113c:91 counted 5 xfailed in its full run. The marker itself carries owner, removal condition and review date, so the test is compliant; the ledger of known reds that STATE exists to give is not complete. Medium: misleads every reader of STATE.

11. `CLAUDE.md:21`: "1165 s with 12 workers ... at memo 99b, 1223 s with 20 at memo 99, each bound by `test_shoulder_packaging.py`'s own time (1162 s and 1220 s)". `docs/memos/memo114-test-speed-up.md:15`: "Shoulder packaging build: 963 s → 433 s on 4 cloud cores ... Before, it alone set your PC's 1301 s"; `:22`: PC "not measured yet", estimate about 800 s at 12 workers. `docs/memos/memo113c-rulings-on-113b.md:91,103`: "ran all 214 files fresh: 1255.3 s". So the latest PC measurement is 1255.3 s (memo 113c, before the split), and the bound named is gone. CLAUDE.md:14 lets Code update timing figures when a memo measures new ones.

13. Not a finding; the evidence for "no drift". `git clone /home/user/freyja /tmp/fyc`, checkout e591e856d780, then `python tools/fy roadmap build` ("229 nodes | frontier 28 | errors 0"), `python tools/fy thread build` ("74 files, 0 changed"), `python tools/fy runs digest`, `python tools/fy runs envelope`: `git status --porcelain` empty for all four. `python tools/fy bodyplan build` changed `bodyplan/STATUS.md` and `level0.json` only by dropping the centre-of-mass line ("no model was read ... mujoco missing"): an environment gap in the container, not drift. `fy cad workbench` did not run (scipy missing). The three generator-only commits since audit 2 (150ad1a, 12cc455, 96f197b) are consistent with these rebuilds.

## Not reached

- Criterion 4 (test-time regressions from the nightly run): `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed. `docs/STATE.md` says "last fy test --all: none recorded in this clone".
- `fy test`, `fy state` and `fy build` were not run. `fy bodyplan build`'s centre-of-mass part and `fy cad workbench` could not be checked in the scratch clone (no mujoco, no scipy); the envelope, shoulder, drives, characterization and skeleton generators were not rerun (envelope cache and raw meshes not pulled).
- `fy roadmap validate` (0 errors, 0 warnings, 229 nodes) and `fy thread validate` (36 records, 2 work items, errors 0, warnings 0) ran with the container's Python; `git status --porcelain` stayed clean.
- Thread records and requirements: `git log -p ca212b13e985..HEAD -- thread/records requirements` adds no `status: active`; all 13 requirement records are `proposed`. Decisions 0048 to 0053 were sampled for provenance, not read in full.
- Catalog: 55 actuator sheets each carry a `product_url`; the curves, brakes and reducers were not checked against datasheets.
- The known reds and parked xfails in `docs/STATE.md` and memo 120b are not re-reported.
