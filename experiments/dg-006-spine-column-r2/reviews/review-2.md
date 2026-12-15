# Athena review 2: dg-006-spine-column-r2 at d05f677

## What I checked and how

Scratch copy only. I read the ticket, the proposal, `package/claims.md` (39 claims), `spine-design-spec.md` sections 1, 10, 11, 12 and 17, and the top of `comparison.md`. I read the earlier review (`reviews/review-1.md`) after forming my own list, to see what was already raised; its claim set was 33 claims at an older commit.

I reran, in dependency order and in this scratch copy, `levels.py`, `reversal.py`, `column.py`, `retention.py`, `leadcheck.py` (364 s), `twist.py`, `sheaf.py`, `dynamics.py`, `parts.py` and `ringfit.py`. I saved the committed `data/` first and compared the rerun outputs with a structural diff (tolerance 1e-6 relative).

- **Reproduction.** 9 of 10 outputs are identical (`levels`, `reversal`, `retention`, `leadcheck`, `twist`, `sheaf`, `dynamics`, `parts`, `ringfit`).
- **`column.json`.** It differs only in solver noise (equilibrium residual 6e-06 against 1.5e-07, 1913.001 against 1913.0, 2.8 against 2.799) and in one tie-break label (`at` reads L3/4 in the rerun and L4/5 in the committed file). No claim number moves.
- **`levels.py`** ran this time. The four workbench meshes are in the export, and `levels.json` regenerates identically. This resolves review 1's "not rerunnable" for the mesh-to-levels step.
- **Not rerunnable:**
  - `carryover.py` exits 2 with the message the claim describes and writes nothing: round 1's package is not in the export.
  - `fullres_check.py` needs the BodyParts3D STL source, which is not in the export. The claim that regeneration reproduces `torso_fit.json` with 0 differences rests on `levels_note.md`'s transcript alone.
- **Package completeness.** The ticket's `report.md` and memo 121 are not in the export, so I cannot judge them.

Reproducing a script is not validating its physics. I therefore also hand-checked these:

