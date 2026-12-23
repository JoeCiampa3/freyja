# Twist hardware sources: flexible shafts (dg-006, Job A option 4b)

Date: 2026-12-14. Mechanics-scripting worker. 1 search and 3 fetches of the shared budget were used.
Every row is `fetch-summary`: a summarising WebFetch read, not a direct PDF read. Treat all as one step weaker than a direct read.

## FS. Flexible drive shafts

| id | part | core d mm | min bend radius mm | max torque | torsional deflection | src | how read |
|---|---|---|---|---|---|---|---|
| FS1 | HPC Masterflex FDS(Q)9 | 9.52 | 200 | up to about 28 N m at the largest radius in the torque-vs-radius row (row "13,00 ... 28,00"); the radius each value belongs to was not aligned by the tool | 0.30 deg same direction, 0.63 deg opposite direction, per 0.1 N m over 1 m (header reading by the tool) | S1, S2 | fetch-summary, columns partly unaligned |
| FS2 | HPC Masterflex FDS(Q)13 | 12.70 | 250 | up to about 56 N m at the largest radius (row "23,00 ... 56,00") | 0.11 / 0.20 deg per 0.1 N m over 1 m | S1, S2 | fetch-summary, columns partly unaligned |
| FS3 | HPC Masterflex FDS16 | 16.00 | 300 | 20 to 50 N m across the radius row | 0.06 / 0.13 deg per 0.1 N m over 1 m | S1, S2 | fetch-summary, columns partly unaligned |
| FS4 | McMaster flexible drive shafts (largest listed) | up to 5/8 in (15.9) core | 12 in (305) rating radius | 158 in lbf (17.9 N m) at a 12 in bend radius; 235 in lbf (26.6 N m) at 50 in | not listed | S3 | fetch-summary (filter values only, not tied to a size) |

Notes:
- HPC gives the bend radius as a formula, "Radius = (a² + b²) / 4b (mm)", and its first table's first number after "B" was read as the minimum bend radius. Its catalogue also says "Output efficiency >95%" and "For continuous use, the shaft should be lubricated every 3 months" (S1).
- Whether the deflection columns mean deg per 0.1 N m per metre was inferred by the tool from headers: `fetch-summary`, unit uncertain.
- The FS1 and FS2 torque at the smallest radius (200 and 250 mm) is the row's first value (13 and 23 N m) if the rows start at the minimum radius. That alignment is uncertain.

## Source list

- S1 HPC Europe, Masterflex FDS / FDSQ product sheet, https://shop.hpceurope.com/pdf/gbPDFauto/FDS%2Epdf
- S2 HPC Europe, FDS-FDSQ technical sheet, https://shop.hpceurope.com/docTech/an/TechFDS%2DFDSQ%2Epdf
- S3 McMaster-Carr, flexible drive shafts catalogue filters, https://www.mcmaster.com/products/flexible-drive-shafts
