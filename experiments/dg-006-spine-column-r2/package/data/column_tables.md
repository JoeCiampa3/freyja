# dg-006 column solver tables

Written by `package/scripts/column.py` (no hand editing). Levels: `experiments/dg-006-spine-column-r2/package/data/levels.json`, first moving level T9/10. Tendon length 343 mm; group stiffness back 3476, front 3476, each side 1738 N/mm. Nod = block rotation with the shaft held, loaded minus unloaded (M = 0) at the same shaft position. Forces N, moments N m, angles deg.

## Lever layout: ratio-matched (front/back 0.57)

| Level | Back lever | Back window | Front lever | Front boss |
|---|---|---|---|---|
| T9/10 | 32.3 | 32.3 to 39.3 | 18.4 | 3.2 |
| T10/11 | 32.4 | 32.4 to 37.9 | 18.5 | 3.8 |
| T11/12 | 33.4 | 31.9 to 37.5 | 19.1 | 3.9 |
| T12/L1 | 38.0 | 32.1 to 39.7 | 21.6 | 6.3 |
| L1/2 | 42.7 | 33.5 to 44.0 | 24.4 | 9.3 |
| L2/3 | 46.5 | 34.2 to 46.5 | 26.5 | 10.0 |
| L3/4 | 46.8 | 37.3 to 46.8 | 26.7 | 10.0 |
| L4/5 | 48.8 | 40.2 to 48.8 | 27.8 | 9.2 |
| L5/S1 | 46.4 | 45.6 to 46.4 | 26.4 | 9.8 |

## Lever layout: round 1 (unmatched) (stepped pulley front/back 0.591)

| Level | Back lever | Back window | Front lever | Front boss |
|---|---|---|---|---|
| T9/10 | 32.3 | 32.3 to 39.3 | 21.2 | 6.0 |
| T10/11 | 32.4 | 32.4 to 37.9 | 20.7 | 6.0 |
| T11/12 | 31.8 | 31.8 to 37.5 | 21.2 | 6.0 |
| T12/L1 | 27.8 | 27.8 to 39.7 | 21.3 | 6.0 |
| L1/2 | 33.5 | 33.5 to 55.1 | 21.1 | 6.0 |
| L2/3 | 34.7 | 31.5 to 56.6 | 22.5 | 6.0 |
| L3/4 | 38.4 | 37.3 to 53.5 | 22.7 | 6.0 |
| L4/5 | 42.3 | 40.2 to 48.8 | 24.6 | 6.0 |
| L5/S1 | 46.4 | 45.6 to 46.4 | 22.6 | 6.0 |

## D matched, free-slip faces, least squash

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 141 | 141 | 19.22 | 18.06 | 24.51 | 22.43 | -3.21 | 19.78 | 18.75 | 22.18 | 8.44 |
| 500 | 0 | 426 | 926 | 12.65 | 10.69 | 17.14 | 15.61 | -2.96 | 14.33 | 13.27 | 14.50 | 0.93 |
| 1000 | 0 | 711 | 1711 | 6.45 | 3.37 | 9.75 | 9.09 | -2.64 | 5.29 | 4.21 | 3.52 | 0.96 |
| 1500 | 0 | 996 | 2496 | -0.15 | -2.17 | 2.34 | 1.97 | -2.12 | 2.23 | 3.35 | 1.52 | 1.00 |
| 2000 | 0 | 1281 | 3281 | -1.33 | -2.10 | 0.76 | 0.71 | -2.05 | 2.25 | 3.41 | 1.53 | 1.02 |
| 3000 | 0 | 1851 | 4851 | -1.40 | -1.92 | 0.76 | 0.71 | -2.11 | 2.32 | 3.56 | 1.57 | 1.06 |
| 4000 | 0 | 2421 | 6421 | -1.50 | -1.68 | 0.76 | 0.70 | -2.19 | 2.46 | 3.82 | 1.62 | 1.11 |
| 0 | 600 | 141 | 1341 | 9.32 | 6.98 | 13.39 | 12.14 | -2.82 | 10.59 | 9.51 | 8.06 | 1.68 |
| 500 | 600 | 426 | 2126 | 3.09 | -0.33 | 5.99 | 5.48 | -2.38 | 1.41 | 1.16 | 0.45 | 1.71 |
| 1000 | 600 | 711 | 2911 | -1.05 | -1.97 | 1.07 | 1.01 | -2.06 | 1.63 | 2.66 | 0.47 | 1.74 |
| 1500 | 600 | 996 | 3696 | -1.37 | -2.07 | 0.74 | 0.69 | -2.06 | 2.27 | 3.44 | 0.48 | 1.77 |
| 2000 | 600 | 1281 | 4481 | -1.40 | -1.98 | 0.74 | 0.69 | -2.09 | 2.30 | 3.52 | 0.50 | 1.81 |
| 3000 | 600 | 1851 | 6051 | -1.49 | -1.76 | 0.74 | 0.68 | -2.17 | 2.42 | 3.74 | 0.54 | 1.86 |
| 4000 | 600 | 2421 | 7621 | -1.65 | -1.43 | 0.74 | 0.65 | -2.29 | 2.60 | 4.09 | 0.60 | 1.92 |
| 0 | 1200 | 141 | 2541 | -0.26 | -1.22 | 2.23 | 1.86 | -2.12 | 1.07 | 1.02 | -0.16 | 1.73 |
| 500 | 1200 | 426 | 3326 | -0.71 | -1.54 | 1.45 | 1.39 | -2.10 | 1.44 | 1.89 | -0.15 | 1.76 |
| 1000 | 1200 | 711 | 4111 | -1.09 | -1.85 | 1.07 | 1.01 | -2.10 | 1.68 | 2.76 | -0.13 | 1.79 |
| 1500 | 1200 | 996 | 4896 | -1.42 | -1.93 | 0.74 | 0.69 | -2.11 | 2.33 | 3.57 | -0.12 | 1.82 |
| 2000 | 1200 | 1281 | 5681 | -1.46 | -1.82 | 0.74 | 0.69 | -2.15 | 2.38 | 3.68 | -0.10 | 1.85 |
| 3000 | 1200 | 1851 | 7251 | -1.60 | -1.51 | 0.74 | 0.66 | -2.26 | 2.56 | 4.01 | -0.05 | 1.91 |
| 4000 | 1200 | 2421 | 8821 | -1.48 | -1.38 | 0.74 | 0.62 | -2.10 | 2.87 | 4.31 | 0.01 | 1.98 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 4324 | 4328 | 4297 | -1.39 | -2.00 | 2.30 | no | 2463 / 2900 / 1777 | 6.8 / 5.8 / 4.7 | 6.0 / 5.1 / 4.2 | - |
| counter_rotate | p95 | 996 / 1500 / 300 | 3096 | 3111 | 3069 | -1.35 | -2.13 | 2.25 | no | 2179 / 2297 / 1768 | 7.7 / 7.3 / 4.7 | 6.8 / 6.5 / 4.2 | - |
| first_harmonic median | max | 1224 / 1900 / 600 | 4324 | 4328 | 4297 | -1.39 | -2.00 | 2.30 | no | 2463 / 2900 / 1777 | 6.8 / 5.8 / 4.7 | 6.0 / 5.1 / 4.2 | - |
| first_harmonic median | p95 | 996 / 1500 / 600 | 3696 | 3700 | 3669 | -1.37 | -2.07 | 2.27 | no | 2180 / 2298 / 1773 | 7.7 / 7.3 / 4.7 | 6.8 / 6.5 / 4.2 | - |
| hold_pitch | max | 597 / 800 / 600 | 2597 | 2814 | 2570 | -0.86 | -1.84 | 1.62 | no | 1965 / 2814 / 1765 | 8.5 / 5.9 / 4.7 | 7.6 / 5.3 / 4.2 | - |
| hold_pitch | p95 | 597 / 800 / 300 | 1997 | 2195 | 1969 | 4.11 | 0.79 | 1.63 | no | 1888 / 2195 / 1760 | 8.8 / 7.6 / 4.7 | 7.9 / 6.8 / 4.2 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.39 | -2.00 | 2.30 | 2.30 |
| counter_rotate | p95 | 996 / 1500 / 300 | 996 / 1500 / 300 | 3096 | -1.35 | -2.13 | 2.25 | 2.25 |
| first_harmonic median | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.39 | -2.00 | 2.30 | 2.30 |
| first_harmonic median | p95 | 996 / 1500 / 600 | 996 / 1500 / 600 | 3696 | -1.37 | -2.07 | 2.27 | 2.27 |
| hold_pitch | max | 597 / 800 / 600 | 597 / 800 / 600 | 2597 | -0.86 | -1.84 | 1.62 | 1.62 |
| hold_pitch | p95 | 540 / 700 / 300 | 540 / 700 / 600 | 2440 | 0.45 | -1.78 | 1.55 | 1.55 |

