STATE: base ca0a386 with memo 156's branch merged in | light study asked by Joe, no pull request | tests: see the commit | dirty no

# Memo 164: two ways to drive shoulder roll, drawn at real size

![Both joints cut open at real size](memo164-assets/inside.png)

![Her right shoulder from outside](memo164-assets/outside.png)

## Decision summary

- **Neither joint fits today's shoulder.** Both fail for the same reason: pitch and roll each need a wheel about 48 mm across, the two wheels cross, and the joint is only 58 mm across.
- **Hollow joint: the cables are fine, the room is not.** Two ropes turning with the joint change length by under half a millimetre and never touch. But turning them onto the roll wheel needs 49 mm
  below the joint's centre, and there are 29. Past that, the hanging arm is in the way.
- **Double joint: the riding motor sticks out.** With the wheels it needs, the 87 mm roll motor stands 79 mm out of her shoulder. Mounted straight on the roll axis it still stands out 32 to 47 mm, runs into
  the collarbone or the pitch motor in about half the arm poses, and needs about twice the torque it has.
- **The pitch motor is harder than we told you.** The easy spot behind the shoulder (6 mm rib dent) has the motor turned 40 degrees from the pitch axis, so a cable can't run straight from one wheel to the other.
  Lined up with the axis, it fits only right beside the joint.

| | Found | Compare |
|---|---|---|
| Joint size for two crossed 3:1 wheels | 85 mm | 58 mm today |
| Joint size for the hollow joint's cable turn | 81 to 98 mm | 58 mm today |
| Rib dent, pitch motor lined up, no side-fall travel | 18 mm | 6 mm, memo 156, motor turned 40° |
| The same, keeping 45 or 60 mm of travel | 31 or 38 mm | 45 mm of travel today with no motor there |
| Pitch motor load, 1 kg, 95 / 90 / 80 % cable efficiency | 88 / 93 / 105 % | 100 % is the limit |
| The same, carrying the riding roll motor | 91 / 96 / 108 % | |

**Decision for you**

1. Drop both joints at today's shoulder size? *Recommended: yes. The one lever that helps both is a bigger joint, at least 81 mm for the hollow one, before bearings. That changes how her shoulder looks, so I did not pull it.*

**What would change this:** a thicker shoulder, a roll drive that needs no wheel in the joint, or less roll torque (17.4 N·m now, from carrying 1 kg while walking).

## A. The hollow joint

1. **You were right that the two cables turn with the joint.** Pitch covers 233 degrees, so each end turns 116 degrees either way from the middle.

   | Ropes 1.5 mm, 4 mm apart | Free length 15 mm | 25 mm | 45 mm |
   |---|---|---|---|
   | Each gets longer by | 0.38 mm | 0.23 mm | 0.13 mm |
   | Lean at the guides | 13° | 8° | 4° |
   | Closest the two ropes come | 0.6 mm clear | 0.6 mm | 0.6 mm |

   Both get longer together, so pitch does not move roll. Without a spring the pull would swing by up to about 80 N.
2. **They rub at the guides, not on each other.** A short twist length makes that worse, and there is almost none to give.
3. **Wear: about two months, an estimate.** At 200 movements a day the ropes bend three times per movement, and patent bend tests give 50 to 66 days for two 1.5 mm ropes each way on a 46 mm rope circle. I found no
   data on ropes twisted back and forth under load, so that part is untested.
4. **The 90 degree turn does not fit.** Down the pitch axis from the joint's centre: 31 mm for the turn onto the roll wheel, 9 mm of twist, 9 mm to turn toward the chest. That is 49 mm at the steepest lean I would
   accept (20°), 59 mm at 10°. With a smaller 2:1 roll wheel, which puts the roll motor at 94 to 112 % of its limit, it is 40 to 50 mm. There are 29.
5. **The ropes can't simply run on past the joint.** The lower end of the pitch axis is 46 degrees from the hanging arm. A 12 mm tunnel there costs 10 % of the arm directions we require, all low across the body, and
   a 20 mm one stops the arm from hanging.
