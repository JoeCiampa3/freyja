STATE: base 73d04d3 (memo 166) | light study asked by Joe, no pull request | tests: see the commit | dirty no

# Memo 166b: the slimmer shoulder drive, drawn with the joint in the right place

![Arms hanging](memo166-assets/slim-hanging.jpg)

![Arm raised](memo166-assets/slim-raised.jpg)

## Decision summary

- **The drive is slimmer and gives nothing up.** The skin moves out 5 mm with the arm hanging and 6 mm at worst, against 7 and 10. The bearings, the cables, the 3:1 ratio and the arm's range are the same.
- **How.** The wheel is 48 mm only where its rope runs. The rest is a 43 mm housing. My first version was 48 mm for its whole length.
- **7 to 11 mm and 21 mm were the same spot, measured on two versions of her skin.** The spot is the front of the armpit crease. The smaller number uses the skin the fits use, where the crease is already mostly full. The bigger one uses the sculpt with the arm lowered, where it is deep. That bigger number is now 19 mm.
- **It fills a crease. It does not make a lump.** Her outline and shoulder width stay as they are. With the arm out to the side it is gone.
- **The arm turns freely on its hard parts** in all 19,079 directions checked. But the pitch wheel sweeps a notch out of the top of the upper arm, on the side that faces the front of the armpit, between about 25 and 70 mm below the joint. No arm part can sit there (next section).
- **Correction.** All of memo 166's pictures hung the arm from the model's shoulder joint, which is 42 mm too far forward (memo 154). The fits never used it. The pictures here use the sculpt's joint.
- **What still fails:** the ribs. They go in 10 mm for the drive and 31 mm to keep today's 45 mm of side-fall travel.

**Decision for Joe:** make this the shoulder's working layout, and study the ribs and the side fall next? I recommend yes.

**What would change this:** a side-fall answer that needs the 31 mm dent, or a sculpt with the arms down whose armpit is as deep as the lowered one and which Joe does not want filled.

## What it takes from the upper arm

![The notch in the upper arm](memo166-assets/arm-room.png)

An earlier version of this memo called this "soft padding". That was wrong: I had assumed hard parts only inside a 44 mm core, and treated the rest of the arm as padding. Joe means to fill that room.

- Swept: about 34 ml, in the 75 degrees of the arm that face the front of the armpit, 25 to 70 mm below the joint. That is about 12 % of the arm between 20 and 70 mm.
- It reaches 30 mm in from the skin, to 21 mm from the arm's axis, when the arm reaches low and forward across her front. With the arm hanging it reaches 17 mm in, to 37 mm from the axis.
- A round part centred on the arm's axis can be 43 mm across there. Everything else, and the whole arm from about 70 mm down, is free. Thickening the outside and the back of the arm adds usable room at every height.
- It matters most for the twist motor, which adr-0025 puts at the top of the upper arm, 45 to 75 mm below the joint. That slot was already held to a 44 mm round box, so it loses about 1 mm if it is centred, and more if an off-centre part was meant to use this corner. This is the frame above the twist joint: anything below it that turns with twist has to stay inside the 43 mm circle at those heights.

## The one arm pose the drawing does not distort

![Arm where it was sculpted](memo166-assets/slim-sculpt-pose.jpg)

Joe could not judge the raised poses, because the mesh distorts when it bends that far. That is fair: they settle nothing either way. The sculpt itself stands with its arms about 37 degrees out, so in that pose nothing is bent. There the skin has to move 6 mm at its worst point. Judging a raised arm needs a mesh sculpted in that pose.

## Numbers

| | Memo 166 | Now |
|---|---|---|
| Skin out, hanging | 7.1 mm | 5.3 mm |
| Skin out, worst of 88 directions | 9.9 mm | 6.3 mm |
| Armpit crease on the lowered sculpt | 21 mm | 19 mm |
| Ribs in, no fall travel | 14 mm | 10 mm |
| Ribs in, 30 / 45 / 60 mm of fall travel | 31 / 34 / 37 mm | 28 / 31 / 35 mm |
| Arm directions lost | 0 % | 0 % |
| Torque to hold the arm, pitch / roll | 9.0 / 12.4 N·m | 9.0 / 12.5 N·m |

All skin numbers include 5 mm of cover over the parts and 2 mm of clearance round them.

On the sculpt bent to each pose, the skin has to move this far at its worst point: hanging 19 mm, walking forward 11, hand to face 13, reaching forward 23, overhead 19, out to the side 0. The sculpt itself stands with its arms out, so the side pose bends it least and is the most trustworthy. Reaching and overhead bend it most, and the drawing itself pinches there with no drive at all.

Motion against a human's is within about 1 mm of memo 166's table.

## Second checks

- A 1.5 mm grid gives 5.0 mm hanging and 6.0 mm at worst. If the cover over the joint moves with the arm, the worst is 9.0. No part runs into another or the arm.
- Two more searches from other random starts gave 5.6 and 5.5 mm hanging, 6.3 and 5.7 mm at worst.
- The full-size wheel put through the same search gave 6.9 and 10.1 mm, so the gain comes from the step and not from the search.
- Letting the axes move 35 mm instead of 25 did not help.
- The fits' chest skin and the sculpt's match within 0.3 mm (rms) once the chest is leaned 3.6 degrees, and their shoulder joints agree within 2 mm. So the fits did use the sculpt's joint.

## My mistakes and what is still open

- The wrong joint in memo 166's pictures, above. It bent her chest back against her shoulders. Its offset and thickness pictures share the fault. The fit, rib and motion numbers do not.
- I told Joe the worst case was "7 to 11 mm" and "21 mm" without saying plainly that they were one spot.
- The hard arm is a plain 24 mm neck and a 44 mm core. In one low, across-the-body direction it clears the pitch part by only 0.2 mm beyond the 2 mm of clearance.
- The housing wall is 3 mm, from the bearing thread. The step, the bracket and the preload nut are not designed. The step's strength is not checked.
- Everything in memo 166's section 4 still stands: fall stop, collarbone mount, motors, rope life, and bearing loads with the axes off centre.

Scripts: `slim.py` (search), `fold.py`, `posed.py` and `figs_b.py` (pictures), `free.py` (arm clearance), `armroom.py` and `fig_armroom.py` (the notch) in `experiments/memo166-shoulder-shape/`.
