# dg-006 lead checks (third pass)

Written by `package/scripts/leadcheck.py` (no hand editing). Rules in the script's docstring; constants in targets.json r2.leadcheck with their tags.

## 1. Walking with T9/10..L2/3 sealed (design points)

| Family | Config | Bound | Nod fe deg | Nod side deg | Largest level swing deg | Levels on stops | Largest lock N m | at | Least block margin | Locks needing a pull | Cases with a slack tendon |
|---|---|---|---|---|---|---|---|---|---|---|---|
| D_keyed | unsealed | p95 | 1.35 | 0.35 | 4.44 | 2 | - | - | - | 0 | 0 |
| D_keyed | unsealed | max | 1.15 | 0.30 | 5.19 | 3 | - | - | - | 0 | 2 |
| D_keyed | sealed | p95 | 0.70 | 0.45 | 2.65 | 1 | 31.1 | T9/10 | 1.96 | 0 | 2 |
| D_keyed | sealed | max | 1.56 | 0.53 | 3.47 | 1 | 35.6 | T9/10 | 1.73 | 0 | 2 |
| B | unsealed | p95 | 0.86 | 0.24 | 3.57 | 1 | - | - | - | 0 | 0 |
| B | unsealed | max | 0.90 | 0.16 | 4.46 | 1 | - | - | - | 0 | 2 |
| B | sealed | p95 | 0.67 | 0.46 | 2.09 | 0 | 30.7 | T9/10 | 1.98 | 0 | 2 |
| B | sealed | max | 1.29 | 0.55 | 2.70 | 0 | 35.3 | T9/10 | 1.91 | 0 | 2 |
| K | unsealed | p95 | 0.83 | 0.34 | 2.69 | 2 | - | - | - | 0 | 0 |
| K | unsealed | max | 0.84 | 0.27 | 2.98 | 2 | - | - | - | 0 | 2 |
| K | sealed | p95 | 0.82 | 0.47 | 1.72 | 0 | 42.2 | T9/10 | 1.74 | 0 | 2 |
| K | sealed | max | 1.78 | 0.55 | 2.36 | 0 | 50.6 | T9/10 | 1.61 | 0 | 2 |

| Family | Config | Held fe N m/deg (couple) | Held side N m/deg | Held axial N/mm | G2 standing squeeze p95 | max | hold_pitch |
|---|---|---|---|---|---|---|---|
| D_keyed | unsealed | 30.5 | 20.2 | 10112 | 4010 | 4638 | 1840 |
| D_keyed | sealed | 163.6 | 47.7 | 10115 | 4324 | 5109 | 2154 |
| B | unsealed | 40.2 | 20.4 | 15061 | 4010 | 4795 | 1840 |
| B | sealed | 168.2 | 46.8 | 15063 | 4481 | 5266 | 2154 |
| K | unsealed | 37.5 | 18.3 | 13833 | 4684 | 5440 | 2269 |
| K | sealed | 102.2 | 44.7 | 13941 | 5289 | 6196 | 2723 |

Free-level side bend each way: three levels 12.6 deg, two levels 6.9 deg, against the gait's p95 side-bend peak 8.92 deg (three cover it: yes; two: no). Forward range of the three free levels 33.2 deg.

## 2. Lost motion at a load reversal (shaft held at upright)

K's sprung take-up band (second pass, analytic): 2.05 deg. Friction: tube mouths mu 0.05 to 0.2; B pivot POM mu 0.1 to 0.2 on r_p 14 mm.

Dead band = rotation with both bend groups slack, or a confirmed jump (a step that stays concentrated when split). Columns: max over the three walking modes' p95 bounds and over the 142.7 N m reference (fe) or the first pass's side hold (side), sealed and unsealed.

