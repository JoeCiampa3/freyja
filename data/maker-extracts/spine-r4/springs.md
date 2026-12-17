# Springs for round 4: maker data

Spine round 4 primary source (memo 124, question 5: a lumbar level needs 4 to 6.5 J over its bend). Read 2026-12-16. Source ids
are those in `index.md`.

The window is the one asked for: outer diameter 12 to 40 mm and free length up to 150 mm. Rows are ranked by energy per solid
length, E / Ls, where E = 0.5 x rate x (max deflection)² and max deflection is the limit each maker states. The rate, length and
load columns are the catalogue's own values. E, E/Ls and E/L0 are computed from them by `0.5 * k * dmax**2`. Each maker states
its deflection limit differently:

- Lee Spring Standard Series (metric): to solid height. The table gives the load at solid height and no other limit.
- Lee Spring HEFTY die springs: the top of the series' "Ideal Operating Range" as a percentage of free length. Lee prints
  the range in each page header and no maximum deflection. Going past it toward solid is possible but outside Lee's stated range.
- Misumi SW coil springs: the deflection listed for 300,000 operations, the largest of its three columns.
- Schnorr disc springs: s = 0.75 h0, the last point the catalogue tables. Energy per disc is the trapezoid rule over the
  catalogue's points (0, 0), (0.25 h0, F), (0.5 h0, F), (0.75 h0, F), because disc springs are not linear. A stack of n
  discs in series has n times the energy and n times the length, so E/t and E/l0 hold for any series stack.

Parse checks against each table's own arithmetic. Lee Standard: rate x (L0 − Ls) / load at solid − 1 has median −0.001 over
608 rows, and 3 first rows of a group are off by 10 to 14 % (LCM050AA 01, LCM063AC 01, LCM100C 01, all outside the window).
Lee HEFTY: rate x stated % x L0 / listed load − 1 has median 0.000 over 490 rows, and one row is off by −15 % (LHL 750C 05).
Schnorr: s at 0.75 h0 matches 0.75 x h0 within 0.4 % on all 363 rows. Misumi SWL22, SWM25 and SWL12 group loads match the
printed page. Lee's online spec for LCM200LM 03 M (L2) gives rate 1.25 N/mm against 1.23 in the catalogue. Solid height and
load at solid are the same in both.

## Summary

| Maker, series | Rows in window | Most energy in window | Best E / Ls in window | Rows ≥ 4 J |
|---|---|---|---|---|
| Lee Standard (metric), music wire | 152 | 11.63 J (LCM200HN 05: OD 18, L0 145) | 381 mJ/mm (LCM200LM 03) | 19 |
| Lee HEFTY die, chrome silicon / music wire | 286 | 43.96 J (LHL 1500AB 08: OD 36.6, L0 139.7) | 597 mJ/mm (LHL 1500AB 07) | 172 |
| Misumi SWL/SWM/SWH/SWB (D 12 to 25 only) | 438 | 36.05 J (SWB25-150) | not computable: no solid length given (best E/L0 241 mJ/mm, SWB25) | 293 |
| Schnorr disc, standard material, De 12 to 40 | 117 distinct geometries | 3.45 J per disc (013 100: 40 x 20.4 x 2.5) | 1378 mJ/mm per disc (013 100) | 0 single discs |

The shortest stock parts that store 4 J within their maker's limit: Lee Standard LCM200G 04, 4.41 J, OD 12, L0 55, Ls 29,
load at solid 344 N (next: LCM200KK 02, 4.10 J, OD 22, L0 62, Ls 15, 177 N). Lee HEFTY LHL 1250A 01, 4.20 J, OD 30.5, L0 38.1,
631 N at 35 % deflection. The HEFTY rows above 4 J carry 180 to 3450 N at the top of their ideal range.

## Lee Spring, Compression Springs: Standard Series (Metric)

L1: Lee Spring US catalogue (2025), PDF pp. 135-151, printed pp. 133-149 (printed = PDF − 2). Ends ground; music wire,
zinc-plated, or 302 stainless. Rate and load at solid are for music wire; for 302 stainless Lee says multiply both by 5/6.
Stock number suffix M = music wire, S = 302 stainless. Top 25 by E / Ls:


