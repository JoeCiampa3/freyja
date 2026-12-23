# Memo 127: the MakeHuman body skinned in the sim pane (body mesh brief 1, Checkpoint A)

STATE: base ffd0a3bd2cdf | brief architecture sha256:0253aa703783, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4144/4169 | dirty yes (this memo)

## Decision summary

- **The sim pane now draws the MakeHuman body on the model's poses.** There is a Primitives | Mesh | Both switch; the default is Primitives. The mesh is display only: it is in no model and no result.
- **The pane skins exactly what Python does:** worst difference 0.000056 mm over 3 frames and 20 vertices (G-A6). The tolerance is 0.01 mm.
- **The shoulders do not match.** Stood upright, the sculpt's shoulder joint centre (SJC) sits 41.8 mm behind and 9.2 mm below the model's. The tolerance is 0.01 mm (G-A4).
  - The sculpt's SJC is 33.7 mm behind its neck joint centre (CJC); the model's is 13.8 mm in front of it.
  - SJC to the thoracic joint centre (TJC): 310.6 mm in the sculpt, 316.9 mm in the model.
  - As you chose, a shoulder ramp moves the chest mesh into place. The shift is zero at the midline and 41.8 / 0 / 9.2 mm at each SJC. G-A4 now passes on all 15 joint points.
  - **Please audit this:** you said the sheet and the mesh should agree, so a 42 mm gap suggests the model's shoulder may be stale.
