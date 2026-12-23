# dg-011-cfrp-method: Athena review, round 3 (commit f7320da)

## What was run

- `scripts/run_all.py` on a copy of the package with `data/results/*` and `figures/*` deleted first, in a venv under the scratch directory (numpy 2.4.6, scipy 1.17.1, pyyaml 6.0.3, matplotlib 3.11.1): all 8 JSON files and all 6 PNGs are byte-identical to the committed ones.
- `tests/test_cfrp_method.py`: 11 passed.
- Own probes: transfer scores on mean and design inputs with one modulus and with two; whether the notched coupon ever binds in the forged rule; one-modulus sweep at n = 10; coupon-plan percentages recomputed from `k_factor`; the source entries behind C10 and C14.
- Not checked: any published number against its source. All 747 entries are `fetch-summary`; 354 were confirmed twice. Every verdict holds only as far as the transcriptions do.
- Scratch venv and probe scripts were removed afterwards.

The round-2 points on the hole read (0.56 mm strain fit), the four hardeners, the wet Tg wording and the single modulus for compression are fixed in the rule and reproduce. What follows is what is still wrong.

## Findings, in order of weight

**1. The coupon plan does not measure the forged modulus the method needs.**
`coupon-plan.md` F1 to F4 record "failure load, width, thickness, hole". No strain on any forged coupon. D7(e) says stiffness checks use the coupon's mean modulus, D9.1 enters forged carbon "as isotropic with the coupon's mean modulus", and C19 counts that modulus, with a strain reading, among the 5 forged properties. A plan followed as written yields no forged modulus, so the forged FEA model has no stiffness from own coupons (and D7(e) forbids borrowing). This is the same defect class round 2 found on laminate compression.

**2. D6(e) quotes the reverse-transfer errors from the rule the draft does not use.**
The paragraph says "scored with the tension modulus as (c) has it", then gives "up to 34 % too much strength on average values (6 of 8 cases) and 18 % on design values at 90 % coverage (3 of 8)". Those are the separate-compression-modulus numbers (`claims_numbers.json`). With one modulus:

| quasi-isotropic values on the hard laminate, 8 | two moduli | one modulus (the draft) |
|---|---|---|
| min r, average | 0.744 (34 %) | 0.710 (41 %) |
| min r, design 90 % | 0.851 (18 %) | 0.812 (23 %) |

The counts (6 of 8, 3 of 8) do not change. Both percentages understate the unsafe side. The forward transfer (16 cases) checks out: minimum 0.883 mean, 5 of 16; 1.022 to 2.378 design.

**3. The coupon plan makes two false numeric statements.**
- "A leg or pelvis part ... keeps only 40 % at 10 coupons, 49 % at 18 and 54 % at 30: below or at the 50 % starved line whatever the count". 54 % is above 50 % (computed 0.5404).
- "Going from 6 to 10 buys 6 to 10 points; from 10 to 18 another 4 to 5". From the table's own rows: 6 to 10 buys 4, 6.5 and 10 points; 10 to 18 buys 2, 4 and 6.
- Also: the draft's "With small strips everywhere, about 32 kN" (Consequences) cannot apply to forged strips, which D7(a) fixes at 38 mm wide (53.8 kN at 4 mm, in the same paragraph).
- C15 says every scored number in both documents carries its claim id. `coupon-plan.md` contains no claim id at all (grep for `C[0-9]+`: 0 hits).
- "Carbon laminates are weaker in cycles that include compression than a line through the tensile strength shows" (Rejected options, Goodman) has no score, source or `unsourced` tag. No script contains a Goodman line.

**4. The "blind" set of the adopted forged rule is misstated, and it does not test what is new in the rule.**
C8(e) says the five predictive compression holes do not test form (c) blind, then says what does test it is "the hole sizes and strip widths other than the notched coupon's own (12 holes) and the 9 plain strips". The 12 holes include those same five compression holes.
Probe: the notched coupon (F1n against F1, average values) binds on every compression case (6 holes and the 4 plain strips P to S) and on no tension case (8 holes, 5 plain strips). So:
- on all tension cases F1n is numerically the approved F1;
- everything the notched coupon changes is in compression, where F1 was seen to fail on holes and on plain strips R and S (C8(b); `score_forged.py` output: compression plain strips 0.74 to 1.01 on averages);
- the non-blind cases are 9 of the 21 (5 holes, 4 plain strips), not 5 (C16), and the new part of the rule has no blind test.
On mean values the compression allowable is just coupon W's net strength; the plain compression coupon never governs.
The ticket's "at least one forged case" is still met blind, by the 12 tension cases under the approved F1 (design 1.20 to 1.62).

**5. Ticket bar, judged on the ticket's words.**
Three or more published laminate cases and a forged case, safe side and within about 2: met on design values at 90 % (own coupons 24/24, circular; transfer 15/16, the miss 2.38 with one modulus; forged tension blind; 4 hole-size cases). Average values are unsafe in 5 of 16 transfer cases, so the statistical margin does part of the work. No shear, two-axis, off-axis, bending or compression hole-size case. Read 2 of D6(c) has only ever been scored on a quasi-isotropic laminate in tension. The package says most of this.

