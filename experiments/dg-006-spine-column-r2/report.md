# dg-006-spine-column-r2: report (memo 121)

Daedalus on Fable 5.2 (plans and judges), Opus subagents (scripts, sources, geometry, drafting), Athena on Sonnet (3 rounds, the cap).
Branch `claude/project-thread-fb455l`, base main at 63f36a1, main merged in at e591e85. Ticket sha256 cc850d465d2d.

## Decision summary

- **No column passes the ticket's hard gates as written. That is the headline.** This round does not hand Hephaestus a spec to model.
- **Round 1's steel dome on a plate (K) is out.** Its contacts roll, so the front and back tendon pairs cannot both stay taut: with round 1's pulley the tension swings 14.0 kN and the cable factor is 1.56 against the 4.0 needed. The best pulley shape still leaves 0.50 mm of mismatch, and a sprung take-up is 2.05 deg of lost motion.
- **Rubber discs are out under preload.** Sized so the tendons stay taut, a keyed disc column nods 8.41 deg (bar 3.0) or strains its discs 1.84 times their limit.
- **A fixed pivot per level is the only family that gives what Joe asked for in movement.** A milled dome in a plastic cup on a metal centre tube ("L2") has 0.000 deg lost motion at reversal, nods 0.5 deg, weighs 0.86 kg and keeps a 13 mm wiring passage whose length does not change.
- **L2 is still not buildable as specified.** The part that sets each level's stiffness (a ring beside the pivot) does not fit at any level: -0.2 to 0.1 mm of room at the upper four joints. The pivot seat breaks the real bone outline at 7 of 9 levels on the solve's axis. It also fails Joe's preload rule as worded, the end plate thickness and two print bearing checks.
- **Printed PETG cannot carry the preload.** Every family needs 1.7 to 4.7 kN of standing squeeze; PETG holds about 0.6 to 1.2 kN long term. A metal centre tube has to carry it.
- **Twist is unsettled.** No bought U-joint both fits the canal and carries the torque. The most humanlike option that can be built today is one twist joint at T9/10 (7.1 deg each way, about the human walking value of 7.2 to 7.65).
- **No family damps ground shock.** With the tendons taut each passes 1.01 to 1.04 of a pelvis shock to the chest.
- **Decisions for Joe:** eight, in memo 121. The main ones: stop sending this to Hephaestus until a stiffness element fits; reword the preload rule to "no lost motion"; run the signed gait prompt on the PC; start a pivot-only bench test.
- **What would change the conclusion:** a stiffness element outside the vertebral body that fits (not computed); a signed gait run that shrinks the reversal bound; primary sources that move the urethane strain limits by more than 15 %.
- **Main limit:** every source is a fetch summary. No primary source could be read from this environment.

## Results, ranked

Ranked on Joe's order (movement, function, build, service, wiring, mass). The vector is not collapsed; `package/comparison.md` has every row.

| Rank | Column | Movement | Function | Build | Gates failed as written |
|---|---|---|---|---|---|
| 1 | L2: custom pivot, ring, metal core (`B_custom_core`) | nod -0.53 deg, walking 0.85 to 0.97 deg, dead band 0.000 deg, worst level error 3.06 deg loaded; all of it assumes a ring that does not fit (C14, C39) | 2782 N standing, cable factor 6.05, pivot 9.6 of 10 MPa [design] | aluminium and POM on the DMC2, no steel, no heat treatment; pivot untested | G2, G4, G5 end plate, G5 print bearing; ring has no design |
| 2 | L1: keyed disc, metal core (`D_keyed_core`) | nod 8.41 deg, walking 6.62 to 13.20 deg, wobble 14.6 deg unsealed (C15) | 1683 N standing; disc strain 0.84 of limit there, 1.84 at the 85.8 N m bound | discs cast in printed moulds | G2, three nod bars, G5 end plate, G5 print bearing |
| 3 | K: crown on plate | nod -0.37 deg but 2.05 deg take-up band (C11) | 4684 N standing, 11.3 kN peak, cable factor 1.56 (3.33 with three cables) | 17-4 PH with H900 ageing, not rechecked | G5 cables, G5 print; no wiring passage |
| 4 | B: bought spherical pivot | as L2 | 4010 N | no catalogue part fits any level (C9) | G4 |
| 5 | D_unbonded disc | nod -1.37 deg | strain over limit at 5 of 9 levels (C7) | cast | G4, G5 strain, G5 print |

Twist options, on likeness first (RMS error against in vivo, every twisting joint counted): full-length spiral and full-length shaft 0.00 deg (neither buildable); Cardan with T12/L1 1.15; junction Cardan and junction spiral 1.17; single joint at T9/10 2.11, T10/11 2.15, T11/12 2.58, T12/L1 2.81; base yaw 4.97 (C22, C25, C27).

