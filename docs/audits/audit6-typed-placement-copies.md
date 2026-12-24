# Audit 6: typed placement copies

Base: origin/main at 460bacffca23. Previous audit: docs/audits/audit5-experiments-on-main.md (base 9a5d80ba82bc). Nightly log: absent.
Auditor: Heimdall (Opus 5.6), from docs/agents/heimdall-prompt.md.

## Summary

- 20 findings, none high, 5 medium. 165 commits since audit 5 (the walking controller, Harmonia level 1, the shoulder adduction map, the human look, Claude in Fusion).
- The backlog moved: of audit 5's 22 findings, 15 are fixed, 1 needs no more work, 1 changed, 5 are still open. Memos 135, 135b, 135c and 146 did it.
- New, rank 1: Harmonia's placement rules use a shoulder ball radius of 28.55 mm. The current value is 28.94. It is in 67 of the 69 thorax placements, and it was already out of date when typed. The error is 0.39 mm against a best plan that is 15.7 mm short, so I expect no verdict to change, but I did not rerun it.
- New, rank 2: the joint positions in the same file are also typed. They are right today, and nothing fails if the model moves.
- New, rank 5: the 1.4 m/s walking pass depends on a contact rule that `gates.yaml`, the file that claims every threshold, does not hold. You approved the 2 ms; the builder chose the 0.1 mm height.
- Generated files agree with their generators: 10 rebuilds in a scratch clone changed nothing, and every checked input hash holds. Criterion 4 not reached.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/placement.yaml:68-69` | `radius: 28.55`, "radius from data/shoulder/fall_arc.json"; that file and its home `room.json#/ball/R_B_mm` say 28.94. Stale when typed. In 67 of 69 thorax runs. See Detail 1. | medium | Hephaestus brief |
| 2 | 1 | `bodyplan/placement.yaml:78-141`, `analysis/placement_gates.py:19` | Neck, shoulder and hip centres and adr-0025's axis typed (10 places). Correct today; no test in `tests/test_placement*.py` compares them with the model. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml` | Ceilings and demands typed from `data/drives/jnt.shoulder.json`; record `active`. Correct today, unguarded. Unchanged; queued by memo 146. | low | Hephaestus brief |
| 4 | 1 | `sim/scripts/gait_spatiotemporal.py:61`, `sim/scripts/retarget.py:32` | Winter fractions 0.530 and 0.491, no edition or page; 0.491 also feeds the gait loads. Unchanged; queued by memo 146. | low | Hephaestus brief |
| 5 | 2 | `sim/scripts/protometrics.py:62-69`, `sim/scenarios/proto/gates.yaml:1` | `gates.yaml` claims "every pass threshold"; the contact rule (2 ms, 0.1 mm, 20 ms, 1 N) is only in code. Without it all 6 M4 runs fail. See Detail 5. | medium | Joe |
| 6 | 2 | `tests/test_proto_step.py:868,2052` | Two strict xfails name no owner, no removal condition and no review date (CONVENTIONS 7 asks for all three). `docs/STATE.md` prints both. | medium | Hephaestus brief |
| 7 | 2 | `bodyplan/derived/level1.json`, `bodyplan/PLACEMENT.md:1` | No `inputs` key, only `level0_inputs`; the board's banner names no inputs and no hash (CONVENTIONS 4). A changed placement run leaves no mark. See Detail 7. | medium | Hephaestus brief |
| 8 | 2 | `CONVENTIONS.md` (Layout, `data/` row) | No row names `data/hip/` or `data/design_rules/` (`grep` prints nothing); `hjc_ap.json` and `hjc_lateral.json` are generated, the row's kind is "imported". | low | Joe |
| 9 | 2 | `experiments/dg-005` to `dg-014`, `status.json` | All 5 merged goals say `phase: j2-awaiting-joe`; the schema has `closed`. The folder is read-only after the merge, so nothing can close it. See Detail 9. | low | Joe |
| 10 | 2 | `docs/memos/memo129-assets/` | 107.6 MB of recordings, 44 % of all tracked bytes (241.8 MB). No rule covers recordings beyond 4 MB each. See Detail 10. | low | Joe |
| 11 | 2 | `docs/briefs/ariadne/shoulder-fall-arc-brief.md:177`, `docs/memos/memo46-rerun-plan-and-xfail-listing.md:20` | Absolute clone path `C:\Users\Joe\...` in two tracked files; memo 146 cleaned three others. Missed by audits 1 to 5. | low | Joe |
| 12 | 2 | `experiments/dg-006-spine-column-r2/reviews/review-2.md:171` | Absolute path `/home/user/freyja-athena-...` in an unedited Athena review. Unchanged. | low | no action |
| 13 | 2 | `CONVENTIONS.md:35` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 14 | 3 | `CLAUDE.md:21,23` | "9 in the cloud" untraceable files; `docs/STATE.md` lists 11. Newest full cloud run, 5852.6 s for 258 files at 4 workers (memo 129j), is not there. | low | Hephaestus brief |
| 15 | 3 | `CLAUDE.md` (Commands) | The current Ariadne brief is the controller's, but `git grep` finds no `fy proto`, `fy look`, `fy drive`, `fy characterize` or `bodyplan place` in it. | low | Joe |
| 16 | 3 | `docs/agents/heimdall.md:11` | Charter: "on Sonnet". Audit 5 ran on Opus 5.5 and this one on Opus 5.6; the schedule uses the project's default model. | low | Joe |
| 17 | 5 | `sim/controllers/wbc_balance.py:22,83`, `wbc_step.py:189`, `sim/scripts/protorecord.py:55`, `metrics.py:70` | `_smooth5` equals `smoothstep5` token for token; the convex hull is written three times. No wrong number shown. See Detail 17. | low | Hephaestus brief |
| 18 | 5 | `sim/scenarios/proto/stand.yaml`, `step.yaml`, `walk-0p5.yaml`, `walk-1p4.yaml` | One controller parameter set typed four times, about 250 lines each. A test in `tests/test_proto_step.py` holds them equal, so a miss fails. | low | Hephaestus brief |
| 19 | 5 | `sim/scripts/validation/sprint1/thigh_check.xml` | Its only reader was deleted in ce691569; `git grep -l thigh_check` prints two memo files. Memo 146 finding 3 names it. | low | Joe |
| 20 | 5 | `experiments/dg-007-spine-column-r3/package/r2/package/` | 14 files byte-identical to dg-006's package, vendored for Athena's self-contained package. Unchanged. | low | no action |

