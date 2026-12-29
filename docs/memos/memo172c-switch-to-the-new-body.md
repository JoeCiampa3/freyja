STATE: base 2ea94a9c | brief none (project thread, 2026-12-29) | tests, this branch: 5353 passed, 2 failed | tests, the switch (private sheet copy, not pushed): 5143 passed, 212 red | dirty no

# Memo 172c: the whole repo rebuilt on the new body, on a private copy of the sheet

Follows memo 172b. No brief; Joe's messages of 2026-12-29 in the project. Cloud, Opus. Everything here was run on a copy of the sheet with memo 172b's cells typed in. **Your sheet and `main` are unchanged.**

## Decision summary

- **The switch works.** With the new cells, the shoulder of the model and the shoulder of the bones land on the same point when she stands. Before, the skin had to stretch 42 mm to bridge the two; now 0.05 mm.
- **All her bones are inside the inner skin**, the lower back and pelvis too. Those needed their own fix (finding 2).
- **Her arms can no longer hang straight down.** The shoulders moved 24 mm in and the arms got thicker, so a vertical upper arm presses up to 30 mm into her armpit. It clears at about 16 degrees outward, or 6 if the top of the armpit may give (decision 2).
  The body you picked holds its arms further out than that, so its look doesn't change. The controller holds them at 1.5 degrees, so that does have to change.
- **The controller copes with the new body.** In a trial, all seven of its gates passed with nothing retuned. The model has no contact between arm and chest, so the gates don't see the armpit problem.
- **Room:** the pelvis gets fuller, the arms emptier. The pelvis was already over its limit.
- **The CAD workbench file has the new joint centers.** It reaches Fusion when you pull and run the add-in.

| | Today | New | Compare with |
|---|---|---|---|
| Shoulder: model against bones, standing (mm) | 42 forward, 9 up | 0.05 | 0 |
| Pelvis, best body plan (% full) | 103 | 111 | 100 is full |
| Chest, leanest plan (% full) | 69 | 71 | 85 is the limit |
| Upper arm, leanest plan (% full) | 73 | 55 | 85 is the limit |
| Ribcage and upper spine bone (l) | 0.98 | 0.79 | |
| Outward angle a hanging arm needs, armpit rigid / giving (degrees) | 0 | 16 / 6 | the controller holds 1.5 |

**Decided by Joe, 2026-12-29** (the three below)

1. **Pelvis: 5 mm skin for now**, with the thicker skin logged for a later attempt (`docs/levers.md`). It is done on the switch's pull request: see "After the decisions" at the end, which replaces the pelvis numbers above.
2. **Soft armpit, arms 8 degrees out.** Passed to the controller's thread.
3. **The arm-across-the-body map gets its own small job**, after the switch merges.

**The decisions as they were put**

1. **The pelvis.** The skin depths by region cost it 0.36 l, and thinning the skin there back to 5 mm would return most of that. You chose by region everywhere. I recommend leaving it until the hip drive layout is redone,
   because the pelvis was over before this too.
2. **How much the armpit may give.** Arm and chest meet 95 to 130 mm below the joint. With nothing giving, she has to hold her arms 16 degrees out all the time. I recommend a soft armpit and arms at 8 degrees: the two skins then press
   16 mm into each other there, about 8 mm each side, and nothing touches below it. The controller's new rest angle waits for this.
3. **The arm-across-the-body map** (record 0043) assumes a hanging arm touches nothing. That is no longer true, so its rule for ignoring contact near the shoulder now ignores 175 mm of arm instead of 95, and 7 tests fail.
   I recommend rewriting that rule in its own small job, after decision 2 and before anything uses the map for the new body.

**What would change this:** you dislike the 270 mm body in Blender, or the sheet gives other numbers than my copy when you type the cells.

## Findings

**1. The joints agree now.** Standing, the model's shoulder sits 24.2 mm forward in the workbench frame against 24.5 for the bones. In `fy envelope gates` 34 of 35 checks pass. The last needs the new body's volume from Blender.
All 6 trunk joint checks pass.