### Shape at the design preload (first_harmonic median|p95: back 996, front 1500, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | 8.95 | side lean 15 | L4/5 | 1.50 | 8.30 | 1.19 | 18 of 18 | 61.7 | 1347 | 1039 | 0 |
| forward/back unloaded | 2.52 | hang lean 60 | L4/5 | 0.30 | 4.77 | 2.97 | 3 of 18 | 4.7 | 97 | 110 | 0 |
| side loaded | -3.45 | reach side -36.3 at 0.5 of range | T11/12 | 1.25 | 5.13 | 1.50 | 6 of 6 | 44.5 | 0 | 0 | 941 |
| side unloaded | 1.20 | unloaded side at 0.5 | L4/5 | 0.31 | 1.44 | 1.50 | 0 of 1 | 7.4 | 0 | 0 | 162 |

Drive: back travel 59.7 mm, front 34.1 mm, pulley front/back 0.570, radii 88 / 50 mm, shaft stroke 28.3 / -10.7 deg, largest shaft torque 166 N m (standing 12), unloaded full-bend back tension 783 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -0.36 to -0.02 mm (lever part 0.000 to 0.000, second-order part -0.36 to -0.02).

### Discs (least-squash infeasible; least-closure-squeeze with the static window dropped, free-slip faces; share error 20 %, closure squeeze 1970 N)

| Level | Hardness | Scale | t mm | Area mm2 | k axial N/mm | k bend N m/deg | Closure N | Closed standing | Closed lowest | Static strain | limit | Edge strain gov | limit | Stress standing MPa | Stress peak MPa | t for closed and static, mm | Opens in solved holds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 0.8 | 5.9 | 238 | 2789 | 1.99 | 1049 | yes | yes | 0.225 | 0.10 | 0.287 | 0.20 | 15.5 | 15.5 | 3.8 | 0 |
| T10/11 | 95A | 1.0 | 12.5 | 458 | 2529 | 2.43 | 1268 | yes | yes | 0.117 | 0.10 | 0.156 | 0.20 | 8.1 | 8.1 | 5.0 | 0 |
| T11/12 | 95A | 1.0 | 12.9 | 485 | 2593 | 2.58 | 1556 | yes | yes | 0.110 | 0.10 | 0.152 | 0.20 | 7.6 | 7.6 | 6.0 | 0 |
| T12/L1 | 95A | 1.0 | 13.5 | 512 | 2616 | 2.54 | 1577 | yes | yes | 0.105 | 0.10 | 0.148 | 0.20 | 7.2 | 7.2 | 6.0 | 0 |
| L1/2 | 95A | 0.8 | 12.7 | 242 | 1315 | 0.90 | 1498 | yes | yes | 0.221 | 0.10 | 0.310 | 0.20 | 15.3 | 15.3 | 11.4 | 0 |
| L2/3 | 90A | 0.8 | 12.3 | 336 | 962 | 0.71 | 1699 | yes | yes | 0.312 | 0.10 | 0.454 | 0.20 | 11.0 | 11.0 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 788 | 0.68 | 1970 | yes | yes | 0.284 | 0.15 | 0.434 | 0.35 | 7.8 | 7.9 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 801 | 0.49 | 1880 | yes | yes | 0.318 | 0.10 | 0.478 | 0.20 | 11.2 | 11.2 | 23.5 | 0 |
| L5/S1 | 80A | 0.6 | 11.2 | 409 | 1009 | 0.70 | 1836 | yes | yes | 0.327 | 0.15 | 0.488 | 0.35 | 9.0 | 9.0 | 12.1 | 0 |

| Front pre | Side pre | Nod without sleeve | Nod with sleeve | Squash change without, mm | with, mm |
|---|---|---|---|---|---|
| 1000 | 600 | -1.05 | -1.09 | 0.204 | 0.169 |
| 1500 | 600 | -1.37 | -1.37 | 0.025 | 0.023 |
| 2000 | 600 | -1.40 | -1.40 | 0.023 | 0.021 |