| Family | Front N | Side N | Back N | Standing N | Dead band walk p95 deg | Dead band reference deg | Dead band fe | Dead band side | Jumps confirmed / candidates | Hysteresis no friction | Hyst. mu low | Hyst. mu high fe | Hyst. mu high side | k at zero fe N m/deg (least) | k one-slack / k taut fe | side | Rotation +M..-M fe, walk nod mode deg | fe, largest (reference) deg |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | 0 | 600 | 141 | 1341 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.601 | 0.707 | 0.389 | 75.5 | 0.20 | 0.26 | 3.08 | 5.40 |
| B | 0 | 300 | 141 | 741 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.345 | 0.496 | 0.212 | 75.9 | 0.17 | 0.03 | 3.25 | 5.73 |
| B | 100 | 600 | 198 | 1498 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.633 | 0.764 | 0.430 | 75.4 | 0.17 | 0.28 | 2.94 | 5.24 |
| B | 100 | 300 | 198 | 898 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.413 | 0.574 | 0.254 | 75.8 | 0.17 | 0.04 | 3.09 | 5.56 |
| B | 200 | 600 | 255 | 1655 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.673 | 0.775 | 0.472 | 75.3 | 0.17 | 0.32 | 2.81 | 5.08 |
| B | 200 | 300 | 255 | 1055 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.491 | 0.639 | 0.295 | 75.7 | 0.17 | 0.04 | 2.93 | 5.39 |
| B | 300 | 600 | 312 | 1812 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.716 | 0.783 | 0.514 | 75.2 | 0.17 | 0.32 | 2.67 | 4.93 |
| B | 300 | 300 | 312 | 1212 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.568 | 0.708 | 0.337 | 75.6 | 0.17 | 0.04 | 2.77 | 5.22 |
| B | 500 | 600 | 426 | 2126 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.796 | 0.794 | 0.597 | 75.0 | 0.17 | 0.32 | 2.41 | 4.61 |
| B | 500 | 300 | 426 | 1526 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.662 | 0.835 | 0.420 | 75.4 | 0.17 | 0.04 | 2.46 | 4.87 |
| B | 800 | 600 | 597 | 2597 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.901 | 0.739 | 0.664 | 74.7 | 0.17 | 0.32 | 2.01 | 4.14 |
| B | 800 | 300 | 597 | 1997 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 0.781 | 0.930 | 0.547 | 75.1 | 0.17 | 0.03 | 2.01 | 4.37 |
| B | 1100 | 600 | 768 | 3068 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 1.030 | 0.623 | 0.677 | 74.3 | 0.20 | 0.32 | 1.73 | 3.71 |
| B | 1100 | 300 | 768 | 2468 | 0.000 | 0.000 | 0.000 | 0.000 | 0/12 | 0.0000 | 0.918 | 0.959 | 0.671 | 74.7 | 0.17 | 0.03 | 1.72 | 3.89 |
| B | 1700 | 600 | 1110 | 4010 | 0.000 | 0.000 | 0.000 | 0.000 | 0/0 | 0.0000 | 1.233 | 0.304 | 0.706 | 73.7 | 0.20 | 0.31 | 1.41 | 3.03 |
| B | 1700 | 300 | 1110 | 3410 | 0.000 | 0.000 | 0.000 | 0.000 | 0/4 | 0.0000 | 1.120 | 0.543 | 0.871 | 74.1 | 0.17 | 0.03 | 1.40 | 3.08 |
| D_keyed | 0 | 600 | 141 | 1341 | 0.238 | 0.000 | 0.238 | 0.000 | 2/144 | 0.0000 | 0.017 | 0.022 | 0.068 | 41.5 | 0.05 | 0.03 | 10.62 | 23.04 |
| D_keyed | 0 | 300 | 141 | 741 | 0.000 | 0.000 | 0.000 | 0.000 | 0/40 | 0.0000 | 0.008 | 0.022 | 0.034 | 41.7 | 0.02 | 0.03 | 16.50 | 28.95 |
| D_keyed | 100 | 600 | 198 | 1498 | 0.000 | 0.397 | 0.397 | 0.000 | 2/151 | 0.0000 | 0.017 | 0.036 | 0.068 | 41.5 | 0.05 | 0.03 | 9.75 | 21.10 |
| D_keyed | 100 | 300 | 198 | 898 | 0.238 | 0.000 | 0.238 | 0.000 | 4/129 | 0.0000 | 0.009 | 0.036 | 0.034 | 41.7 | 0.02 | 0.03 | 14.37 | 27.43 |
| D_keyed | 200 | 600 | 255 | 1655 | 0.000 | 0.000 | 0.000 | 0.000 | 0/142 | 0.0000 | 0.017 | 0.056 | 0.068 | 41.4 | 0.05 | 0.03 | 9.54 | 19.01 |
| D_keyed | 200 | 300 | 255 | 1055 | 0.175 | 0.000 | 0.175 | 0.000 | 2/169 | 0.0000 | 0.014 | 0.056 | 0.034 | 41.6 | 0.02 | 0.03 | 12.26 | 25.91 |
| D_keyed | 300 | 600 | 312 | 1812 | 0.222 | 0.000 | 0.222 | 0.000 | 2/132 | 0.0000 | 0.019 | 0.077 | 0.068 | 41.4 | 0.03 | 0.14 | 9.36 | 16.93 |
| D_keyed | 300 | 300 | 312 | 1212 | 0.101 | 0.000 | 0.101 | 0.000 | 2/162 | 0.0000 | 0.019 | 0.076 | 0.034 | 41.6 | 0.02 | 0.03 | 11.32 | 24.30 |
| D_keyed | 500 | 600 | 426 | 2126 | 0.183 | 0.311 | 0.311 | 0.000 | 4/86 | 0.0000 | 0.029 | 0.118 | 0.068 | 41.3 | 0.02 | 0.22 | 7.16 | 12.78 |
| D_keyed | 500 | 300 | 426 | 1526 | 0.238 | 0.396 | 0.396 | 0.000 | 9/159 | 0.0000 | 0.029 | 0.117 | 0.034 | 41.5 | 0.05 | 0.03 | 9.54 | 20.54 |
| D_keyed | 800 | 600 | 597 | 2597 | 0.000 | 0.000 | 0.000 | 0.000 | 0/70 | 0.0000 | 0.044 | 0.167 | 0.068 | 41.1 | 0.02 | 0.22 | 3.27 | 10.14 |
| D_keyed | 800 | 300 | 597 | 1997 | 0.000 | 0.374 | 0.374 | 0.000 | 2/120 | 0.0000 | 0.044 | 0.173 | 0.034 | 41.3 | 0.02 | 0.19 | 7.81 | 14.30 |
| D_keyed | 1100 | 600 | 768 | 3068 | 0.000 | 0.000 | 0.000 | 0.000 | 0/60 | 0.0000 | 0.060 | 0.227 | 0.069 | 41.0 | 0.09 | 0.22 | 2.06 | 9.72 |
| D_keyed | 1100 | 300 | 768 | 2468 | 0.166 | 0.375 | 0.375 | 0.000 | 4/68 | 0.0000 | 0.060 | 0.225 | 0.034 | 41.2 | 0.02 | 0.19 | 4.12 | 10.80 |
| D_keyed | 1700 | 600 | 1110 | 4010 | 0.000 | 0.000 | 0.000 | 0.000 | 0/22 | 0.0000 | 0.092 | 0.353 | 0.069 | 40.7 | 0.03 | 0.22 | 2.46 | 7.19 |
| D_keyed | 1700 | 300 | 1110 | 3410 | 0.000 | 0.377 | 0.377 | 0.000 | 2/28 | 0.0000 | 0.091 | 0.351 | 0.034 | 40.9 | 0.09 | 0.19 | 2.45 | 9.48 |
| K | 0 | 600 | 156 | 1356 | 0.373 | 0.376 | 0.376 | 0.000 | 8/77 | 0.0000 | 0.086 | 0.130 | 0.354 | 5.9 | 1.00 | 0.42 | 4.50 | 7.99 |
| K | 0 | 300 | 156 | 756 | 0.831 | 0.782 | 0.831 | 0.000 | 8/118 | 0.0000 | 0.114 | 0.087 | 0.337 | 3.1 | 1.00 | 0.39 | 4.99 | 8.72 |
| K | 100 | 600 | 208 | 1508 | 0.000 | 0.000 | 0.000 | 0.000 | 0/48 | 0.0000 | 0.076 | 0.136 | 0.314 | 30.4 | 0.00 | 0.33 | 4.29 | 7.70 |
| K | 100 | 300 | 208 | 908 | 0.281 | 0.000 | 0.281 | 0.000 | 2/82 | 0.0000 | 0.087 | 0.390 | 0.275 | 22.0 | 0.00 | 0.42 | 4.63 | 8.31 |
| K | 200 | 600 | 259 | 1659 | 0.000 | 0.000 | 0.000 | 0.000 | 0/42 | 0.0000 | 0.069 | 0.125 | 0.281 | 19.7 | 0.01 | 0.25 | 4.09 | 7.43 |
| K | 200 | 300 | 259 | 1059 | 0.000 | 0.000 | 0.000 | 0.000 | 0/64 | 0.0000 | 0.057 | 0.231 | 0.231 | 11.4 | 0.00 | 0.42 | 4.34 | 7.96 |
| K | 300 | 600 | 310 | 1810 | 0.000 | 0.000 | 0.000 | 0.000 | 0/54 | 0.0000 | 0.062 | 0.142 | 0.254 | 21.5 | 0.00 | 0.19 | 3.90 | 7.17 |
| K | 300 | 300 | 310 | 1210 | 0.000 | 0.000 | 0.000 | 0.000 | 0/50 | 0.0000 | 0.049 | 0.252 | 0.199 | 13.4 | 0.01 | 0.43 | 4.08 | 7.64 |
| K | 500 | 600 | 413 | 2113 | 0.000 | 0.000 | 0.000 | 0.000 | 0/115 | 0.0000 | 0.052 | 0.210 | 0.212 | 25.6 | 0.02 | 0.10 | 3.51 | 6.63 |
| K | 500 | 300 | 413 | 1513 | 0.000 | 0.000 | 0.000 | 0.000 | 0/88 | 0.0000 | 0.066 | 0.306 | 0.154 | 17.7 | 0.02 | 0.32 | 3.59 | 6.95 |
| K | 800 | 600 | 566 | 2566 | 0.000 | 0.000 | 0.000 | 0.000 | 0/95 | 0.0000 | 0.072 | 0.288 | 0.168 | 31.5 | 0.05 | 0.02 | 3.04 | 5.93 |
| K | 800 | 300 | 566 | 1966 | 0.000 | 0.000 | 0.000 | 0.000 | 0/76 | 0.0000 | 0.096 | 0.390 | 0.114 | 23.9 | 0.02 | 0.14 | 3.00 | 6.12 |
| K | 1100 | 600 | 720 | 3020 | 0.000 | 0.000 | 0.000 | 0.000 | 0/103 | 0.0000 | 0.090 | 0.342 | 0.137 | 37.7 | 0.06 | 0.11 | 2.65 | 5.31 |
| K | 1100 | 300 | 720 | 2420 | 0.000 | 0.000 | 0.000 | 0.000 | 0/78 | 0.0000 | 0.114 | 0.432 | 0.089 | 30.0 | 0.04 | 0.01 | 2.60 | 5.43 |
| K | 1700 | 600 | 1028 | 3928 | 0.000 | 0.000 | 0.000 | 0.000 | 0/48 | 0.0000 | 0.100 | 0.402 | 0.098 | 51.2 | 0.11 | 0.22 | 1.90 | 4.46 |
| K | 1700 | 300 | 1028 | 3328 | 0.000 | 0.000 | 0.000 | 0.000 | 0/48 | 0.0000 | 0.128 | 0.468 | 0.060 | 42.7 | 0.10 | 0.15 | 1.87 | 4.50 |

