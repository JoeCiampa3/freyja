# Memo 130: the spine model, human and V1 machine under the skin (spine-model brief 1, Checkpoint A)

STATE: base 2a5ebb10fbff | brief architecture sha256:0e614c5f7cfa, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 4235/4264 | dirty yes (this memo)

`fy state` at 2a5ebb1: 34 files run, 668 passed, 1 skipped; 3600 tests in 202 files reused; 121.2 s with 8 workers.

## Decision summary

- **Answer to Joe's question:** the machine's back skin differs from the human's by more than 3 mm at **all 20 poses**, upright included. Upright: 25.5 mm. Smallest: extension 15, 22.2 mm. Largest: forward 40, 98.4 mm.
- **Two causes, and the numbers separate them:**
  - **No springs.** With no springs the V1 column is a mechanism. At a total of 0 the cable preloads drive 8 of its 9 pivots onto alternating stops, so "upright" is a zigzag: L4/5 at +12.7 deg flexion against L5/S1 at −5.1. The chest top sits 23.6 mm off (22.8 mm forward, 5.7 mm right). Round 3 says the same: "springs off: 8 of 9 levels on stops".
  - **The rigid T1–T8 block.** Even with perfect spring sharing over the nine pivots, the machine is about 1 mm from the human per degree of bend, because the human spreads the bend over 17 levels and the machine over 9. Back max: forward 20 20.7 mm, forward 40 41.3, side 30 34.6, twist 20 20.9, walking peak 9.5. Springs cannot buy that back.
- **The 3D model reproduces round 3:**
  - hang lean 60: 14.01 deg / 37.22 mm against memo 124's 14.0 / 37.2;
  - worst hold, reach lean 30: 20.39 / 45.45 against round 3's 20.39 / 45.5;
  - twist step at 30.9 deg: 26.80 mm against memo 124's 26.8.