## D matched, bonded-formula faces, least squash

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 141 | 141 | 18.41 | 17.11 | 23.45 | 21.57 | -3.16 | 19.07 | 17.92 | 21.62 | 7.81 |
| 500 | 0 | 426 | 926 | 12.14 | 9.97 | 16.41 | 15.05 | -2.91 | 13.65 | 12.46 | 13.78 | 1.01 |
| 1000 | 0 | 711 | 1711 | 6.18 | 2.87 | 9.34 | 8.75 | -2.57 | 4.61 | 3.37 | 3.23 | 1.04 |
| 1500 | 0 | 996 | 2496 | -0.12 | -2.51 | 2.26 | 1.95 | -2.07 | 2.31 | 3.60 | 1.44 | 1.06 |
| 2000 | 0 | 1281 | 3281 | -1.28 | -2.43 | 0.76 | 0.72 | -2.00 | 2.33 | 3.67 | 1.46 | 1.09 |
| 3000 | 0 | 1851 | 4851 | -1.34 | -2.25 | 0.76 | 0.71 | -2.06 | 2.37 | 3.81 | 1.51 | 1.13 |
| 4000 | 0 | 2421 | 6421 | -1.45 | -2.00 | 0.76 | 0.70 | -2.15 | 2.44 | 4.03 | 1.57 | 1.19 |
| 0 | 600 | 141 | 1341 | 8.97 | 6.38 | 12.83 | 11.74 | -2.77 | 9.98 | 8.76 | 7.54 | 1.75 |
| 500 | 600 | 426 | 2126 | 2.98 | -0.72 | 5.76 | 5.31 | -2.32 | 1.35 | 1.67 | 0.38 | 1.77 |
| 1000 | 600 | 711 | 2911 | -0.99 | -2.31 | 1.07 | 1.01 | -2.01 | 1.62 | 2.94 | 0.40 | 1.80 |
| 1500 | 600 | 996 | 3696 | -1.31 | -2.40 | 0.74 | 0.70 | -2.01 | 2.34 | 3.70 | 0.42 | 1.84 |
| 2000 | 600 | 1281 | 4481 | -1.34 | -2.31 | 0.74 | 0.70 | -2.04 | 2.36 | 3.77 | 0.44 | 1.87 |
| 3000 | 600 | 1851 | 6051 | -1.43 | -2.08 | 0.74 | 0.69 | -2.12 | 2.42 | 3.97 | 0.50 | 1.94 |
| 4000 | 600 | 2421 | 7621 | -1.59 | -1.72 | 0.74 | 0.67 | -2.26 | 2.55 | 4.31 | 0.56 | 2.00 |
| 0 | 1200 | 141 | 2541 | -0.20 | -1.54 | 2.17 | 1.86 | -2.06 | 1.01 | 1.28 | -0.23 | 1.79 |
| 500 | 1200 | 426 | 3326 | -0.66 | -1.87 | 1.45 | 1.39 | -2.05 | 1.38 | 2.16 | -0.21 | 1.82 |
| 1000 | 1200 | 711 | 4111 | -1.04 | -2.18 | 1.07 | 1.01 | -2.05 | 1.66 | 3.05 | -0.18 | 1.85 |
| 1500 | 1200 | 996 | 4896 | -1.36 | -2.26 | 0.74 | 0.69 | -2.06 | 2.37 | 3.82 | -0.16 | 1.89 |
| 2000 | 1200 | 1281 | 5681 | -1.41 | -2.14 | 0.74 | 0.69 | -2.10 | 2.40 | 3.92 | -0.14 | 1.92 |
| 3000 | 1200 | 1851 | 7251 | -1.54 | -1.82 | 0.74 | 0.68 | -2.22 | 2.52 | 4.22 | -0.08 | 1.98 |
| 4000 | 1200 | 2421 | 8821 | -1.61 | -1.64 | 0.74 | 0.61 | -2.22 | 2.77 | 4.63 | -0.01 | 2.04 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 4324 | 4327 | 4296 | -1.33 | -2.33 | 2.35 | no | 2466 / 2894 / 1759 | 6.8 / 5.8 / 4.7 | 6.0 / 5.1 / 4.2 | - |
| counter_rotate | p95 | 996 / 1500 / 300 | 3096 | 3111 | 3067 | -1.29 | -2.47 | 2.33 | no | 2184 / 2292 / 1752 | 7.6 / 7.3 / 4.8 | 6.8 / 6.5 / 4.3 | - |
| first_harmonic median | max | 1224 / 1900 / 600 | 4324 | 4327 | 4296 | -1.33 | -2.33 | 2.35 | no | 2466 / 2894 / 1759 | 6.8 / 5.8 / 4.7 | 6.0 / 5.1 / 4.2 | - |
| first_harmonic median | p95 | 996 / 1500 / 600 | 3696 | 3699 | 3668 | -1.31 | -2.40 | 2.34 | no | 2185 / 2293 / 1755 | 7.6 / 7.3 / 4.8 | 6.8 / 6.5 / 4.2 | - |
| hold_pitch | max | 597 / 800 / 600 | 2597 | 2790 | 2568 | -0.79 | -2.17 | 1.57 | no | 1970 / 2790 / 1748 | 8.5 / 6.0 / 4.8 | 7.6 / 5.3 / 4.3 | - |
| hold_pitch | p95 | 654 / 900 / 300 | 2154 | 2207 | 2125 | 2.69 | -1.05 | 1.56 | no | 1896 / 2207 / 1746 | 8.8 / 7.6 / 4.8 | 7.9 / 6.7 / 4.3 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.33 | -2.33 | 2.35 | 2.35 |
| counter_rotate | p95 | 996 / 1500 / 300 | 996 / 1500 / 300 | 3096 | -1.29 | -2.47 | 2.33 | 2.33 |
| first_harmonic median | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.33 | -2.33 | 2.35 | 2.35 |
| first_harmonic median | p95 | 996 / 1500 / 600 | 996 / 1500 / 600 | 3696 | -1.31 | -2.40 | 2.34 | 2.34 |
| hold_pitch | max | 597 / 800 / 600 | 597 / 800 / 600 | 2597 | -0.79 | -2.17 | 1.57 | 1.57 |
| hold_pitch | p95 | 483 / 600 / 300 | 483 / 600 / 600 | 2283 | 1.73 | -2.04 | 1.42 | 1.42 |

### Shape at the design preload (first_harmonic median|p95: back 996, front 1500, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | 8.86 | side lean 15 | L4/5 | 1.74 | 4.22 | 2.97 | 17 of 18 | 61.8 | 1350 | 1041 | 0 |
| forward/back unloaded | 2.23 | hang lean 60 | L4/5 | 0.29 | 5.32 | 2.97 | 3 of 18 | 3.3 | 48 | 77 | 0 |
| side loaded | -3.45 | hang side -36.3 at 0.5 of range | T11/12 | 1.41 | 5.61 | 1.50 | 6 of 6 | 44.8 | 0 | 0 | 949 |
| side unloaded | 1.08 | unloaded side at 0.5 | L4/5 | 0.30 | 1.12 | 1.50 | 0 of 1 | 4.3 | 0 | 0 | 90 |

Drive: back travel 59.7 mm, front 34.0 mm, pulley front/back 0.570, radii 88 / 50 mm, shaft stroke 28.8 / -10.2 deg, largest shaft torque 167 N m (standing 12), unloaded full-bend back tension 809 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -0.36 to -0.02 mm (lever part 0.000 to 0.000, second-order part -0.36 to -0.02).

### Discs (least-squash infeasible; least-closure-squeeze with the static window dropped, bonded-formula faces; share error 25 %, closure squeeze 2030 N)

| Level | Hardness | Scale | t mm | Area mm2 | k axial N/mm | k bend N m/deg | Closure N | Closed standing | Closed lowest | Static strain | limit | Edge strain gov | limit | Stress standing MPa | Stress peak MPa | t for closed and static, mm | Opens in solved holds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 0.8 | 5.9 | 238 | 3208 | 2.15 | 1136 | yes | yes | 0.195 | 0.10 | 0.258 | 0.20 | 15.5 | 15.5 | 3.8 | 0 |
| T10/11 | 95A | 0.8 | 6.5 | 238 | 2835 | 1.82 | 1082 | yes | yes | 0.201 | 0.10 | 0.261 | 0.20 | 15.5 | 15.6 | 4.0 | 0 |
| T11/12 | 95A | 0.8 | 6.9 | 255 | 2860 | 1.90 | 1307 | yes | yes | 0.187 | 0.10 | 0.249 | 0.20 | 14.5 | 14.5 | 4.8 | 0 |
| T12/L1 | 95A | 0.8 | 7.5 | 272 | 2791 | 1.80 | 1285 | yes | yes | 0.177 | 0.10 | 0.239 | 0.20 | 13.6 | 13.6 | 4.8 | 0 |
| L1/2 | 90A | 0.8 | 6.7 | 242 | 1424 | 0.93 | 1545 | yes | yes | 0.387 | 0.10 | 0.555 | 0.20 | 15.3 | 15.3 | 11.4 | 0 |
| L2/3 | 90A | 0.8 | 12.3 | 336 | 1019 | 0.73 | 1755 | yes | yes | 0.295 | 0.10 | 0.436 | 0.20 | 11.0 | 11.0 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 831 | 0.70 | 2030 | yes | yes | 0.269 | 0.15 | 0.419 | 0.35 | 7.8 | 7.9 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 833 | 0.50 | 1923 | yes | yes | 0.306 | 0.10 | 0.466 | 0.20 | 11.2 | 11.2 | 23.5 | 0 |
| L5/S1 | 80A | 0.6 | 11.2 | 409 | 1105 | 0.73 | 1933 | yes | yes | 0.299 | 0.15 | 0.459 | 0.35 | 9.0 | 9.0 | 12.1 | 0 |

| Front pre | Side pre | Nod without sleeve | Nod with sleeve | Squash change without, mm | with, mm |
|---|---|---|---|---|---|
| 1000 | 600 | -0.99 | -1.03 | 0.207 | 0.173 |
| 1500 | 600 | -1.31 | -1.31 | 0.027 | 0.026 |
| 2000 | 600 | -1.34 | -1.34 | 0.026 | 0.024 |

