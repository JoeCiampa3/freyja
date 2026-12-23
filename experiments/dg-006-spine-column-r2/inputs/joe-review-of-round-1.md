# Joe's review of spine round 1 (dg-005, memo 118), 2026-12-14

Source: the thread "Review and complete the spine design". It holds Joe's messages from 2026-12-14 00:21Z to 02:18Z and the answers from Claude
(Opus, the session that ran round 1). This file is an input to dg-006-spine-column-r2.

Where things stand:

- Joe has approved none of memo 118's five decisions.
- He judged that neither the crown column nor the disc column is ready for Hephaestus, and he sent the design back for a second round.
- He also said his own points are "far from holistic". Round 2 is welcome to examine anything else it finds pertinent.

The numbers in Claude's answers below were computed in the thread from round 1's scripts and data, or taken from the sources named. Athena
refereed none of them. Recompute by script any number you use; round 1 found three of its own hand estimates wrong.

## 1. What Joe ruled (binding for round 2)

1. **Build in house.** Custom parts must be buildable in house on Joe's equipment (section 4). Quotes from Xometry and similar shops run to
   hundreds of dollars for a basic part, and that is not acceptable across every vertebra; the mill was bought to avoid it. Outsourcing is
   discussed again only if an in-house build proves impossible, and only with Joe. Bought catalogue parts are a different matter: adr-0021
   D2 says bearings, fasteners, dowels, shafts, standard sections and anything that costs about the same or less to buy are bought.
2. **Preload the bend tendons.** Leaving the idle tendons unloaded is unacceptable. In Joe's words, "changing direction will happen all the
   time during gait. if we lose control for a few degrees every time that happens then our bandwidth falls apart and it makes that much of a
   harder job for the gait controller, not even counting what it does to the aesthetics." This is round 1's 5.2 deg of lost motion (C21).
   Claude agreed that leaving the tendons unloaded was a mistake.
3. **Keep it serviceable.**
   - No bonded or sealed assembly at each level. Round 1's grease boot, sealed to every vertebra, would mean breaking bonds to service.
   - Joe accepts a loose flexible grease cover. It does not need to hold its shape. It is held by retention that releases easily, and it may
     be glued only on its grease side for a better seal. In his words, "the presence of grease itself is a floor on how easy it is to service
     the spine."
   - The twist drive's parts must detach easily too.
