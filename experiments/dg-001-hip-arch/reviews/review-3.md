# Review 3 of dg-001-hip-arch (Athena, commit dbbc268)

Judged against `docs/briefs/daedalus/dg-001-hip-arch.md` as written. Scratch copy, python3 with the pinned libs. I did not read earlier reviews' conclusions beyond noting they exist; the checks below are my own.

## What I ran

1. `pytest experiments/dg-001-hip-arch/tests`: 29 passed in 13.6 s (includes 18 of 18 against `sim/benchmarks/gait_extract.json`).
2. `summary.py`: prints the stored numbers; they match claims.md for scan, final, margin rows.
3. Independent recomputation of demand from the export arrays (my own code, `demand.load_export` + `walking_cases` only):
   - 1.4 m/s, 938 limb-strides: peak torque p95 / max flexion 70.7 / 138.7, adduction 87.0 / 122.6, rotation 23.5 / 57.0; speed p95 / max 4.60 / 5.33, 2.48 / 2.87, 2.91 / 4.24; RMS 21.5 / 34.2 / 5.7.
   - 1.6 m/s, 1038 limb-strides: 78.3 / 125.4, 86.9 / 115.3, 26.6 / 43.8; speeds 5.10 / 6.19, 2.48 / 4.54, 3.00 / 4.87; RMS 25.5 / 33.7 / 6.4. All match C1 (RMS 25.4 / 33.8 is a rounding difference of 0.1).
4. Static rows typed in `candidates.STATIC` against `sim/runs/DIGEST.md`: stand_static fe 1.31, aa 0.58 to 0.60, ier 0.00; rom_sweep 35.64 / 23.42 / 0.01. Match.
5. L engine (`rows.py`) read against adr-0009 D4: factors 1.5 / 1.5 / 1.0 / 1.25, envelope on every sample, p95 of stride peaks for the recurring row, tail boundary against T_mom, thermal on pooled RMS, T_rep = T_cont, efficiency by direction of power flow, own inertia added, statistics after the map. Consistent with the ticket. Cable efficiency 0.95 is tagged `[design]`, unsourced (as the claims say).
6. C3: my own call of `layouts.serial` + `rows.evaluate`, direct drive, no ratio: AKE90-8 recurring peak 2.15 flexion / 2.38 adduction, speed 0.28; AKH70-48 1.82 / 1.88 with speed row 1.69 (flexion) and 1.24 (adduction); AKH70-16 4.60 / 5.09; AK10-9 6.54 / 7.26. Matches.
7. C4 / C6 spot: AKE90-8 on the model's axes at ratios 3.123 / 4.613 / 4.4: 1.283 / 0.823 / 0.466 (two-point); at 2.791 / 3.914: 1.434 / 0.949 (chart). Matches.
8. C8 / C9 / C11: independent call of `chain.to_chain` at -27 degrees and `study_turned.axis_u`. Two-point at ratios 3.2257 / 4.4414: 0.957 / 0.951. Chart at 2.710 / 3.685: 1.123 / 1.117. K floor at -27: 0.6335. Margin ratios, two-point (2.99 / 4.06): 1.024 / 1.026 (claim 1.026); chart (2.45 / 3.33): 1.235 / 1.223 (claim 1.235). Rows at the margin point (chart, walk 1.6): recurring peak 0.936 / 0.841, thermal 0.250 / 0.249: the claimed ones are a different point (C10 is at the bare optimum), not contradicted. The strides-outside fractions I printed (1.5 to 2.8 % axis 1 at the margin point) are at the margin ratios, not C10's bare optimum, so C10's 1.35 % / 0.32 % I did not reproduce directly.
9. C17: dataset-direct flexion at -27 degrees, ratios re-optimised: chart 1.231, two-point 1.079. Matches.
10. C5: I looked at `catalog/actuators/actuator-torque-curves/cubemars-ake90-8-kv35.jpg`. Speed trace reads about 172 rpm at zero torque, about 132 at 55 N m, about 97 at 108, about 54 at 170. The table's 210 / 120 rpm at 48 V are not on the vendor's own chart. Agrees with C5. Only two units have a calibrated chart, so chart rows are not like for like across the catalog.
11. Fit: I reran the verification (`study_fit._verified`, 3 mm sampling, 590 poses) of the stored placements; I did not rerun the searches. Reproduced to 0.01 mm: PC turn -27 with AKE90-8 rotation can +3.11 (m_F 8.29); PC turn -27 +4.06 (m_F 9.16); CC turn -25 +2.39 (m_F 8.07); rj35 +5.99, rj55 -1.90 (binding term mirror); r0047 -10.41 (m_F 0.72); base -9.96 (m_F -0.80); trunk-tp -5.30 (m_F 0.20); PPC turn 15 -4.37 (m_F 1.16); PCC turn 15 -4.59 (m_F 0.41).
12. C19 geometry by hand from `data/envelope/reserved/pelvis.yaml`: module 2 at tx 86.026, ty -84.356, tz -57, 90 x 81.5 mm cylinder, 5 mm clearance. Against the base HJC (x 56.94): 29.1 mm ahead; after adr-0047 (43.47): 42.6 mm; horizontal axis distance 29.3 mm, less than the 45 mm radius, so the HJC lies under the footprint and the bottom face (z about -97.75) is 0.31 mm above the hip plane. Confirmed: the geometric fact needs no sphere radius, and any hardware at the HJC is inside the 5 mm clearance.

