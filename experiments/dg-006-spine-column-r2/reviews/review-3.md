# Athena review 3: dg-006-spine-column-r2 at d4c4410

## What I checked and how

Scratch copy only. I read the ticket, the proposal, all 39 claims in `package/claims.md`, `comparison.md` (top), `spine-design-spec.md` section 10 and the twist recommendation, and the data tables the claims cite. I read `reviews/review-2.md` after forming my own list.

**Reproduction.** I saved `package/data/` first, then reran `levels.py`, `reversal.py`, `column.py`, `retention.py`, `twist.py`, `sheaf.py`, `dynamics.py`, `leadcheck.py` (300 s), `parts.py` and `ringfit.py` in dependency order. I compared every output with a structural diff (1e-6 relative).

- 9 of 10 recomputed JSON files and all `*_tables.md` files are identical to the committed ones.
- `column.json` differs in 3 solver-noise values (equilibrium residual 1.5e-07 against 6e-06, 2.799 against 2.8) and one tie-break label (`at` L4/5 against L3/4). No claim number moves.
- `levels.py` ran from the four exported workbench meshes and reproduced `levels.json` exactly.
- `carryover.py` exits 2 as the claim says (round 1's package is not in the export). The 9 + 12 + 10 classification is therefore not rederived.
- `fullres_check.py` and the BodyParts3D regeneration step need the STL source, which is not in the export. They are not rerun.
- `report.md` and memo 121 are not in the export. I cannot judge them.
- Tests: 104 passed, 1 skipped, 1 failed (`test_rolling_crown_mismatch_is_nonzero_and_matches_round_1`, which needs round 1's `candidates.json`, absent from the export). I deselected the 12 `test_levels.py` tests; `levels.py` reproduces instead.

Reproducing a script is not validating its physics. These are my own checks.

| Check | Hand or independent number | Package number |
|---|---|---|
| Base yaw RMS with the base joint in the error vector (C22, C27) | 4.970 from `error_vector_deg` (10 entries) | 4.97 |
| Single joint T9/10 RMS (C25) | 2.1095 (9 entries) | 2.11 |
| HPC angle factor at 7.567 deg (C23) | 1.25 - 0.25 x 2.567/5 = 1.122 | 1.122 |
| US14 rated at 9.35 deg over drive torque on the T12/L1 pair (C23) | 28.2 x 1.0325 / 27.3 = 1.067 | 1.067 to 1.14 in `twist.json` |
| Cable factor with the 1215 N tendon gain at T9/10 on L2's front group (C25) | 2 x 8340 / (1.12 x (2416 + 1215)) = 4.10 | not computed anywhere |
| Cable factor with the 1630 N gain at T12/L1 | 3.68 | not computed anywhere |
| Pivot projected pressure standing at r_p 12 (C10) | formula in `leadcheck.py` `pivot_level` is N / projected annulus; a 1.5 x peak-contact factor is absent | 9.64 MPa |

## Findings the claims do not carry

1. **The junction Cardan to T12/L1 is excluded on a statement the data contradict.**
   - `spine-design-spec.md` section 10 says of `cardan_junction_t12l1`: "no sourced joint is rated for 27.3 N m at 9.35 deg (C23)".
   - `twist.json` `options.cardan_junction_t12l1.cardan.joints` says otherwise. On this pair length fits (88.1 mm against 67.2 US10, 68.0 HPC, 86.2 US14). US14's rated-at-angle over drive torque is 1.067 to 1.14, so it carries the torque on the package's own basis. I reproduced the 1.067.
   - US14 fails only the canal (lamina -1.45 mm at T10, body wall through at T12).
   - US10 is 0.58 to 0.62 of drive torque but 1.0 of the 16.9 N m twist load alone. That rating basis (cross-maker HPC factor, Ruland basis unstated) decides it.
   - So the "not buildable today" label on the most humanlike option (RMS 1.15, largest-level ratio 1.00, rib 10 error 0) rests on a rating basis and a canal clearance, not on "no joint is rated". The recommendation to take the single joint at T9/10 (RMS 2.11, ratio 2.63, rib 10 error 4.40 deg, the worst non-base rib error) in place of it depends on this.
   - Joe's order is movement first; the package's own table puts the T12/L1 Cardan first of the buildable-length options.
2. **The recommended single joint at T9/10 is not run through the cable gate.**
   - C25 states that tendons crossing T9/10 gain up to 1215 N (up to 1630 N at T12/L1) and kink 19.1 deg at 12 mm free length.
   - On L2's front group the peak of 2416 N plus 1215 N gives a factor of 4.10 by my arithmetic, against the 4.0 bar; at 1630 N it is 3.68, a fail.
   - No G5 cable or minimum-bend-radius check of the recommended option exists in the package. The ticket's "promising" condition requires every cable at or above its maker's minimum bend radius at full range.
   - The drive torque of 37.6 N m for L2 is the package's own linear scaling, not a script output.
3. **K's disproof uses round 1's stepped pulley, not the profiled one.**
   - `column.json` `design_points.K` carries `pulley_front_over_back` 0.384 and the stepped mismatch of -1.29 to 2.72 mm. Its peak front tension is 5722 N and its cable factor is 1.56.
   - The same file's mismatch block gives profiled 0.739 mm (swing 2569 N) and best-monotone 0.496 mm (swing 1725 N), against 13952 N stepped. No gate is run on those. The ticket asks K to "handle the lever ratio, which changes with pose".
   - My rough estimate is that K probably still fails the 4.0 factor with 2 cables, but that is not shown, and 4 cables or a larger cable are not tried (tendon count and material are negotiable).
   - K's in-house route with heat treatment, required by the ticket, is "open ... not rechecked this round" in `comparison.md`.
   - "Disproven" under the ticket's own definition (no in-house route, no preload without breaking G5, no fit with the sheaf) is stronger than the data.
4. **L2's headline results rest on a ring that the package says cannot be built.**
   - C13's 0.06 deg unloaded share error, C14's -0.53 deg nod, walking 0.85 and 0.97 deg, and the sealed held stiffness 170 N m/deg all assume the ring stiffness that C39 says no listed urethane gives.
   - C13 says the ring holds 0.002 of the energy and "is not the lever on stiffness". C14 and C39 say a ring at half the junction stiffness takes the walking nod to 1.22 deg, over the 1.0 bar. The package does not reconcile these.
   - C39's junction result is geometric and robust: the room is -0.2 to 0.1 mm and the bonded bound is 0.0006 to 0.03 of target (shape factor 0.0085). It adopts k_s = 0 (slipping faces) as the verdict basis.
   - C14 and C15 judge the 3.0 deg bar on the larger magnitude of the full solve and a frozen-share figure. Both state that the carried column's own frozen-share nod is "not in the json (not computed)", so a different design's figure is used as a proxy (0.785 for B at front 1300; 1.99 for D_keyed at front 1500). L1's judged 2.61 deg sits 0.39 from the bar on that proxy.
5. **The twist ranking is convention-sensitive.**
   - The error vector holds nine levels, plus the base joint against 0 for base yaw. All options leave the lumbar levels at zero twist, so lumbar errors of 1.3 to 1.7 deg are a constant floor in every RMS.
   - On total range (ticket m4) and on the walking gap, base yaw (14.8 deg) beats every single joint (7.1 deg, 5.6 to 6.8 deg short of the p95).
   - The package does rank on largest-level ratio too (base yaw 9.25, single T9/10 2.63) and reports the 15.1 mm step. The "worst of ten" statement is true by its stated convention and no wider.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `levels.py` reproduces `levels.json` with 0 differences from the exported meshes; the BodyParts3D regeneration and full-resolution check are not rerunnable here |
| C2 | untested | `carryover.py` exits 2 (round 1's package absent); the 9 + 12 + 10 classification is not rederived |
| C3 | weakened | the claim concedes that no input behind the five weakened round-1 claims is resolved by a primary read; "one resolved" is an overturn, not a source |
| C4 | upheld | `column.json` nod tables reproduce (24.51 / 21.57 deg at front 0; 0.76 lumped and -2.10 full-mid at front 2000) |
| C5 | upheld | 3696 / 4010 / 4684 N and the sealed +7.8 / 11.7 / 12.9 % reproduce |
| C6 | upheld | dead-band, stiffness-ratio and hysteresis figures reproduce from `leadcheck.json` |
| C7 | weakened | the 1.08 to 1.15 failure reproduces, but the 8 to 15 % margins sit on fetch-summary strain limits |
| C8 | upheld | break-even 20 N m, strain 1.84 / 1.62 / 1.16, 8 levels on stops and 9.31 deg reproduce |
| C9 | upheld | no catalogue pivot fits; the rating rows are fetch-summary but the 32 to 50 mm against 27 to 36.5 mm fit gap is geometry |
| C10 | weakened | numbers reproduce, but the pass or fail verdict rests on an unsourced [design] 10 MPa POM limit, a mean projected pressure with no peak-contact factor, and an untested part |
| C11 | weakened | the cable-factor failure of 1.56 is for round 1's stepped pulley; the profiled (2569 N swing) and best-monotone (1725 N) cases and a 4-cable group are not gated, and K's in-house route is "not rechecked" |
| C12 | upheld | the 0.57 ratio, lever ranges and 0.000 mm lever mismatch reproduce |
| C13 | weakened | numbers reproduce, but the 0.06 deg unloaded share error assumes the ring stiffness C39 says cannot be built, and "ring is 0.002 of energy" is not reconciled with C14's half-ring failure of the 1.0 bar |
| C14 | weakened | numbers and the four failed gates reproduce; "carry L2" and the -0.53 deg nod rest on the unbuildable ring (C39), and the 3.0 bar is judged on a proxy frozen-share nod from another design |
| C15 | upheld | preload 483 / 600 / 300 N, nod 8.41 deg, walking 6.62 / 13.20 deg, 1.84 strain at 85.8 N m reproduce; L1 fails on either reading |
| C16 | weakened | tube and plate stresses use recalled, unsourced 6061 properties |
| C17 | weakened | every print verdict rests on a [design] 2.56 MPa creep criterion from a flexural law and fetch-summary yields |
| C18 | weakened | retention applies a flexural creep law to compression; POM creep and bedding-in are unsourced |
| C19 | weakened | factors reproduce, but the 8.34 kN breaking load is a fetch-summary row, and the ticket lists the 4 mm breaking load as unsourced |
| C20 | upheld | strap 1346, spinous 1031, side 915 N and the 1.61 to 1.98 margins reproduce |
| C21 | upheld | pulley radii 87.7 / 50.0 mm and shaft torques 113.4 / 167.7 N m reproduce |
| C22 | upheld | RMS orders reproduce, and base yaw's 4.970 reproduces from its 10-entry vector; the ranking is convention-sensitive (finding 5) and the T12/L1 Cardan is mislabelled "not buildable" in the spec (finding 1), but the claim's numbers hold |
| C23 | weakened | angles 6.13 / 6.74 / 7.57 deg and the 56.6 against 67.2 mm fit failure reproduce; the rating half rests on a cross-maker angle factor and a drive-torque basis, and the claim's "no sourced joint that fits carries the torque" omits that US14 on the T12/L1 pair fits length and rates 1.07 to 1.14 |
| C24 | untested | the 34.8 deg chain angle and the flexible-shaft radii were not independently recomputed; the wind-up unit is flagged uncertain |
| C25 | weakened | RMS ranks reproduce, but the recommended option's cable gate is unrun (4.10 at 1215 N, 3.68 at 1630 N by my arithmetic) and the 37.6 N m scaling is hand arithmetic |
| C26 | upheld | the 27.4 % capstan loss and 5.13 kN against 5.11 kN match a hand calculation (checked in review 2; script output unchanged) |
| C27 | upheld | 4.970 RMS and 14.80 deg max reproduce with the base joint counted; the verdict is scoped to RMS and max error and the claim reports the other metrics beside it |
| C28 | weakened | passage and length-change numbers reproduce, but the headline "passes the tube bores" conflicts with the claim's own finding that the 12 mm sheaf does not pass four levels at R 96 and the flare is wider than the 14 mm bores |
| C29 | weakened | transmissibility of about 1 holds for taut tendons, but the human reference is fetch-summary and the urethane loss factor unsourced |
| C30 | weakened | frequencies reproduce, but zeta 0.005 to 0.007 comes from a recalled loss factor and the 4.02 Hz pitch mode sits 0.02 Hz from the step x2 harmonic |
| C31 | upheld | 857.8 g / 208 / 54 (L2), 895.2 g / 343 / 39 (L1), B 1540 g, K 1253 g reproduce |
| C32 | upheld | 12.6 and 6.9 deg of free-level side bend against the 8.92 deg p95 reproduce by hand (5.7 + 4.3 + 2.6) |
| C33 | upheld | an accurate list of the fetch-summary and unsourced inputs; it is itself a breach of the ticket's primary-source rule |
| C34 | weakened | counts and processes reproduce, but G1 is a hand-written pass and the ticket's tolerance-against-capability table (D6) is absent |
| C35 | weakened | G3 is a hand-written pass; L1's parts-off count and restring time are not computed |
| C36 | weakened | the rig decision rule depends on a stage 2 that needs a ring C39 says does not exist, and every pass number is [design] |
| C37 | upheld | accurately states that noise was not quantified; a qualitative table exists in `dynamics_tables.md` |
| C38 | upheld | accurately states that only catalogue rows are priced, all fetch-summary, and every bought row of L1 and L2 is unpriced |
| C39 | upheld | `ringfit.json` reproduces; the junction room of -0.2 to 0.1 mm and the bonded bound (0.0006 to 0.03 of target) show the no-ring result is geometric there; the E_c = E0 basis matters only at the lumbar levels |
