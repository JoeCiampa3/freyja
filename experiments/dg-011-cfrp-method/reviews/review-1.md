# dg-011-cfrp-method: Athena review, round 1 (commit 4291c03)

## What was run

- `package/scripts/run_all.py` on a scratch copy (scratch venv with numpy, scipy, pyyaml, matplotlib): every `data/results/*.json` is byte-identical (sha256) to the committed file.
- `tests/test_cfrp_method.py`: 7 passed.
- Own probes: rescoring at the coverage the draft actually prescribes (95 % / 99 %, and at the plan's n = 10); a reading of D6(c)+D9 at a modelled hole; L2 split by material; coupon loads.
- Not checked: any published number against its source. All 719 entries are `fetch-summary`, 388 of them from one fetch only. Every verdict below holds only as far as those transcriptions do.

## Findings, in order of weight

**1. The laminate hole check as written is not the rule that was scored, and it has no defined read location.**
The scored rule (N-c) compares a gross-section nominal strain with the open-hole gross strength over the plain modulus. D6(c) says "at every checked point the laminate's in-plane strain", and within three diameters of a hole the open-hole value replaces the plain one. D9.2 says read the strain "at each check location". Neither says nominal or far-field. A converged FEA that models the hole (adr-0006 practice, adr-0019 D2) gives the concentrated strain, which then meets an allowable that already contains the concentration. That counts it twice, which adr-0019 D2 forbids.

| where the strain is read | r, design values, 12 open-hole cases | above 2.0 |
|---|---|---|
| hole edge (FEA peak) | 2.71 to 4.99 | 12 |
| 1 mm in | 1.98 to 2.37 | 11 |
| 2 mm in | 1.56 to 1.85 | 0 |
| 3 mm in | 1.39 to 1.65 | 0 |
| gross nominal (what was scored) | within 1.09 to 1.32 | 0 |

(Off-edge rows use the package's own point-stress field, `cfrplib.point_stress_ratio`.) D9.4 excludes "strain at a free edge" (a hole edge is one) but gives no stand-off distance. D9.4 also excludes ply ends, while D6(c) applies open-hole values at ply ends. The forged rule (D7c, net-section average) does not have this defect. The ticket asks how a laminate check enters an FEA result; for holes the draft does not say.

**2. The scored coverage is not the method's coverage.** Every r in C3 to C8 and C16 uses 90 % coverage (`cases.yaml` `design.coverage`). D6(b) and D7(a) prescribe 99 % (legs, pelvis) or 95 %. The draft quotes the 90 % figures as the method's: "1.09 to 1.32" (D6a), "16 of 16, 15 within 2.0" (D6e), "1.13 to 1.62" (D7c), "9 of 12, 8 to 13 %" (D6c). Rescored (published coupon counts / n = 10):

| quantity | 90 % (scored) | 95 % | 99 % |
|---|---|---|---|
| own coupons, 24 | 1.09-1.32 | 1.13-1.40 / 1.16-1.40 | 1.20-1.61 / 1.25-1.62 |
| hard stands in, 16: max, count above 2 | 2.51, 1 | 2.68, 2 / 2.55, 1 | 3.07, 4 / 2.85, 2 |
| forged, 21: range, count above 2 | 1.13-1.62, 0 | 1.19-1.76, 0 / 1.15-1.65, 0 | 1.31-2.09, 2 / 1.24-1.90, 0 |

No case drops below 1.00, so the safe side holds. The quoted numbers and the D6(e) count are wrong for the method as written.

**3. Errors in the draft amendment and coupon plan (C15).**
- "Every number in it is one of C2 to C14" is false: D10's 63 % / 49 %, 6 coupons and 10 % scatter; D7(e)'s "17 to 19 %" modulus scatter; among others.
- "Overpredicts by up to 23 %" (D6a, Rejected options) is r = 0.77, an overprediction of 30 %. "By up to 22 %" for r = 0.78 is 28 %. "Up to 17 %" for r = 0.83 is 20 %.
- D6(c): "8 to 13 % above" for working/first-ply ratios of 1/0.87, 1/0.92, 1/0.90 is 9 to 15 %.
- Frame capacity: "about 46 kN for a 25 x 2 mm strip of a strong laminate" (Consequences) and "about 50 kN for standard strips" (coupon plan). The package's own C13 gives 71.3 kN for the hard laminate and 53.8 kN for forged compression. D6(a) cuts coupons along the fibre-rich direction, so a 50 %-zero laminate needs the 71 kN case.
- D7(a) asks for strips "wider than three chip lengths" (3 x 50.8 = 152 mm) as one of two options. The coupon plan and C13 use 38 mm, and `cases.yaml` calls 38 mm "about three chip widths" (chips are 8.4 mm wide, so 38 mm is 4.5). The forged coupon width is not specified in any usable way.
- The coupon plan says a 99 %-class part at 15 % scatter can go to 18 coupons (0.49). D6(b) calls anything below 0.50 starved, so 18 does not cure it.
- D6(c) checks only strain along fibre directions. The proposal's L3 included a laminate shear strain against a tested shear strain; the draft dropped it, and dropped the shear coupon, without saying so. No shear, biaxial or off-axis case was scored.

**4. Scorer commitments not delivered.** The approved proposal lists S3 counts (a) to (c) and approach G2 (strain-limit fatigue, "scored beside G1"). Neither appears in claims, scripts or draft. The ticket's scorer requires "usable by one person with hobby layup quality"; the package shows no hobby-layup scatter (C14 admits this) and no S3 comparison.

**5. Ticket bar.** For plain (unnotched) laminate strength and for forged strips the bar is met on the data read, with these limits: the laminate evidence that is not the coupons themselves is the hard-to-softer transfer (not D6a's own-coupon rule); on mean values that transfer is unsafe in 5 of 16; the forged net-section-with-notched-coupon form (F1n) was introduced after F1 failed in compression (the approved F1 had no notched coupon), so its 6 compression hole or notch results are not blind.

Frozen items: metal factors, adr-0019 file and Joe's sheet are untouched. No crossing found. C4 mislabel: for IM7/MTM45-1 `Xt` and `Xtx` in `cases.yaml` are the same cross-ply-backed entry, so 6 of its "one-direction strip" cases use no one-direction strip.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: 24 laminate and 23 forged cases, none skipped. |
| C2 | upheld | Rerun: theory/measured modulus 0.961 to 1.048 over 12. |
| C3 | weakened | Numbers reproduce. "Max-stress is no better" is half true: on design values its median is 1.78 vs 2.21 and 3 vs 7 are above 2; it is worse only on S1 (min 0.97 vs 1.01). |
| C4 | weakened | Unsafe conclusion holds (IM7/8552 alone: 5 of 6 below 1 on means, 4 of 6 on design). But MTM45-1 has no one-direction input: both variants use the same cross-ply entry, so half of the pooled "one-direction strip" counts are mislabelled and the two variants are not independent. |
| C5 | upheld | 0.95 to 1.04 mean, 1.09 to 1.32 design, reproduced. Circular by construction, as the claim says; it holds at 90 % coverage only (99 %: up to 1.62). |
| C6 | upheld | 0.87 to 2.90, three below 1, reproduced at 90 %. At 99 % coverage one or two are below 1. |
| C7 | upheld | (a) to (d) reproduce: 1.02 to 2.51; 0.85 to 1.22; 1.71 to 2.57; d0 0.71 to 1.12 mm. (a) at the method's 99 % has 4 of 16 above 2 (2 at n = 10). |
| C8 | weakened | Numbers reproduce. (c) is a post-hoc form chosen after plain net section failed in compression on these same cases; 3 of 21 below 1 on means; design margin carries it. At 99 % with published n, 2 of 21 exceed 2.0. |
| C9 | upheld | 25 families, CV 0.03 / 0.08 / 0.19, reproduced. |
| C10 | upheld | 500/300 = 1.67 and 192/257 = 0.75 from the entries; the maker-test entry is itself marked indicative only. |
| C11 | weakened | Arithmetic reproduces (0.094, 0.070, 0.051). No labelled tension failure exists; the reversed slope is set by the one "outcome not clear" point; the "independent" T650 survivors are all at or below 2.3e5 cycles with residual (post-fatigue) strength as denominator, which inflates r if residual is below static. No independent failure point; nothing past 1e6. |
| C12 | upheld | k(10) = 2.355 and the table reproduce; the tolerance factor passes the Monte Carlo test. |
| C13 | upheld | Loads and counts reproduce (45.8 / 30.0 / 71.3 / 42.6 / 53.8 kN). The "about 46-50 kN frame" drawn from them elsewhere is wrong (see C15). |
| C14 | untested | "Not found" statements cannot be checked from the package; the quoted wet-layup and Tg numbers match their entries (limit 24 to 26 C reproduces), sources not opened. |
| C15 | refuted | "Every number is one of C2 to C14" is false; percent errors (23/30, 22/28, 8-13/9-15); frame capacity 46 kN against its own 71.3 kN; D6(c)+D9 hole check is double-counting or undefined (r up to 4.99); 90 % results quoted for a 95/99 % method; forged coupon width contradictory. |
| C16 | weakened | Bar met for plain strength and forged at 90 % (15/16, 21/21). At the method's 99 % with published n: 12/16 and 19/21. For holes the scored rule is not the written check. Transfer and F1n caveats above. |

## Checks that would settle the open items

- State the hole read (nominal section strain with the hole suppressed, or a fixed stand-off) and score exactly that, on a hole diameter or width other than 6.35/38.1 mm.
- Rerun `score_laminates.py` and `score_forged.py` at 95 % and 99 % coverage and quote those.
- Score D6(c) on one published shear or biaxial case.