## 3. Standing squeeze against the reversal bound (G2 as written, unsealed sizing)

| Family | Bound N m | Lateral | Standing N | Peak N | Sealed G2 standing N | Nod gov deg | Nod walk unsealed | sealed | Cable x1.12 | Print standing MPa | Disc worst ratio | Pivot standing MPa | Fails |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D_keyed | 0.0 | mode | 1498 | 1984 | 1498 | 10.51 | 9.72 | 13.11 | 4.19 | 3.3 | 0.98 | - | G5 print |
| D_keyed | 0.0 | hold_pitch | 898 | 1847 | 898 | 10.82 | 12.96 | 10.61 | 4.47 | 2.0 | 1.02 | - | G5 disc_strain |
| D_keyed | 10.0 | mode | 1655 | 2056 | 1655 | 9.16 | 7.59 | 13.19 | 4.19 | 3.6 | 0.98 | - | G5 print |
| D_keyed | 10.0 | hold_pitch | 1055 | 1891 | 1055 | 9.69 | 11.48 | 10.63 | 4.47 | 2.3 | 1.04 | - | G5 disc_strain |
| D_keyed | 20.0 | mode | 1812 | 2098 | 1969 | 7.53 | 4.82 | 13.27 | 4.19 | 4.0 | 0.98 | - | G5 print |
| D_keyed | 20.0 | hold_pitch | 1212 | 1912 | 1369 | 13.43 | 12.54 | 12.97 | 4.19 | 2.6 | 0.92 | - | G5 print |
| D_keyed | 30.0 | mode | 2126 | 2185 | 2440 | 4.28 | 1.28 | 10.39 | 4.19 | 4.6 | 1.07 | - | G5 disc_strain, G5 print |
| D_keyed | 30.0 | hold_pitch | 1526 | 2005 | 1840 | 10.15 | 9.22 | 13.12 | 4.19 | 3.3 | 0.99 | - | G5 print |
| D_keyed | 41.4 | mode | 2440 | 2467 | 2754 | 2.30 | 1.45 | 5.69 | 4.20 | 5.3 | 1.22 | - | G5 disc_strain, G5 print |
| D_keyed | 41.4 | hold_pitch | 1840 | 2109 | 2154 | 7.17 | 4.13 | 13.28 | 4.19 | 4.0 | 0.98 | - | G5 print |
| D_keyed | 60.0 | mode | 3068 | 3082 | 3382 | 2.67 | 1.57 | 1.52 | 4.53 | 6.7 | 1.39 | - | G5 disc_strain, G5 print |
| D_keyed | 60.0 | hold_pitch | 2311 | 2324 | 2782 | 2.53 | 1.66 | 7.48 | 4.18 | 5.0 | 1.15 | - | G5 disc_strain, G5 print |
| D_keyed | 85.8 | mode | 3696 | 3699 | 4324 | 2.78 | 2.13 | 0.92 | 4.52 | 8.1 | 1.58 | - | G5 disc_strain, G5 print |
| D_keyed | 85.8 | hold_pitch | 3096 | 3113 | 3724 | 2.78 | 2.12 | 0.92 | 4.53 | 6.8 | 1.40 | - | G5 disc_strain, G5 print |
| B | 0.0 | mode | 1498 | 2700 | 1498 | 0.70 | 1.06 | 2.17 | 6.09 | 3.6 | - | 3.3 | G4, G5 print |
| B | 0.0 | hold_pitch | 898 | 2339 | 898 | 0.77 | 1.17 | 2.32 | 6.09 | 2.1 | - | 2.0 | G4 |
| B | 10.0 | mode | 1655 | 2767 | 1655 | 0.55 | 0.96 | 2.08 | 6.08 | 4.0 | - | 3.7 | G4, G5 print |
| B | 10.0 | hold_pitch | 1055 | 2346 | 1055 | 0.60 | 1.04 | 2.20 | 6.09 | 2.5 | - | 2.4 | G4 |
| B | 20.0 | mode | 1969 | 2901 | 2126 | 0.25 | 0.75 | 1.89 | 6.08 | 4.7 | - | 4.4 | G4, G5 print |
| B | 20.0 | hold_pitch | 1369 | 2361 | 1526 | 0.27 | 0.78 | 1.97 | 6.09 | 3.3 | - | 3.1 | G4, G5 print |
| B | 30.0 | mode | 2283 | 3035 | 2440 | 0.23 | 0.81 | 1.70 | 6.07 | 5.5 | - | 5.1 | G4, G5 print |
| B | 30.0 | hold_pitch | 1683 | 2435 | 1840 | 0.22 | 0.81 | 1.73 | 6.08 | 4.0 | - | 3.8 | G4, G5 print |
| B | 41.4 | mode | 2597 | 3169 | 2911 | 0.32 | 0.85 | 1.52 | 6.06 | 6.2 | - | 5.8 | G4, G5 print |
| B | 41.4 | hold_pitch | 1997 | 2569 | 2311 | 0.31 | 0.85 | 1.52 | 6.07 | 4.8 | - | 4.5 | G4, G5 print |
| B | 60.0 | mode | 3225 | 3437 | 3539 | 0.49 | 0.85 | 1.14 | 6.05 | 7.7 | - | 7.2 | G4, G5 print |
| B | 60.0 | hold_pitch | 2625 | 2837 | 2939 | 0.49 | 0.85 | 1.14 | 6.05 | 6.3 | - | 5.9 | G4, G5 print |
| B | 85.8 | mode | 4010 | 4126 | 4481 | 0.52 | 0.86 | 0.67 | 6.00 | 9.6 | - | 8.9 | G4, G5 print |
| B | 85.8 | hold_pitch | 3410 | 3615 | 3881 | 0.52 | 0.85 | 0.67 | 6.00 | 8.1 | - | 7.6 | G4, G5 print |
| K | 0.0 | mode | 1356 | 9340 | 1356 | 7.80 | 2.05 | 3.80 | 1.82 | 3.0 | - | - | G5 cables, G5 print |
| K | 0.0 | hold_pitch | 756 | 8332 | 756 | 8.04 | 2.36 | 4.36 | 2.01 | 1.7 | - | - | G5 cables, G5 print |
| K | 10.0 | mode | 2113 | 9878 | 1961 | 6.10 | 1.33 | 3.03 | 1.72 | 4.7 | - | - | G5 cables, G5 print |
| K | 10.0 | hold_pitch | 1513 | 9071 | 1361 | 5.82 | 1.33 | 3.18 | 1.87 | 3.3 | - | - | G5 cables, G5 print |
| K | 20.0 | mode | 2415 | 10051 | 2415 | 5.58 | 1.11 | 2.75 | 1.70 | 5.3 | - | - | G5 cables, G5 print |
| K | 20.0 | hold_pitch | 1815 | 9250 | 1815 | 5.25 | 1.31 | 2.80 | 1.84 | 4.0 | - | - | G5 cables, G5 print |
| K | 30.0 | mode | 2869 | 10299 | 2718 | 4.87 | 1.06 | 2.35 | 1.67 | 6.3 | - | - | G5 cables, G5 print |
| K | 30.0 | hold_pitch | 2269 | 9499 | 2269 | 4.52 | 1.25 | 2.32 | 1.79 | 5.0 | - | - | G5 cables, G5 print |
| K | 41.4 | mode | 3171 | 10461 | 3323 | 4.43 | 1.03 | 2.09 | 1.65 | 7.0 | - | - | G5 cables, G5 print |
| K | 41.4 | hold_pitch | 2571 | 9662 | 2723 | 4.07 | 1.20 | 2.06 | 1.76 | 5.7 | - | - | G5 cables, G5 print |
| K | 60.0 | mode | 3928 | 10866 | 4079 | 3.37 | 0.93 | 1.44 | 1.60 | 8.7 | - | - | G5 cables, G5 print |
| K | 60.0 | hold_pitch | 3176 | 9986 | 3479 | 3.22 | 1.11 | 1.55 | 1.71 | 7.0 | - | - | G5 cables, G5 print |
| K | 85.8 | mode | 4684 | 11272 | 5289 | 2.35 | 0.83 | 0.82 | 1.56 | 10.4 | - | - | G5 cables, G5 print |
| K | 85.8 | hold_pitch | 3933 | 10394 | 4689 | 2.21 | 0.97 | 0.92 | 1.66 | 8.7 | - | - | G5 cables, G5 print |

