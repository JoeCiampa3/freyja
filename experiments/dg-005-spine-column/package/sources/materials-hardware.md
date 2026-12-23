# Materials and hardware sources: dg-005 spine column

Collected for the spine design review: printed vertebrae on tensioned cables, elastomer discs, tendons up to about 3 kN, a 17 N m torque shaft, and 9 joints each bending 2 to 15 deg. The search budget was about 25 web searches; pages were read through a fetch tool that summarises, so check table-image values against the original before relying on them.

Labels:
- `sourced`: the figure is as the source gives it, sometimes with a unit conversion shown in brackets.
- `computed`: arithmetic on a sourced figure, with the working shown.
- `unsourced`: a textbook or memory value given because no source was found in budget. Verify before use.

---

## 1. Elastomer design limits in compression

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| Max compressive strain, cast PU 60A | static long-term 15 %; dynamic 25 % @0.32 Hz, 35 % @0.16 Hz | "average" service; supplier says these are approximations | https://gallaghercorp.com/wp-content/uploads/2017/06/Gallagher-knowledge-center-6-6-17.pdf | sourced (Gallagher) |
| Max compressive strain, cast PU 80A | static 15 %; dynamic 20 % @0.32 Hz, 35 % @0.16 Hz | same | same | sourced |
| Max compressive strain, cast PU 85A / 90A | static 15 % / 10 %; dynamic @0.32 Hz 15 % / 15 % | same | same | sourced |
| Max compressive strain, cast PU 95A | static 10 %; dynamic 10 % @0.32 Hz, 20 % @0.16 Hz | same | same | sourced. 95A is the hardness most likely for a disc carrying 3 kN |
| Max compressive strain, 60D / 75D | static 5 % / 2 %; dynamic @0.32 Hz 5 % / 5 % | same | same | sourced |
| Compressive stress examples, PU | 90A at SF 2.0: 2,000 psi (13.8 MPa) gives about 17 % deflection. 95A at SF 0.5: about 700 psi (4.8 MPa) at 13 %. 75D at SF 0.8: about 4,500 psi (31 MPa) at 5 % | single points read from the supplier's curves | same | sourced. These are worked examples, not allowables |
| Rubber stress ceiling (supplier's contrast) | conventional rubber "unsatisfactory" above 500 psi (3.4 MPa) | supplier's general statement | same | sourced, but it is a urethane supplier's claim |
| Compression set, cast PU | Method B values listed for the compounds: 5, 8, 30, 30, 27, 35, 27, 25 % | ASTM D395, 22 h at 70 C | same | sourced. The mapping of values to hardness was garbled in extraction, so the range is 5 to 35 % |
| Bridge bearing (steel-laminated elastomer) compressive stress limit | dead load ≤ lesser of 1.20 ksi (8.3 MPa) and 1.2 G S; total ≤ lesser of 1.50 ksi (10.3 MPa) and 1.5 G S (+15 % at the engineer's discretion) | TxDOT LRFD bridge manual, Ch. 5 Sec. 2; G = 0.175 ksi (1.2 MPa) at 0 F | https://www.txdot.gov/manuals/brg/lrf/chapter-5--other-designs/section-2-steel-reinforced-elastomeric-bearings-fo/design-criteria.html | sourced. Bridge bearings run at high S (5 to 15) and low strain, with very few large cycles |
| Fatigue in compression only, rubber / PU (claim: "lasts tens of millions of cycles") | not found | — | — | `unsourced`: Crack growth in rubber is driven by tension or shear strain energy, and pure compression gives little crack driving force. Engine mounts are designed for 10^7+ cycles at small strains (about 5 to 15 %), and they carry shear and bulge tension at the free surfaces. In a bonded or high-S disc the bulge edges are in tension, so the claim holds only at low strain with a free-surface tensile strain well below the material's fatigue threshold. Treat "tens of millions" as plausible at ≤10 to 15 % strain for natural rubber, and unproven for printed TPU. Primary reference to seek: Mars and Fatemi, Rubber Chem. Technol. 77(3) 391 (2004); the full text was not readable in budget |
| Natural rubber recommended compressive strain | not found | — | — | `unsourced`: about 15 to 20 % static, about 10 % dynamic (common design-guide range) |
| Printed TPU 95A (BASF Ultrafuse), compression set | 38 % at 23 C, 72 h; 90 % at 70 C, 24 h | ISO 815; material measured Shore 92A | https://cdn.shopify.com/s/files/1/0264/8791/4555/files/Ultrafuse_TPU_95A_TDS_EN_v1.0.pdf | sourced. Far worse than cast PU (5 to 35 %). A printed TPU disc will take a permanent set under constant cable preload |
| Printed TPU 95A (BASF), tensile modulus / strength | E 48.4 MPa XY, 46.7 MPa ZX; UTS 44.2 MPa XY, 12.2 MPa ZX | ISO 527 | same | sourced. Strength across layers is about 28 % of in-plane |
| Printed TPU 95A (Ultimaker), modulus / strength | E 67 MPa XY, 56 MPa Z; UTS 23.7 MPa XY, 6.4 MPa Z; 96 Shore A | ASTM D3039 | https://um-support-files.ultimaker.com/materials/2.85mm/tds/TPU-95A/TDS-TPU95A-V2.01-250915.pdf | sourced. No compression set or creep data given |
| Printed TPU 85A, compression set and creep | not found | — | — | `unsourced`: expect a compression set of 25 to 45 % at 23 C |
| Silicone compression set | not found | — | — | `unsourced`: about 10 to 25 % at 22 h / 175 C for good grades. Low creep, but G is low (Shore 50A to 70A gives E about 2 to 5 MPa) and tear strength is poor |

## 2. Elastomer stiffness formulas and moduli

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| Gent (1958) hardness to modulus | E = 0.0981(56 + 7.62336 S) / [0.137505(254 − 2.54 S)], E in MPa, S = Shore A | departs from data for S < 40; gives E = ∞ at S = 100 | https://en.wikipedia.org/wiki/Shore_A (cites Gent, Rubber Chem. Technol. 31(4):896–906, 1958, doi 10.5254/1.3542351) | sourced |
| Gent E at 60A / 80A / 85A / 95A | 3.6 / 9.4 / 13.2 / 43.8 MPa | from the formula above | — | `computed` |
| Cast PU Young's modulus by hardness | 55A 5.2 MPa; 65A 5.2; 73A 12.4; 80A 27.6; 85A 32.4–33.8; 90A 35.2; 95A 69.0; 60D 207; 71D 435 | supplier compound data (psi converted) | https://gallaghercorp.com/wp-content/uploads/2017/06/Gallagher-knowledge-center-6-6-17.pdf | sourced. At 80A to 95A, PU is 1.6 to 3x stiffer than the Gent value for the same hardness, so do not use Gent for PU |
| Compression modulus with shape factor | Ec = E(1 + 2 k S²); E = 3G; k ≈ 1 for unfilled rubber, k < 1 empirical for filled rubber | Gent and Lindley 1959 (circular discs); Lindley 1966 extends it to rectangles of similar plan; small strain | Orfeo et al., IJSS 2023, https://strathprints.strath.ac.uk/85238/1/Orfeo_etal_IJSS_2023_Mechanical_behaviour_of_rubber_blocks.pdf | sourced (as quoted in the review) |
| Bending (tilting) modulus of a bonded block | E_c,bend ≈ G(2λ² + 1/λ)(1 + 2S²/3) (Muhr 2017); laminated-bearing factor f_r = 1 + 0.5 S² "from Gent and Meinecke (1970)" (Stanton et al. 1990) | λ = compression stretch; at λ → 1 this gives E_b = 3G(1 + 2S²/3) = E0(1 + 2S²/3) | same | sourced as secondary quotes. The Gent and Meinecke 1970 original (Polym. Eng. Sci. 10:48–53) was not read. The two forms differ: 2/3 against 1/2 on S² |
| Bulk compressibility correction | matters when 6 G S² is not ≪ K, roughly S > 10 | K ≈ 2000 MPa used | same | sourced. Irrelevant for discs with S < 3 |
| Lindley table (E0, G, k by IRHD) | not found online | — | — | `unsourced` (from memory of Lindley, *Engineering Design with Natural Rubber*; verify): IRHD 40: E0 1.50, G 0.45 MPa, k 0.85. IRHD 50: 2.20, 0.64, 0.73. IRHD 60: 4.45, 1.06, 0.57. IRHD 70: 7.35, 1.73, 0.53. IRHD 75: 9.40, 2.22, 0.52 |
| Unbonded or lubricated faces | one analytical model gives an effective modulus tending to 4/3 E_r for a lubricated joint | Songklanakarin J. Sci. Technol. (2008) bonded-block paper | https://sjst.psu.ac.th/index.php/article/2890/PaperPDF/download | sourced but model-specific. `unsourced` general rule: with full slip the S² term vanishes and Ec → E0. Real unbonded faces on dry plastic sit between E0 and the bonded value, and the pad can walk out |
| Bulge-restraint example | 8×8×1 in pad: S = 2.0; 4×4×4 in block: S = 0.5 | S = loaded area / free (bulge) area | Gallagher (above) | sourced |

## 3. Small steel wire rope (stainless)

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| 7x19 MBL, 2.0 / 2.5 / 3.0 mm | 2.08 / 3.26 / 4.69 kN | AISI 316 (1.4401); SWL at 6:1 is 35 / 55 / 80 kg | https://www.s3i.co.uk/7x19.php | sourced. 1.5 mm is not listed. **A 3 kN tendon on 3 mm 7x19 has a safety factor of 1.56 on MBL** |
| 7x7 MBL, 1.5 / 2.0 / 2.5 / 3.0 mm | 1.26 / 2.24 / 3.49 / 5.03 kN | AISI 316 | https://www.s3i.co.uk/image/s3i/stainless-steel-wire-rope-7x7-data.pdf | sourced |
| Elastic modulus (rope, on nominal area πD²/4) | 1x19: 107.5; 7x7: 57.3; 7x19: 47.5 kN/mm² (GPa) | stretch = F L / (E A) | https://www.s3i.co.uk/wire-rope-technical.php | sourced |
| EA, 7x19, 2 / 3 mm | 149 / 336 kN | 47.5 GPa × π d²/4 | — | `computed`. Strain at 3 kN on 3 mm 7x19 is 0.89 %, plus constructional stretch |
| Constructional (permanent) stretch | up to about 0.1 % (1x19) | first loading | same | sourced |
| Min pulley diameter (s3i) | 7x7: 40 d; 7x19: 25 d | — | https://www.s3i.co.uk/wire-rope-technical.php | sourced |
| Min pulley tread diameter (Loos) | 7x7 about 42:1 (1/8 in rope on 5 1/4 in); 7x19 24:1 (1/8 in on 3 in); 6x37 / 8x19 12:1 | — | https://loosco.com/recommended-wire-rope-bend-radius/ | sourced (ratios computed from tabulated diameters). Confirms "20 to 40×" for small aircraft-type cable |
| Bending life against D/d | D/d 26 gives relative life 17; D/d 35 gives 32 (about +88 %) | Mazzella relative-life curve; larger crane ropes | https://www.mazzellacompanies.com/learning-center/why-sheave-design-is-critical-to-wire-rope-service-life | sourced (worked text example; the tables are images). Suggested min D/d across constructions ranges 18 to 42 |
| Bending fatigue cycles, small stainless cable | not found | — | — | `unsourced`: Feyrer-type data put the life of small 7x19 on D/d ≈ 10 at about 10^4 to 10^5 bends at 10 to 20 % MBL. A 15° joint over a fixed curved guide is a partial wrap, so check the bend radius actually seen, not the sheave ratio |

## 4. Synthetic cable

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| Vectran 12-strand (Ravenox), breaking strength | 1/16 in (1.6 mm): 870 lb (3.9 kN) spliced; 0.1 in (2.5 mm): 1,500 lb (6.7 kN); 7/64 in (2.8 mm): 2,250 lb (10.0 kN); 1/8 in (3 mm): 2,800 lb (12.5 kN) spliced, 3,100 lb unspliced | elongation at break 3–4 %; knots or kinks cost up to 50 % | https://cdn.shopify.com/s/files/1/0838/8677/files/vectran-12-strand-12x12-tech-sheet.pdf | sourced. 3 mm Vectran is about 2.7x the MBL of 3 mm 7x19 stainless |
| Vectran creep | "No creep" / "zero creep in fiber" | qualitative only | same | sourced claim, no number |
| Dyneema creep at 20 % of break | SK75 about 0.1 %/month; SK78 about 1/3 of that (about 0.033 %/month) | continuous tension; temperature not stated | https://www.samsonrope.com/docs/default-source/technical-bulletins/tb_understanding-creep_mar2012_web.pdf | sourced. At 30 % load and 30–40 C, creep rises steeply (`unsourced`). DM20 is marketed as "creep-free" (not sourced here) |
| HMPE bend-over-sheave fatigue | DM20-XBO lives "5 or more times longer" than steel wire at D/d 20; XBO coating raises life 3–10x | 18–24 mm ropes, D/d = 20, 10–50 % of break, wet | Davies et al., OMAE2018-77530, https://archimer.ifremer.fr/doc/00470/58128/112881.pdf | sourced. Large ropes and wet conditions, so transfer to 2–4 mm braid over a fixed edge is not established |
| Recommended D/d for synthetics | not found | — | — | `unsourced`: maker guidance is typically D/d ≥ 8 for HMPE / LCP braid on sheaves and ≥ 3 to 5 over a pin. Over a fixed (non-rotating) edge, abrasion and heat, not bending, limit life |
| Vectran vs steel on tight bends (claim) | partly supported | — | Davies (HMPE vs steel); Ravenox (Vectran "excellent bend and flex fatigue", qualitative) | Vectran's low creep is supported (qualitatively). "Handles tight bends better than steel" is sourced only for HMPE at D/d 20. `unsourced`: Vectran and aramid lose strength over sharp edges, and Technora/Kevlar braid has poor self-abrasion/flex life without a jacket |
| Fibre moduli | not found | — | — | `unsourced`: Vectran HT about 65–75 GPa; Dyneema SK78 about 110–120 GPa; Technora about 70 GPa. Braided rope EA is about 30–50 % of fibre E × area |

## 5. Friction

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| Steel on PTFE | static 0.05–0.2 | dry | https://blog.misumiusa.com/coefficient-of-friction/ | sourced |
| PTFE on steel (pin-on-plate) | 0.06–0.1 (Table 1); 0.04–0.10 at large scale (Sonne); dry case study 0.071 | reciprocating | Bi and Mueller, Friction 7(3):268–281 (2019), https://link.springer.com/content/pdf/10.1007/s40544-018-0224-8.pdf | sourced |
| Acetal (POM) dynamic friction | homopolymer 0.20; copolymer 0.21 | counterface not stated (normally steel) | https://www.curbellplastics.com/wp-content/uploads/2022/11/Acetal-Data-Sheet.pdf | sourced |
| Steel on steel | dry: static 0.5–0.8, kinetic 0.42. Greased: static 0.16. Oiled: static 0.11–0.23, kinetic 0.081–0.084 | — | https://blog.misumiusa.com/coefficient-of-friction/ | sourced |
| Brass on steel (stand-in for bronze) | dry static 0.51, kinetic 0.44; lubricated static 0.11–0.19 | — | same | sourced. Bronze is not listed |
| Steel on nylon | static 0.4 | — | same | sourced |
| Dyneema / Vectran on polished steel or ceramic; Bowden liner | not found | — | — | `unsourced`: HMPE on polished steel about 0.05–0.10; Vectran on steel about 0.10–0.15; steel cable in PTFE Bowden liner about 0.05–0.10. Capstan effect: T_out/T_in = e^(μθ); at μ = 0.1 over 9 × 15° = 135° (2.36 rad) of total wrap the loss is 21 % |

## 6. Universal joints and flexible shafts

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| Huco T-series (plain bearing), OD 13 / 17 / 20 mm | static torque at break 65 / 120 / 150 N m; bore 6 / 8 / 10 mm; length 34 / 40 / 45 mm (bored TS); max angle 40° | 1200 rpm max | https://theengineer.markallengroup.com/production/content/uploads/2012/05/universal_joints.pdf | sourced (rows matched by order; confirm). At 17 N m the 13 mm T-series has a factor of 3.8 on break |
| Huco H-series (DIN 808, plain), OD 13 / 16 / 20 mm | static torque at break 30 / 40 / 120 N m; bore 8 / 6–10 / 10–12 mm; length 42 / 34–52 / 48–62 mm; max angle 45° | 1500 rpm | same | sourced. At 17 N m the 16 mm H-series has a factor of 2.4 on break |
| HPC JCS stainless, OD 10 / 13 mm | 3.6 / 4.4 N m at 100 rpm, 10°; bore 5 / 6; length 44 / 50; 45° | speed-rated, not static | https://www.hpceurope.com/docFichesTechniques/UniversalJoints.pdf | sourced |
| HPC H (needle), OD 16 / 20 mm | 5.8 N m at 2000 rpm / 22 N m at 250 rpm; bore 8 / 10; length 52 / 62; 45° | at 10°; factor 0.75 at 20° | same | sourced |
| Ruland/Belden US16 (stainless, friction bearing) | OD 25.3 mm, length 85.9 mm, rated 35.6 N m, peak 178 N m, 45°, 0.665 lb (0.30 kg) | — | https://docs.rs-online.com/96eb/A700000013994725.pdf | sourced. Larger OD than the 10–20 mm target |
| Mass and backlash of small U-joints | not found | — | — | `unsourced`: a pin-and-block joint has about 0.5–1° backlash new; mass of 13–16 mm OD steel joints is about 20–60 g |
| S.S. White 250AHX*E flexible shaft core | 30 in-lb (3.4 N m); unidirectional (CCW); 10,000 rpm; for short control runs, unsupported | — | https://datasheets.globalspec.com/ds/s-s-white-technologies/250ahx-e/f8463320-01ba-4ea5-b128-e1e92ebf3447 | sourced |
| McMaster flexible drive shafts (1/4–1/2 in cores) | max torque at a 12 in (305 mm) bend radius spans 1.9–158 in-lbf (0.2–17.9 N m) across the range | pairing of rows ambiguous in the extraction | https://www.mcmaster.com/products/flexible-drive-shafts | sourced with caveat. 17 N m needs the largest (1/2 in) core even at 305 mm bend radius, so a flexible shaft is marginal for 17 N m in a spine |
| Torsional deflection, min radius, bidirectional cores | not found | — | — | `unsourced`: bidirectional cores derate about 2–3x against unidirectional; torsional wind-up of a 1/2 in core is several degrees per metre per N m |

## 7. Spherical plain bearings and spherical washers

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| GE8E | d 8, D 16, B 8, C 5, dk 13 mm; α 15°; C 5.5 kN, C0 27.5 kN; 7 g | steel/steel, phosphated | https://www.kinex.sk/products/spherical-plain-radial-bearings/ | sourced |
| GE10E | 10/19/9/6, dk 16; 12°; 8.2 / 40.5 kN; 11 g | same | same | sourced |
| GE12E | 12/22/10/7, dk 18; 11°; 10.8 / 54 kN; 16 g | same | same | sourced |
| GE15ES / GE17ES | 15/26/12/9, dk 22; 8°; 17 / 85 kN; 25 g. 17/30/14/10, dk 25; 10°; 21.2 / 106 kN; 41 g | same | same | sourced |
| GE20ES | 20/35/16/12, dk 29; 9°; 30 / 146 kN; 61 g | same | same | sourced. Tilt angles of 8–12° in the ES range are below the 15° joint maximum |
| GE12-PW (Schaeffler, PTFE-film liner, maintenance-free) | d 12, D 26, B 16, C 12, dk 22.225 mm; α 13°; Cr 24 kN, C0r 60 kN; 43 g | — | https://medias-at.schaeffler.com/en/product/rotary/roulements-et-paliers-lisses/paliers-lisses/rotules/ge12-pw/p/347222 | sourced |
| Liner friction coefficient | not found | — | — | `unsourced`: PTFE composite liners about 0.03–0.15 (lower at high pressure); steel/steel greased about 0.08–0.20 |
| DIN 6319 C/D, M8 | C: d1 8.4, d2 17, h 3.2/3.5, r 12. D: d1 9.6 | dims in mm | https://www.ganternorm.com/en/products/3.2-Mounting-Positioning-Leveling-with-Retaining-Cables-Screws-Clamping-and-Supporting-Elements/Washers/DIN-6319-Spherical-Washers-Dished-Washers-Steel | sourced. The page does not label r explicitly as the sphere radius |
| DIN 6319 C/D, M10 / M12 / M16 | C d1 10.5 / 13 / 17; D d1 12 / 14.2 / 19; d2 21 / 24 / 30; h2 4 / 4.6 / 5.3; h3 4.2 / 5 / 6.2; r 15 / 17 / 22 | — | same | sourced |
| DIN 6319 allowed tilt | not found | — | — | `unsourced`: about ±2–3° alignment compensation, limited by the clearance of d1 on the bolt. Not usable for 15° joint rotation |

## 8. Printed filament

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| PETG (PolyLite) | E 1472 XY / 1087 Z MPa; UTS 31.9 XY / 13.4 Z MPa; flex 1174 MPa, 53.7 MPa XY | ISO 527 / 178 | https://cdn.shopify.com/s/files/1/0789/2979/files/PolyLite_PETG_TDS_V5.2.pdf | sourced. The Polymaker summary page lists PolyLite PETG XY UTS as 50.8 MPa (a newer TDS), so the versions disagree |
| PETG XY UTS (summary) | PolyLite 50.8; PolyMax 37.9 MPa | — | https://wiki.polymaker.com/polymaker-products/polymaker-filaments/technical-data-at-a-glance | sourced |
| ASA (PolyLite) | E 2379 XY / 1965 Z MPa; UTS 43.8 XY / 32 Z MPa; flex 3206 MPa, 73.4 MPa XY | ISO 527 / 178 | https://cdn.shopify.com/s/files/1/0603/6609/files/PolyLite_ASA_TDS_V5.1.pdf | sourced |
| PC XY UTS | PolyLite PC 69.1; PolyMax PC 53.4 MPa | Z not given | https://wiki.polymaker.com/polymaker-products/polymaker-filaments/technical-data-at-a-glance | sourced |
| PA12-CF10 (Fiberon), dry annealed | E 3311 XY / 1807 Z MPa; UTS 77.4 XY / 52.2 Z MPa; flex 2887 / 1453 MPa, 112.4 / 69.8 MPa; HDT 105 C at 1.8 MPa | annealed 100 C 16 h; ISO 527 / 178 / 75 | https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA12-CF10_V1.1_EN.pdf | sourced (dry/wet block assignment inferred). Wet: UTS 71.7 / 42.1 MPa |
| PA6-CF20 / PA612-CF15 XY UTS | 109.3 / 91.9 MPa | annealed | Polymaker wiki (above) | sourced |
| Compressive strength, printed | not found | — | — | `unsourced`: roughly equal to or above XY tensile for PETG/ASA/PC (about 50–80 MPa); CF-nylons about 70–100 MPa across layers |
| Creep guidance, printed | not found | — | — | `unsourced`: hold sustained stress to about 20–30 % of short-term strength for PETG/ASA at room temperature, and about 30–40 % for PC and CF-PA (dry). The 1000 h creep modulus is about 50–70 % of the short-term E for amorphous filaments. Layer-normal (Z) tension under a cable preload is the governing case |
| Forged/chopped carbon (compression-moulded) | not found | — | — | `unsourced`: E about 30–40 GPa, UTS about 200–300 MPa, quasi-isotropic in-plane |

## 9. Preload springs

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| ISO 10243 blue (medium), hole 16 / rod 8, L0 38 mm | R 33.9 N/mm; 11.4 mm → 386.5 N (long-life); 14.4 mm → 488.2 N (max) | HPC R204306 | https://shop.hpceurope.com/pdf/gb/R205.pdf | sourced |
| ISO 10243 blue, 16/8, L0 51 mm | R 26.4 N/mm; 15.3 mm → 403.9 N; 19.4 mm → 512.2 N | HPC R204308 | same | sourced |
| ISO 10243 red (heavy), 16/8, L0 38 mm | R 48.5 N/mm; 11.4 mm → 552.9 N | HPC R205306 | same | sourced |
| ISO 10243 red, hole 16, L0 25 mm | OD about 15.1 mm; R 75.7 N/mm ±10 %; long life 5 mm (20 %) → 379 N; max 7.5 mm (30 %) → 568 N | Berger R16-025 | https://berger-tools.co.uk/Die_Springs/R_-_Red_Die_Spring_Iso10243_-_Heavy_Load/PartPage/R16-025/ | sourced |
| ISO 10243, 10 mm hole | no row reaches 300 N (maximum about 171 N, red L0 76) | HPC | https://shop.hpceurope.com/pdf/gb/R205.pdf | sourced. 300–1000 N needs a 16 mm or larger die spring, or a disc stack |
| DIN 2093 disc 12.5 × 6.2 × 0.7, h0 0.3, l0 1.0 | 673 N at s = 0.23 mm (0.75 h0) | group 1 | https://aspenfasteners.com/content/pdf/Metric_DIN_2093_spec.pdf | sourced |
| DIN 2093 disc 14 × 7.2 × 0.8, h0 0.3, l0 1.1 | 813 N at s = 0.23 mm | — | same | sourced |
| DIN 2093 disc 16 × 8.2 × 0.9, h0 0.35, l0 1.25 | 1000 N at s = 0.26 mm | — | same | sourced. Stroke is tiny (0.26 mm per disc), so long travel needs a stack in series |

## 10. Ball studs / small ball joints in compression (optional)

| item | value | conditions | source (URL) | note |
|---|---|---|---|---|
| M8–M12 rod ends / ball-and-cup, axial compression rating | not found | — | — | `unsourced`: DIN 71805 ball sockets with 13–16 mm balls are rated about 1–3 kN axial (plastic socket lower). Tilt is typically ±20–30°. GE-bearing static ratings (above: 27–146 kN) are radial, not a model for a push-through ball joint |

---

## Unsourced or not found (summary)

- S-N or cycle-life data for rubber or PU loaded only in compression.
- The Lindley E0/G/k table, from memory only.
- The Gent–Meinecke original bending formula. Only secondary quotes were found, and they disagree (2/3 against 1/2 on S²).
- Bending-fatigue cycles of small stainless cable against D/d.
- Synthetic D/d recommendations, Vectran creep numbers, and fibre moduli.
- Fibre-on-steel friction and Bowden liner friction.
- Flexible-shaft torsional rate and bidirectional derating.
- Spherical-bearing liner friction and DIN 6319 allowed tilt.
- Creep guidance and compressive strength for printed filaments.
- Small ball-joint axial ratings.
