# Body mesh brief 1 (for Claude Code): the MakeHuman body on the model in the sim pane, and a walking stride to play it on

Read `CLAUDE.md`, `CONVENTIONS.md` and `docs/STATE.md` first, in the order `CLAUDE.md` gives, then the newest memo in `docs/memos/`, then `docs/briefs/architecture/workbench-brief1.md` (the app, the sim pane and its gates G-B3 to G-B6, the action list T3, the CSP and the gitignored-read rules this brief extends). Then read the code you will extend, not copy: `tools/ui/static/sim.js` and `static/posing-worker.js` (the pane and MuJoCo's WebAssembly build), `tools/ui/server.py` (the sim routes), `tools/ui/actions.py`, `tools/cad/workbench.py` with `cad/workbench/workbench.yaml` and `cad/workbench/params.json` (the joint centres in both postures), `tools/envelope/meshio.py`, `tools/envelope/arms.py` (`rotation_to_frame`, the arms' rigid-rotation rule), `analysis/makehuman_fetch.py` with `data/makehuman/mhm_sources.json` and `SOURCE.md`, `sim/scripts/retarget.py` (the gait cycle's `eval` and `grid`), `sim/scripts/gait.py`, `sim/scripts/simrun.py` (`qpos_names`) and `tools/fy/cli.py`.

This brief belongs to the Architecture track. It has two parts, each ending at a checkpoint where Joe signs off the gate table in the memo:

- **Part A, the skin:** the MakeHuman body skinned to the model and drawn in the sim pane on every run it already plays.
- **Part B, a stride to play:** a walking stride from the gait pipeline written in the pane's replay format, so the body can be seen walking.

It adds no roadmap node (see Prerequisites). A checkpoint still writes its memo and runs `fy state`, but Joe may say "continue" in the same session instead of starting a new one; that instruction overrides `CLAUDE.md` rule 5 for this brief only.

Tags: Pair for T4 and T6 (the look is judged by eye: show Joe the running window or a screenshot before committing a view), Delegate for the rest.

## Purpose

The sim pane draws the model as its 27 primitive geoms. Joe wants a second view (2026-12-15, in chat): the MakeHuman body (`freyja-body-v3`) moving with the model through every run, walking included. The primitives stay as they are and stay the default. The mesh is a skin over the model, for looking at. It never enters `freyja.xml`, a contact, a load or any result.

The "Both" view (the geoms drawn see-through over the mesh) is also a standing visual check of the registration: anyone can see, on any frame of any run, where the body and the model disagree.

## Settled in chat (2026-12-15)

1. **Display only.** The mesh is drawn in the page. Nothing in the model, the template, `pre_processor`, a run or a gait record changes because of it.
2. **Skinning in the page, on poses MuJoCo already computes.** `posing-worker.js` already returns every body's `xpos` and `xquat` per frame. The page skins the mesh with three.js (r160, already vendored; `SkinnedMesh` is in its core), one bone per model body. The method is linear blend skinning, at most 4 influences per vertex. Dual-quaternion skinning is a follow-up only if Joe asks after seeing G-A8.
3. **Weights from MakeHuman's own rig.** v3 keeps MakeHuman's base topology (Gate 1), so MakeHuman's `default_weights.mhw` applies vertex for vertex. A bone's weights go to the model body that bone lies in (T2), and the weights of one body's bones are added together. The fallback, if T1 finds the file unusable, is weights from each vertex's distance to its segment, blended over a band at each joint: report this and stop before building it.
4. **Where the work sits.** This is app tooling on the Architecture track, replacing workbench brief 1 as the current architecture brief (Joe, 2026-12-15). Workbench brief 1's walkthrough (`rm.v1-workbench-proved`) and its T11 home page stay open and are not this brief's.

## Facts this brief rests on (measured 2026-12-15)

- `data/makehuman/freyja-body-v3.obj` has 13,380 vertices and 13,378 faces (quads). `base.obj` has 19,158 vertices: the 13,380 body vertices and MakeHuman's helper geometry. `tools/envelope/meshio.py` holds `BODY_VERTICES = 13380` and `topology_difference`.
- The model has 18 bodies (pelvis, abdomen, thorax, head_and_neck, and per side thigh, shank, foot, toe, upper_arm, forearm, hand), 34 joints and 27 geoms (13 capsules, 7 ellipsoids, 4 boxes, 2 spheres, the floor plane), and no meshes. It has no clavicle or scapula body: the shoulder hinges sit on the thorax.
- `cad/workbench/params.json` (generated, tracked) holds each joint centre twice. The first copy is in the mesh's posture: `ljc tjc cjc hjc kjc ajc sjc ejc wjc`, right side, where the envelope registrations put each joint in the sculpt, each checked against its registration. The second is in the model's zero pose: `zp_*`, both sides, checked against `freyja.xml` at q = 0 to 0.001 mm. Both use the workbench frame: mm, x anterior, y up, z right. `cad/workbench/mesh/freyja-body-v3-workbench.obj` (tracked, 13,380 vertices) is the v3 mesh in that frame and posture. A model y is minus a workbench z.
- In the mesh's posture, the upper arm is 37.0 degrees from vertical, the forearm 57.9 and the hand 48.4 (`data/envelope/arm_bodies.json`, `registration.angle_from_vertical_deg`). Baking the rest pose lowers the arm by that much at the shoulder.
- At the pinned MakeHuman commit `a8bc2d54ff0ac92e78ff71431b1023eda42bf482`:
  - `makehuman/data/rigs/default_weights.mhw` exists. It is JSON whose header says `"license": "CC0"`, `"copyright": "(c) 2021 Data Collection AB, Joel Palmius, Jonas Hauquier"` and `"description": "Symmetric weights for default makehuman mesh"`. Under `weights` it maps each bone name to a list of `[vertex index, weight]` pairs. The vertex indices are in `base.obj`'s numbering and run to at least 19,051, so the helper vertices carry weights too.
  - `default.mhskel` (163 bones by a count of the fetched text, not a parse) carries a copyright line and no license statement that was verified. This brief does not use it.
  - There is no `game_engine` rig at that commit.
  - All of this was read through a web fetch on 2026-12-15. T1 verifies it from the file itself.
- The sim pane plays only `fy run` records that have a `raw.npz`: today `hold_pose`, `stand_static` and `rom_sweep`. **No walking run exists.** `fy gait` writes summaries (`gait.json`, gitignored, about 1.3 MB) and keeps no per-frame `qpos`. `sim/scripts/retarget.py`'s cycle has `eval(t)`, which returns the whole `qpos` (root included) with `qvel` and `qacc`, and `grid()`, which returns them at 101 phase points; `gait_diag.py` already calls `eval`.

## What this brief does not do

- It changes no model, template, `pre_processor`, registration, ledger, `params.json` generator, run-summary or gait-summary schema, or thread, roadmap or bodyplan schema.
- It adds no dependency: no npm package, no Python package, no new vendored file.
- It does not draw the mesh in the Body tab, the CAD pane or the pickers.
- It edits no brief, memo, decision record, thread record or node file.

## Ground rules

`CONVENTIONS.md` section 9 and the `CLAUDE.md` session rules apply in full, rule 10 on coupled tasks included. `fy test` before every commit. The headless-browser harness of workbench brief 1 (G-B4) is the place for the pane's gates.

## Stop and ask before

- Adding any dependency.
- A tracked skin file over 5 MB.
- Letting the server read a gitignored path beyond those workbench brief 1 lists and `sim/gait/*/replay/**` (decision 6).
- Moving a joint point, a registration or a model value because the mesh looks wrong. That is a finding, not a fix.
- Choosing any tolerance by tuning toward a result. The tolerances below are set before the work.
- Placing a bone that T2's rules do not place.

## Report as a finding, and stop if it blocks a task

- A joint centre the rest bake maps off its model joint beyond G-A4.
- `default_weights.mhw` without its CC0 header, or with a hash that differs between two fetches.
- Body-vertex weights that do not sum to 1 within 1e-3 before normalisation. The file's own rounding is about 1e-3, so a larger gap means a bone is missing.
- The v3 mesh asymmetric by more than 1 mm between a right joint point and the mirror of its left counterpart, wherever the build measures both.
- A pose the pane skins that differs from the Python reference beyond G-A6.

## Gate criteria

Each gate is a test unless marked **(Joe)**. Joe checks those by eye at the checkpoint, and the memo records them.

### Part A: the skin

- **G-A1 Bone map.** Every bone in `default_weights.mhw` with a weight on a body vertex (index below 13,380) is in exactly one body of `skin_map.yaml`, and every model body has at least one bone. The test fails on a copy of the map with one bone removed and on a copy with one bone listed twice.
- **G-A2 Topology.** `meshio.topology_difference(v3, base.obj)` is None. The skin file records the count of weight entries dropped because they were on helper vertices.
- **G-A3 Weights.** Every vertex has 1 to 4 influences, and their weights sum to 1 within 1e-6. The file records how many vertices lost an influence to the 4-cap and the largest weight dropped.
- **G-A4 Rest bake.**
  - At q = 0, each of the 15 joint points (the nine of `params.json` on the right and the six bilateral ones mirrored to the left) taken through its body's rest map equals the model's joint within 0.01 mm.
  - The two bodies that share a joint send it to the same point within 0.01 mm.
  - Both hold exactly by construction (T3), so a larger difference is a finding, not noise.
- **G-A5 Bind.** The file's bind transform for each body equals Python MuJoCo's `xpos` within 0.01 mm and its `xquat` within 1e-9 at the model's `qpos0`.
- **G-A6 Pane equals reference.** For three frames of a fixture run, 20 vertices fixed by a seed are compared: as the pane skins them, and as a Python reference skins them from the file with Python MuJoCo's `xpos` and `xquat` on the same `qpos`. They agree within 0.01 mm. The tolerance is G-B4's: chosen for display, three orders below what is visible, both sides in float64.
- **G-A7 Currency and determinism.**
  - Two builds give identical bytes.
  - The committed file equals a fresh build, by `testkit.rebuild_or_attest`'s rule.
  - A change to any input marks the file stale by its `inputs` hash.
  - The file is under 5 MB.
- **G-A8 (Joe)** In the window, `stand_static`, `hold_pose` and `rom_sweep` play in Mesh and in Both, and Joe judges the shoulder, elbow, hip and knee by eye. The memo carries a screenshot of three frames per run. It also reports two numbers, neither a gate:
  - the mesh's volume at `rom_sweep`'s extreme frames against its rest volume, the loss linear blend skinning causes;
  - the lowest mesh vertex's height in `stand_static` against the floor.
- **G-A9 Primitives unchanged.** Every existing sim pane test passes unchanged, and the pane opens in Primitives.

### Part B: a stride to play

- **G-B1** A replay's `qpos` at the stride's 101 phase points equals the cycle's `grid()` within 1e-9: same code, float64.
- **G-B2** Writing a replay changes no tracked file (`git status --porcelain` unchanged). The file and the pane both say the replay is kinematics only: no contact solver ran, and no contact forces were recorded.
- **G-B3** The pane lists replays beside runs and loops them. Across the three strides of a replay, no root step at a stride boundary is larger than twice the largest root step inside a stride; a seam would show as a jump of a whole stride.
- **G-B4 (Joe)** The 1.4 m/s stride walks naturally in Mesh view. The memo shows four frames: heel strike, mid-stance, toe off and mid-swing. It also reports the lowest sole height through stance against the floor, a number and not a gate.
- **G-B5** The same spec, speed and subject give identical arrays.

## Tasks

### Part A: the skin (Checkpoint A)

**T0. Layout.** New authored files:

- `data/makehuman/skin_map.yaml` (T2);
- `tools/envelope/skin.py` (T3);
- `tests/test_skin.py`;
- `tests/test_ui_sim_skin.py`, or new cases in the existing sim pane test file, whichever the harness makes simpler.

New imported file: `data/makehuman/default_weights.mhw` (T1). New generated file: `sim/models/freyja_skin.json` (T3). No dependency is added.

**T1. The weights.**

- Add `default_weights.mhw` at the pinned commit to `mhm_sources.json` (path, sha256, size) and to `analysis/makehuman_fetch.py`'s manifest, which refuses a file whose hash differs.
- Fetch it once (the network is needed for this step only, never in a test) and commit it as `data/makehuman/default_weights.mhw`.
- Mark it `-text` in `.gitattributes`, as `base.obj` is.
- Add its row to `data/makehuman/SOURCE.md`, with the CC0 header quoted.
- Tests: the hash pin; the file parses; its header says CC0; every vertex index is below 19,158.

**T2. The bone map.** `skin_map.yaml` (`skin-map/1`) lists, per model body name without its side, the MakeHuman bones whose weights it takes. A `.L` or `.R` bone goes to the `_left` or `_right` body. The rules:

- `upperleg*` to thigh, `lowerleg*` to shank, `foot` to foot, `toe*` to toe.
- `upperarm*` to upper_arm, `lowerarm*` to forearm, `wrist`, `metacarpal*` and `finger*` to hand.
- `clavicle`, `shoulder*` and `breast` to thorax. The model has no girdle body (decision 3).
- `neck*`, `head`, `jaw`, `eye*`, `tongue*` and the facial bones to head_and_neck.
- `root` and `pelvis.*` to pelvis.
- Each `spine*` bone to the trunk body that holds its weighted centroid. The centroid is the weight-averaged position of the bone's vertices on the workbench mesh. A centroid below LJC goes to pelvis, between LJC and TJC to abdomen, above TJC to thorax, using the heights in the mesh's posture. The memo lists each spine bone's centroid height against LJC and TJC.
- Any bone these rules do not place: stop and ask.

Test G-A1.

**T3. The rest bake and the skin file.** `tools/envelope/skin.py`, run as `fy envelope skin [--check]` (`--check` exits 1, naming the inputs that moved, when the committed file is stale).

- **Frames.** Read the joint points and the workbench mesh in the workbench frame and convert them to the model's world frame (metres, z up) by the one rule `CONVENTIONS.md` gives, using the conversion `tools/cad/workbench.py` already uses. If that is not importable, write one function in `skin.py` and test it against three `zp_` points.
- **Rest maps.** Each body b gets a map M_b from the mesh's posture to the zero pose. In the list below, P is the body's proximal joint and D its distal joint, both in the mesh's posture. The default map rotates about P by the smallest rotation that turns the axis P to D onto the same axis in the zero pose, keeping anterior as `arms.rotation_to_frame` does. It then stretches along that axis by the ratio of the two lengths and moves P onto its zero-pose point.
  - abdomen: LJC to TJC.
  - thorax: TJC to CJC.
  - thigh: HJC to KJC.
  - shank: KJC to AJC.
  - upper arm: SJC to EJC.
  - forearm: EJC to WJC.
  - pelvis: the rigid fit of LJC and both HJCs, no stretch (report the residual).
  - head_and_neck: the thorax's rotation about CJC, no stretch.
  - hand: the forearm's rotation about WJC, no stretch (the arms' rule).
  - foot and toe: a translation taking AJC to its zero-pose point, no rotation or stretch, so the sole stays where the sculpt stands it.
  - The left side's points in the mesh's posture are the right side's mirrored about the mesh's midline.
