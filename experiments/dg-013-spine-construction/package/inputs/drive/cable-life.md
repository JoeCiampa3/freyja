# Cable life, sheave ratio, modulus, Dyneema

## What this supports and what is still missing

- Supports: a Feyrer-type life estimate from two constant sets for neighbouring 8-strand classes, tested against small 7x19 stainless in one thesis; minimum D/d for 7x19 from several sources; rope modulus and stretch.
- Does not support a high-load life for 4 mm 7x19 directly: no source tested 7x19 at 2 to 3 kN (24 to 36 % of an 8.3 kN break).
- The MIL-DTL-83420 endurance test runs at about 1 % of break, so passing it says nothing about 25 to 35 %.
- Missing: Feyrer's own constants table (his errata PDF garbles in extraction), any 7x19 cycles table against D/d, any CBOS life for uncoated small SK75/SK78/DM20 cord.
- The two published moduli for 7x19 stainless differ by a factor of 2 before the area basis is settled; use a pull test.

Every row is tagged `fetch-summary`: downloads were blocked in this container, so no number here was read from the file itself. Text in double quotes was returned as a quotation by the fetch; other entries in the quote column are its paraphrase of the row. Some fetches were stored copies. All read 2026-12-22.

| Id | What | Value | Unit | Tag | Quote or row | URL | Read |
|---|---|---|---|---|---|---|---|
| L1 | Feyrer constants, Warrington 8x19, applied to 7x19 IWRC 304 stainless of 0.61 and 1.19 mm (Miyasaka, UW PhD 2017). Failure definition unclear: the thesis names both NA and N10 | b0 -2.064, b1 1.588, b2 8.056, b3 -2.577; fC 0.905 | - | `fetch-summary` | Table 5.2, same constants for both ropes; b1 and b3 "based on Warrington 8x19 wire rope" | https://digital.lib.washington.edu/researchworks/bitstreams/56475589-298c-4f02-9e10-62adc15af09c/download | 2026-12-22 |
| L2 | Feyrer constants, discard cycles with at most 10 % of ropes to be discarded at 95 % certainty | b0 0.188, b1 0.377, b2 6.232, b3 -1.750; fC 2.05 (polymer-covered steel core) | - | `fetch-summary` | Table 15, 8x36 Warr.-Seale, Lang lay (zZ), NA10; the paper says the constants are examples | https://link.springer.com/content/pdf/10.1007/s11668-022-01465-y.pdf | 2026-12-22 |
| L3 | Feyrer life formula | lg N = b0 + (b1 + b3 lg D/d)(lg S/d^2 - 0.4 lg R0/1770) + b2 lg D/d + lg fd + lg fL + lg fC | - | `fetch-summary` | "lg N = b0 + (b1 + b3 x lg D/d) x (lg S/d2 - 0.4 x lg R0/1770)" "+ b2 x lg D/d + lg fd + lg fL + lg fC" | https://www.bibliothek.tu-chemnitz.de/ojs/index.php/innoTRAC/article/view/456/185 | 2026-12-22 |
| L4 | Validity limits in Feyrer errata | d >= 6; l >= 10 d; groove r = 0.53 d; well lubricated | mm | `fetch-summary` | "d in mm nominal rope diameter for d >= 6 mm" | https://www.ift.uni-stuttgart.de/forschung/img/feyrer/Update-Rope.pdf | 2026-12-22 |
| L5 | Feyrer model against small 7x19 stainless, D/d 12.46 and 6.39, tension 10 to 35 N | measured life longer than predicted in experiments 1, 2, 4 | - | `fetch-summary` | "The results of experiment 1, 2, and 4 indicate that the actual BoS fatigue life cycles are longer than the models predicted." | https://digital.lib.washington.edu/researchworks/bitstreams/56475589-298c-4f02-9e10-62adc15af09c/download | 2026-12-22 |
| L6 | MIL-DTL-83420 Type I (bare) endurance test. Load is about 1 % of break | 1/16: 5.0 lb, 70,000; 3/32: 9.0 lb, 70,000; 1/8: 18.0 lb, 70,000; 5/32: 24.0 lb, 130,000 reversals | lb; reversals | `fetch-summary` | Table III, 7x19; "1 cycle = 2 reversals"; "test parameters, not design criteria"; composition B must keep 60 % of original strength, A 50 % | https://loosco.com/wp-content/uploads/MIL-DTL-83420.pdf | 2026-12-22 |
| L7 | MIL-DTL-83420 Type II (jacketed) endurance test | 1/16 to 1/8: 200,000; 5/32: 500,000 reversals, same tensions | reversals | `fetch-summary` | Table IV; the 1/16 and 3/32 rows are a best reading of scrambled text | https://loosco.com/wp-content/uploads/MIL-DTL-83420.pdf | 2026-12-22 |
| L8 | MIL test sheave. Which ratio is room temperature and which is -65 F is inferred (7.0 room), not read. D is taken as the groove root | 7.0 and 9.5 (1/16, 3/32, 1/8); 9.5 (5/32); D 0.875 / 1.188 in for 1/8, 1.484 in for 5/32 | D/d; in | `fetch-summary` | Table VI rows, flattened text; D = ratio x d and C = D + 3d both check for every row | https://www.nicopress.com/media/documents/Technical%20Info/Nicopress_MIL-DTL-83420.pdf | 2026-12-22 |
| L9 | Allowed stretch in the MIL test | 1.5 % at 60 % of minimum breaking strength | % | `fetch-summary` | Section 3.5.6 and 4.4.6, preload 1 % | https://loosco.com/wp-content/uploads/MIL-DTL-83420.pdf | 2026-12-22 |
| L10 | Minimum recommended sheave ratio for 7x19; the other values are L11 to L13 | 24 (Loos), 25 (S3i), 18 and 16 (cited by ARL Melbourne) | D/d | `fetch-summary` | Loos, 7x19 row: rope 0.125 in, tread 3 in; 0.156 in, 3 3/4 in | https://loosco.com/recommended-wire-rope-bend-radius/ | 2026-12-22 |
| L11 | S3i pulley rule | 25 | D/d | `fetch-summary` | "Pulley Diameter in mm for 7x19 construction wire rope = 25 x Rope Diameter (mm)" | https://www.s3i.co.uk/wire-rope-technical.php | 2026-12-22 |
| L12 | ARL Structures Note 424, aircraft control cable failures, 1/8 in 7x19 | 16 at 20 % of break; 18 | D/d | `fetch-summary` | "less than 16 rope diameters falls within a critical region in which cable life is relatively low" | https://apps.dtic.mil/sti/pdfs/ADA043347.pdf | 2026-12-22 |
| L13 | AID/DEV/92/68 endurance tests, carbon steel rope, construction not stated | 20, and tension at most 7 % of break | D/d | `fetch-summary` | "pulley/rope diameter ratios below 20 and rope tensioning loads greater than 7%" should be avoided | https://apps.dtic.mil/sti/tr/pdf/AD0709960.pdf | 2026-12-22 |
| L14 | Battelle 1974: 6x19 Warrington-Seale IWRC, improved plow steel, 12.7 mm. The nearest real high-load data found | D/d 10 at 20 %: 19,564; D/d 20 at 40 %: 38,788; D/d 30 at 60 %: 24,213 | cycles to failure | `fetch-summary` | Table 9, construction 3, 1/2 in, mean of four | https://apps.dtic.mil/sti/pdfs/ADA001673.pdf | 2026-12-22 |
| L15 | Battelle: 6x37 Warrington-Seale IWRC | 37,266 / 67,627 / 34,621 at the same three conditions | cycles to failure | `fetch-summary` | Table 9, construction 1, 1/2 in | https://apps.dtic.mil/sti/pdfs/ADA001673.pdf | 2026-12-22 |
| L16 | Horigome and Endo 2018, 2 mm ropes. Stainless2 fell to about 35 % at D/d 12. Which of 7x19 and 7x7 is Stainless1 was not established | D/d 12, 31.3 N, 70,000: strength about 100 %; at 147 N "greatly decreased"; D/d 5: broke | - | `fetch-summary` | "nearly equal to 100%"; at the 10 mm pulley Stainless1 and Stainless2 broke | https://t2r2.star.titech.ac.jp/rrws/file/CTT100759078/ATD100000413/ | 2026-12-22 |
| L17 | Life gain from D/d 20 to 24, Navy Wire-Rope Handbook I | about 9 to about 14 | relative life | `fetch-summary` | worked example from Figure 4-4, 6x25 filler wire | https://apps.dtic.mil/sti/pdfs/ADA955305.pdf | 2026-12-22 |
| L18 | Strand modulus. Taken on nominal area in dg-006, that gives EA about 597 kN at 4 mm; the page writes only "cross-sectional area" | 47.5 (S3i) and 97.1 (Ronstan) | GPa | `fetch-summary` | "7x19 = 47.5 kN/mm2" | https://www.s3i.co.uk/wire-rope-technical.php | 2026-12-22 |
| L19 | Ronstan modulus. On its metallic area of 0.013 in2 at 4 mm, EA is about 814 kN (computed) | 97.1 | GPa | `fetch-summary` | table row 7 x 19: 97.1 kN/mm2 (14,100 ksi) | https://www.ronstantensilearch.com/cable-system-load-comparison/ | 2026-12-22 |
| L20 | Ronstan 4 mm 7x19 break (9.4 kN computed) | 2,117 lb; metallic area 0.013 in2 | lb | `fetch-summary` | row WR6719-04M; "does not include the typical 10% reduction in cable strength due to swaging" | https://www.ronstantensilearch.com/?p=2399 | 2026-12-22 |
| L21 | Permanent constructional stretch of rope that is not pre-stretched | 0.10-0.25 light; 0.25-0.50 moderate; 0.50-1.00 heavy (design factor < 5) | % | `fetch-summary` | Table 3-4, 6-strand, wire-strand or wire-rope core | https://apps.dtic.mil/sti/pdfs/ADA955305.pdf | 2026-12-22 |
| L22 | Bridon-Bekaert permanent extension | 0.125 / 0.25 / 0.50, up to 1.00 with many bends | % | `fetch-summary` | second value of each pair, at about 8:1, 5:1 and 3:1; steel core is inferred, columns unlabelled | https://www.industry.gov.au/sites/default/files/adc/public-record/483-005g_-_attachment_7_-_bbrg_-_cranes_and_industrial_catalogue.pdf | 2026-12-22 |
| L23 | HPPE rope of about 20 mm (inferred), US7823496; fibre grade not confirmed. Not small cord | D/d 20, 22 % of break: 4,145 uncoated; 18,608 coated; 23,132 with PTFE; 123,591 with PTFE and coating | cycles to failure | `fetch-summary` | "The diameter of the sheaves is 20 times the diameter of the tested rope"; "2x22% of the Maximum Break Load" | https://patents.google.com/patent/US7823496 | 2026-12-22 |
| L24 | 2 mm Dyneema at under 1 % of break | D/d 12, 31.3 N, 70,000: over 90 % strength kept; D/d 3: over 40 % kept | - | `fetch-summary` | "competitive high strength efficiencies more than 90%"; "retained more than 40% of their original strengths" | https://t2r2.star.titech.ac.jp/rrws/file/CTT100759078/ATD100000413/ | 2026-12-22 |
| L25 | DM20 robot transmission. Its Table I gives D-to-d 1 to 2 for DM20 and 15 to 30 for stainless | "survived after half a million cycles of hopping" | cycles | `fetch-summary` | as given; the load is not stated in N | https://arxiv.org/pdf/1806.10632 | 2026-12-22 |
| L26 | Samson creep bulletin. About 1.2 and 0.4 % per year (computed) | SK75 0.1; SK78 0.033 at 20 % of break | % per month | `fetch-summary` | about 0.1 % per month; about one third of that | https://www.samsonrope.com/docs/default-source/technical-bulletins/tb_understanding-creep_mar2012_web.pdf | 2026-12-22 |
| L27 | DM20 creep; load not captured | under 0.3 in 100 days at 70 C | % | `fetch-summary` | total creep "less than 0.3 %", equated to 25 years at room temperature | https://arxiv.org/pdf/1806.10632 | 2026-12-22 |
| L28 | AmSteel-Blue 3 mm secant EA = 0.2 x 11.1 / 0.0070. Carried from dg-006 materials.md, not re-read | 317 at 3 mm (computed) | kN | `fetch-summary` | 20 % load: 0.70 % elongation; average break 11.1 kN | https://images.boatid.com/samson-rope/items/pdf/amsteel-blue-product-information.pdf | 2026-12-22 |
| L29 | DM20 stiffness as listed, not a braided cord EA | 50 | GPa | `fetch-summary` | Table I, "DM20 3500 50" | https://arxiv.org/pdf/1806.10632 | 2026-12-22 |
| L30 | Samson Rope User Manual, copy on Manualzilla | 8 | D/d | `fetch-summary` | "sheaves for braided ropes should be no less than eight times the rope diameter" | https://manualzilla.com/doc/5865173/the-rope-user-s-manual | 2026-12-22 |

