# dg-015-hips-spine-base: report (memo 151)

Goal ticket: `docs/briefs/daedalus/dg-015-hips-spine-base.md`. Outcome: **disproven** for every concept tried. A proposal only; nothing was changed in any record.

## Decision summary

- **No concept I tried fits.** The two spine bend drives do not fit in the pelvis together, on pulleys or on screws. This is a search, not a proof that nothing can.
- **Screws are much closer than pulleys.** With a big pulley each spine drive misses by about 19 mm on its own. Driven by a screw on a small arc, forward-back misses by 3.8 mm and side bend by 5.3 mm, using kit motors and a screw we have ratings for.
- **Together the two screw drives still miss by 13 to 15 mm.** They get in each other's way. Moving the shafts does not cure it.
- **The hip's forward-back motor fits in the thigh**, about 10 mm clear, drum included. That holds with the bigger hip joint from memo 153. It means changing the order of the hip's axes, with forward-back last. Its load check passes on one reading of the walking data and fails on the other, as it does with today's axis order. Nothing else in the thigh was placed beside it.
- **Memo 153 makes the pelvis tighter.** Going from 53 to 58 mm at each hip costs the forward-back screw drive 1.5 mm. It also rules out a present-size hip motor with its drum anywhere in the pelvis. One just fitted at 53 mm (0.9 mm to spare).
- **Motor to joint, which you raised:** no path here is complete. The hip joint, the drives for its other two axes and the way the spine cables reach a moved shaft are not drawn. So the hip half is a lead, not a design.

![The closest layout found](package/figures/best.png)

## Results, ranked

"Alone" is one drive with only the two hip joint rooms beside it. Minus means it misses. Claims and scripts: `package/claims.md`.