- **Rest mesh.** V0 = sum over b of w_vb M_b(v). Two bodies that share a joint map it to the same point, so V0 is continuous there (G-A4).
- **Bind.** Each body's bind transform is its world transform at `qpos0`, read through `tools/thread`'s model reader (each body's `pos` and `quat`). The test checks it against Python MuJoCo (G-A5). The build itself imports no `mujoco`.
- **Influences.** Keep each vertex's 4 largest body weights and renormalise them.
- **The file.** `sim/models/freyja_skin.json` (`body-skin/1`), keys sorted, LF, no timestamps:
  - the banner keys `generated_by` and `inputs` (the sha256 of the v3 mesh, the weights, the map, `params.json` and `freyja.xml`);
  - `model_sha256`, as in `params/snapshot.meta.json`;
  - `bodies` in MuJoCo body order, each with its bind;
  - `rest_m`: V0 in metres, rounded to 1e-6;
  - `triangles`: each quad split 0-1-2 and 0-2-3;
  - `influences`: per vertex, pairs of body index and weight, weights rounded to 1e-6 and renormalised;
  - `report`: the G-A2 and G-A3 counts.
- **The hook.** The pre-commit hook rebuilds it after `params.json` and stages it (decision 5).
- Tests G-A2 to G-A5 and G-A7.

**T4. The pane.**

- A view switch in the sim pane's toolbar: Primitives | Mesh | Both. It is kept as a preference like the pane's other switches, and the default is Primitives.
- The page loads `sim/models/freyja_skin.json` and builds a `SkinnedMesh` with one bone per body. Each frame, it sets each bone from the worker's `xpos` and `xquat`, with the file's binds as the inverses.
- Both draws the geoms at about 35 % opacity over the mesh. The mesh gets one neutral material.
- When the file's `model_sha256` differs from the model the pane loaded, a banner names both hashes and `fy envelope skin`, and the mesh is still drawn. With no file, Mesh and Both are disabled and their tooltip says why.
- Tests G-A6 and G-A9; the window for G-A8.

Checkpoint A: memo with G-A1 to G-A9, the spine-bone table, the screenshots and the two reported numbers; `fy state`; stop or continue at Joe's word.

### Part B: a stride to play (Checkpoint B)

**T5. `fy gait replay <spec> --speed S [--subject ID] [--strides N]`.**

- From the gait pipeline's cycle for that speed, sample `qpos` at the model's timestep, 0.002 s (the runs' 500 Hz), over N consecutive strides (default 3).
- If the cycle's root has no forward progression (treadmill), the replay adds speed times t to the root's x and says so in its note.
- The default subject is the one whose sagittal hip, knee and ankle angle curves have the smallest RMS distance to the speed's mean curve. If the pipeline's unit is the subject-stride, read "subject-stride" for "subject". `--subject` overrides it, and the memo names the one chosen.
- Write `sim/gait/<gait id>/replay/<speed>-<subject>.npz` in the run format: `t`, `qpos`, `qpos_names` from `simrun.qpos_names`, `joint_names` and `q`, with `tau` when the pipeline gives method B's torques at those samples. Beside it goes `<speed>-<subject>.json`: spec, gait id, speed, subject, strides, the note, and the Camargo et al. 2021 attribution (CC BY 4.0). Both are gitignored, as `gait.json` is.
- It needs the processed Camargo arrays, so it runs on Joe's PC. Its tests use a synthetic cycle and need no dataset.
- Tests G-B1, G-B2 (the file half) and G-B5.

**T6. Replays in the pane.**

- The server reads `sim/gait/*/replay/**` read-only (decision 6). The run list shows each replay beside the runs, marked "gait replay: kinematics only, no contact forces", with traces of angle and speed, and of torque when `tau` is present.
- New action row `gait.replay <spec> <speed>` (confirm; group runs; writes one replay file pair). Its arguments come from enumerations: a spec stem in `sim/scenarios/gait/` and a speed from that spec.
- Tests G-B2 (the pane half) and G-B3; the window for G-B4.

Checkpoint B: memo with G-B1 to G-B5 and the four frames; `fy state`.

## Amendments to CONVENTIONS (each lands with its task)

- **T1.** The `data/makehuman/` row gains `default_weights.mhw` (imported, CC0, pinned in `mhm_sources.json`) and `skin_map.yaml` (authored). The kinds table gains `data/makehuman/default_weights.mhw` as imported, MakeHuman, CC0, its source in `SOURCE.md`.
- **T3.** The `sim/` row: `models/freyja_skin.json` generated by `fy envelope skin`, banner keys. The `tools/envelope/` row: the skin (`skin.py`). The `.githooks/` row: the hook rebuilds and stages the skin file after the workbench's `params.json`.
- **T5.** The `sim/` row: `gait/<id>/replay/` gitignored, written by `fy gait replay`.
- **T6.** The `tools/ui/` row: it reads `sim/gait/*/replay/**` read-only, and its action list gains `envelope.skin` and `gait.replay`.

## Decisions this brief makes (Joe approves them by committing it)

1. **Display only.** The mesh never enters the model or a result. The primitives remain the default view.
2. **MakeHuman's `default_weights.mhw` is committed** as an imported file (CC0 by its own header, about 0.9 MB), pinned by hash. Rejected: fetching it into a gitignored cache as the targets are. The skin build and its currency test would then need the network once per clone, and a clean clone could not check the committed skin offline.
3. **The model has no shoulder girdle,** so MakeHuman's clavicle, shoulder and breast bones go to the thorax. A raised arm will crumple the deltoid and the armpit; gait arm swing will not. No rig can show girdle motion the model does not have.
4. **Linear blend skinning,** at most 4 influences per vertex. Dual quaternions only on Joe's word after G-A8.
5. **`sim/models/freyja_skin.json` is generated and tracked,** and the pre-commit hook rebuilds it after `params.json`, so a snapshot change cannot leave it stale for a commit.
6. **New commands and reads.**
   - Commands: `fy envelope skin` and `fy gait replay`.
   - The server reads `sim/gait/*/replay/**` read-only.
   - Action rows:
     - `envelope.skin`, group envelope, writes `sim/models/freyja_skin.json` only;
     - `gait.replay <spec> <speed>`, confirm, group runs, writes one replay file pair.

## Prerequisites for Joe

- Committing this brief approves it. The `CLAUDE.md` line naming it the current architecture brief lands in the same commit.
- The sim pane lives on `claude/workbench-roadmap`, and its workbench work is not on `main` yet. Either run this brief on that branch or merge it first; say which.
- T1 needs the network once, to fetch `default_weights.mhw`.
- Part B needs the processed Camargo arrays, so it runs on Joe's PC.
- If Joe wants this tracked on the roadmap, add a leaf under `rm.v1-workbench`. This brief creates none.
