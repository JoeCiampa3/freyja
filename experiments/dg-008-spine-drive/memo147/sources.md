# Memo 147 sources

The cable life rows used here are `package/sources/cable-life.md` L1 to L16 (read 2026-12-22, all `fetch-summary`). Rows added for this
memo, read 2026-12-23, also `fetch-summary`: the fetch tool returned a summary, so no number below was read from the file itself.

| Id | What | Value | Tag | URL |
|---|---|---|---|---|
| M1 | Navy Wire-Rope Handbook vol. II (1976): life is plotted against a "life factor" = design factor x D/d | Eq. 3-2; Figure 3-11, values not extracted | `fetch-summary` | https://apps.dtic.mil/sti/pdfs/ADA955309.pdf |
| M2 | Same handbook: reverse bends cost life | average factor 0.717 (Table 3-2) | `fetch-summary` | as M1 |
| M3 | Same handbook: its data "should be used qualitatively, not quantitatively" | quotation | `fetch-summary` | as M1 |
| M4 | ISO 606 simplex roller chain, minimum tensile strength | 05B-1 5.0 kN; 06B-1 9.0 kN (8.9 on a second maker table); 08B-1 18.0 kN; 10B-1 22.4 kN | `fetch-summary` | https://bepltd.com/cdn/shop/files/BS-ROLLER-CHAIN.pdf and https://docs.rs-online.com/9be6/A700000015007829.pdf |

Not found: any bending-fatigue cycle table for 7x19 cable at 20 to 40 % of its breaking load, bare or jacketed; ISO 606 chain fatigue
("minimum dynamic strength") values. Not fetched: the breaking load of Battelle's 12.7 mm rope; 102.3 kN (23,000 lb) is the usual
catalogue figure for 1/2 in 6x19 IWRC improved plow and is used only to place Feyrer's formula beside Battelle's points.
