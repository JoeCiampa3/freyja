# dg-004-ankle: review 4 (Athena, Sonnet)

Scope: round-4 package at dbc9d534. Round 4 changed one figure in C20. I read the ticket, the proposal, claims.md, sources.md and (as allowed beside this file) review 3, then reran.

## What I ran
- `pytest experiments/dg-004-ankle/tests`: 70 passed.
- Reran a1_demand.py, a3_fit_survey.py and a7_slider.py in the scratch copy. sha256 of every `out/*.json` is identical to the committed files (checked with `sha256sum -c`; no mismatch). a7 console: ref_D (n=3) `D 0.90 sag 0.90 eta.85 0.95 | A 1.05`, F 3463/4151, reqCa 11502, u_life 1.14, side 788/956, motor 5.23, knee 0.1, rod 7.9; n=4 reference_A `D 0.71 A 0.83`; tighten table base 339/123/0/0.90/1.05, ang10 181/73, skin6 175/65; no-keep-out 339 to 349, 123 to 136, best u unchanged; ie gate 339/291/290.
- a2, a4, a5, a6 not rerun this round (no code or data changed for them since review 3, which reproduced them identically; a7 imports a4/a5/a6 outputs and agrees). This is carried from review 3, not rechecked.
- The C20 fix, recomputed from `a3_fit_survey.json` `sections.by_station[*].second_circle`, stations 50 to 150 (11 stations): 76 mm body 13.23 to 18.70 mm; 82 mm body 7.15 to 11.65 mm. The claim now says 13.2 to 18.7 and 7.2 to 11.7. Reproduces.

## Standing issues (unchanged, all disclosed in the claims)
- Objective part 1 (what the undriven inversion hinge is instead) and the inversion demand remain unanswered or unverified, as C4 and C20 say; stairs have no source (sources.md). The load-case part's "cited source or explicit no source" is met by the explicit no source.
- C15's pass at n = 3 rests on D (0.90) and fails on A (1.05); C19 states this honestly. The fit margin 5.23 mm sits over [est.] housing allowances, and the references are best-of-grid on the scoring trials, partly mitigated by the holdout halves (0.84 to 0.90). n = 4 passes on both bases but with u_life 1.14 to 1.63 at the cited rating (C16), so no concept clears every row, and C16 says so.
- Wording nit in C20: "beside an 80.5 mm body leaves a second circle of 13.2 to 18.7 beside a 76 mm body and 7.2 to 11.7 beside an 82 mm body" is garbled: a3 computes the second circle only for 76 and 82 mm bodies; there is no 80.5 mm key in `second_circle` (a stray 80.5 appears in a5_tandem.json, not as a body size I could tie to it). The numbers are right, the sentence conflates the 80.5 mm body with the two computed ones. Does not change a verdict.
- C15(b) "knee's share" and C21: reproduced; knee keep-out is [design], reported with and without.
- Frozen items: shell 5 mm used throughout; adr-0009 factors, T_rep rule (gear stage = T_cont, kit = datasheet peak) applied; adr-0001 not touched; trials by hash. Crossed negotiables (slider-crank not an admitted type, tandem needs a D2 load-sharing rule, uncatalogued screw parts, spring not admitted) are costed in C15/C12.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 70/70 tests pass incl. the 12 ENVELOPE ankle rows; counts 594/938/1038 |
| C2 | upheld | a1 rerun json sha-identical; 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6 |
| C3 | upheld | a1 rerun identical: A/D 6 and 7 %, 182.0 vs 22.5 N m, top 5 % on D from 2 of 17 subjects |
| C4 | upheld | trial numbers reproduce; literature figure labelled unverified, nothing rests on it |
| C5 | upheld | a3 rerun json identical; margins, circles, 39.2/39.0 mm |
| C6 | upheld | a3 rerun identical: 43.5 mm, none at 20 or 25 mm off centre, 13.5 mm for 6 mm pair |
| C7 | upheld | a2 json unchanged since review 3 (not rerun this round); AKE90-8 2.18/1.86 etc. as before |
| C8 | upheld | a2/a5 json unchanged since review 3 (not rerun); figures as quoted |
| C9 | upheld | a4 json unchanged since review 3 (not rerun); ie sweep limit stated |
| C10 | upheld | a4/a2 json unchanged since review 3 (not rerun); scope stated in C20 |
| C11 | upheld | a4 json unchanged since review 3 (not rerun) |
| C12 | upheld | a6 json unchanged since review 3 (not rerun); a7 spring lines agree (k200 D 0.72 sag 0.79, A 0.99); grid/split disclosure present |
| C13 | upheld | a5 json unchanged since review 3 (not rerun); a7 console consistent |
| C14 | upheld | a5 json unchanged since review 3 (not rerun) |
| C15 | upheld | a7 rerun sha-identical: 0.90 D / 1.05 A (n=3), 0.71 / 0.83 (n=4), 339/123/0, tighten and keep-out tables, motor 5.23 mm |
| C16 | upheld | a7 rerun: u_life 1.14, reqCa 11502 vs 10.1 kN, 3463/4151 N, side 788/956 N, spring case 6450 N |
| C17 | upheld | a7 rerun identical: N 46/41/32/11, T_rep 298/205/74, T_cont 99/25 |
| C18 | upheld | a7 json identical: 1.915 kg at 138 mm, 0.553 kg m^2; 2.237 kg at 137 mm, 0.644 kg m^2 |
| C19 | upheld | verdict change reproduces (n=3 0.90 D / 1.05 A; n=4 0.71 / 0.83); claim states no check separates A from D |
| C20 | weakened | corrected figures reproduce (13.2 to 18.7, 7.2 to 11.7 mm, 49/113 N m, rod 45 degrees), but the "80.5 mm body" phrasing matches no computed case and the objective's "what the undriven hinge is instead" stays unanswered, as the claim says |
| C21 | upheld | a7 rerun identical: 27 geometries, 0.77 D / 0.89 A at sag, 6.26 mm at station 100, 0.42 mm short with keep-out |
