STATE: base memo 167b | follow-up asked for by Joe 2026-12-28, no pull request | tests: none run, experiment files only | nothing in the sheet or model changed

# Memo 167c: the hinge needs two motors a side, not three, but has no good answer to a side fall

![Her right shoulder from above, standing and in a side fall](memo167c-assets/fall.png)

## Decision summary

- **Two motors a side.** The hinge does not need its own. Gear it to the roll joint, 0.53 degrees of hinge for each degree of roll, and one motor turns both. The same AKE80-8 motor is strong enough.
- **It still moves most like a human.** With the joint at 176 mm it is 9, 31 and 28 mm from a human's shoulder reaching, out to the side and overhead (12 people). Memo 166d's fixed drive is 38, 59 and 76.
- **The side fall is where it loses.** Pushed straight in 45 mm, it needs the ribs to give 68 mm; the fixed drive needs 39. Turning it 50 degrees on the way in brings that to 33, but the picture shows why that is not an answer: the hinge tube would have to leave its mount in the ribs and come out through her back.
- **Both layouts share a bigger fall problem.** At the new joint place a straight hanging arm is 2 mm from the ribs, so the arm itself hits them almost at once, whatever drive is inside.

| Joint at 176 mm | Hinge, geared | Fixed drive (memo 166d) |
|---|---|---|
| Off a human, reaching / side / overhead, 12 people | 9 / 31 / 28 mm | 38 / 59 / 76 mm |
| Skin out at worst | 3 mm | 2 mm |
| Ribs in, standing | 30 mm | 24 mm |
| Ribs in, 45 mm side fall, straight | 68 mm | 39 mm |
| Same, with the drive turning | 33 mm, not buildable as drawn | 24 mm |
| Motors a side, twist not counted | 2, inside the ribs | 2, pitch inside the ribs, roll not placed |

**Decision for Joe.** What comes next? I recommend the fall plan, before either layout: how she takes a side fall when the hanging arm is this close to the ribs. The answer could rule the hinge out or put it level. Until then, keep the fixed drive as the working layout.

**What would change this:** a fall plan that does not need the shoulder to move in, for example ribs or padding that take the load through the arm. That would remove the hinge's main fault.

## Findings

**1. Gearing.** One fixed ratio with no dead band, fitted to both human sources, gives a mean miss of 14.2 mm (12 people) and 17.5 mm (one man). The three-motor rule gives 10 / 22 / 9 mm in the same three poses, so the third motor buys 9 mm out to the side and 19 overhead.
- On the one recorded man the geared hinge is 26, 17 and 29 mm off. The three-motor rule is 26, 25 and 48.
- Gearing to pitch instead does not work: 68 mm off out to the side.
- What it gives up: the hinge cannot move on its own, so no shrug and no holding it in neutral for a heavy lift.
- The arm comes within 22 degrees of the pitch axis, against the 26 I aim for. A refit gets 27, with the ribs at 34 mm.

**2. The shared motor.** Worst load at the roll joint, roll and hinge together: 28.7 N·m and 188 deg/s; 34.3 N·m in short strokes with 1 kg; 19.9 N·m holding 1 kg. Through 3.2:1 and an estimated 84 % rope efficiency that is 10.7 N·m at the motor against 12 rated, 12.8 in short strokes against 30 peak, and 100 rpm against 150.

**3. Fit in the chest.** Two motors take 0.52 l a side with clearance, against 0.77 for three. They find room beside the spine in an EMPTY chest. The hinge's 60 mm rope wheel does not: it misses by about 8 mm at any depth up to 100 mm along the hinge. The hinge only turns 56 degrees, so a part wheel may fit. I have not drawn one. The gearing also wants a wheel of about 90 mm or a second stage, which makes this harder.

**4. Getting to one or none.** Pitch is the easier one to move out, by a rope to the abdomen, if its motor there is fixed to the chest and not the pelvis. I did not test this. Moving a motor onto the shoulder itself dented the ribs by 46 mm or more in memo 167.

**5. The fit.** The hinge from the best-motion search sits 73 mm from the joint, and there its tube and the pitch wheel want the same space. Moved to 84 mm, the parts clear.
- Skin out 2.6 mm, ribs 30 mm, no arm directions lost.
- A second method, run on the three-motor rule, gives 4.0 mm of skin and 29.6 of ribs.

**6. Side fall, ribs in at 0 / 29 / 45 / 57 mm of travel.**

| | 0 | 29 | 45 | 57 |
|---|---|---|---|---|
| Straight in | 30 | 57 | 68 | 72 |
| Turning 28 degrees, as memo 166c | 30 | 39 | 53 | 60 |
| Best turn found, up to 60 degrees | 30 | 33 | 33 | 35 |
| Hanging arm's core alone | 0 | 22 | 34 | 43 |

## Limits

- No second model reviewed this memo.
- Roll and hinge loads were added as sizes, which overstates the motor's load. Rope efficiency is an estimate.
- The chest was tested empty of everything but the spine.
- Ribs are counted to 2 mm clear with the arm hanging. Falls that push the shoulder forward or back were not run.
- Human paths are not rescaled for the narrower shoulder, in both layouts.
- Not done: rope paths, hinge bearings, the twist motor, strength.

Scripts in `experiments/dg-017-human-shoulder/package/scripts/`: `move_joint.py`, `couple.py`, `coupled_loads.py`, `geared_fit.py`, `sidefall.py`, `fig_fall.py`. Results in `package/data/in17/`.