| Family|lateral | Break-even bound N m (all gates but print) | Limited by (next bound: fails) | Print passes at |
|---|---|---|---|
| B|mode | - | 0.0: G4 | none |
| B|hold_pitch | - | 0.0: G4 | 0.0, 10.0 |
| D_keyed|mode | 20.0 | 30.0: G5 disc_strain | none |
| D_keyed|hold_pitch | - | 0.0: G5 disc_strain | 0.0, 10.0 |
| K|mode | - | 0.0: G5 cables | none |
| K|hold_pitch | - | 0.0: G5 cables | none |

## 4. Metal centre path (core), at the second-pass design squeezes

| Variant|tube | Tube stress peak MPa | Least Euler margin | Plate Kirchhoff MPa | Plate strip MPa | Rim deflection mm | Least wall mm | Walls under 3 mm | Added mass g |
|---|---|---|---|---|---|---|---|---|
| D_keyed_core|16x13 | 58.8 | 561 | 690.4 | 564.7 | 0.579 | 3.25 | none | 107 |
| B_custom_core|16x13 | 60.4 | 546 | 706.8 | 544.1 | 0.134 | 3.25 | none | 127 |
| D_keyed_core|18x14 | 39.9 | 1011 | 600.9 | 436.7 | 0.534 | 2.25 | T12, L1 | 107 |
| B_custom_core|18x14 | 41.0 | 984 | 590.6 | 439.3 | 0.101 | 2.25 | T12, L1 | 127 |
| D_keyed_core|15x12 | 63.1 | 454 | 740.3 | 642.8 | 0.598 | 3.75 | none | 113 |
| B_custom_core|15x12 | 64.8 | 442 | 768.7 | 604.8 | 0.150 | 3.75 | none | 133 |