- **Volume:** linear blend skinning holds the mesh between 0.960 and 1.004 of its 52.10 L rest volume over the whole rom_sweep. The worst point is lumbar flexion at 69°.
- **Floor:** standing, the lowest vertex is 12.2 mm above the floor; at q = 0 it is 0.02 mm below. These runs predate root recording, so the root is held at its initial pose and this number is not the sim's real contact.
- **MakeHuman's weights do not sum to 1** on 216 vertices: 0.954 to 1.063, 48 of them off by more than 1e-2. No bone is missing (G-A1 holds), so the brief was wrong to read a gap as a missing bone. The skin renormalises the weights.
- **The file:** 1.14 MB (the cap is 5 MB), 13,380 vertices. 11 vertices lost a fifth influence; the largest weight dropped was 0.027.
- **Decisions for you:**
  1. G-A8 by eye (the screenshots below): is linear blend skinning good enough? Recommended: yes. Dual quaternions would mainly help the trunk at 69° flexion, which gait never reaches.
  2. The T4 view (this brief's Pair tag): commit it as shown? Recommended: yes.
  3. Part B (`fy gait replay` and replays in the pane): go ahead? Recommended: yes.
  4. Spine bone spine03 is placed on the thorax by a 1.4 mm margin above the TJC. Recommended: keep the rule's answer.
- **What would change this:** if your audit finds the model's SJC stale, the ramp should come out. Rebuilding the model would then make G-A4 pass with no ramp at all.
- **Joe's answers (2026-12-16, at the checkpoint, before this memo was committed):**
  1. G-A8 passes: "they look fantastic". The shoulder, and the knee at extreme angles, look janky, but that does not matter much. Linear blend skinning stays; no dual quaternions.
  2. T4 is committed as shown (ffd0a3b).
  3. Part B waits for Joe's go-ahead in a later session.
  4. spine03 stays on the thorax.
  5. The shoulder audit stays open with Joe.

## What was done

| Commit | Task | Checked against | fy test |
|---|---|---|---|
| 5453121 | T1: `data/makehuman/default_weights.mhw` (CC0 header, 139 bones, 897,521 bytes, sha256 0f3641d651ae…), pinned in `mhm_sources.json` by two downloads that must agree; `makehuman_fetch --pin-committed` | `test_skin.py` T1 tests, `test_makehuman_v2.py` 2 new; `--verify` 165 files OK | 917 passed, 1 skipped, 44 files, 3234 reused, 247.2 s |
| a8ce3c0 | T2: the bone map `data/makehuman/skin_map.yaml` | G-A1 with mutation copies (bone removed, bone listed twice, unknown bone and body) | 908 passed, 1 skipped, 42 files, 3249 reused, 248.6 s |
| ce99553 | T3: `tools/envelope/skin.py`, `fy envelope skin [--check]`, `sim/models/freyja_skin.json`, the hook step | G-A2 to G-A5, G-A7, the ramp, the pelvis fit | 1079 passed, 2 skipped, 55 files, 3088 reused, 315.7 s |
| ffd0a3b | T4: the pane's Primitives / Mesh / Both switch, `/api/ui/sim/skin`, the `SkinnedMesh` | G-A6, G-A9, the two banners; screenshots for G-A8 | 815 passed, 1 skipped, 42 files, 3358 reused, 250.5 s |

## Gates

| Gate | Result | Number |
|---|---|---|
| G-A1 bone map | pass | 124 bones weight body vertices; each in exactly one of 18 bodies; every body has a bone. Fails on the mutated copies |
| G-A2 topology | pass | `topology_difference` None; 16,951 weight entries dropped on helper vertices (index ≥ 13,380) |
| G-A3 weights | pass | 1 to 4 influences, sums 1 within 1e-6; 11 vertices capped, largest dropped 0.027 |
| G-A4 rest bake | pass **with the shoulder ramp** (finding 1) | all 15 joint points within 0.01 mm of the model's from both bodies; without the ramp the SJCs are 42.8 mm off |
| G-A5 bind | pass | xpos within 0.01 mm, xquat within 1e-9 at qpos0 (the model has no body rotations, so every bind quaternion is identity) |
| G-A6 pane = reference | pass | worst 0.000056 mm (tolerance 0.01 mm) |
| G-A7 currency | pass | two builds byte-identical; committed = fresh; each of the 5 inputs marks it stale; 1,137,144 bytes < 5 MB |
| G-A8 (Joe) | pass (Joe, 2026-12-16; shoulder and knee janky at extremes, accepted) | volume 0.960–1.004 of rest; lowest vertex 12.2 mm at stand (root held) |
| G-A9 primitives unchanged | pass | every existing sim pane test passes unchanged (test_ui_sim 23, test_workbench's T8 set); the pane opens in Primitives |

### Spine bones (T2's rule, heights in the mesh's posture, mm)

LJC 978.8, TJC 1105.8.

| Bone | Weighted centroid | Rule's body | Margin |
|---|---|---|---|
| spine05 | 912.7 | pelvis | 66.1 below LJC |
| spine04 | 1025.2 | abdomen | 46.4 above LJC, 80.6 below TJC |
| spine03 | 1107.2 | thorax | **1.4 above TJC** |
| spine02 | 1221.5 | thorax | 115.7 above TJC |
| spine01 | 1344.7 | thorax | 238.9 above TJC |

spine03 is fragile: a TJC change of 1.5 mm in the snapshot moves it to the abdomen, and the build would follow without saying so. G-A1 would still pass. Joe's decision 4.

## G-A8: the screenshots

Every shot is taken in the sim pane at 1400 × 900 with the app's stylesheet and the default camera, in Mesh and in Both (the geoms at 35 % opacity over the mesh). The three runs are the newest of each scenario: 20261212-1434-stand_static, 20261212-1434-hold_pose and 20261212-1435-rom_sweep. All three predate root recording (T7), so the pane holds the root at qpos0 and shows its banner.

rom_sweep gets eight frames, not the brief's three. The brief asks you to judge the shoulder, elbow, hip and knee, and the three frames I picked first moved only the lumbosacral joint and the ankle, so I added each of those joints at its extreme.

| Run, recorded frame | What moves | Mesh | Both |
|---|---|---|---|
| stand_static 0 | standing | ![](memo127-assets/stand_static-0-mesh.jpg) | ![](memo127-assets/stand_static-0-both.jpg) |
| hold_pose 0 | start | ![](memo127-assets/hold_pose-0-mesh.jpg) | ![](memo127-assets/hold_pose-0-both.jpg) |
| hold_pose 40080 | middle | ![](memo127-assets/hold_pose-40000-mesh.jpg) | ![](memo127-assets/hold_pose-40000-both.jpg) |
| hold_pose 79993 | end | ![](memo127-assets/hold_pose-79992-mesh.jpg) | ![](memo127-assets/hold_pose-79992-both.jpg) |
| rom_sweep 143176 | lumbosacral flexion 69.2° (the least volume) | ![](memo127-assets/rom_sweep-143176-mesh.jpg) | ![](memo127-assets/rom_sweep-143176-both.jpg) |
| rom_sweep 148872 | lumbosacral extension −27.1° (the most volume) | ![](memo127-assets/rom_sweep-148872-mesh.jpg) | ![](memo127-assets/rom_sweep-148872-both.jpg) |
| rom_sweep 46424 | right ankle −61.5° | ![](memo127-assets/rom_sweep-46424-mesh.jpg) | ![](memo127-assets/rom_sweep-46424-both.jpg) |
| rom_sweep 173744 | right shoulder flexion 170.3° | ![](memo127-assets/rom_sweep-173744-mesh.jpg) | ![](memo127-assets/rom_sweep-173744-both.jpg) |
| rom_sweep 185000 | right shoulder abduction −180.9° | ![](memo127-assets/rom_sweep-185000-mesh.jpg) | ![](memo127-assets/rom_sweep-185000-both.jpg) |
| rom_sweep 204848 | right elbow 155.4° | ![](memo127-assets/rom_sweep-204848-mesh.jpg) | ![](memo127-assets/rom_sweep-204848-both.jpg) |
| rom_sweep 4056 | right hip flexion 132.5° | ![](memo127-assets/rom_sweep-4056-mesh.jpg) | ![](memo127-assets/rom_sweep-4056-both.jpg) |
| rom_sweep 34944 | right knee 140.5° | ![](memo127-assets/rom_sweep-34944-mesh.jpg) | ![](memo127-assets/rom_sweep-34944-both.jpg) |

hold_pose is recorded at 10 kHz and shown every 167th frame, so its frames are the nearest shown ones (40080, 79993).

What I see, for you to confirm or overrule:
- **Shoulder:** at 170° flexion and 180° abduction the arm goes cleanly overhead. The deltoid and armpit are pinched, as decision 3 expects, since the model has no shoulder girdle.
- **Elbow:** at 155° the hand reaches the chin, with no visible collapse at the joint.
- **Hip:** at 132° the thigh stays attached, and the front of the hip creases.
- **Knee:** at 140° the leg folds without the knee thinning visibly.
- **Trunk:** at 69° lumbar flexion the chest mesh follows the thorax.

The shots are small in the frame (the pane's default camera), so they are no substitute for the window: `python tools/fy ui --open sim`, then pick a run.

**The two reported numbers** (not gates), from a scratch script that runs the file's skinning in Python on Python MuJoCo's poses:
- **Volume against rest (52.097 L; at qpos0 the skinned mesh equals the rest mesh to 0.000000 mm):**
  - rom_sweep, every 25th frame (10,800 frames): the least is 0.9604 at frame 143175 (lumbar flexion), the most 1.0043 at frame 148875 (lumbar extension).
  - hold_pose: about 1.0047. stand_static: 1.0048.
- **Lowest vertex against the floor:**
  - stand_static: +12.2 mm. hold_pose: 12.1 to 12.2 mm.
  - rom_sweep: −106.6 mm at frame 46425, the toes under the floor at ankle −61.5°.
  - The root is held at qpos0 in all three, so none of these is a contact measurement. Rest at q = 0 is −0.02 mm.

## Findings

1. **The shoulders do not match (G-A4, the brief's stop rule).**
   - The thorax map the brief specifies is a turn about TJC that puts CJC on the model's CJC. Through that map, each SJC lands 41.8 mm posterior and 9.2 mm low, a 42.8 mm error against a 0.01 mm tolerance.
   - The cause is the posture of the point, not the map. In the sculpt, SJC is 33.7 mm *posterior* of CJC; in the model it is 13.8 mm *anterior* (`sh_off_x`, from the snapshot's `upper_arm_right_pos_x`). SJC to TJC is 310.6 mm in the sculpt against 316.9 mm in the model.
   - Two alternatives were measured and rejected:
     - an exact affine map through the four thorax points: determinant −0.49, a mirrored chest, a median vertex move of 119 mm;
     - a least-squares rigid fit: residuals of 10 mm at TJC, 28.4 mm at CJC and 19 mm at SJC.
   - Your choice (2026-12-16) is the shoulder ramp. It is the thorax map plus a shift of `clip(|y| / |y_SJC|, 0, 1) × (41.822, 0, 9.225) mm`, so zero on the midline and full at each SJC, and it is recorded in the file's report as `shoulder_ramp_mm`.
   - **You asked to be reminded to audit it:** if the sheet and the mesh agree and the model does not, the model's shoulder offset may be stale.
2. **MakeHuman's raw weights do not sum to 1.**
   - 216 body vertices are outside 1 ± 1e-3 (48 beyond 1e-2), in the range 0.954 to 1.063.
   - Every bone that weights a body vertex is mapped (G-A1), so a missing bone cannot explain it, as the brief claimed it would. The file itself carries the excess.
   - The skin renormalises after the 4-cap (G-A3). The largest deviation is 6.3 %. The 216 vertices are 1.6 % of the body; the 48 beyond 1e-2 are 0.36 %.
3. **The asymmetry check was not run.** The brief asked to stop on a right–left asymmetry over 1 mm wherever the build measures both sides. `params.json` carries the mesh-posture joint points for the right side only, and the left is their mirror, so the build never measures both sides of the sculpt. The zero-pose points come from the model and are symmetric by construction.
4. **The pelvis fits exactly.** Kabsch residual 8.1e-5 mm. The mesh's hip width of 175.6 mm equals the model's.
5. **The sculpt stands in another posture.** The bake undoes it:
   - knees 138 mm apart, against the model's 87.8 mm;
   - wrists 201 mm anterior;
   - from vertical: upper arm 37.0°, forearm 57.9°, hand 48.4°.

## Tolerances

- **0.01 mm** (G-A4, G-A5, G-A6): the brief's, set before the work. Chosen for display; it is G-B4's tolerance.
- **1e-9** on the bind quaternion: the brief's.
- **1e-6** on the weight sums: the brief's. It is the file's weight rounding.
- **1e-3 band on the raw sums:** the brief's. I added **1e-9** to it, because the weights have 3 decimals, many sums land exactly on 1 ± 1e-3, and the order of addition decides which side they fall. The margin sorts them as exactly on the band, not outside it. It was not tuned: the count is 216 at every margin from 1e-12 to 1e-5, and 1708 at none.
- **1e-3 mm on the ramp test:** it compares against the report's 3-decimal ramp.

## My mistakes

1. **T1's commit message says 1697 vertices outside the band.** The true count is 216. The 1697 counted the sums that land exactly on 1 ± 1e-3 (tolerance above). T3's message corrects it; 5453121's message cannot be changed.
2. **T2's tests were written first but not run red on their own.** They would have failed on import, not on the gate. The mutation tests do show the gate failing.
3. **A page error in T4:** "Cannot access 'raf' before initialization". The first `setBody` ran before the render loop was declared. G-A6's page test caught it and it was fixed before any commit.
4. **A CSS clash in T4, found only by the screenshots.** I gave the body selector the class `sim-body`, which the app's stylesheet already uses for the pane's grid. In the app, the select would have stretched into a grid. It is now `sim-bodysel`. The page tests load no stylesheet, so none of them could have caught it.
5. **Two claims in the brief I wrote are wrong:**
   - "Both hold exactly by construction" (G-A4) holds only for points on a segment's axis. The SJC is off the thorax's TJC–CJC axis, which is why finding 1 surfaced as a G-A4 failure.
   - "A larger gap means a bone is missing" (finding 2).

## Questions for Joe

1. G-A8: accept linear blend skinning as it looks above, or ask for dual quaternions?
2. Commit T4 as shown (the brief's Pair tag)?
3. Continue to Part B: `fy gait replay` on the Camargo arrays on this PC, then replays in the pane?
4. spine03 on the thorax by 1.4 mm: keep the rule's answer?
5. **The shoulder audit:** is the model's SJC (13.8 mm anterior of CJC) or the sculpt's (33.7 mm posterior) the stale one? If the model's, a model update removes the ramp.
