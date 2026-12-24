# Memo 151: the hips and the base of the spine as one mechanism

STATE: no `fy state` or `fy test` run (Daedalus runs neither) | ticket dg-015-hips-spine-base sha256:cdd587747823 | branch claude/project-thread-6o2ic2

## Decision summary

- **No concept I tried fits.** The two spine bend drives do not fit in the pelvis together, on pulleys or on screws. This is a search, not a proof that nothing can.
- **Screws are much closer than pulleys.** With a big pulley each spine drive misses by about 19 mm on its own. Driven by a screw on a small arc, forward-back misses by 3.8 mm and side bend by 5.3 mm, using kit motors and a screw we have ratings for.
- **Together the two screw drives still miss by 13 to 15 mm.** They get in each other's way. Moving the shafts does not cure it.
- **The hip's forward-back motor fits in the thigh**, about 10 mm clear, drum included. That holds with the bigger hip joint from memo 153. It means changing the order of the hip's axes, with forward-back last. Its load check passes on one reading of the walking data and fails on the other, as it does with today's axis order. Nothing else in the thigh was placed beside it.
- **Memo 153 makes the pelvis tighter.** Going from 53 to 58 mm at each hip costs the forward-back screw drive 1.5 mm. It also rules out a present-size hip motor with its drum anywhere in the pelvis. One just fitted at 53 mm (0.9 mm to spare).
- **Motor to joint, which you raised:** no path here is complete. The hip joint, the drives for its other two axes and the way the spine cables reach a moved shaft are not drawn. So the hip half is a lead, not a design.

![The closest layout found](memo151-assets/best.png)

**Decisions for you**

1. **Take side bend out of the pelvis?** Recommended: yes, as the working plan. Keep only forward-back at the bottom of the spine and check side bend at the top, as you wanted to keep open. It is the only change I found that removes the clash. Two catches: forward-back alone would still be 3.8 mm short, and memo 152 keeps the shoulder motors inside the ribs, though at about half the volume, so room at the top is not a given.
2. **Next hip study: draw the whole joint with the forward-back motor in the thigh?** Recommended: yes, using memo 153's bearings, with every path from motor to joint drawn and the rest of the thigh's parts placed too.
3. **Give Harmonia the "where does this motor fit, and which way can it point" map?** Recommended: yes, as a small brief. It answers your question about motor directions before any drive is designed.

**What would change this.** A drawn pair of spine drives that shares one shaft housing, a lower bend torque, or a hip joint much smaller than memo 153's. The fit numbers use the real body outline over the hip's and spine's motion. Two referee rounds checked the work: the second upheld 14 of 24 claims, weakened 6 and refuted 4. I corrected those afterwards, and the corrections were not refereed. Each miss is good to about 1.5 mm. Motor housings are my estimates, the shaft bearings were not checked against a rating, and memo 153's joint sizes are not refereed either.

## The numbers

| | This run | Reference |
|---|---|---|
| Spine forward-back drive alone | 3.8 mm short (screw) | 19.2 mm short (cable stage, same checker) |
| Spine side bend drive alone | 5.3 mm short (screw) | 19.5 mm short (cable stage) |
| Both together, screws | 13 to 15 mm short | 21.7 mm short with the shafts where memo 137 puts them |
| Hip forward-back motor and drum in the thigh | 10.4 mm spare | 0.9 mm spare in the pelvis at 53 mm, none at 58 |
| Room kept at each hip joint | 53.3 mm assumed | 55 to 60 mm bearings only, 58 to 66 with the wheel (memo 153, not refereed) |
| Worst load row, spine forward-back screw drive | 0.834 of the limit | 0.997 for today's motor on a 5.65:1 cable stage |

Everything else is in `experiments/dg-015-hips-spine-base/report.md`: the ranked results, what changes with memo 153, the levers, and the referee's table.

## My mistakes

- I drew the hip motor's drum as wide as the motor, twice, and reported "no place" from it. The referee caught it.
- My first screw layouts ran the screw about 19 mm into its own wheel. I had written "not checked" beside it and not looked.
- I offered a 70 mm motor housing as the smallest fix. The rotor alone is 70.5 mm.
- I quoted slot counts from a different floor rule than the one I stated.
- I reported each spine drive alone at places that nearly coincide before checking them together.
- I spent about an hour on hand estimates before building the slot map, and the run took about 335 minutes against a budget of 240.