## D round 1 layout, free-slip faces, least closure squeeze

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 165 | 165 | 29.99 | 22.51 | 33.41 | 33.03 | -3.04 | 19.29 | 18.54 | 22.32 | 8.08 |
| 500 | 0 | 460 | 960 | 20.15 | 17.84 | 24.70 | 24.19 | -4.04 | 13.93 | 13.25 | 13.99 | 1.03 |
| 1000 | 0 | 756 | 1756 | 10.29 | 9.18 | 15.96 | 15.34 | -5.05 | 8.95 | 8.33 | 2.78 | 1.06 |
| 1500 | 0 | 1052 | 2552 | 1.13 | -0.52 | 7.19 | 6.48 | -5.35 | 4.09 | 3.47 | 1.45 | 1.09 |
| 2000 | 0 | 1348 | 3348 | -2.83 | -3.50 | 1.01 | 2.22 | -5.05 | 3.73 | 3.22 | 1.47 | 1.12 |
| 3000 | 0 | 1939 | 4939 | -2.39 | -2.41 | 1.01 | 1.58 | -3.97 | 3.11 | 2.92 | 1.52 | 1.17 |
| 4000 | 0 | 2530 | 6530 | -2.53 | -1.81 | 1.01 | 1.60 | -4.13 | 3.24 | 3.22 | 1.59 | 1.22 |
| 0 | 600 | 165 | 1365 | 17.76 | 16.16 | 20.45 | 20.27 | -2.51 | 10.87 | 10.32 | 7.62 | 1.79 |
| 500 | 600 | 460 | 2160 | 7.61 | 6.13 | 11.70 | 11.14 | -3.53 | 5.09 | 4.37 | 0.38 | 1.83 |
| 1000 | 600 | 756 | 2956 | -2.24 | -3.25 | 2.91 | 2.29 | -4.52 | 3.30 | 2.62 | 0.41 | 1.86 |
| 1500 | 600 | 1052 | 3752 | -2.05 | -3.06 | 1.13 | 1.75 | -3.81 | 2.96 | 2.33 | 0.43 | 1.89 |
| 2000 | 600 | 1348 | 4548 | -2.04 | -2.79 | 0.98 | 1.51 | -3.55 | 2.82 | 2.33 | 0.46 | 1.92 |
| 3000 | 600 | 1939 | 6139 | -2.56 | -1.81 | 0.98 | 1.52 | -4.08 | 3.22 | 3.03 | 0.51 | 1.97 |
| 4000 | 600 | 2530 | 7730 | -2.44 | -1.94 | 0.98 | 1.51 | -3.95 | 3.31 | 3.31 | 0.59 | 2.02 |
| 0 | 1200 | 165 | 2565 | 5.35 | 3.66 | 7.42 | 7.26 | -1.92 | 2.77 | 2.19 | -0.22 | 1.85 |
| 500 | 1200 | 460 | 3360 | -0.99 | -2.31 | 2.04 | 2.21 | -3.20 | 2.91 | 2.15 | -0.20 | 1.88 |
| 1000 | 1200 | 756 | 4156 | -2.16 | -2.78 | 1.59 | 1.89 | -4.05 | 3.12 | 2.38 | -0.18 | 1.90 |
| 1500 | 1200 | 1052 | 4952 | -2.07 | -2.83 | 1.13 | 1.69 | -3.76 | 3.08 | 2.42 | -0.15 | 1.93 |
| 2000 | 1200 | 1348 | 5748 | -2.03 | -2.62 | 0.98 | 1.46 | -3.49 | 2.95 | 2.51 | -0.13 | 1.95 |
| 3000 | 1200 | 1939 | 7339 | -2.64 | -1.83 | 0.98 | 1.52 | -4.16 | 3.34 | 3.20 | -0.06 | 2.00 |
| 4000 | 1200 | 2530 | 8930 | -2.69 | -2.05 | 0.98 | 1.52 | -4.20 | 3.33 | 3.33 | 0.02 | 2.07 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1525 / 2300 / 600 | 5025 | 5113 | 5016 | -1.99 | -2.41 | 2.83 | no | 3357 / 3515 / 1766 | 5.0 / 4.7 / 4.7 | 4.4 / 4.2 / 4.2 | - |
| counter_rotate | p95 | 1229 / 1800 / 600 | 4229 | 4311 | 4218 | -2.01 | -2.96 | 2.86 | no | 3082 / 2883 / 1761 | 5.4 / 5.8 / 4.7 | 4.8 / 5.2 / 4.2 | - |
| first_harmonic median | max | 1525 / 2300 / 600 | 5025 | 5113 | 5016 | -1.99 | -2.41 | 2.83 | no | 3357 / 3515 / 1766 | 5.0 / 4.7 / 4.7 | 4.4 / 4.2 / 4.2 | - |
| first_harmonic median | p95 | 1229 / 1800 / 600 | 4229 | 4311 | 4218 | -2.01 | -2.96 | 2.86 | no | 3082 / 2883 / 1761 | 5.4 / 5.8 / 4.7 | 4.8 / 5.2 / 4.2 | - |
| hold_pitch | max | 815 / 1100 / 600 | 3115 | 3235 | 3102 | -2.37 | -3.19 | 3.25 | no | 2690 / 3235 / 1755 | 6.2 / 5.2 / 4.8 | 5.5 / 4.6 / 4.2 | - |
| hold_pitch | p95 | 697 / 900 / 600 | 2797 | 2883 | 2783 | -0.39 | -2.13 | 3.35 | no | 2576 / 2542 / 1754 | 6.5 / 6.6 / 4.8 | 5.8 / 5.9 / 4.2 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1525 / 2300 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |
| counter_rotate | p95 | 1229 / 1800 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |
| first_harmonic median | max | 1525 / 2300 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |
| first_harmonic median | p95 | 1229 / 1800 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |
| hold_pitch | max | 815 / 1100 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |
| hold_pitch | p95 | 697 / 900 / 600 | 1584 / 2400 / 600 | 5184 | -2.02 | -2.28 | 2.81 | 2.81 |

### Shape at the design preload (counter_rotate|p95: back 1229, front 1800, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | 8.33 | hang lean 30 | L4/5 | 2.00 | 17.14 | 1.19 | 18 of 18 | 66.3 | 1263 | 1447 | 0 |
| forward/back unloaded | -11.23 | hang lean 60 | L5/S1 | 1.91 | 16.74 | 2.38 | 18 of 18 | 32.5 | 682 | 710 | 0 |
| side loaded | -3.45 | reach side -36.3 at 0.5 of range | T11/12 | 1.51 | 5.94 | 1.50 | 6 of 6 | 44.5 | 0 | 0 | 942 |
| side unloaded | 1.16 | unloaded side at 0.5 | L4/5 | 0.31 | 1.14 | 1.50 | 0 of 1 | 7.1 | 0 | 0 | 156 |

Drive: back travel 51.6 mm, front 30.5 mm, pulley front/back 0.591, radii 85 / 50 mm, shaft stroke 23.0 / -12.0 deg, largest shaft torque 201 N m (standing 14), unloaded full-bend back tension 1332 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -1.08 to 0.10 mm (lever part -0.974 to 0.422, second-order part -0.37 to -0.04).

### Discs (least-closure-squeeze infeasible; least-closure-squeeze with the static window dropped, free-slip faces; share error 25 %, closure squeeze 1970 N)

