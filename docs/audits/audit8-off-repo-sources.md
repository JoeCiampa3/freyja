# Audit 8: off-repo sources

Base: origin/main at 68f18a3f78a7. Previous audit: docs/audits/audit7-unmerged-sources.md on branch audit/7, not merged (base 49c8efa25bda). Nightly log: absent.
Auditor: Heimdall (Opus 5.6), from docs/agents/heimdall-prompt.md.

## Summary

- 29 findings, none high, 8 medium. 22 commits since audit 7. No wrong result found in what I could check.
- New, ranks 2 and 3: the new body rests on two inputs nobody can check from the repo. The skin-depth table names its sources only as "Lipometer" or "ultrasound", and the scan bones that set the shoulder joint, with the scripts that made them, are outside the repo. Fix both before the switch to the new body (draft PR 199) merges.
- Changed, rank 19: the saved arm-movement loads no longer match the controller. I reran 8 of 70: shoulder roll motor load up 0.2 %, elbow 8.386 against 8.365 N m (design 8.5). Too small to matter, but audit 7 still found them identical.
- Worse, rank 20: `docs/STATE.md`, which every session reads first, is now 65 commits behind (43 at audit 7).
- Audits 6 and 7 are not merged. None of audit 7's 23 findings is fixed: 20 are unchanged, 3 changed (two of them for the worse).
- Four of your parked tests are due for review on 9 and 11 January: `test_bias`, `test_agents_toy`, `test_shoulder_packaging` g5 and `test_yaw_room` ga2.
- Generated files agree with their generators in all 13 rebuilds. Criterion 4 not reached.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/fitouts/`, `bodyplan/splits/`, `analysis/shoulder_motor_class.py:45-46` | 119 live tenants cite a memo not on `main` (143: 101, 137: 17, 170: 12, 168: 4, 169: 1). Was rank 1, unchanged. See Detail 1. | medium | Joe |
| 2 | 1 | `data/envelope/skin_depth/skin-depths.csv` | 37 depths, no author, title, DOI or URL in any `source` cell; 12 name only "Lipometer". Record 0065 D1 stands on it. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `data/skeleton/skeleton_refit.json`, `data/skeleton/ATTRIBUTION.md:32-44` | Shoulder joint 24.5, 1365.5, 168.6 comes from an STL set whose making scripts "stay outside the repo"; no location or per-file hash. See Detail 3. | medium | Hephaestus brief |
| 4 | 1 | `bodyplan/placement.yaml:132-133` | `radius: 28.55`; `data/shoulder/fall_arc.json` says 28.94. In 89 of 200 placement files, 28.94 in none. Was rank 2, unchanged. See Detail 4. | medium | Hephaestus brief |
| 5 | 1 | `bodyplan/placement.yaml:142-427`, `analysis/placement_gates.py:19`, `analysis/pelvis_bone.py:27` | Joint centres and adr-0025's axis typed. PR 199 moves joints and nothing here follows. Was rank 3; two new copies. See Detail 5. | medium | Hephaestus brief |
| 6 | 1 | `drives/jnt.shoulder.yaml:97` | Roll preload 320 N, "not yet seen by Joe; 280 before, approved by Joe". Unchanged. Memo 172c asks for 340 on the new body, so settle both at once. | low | Joe |
| 7 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml:17` | "pitch 13.09, roll 16.66, yaw 7.86" typed in the note of an `active` record. Correct today. Unchanged. | low | Hephaestus brief |
| 8 | 1 | `sim/scenarios/proto/gates.yaml:37-39` | Shoulder limit 37 = "2 x 18.30, the largest port peak"; the map gives 16.66, so 33.3. `arm_limits` also judges it. Unchanged. | low | Joe |
| 9 | 1 | `docs/memos/memo129-assets/floors_129u.json` | No `generated_by` or `inputs`, and no command remakes its floor results; 4 more JSON there are the same. See Detail 9. | low | Hephaestus brief |
| 10 | 1 | `sim/scripts/gait_spatiotemporal.py:61`, `sim/scripts/retarget.py:32` | Winter fractions 0.530 and 0.491, no edition or page; 0.491 also feeds the gait loads. Unchanged. | low | Hephaestus brief |
| 11 | 2 | `bodyplan/PLACEMENT.md`, `PICKS.md`, `SLOTS.md`, `derived/level1.json`, `sim/scenarios/proto/learned.yaml` | No inputs hash in the banner (CONVENTIONS 4); also `PROTO_LOADS.md` and two `data/sensors/` files. Same 8 files, unchanged. | medium | Hephaestus brief |
| 12 | 2 | `docs/memos/memo129-assets/` | 181.2 MB in 137 files, about 52 % of all tracked bytes. Was 178.8 MB in 129. No rule caps the total. | low | Joe |
| 13 | 2 | `experiments/dg-005` to `dg-014`, `status.json` | All 5 merged goals say `phase: j2-awaiting-joe`; the folder is read-only on `main`, so nothing can close them. Unchanged. | low | Joe |
| 14 | 2 | `CONVENTIONS.md` (Layout) | No mention of `data/hip/`, `data/design_rules/` or the new `tools/skeleton/girdle.py` and `placed.py` (`grep -c` prints 0 for each pair). | low | Joe |
| 15 | 2 | `docs/briefs/ariadne/shoulder-fall-arc-brief.md:177`, `docs/memos/memo46-rerun-plan-and-xfail-listing.md:20` | Clone path `C:\Users\Joe\...`; `docs/memos/memo154-assets/adduction.py:4` has `/tmp/wt`. Unchanged. | low | Joe |
| 16 | 2 | `docs/memos/memo172-female-skeleton-refit.md:1`, `memo172b` | STATE line says "tests: see the end", no brief hashes or counts. CLAUDE.md asks every memo to open with its `fy state` line. | low | no action |
| 17 | 2 | `experiments/dg-006-spine-column-r2/reviews/review-2.md:171` | Absolute path `/home/user/freyja-athena-...` in an unedited Athena review. Unchanged. | low | no action |
| 18 | 2 | `CONVENTIONS.md` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 19 | 3 | `data/shoulder/arm_runs/*.json`, `sim/benchmarks/proto_arms*.json`, `proto_bodies_all.json`, `proto_learned.json` | Older controller's hashes, no tool says so. 8 reruns now differ: roll motor 16.662 to 16.692 N m, elbow 8.365 to 8.386. See Detail 19. | medium | Hephaestus brief |
| 20 | 3 | `docs/STATE.md` | Base 0d13e4903143, 65 commits and 286 files behind. 5093 tests, memo 129u has 5335; lists an xfail that is gone. See Detail 20. | medium | Hephaestus brief |
| 21 | 3 | `CLAUDE.md` (Commands, Test) | "9 in the cloud" untraceable files; `docs/STATE.md` lists 11. Memo 129j's 4-worker cloud run (5852.6 s, 258 files) is missing. Unchanged. | low | Hephaestus brief |
| 22 | 3 | `analysis/yaw_room.py:543` | Output key `ledger_cheb_r_t5_mm` now reads `cheb_r_{ledger.INNER}_mm`. Same value today; on the new body the key would hold the regional cover, not 5 mm. | low | Hephaestus brief |
| 23 | 3 | `CLAUDE.md` | No `fy proto`, `fy look`, `fy drive`, `fy characterize` or `bodyplan place`/`picks`/`slots`; says "the two `Current ... brief` lines", there are three. Unchanged. | low | Joe |
| 24 | 3 | `docs/agents/heimdall.md:11` | Charter: "on Sonnet". Audits 6 to 8 ran on Opus 5.6. Unchanged. | low | Joe |
| 25 | 5 | `sim/controllers/wbc_step.py:196`, `sim/scripts/protorecord.py:55`, `tools/placement/slots.py:191`, `analysis/yaw_concepts.py:192` | 14 groups of functions with identical bodies; the convex hull is also written three times. See Detail 25. | low | Hephaestus brief |
| 26 | 5 | `sim/scenarios/proto/` (`stand`, `step`, `walk-0p5`, `walk-1p4`, `turn`, `payload`) | Controller parameters typed six times, 299 to 377 lines each; the 15 lines of memos 129t and 129u went into all six. Was 284 to 362. | low | Hephaestus brief |
| 27 | 5 | `analysis/overlap_recheck.py`, `analysis/diag_elbow_anchor.py` and `_build.py` | One-off scripts of memos 148 and 43; no other code or test names them. `diag_elbow_anchor.py:72` copies `arms.py:127`. | low | Joe |
| 28 | 5 | `sim/scripts/validation/sprint1/thigh_check.xml` | Its only reader was deleted in ce691569. Unchanged. | low | Joe |
| 29 | 5 | `experiments/dg-007-spine-column-r3/package/r2/package/` | 14 files byte-identical to dg-006's package, vendored for Athena. Unchanged. | low | no action |

