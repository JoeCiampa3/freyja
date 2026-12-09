---
id: adr-0014
status: proposed
date: 2026-12-09
links: [adr-0003, adr-0009, adr-0035, adr-0036, adr-0037, adr-0044, adr-0046, adr-0047, lc.fall-knee-forward]
---
## Context

The knee's actuation concept is open: where the actuator sits (thigh, knee axis or shank) and how it reaches the joint (directly, by a linkage, by a cable). Earlier knee work (an RI70 on a 2 mm lead screw with a 25 mm crank, and a four-bar) is an input and not a commitment. This record also owns the knee's fall zone (adr-0044 D3): it must state the mechanism, the cap and the mass claim, or say that no stroke home is shown.

This record is the product of the research goal dg-002-knee (`experiments/dg-002-knee/`, memo 102), which scored six approaches against four things: fit inside the body envelope at 5 mm (the oracle), the adr-0009 rows on walking, a home for the fall stroke, and mass. Claim numbers below are the goal's `package/claims.md`; a referee checked them over four rounds (19 upheld, 1 weakened, none refuted). The demand is adr-0003's: basis D sizes, basis A is reported.

What the goal found, in the order that shaped the concept:

1. **The catalog's integrated modules do not pass, the AKH70 family by a wide margin.** With adr-0009 as written, every integrated geared actuator fails a walking row on both bases at any external ratio: AKH70-48 5.32, AKH70-16 5.12 on basis D (9.42 and 9.07 on A), the best of all, the AKE90-8 with a 2.5:1 stage, 1.24 on D and 2.14 on A (C4). Even a lossless linkage whose ratio varies with knee angle leaves the AKE90-8 at 1.06 on D. Three entries (AKE90-8, AK10-9 V3 and V2) fail only because adr-0009 D6 rates a geared unit's repeatable torque at its continuous rating: with the datasheet peak instead, the AKE90-8 has 0.57 on D (C5). The AKH70s fail either way.
2. **Frameless kits pass.** At one fixed ratio near 48 the RI85-PH has 0.72 on basis D and the RI100 0.69; on basis A only the RO100 (lite 0.90, standard 0.97) and the RI115-PH (0.85) pass (C6). The binding row is always the envelope row at swing speed.
3. **The legacy drive is too slow.** The RI70's no-load speed on 48 V allows a ratio of at most 46.8 at walking's fastest sample, against the legacy's stated 71, and the RI70 fails at its best ratio anyway (C7, C6).
4. **Nothing that passes fits on the knee axis with 5 mm.** Bare, with no housing or reducer: RI85-PH 4.14 mm, RO80 lite 2.99 mm, every larger body negative, AKH70-48 -11.70 mm (C8).
5. **The front of the knee is where the fall stroke goes.** At the zero pose the room from the knee axis to the 5 mm inner shell, over the front of the knee, is 49.75 mm. adr-0037's stroke is 14 mm at 40 kN and 28 mm at 20 kN, so whatever hard part sits at the axis must stay within 35.8 mm of it at 40 kN and 21.8 mm at 20 kN (C9). For a flexed knee these figures rest on an assumed rule, because the mesh has no flexed pose.
6. **A screw in the thigh on a crank behind the knee passes and fits** (C10, C16, C20): numbers in D6.

## Decision

**D1 Placement.** The knee's actuator is in the thigh, below the volume the hip takes at the top of the thigh. Nothing of the drive is on the knee axis except the joint's own axle and bearings, and nothing of it is in the shank except a crank.

