---
id: adr-0016
status: proposed
date: 2026-12-09
links: [adr-0001, adr-0007, adr-0009, adr-0014, adr-0035, adr-0037, adr-0046]
---
## Context

The ankle's actuation concept is open (`rm.v1-ankle-concept`): which of the model's two ankle hinges are driven, by what mechanism, from where, and against which load case. The ankle has plantar-dorsiflexion (`ankle_pdflex`, -62.1 to 25.0 degrees) and inversion-eversion (`ankle_ie`, -19.2 to 36.2 degrees). The toe is passive (adr-0001). The foot has no fall zone (adr-0037 D3). The knee concept (adr-0014, proposed) keeps a crank at the top of the shank and nothing else there.

This record is the product of the research goal dg-004-ankle (`experiments/dg-004-ankle/`, memo 105), which scored six approaches on four things: fit inside the body envelope at 5 mm (the oracle), the adr-0009 rows on walking, what passes the shank's narrowest section, and mass. Claim numbers below are the goal's `package/claims.md`; a referee checked them over four rounds (20 upheld, 1 weakened, none refuted). The walking trials are the hip goal's export of the gait pipeline (2570 stride-limbs, 17 subjects).

What the goal found, in the order that shaped the concept:

1. **The ankle is power-limited.** At 1.6 m/s, on the dataset's own moment (basis D), the push-off peak is 134 N m at the 95th percentile and 152 at most, the peak positive power 458 and 548 W, and the RMS torque 45 N m, twice the knee's (C2). The row that binds every candidate is adr-0009's envelope row: 1.5 times the torque at each sample's speed, against the motor's torque-speed line (C7, C8).
2. **The two torque series nearly agree here.** Method A_filtered (basis A) is 6 to 7 % above basis D at the push-off peak, against 41 % at the knee. Basis A also holds dorsiflexion spikes up to 182 N m that the dataset's moment does not (C3).
3. **No integrated module passes.** The best, the AKE90-8, has 1.86 on D and 2.18 on A alone and 1.05 and 1.22 as a pair; the AKH70-48 has 7.52 and 8.81 (C7).
4. **The motors that pass alone do not fit, and the ones that fit do not pass alone.** On D the RO100 lite (0.89) and RI115-PH (0.90) pass; housed they miss the calf's 5 mm rule by 15.7 and 17.4 mm. The RI85-PH has 1.18 and keeps 3.0 mm. The kits that fit (RO60 lite, RI75-PH, RI70, RI60, RI50) fail alone by 2.1 to 5.3 times (C5, C8, C9).
5. **The calf is long, not wide.** At 5 mm it holds a circle of 85 to 87 mm from station 50 to 150 mm below the knee, 64 mm at 250 and 39.5 mm at 350 (C5). A body under about 81 mm across fits over roughly 100 mm of length.
6. **The foot offers one lever.** A rod-end pin fits up to 43.5 mm behind the ankle axis on the centre line; the inside of the heel is too narrow for a pair of pins 20 mm either side (C6). Two drives stacked along the calf do not fit either (C10, C11). So the calf cannot drive both hinges in this skin with the bodies tried.
7. **Several small motors on one shaft pass.** Three RO60 lite kits on one shaft, as one motor, pass on basis D; four pass on both bases (C13, C15). Fixed in the calf they fit; on a pivoting mount they do not (C14).
8. **A spring that is slack at standing helps the screw more than the motor** (C12, C16).

## Decision

**D1 Actuated degrees of freedom.** Plantar-dorsiflexion is driven. Inversion-eversion is not driven in v1: it is a passive hinge with a spring and stops. Its stiffness, range and stops are not designed here [open]. Nothing in the drive of D2 to D4 limits its range: the rod keeps 5 mm for any inversion angle to 45 degrees (C15). Method A's inversion torque (49 N m at the 95th percentile of stride peaks, 113 N m at most, unverified, C4) is then a load on that hinge's spring and stops and on the foot and shank, not an actuator row.

