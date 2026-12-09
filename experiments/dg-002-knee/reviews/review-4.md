# dg-002-knee: review 4 (Athena)

Commit f88e4d9. Judged against `docs/briefs/daedalus/dg-002-knee.md` as written. Round 4 revised C8, C18 and C19 after review 3; I spent the effort there and reran everything.

## What I did

- `python -m pytest experiments/dg-002-knee/tests -q`: 7 passed.
- Reran a1_demand, a2_screen (about 8 min), a3_knee_fit, a4_lever (about 10 min), a4_thigh_fit, a4_holdout and a5_a6_checks in the scratch copy. All seven `out/*.json` are byte-identical to the shipped ones (`cmp`). The knee trial arrays are trusted by the manifest hash only; I did not regenerate them (the raw dataset is not here).
- Read `catalog/reducers/`, `sim/runs/DIGEST.md` (stand_static), `decisions/0037` and `0044`, and the ticket's Promising and Disproven text.

## Standard checks

1. **Ticket parameters.** t = 5 mm, 260 J, the 10/20/40 kN series, adr-0009 factors, and T_rep = T_cont for geared entries and T_mom for kits (adr-0046) are all used as written. The 0.55 m drop appears only as a sensitivity (C9, C19), never to pass a concept. The ticket asks for non-walking cases scaled to 170 cm and 65 kg. Stairs and sit-to-stand are scaled by mass only; C18 now says so.
2. **Circularity.** C10's geometry is the best of 842 scored on the same trials. C10 says "in-sample", and C20 holds out by subject: 0.79/0.79 one way, 0.75/inf at the 10 % sag the other, reproduced. C17 is the only external check on A against D. Both the literature value and D are human moments scaled by mass, and the claim says so.
3. **Baseline fairness.** Geared units get a free ratio, and the ideal-linkage bound is reported in C4. Kits get the same 0.90 stage efficiency. The T_rep = peak sensitivity is labelled as not adr-0009's rule. Fair.
4. **Rerun.** Identical, as above.
5. **Frozen and negotiable.** No frozen item is crossed. The hip is costed (120 mm reserve, C10 and C13). Range is costed (grid -6 to 147 degrees). Catalog scope is costed (`[est.]` nut, housing and screw, CSG-25-50 flagged).
6. **Citations.** Every number outside the repo has a sources.md entry or an `[est.]`/`[design]` tag. Several rest on text extractions (Lerner, Whatling, Steinmeyer, CSG-25-50), and the package says so.

## Round-4 changes

- **C8.** The claim now reads "not promising, not disproven by the ticket's letter". All 13 on-axis margins reproduce (RI85-PH 4.14, RO80 lite 2.99, RI70 9.00, AKE80-8 3.15, others negative). So do the disc radii (39.5 mm at 40 mm width, 30.5 at 60) and the sideways figures (2.75, 1.27, -1.49).
  - Disproof 1 needs a best margin below 3 mm, and RI85-PH at 4.14 is above it.
  - Disproof 2 needs u > 1 on both bases, and RI85-PH passes basis D (0.72).
  - The claim now states both. This fixes review 3's objection.
  - "The repo's catalog has none of that class" holds only in the narrow sense. `catalog/reducers/` has 3 entries (CSF-8 strain wave, two maxon planetaries), rated 0.9 to 15 N m against a knee need of about 100 N m or more. The claim should say "none of the knee's torque class".
- **C18.** Standing is now 0.78/0.79 N m per knee, which matches the DIGEST stand_static rows (the knee_left/knee_right peak and RMS columns). The stair (102.6 N m, 40 to 90 degrees) and sit-to-stand (64.9 N m, 85 to 100 degrees) numbers are in the claim. Their mass-only scaling and the missing 170 cm are stated.
  - One inconsistency remains. The claim calls these "no source", while sources.md cites Whatling and Yoshioka as the origin of the numbers.
  - A reader should take "no source scaled to Freyja", with the cited origin unscaled. The ticket's wording is "a cited source and a number scaled to Freyja (170 cm, 65 kg), or the statement that none exists".
  - The walking statistic (p95) is by adr-0009 reference, not restated.
  - Recurrence and bounded-duration classes follow adr-0009 D5. The 2 % stair share is labelled `[design]`.
- **C19.** The claim now says "does not show one at any cap". It names the space, shows the drive leaves it empty (C16) and reproduces the zero-pose room. It marks the 35.8, 31.0 and 21.8 mm core limits as conditional, and the flexed room and absorber as undesigned. It costs the 40 kN cap at a 60 kN interface rating (adr-0037 D4a, 1.5 x cap) against D7's mass. This matches what the scripts show. Note that adr-0037 D3 says the knee row's room is "the four-bar fills the knee" (adr-0044 D3 table), which this package does not address. The claim stays conditional either way.