- **The solver is round 3's own,** in Python and in the page. Worst difference against round 3's case runner, against the 0.05 deg gate: 6.3e-9 deg (Python), 6.2e-9 (node), 3.0e-5 (in the browser, against the file's 4-place angles).
- **The 6905 housing loses clearance** against round 3's 6805 numbers:
  - rib 9 heads: L9 −3.44 mm (6805: −1.27), R9 −5.31 (−3.12);
  - spinous processes: T8 10.51 mm (13.01), T9 17.70 (20.24);
  - skin: 34.39 mm (37.01);
  - canal intrusion: bearing 2 11.5 mm (8.75), sleeve 15.0 (12.25).
  This is a finding, not a reason to change the bearing.
- **The human cannot twist 30.9 deg.** The in-vivo axial sum is 27.4 deg, and 27.397 is the largest total the rounded shares allow. Twist ±30.9 is refused, not clipped; the table compares the machine with the human at 27.397.
- **Decisions for Joe:**
  1. G9 by eye (the sheets below): is the view good enough? Recommended: yes.
  2. Add round 3's spring presets (stock springs that fit, balanced couple) as further machine columns in the table? Recommended: yes, before Checkpoint B. No-springs is the worst case and hides how much springs fix.
  3. Accept the 6905's 2.2 mm deeper re-root of the rib-9 heads into the housing (round 3 already re-roots L9 by 1.27 mm)? Recommended: accept, and size the head cut in CAD.
  4. Checkpoint B: wait for decision 2. Recommended: wait.
- **What would change this:**
  - Springs move only the first cause: upright would go to 0 and the bent poses would drop towards the ideal-sharing numbers, still 9.5 to 46 mm.
  - Only a bending T1–T8 block brings the bent poses under 3 mm. That is a design change, not a tuning one.

Branch `claude/spine-model` from `origin/main` at bdbcc3f, still its tip at the push. body-mesh-brief1 Part A (memo 127) was not on main: I merged branch `claude/body-mesh` at 9bd17ec (merge commit d87090e). Memo number 130 was free (reserved by 6098800).

## The pose table (`data/skeleton/spine_diff.json`)

Machine against human, skin displacement in mm. Regions: back 467, waist sides 177, front 692 vertices. "Ideal" is the machine with round 3's moving-column shares at the same totals: the rigid block's cost alone (computed for this memo; see "Numbers outside the file"). "Sharing" is the machine against that ideal: the no-springs redistribution alone.

| Pose | Machine total reached, deg | Back max / p95 | Waist max | Front max | Chest top | T8/9 step change | Back: sharing only | Back: ideal vs human |
|---|---|---|---|---|---|---|---|---|
| upright | 0 | 25.5 / 24.8 | 30.5 | 29.8 | 23.6 | 0.00 | 25.5 | 0.0 |
| forward 20 | fe 20 | 49.8 / 47.3 | 36.4 | 49.7 | 43.5 | 0.00 | 29.7 | 20.7 |
| forward 40 | fe 40 | 98.4 / 96.4 | 64.0 | 98.5 | 93.5 | 0.00 | 58.1 | 41.3 |
| forward 60 | fe **57.07** (stops; 60 refused by the reach) | 71.4 / 70.1 | 43.0 | 72.7 | 68.6 | 0.00 | 25.4 | 46.3 |
| extension 15 | fe −15 | 22.2 / 21.7 | 21.9 | 22.0 | 21.0 | 0.00 | 9.4 | 19.0 |
| side 15 right | lb 15 | 42.0 / 39.0 | 35.5 | 47.1 | 35.1 | 0.06 | 36.8 | 17.3 |
| side 15 left | lb −15 | 29.8 / 28.7 | 27.5 | 31.2 | 24.8 | −0.06 | 30.3 | 17.3 |
| side 30 right | lb 30 | 45.0 / 43.0 | 37.0 | 51.3 | 41.9 | 0.12 | 32.0 | 34.6 |
| side 30 left | lb −30 | 44.9 / 43.1 | 36.4 | 49.9 | 42.4 | −0.12 | 31.0 | 34.6 |
| twist 10 left | ar 10 | 33.8 / 28.3 | 32.2 | 33.5 | 22.2 | 8.25 | 25.4 | 10.4 |
| twist 10 right | ar −10 | 34.3 / 31.1 | 33.6 | 34.2 | 25.4 | −8.23 | 25.6 | 10.4 |
| twist 20 left | ar 20 | 43.6 / 35.6 | 41.0 | 43.0 | 21.5 | 16.26 | 25.1 | 20.9 |
| twist 20 right | ar −20 | 44.5 / 39.7 | 39.3 | 44.0 | 27.6 | −16.15 | 25.6 | 21.0 |
| twist 30.9 left | ar 30.9 (human refused; vs human at 27.397) | 54.1 / 47.3 | 47.5 | 52.2 | 21.2 | 24.66 | 24.9 | 36.9 |
| twist 30.9 right | ar −30.9 (as left) | 59.9 / 51.6 | 46.0 | 58.9 | 30.3 | −24.42 | 25.6 | 36.6 |
| hang lean 30 | fe 19.02, round 3's moment profile | 77.2 / 75.5 | 60.4 | 77.2 | 73.2 | 0.00 | 58.3 | 19.7 |
| hang lean 60 | fe 38.05 | 97.7 / 95.4 | 64.7 | 97.7 | 92.4 | 0.00 | 59.4 | 39.3 |
| side lean 45 | fe 28.54 | 90.7 / 88.3 | 65.1 | 90.7 | 85.0 | 0.00 | 62.2 | 29.6 |
| reach lean 30 | fe 19.02 | 77.2 / 75.5 | 60.4 | 77.2 | 73.2 | 0.00 | 58.3 | 19.7 |
| walking peak | fe 3.0, lb 8.0, ar 4.25 at once | 41.5 / 38.5 | 39.1 | 43.4 | 33.6 | 3.55 | 38.2 | 9.5 |

**One line: the machine's back skin is more than 3 mm from the human's at all 20 poses (22.2 to 98.4 mm). Without springs even upright is 25.5 mm off. With perfect sharing it would still be over 3 mm at every pose but upright (9.5 to 46.3 mm), because T1–T8 do not bend.**

Reading the table:

- **The holds are round 3's own fe cases.** Each is a fraction of the V1 forward range (57.07 deg) with its moment profile, so "side lean 45" is a forward hold at 0.5 of the range, as in round 3, not a side bend.
- **hang lean 30 and reach lean 30 give identical angles,** although reach lean's moments are larger. The column is bang-bang: four thoracic pivots on their extension stops and three lumbar on flexion stops, and both moment profiles rank the levels in the same order.
- **Spinous step change** is the machine's T8-to-T9 sideways step minus the human's. The machine's own step is 26.80 mm at twist 30.9 left (memo 124: 26.8) and −26.55 right; the human's is 2.14 mm at 27.4.

### The screenshots

Rendered by the Spine pane itself (`#/spine`, headless Edge, 1600 × 1100), one tile per pose. Bones: BodyParts3D, (c) The Database Center for Life Science, CC BY-SA 2.1 JP, fitted (`data/skeleton/ATTRIBUTION.md`), and the NIH 3D female pelvis. Skin: the MakeHuman workbench body.

Back view, human (tan) and machine (blue, see-through), bones and the 6905 housing marker (green):

![back](memo130-assets/sheet-back.jpg)

Side view, from her right:

![side](memo130-assets/sheet-side.jpg)

Heat maps of the machine's skin by its distance from the human's (grey 0, yellow 3, orange 10, red 30, purple 100 mm). At twist 30.9 the human is refused, so the page draws no map; the file's numbers there compare with the human at 27.397.

![heat back](memo130-assets/sheet-heat-back.jpg)

![heat side](memo130-assets/sheet-heat-side.jpg)

Close-ups:

- `upright-side.jpg`: the no-springs zigzag at zero total. The machine's chest is 22.8 mm forward of the human's.
- `forward-40-side.jpg`: the worst bend.
- `hang-lean-60-heat-side.jpg`: memo 124's headline hold.
- `twist-30_9-left-back.jpg`: the machine alone, with the twist and the housing.
- `walking-peak-heat-back.jpg`: walking's peak, 41.5 mm.
- `pane.jpg`: the whole pane with its controls.

![upright side](memo130-assets/upright-side.jpg) ![pane](memo130-assets/pane.jpg)

## Findings

1. **No-springs upright is not straight** (G3 is met; this is what round 3's solver gives).
   - At total 0, the per-level fe from T9/10 down is [−1.32, −1.44, −1.52, −1.68, −3.81, −2.66, 4.79, 12.74, −5.11] deg, and lb is [−1.6, −1.8, −2.3, −2.2, 5.2, 5.7, 3.9, −4.3, −2.6].
   - 8 of 9 levels are on a stop on each axis (L3/4 is the free one).
   - The chest top is off by [22.8, −1.7, 5.7] mm.
   - On round 3's 2D measure: fe redistribution 17.53 deg and column-top shift 22.25 mm; lb 14.8 deg and 3.98 mm.
   - The brief defines the machine as the solver's answer, so the table uses it. It makes "upright" a poor reference for the machine without springs.
2. **The rigid T1–T8 block costs about 1 mm of skin per degree of total bend,** even at perfect sharing (table, last column). It applies to every bend and twist pose. Only a bending upper block reduces it.
3. **Forward 60 is past the machine's reach.** The stop sum is 57.07 deg, and the solver stops at 57.0667 (reach minus round 3's 1e-4 rad back-off). The page says so and draws the machine at that limit.
4. **Twist 30.9 is refused for the human.** rom.json's in-vivo axial ranges sum to 27.4 deg. With its 4-place shares, the largest total that keeps every level in range is 27.397 (T1/2 is the limit).
   - The same rounding gives these largest totals, each a little below its range sum: forward 93.669 of 93.73 (L1/2), back 44.818 of 44.87 (T1/2), side 37.736 of 37.8 (T5/6).
   - The share sums are 0.9999, 1.0002, 1.0 and 0.9997.
5. **6905 against 6805.** All are clearances in mm; negative means interference.

   | Part | 6805 (round 3) | 6905 |
   |---|---|---|
   | rib L9 | −1.27 | −3.44 |
   | rib R9 | −3.12 | −5.31 |
   | ribs 10 to 12 | 11.4 to 80.2 | unchanged |
   | T8 spinous | 13.01 | 10.51 |
   | T9 spinous | 20.24 | 17.70 |
   | skin | 37.01 | 34.39 |

   - **Canal intrusion,** 6805 → 6905, mm: bearing 1 3.75 → 6.25, bearing 2 8.75 → 11.5, sleeve 12.25 → 15.0, shaft 4.75 unchanged.
   - **The housing marker** overlaps bone at every pose: T6 3388, T7 6544, T8 8098 and T9 2449 mm³. It sits in the vertebral bodies by round 3's design (departure from bone 10.5 mm).
   - **Distance to the posed skin:** 34.41 mm at every pose. The parts are coaxial with the twist axis, so twist changes no bone clearance.
6. **The pivot centre is an assumption.** Each pivot is the disc centre moved by detail.json's seat shift along ap and its drop along −n (L5/S1: shift −1.0, drop 1.0 mm). The shifts match lead_column.json `as_detailed.pivot_shift_mm` exactly. The dome's sphere-centre height is not in round 3's files.
7. **The main checkout's fitted meshes were stale** (by header only). I copied freyja-115b's copies into this worktree; the disc frames match round 2's levels.json (T0). Joe's main clone needs `--source` regeneration, or a copy, before `fy skeleton spine-model` runs there.
8. **G8 gap in my own T1, fixed (2a5ebb1).** Eight round 2 and 3 files that the solver reads or imports were not hashed, so a change to them would not have marked the files stale. A traced test now holds the list.
9. **The tests that pin the pane list changed for the new pane:**
   - test_workbench.py: PANES, and two key loops;
   - test_ui_static.py: the script list and the CSP-checked panes.

   No sim pane or Body tab test changed. At 1100 px the fifth tab overflowed the top bar by 20 px, so the tab padding goes from 6 to 4 px below 1180 px. The test is unchanged.

## T0: the facts the brief rests on

| Fact | Checked | Result |
|---|---|---|
| Skeleton fit and MakeHuman mesh share the workbench frame and sculpt posture | spine_model.json and spine_skin.json frames; spinous tips' depth under the skin (spine_column.json); round 2's disc frames | Holds. Same frame strings. The tips are 5.2 to 17.6 mm under the skin, all 17 inside. Disc centres and normals match round 2's levels.json within its rounding (0.1 mm, 0.001) on 11 levels. No rest bake. |
| Human ranges and shares in rom.json with source tags | spine_model.json `human` | Holds. `shares.whole_t1_s1` with per-value tags. Rounding as in finding 4. |
| Pivots after memo 124's seat move, stops and levers in lead_column.json | spine_model.json against lead_column.json `as_detailed` and the solver's page arrays | Holds. Shifts equal. Lever arrays equal the page's (test). Stop sums: flex 57.0724, ext 20.4276, lb 31.4. |
| Twist axis [1.42, 1261.81, 0.70], direction [−0.204, 0.979, 0.020], ±30.9 | twist_choice.json `recommended` | Holds. [1.4175, 1261.8079, 0.7], [−0.204, 0.9788, 0.02], 30.9, stop 32.9. |
| Lumbar does not twist below T8/9 (facet stops, 1.6 deg of play) | twist_choice.json `anti_twist_below.per_level.play_deg` | Play sums to 1.606 deg over the nine levels (0.13 to 0.20 each). The model holds them at 0 twist: the play is not modelled. |
| 6905 pair, static SF 2.31 (NSK, NTN, Misumi) and 2.18 (SKF) against 1.60 | bearings.md (2b41fd4) | Holds. C0 4.55 kN and SKF 61905 4.3 kN give 1.60 × C0/3.15 = 2.31 and 2.18. |
| NTN shoulders 27 / 40 mm | bearings.md | Holds. NTN's mounting table gives 6905 da min 27, Da max 40. |
| Housing +2.5 mm radius, +2 mm width, +21 g per bearing | bearings.md | Holds. 37 → 42 mm OD, 7 → 9 mm, NSK 0.021 → 0.042 kg. |
| spring-model.html's JS port checked within 0.0046 deg at its presets | round 3 claims.md C4, spring_model_check.json | Holds. 0.004633 deg (presets); 0.0 deg over 26 cases. |

The round 3 files read and their commits:

- 7423799: rom.json, twist_choice.json, detail.json, springlib.py, build_spring_model.py, lead_column.py, twist_fit.py, meshlib.py, r2path.py, and the round 2 copies column.py, spinelib.py, levels.py, leadcheck.py, leadcheck.json, levels.json, reversal.json, targets.json, spine_articulation.json.
- ab0ba5f: twist_design.json.
- 2b41fd4: bearings.md.

## Gates

| Gate | Result |
|---|---|
| G1 Rest | Holds: every bone is the identity at zero, within 1e-12, against the 0.001 mm gate. Tested in Python and in the page. |
| G2 Human pose | Holds: angles are total × share within 1e-9 deg, and none passes its range. Past the limit, refused with a message (Python and page). |
| G3 Machine pose | Holds: round 3's 'off' cases and five totals per axis. Worst 6.3e-9 deg (Python), 6.2e-9 (node), 3.0e-5 (browser, against the file). Twist only at T8/9. |
| G4 Shared weights | Holds: one weight set. Identical angles give a 0.0 mm skin difference (T2). The page skins with the same file. |
| G5 Weights | Holds: 1 to 4 influences, summing to 1 within 1e-6. 1264 vertices on the ribcage; 0 capped. Spine bones are split by height between knots. |
| G6 Difference numbers | Holds: a hand-built two-level case gives the closed form 2·100·sin 5° = 17.4311 mm, to 0.001 mm. The spinous step is 60 sin θ. The page's region numbers equal the file's within 0.01 mm at 5 poses. |
| G7 Collisions (report) | At rest, 163.6 mm³: the fit's own interpenetration, mostly L1-L2 64 and L5-pelvis 98.5. Machine 58 to 354 mm³ (worst twist 30.9 left, with T8-T9 58.25 mm³; round 3's spinous cut for the sweep is 41.6). Human up to 206.5. |
| G7b Twist housing (report) | Finding 5. |
| G8 Determinism | Holds: a fresh build equals the committed bytes, and a changed input marks the file stale. Finding 8. |
| G9 (Joe) | The controls are tested (sliders, load cases, Human / Machine / Both, Skin, Bones, heat map, cameras). Screenshots above. |
| G10 | Holds: no sim or Body test changed. test_workbench (sim pane included), test_ui_sim, test_ui_body and test_ui_bodypage pass. |