## What failed, and why

- **K under preload (C11).** Rolling moves the levers by R times the angle in opposite senses front and back. A constant lever ratio needs R = gap / 4, which is zero rolling stiffness. Athena round 3: the 1.56 factor is for round 1's stepped pulley; the profiled pulley (2569 N swing) was not put through the cable gate. The take-up finding does not depend on that.
- **Discs under preload (C7, C8, C15).** The squeeze that keeps the tendons taut also squashes the discs. Break-even reversal bound 20 N m; the gait asks 41 to 86.
- **Bought bearings (C9).** Radial spherical plain bearings take 0.3 of their radial load axially; thrust types are 32 to 50 mm across against 27.0 to 36.5 mm of bone.
- **L2's ring (C39).** Moment per unit strain of a ring does not depend on its height, so the room sets the stiffness. An oval ring at the junction would need a modulus of 629 to 7640 MPa; the hardest listed urethane is 207 MPa.
- **L2's pivot fit (C39, C10).** The gate compared diameters. On the real outline the 27 mm seat fails 7 of 9 levels on the bend axis (worst -2.0 mm at L1/2, -13.5 mm at L5/S1). Moved 0.8 to 2.5 mm forward it fits 8 of 9, and the lever layout must be redone.
- **PETG in the squeeze path (C17, C18).** Round 1 used the wrong property (tensile across layers). With compressive yield 22.5 MPa and my [design] criterion of 1 % creep strain at 10^4 h the long-term limit is 2.56 MPa. That criterion sits on a flexural creep law; it is a choice, not a source.
- **Cardan shaft in the canal (C23, C24).** Joint angle is 6.1 to 7.6 deg, not 4.3. The 15.7 mm joint carries 0.58 to 0.62 of the drive torque at angle. The 22.1 mm joint carries 1.07 to 1.14 but needs the canal opened 11.5 mm, through the lamina.
- **My own errors.** P1's script let unpreloaded side tendons carry negative tension. I told the writers base yaw "ranks second" on likeness; it is last. `twist.py` left the base joint out of the error vector until Athena found it in round 2. The first lead check marked G2 "pass" because a preload had been chosen. The proposal's 0.63 lever ratio, "about 8 kN" swing and 34 mm joint were all wrong (0.57, 14.0 kN, 57 to 76 mm). One STATE.md restore used a stale ref.

## What looked promising, and the next check

1. **Fixed pivot with matched levers.** Front levers at 0.57 of the back at every level give 0.000 mm lever mismatch and zero dead band at any preload (C6, C12). Next check: a script for a stiffness element on the posterior elements (40 to 50 mm of lever), then the pivot-only rig (`package/rig-plan.md`).
2. **Metal centre tube.** A 16 x 13 mm aluminium tube carries the squeeze at 59 to 60 MPa, adds 107 to 127 g and is the wiring passage (C16, C28). Next check: 4.4 mm end plates and the tube-mouth bushes in the model.
3. **Walking with three free levels.** 12.6 deg of side bend each way against 8.9 needed; push-only gap blocks hold with margin 1.6 to 2.0 (C32).
4. **G2 read as "no lost motion".** A slack tendon on a fixed pivot costs stiffness (ratio 0.17 to 0.20), not position. Next check: the signed gait rerun (`package/pc-prompt-signed-gait.md`).

## Cost of each negotiable item crossed

| Item | Crossed how | Gains | Gives up |
|---|---|---|---|
| Joint family list | Added `B_custom` (in-house dome in a POM cup) under the ticket's "anything better" | the only family with zero dead band that fits a centre passage | a bought, rated part; the pivot's life, creep and wear are untested |
| Squeeze path | Metal core tube and end plates added to D and B | print stress at standing falls from 9.6 to 15.5 MPa to 1.5 to 3.3 MPa | 107 to 127 g, 18 to 27 milled parts |
| Tendon preload floor | 300 N least on every group, [design] | no group idles at zero | 600 N more standing squeeze than the sizing rule alone |
| Twist recommendation | From junction Cardan (round 1) to a single joint at T9/10 | buildable today, no added bearing on a pivot column | RMS 2.11 against 1.17 deg; rib 10 turns 7.1 deg against 2.7; tendons kink 19.1 deg |

No frozen item was crossed. Four levers were found and added to `docs/levers.md`; none was pulled.