| Part (add M or S) | PDF p. | OD mm | hole mm | rod mm | wire mm | free L0 mm | solid Ls mm | rate N/mm | load at solid N | max defl. mm (L0-Ls) | E J | E/Ls mJ/mm | E/L0 mJ/mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LCM200LM 03 | 151 | 27.00 | 28.00 | 22.00 | 2.00 | 135.00 | 21.000 | 1.23 | 142.21 | 114.00 | 7.993 | 380.6 | 59.2 |
| LCM200LM 02 | 151 | 27.00 | 28.00 | 22.00 | 2.00 | 88.50 | 15.000 | 1.89 | 142.21 | 73.50 | 5.105 | 340.3 | 57.7 |
| LCM200KK 04 | 151 | 22.00 | 22.90 | 17.10 | 2.00 | 135.00 | 29.000 | 1.63 | 177.29 | 106.00 | 9.157 | 315.8 | 67.8 |
| LCM200KK 03 | 151 | 22.00 | 22.90 | 17.10 | 2.00 | 94.00 | 21.000 | 2.38 | 177.29 | 73.00 | 6.342 | 302.0 | 67.5 |
| LCM200LM 01 | 151 | 27.00 | 28.00 | 22.00 | 2.00 | 58.00 | 11.000 | 2.98 | 142.21 | 47.00 | 3.291 | 299.2 | 56.7 |
| LCM200HN 05 | 150 | 18.00 | 18.60 | 13.40 | 2.00 | 145.00 | 41.000 | 2.15 | 220.36 | 104.00 | 11.627 | 283.6 | 80.2 |
| LCM200KK 02 | 151 | 22.00 | 22.90 | 17.10 | 2.00 | 62.00 | 15.000 | 3.71 | 177.29 | 47.00 | 4.098 | 273.2 | 66.1 |
| LCM200HN 04 | 150 | 18.00 | 18.60 | 13.40 | 2.00 | 98.00 | 29.000 | 3.19 | 220.36 | 69.00 | 7.594 | 261.9 | 77.5 |
| LCM160K 03 | 151 | 21.60 | 22.60 | 17.50 | 1.60 | 110.00 | 16.800 | 1.00 | 94.89 | 93.20 | 4.343 | 258.5 | 39.5 |
| LCM200HN 03 | 150 | 18.00 | 18.60 | 13.40 | 2.00 | 68.00 | 21.000 | 4.69 | 220.36 | 47.00 | 5.180 | 246.7 | 76.2 |
| LCM160K 02 | 151 | 21.60 | 22.60 | 17.50 | 1.60 | 73.50 | 12.000 | 1.52 | 94.89 | 61.50 | 2.875 | 239.5 | 39.1 |
| LCM200KK 01 | 151 | 22.00 | 22.90 | 17.10 | 2.00 | 41.00 | 11.000 | 5.83 | 177.29 | 30.00 | 2.623 | 238.5 | 64.0 |
| LCM200GM 05 | 148 | 14.50 | 15.10 | 9.90 | 2.00 | 105.00 | 41.000 | 4.52 | 284.07 | 64.00 | 9.257 | 225.8 | 88.2 |
| LCM200HN 02 | 150 | 18.00 | 18.60 | 13.40 | 2.00 | 45.00 | 15.000 | 7.23 | 220.36 | 30.00 | 3.253 | 216.9 | 72.3 |
| LCM160HM 03 | 149 | 17.60 | 18.50 | 13.70 | 1.60 | 77.50 | 16.800 | 1.93 | 118.17 | 60.70 | 3.556 | 211.6 | 45.9 |
| LCM160HM 04 | 149 | 17.60 | 18.50 | 13.70 | 1.60 | 110.00 | 23.200 | 1.30 | 118.17 | 86.80 | 4.897 | 211.1 | 44.5 |
| LCM160K 01 | 151 | 21.60 | 22.60 | 17.50 | 1.60 | 48.00 | 8.800 | 2.38 | 94.89 | 39.20 | 1.829 | 207.8 | 38.1 |
| LCM200GM 04 | 148 | 14.50 | 15.10 | 9.90 | 2.00 | 71.00 | 29.000 | 6.69 | 284.07 | 42.00 | 5.901 | 203.5 | 83.1 |
| LCM125HK 04 | 149 | 17.25 | 18.20 | 14.10 | 1.25 | 140.00 | 18.125 | 0.47 | 59.22 | 121.88 | 3.491 | 192.6 | 24.9 |
| LCM160HM 02 | 149 | 17.60 | 18.50 | 13.70 | 1.60 | 51.50 | 12.000 | 2.96 | 118.17 | 39.50 | 2.309 | 192.4 | 44.8 |
| LCM200GM 03 | 148 | 14.50 | 15.10 | 9.90 | 2.00 | 49.50 | 21.000 | 9.81 | 284.07 | 28.50 | 3.984 | 189.7 | 80.5 |
| LCM160GL 05 | 148 | 14.10 | 14.70 | 10.30 | 1.60 | 115.00 | 32.800 | 1.84 | 150.71 | 82.20 | 6.216 | 189.5 | 54.1 |
| LCM200HN 01 | 150 | 18.00 | 18.60 | 13.40 | 2.00 | 30.00 | 11.000 | 11.38 | 220.36 | 19.00 | 2.054 | 186.7 | 68.5 |
| LCM125HK 03 | 149 | 17.25 | 18.20 | 14.10 | 1.25 | 94.00 | 13.125 | 0.72 | 59.22 | 80.88 | 2.355 | 179.4 | 25.0 |
| LCM160GL 04 | 148 | 14.10 | 14.70 | 10.30 | 1.60 | 78.00 | 23.200 | 2.73 | 150.71 | 54.80 | 4.099 | 176.7 | 52.6 |


