# Memo 145f: a cable spine on needle-bearing pins

STATE: not run. Side branch (`claude/project-thread-n36n2e`), no pull request. Sizing calculation only, not refereed. Corrects one number in memo 145e.

## Decision summary

- Joe chose to study the cable spine with needle bearings in place of the dome-and-cup pivots.
- **They fit on paper only as one-way joints.** Each level bends one way: forward at T9/10, T11/12, L1/2, L3/4, L5/S1 and sideways at T10/11, T12/L1, L2/3, L4/5. Tightest clearance 0.7 mm. A two-way joint does not fit at every level.
- **Torque at the shaft** (1.5 factor, worst friction): side 219 to 118 N m, forward-back 295 to 247. Side bend could then use one AKH70-48 at 1.6:1. Forward-back still needs two.
- **Looks in a full bow:** 20 mm off a human outline (75 today) if the top joint, T9/10, bends 17 deg to make up for the rigid chest. Shape of the back 17 mm (21 today).
- **Partway down it fails without springs:** the low joints go to their stops first and the outline is 56 mm off.
- **Springs at the five forward-back joints help everything.** At 110 N m each in a full bow: partway 33 mm outline and 4 mm shape, forward-back 137 N m, so one AKH70-48 at 2:1 (148 rated) on published ratings and today's 1.5 rule.
- **Cable life is still short.** Pins alone give about 1.25 times for the back cables and 2.1 to 2.3 for the side ones. With the springs, about 4 times for the back. The target needs 10 to 100 times.
- **The springs are not placed** (now placed in memo 145g). They store 8 to 17 J each, 55 J in all, roughly 0.7 kg of spring steel.
- Recommendation: check whether those springs fit before drawing anything. If they do not, the forward-back motors stay at two.

![Pins](memo145-assets/pin-joints.png)

## Numbers

| Spring at each joint, full bow | Shaft x1 | Shaft x1.5 | Worst joint off its even share | Front cables must pull down | Energy, all five |
|---|---|---|---|---|---|
| 0 N m | 165 | 247 | 12.6 deg | 0 | 0 J |
| 40 | 131 | 194 | 10.4 | 5 N m | 20 |
| 80 | 107 | 161 | 8.0 | 42 | 40 |
| 110 | 82 | 137 | 6.2 | 72 | 55 |

- Bearing: two HK1010 (10 x 14 x 10 mm) per pin, static rating 5.51 kN (JTEKT product page). Load 2.0 kN each at the 4.04 kN peak plus about 1.0 kN from the off-axis moment (estimate), 4.5 kN with the 1.5 factor. Corrected in memo 145g: the sideways pins see up to 5.4 kN, or 7.5 kN with springs.
- Clearance at the settled cable places, mm, least of side cable, front cable and height: T9/10 0.7, T10/11 0.7, T11/12 0.7, T12/L1 2.0, L1/2 1.4, L2/3 3.9, L3/4 4.6, L4/5 4.6, L5/S1 5.8. Assumes a 9 mm ear radius, 5 mm plates and 1 mm gaps. Not drawn as parts.
- Forward range used, deg: 16.7, 7.9, 8.3, 12.9, 9.1. With today's split of the range the full bow is 70 mm off, so the top joint's 17 deg is what fixes the look. Side lean: 14 mm outline, 9 mm shape.
- Moving the upper back cables in, so cable distance follows the load, fixes the sharing only with a load in the hands.
- The 1.5 factor multiplies the load and not the spring. Springs are taken as straight-line and one way, with no friction in them.
- Cable life scales the memo 147 estimates by drive-cable pull to the power 1.9, fitted to that memo's own two cases.

## Not checked

- Room at the lower ribs for 17 deg at T9/10.
- How the four sideways joints share a side bend. They have no springs here.
- Front-cable life when the springs make them pull her down with empty hands.
- Stops, wear and play of the pins, and standing sway with less friction.

## Mistakes

- Memo 145e said about 145 N m for side bend. That took off only part of the friction; the full calculation gives 110 to 118.
