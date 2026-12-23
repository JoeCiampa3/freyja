# dg-011-cfrp-method: claims (after round 3)

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each
(`python <script>.py`; `python run_all.py` runs all eight in order). Results are in `package/data/results/`; the counts and extremes
quoted below are gathered in `claims_numbers.json` by `claims_numbers.py`. The scripts need the repository's `requirements.txt`
(numpy, scipy, pyyaml, matplotlib) and read only files inside `package/`.

**Sources and tags.** Every published number is an entry in `package/data/sources/*.yaml` (747 entries, 354 of them returned
identically by a second fetch). **All of them are `fetch-summary`**: read through a summarising fetch, never
from the raw file, because the hosts are blocked for direct download here. Where a source table came through garbled the entry
says so. `[design]` marks this goal's own choices; they are in `package/data/cases.yaml` (`design`, `fatigue`, `coupon_plan`) and
in `proposal.md` (the scorer). `unsourced` marks a statement with no source read.

**The measure.** r = measured mean failure stress in the published test / the stress the rule predicts. Below 1.00 the rule is
unsafe on that case; above 2.0 it is more than twice too conservative (the scorer's S1 and S2, `proposal.md`). "Average values"
feeds the rule with coupon means. "Design values" feeds it with mean x (1 - k x CV): k the exact one-sided tolerance factor for
the published coupon count at 90 % coverage and 95 % confidence, CV never below 6 % `[design]`. Where a count was not read, 6 is
assumed `[design]`. A case that a rule was fitted to is left out of that rule's tally.

**Coverage (changed in round 2).** 90 % is what the approved proposal fixed for the scorer, and C3 to C8 quote it. The draft
amendment prescribes 95 % and 99 % (adr-0019's two reliability classes). C18 gives every design-value score at all three, each
with the published coupon counts and with the plan's 10. "Predicts x % too much" always means 1/r - 1, computed by
`claims_numbers.py` (`predicts_too_much_by_up_to`).

**Textbook forms used without a source read** (`unsourced`): the Tsai-Wu interaction term F12* = -0.5, the isotropic
finite-width factor for a centred hole (Heywood form), the stress field beside a hole in an orthotropic plate (Konish and Whitney)
and in an isotropic one (Kirsch), the orthotropic stress concentration (Lekhnitskii). The tests check their limits, not a source.

**Corrected after review 3, the last round, and not refereed:** C7 note on the modulus, C8(e), C15, C16, C18 (one-modulus rows
at 10 coupons), the coupon plan's forged strain reading and two of its sentences, D6(e)'s reverse-transfer percentages. See
`responses/response-3.md`.

**Changed since round 2:** C5, C8, C13, C14, C15, C16, C17, C18, C19 reworded or extended (hole read scored as worded; one
modulus; all four hardener entries; the rows missing from the coverage sweep). Reviews 1 and 2 are answered point by point in
`responses/response-1.md` and `responses/response-2.md`.

**The cases** (fixed in `cases.yaml` before any rule was run; none dropped): two unidirectional carbon/epoxy prepregs from the NCAMP
public database, IM7/8552 (autoclave) and IM7/MTM45-1 (vacuum bag and oven only), each as three laminates (quasi-isotropic
25/50/25, soft 10/80/10, hard 50/40/10) in four tests (plain tension, plain compression, open-hole tension, open-hole compression,
6.35 mm hole in a 38.1 mm strip): 24 laminate cases. Forged carbon: Feraboli et al. 2009, prepreg chips 50.8 x 8.4 mm compression
moulded, 25 families of 7 strips: 23 cases after the two coupon families. No woven-fabric laminate, no wet layup and no home-made
forged data set with both coupons and scatter was found (C14).

## What the published data say about the candidate rules

- **C1. The cases.** `score_laminates.py` runs 24 laminate cases; `score_forged.py` 23 forged cases; none is skipped
  (`laminates.json` `cases`, `forged.json` `cases`).
- **C2. Laminate theory gets stiffness right to about 5 %.** Predicted over measured laminate modulus across the 12
  material-laminate-sense combinations: 0.96 to 1.05 (`claims_numbers.json`, `theory_over_measured_modulus`).
- **C3. Textbook first ply failure is safe only with design values, and then wasteful.** Tsai-Wu on every ply, ply strengths from
  the source's ply coupons, 12 unnotched cases: on average values r = 0.87 to 2.60, three cases below 1.00 (all compression); on
  design values 1.01 to 3.76, median 2.21, seven cases above 2.0 (`first ply tsai-wu, unnotched`). The maximum-stress form on design
  values is less wasteful but unsafe on one case: 0.97 to 3.02 (`first ply max-stress, unnotched`).
- **C4. The fibre-strain shortcut is unsafe.** Only IM7/8552 has a one-direction strip value; for IM7/MTM45-1 the only fibre
  strength read is one backed out of a cross-ply laminate (`cases.yaml`, `one_direction_strip`). So: (a) one-direction strip,
  IM7/8552, 6 unnotched cases: r = 0.77 to 1.08 on average values, five below 1.00, predicting up to 30 % too much; 0.87 to 1.27 on
  design values, four below 1.00 (`fibre strain, one-direction strip, materials that have one`). (b) Cross-ply-backed value, both
  materials, 12 cases: 0.83 to 1.37 on average values, seven below 1.00; 0.97 to 1.83 on design values, three below 1.00
  (`fibre strain, cross-ply-backed value, all materials`). The two variants share the MTM45-1 rows and are not independent.
- **C5. A laminate's own coupons.** Rule: failure strain = coupon strength / coupon modulus, applied through the theory modulus.
  On average values r = 0.95 to 1.04 over the 24 cases (the spread is the theory's modulus error of C2, 16 cases below 1.00 by up
  to 5 %); on design values 1.09 to 1.32, none below 1.00, none above 2.0 (`own coupons, all 24`). These cases are the coupons
  themselves, so this shows the statistical margin covers the stiffness error; it is not a prediction of an unseen case. This
  scoring uses the measured compression modulus for the compression cases. The draft's rule and coupon plan measure the tension
  modulus only; scored that way (C18): 1.09 to 1.21.
- **C6. Factor 2 against first ply cracking.** Working stress = own-coupon design value / 2. Textbook first-ply stress on average
  values over that working stress, 12 unnotched cases: 0.87 to 2.90; below 1.00 in three, all tension, all IM7/MTM45-1
  (0.87, 0.92, 0.90), whose transverse ply strength is 7.59 ksi with 17 % scatter (`first_ply_over_working`).
- **C7. One laminate standing in for another.**
  (a) The hard laminate's coupon values used for the quasi-isotropic and soft laminates, plain and open-hole, 16 cases: on design
  values r = 1.02 to 2.51, none below 1.00, one above 2.0 (IM7/MTM45-1 soft, open-hole compression); on average values 0.88 to
  1.98, five below 1.00 (`hardest laminate stands in, 16`).
  (b) The quasi-isotropic laminate's values used for the hard laminate, 8 cases: 0.74 to 1.05 on average values, six below 1.00;
  0.85 to 1.22 on design values, three below 1.00.
  (c) Holes by the metal habit (own plain strength over the full stress concentration with the finite-width factor), 12 cases:
  1.45 to 2.11 on average values; 1.71 to 2.57 on design values, five above 2.0.
  (d) Holes by a fitted distance in from the edge (point stress): the distance fitted per material, laminate and sense ranges
  0.71 to 1.12 mm over eight fits (`d0_mm`); carried from the quasi-isotropic laminate to the other two it gives 0.83 to 1.30 on
  average values and 0.93 to 1.56 on design values, one below 1.00.
  (a) to (d) use the measured compression modulus for compression cases. With the tension modulus for every check, as the draft
  has it (`one_modulus`): (a) 0.88 to 1.88 on average values, five below 1.00, and 1.02 to 2.38 on design values; (b) 0.71 to
  1.05 on average values, six below 1.00 (41 % too much), and 0.81 to 1.22 on design values, three below 1.00 (23 %).
- **C8. Forged carbon.** Rules predict the gross failure stress of strips with a hole (14 cases) and of plain strips of another
  thickness or width (9 cases) from the 4.19 mm x 38.1 mm coupon families.
  (a) Metal habit (plain strength over 3 with the finite-width factor): 1.79 to 3.24 on average values, 2.14 to 4.31 on design
  values; all 14 above 2.0.
  (b) Plain coupon, stress on the net section: tension holes 1.01 to 1.22 on average values (8 cases, none below 1.00);
  compression holes 0.78 to 0.96 on average values (6 of 6 below 1.00) and 0.93 to 1.15 on design values (2 below 1.00).
  (c) Plain coupon and a coupon with the largest hole tested (12.7 mm in 38.1 mm), allowable = the smaller of the plain value and
  the notched net-section value: 21 predictive cases, 0.90 to 1.30 on average values (3 below 1.00: the thinnest strip, the widest
  strip and the narrowest strip in compression); 1.13 to 1.62 on design values, none below 1.00, none above 2.0
  (`plain and notched coupon, all predictive cases`).
  (d) A narrow strip is weaker in compression: 12.7 mm wide gives 0.74 of the 38.1 mm value (chips are 50.8 mm long).
  (e) Form (c) is not the approved proposal's F1, which had the plain coupon only. The notched coupon was added after (b) was
  seen to fail in compression on these cases. It governs in all 9 predictive compression cases (5 holes, 4 plain strips) and in
  none of the 12 tension cases (`notched_coupon_binds`). So the 12 tension cases are the approved F1 unchanged and blind: 0.90 to
  1.22 on average values (2 below 1.00), 1.20 to 1.62 on design values. The 9 compression cases, 0.95 to 1.30 on average values
  and 1.13 to 1.56 on design values, are the ones that shaped the rule: the part of (c) that is new has no blind test.
- **C9. Forged scatter.** Strength CV over the 25 families: 3 % to 19 %, median 8 %; the 1.93 mm strips 19 % in tension
  (`forged.json`, `strength_cv`, `thin_cv`). Modulus CV of the 11 families that print one: 5 to 19 %
  (entries `feraboli-2009-notched.*.modulus-cv`, `feraboli-2010-defects.modulus-cv`).
- **C10. Two traps for forged carbon.** A maker's sheet (HexMC-i M77) prints flexure 500 MPa and tension 300 MPa: 1.67
  (`flexure_over_tension_hexmc_datasheet`). The one home-process tension figure read (192 MPa, Easy Composites, no test standard,
  its aluminium control read low) is 0.75 of the reference family's 257 MPa (`home_made_over_feraboli`).

## The fatigue line

- **C11. The two slopes are fitted to one data set and tested by nothing independent that failed.** `score_fatigue.py`, 17 points
  for an AS4/3501-6 open-hole laminate (DOT/FAA/AR-01/24, one fetch, stacking sequence not read, shares of "about" 50 and 60 ksi):
  5 labelled failures, 3 points whose outcome the fetch did not make clear, 9 survivors (`failure_classes`). No labelled failure is
  in tension-tension. Slopes needed: 0.094 per decade (reversed; set by one of the unclear points, counted as a failure), 0.070
  (compression only), 0.051 (tension only, if its two unclear points were failures); chosen 0.10 and 0.06 `[design]`. Against the
  chosen lines the 8 failure or unclear points have r = 1.05 to 1.27, which the fit guarantees; 4 of 9 survivors lie on or above
  the line. Other evidence, none of it a failure: 8 survivors of another material (T650/5320 open-hole compression), all at or
  below 2.3e5 cycles, scored against the residual strength printed after cycling, not the static strength, which raises r if
  cycling had weakened them: 1.03 to 1.29; a published fibre function for T300/5208 has slope 0.033, below 0.06; forged HexMC
  survived 1e6 cycles at 42 % (line with the 0.40 cap: 0.40). The largest cycle count in any point read is 1e6; adr-0019's lives
  are 1e6, 5e7 and 1e8. After the factor 1.5 the lines allow 0.43 / 0.27 of the design value at 1e6, 0.36 / 0.15 at 5e7 and
  0.35 / 0.13 at 1e8 (`fatigue.json`, `lives`).

## Coupons

- **C12. Coupon count against usable strength.** `basis_table.py`: design value as a share of the mean at 10 coupons: 0.86 / 0.76 /
  0.65 at 5 / 10 / 15 % scatter for 90 % coverage; 0.83 / 0.71 / 0.56 for 95 %; 0.76 / 0.60 / 0.40 for 99 %. At 6 coupons and
  10 % scatter: 0.70 / 0.63 / 0.49. At 18: 0.80 / 0.75 / 0.66. At 15 % scatter in
  the 99 % class: 0.40 with 10 coupons, 0.49 with 18, 0.54 with 30. Published scatter: laminates 1.95 to 9.32 % (median 4.6 %), forged
  3 to 19 % (median 8 %) (`basis.json`).
- **C13. Coupon loads.** `basis_table.py`: a 25 x 2 mm strip of the strongest published quasi-isotropic laminate fails at 45.8 kN
  in tension and 30.0 kN in compression; a 15 x 1.5 mm strip at 20.6 and 13.5 kN; the hard laminate at 71.3 kN (25 x 2 mm). A
  38 x 4 mm forged strip at 42.6 kN in tension and 53.8 kN in compression (strongest published families). The hole-size series' own unnotched strip (929 MPa) is a little stronger than the NCAMP
  quasi-isotropic one: 46.5 kN at 25 x 2 mm (`load_kN_hole_series_unnotched`). The hard laminate on a 15 x 1.5 mm strip: 32.1 kN. So a 50 kN frame
  covers quasi-isotropic standard strips and hard small strips, not hard standard strips (71.3 kN) and not the 38 x 4 mm forged
  strip (53.8 kN; 3.7 mm is the thickest it reaches); a 100 kN frame covers all four (`coupon_plan.json`, `frames`,
  `forged_thickness_limit_mm`). Per laminate 5 coupon types x 10 = 50 coupons; per forged wall thickness 4 types x 10 = 40.

## What was not found

- **C14. Gaps that bear on Joe's process.** No coefficient of variation for wet or hand layup was read from any source; one paper
  gives wet layup with vacuum bag at 58 to 76 % of autoclave prepreg strength on the same nominal laminates, with fibre volume 31
  to 32 % against 44 to 45 % and voids 4.8 to 6.8 % (`wet_layup_over_autoclave`, single fetch); interlaminar shear falls about
  7 % per 1 % of voids up to about 4 % (teaching page quoting Judd and Wright, single fetch). No S-N data past 1e6 cycles, no
  fatigue data for interlaminar or bonded modes, no woven-fabric laminate set with ply and laminate data together, no published
  design-code factors (the Germanischer Lloyd section could not be read), and no World-Wide Failure Exercise data were obtained.
  One room-temperature laminating resin prints dry glass transition onsets of 46.7 to 53.9 C for its four hardeners
  (`west-105.tg-onset.205/206/207/209`, `resin`). The margin entry read (28 C) is below the *wet* glass transition; no wet value
  was read. Applying the margin to the dry onsets gives 18.9 to 26.1 C, which is therefore an upper bound on the limit.

## The method and the coupon plan

- **C15.** `0019-amendment-cfrp-draft.md` is the method as a draft amendment (D6 to D10) and `coupon-plan.md` the coupon plan.
  Each scored number in the draft carries its claim id and the plan cites C12 and C13 for its tables; numbers tagged `[design]`
  are choices and have no claim. Revised after
  review 2: the hole read is scored as the strain read D6(c) words (C17); the check names one modulus, the tension coupon's, and
  is scored with it (C18); D6(g) applies the margin to the wet glass transition and uses all four hardener entries (C14); D7(c)
  says what is read away from a notch and that only axial strips were scored; D8 says the fatigue line has no reliability term
  of its own; scores of adopted rules are at all three coverages and rejected ones are labelled 90 %.
- **C16. The ticket's bar.** "Promising" asks for a method that, on at least three published laminate cases and one forged case,
  predicts failure on the safe side and not more than about twice too conservatively. On cases a rule was not fitted to, on
  design values with the published counts (`coverage.json`, `hole_size.json`):

  | rule | 90 % | 95 % | 99 % |
  |---|---|---|---|
  | hard laminate stands in, 16 cases, tension modulus as the draft has it: within 1.00 to 2.0 | 15 (max 2.38) | 15 (2.54) | 14 (2.91) |
  | the same with a separate compression modulus | 15 (2.51) | 14 (2.68) | 12 (3.07) |
  | forged, plain and notched coupon, 21 cases | 21 (1.62) | 21 (1.76) | 19 (2.09); 21 (1.90) at 10 coupons |
  | hole of another size, the two reads of D6(c), 4 cases | 4 (1.35) | 4 (1.42) | 4 (1.59) |

  None is below 1.00 at any coverage. On average values the transfer is unsafe in 5 of 16 and the forged rule in 3 of 21, so in
  both the design margin is doing part of the work. The draft's core laminate rule (own coupons, C5) is inside the band on 24 of
  24 at every coverage, but those are its own coupons. The independent laminate evidence is the stand-in transfer, which the
  draft treats as a stopgap, and one hole-size series: one laminate, tension. Nine of the 21 forged cases, all the compression
  ones, informed the rule's form; the 12 blind ones are tension and equal the approved plain-coupon rule (C8e). No shear, two-axis, bending, curved or compression hole-size case was read. So the bar is met on
  design values at the scorer's 90 % for plain strength by transfer, for forged strips and for holes in tension, and nothing
  tests the rule on a load that is not along the strip.

## Added in round 2

- **C17. Holes of a size the coupon did not have.** `score_hole_size.py`: IM7/8552 quasi-isotropic, 4 mm thick, holes 3.2, 12.7,
  25.4 and 50.8 mm in strips five diameters wide, predicted from the unnotched strip and the 6.35 mm hole strip of the same series
  (Wisnom, Hallett and Soutis 2010 Table 1; Xu, Wisnom and Hallett 2014 Table 2; the four smaller sizes returned identically by
  both). The stand-off read is scored as D6(c) words it: the largest strain along any fibre direction (0, +45, -45, 90) on the
  line d0 in from the edge, searched round the hole in the closed-form isotropic field (`cfrplib.hole_fibre_strain`, laminate
  Poisson ratio 0.315 from the theory), against the plain failure strain. The governing point is at the side of the hole, in the
  0 degree fibres, in all four cases. d0 that makes this read reproduce the coupon: 0.56 mm (`fit_d0_strain`).
  (a) The coupon's open-hole value used for any hole ("nominal"): r = 1.10 for the smaller hole; 0.86, 0.76, 0.75 for the larger
  ones on average values, predicting 16 to 34 % too much; on design values still below 1.00 on two of the four at 90 % and
  95 %, and on one at 99 % with 10 coupons.
  (b) The stand-off read: 1.024, 1.001, 1.031 for the three larger holes on average values; 0.86 for the smaller one (16 % too
  much).
  (c) The two reads of D6(c) together (nominal up to the coupon's hole, stand-off above): 1.00 to 1.10 on average values; on
  design values 1.17 to 1.59 across the three coverages and both counts, none below 1.00, none above 2.0.
  (d) The textbook stress form (stress along the load on the net section against the plain strength, its own d0 = 0.66 mm) gives
  nearly the same: 1.021, 0.999, 1.030 and 0.875. But the two d0 are not interchangeable: the stress form's 0.66 mm used in the
  strain read gives r = 0.95 on the coupon it was fitted to (`d0_stress_form_used_in_the_strain_read_r_on_the_coupon`).
  (e) The misreading review 1 found possible in the first draft, the open-hole design value against the stress in the hole's own
  field, on the 6.35 mm coupon at 90 % coverage: 3.83 times too careful at the edge, 2.29 at 1 mm in, 1.58 at 3 mm in
  (`open_hole_value_read_in_the_hole_field`).
  Limits: one laminate, tension only, strips always five diameters wide; the field is closed-form, not an FEA of the coupon as
  D6(c) prescribes for other laminates. No compression hole-size series was read.
- **C18. Design-value scores at the coverage the draft prescribes.** `score_coverage.py`, `coverage.json`; 90 / 95 / 99 % with the
  published counts unless stated.
  Adopted rules. Own coupons, 24: 1.09 to 1.32 / 1.13 to 1.40 / 1.20 to 1.61 (1.62 at 10 coupons). Hard laminate stands in, 16: max
  2.51 / 2.68 / 3.07, above 2.0 in 1 / 2 / 4 (1 / 1 / 2 at 10 coupons). Forged, plain and notched, 21: 1.13 to 1.62 / 1.19 to
  1.76 / 1.31 to 2.09 with 0 / 0 / 2 above 2.0 (none at 10 coupons, max 1.90).
  The same two laminate rules with the tension modulus for every check, which is what the draft's coupon plan measures
  (`tension_modulus_for_every_check`): own coupons 1.09 to 1.21 / 1.13 to 1.29 / 1.20 to 1.49; hard stands in 1.02 to 2.38 /
  1.05 to 2.54 / 1.12 to 2.91 with 1 / 1 / 2 above 2.0. None below 1.00. At 10 coupons
  (`tension_modulus_for_every_check_plan_count`): own coupons tops 1.24 / 1.33 / 1.54; hard stands in max 2.29 / 2.41 / 2.70 with
  1 / 1 / 2 above 2.0; none below 1.00.
  Rejected rules. First ply Tsai-Wu, 12: max 3.76 / 4.23 / 5.53, 7 above 2.0 each time. First ply max-stress: 0.97 to 3.02 (1
  below 1.00) / 1.01 to 3.41 / 1.10 to 4.57. Fibre strain, one-direction-strip column (12 rows, see C4): 4 / 3 / 2 below 1.00;
  cross-ply-backed: 3 / 0 / 0 below 1.00, 0 / 0 / 2 above 2.0. Quasi-isotropic values for the hard laminate, 8: 3 / 2 / 1 below
  1.00. Point-stress distance carried from the quasi-isotropic laminate, 8: 1 / 1 / 0 below 1.00. Holes by full peak, laminates,
  12: 5 / 8 / 9 above 2.0. Forged plain-coupon net section at compression holes, 6: 2 / 1 / 0 below 1.00. Forged full peak, 14:
  all above 2.0, max 4.31 / 4.67 / 5.57.
  Working strain above the textbook first-ply strain (C6) by up to 15 % at 90 %, 12 % at 95 %, 4 % at 99 %
  (`working_strain_above_first_ply_by_up_to`). Not in the sweep: C7(c)'s average-value figures and every average-value score
  (coverage does not enter them); the forged point-stress variants; the fatigue lines.
- **C19. Usability counts (the scorer's S3 a to c).** Authored counts in `cases.yaml` `usability`, each with what it counts
  `[design]`: properties to measure / of those needing strain reading or a compression fixture / steps per check after the solve.
  First ply: 9 / 7 / 3. Fibre strain: 6 / 5 / 2. Own-laminate coupons (the draft): 6 per laminate / 3 / 2, which holds because
  the draft's check uses one modulus, the tension coupon's, and C18 scores it that way; with a compression modulus measured too
  it would be 7 / 4 / 2. Forged, plain and
  notched: 5 / 3 / 2. Fatigue lines and the strain cap: 0 / 0 / 1. The draft's laminate rule measures fewer things with special
  equipment than either ply-based rule, but measures them again for every laminate. S3(d) is C12. Hobby layup quality itself
  was not scored: no scatter for it was found (C14), so the method carries the 6 % floor, the starved line and the advice to
  break the first panel's coupons before laying up the rest.
- **C20. G2, one strain cap for every life.** `score_fatigue.py`, `g2`: the cap set where the with-compression line stands at
  1e8 cycles (0.20 of the static design value) `[design]`. At the 8 failure or unclear points r = 2.5 to 4.5, all above 2.0; G1's
  lines give 1.05 to 1.27 there, by fit. At adr-0019's lives G1 allows 3.2 (pull only) and 2.0 (with push) times the cap at 1e6,
  2.7 and 1.15 at 5e7, 2.6 and 1.0 at 1e8. G2 is safe and simpler and fails the "twice" bar wherever the life is short.