6. **It also needs small wheels at every turn,** four at least. You ruled those out for the spine.
7. **Thinner rope does not rescue it.** With 1 mm rope the two wheels do fit (53 mm), leaving 2.5 mm all round for every bearing, turn and housing, and the ropes last about a month.

## B. The double joint

1. **The two axes can still cross at the shoulder's centre,** so the motion itself would look human. The motor is what shows.
2. **Three places were tried for the motor** (skin distance includes 5 mm of shell and 3 mm of mount):

   | Where the roll motor rides | Skin must move out, arm hanging / worst pose | Problem |
   |---|---|---|
   | Geared 3:1, clear of everything | 79 / 81 mm | and the two wheels still collide |
   | On the roll axis behind the joint, no gearing | 32 / 47 mm | at 188 to 224 % of its limit; runs into the collarbone or the pitch motor in 57 % of poses, by up to 12 mm; no side-fall travel left |
   | Best place if it may cut into the arm | 29 / 35 mm | 11 mm into the arm's core, no room for its wheels |

3. **It costs pitch little:** 0.3 N·m of extra weight and 0.07 N·m to swing it, about 3 % of the pitch motor's limit.
4. **Only wires cross pitch,** as you wanted. That part works.

## The pitch motor

- **3:1 on one straight wheel needs a 15 mm drum and 1.5 mm rope.** The 2.5 mm rope of the earlier studies needs a 25 mm drum, and then the wheel is 80 mm, which does not fit the joint.
- **Lined up with the pitch axis it sits 66 mm from it, on the chest side, and moves with the joint.** That blocks part of the side-fall travel unless the ribs go in.
- **Bolted to the chest instead, lined up, it does not fit anywhere** I searched, even with a 33 mm dent (3 mm short).
- **In your screenshots** the motor sits where the joint itself goes. The bare motor fits there, but it is 69 mm across and the joint, its bearings and the roll wheel need the same 58 mm.

## Checked a second way

| Number | First | Second |
|---|---|---|
| Rope length change and gap | formula: 0.38, 0.61 mm | point by point: the same |
| Bulge, geared motor, worst pose | 80.8 mm | filled lattice and distance map: 81.7 mm |
| Bulge, motor on the roll axis, worst pose | 47.0 mm | 47.3 mm |
| Rib dent, 0 / 45 / 60 mm of travel | 18.1 / 31.0 / 37.5 mm | straight from the rib model: 18.4 / 31.4 / 38.3 mm |
| Pitch motor load, 90 % efficiency | 93 % at the 3.07:1 that fits | memo 161: 88 % at a freely chosen ratio, about 3.2:1 or more |

The geared motor's place came out the same from three random starts. Not refereed.

## Choices I made

- Drum and turning wheels at least 10 rope diameters across, from the rope maker's advice already in the repo. 1.5 mm rope breaks at 230 daN ([Kanirope's table](https://www.kanirope.com/kanirope-dyneema-rope-pro-sk78)).
- 10 to 12 mm wide wheels with 1 mm rims. Lean of a rope at a guide up to 20°, a motor's axis within 3° of the pitch axis.
- 3 mm round each motor and at each end for mounts, 2 mm to the ribs, 0.15 kg for the riding bracket.
- A 44 mm hard core in the arm, as in memos 152 and 156, which leaves the upper-arm twist its room.
- Half the peak pull is held in the rope loop, so neither side goes slack.

## How solid

- The two wheel sizes against the joint are plain geometry. Bearings, shafts, housings and the 30 kN fall path to the collarbone are **not** drawn: they only add to a joint that is already too full.
- Skin is the project's stiff-segment model. Real skin stretches over a gap, so small bulges may be a little less; 79 mm will not vanish.
- The motor places come from searches, so a better one may exist. None came close.
- Rope life is scaled from two patents' bend tests and could be off by several times.

Scripts and data: `experiments/memo164-shoulder-roll/`. One new row in `docs/levers.md`: the size of the shoulder joint.
