STATE: base 3e21086 (memo 166b) | light study asked by Joe, no pull request | tests: see the commit | dirty no

# Memo 166c: the ribs and a fall onto her side, with the slimmer shoulder drive

![Her right shoulder from above in a side fall](memo166-assets/side-fall-from-above.png)

![How far the ribs must give](memo166-assets/side-fall-ribs.png)

## Decision summary

- **The drive does not need the 31 mm rib dent.** If the drive turns 28 degrees as the shoulder is pushed in, its front end swings forward round the ribs. The ribs stay set in the 10 mm the drive needs standing.
- **It gives the full fall travel, not only today's.** 57 mm is what the fall plan reserves and today's ribs leave 45. With the turn, both cost the same 10 mm.
- **Chest room lost: about 8 ml a side** for 45 mm of travel and 17 ml for 57. Pushed straight in it is 75 and 106 ml.
- **The turn costs nothing standing.** During a fall the drive pushes the skin at the front of the armpit about 9 mm further than it does standing (28 mm against 19), for a moment.
- **A problem the drive does not cause: her own arm.** If the arm hangs at her side, its hard core meets the ribs after 19 mm of travel, today's design included (memo 156). By 45 mm the ribs beside the armpit would have to give 21 mm, by 57 mm 30. No shoulder drive fixes that.
- **This is geometry only.** The hinge, the part that turns it, the collarbone and all strengths are undesigned.

**Decision for Joe:** what comes next for this layout? I recommend first settling where her shoulder joint sits (memo 167's first question), because moving it changes every number here. Then draw the collarbone and the hinge.

**What would change this:** the joint moving inward, no room for a collarbone that curves round the roll wheel, or a fall force that jams the hinge.

## How the turn works

The shoulder already rides on a collarbone that shortens in a fall (adr-0025 D6). The drive reaches inward and forward from the joint, so pushed straight in, it hits the ribs at once. A vertical hinge through the joint's centre, locked in normal use, lets the drive swing forward instead. The hanging arm turns about its own length with it, so the arm and the drive do not move against each other.

The turn has to come early: one degree for each millimetre, up to 28. A link from the chest to a point about 57 mm from the hinge would do that. That is an idea, not a design.

## Numbers

Rib depth is to 2 mm clear of the ribs' outer face, with the arm hanging. Each entry is the most needed at any point on the way in.

| Travel | Meaning | Straight in | Turning 15° | 20° | 25° | 28° | Today's joint alone | Hanging arm's core |
|---|---|---|---|---|---|---|---|---|
| 0 | standing | 10.4 | 10.4 | 10.4 | 10.4 | 10.4 | 0 | 0 |
| 29 mm | 40 kN force limit | 28.5 | 12.8 | 10.4 | 10.4 | 10.4 | 0 | 10.7 |
| 45 mm | what today's ribs leave | 31.6 | 18.1 | 13.7 | 10.4 | 10.4 | 0.2 | 21.1 |
| 57 mm | 20 kN force limit, reserved | 34.1 | 18.6 | 14.8 | 10.9 | 10.4 | 7.8 | 30.3 |

| Chest room taken, per side | 45 mm | 57 mm |
|---|---|---|
| Drive, straight in | 75 ml | 106 ml |
| Drive, turning | 8 ml | 17 ml |
| Hanging arm's core | 39 ml | 104 ml |
| Drive turning, and the arm | 47 ml | 119 ml |

**A higher force limit alone does not help.** Doubling it to 40 kN halves the travel but still needs a 28.5 mm dent, because the drive starts against the ribs.

**Other arm directions.** At 57 mm the roll wheel can also meet the ribs, by up to 7 mm, in the worst arm direction. At 45 mm it does not.

**Second check.** Random points filling each solid, against the ribs' outline as plain polygons: 10.3, 31.5 and 10.3 mm (standing, straight 45, turning 45), against 10.4, 31.6 and 10.4. Volumes 4.2, 72.6 and 7.6 ml, against 4.6, 74.6 and 8.4. It shares only the input files with the first method.

## What is not done

- **The collarbone's path.** The roll wheel sits on the straight line from the joint to the breastbone for about the first 60 mm. The collarbone has to curve round it, much as a human's does. Nobody has checked that there is room.
- **The hinge** and its lock, the link, and what stops the arm swinging with a bent elbow.
- **Where the hanging arm's blow goes.** Either the ribs below the armpit give 21 to 30 mm, or they take the load through the arm. Joe has already said the v1 ribs carry no designed fall load, so this is a v2 question unless the rib shape is frozen first.
- **The ropes** as the drive turns, the motors' places, and any strength.
- **Bearing margins** with the axes off the joint's centre (memo 165 did not run that case).

## Choices I made

- 2 mm clearance to the ribs, as memos 156 to 166b.
- Travel is along the collarbone, as adr-0025. Falls that push the shoulder forward or back were not run.
- The arm's hard core is 44 mm across, starting 25 mm below the joint, as memo 156. My first contact is at 19 mm, the same as memo 156's.
- One degree per millimetre is the first schedule I tried. It was not tuned.

Scripts: `experiments/memo166-shoulder-shape/sidefall.py`, `sidefall_skin.py`, `fig_sidefall.py`; numbers in `data/sidefall.json` and `data/sidefall-skin.json`.