| Level | Hardness | Scale | t mm | Area mm2 | k axial N/mm | k bend N m/deg | Closure N | Closed standing | Closed lowest | Static strain | limit | Edge strain gov | limit | Stress standing MPa | Stress peak MPa | t for closed and static, mm | Opens in solved holds |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 0.8 | 5.9 | 238 | 2789 | 1.99 | 1049 | yes | yes | 0.257 | 0.10 | 0.323 | 0.20 | 17.7 | 18.1 | 3.8 | 0 |
| T10/11 | 95A | 1.0 | 12.5 | 458 | 2529 | 2.43 | 1268 | yes | yes | 0.134 | 0.10 | 0.175 | 0.20 | 9.2 | 9.4 | 5.0 | 0 |
| T11/12 | 95A | 1.0 | 12.9 | 485 | 2593 | 2.58 | 1556 | yes | yes | 0.126 | 0.10 | 0.170 | 0.20 | 8.7 | 8.9 | 6.0 | 0 |
| T12/L1 | 95A | 0.8 | 7.5 | 272 | 2504 | 1.69 | 1208 | yes | yes | 0.225 | 0.10 | 0.291 | 0.20 | 15.5 | 15.8 | 4.8 | 0 |
| L1/2 | 95A | 0.8 | 12.7 | 242 | 1315 | 0.90 | 1498 | yes | yes | 0.253 | 0.10 | 0.345 | 0.20 | 17.5 | 17.8 | 11.4 | 0 |
| L2/3 | 90A | 0.8 | 12.3 | 336 | 962 | 0.71 | 1699 | yes | yes | 0.357 | 0.10 | 0.505 | 0.20 | 12.6 | 12.8 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 788 | 0.68 | 1970 | yes | yes | 0.325 | 0.15 | 0.480 | 0.35 | 9.0 | 9.2 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 801 | 0.49 | 1880 | yes | yes | 0.364 | 0.10 | 0.530 | 0.20 | 12.8 | 13.1 | 23.5 | 0 |
| L5/S1 | 80A | 0.6 | 11.2 | 409 | 1009 | 0.70 | 1836 | yes | yes | 0.374 | 0.15 | 0.541 | 0.35 | 10.3 | 10.5 | 12.1 | 0 |

| Front pre | Side pre | Nod without sleeve | Nod with sleeve | Squash change without, mm | with, mm |
|---|---|---|---|---|---|
| 1000 | 600 | -2.24 | -2.08 | 0.814 | 0.522 |
| 1800 | 600 | -2.01 | -1.95 | 0.370 | 0.328 |
| 2000 | 600 | -2.04 | -1.98 | 0.329 | 0.290 |

## B matched

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 141 | 141 | -0.44 | -1.03 | 1.57 | 1.56 | -2.00 | 1.06 | 0.51 | 1.95 | 0.33 |
| 500 | 0 | 426 | 926 | -0.72 | -1.60 | 1.27 | 1.26 | -1.99 | 1.34 | 1.01 | 1.62 | 0.47 |
| 1000 | 0 | 711 | 1711 | -1.00 | -1.88 | 0.97 | 0.97 | -1.97 | 1.53 | 1.69 | 1.55 | 0.49 |
| 1500 | 0 | 996 | 2496 | -1.25 | -2.13 | 0.73 | 0.70 | -1.95 | 1.78 | 2.36 | 1.56 | 0.50 |
| 2000 | 0 | 1281 | 3281 | -1.25 | -2.13 | 0.73 | 0.70 | -1.95 | 1.86 | 2.45 | 1.57 | 0.51 |
| 3000 | 0 | 1851 | 4851 | -1.26 | -2.12 | 0.73 | 0.70 | -1.96 | 1.87 | 2.48 | 1.60 | 0.53 |
| 4000 | 0 | 2421 | 6421 | -1.27 | -2.12 | 0.73 | 0.70 | -1.97 | 1.89 | 2.52 | 1.63 | 0.54 |
| 0 | 600 | 141 | 1341 | -0.70 | -1.38 | 1.31 | 1.29 | -1.99 | 1.22 | 0.74 | 0.70 | 1.12 |
| 500 | 600 | 426 | 2126 | -0.91 | -1.78 | 1.09 | 1.07 | -1.98 | 1.42 | 1.29 | 0.58 | 1.13 |
| 1000 | 600 | 711 | 2911 | -1.11 | -1.99 | 0.87 | 0.85 | -1.96 | 1.55 | 1.84 | 0.59 | 1.15 |
| 1500 | 600 | 996 | 3696 | -1.27 | -2.13 | 0.73 | 0.69 | -1.95 | 1.79 | 2.39 | 0.61 | 1.16 |
| 2000 | 600 | 1281 | 4481 | -1.27 | -2.13 | 0.73 | 0.69 | -1.96 | 1.87 | 2.47 | 0.62 | 1.17 |
| 3000 | 600 | 1851 | 6051 | -1.28 | -2.12 | 0.73 | 0.69 | -1.97 | 1.88 | 2.51 | 0.64 | 1.18 |
| 4000 | 600 | 2421 | 7621 | -1.29 | -2.12 | 0.73 | 0.69 | -1.98 | 1.90 | 2.55 | 0.67 | 1.20 |
| 0 | 1200 | 141 | 2541 | -0.71 | -1.37 | 1.31 | 1.29 | -2.00 | 1.22 | 0.76 | 0.03 | 1.14 |
| 500 | 1200 | 426 | 3326 | -0.91 | -1.78 | 1.09 | 1.07 | -1.98 | 1.43 | 1.31 | 0.04 | 1.15 |
| 1000 | 1200 | 711 | 4111 | -1.12 | -1.98 | 0.87 | 0.85 | -1.97 | 1.55 | 1.86 | 0.05 | 1.16 |
| 1500 | 1200 | 996 | 4896 | -1.27 | -2.13 | 0.73 | 0.69 | -1.96 | 1.80 | 2.41 | 0.06 | 1.17 |
| 2000 | 1200 | 1281 | 5681 | -1.28 | -2.12 | 0.73 | 0.69 | -1.97 | 1.88 | 2.50 | 0.07 | 1.18 |
| 3000 | 1200 | 1851 | 7251 | -1.29 | -2.12 | 0.73 | 0.69 | -1.98 | 1.90 | 2.54 | 0.09 | 1.20 |
| 4000 | 1200 | 2421 | 8821 | -1.30 | -2.10 | 0.73 | 0.69 | -1.99 | 1.92 | 2.59 | 0.12 | 1.22 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1338 / 2100 / 600 | 4638 | 4705 | 3892 | -1.27 | -2.13 | 1.87 | no | 2566 / 3009 / 1710 | 6.5 / 5.5 / 4.9 | 5.8 / 4.9 / 4.4 | - |
| counter_rotate | p95 | 1053 / 1600 / 300 | 3253 | 3565 | 2506 | -1.26 | -2.13 | 1.86 | no | 2081 / 2324 / 1704 | 8.0 / 7.2 / 4.9 | 7.2 / 6.4 / 4.4 | - |
| first_harmonic median | max | 1338 / 2100 / 600 | 4638 | 4705 | 3892 | -1.27 | -2.13 | 1.87 | no | 2566 / 3009 / 1710 | 6.5 / 5.5 / 4.9 | 5.8 / 4.9 / 4.4 | - |
| first_harmonic median | p95 | 1053 / 1600 / 600 | 3853 | 3920 | 3106 | -1.27 | -2.13 | 1.86 | no | 2082 / 2324 / 1706 | 8.0 / 7.2 / 4.9 | 7.2 / 6.4 / 4.4 | - |
| hold_pitch | max | 654 / 900 / 600 | 2754 | 3510 | 2006 | -1.07 | -1.95 | 1.54 | no | 1942 / 2890 / 1700 | 8.6 / 5.8 / 4.9 | 7.7 / 5.2 / 4.4 | - |
| hold_pitch | p95 | 540 / 700 / 300 | 1840 | 2414 | 1092 | -0.97 | -1.84 | 1.50 | no | 1800 / 2270 / 1697 | 9.3 / 7.3 / 4.9 | 8.3 / 6.6 / 4.4 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1338 / 2100 / 600 | 1338 / 2100 / 600 | 4638 | -1.27 | -2.13 | 1.87 | 1.87 |
| counter_rotate | p95 | 1053 / 1600 / 300 | 1053 / 1600 / 300 | 3253 | -1.26 | -2.13 | 1.86 | 1.86 |
| first_harmonic median | max | 1338 / 2100 / 600 | 1338 / 2100 / 600 | 4638 | -1.27 | -2.13 | 1.87 | 1.87 |
| first_harmonic median | p95 | 1053 / 1600 / 600 | 1053 / 1600 / 600 | 3853 | -1.27 | -2.13 | 1.86 | 1.86 |
| hold_pitch | max | 654 / 900 / 600 | 654 / 900 / 600 | 2754 | -1.07 | -1.95 | 1.54 | 1.54 |
| hold_pitch | p95 | 540 / 700 / 300 | 540 / 700 / 300 | 1840 | -0.97 | -1.84 | 1.50 | 1.50 |