Walls left with the 16 x 13 tube (mm):

| Variant | Vertebra | Tube length | To canal | To sides | To front |
|---|---|---|---|---|---|
| D_keyed_core | T10 | 15.6 | 5.25 | 6.0 | 6.4 |
| D_keyed_core | T11 | 16.6 | 5.25 | 6.4 | 6.6 |
| D_keyed_core | T12 | 17.9 | 3.25 | 6.8 | 7.4 |
| D_keyed_core | L1 | 21.1 | 3.25 | 7.2 | 6.9 |
| D_keyed_core | L2 | 20.9 | 4.25 | 7.6 | 8.4 |
| D_keyed_core | L3 | 23.4 | 5.75 | 9.4 | 9.6 |
| D_keyed_core | L4 | 22.5 | 7.00 | 13.2 | 9.4 |
| D_keyed_core | L5 | 22.6 | 10.75 | 19.4 | 12.9 |
| B_custom_core | T10 | 15.6 | 5.25 | 6.0 | 6.4 |
| B_custom_core | T11 | 16.6 | 5.25 | 6.4 | 6.6 |
| B_custom_core | T12 | 17.9 | 3.25 | 6.8 | 7.4 |
| B_custom_core | L1 | 21.1 | 3.25 | 7.2 | 6.9 |
| B_custom_core | L2 | 20.9 | 4.25 | 7.6 | 8.4 |
| B_custom_core | L3 | 23.4 | 5.75 | 9.4 | 9.6 |
| B_custom_core | L4 | 22.5 | 7.00 | 13.2 | 9.4 |
| B_custom_core | L5 | 22.6 | 10.75 | 19.4 | 12.9 |