## Since the previous audit

Against audit 7 (branch `audit/7`, unmerged):

- Rank 1 (memos not on `main`): still open (now rank 1). Same 119 tenants, same memos.
- Rank 2 (shoulder ball 28.55): still open (now rank 4). `bodyplan/` has not changed.
- Rank 3 (typed joint centres): still open (now rank 5), two copies more.
- Rank 4 (roll preload): still open (now rank 6).
- Rank 5 (torque-ceiling copies): still open (now rank 7).
- Rank 6 (shoulder limit 37): still open (now rank 8).
- Rank 7 (Winter fractions): still open (now rank 10).
- Rank 8 (banners without a hash): still open (now rank 11).
- Rank 9 (recordings): still open (now rank 12), 2.4 MB more.
- Rank 10 (goal phases): still open (now rank 13).
- Rank 11 (`data/hip/`, `data/design_rules/`): still open (now rank 14), two new modules with it.
- Rank 12 (clone path): still open (now rank 15).
- Rank 13 (dg-006 review path): still open (now rank 17).
- Rank 14 (`bench/` row): still open (now rank 18).
- Rank 15 (older-controller results): changed: the reruns are no longer identical (now rank 19).
- Rank 16 (`docs/STATE.md`): changed: 65 commits behind, was 43 (now rank 20).
- Rank 17 (`CLAUDE.md` timings): still open (now rank 21).
- Rank 18 (commands missing in `CLAUDE.md`): still open (now rank 23).
- Rank 19 (charter's model): still open (now rank 24).
- Rank 20 (duplicate helpers): changed: now counted over the whole repo (now rank 25). The code it named is unchanged.
- Rank 21 (parameter set typed six times): still open (now rank 26), 15 lines longer in each.
- Rank 22 (`thigh_check.xml`): still open (now rank 28).
- Rank 23 (vendored r2 package): still open (now rank 29).

Commits from 49c8efa25bda to 68f18a3f78a7: 22 (`git rev-list --count 49c8efa25bda..68f18a3f78a7`).

## Detail

1. Counted by reading every fit-out and split under `bodyplan/`, skipping retired ones, and looking for each cited memo in `docs/memos/`. Memos 137 and 143 are on unmerged branches. Memos 157, 159, 168, 169 and 170 are in no branch's `docs/memos/` (`git log --all --diff-filter=A` over that path). `git diff --stat 49c8efa25bda 68f18a3f78a7 -- bodyplan` prints nothing. `WHEEL_MM` and `REACH` in `analysis/shoulder_motor_class.py` come from memo 152, also unmerged; memo 172c says they are not updated for the new body. Joe's call: commit the five light memos, and merge or replace 137, 143 and 152.

2. `grep -ciE 'doi|http|\b(19|20)[0-9]{2}\b' skin-depths.csv` prints 3, and all three hits are "Joe 2026-12-11". Typical cells: "Lipometer"; "ultrasound on one gymnast at the brachioradialis"; "Saudi women n 110 CBCT". Eight rows honestly say no source was found, and every row has a grade, so the table does not pretend. But CONVENTIONS 1 asks for a citation, and none of the measured rows can be looked up. No memo lists the papers either: `git grep -il lipometer` finds only the CSV. `skin-regions.json` has no script or author for its 37 vertex lists. Nothing on `main` uses the table for a result yet, since the v3 body keeps the flat 5 mm. After the switch it sets the inner skin of every segment (memo 172c: pelvis 103 to 111 % full). The reference list exists in the project's own research document; it needs to come into the repo.

3. `ATTRIBUTION.md` names the CT set and its paper properly. The step between is missing: BodyParts3D meshes were moved onto her CT surfaces, ribs mirrored, cartilage carried along, by scripts that "stay outside the repo (CLAUDE.md rule 8)". Rule 8 keeps raw datasets out, not scripts. `skeleton_refit.json` holds one 12-hex hash over the STLs and everything else, so a changed set is noticed, but nothing says which file changed or where the set is. The result is about to be typed into the sheet as the model's shoulder joint and arm length (memo 172b's table), and CONVENTIONS 1 wants "a script path that reproduces it" for that. The memo gives the joint 6 to 11 mm of uncertainty. Not rerun: I did not have the set.