## What was built

| Commit | Task |
|---|---|
| a7982cd | CLAUDE.md brief line |
| d87090e | Merge of memo 127 |
| fc242c4 | T1: `spine_model.py`, `fy skeleton spine-model`, `spine_model.json` (29 tests) |
| 803ed48 | T2: the skin's spine split in `tools/envelope/skin.py`, `spine_skin.json` (11) |
| 438dc9e | T3: `spine_machine.py`, round 3's solver read-only, Python and node (8) |
| 0b93c84 | T4: `spine_diff.py`, `fy skeleton spine-diff`, `spine_diff.json`, 136 KB (15) |
| bd95184 | T5: the Spine pane, `#/spine`, g v (13) |
| 2a5ebb1 | G8 input fix (+1) |

**Why a new pane, not a mode of the sim pane:** the sim pane is built round recorded MuJoCo runs (the run list, frames, traces). The spine needs none of them and would have had to bypass all of it.

## Tolerances

| Value | Where it comes from |
|---|---|
| G1 0.001 mm, G2 1e-9 deg, G3 0.05 deg, G6 0.001 mm | The brief's. |
| Level centres against round 2: 0.051 mm and 6e-4 | levels.json is written to 0.1 mm and 0.001, so a half-step is 0.05 and 5e-4, plus float slack. Set from that rounding, not from the result. |
| The file's angles: 1e-4 (human), 1e-3 (machine re-solved) | The file writes 4 decimal places. The holds' moment profiles are also rounded to 4 places when re-solved. |
| The page's skin against the file: 0.01 mm | Chosen before the run. The page holds positions in Float32 for display (about 1e-4 mm at 1 m). Measured: within it at 5 poses. |
| 0.5 mm voxels (G7) | The brief's. |
| Heat ramp 0/3/10/30/100 mm | Display only. Changed from my first 0/3/10/20 after the first screenshots, because 20 mm saturated every bent pose's upper body. |
| Waist sector 45 to 135 deg, region rule | Fixed in the module docstring before any result. |