### Shape at the design preload (first_harmonic median|p95: back 1053, front 1600, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | 6.37 | hang lean 45 | L4/5 | 1.08 | 3.55 | 2.97 | 14 of 18 | 62.3 | 1360 | 1035 | 0 |
| forward/back unloaded | 0.47 | hang lean 75 | L4/5 | 0.04 | 3.41 | 2.97 | 0 of 18 | 1.5 | 36 | 18 | 0 |
| side loaded | -3.45 | hang side -36.3 at 0.5 of range | T11/12 | 1.25 | 5.66 | 1.50 | 6 of 6 | 42.6 | 0 | 0 | 917 |
| side unloaded | 0.14 | unloaded side at 0.5 | L2/3 | 0.05 | 1.70 | 1.50 | 0 of 1 | 0.7 | 0 | 0 | 26 |

Drive: back travel 59.8 mm, front 34.1 mm, pulley front/back 0.570, radii 88 / 50 mm, shaft stroke 29.0 / -10.0 deg, largest shaft torque 158 N m (standing 12), unloaded full-bend back tension 565 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -0.36 to -0.00 mm (lever part 0.000 to 0.000, second-order part -0.36 to -0.00).

### Pivot friction against the ring (B)

| Level | Ring k fwd N m/deg | Ring moment full fwd | Friction standing | Stick band fwd deg | back | side | Friction / ring, fwd | back | side | Friction peak | Friction / ring at peak, fwd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 4.89 | 9.69 | 2.77 | 0.57 | 0.66 | 0.69 | 0.29 | 0.50 | 0.43 | 2.82 | 0.29 |
| T10/11 | 4.50 | 9.72 | 2.77 | 0.62 | 0.72 | 0.77 | 0.28 | 0.50 | 0.43 | 2.82 | 0.29 |
| T11/12 | 4.40 | 10.03 | 2.77 | 0.63 | 0.74 | 0.97 | 0.28 | 0.48 | 0.42 | 2.82 | 0.28 |
| T12/L1 | 4.52 | 11.39 | 2.77 | 0.61 | 0.72 | 0.90 | 0.24 | 0.43 | 0.41 | 2.82 | 0.25 |
| L1/2 | 2.11 | 12.82 | 2.77 | 1.32 | 1.45 | 2.22 | 0.22 | 0.38 | 0.43 | 2.82 | 0.22 |
| L2/3 | 1.58 | 13.95 | 2.77 | 1.76 | 0.93 | 2.19 | 0.20 | 0.35 | 0.38 | 2.82 | 0.20 |
| L3/4 | 1.25 | 14.05 | 2.77 | 2.22 | 0.33 | 1.99 | 0.20 | 0.35 | 0.35 | 2.82 | 0.20 |
| L4/5 | 1.15 | 14.64 | 2.77 | 2.42 | 0.65 | 1.27 | 0.19 | 0.33 | 0.29 | 2.82 | 0.19 |
| L5/S1 | 1.51 | 13.92 | 2.77 | 1.83 | 1.78 | 0.72 | 0.20 | 0.35 | 0.28 | 2.82 | 0.20 |

