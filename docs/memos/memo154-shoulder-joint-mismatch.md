STATE: base 266925be37ce | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests not finished (see Resume) | dirty yes (this memo)

# Memo 154: the model's shoulder joint is about 42 mm too far forward in her body; the mesh's is about right

No brief. Joe asked for the check (the project thread, 2026-12-23), left open since memo 127 finding 1. Read and measure only: nothing in the
sheet, the model, the envelope or an accepted record was changed. Cloud, Opus.

![The two shoulder joints in the body](memo154-assets/shoulder-joint.png)

## Decision summary

- **The model is wrong, not the mesh.** Stood up inside the body mesh, the model's shoulder joint is 1.6 mm under the front skin. A real
  upper-arm ball is about 44 mm across, so half of it would stick out. The mesh's joint is 34 mm deep, in the middle of the shoulder.
- **Two causes add up.**
  - About **16 mm is her chest leaning too far forward** (3.8 degrees). When the mid-back joint was moved in December 2026 (record 0040), the
    chest's lean was not recomputed. The line between the two joints we placed leans 1.0 degree.
  - About **26 mm is the sheet's shoulder offset**, an average from other women, which does not suit the way this body holds its shoulders.
- **The decision you remember is record 0025, D5.** It said to build hardware on the mesh's shoulder and to fix the model later. That fix
  was never done. Its stated cause and its 37.8 mm are now out of date (finding 3).
- **The two shoulder studies stand.** The rework (memo 152) uses the mesh's joint. The adduction map (memo 149) uses the model's, but in a
  pose where the two are only 3 mm apart; using the mesh's would move its lines by at most 1.6 degrees.
- **Loads barely move.** Moving the shoulder the full distance changes the spine's sizing loads by 1 % or less, except twist, which falls 11 %. Her
  balance point moves back 3.4 mm. The walking runs were not repeated.
- **Do not just retype the offset in the sheet.** The mesh's joint is computed from the same cell, so it would move back too, and the
  adduction map would go wrong without any error (13.6 degrees would read -2.0).

**Decision for you.** Fix it in one go, after you finish remodelling the waist and arms: chest lean 3.8 to about 1.0 degree, shoulder offset
+13.8 to about -16 mm, and the code changed so the mesh's joint no longer follows the sheet. *Recommended: yes.* The exact values must be
recomputed on the new mesh. Motor choice does not have to wait.

**Picked 2026-12-23 by the project's coordinator, not by Joe:** the recommended option, one rebuild after the remodel. The sheet values stay Joe's to approve then.

**What would change this:** a measured shoulder position for standing women relative to the breastbone notch. I found none; the mesh's
place rests on four indirect checks (finding 2) and is good to about 10 mm.

## Findings

Frame: the CAD workbench, mm: x forward, y up, z right, the mesh's posture. SJC = shoulder joint centre, CJC = neck joint, TJC = mid-back joint.

**1. The gap is reproduced and splits cleanly.**

| Point | x | y | Depth under the skin |
|---|---|---|---|
| Model's SJC, standing in the mesh | 57.9 | 1355.7 | 1.6 |
| Same sheet offset, hung from record 0040's own placed CJC, lean 3.8 | 41.6 | 1346.2 | 18.6 |
| Mesh's SJC | 15.5 | 1349.3 | 34.3 |

- 57.9 - 15.5 = 42.4 mm horizontally. Memo 127's 41.8 mm is the same gap after its small chest rotation and scale.
- **16.2 mm is the lean.** Record 0040 placed the CJC at x 33.0 and the TJC at 27.1, a line leaning 1.05 degrees. The standing pose uses the
  neck fit's own tilt, 3.82 degrees (`trunk_joints.py`: `thorax_deg` is `fit.tilt_deg`; the abdomen's and head's tilts do use the placed
  joints). Over the 329 mm thorax this puts the model's CJC at 49.2. The two agreed until the second TJC estimate moved the TJC 16 mm forward
  (record 0040, amendment of 2026-12-07). The lean's Monte Carlo SD is 6.0 degrees, so neither value is excluded by the data; the point is
  that the model misses the neck joint we placed.
- **26.1 mm is the shoulder offset.** The sheet puts the SJC 13.8 mm ahead of the CJC (Dumas 2007, scaled). The mesh's SJC is 17.5 mm behind the placed CJC.
- Up and down, the model is 6.4 mm higher here (memo 127: 9.2 after its map). The model's CJC also stands 9.5 mm above the placed one. Inside
  the neck joint's height SD (7.7 mm) or close to it; I would leave the height alone.

**2. The mesh's position holds up, though its rule does not.** The rule (`bodies.py`, `classify`) is the middle of the neck-base
cross-section plus the sheet's 13.8 mm. That is a soft-tissue centroid, the shortcut records 0039 and 0048 removed at the hip. The answer is
still reasonable:

| Independent check | Result |
|---|---|
| Deepest point in the shoulder on that line | x 15 (34.3 mm deep) |
| MakeHuman's own shoulder joint, v3 sliders | x 20.3 |
| Fitted male skeleton's humeral head (memo 108) | x 8.3; the fit squeezes front to back, so weak |
| Collarbone in standing women: swept back 23 degrees (SD 5; 60 women), 143 mm long (SD 13; 50 women) | Its outer end is about 56 mm behind its inner end. The mesh's SJC is 63 mm behind the notch skin, the model's 21 |

