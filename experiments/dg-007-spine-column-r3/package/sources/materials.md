# Materials for the spine column, round 3 (dg-007)

All numbers come from `package/data/materials.json`, made by `python experiments/dg-007-spine-column-r3/package/scripts/materials.py`.
The key is named beside each. Text extracts of every page read are in `package/sources/raw/fetch-extracts.md`.

## For Joe: eight points

1. **Nothing here is primary.** The proxy refused curl to every maker host tried (Mitsubishi, the Delrin guide mirror). Every
   maker number came through the summarising fetch tool and is tagged `fetch-summary`. Count over material property rows
   (`tag_counts_props`): 0 primary, 84 fetch-summary, 1 derived, 12 unsourced (plus 1 primary repo note). The shop lines are
   primary (your own records).
2. **POM passes standing, with a thin margin, and fails once the springs add squeeze.** Long-term allowable for POM-C is
   11.66 MPa from its own creep modulus (`pivot_cup_verdict[0].long_term_allow_mpa`) or 11.18 MPa from the ISO 604 route
   (`[1]`). At 9.6 MPa that is a ratio of 0.8231 to 0.8589: it passes. With springs adding 36 % squeeze the ratio is 1.119 to
   1.168, with 58 % it is 1.3 to 1.357: **fails both**. Expected creep at 9.6 MPa over 10^4 h: 0.8231 % strain
   (`[0].creep_strain_pct_1e4h_at_9_6`). Short term at 14.0 MPa it is fine: ratio 0.2256 (`[0].ratio_at_14_0`).
3. **Wear may matter more than creep for POM.** At an assumed 3 deg each way at 1 Hz the cup rim slides 2.513 mm per step
   (`pivot_cup_sliding.slide_per_cycle_mm`). POM-C's maker wear rate gives 113.1 um per million steps at the test's 3 MPa and
   361.9 um scaled to 9.6 MPa (`pivot_cup_sliding.rows[0]`). Ertalyte TX: 5.027 and 16.08 um (`rows[1]`). The test is on steel
   at 0.33 m/s, not on anodised aluminium at 4 mm/s, so treat this as a ranking, not a life.
4. **What passes if POM does not: Ertalyte TX (PET-P with solid lubricant), milled in house like POM.** Long-term 15.07 MPa
   (`[4].long_term_allow_mpa`), ratios 0.6372 standing, 0.8666 with +36 %, 1.007 with +58 % (marginal fail). Its maker wear rate is
   2 um/km against POM-C's 45 um/km, same test. Bearing-grade PEEK (Ketron HPV) passes everything (0.4294,
   0.584, 0.6785; `[5]`) and mills too, at a higher stock price (price not sourced). These two use POM's creep knockdown
   because their own creep data were not reached; PET-P and PEEK creep less than POM (unsourced), so that is the cautious side.
5. **UHMW-PE fails as a cup** (long-term ratio 3.039, short-term 1.015; `[6]`). iglidur J's maker rating (35 MPa) passes on
   paper (`[7]`) but igus rates bushes, and iglidur bar stock for milling a cup was not confirmed. GGB DU passes on pressure by
   far (250 MPa static) but has no spherical form and wants a counterface over 200 HB; a bare 6061 dome is 95 HB (`[10]`).
6. **Stop pads (1.0 to 1.4 kN):** cast 90A urethane needs about 265.2 mm2 of pad at 1.4 kN (`pads.rows[2].area_mm2_at_1_4kn`); 95A 202.9 mm2; 60D 135.3 mm2; UHMW-PE 133.3 mm2 at its 2 % strain stress. Urethane limits are carried from
   round 2's Gallagher reading, not re-read.
7. **Forged CF on forged CF: no source found.** Every tribology paper reached tests CFRP against steel. The one read (Xian 2024)
   gives friction 0.03 to 0.12 and wear 6.1 to 38.9 x 10^-6 mm3/N m against a steel ball, with broken fibres at high load
   (`cf_on_cf.cfrp_vs_steel`). Advice (unsourced practice): never let CF rub on CF; put a replaceable UHMW, PTFE-filled acetal
   or urethane pad on one face.