## Since the previous audit

Against audit 5:

- Rank 1 (typed ledger volumes in `allowances.yaml`): fixed. 48911f8c replaced the seven typed masses with `wall_kg_per_l`, computed at every build.
- Rank 2 (3 envelope JSONs without `inputs`): fixed (memo 135). All three carry `inputs` and `input_files`; every hash holds.
- Rank 3 (4 envelope JSONs without banner keys): fixed for `v2_prediction.json` and `leg_R_trial.json` (memo 135b). `v2_check.json` and `sculpt_attribution.json` still lack `generated_by`, and Joe had them labelled historical in `data/envelope/README.md` (memo 135c). No more work.
- Rank 4 (k-dependent constants in two analyses): fixed (memo 135); both read the ledger.
- Rank 5 (torque-ceiling copies): still open (now rank 3).
- Rank 6 (two Winter fractions): still open (now rank 4).
- Rank 7 (`reference_densities.json` note): fixed (815b1473).
- Rank 8 (experiments on main): fixed. The CONVENTIONS row now matches the practice (memo 146).
- Rank 9 (`fy state` xfail list): fixed. `_xfails` follows module-level names, and `docs/STATE.md` lists `GAIN_ORDER_XFAIL`'s test.
- Rank 10 (Windows username in 3 files): fixed in those three (memo 146).
- Rank 11 (memo 134's absolute paths): fixed (memo 146). Two older files with a clone path were missed (now rank 11).
- Rank 12 (memo 131's heading): fixed (memo 146).
- Rank 13 (dg-006 review path): still open (now rank 12).
- Rank 14 (`bench/` row): still open (now rank 13).
- Rank 15 (spine files against their meshes): fixed. Memo 135b found them current against the primary PC's meshes; memo 135c changed `spine_diff.json`'s zero gaps. Not checkable here, because the meshes are gitignored.
- Rank 16 (untraceable count): changed. `CLAUDE.md` was corrected to 7 and 9 at memo 135; `docs/STATE.md` now lists 11 (now rank 14).
- Rank 17 (`--all` timing): fixed at memo 135. A newer full cloud run exists (rank 14).
- Rank 18 (Ariadne brief line): fixed. It names `controller-prototype-brief1.md`.
- Rank 19 (STATE behind main): fixed. Its base f7100f700f19 is 2 commits behind, and only itself and memo 129k differ.
- Rank 20 (`ankle_gain.py` rotation copy): fixed (memo 135).
- Rank 21 (6 unreferenced scripts): fixed, deleted in ce691569. One leftover file (now rank 19).
- Rank 22 (vendored r2 package): still open (now rank 20).

Commits from 9a5d80ba82bc to 460bacffca23: 165 (`git rev-list --count 9a5d80ba82bc..460bacffca23`).

## Detail

1. `bodyplan/placement.yaml:65-70`: the `fall-sweep` reserve is two capsules of `radius: 28.55, length: 79.1`, source "a capsule from the shoulder joint inwards, of the tenant's volume; radius from data/shoulder/fall_arc.json". `data/shoulder/fall_arc.json#/R_B_mm` is 28.94, read from `data/shoulder/room.json#/ball/R_B_mm`, also 28.94. 28.55 was memo 96's value: `git show <c>:data/shoulder/room.json` gives R_B_mm 28.55 at 9667f0c1 and 28.94 at fc889eb8, the commit that wrote `placement.yaml`. The length follows from the radius, since two capsules must hold the tenant's 0.6 l (they hold 0.600), so both numbers move together. Reach: 67 of 69 runs with `segment: seg.thorax` carry the reserve in `fixed`; it is among the binding rules in 7. Size: 0.39 mm of radius and a slightly shorter capsule. The best plan is at -15.7 mm, so a flip is unlikely; not rerun, because the runs need the envelope cache. Medium and not high for that size: the shape is itself tagged an estimate.

2. Typed in `placement.yaml`: the CJC `[-43.187, 0, 0]` (line 78); the SJC `[-26.11, -192.47, -77.63]` (line 90, and x and z again in lines 68-69); adr-0025's axis `[-0.438, -0.571, 0.694]`; the hip centre `[0, -87.8, -97.754]` (lines 120, 121, 134, 141). `analysis/placement_gates.py:19` types the hip centre again. Checked against `sim/models/freyja.xml` (oracle x = model x - 43.187), `fall_arc.json#/sjc_mm` (17.076 - 43.187 = -26.11) and `axis_search.json#/basins/1/u1`: all correct to the digits typed. `tools/placement/rules.py:187` takes `point` as written. `runs.segment_inputs` hashes the envelope, so a moved joint would rerun every placement, around the old points. CONVENTIONS section 1 calls such a copy a bug even while it is correct. The same class of copy produced rank 1.

5. `sim/scenarios/proto/gates.yaml:1`: "Prototype controller gates: every pass threshold, written before the run"; its scuff rule is `min_contact_episode_s: 0.10`. What counts as an episode is decided by `CONTACT_RELEASE_N` 1.0, `CONTACT_MERGE_S` 0.02, `CONTACT_BLINK_S` 0.002 and `CONTACT_BLINK_LIFT_M` 0.0001 in `protometrics.py`. The last two came with memo 129j. That memo is open about it: "under the old strict count all six runs would have failed the scuff rule", and "2 ms is yours, 0.1 mm of height is mine", chosen as seven times the largest gap seen. Joe approved ignoring gaps under 2 ms on 2026-12-23 and merged the rest. `grep -niE "blink|under 2 ms"` over CONVENTIONS, the controller brief, `sim/scenarios/README.md` and the result schema prints nothing. The results do print the strict count beside the new one. Owner is Joe because only he edits `gates.yaml`: name the rule there, and confirm or replace the 0.1 mm.

7. `python -c` over `level1.json`'s top-level keys: contents, counts, generated_by, level0_inputs, missing, placed, plans, schema. It is built from `placements/*.json` as well, whose hashes it does not record. A test (`test_the_board_is_what_the_runs_say`) rebuilds it, so a stale board does fail `fy test`; the gap is the banner, not a wrong board. `fy bodyplan place --board` in a scratch clone reproduced both files byte for byte.

9. `experiments/*/status.json` for dg-005, dg-006, dg-007, dg-010 and dg-014 all read `j2-awaiting-joe`. The Agents tab reads this file on goal branches, and a later session reading it on `main` is told Joe still owes an answer on goals he merged. `docs/agents/daedalus.md` ends at that phase, and nothing sets `closed`. The read-only rule of memo 146 now forbids the edit on `main`. Joe's call: close before the merge, or treat merged as closed.

10. `git ls-files -z docs/memos/memo129-assets | xargs -0 du -cb | tail -1`: 107,593,888 bytes; all tracked files: 241,838,983. All of it came since audit 5. CONVENTIONS caps one recording at 4 MB and sets no total. Git keeps every version, so deleting later does not shrink a clone.

17. Found with an AST comparison of function bodies over tracked `.py` files outside `tests/` and `experiments/`: `wbc_balance.smoothstep5` and `wbc_step._smooth5` match exactly. `convex_hull` in `wbc_balance.py` and `protorecord.py` is the same monotone chain, and `metrics.py` has a third. The metric side keeping its own copy, apart from the controller it judges, may be deliberate; no comment says so. Older identical helpers (`_yaml`, `render`, `inputs_hash`, `_f` and similar across `analysis/` and `sim/scripts/`) exist and are not filed.

Scratch rebuilds (the evidence for "no drift", not a finding): a clone at 460bacffca23 with `requirements.txt` in its own environment. `fy roadmap build`, `thread build`, `runs digest`, `runs envelope`, `bodyplan build` (this time with mujoco, so the centre-of-mass part ran), `bodyplan place --board`, `cad workbench`, `drive map jnt.shoulder`, `characterize upper_arm` and `envelope skin` left `git status --porcelain` empty. A second script compared every path-and-hash pair inside tracked JSON (runs, sweeps, gait, stamps, placements and experiments left out) with the tree: 24 of 25 files hold, all 14 controller results among them. The one mismatch, `cad/sidecars/part.arm.upper_member.json`, is by design: `tools/cad/mesh.py:5` hashes the mesh's rounded integers, not the file's bytes.

## Not reached

- Criterion 4: `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed.
- `fy test`, `fy state` and `fy build` were not run. The rebuilds above ran only in a scratch clone outside the checkout.
- The controller gates were not rerun; their results were checked by input hash only. The placement runs, the shoulder, fall and envelope analyses, the adduction map and the skeleton fits were not rebuilt: they need the envelope cache, the fitted meshes or the Camargo arrays.
- `fy roadmap validate` (0 errors, 0 warnings, 316 nodes) and `fy thread validate` (36 records, 2 work items, rework 1, errors 0, warnings 0) ran; `git status --porcelain` stayed clean.
- No thread or requirement record changed since audit 5. The one new decision, 0043, is `proposed`. Its 47.1 degrees was not checked on the paper's page; the record says so itself.
- `experiments/` was checked for paths, duplicates and status, not for the provenance of its research numbers (Athena referees those). The controller's gains, tagged "by trial" in the scenario files, were not judged.
- The 2 failing tests in `docs/STATE.md` are the known cloud font reds (memo 129k) and are not re-reported.