4. `data/shoulder/fall_arc.json#/R_B_mm` is 28.94. The error is 0.39 mm and audit 7 found the best affected layout 7.9 mm short, so no verdict should change. On the new body the ball becomes 27.0 (memo 172c, finding 9), so the typed radius would then be 1.55 mm too large. The placement search has to rerun for the switch anyway; that is the cheap moment to read the value from the file.

5. New copies: `analysis/skeleton_refit.py:40` `SOLE_MM = 9.96` is `mesh_ref_y` of `cad/workbench/params.json`, and `tools/skeleton/girdle.py:26` `COVER_MM = 7.0` is `skin-depths.csv`'s `side_ribs`. Both are right today. The old copies equal the model today: `git diff --stat 49c8efa25bda 68f18a3f78a7 -- params sim/models` prints nothing. PR 199 changes the model's shoulder and body scale, and `placement.yaml` has no generator or address that would carry that over.

9. The file has one text key, `what`, beside its numbers. The bodies half can be rerun with `fy proto selfmeasure --bodies ... --scale ...`. The floors half cannot: neither `protobodies.py` nor `protoselfmeasure.py` has an option for a bump height or a friction, so "15 mm bumps, good grip, floors 400 to 411" has no command. Memo 129u's main claim (10 of 12 on 15 mm bumps, 12 of 12 on slippery floors) rests on it, and only the tests of `wbc_ground.py` guard the code. The others: `speed_129t.json`, `balance_point_129s.json`, `limits_129r.json`, `learned_bodies_129q.json`. No sizing number depends on any of them.

