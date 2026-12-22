# Structure helper notes (limb bones, foot frame, clavicle, pelvis frame, waist link, main joint bearings)

Every section is a plain straight barrel at its strength limit. End fittings, holes, bonds, inserts and joints are not in it, so masses are floors.
Margin is written as use: load times factor over allowable, 1.0 or less passes. "Smallest" is the smallest outside with a wall up to a quarter of it.

## Findings

1. **Every limb bone passes inside its segment in 7075.** The femur can be 32 mm across, the tibia 32, the humerus 22, the forearm 22. The four weigh 1.63 kg
   a side as barrels.
2. **Joe's point about bones holds.** Making the bone the motor's housing adds little volume. A 1.5 mm wall round the 85 mm knee motor adds 0.16 l
   and 0.26 kg (CFRP) for the whole femur, against 0.32 to 0.61 l for a compact bone beside the motor. Over the motor's own 31.5 mm it adds 0.013 l and 0.02 kg.
   This needs the motor fixed in the bone. Today's knee design swings the motor on trunnions, so it cannot be used as drawn.
3. **The shortlisted hip motors break record 0053's ceiling.** Peak torque at the joint is 570, 714 and 510 N m against ceilings of 394, 473 and 228. If they are
   selected, 0053 D5 flags the thigh and pelvis for redesign. The cost is small: the 7075 femur goes from 32 to 37 mm across and from 0.65 to 0.82 kg.
   Knee (236 against 410) and ankle (326 with three kits, 434 with four, against 600) stay under.
4. **The clavicle works only as a strut.** Held at the sternum against a fall across it, it would see 5,279 N m, 5.8 times what a solid 7075 bar of its 26.7 mm can carry.
   So the yielding element must hold the shoulder end, at most 30 mm from the joint centre (solid 7075) or 23 mm (4 mm wall). Record 0025 D6(c) points this way but does not decide it.
   As a strut, a 1.5 mm wall in 7075 passes (0.82) and leaves a 23.7 mm bore.
5. **Pelvis frame and waist link barrels are far lighter than Harmonia's guesses.** Pelvis: 0.27 kg (60 x 60 mm box, 2.5 mm wall, 6061) against 1.5 kg.
   Waist: 0.26 kg against 0.5 kg. The rest of the guess has to cover hubs, shaft seats and mounts, which I did not size. The volumes are close: 0.63 against 0.8 l, 0.25 against 0.3 l.
6. **Ball bearings are too weak for the leg joints; needle and tapered roller bearings fit.** The hip pair sees 13 to 15 kN a bearing at the ceilings. The largest ball
   bearing tried (6008) reaches a static safety of 0.77 to 0.87. Life is no issue anywhere (under 3 % used).
7. **Stiffness, not strength, would size the leg bones if the advisory 1 mm were kept.** The 7075 femur moves the ankle 5.6 mm. One millimetre needs about 46.5 mm across with an 11 mm wall
   in CFRP (0.78 kg) or 50 mm with 11 mm in 6061 (1.45 kg). A wider tube does it lighter: 83 mm by 1.5 mm in 6061 gives 0.86 mm at 0.41 kg, but fills the thigh.
8. **The ground force is in the repo.** `vendor/dg-002-knee/data/knee_trials_1p4.npy` has it per sample: largest 985 N, 1.55 body weights. The leg helper's note says no
   contact data was vendored; that is right for joint contact force, not for ground force.

## Members

Stress governs every row but the pelvis box's wall. "Added" in (c) is the wall plus any thinner tube below the cased part.