## Athena's final verdict table (round 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `levels.py` reproduces `levels.json` with 0 differences from the exported meshes; the BodyParts3D regeneration and full-resolution check are not rerunnable here |
| C2 | untested | `carryover.py` exits 2 (round 1's package absent); the 9 + 12 + 10 classification is not rederived |
| C3 | weakened | the claim concedes that no input behind the five weakened round-1 claims is resolved by a primary read; "one resolved" is an overturn, not a source |
| C4 | upheld | `column.json` nod tables reproduce (24.51 / 21.57 deg at front 0; 0.76 lumped and -2.10 full-mid at front 2000) |
| C5 | upheld | 3696 / 4010 / 4684 N and the sealed +7.8 / 11.7 / 12.9 % reproduce |
| C6 | upheld | dead-band, stiffness-ratio and hysteresis figures reproduce from `leadcheck.json` |
| C7 | weakened | the 1.08 to 1.15 failure reproduces, but the 8 to 15 % margins sit on fetch-summary strain limits |
| C8 | upheld | break-even 20 N m, strain 1.84 / 1.62 / 1.16, 8 levels on stops and 9.31 deg reproduce |
| C9 | upheld | no catalogue pivot fits; the rating rows are fetch-summary but the 32 to 50 mm against 27 to 36.5 mm fit gap is geometry |
| C10 | weakened | numbers reproduce, but the pass or fail verdict rests on an unsourced [design] 10 MPa POM limit, a mean projected pressure with no peak-contact factor, and an untested part |
| C11 | weakened | the cable-factor failure of 1.56 is for round 1's stepped pulley; the profiled (2569 N swing) and best-monotone (1725 N) cases and a 4-cable group are not gated, and K's in-house route is "not rechecked" |
| C12 | upheld | the 0.57 ratio, lever ranges and 0.000 mm lever mismatch reproduce |
| C13 | weakened | numbers reproduce, but the 0.06 deg unloaded share error assumes the ring stiffness C39 says cannot be built, and "ring is 0.002 of energy" is not reconciled with C14's half-ring failure of the 1.0 bar |
| C14 | weakened | numbers and the four failed gates reproduce; "carry L2" and the -0.53 deg nod rest on the unbuildable ring (C39), and the 3.0 bar is judged on a proxy frozen-share nod from another design |
| C15 | upheld | preload 483 / 600 / 300 N, nod 8.41 deg, walking 6.62 / 13.20 deg, 1.84 strain at 85.8 N m reproduce; L1 fails on either reading |
| C16 | weakened | tube and plate stresses use recalled, unsourced 6061 properties |
| C17 | weakened | every print verdict rests on a [design] 2.56 MPa creep criterion from a flexural law and fetch-summary yields |
| C18 | weakened | retention applies a flexural creep law to compression; POM creep and bedding-in are unsourced |
| C19 | weakened | factors reproduce, but the 8.34 kN breaking load is a fetch-summary row, and the ticket lists the 4 mm breaking load as unsourced |
| C20 | upheld | strap 1346, spinous 1031, side 915 N and the 1.61 to 1.98 margins reproduce |
| C21 | upheld | pulley radii 87.7 / 50.0 mm and shaft torques 113.4 / 167.7 N m reproduce |
| C22 | upheld | RMS orders reproduce, and base yaw's 4.970 reproduces from its 10-entry vector; the ranking is convention-sensitive (finding 5) and the T12/L1 Cardan is mislabelled "not buildable" in the spec (finding 1), but the claim's numbers hold |
| C23 | weakened | angles 6.13 / 6.74 / 7.57 deg and the 56.6 against 67.2 mm fit failure reproduce; the rating half rests on a cross-maker angle factor and a drive-torque basis, and the claim's "no sourced joint that fits carries the torque" omits that US14 on the T12/L1 pair fits length and rates 1.07 to 1.14 |
| C24 | untested | the 34.8 deg chain angle and the flexible-shaft radii were not independently recomputed; the wind-up unit is flagged uncertain |
| C25 | weakened | RMS ranks reproduce, but the recommended option's cable gate is unrun (4.10 at 1215 N, 3.68 at 1630 N by my arithmetic) and the 37.6 N m scaling is hand arithmetic |
| C26 | upheld | the 27.4 % capstan loss and 5.13 kN against 5.11 kN match a hand calculation (checked in review 2; script output unchanged) |
| C27 | upheld | 4.970 RMS and 14.80 deg max reproduce with the base joint counted; the verdict is scoped to RMS and max error and the claim reports the other metrics beside it |
| C28 | weakened | passage and length-change numbers reproduce, but the headline "passes the tube bores" conflicts with the claim's own finding that the 12 mm sheaf does not pass four levels at R 96 and the flare is wider than the 14 mm bores |
| C29 | weakened | transmissibility of about 1 holds for taut tendons, but the human reference is fetch-summary and the urethane loss factor unsourced |
| C30 | weakened | frequencies reproduce, but zeta 0.005 to 0.007 comes from a recalled loss factor and the 4.02 Hz pitch mode sits 0.02 Hz from the step x2 harmonic |
| C31 | upheld | 857.8 g / 208 / 54 (L2), 895.2 g / 343 / 39 (L1), B 1540 g, K 1253 g reproduce |
| C32 | upheld | 12.6 and 6.9 deg of free-level side bend against the 8.92 deg p95 reproduce by hand (5.7 + 4.3 + 2.6) |
| C33 | upheld | an accurate list of the fetch-summary and unsourced inputs; it is itself a breach of the ticket's primary-source rule |
| C34 | weakened | counts and processes reproduce, but G1 is a hand-written pass and the ticket's tolerance-against-capability table (D6) is absent |
| C35 | weakened | G3 is a hand-written pass; L1's parts-off count and restring time are not computed |
| C36 | weakened | the rig decision rule depends on a stage 2 that needs a ring C39 says does not exist, and every pass number is [design] |
| C37 | upheld | accurately states that noise was not quantified; a qualitative table exists in `dynamics_tables.md` |
| C38 | upheld | accurately states that only catalogue rows are priced, all fetch-summary, and every bought row of L1 and L2 is unpriced |
| C39 | upheld | `ringfit.json` reproduces; the junction room of -0.2 to 0.1 mm and the bonded bound (0.0006 to 0.03 of target) show the no-ring result is geometric there; the E_c = E0 basis matters only at the lumbar levels |

Round totals: round 1, 33 claims: 13 upheld, 14 weakened, 0 refuted, 6 untested. Round 2, 39 claims: 17, 19, 0, 3. Round 3: 17, 20, 0, 2. `fy agents verdicts` after round 3: stop and report (cap).

Round 3 findings not answered in the package (the cap was reached):

- The Cardan with T12/L1 is rated on the package's own basis with the 22.1 mm joint (1.07 to 1.14); it fails only on canal clearance. The spec's "no sourced joint is rated" is wrong for that joint.
- The recommended single joint at T9/10 was not put through the cable gate. By Athena's arithmetic the front group's factor is 4.10 there (bar 4.0). The 37.6 N m drive torque at L2's carried preload is a hand scaling.
- L2's headline numbers (C13, C14) assume the ring C39 says cannot be built.
- "Base yaw worst of ten" depends on counting the base joint against zero. On total range and the walking gap base yaw beats every single joint.
- C28's headline says the sheaf passes; its body says a 12 mm sheaf does not pass four levels at a 96 mm bend radius.

## Questions for Joe

1. Hold the Hephaestus model until a stiffness element fits? Recommended: yes.
2. Reword the preload rule from "no tendon slack inside the reversal bound" to "no lost motion at reversal"? Recommended: yes.
3. Run the signed gait prompt on the PC? Recommended: yes.
4. Twist for V1: one joint at T9/10 (most humanlike buildable) or base yaw (full range, least humanlike)? Recommended: T9/10, provisionally.
5. Can a session on the PC read the primary sources in `data/literature`? Recommended: yes, before round 3.

## Models, rounds, clock

Clock rebuilt from commit times (UTC, 2026-12-14).

| Phase | From | To | Minutes | Who |
|---|---|---|---|---|
| P1 explore and proposal | 02:29 | 02:36 | 7 | Fable |
| P2 execute | 02:36 | 05:37 | 181 | Fable plus 10 Opus agents in 3 batches |
| P3 referee, 3 rounds | 05:37 | 07:07 | 90 | Sonnet (12, 19 and 18 min a round), 2 Opus fix agents, 2 Opus writers |
| P4 report, merge of main, tests, PR | 07:07 | 08:10 | about 60 | Fable |

P2 plus P3: 271 of 360 minutes. `fy test` on the pre-merge tree: 221 files, 3869 passed, 72 skipped, 5 xfailed, 6438.6 s on 2 workers; the shared records adopted 0 files. After merging main at e591e85: 91 files run, 131 reused, 1810 passed, 0 failed, 1737.3 s. `fy state` with the report and memo in place: 6 files run, 216 reused, 116 passed, 28.0 s.

Process notes. Scripts in place of hand estimates held: every hand number I put in the proposal that a script later touched was wrong. The referee found a real error in each round, and the round 2 one (twist ranking) changed a recommendation. Drafting the spec in parallel with round 1 cost a rewrite when the ring check landed; the ring check should have been in P2. Sourcing failed for a second run in a row and needs the PC.