**2. The lower back and pelvis.** Only L2 to L5 are still the male's (she has six lumbar vertebrae), hung from her L1. Her L1 sits 13 mm further back than his did, which pushed the tips of his longer vertebrae out through the back: up to 15 mm
past the inner skin. The edges of the pelvis reached 7 mm past it, because the skin there got thicker.
Now L2 is as deep front to back as her own L1 suggests, easing to the pelvis's scale at L5, and each bone is pushed in the last bit the way the shoulder bones were: 0.4 mm for the vertebrae, 2.5 to 7.2 mm locally for the pelvis's edges. No bone is outside.

**3. The spine design was drawn on the old bones.** With hers, the joint between L1 and L2 is 15.5 mm further back, T12/L1 12.8 mm, L2/3 12.5 mm, L3/4 8.0 mm; T7 to T11 move 3 to 5 mm down. L1/2 also tips by 4.6 degrees.
The machine spine of rounds 2 and 3 needs refitting to these before parts are cut. The levels are in `data/skeleton/spine_model.json`.

**4. Checks that fail on the new body.** I changed no tolerance of a check.

| Check | Number | Limit | What it is |
|---|---|---|---|
| `shoulder_room.py` G-B1, height | 7.83 mm | 0.01 | the envelope puts the neck joint 8 mm lower than the workbench; it was hidden while the mesh's shoulder was computed from the sheet |
| `shoulder_room.py` G-B1, sideways | 208.6 mm | 226.6 ± 2 | compares with memo 59's old joint; needs a new reference |
| `shoulder_room.py` G-B3 | 2.32 mm | 2.0 | two ways of measuring the ball's radius (27.0 and 29.3 mm) |

In the straight zero pose the chest's skin also sits 34 mm further forward than the arm, because the skin keeps her real posture and the model's zero pose is a straight stack (memo 154). The room analyses use the bones' joint,
so they are right. `shoulder_demand.py` G1 compares with record 0008's printed torques, re-printed at each body scale; its no-payload value now prints as 1.89 instead of 1.90 (1.8942), so I moved that reference.
Anything that hangs the arm from the model's zero pose isn't; the arm-across-the-body map did, and now uses the bones' joint.

