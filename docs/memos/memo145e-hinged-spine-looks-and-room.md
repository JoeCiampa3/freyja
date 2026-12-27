# Memo 145e: the two-hinge spine against a human back, and the room its screws take

STATE: not run. Side branch (`claude/project-thread-n36n2e`), no pull request. Sizing calculation only, not refereed. Corrects memo 145d.

## Decision summary

- Joe asked for the hinged spine to be drawn with every part, and predicted it would neither be more compact than an off-the-shelf actuator nor copy a spine.
- **Copying a spine: he is right.** In a full bow (55 deg) the two hinges leave the outline up to 71 mm from a human's, and the shape of the back 22 mm off once the chests line up. Nine joints sharing evenly: 47 and 9. The cable spine without springs: 75 and 21.
- **Why:** the rigid chest alone is worth 47 mm. Two joints instead of nine add 24; losing the springs adds 28.
- **Room: nearly a tie.** Standing still the screws and all their parts take 0.8 l, two AKH70-48 with cranks 1.3 l, the cable drives on file 2.2 l. With swept room: 2.5, 2.6 and 2.2 l.
- **Weight:** about 2.8 kg, 4.0 kg and 5.7 kg.
- **The rods that should make both hinges bend together do not work as sketched.** Two ball-ended rods left the sharing up to 25 deg off in a rough search. Memo 145d assumed they worked.
- Recommendation: stop this version. Look next at cable-driven joints on needle bearings. Without pivot friction the same sums give about 246 N m forward-back (295 now) and 145 side (219 now; corrected to 110 to 118 in memo 145f), with the 1.5 factor; cable-guide friction stays in. Not checked for room.

![Backs](memo145-assets/back-shapes.png)

![Drive](memo145-assets/screw-drive.png)

## Method and limits

- Poses, skin and measures are memo 130 to 130c's own (`tools/skeleton`), at 0, 25, 30, 55 deg forward, 15 back, 30 side, 35 forward with 18 side, and the hang-lean-60 hold. The loose vertebrae, T10 to L5, slide on bendy rods fixed in the sacrum and running through a sleeve at T9, evenly spaced by light springs.
- Rigid length from the top bending joint to T1: 192 mm with nine joints, 277 with two. The middle piece is 137 mm.
- One more joint at T6/7, bending 13 deg, would bring the two-hinge full bow to 19 mm and 6 mm. Not checked against the ribcage.
- Swept room: 3 mm voxels, forward and side bends together inside an ellipse, counted against pelvis parts below mid-belly and chest parts above, inside the standing skin. With full forward and full side bends at once it is 3.6 against 3.7 l before the skin cut.
- Drives on file: `sp.spine.pelvis-4to1`, one AKE90-8 and one AKH70-48 with shafts, sectors and pulleys. That plan needs the 1.5 factor checked against peak torque, not decided. With two AKH70-48 for forward-back it would be about 2.8 l and 7 kg.
- The nut's guide is a slide bush on the screw tip inside the push tube. No rail: the screw is a strut between two universal joints and sees only its own weight sideways. The top universal joint stops the nut turning.
- Masses are estimates except the motors.
- The crank pair works at angles up to 47 deg from square, so its torque was not confirmed.
- Neighbours: the screw motor overlaps the hip motor's best place by 3 mm before any clearance, and that motor is already about 10 mm short. The belly's converter and switchgear are 13 mm short with no spine drive in it.

## Mistakes

- Memo 145d's "within 8 mm" compared two hinges with our own nine-joint machine, not with a person.
- Memo 145d compared parts standing still and left out the room they sweep, and the housing, bearing, nut, bracket and driver weights.
- It also said three AKH70-48; the plan on file uses one, with one AKE90-8.