| Member | (a) 6061 smallest | (a) 7075 smallest | (b) CFRP smallest | (c) bone round the actuator, 7075 / CFRP | Governs (use, 7075) |
|---|---|---|---|---|---|
| Femur, 398 mm | 41 x 9, 0.97 kg, 0.53 l | 32 x 7.5, 0.65 kg, 0.32 l | 44 x 9.5, 0.66 kg, 0.61 l | knee motor: bore 85, wall 1.5 / 1.5, 0.42 / 0.26 kg, +0.16 l. Hip rotation motor: bore 107.5, wall 1.5, 0.54 / 0.42 kg, +0.23 l | 0053 ceilings (0.998) |
| Tibia, 408 mm | 39 x 13, 1.17 kg, 0.49 l | 32 x 7, 0.63 kg, 0.33 l | 38 x 8, 0.49 kg, 0.46 l | ankle kits: bore 70.5, wall 1.5 / 1.5, 0.48 / 0.40 kg, +0.22 l | 0053 ceilings (0.983) |
| Humerus, 255 mm | 28 x 6, 0.29 kg, 0.16 l | 22 x 4.5, 0.18 kg, 0.10 l | 26 x 5.5, 0.14 kg, 0.14 l | RI30 screw: bore 38, wall 1.5 / 2, 0.13 / 0.10 kg, +0.05 / 0.06 l. Parker: bore 44.5, wall 1.5. maxon: bore 32, wall 1.5 / 2.5 | 30 kN fall rating (0.966) |
| Forearm, 260 mm | 28 x 6 then 22.5 x 3, 0.27 kg | 22 x 4.5 straight, 0.18 kg, 0.10 l | 26 x 5.5 then 22.5 x 2, 0.14 kg | no actuator in v1 | 30 kN fall rating (0.966) |
| Clavicle, 176 mm | 26.7 x 3, 0.11 kg | 26.7 x 1.5, 0.06 kg | 26.7 x 2.5, 0.05 kg | - | service moment, 140 N m (0.817) |
| Foot frame | ribs 44 mm high, 0.31 kg | ribs 31 mm high, 0.25 kg | - | - | 0053 ankle ceiling (0.969) |
| Pelvis box, 176 mm | 60 x 60 x 2.5, 0.27 kg | 60 x 60 x 2, 0.23 kg | - | - | spine ceilings (6061, 0.847) |
| Waist link, 127 mm | 50 x 5.5, 0.26 kg | 50 x 2.5, 0.13 kg | 50 x 4.5, 0.13 kg | - | spine ceilings (6061, 0.973) |

The lightest versions (wide, thin walls) are in the rows' `range` and in `struct_sections.json`.

## Bearings

Static safety is at 0053's ceilings; I asked for 1.5, and at the hip also at the motors' peak. Pairs unless said.

| Joint | Pick | Static safety | At motor peak | Pin stress, solid |
|---|---|---|---|---|
| Hip axis 1 | NKI 25/20 | 2.85 | 1.79 | 136 MPa |
| Hip axis 2 | NKI 25/20 | 3.18 | 1.98 | 122 MPa |
| Hip rotation | 32006 X tapered | 3.33 | 2.06 | 62 MPa |
| Knee | NKI 20/16 | 2.68 | 3.93 | 140 MPa |
| Ankle | NKI 20/16 | 1.91 | 2.71 | 197 MPa |
| Shoulder pitch | NKI 20/16 | 6.2 | - | 60 MPa |
| Shoulder roll | NKI 12/16 | 3.97 | - | 273 MPa |
| Shoulder yaw | RB3010 crossed roller, one | 1.78 | - | - |
| Elbow | NKI 12/16 | 6.2 | - | 175 MPa |

The load is the drive's own pull at the joint, plus the 985 N ground force at the hip, knee and ankle, plus the other axes' torque as a couple over an assumed spacing.
Three hip pairs total 0.17 l a side. The joint ball of 45 mm radius holds 0.38 l, and three crossing axes are not shown to fit in it.

## What does not fit

- **Tibia at its narrowest** (39.5 mm across, 360 mm down): all three materials pass, 6061 only with a 13 mm wall. A hole or notch that doubles the stress there
  puts 6061 87 % over and CFRP 50 % over even as solid bars; 7075 needs 39 x 12.5 mm. The ankle rod and harness also have to pass beside the bone.
  If the rod takes the ankle couple, the bone can neck to 21 x 4 mm in 7075 there.
