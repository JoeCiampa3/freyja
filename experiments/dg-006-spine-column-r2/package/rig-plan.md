# dg-006 rig plan: one level, L2 against L1

Purpose. This is the cheapest bench rig that settles the lead column, L2, against its runner-up, L1, using Joe's tools and bought parts (ticket part E). It tests one level, L4/5, because L4/5 has the largest forward range of any level (12.7 deg forward, 2.0 deg back, 4.3 deg each side; `twist.json` `ranges_deg`). Every pass number below is either a scripted value or tagged `[design]`; where no single-level prediction exists the table says "measure, no prediction".

The rig does not assume the ring. L2's urethane ring has no design that fits (C39: no listed urethane gives the level's stiffness inside its strain limit in the room at any level). So the rig's first question is **the pivot alone**: friction (T3), stick band (T3), creep of the cup measured as tie-force loss (T7), wear (T8) and noise (T11), with the centre tie and no stiffness element. Only after that does it test **a stiffness element candidate** (T2), and only once a candidate exists: a ring redesigned under a lever Joe pulls, springs or ties (`ringfit.json` `alternatives.c_springs_ties`), or elastic links between the posterior elements (not computed). No decision below rests on the ring as specified.

Terms. L2 is the in-house bored pivot: an aluminium dome on the upper end plate in a POM cup on the lower one, sphere radius r_p 12 mm, with a cast urethane ring around it that sets the level's share of the bend (C10, C14). L1 is a cast urethane disc keyed into aluminium end plates (C15). Both carry the squeeze through a 16 x 13 mm 6061 tube in each vertebra (C16). Standing squeeze is the sum of all tendon tensions standing upright. The share stiffness is the moment per degree the joint itself resists, which sets each level's share of a bend.

## 1. What to build

- One bench plate. On it, two printed vertebra stubs (L5 below, L4 above), each with its aluminium end plate and a tube stub. The upper stub carries a lever arm, 250 mm `[design]`, that takes a hanging weight or a luggage scale pull.
- The four tendon groups as short cables, matching the column's groups: back 2 x 4 mm, front 2 x 4 mm, one 4 mm each side (C19). Each runs from the upper stub through PTFE-lined tubes in the lower stub to a screw adjuster anchored to the bench plate. Free cable length about 150 mm `[design]`.
- A centre tie `[design]`: a threaded rod through the 13 mm tube bore with a disc-spring stack, which squeezes the joint with no tendon in the load path. The share-stiffness, friction and creep tests use it; the nod and reversal tests use the tendons.
- Angle by a dial indicator on the lever at 250 mm (0.1 deg there is 0.44 mm of travel), with a phone inclinometer as a cross-check. Force by hanging weights, a luggage scale, and an in-line crane scale on each tendon group.
- Two interchangeable joints between the same two stubs. (a) L2: the aluminium dome and the POM cup, first with no stiffness element; a stiffness element candidate is added only for T2. (b) L1: the keyed urethane disc cartridge, 80A, 20.5 mm thick, footprint scale 0.7, pockets 6 mm, keyed into its two aluminium plates (`leadcheck.json` `carried.D_keyed_core.levels` L4/5).

Rig squeeze, set by the tendons at each column's carried preload: L2 back 882, front 1300, side 300 N each, standing 2782 N (C14). L1 back 483, front 600, side 300 N each, standing 1683 N (C15). The disc strain check also runs L1 at 3696 N, the squeeze the disc column needs for G2 at the 85.8 N m bound (C8, C15).

