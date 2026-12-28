# Audit 7: unmerged sources

Base: origin/main at 49c8efa25bda. Previous audit: docs/audits/audit6-typed-placement-copies.md on branch audit/6, not merged (base 460bacffca23). Nightly log: absent.
Auditor: Heimdall (Opus 5.6), from docs/agents/heimdall-prompt.md.

## Summary

- 23 findings, none high, 6 medium. 108 commits since audit 6. No wrong result found.
- New, rank 1: 119 of Harmonia's 177 live parts take their size or mass from memos that are not on `main`. For 17 parts the memo is on no branch at all. The numbers are tagged as estimates, but nobody can check them from the repo.
- New, rank 15: eight simulation result files were made with an older controller, and nothing says so. The shoulder motor map and the 8.5 N m elbow torque rest on two of them. I reran 10 of those 70 movements on today's controller: identical torques.
- New, rank 16: `docs/STATE.md`, which every session reads first, is 43 commits behind and lists a known failure that is gone.
- Still open and spreading, rank 2: the 28.55 mm shoulder ball (it is 28.94) is now in 21 of 21 live chest layouts.
- For you, rank 4: the roll cable's preload went from 280 to 320 N on the coordinator's call. The drive file still says you have not seen it.
- Of audit 6's 20 findings, 2 are fixed, 1 changed and 17 are still open. Audit 6 itself is still unmerged.
- Generated files agree with their generators in all 11 rebuilds. Criterion 4 not reached.

## Ranked findings

