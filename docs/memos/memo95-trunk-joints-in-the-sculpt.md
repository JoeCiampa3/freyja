STATE: base 67827f3aae00 | brief architecture sha256:686e416885e1, ariadne sha256:5cc20d538148 | snapshot sha256:492fe816e6d8 | tests 3177/3277 | dirty yes

Tests: 3177 passed, 10 failed or errored, 90 skipped, 2 strict xfails, in one full `fy test` on the final code (3332 s on 4 workers in a fresh cloud container). All 10 failures depend on this environment, not on this work: the processed Camargo data is absent (test_foot_split, test_retarget), the shoulder files are compared byte for byte, which is platform-dependent (test_shoulder_axis_search, test_shoulder_demand, test_analysis_inputs_hash: demand.json), the git hooks do not run in the container (test_state, 2), and the tests call Windows `cmd` (test_testkit, 2; test_testkit_untraceable). None of those files' inputs were touched. test_analysis_inputs_hash failed the same way on the untouched main at the start of the session. Dirty: this memo, `docs/STATE.md` and the two roadmap files the new record rebuilt; all are committed with this memo.

Renumbered from 91 (taken on main) when main was merged in after PRs 82 (HJC lateral 87.8 mm, elbow 157 deg) and 85. Rerun on the merged model, `trunk_joints.json` changed only in its inputs hash and `sculpt_stance_statics.json` by 0.001 N m in two torques; every number below stands.

# Memo 95: the trunk stack offset, with the trunk joints placed in the sculpt (record 0040, proposed)

## Decision summary

The trunk offset is not one number. The model's stack is straight and the sculpt's spine is curved, and the offset ran from 39 to 92 mm along the trunk. I placed the trunk joints inside the unmoved v3 sculpt from Dumas 2015's surface landmarks, kept every length at the sheet's value, and gave the model the resulting segment tilts as a standing pose. Its bodies and zero pose are untouched. For Freyja this means the spine hardware gets a location backed by a source and sitting well inside the skin, and the standing trunk CoM moves about 30 mm forward.

| Number | Now | Reference |
|---|---|---|
| CJC, x from the hip line | +12.4 mm (SD 6.3) | stack -35.2 (design stance), -56.7 (zero); corridor best column -5 |
| TJC, x from the hip line | -9.5 mm (SD 29.8) | stack -35.2 / -56.7; MSR10 check puts it about 19 mm further forward |
| Skin margin at LJC / TJC / CJC, sculpt stance | +44 / +38 / +29 mm | design stance +44 / +12 / +18; zero pose +26 / -14 / +2; shell 5 |
| Tilts: abdomen / thorax / head and neck | 12.6 (SD 13.9) / 3.8 (SD 6.0) / 2.5 (SD 1.3) deg | the model: 0 / 0 / 0 above a 12 deg pelvis |
| Abdomen length, model LJC to landmark TJC | 117.8 mm | sheet 127.1 (G3 band +-39.1) |
| Lumbosacral standing torque | -14.07 N m | design stance -5.04 (stand_static) |

Gates: G1 to G5 pass, and G6 fails. In the sculpt stance the vertex is 4.0 mm below 1700, against a 3 mm limit. The cause is the trunk tilt, not an error.

Decisions for Joe:
1. Accept record 0040 D1 to D3 (the principle, the method, the gates). Recommend accept.
2. D4: make the sculpt stance the design standing posture. Recommend accept, and do the switch-over as its own model node.
3. D6: close the sheet's k on the sculpt stance (+4 mm at the vertex). Recommend yes, together with the D4 switch.
4. Open item 1: add a second TJC estimate from MSR10. Recommend yes. It is the weakest number, and the change adds an independent landmark without moving any threshold.
5. Run `fy gait walk_treadmill_sculpt` on your machine (the processed Camargo data is there, not here).

What would change the conclusion: published SDs for Dumas's landmark offsets near +-30 mm; or an anatomical hip line (Hara's AP coordinate) that moves the LJC by more than about 20 mm.

## Findings