| Check | Hand number | Package number |
|---|---|---|
| Capstan, helix r 25 mm, 265 mm, mu 0.1, wrap = sin(alpha) x turn angle (C26) | full-turn loss 27.4 % (lead's rule 46.7 %), quarter turn 3.67 N mm/N, 4.6 kN | the same |
| Quarter turn on the 294.3 mm path (C26) | 5.13 kN | 5.11 kN |
| First-slack moment, rigid pivot, back 882 N, levers 48.8 / 27.8 mm (C14) | about 57 N m | 57.1 N m (low end of the 57.1 to 71.4 range) |
| Standing squeeze G2 needs at 85.8 N m (C5) | about 3.7 to 4.7 kN | 3696 to 4684 N |
| Tendon kink at 12 mm free length, twist 7.1 deg, tendon radius 33 to 44 mm (C25) | 19 to 24 deg | 19.1 to 22.0 deg |
| Free-level side bend (C32) | 5.7 + 4.3 + 2.6 = 12.6 deg; two levels 6.9 deg | the same |
| Moment per edge strain independent of ring height (C39, R2) | E A r, holds | the same |

## Findings the claims do not carry

1. **The twist ranking is built on a metric that omits the base joint (C22, C25, C27, spec section 10).**
   - `twist.py` `likeness()` computes `rms_error_deg` over `twist_by_level` only. For `base_yaw` every level reads 0.0, and the 14.8 deg at the base joint is outside the error vector.
   - The 1.76 deg RMS is therefore just the RMS of the in-vivo values, which is what an option that twists nothing would score. It is not the error of a column that puts 14.8 deg at the sacrum.
   - Recomputed with the base twist in the vector, RMS is 4.7 deg (14.8 placed at L5/S1) or 5.0 deg (as a tenth element). Single joints score 2.11 to 2.81.
   - On every other m3 row base yaw is also worse than the T9/10 and T10/11 single joints: largest level 9.25 x in vivo against 2.63 and 2.73, and step 15.1 mm against 6.0 to 6.5 mm.
   - So "sixth of ten, ahead only of the four single joints" (C27, spec section 10) is an artefact, and C25's title, "a single twist joint is the worst on likeness", is false by the package's own other rows.
   - The recommendation of base yaw for V1 is disclosed as giving up Joe's first criterion. The ticket says to "rank the options with movement likeness first, and recommend one". The recommended option is the worst on likeness once the metric is fixed. The spec presents it as mid-table.
   - The base bearing is a McMaster crossed-roller. The spec argues it is a bearing and not the ruled-out crossed-cylinder joint. That is arguable, and Joe should see it flagged. Its moment rating is unsourced.

2. **The lead (L2) fails the ticket as written, and the spec asks Joe to reword the gate (spec section 17 item 4).**
   - L2 fails G2 as written (reproduced: lowest walking tension 0 N, first slack at 57.1 to 71.4 N m against the 85.8 N m bound).
   - It fails G4 (a 4 mm printed wall fits only L3/4 and L4/5; with the rim the seat fits only 2 of 9 levels on real centres).
   - It fails G5 core_plate and print_remaining.
   - Its ring does not exist (C39). Its nod bars pass only with that ring: at half ring stiffness the walking p95 nod is 1.22 deg against 1.0.
   - The ticket says that if every candidate fails, that is the headline, and then to "name which lever in `docs/levers.md`, or which frozen item, would rescue it". The comparison headline is honest. The spec's section 17 item 3 says only "each way out moves a lever that is Joe's". No lever or frozen item is named.
   - The ticket's G2 is a hard gate "never traded against the vector". The package keeps L2 as the lead by proposing that Joe reword G2 as zero dead band.
   - The ticket's Disproven rule 2 ("no preload removes lost motion without breaking G5") is arguably met by L2 at 4167 N: pivot pressure 14.4 MPa standing against a [design] 10 MPa. The package reads the rule through print stress only.

3. **G1, G3 and v1 are asserted, not checked.** `leadcheck.json` `carried.<L>.gates.G1` and `G3` are hand-written notes with `pass: true` (as the package says in C34 and C35). The tolerance each custom part needs against its process (ticket D6) is absent: no sphere form tolerance for the dome against the cup, and no restring time (C35).

4. **The sourcing rule was not met.**
   - Every sourced input is `fetch-summary`, against the ticket's "read primary sources in full".
   - Unsourced inputs that decide verdicts:
     - the 10 MPa POM pressure limit;
     - 6061 properties;
     - the urethane loss factor;
     - the PETG compressive creep (a [design] 1 % in 10^4 h criterion on a flexural law decides every print verdict);
     - U-joint backlash and prices.
   - The disclosure is complete and honest in C33.
   - G5's "sourced long-term strength" and the ticket's "find loss factors from a source" therefore cannot be judged met.

5. **The sheaf claim omits a failure in its own table (C28).** `sheaf_tables.md` "Bend each level imposes on the sheaf" lists the bore flare needed at the 96 mm bend radius `[design]`: mouth 14.05 to 15.32 mm, over 2.1 to 11.2 mm each side of the pivot. "Fits" reads **no** at T11/12, T12/L1, L1/2 and L2/3 (12.5 to 14.5 mm passages against 14.08 to 14.81 mm mouths). The flares also exceed the 14 mm dome and cup bores at the lumbar levels. The spec admits this ("the model places the flares"). C28 states only that the sheaf passes the tube bores with 0.5 mm radial clearance.

6. **Wobble amplitude is resonance-sensitive on an unsourced damping (C30).** The ratio zeta = 0.005 to 0.007 (recalled eta) puts the pitch mode at 3.5 to 4.0 Hz, next to the step x2 harmonic. The quoted 1.17 deg unsealed amplitude depends on a dynamic magnification near resonance that moves with the recalled eta. The claim says so in its last sentence.

7. **Rig plan (C36).** T2 presupposes a ring that C39 says cannot be built. The pass numbers are all [design]. The plan's decision rule needs L2's ring, which does not exist. There is no ring-sizing test and no noise test.

## Per-claim notes

- **C1.** `levels.json` regenerates identically from the exported meshes; the four mesh sha prefixes match `levels.json` `inputs`. T7 fails the 1 mm centre criterion at 1.05 mm (disclosed). The BodyParts3D regeneration and the "0 numeric differences" statement cannot be rerun here; they rest on `levels_note.md`'s transcript.
- **C2.** `carryover.py` exits 2 as stated; counts 9 + 12 + 10 = 31. I cannot rederive the classification.
- **C3.** The claim is a status report and says itself that none is resolved in the ticket's sense. C21 counts as "resolved" because the claim was overturned, not because it was sourced.
- **C4.** The rows reproduce exactly. Free-slip D at front 0 / side 0: lumped 24.51, stretch 0.870, squash 21.565, shape -3.212. At front 2000: lumped 0.758, stretch 0.625, squash 0.087, shape -2.047, full -1.33 / -2.10. D_keyed front 0: 19.85.
- **C5.** The mode bounds reproduce: 85.79 / 108.32 and 30.55 / 35.95. The standing squeezes reproduce: D_unbonded 3695.9, D_keyed 4009.9, B 4009.9, K 4683.9. The sealed values reproduce: 4323.9 (+7.8 %), 4480.9 (+11.7 %), 5288.9 (+12.9 %). The earlier mislabel is fixed. The bound is the widest possible (+-peak of unsigned peaks), which the claim and the PC prompt acknowledge. Whether the real signed bound is lower is exactly what the PC prompt settles.
- **C6.** The dead-band and stiffness-ratio numbers reproduce. A fixed pivot leaves position unchanged and costs only stiffness when a tendon goes slack. I checked the logic by hand.
- **C7.** The failure reproduces (`every_level_passes` false, 1.08 to 1.15 over limit, L2/3 needs 19.6 mm in 18.3 mm). The option space covers hardness, footprint, pocket and face model, as the ticket asks. The strain limits are fetch-summary, and a 15 % source error would flip the margin at the worst levels.
- **C8.** Break-even 20 N m, limited by the 30 N m row (G5 disc_strain), reproduces. At the 85.8 bound the strain ratios are 1.84 static, 1.62 walking and 1.16 governing; 8 levels on stops and a 9.31 deg swing reproduce. All numbers are labelled by source.
- **C9.** Rerun gives no passing catalogue pivot. The ratings are fetch-summary.
- **C10.** Pressures and fit numbers reproduce (9.64 standing, 13.97 peak, 16.0 quoted as a selection-loop estimate). The pass against the POM limit rests on a [design] 10 MPa that the package marks unsourced; the claim itself says "untested".
- **C11.** The mismatch 4.013 / 0.739 / 0.496 mm and the 11272 N peak squeeze reproduce. The disproof follows from c(f + b) = 0, which I checked by hand.
- **C12.** Reproduces. The 0.57 ratio and the lever lists match.
- **C13.** The loaded and unloaded errors reproduce (3.06 / 0.06 and 8.50 / 1.32). The text is muddled in saying the loaded error is "what a stiffer ring would buy" while "the ring is not the lever on stiffness". The ring sets share distribution and not total stiffness, which is consistent with C39(d). The numbers hold.
- **C14.** Reproduces: preload 881.9 / 1300 / 300 N, standing 2781.9, peak 3109.8, nod -0.527 / -0.394 deg, walking 0.854 unsealed / 0.971 sealed, fails G2, G4, core_plate and print_remaining. At 85.8 N m: 4166.9 N, pivot 14.44 / 19.64 MPa. The "pass" flags of earlier rounds are now as written. See finding 2.
- **C15.** Reproduces: preload 482.9 / 600 / 300 N, standing 1682.9 N, nod 8.41 / 4.49 deg, walking 6.62 / 13.20 deg, cable factor 4.19.
- **C16.** The aluminium properties are recalled, and plate stress comes from a Kirchhoff model with a strip alternative at 459 MPa. Both are far above yield, so the direction is robust. The "4.36 mm needed" figure is not independent of the recalled yield.
- **C17.** The numbers reproduce, but the verdicts hinge on the [design] 2.56 MPa creep criterion, a flexural law and fetch-summary yields. The claim says so.
- **C18.** The retention percentages apply a flexural creep law to compression; POM creep and bedding-in are unsourced.
- **C19.** Cable factors reproduce: K 1.56, L1 4.19 min, L2 8.2 / 6.2 / 6.0 / 6.3. The 8.34 kN breaking load is a fetch-summary row. The ticket lists the 4 mm row as `unsourced`.
- **C20.** Strap 1346.3, spinous 1030.9 and side strap 914.9 N reproduce.
- **C21.** Reproduces (113.4 N m on L2, 167.7 on L1, the 0.57 pulley ratio).
- **C22.** The twist table reproduces. The claim reports 1.76 for base yaw beside 9.25 and the 15.1 mm step, so the omission in finding 1 is visible there and the claim makes no ranking. Upheld.
- **C23.**
  - The angles 6.133 / 6.74 / 7.567 deg reproduce. The 4.3 deg figure in the ticket is a lead estimate.
  - The joint centres are fixed on canal points, so the intermediate shaft is the chord and not a floating shaft. This is a geometry choice, not an error.
  - The rating at angle applies HPC's angle factor table to Ruland's rating, and the rating basis is unstated. The ticket asked for a real catalogue curve.
  - The claim now uses one torque basis and gives US14's 11.3 to 11.5 mm opening.
  - The conclusion (nothing sourced both fits and carries 27.3 N m) holds on fit alone: 56.6 mm against 67.2 to 86.2 mm.
  - On the 16.9 N m twist-only basis US10 passes at 1.01 on rating, so the claim's torque basis decides one of its two failure reasons.
- **C24.** Not independently recomputed (the 34.8 deg chain angle, the 17.4 mm offset). The flexible-shaft wind-up has a "unit uncertain" tag in the claim.
- **C25.** The kink angles are plausible by hand (see the table above). The title is contradicted by finding 1.
- **C26.** The capstan correction and the quarter-turn tensions match my hand numbers (27.4 % and 5.13 against 5.11 kN). The 12.4 deg induced twist and the 33 % loss at full bend are not rechecked.
- **C27.** The base-yaw rank statement is wrong under a consistent metric (finding 1). The parts.json and twist.json bearing reconciliation is consistent with `ringfit.json`. The bearing's moment rating is unsourced.
- **C28.** The passage numbers reproduce (13.0 mm tube bore, 0.00 length change, canal 10.7 mm, K 0, S1 exit, 64.3 cm3 and 423 cm3). The length change is zero by construction (the sheaf on the pivot axis). See finding 5 for the flare table.
- **C29.** Transmissibility about 1 follows from rigid taut tendons (checked by reasoning), and the claim says it does not depend on the unsourced loss factor. The ticket asked for sourced loss factors and the human reference is fetch-summary.
- **C30.** Natural frequencies and amplitudes reproduce. Damping ratio and amplitude rest on recalled eta and near-resonance magnification (finding 6). B and K yaw are lower bounds.
- **C31.** Mass and parts reproduce: L2 857.8 g, 208 parts, 54 kinds; L1 895.2 g, 343, 39; B 1540 g; K 1253 g. The round 1 comparison is admitted as apples to oranges.
- **C32.** The 12.6 and 6.9 deg figures check by hand against the 8.92 deg p95 (`spine_gait.json`, first_harmonic median, 1.4 m/s).
- **C33.** An accurate disclosure list (see finding 4).
- **C34.** Process and part counts reproduce from `parts.json` (125 and 107 custom parts, with the by-process split). The claim is honest that no route is demonstrated. The ticket's D6 asks for a tolerance against capability, which is missing.
- **C35.** The counts follow the spec. Zero bonded joints rests on a hand-written G3 note. L1's parts-off count and restring time are not computed.
- **C36.** The numbers cited exist (58.56, 4.59 / 17.07 / 8.73, 7.07, 76.8 N m). See finding 7.
- **C37.** An accurate statement that noise was not assessed quantitatively.
- **C38.** An accurate statement that prices are unsourced (8 of 8 and 11 of 11 bought rows unpriced). The ticket's b3 (price scale of bought parts) is therefore unmet.
- **C39.**
  - `ringfit` output is identical on rerun.
  - The ring conclusion is robust to source error: the junction needs 629 to 7640 MPa against 207 MPa for 60D, a factor 3 to 37, so a 15 % limit error cannot flip it.
  - The pivot-seat result uses the mesh with a 0.25 mm raster. Results with margins within 0.25 mm (T10/11 -0.25, T11/12 -0.25 at the inscribed centre) are within raster noise.
  - The package's own lead depends on a fix to this, and it says so.

## Checks that would settle open questions

- Rebuild the twist RMS with the base joint in the error vector (one line in `likeness()`), and re-rank.
- The signed gait rerun on Joe's PC, to set the real reversal bound and whether L2 needs 4167 N or about 2782 N.
- A primary read of the PETG compressive creep, the POM pressure limit and 6061 properties, and a loss factor measured on a cast urethane sample (free decay on the rig).
- BodyParts3D regeneration of `torso_fit.json` (not possible in this export).

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `levels.py` rerun regenerates `levels.json` identically from the exported meshes; the BodyParts3D regeneration step is not rerunnable here |
| C2 | untested | `carryover.py` exits 2 as stated (round 1's package is absent); the 9 + 12 + 10 classification is not rederived |
| C3 | weakened | the claim concedes that no weakened input is resolved by a primary read; C21 is "resolved" only by being overturned |
| C4 | upheld | `column.json` rows reproduce: 24.51 / 21.565 / 19.85 deg at front 0 and 0.758 (0.625 + 0.087 - 2.047) at front 2000 |
| C5 | upheld | 85.79 / 108.32 N m bounds and 3695.9 / 4009.9 / 4683.9 N reproduce; sealed 4323.9 / 4480.9 / 5288.9 N give +7.8 / 11.7 / 12.9 % |
| C6 | upheld | dead band and stiffness ratios reproduce (B zero at every preload, K front 0 0.831 deg, take-up 2.05 deg); slack on a fixed pivot checked by hand |
| C7 | weakened | the failure reproduces (1.08 to 1.15 over limit, L2/3 needs 19.6 against 18.3 mm), but 8 to 15 % margins sit on fetch-summary strain limits |
| C8 | upheld | break-even 20 N m, strain 1.84 / 1.62 / 1.16 at 85.8 N m, 8 levels on stops and 9.31 deg reproduce from `leadcheck.json` |
| C9 | upheld | no catalogue pivot passes every level on rerun; the ratings are fetch-summary |
| C10 | weakened | numbers reproduce (9.64 standing, 13.97 peak), but the pressure verdict rests on an unsourced [design] 10 MPa limit and the part is untested |
| C11 | upheld | mismatch 4.013 / 0.739 / 0.496 mm and peak squeeze 11272 N reproduce; c(f + b) = 0 checked by hand |
| C12 | upheld | the 0.57 ratio, lever ranges and 0.000 mm lever mismatch reproduce |
| C13 | upheld | 3.06 / 0.06 deg (L2) and 8.50 / 1.32 deg (L1) reproduce; the energy-share wording is muddled but not wrong |
| C14 | upheld | preload 881.9 / 1300 / 300 N, standing 2781.9 N, walking 0.854 / 0.971 deg and the four failed gates reproduce, with 4166.9 N and 14.44 MPa at the 85.8 bound |
| C15 | upheld | preload 482.9 / 600 / 300 N, standing 1682.9 N, nod 8.41 / 4.49 deg and walking 6.62 / 13.20 deg reproduce |
| C16 | weakened | tube and plate stresses use recalled, unsourced 6061 properties; the 4.36 mm plate is not independent of that yield |
| C17 | weakened | the numbers reproduce, but every print verdict rests on a [design] 2.56 MPa creep criterion from a flexural law and fetch-summary yields |
| C18 | weakened | retention percentages apply a flexural creep law to compression; POM creep and bedding-in are unsourced |
| C19 | weakened | factors reproduce (K 1.56, L1 4.19, L2 6.0 to 8.2), but the 8.34 kN breaking load is a fetch-summary row the ticket lists as unsourced |
| C20 | upheld | strap 1346.3, spinous 1030.9 and side strap 914.9 N reproduce |
| C21 | upheld | pulley radii and shaft torques 113.4 N m (L2) and 167.7 N m (L1) reproduce |
| C22 | upheld | twist table reproduces, and the claim reports base yaw's 9.25 x and 15.1 mm step beside the 1.76 deg RMS without ranking on it |
| C23 | weakened | angles 6.133 / 6.74 / 7.567 deg reproduce, but HPC's angle factor is applied to Ruland ratings and the 16.9 against 27.3 N m basis decides one failure reason |
| C24 | untested | the 34.8 deg chain angle and the flexible-shaft radii are not independently recomputed; the wind-up unit is flagged uncertain |
| C25 | weakened | kink angles check by hand (19 to 24 deg), but "worst on likeness" fails: base yaw is worse on largest-level ratio (9.25 against 2.63) and on RMS once the base joint is counted |
| C26 | upheld | capstan loss 27.4 % and 5.13 kN against 5.11 kN match my hand calculation; the 12.4 deg induced twist is not rechecked |
| C27 | weakened | "sixth of ten, RMS 1.76" omits the 14.8 deg base joint from the error vector; including it gives 4.7 to 5.0 deg, worse than every single joint |
| C28 | weakened | passage numbers reproduce, but `sheaf_tables.md` shows the needed bore flare does not fit at T11/12, T12/L1, L1/2 and L2/3 and exceeds the 14 mm bores, which the claim omits |
| C29 | weakened | transmissibility about 1 holds for taut tendons, but the ticket's sourced loss factor and the human reference are fetch-summary or unsourced |
| C30 | weakened | frequencies reproduce, but zeta 0.005 to 0.007 (recalled eta) with the pitch mode next to the step x2 harmonic makes the 1.17 deg amplitude unsourced and resonance-sensitive |
| C31 | upheld | 857.8 g / 208 / 54 (L2), 895.2 g / 343 / 39 (L1), B 1540 g, K 1253 g reproduce; the round 1 comparison is admitted as unlike |
| C32 | upheld | 12.6 and 6.9 deg of free-level side bend and the 8.92 deg p95 check out by hand against `spine_gait.json` |
| C33 | upheld | an accurate list of the fetch-summary and unsourced inputs, which is itself a breach of the ticket's primary-source rule |
| C34 | weakened | counts and processes reproduce, but G1 is a hand-written pass and the tolerance against process capability that ticket D6 asks for is missing |
| C35 | weakened | G3 is a hand-written pass; L1's parts-off count and restring time are not computed, and the claim admits vertebra replacement without unstringing is not possible |
| C36 | weakened | the cited numbers exist, but the decision rule and T2 rest on a ring that C39 shows cannot be built, and every pass number is [design] |
| C37 | upheld | accurate that noise was not quantified; the qualitative list exists in `dynamics_tables.md` |
| C38 | upheld | 8 of 8 and 11 of 11 bought rows are unpriced; ticket b3 is therefore unmet, as the claim says |
| C39 | upheld | `ringfit` output identical on rerun; ring modulus shortfall of 3 to 37 x is robust to source error, and R2 (moment per strain independent of height) checks by hand |

Path: `experiments/dg-006-spine-column-r2/reviews/review-2.md` (inside `/home/user/freyja-athena-dg-006-spine-column-r2-r2`)