**D2 Placement.** One drive per ankle, fixed in the upper half of the calf: the motor body between about 40 and 140 mm below the knee centre, clear of the knee crank (a 42 mm cylinder about the knee axis, from adr-0014's reference geometry [design]). Nothing of the drive is in the foot except one pin, on the heel's centre line, 28 to 36 mm behind the ankle axis and about level with it. Nothing is on the ankle axis except the joint itself.

**D3 Transmission.** The motor turns a ball screw fixed along the calf. The nut runs on a linear guide and a connecting rod joins it to the heel pin. Push-off is carried with the rod in tension. The motor and screw do not pivot: a pivoting (trunnion) mount costs 3.3 mm of skin margin and does not keep 5 mm (C14). A screw driving a rod through a guided nut is a slider-crank, which adr-0035 D2 does not yet list; the ankle's map record admits it as a new element type with its tests.

**D4 The motor is long and narrow, and the reference is a stack.** The drive's motor is a body of at most about 81 mm across and about 80 to 100 mm long. The catalog holds only short, wide kits, so the reference is n identical RO60 lite kits on one shaft. Load-sharing rule (adr-0035 D2 asks for one when a hinge has more than one actuator): the rotors are rigidly coupled, the stators identical and driven by one current command, so each carries 1/n of the torque [design]; the stack is rated as one motor with n times the kit's torques and rotor inertia and the kit's speeds. Heating between neighbouring stators is not modelled; the thermal row has 0.54 to 0.68.

**D5 The reference drive** (a starting point for sizing and CAD, not a selection). Four RO60 lite kits (housed 80.5 x 96 mm [est. allowances], centre 90 mm below the knee), a 16 mm ball screw with a 5 mm lead, a 209 mm rod to a pin 36 mm behind the ankle axis. Worst row 0.71 on basis D and 0.83 on basis A, the same with the bus 10 % low; recurring peak 0.68, tail 0.55, thermal 0.54 on A. Skin margin 5.48 mm at the motor, 12.4 mm at the screw tube, 7.9 mm at the rod over the search's range and 6.9 mm at the trials' extreme inversion angles. Ratio 32 to 46 over the walking range. Mass about 2.24 kg, of which 0.78 kg is catalog motor mass and the rest estimated; its centre is 137 mm below the knee (C15, C18). Three kits instead of four: 0.90 on D, 1.05 on A, 5.23 mm, about 1.92 kg.

**D6 Governing load case.**
- *Walking.* Level walking at 1.4 and 1.6 m/s governs, through the envelope row at push-off. The statistic is adr-0009's as written.
- *Basis.* Basis D sizes and basis A is reported, as `sim/runs/ENVELOPE.md` already rules for the sagittal ankle. This record does not show D to be right by an independent measurement: no published ankle moment was read, and no check in the goal separates the two series where the rows bind (C19). The reference of D5 passes on both, so the choice does not decide it. A drive that needs basis D to pass (three kits) is conditional on that rule.
- *Inversion-eversion.* Unverified, and not an actuator load under D1.
- *Standing.* 0.30 N m per ankle (`stand_static`). The reference holds 133 N m continuously at neutral.
- *Stairs, ramps, rising from a chair.* Open. No source was obtained in the goal and none is cited. The reference gives 398 N m at T_rep at neutral.
- No separate ankle load-basis record is proposed: the two series are 6 to 7 % apart and the reference passes on both.

**D7 Range.** The rod covers the model's whole plantar-dorsiflexion range with no dead centre, and its ratio falls toward full plantarflexion: 46 at neutral, 32 at -37 degrees, 11 at -62.1 degrees (three-kit reference; the four-kit is alike). The torque at T_rep is 298 N m at neutral, 205 at -37 and 74 at the plantarflexion limit (C17). Walking uses -37 to +27 degrees.

**D8 The screw's life is not closed.** On the cited 16 mm screw the life row over 5e7 strides is 1.14 at best (D) and no geometry passes it (C16). Two ways to close it, neither adopted here: a larger or longer-lead screw with a catalog entry, or a one-way spring in parallel with the drive that is slack at standing (200 N m/rad from 0 degrees), which lowers the required rating from 11.5 to 6.45 kN on the three-kit reference and takes the three-kit drive to 0.79 (D) and 0.99 (A) at the low bus. A spring preloaded at standing is rejected (below).

**D9 Stated assumptions.**
- *The knee's share.* The 42 mm keep-out. Removing it changes neither reference (C15). It decides one alternative: four RI75-PH on one shaft fit and pass both bases only without it (C21).
- *Housing.* 5 mm around an outrunner's rotor, 24 mm of length for bearings and end caps, 4 mm per extra kit [est.]. The motor's 5.48 mm rests on these.
- *A moved foot.* The mesh has one pose. The skin at a moved ankle is taken to cover the union of the shank and the rotated foot.
- *Bus.* 48 V, provisional until adr-0028 exists (adr-0009 D4).

## Consequences

- The ankle drive is the heaviest single drive in the leg so far: about 2.2 kg against the knee reference's 1.35 kg and a model shank of 2.9 kg. Most of the estimate is housing, screw and rod, not motor. Sizing should look first for one long-stack motor of the same envelope (about 70 mm stator, 80 to 100 mm long), which the catalog does not hold; it would replace the stack and its spacing.
- Freyja's ankle cannot steer its roll in v1. Side-to-side balance comes from foot placement and the hip, and the foot's sideways tilt follows the ground through the spring. Whether that is acceptable for standing still on one foot is a question for the first controller.
- The shank structure carries a fixed motor housing in its upper half, a screw and guide to about station 250, and one 10 mm rod through the narrow lower shank, where the largest circle left for structure is 39.0 mm (C5).
- The foot structure carries one pin on the heel line and the passive inversion hinge with its spring and stops.
- adr-0035 gains a slider-crank element type and this record's load-sharing rule when the ankle's drive file is written.
- A catalog entry is needed for the screw and nut (life), the linear guide, and the stack's shaft and housing.
- The connecting rod puts 0.8 to 1.0 kN of side load on the nut's guide, and the rod stands 8 to 14 mm off the screw axis at the tube's end, so the screw tube is open on one side (C16).
- The reference sits near several chosen limits: 0.1 mm from the knee keep-out, a rod angle of 14.7 degrees against 15, and a body tilted 10 degrees, the search's bound. Tightening any one limit moves the best row by at most 0.03 (C15).

## Rejected options, and why each one died

- **An integrated geared module, on the axis or through cranks and rods.** Every one fails a walking row on both bases at any ratio, alone or as a pair (best AKE90-8, 1.86 and 2.18 alone), and none fits on the ankle axis, where the room is 45 mm (C5, C7).
- **One catalog motor on a screw.** The ones that pass (RO100 lite, RI115-PH) are 118 and 121 mm housed in an 87 mm calf. The RI85-PH, the knee's motor, has 1.18 and keeps 3.0 mm (C8).
- **Two drives in the calf for both hinges.** The heel has no room for two pins apart, and two bodies stacked along the calf either do not fit or run one rod through the other drive (C6, C10).
- **A small second drive for inversion.** It has the torque (68 to 82 N m at T_rep) and no place beside a single-kit drive (C11). It was not placed beside the stack; the section beside a body of that size leaves 7 to 19 mm (C20).
- **A pivoting motor and screw.** Keeps 4.49 mm with three kits and 3.33 mm with four (C14).
- **A spring preloaded at standing.** It is what the walking rows reward (two RI75-PH pass with it in-sample), and it asks 53 N m to stand still, 1.26 times that motor's continuous torque; its pass on basis A fails on held-out subjects (C12).
- **Four RI75-PH on one shaft.** 0.77 and 0.89 and 6.26 mm, but only inside the knee's keep-out; with it, 0.42 mm short. About 3.3 kg (C21).
- **A remote drive across the knee, a drive in the foot, a cable in place of the rod, fluid power.** Pruned before scoring: a knee that flexes 78 degrees in walking and a thigh already full; a foot whose whole inner volume is 0.37 l; a cable that only pulls; no catalog entry or rating method (`experiments/dg-004-ankle/proposal.md`).
