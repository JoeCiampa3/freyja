STATE: base memo 167d | started by the coordinator 2026-12-28, no pull request | tests: none run, experiment files only | nothing in the sheet or model changed, one row added to docs/levers.md

# Memo 167e: how she takes a side fall

A geometry and energy study, not refereed. No strength is checked.

## Decision summary

- **A side fall need not rule out either shoulder drive, on paper.** It works if the shoulder is designed to take 40 kN, uses her own effective mass for the energy, and has about 13 mm of crushable cover on the outside of the upper arm. The shoulder then has to move in only 8 mm, not the 45 mm used so far.
- At 8 mm in, pushed straight, the ribs must be shaped 29 mm in for the fixed drive (24 standing) and 37 mm for the hinge (30 standing). At 43 mm in they are 40 and 68.
- **The hanging arm is then nearly clear:** 7 mm into the ribs hanging straight down, 1 mm hanging 8 degrees out. At 43 mm in it is 34 and 24.
- Neither drive has to turn as it goes in, so the locked fall hinge of memo 166c is not needed for this.
- **The price is force.** 40 kN is about twice the force first assumed, and everything from the shoulder to the chest would be rated to 60 kN with the project's margin. No strength is checked here. v1 only reserves the room.
- **The cover takes arm room** Joe wants for parts. Without it the shoulder moves 21 mm: ribs 34 (fixed) and 49 (hinge), arm 16 straight and 11 at 8 degrees out.
- **What did not work:** a collarbone that swings back on a pin. It barely turns when she lands square on her side.
- **What only half works:** counting on her joints to give. It looked like a saving of more than half until the motors' own inertia went in; about 30 % is left.
- Decision for Joe: may the shoulder be planned for 40 kN, with about 13 mm of cover on the outer upper arm? Recommended: yes, as the planning assumption, with a strength check of the collarbone and chest path next.
- What would change this: the 40 kN path not fitting or being too heavy, or the arm's parts needing the cover's room.

## The options

Ribs in, mm, at the joint place of memo 167b (176 mm from the midline). "Straight" is pushed along the collarbone. Standing: fixed 24, hinge 30, arm straight down 1, arm 8 degrees out 0. The hinge is memo 167c's geared one.

| Case | Stroke | Shoulder moves | Fixed drive | Hinge | Arm straight | Arm 8° out |
|---|---|---|---|---|---|---|
| 540 J, 20 kN (the assumption so far) | 56 | 43 | 40 | 68 | 34 | 24 |
| Her own mass, 416 J, 20 kN | 43 | 30 | 37 | 59 | 24 | 16 |
| Joints give, about 290 J, 20 kN (not allowed today) | 30 | 17 | 33 | 47 | 14 | 8 |
| 540 J, 40 kN | 28 | 15 | 33 | 45 | 13 | 6 |
| **Her own mass, 401 J, 40 kN** | 21 | **8** | **29** | **37** | **7** | **1** |
| The same, no cover on the arm | 21 | 21 | 34 | 49 | 16 | 11 |

Turning up to 28 degrees on the way in keeps the fixed drive at 24 in every row, and brings the hinge to 53, 43, 33, 33, 33 and 34. With memo 167d's axes the hinge stands at 35 and needs 41 in the recommended row, straight.

![Her right upper arm and ribs from the front](memo167e-assets/arm-and-ribs.png)

The picture shows the arm's hard core only, not its skin. Orange is where core and ribs would share space.

## What the rules allow

- Stroke = 1.25 E / (0.6 F), from adr-0037. The cap series is 10, 20 and 40 kN, and D2(c) takes the lowest whose stroke fits.
- Her own effective mass with every joint locked is allowed for a reservation (D1(c)). It gives 416 J at 20 kN and 401 J at 40 kN, against 540.
- D3 houses the shoulder's stroke in the thorax. Putting part of it in the upper arm is a change to that, so it needs Joe.
- Crediting joints that give needs a superseding record (D2(e)).

## Findings

**1. The formula is about right for a locked body.** A simulated fall with every joint locked puts 428 J into the shoulder at 20 kN, against 416 from the rule.

**2. The motors' own inertia removes most of the saving from joints that give.** Landing on the shoulder alone at 4.7 m/s, 20 kN, holding torque 150 N m, worse of square and turned 20 degrees:

| Added inertia at each joint, kg m² | 0 | 0.02 | 0.1 | 0.3 | 1.0 | locked |
|---|---|---|---|---|---|---|
| Energy into the shoulder, J | 195 | 233 | 288 | 328 | 358 | 429 |

The catalogue's rotors through their gears come to roughly 0.01 to 0.1 kg m². The project's model has no motor inertia, so any fall or impact result from it is optimistic. The same value was put on every joint; this is a bracket, not a design figure.

**3. A swinging collarbone fails when she lands square.** With floor friction 0.4 and a pin giving at 600 N m, it turns 5 degrees and leaves 405 of 429 J for the cover. It works only if she lands well toward her front: 41 degrees and 134 J at 30 degrees forward. Landing toward her back it hardly moves. The push then points almost through the pivot.

**4. Raising the arm forward helps, but cannot be counted on.** At 60 degrees forward the arm clears the ribs to about 15 mm of travel. That is behaviour, which v1 does not credit.

## Tolerances and assumptions

- Cover 13 mm: the measured room between the arm's core (22 mm radius) and the skin on the outer side is 12 to 14 mm, about 11 over the joint itself. It is counted as reserved stroke, so the 0.6 and 1.25 factors already cover foam that cannot crush fully.
- The arm's core is the assumed 22 mm radius. A thicker core meets the ribs sooner, one for one.
- Rib numbers include the 2 mm clearance used in memos 166 and 167c. Floor friction 0.4 is assumed.

## Not done

Strength of any part at 40 kN; what the cover is made of and whether it feels like her; the ribs' new shape against what is in the chest; bearings under the fall; the elbow and hand landing first.

## My mistakes

- The first pin runs used too long a time step and created energy. They were rerun at 0.01 ms.
- I first labelled falls by the turn at the start. A body tipped with a turn rolls on the way down, so those labels were wrong. The pin runs now start just above the floor.
- `fall_energy.json` still holds the earlier rows labelled "turned", which give the turn at the start. No number here uses them.
- I had the joints-give case at 195 J before checking the model for motor inertia.

## Reproduce

Scripts in `experiments/dg-017-human-shoulder/package/scripts/`: `fall_energy.py`, `fall_joints.py`, `fall_map.py`, `fall_swing.py`, `fall_pin.py`, `fall_budget.py hinge-in17-geared`, `fig_budget.py`. The rib scripts need the 176 mm working view described in memo 167b.