4. **Humanlike movement comes first** when choosing between a single twist joint and the U-joint shaft (his words: "humanlike movement
   aesthetics has to come first").
5. **Crossed-cylinder rollers are out of round 2.** These are line-contact rockers, a third joint type Claude raised.
6. **17-4 PH is an acceptable steel.** Joe has a propane forge that could reach about 1000 C. He also has an infrared pyrometer, but it is
   cheap and he would not trust it for anything important.
7. **The wiring sheaf.** This is Joe's concept, now on record.
   - A permanent cable sheaf runs through the spine. At one end are the compute and the battery, likely in the thorax and/or the
     abdomen/pelvis. At the other end are the sensors in and outside the head, plus anything else that crosses segments and would see
     extension or contraction.
   - It has connectors at each segment, so components can be attached and detached easily.
   - There is no room for a service loop inside the spine.
   - Routing it only through the lumbar vertebrae is meaningless: it has to reach into the rigid thorax and perhaps the head.
   - Losing it, as the crown column does, is not a deal-breaker. Conduits would then run elsewhere, perhaps on the front of the spine in the
     thorax. They would take volume from the budget, whereas inside the spine the volume is "essentially free". Springloaded bobbins for
     the cable slack would add more volume.
8. **Score shock damping.** Steel crowns pass gait and stumble ground-reaction loads straight through; discs add some damping.
9. **Strap flexion stops behind the joint.** His words: "your forward stop idea makes sense to me. will require extra complexity but reduces
   that of the vertebrae themselves and likely worth it." This is a lean, not a formal approval.

## 2. Joe's view of the crown (dome) column

- **Likes:** no nod; steel on steel lacks compliance but is a more deterministic design to model; likely a longer life.
- **Dislikes:**
  - It needs grease and sealing, which cuts serviceability.
  - It adds mass.
  - It gives up in-spine cable routing.
  - Lever-ratio matching depends on pose, because the contacts roll.
  - It must be machinable on his setup.
  - The U-joints must fit a canal that "in our CAD model is not large at all", and must detach easily. This one is not unique to domes.
  - It gives no ground-reaction damping.
  - It needs real machining before anyone knows whether the concept holds up.
- He added that he could poke holes in the disc idea as well, and that round 1 already did. The nod is one of those holes.

## 3. Questions Joe asked, with the answers given (unrefereed)

**Wear, grease, noise.**
- A rolling crown wears like a bearing, not a bushing. The risk is fretting: small oscillating rolls under load with no lubricant.
- So the crown wants grease, or a dry film or DLC coating. Nobody has sourced how long hardened steel lasts rolling dry; a run of about
  100,000 cycles would show it, against round 1's rig plan of 100.
- Noise more likely comes from stops landing and cables in tubes than from a greased rolling contact.

**Steel and heat treatment.**
- **Process.** Machine 17-4 PH in Condition A, as supplied: about HRC 35, typical yield about 793 MPa (115 ksi). Then age it to H900:
  482 C for 1 h, then air cool.
- **Result.** H900 gives a specified minimum yield of 1170 MPa (typical 1276 MPa, about HRC 45; Cleveland-Cliffs 17-4 PH data sheet). It
  shrinks 0.045 % uniformly.
- **What each zone needs.** The worst lumbar crown at peak needs about 1095 MPa, since first yield comes at a contact pressure of about
  1.6 Y and the peak is 1752 MPa. The junction needs about 560 MPa.
- **So:** Condition A covers the junction but not the lumbar.
- **Heat treatment in house.** It needs a controlled oven and a type K thermocouple (about ±4 C at 482 C). The forge and the IR pyrometer
  are not enough.
- **440C.** It needs more than 1000 C and a quench: outsourcing territory. A gas flame also strips carbon from the surface, the very layer
  the contact rides on.
- **Plain bearing steel (52100)** was not recommended: grease would be its only corrosion protection.

**What the crowns look like.** Joe had pictured a macroscopic dome. They are not that.
- Each crown is the top face of an 18 mm steel insert, crowned very slightly, like a watch crystal.
- It rises 0.2 to 0.4 mm from edge to centre at the junction and 0.4 to 1.1 mm in the lumbar. The part the contact actually rolls over is
  0.12 to 0.14 mm high at the junction.
- Each face has three radii (front, back, side), between 37 and 277 mm.
- The restoring moment is squeeze x (R - gap/4) x angle. A ball-sized radius would be about 27 times too floppy.
- A form error of 0.02 mm shifts a junction crown's stiffness by about a sixth.

**Can the DMC2 make them?**
- The Shariff DMC2 Mini has a 2.2 kW, 24,000 rpm ER20 spindle and closed-loop steppers. The maker claims under 0.01 mm. A published review
  cut 1018 steel, saw frame flex, and judged 0.02 to 0.04 mm realistic.
- Joe's machine is not yet qualified (adr-0022).
- The route given for crowns: cut with a ball mill at a fine stepover, polish, then check by sweeping an indicator in the spindle.
- Lapping against a gauge is not practical for three-radius faces, because each would need its own hollow lap. Flat plates can be lapped
  on glass.

**Where the 5.2 deg came from (C21).**
- The tendons were not preloaded. One shaft reels in one pair and pays out the other.
- The two path lengths do not stay in a fixed ratio, for two reasons:
  1. each crown's contact rolls toward the working tendon;
  2. under load the bend lands on different levels, and the levels have different levers.
- The best profiled pulley leaves 2.0 mm of mismatch over 26 load cases.
- Steel can't absorb 2.0 mm. With two 4 mm 7x19 cables (EA about 597 kN each) over about 300 mm, a pair is about 4 kN/mm, so 2.0 mm would
  be about 8 kN. Instead a 2 mm spring take-up absorbs it.
- When the load reverses, that take-up is the 5.2 deg: 2.0 mm at the 22 mm front lever, summed over the column.
- Fixed pivots give 2.6 deg on the same test.
- **Fixing it with preload.** Preloading the take-up to the full 3.4 kN extension demand raises the standing squeeze from 1.2 kN to roughly
  5 kN, an estimate not checked by script. That is about four times the stress on the prints and would rule out PETG. A middle ground was
  offered: about 200 N holds about 4 N m at every level with no motion.

**Matching the lever ratios.**
- **Fixed pivot (disc or bearing).** Put each level's front lever at the same fraction of its back lever. A stepped pulley then keeps the
  pair in step, and a screw preload holds without any take-up. Disc squash and nod add an error that nobody has computed.
- **Crown.** The contact rolls up to 8.3 mm at L4/5, against a 23.5 mm front lever, so the ratio depends on pose.
- **Untested idea: antagonistic preload may cut nod.** In an antagonistic pair the front tendon unloads as the back one loads, so the change
  in squeeze for a given moment may be much smaller than in round 1's one-sided case. Round 1 found 7.3 to 7.8 deg of disc nod with one-sided
  tendons.

**The cable pattern (round 1 finding 5).** It has both drive and retention cables.

```
                  FRONT
          F                 F       front tendons (drive): 21-24 mm ahead of the crown
               .-------.
    S s       ( crown   )      s S   S = side tendon (drive), 21-33 mm out
               '-------'             s = spring loop (retention only), 2-7 mm behind centre
                (canal)
          B                 B       back tendons (drive): behind the lamina, 32 mm at T9/10 to 43 mm at L5/S1
                |spinous|
                  BACK
```

- **Drive tendons.** Six: 2 back, 2 front, 1 each side, all 4 mm 7x19 steel.
- **Retention.** One looped spring cable gives 1.2 kN of squeeze through one spring and one screw.
- **The concept doc** used cables purely for retention and added the drive later. Round 1 designed the drive tubes in from the start,
  because their positions set the loaded shape and the stop loads.

**U-joints.**
- **How they work.** A Cardan joint bends freely in every direction. It locks only rotation about its own axis, and that is how it carries
  twist.
- **Angles and twist error.** Full forward bend plus full side bend puts about 4.3 deg on each joint; round 1's 3.2 deg counted one axis.
  Ratings fall as the angle grows, but this joint's catalogue curve was not read; Joe asked whether load capacity depends on pose. With two
  joints at 4.3 deg the twist error stays under 0.1 deg.
- **Other limits.** The slider needs 3.6 mm of travel, because the shaft sits behind the bend axis. The straight shaft pieces have about
  1.5 mm of clearance to the canal wall.
- **Detachment.** The shaft is fixed only at the block and at T12. Its bottom end is a spline that slides out of its socket.
- **Size.** The canal at T10 to T12 is about 13.6 to 14 mm, against about 16 mm needed, and the sheaf would want the same hole.
- **Fallback.** A single twist joint at T9/10, which puts all 6.6 deg per side at one level.

**Shaft angles and the column's shape (round 1 finding 9).**
- Three shaft angles cannot fix 27 level angles. The shape is deterministic only when the column is unloaded.
- Under load the share depends on the load. Leaning with arms hanging at mid-range puts the lumbar at 32 deg and the junction at -3.6 deg,
  on its back stops. An even share would be 24 deg and +4.5 deg.
- Moving the bend along the column moves the block about 45 mm per 10 deg.

**The canal.**
- In a real vertebra the round body is in front. Behind it a bony arch encloses the vertebral canal.
- In the fitted bones the canal is 12.7 to 16.6 mm across, with its centre 17 to 23 mm behind the crown.
- Wires in the canal change length by about 20.4 mm over a full forward bend and about 7.0 mm over a full back bend.
- A 12 mm centre hole through a disc costs 6 to 14 % of its area and carries the sheaf on the bend axis.

**A new geometry finding, not in the round 1 spec.** The insert's 24 mm flange reaches 0.1 to 1.0 mm into the canal's inscribed circle
(plan view) at T11/12, T12/L1 and L1/2. Moving the insert about 2 mm forward clears it.

**Mass (from `package/data/candidates.json`).**

| Column | Mass | Made up of |
|---|---|---|
| Crown, as modelled | about 0.85 kg | 351 g of bone printed solid, 216 g of steel inserts without flanges, 133 g of cable, 150 g allowance |
| Crown, with the 24 mm flanges | about 0.9 kg | the steel rises to about 0.27 kg |
| Disc | about 0.75 to 0.8 kg | urethane about 128 g (106 cm3 at 1.2 g/cm3) |

**Crossed cylinders**, now ruled out, for the record: about 484 MPa peak at a 40 mm radius and 18 mm length.

## 4. Joe's shop (adr-0021, adr-0022 and the DMC2 planning thread)

- **The DMC2 Mini** is the only machine tool. It is not yet qualified (adr-0022): tram, bed reface and the T0 to T4 tests are still to come.
  It is the Shariff machine whose specs and review are in section 3.
- **No lathe**, as a soft rule (adr-0021 D3b).
- **Tooling:** 1 to 6 mm carbide end mills for aluminium and steel, 4 mm ball mills, and 3 and 5 mm reamers.
- **Metrology:** a 0-1 in digital micrometer reading 0.00005 in, a 1-2 in vernier micrometer, a metric pin set from 1.725 to 6.025 mm, and an
  indicator.
- **FDM printer:** Elegoo Neptune 4 Plus, currently printing PLA and PETG. A printed functional part needs rm.v1-printing-qualified first
  (adr-0021 D5b).
- **Also in the shop:** a vacuum pump bought for composite work, a drill press, an arbor press, the propane forge and the untrusted IR
  pyrometer.
- **Moulds:** PLA and PETG moulds are for room-temperature cures only (adr-0021 D5c). Casting urethane at room temperature in printed
  moulds, degassed with the vacuum pump, fits that rule.
- **Make or buy (adr-0021 D2):** buy anything that costs about the same or less to buy. Outsource machining only on bench evidence or Joe's
  ruling (D4).