- **Forearm at the wrist** (22.5 mm): one straight tube fails in 6061 (49 % over, solid) and CFRP (20 % over). 7075 passes, or a tube of two diameters.
- **Clavicle at the older 17.4 mm limit** (0025 D8(c), spine module in place): 7075 is 12 % over even solid.
- **Ankle motor case**: 73.5 mm fits only from the knee to 220 mm down; a thinner tube has to take over there.
- **Humerus at the high edge of the elbow's 7 mm position bar** (423 N m instead of 317): the smallest sections are 20 to 21 % over.

## Cases missing from the repo

- Stumble load for legs and pelvis: 0019 gives 3 to 5 body weights, unsourced, with no line of action. The legs are not checked against it.
- Fall loads on femur, pelvis, hip, buttock and knee: no zone has a force cap. At 40 kN the pelvis frame would carry 60 kN; with 60 mm of standoff that is 3,600 N m, far above every load used here.
- Fall moment on the shoulder mounts (0008 D6(h)): open, so the top of the humerus is not sized.
- Ankle and knee side moments: the ankle's 113 N m is unverified; the knee's 118 N m is my straight line between hip and ankle.
- Joint contact forces: none. Motor peak torques: no actuator is selected, so 0053's ceilings stand in.
- A fatigue method for CFRP: 0019 D2 requires one before CFRP is used. Every CFRP row is static only.

## Levers I found (not in `docs/levers.md`)

- Knee motor fixed in the femur instead of swinging: frees 0.16 to 0.45 l of bone volume and part of a 0.27 kg housing. Cost: a new knee linkage.
- Hip board current limit: does not help. 0053 credits no torque cap in software, so only a smaller peak torque or ratio lowers the hip load.
- Leg stiffness target (advisory 1 mm, no source): dropping it to strength only saves about 0.8 kg of aluminium per femur.
- 7075 instead of 6061: saves 0.33 kg a femur and 0.54 kg a tibia, compact versions.

## How the factors were used

- Actuator case: 4 x the unfactored peak (0053), then 2 on yield (0019). For the spine I used the trunk helper's unfactored worst-friction values (178.5, 135.9, 30.25 N m), not the
  253 / 179 / 45 that already hold a 1.5.
- Arm fall: 30 kN is already 1.5 x 20 kN, so no further factor.
- Hip, knee and ankle peaks are on the dataset basis where it exists; knee takes stairs, 102.6 N m. On the model's knee torque (159 N m) the ceiling would be 636, 55 % higher.

## Doubts

- **CFRP numbers are soft.** One maker's typical values for one tube, halved. The shear strength is an estimate, and torsion matters in the femur. Stock walls read are 1.4 and 1.5 mm; I found no thick-walled tube to buy singly, so the compact CFRP rows may not be obtainable.
- CFRP round a motor: the tube read is limited to 80 C. Motor heat was not checked.
- The bones are sized to 1.0, so nothing is left for stress concentration, which 0019 requires. With a doubling the 7075 femur needs 41 x 9 mm and the humerus 28 x 6 mm (`with_kt_2`).
- All peaks are added at once with the worst signs, and the knee and ankle drive forces are put on the bone on top of the full moment. This is on the safe side.
- Bearing spacings (25 to 65 mm), life turning for the arm (60 degrees a swing) and the 1.5 static safety are my choices. Roller mass is estimated.
- Needle bearings need thrust washers and good alignment; ISO 281 life does not cover wear from small rocking.
- The pelvis box is straight between the hips. The real frame has to go round motors and spine shafts, and will be heavier.
- The waist link only exists with a rigid spine; the jointed skeleton column replaces it.
- `foot.struct-frame` sizes the leg helper's unknown row `foot.frame`. Count one of them. `pelvis.hip-joint-room` already holds room for the hip axis 1 bearings.

Rerun: `struct_sections.py`, `struct_bearings.py`, `struct_build.py`, `score.py` (seconds).
