# Hollow shaft for the twist joint: maker data

Spine round 4 primary source (memo 124, question 5). Read 2026-12-16. Source ids are those in `index.md`. Only Misumi was read.
The values come from Misumi's 2019 US catalogue PDFs, because Misumi's live US site refused automated reads (HTTP 403).
Part numbers are the US prefixes (SPJ, FSPJ); other Misumi regions use other prefixes for the same family, which were not read.

## Hollow shafts SPJ / SSPJ / PSPJ / RSPJ (S1, pp. 276-277)

Outer diameter tolerance g6. Inner diameter d tolerance ±0.5. L in 1 mm increments.

| Type | Material | Hardness | Surface treatment |
|---|---|---|---|
| SPJ | 52100 bearing steel | induction hardened, 58 HRC min.; effective hardened depth on catalogue p. 199 (not read) | none |
| SSPJ | 440C stainless steel equivalent | 56 HRC min. | none |
| PSPJ | 52100 bearing steel | as SPJ | hard chrome plating, 750 HV min., 5 µm or more |
| RSPJ (D ≤ 30, L ≤ 500) | 52100 bearing steel | as SPJ | low temperature black chrome plating (not applied inside the bore) |

| D mm | L range mm (stainless in brackets) | d mm (stainless in brackets) | D tolerance (g6) mm | wall thickness deviation, 52100 | wall thickness deviation, 440C | C |
|---|---|---|---|---|---|---|
| 20 | 30–1200 (800) | 14 (8) | -0.007 / -0.020 | 0.4 or less | 4.0 or less | 1.0 or less |
| 25 | 35–1200 (1000) | 16 (10) | -0.007 / -0.020 | 0.6 or less | 4.0 or less | 1.0 or less |
| 30 | 35–1500 (1000) | 17 (12) | -0.007 / -0.020 | 1.0 or less | 4.0 or less | 1.0 or less |
| 35 | 35–1500 | 19 | -0.009 / -0.025 | 1.0 or less | — | 1.0 or less |

The page notes that the bore d "may vary due to the wall thickness deviations". The deviation is A − B, the thickest wall
minus the thinnest. The 440C value is 1.5 or less at D 8 and 4.0 or less from D 10 to D 30; D 35 to 50 have no stainless
row. Stainless shafts exist only in the sizes the catalogue marks with an asterisk, and D 25 and D 30 carry that mark.

Alterations on the same page: OD to h5 (code DKC; D 20–30: 0 / -0.009), L tolerance (LKC; L < 200: ±0.03), end boring VH7
(D 25 and 30: 20 mm), wrench flats (D 25: W 22; D 30: W 27, ℓ1 15).

Example part numbers in the catalogue's format: SPJ25-L for the 25 x 16 mm shaft, SPJ30-L for the 30 x 17 mm shaft.
**Finding:** no Misumi hollow shaft of D 30 has a 16 mm bore. It is 17 mm (SPJ) or 12 mm (SSPJ).

## Hollow shaft, ends configurable, FSPJ / FPSPJ (S2, pp. 288-289)

52100 bearing steel, induction hardened 58 HRC min. (FSPJ), or with hard chrome plating 750 HV min., 5 µm or more (FPSPJ). OD
tolerance g6. L 20.0–1500.0 in 0.5 mm steps, L ≤ D x 50. Bore t ±0.5.

| D mm | t (bore) mm |
|---|---|
| 20 | 14 |
| 25 | 16 |
| 30 | 17 |
| 35 | 19 |

## Not obtained

- Price: the 2019 catalogue sends the reader to misumiusa.com, and that site returned HTTP 403 to the fetch agent. See `prices.md`.
- Effective hardened depth (catalogue p. 199) and circularity and straightness (p. 198): the 2019 US PDFs for those pages return
  404 at the URL pattern that served the others.
