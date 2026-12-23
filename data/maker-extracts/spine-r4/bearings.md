# Twist joint bearings: maker data

Spine round 4 primary source (memo 124, question 5). Read 2026-12-16 on Joe's PC. Numbers are verbatim from the maker's page
or PDF; source ids are those in `index.md`. ISO dimension series 68 and 69 are the same parts under two naming schemes:
NSK, NTN and Misumi write 6805 and 6905, SKF writes 61805 and 61905. All four makers list 25 x 37 x 7 and 25 x 42 x 9.
Load ratings are ISO 281 / ISO 76 basic ratings as each maker prints them. No maker states a temperature for a rating.

## Finding: the 6805 static rating differs by maker

Memo 124 used C0 = 3.15 kN for two 6805-2RS (static safety factor 1.60 against a 1.5 bar; it noted the rating was not from
the maker's sheet). The maker values for a contact-sealed or plain 25 x 37 x 7 bearing:

| Maker, part | C kN | C0 kN | C0 / 3.15 | SF if it scales with C0 (1.60 x C0/3.15) | Source |
|---|---|---|---|---|---|
| NSK 6805 (open, Z, ZZ, V, VV, DU, DDU share one row) | 4.95 | 3.15 | 1.000 | 1.60 | B1 p. 11; B2 |
| NTN 6805JR (open, ZZ, LLB, LLU share one row) | 4.75 | 2.95 | 0.937 | 1.50 | B3 p. B-24 |
| SKF 61805-2RS1 (same row for -2RZ and open) | 4.36 | 2.6 | 0.825 | 1.32 | B4 p. 272 |
| SKF W 61805-2RS1 (stainless) | 3.38 | 2.5 | 0.794 | 1.27 | B4 p. 324 |
| Misumi B6805DDU (contact sealed, 52100) | 4.5 | 3.15 | 1.000 | 1.60 | B5 p. 1026 |
| Misumi B6805ZZ (shielded, 52100) | 4.30 | 2.95 | 0.937 | 1.50 | B5 p. 1018 |
| Misumi SB6805ZZ (440C) | 3.66 | 2.35 | 0.746 | 1.19 | B5 p. 1018 |

The SF column assumes the memo 124 factor is C0 over a fixed equivalent static load. That assumption is mine, not a
maker's. SKF's rating is 17.5 % below 3.15 kN. Memo 124 named a 6 % shortfall as the point where the twist joint needs wider
spacing. NTN and Misumi ZZ are 6.3 % below. Misumi's own catalogue gives two ratings for the same envelope: DDU 3.15 kN
and ZZ 2.95 kN.

## NSK

B1: NSK "Deep Groove Ball Bearings" brochure (Americas), SRDG/APB/25, (c) NSK 2025, pp. 11-12. One row per basic number
covers open, Z, ZZ, V, VV, DU, DDU (DDU = contact rubber seal both sides, the 2RS equivalent). Limiting speeds in min^-1.

| d mm | D mm | B mm | No. | C N | C0 N | grease, open/Z/ZZ/V/VV | grease, DU/DDU | oil, open/Z |
|---|---|---|---|---|---|---|---|---|
| 25 | 37 | 7 | 6805 | 4 950 | 3 150 | 18 000 | 10 000 | 22 000 |
| 25 | 42 | 9 | 6905 | 7 750 | 4 550 | 16 000 | 10 000 | 19 000 |
| 30 | 42 | 7 | 6806 | 5 200 | 3 650 | 15 000 | 9 000 | 18 000 |
| 30 | 47 | 9 | 6906 | 7 950 | 5 000 | 14 000 | 8 500 | 17 000 |

B2: NSK per-part pages (www.nsk.com/engineering/<part>-apn.html). Mass is "(approx.)". The pages for 6805DDU and 6806DDU
return 404, so the contact-sealed mass of those two sizes is not on NSK's site. r min = 0.3 mm on every page read.

| Part | seal (page text) | C N | C0 N | grease limit min^-1 | mass kg | f0 |
|---|---|---|---|---|---|---|
| 6805 | open | 4950 | 3150 | 18000 | 0.021 | |
| 6805ZZ | ZZ, shield both sides | 4950 | 3150 | 18000 | 0.021 | |
| 6805ZZC2 | ZZ, clearance C2 | 4950 | 3150 | 18000 | 0.021 | 16.1 |
| 6805VV | VV, rubber non-contact seal both sides | 4950 | 3150 | 18000 | 0.021 | |
| 6806 | open | 5200 | 3650 | 15000 | 0.024 | |
| 6806ZZ | ZZ | 5200 | 3650 | 15000 | 0.024 | |
| 6806VV | VV | 5200 | 3650 | 15000 | 0.024 | |
| 6905ZZ | ZZ | 7750 | 4550 | 16000 | 0.042 | |
| 6905DDU | DDU, rubber contact seal both sides | 7750 | 4550 | 10000 | 0.042 | |
| 6906DDU | DDU | 7950 | 5000 | 8500 | 0.052 | |

6805ZZC2 page: da min 27, da max 27, Da max 35, ra max 0.3 mm; tolerance ISO normal class; pressed steel cage.

## NTN

B3: NTN "Ball and Roller Bearings" CAT. No. 2203/E (imprint AE81 CAT.No.2203/E 20.09.06), pp. B-24 and B-25 (PDF p. 111).
One row per number covers open, ZZ, LLB (non-contact sealed), LLH (low torque sealed) and LLU (contact sealed) as marked.
Allowable speed in min^-1.

| d | D | B | rs min | rNS min | No. | Cr kN | C0r kN | Cu kN | f0 | grease: open, ZZ, LLB, LLF / Z, LB, LF | oil: open, Z, LB, LF | LLH / LH | LLU / LU | mass kg (approx.) | sealed types listed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 37 | 7 | 0.3 | 0.3 | 6805JR | 4.75 | 2.95 | 0.208 | 16.1 | 18 000 | 21 000 | — | 10 000 | 0.022 | ZZ, LLB, LLU |
| 25 | 42 | 9 | 0.3 | 0.3 | 6905 | 7.80 | 4.55 | 0.345 | 15.4 | 16 000 | 19 000 | 11 700 | 9 800 | 0.042 | ZZ, LLB, LLH, LLU |
| 30 | 42 | 7 | 0.3 | 0.3 | 6806JR | 5.20 | 3.65 | 0.244 | 16.5 | 15 000 | 18 000 | 10 500 | 8 800 | 0.026 | ZZ, LLB, LLH, LLU |
| 30 | 47 | 9 | 0.3 | 0.3 | 6906 | 8.00 | 5.00 | 0.365 | 15.8 | 14 000 | 17 000 | 10 000 | 8 400 | 0.048 | ZZ, LLB, LLH, LLU |

Mounting (p. B-25), da min / da max / Da max mm: 6805JR 27 / 28 / 35; 6905 27 / 29 / 40; 6806JR 32 / 33 / 40; 6906 32 / 34 / 45.

## SKF

B4: SKF "Rolling bearings" PUB BU/P1 17000/1 EN, October 2018, p. 272 (PDF p. 274) and p. 324 (PDF p. 326). SKF's live product
pages serve a script shell to automated readers; a later SKF online value, if one exists, was not read. Reference and limiting
speed in r/min; a dash means none listed.

| d | D | B | Designation | C kN | C0 kN | Pu kN | reference speed | limiting speed | mass kg |
|---|---|---|---|---|---|---|---|---|---|
| 25 | 37 | 7 | 61805-2RS1 | 4,36 | 2,6 | 0,125 | – | 11 000 | 0,022 |
| 25 | 37 | 7 | 61805-2RZ | 4,36 | 2,6 | 0,125 | 38 000 | 19 000 | 0,022 |
| 25 | 37 | 7 | 61805 | 4,36 | 2,6 | 0,125 | 38 000 | 24 000 | 0,022 |
| 25 | 42 | 9 | 61905-2RS1 | 7,02 | 4,3 | 0,193 | – | 10 000 | 0,045 |
| 25 | 42 | 9 | 61905-2RZ | 7,02 | 4,3 | 0,193 | 36 000 | 18 000 | 0,045 |
| 25 | 42 | 9 | 61905 | 7,02 | 4,3 | 0,193 | 36 000 | 22 000 | 0,045 |
| 30 | 42 | 7 | 61806-2RS1 | 4,49 | 2,9 | 0,146 | – | 9 500 | 0,025 |
| 30 | 42 | 7 | 61806-2RZ | 4,49 | 2,9 | 0,146 | 32 000 | 16 000 | 0,025 |
| 30 | 42 | 7 | 61806 | 4,49 | 2,9 | 0,146 | 32 000 | 20 000 | 0,025 |
| 30 | 47 | 9 | 61906-2RS1 | 7,28 | 4,55 | 0,212 | – | 8 500 | 0,051 |
| 30 | 47 | 9 | 61906-2RZ | 7,28 | 4,55 | 0,212 | 30 000 | 15 000 | 0,051 |
| 30 | 47 | 9 | 61906 | 7,28 | 4,55 | 0,212 | 30 000 | 19 000 | 0,049 |

Stainless steel (section 1.4, p. 324; mass in g):

| d | D | B | Designation | C kN | C0 kN | Pu kN | reference speed | limiting speed | mass g |
|---|---|---|---|---|---|---|---|---|---|
| 25 | 37 | 7 | W 61805-2RS1 | 3,38 | 2,5 | 0,108 | – | 11 000 | 21 |
| 25 | 37 | 7 | W 61805-2Z | 3,38 | 2,5 | 0,108 | 38 000 | 19 000 | 21 |
| 25 | 42 | 9 | W 61905-2RS1 | 6,05 | 4,5 | 0,193 | – | 10 000 | 39,5 |
| 30 | 42 | 7 | W 61806-2RS1 | 3,58 | 2,9 | 0,125 | – | 9 500 | 24 |
| 30 | 47 | 9 | W 61906-2RS1 | 6,24 | 5 | 0,212 | – | 8 500 | 47 |

Mounting (p. 273), 61805 row group: da min 27, da max 27,3 (2RS1) / 28,4 (2RZ), Da max 35, ra max 0,3 mm; kr 0,015, f0 14.

## Misumi

B5: Misumi FA mechanical components catalogue 2019 (US), pp. 1018 (double shielded B6___ZZ) and 1026 (non-contact sealed
B6___VV and contact sealed B6___DDU; one row per size covers both). 52100 bearing steel; JIS B 1514 Class 0; NBR seals.
Allowable speed is "(Reference)". The page states operating temperature -10 to +110 °C for shielded and non-contact sealed,
and -10 to +100 °C for contact sealed. Misumi's live US site refused automated reads (HTTP 403), so a newer value was not read.

| Part | d | D | B | r min | Cr kN | Cor kN | speed rpm (ref.) | mass g (ref.) |
|---|---|---|---|---|---|---|---|---|
| B6805VV / B6805DDU | 25 | 37 | 7 | 0.3 | 4.5 | 3.15 | 10000 | 21 |
| B6905VV / B6905DDU | 25 | 42 | 9 | 0.3 | 7.05 | 4.55 | 10000 | 42 |
| B6806VV / B6806DDU | 30 | 42 | 7 | 0.3 | 4.7 | 3.65 | 9000 | 24 |
| B6906VV / B6906DDU | 30 | 47 | 9 | 0.3 | 7.25 | 5 | 8500 | 52 |
| B6805ZZ | 25 | 37 | 7 | 0.3 | 4.30 | 2.95 | 18000 | 22 |
| B6905ZZ | 25 | 42 | 9 | | 7.05 | 4.55 | 16000 | 42 |
| B6806ZZ | 30 | 42 | 7 | 0.3 | 4.70 | 3.65 | 15000 | 26 |
| B6906ZZ | 30 | 47 | 9 | | 7.25 | 5.00 | 14000 | 48 |
| SB6805ZZ (440C) | 25 | 37 | 7 | 0.3 | 3.66 | 2.35 | 18000 | 22 |
| SB6905ZZ (440C) | 25 | 42 | 9 | | 5.60 | 3.63 | 16000 | 42 |
| SB6806ZZ (440C) | 30 | 42 | 7 | 0.3 | 3.86 | 2.72 | 15000 | 26 |
| SB6906ZZ (440C) | 30 | 47 | 9 | | 6.15 | 4.01 | 14000 | 48 |

Misumi's relative dimensions (Ds min / Ds max / dh max / R max, mm): B6805VV/DDU 27 / 27 / 35 / 0.3; B6805ZZ 27 / 28 / 35 / 0.3;
B6806VV/DDU 32 / 32 / 40 / 0.3.

## Differences between makers

- C0 at 25 x 37 x 7: NSK 3.15, Misumi DDU 3.15, NTN 2.95, Misumi ZZ 2.95, SKF 2.6 kN (stainless: SKF 2.5, Misumi 2.35).
- C at 25 x 37 x 7: NSK 4.95, NTN 4.75, Misumi DDU 4.5, Misumi ZZ 4.30, SKF 4.36 kN.
- Contact-sealed speed limit at 25 x 37 x 7: SKF 11 000 r/min, NSK DDU 10 000, NTN LLU 10 000, Misumi 10 000 rpm (reference).
- Mass at 25 x 37 x 7: SKF 0.022 kg, NTN 0.022, NSK 0.021, Misumi DDU 21 g, ZZ 22 g.
- At 30 x 42 x 7 the four makers agree more closely: C0 NSK 3.65, NTN 3.65, Misumi 3.65, SKF 2.9 kN.