## Findings against the standard checks

- Ticket parameters (check 1). L uses the ticket's demand, speeds, factors, D6 defaults and both limbs. F is NOT scored as written: no transmission element, pulley, cable, bearing is placed; the carrier is an owner the ticket does not name; the 45 mm joint sphere is [design] and moves the headline pack by 7.9 mm over 35 to 55 mm (+5.99 / +4.06 / -1.90). "Fits" holds for cans plus that sphere only. The package states all of this.
- Candidate catalog (check 1, 3). The 28 unscored entries include 26 frameless kits. adr-0046 (accepted, so frozen) sets T_rep = T_mom for frameless kits. The package prunes them as "no output rating" / needing a gear stage of our own. A kit behind an external cable ratio gets a T_rep above T_cont under an accepted record, which is the single number C12 says decides the layout. This route is neither scored nor costed; C4's "best single unit" is a statement about the 25 housed geared units only. Name the check: score RI/RO kits at ratio n with T_rep = T_mom and the thermal row.
- Boundary (check 3). The ticket's boundary (straight line through the cited points) is used for the verdicts, and is optimistic against the vendor chart (zero-torque speed 172 vs 210 rpm); both are given. Fair, but the chart exists for two units, so the chart comparison between units is lopsided.
- Circularity (check 2). The turn and ratios are fitted on the same strides they are scored on (C8, C10, C11); C14's leave-one-subject-out answers that for the turn (stable) and shows the ratios are brittle (held-out chart values to 1.22; AB14 and AB15 exceed the zero-torque speed). Not rerun by me.
- K. The singular value is of the hinge-to-mechanism map with rows scaled to unit length, an interpretation (the ticket says actuator-to-hinge, normalised to a decoupled 1:1 drive = 1). Reproduced 0.633 at -27. The stated normalisation is the package's choice and tagged by the claims; the K=0.581 / 0.490 neighbours show the margin over 0.5 is thin: 0.490 at -35 fails.
- Frozen items (check 5). t = 5 mm held, T_rep = T_cont held for verdicts, hip limits and HJC as the model has them, factors as accepted. T_pk what-ifs are labelled. Crossed negotiable items: the turn (axes turned, a "where the yaw axis sits"-adjacent change) and the carrier owner are costed in C16 / C20.
- Provenance. The ticket and the proposal's `## Joe` approval were written and answered by Daedalus, not Joe ("Answered by Daedalus, not by Joe"). That is not Joe's approval; the coordinator should not treat it as such.
- Not rerun by me: the catalog sweep and `candidates` (C4 full table, C6 families), `scan` over all units, `coupled` (C13), `holdout` (C14), `needed` (C12), the fit searches (only stored placements verified), the 0.5 m/s rows, C16 reported numbers, C15's menu. For those I read stored numbers only.
- C2 cannot be reproduced from the package (files "did not reach this branch"). The code argument (retarget anchors the hip midpoint) is plausible and unrun.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | recomputed all peak torque and speed p95 / max and RMS from the export; match (RMS 0.1 rounding); 29 tests pass |
| C2 | untested | the evidence files are absent from the package; no script reproduces it |
| C3 | upheld | recomputed direct drive: AKE90-8 2.15 / 2.38, AKH70-48 1.82 / 1.88 with speed row 1.69 |
| C4 | weakened | AKE90-8 1.283 / 0.823 / 0.466 reproduced, but "best single unit" excludes 26 frameless kits that adr-0046 gives T_rep = T_mom, unscored |
| C5 | upheld | read the chart image: 172 rpm at zero torque, 132 at 55, 97 at 108, 54 at 170 N m |
| C6 | weakened | single-unit-per-hinge rows (1.283 / 1.434) reproduced; two- and four-unit, AK10-9 and AKH70 rows not rerun |
| C7 | upheld | chain tests pass; K and chain used by my own recomputation agree |
| C8 | upheld | reran at -27: 0.957 / 0.951 two-point, 1.123 / 1.117 chart, K 0.633; best-turn scan not rerun |
| C9 | upheld | K floor 0.6335 at -27 recomputed from chain.solve; row normalisation is the package's reading, margin over 0.5 is thin (0.490 at -35) |
| C10 | weakened | bare-optimum rows and 1.123 / 1.117 reproduced; the 1.35 % / 0.32 % strides-outside fractions not reproduced (I ran the margin point) |
| C11 | weakened | margin points 1.026 and 1.235 reproduced; the sensitivity rows (efficiency, friction, turn offsets) not rerun |
| C12 | untested | the T_rep-needed bisections not rerun; and the adr-0046 route to a higher T_rep is not examined |
| C13 | untested | coupled searches not rerun; stored numbers only |
| C14 | untested | holdout not rerun; stored numbers only |
| C15 | weakened | rotation u 1.54 direct and 0.48 / 0.528 menu not rerun by me beyond stored; the AKE90-8 can pack (+3.11, m_F 8.29) reproduced; no ratio stage placed |
| C16 | untested | reported numbers (mass, tension, dissipation, inertia) read from stored output only |
| C17 | upheld | dataset-direct flexion at -27: 1.231 chart, 1.079 two-point recomputed; scan across turns not rerun |
| C18 | upheld | 11 fit tests pass; stored placements re-verify to 0.01 mm |
| C19 | upheld | hand computation from reserved/pelvis.yaml gives 29.1 / 42.6 mm ahead, 29.3 mm axis distance, bottom face 0.31 mm above the HJC |
| C20 | weakened | stored placements verify at +4.06 / +2.39 / -9.38-class values, but searches not rerun, and "fits" covers cans plus a [design] sphere only (sphere 55 mm gives -1.90) |
| C21 | weakened | verified r0047 -10.41 (m_F 0.72), base -9.96 (m_F -0.80), trunk-tp -5.30; the package itself says first-stage values are good to a few mm and one is internally inconsistent |
| C22 | upheld | re-verified PPC -4.37, PCC -4.59, rj35 +5.99, rj55 -1.90; "not shown to fit" is a search-limited statement, as worded |
| C23 | weakened | the F-as-written failure follows from the C19 geometry (upheld), but L under the package's own words is open not promising, and the A3-A6 verdicts rest on unrerun searches and on F with the reservation removed, a reading the ticket does not give |