## Lee Spring, HEFTY die springs (round wire)

L1, PDF pp. 183-198 (printed pp. 181-196). Inch parts; the catalogue prints mm and kg columns beside the inch ones, and
rate in N/mm is kg/mm x 9.80665. The load column is printed at a different deflection per series: 50 % (Medium), 37 %
(Medium Plus, Medium Heavy), 30 % (Heavy), 25 % (Extra Heavy). Ideal operating range by series: Medium and Medium Plus 25-35 %,
Medium Heavy 20-25 %, Heavy 15-20 %, Extra Heavy 10-15 % of free length. Material M = music wire, C = chrome silicon. Top 25
by E / Ls, with max deflection at the top of the ideal range:


| Part | PDF p. | series (ideal range) | mat. | OD mm | hole mm | rod mm | wire mm | free L0 mm | solid Ls mm | rate kg/mm (N/mm) | load at stated % (N) | max defl. mm | F at max N | E J | E/Ls mJ/mm | E/L0 mJ/mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| LHL 1500AB 07 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.94 | 127.00 | 72.42 | 4.465 (43.79) | 2057.3 at 37 % | 44.4 | 1946 | 43.257 | 597.3 | 340.6 |
| LHL 1500AB 04 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.94 | 88.90 | 53.92 | 6.447 (63.22) | 2079.6 at 37 % | 31.1 | 1967 | 30.604 | 567.6 | 344.3 |
| LHL 1500AB 08 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.94 | 139.70 | 83.88 | 3.750 (36.77) | 1901.0 at 37 % | 48.9 | 1798 | 43.959 | 524.1 | 314.7 |
| LHL 1500AB 05 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.94 | 101.60 | 63.23 | 5.268 (51.66) | 1942.1 at 37 % | 35.6 | 1837 | 32.663 | 516.6 | 321.5 |
| LHL 1500AB 06 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.94 | 114.30 | 70.74 | 4.590 (45.01) | 1903.5 at 37 % | 40.0 | 1801 | 36.019 | 509.2 | 315.1 |
| LHL 1500AB 03 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.71 | 76.20 | 46.20 | 6.268 (61.47) | 1733.1 at 37 % | 26.7 | 1639 | 21.861 | 473.2 | 286.9 |
| LHL 1500AB 01 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.54 | 50.80 | 31.24 | 9.143 (89.66) | 1685.4 at 37 % | 17.8 | 1594 | 14.172 | 453.7 | 279.0 |
| LHL 1500AB 02 | 189 | Medium Load Plus Series (25-35 %) | C | 36.58 | 38.10 | 19.05 | 5.54 | 63.50 | 37.86 | 6.857 (67.24) | 1580.0 at 37 % | 22.2 | 1494 | 16.608 | 438.7 | 261.5 |
| LHL 1500A 08 | 187 | Medium Load Series (25-35 %) | C | 35.82 | 38.10 | 19.05 | 5.26 | 139.70 | 67.82 | 2.500 (24.52) | 1712.5 at 50 % | 48.9 | 1199 | 29.307 | 432.1 | 209.8 |
| LHL 1500B 06 | 192 | Medium Heavy Load Series (20-25 %) | C | 34.80 | 38.10 | 19.05 | 6.35 | 114.30 | 71.63 | 7.715 (75.66) | 3199.5 at 37 % | 28.6 | 2162 | 30.889 | 431.2 | 270.2 |
| LHL 1500B 05 | 192 | Medium Heavy Load Series (20-25 %) | C | 35.18 | 38.10 | 19.05 | 6.35 | 101.60 | 63.63 | 8.572 (84.06) | 3160.1 at 37 % | 25.4 | 2135 | 27.117 | 426.2 | 266.9 |
| LHL 1500B 08 | 192 | Medium Heavy Load Series (20-25 %) | C | 34.80 | 38.10 | 19.05 | 6.35 | 139.70 | 86.74 | 6.143 (60.24) | 3114.0 at 37 % | 34.9 | 2104 | 36.740 | 423.6 | 263.0 |
| LHL 1500A 07 | 187 | Medium Load Series (25-35 %) | C | 36.32 | 38.10 | 19.05 | 5.26 | 127.00 | 61.34 | 2.679 (26.27) | 1668.0 at 50 % | 44.4 | 1168 | 25.954 | 423.1 | 204.4 |
| LHL 1500C 05 | 195 | Heavy Load Series (15-20 %) | C | 36.07 | 38.10 | 19.05 | 7.19 | 101.60 | 69.98 | 14.554 (142.73) | 4350.4 at 30 % | 20.3 | 2900 | 29.466 | 421.1 | 290.0 |
| LHL 1500C 04 | 195 | Heavy Load Series (15-20 %) | C | 36.32 | 38.10 | 19.05 | 7.19 | 88.90 | 61.72 | 16.608 (162.87) | 4343.8 at 30 % | 17.8 | 2896 | 25.744 | 417.1 | 289.6 |
| LHL 1250AB 10 | 189 | Medium Load Plus Series (25-35 %) | C | 29.46 | 31.75 | 15.88 | 4.88 | 139.70 | 78.96 | 2.804 (27.50) | 1421.2 at 37 % | 48.9 | 1345 | 32.870 | 416.3 | 235.3 |
| LHL 1250AB 08 | 189 | Medium Load Plus Series (25-35 %) | C | 29.46 | 31.75 | 15.88 | 4.88 | 114.30 | 65.41 | 3.464 (33.97) | 1436.9 at 37 % | 40.0 | 1359 | 27.183 | 415.6 | 237.8 |
| LHL 1500C 06 | 195 | Heavy Load Series (15-20 %) | C | 36.07 | 38.10 | 19.05 | 7.19 | 114.30 | 78.23 | 12.679 (124.34) | 4263.6 at 30 % | 22.9 | 2842 | 32.489 | 415.3 | 284.2 |
| LHL 1500C 07 | 195 | Heavy Load Series (15-20 %) | C | 35.94 | 38.10 | 19.05 | 7.19 | 127.00 | 86.49 | 11.340 (111.21) | 4237.0 at 30 % | 25.4 | 2825 | 35.873 | 414.8 | 282.5 |
| LHL 1500B 07 | 192 | Medium Heavy Load Series (20-25 %) | C | 35.31 | 38.10 | 19.05 | 6.35 | 127.00 | 78.36 | 6.572 (64.45) | 3028.4 at 37 % | 31.8 | 2046 | 32.484 | 414.6 | 255.8 |
| LHL 1250AB 09 | 189 | Medium Load Plus Series (25-35 %) | C | 29.21 | 31.75 | 15.88 | 4.88 | 127.00 | 73.57 | 3.143 (30.82) | 1448.3 at 37 % | 44.4 | 1370 | 30.449 | 413.9 | 239.8 |
| LHL 1500A 05 | 187 | Medium Load Series (25-35 %) | C | 36.83 | 38.10 | 19.05 | 5.26 | 101.60 | 49.78 | 3.304 (32.40) | 1645.9 at 50 % | 35.6 | 1152 | 20.486 | 411.5 | 201.6 |
| LHL 1500C 08 | 195 | Heavy Load Series (15-20 %) | C | 35.94 | 38.10 | 19.05 | 7.19 | 139.70 | 94.87 | 10.179 (99.82) | 4183.6 at 30 % | 27.9 | 2789 | 38.963 | 410.7 | 278.9 |
| LHL 1500B 04 | 192 | Medium Heavy Load Series (20-25 %) | C | 35.94 | 38.10 | 19.05 | 6.35 | 88.90 | 55.63 | 9.429 (92.47) | 3041.5 at 37 % | 22.2 | 2055 | 22.837 | 410.5 | 256.9 |
| LHL 1250AB 07 | 189 | Medium Load Plus Series (25-35 %) | C | 29.72 | 31.75 | 15.88 | 4.88 | 101.60 | 58.60 | 3.857 (37.82) | 1422.1 at 37 % | 35.6 | 1345 | 23.914 | 408.1 | 235.4 |