**5. The twist joint at T8/9 cuts further into the spinal canal's place.** Its shaft reaches 10 mm in (4.75 today) and its sleeve 17 mm (12.25). There is no cord to protect, but it is the first thing to redraw when the spine is refitted. The housing itself has not moved, but her ninth left rib now runs 2.5 mm into it (1.3 before).
   The machine's back shape against a human's changes by at most 4.3 mm in any pose (memo 130b's table).

**6. How her shoulder compares with an average woman's.** Dumas's table, scaled to her chest, puts the joint 187 mm out; hers is at 168.6, 18 mm further in, and 19 mm higher. Today's was 5 mm further out than Dumas.
The bones come from one woman and are fitted under the skin of a slim body, so narrow is the expected side to miss on. It is still the largest gap to a published number in this change.

**7. How far out the arms must be, through the swing.** Outward angle (degrees) at which nothing touches, with the arm swung this far:

| Upper arm left out near the joint | 25 back | 15 back | hanging | 10 forward | 20 | 30 | 40 |
|---|---|---|---|---|---|---|---|
| 95 mm | 11 | 13 | 15 | 15 | 14 | 13 | 11 |
| 130 mm | 1 | 4 | 6 | 6 | 5 | 5 | 4 |

This table samples the skin at 6 mm; at the map's finer spacing the peaks are about 1 degree higher. Bending the elbow changes nothing, because the upper arm is what touches. Turning the upper arm 30 degrees inward lowers the peak by 1.5 degrees, but with the elbow at 60 it puts the forearm into the back of the pelvis when the arm is behind her.

**8. The controller's trial**, by its own thread, on a copy of this model: all seven gates pass. It ran the published cases only, not the unseen ones or the 100 imperfect bodies; those run once the model is on `main`. The largest changes: the lower back's forward-back peak in the fast walk falls from 84 to 74 N·m, and the hip's sideways peak in catch steps rises from 169 to 178. In every case except carrying, the arms hang 1.5 degrees out, never more than 2.5 when walking.

**9. Smaller numbers.**

| | Today | New |
|---|---|---|
| Fall room: shoulder, back, buttock, hip (mm) | 14.2, 94.1, 116.8, 157.9 | 19.6, 82.0, 111.4, 153.4 |
| Bending load on the shoulder from a sideways fall, worst direction (N·m) | 683 | 806 |
| Elbow bend at which the arm's inner shells first touch (degrees) | 78 | 72 |
| Largest cable wheel inside the shoulder ball (radius, mm) | 28.9 | 27.0 |
| Collarbone member between joints (mm) | 176 | 148 |
| Fast arm raise with 1 kg, shoulder pitch, roll and twist (N·m) | 20.6, 31.3, 9.8 | 21.6, 32.9, 10.1 |
| Slim twist motor and gearbox pairs that pass inside the upper arm | 5 | 14 |
| Least preload in the roll cable (N) | 313, set to 320 | 335, set to 340 |
| Lower back load, forward bend with payload (N·m) | 142.7 | 144.5 |
| Lower back load, twist (N·m) | 16.9 | 14.7 |
| Whole-body density needed (kg/l) | 1.232 | 1.210 |

The fall load grows because the joint sits 6 mm deeper under the skin. The wheel sizes in `shoulder_motor_class.py` (24 and 22 mm, memo 152) were chosen for the 28.9 mm ball and are not updated.

**10. The spine test rig** (L4/5) was drawn around the old disc, which has moved 3.5 mm. The rig works on its own, so I left it; its test against the disc mesh fails.

**11. Two tests changed their answer without anything being wrong in the model.** `test_bias` marks one hip result as "expected to fail" (holding torque minus standing torque growing with gain). On the new body it shrinks with gain, as it should, so the marker is out of date. It is yours, so I left it.
`test_agents_toy` plants a false claim about the upper arm's old volume for the referee to catch, and the claim no longer fits the thicker arm. It needs planting again.

## Order of work from here

1. You merge the pull request with memos 172 to 172b. Nothing changes in the model.
2. I open the second one with the switch.
3. You type the cells, enter the Blender volume and run the prompt on your PC, which also puts the new model's hash in the controller's gates file. The build should match my copy exactly; if not, that is the first thing to look at.
4. The controller gets its new arm rest angle, and its gates and the gait rerun on the new model.

## Choices I made

| Choice | Value | Why |
|---|---|---|
| Depth of L2 | her L1's, times the ratio between his L1 and L2 | the body is shallowest at L2/L3, and her L1 is the nearest bone of hers |
| Furthest a bone may be pushed in below L1 before the script stops | 8 mm | 7.2 needed; it is a guard, not a fit |
| Thorax frame allowance | 0.79 l | follows the fitted cage, as you ruled in memo 113c |
| Roll cable preload | 340 N | the same rule as before: the least that keeps it tight, rounded up to 10 N. It changes again when the arm movements are rerun |
| Arm in the arm-across-the-body map | hangs from the bones' joint | memo 154's plan |

## Limits and mistakes

- The controller's full gates, the arm movement runs, the gait and Harmonia's placement search have not run on this model. Their tests fail until they do, on purpose: they refuse results made on another model.
- My first run of the arm checks read an older fit of the bones. I reran it.
- The vertebrae below L1 were outside her skin in my first rebuild; the table said so and I had missed it until I read the spine numbers.
- I did not look at any picture of the body.

## Tests

The whole suite on the finished copy, 288 test files: **5,143 passed, 212 red** (203 failed, 9 could not start). That is one full run of 271 files plus a rerun of the 68 that were red or that I had corrected, with nothing else changed in between.
On this branch, where only this memo is new, `fy test` leaves the 2 known font failures.

Every red one, by what clears it:

| Red tests | Files | Cleared by |
|---|---|---|
| 188 | 15 controller files (`test_proto*`), `test_shoulder_joint_loads`, `test_shoulder_arm_runs` | the new hash in the controller's gates file and the arm movement runs (PC prompt, step 3) |
| 7 | `test_shoulder_adduction_check`, `test_shoulder_adduction_map`, `test_shoulder_limits` | the map's new rule (decision 3) |
| 4 | `test_characterization_file`, `test_fall_cases`, `test_thread_hinge_axes`, `test_thread_real` | your stamp on `work.upper-arm-characterization` |
| 3 | `test_gait_extract`, `test_placement_slots`, `test_placement_rules` | the gait and the placement search on your PC (steps 4 and 5) |
| 2 | `test_envelope_arm_bodies`, `test_envelope_trunk_bodies` | the new body's volume from Blender |
| 6 | `test_shoulder_room` (2), `test_agents_toy` (2), `test_bias`, `test_spine_pivot_layout` | nothing yet: findings 4, 10 and 11 |
| 2 | `test_workbench` | a cloud font difference, red before this too |

## After the decisions: the pelvis at 5 mm

The skin over the buttocks, hip sides and lower belly is set to 5 mm (10, 9 and 8.5 before). The tops of the thighs keep their depths, which is where the last 0.06 l went. The recommended depths stay in the table beside Joe's.

| | Old body | New body, skin by region | New body, pelvis at 5 mm |
|---|---|---|---|
| Room in the pelvis (l) | 5.10 | 4.74 | 5.03 |
| Pelvis, best body plan (% full) | 103 | 111 | 105 |
| Room in the belly (l) | | 3.84 | 3.90 |
| Fall room at the buttocks (mm) | 116.8 | 111.4 | 116.6 |
| Fall room at the hip (mm) | 157.9 | 153.4 | 157.6 |

- **A backward fall gets its softest landing back.** The buttocks need 113 mm to keep the force under 10 kN. With the thicker skin they had 111 and dropped to the 20 kN class.
- **The shoulder joint, the model and the sheet cells do not change.** The upper body's bones are fitted under the recommended depths, so Joe's setting for the pelvis can't move them. Without that, the joint moved 0.4 mm for no physical reason: the cover code groups skin samples by depth, and the groups shift when any region's depth changes.
- Joe's concern, for the later attempt: the glutes change shape a lot from standing to sitting, and 5 mm may look odd there.
- Joe's sheet, read on 2026-12-29 after he typed the cells, builds the same model bit for bit (06fed58998af).
- Joe's Blender volume of the new body, 53.6833 l, is entered. Blender 5.3.1 run in the cloud gives the same number, and the repo's own calculation gives 53.679 (0.01 % less, the way the faces are split).
- The pelvis's edges now need a push of at most 4.9 mm to stay inside the inner skin (7.2 before).
- On the 288 seed plans of the body plan tests, 72 are now tight instead of over (24 before). All 1,152 current plans are still over, because of the pelvis.
- The shoulder packaging search is sensitive to changes this small: some layouts that were not chosen came out different. The two in use, and the cable drive built on them, are unchanged.
- I had left out one step (`tjc_audit.py`) and the spine's typed volume in the body plans, 0.5612 to 0.5611 l. The tests caught both.

**Tests after this change** (the switch, PR 199): `fy test` ran 154 files, 2,824 passed and 213 red, and reused 2,366 tests in 135 files. The 2 that waited for the Blender volume pass now, and `fy envelope gates` passes 35 of 35. The 213 are the table above without that row, plus 3 in `test_proto_qp.py`, which arrived with the faster controller (PR 198) and wait for the model's hash like the other controller tests.

**What is left before PR 199 can merge:** the cells are typed (read back on 2026-12-29, and the sheet builds the tested model exactly) and the volume is in. Next is the PC prompt (memo 172d), then your stamp on `work.upper-arm-characterization`.