Loads left on the print with the core (mouth bearing 6 x 4 mm, pads 50 mm2 [design]; PETG 2.56 long-term, 13.3 short-term):

| Family | Mouth standing MPa | at | Spread along tube MPa | Mouth peak MPa | Strap MPa | Spinous MPa | Side strap MPa | Mouth length for 2.56 MPa mm |
|---|---|---|---|---|---|---|---|---|
| D_keyed | 4.34 | L5 front | 1.25 | 5.9 | 22.3 | 26.2 | 21.0 | 6.8 |
| B | 4.34 | L5 front | 1.25 | 5.5 | 27.2 | 20.7 | 18.3 | 6.8 |

## 5. B_custom pivot (dome on cup, POM), at the B design squeeze (standing 4010 N, peak 4126 N)

Chosen r_p 14 mm (least-bad: no radius passes fit and both pressure checks at every level). The pivot's life and rating are untested: POM's long-term limit here is [design, unsourced]; no wear rate, creep law or fatigue figure is sourced for a POM cup under a sliding aluminium dome at tens of MPa. A rig must measure: creep of the cup (height loss) under the standing squeeze for at least 10^3 h, friction against squeeze and sliding speed (stick-slip), wear depth after a walking-duty cycle count, and the cup's short-term crush load.

Last two columns: the fit need with the cup seated in the aluminium end plate behind a 1.5 mm metal rim [design] (2 r_p + 2 x 1.5) in place of the 4 mm printed wall; and the pressure at the carried column L2's own standing 2782 N and peak 3110 N (POM long-term 10 MPa [design, unsourced], short-term / 1.5 66.7 MPa).

