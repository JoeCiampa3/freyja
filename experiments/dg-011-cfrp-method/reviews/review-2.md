# dg-011-cfrp-method: Athena review, round 2 (commit 3a92760)

## What was run

- `scripts/run_all.py` on a copy of the package with `data/results/*.json` and `figures/*.png` deleted first, in a venv made under the scratch directory: all 8 JSON files and all 6 figures are byte-identical to the committed ones.
- `tests/test_cfrp_method.py`: 9 passed.
- Own probes: (1) D6(c) read 2 exactly as the draft words it (strain along the fibres at d0) on the C17 hole series; (2) the transfer rule with the modulus the coupon plan actually measures and the FEA stiffness of D9.1; (3) the draft and claims against the source entries they cite (temperature, hole cases, fatigue point classes, coupon plan).
- Not checked: any published number against its source. All 747 entries are `fetch-summary`; 393 rest on one fetch. Every verdict holds only as far as those transcriptions do.
- Housekeeping, stated because it breaks my brief: one command of mine copied the scratch export to `/tmp/x`, outside the scratch directory. I deleted that copy (my own, created seconds earlier). My venv and probe scripts under the scratch directory were removed after use.

Round 1's numeric points on coverage, frame loads, percent errors, forged strip width, the dropped shear check and the S3/G2 gaps are addressed. The findings below are what is still wrong.

## Findings, in order of weight

**1. D6(c) read 2 is still not the rule that was scored.**
`score_hole_size.py` (and `cfrplib.fit_d0`) compares the point-stress value, sigma_x at d0 from the edge, with the unnotched *stress*. D6(c) and D9.2 compare the *strain along the fibre* at d0 with the unnotched failure strain. At d0 from a hole there is a radial stress, so eps_x = (sigma_x - nu sigma_r)/E, lower than sigma_x/E. The written rule is therefore less conservative. It also does not reproduce its own coupon, which is how D6(c) defines d0.