## Misumi coil springs SWL / SWM / SWH / SWB (rectangular-section die springs)

M1: Misumi press-die catalogue pages 2-367 to 2-370 (PDF pp. 15-16, file dated 2018-02-26). Material: oil-tempered wire
for springs. Load ±10 %; free length tolerance ±0.5 mm (L ≤ 50) or ±1 % (L ≥ 55); load = spring constant x deflection. The
three deflection columns are the usage counts 1 million, 500,000 and 300,000 times. The catalogue lists no solid length and no
wire section. d is printed beside D as the second size column. The page says sizes above D 25 are in the separate "Press Die and
Mold Components" catalogue, which was not read, so this table covers D 12 to 25 only. The SWF (extra light) page did not parse
and is not listed. Within one series and D, load and E/L0 are nearly constant over length. Top 25 by E / L0:

| Part (type D-L) | PDF p. | D mm | d mm | free L mm | k N/mm | F at 1M / 500k / 300k times mm | % of L | load at 300k N (k x F) | E to 300k defl. J | E/L mJ/mm |
|---|---|---|---|---|---|---|---|---|---|---|
| SWB25-70 | 16 | 25 | 12.5 | 70 | 172 | 11.2 / 12.6 / 14 | 16 / 18 / 20 | 2408 | 16.856 | 240.8 |
| SWB25-25 | 16 | 25 | 12.5 | 25 | 481 | 4 / 4.5 / 5 | 16 / 18 / 20 | 2405 | 6.013 | 240.5 |
| SWB25-65 | 16 | 25 | 12.5 | 65 | 185 | 10.4 / 11.7 / 13 | 16 / 18 / 20 | 2405 | 15.633 | 240.5 |
| SWB25-45 | 16 | 25 | 12.5 | 45 | 267 | 7.2 / 8.1 / 9 | 16 / 18 / 20 | 2403 | 10.813 | 240.3 |
| SWB25-150 | 16 | 25 | 12.5 | 150 | 80.1 | 24 / 27 / 30 | 16 / 18 / 20 | 2403 | 36.045 | 240.3 |
| SWB25-125 | 16 | 25 | 12.5 | 125 | 96.1 | 20 / 22.5 / 25 | 16 / 18 / 20 | 2402 | 30.031 | 240.2 |
| SWB25-35 | 16 | 25 | 12.5 | 35 | 343 | 5.6 / 6.3 / 7 | 16 / 18 / 20 | 2401 | 8.403 | 240.1 |
| SWB25-30 | 16 | 25 | 12.5 | 30 | 400 | 4.8 / 5.4 / 6 | 16 / 18 / 20 | 2400 | 7.200 | 240.0 |
| SWB25-40 | 16 | 25 | 12.5 | 40 | 300 | 6.4 / 7.2 / 8 | 16 / 18 / 20 | 2400 | 9.600 | 240.0 |
| SWB25-50 | 16 | 25 | 12.5 | 50 | 240 | 8 / 9 / 10 | 16 / 18 / 20 | 2400 | 12.000 | 240.0 |
| SWB25-60 | 16 | 25 | 12.5 | 60 | 200 | 9.6 / 10.8 / 12 | 16 / 18 / 20 | 2400 | 14.400 | 240.0 |
| SWB25-75 | 16 | 25 | 12.5 | 75 | 160 | 12 / 13.5 / 15 | 16 / 18 / 20 | 2400 | 18.000 | 240.0 |
| SWB25-80 | 16 | 25 | 12.5 | 80 | 150 | 12.8 / 14.4 / 16 | 16 / 18 / 20 | 2400 | 19.200 | 240.0 |
| SWB25-100 | 16 | 25 | 12.5 | 100 | 120 | 16 / 18 / 20 | 16 / 18 / 20 | 2400 | 24.000 | 240.0 |
| SWB25-55 | 16 | 25 | 12.5 | 55 | 218 | 8.8 / 9.9 / 11 | 16 / 18 / 20 | 2398 | 13.189 | 239.8 |
| SWB25-90 | 16 | 25 | 12.5 | 90 | 133 | 14.4 / 16.2 / 18 | 16 / 18 / 20 | 2394 | 21.546 | 239.4 |
| SWH25-65 | 16 | 25 | 12.5 | 65 | 118 | 12.5 / 14 / 15.6 | 19.2 / 21.5 / 24 | 1841 | 14.358 | 220.9 |
| SWH25-30 | 16 | 25 | 12.5 | 30 | 255 | 5.8 / 6.5 / 7.2 | 19.3 / 21.7 / 24 | 1836 | 6.610 | 220.3 |
| SWH25-45 | 16 | 25 | 12.5 | 45 | 170 | 8.6 / 9.7 / 10.8 | 19.1 / 21.6 / 24 | 1836 | 9.914 | 220.3 |
| SWH25-25 | 16 | 25 | 12.5 | 25 | 306 | 4.8 / 5.4 / 6 | 19.2 / 21.6 / 24 | 1836 | 5.508 | 220.3 |
| SWH25-50 | 16 | 25 | 12.5 | 50 | 153 | 9.6 / 10.8 / 12 | 19.2 / 21.6 / 24 | 1836 | 11.016 | 220.3 |
| SWH25-75 | 16 | 25 | 12.5 | 75 | 102 | 14.4 / 16.2 / 18 | 19.2 / 21.6 / 24 | 1836 | 16.524 | 220.3 |
| SWH25-55 | 16 | 25 | 12.5 | 55 | 139 | 10.6 / 11.9 / 13.2 | 19.3 / 21.6 / 24 | 1835 | 12.110 | 220.2 |
| SWH25-90 | 16 | 25 | 12.5 | 90 | 84.9 | 17.3 / 19.4 / 21.6 | 19.2 / 21.6 / 24 | 1834 | 19.805 | 220.1 |
| SWH25-100 | 16 | 25 | 12.5 | 100 | 76.4 | 19.2 / 21.6 / 24 | 19.2 / 21.6 / 24 | 1834 | 22.003 | 220.0 |