| Rank | Criterion | Location | Evidence | Severity | Owner |
|---|---|---|---|---|---|
| 1 | 1 | `bodyplan/fitouts/`, `bodyplan/splits/`, `analysis/shoulder_motor_class.py:45-46` | 119 of 177 live tenants cite a memo not on `main` (143: 101, 137: 17, 170: 12); 17 cite one on no branch (168, 169, 170). See Detail 1. | medium | Joe |
| 2 | 1 | `bodyplan/placement.yaml:132-133` | `radius: 28.55`, "from data/shoulder/fall_arc.json", which says 28.94. In 21 of 21 thorax runs the live board uses. Was audit 6 rank 1. See Detail 2. | medium | Hephaestus brief |
| 3 | 1 | `bodyplan/placement.yaml:142-427`, `analysis/placement_gates.py:19`, `analysis/pelvis_bone.py:27` | Neck, shoulder and hip centres and adr-0025's axis typed; `pelvis_bone.py`'s `HIP_Z_MM = -97.754` is a new copy. Correct today. See Detail 3. | medium | Hephaestus brief |
| 4 | 1 | `drives/jnt.shoulder.yaml:97` | Roll preload 320 N: "the coordinator's call [...] not yet seen by Joe; 280 before, approved by Joe". Memo 161 tells him. Confirm or reverse. See Detail 4. | low | Joe |
| 5 | 1 | `requirements/req.upper_arm.actuator_torque_ceiling.yaml` | Demands and ceilings typed in notes and `rationale`. a83f3429 had to retype them by hand when the drive map moved. Correct today; `active`. | low | Hephaestus brief |
| 6 | 1 | `sim/scenarios/proto/gates.yaml:37-39` | Shoulder limit 37, "2 x 18.30, the largest port peak"; the map now gives 16.66, so 33.3. `arm_limits` (16.66 on the motor axes) also judges it. | low | Joe |
| 7 | 1 | `sim/scripts/gait_spatiotemporal.py:61`, `sim/scripts/retarget.py:32` | Winter fractions 0.530 and 0.491, no edition or page; 0.491 also feeds the gait loads. Unchanged. | low | Hephaestus brief |
| 8 | 2 | `bodyplan/PLACEMENT.md`, `PICKS.md`, `SLOTS.md`, `derived/level1.json`, `sim/scenarios/proto/learned.yaml` | Banners without an inputs hash (CONVENTIONS 4); also `PROTO_LOADS.md` and two `data/sensors/` files. Was 2 files, now 8. See Detail 8. | medium | Hephaestus brief |
| 9 | 2 | `docs/memos/memo129-assets/` | 178.8 MB in 129 files, 52 % of all tracked bytes (343.3 MB). Was 107.6 MB, 44 %. No rule caps the total; git keeps every version. | low | Joe |
| 10 | 2 | `experiments/dg-005` to `dg-014`, `status.json` | All 5 merged goals say `phase: j2-awaiting-joe`, and the folder is read-only on `main`, so nothing can close them. Unchanged. | low | Joe |
| 11 | 2 | `CONVENTIONS.md` (Layout, `data/` row) | No row names `data/hip/` or `data/design_rules/` (`grep -c` prints 0); the generated `hjc_*.json` fall under "imported". Unchanged. | low | Joe |
| 12 | 2 | `docs/briefs/ariadne/shoulder-fall-arc-brief.md:177`, `docs/memos/memo46-rerun-plan-and-xfail-listing.md:20` | Clone path `C:\Users\Joe\...` in two tracked files. Unchanged. `docs/memos/memo154-assets/adduction.py:4` adds `/tmp/wt`. | low | Joe |
| 13 | 2 | `experiments/dg-006-spine-column-r2/reviews/review-2.md:171` | Absolute path `/home/user/freyja-athena-...` in an unedited Athena review. Unchanged. | low | no action |
| 14 | 2 | `CONVENTIONS.md` (Layout, `bench/` row) | `git ls-files bench \| wc -l` = 0. Unchanged since audit 1. | low | no action |
| 15 | 3 | `data/shoulder/arm_runs/*.json`, `sim/benchmarks/proto_arms*.json`, `proto_bodies_all.json`, `proto_learned.json` | Recorded controller hashes differ from `main`'s (`wbc.py` d5df807d, now 75597b1a); no test compares them. 10 reruns identical. See Detail 15. | medium | Hephaestus brief |
| 16 | 3 | `docs/STATE.md` | Base 0d13e4903143, 43 commits and 225 files behind. Lists `test_g6_the_roll_loop...` as a known xfail; 655d362f removed the mark. See Detail 16. | medium | Hephaestus brief |
| 17 | 3 | `CLAUDE.md` (Commands, Test) | "9 in the cloud" untraceable files; `docs/STATE.md` lists 11. The 4-worker cloud run, 5852.6 s for 258 files (memo 129j), is missing. | low | Hephaestus brief |
| 18 | 3 | `CLAUDE.md` | No `fy proto`, `fy look`, `fy drive`, `fy characterize` or `bodyplan place`/`picks`/`slots`; it says "the two `Current ... brief` lines", and there are three. | low | Joe |
| 19 | 3 | `docs/agents/heimdall.md:11` | Charter: "on Sonnet". Audits 6 and 7 ran on Opus 5.6. Unchanged. | low | Joe |
| 20 | 5 | `sim/controllers/wbc_balance.py:22,89`, `wbc_step.py:196`, `sim/scripts/protorecord.py:55`, `metrics.py:70` | `_smooth5` equals `smoothstep5`; the convex hull is written three times. New: `tools/placement/slots.py:191` `_grid` equals `space.py:149`. | low | Hephaestus brief |
| 21 | 5 | `sim/scenarios/proto/` (`stand`, `step`, `walk-0p5`, `walk-1p4`, `turn`, `payload`) | The controller parameter set is typed six times, 284 to 362 lines each; it was four. Tests hold many of the values equal. | low | Hephaestus brief |
| 22 | 5 | `sim/scripts/validation/sprint1/thigh_check.xml` | Its only reader was deleted in ce691569. Unchanged. | low | Joe |
| 23 | 5 | `experiments/dg-007-spine-column-r3/package/r2/package/` | 14 files byte-identical to dg-006's package, vendored for Athena. Unchanged. | low | no action |

## Since the previous audit

Against audit 6 (branch `audit/6`, unmerged):