A ball needs about 22 mm of radius plus muscle, which rules out the model's 1.6 mm. The spread of the checks is why I carry 10 mm.

**3. Record 0025 D5 is out of date.** It gives the model's SJC as 37.79 mm *behind* the mesh's, blames the upright zero pose, and expects a
5 to 6 degree trunk rotation to cure it. Records 0047 and 0048 have since moved the hip, and the trunk was given its lean. In the zero pose
the two now agree to 3.25 mm (`data/shoulder/room.json`, G-B1), by coincidence; standing, the model is 42 mm *ahead*. The rotation
overshot. D5(a), hardware on the mesh's joint, still holds.

**4. Who uses which joint.**

| Work | Joint used | Moves today? | Moves after the fix? |
|---|---|---|---|
| Shoulder rework (dg-016, memo 152) | Mesh's, by address | No | No, if the mesh's joint is pinned |
| Shoulder room, packaging, fall arc | Mesh's | No | No, same condition |
| Adduction map (dg-014, memo 149) | Model's, zero pose | At most 1.6 deg (below) | **Yes, wrongly**, unless it is switched to the mesh's joint |
| Shoulder torque and speed demand | Moments about the joint | No | No |
| Spine loads, standing, gait, controller | Model's | Conservative or about equal | Yes: table below |
| Skin over the sim model | Both, bridged by the shoulder ramp | No | The ramp can go |

Adduction lines, right arm, degrees (four flexion angles, the map's own code on its branch; the first row reproduces its committed values):

| Joint position | Free line at 0 / 45 / 90 / 135 | Hard line |
|---|---|---|
| As committed | 0.0 / 1.7 / 13.6 / 28.1 | 0.9 / 31.2 / 47.1 / 37.2 |
| At the mesh's joint (+3.25 mm) | -0.2 / 2.1 / 15.2 / 29.6 | 0.9 / 32.5 / 47.1 / 38.0 |
| After a sheet edit with no code change (-30 mm) | 1.8 / -3.1 / -2.0 / 11.4 | 1.8 / 21.5 / 47.1 / 30.2 |

**5. Loads, with the shoulder moved the whole way** (a scratch copy of the model, SJC at (-28.0, -86.9) in the thorax frame, the lean left at
3.8; `spine_loads.py`'s own cases):

| Lumbosacral load, N m | Now | Moved |
|---|---|---|
| Forward bend, moving, with payload (sizes the joint) | 142.7 | 141.7 |
| Side bend, held, with payload | 65.6 | 65.2 |
| Twist, moving, with payload | 16.9 | 15.0 |

Whole-body centre of mass, zero pose: 3.35 mm back. The recommended fix moves the shoulder less within the chest, plus the lean, which I
did not run. The scale factor k would fall by about 0.04 % (arithmetic: 0.7 mm of chest height).

**6. The remodel.** The waist and thicker arms do not change the diagnosis. They can change the numbers: the TJC is read from the back skin at
tenth-rib height (1102 mm), close to the waist, and the mesh's SJC from the neck base. So remodel first, then fix both in the same rebuild.

## What the fix would touch

1. `bodies.py`: give the mesh's SJC its own stated position with a 10 mm error bar, no longer the sheet's cell. `trunk_joints.py`: thorax tilt from the placed joints.
2. The sheet (yours): 'Design Inputs'!B25 and 'MuJoCo Positions '!B9, with recomputed values.
3. `shoulder_adduction_map.py`: place the arm at the mesh's joint. Remove the skin's shoulder ramp.
4. Reruns: k and what follows it, standing, gait loads, the controller's gates, the envelope. A short record would amend 0025 D5 and 0040.

## Limits and mistakes

- The 1.0 degree and -16 mm are for today's mesh: with the TJC at (27.3, 1105.8), a 1.05 degree lean puts the CJC at (33.3, 1434.7), and the SJC then needs -16.2 mm.
- The 44 mm ball is a round number: published cartilage radii are 18.5 to 25.4 mm over nine mostly male specimens. No women-only figure found.
- I first read the fitted skeleton's C7/T1 disc (x 14.9) as showing the neck joint 18 mm too far forward. I dropped that: the fit scales
  front to back by 0.77 to 0.93, which pulls the disc toward the back skin.
- One published shoulder-centre regression (Amabile 2016, 12 people, shrugging to full reach) does not state its sign clearly, so I did not use it.
- The web sources were read through a text-extracting fetch, not on the page.

Sources: collarbone angle, upright CT, [PMC7491173](https://pmc.ncbi.nlm.nih.gov/articles/PMC7491173/); collarbone length, CT,
[PMC5405352](https://pmc.ncbi.nlm.nih.gov/articles/PMC5405352); humeral head, [PMC4064510](https://pmc.ncbi.nlm.nih.gov/articles/PMC4064510);
[Amabile 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4894247).

## Resume (saved early, 2026-12-23, usage pause at Joe's request)

The work and this memo are complete. Left: finish `fy test` (`FY_SHARE_DIR=/mnt/project-files/fy-records`; a requirements change voided the shared
records, so 209 files run fresh), run `fy state`, put its line at the top here, remove this section, open the pull request. So far 12 files
finished; the one failure is `tests/test_workbench.py`, 2 tests, not yet looked at.