Per series and D, every length up to 150 mm:

| series | D mm | d mm | lengths | load at 300k N (min-max) | E/L mJ/mm (min-max) | E J (min-max) |
|---|---|---|---|---|---|---|
| SWB | 12 | 6 | 15 (15-90 mm) | 568-570 | 56.8-57.0 | 0.85-5.12 |
| SWB | 14 | 7 | 15 (20-100 mm) | 735-738 | 73.5-73.8 | 1.47-7.36 |
| SWB | 16 | 8 | 15 (20-100 mm) | 978-984 | 97.8-98.4 | 1.96-9.80 |
| SWB | 18 | 9 | 15 (20-100 mm) | 1221-1230 | 122.1-123.0 | 2.45-12.26 |
| SWB | 20 | 10 | 17 (20-150 mm) | 1566-1575 | 156.6-157.5 | 3.14-23.54 |
| SWB | 22 | 11 | 16 (25-150 mm) | 1905-1920 | 190.5-192.0 | 4.78-28.66 |
| SWB | 25 | 12.5 | 16 (25-150 mm) | 2394-2408 | 239.4-240.8 | 6.01-36.05 |
| SWH | 12 | 6 | 15 (15-90 mm) | 420-422 | 50.5-50.6 | 0.76-4.55 |
| SWH | 14 | 7 | 15 (20-100 mm) | 576-579 | 69.1-69.5 | 1.38-6.94 |
| SWH | 16 | 8 | 15 (20-100 mm) | 754-756 | 90.4-90.7 | 1.81-9.07 |
| SWH | 18 | 9 | 15 (20-100 mm) | 949-954 | 113.9-114.5 | 2.28-11.40 |
| SWH | 20 | 10 | 17 (20-150 mm) | 1174-1181 | 140.8-141.7 | 2.82-21.19 |
| SWH | 22 | 11 | 16 (25-150 mm) | 1416-1426 | 169.9-171.1 | 4.27-25.60 |
| SWH | 25 | 12.5 | 16 (25-150 mm) | 1829-1841 | 219.5-220.9 | 5.51-32.98 |
| SWL | 12 | 6 | 15 (15-90 mm) | 205-207 | 41.0-41.4 | 0.62-3.69 |
| SWL | 14 | 7 | 15 (20-100 mm) | 274-276 | 54.7-55.2 | 1.10-5.52 |
| SWL | 16 | 8 | 16 (20-125 mm) | 342-345 | 68.4-69.0 | 1.37-8.62 |
| SWL | 18 | 9 | 16 (20-125 mm) | 420-423 | 84.0-84.6 | 1.69-10.50 |
| SWL | 20 | 10 | 17 (20-150 mm) | 528-531 | 105.6-106.2 | 2.12-15.84 |
| SWL | 22 | 11 | 16 (25-150 mm) | 655-660 | 131.0-132.0 | 3.29-19.80 |
| SWL | 25 | 12.5 | 16 (25-150 mm) | 822-825 | 164.4-165.0 | 4.12-24.66 |
| SWM | 12 | 6 | 15 (15-90 mm) | 283-285 | 45.3-45.6 | 0.68-4.11 |
| SWM | 14 | 7 | 15 (20-100 mm) | 382-384 | 61.1-61.4 | 1.22-6.14 |
| SWM | 16 | 8 | 15 (20-100 mm) | 499-501 | 79.9-80.2 | 1.60-7.99 |
| SWM | 18 | 9 | 15 (20-100 mm) | 636-638 | 101.8-102.1 | 2.04-10.19 |
| SWM | 20 | 10 | 17 (20-150 mm) | 782-787 | 125.2-126.0 | 2.52-18.78 |
| SWM | 22 | 11 | 16 (25-150 mm) | 950-952 | 152.1-152.4 | 3.81-22.81 |
| SWM | 25 | 12.5 | 16 (25-150 mm) | 1221-1229 | 195.3-196.6 | 4.90-29.38 |