- Rank 1 (shoulder ball 28.55): still open (now rank 2), in more runs.
- Rank 2 (typed joint centres): still open (now rank 3), one copy more.
- Rank 3 (torque-ceiling copies): still open (now rank 5). The values were updated by hand.
- Rank 4 (Winter fractions): still open (now rank 7).
- Rank 5 (contact rule not in `gates.yaml`): fixed in fd2de6da. `walking_rules.contact_gap` holds the 2 ms and the 0.1 mm, and `protometrics.py:72-74` reads them. The 20 ms merge and the 1 N release stay in code.
- Rank 6 (two xfails without owner or date): fixed. `tests/test_proto_step.py:871` and `:2081` name owner, removal condition and review date.
- Rank 7 (level 1 board without inputs): still open (now rank 8), wider.
- Rank 8 (`data/hip/`, `data/design_rules/`): still open (now rank 11).
- Rank 9 (goal phases): still open (now rank 10).
- Rank 10 (recordings): still open (now rank 9), 71.2 MB more.
- Rank 11 (clone path): still open (now rank 12).
- Rank 12 (dg-006 review path): still open (now rank 13).
- Rank 13 (`bench/` row): still open (now rank 14).
- Rank 14 (`CLAUDE.md` timings): changed (now rank 17). Memo 149's 2-worker run was added, the 4-worker run and the count of 11 were not.
- Rank 15 (commands missing in `CLAUDE.md`): still open (now rank 18).
- Rank 16 (charter's model): still open (now rank 19).
- Rank 17 (duplicate helpers): still open (now rank 20).
- Rank 18 (parameter set typed four times): still open (now rank 21), six times.
- Rank 19 (`thigh_check.xml`): still open (now rank 22).
- Rank 20 (vendored r2 package): still open (now rank 23).

Commits from 460bacffca23 to 49c8efa25bda: 108 (`git rev-list --count 460bacffca23..49c8efa25bda`).

## Detail

1. Counted by reading every fit-out and split under `bodyplan/`, skipping retired ones: 177 entries with a `mass_kg`; the `source` of 119 names a memo number with no file in `docs/memos/` on `main`. Per memo (an entry can cite two): 143 101, 137 17, 170 12, 168 4, 169 1. Memos 137 and 143 are on unmerged branches (`claude/project-thread-he1d85`, `claude/project-thread-6q06wh`), and most entries say "not accepted by Joe". Memos 157, 159, 168, 169 and 170 are in no branch's `docs/memos/` (`git log --all --diff-filter=A` over that path prints nothing); copies are in the project's shared folder, outside the repo. The same memos stand behind the working picks (`bodyplan/picks.yaml`: memo 151, also unmerged, and 159, 168, 169), behind levers rows (`docs/levers.md`, memo 157, "not refereed") and behind `WHEEL_MM` and `REACH` in `analysis/shoulder_motor_class.py` (memo 152, unmerged), which decide which motor passes in `data/shoulder/motor_class.json`. The entries are honest: nearly all are `confidence: estimate`. The gap is that CLAUDE.md says "the repo is all there is", and a later session cannot open the source. Joe's call: commit the five light memos, and merge or replace 137, 143 and 152.

2. `data/shoulder/fall_arc.json#/R_B_mm` and `data/shoulder/room.json#/ball/R_B_mm` are both 28.94. `level1.json` refers to 71 runs; 21 are `seg.thorax`, and all 21 hold 28.55 in the file. Over all 200 files in `bodyplan/placements/` it is 89. The error is 0.39 mm; the best of the 21 is 7.9 mm short, so no verdict should change. Not rerun: the runs need the envelope cache. Each new round of placements adds runs to redo, so the fix gets dearer with time.

3. Lines 142, 154, 155, 178, 372, 373, 386, 393, 403, 426, 427 and 826 of `placement.yaml`. The values equal the ones audit 6 checked against the model, and the model has not changed since (`git diff --stat 460bacffca23 49c8efa25bda -- params sim/models` prints nothing). No generator reads them from the model, so a moved joint leaves them behind.

4. The value follows the rule Joe approved with memo 94b (the required preload, 312.587 N, rounded up to the next 10), and memo 161 states the change in its summary under "Changed without asking you". Joe merged that branch. The text in the drive file is an accepted input to `data/drives/jnt.shoulder.json`, and it should record his yes or be reversed.

8. `head -c 3000 <file> | grep -c 'sha256:'` prints 0 for `bodyplan/PLACEMENT.md`, `PICKS.md`, `SLOTS.md`, `derived/level1.json`, `data/sensors/sensor-list.md`, `data/sensors/sensor-allowances.yaml`, `sim/scenarios/proto/learned.yaml` and `sim/benchmarks/PROTO_LOADS.md`. `level1.json` has `level0_inputs` but no `inputs`. Section 4 asks for the tool, the inputs and a 12-hex hash. Five of the eight were rebuilt below and did not change; `SLOTS.md`, `learned.yaml` and `PROTO_LOADS.md` were not rebuilt.

15. A script compared every path-and-hash pair in tracked JSON with the tree. All official gate results hold. These do not: `data/shoulder/arm_runs/loaded.json`, `unloaded.json`, `unloaded_332.json`, `joint_force.json`, and `sim/benchmarks/proto_arms.json`, `proto_arms-walking.json`, `proto_bodies_all.json`, `proto_learned.json` (`unloaded_332.json` is a comparison no drive file reads). The controller moved twice after the first of them (6449ec71, 2259bf3b). Downstream: `drives/jnt.shoulder.yaml` reads `loaded` and `unloaded`, and adr-0008's 8.5 N m elbow torque stands on `loaded`'s 8.365. Memo 165 found the mismatch, reran all 70 movements on the `main` of that day and got identical torques; 2259bf3b came later. I reran 10 of the 70 in a scratch clone at this base, among them the largest pitch-, roll-, yaw-hinge and elbow case of each file: the largest difference on the kept hinge samples is 0.0 N m, and the elbow peaks agree to the 3 decimals stored. So nothing is wrong today. The rule broken is CONVENTIONS 1, "a mismatch means stale, and tools say so". `analysis/shoulder_arm_runs.py` says the opposite in its header ("a later controller does not make them wrong, only older"). `proto_learned.json` was not rerun: the learned block it fitted ships in the controller, and the gates pass with it. `proto_bodies_all.json` is the uncorrected set of memo 129n; the self-measured one is current.

16. `git rev-list --count 0d13e4903143..49c8efa25bda` = 43. The last commit that touched it is d04fd819. Memo 171 opens with a STATE line of base 52d2819ac507 and 5196 of 5286 tests, so `fy state` was run after that and its file was not committed; PRs 190 to 195 and 183 merged without a new one. CLAUDE.md rule 5 asks for `fy state` at each checkpoint. A session that starts today reads 5093 tests, a base before the arm limits and the 222 deg/s row, and a red that no longer exists.

Scratch rebuilds (the evidence for "no drift", not a finding): a clone at this base with `requirements.txt` in its own environment. `fy roadmap build`, `thread build`, `runs digest`, `runs envelope`, `bodyplan build`, `bodyplan place --board`, `bodyplan picks`, `cad workbench`, `drive map jnt.shoulder`, `characterize upper_arm` and `analysis/sensor_list.py` left `git status --porcelain` empty; `analysis/shoulder_joint_loads.py --check` says "is current". The one other hash mismatch, `cad/sidecars/part.arm.upper_member.json`, is by design (audit 6).

## Not reached

- Criterion 4: `.fy-cache/nightly.log` does not exist in this checkout and no nightly summary is pushed. No finding filed.
- `fy test`, `fy state` and `fy build` were not run. The rebuilds and the 10 movements ran only in a scratch clone outside the checkout.
- The controller gates, the 100-body runs, the practice walks and the other 60 arm movements were not rerun. The placement runs, the slot map, the gap runs and the bench layout were not rebuilt: they need the envelope cache or the fitted meshes.
- `fy roadmap validate` (0 errors, 0 warnings, 316 nodes) and `fy thread validate` (36 records, 2 work items, rework 1, errors 0, warnings 0) ran; `git status --porcelain` stayed clean.
- The sensor catalogue's numbers were not checked against the makers' pages. Its own decision, 0027 (`proposed`), says they were read through a summarising fetch.
- `experiments/` was checked for paths and status only.