I computed it with the Kirsch field (quasi-isotropic, nu 0.315, the package's finite-width factor, maximum over every angle and fibre direction; the maximum is at the net section, 0 deg fibre):

| r on average values | coupon 6.35 | 3.2 mm | 12.7 | 25.4 | 50.8 |
|---|---|---|---|---|---|
| scored (stress) | 1.000 | 0.88 | 1.02 | 0.999 | 1.03 |
| as written, d0 = 0.66 from `fit_d0` | 0.95 | 0.81 | 0.991 | 0.983 | 1.022 |
| as written, d0 refitted on strain (0.56) | 1.000 | 0.86 | 1.024 | 1.001 | 1.031 |

As written, "read 2 lands within -0.1 and +3 %" is -1.7 to +2.2 %; "14 % too much for the small hole" is 23 %; the combined rule's "1.00 to 1.10" is 0.98 to 1.10. On design values the written rule stays safe (large holes 1.20 to 1.25 at 90 %, 1.41 to 1.47 at 99 %). So the safe side on design values survives; the draft's numbers do not belong to the draft's rule, and `fit_d0` cannot be what fits d0 for a strain read.

**2. The temperature limit is unconservative twice (D6g, C14).**
- The cited entry `compositesworld-env.mol-margin` reads "28 C / 50 F below the **wet** Tg". D6(g) drops "wet" and applies the margin to a datasheet onset the entry itself marks as dry (assumed). Wet Tg is lower than dry.
- The same source file has four `west-105.tg-onset` entries: 205 = 129 F, 206 = 126 F, 207 = 116 F, 209 = 122 F. `claims_numbers.py` takes only 205 and 206. These are one resin with two of its four hardeners, not "two common room-temperature laminating resins". All four give onsets 46.7 to 53.9 C and, with the package's own arithmetic, a limit of 19 to 26 C, not 24 to 26 C.
- D7 (forged) has no temperature rule at all.

**3. The coupon plan does not measure what the scored compression checks use.**
`measured_modulus` uses the compression modulus (`UNC*-E`) for every compression and open-hole-compression prediction. Coupon plan L2 records "failure load, width, thickness" and no strain, while its own "why" column and D6(a) say L2 gives "compression design value and strain" / "failure strain". D6(c) says "coupon modulus" without saying which. Using the tension modulus with the D9.1 tension-scaled stiffness, the transfer rule stays safe (my probe: minimum 1.02 unscaled, 1.04 scaled at 90 %; maximum 2.38 to 2.48), so this is a defect in the text and in the S3 count, not a safety failure. It is not the scored computation.

**4. Other errors in the draft.**
- "Every score below is therefore given at all three": false. D7(c) 2.14 to 4.31 and 7 %, D6(a) "3.76 times", D6(e) 18 %, and most of Rejected options are 90 % only. `coverage.json` has no entry for C7(b), C7(d), C8(b), max-stress or the cross-ply fibre strain.
- Rejected options: G2 is "2.5 to 4.5 times too careful at all eight published failure points". There are 5 labelled failures and 3 points of unclear outcome.
- D7(c) and C8(e): "six compression hole results" not blind. There are five predictive ones (T, U, V, X, Y); W is the calibration coupon.
- D7(c) reads principal stress "averaged over the load-carrying section at a notch". In bending that average is near zero, and no read is given for a forged wall away from a notch. Only uniaxial strips were scored.
- D8: adr-0019 applies a reliability factor to the fatigue strength. The share lines are an envelope of 8 points from one laminate, with no fatigue scatter or reliability term, anchored on a static lower value. The draft says it keeps "the two reliability classes" but does not say the fatigue line has no reliability basis of its own.

**5. Ticket bar.**
Unchanged in substance from round 1. The draft's core laminate rule (own coupons) is scored only on its own coupons (C5). The independent evidence is the D6(e) stopgap transfer (15 of 16 within 2.0 at 90 %, 12 of 16 at 99 %; 5 of 16 unsafe on averages) and one tension hole series on one laminate. Forged: 21 of 21 at 90 %, 19 of 21 at 99 % with published counts, with 5 compression-hole cases that informed the form. The bar is met on design values at the scorer's 90 %; hole predictions above the coupon size rest on finding 1's mismatch. No shear, biaxial, bending or compression-hole-size evidence exists.

**6. Smaller.**
- Tsai-Wu F12* = -0.5, the Heywood width factor and the Konish-Whitney field carry neither a source nor a `[design]` / `unsourced` tag.
- C13 calls 915.7 MPa the strongest published quasi-isotropic laminate; the package also holds 929 MPa (`wisnom-2010-scaling.UNT.un`), 46.5 kN against 45.8 kN. No frame decision changes.

Frozen items: the metal factors are unchanged and adr-0019 is presented as not edited. No crossing found. Replacing Goodman by share lines applies to carbon only, which adr-0019 D2 leaves open.

## Checks that would settle the open items

- Score D6(c) read 2 as a strain read (with d0 fitted the same way) and state it, or word the rule as the stress read that was scored.
- Re-derive the temperature limit from a wet Tg, or from a source that states a margin on dry onset, using every hardener entry read.
- Name the modulus for compression checks and either add it to coupon L2 or rescore with the tension modulus.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: 24 laminate and 23 forged cases, none skipped. |
| C2 | upheld | Rerun: theory/measured modulus 0.961 to 1.048 over 12. |
| C3 | upheld | Rerun: Tsai-Wu 0.87 to 2.60 average, 1.01 to 3.76 design, 7 of 12 above 2; max-stress 0.97 to 3.02. |
| C4 | upheld | Rerun: one-direction strip 0.77 to 1.08 (5 of 6 below 1), design 4 below 1; cross-ply-backed 0.83 to 1.37 (7 of 12), design 3; the shared rows are disclosed. |
| C5 | upheld | 0.95 to 1.04 average, 1.09 to 1.32 design reproduced; circular, as the claim says, and it uses compression moduli the coupon plan does not record. |
| C6 | upheld | 0.87 to 2.90, three below 1.00, reproduced. |
| C7 | upheld | (a) 1.02 to 2.51; (b) 0.85 to 1.22 design; (c) 1.71 to 2.57; (d) d0 0.71 to 1.12 mm, all reproduced at 90 %. |
| C8 | weakened | Numbers reproduce; 5 of the 21 "predictive" cases are compression holes that informed the form, and (e) counts them as 6. |
| C9 | upheld | 25 strength CVs 0.03 / 0.08 / 0.19; 11 modulus CVs 0.05 to 0.19. |
| C10 | upheld | 500/300 = 1.67 and 192/257 = 0.75 from the entries; the maker test is marked indicative. |
| C11 | upheld | Rerun: slopes 0.094 / 0.070 / 0.051, 5/3/9 point classes, r 1.05 to 1.27, T650 1.03 to 1.29; the lack of independent failures and of data past 1e6 is stated. |
| C12 | upheld | Table and published CV ranges (1.95 to 9.32 %, 3 to 19 %) reproduce; the tolerance-factor tests pass. |
| C13 | upheld | 45.8 / 30.0 / 71.3 / 42.6 / 53.8 kN and the 3.7 mm limit reproduce; 929 MPa in the package gives 46.5 kN, no decision changes. |
| C14 | weakened | "Not found" items cannot be checked. The Tg sentence uses 2 of the 4 hardeners read (207 and 209 give 47 and 50 C) of one resin, and applies a wet-Tg margin to dry onsets: the 24 to 26 C limit is too high. |
| C15 | refuted | The hole check's quoted scores (C17) are for a stress read, not the written strain read (r 0.95 on its own coupon); D6(g) misquotes its source; "every score at all three" is false; "eight failure points" is 5 plus 3; L2 does not measure the compression strain the text says it gives. |
| C16 | weakened | Table reproduces; the hole row is not "read as D6(c) says" (as written, 0.98 to 1.10 on averages; design still safe); the laminate evidence beyond the coupons is the stopgap transfer and one tension series. |
| C17 | weakened | Stress-rule numbers reproduce; as D6(c) is written, average r is 0.81 / 0.99 / 0.98 / 1.02 (stand-off), not 0.88 / 1.02 / 0.999 / 1.03, and d0 refits to 0.56 mm, not 0.66. Design values stay above 1.00 on large holes. |
| C18 | weakened | coverage.json reproduces and no listed rule drops below 1.00, but it is not "every design-value score": C7(b), C7(d), C8(b) and max-stress are absent. |
| C19 | weakened | Counts are authored; the draft's scored rule also needs a compression modulus (7 measured, 4 with special equipment, not 6 and 3). The ranking against ply rules holds. |
| C20 | upheld | Rerun: r 2.5 to 4.5 at 8 failure or unclear points; G1/G2 3.2, 2.0, 2.7, 1.15, 2.6, 1.0. |
