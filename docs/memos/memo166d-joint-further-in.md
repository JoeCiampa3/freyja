STATE: base cf99ad7 (memo 166c) | light study, no pull request | tests: see the commit | dirty no

# Memo 166d: the slimmer shoulder drive with her joint 17 mm further in

![Arms hanging, both joint places](memo166-assets/joint-in-hanging.jpg)

![A side fall from above, joint 17 mm in](memo166-assets/side-fall-from-above-in17.png)

> **Provisional (2026-12-29).** Memo 167f now puts the joint at about 172 mm, not 176, and finds the model's joint too low as well. This memo moved it sideways only. Rerun it once Joe settles the joint's place, height included.

## Decision summary

- **Moving the joint in hides the drive, and the ribs pay for it.** With the joint 175.5 mm from her midline (memo 167b), nothing sticks out with the arm hanging and 2 mm at worst, against 5 and 6 before. The ribs have to go in 24 mm instead of 10.
- **The armpit crease fills half as much** on the lowered sculpt: 9 mm instead of 19.
- **Motion hardly changes.** 38, 59 and 76 mm from a human's reaching, out to the side and overhead, against 36, 54 and 77.
- **Side fall:** the 28 degree turn of memo 166c still works. The full 57 mm of travel needs no more than the 24 mm already set in. The chest room lost is larger: 51 ml a side at 45 mm of travel, against 8.
- **A straight hanging arm is now the tight spot.** Its hard core is 2 mm from the ribs, against 18 before. It should hang about 8 degrees out, where the gap is 9 mm. This is true of any drive.
- **Her outline stays.** The shoulder tip moves in about 4 mm and the elbow 17 mm.

**Decision for Joe:** none here. Whether the joint moves is memo 167b's question. Which drive goes on should wait for the hinge refitted by the same rules.

**What would change this:** the joint's true place. Each mm further in takes roughly 1 mm off the skin until the drive is covered, and adds a little under 1 mm to the rib dent. At 185 mm expect a dent of about 16 mm, at 165 about 33 (scaled, not run).

## Numbers

| | Joint today, 192.5 mm (166b, 166c) | Joint at 175.5 mm |
|---|---|---|
| Skin out, arm hanging | 5.3 mm | 0 |
| Skin out, worst direction | 6.4 mm | 2.1 mm |
| Armpit crease filled, lowered sculpt | 19 mm | 9 mm |
| Same, reaching forward | 23 mm | 14 mm |
| Arm directions lost | 0 | 0 |
| Ribs in, standing | 10 mm | 24 mm |
| Ribs, 45 mm of fall travel, straight / turning 28 degrees | 32 / 10 mm | 39 / 24 mm |
| Ribs, 57 mm of travel, straight / turning | 34 / 10 mm | 42 / 24 mm |
| Chest room lost per side, standing | 5 ml | 27 ml |
| Same, 45 / 57 mm of travel, turning | 8 / 17 ml | 51 / 81 ml |
| Hanging arm's core to the ribs, straight down / 8 degrees out | 18 / 25 mm | 2 / 9 mm |
| Fall travel before that core meets the ribs, straight down / 8 degrees out | 19 / 28 mm | 2 / 12 mm |
| Holding torque, pitch / roll | 9.0 / 12.5 N·m | 9.1 / 12.6 N·m |

| Distance from a human's, mm | Today, one fixed centre | 166b layout | Refitted |
|---|---|---|---|
| Walking, arm back / forward | 0 / 7 | 10 / 12 | 10 / 11 |
| Reaching forward | 46 | 36 | 38 |
| Hand to face | 29 | 32 | 33 |
| Out to the side | 74 | 54 | 59 |
| Overhead | 101 | 77 | 76 |

- **Keeping the old parts where they are does not work.** With the joint moved and the drive left in place, 6 % of arm directions are lost, the skin goes out 10 mm and the motion is about as far off as today's: 53, 73 and 101 mm.
- **Can the ribs give less?** Searches that charged more for ribs got to 20 mm but lost 2 to 3 % of arm directions. I did not take them, since fewer movements is not on the table.
- **Eight searches in all.** The four at the original weights gave 2 to 6 mm of skin and 23 to 24 mm of ribs. I took the best on skin.
- **The pitch motor** still does not fit outside the ribs without a 34 to 37 mm dent, so it stays in the chest.

**Second check** (a lattice instead of surface points; random points against the ribs' outline): skin 0 hanging and 1.5 mm at worst, against 0 and 2.1. Ribs 22.9 standing and 39.5 pushed straight in, against 24.2 and 39.2. Volumes 27 and 50 ml, against 27 and 51. The standing dent differs by 1.3 mm because the two sample the same edge at different spacing.

## How the joint was moved

- Chest skin and ribs stay. The arm is her sculpt's own arm, lowered about the new joint until the elbow is straight below it. The joint ball, the arm's core and its skin follow.
- The hinge thread has switched to this rule. Its numbers in memo 167b used an older one, so they do not compare with these.
- Upper arm length here is 266 mm, as the sculpt gives with the elbow left in place, against 255 in the sheet (memo 167b noted it).
- Human paths are not rescaled for the narrower shoulder. Scaling would shrink them by several percent.

## What is not done

Everything memo 166c lists: the hinge, the collarbone's path, the ropes as it turns, strengths, bearing margins. Not reviewed by a second model. 176 mm is itself an estimate. Nothing in the sheet or the model changed.

Code: `experiments/memo166-shoulder-shape/joint.py`; set `JOINT_IN_MM=17` and `LAYOUT` for the other scripts. Layout in `data/slim-in17-0-25-0-1-0.3.json`.