| r_p | Level | Tilt need deg | Rim r mm | Area mm2 | p standing MPa | p peak MPa | Tilt to lose contact deg | Friction mu 0.2 N m | / ring full fwd (1200) | (300) | Stick band fwd deg (1200) | Fit need/inscribed; ring room mm | Fit need, metal rim / inscribed mm | p standing / peak at L2 squeeze MPa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 10 | T9/10 | 2.3 | 10.0 | 160 | 25.1 | 28.0 | 43.3 | 21.27 | 0.55 | 2.19 | 1.09 | 28/28.4; ring 2.6 | 23/28.4 (fits) | 17.4 / 21.1 |
| 10 | T10/11 | 2.5 | 10.0 | 160 | 25.1 | 28.3 | 43.0 | 21.15 | 0.54 | 2.18 | 1.17 | 28/29.1; ring 2.3 | 23/29.1 (fits) | 17.4 / 21.4 |
| 10 | T11/12 | 3.0 | 10.0 | 159 | 25.2 | 28.8 | 42.6 | 20.93 | 0.52 | 2.09 | 1.19 | 28/28.5; ring 2.6 | 23/28.5 (fits) | 17.5 / 21.7 |
| 10 | T12/L1 | 3.0 | 10.0 | 159 | 25.2 | 28.9 | 42.5 | 20.91 | 0.46 | 1.84 | 1.16 | 28/27.7; ring 2.5 | 23/27.7 (fits) | 17.5 / 21.8 |
| 10 | L1/2 | 7.2 | 9.9 | 155 | 25.8 | 35.5 | 38.4 | 19.12 | 0.37 | 1.49 | 2.27 | 28/27.0; ring 2.4 | 23/27.0 (fits) | 17.9 / 26.7 |
| 10 | L2/3 | 8.1 | 9.9 | 154 | 26.0 | 37.5 | 37.5 | 18.76 | 0.34 | 1.35 | 2.97 | 28/29.1; ring 3.3 | 23/29.1 (fits) | 18.1 / 28.3 |
| 10 | L3/4 | 8.3 | 9.9 | 154 | 26.1 | 38.1 | 37.2 | 18.67 | 0.33 | 1.33 | 3.74 | 28/34.0; ring 4.9 | 23/34.0 (fits) | 18.1 / 28.7 |
| 10 | L4/5 | 8.5 | 9.9 | 153 | 26.2 | 38.5 | 37.1 | 18.60 | 0.32 | 1.27 | 4.05 | 28/36.5; ring 6.6 | 23/36.5 (fits) | 18.1 / 29.0 |
| 10 | L5/S1 | 7.6 | 9.9 | 155 | 25.9 | 36.4 | 38.0 | 18.95 | 0.34 | 1.36 | 3.13 | 28/27.2; ring 7.9 | 23/27.2 (fits) | 18.0 / 27.4 |
| 12 | T9/10 | 2.3 | 12.0 | 298 | 13.5 | 14.7 | 52.0 | 22.58 | 0.58 | 2.33 | 1.15 | 32/28.4; ring 0.6 | 27/28.4 (fits) | 9.3 / 11.1 |
| 12 | T10/11 | 2.5 | 12.0 | 298 | 13.5 | 14.8 | 51.8 | 22.47 | 0.58 | 2.31 | 1.25 | 32/29.1; ring 0.3 | 27/29.1 (fits) | 9.3 / 11.2 |
| 12 | T11/12 | 3.0 | 12.0 | 297 | 13.5 | 15.0 | 51.3 | 22.27 | 0.55 | 2.22 | 1.27 | 32/28.5; ring 0.6 | 27/28.5 (fits) | 9.4 / 11.3 |
| 12 | T12/L1 | 3.0 | 12.0 | 297 | 13.5 | 15.1 | 51.3 | 22.24 | 0.49 | 1.95 | 1.23 | 32/27.7; ring 0.5 | 27/27.7 (fits) | 9.4 / 11.3 |
| 12 | L1/2 | 7.2 | 11.9 | 291 | 13.8 | 17.5 | 47.1 | 20.54 | 0.40 | 1.60 | 2.44 | 32/27.0; ring 0.4 | 27/27.0 (fits) | 9.5 / 13.2 |
| 12 | L2/3 | 8.1 | 11.9 | 289 | 13.9 | 18.2 | 46.2 | 20.20 | 0.36 | 1.45 | 3.20 | 32/29.1; ring 1.3 | 27/29.1 (fits) | 9.6 / 13.7 |
| 12 | L3/4 | 8.3 | 11.9 | 289 | 13.9 | 18.4 | 46.0 | 20.10 | 0.36 | 1.43 | 4.03 | 32/34.0; ring 2.9 | 27/34.0 (fits) | 9.6 / 13.9 |
| 12 | L4/5 | 8.5 | 11.9 | 289 | 13.9 | 18.5 | 45.8 | 20.04 | 0.34 | 1.37 | 4.36 | 32/36.5; ring 4.6 | 27/36.5 (fits) | 9.6 / 14.0 |
| 12 | L5/S1 | 7.6 | 11.9 | 291 | 13.8 | 17.8 | 46.7 | 20.38 | 0.37 | 1.46 | 3.36 | 32/27.2; ring 5.9 | 27/27.2 (fits) | 9.6 / 13.4 |
| 14 | T9/10 | 2.3 | 14.0 | 461 | 8.7 | 9.4 | 57.7 | 24.78 | 0.64 | 2.56 | 1.27 | 36/28.4; ring -1.4 | 31/28.4 (no) | 6.0 / 7.1 |
| 14 | T10/11 | 2.5 | 14.0 | 461 | 8.7 | 9.5 | 57.5 | 24.66 | 0.63 | 2.54 | 1.37 | 36/29.1; ring -1.7 | 31/29.1 (no) | 6.0 / 7.1 |
| 14 | T11/12 | 3.0 | 14.0 | 460 | 8.7 | 9.6 | 57.0 | 24.46 | 0.61 | 2.44 | 1.39 | 36/28.5; ring -1.4 | 31/28.5 (no) | 6.0 / 7.2 |
| 14 | T12/L1 | 3.0 | 14.0 | 460 | 8.7 | 9.6 | 57.0 | 24.43 | 0.54 | 2.14 | 1.35 | 36/27.7; ring -1.5 | 31/27.7 (no) | 6.0 / 7.2 |
| 14 | L1/2 | 7.2 | 13.9 | 452 | 8.9 | 10.8 | 52.8 | 22.66 | 0.44 | 1.77 | 2.69 | 36/27.0; ring -1.6 | 31/27.0 (no) | 6.2 / 8.2 |
| 14 | L2/3 | 8.1 | 13.9 | 450 | 8.9 | 11.2 | 51.9 | 22.30 | 0.40 | 1.60 | 3.54 | 36/29.1; ring -0.7 | 31/29.1 (no) | 6.2 / 8.4 |
| 14 | L3/4 | 8.3 | 13.9 | 449 | 8.9 | 11.3 | 51.7 | 22.21 | 0.40 | 1.58 | 4.45 | 36/34.0; ring 0.9 | 31/34.0 (fits) | 6.2 / 8.5 |
| 14 | L4/5 | 8.5 | 13.8 | 448 | 8.9 | 11.4 | 51.5 | 22.14 | 0.38 | 1.51 | 4.82 | 36/36.5; ring 2.6 | 31/36.5 (fits) | 6.2 / 8.6 |
| 14 | L5/S1 | 7.6 | 13.9 | 451 | 8.9 | 11.0 | 52.4 | 22.49 | 0.40 | 1.62 | 3.71 | 36/27.2; ring 3.9 | 31/27.2 (no) | 6.2 / 8.3 |