**6. Smaller.**
- The one-modulus sweep (the draft's adopted rule) is given only with published counts, although C18 is framed as published counts and n = 10. At n = 10: own coupons max 1.24 / 1.33 / 1.54, transfer 2.29 / 2.42 / 2.70 with 1 / 1 / 2 above 2, none below 1. No conclusion changes.
- C7(a), (b), (d) are scored with a separate compression modulus, which the draft's rule does not measure. C7 does not say so.

Frozen items: metal factors unchanged; the draft presents itself as not editing adr-0019. No crossing found. D6(e) (coupons of laminate A for laminate B, same material and cure) sits close to adr-0021 D6(b) "only its own tests can supply adr-0019's allowables". I read "own" as the process and maker, which D6(e) keeps, so I do not call it a crossing.

## Checks that would settle the open items

- Add a strain reading to F1 (and say what L-type record gives the forged modulus).
- Requote D6(e)'s reverse-transfer percentages from the `one_modulus` run.
- Score the notched-coupon compression rule on a forged data set not used to form it.
- Score D6(c) read 2 on a non-quasi-isotropic laminate with a hole size other than the coupon's.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: 24 laminate and 23 forged cases, none skipped. |
| C2 | upheld | Rerun: theory/measured modulus 0.961 to 1.048 over 12. |
| C3 | upheld | Rerun: Tsai-Wu 0.87 to 2.60 average (3 below 1), 1.01 to 3.76 design (7 of 12 above 2); max-stress 0.97 to 3.02. |
| C4 | upheld | Rerun: one-direction strip 0.77 to 1.08 (5 of 6 below 1), design 4 of 6; cross-ply-backed 0.83 to 1.37 (7 of 12), design 3. |
| C5 | upheld | Rerun: 0.95 to 1.04 average, 1.09 to 1.32 design, 1.09 to 1.21 with one modulus; circular, as stated. |
| C6 | upheld | 0.87 to 2.90, three below 1.00 (MTM45-1 tension), reproduced. |
| C7 | upheld | (a) to (d) reproduce at 90 %; they use a separate compression modulus, so (b) is milder than under the draft's rule (0.71 average, 0.81 design). |
| C8 | weakened | (a) to (d) reproduce; (e) is self-contradictory: its "12 holes" blind set holds the 5 compression holes it calls not blind, and the notched coupon binds only in compression, so the new part of (c) has no blind test. |
| C9 | upheld | 25 strength CVs 0.03 / 0.08 / 0.19; 11 modulus CVs 0.05 to 0.19. |
| C10 | upheld | 500/300 = 1.67 and 192/257 = 0.75 against the entries; maker test marked indicative. |
| C11 | upheld | Rerun: slopes 0.094 / 0.070 / 0.051, classes 5/3/9, r 1.05 to 1.27, shares at three lives match; limits stated. |
| C12 | upheld | k-factor table recomputed: 0.86/0.76/0.65, 0.83/0.71/0.56, 0.76/0.60/0.40; published CV ranges match `basis.json`. |
| C13 | upheld | 45.8 / 30.0 / 20.6 / 13.5 / 71.3 / 32.1 / 42.6 / 53.8 / 46.5 kN and 3.7 mm reproduce. |
| C14 | untested | "Not found" statements cannot be checked from the package; wet-layup, void, margin and four Tg onset numbers match their entries (limit 18.9 to 26.1 C), sources not opened. |
| C15 | refuted | Coupon plan records no forged strain though D7(e)/D9.1 need the modulus; D6(e) gives 34 %/18 % where its own rule gives 41 %/23 %; "54 % ... below or at 50 %" is false; "6 to 10 points"/"4 to 5" false; no claim ids in the coupon plan. |
| C16 | weakened | Table reproduces (15/15/14, 15/14/12, 21/21/19, 4 of 4); but 9 of 21 forged cases are not blind, not 5, and the other 12 are identical to the approved F1. |
| C17 | upheld | Rerun: d0 0.56/0.66 mm; nominal 1.10, 0.86, 0.76, 0.75; stand-off 1.024/1.001/1.031/0.86; combined design 1.17 to 1.59; 0.95; 3.83/2.29/1.58. One QI laminate, tension, as stated. |
| C18 | upheld | `coverage.json` reproduces every listed figure; the one-modulus rows lack n = 10 (my run: max 1.54 and 2.70, none below 1). |
| C19 | upheld | Counts re-derived from their `why` lists (9/7/3, 6/5/2, 6/3/2, 7/4/2, 5/3/2); they are `[design]`; the forged modulus it counts is missing from the plan (C15). |
| C20 | upheld | Rerun: r 2.5 to 4.5 at 8 points; G1/G2 3.2, 2.0, 2.7, 1.15, 2.6, 1.0. |