## Reading the Feyrer constants
Form as read in innoTRAC: lg N = b0 + (b1 + b3 lg(D/d)) (lg(S/d^2) - 0.4 lg(R0/1770)) + b2 lg(D/d) + lg fd + lg fL + lg fC; S in N, d and D in mm, R0 in N/mm2.

Computed here, not sourced: d = 4 mm, R0 = 1770, fd = fL = fC = 1. One N is one bending cycle over one sheave.

| D/d | S N | set A, Warrington 8x19 (L1) | set B, 8x36 WS NA10 (L2) |
|---|---|---|---|
| 13 | 1000 / 2000 / 3000 | 40,400 / 16,600 / 9,900 | 20,200 / 6,800 / 3,600 |
| 20 | 1000 / 2000 / 3000 | 177,000 / 52,100 / 25,500 | 76,600 / 20,500 / 9,500 |
| 25 | 1000 / 2000 / 3000 | 380,000 / 94,100 / 41,600 | 153,000 / 36,400 / 15,700 |
| 44 | 1000 / 2000 / 3000 | 2,640,000 / 421,000 / 144,000 | 875,000 / 155,000 / 56,200 |

Cautions: 7x19 is a 6-strand rope on a strand core, neither set is its class; 4 mm is below the d >= 6 mm limit in Feyrer's errata; which failure definition set A predicts is unresolved in the thesis. A rope wound on and off a drum sector only part way flexes only part of its length, and a drum layer is not a sheave.
## Not read
- hal.archives-ouvertes.fr Davis2013 (CBOS modelling): bot wall. US11713545 (CBOS): the results are in a figure, and are for Vectran. Sava and Carl Stahl cycle tables: none found.
- UW thesis fatigue cycles appear only in Figures 5.8 to 5.11, which the fetch could not read. The thesis gives the 0.61 mm rope's breaking strength as 222 N in one place and 311 N in another.
