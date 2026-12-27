# Memo 145d: cable spine against a two-hinge spine

STATE: not run. Side branch (`claude/project-thread-n36n2e`), no pull request. Sizing calculation only, not refereed. **Corrected by memo 145e: the 8 mm, the tie rods, the room and the weights.**

## Decision summary

- Joe asked on 2026-12-27 for the cable spine to be compared with a simpler one before deciding whether to scrap it.
- The simpler one: two universal joints (T12/L1 and L4/5), tied by crossed rods so they share the bend, moved by two ball screws in front of the spine, left and right. Both screws together bend forward and back; opposite bends sideways. Twist at T8/9 is unchanged.
- It carries the same record 0049 loads with one small motor per screw (RO60 lite). Worst move 0.93 of 2.4 N m peak with the 1.5 factor; worst hold 0.63 of 0.8 N m rated with 1.25.
- It fits with 0.7 mm to spare beyond the allowances (search result, brackets not drawn). The cable spine's two bend drives miss by 13 to 15 mm together (memo 151).
- Two hinges follow the nine-pivot curve within 7.5 mm forward, 7.9 back and 4.0 to the side.
- Motors and screws about USD 470 (2 x 77.90 + 2 x 155, list prices found on the web; motor listed as out of stock) against about USD 2100 for three AKH70-48.
- Recommendation: draw the hinged spine properly next. What would change it: no room for brackets, or no new place for the voltage converter.

![Side by side](memo145-assets/spine-compare.png)

## Numbers

| | Cable | Hinged |
|---|---|---|
| Moving joints below the ribcage twist joint | 9 dome-and-cup pivots | 2 universal joints |
| Bend motors | 2 forward-back + 1 side, AKH70-48 | 2 RO60 lite |
| Forward-back torque with friction and 1.5 factor | 295 N m at the shaft | body load 143 N m, taken by two screws at up to 877 N each |
| Side friction | 95 N m, above the 66 N m load | needle bearings, taken as zero |
| Wear part | cable, 10 to 100 times short of 10 years (estimate) | screw, 1046 M turns L10 against 23 M needed |
| Room | 13 to 15 mm short | +0.7 mm |

- Place found (workbench frame, mm, right side): lower pivot ring round the motor (74.9, 958.3, 49.4), upper eye (87.0, 1232.7, 38.5). Length 199 to 293, bow stroke 63.
- Assumed: motor 80 x 30 housed, 45 mm radius with its pivot ring; screw 16 x 4, 8900 N dynamic rating, 0.90 efficiency; column 25 mm radius; 2 mm to bone, 5 mm under skin for the motor in every pose, 53.3 mm clear at each hip joint.
- Leaning back and to the side at once with a load held to one side is 1232 N: inside the motor's peak (1.31 of 2.4 N m), above what it can hold (1.09 of 0.8 with 1.25). Corners are check-only under record 0049.
- Catching a stumble: the controller's highest lower-back load, about 216 N m, needs up to 1.57 of the motor's 2.4 N m peak, 2.35 with the 1.5 factor (worst of -10 to 25 deg of bend). It passes with almost nothing over. Speed in a stumble was not checked.
- Drive size, motors and screws only, without housings, drivers or brackets: about 1.3 kg and 0.5 l hinged, 4.2 kg and 1.6 l for three AKH70-48.
- Tie rods carry about 1.4 kN at a 25 mm offset.

## Other ideas looked at

- One joint instead of two: misses the nine-pivot curve by about 20 mm at best (L3/4) and 40 mm or more elsewhere.
- Passive vertebrae between and around the two joints, only to shape the back under the skin: compatible with this design, carry no load, not drawn.
- A spring for the bow: not needed for motor size here. It would cut heat in long bows.
- A brake on each motor shaft would lock the back for walking or standing with the power off. A ball screw alone does not hold itself. Not sized.

## Not settled

- Brackets, tie rods and universal joints are not drawn. 0.7 mm is not a design margin.
- The screws take the belly space the 191 x 86 x 40 mm voltage converter was meant for.
- The upper screw ends sit inside the lower ribcage; they were not checked against the chest's contents. Hip motors were checked only through the hip-joint clearance.
- The belly skin was not bent. Backlash, stiffness and shock on the screws were not worked out.
- The cable spine could also use one screw drive for forward-back (memo 157), which would cut its motor cost. Its side drive still has no place.

## Mistakes

- A first pass ignored the skin while bowing; the motor would have come through the lower belly. Moving the pivot to a ring round the motor fixed it.
- A first pass dropped the sign of left-leaning side loads.

Scripts are in the project folder `spine-design/opus-cad/hinged/`; they hold machine paths, so they are not in the repo.