1. **The offset is the spine's curve, not a shift.** Zero-pose stack minus section centroid: -69.9 / -92.1 / -38.6 mm at the LJC / TJC / CJC (`trunk_offsets.json`). The sculpt's midline back skin sits at -82.7 / -44.4 / -58.6 mm from the hip line at those heights (my scratch reading, cross-checked by G1's margins). A straight stack cannot follow that, and one x shift cannot null a 53 mm spread.
2. **G6 fails by 1.0 mm over its limit: -4.026 mm against 3 mm.** Tilting the abdomen 12.6 degrees, the thorax 3.8 and the head 2.5 lowers the vertex. ADR 0038 closes k on vertical heights with the pelvis tilt only. This is a finding, not a bug. It is marked as a strict xfail (owner Joe, review 2027-01-31) and goes away when k is closed on the new stance (record 0040 D6).
3. **The TJC is poorly constrained.** Its x SD is 29.8 mm, because it hangs 329 mm below a two-landmark fit at the neck (thorax tilt SD 6.0 degrees). MSR10, predicted from it, lands 18.6 mm behind the back skin (SD 34.3) but only 5.9 mm off the ANSUR tenth-rib height (SD 18.8). So the TJC's height is right and its x is probably about 19 mm too far back. G4 passes, but with a 68.5 mm band it has little power. The same is true of G3 (39.1 mm). I report both gates as passing and weak.
4. **The CJC is well constrained and agrees with the decided anchor.** It sits 2.0 mm below the memo 34 anchor (G2 band 11.6 mm). The fit's depth scale is 0.981 of Table 1 unscaled. The sculpt's neck-base depth is 124.3 mm, against 133.2 for Dumas's women scaled by the sheet's 1.0503, so 6.7% shallower.
5. **Standing statics.** The above-pelvis CoM moves from 14.2 mm behind the HJC to 15.1 mm ahead of it. The lumbosacral torque goes from -5.04 to -14.07 N m, hip fe from 3.88 to -0.28, and knee from -3.60 to -1.30 (`sculpt_stance_statics.json`). The design row reproduces `stand_static` (run.20261028-1653) to 0.006 N m. The gait's method B holds the trunk rigid at the standing pose, so it is the method this can move.
6. **Dumas 2015 prints no SDs.** I checked the PDF Joe uploaded: Table 1 gives means only. It also prints the thorax SJC's X as 14 mm, which `data/envelope/dumas2015_table1_female.json` says was "not supplied". The sheet already uses 13.81, so only that file's note is stale. I left it alone because it is Joe's transcription.

## What was built

- `tools/envelope/trunk_joints.py`, run as `fy envelope trunk-joints`, writes `data/envelope/trunk_joints.json`, which records the method in its docstring and the result's `sources`. The steps:
  - C7 is the back midline at the ANSUR II cervicale height (1455.9 mm on the sculpt), and SUP is the front midline at the suprasternale height (1387.1 mm).
  - A two-point similarity maps Table 1's (C7, SUP) onto them. It gives the CJC (the image of the origin) and the thorax axis (the image of Y).
  - The TJC is the CJC less the sheet's thorax length (328.76 mm) along that axis.
  - The LJC is the model's own in the design stance.
  - The head axis runs from the CJC to the sculpt's top vertex.
  - The frame is the trunk_offsets frame: x from the hip line, z from the HJC. A sculpt point maps into it by two constants (dx = -20.631 mm). Checked against the CJC section centroid: my scratch polygon centroid of the raw sculpt section is 2.59 mm, and 2.59 + dx = -18.04, against -18.13 in `trunk_offsets.json` (0.09 mm apart, within the 2 mm raster).
  - Skin margins are horizontal-section distances on a 2 mm raster. On the design stance and zero pose they come within 3 mm of the 3D figures in `trunk_offsets.json` (for example TJC zero -14 against -12.2), and are always the larger, as a 2D distance must be.
- Monte Carlo: N = 200, seed 0. The inputs are the ANSUR SDs of the three landmark heights (11.6, 12.1, 18.8 mm), the HJC height SD (17.2 mm) and the tilt SD (3.90 degrees, ADR 0004), all drawn independently.
- `analysis/sculpt_stance_statics.py` writes `data/envelope/sculpt_stance_statics.json`.
- `sim/scripts/gait.py`: a new optional spec key, `stand_pose`, which is `design` (the default, unchanged) or `sculpt`. `sim/scenarios/gait/walk_treadmill_sculpt.yaml` is walk_treadmill with only that key added.
- The app now has a Tools drop-down in the top bar, with `#/tools/trunk-joints` (`tools/ui/trunkview.py`, `tools/ui/static/tools.js`, three.js from its vendored home). It shows:
  - the sculpt, translucent;
  - the placed joints and the landmarks;
  - the model in the sculpt stance, the design stance and the zero pose;
  - the tilts, the margins and the gates.

  I rendered it in headless Chromium with no console errors. In the side view the proposed chain runs inside the torso from the pelvis to the top of the head, and the design-stance stack hugs the back.

## Tolerances and choices, and why

All six gate limits are in `trunk_joints.GATES` with their reasons. I fixed them before the first run on the sculpt:
- G1 uses the design shell of 5 mm (ADR 0007 D4).
- G2 is 1 SD of the anchor's own landmark.
- G3 and G4 are 2 Monte Carlo SDs. G4 has a floor of one 2 mm voxel.
- G5 is the model's lsj_fe range.
- G6 is ADR 0038's 3 mm.

My own choices:
- The two-point similarity (uniform scale), over a rigid fit plus a residual.
- The TJC hung from the thorax axis, not from MSR10. That makes MSR10 an independent check.
- Independent draws of correlated landmark heights. This is conservative: the angle SDs are upper bounds.
- Taking the sculpt's top vertex as Dumas's head vertex.

No geometry value or check tolerance in the repo was changed.

## Mistakes

- `tests/test_sculpt_stance_statics.py` was written before the script but first run after it, so I did not watch it fail.
- My first `midline_segments` dropped the triangles with an edge on the plane, because the base mesh has a row of vertices at exactly y = 0. The first real run then found no skin at the cervicale height. I fixed it before any result was recorded, and the box test covers the general case.
- My first view presets had side and front swapped. I caught that on the screenshot.
- `fy test` was not run before each commit. A fresh cloud container has no records, and the first full run on 2 workers was projected at more than 4 hours. I ran the full suite once, on 4 workers, on the final tree: 3177 passed, 10 failed or errored, all environment-dependent (listed under the STATE line).

## Questions for Joe

The five decisions in the summary. One more: should the Tools menu grow as the place for future one-off visual checks? The menu takes a list, and each tool is one entry in `tools.js`.
