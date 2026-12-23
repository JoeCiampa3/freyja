# dg-011-cfrp-method: claims (round 1)

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each
(`python <script>.py`; `python run_all.py` runs all six in order). Results are in `package/data/results/`; the counts and extremes
quoted below are gathered in `claims_numbers.json` by `claims_numbers.py`. The scripts need the repository's `requirements.txt`
(numpy, scipy, pyyaml, matplotlib) and read only files inside `package/`.

**Sources and tags.** Every published number is an entry in `package/data/sources/*.yaml` (719 entries, 331 of them returned
identically by a second, differently worded fetch). **All of them are `fetch-summary`**: read through a summarising fetch, never
from the raw file, because the hosts are blocked for direct download here. Where a source table came through garbled the entry
says so. `[design]` marks this goal's own choices; they are in `package/data/cases.yaml` (`design`, `fatigue`, `coupon_plan`) and
in `proposal.md` (the scorer). `unsourced` marks a statement with no source read.

**The measure.** r = measured mean failure stress in the published test / the stress the rule predicts. Below 1.00 the rule is
unsafe on that case; above 2.0 it is more than twice too conservative (the scorer's S1 and S2, `proposal.md`). "Average values"
feeds the rule with coupon means. "Design values" feeds it with mean x (1 - k x CV): k the exact one-sided tolerance factor for
the published coupon count at 90 % coverage and 95 % confidence, CV never below 6 % `[design]`. Where a count was not read, 6 is
assumed `[design]`. A case that a rule was fitted to is left out of that rule's tally.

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
  design values 1.01 to 3.76, median 2.21, seven cases above 2.0 (`first ply tsai-wu, unnotched`). The maximum-stress form is no
  better (0.97 to 3.02 on design values).
- **C4. The fibre-strain shortcut is unsafe.** Fibre-direction strain against the one-direction strip's failure strain: on
  average values r = 0.77 to 1.37, seven of 12 below 1.00; on design values 0.87 to 1.83, four below 1.00. With the ply value
  backed out of a cross-ply coupon instead: three of 12 below 1.00 on design values, lowest 0.97 (`fibre strain ...`).
- **C5. A laminate's own coupons.** Rule: failure strain = coupon strength / coupon modulus, applied through the theory modulus.
  On average values r = 0.95 to 1.04 over the 24 cases (the spread is the theory's modulus error of C2, 16 cases below 1.00 by up
  to 5 %); on design values 1.09 to 1.32, none below 1.00, none above 2.0 (`own coupons, all 24`). These cases are the coupons
  themselves, so this shows the statistical margin covers the stiffness error; it is not a prediction of an unseen case.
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
- **C9. Forged scatter.** Strength CV over the 25 families: 3 % to 19 %, median 8 %; the 1.93 mm strips 19 % in tension
  (`forged.json`, `strength_cv`, `thin_cv`).
- **C10. Two traps for forged carbon.** A maker's sheet (HexMC-i M77) prints flexure 500 MPa and tension 300 MPa: 1.67
  (`flexure_over_tension_hexmc_datasheet`). The one home-process tension figure read (192 MPa, Easy Composites, no test standard,
  its aluminium control read low) is 0.75 of the reference family's 257 MPa (`home_made_over_feraboli`).

## The fatigue line

- **C11. The two slopes are the smallest round values that keep the read failure points safe.** `score_fatigue.py`, 17 points for
  an AS4/3501-6 open-hole laminate (DOT/FAA/AR-01/24, one fetch, stacking sequence not read, shares of "about" 50 and 60 ksi):
  slopes needed 0.094 per decade (reversed, counting one unclear point as a failure), 0.070 (compression only), 0.051 (tension
  only, if two unlabelled points were failures); chosen 0.10 and 0.06 `[design]`. Against the chosen lines the 8 failure or unclear
  points have r = 1.05 to 1.27; 4 of 9 survivors lie on or above the line. Independent of the fit: 8 survivors of another material
  (T650/5320 open-hole compression, stress over the residual strength printed beside it) give r = 1.03 to 1.29; a published fibre
  function for T300/5208 has slope 0.033, below 0.06; forged HexMC survived 1e6 cycles at 42 % (line with the 0.40 cap: 0.40).
  The largest cycle count in any point read is 1e6; adr-0019's lives are 1e6, 5e7 and 1e8. After the factor 1.5 the lines allow
  0.43 / 0.27 of the design value at 1e6, 0.36 / 0.15 at 5e7 and 0.35 / 0.13 at 1e8 (`fatigue.json`, `lives`).

## Coupons

- **C12. Coupon count against usable strength.** `basis_table.py`: design value as a share of the mean at 10 coupons: 0.86 / 0.76 /
  0.65 at 5 / 10 / 15 % scatter for 90 % coverage; 0.83 / 0.71 / 0.56 for 95 %; 0.76 / 0.60 / 0.40 for 99 %. At 6 coupons and
  10 % scatter: 0.70 / 0.63 / 0.49. At 18: 0.80 / 0.75 / 0.66. Published scatter: laminates 1.95 to 9.32 % (median 4.6 %), forged
  3 to 19 % (median 8 %) (`basis.json`).
- **C13. Coupon loads.** `basis_table.py`: a 25 x 2 mm strip of the strongest published quasi-isotropic laminate fails at 45.8 kN
  in tension and 30.0 kN in compression; a 15 x 1.5 mm strip at 20.6 and 13.5 kN; the hard laminate at 71.3 kN (25 x 2 mm). A
  38 x 4 mm forged strip at 42.6 kN in tension and 53.8 kN in compression (strongest published families). Per laminate 5 coupon
  types x 10 = 50 coupons; per forged wall thickness 4 types x 10 = 40 (`coupon_plan.json`).

## What was not found

- **C14. Gaps that bear on Joe's process.** No coefficient of variation for wet or hand layup was read from any source; one paper
  gives wet layup with vacuum bag at 58 to 76 % of autoclave prepreg strength on the same nominal laminates, with fibre volume 31
  to 32 % against 44 to 45 % and voids 4.8 to 6.8 % (`wet_layup_over_autoclave`, single fetch); interlaminar shear falls about
  7 % per 1 % of voids up to about 4 % (teaching page quoting Judd and Wright, single fetch). No S-N data past 1e6 cycles, no
  fatigue data for interlaminar or bonded modes, no woven-fabric laminate set with ply and laminate data together, no published
  design-code factors (the Germanischer Lloyd section could not be read), and no World-Wide Failure Exercise data were obtained.
  Two room-temperature laminating resins print glass transition onsets of 52 and 54 C (`resin`); less the 28 C margin that is
  24 to 26 C.

## The method and the coupon plan

- **C15.** `0019-amendment-cfrp-draft.md` is the method as a draft amendment (D6 to D10); every number in it is one of C2 to C14.
  `coupon-plan.md` is the coupon plan; its counts and loads are C12 and C13.
- **C16. The ticket's bar.** "Promising" asks for a method that, on at least three published laminate cases and one forged case,
  predicts failure on the safe side and not more than about twice too conservatively. On cases the rule was not fitted to: the
  transfer form of the laminate rule (C7a) meets it on 15 of 16 cases and is 2.51 on the sixteenth; the forged rule (C8c) meets it
  on 21 of 21. The recommended laminate rule proper (own coupons, C5) is inside the band on 24 of 24, but those are its own
  coupons. No published case read here tests it on an unseen geometry (another hole size, two-axis load, a bent or curved part).