## Numbers outside the file

The "ideal vs human" column above was computed for this memo with the module's own functions:

```
for each pose in spine_diff.poses(model):
    Xi = pose_machine(model, ideal_angles(model, machine_angles(...)))
    compare with pose_human(model, total)   # the human at its largest total where refused
    g6(...)
```

It is not in spine_diff.json. If Joe takes decision 2, it belongs there as a column.

## My mistakes

- The T3 commit message says the node harness matches within 1e-6 deg, but the test asserts the 0.05 deg gate. The measured worst is 6.2e-9 deg, so the claim is true; the test does not hold it.
- In T3, two of my test bugs showed red before the module was wrong: np.allclose on the `names` list, and the node harness passing arrays where `SpringColumn` needs a `Units` object.
- In T4, I wrote the module before running the new test file red. The red run then failed for the missing file, and the three hand-built cases passed against the module already written.
- In T1, my input list missed eight round 2 and 3 files (finding 8).
- My first heat ramp saturated, and my first heat-sheet label for twist 30.9 said "vs human at 27.4" over an image with no map. Both were fixed before commit.
- A `zero total` shortcut in an early `solve` hid the upright zigzag. I removed it before T3.

## Questions for Joe

1. G9 by eye: is the view good enough (sheets above; `fy ui`, then Spine, or g v)?
2. Add round 3's spring presets as machine columns before Checkpoint B (recommended)?
3. Accept the 6905's deeper rib-9 head re-root (−3.44 / −5.31 mm)?
4. **The repo is public.** The memo's sheets are renders of the fitted BodyParts3D bones, credited as data/skeleton/ATTRIBUTION.md asks. That file says to check with you before anything derived is published, and data/skeleton's tracked fit PNGs are the precedent. Keep them in the memo?
5. Regenerate the main clone's fitted meshes (finding 7)?
6. Shoulder audit (memo 127, 42 mm sculpt against the model's shoulder joint centre) is still open.
