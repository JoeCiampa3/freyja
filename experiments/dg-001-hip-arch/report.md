# dg-001-hip-arch: report (P4)

Ticket `docs/briefs/daedalus/dg-001-hip-arch.md`. Claims `package/claims.md`. The product for Joe is the proposed record `decisions/0010-hip-actuation-architecture.md` and memo 101 on the branch `claude/project-thread-tvkasd` (a pull request to main that carries no experiment code).

## Decision summary

- **Recommended hip.** Three motors a side: two AKE90-8, each on its own cable stage of about 3:1, on two axes through the hip joint centre that are turned about 25 degrees from the model's flexion and adduction axes; a smaller rotation motor on the thigh's long axis. One main motor in the pelvis above the joint, one on the link below it.
- **It is open, not passed.** Under adr-0009's frozen rule the pair is at 1.12 to 1.29 on the envelope row against the vendor's chart (1.12 at the bare optimum on A_filtered; 1.29 on the dataset's own flexion with a 10 % speed margin). Every other row closes (recurring peak 0.86, thermal 0.23).
- **By the ticket as written no approach is promising.** The ticket's fit gate asks the hip to clear the spine modules reserved in the pelvis on main, and one of them sits on the hip joint (its bottom face is 0.31 mm above the joint centre). The recommended layout is 10 mm short against it. With that reservation removed, the ticket's letter reads 0.957 on load (the line through the catalog's two table points), 9.2 mm of skin margin and conditioning 0.63; I report the load as open all the same, because the vendor's chart is the better boundary and the dataset's flexion is the repo's stated sagittal basis.
- **The single change that closes it:** a repeatable torque of 62 to 71 N m for the AKE90-8 (55 continuous, 170 peak). A vendor statement or a bench test.
- **The earlier AKH70 concept is out.** AKH70-48: too slow at any ratio. AKH70-16: 3.9 with one an axis, 2.0 with two an axis.
- **Fit.** The motor cans fit by 4.1 mm with no spine module in the pelvis. Any spine module in the pelvis takes the pelvis motor's place. No transmission element, structure, driver or wiring was placed.
- **The fallback (a third main motor) passes the load as rated and is 4.4 mm short on fit.**
- **A second route, not a candidate.** A frameless motor kit with a gearbox of our own: accepted record adr-0046 lets a frameless kit repeat its peak torque, and on that rule the motor's checks pass with room (0.48 to 0.67 for four kits). Each needs a 23:1 to 87:1 gear stage, and the catalog holds no reducer of the hip's torque class, so neither load nor fit is scored for it.
- **What would change it:** the vendor holding `T_rep` at 55 N m; a real boundary more than about 10 % slower than the chart image; a faster or harder task than walking at 1.6 m/s; pelvis structure not passing around two flat cans.

## Results, ranked

Largest utilization of the two main axes, frozen rule (`T_rep = T_cont`), A_filtered. "Margin" is the speed margin of `claims.md`. The Fit column is with no spine module in the pelvis (motor cans and a 45 mm joint sphere only); by the ticket's F as written, with main's reservation in place, every row fails.

| Rank | Layout | Chart (bare / margin) | Two-point (bare / margin) | Fit | Ticket verdict |
|---|---|---|---|---|---|
| 1 | A5: two AKE90-8, cable stages, axes turned 27 degrees | 1.123 / 1.235 | 0.957 / 1.026 | +4.06 mm, `m_F` 9.16 (reservation removed); -10.4 mm, `m_F` 0.7 as the ticket writes F | open |
| 2 | A3: three AKE90-8 (two on axis 1), best turn | 0.921 / 1.002 | 0.796 / 0.857 | -4.37 mm, `m_F` 1.16 | open (fit) |
| 3 | A4: two AKE90-8, any 2 x 2 coupling | 1.124 | not run | as A5 or worse | open; no gain over A5 |
| 4 | A2: two AKE90-8 on the model's axes | 1.434 / 1.525 | 1.283 / 1.323 | pelvis and carrier -0.19 mm | open |
| 5 | four AKE90-8 (two an axis, turned) | 0.592 / 0.640 | 0.522 / 0.548 | two cans in the pelvis half -1.82 mm | open (fit) |
| 6 | AK10-9 V3, one an axis, turned | 2.386 / 2.637 | 1.875 / 2.047 | not packed | open by the letter; far |
| 7 | AKH70-16, one an axis, turned | not charted | 3.894 / 4.306 | not packed | open by the letter; far |
| 8 | A1: any unit direct on the hinge | - | recurring peak 2.15 / 2.38 | - | disproven |

On the dataset's own flexion moment (`dataset_direct_fe`) rank 1 reads 1.231 / 1.290 (chart) and 1.079 / 1.086 (two-point) at 27 degrees, and the worse of the two bases is least at 25 degrees: 1.215 / 1.271 (chart), 1.067 / 1.070 (two-point).

## What failed, and why

- **Direct drive (A1).** The hip's recurring peak (71 to 87 N m at the hinge, times 1.5) is above every fast-enough unit's continuous rating.
- **The AKH70 family.** The AKH70-48's 48:1 stage makes it too slow; the AKH70-16's 26 N m continuous is a quarter of what the envelope row asks through any ratio that keeps the speed.
- **The model's own axes (A2).** Flexion carries the largest strides and adduction idles; nothing shares.
- **A differential and every other coupling of two units (A4).** The turned, uncoupled pair is already at the two-unit floor (1.123 against the best coupling's 1.124).
- **The 3 x 3 bound (A6).** One seed reached 0.79 and the other 1.08. It was not converged, no mechanism was attached to it, and it was dropped.
- **Both main units in the pelvis.** 7.7 mm short over the hip's range.
- **My first four hours of numbers.** Scored on the two-point line (before I found the charts), at a knife-edge optimum (before the speed margin), on A_filtered only (before the dataset's flexion). Each correction moved the headline: 0.966, 1.175, 1.123 / 1.235, 1.23 / 1.29.

## What looks promising, and the next check for each

- **A5 as recommended.** Next check: the AKE90-8's 48 V torque-speed data and repeatable torque from the vendor, then one unit on a bench.
- **A5 with both main units on the link below the joint.** Fits by 2.4 mm with no pelvis volume, at 1.145 instead of 1.123. Next check: only if a spine module stays in the pelvis.
- **Model axes with unit 2's cable routed past axis 1 (both units pelvis-fixed), 1.131.** Load-equal to the turn without turning the axes; does not fit today (two cans in the pelvis). Next check: only if the pelvis gains about 8 mm.
- **A3, the third motor.** Next check: a finer pack search, or a smaller joint sphere (35 mm gains about 2 mm on the two-unit pack).
- **A frameless kit with a gear stage of our own (claim C24).** The motor's rows close under adr-0046 (RI115-PH 0.48 | 0.50, RO100 lite 0.52 | 0.55, RI85-PH 0.63 | 0.67; turn 25 degrees, two stages, with margin, A_filtered | the dataset's flexion). Next check: a reducer entry in `catalog/reducers` with a published repeated-peak torque for 111 to 203 N m at the axis (or a third of that ahead of a 3:1 cable stage), then its rows, mass and a pack. Reflected rotor inertia would be 0.2 to 1.2 kg m^2 against the AKE90-8 pair's 0.16 and 0.29.

## Cost of each negotiable crossed

- **The actuator family (AKH70 to AKE90-8).** Gains: the only catalog unit within reach (1.12 against 3.9 and 5.1). Gives up: the integrated driver and two encoders (the AKE90-8 has neither; two drivers and at least two encoders a hip are new parts, not placed); a wider can (107.5 against 90 mm) that is half as long (43.5 against 80.5 mm). Mass 1.40 against 1.396 kg (AKH70-48). Price 484 against 699 USD a unit before drivers. What the AKH70 lacked: speed (AKH70-48) or torque (AKH70-16).
- **An external ratio.** Gains: without one nothing passes the recurring-peak row. Gives up: two cable stages a hip at 2.5 to 3.0 kN (45 mm joint pulley), their efficiency (0.95 assumed; 0.90 costs 5 %), preload, and volume that was not placed.
- **Where the rotation axis sits.** Unchanged from the model: the thigh's long axis, below the two main axes. The turn makes it travel 151 degrees instead of 89.
- **The sagittal basis.** Both run. A_filtered is the ticket's and the headline; the dataset's own flexion moves the best turn from 27 to 10 degrees and the pair at 27 degrees from 1.12 to 1.23 (chart).
- **The trunk mode.** The export used counter-rotation; the hip rows do not depend on it.
- **Not crossed: `T_rep`.** Every verdict is at `T_rep = T_cont`. The peak-rating what-ifs (0.40 to 0.66) are reported and decide nothing.

## Reported, never gating

- Mass: main units 2.8 kg a hip, rotation unit 0.94 to 1.40 kg; 1.4 kg of it in the pelvis, the rest on the thigh side of the joint (model thigh 9.49 kg).
- Copper loss while walking at 1.6 m/s: 3.5 W a main unit, 0.2 W the rotation unit (chart ratios).
- Rotor inertia at the mechanism's axes: 0.16 and 0.29 kg m^2 (chart ratios; the gear's inertia is not published).
- Backdrive torque: not available; the entry cites no friction.
- Count a hip: 3 actuators, 3 cable stages; bearings not designed.
- Walking at 0.5 m/s (the acceptance speed) alone: 0.43 (chart, bare), 0.81 at the margin design's ratios.

## Athena's final verdict table

Round 4 of 4 (`reviews/review-4.md`), unedited. 12 upheld, 3 weakened, 9 untested, none refuted. No claim was refuted in any round.

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | reran `demand`: all 17 per-speed statistics equal the claim and the stored file; 31 tests pass including the 18-value record check |
| C2 | untested | the package concedes the evidence files are absent; only a code argument (root_ref = hip_midpoint) which I read but did not run |
| C3 | upheld | reran `direct`: AKE90-8 2.1488 / 2.3831 recurring peak; AKH70-48 1.82 / 1.88 with speed row 1.69 |
| C4 | untested | 15 minute sweep not rerun; stored values consistent with summary, and the AKE90-8 turned-scan model-axes numbers (1.283 / 0.823 / 0.465) match |
| C5 | weakened | chart numbers read off the image match, but "slower than the line" is false at the rated point (about 132 against 120 rpm) and the AKE90-8 axis calibration lacks the printed-rated-point check |
| C6 | untested | 25 minute candidate search not rerun; only the one-per-hinge 1.283 / 1.434 matches reruns of the scan values |
| C7 | upheld | chain tests pass; my K recomputation uses `chain.solve` and gives the identity at zero turn |
| C8 | upheld | reran `final` for both boundaries: byte-identical, 0.957 / 0.951 and 1.123 / 1.117 at -27, speed fractions 0.973 / 0.985 / 0.996 |
| C9 | upheld | independent recomputation of the singular floor in both directions: 0.633 at -27, 0.581, 0.490, 0.535, 1.0 |
| C10 | upheld | `final --boundary chart` identical: rows 1.123 / 0.858 / 0.242 / 0.743 / 0.230 and strides outside 0.0135 |
| C11 | upheld | `final` reruns identical for margin points 1.026 and 1.235 and every sensitivity row; the margin is a [design] choice and is labelled |
| C12 | untested | `needed` searches not rerun |
| C13 | untested | 30 minute coupling search not rerun |
| C14 | upheld | chart holdout rerun byte-identical (two-point not rerun); wording about AB14 / AB15 matches the stored file |
| C15 | untested | the menu numbers match the `final` rerun (0.912 at 6.70, 0.528 at 3.55), but the rotation pack at +3.11 mm was not rerun |
| C16 | upheld | reported figures (2.8 kg, 113.9 / 135.7 N m, 3.5 W, inertia 0.16 / 0.29) match the `final` rerun's `reported` block |
| C17 | untested | `needed --basis dataset_direct_fe` not rerun |
| C18 | upheld | the 11 fit tests pass; stored placements re-verify to within 0.001 mm |
| C19 | upheld | reservation geometry recomputed by hand: bottom face 0.31 mm above the HJC, HJC under the footprint at 29.3 mm radial distance; sphere overlaps match the stored values |
| C20 | weakened | A5 pack re-verifies at +4.056 mm and `m_F` 9.156, but "fits" covers cans and a [design] 45 mm sphere only, with no ratio stage placed, and flips at 55 mm |
| C21 | weakened | r0047 and base packs re-verify at -10.413 / -9.960 and `m_F` 0.718 / -0.801, but the package itself calls the trunk-arrangement values unconverged and non-monotone |
| C22 | untested | the three-unit packs (25000 evaluations) and the 35 / 55 mm sphere packs were not rerun |
| C23 | upheld | the reservation geometry checks and the verdict follows the ticket's F; the A5 reading with the reservation removed is labelled as the proposal's choice and L is reported open |
| C24 | untested | the 25 minute frameless run was not rerun; the claim is correctly scoped as a route with the gear stage unscored |

Rounds before it: round 1, 13 upheld, 7 weakened, 3 untested; round 2, 14, 1, 8; round 3, 10, 8, 5. "Untested" in a round means the referee did not rerun that claim's script in that round. Three claims rest on my runs alone at the end: C13 (couplings; never rerun by a referee), C24 (frameless kits; new in the last round and not rerun) and C2 (the adr-0047 what-if; its files are not in the repo). C5 was reworded after the last round as the review asked (the chart is slower than the table line only below about 43 N m), and no referee has read the new wording.

What the referee corrected over the four rounds: (1) I called A5 "promising by the ticket as written" while the ticket's F includes the reservation; (2) "no hip layout clears the reservation" was stronger than a search can show, and became a geometric fact plus best-found values; (3) the rotation unit's ratio stage is not placed; (4) the frameless kits were pruned without checking adr-0046; (5) C5's wording. Her standing reservations: F here is motor cans and a [design] joint sphere and not the ticket's F; the conditioning margin is thin (0.63 at 27 degrees, 0.49 at 35); the ticket and the `## Joe` block were written by me and are not Joe's approval.

## Questions for Joe

1. Accept record 0010 as conditional on the motor question?
2. Ask CubeMars for the AKE90-8's 48 V torque-speed data and repeatable torque, and bench one unit?
3. Spine modules out of the pelvis (record 0041 as proposed)?
4. Leave the turn at 25 degrees until the sagittal basis is settled?
5. A builder's brief to bring `hiparch/chain.py` and the chart reader into the main tools?

## Run

- Models: Daedalus on Fable, Athena on Sonnet (a subagent started through `fy agents package`).
- Rounds: 4 of a cap of 4; `fy agents verdicts` stopped on the cap, not on stable verdicts (each round reran a different subset, so the table kept changing between upheld and untested).
- Wall clock: P1 85 min, P2 360 min, P3 about 200 min (P2 and P3 together 560 of a 720 minute budget), plus about 3 h lost to a stalled turn. Turns: about 490 (60, 300, 130; counted roughly).
- Deviations: the ticket was written by Daedalus (no planning thread); the J-gates were answered by Daedalus under Joe's standing instruction of 2026-12-09; the session's machine restarted three times and one turn stalled for three hours.