Unloaded share error (tension to reach each level's range, largest departure from the mean): separate: forward 0 %, back 0 %, side 0 %; one ring: forward 0 %, back 83 %, side 50 %.

## B round 1 layout

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 165 | 165 | 0.73 | 0.71 | 2.14 | 2.17 | -1.44 | 2.48 | 2.01 | 1.94 | 0.34 |
| 500 | 0 | 460 | 960 | -0.31 | -0.81 | 1.78 | 1.85 | -2.16 | 1.77 | 1.46 | 1.60 | 0.47 |
| 1000 | 0 | 756 | 1756 | -1.21 | -1.63 | 1.42 | 1.61 | -2.81 | 1.88 | 1.58 | 1.55 | 0.49 |
| 1500 | 0 | 1052 | 2552 | -1.15 | -1.64 | 1.06 | 1.56 | -2.71 | 1.83 | 1.67 | 1.56 | 0.50 |
| 2000 | 0 | 1348 | 3348 | -1.04 | -1.71 | 0.98 | 1.46 | -2.50 | 1.72 | 1.56 | 1.57 | 0.51 |
| 3000 | 0 | 1939 | 4939 | -0.90 | -1.83 | 0.98 | 1.27 | -2.17 | 1.50 | 1.34 | 1.60 | 0.53 |
| 4000 | 0 | 2530 | 6530 | -1.19 | -1.53 | 0.98 | 1.32 | -2.51 | 1.75 | 1.58 | 1.63 | 0.54 |
| 0 | 600 | 165 | 1365 | 0.38 | 0.31 | 1.79 | 1.82 | -1.44 | 2.02 | 1.53 | 0.69 | 1.12 |
| 500 | 600 | 460 | 2160 | -0.59 | -1.11 | 1.52 | 1.60 | -2.19 | 1.68 | 1.35 | 0.58 | 1.13 |
| 1000 | 600 | 756 | 2956 | -1.09 | -1.46 | 1.26 | 1.52 | -2.61 | 1.78 | 1.47 | 0.59 | 1.15 |
| 1500 | 600 | 1052 | 3752 | -1.02 | -1.52 | 0.99 | 1.46 | -2.48 | 1.71 | 1.55 | 0.61 | 1.16 |
| 2000 | 600 | 1348 | 4548 | -0.92 | -1.66 | 0.97 | 1.37 | -2.29 | 1.62 | 1.46 | 0.62 | 1.17 |
| 3000 | 600 | 1939 | 6139 | -0.88 | -1.75 | 0.97 | 1.22 | -2.10 | 1.53 | 1.36 | 0.64 | 1.18 |
| 4000 | 600 | 2530 | 7730 | -1.22 | -1.54 | 0.97 | 1.31 | -2.52 | 1.79 | 1.63 | 0.67 | 1.21 |
| 0 | 1200 | 165 | 2565 | 0.40 | 0.25 | 1.79 | 1.88 | -1.48 | 1.97 | 1.52 | 0.03 | 1.14 |
| 500 | 1200 | 460 | 3360 | -0.65 | -1.15 | 1.52 | 1.60 | -2.25 | 1.72 | 1.38 | 0.04 | 1.15 |
| 1000 | 1200 | 756 | 4156 | -1.14 | -1.50 | 1.26 | 1.53 | -2.67 | 1.84 | 1.52 | 0.05 | 1.16 |
| 1500 | 1200 | 1052 | 4952 | -1.05 | -1.55 | 0.99 | 1.46 | -2.51 | 1.76 | 1.59 | 0.06 | 1.17 |
| 2000 | 1200 | 1348 | 5748 | -0.95 | -1.71 | 0.97 | 1.36 | -2.31 | 1.66 | 1.50 | 0.07 | 1.18 |
| 3000 | 1200 | 1939 | 7339 | -0.94 | -1.74 | 0.97 | 1.23 | -2.17 | 1.60 | 1.43 | 0.09 | 1.20 |
| 4000 | 1200 | 2530 | 8930 | -1.27 | -1.60 | 0.97 | 1.31 | -2.59 | 1.87 | 1.70 | 0.12 | 1.22 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1643 / 2500 / 600 | 5343 | 6748 | 4975 | -0.88 | -1.81 | 1.50 | no | 3832 / 4061 / 1712 | 4.4 / 4.1 / 4.9 | 3.9 / 3.7 / 4.3 | - |
| counter_rotate | p95 | 1348 / 2000 / 300 | 3948 | 5448 | 3594 | -0.92 | -1.67 | 1.61 | no | 3439 / 3370 / 1708 | 4.9 / 5.0 / 4.9 | 4.3 / 4.4 / 4.4 | - |
| first_harmonic median | max | 1643 / 2500 / 600 | 5343 | 6748 | 4975 | -0.88 | -1.81 | 1.50 | no | 3832 / 4061 / 1712 | 4.4 / 4.1 / 4.9 | 3.9 / 3.7 / 4.3 | - |
| first_harmonic median | p95 | 1348 / 2000 / 600 | 4548 | 5811 | 4195 | -0.92 | -1.66 | 1.62 | no | 3544 / 3450 / 1709 | 4.7 / 4.8 / 4.9 | 4.2 / 4.3 / 4.4 | - |
| hold_pitch | max | 933 / 1300 / 600 | 3433 | 4662 | 2967 | -1.11 | -1.48 | 1.80 | no | 3016 / 3223 / 1704 | 5.5 / 5.2 / 4.9 | 4.9 / 4.6 / 4.4 | - |
| hold_pitch | p95 | 874 / 1200 / 300 | 2674 | 3777 | 2131 | -1.13 | -1.50 | 1.81 | no | 2755 / 2517 / 1701 | 6.1 / 6.6 / 4.9 | 5.4 / 5.9 / 4.4 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1643 / 2500 / 600 | 1821 / 2800 / 600 | 5821 | -0.86 | -1.79 | 1.48 | 1.48 |
| counter_rotate | p95 | 1348 / 2000 / 300 | 1821 / 2800 / 300 | 5221 | -0.85 | -1.81 | 1.46 | 1.46 |
| first_harmonic median | max | 1643 / 2500 / 600 | 1821 / 2800 / 600 | 5821 | -0.86 | -1.79 | 1.48 | 1.48 |
| first_harmonic median | p95 | 1348 / 2000 / 600 | 1821 / 2800 / 600 | 5821 | -0.86 | -1.79 | 1.48 | 1.48 |
| hold_pitch | max | 933 / 1300 / 600 | 1821 / 2800 / 600 | 5821 | -0.86 | -1.79 | 1.48 | 1.48 |
| hold_pitch | p95 | 874 / 1200 / 300 | 1821 / 2800 / 300 | 5221 | -0.85 | -1.81 | 1.46 | 1.46 |

### Shape at the design preload (first_harmonic median|p95: back 1348, front 2000, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | -6.64 | reach lean 15 | L5/S1 | 2.00 | 10.12 | 1.78 | 18 of 18 | 73.8 | 1353 | 1611 | 0 |
| forward/back unloaded | -7.77 | hang lean 30 | L5/S1 | 1.17 | 7.90 | 1.19 | 18 of 18 | 43.3 | 800 | 946 | 0 |
| side loaded | -3.45 | hang side -36.3 at 0.5 of range | T11/12 | 1.29 | 5.80 | 1.50 | 6 of 6 | 42.6 | 0 | 0 | 919 |
| side unloaded | 0.17 | unloaded side at 0.5 | L2/3 | 0.06 | 1.74 | 1.50 | 0 of 1 | 0.9 | 0 | 0 | 31 |

Drive: back travel 51.7 mm, front 30.6 mm, pulley front/back 0.591, radii 85 / 50 mm, shaft stroke 24.8 / -10.2 deg, largest shaft torque 193 N m (standing 14), unloaded full-bend back tension 1392 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -0.96 to -0.02 mm (lever part -0.891 to 0.326, second-order part -0.37 to -0.03).

### Pivot friction against the ring (B)

| Level | Ring k fwd N m/deg | Ring moment full fwd | Friction standing | Stick band fwd deg | back | side | Friction / ring, fwd | back | side | Friction peak | Friction / ring at peak, fwd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 4.89 | 9.69 | 3.27 | 0.67 | 0.68 | 0.82 | 0.34 | 0.52 | 0.51 | 4.18 | 0.43 |
| T10/11 | 4.50 | 9.72 | 3.27 | 0.73 | 0.76 | 0.91 | 0.34 | 0.53 | 0.50 | 4.18 | 0.43 |
| T11/12 | 4.18 | 9.54 | 3.27 | 0.78 | 0.78 | 1.14 | 0.34 | 0.52 | 0.50 | 4.18 | 0.44 |
| T12/L1 | 3.31 | 8.34 | 3.27 | 0.99 | 0.86 | 1.06 | 0.39 | 0.51 | 0.48 | 4.18 | 0.50 |
| L1/2 | 1.65 | 10.05 | 3.27 | 1.98 | 1.97 | 2.62 | 0.33 | 0.52 | 0.50 | 4.18 | 0.42 |
| L2/3 | 1.18 | 10.42 | 3.27 | 2.78 | 1.29 | 2.59 | 0.31 | 0.48 | 0.45 | 4.18 | 0.40 |
| L3/4 | 1.02 | 11.52 | 3.27 | 3.20 | 0.45 | 2.34 | 0.28 | 0.48 | 0.41 | 4.18 | 0.36 |
| L4/5 | 1.00 | 12.70 | 3.27 | 3.29 | 0.87 | 1.50 | 0.26 | 0.44 | 0.35 | 4.18 | 0.33 |
| L5/S1 | 1.51 | 13.92 | 3.27 | 2.16 | 2.46 | 0.85 | 0.23 | 0.48 | 0.33 | 4.18 | 0.30 |

Unloaded share error (tension to reach each level's range, largest departure from the mean): separate: forward 0 %, back 0 %, side 0 %; one ring: forward 0 %, back 82 %, side 42 %.

## K crown (round 1 K2b, insert 2 mm forward)

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 156 | 156 | 4.61 | 7.47 | 2.00 | 2.14 | 2.47 | 3.16 | 3.12 | 1.31 | 0.82 |
| 500 | 0 | 413 | 913 | -0.61 | 5.54 | 1.66 | 1.91 | -2.52 | 1.74 | 1.03 | 1.41 | 0.45 |
| 1000 | 0 | 669 | 1669 | -0.98 | 4.11 | 1.33 | 1.55 | -2.54 | 1.54 | 1.14 | 1.56 | 0.14 |
| 1500 | 0 | 925 | 2425 | -0.82 | 3.02 | 1.00 | 1.47 | -2.29 | 1.35 | 1.09 | 1.70 | 0.13 |
| 2000 | 0 | 1181 | 3181 | -0.69 | 2.02 | 0.96 | 1.42 | -2.11 | 1.19 | 1.00 | 1.85 | 0.32 |
| 3000 | 0 | 1694 | 4694 | -0.45 | 0.09 | 0.96 | 1.32 | -1.77 | 0.90 | 0.79 | 2.03 | 0.54 |
| 4000 | 0 | 2206 | 6206 | -0.27 | -0.22 | 0.96 | 1.25 | -1.52 | 0.67 | 0.59 | 2.12 | 0.66 |
| 0 | 600 | 156 | 1356 | 0.27 | 7.80 | 1.64 | 1.85 | -1.58 | 2.05 | 1.41 | 0.43 | 0.80 |
| 500 | 600 | 413 | 2113 | -0.34 | 6.10 | 1.40 | 1.61 | -1.95 | 1.33 | 1.02 | 0.57 | 0.56 |
| 1000 | 600 | 669 | 2869 | -0.53 | 4.87 | 1.16 | 1.45 | -1.98 | 1.06 | 0.84 | 0.71 | 0.36 |
| 1500 | 600 | 925 | 3625 | -0.48 | 3.78 | 0.95 | 1.40 | -1.88 | 0.97 | 0.80 | 0.86 | 0.21 |
| 2000 | 600 | 1181 | 4381 | -0.40 | 2.75 | 0.95 | 1.35 | -1.75 | 0.87 | 0.74 | 0.98 | 0.11 |
| 3000 | 600 | 1694 | 5894 | -0.25 | 0.77 | 0.95 | 1.26 | -1.51 | 0.68 | 0.59 | 1.12 | 0.04 |
| 4000 | 600 | 2206 | 7406 | -0.11 | -0.06 | 0.95 | 1.20 | -1.31 | 0.48 | 0.43 | 1.21 | 0.12 |
| 0 | 1200 | 156 | 2556 | 0.42 | 7.94 | 1.63 | 1.81 | -1.40 | 2.10 | 1.81 | 0.29 | 0.43 |
| 500 | 1200 | 413 | 3313 | -0.10 | 6.61 | 1.40 | 1.56 | -1.66 | 1.52 | 1.33 | 0.40 | 0.27 |
| 1000 | 1200 | 669 | 4069 | -0.33 | 5.45 | 1.16 | 1.40 | -1.73 | 0.97 | 0.82 | 0.51 | 0.15 |
| 1500 | 1200 | 925 | 4825 | -0.28 | 4.38 | 0.95 | 1.35 | -1.63 | 0.74 | 0.62 | 0.59 | 0.06 |
| 2000 | 1200 | 1181 | 5581 | -0.23 | 3.34 | 0.95 | 1.31 | -1.53 | 0.68 | 0.59 | 0.66 | 0.01 |
| 3000 | 1200 | 1694 | 7094 | -0.12 | 1.34 | 0.95 | 1.24 | -1.36 | 0.51 | 0.45 | 0.76 | 0.11 |
| 4000 | 1200 | 2206 | 8606 | 0.01 | 0.07 | 0.94 | 1.18 | -1.17 | 0.35 | 0.31 | 0.82 | 0.17 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1489 / 2600 / 300 | 4689 | 10804 | 4071 | -0.40 | 1.23 | 0.85 | yes | 4578 / 5871 / 4630 | 3.6 / 2.8 / 1.8 | 3.3 / 2.5 / 1.6 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |
| counter_rotate | p95 | 1233 / 2100 / 300 | 3933 | 10394 | 3389 | -0.51 | 2.21 | 0.97 | yes | 4197 / 5439 / 4497 | 4.0 / 3.1 / 1.9 | 3.5 / 2.7 / 1.7 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |
| first_harmonic median | max | 1540 / 2700 / 600 | 5440 | 11680 | 4787 | -0.29 | 1.36 | 0.74 | yes | 4826 / 6153 / 4916 | 3.5 / 2.7 / 1.7 | 3.1 / 2.4 / 1.5 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |
| first_harmonic median | p95 | 1284 / 2200 / 600 | 4684 | 11272 | 4100 | -0.37 | 2.35 | 0.83 | yes | 4446 / 5722 / 4783 | 3.8 / 2.9 / 1.7 | 3.4 / 2.6 / 1.6 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |
| hold_pitch | max | 1233 / 2100 / 300 | 3933 | 10394 | 3389 | -0.51 | 2.21 | 0.97 | yes | 4197 / 5439 / 4497 | 4.0 / 3.1 / 1.9 | 3.5 / 2.7 / 1.7 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |
| hold_pitch | p95 | 1233 / 2100 / 300 | 3933 | 10394 | 3389 | -0.51 | 2.21 | 0.97 | yes | 4197 / 5439 / 4497 | 4.0 / 3.1 / 1.9 | 3.5 / 2.7 / 1.7 | back: 3 x 4 mm; front: 3 x 4 mm; left: 3 x 4 mm |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1489 / 2600 / 300 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |
| counter_rotate | p95 | 1233 / 2100 / 300 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |
| first_harmonic median | max | 1540 / 2700 / 600 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |
| first_harmonic median | p95 | 1284 / 2200 / 600 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |
| hold_pitch | max | 771 / 1200 / 300 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |
| hold_pitch | p95 | 669 / 1000 / 300 | 2206 / 4000 / 1200 | 8606 | 0.01 | 0.07 | 0.35 | 0.35 |

### Shape at the design preload (first_harmonic median|p95: back 1284, front 2200, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | -3.48 | reach lean 0 | L5/S1 | 0.55 | 3.22 | 0.00 | 0 of 18 | 103.8 | 1167 | 2487 | 0 |
| forward/back unloaded | -2.80 | hang lean 0 | L5/S1 | 0.52 | 2.75 | 0.00 | 3 of 18 | 77.2 | 945 | 1849 | 0 |
| side loaded | 1.19 | side side -36.3 at 0.5 of range | L3/4 | 0.29 | 2.48 | 1.50 | 0 of 6 | 42.6 | 0 | 0 | 944 |
| side unloaded | 0.05 | unloaded side at 0.5 | L2/3 | 0.02 | 1.57 | 1.50 | 0 of 1 | 1.8 | 0 | 0 | 64 |

Drive: back travel 66.6 mm, front 25.6 mm, pulley front/back 0.384, radii 130 / 50 mm, shaft stroke 22.7 / -6.6 deg, largest shaft torque 317 N m (standing 57), unloaded full-bend back tension 0 N; side travel 14.4 mm each way. Pair mismatch with the stepped pulley over the loaded holds -1.01 to 2.72 mm (lever part -5.157 to 1.787, second-order part 0.08 to 5.16).

### Crown pair mismatch and the rigid loop (K)

| Quantity | Value |
|---|---|
| Stepped pulley front/back | 0.384 |
| Stepped pulley mismatch, even motion and holds, mm | -1.29 to 2.72 |
| Profiled pulley (fitted to even motion), holds, mm | -0.22 to 0.52 |
| Least take-up of any monotone profile, mm | 0.50 |
| Front pair stiffness, N/mm | 3476 |
| Tension swing, stepped / profiled / best profile, N | 13952 / 2569 / 1725 |
| Solved front tension over the holds (rigid loop, design preload), N | 0 to 5722 |
| Sprung take-up: dead band deg / stiffness inside N m/deg / rigid N m/deg | 2.05 / 11.94 / 25.9 |

(b + c th) / (f - c th) = b / f for all th requires c th (b + f) = 0, i.e. c = R - gap/4 = 0: a crown of radius gap/4 (3 mm here) whose rolling stiffness N (R - gap/4) is zero, so the level has no restoring moment and the stiffness-share rule R = c x lever / range (C12) cannot hold; with the dispatch's sign (b - R th, f + R th) the same algebra gives the same result. No crown layout keeps the pair ratio fixed.