8. **Still unsourced:** Delrin homopolymer creep (curves exist in DuPont's guide but are graphs), compressive creep of any
   candidate, the peak-to-mean contact pressure factor in the cup, wear on aluminium, POM and urethane loss factors (round 2
   C29, C30), printed PETG compressive creep (C17), 6061-T6 specified minimum (240 MPa is recalled), shaft steels, Dyneema.
   Full list: `gaps`.

## Criteria (stated before computing; `criteria`)

- Long-term: [design] the constant stress that gives 1 % total strain at 10^4 h, 23 C, round 2's PETG criterion. Basis order:
  (a) own creep modulus; (b) a maker's published pressure rating; (c) short-term compressive stress at 1 % strain (ISO 604) x
  K_POM. K_POM = 0.486 (`k_pom.value`): BASF Ultraform H4320 tensile creep modulus 1800 MPa at 1 h and 1300 MPa at 1000 h,
  power-law extended to 1166 MPa at 10^4 h (`k_pom.e_creep_1e4h_mpa`), over its 2400 MPa tensile modulus. The BASF modulus is
  for strain up to 0.5 %, so using it at 1 % is optimistic by an amount not sourced.
- Short-term: [design] compressive strength (ASTM D695, or stress at 10 % deflection) / 1.5, G5's rule for prints.
- 9.6 and 14.0 MPa are mean projected pressures. The real peak in a dome-in-cup is higher; no factor was sourced.

## Pivot cup verdict (`pivot_cup_verdict`)

| material | long-term MPa | ratio 9.6 | +36 % | +58 % | short-term MPa | ratio 14.0 | passes | weakest tag |
|---|---|---|---|---|---|---|---|---|
| POM-C, own creep modulus | 11.66 | 0.8231 | 1.119 | 1.3 | 62.05 | 0.2256 | yes | fetch-summary |
| POM-C, ISO 604 x K_POM | 11.18 | 0.8589 | 1.168 | 1.357 | 62.05 | 0.2256 | yes | fetch-summary |
| POM-H Delrin, D695 x K_POM | 17.5 | 0.5487 | 0.7463 | 0.867 | 82.67 | 0.1694 | yes | borrowed |
| Delrin AF, D695 x K_POM | 15.07 | 0.6372 | 0.8666 | 1.007 | not reached | - | undecided | unsourced |
| Ertalyte TX (PET-P) | 15.07 | 0.6372 | 0.8666 | 1.007 | 70.07 | 0.1998 | yes | borrowed |
| Ketron HPV (bearing PEEK) | 22.36 | 0.4294 | 0.584 | 0.6785 | 91.93 | 0.1523 | yes | borrowed |
| UHMW-PE (TIVAR 1000) | 3.159 | 3.039 | 4.133 | 4.802 | 13.79 | 1.015 | no | borrowed |
| iglidur J (maker rating) | 35.0 | 0.2743 | 0.373 | 0.4334 | 35.0 | 0.4 | yes | fetch-summary |
| iglidur G (recalled) | 80.0 | 0.12 | 0.1632 | 0.1896 | 80.0 | 0.175 | yes | unsourced |
| iglidur Z (recalled) | 150.0 | 0.064 | 0.08704 | 0.1011 | 150.0 | 0.09333 | yes | unsourced |
| GGB DU (flat only) | 250.0 | 0.0384 | 0.05222 | 0.06067 | 140.0 | 0.1 | yes on pressure | fetch-summary |

Delrin's row is weaker than POM-C's: ASTM D695 "1 % deflection" reads higher than ISO 604 "1 % nominal strain" (36 vs 23 MPa
for acetal), and the knockdown is a copolymer's. Do not read the Delrin row as "homopolymer is 50 % better".

## Cup sliding and wear (`pivot_cup_sliding`)

[design] 3 deg each way at 1 Hz on the 12 mm sphere: peak speed 0.003948 m/s (`v_peak_m_s`). PV at 14.0 MPa = 0.05527 MPa m/s
(`rows[*].pv_mpa_m_s`).

| material | PV limit at 0.1 m/s | PV ratio | wear per 10^6 cycles at 3 MPa | scaled to 9.6 MPa |
|---|---|---|---|---|
| POM-C | 0.16 | 0.3454 | 113.1 um | 361.9 um |
| Ertalyte TX | 0.26 | 0.2126 | 5.027 um | 16.08 um |
| Ketron HPV | 0.66 | 0.08374 | 5.027 um | 16.08 um |
| UHMW-PE | 0.08 | 0.6909 | 20.11 um | 64.34 um |

Scaling with pressure (Archard) is a [design] assumption. All wear tests are dry against steel at Ra 0.7 to 0.9 um.

## Friction (fetch-summary unless said)

| pair | static / dynamic | source |
|---|---|---|
| Delrin 100/500/900 on steel, dry | 0.20 / 0.35 | DG3 Table 9 (`materials.pom_h.props.mu_static_dynamic_steel`) |
| Delrin on Delrin | 0.30 / 0.40 | DG3 (`mu_static_dynamic_self`) |
| Delrin AF on steel | 0.08 / 0.14 | DG3 (`materials.pom_af.props.mu_static_dynamic_steel`) |
| POM-C on steel, dynamic | 0.3 to 0.45 | MC-POMC |
| Ertalyte TX on steel, dynamic | 0.15 to 0.22 | MC-ETX |
| iglidur J dry / greased | 0.06 to 0.18 / 0.09 | IGUS-J |
| GGB DU dry | 0.02 to 0.25 | GGB-DU |
| any of these on aluminium | not found | gap |

## Moisture and temperature

POM-H takes up 0.90 % water at saturation and 0.22 % at 50 % RH; stiffness moves about 5 % from dry to wet (DG3). POM-C
0.80 %, Ertalyte TX 0.47 %, Ketron HPV 0.35 % at saturation. All are rated to 100 C or more continuous except UHMW-PE (80 C).
POM's expansion is 120e-6 /K (`materials.pom_c.props.cte_per_k`, BASF) against aluminium's 23.6e-6 /K
(`materials.al_6061_t6.props.cte_per_k`): the cup grows away from the dome when warm, so the cup's clearance must be checked at
adr-0024's 10 and 40 C ends.

## Pads (`pads`)

| pad | allowable stress MPa | area at 1.0 kN mm2 | area at 1.4 kN mm2 | compression set % | tag |
|---|---|---|---|---|---|
| urethane 80A | 5.52 | 181.2 | 253.6 | 30 | carried + derived |
| urethane 85A | 4.965 | 201.4 | 282.0 | 31 | carried + derived |
| urethane 90A | 5.28 | 189.4 | 265.2 | 27 | carried + derived |
| urethane 95A | 6.9 | 144.9 | 202.9 | 25 | carried + derived |
| urethane 60D | 10.35 | 96.62 | 135.3 | not aligned | carried + derived |
| UHMW-PE | 10.5 | 95.24 | 133.3 | - | fetch-summary + derived |
| PTFE sheet | not reached | | | | unsourced |

Urethane allowable = E x Gallagher's 0.32 Hz strain limit, shape factor ignored ([design]); 85A's E is the midpoint of 32.4 to
33.8. A bonded pad with a small shape factor is stiffer, so these areas are on the safe side.

## Forged CF on forged CF (`cf_on_cf`)

No self-mated source read. Against a steel ball (Xian 2024): friction 0.03 to 0.12, wear 15.2 to 38.9 x 10^-6 mm3/N m rising
with load, 14.2 to 29.7 rising with temperature; fibre breakage and debonding at high load. Advice, unsourced: a dissimilar,
replaceable pad on one face (UHMW-PE, PTFE-filled acetal, urethane); never CF on CF. adr-0021 D6(e) keeps forged CF
non-structural in V1 anyway.

## Metals (`materials.al_6061_t6`, `materials.al_7075_t6`)

| property | 6061-T6 | 7075-T6(51) | tag |
|---|---|---|---|
| yield, typical | 276 MPa | 476 MPa (T651) | fetch-summary |
| yield, specified minimum | 240 MPa | 434 MPa | unsourced (recalled) |
| ultimate, typical | 310 MPa | 552 MPa | fetch-summary |
| E | 68.9 GPa | 71.07 GPa | fetch-summary |
| fatigue at 5 x 10^8, R -1 | 96.5 MPa | 159 MPa | fetch-summary |
| bearing yield, e/D 2 | 386 MPa | not reached | fetch-summary / unsourced |
| hardness | 95 HB | - | fetch-summary |

The 6061 sheet read says its Aluminum Association values are typical and "not for design". G5 checks should use the minimum,
which stays unsourced. Shaft steels (17-4PH H1150 725 MPa, 4140 Q&T 655 MPa, 303 240 MPa yield) are recalled only; all are
bought parts (adr-0021 D2a).

## Cable (`cable`)

7x19 AISI 316: 4.688 kN at 3 mm and 8.336 kN at 4 mm (Langman, 478 and 850 kg; `cable.steel_7x19.mbl_kn`). Matches S3i's
4.69 / 8.34 kN from round 2: the 4 mm row is now read, not scaled. Hobson EN 12385 4 mm: 9.10 kN; galvanised 1770: 5.77 / 10.25
kN; swaged ends: minus 10 % (all carried). Vectran 12-strand 3 mm 12.5 kN (carried). Dyneema: not reached.

## Not done

Printed PETG and PA12-CF compressive creep: no search spent this round (round 2 found none), so C17 stays a [design] criterion
on a flexural law. Loss factors for POM and urethane: one search, only patents, nothing read.