19. A script compared every path-and-hash pair in tracked JSON with the tree. All official gate results hold. Eight files hold older controller hashes: `data/shoulder/arm_runs/loaded.json`, `unloaded.json`, `unloaded_332.json`, `joint_force.json`, `proto_arms.json`, `proto_arms-walking.json`, `proto_bodies_all.json`, `proto_learned.json`. Since audit 7 the controller got a new solver (8e597d8b) and floor sensing (4170e3d7 to f52ffcab). In a scratch clone I reran 8 of the 70 design movements, the largest pitch-, roll-, yaw-hinge and elbow case of `loaded` and `unloaded`. All eight completed. Largest torque per hinge, before and now, N m:

| Movement | Hinge or joint | Saved | Now |
|---|---|---|---|
| 1 kg, reach, walking, moment 4 | flexion | 18.437 | 18.450 |
| 1 kg, side, walking, moment 4 | abduction | 18.224 | 18.277 |
| 1 kg, wave, walking, moment 1 | rotation | 7.859 | 7.860 |
| 1 kg, overhead, walking, moment 2 | elbow, held 20 ms | 8.365 | 8.386 |

   Sample by sample the difference reaches 0.83 N m (flexion, 1 kg overhead). With the eight put into the drive map, the roll motor's peak goes from 16.662 to 16.692 N m, the pitch motor's stays at 13.091, and the least roll preload goes from 312.587 to 313.412 N against 320 set. So no motor choice moves. The elbow's room below its 8.5 N m design torque shrinks from 0.135 to 0.114 N m. The other 62 movements were not rerun, and one of them could be the new worst. All 70 must be rerun for the new body in any case; what is missing is a check that says "stale", which CONVENTIONS 1 asks for. `test_shoulder_arm_runs.py` passes (13 tests) on the old files.

