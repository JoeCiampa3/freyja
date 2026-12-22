# Parts and belt alternative

## What this supports and what is still missing

- Supports: singly sold idler pulleys with load limits, swage balls and studs, keyless bushes and clamp couplings at 20 and 25 mm, and torque limiters covering 0 to 210 N m.
- The 20 and 25 mm hub options are rated 273 to 443 N m by their makers or sellers, above the 250 N m asked about.
- A 5 mm GT3 belt does not reach 30 N m at 24 to 40 teeth and 25 mm width: 3.7 to 7.2 N m computed from the Gates table.
- Missing: belt backlash in mm from any source (words only); clutch slip accuracy; prices for the pulleys above 1/16 in and for the limiters; stud breaking load; 8M belt ratings.
- All dimensions came through a summariser from flattened tables: check the maker drawing before cutting anything.

Every row is tagged `fetch-summary`: downloads were blocked in this container, so no number here was read from the file itself. Text in double quotes was returned as a quotation by the fetch; other entries in the quote column are its paraphrase of the row. Some fetches were stored copies. All read 2026-12-22.

| Id | What | Value | Unit | Tag | Quote or row | URL | Read |
|---|---|---|---|---|---|---|---|
| P1 | Phenolic and MS24566 control pulleys. Part page gives the MS20219-1 groove as 1.000 in | MS20219-1: 1.312 x 0.250, 480; -2: 1.750 x 0.250, 480; -4: 2.625 x 0.250, 920; MS24566-1B: 1.250 x 0.190, 300 | in (OD x bore); lb | `fetch-summary` | rows for 1/16 and 3/32 in cable, sealed ball bearing | https://www.aircraftspruce.com/pdf/2025Individual/Cat25141.pdf | 2026-12-22 |
| P2 | Control pulleys for 3 to 5 mm rope | MS20220-1: 1.755, 500; -2: 3.005, 1680; -3: 4.255, 2500; bore 0.3125 | in (OD); lb | `fetch-summary` | rows for 1/8, 5/32 and 3/16 in cable, sealed ball bearing | https://www.aircraftspruce.com/pdf/2025Individual/Cat25141.pdf | 2026-12-22 |
| P3 | MS20219-1 | 57.75 | USD each | `fetch-summary` | "$57.75 per each" | https://www.aircraftspruce.com/catalog/pnpages/MS20219-1.php | 2026-12-22 |
| P4 | MS20664 single-shank ball; column meaning inferred | 1/16: ball 0.212, L 0.2685; 3/32: 0.282, 0.384; 1/8: 0.350, 0.500; 5/32: 0.424, 0.616 | in | `fetch-summary` | listed cable strengths 480, 920, 2,000, 2,800 lb | https://www.bergencable.com/wp-content/uploads/specs/wire_rope_cable/ms20664_single_shank_ball.pdf | 2026-12-22 |
| P5 | Trantorque OE metric, steel. Stainless finish carries a 0.3 multiplier, electroless nickel 0.6 | 20 mm: 315 (OD 35, L 24, install 150); 25 mm: 443 (OD 38, L 25, install 185) | N m | `fetch-summary` | rows TTQM2035 and TTQM2538, columns matched by position | https://fulltech.rs/files/webshop_docs/trantorque_oe_metric.pdf | 2026-12-22 |
| P6 | Trantorque GT 25 mm | 390; OD 45, L 47.6; GBP 65.42 ex VAT | N m | `fetch-summary` | RS 754-2570, 6202825UP | https://uk.rs-online.com/p/locking-bushes/7542570 | 2026-12-22 |
| P7 | Trantorque GT 20 mm | 273; OD 45, L 47.6; install 170; USD 144.85 | N m | `fetch-summary` | 6202811UP, factory order | https://murdockindustrial.com/products/6202811UP-Fenner-Drives-Trantorque-GT-Steel-d-20mm | 2026-12-22 |
| P8 | Ruland rigid clamp coupling, 25 to 20 mm. The 303 stainless version is listed at 120 N m in the RS search title | 400; OD 45, L 75; GBP 108.49 ex VAT | N m | `fetch-summary` | MCLX-25-20-F, 1215 steel | https://uk.rs-online.com/web/p/rigid-couplings/0605064 | 2026-12-22 |
| P9 | S3i swage stud for 4 mm wire. M8 is GBP 3.94. No breaking load on the page | L 110, thread 48, body 7.5; GBP 3.83 inc VAT; right or left hand | mm | `fetch-summary` | SSM-040-M6 and SSM-040-M6-L | https://www.s3i.co.uk/swage-stud-metric-thread.php | 2026-12-22 |
| P10 | Torque-limiting shaft couplings, 0-102 and 0-203 N m (computed). The 25x25 parts are on the 25 mm page of the same site. No price | single spring 0-75, double spring 0-150; OD 3 11/16 in; bores 20x20, 20x25, 25x25 | ft lbf | `fetch-summary` | 4782N135 to 4782N141 | https://www.mcmaster.com/products/torque-limiters/shaft-diameter~20-mm/ | 2026-12-22 |
| P11 | Tsubaki friction torque limiters; the TL250 and TL350 ranges agree with the Tsubaki Europe catalogue | TL250-2: 14-54; TL350-1: 20-74; TL350-2: 34-149; TL500-1: 47-210; TL500-2: 88-420 | N m | `fetch-summary` | max bore 22, 25 and 42 mm; mass 0.6, 1.2 and 3.5 kg | https://rodavigo.net/catalogos/TSUBAKI/02%20Ruedas%20libres%20y%20componentes%20mec%C3%A1nicos/04%20Limitadores%20de%20par.pdf | 2026-12-22 |
| P12 | Gates GT3 5 mm rating. At 25 mm: 3.7 and 7.2 N m (computed). A continuous-life rating, not a peak | 24 teeth: 18.0; 40 teeth: 34.9 at 10 rpm, 15 mm wide; x1.82 for 25 mm | lb in | `fetch-summary` | 10 rpm row "11.5 13.7 15.8 18.0 ... 34.9"; "Width Multiplier 0.54 1.00 1.40 1.82" | https://www.maxiparts.com.au/Documents/Supplier/Gates/light-power-and-precision-manual.pdf | 2026-12-22 |
| P13 | Belt tooth clearance; GT3 is described as slightly better than trapezoidal at light load | no number found; HTD about four times a trapezoidal belt on small sprockets | - | `fetch-summary` | "is approximately four times greater than an equivalent timing belt drive" | https://www.maxiparts.com.au/Documents/Supplier/Gates/light-power-and-precision-manual.pdf | 2026-12-22 |
| P14 | SDP/SI on GT2 and HTD | words only | - | `fetch-summary` | GT2 has "as little or less backlash than trapezoidal timing belt drives" | https://www.sdp-si.com/resources/beltdesignoperations.php | 2026-12-22 |

## Doubts
- P1: a pulley with a 1.0 in groove on 3/32 in cable is D/d 11, below every minimum in cable-life.md; only the 3 in and larger MS20220 sizes reach 19 to 24 on 5/32 to 1/8 in, and that is by outside diameter; the groove ratio is lower.
- P5 and P7 are different product lines of Trantorque; RS lists 6202820UP as a 24 mm bore, so do not read the code as the bore.
- P10: a 0 to 150 ft lbf limiter must be set by test; no accuracy is stated.
## Not read
- McMaster pulley pages (binary), Misumi torque limiter (no ratings), Scribd belt manuals (wrapper only). No capstan drum or Misumi clamp hub rating was found.