## Remaining weaknesses (not new, not hidden)

- **C15.** The CSG-25-50 limits are unverified extracted values, and the D pass (0.95) sits 5 % from failing on them. "The repo's reducer catalog has none" needs the same qualifier as C8. The mass roll-ups differ in scope: the reducer side has no housing, the screw side does.
- **C10, life row.** The 0.86 life uses a 16 mm Steinmeyer rating read through an extraction, plus an exponent tagged `[source needed]`. adr-0009 D6 says a life row with no catalog rating does not close. The claim tags the inputs and the catalog-scope negotiable covers it. It counts walking revolutions only.
- **C17.** The A-over-literature gap (21.1 N m) exceeds the A-to-D spread (20.1 N m) by 1.0 N m, against an SE of about 4 to 6 N m. The claim does not assert that the ticket's "contradicts by more than the spread" test is passed, only that the check sides with D. 1.6 m/s lies outside the paper's speed range.
- **Not covered by any claim.** The fall load path order (adr-0037 D5) beyond the bypass sentence. The 0.55 m sensitivity is not costed against a concept. No concept meets Promising item 3. That is honest, and C19 says so.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 7 tests pass and a1 reproduces the ENVELOPE rows and counts 594/938/1038; arrays are trusted by manifest hash only |
| C2 | upheld | a1 rerun is byte-identical; 94.9/159.0, 67.3/82.8, 114.3/174.9, 80.6/96.5 and the speeds and RMS values match |
| C3 | upheld | 1.41 and 1.42; 193 of 1038 (18.6 %), 11 subjects, top five all AB15 left |
| C4 | upheld | a2 rerun is byte-identical; 2.14/1.24, 2.00/1.15, 1.86/1.06, 9.42/5.32, 9.07/5.12 |
| C5 | upheld | a2 reproduces 0.98/0.57, 1.45/0.83, 1.60/0.92, 3.14/1.77, 3.02/1.71, labelled a sensitivity |
| C6 | upheld | kit u and N values reproduce (0.85, 0.90, 0.97 on A; 0.69, 0.72, 0.95 on D; RI70 2.36/1.32) |
| C7 | upheld | a5_a6 rerun: 410/8.75 = 46.9, 410/7.53 = 54.4, 591 to 687 rad/s at N = 78.5; geometry flagged unsourced |
| C8 | upheld | all 13 margins and the disc and sideways figures reproduce; the claim now matches the ticket's 3 mm and u > 1 disproof conditions; the "no reducer in the catalog" wording needs "of the knee's torque class" |
| C9 | upheld | 49.75/45.0 mm room and 21.8/35.8 mm cores (11.8/30.8 at 0.55 m) reproduce; the flexed room is flagged as constant by construction and only a linear radial stroke is claimed |
| C10 | upheld | all rows reproduce (0.79, 0.70, 0.53, 0.47, 0.86; margins 14.4, 7.8, 13.8 mm); D-only and in-sample are stated; life rests on an unverified rating, as tagged |
| C11 | upheld | N 22.2/47.1/25.3/7.6 and torques 211/114/34 N m reproduce (a4_lever, byte-identical) |
| C12 | upheld | 3.1 mm housed best; 196 bare fits with 12 passing A (0.88); 1.37/1.34/1.51; RI115-PH has none; hedged both ways |
| C13 | upheld | a4_thigh_fit rerun is byte-identical; station ranges match |
| C14 | upheld | 7881/5559 N and 4795/3382 N reproduce; no cable rating is claimed |
| C15 | weakened | u 0.95/1.35 and masses reproduce, but the CSG limits are unverified and 5 % from the D pass, the roll-up scopes differ, and "no reducer catalog" overstates (catalog/reducers has 3 small entries) |
| C16 | upheld | fan radius 0.0 mm at five flexions; the crank tip is 95 degrees outside the fan edge; no core designed, as stated |
| C17 | upheld | 44.8 vs D 45.8 vs A 65.9 reproduces; the claim says only that it sides with D and lists its limits |
| C18 | upheld | standing 0.78/0.79 matches DIGEST; stair and sit-to-stand numbers and the mass-only scaling are now stated; the "no source" wording against sources.md's citations is a labelling wart, not a wrong number |
| C19 | upheld | now says no stroke home is shown; zero-pose room, empty fan and conditional core limits reproduce; the 60 kN interface is costed; undesigned core and absorber are stated |
| C20 | upheld | a4_holdout reproduces 0.79/0.79, 0.75/inf, 173 of 173 and 168, 173 and 117 of 250 |