20. `git rev-list --count 0d13e4903143..68f18a3f78a7` = 65. Last written in d04fd819 on 2026-12-25. Memos 129r to 129u each carry a fresh STATE line, so `fy state` was run at least four times without its file being committed. It lists `test_g6_the_roll_loop...` as a known xfail; 655d362f removed that mark. CLAUDE.md tells every session to read this file for "where the repo is now".

25. Found by comparing the parsed bodies of every tracked function outside `experiments/`, `tests/` and `docs/`, longer than a few lines. Physics or geometry: `area_centroid` (`diag_elbow_anchor.py:72`, `arms.py:127`), `price` (`shoulder_packaging.py:182`, `yaw_concepts.py:192`), `smoothstep5` (`wbc_balance.py:89`, `wbc_step.py:196`), `_grid` (`slots.py:191`, `space.py:150`), `_cross` (`metrics.py:66`, `protorecord.py:61`). The rest are helpers: `_snapshot`, `_default` (four copies), `inputs_hash` (two pairs), `_gmean`, `_rel`, `stale_inputs`, `write`, `_read_json`. The convex hull stands in `wbc_balance.py:22`, `protorecord.py:55` and `metrics.py:70`. `price` matters most: a fix to one actuator screen would not reach the other.

Scratch rebuilds (the evidence for "no drift", not a finding): a clone at this base with `requirements.txt` in its own environment. `fy roadmap build`, `thread build`, `runs digest`, `runs envelope`, `bodyplan build`, `bodyplan place --board`, `bodyplan picks`, `cad workbench`, `drive map jnt.shoulder`, `characterize upper_arm`, `proto loads`, `analysis/sensor_list.py` and `analysis/shoulder_motor_class.py` left `git status --porcelain` empty; `analysis/shoulder_joint_loads.py --check` says "is current". The one other hash mismatch, `cad/sidecars/part.arm.upper_member.json`, is by design (audit 6).

## Not reached

- Criterion 4: `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed.
- `fy test`, `fy state` and `fy build` were not run. The rebuilds, the 8 movements and one test file ran only in a scratch clone outside the checkout.
- Draft PR 199 (the switch to the new body) is not on `main` and was not audited.
- `freyja-body-v4.obj` was not rebuilt (`makehuman_v4.py write` needs MakeHuman's target files), nor `skeleton_refit.json` (needs the bone set).
- The controller gates, the 100-body runs, the floors of memo 129u, the practice walks and the other 62 arm movements were not rerun. The placement runs, the slot map, the gap runs and the bench layout were not rebuilt: they need the envelope cache or the fitted meshes.
- `fy roadmap validate` (0 errors, 0 warnings, 316 nodes) and `fy thread validate` (36 records, 2 work items, rework 1, errors 0, warnings 0) ran; `git status --porcelain` stayed clean.
- The sensor catalogue's numbers were not checked against the makers' pages. `experiments/` was checked for paths and status only.
