# dg-001-hip-arch: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-001-hip-arch.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

Numbers in this file are P1's: `package/results/demand.json` and `catalog_sweep.json` (commit of this file), and the probe `fit_probe.json`.

## What P1 found before any approach was scored

1. **The demand (both limbs pooled, method A_filtered, `results/demand.json`).** Per-stride peak torque, 95th percentile / largest, N m: flexion 70.7 / 138.7 at 1.4 m/s and
   78.3 / 125.4 at 1.6; adduction 87.0 / 122.6 and 86.9 / 115.3; rotation 23.5 / 57.0 and 26.6 / 43.8. RMS 21 to 25, 34, 6 N m. Peak speed, 95th percentile / largest, rad/s:
   flexion 4.6 / 6.2, adduction 2.5 / 4.5, rotation 2.9 / 4.9.
2. **The envelope row governs every unit on every hinge** (`catalog_sweep.json`, binding row of all 25 housed geared units): adr-0009 D4 puts every sample of every stride, times
   1.5, inside the torque-speed boundary with torque no higher than T_rep. The largest stride sets it (flexion 138.7 x 1.5 = 208 N m at the hinge), not the 95th percentile.
3. **No single catalog unit carries hip flexion under the frozen T_rep = T_cont**, at any external ratio from 0.25 to 16: the best is the AKE90-8 at 3.08:1, u = 1.30. The AKH70-48
   and AKH70-16 the dispatch names are at 5.26 and 4.85 (the AKH70-48's no-load speed, 3.67 rad/s, is below the hip's 4.6 to 6.2 rad/s before any factor). One AKE90-8 carries
   adduction (0.83) and one AK10-9 V3 carries rotation (0.90).
4. **The spine modules as reserved today sit on the hip joint.** Module 2 (and 3 on the left) is a 90 mm cylinder whose bottom face is 0.3 mm above the hip plane and whose axis is
   29 mm ahead of the hip joint centre (43 mm after adr-0047). A 45 mm joint sphere overlaps it by 49 mm (`fit_probe.json`). Verdict F as written (clear of the reservations) cannot be met
   by any layout with joint hardware above the hip plane, so F is reported twice: as written, and with the modules removed (the single change that would move it).

## Approaches

Every approach is a coupling (how the actuators reach flexion-extension and ab-adduction) with the rotation actuator on its own hinge, distal, on the thigh's long axis: that is where
the model has the rotation hinge (the third of three serial hinges through the hip joint centre), so a unit on the thigh axis below the joint drives it without a transmission.
Each coupling is scored for L with its best catalog pairing and ratio, and for F in three placement classes of its two (or more) main units: both in the pelvis (PP), one in the pelvis
and one in the thigh (PT), both in the thigh (TT).

### A1. Serial, on-axis, direct (the reference)
One unit on each hinge axis, no external ratio: the usual humanoid hip and hip-packing family B. Expected: L fails on speed or torque for every catalog unit (finding 3: a direct
drive is the ratio 1 point of the sweep); F fails as in hip-packing memo 3 (three cans through one point). Kept because it is the incumbent, not because it is likely.
Kill: L `u` > 1.5 on the recurring-peak or thermal row for the best unit; F `m_F` < 0. Cost: minutes.

### A2. Serial through cable stages (one unit per hinge, each its own ratio)
Each main hinge has a pulley at the joint and a remote unit on a capstan, ratio free. Expected: L is finding 3 (flexion 1.30 with the best unit, adduction 0.83): open under the
frozen rule, passing under a bench T_rep. F depends on where two AKE90-8 cans (107.5 x 43.5 mm) fit. The adduction axis moves with flexion, so its unit either rides on the thigh (PT) or its
cable crosses the flexion axis and couples (then it is A4 with a known matrix).
Kill: as the ticket. Cost: the sweep (done) and the pack searches (about 1 h of CPU).