**D2 Transmission.** The actuator drives the knee through a rigid link to a crank on the shank. The crank is behind the knee axis: at full extension its pin is behind and below the axis, and it passes behind the axis as the knee flexes. The link pushes to extend the knee. The reference drive is a frameless motor in line with a ball screw on a trunnion (adr-0035's `ballscrew_lever`). Whether the built drive is that, a screw with a nut carrier sliding in the thigh structure, or a geared rotary unit with a rod, is for the sizing record (adr-0015), within D1 to D4. A slider-crank or a four-bar would each need a new element type under adr-0035.

**D3 The knee axis stays slim and the front of the knee stays empty.** No part of the drive lies in the fall contact fan: the directions from 30 degrees above the front of the knee to 30 degrees past the front of the shank, at any flexion. In that fan the knee joint's hard core (axle, bearings, their housings) stays within 35.8 mm of the axis, with 21.8 mm as the target [design, from C9]. The crank sits between the two sides of the joint, so the joint is split and carries no through-axle where the link passes [design intent, not designed].

**D4 The knee fall zone** (adr-0044 D2).
- *Mechanism.* A thigh-fixed absorber at the front of the knee, coaxial with the knee axis, between the 5 mm inner shell and the joint's hard core. It is thigh-fixed so that a knee strike runs into the thigh and not through the knee bearing, the screw or the shank: adr-0037 D5's first level, bypass. The stroke is linear, along the contact direction. The absorber itself (material, force-deflection, eta of at least 0.6) is not designed.
- *Cap.* No cap is shown yet in adr-0044 D2's sense, because the joint's core and the absorber are not designed. The zone therefore keeps what adr-0044 gives a zone without a cap: no cap entered, and the 40 kN element claimed. What this record adds is the reservation that lets a cap be shown later: D3. With D3 held at 35.8 mm, the space holds the 14 mm stroke of a 40 kN cap, and the 19 mm stroke of the 0.55 m sensitivity (360 J) needs 30.8 mm. A 20 kN cap needs the core within 21.8 mm (11.8 mm at 0.55 m). 10 kN has no linear home here (55 mm of stroke in 49.75 mm of room). The record that designs the knee joint enters the cap.
- *Mass claim.* Unchanged: 0.40 kg per knee, housed in the thigh (adr-0037 D7's 40 kN element, whose formula already carries the 1.5 x interface rating, 60 kN). The load path behind it in the thigh is not sized here.

**D5 Range and what one crank gives.** One crank covers -1.6 to 141.9 degrees with no dead centre, and its ratio varies: in the reference geometry 22.2 at full extension, 47.1 at 66 degrees, 25.3 at 120 degrees and 7.6 at 140 degrees. The torque at T_rep is 211 N m at 60 degrees, 114 at 120 and 34 at 140; the continuous torque at 140 degrees is 14 N m (C11). adr-0003 D5 accepts this for v1.

**D6 The reference drive** (a starting point for sizing and CAD, not a selection). RI85-PH frameless kit, housed 91 x 56 mm [est. allowances], on a trunnion 200 mm above the knee axis and 10 mm forward of the hip-to-knee line; a 16 mm ball screw with a 4 mm lead; a 30 mm crank at theta0 = 125 degrees. On basis D: envelope 0.79, recurring peak 0.70, tail 0.53, thermal 0.47, screw life 0.86 over 5e7 strides; the motor's fastest sample is 0.89 of its no-load speed and the worst row is still 0.79 with a 10 % bus sag; stairs 0.80 and sit-to-stand 0.56 (adr-0003 D4). The housed motor keeps 14.4 mm to the skin with its top 172 mm below the hip joint centre; the screw tube keeps 7.8 mm and the rod end 13.8 mm; nut force 2752 N (95th percentile) and 3405 N (maximum) against a static rating of 11.4 kN; stroke 56 mm. Mass about 1.35 kg, of which 0.70 kg (housing, bearings, nut, rod end, crank) is estimated and 0.65 kg (motor, screw) is cited or derived. On basis A the same drive has 1.52.

**D7 Stated assumptions.**
- *Hip.* The top 120 mm of the thigh is left for the hip: one AKH70-class module there, as in the legacy differential. The hip architecture is open (adr-0010, goal dg-001). With that reserve the RI85-PH fits in line at centre stations 150 to 320 mm below the hip joint centre (C13), so the reference at 200 mm has room to move down if the hip needs more. If the hip takes nothing in the thigh, the 104 to 108 mm motors become possible in line.
- *The hip joint centre's shift (adr-0047).* The thigh frame's origin is the hip joint centre, which adr-0047 moves 13.47 mm back; the envelope used here predates that change. Fit margins in the upper and middle thigh will move by up to that much at the top, tapering to nothing at the knee. The knee-axis numbers (items 4 and 5, D3, D4) do not depend on it. The thigh fit (D6's 14.4 mm, D7's station ranges) is to be rerun on the envelope that follows memo 104 before this record is accepted as final on those numbers.
- *Bus.* 48 V, with the row provisional until adr-0028 exists (adr-0009 D4).

## Consequences

- adr-0015 (sizing) inherits: the motor class (85 mm frameless on basis D; 108 mm if basis A returns), a 16 mm screw class set by life and not by strength, a ratio near 47 at mid-range, and the question in the next item.
- **The geared-module question for Joe.** The AKE90-8 (1.40 kg alone, 108 mm across, 9 arcmin of backlash) lying across the thigh with a 2.5:1 rod linkage would pass basis D if its datasheet peak torque could be used every stride. adr-0009 D6 forbids that without a cited repeated-peak rating. It fits across the thigh at stations 180 to 260 (C13). It is not recommended: it is heavier than the reference drive before its linkage is counted, and its pass rests on a rating the vendor has not given. It stays the fallback if a custom motor housing proves too much to build.
- The knee joint's design carries a hard number from the fall zone before anything else is known about it: its core within 35.8 mm of the axis at the front.
- The screw's life row (0.86) rests on one vendor's rating read through a text extraction and on the standard cubic life relation, which is not cited in the repo; it counts walking revolutions only. Under adr-0009 D6 a life row with no catalog entry does not close. A screw entry in the catalog closes it.
- The flexed-knee geometry (the fan's room at flexion) is an assumption. A flexed-knee mesh or a CAD knee replaces it.
- The roadmap node's note that "the four-bar fills the knee" no longer describes the concept; the knee holds a crank between two bearing sides.

## Rejected options, and why each one died

- **An AKH70 module on or near the knee.** Fails the walking rows by five times or more on both bases under any reading of adr-0009 (5.32 and 5.12 on D; 1.77 and 1.71 even with the datasheet peak), and does not fit on the knee axis (-11.70 and -4.95 mm bare). The AKH70-48's no-load speed (35 rpm) is under half the knee's swing speed.
- **Any integrated module with a linkage.** Every one fails as adr-0009 is written (best 1.24 on D). See Consequences for the one that a rule change would rescue.
- **A motor and reducer on the knee axis.** Not disproven by fit alone (the bare RI85-PH keeps 4.14 mm), but it needs a 48:1 reducer on the same axis and the catalog holds none of the knee's torque class, it is under the 5 mm scorer before any housing, and at 42.5 mm of radius it leaves no linear fall stroke at the front of the knee at any cap (C8, C9).
- **A tendon over a round knee pulley.** A cable only pulls, and pulling extends the knee only from the front, so the loaded cable and pulley sit in the fall zone. The fall stroke then bounds the pulley: 21.8 mm at 20 kN, which makes the cable tension 5.6 kN on basis D before preload (C14).
- **A strain-wave reducer in the thigh with a rod.** The catalog has no reducer of this class. The one cited unit that stood in passes its repeated-peak limit on basis D by 5 % and weighs 1.1 kg, against 0.39 kg for a screw and nut (C15, the one claim the referee left weakened: the unit's limits are an unchecked extraction).
- **A remote drive through a Bowden cable from the pelvis.** At least 4.1 kN of cable tension, about 0.77 efficiency each way that changes with hip angle, and the pelvis volume is contested (pruned in the goal's P1).
- **The motor in the shank.** 6.8 times the swing inertia about the hip of a mid-thigh motor, a calf radius (43 to 44 mm) under the motor's, and the ankle drive needs the shank (pruned in P1).
- **A four-bar to shape the ratio.** Walking's torque and speed peaks share the 20 to 50 degree band, so a ratio that varies with angle cannot separate them (C2; pruned in P1).
- **The legacy RI70 with a 2 mm lead.** Too slow on 48 V and too small at any ratio (C7, C6).
- **A crank in front of the knee, pulling.** It works kinematically and puts the crank and link in the fall contact fan, against D3.
