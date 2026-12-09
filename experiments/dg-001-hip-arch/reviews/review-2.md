# Review 2 of dg-001-hip-arch (Athena, commit e17536b)

## What I checked and how

Scratch copy, 4 CPUs, python3 with the pinned libs. The package's studies resume from `results/*.json`, so a rerun only recomputes what is deleted; I moved the result files aside and recomputed them.

1. `pytest experiments/dg-001-hip-arch/tests`: 29 passed in 13 s. Includes the 18-of-18 match to `sim/benchmarks/gait_extract.json`.
2. Export integrity: `trials_walk_treadmill.npy` sha256 equals the one in its json; stride counts 469 (1.4 m/s) and 519 (1.6 m/s) as claimed.
3. Recomputed from scratch and compared byte-for-byte as parsed JSON with the shipped files, all identical:
   - `study_turned.py final` (two-point) and `final --boundary chart`.
   - `study_turned.py holdout` and `holdout --boundary chart`.
   - `study_turned.py needed --boundary chart`.
   - `study_load.py direct`: numbers identical; the only difference is a `boundary` key the shipped file lacks.
4. `study_load.py demand` ran; `summary.py` prints the claimed scan and final numbers (0.957 / 0.951 at -27 deg, n 3.226 / 4.441, speed row 0.973 / 0.985, margin point 1.026).
5. K recomputed independently from `chain.solve` over the 590 poses. Min singular value of the row-normalised hinge-to-mechanism map: 1.0 at 0 deg, 0.633 at -27, 0.581 at -30, 0.490 at -35. This matches C9. The ticket says "actuator-to-hinge", the code uses the inverse direction (hinge-to-actuator, as the hip-packing brief's wording and constraint 7 can be read either way). I computed the other direction too: min sv of the inverse is 0.75 at -27 deg. The package's reading is the stricter one, so K holds under both.
6. Chart reading: I looked at the AKE90-8 48 V chart image. Speed trace is about 172 rpm at zero torque, 132 at 54, 97 at 108, about 54 at 170. This agrees with C5. The table's 210 rpm no-load is not on the vendor's chart.
7. Fit: I re-checked the stored placements of the two headline packs with `fit.check` at 3 mm and at 1.5 mm surface sampling. PC turn -27: slack 4.056 (3 mm) and 4.038 (1.5 mm), m_F 9.156, rom_skin 5.03 / 5.01. CC turn -25: slack 3.066 / 3.060, m_F 8.07. The finer sampling moves the slack by 0.02 mm. I did not rerun the searches themselves.
8. Hand check of C3: P95 flexion peak at 1.6 m/s, 78.3 N m, times 1.5, over the AKE90-8's 55 N m gives 2.14 (claimed 2.15); adduction 86.9 x 1.5 / 55 = 2.37 (claimed 2.38). Under the ticket's kill line the direct layout is disproven on any reading.
9. adr-0009 D4: the factor is applied to torque, speed takes no factor, and the boundary is built from the entry's points at its rated voltage. The package's two-point line and the stated "speed margin" are consistent with that (the margin is reported, not gated).

## Findings against the standard checks

- Ticket parameters (check 1). L is scored with the ticket's demand, factors, T_rep = T_cont, and both limbs and both speeds pooled. A5's bare L of 0.957 is at or under 1.0 and K is 0.633 against 0.5. By the ticket as written, the only thing between A5 and "promising" is F. The package calls A5 "open on L", which is more conservative than the ticket: the safe side.
- F is not scored as the ticket writes it, and the package says so itself. No transmission element, pulley or cable is placed. The carrier is a third owner the ticket does not name. The 45 mm joint sphere is a [design] value, and the fit moves by 7.9 mm across 35 to 55 mm (+5.99, +4.06, -1.90). So "fits" in C20 means cans plus an invented sphere. I confirm it for exactly that scope and no wider.
- The ticket and the proposal approval were both written and answered by Daedalus. The `## Joe` block is explicitly "Answered by Daedalus, not by Joe". This is disclosed in the package and the ticket; it is not Joe's approval, and the coordinator should not treat the proposal as Joe-approved.
- Circularity (check 2). The holdout (C14) is a real leave-one-subject-out; it reproduces exactly. Held-out chart values reach 1.22 and two subjects (AB14, AB15) go past the zero-torque speed. The ratios are brittle on the fastest subjects.
- Fairness (check 3). The chart is used only for two units (AKE90-8, AK10-9 V3). Every other unit is on its two-point line under both headings, so the "chart" rows favour no one but are not like for like across units. Stated in C15.
- Frozen items (check 5). T_rep = T_cont held. T_pk what-ifs are labelled and not used for verdicts. t = 5 mm held. The sphere radius, the 0.95 cable efficiency and the turn are all [design] and tagged.
- Not reproducible here: C2 (the hip-joint-centre shift leaves hip torque unchanged). Its evidence is files that "did not reach this branch". The code argument (the retarget keeps the hip midpoint fixed to the data) is plausible, but I did not run it.
- Not rerun by me: the catalog sweep, `candidates`, `scan`, `coupled`, the dataset-direct-flexion scans (C17), the fit searches and the probe. For these I only read the stored numbers and the summary output; I make no claim they reproduce.
- C21 is self-declared non-converged ("the complete hip beside tp's module (-5.30) is better than the single pelvis can (-9.00), which a converged search could not give"). I take that as a weakness the package already concedes: the numbers are best-found, not bounds. They are used in C23 as if they were bounds on the reservation conflict.
- C23 draws "no hip layout clears the reservations" from one sphere-based probe and first-stage searches on one layout. The reservation conflict is largest for the sphere term (44 mm), which is the invented part: with a 35 mm sphere `tp` and `m2p` clear by 7.4 and 7.2 mm. The claim that "no layout" works is stronger than the evidence; "layouts with a 45 mm sphere at the joint centre" is what was shown.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 29 tests pass including 18/18 against the gait record; export sha and stride counts match; demand.json regenerates |
| C2 | untested | the confirming files are not in the package; only a code argument, not run |
| C3 | upheld | `direct` recomputed identical; hand check 78.3 x 1.5 / 55 = 2.14 and 86.9 x 1.5 / 55 = 2.37 against 2.15 and 2.38 |
| C4 | untested | sweep not rerun; stored numbers only |
| C5 | upheld | chart image read by eye: about 172 rpm at 0 and 97 at 108 N m, against the table's 210 no-load |
| C6 | untested | candidates not rerun; stored numbers only |
| C7 | upheld | chain tests pass; K recomputation from `chain.solve` consistent with a power-keeping map |
| C8 | upheld | final run reproduces 0.957 at n 3.226 / 4.441, speed row 0.973 / 0.985 and the chart pair; the scan grid itself I read, did not rerun |
| C9 | upheld | recomputed 0.633 at -27, 0.581 at -30, 0.490 at -35; the other direction of the map gives 0.75, so the package's reading is the stricter |
| C10 | upheld | `final --boundary chart` identical to the shipped file |
| C11 | upheld | `final` both boundaries identical, 1.026 and sensitivity rows included |
| C12 | upheld | `needed --boundary chart` identical; two-point `needed` not rerun |
| C13 | untested | coupled search not rerun |
| C14 | upheld | both holdouts recomputed identical, including the 1e6 rows for AB14 and AB15 |
| C15 | upheld | rotation menu in both `final` runs identical; ratio stage unplaced, as the claim says |
| C16 | upheld | `reported` block identical in both `final` reruns |
| C17 | untested | dataset-direct scans not rerun |
| C18 | upheld | 11 fit tests pass in the 29 |
| C19 | untested | probe not rerun; the 35 / 45 mm dependence is not settled by anything but the package's own [design] radius |
| C20 | upheld | both stored placements re-verified at 3 mm and 1.5 mm: 4.056 / 4.038 and 3.066 / 3.060 mm slack, m_F 9.16 / 8.07; scope (cans plus 45 mm sphere only) is as the claim states, and searches not rerun |
| C21 | untested | fit searches not rerun, and the claim itself says the values are unconverged |
| C22 | untested | first-stage three-unit searches and sphere-radius packs not rerun |
| C23 | weakened | the L and K readings are consistent with what I reproduced and conservative against the ticket, but "no hip layout clears the reservations" rests on the invented 45 mm sphere (35 mm clears) and on unconverged first-stage searches of a single layout; F as the ticket writes it (every transmission element) was not scored |