## Schnorr disc springs, standard material

D1: SCHNORR Product range EN (2017-03), "Original SCHNORR disc springs standard material" tables, PDF pp. 11-18. Standard materials C75S and 51CrV4. Dimensions to DIN EN 16983 (formerly DIN 2093) and Schnorr's
works standard. "Gr." is the DIN EN 16983 group as printed (1, 2g, 2f); the letter after an article number is printed with
it. Mass in kg per 1000 pieces. When two articles share a geometry, only the first is listed. Top 30 of 117 geometries with De 12
to 40 mm, by E / t:

| Article | PDF p. | table | De mm | Di mm | t mm | t' mm | l0 mm | h0 mm | group | mass kg/1000 | F at 0.25 h0 N (s mm) | F at 0.5 h0 N (s mm) | F at 0.75 h0 N (s mm) | E to 0.75 h0 mJ/disc | E/t mJ/mm | E/l0 mJ/mm |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 013 100 | 14 | standard material | 40.00 | 20.40 | 2.50 | - | 3.45 | 0.95 | 2g | 17.520 | 3351 (0.238) | 6453 (0.475) | 9390 (0.713) | 3446 | 1378 | 999 |
| 012 600 | 14 | standard material | 40.00 | 18.30 | 2.00 | - | 3.15 | 1.15 | 2g | 15.040 | 2182 (0.288) | 4030 (0.575) | 5656 (0.863) | 2600 | 1300 | 826 |
| 012 900 | 14 | standard material | 40.00 | 20.40 | 2.00 | - | 3.10 | 1.10 | 2g | 14.060 | 2175 (0.275) | 4041 (0.550) | 5701 (0.825) | 2493 | 1247 | 804 |
| 012 500 | 14 | standard material | 40.00 | 16.30 | 2.00 | - | 3.10 | 1.10 | 2g | 15.890 | 1972 (0.275) | 3663 (0.550) | 5169 (0.825) | 2260 | 1130 | 729 |
| 012 400 | 14 | standard material | 40.00 | 16.30 | 1.50 | - | 2.80 | 1.30 | 2g | 11.890 | 1224 (0.325) | 2102 (0.650) | 2749 (0.975) | 1528 | 1018 | 546 |
| 013 000 A | 14 | standard material | 40.00 | 20.40 | 2.25 | - | 3.15 | 0.90 | 2g | 15.720 | 2336 (0.225) | 4481 (0.450) | 6500 (0.675) | 2265 | 1007 | 719 |
| 012 300 | 14 | standard material | 40.00 | 14.30 | 2.00 | - | 3.05 | 1.05 | 2g | 16.630 | 1800 (0.263) | 3363 (0.525) | 4769 (0.788) | 1982 | 991 | 650 |
| 018 996 | 14 | standard material | 40.00 | 14.20 | 2.00 | - | 3.05 | 1.05 | 2f | 16.630 | 1797 (0.262) | 3359 (0.525) | 4763 (0.787) | 1977 | 989 | 648 |
| 011 700 | 13 | standard material | 34.00 | 16.30 | 2.00 | - | 2.85 | 0.85 | 2g | 10.570 | 2097 (0.213) | 4003 (0.425) | 5783 (0.638) | 1912 | 956 | 671 |
| 012 100 | 14 | standard material | 40.00 | 14.30 | 1.25 | - | 2.65 | 1.40 | 2g | 10.400 | 904 (0.350) | 1459 (0.700) | 1780 (1.050) | 1139 | 911 | 430 |
| 011 600 | 13 | standard material | 34.00 | 16.30 | 1.50 | - | 2.55 | 1.05 | 2g | 7.911 | 1291 (0.263) | 2313 (0.525) | 3155 (0.788) | 1361 | 907 | 534 |
| 012 200 | 14 | standard material | 40.00 | 14.30 | 1.50 | - | 2.75 | 1.25 | 2g | 12.450 | 1114 (0.313) | 1929 (0.625) | 2545 (0.938) | 1349 | 899 | 491 |
| 012 626 | 14 | standard material | 40.00 | 14.20 | 1.50 | - | 2.75 | 1.25 | 2f | 12.450 | 1113 (0.313) | 1927 (0.625) | 2542 (0.938) | 1348 | 899 | 490 |
| 011 000 | 13 | standard material | 31.50 | 16.30 | 2.00 | - | 2.75 | 0.75 | 2g | 8.605 | 2199 (0.188) | 4239 (0.375) | 6173 (0.563) | 1787 | 894 | 650 |
| 011 500 | 13 | standard material | 34.00 | 14.30 | 1.50 | - | 2.55 | 1.05 | 2g | 8.465 | 1224 (0.263) | 2192 (0.525) | 2990 (0.788) | 1290 | 860 | 506 |
| 018 993 | 13 | standard material | 34.00 | 14.20 | 1.50 | - | 2.55 | 1.05 | 2f | 8.465 | 1221 (0.262) | 2187 (0.525) | 2984 (0.787) | 1286 | 857 | 504 |
| 012 800 B | 14 | standard material | 40.00 | 20.40 | 1.50 | - | 2.65 | 1.15 | 2g | 10.530 | 1109 (0.288) | 1953 (0.575) | 2621 (0.863) | 1258 | 838 | 475 |
| 012 000 A | 14 | standard material | 35.50 | 18.30 | 2.00 | - | 2.80 | 0.80 | 2g | 10.970 | 1864 (0.200) | 3576 (0.400) | 5187 (0.600) | 1607 | 803 | 574 |
| 011 400 | 13 | standard material | 34.00 | 14.30 | 1.25 | - | 2.40 | 1.15 | 2g | 7.074 | 913 (0.288) | 1546 (0.575) | 1993 (0.863) | 994 | 795 | 414 |
| 018 992 | 13 | standard material | 34.00 | 14.20 | 1.25 | - | 2.40 | 1.15 | 2f | 7.074 | 911 (0.287) | 1543 (0.575) | 1989 (0.862) | 991 | 793 | 413 |
| 010 800 | 13 | standard material | 31.50 | 16.30 | 1.50 | - | 2.40 | 0.90 | 2g | 6.443 | 1260 (0.225) | 2314 (0.450) | 3230 (0.675) | 1168 | 778 | 486 |
| 011 300 | 13 | standard material | 34.00 | 12.30 | 1.50 | - | 2.50 | 1.00 | 2g | 8.948 | 1097 (0.250) | 1982 (0.500) | 2725 (0.750) | 1110 | 740 | 444 |
| 014 235 | 13 | standard material | 34.00 | 12.20 | 1.50 | - | 2.50 | 1.00 | 2f | 8.948 | 1095 (0.250) | 1979 (0.500) | 2721 (0.750) | 1109 | 739 | 443 |
| 011 100 | 13 | standard material | 34.00 | 12.30 | 1.00 | - | 2.25 | 1.25 | 1 | 6.006 | 637 (0.313) | 998 (0.625) | 1174 (0.938) | 695 | 695 | 309 |
| 011 200 | 13 | standard material | 34.00 | 12.30 | 1.25 | - | 2.35 | 1.10 | 2g | 7.477 | 815 (0.275) | 1395 (0.550) | 1818 (0.825) | 858 | 686 | 365 |
| 014 099 | 13 | standard material | 34.00 | 12.20 | 1.25 | - | 2.35 | 1.10 | 2f | 7.477 | 814 (0.275) | 1393 (0.550) | 1815 (0.825) | 856 | 685 | 364 |
| 012 700 C | 14 | standard material | 40.00 | 20.40 | 1.00 | - | 2.30 | 1.30 | 1 | 7.067 | 565 (0.325) | 876 (0.650) | 1017 (0.975) | 634 | 634 | 275 |
| 010 100 | 13 | standard material | 28.00 | 14.20 | 1.25 | - | 2.10 | 0.85 | 2g | 4.317 | 907 (0.213) | 1634 (0.425) | 2240 (0.638) | 779 | 623 | 371 |
| 010 500 | 13 | standard material | 31.50 | 12.20 | 1.50 | - | 2.35 | 0.85 | 2g | 7.501 | 1033 (0.213) | 1912 (0.425) | 2688 (0.638) | 912 | 608 | 388 |
| 009 800 | 13 | standard material | 28.00 | 12.20 | 1.50 | - | 2.25 | 0.75 | 2g | 5.645 | 1149 (0.188) | 2159 (0.375) | 3077 (0.563) | 909 | 606 | 404 |

The catalogue states its load tolerances against the force at test length lP = l0 − 0.75 h0 (PDF p. 10). Mubea's catalogue was not
read: the only copy found is on a third-party host. Schnorr's corrosion-resistant tables (1.4310, 1.4568) are in the same PDF and
were not extracted.

Reproduce: the parsers are not in the repo (no tracked code was to change). Each table here can be checked row by row against
the PDF page given.