| Drive | Loads | Fit alone, 53.3 mm joint rooms | At 58 mm | Claim |
|---|---|---|---|---|
| Hip forward-back motor (AKE90-8) in the thigh, 25 mm drum | 0.834 at 48 V on one reading of the walking data, 1.227 (fails) on the other | +10.4 | +9.9 | C17, C18 |
| Hip turn and side swing on small screws | 0.76 to 0.83 and 0.56 to 0.57 | not drawn | not drawn | C19 |
| Spine forward-back, screw, two RO60 lite on a belt, sourced screw | 0.834 | -3.8 | -5.3 | C9, C20 |
| The same in line on a 2 mm lead, no sourced screw | 0.991 | -0.6 | -3.2 | C14, C20 |
| Spine side bend, screw, two RO60 lite in line, sourced screw | 0.889 | -5.3 | -5.5 | C13, C14 |
| Spine forward-back, cable stage 4:1 or 5.65:1 | 1.408 (fails) / 0.997 | -19.2 at the best shaft place / -25.6 | same | C4, C8 |
| Spine side bend, cable stage 3:1 | 0.888 | -19.5 | same | C5 |
| **Both spine screw drives together**, sourced screw | as above | **-14.8** | -16.0 (both on belts; the referee's search reached -13.2 at 53.3) | C23 |
| Both spine screw drives together, 2 mm leads | as above | -14.6 | -14.9 | C23 |

## What changes with memo 153

Memo 153 (not refereed, four decisions open with Joe) puts the hip joint's bearings at 55 to 60 mm, and at 58 to 66 mm with the cable wheel beside them.

- **Changes:** a present-size hip motor with its drum no longer has any place in the pelvis (from +0.9 mm at 53.3 to -0.4 at 58 and -1.8 at 66). Each spine screw drive loses up to 2.6 mm at 58 mm and 2 to 6 mm at 66.
- **Does not change:** no concept fits; cable stages miss by the same amount; the hip motor in the thigh still fits.
- **My own hip concept is affected.** Its 99 mm wheel sits where the bearings must go, so its joint room is the 58 to 66 mm case, not 53.3.
- Its hip torques for this axis order match mine (C16).
- It asked this goal to price a slip clutch for the hip. That was not done here.

## What failed and why

- **Cable stages for the spine bends.** The pulley is too big for the pelvis at any of 108 shaft places, with or without room for the hips.
- **Both screw drives together.** Each has a 95 to 110 mm shaft set and a screw unit over 100 mm long, and both have to sit under the last vertebra.
- **Small fixes.** See C24. None closes the pelvis.

## What looked promising, and the next check

- Forward-back alone at the bottom of the spine on a screw. Next check: a 2 mm lead screw with a real rating, and the shaft bearings against 13.0 to 14.5 kN.
- The hip's forward-back motor in the thigh. Next check: draw the joint, its wheel and bearings, the other two drives, and the rest of the thigh's row in one model.

## Negotiables crossed (levers, for `docs/levers.md` at integration)

| Lever | Buys | Costs |
|---|---|---|
| Move the spine drive shafts off memo 137's places | 9 mm on forward-back and 13 on side bend, each alone | the cables' way to the shafts has to be redrawn |
| Screw drives in place of cable stages on the spine bends | about 15 mm per drive | two ball screws, a guided carriage, two bands; the guide's side load is not sized |
| Hip axis order turn, side swing, forward-back | the forward-back motor leaves the pelvis | a model change; heavier thigh; fails on one of the two torque readings, as today's order does |
| Side bend at the top of the spine | removes the clash in the pelvis | not evaluated; memo 148 found no room there with today's chest |
| Lower bend torque | a smaller arc and motor | not tried |

## My mistakes

- I drew the hip motor's drum as wide as the motor, twice, and reported "no place" from it. The referee caught it.
- My first screw layouts ran the screw about 19 mm into its own wheel. I had written "not checked" beside it and not looked.
- I offered a 70 mm motor housing as the smallest fix. The rotor alone is 70.5 mm.
- I quoted slot counts from a different floor rule than the one I stated.
- I reported each spine drive alone at places that nearly coincide before checking them together.
- I spent about an hour on hand estimates before building the slot map, and the run took about 335 minutes against a budget of 240.

## Questions (each answerable in a sentence)

1. **Take side bend out of the pelvis?** Recommended: yes, as the working plan. Keep only forward-back at the bottom of the spine and check side bend at the top, as you wanted to keep open. It is the only change I found that removes the clash. Two catches: forward-back alone would still be 3.8 mm short, and memo 152 keeps the shoulder motors inside the ribs, though at about half the volume, so room at the top is not a given.
2. **Next hip study: draw the whole joint with the forward-back motor in the thigh?** Recommended: yes, using memo 153's bearings, with every path from motor to joint drawn and the rest of the thigh's parts placed too.
3. **Give Harmonia the "where does this motor fit, and which way can it point" map?** Recommended: yes, as a small brief. It answers your question about motor directions before any drive is designed.

## Models, rounds and clock

Daedalus: Fable for P1, P2 and most of P3, Opus for the end of P3 and P4. Athena: Sonnet, 2 rounds of a cap of 3, 76 and 93 minutes. P1 45 minutes. P2 and P3 about 335 minutes against 240, so the budget stop applied before a third round. One pause for the usage limit is not counted.

## Athena's final verdicts (round 2, unedited)

These are on the claims as they stood at commit f35f9782. C1, C2, C13, C14, C18 and C20 to C24 were corrected afterwards and are not refereed.

| claim | verdict | reason |
|---|---|---|
| C1 | refuted | Stepped stack with the 30 x 25 drum fits at 53.3 mm on all three axes (exact +0.83, +0.58, +0.13); plated motor also fits upright (+0.47). Holds only for the full-diameter drum envelope and the 6 mm scan. |
| C2 | refuted | Same error: stepped stack fits at 53.3 (+0.8) and 45 mm (+5.7), so it does not "gain a place only when the joint rooms shrink". |
| C3 | upheld | `slots.json` byte-identical: RI85 163, RO60 1751, stacked 506. Housings are tagged estimates. |
| C4 | upheld | -25.6 / -22.5 rerun; 5 degree search and longer centre distances find nothing better. |
| C5 | upheld | -19.5 rerun and in my finer search. |
| C6 | upheld | Rerun -23.9 and -22.4. |
| C7 | upheld | 189.2 to 200.1 and 249.5 to 266.1 against 152.8. |
| C8 | upheld | `shaftmap.json` identical: -19.2, -19.6 over 108 points. |
| C9 | upheld | Rows 0.834, 0.936, 0.997, 1.408, 0.888 at both voltages; demand inputs not verifiable from this export. |
| C10 | upheld | 5884 N, 0.516, 7.7 y, 0.50, D/d 31 recomputed; screw rating from a fetch summary, as disclosed. |
| C11 | upheld | Self-gap rule verified on the best layouts, motor and belt also clear the arc wedges; offsets 21.6 to 30 mm; guide moment disclosed as unsized. |
| C12 | upheld | -1.7 / -5.6 rerun; my search gives -2.0 in line and -5.2 on a belt. The -1.7 is on the compact set C11 calls not a design (-5.6 otherwise). |
| C13 | weakened | In line -3.2 holds; on a belt a 50 mm arc gives -5.9 (loads 0.842), not -9.8. |
| C14 | refuted | "Loads pass only on a finer screw" is false for the side: 2 x RO60 lite in line on the 4 mm screw scores 0.889 in the package's own data. |
| C15 | upheld | -8.4, -12.8, -14.0, -18.7 rerun; a 50 mm side arc at today's place does not improve them. |
| C16 | upheld | Peaks and 5.02 rad/s identical; independent finite-difference check of the mapped rates passes. |
| C17 | upheld | 0.834 direct at 48 V, 1.227 filtered, 1.335 model order, windows identical. |
| C18 | weakened | "Fits with 25 mm drum" holds (low bound); "with the 35.3 mm drum it does not (-2.93)" is false: stepped stack +7.4 exact. |
| C19 | upheld | 0.755 / 0.826, 0.556 / 0.568, 1.173 reproduce; load rows only, as stated. |
| C20 | weakened | No fit found by me either, but side -9.8 should be -4.8 to -5.9 with loads passing, pair -14.7 should be -13.2 or less, and the side does not need an unsourced lead. |
| C21 | weakened | Spine series reproduce at their fixed shaft places; "the joint room decides the hip motors with their drums" is false (finding 1). |
| C22 | weakened | What it lists is true; it omits that shaft bearing loads up to 13 kN were computed and checked against nothing. |
| C23 | weakened | Do not fit together, but the best pair is -13.2 on the package's own arcs, not -14.7; today's -21.7 reproduces. |
| C24 | refuted | The closing change (70 mm housing) is smaller than the 70.5 mm rotor; "2 mm lead needed for any in-line form" is false; no load change offered. |