Rig tendon stiffness. One 4 mm 7x19 cable over 343 mm is 1738 N/mm (`twist.py` constant, from column.json's group stiffness). Stiffness scales with one over the free length, so at the rig's 150 mm one cable is 1738 x 343.4 / 150 = 3980 N/mm, and a two-cable group 7960 N/mm (this file's arithmetic). The rig's tendons are therefore about 2.3 times stiffer than the column's, so nod measured on the rig is not the column's nod. The rig measures the joint, and the column model takes the joint's numbers.

### What each joint needs to be made

The mill. The DMC2 Mini is not yet qualified (`decisions/0022-dmc2-qualification-protocol.md`, tests T0 to T4). A rig is not a functional part, and its processes need no qualification (`decisions/0021-process-plan.md` D1). So rig parts may be cut on the mill now, but their accuracy is unverified until T0 to T4 pass. Every result from a mill-made rig part carries that caveat, and the confirming tests are repeated on parts made after qualification.

| Part | L2 | L1 | Needs the mill | Stand-in before the mill (flagged) |
|---|---|---|---|---|
| End plates, 3 mm 6061 | 2, with the cup pocket and the dome seat | 2, with the disc keys milled in | yes | flat bought aluminium bar, drilled on the drill press, for tests that do not need keys or pockets (disc strain, creep) |
| Dome, aluminium, r_p 12 mm, bored 14 mm | 1 | - | yes | a bought 24 mm steel ball (radius 12 mm). STAND-IN: steel on POM, not aluminium on POM, so its friction is indicative only |
| Cup, POM, r_p 12 mm, 3 mm under the spherical zone | 1 | - | yes, 4 mm ball mill | none that gives POM friction; a printed PETG cup checks only the geometry |
| Urethane ring or disc | ring, cast in a printed mould at room temperature, vacuum degassed | disc, cast the same way | no | - |
| Vertebra stubs | printed PETG | printed PETG | no | - |
| Tube stubs, 16 x 13 mm 6061 | bought, cut by hand | bought, cut by hand | no | - |

The crown is not in the rig. K is disproven under preload (C11): the rolling contact makes the tendon pair mismatch depend on pose, so it needs either a rigid loop that breaks its cables (factor 1.56 against 4.0) or a sprung take-up that is a 2.05 deg dead band. Testing it would also need 17-4 PH cut on the DMC2 in Condition A and aged to H900, 482 C for 1 h, in a controlled oven with a type K thermocouple. Joe's forge and IR pyrometer are not enough (review section 3, unrefereed). Joe noted the crown cannot be tested without cutting steel; the rig does not need it.

## 2. Bill of materials

Prices: no rig item has a sourced price in this package (C31, C33), so every row says so.

| Part | Made or bought | Process | Count | Indicative price |
|---|---|---|---|---|
| Bench plate | bought | stock plate, drilled | 1 | no price sourced |
| Vertebra stubs L4 (upper half) and L5 (lower half) | made | printed PETG | 2 | no price sourced |
| End plates, 3 mm 6061, L2 set | made | milled | 2 | no price sourced |
| End plates, 3 mm 6061, L1 keyed set | made | milled | 2 | no price sourced |
| Tube stub, 16 x 13 mm 6061 | bought | cut to length | 2 | no price sourced |
| Aluminium dome r_p 12 mm, bored 14 | made | milled | 1 | no price sourced |
| POM cup r_p 12 mm | made | milled | 1 | no price sourced |
| Steel ball, 24 mm (stand-in dome) | bought | - | 1 | no price sourced |
| Urethane resin, 80A class, for ring and disc | bought | cast at room temperature, degassed | 1 kit | no price sourced |
| Ring and disc moulds | made | printed PETG | 2 | no price sourced |
| Cable, 4 mm 7x19 stainless | bought | cut to length | 6 lengths | no price sourced |
| Swage studs (screw adjusters) and locknuts | bought | - | 6 each | no price sourced |
| Swaging of the cable ends | bought or a hand swager | - | 12 ends | no price sourced; the swaged ends' strength loss is quoted as about 10 % (materials.md W3) |
| PTFE tube liners | bought | cut to length | 12 | no price sourced |
| Centre tie: M12 threaded rod, nuts, disc-spring stack | bought | - | 1 set | no price sourced |
| Lever arm, 250 mm `[design]`, and weight hanger | made | cut aluminium bar | 1 | no price sourced |
| Free-decay mass, 2 kg `[design]` | bought | - | 1 | no price sourced |
| Luggage scale | bought | - | 1 | no price sourced; accuracy unsourced (materials.md section 6) |
| In-line crane scale, about 300 kg `[design]` | bought | - | 1 | no price sourced; accuracy unsourced |
| Dial indicator and magnetic base | Joe has one | - | 1 | - |
| Crank for cycling, driven by the drill press or a hand drill | made | printed or cut | 1 | no price sourced |

## 3. Measurements

Squeeze, unless a row says otherwise: L2 2782 N, L1 1683 N. Moments act at L4/5. M_walk is 76.8 N m, the walking p95 moment profile at L4/5 (`reversal.json` `modes."first_harmonic median".reversal.fe.p95.profile_nm`, eighth entry).

| Test | What is measured | How | Expected L2 at L4/5 | Expected L1 at L4/5 | Pass | What a fail means |
|---|---|---|---|---|---|---|
| T1 tension cross-check | each group's tension | pluck the free length and read the frequency, T = 4 mu L^2 f^2 (recalled, unsourced), mu 0.061 kg/m (20.95 g per 343.4 mm, `parts_tables.md`); compare with the in-line scale | 882 / 1300 / 300 / 300 N | 483 / 600 / 300 / 300 N | pluck and scale agree within 10 % `[design]` | the pluck method needs its own calibration curve before Joe strings the column with it |
| T2 share stiffness, stiffness element candidate (runs after T3, T7, T8 and T11, and only once a candidate exists; C39) | moment against angle over the full range, forward, back and side | centre tie at the standing squeeze, tendons off; weights on the lever in steps | the target the candidate must meet, not a ring prediction: forward 4.59, back 17.07, side 8.73 N m/deg; 58.56 N m at full forward (12.7 deg) (`leadcheck.json` `carried.B_custom_core.levels` L4/5); the ring as specified cannot give it (C39) | disc: forward 0.554, side 1.098 N m/deg; 7.07 N m at full forward (0.554 x 12.745, this file's arithmetic) | moment at full range within 20 % of expected `[design]` | the level's share of a bend drifts; the unloaded share bar (plus or minus 25 %) is at risk; recast the ring or disc |
| T3 pivot friction and stick band (L2 only; the pivot alone, no stiffness element) | friction moment, from the gap between the loading and unloading branches of a moment-angle sweep at equal angle (half the gap); friction coefficient backed out from it; stick band as the angle swept before the joint moves | centre tie at the standing squeeze, tendons off, no ring; weights on the lever in steps | friction 7.0 N m at mu 0.1, 13.9 N m at mu 0.2; stick band 1.5 to 3.0 deg. Scaled from 20.04 N m and 4.36 deg at 4010 N and mu 0.2 (`leadcheck_tables.md` section 5, r_p 12, L4/5), linear in squeeze, this file's arithmetic | no pivot | mu at or under 0.1 `[design]` | at mu 0.2 the friction is 0.34 of the ring's full-forward moment at 4010 N and the stick band reaches 4.36 deg (C10); the column's hysteresis is then 0.72 deg (C14). Try grease or a lined cup before dropping L2 |
| T4 nod under preload | rotation per N m with both pairs taut, then with the front pair slackened to zero; their ratio | tendons at the carried preload, adjusters locked (the shaft held); moment up to M_walk | absolute: measure, no prediction (column held stiffness 40.5 N m/deg is a 9-level figure, C14). Ratio one-slack over taut 0.17 to 0.20 (C6) | absolute: measure, no prediction (column 7.4 N m/deg, C15). Ratio 0.02 to 0.09 (C6) | L2 ratio at or above 0.15 `[design]`; L1 ratio recorded | an L2 ratio near the disc's 0.02 to 0.09 means the pivot is not acting as a fixed pivot: a slack tendon would then cost position, not only stiffness |
| T5 lost motion at reversal | dead band: rotation at zero moment with no restoring moment; hysteresis loop width at zero moment | load 0, +M_walk, -M_walk, +M_walk in 10 steps a side `[design]`, dial indicator at each step | dead band 0.000 deg (column, C6); loop width: measure, no single-level prediction (column 0.72 to 0.94 deg, C14) | dead band: measure, no single-level prediction (column 0.37 deg sealed, frictionless, C15); loop width: measure (column 0.28 to 1.01 deg) | dead band under 0.1 deg `[design]`; loop width recorded against T3 | a dead band on L2 means play in the dome and cup or the anchors: Joe's "lose control for a few degrees" returns |
| T6 damping by free decay | damping ratio from the decay of a released swing | 2 kg `[design]` at the lever's end, tendons at the carried preload; pull aside 1 deg and release; record the indicator or the phone at 100 Hz or better | about 0.005 before pivot friction (C30); with friction the decay is linear, not exponential: the Coulomb equivalent at 1 deg is 0.011 to 0.047 (`dynamics_tables.md`, B rows) | 0.006 to 0.007 (C30) | damping ratio at or above 0.005 `[design]`; for L2, the friction from the decay within 20 % of T3's `[design]` | lower damping than modelled means C30's walking wobble (1.17 deg on L2, 14.6 on L1, unsealed) is understated |
| T7 cup creep (L2 only) | stub-to-stub height and tie force at 24 h and 7 days | centre tie at 2782 N, room temperature; indicator on the stubs, crane scale or calibrated disc springs on the tie | POM creep unsourced: measure, no prediction. Column: 1658 N lost per 1 % of cup creep, 614 N per 0.1 mm of shortening (C18) | no cup | preload loss under 10 % `[design]` at 7 days. In the column 10 % of 2782 N is 278 N, which is 0.17 % cup creep, 0.005 mm on a 3 mm cup (this file's arithmetic): too small for one cup on an indicator, so the tie force is the measure | the preload falls with time: G2 and the nod bars drift; the cup needs a stiffer seat or a scheduled re-tension |
| T8 wear and fretting | surface of dome and cup; friction before and after | 10^4 full-range cycles, 12.7 deg forward to 2.0 deg back, at the standing squeeze, by a drill-driven crank | not computed: no wear rate is sourced (C10) | disc and keys: not computed | no visible scoring; friction change under 20 % `[design]` | the pivot wears faster than the column's service life; L2's grease and service rows change |
| T9 preload retention, both joints | tendon tension at 24 h and 7 days | tendons at the carried preload, adjusters locked; T1's method | measure, no prediction (POM creep unsourced) | disc compression set 415 to 581 N, 25 to 34 % of the preload, as an upper bound (C18; 80A 30 %, Gallagher D395 B) | loss under 10 % `[design]` | as T7; for L1 the compression set bound would be confirmed, and L1 needs a re-tension schedule |
| T11 noise (L2 pivot alone, then L1) | sound at the joint during T8's cycling and during T5's reversals: stick-slip squeak, ticks at reversal, knocks | phone or microphone 0.3 m `[design]` from the joint; record during cycling at 1 cycle per second and during the reversal steps; compare with the bench background | measure, no prediction (C37: noise not assessed) | measure, no prediction | no audible stick-slip squeak and no tick at reversal over the background `[design]` | the pivot's stick-slip or the anchors are audible: lined cup or grease, as for T3 |
| T10 disc strain at the squeeze L1 needs (L1 only) | squash and strain under 3696 N | centre tie at 3696 N, between flat plates; indicator across the disc | no disc | at 1683 N: 2.39 mm squash, strain 0.116 (`leadcheck.json` `carried.D_keyed_core.disc_checks` L4/5). At 3696 N: not computed for L4/5; the column's worst level runs 1.84 times its static limit (C8) | static strain at or under 0.15 (80A static limit, materials.md U1), i.e. squash at or under 3.08 mm on 20.5 mm | confirms C8: the disc column cannot carry G2 at the 85.8 N m bound |

## 4. Decision rule `[design]`

- Stage 1, the pivot alone. L2's pivot is confirmed when all of these hold, with no stiffness element in the joint: friction coefficient at or under 0.1 (T3), dead band under 0.1 deg (T5), one-slack to taut ratio at or above 0.15 (T4), tie-force loss under 10 % at 7 days (T7) and preload loss under 10 % (T9), no scoring and a friction change under 20 % after 10^4 cycles (T8), and no audible squeak or tick (T11). All these bars are `[design]`. A confirmed pivot does not make L2 buildable: it still has no stiffness element (C39).
- Stage 2, a stiffness element candidate. Run T2 on the candidate Joe's lever choice produces (section 17 of the spec, item 3). L2 as a column is confirmed only when the pivot passes stage 1 and a candidate meets the level's share stiffness within 20 % `[design]` in T2 inside the room. The spec then goes to Hephaestus with the measured friction, creep and element stiffness in place of the unsourced values.
- L2 is held, not dropped, when its friction sits between 0.1 and 0.2. Grease the cup or try a lined cup, and rerun `leadcheck.py` at the measured value. At 0.2 the column model already gives 0.72 deg of hysteresis (C14).
- The lead goes back to L1 when L2 fails on wear (T8) or creep (T7, T9 over 10 %) and L1 passes the disc strain check (T10 at or under 0.15) and its own retention (T9 under 10 %). Even then L1 at the 85.8 N m sizing still misses the unsealed walking nod bar: 2.39 deg against 1.0 (C15). Joe would have to accept walking with the lock sealed, where L1 nods 0.82 deg.
- Both go back when L2 fails on wear or creep and L1 fails T10. Daedalus then names the least-bad route and the lever in `docs/levers.md` that would rescue it (ticket, Disproven), and pulls none.

## 5. Order of work

1. Before the mill. Print the stubs, the moulds and the crank. Buy the cables, adjusters, liners, tube, centre tie, scales and the 24 mm ball. Build the bench plate and the anchors. Run T1, the tension cross-check, first: every later test depends on knowing the tension.
2. Still before the mill. Cast the L1 disc and run T10, the disc strain check, between flat bought plates. Start T9's 7-day retention clock on the disc with the centre tie. T10 alone can end L1's case for the 85.8 N m bound.
3. On the mill, as rig parts (allowed before qualification, accuracy unverified). Cut the POM cup and run T3, friction and stick band, first with the bought steel ball as a STAND-IN dome. A steel ball reading near 0.2 is a warning, not a verdict, because the real dome is aluminium. Then cut the aluminium dome and the four end plates and run T3, T4, T5 and T6 on the pivot alone (no ring), and T4, T5 and T6 on L1.
4. Long tests on the pivot alone. T7, cup creep as tie-force loss, for 7 days. T8, 10^4 cycles, which takes about 3 hours at 1 cycle per second (this file's arithmetic), with T11, noise, recorded during it. T9 on L2.
5. Stiffness element candidate. Only after stage 1 and once Joe has chosen how the per-level stiffness is to be made (spec section 17, item 3): build the candidate and run T2.
6. After the DMC2 passes T0 to T4 (adr-0022). Remake the dome, cup and plates and repeat T3, T7 and T8 as the confirming set before metal or money is committed to nine levels.