| r_p | Levels fitting, printed wall | Levels fitting, metal rim | Largest p standing at L2 MPa | Largest p peak at L2 MPa | Standing within long-term | Peak within short-term / 1.5 |
|---|---|---|---|---|---|---|
| 10 | T9/10, T10/11, T11/12, L2/3, L3/4, L4/5 | T9/10, T10/11, T11/12, T12/L1, L1/2, L2/3, L3/4, L4/5, L5/S1 | 18.1 | 29.0 | no | yes |
| 12 | L3/4, L4/5 | T9/10, T10/11, T11/12, T12/L1, L1/2, L2/3, L3/4, L4/5, L5/S1 | 9.6 | 14.0 | yes | yes |
| 14 | L4/5 | L3/4, L4/5 | 6.2 | 8.6 | yes | yes |

## 6. Carried columns

| Row | L1 D_keyed_core | L2 B_custom_core | Round 1 K2b |
|---|---|---|---|
| Preload b / f / s N | 483/600/300 | 882/1300/300 | - |
| Preload rule | no grid preload meets both nod bars: every group at or above 300 N and G2 at hold_pitch p95 alone (flagged) | least grid preload with every group at or above 300 N, zero dead band (frictionless, walking nod mode p95 and reference, both axes, sealed and unsealed) and both nod bars (walking sealed and unsealed) | - |
| Standing / peak / lowest squeeze N | 1683 / 2071 / 1660 | 2782 / 3110 / 1274 | 1200 / 4600 / - |
| Nod gov upright / mid deg | 8.41 / 4.49 | -0.53 / -0.39 | 2 to 2.4 (one-sided) |
| Nod walk p95 unsealed / sealed deg | 6.62 / 13.20 | 0.85 / 0.97 | - |
| Dead band at reversal deg | 0.370 | 0.000 | 5.2 |
| Hysteresis at zero, mu low / high deg | 0.283 / 1.014 | 0.943 / 0.717 | - |
| Held fe / side N m/deg (unsealed) | 7.4 / 4.5 | 40.5 / 20.5 | - |
| Held fe / side N m/deg (sealed) | 115.4 / 22.5 | 170.2 / 46.9 | - |
| Held axial N/mm | 9885 | 24870 | - |
| Worst level error loaded / unloaded deg | 8.50 / 1.32 | 3.06 / 0.06 | 4.7 |
| Largest neighbour jump deg | 3.71 | 2.37 | - |
| Cable factor x1.12 b / f / s | 7.8/7.2/4.2 | 8.2/6.2/6.0 | - |
| Stops: strap / spinous / side strap N | 1327 / 1028 / 914 | 1346 / 1031 / 915 | - |
| Shaft torque largest N m; pulley f/b | 167.7; 0.57 | 113.4; 0.57 | - |
| Core: tube peak MPa / plate MPa / least wall mm | 30 / 322 / 3.25 | 46 / 584 / 3.25 | - |
| Core added mass g | 95 | 127 | 175 parts, 0.85 kg (whole column) |
| Plate thickness for yield at peak mm (3 mm [design] used) | 3.24 | 4.36 | - |
| G2 as written (85.8 p95 set) / hold_pitch p95 / zero dead band | FAIL / pass / FAIL | FAIL / pass / pass | - |
| First slack, LSJ moment fe / lat N m (J2 grid) | 30.0 to 42.8 / 21.4 to 23.0 | 57.1 to 71.3 / 22.9 to 24.4 | - |
| Pivot | keyed disc (no pivot) | dome/POM cup r_p 12 mm; gate (full-solve peak 3110 N): standing / peak 9.6 / 14.0 MPa; selection estimate (quick_peak 3562 N): 9.6 / 16.0 MPa; least-bad: no radius passes fit and both pressure checks at every level | crown |
| Retention: preload loss | disc compression set 415 to 581 N (25 to 34 %); 11 N per 0.1 mm seating | 614 N per 0.1 mm; 1658 N per 1 % cup creep | - |
| Nod bars missed | nod_governing 8.41 > 3; nod_walk_unsealed 6.62 > 1; nod_walk_sealed 13.20 > 1 | none | - |
| Fails | G2, G5 core_plate, G5 print_remaining | G2, G4, G5 core_plate, G5 print_remaining | - |

D_keyed_core also:

| Sizing | Preload b/f/s | Standing N | Peak N | Nod gov | Nod walk unsealed | sealed | Fails |
|---|---|---|---|---|---|---|---|
| g2_p95_85_8 | 996/1500/600 | 3696 | 3699 | 2.61 | 2.39 | 0.82 | G5 disc_strain, G5 core_plate, G5 print_remaining |

B_custom_core also:

| Sizing | Preload b/f/s | Standing N | Peak N | Nod gov | Nod walk unsealed | sealed | Fails |
|---|---|---|---|---|---|---|---|
| g2_hold_pitch_p95 | 597/800/300 | 1997 | 2782 | 0.40 | 0.85 | 1.35 | G2, G4, G5 core_plate, G5 print_remaining |
| g2_p95_85_8 | 1167/1800/600 | 4167 | 4371 | 0.53 | 0.86 | 0.59 | G4, G5 pivot_pressure, G5 core_plate, G5 print_remaining |

K (for the record): standing 4684 N, peak 11272 N, cable factor x1.12 1.56, sprung take-up band 2.05 deg. the crown's rolling changes the lever ratio with pose, so no pulley keeps the pairs matched (second pass algebra); a rigid loop drives the peak squeeze to about 11 kN and the cable factor to 1.6 (2 x 4 mm) or 3.3 (3 x 4 mm); a sprung take-up that keeps the loads down is a dead band of about 2 deg at reversal: lost motion, so the ticket's second disproof rule applies.