### A3. Serial through cable stages, flexion doubled (2 + 1 + 1 units)
Two equal units share flexion on one port (equal shares, the load-sharing rule adr-0035 D2 asks for), one on adduction. Expected: L passes under the frozen rule with AKE90-8
(0.68 and 0.83); it is the lightest frozen-rule serial answer, 4.2 kg of main units a hip. F: three 107.5 mm cans a side.
Kill: as the ticket. Cost: as A2.

### A4. Cable differential (two equal units share flexion and adduction)
Two pelvis-fixed units drive two input pulleys on the flexion axis; both the same way is flexion, opposite is adduction (rows n [1, +k, 0] and n [1, -k, 0]). On the model's own axes
the constant Jacobian is exact. Expected: each unit sees (flexion +- adduction / k) / 2n, and the two peaks are not simultaneous (the sum of the separate 95th percentiles is 165 N m,
the 95th percentile of the simultaneous sum 132), so two units may do what serial needs three for. Whether two AKE90-8 close the envelope row is what the search will say.
Kill: as the ticket; K floor (sigma = sqrt(2 / (1 + k^2)) for k >= 1, so k <= 2.65 keeps 0.5). Cost: 12 seeded searches a unit (running).

### A5. Two units on rotated axes (Joe's earlier 45/45 concept and its generalisation)
Two units on orthogonal axes in the flexion-adduction plane turned by an angle from the model's, direct (hip-packing family A, AKH70-48) or through cable stages. Expected: at 45 degrees it is A4
with k = 1 and one unit carried on the moving link; direct with AKH70-48 it fails on speed (finding 3). The constant Jacobian is first order for a turned first axis; a candidate that
survives gets the pose-dependent map.
Kill: as the ticket. Cost: with A4's searches.

### A6. Full coupling (three units share all three hinges)
Any invertible 3 x 3 map: the bound on every three-actuator hip. It is not a mechanism; it says how much a cleverer coupling than A4 could still gain. Expected: below A4 by the rotation
unit's idle capacity. If it is not clearly better than A4 it is closed as "nothing to gain".
Kill: no mechanism is proposed unless the bound beats A4's u_L by more than 20 percent [design: the size of gain worth a parallel mechanism]. Cost: with A4's searches.

## Pruned in P1

- **Frameless kits with a gearbox of our own** (the catalog's 22 RI and RO entries, the Parker kits). No output rating exists to score: adr-0009 D2d makes it a chain of rated
  elements and the gear stage has no catalog entry. The largest, RI115 (5.5 N m continuous at 150 rad/s rated, 0.8 kW), would need about 25:1 for flexion. Not scoreable here;
  noted in `ideas.md`.
- **Linear actuators or screw struts between pelvis and thigh.** No catalog entry, so no rows.
- **Rotation actuator in the pelvis, proximal (vertical axis above the joint).** It changes the model's hinge order (the ticket freezes the hip as the model has it), and the
  volume above the joint is the spine module's (finding 4).
- **Every unit whose best single-hinge utilization is above 2 even ganged in pairs and under T_rep = T_pk** (`catalog_sweep.json`): the AK40, AK45, AKE40, AKE50, AKE60 sizes
  (flexion 2.7 to 7.5 at two units and T_pk). They stay in the sweep's table and are not searched in coupled families.
- **Belt or gear stages instead of cable.** The ratio is what the scorer sees, not the element; the element is record 0012's. The cable's 0.95 stands in for all of them.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

**Answered by Daedalus, not by Joe** (Joe's standing instruction of 2026-12-09 01:27Z, relayed by the coordinator: Daedalus and the coordinator decide the in-run gates and Joe
reviews the final product; no card was posted). All six approaches: `approve`. Order: A4, A2, A3, A1, A5, A6. Reasons: A4 is the only one with a mechanism argument for doing the
main axes with two units under the frozen rule; A2 and A3 are finding 3 made into layouts and cost nothing more; A1 and A5 are the incumbents and must be scored to be rejected on
numbers; A6 is a bound that rides on A4's searches. Modify (mine): F is run with and without the spine modules for every approach (finding 4), and the with-modules runs leave the
joint sphere out of the reserved term so that they say something about the cans.
