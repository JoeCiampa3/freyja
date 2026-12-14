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
| L2/3 | 90A | 0.8 | 12.3 | 336 | 962 | 0.71 | 1699 | yes | yes | 0.312 | 0.10 | 0.454 | 0.25 | 11.0 | 11.0 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 788 | 0.68 | 1970 | yes | yes | 0.284 | 0.15 | 0.434 | 0.35 | 7.8 | 7.9 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 801 | 0.49 | 1880 | yes | yes | 0.318 | 0.10 | 0.478 | 0.25 | 11.2 | 11.2 | 23.5 | 0 |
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
| L1/2 | 90A | 0.8 | 6.7 | 242 | 1424 | 0.93 | 1545 | yes | yes | 0.387 | 0.10 | 0.555 | 0.25 | 15.3 | 15.3 | 11.4 | 0 |
| L2/3 | 90A | 0.8 | 12.3 | 336 | 1019 | 0.73 | 1755 | yes | yes | 0.295 | 0.10 | 0.436 | 0.25 | 11.0 | 11.0 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 831 | 0.70 | 2030 | yes | yes | 0.269 | 0.15 | 0.419 | 0.35 | 7.8 | 7.9 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 833 | 0.50 | 1923 | yes | yes | 0.306 | 0.10 | 0.466 | 0.25 | 11.2 | 11.2 | 23.5 | 0 |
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
| L2/3 | 90A | 0.8 | 12.3 | 336 | 962 | 0.71 | 1699 | yes | yes | 0.357 | 0.10 | 0.505 | 0.25 | 12.6 | 12.8 | 17.7 | 0 |
| L3/4 | 80A | 0.8 | 16.5 | 471 | 788 | 0.68 | 1970 | yes | yes | 0.325 | 0.15 | 0.480 | 0.35 | 9.0 | 9.2 | 16.7 | 0 |
| L4/5 | 90A | 0.6 | 14.5 | 330 | 801 | 0.49 | 1880 | yes | yes | 0.364 | 0.10 | 0.530 | 0.25 | 12.8 | 13.1 | 23.5 | 0 |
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

### Pivot friction against the ring (B; FIRST-PASS PLACEHOLDER mu 0.08, ball radius 9 mm: superseded by the catalogue section)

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

### Pivot friction against the ring (B; FIRST-PASS PLACEHOLDER mu 0.08, ball radius 9 mm: superseded by the catalogue section)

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

## D_keyed matched, keyed faces, largest area

### Nod at the governing load versus preload (selected rows)

| Front pre | Side pre | Back pre | Standing squeeze | Nod gov upright (signed) | Nod gov mid-range | Frozen-share nod | of which path | of which shape | Nod walk p95 | Walk p95 from standing | Side nod gov | Side nod walk p95 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 141 | 141 | 15.43 | 14.86 | 19.85 | 18.46 | -3.03 | 17.97 | 17.20 | 19.38 | 6.32 |
| 500 | 0 | 426 | 926 | 10.08 | 7.83 | 13.91 | 12.81 | -2.73 | 12.32 | 11.53 | 10.99 | 0.58 |
| 1000 | 0 | 711 | 1711 | 4.66 | 1.89 | 7.96 | 7.06 | -2.39 | 4.05 | 3.25 | 2.36 | 0.59 |
| 1500 | 0 | 996 | 2496 | -0.44 | -2.76 | 1.99 | 1.55 | -1.99 | 2.12 | 2.95 | 1.35 | 0.61 |
| 2000 | 0 | 1281 | 3281 | -1.21 | -2.76 | 0.76 | 0.71 | -1.92 | 2.12 | 2.97 | 1.35 | 0.63 |
| 3000 | 0 | 1851 | 4851 | -1.23 | -2.71 | 0.76 | 0.71 | -1.94 | 2.14 | 3.03 | 1.36 | 0.66 |
| 4000 | 0 | 2421 | 6421 | -1.24 | -2.62 | 0.76 | 0.71 | -1.95 | 2.15 | 3.09 | 1.37 | 0.69 |
| 0 | 600 | 141 | 1341 | 7.36 | 4.93 | 10.92 | 9.92 | -2.56 | 8.28 | 7.48 | 5.72 | 1.29 |
| 500 | 600 | 426 | 2126 | 2.06 | -1.10 | 4.96 | 4.26 | -2.20 | 1.31 | 1.09 | 0.30 | 1.31 |
| 1000 | 600 | 711 | 2911 | -0.95 | -2.60 | 1.06 | 1.00 | -1.94 | 1.52 | 2.25 | 0.30 | 1.33 |
| 1500 | 600 | 996 | 3696 | -1.23 | -2.78 | 0.74 | 0.69 | -1.93 | 2.13 | 2.98 | 0.30 | 1.34 |
| 2000 | 600 | 1281 | 4481 | -1.24 | -2.74 | 0.74 | 0.69 | -1.93 | 2.13 | 3.01 | 0.30 | 1.36 |
| 3000 | 600 | 1851 | 6051 | -1.25 | -2.66 | 0.74 | 0.69 | -1.95 | 2.15 | 3.07 | 0.31 | 1.40 |
| 4000 | 600 | 2421 | 7621 | -1.27 | -2.56 | 0.74 | 0.69 | -1.97 | 2.17 | 3.14 | 0.32 | 1.44 |
| 0 | 1200 | 141 | 2541 | -0.25 | -1.75 | 1.96 | 1.75 | -2.00 | 0.97 | 0.56 | -0.29 | 1.32 |
| 500 | 1200 | 426 | 3326 | -0.60 | -2.21 | 1.44 | 1.37 | -1.98 | 1.32 | 1.43 | -0.29 | 1.34 |
| 1000 | 1200 | 711 | 4111 | -0.95 | -2.57 | 1.06 | 1.00 | -1.95 | 1.53 | 2.29 | -0.29 | 1.35 |
| 1500 | 1200 | 996 | 4896 | -1.24 | -2.72 | 0.74 | 0.69 | -1.94 | 2.14 | 3.03 | -0.29 | 1.37 |
| 2000 | 1200 | 1281 | 5681 | -1.25 | -2.68 | 0.74 | 0.69 | -1.94 | 2.14 | 3.06 | -0.28 | 1.39 |
| 3000 | 1200 | 1851 | 7251 | -1.27 | -2.58 | 0.74 | 0.69 | -1.96 | 2.16 | 3.12 | -0.28 | 1.43 |
| 4000 | 1200 | 2421 | 8821 | -1.29 | -2.48 | 0.74 | 0.69 | -1.99 | 2.18 | 3.20 | -0.28 | 1.47 |

### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)

| Mode | Bound | Preload back / front / side | Standing squeeze | Peak squeeze | Lowest squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Nod gates met | Peak T back / front / side | Factor on break | Factor x1.12 (D9) | Cable that passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 4324 | 4327 | 4289 | -1.24 | -2.75 | 2.13 | no | 2454 / 2897 / 1652 | 6.8 / 5.8 / 5.0 | 6.1 / 5.1 / 4.5 | - |
| counter_rotate | p95 | 996 / 1500 / 300 | 3096 | 3113 | 3061 | -1.23 | -2.78 | 2.12 | no | 2137 / 2297 / 1645 | 7.8 / 7.3 / 5.1 | 7.0 / 6.5 / 4.5 | - |
| first_harmonic median | max | 1224 / 1900 / 600 | 4324 | 4327 | 4289 | -1.24 | -2.75 | 2.13 | no | 2454 / 2897 / 1652 | 6.8 / 5.8 / 5.0 | 6.1 / 5.1 / 4.5 | - |
| first_harmonic median | p95 | 996 / 1500 / 600 | 3696 | 3699 | 3661 | -1.23 | -2.78 | 2.13 | no | 2139 / 2297 / 1648 | 7.8 / 7.3 / 5.1 | 7.0 / 6.5 / 4.5 | - |
| hold_pitch | max | 597 / 800 / 600 | 2597 | 2798 | 2562 | -0.81 | -2.44 | 1.51 | no | 1950 / 2798 / 1643 | 8.6 / 6.0 / 5.1 | 7.6 / 5.3 / 4.5 | - |
| hold_pitch | p95 | 540 / 700 / 300 | 1840 | 2149 | 1805 | 3.85 | 0.99 | 2.81 | no | 1826 / 2149 / 1639 | 9.1 / 7.8 / 5.1 | 8.2 / 6.9 / 4.5 | - |

| Mode | Bound | G2 alone: back / front / side | Best nod: back / front / side | its standing squeeze | nod gov upright | nod gov mid | nod walk p95 | largest nod / gate |
|---|---|---|---|---|---|---|---|---|
| counter_rotate | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.24 | -2.75 | 2.13 | 2.13 |
| counter_rotate | p95 | 996 / 1500 / 300 | 996 / 1500 / 300 | 3096 | -1.23 | -2.78 | 2.12 | 2.12 |
| first_harmonic median | max | 1224 / 1900 / 600 | 1224 / 1900 / 600 | 4324 | -1.24 | -2.75 | 2.13 | 2.13 |
| first_harmonic median | p95 | 996 / 1500 / 600 | 996 / 1500 / 600 | 3696 | -1.23 | -2.78 | 2.13 | 2.13 |
| hold_pitch | max | 597 / 800 / 600 | 597 / 800 / 600 | 2597 | -0.81 | -2.44 | 1.51 | 1.51 |
| hold_pitch | p95 | 540 / 700 / 300 | 540 / 700 / 600 | 2440 | 0.05 | -2.37 | 1.45 | 1.45 |

### Shape at the design preload (first_harmonic median|p95: back 996, front 1500, side 600)

| Test | Worst level error | Case | At | Largest jump (share) | Largest jump | Even-share jump | Cases with a level on a stop | Largest stop moment | Strap N | Spinous N | Side strap N |
|---|---|---|---|---|---|---|---|---|---|---|---|
| forward/back loaded | 7.66 | hang lean 15 | L5/S1 | 1.28 | 3.62 | 2.97 | 15 of 18 | 59.6 | 1300 | 1049 | 0 |
| forward/back unloaded | -0.55 | hang lean 75 | L2/3 | 0.23 | 2.44 | 2.97 | 3 of 18 | 5.5 | 63 | 128 | 0 |
| side loaded | 2.85 | hang side -36.3 at 0.5 of range | L3/4 | 0.73 | 3.60 | 1.50 | 6 of 6 | 44.4 | 0 | 0 | 896 |
| side unloaded | 0.99 | unloaded side at 0.5 | L5/S1 | 0.26 | 0.74 | 1.50 | 0 of 1 | 9.5 | 0 | 0 | 205 |

Drive: back travel 59.8 mm, front 34.1 mm, pulley front/back 0.570, radii 88 / 50 mm, shaft stroke 29.3 / -9.7 deg, largest shaft torque 161 N m (standing 12), unloaded full-bend back tension 744 N; side travel 14.0 mm each way. Pair mismatch with the stepped pulley over the loaded holds -0.36 to -0.01 mm (lever part 0.000 to 0.000, second-order part -0.36 to -0.01).

### Keyed discs at this variant's design preload (keyed FALLBACK: no option passes at some level; least largest strain ratio, share +/-25 %; share error 21 %)

| Level | Hardness | Scale | Pocket | t mm | Area mm2 | k axial N/mm | k fe N m/deg | k side N m/deg | Torsion N m/rad | Static strain | limit | Gov strain (0.16 Hz) | limit | Walk strain (0.32 Hz) | limit | Tensile edge | flag | Print MPa standing | peak |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 1.0 | 3 | 11.9 | 459 | 2936 | 2.83 | 3.17 | 108.2 | 0.106 | 0.10 | 0.144 | 0.20 | 0.145 | 0.10 | -0.065 | - | 8.0 | 8.1 |
| T10/11 | 95A | 1.0 | 3 | 12.5 | 458 | 2764 | 2.55 | 3.14 | 102.3 | 0.107 | 0.10 | 0.146 | 0.20 | 0.147 | 0.10 | -0.066 | - | 8.1 | 8.1 |
| T11/12 | 95A | 1.0 | 3 | 12.9 | 485 | 2839 | 2.72 | 3.32 | 108.5 | 0.101 | 0.10 | 0.147 | 0.20 | 0.143 | 0.10 | -0.054 | - | 7.6 | 7.6 |
| T12/L1 | 95A | 1.0 | 3 | 13.5 | 512 | 2861 | 2.67 | 3.67 | 112.4 | 0.096 | 0.10 | 0.140 | 0.20 | 0.127 | 0.10 | -0.051 | - | 7.2 | 7.2 |
| L1/2 | 95A | 1.0 | 6 | 18.7 | 465 | 1788 | 1.71 | 2.08 | 70.0 | 0.111 | 0.10 | 0.186 | 0.20 | 0.158 | 0.10 | -0.033 | - | 8.0 | 8.0 |
| L2/3 | 80A | 1.0 | 4 | 14.3 | 612 | 1309 | 1.33 | 1.92 | 56.7 | 0.197 | 0.15 | 0.350 | 0.35 | 0.244 | 0.20 | -0.041 | - | 6.0 | 6.0 |
| L3/4 | 80A | 0.9 | 6 | 18.5 | 637 | 1015 | 1.04 | 1.60 | 46.6 | 0.197 | 0.15 | 0.348 | 0.35 | 0.224 | 0.20 | -0.043 | - | 5.8 | 5.8 |
| L4/5 | 80A | 0.8 | 6 | 20.5 | 706 | 1011 | 0.99 | 1.93 | 48.5 | 0.178 | 0.15 | 0.330 | 0.35 | 0.207 | 0.20 | -0.024 | - | 5.2 | 5.2 |
| L5/S1 | 80A | 0.8 | 6 | 23.2 | 847 | 1072 | 1.19 | 2.35 | 58.4 | 0.149 | 0.15 | 0.253 | 0.35 | 0.253 | 0.20 | -0.043 | - | 4.4 | 4.4 |

# Second pass

Sourced constants (r2.sourced, all fetch-summary): 4 mm 7x19 316 breaking load 8.34 kN per cable (S3i; Hobson 9.10, galvanized 10.25); PETG long-term allowable (total strain 1 % at 10^4 h, Romeijn 2022 creep law) 2.56 MPa at 23 C (2.65 with the paper's Table 12 row), 1.96 MPa at 45 C; short-term gate across the layers 13.3 MPa (20.0 / 1.5).

## D_unbonded: whole option space at the G2-sized squeezes (standing 3696 N, lowest 3669 N, peak 3700 N)

Best option per level (least max of closure, static and edge ratios; <= 1 passes all three; share match not imposed). Every level passes: no.

| Level | Faces | Hardness | Scale | t mm | Area mm2 | Closure ratio | Static strain | limit | Edge strain | limit | Miss | t needed mm | t available mm | Miss free-slip | Miss bonded-formula |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | bonded-formula | 60D | 1.0 | 17.9 | 459 | 0.70 | 0.037 | 0.05 | 0.063 | 0.10 | 0.74 | 9.3 | 17.9 | 0.78 | 0.74 |
| T10/11 | bonded-formula | 60D | 1.0 | 18.5 | 458 | 0.72 | 0.037 | 0.05 | 0.065 | 0.10 | 0.75 | 9.9 | 18.5 | 0.78 | 0.75 |
| T11/12 | free-slip | 60D | 1.0 | 18.9 | 485 | 0.87 | 0.037 | 0.05 | 0.069 | 0.10 | 0.87 | 12.1 | 18.9 | 0.87 | 0.89 |
| T12/L1 | bonded-formula | 95A | 1.0 | 9.5 | 512 | 0.68 | 0.088 | 0.10 | 0.152 | 0.20 | 0.88 | 5.6 | 19.5 | 0.89 | 0.88 |
| L1/2 | bonded-formula | 95A | 1.0 | 14.7 | 465 | 0.88 | 0.108 | 0.10 | 0.205 | 0.20 | 1.08 | 13.9 | 18.7 | 1.15 | 1.08 |
| L2/3 | bonded-formula | 95A | 0.9 | 18.3 | 466 | 0.98 | 0.110 | 0.10 | 0.219 | 0.20 | 1.10 | 19.6 | 18.3 | 1.15 | 1.10 |
| L3/4 | free-slip | 80A | 1.0 | 18.5 | 823 | 1.04 | 0.163 | 0.15 | 0.332 | 0.35 | 1.08 | 21.0 | 18.5 | 1.08 | 1.10 |
| L4/5 | bonded-formula | 80A | 0.8 | 16.5 | 706 | 1.06 | 0.173 | 0.15 | 0.363 | 0.35 | 1.15 | 20.2 | 20.5 | 1.21 | 1.15 |
| L5/S1 | bonded-formula | 85A | 0.8 | 23.2 | 847 | 0.81 | 0.127 | 0.15 | 0.231 | 0.25 | 0.93 | 15.9 | 23.2 | 0.96 | 0.93 |

## D_keyed: disc selection on the matched layout (converged yes; options passing the pre-solve checks per level [0, 0, 0, 0, 0, 0, 2, 6, 0])

| Round | Standing squeeze | Peak squeeze | Set (hardness, scale, pocket) |
|---|---|---|---|
| 0 | 4010 | 4045 | 60D 1 1; 60D 1 1; 60D 1 1; 60D 1 1; 60D 1 5; 95A 1 3; 90A 1 3; 85A 1 6; 85A 1 5 |
| 1 | 3696 | 3715 | 60D 1 6; 60D 1 6; 60D 1 6; 60D 1 6; 95A 1 6; 80A 1 3; 85A 0.9 6; 80A 0.8 4; 80A 0.8 6 |
| 2 | 3696 | 3709 | 95A 1 3; 95A 1 3; 95A 1 3; 95A 1 3; 95A 1 6; 80A 1 4; 80A 0.9 6; 80A 0.8 6; 80A 0.8 6 |

Best keyed option per level with no share match (largest of static, governing and walking strain over its limit; walking tilt estimates from the last round):

| Level | Hardness | Scale | Pocket | Largest ratio | Static | Governing (0.16 Hz) | Walking (0.32 Hz) | Walk tilt fe / side deg |
|---|---|---|---|---|---|---|---|---|
| T9/10 | 60D | 1.0 | 6 | 1.27 | 0.74 | 0.64 | 1.27 | 1.98 / 1.60 |
| T10/11 | 60D | 1.0 | 6 | 1.29 | 0.75 | 0.65 | 1.29 | 2.16 / 1.80 |
| T11/12 | 60D | 1.0 | 6 | 1.28 | 0.70 | 0.67 | 1.28 | 2.28 / 2.06 |
| T12/L1 | 60D | 1.0 | 6 | 1.11 | 0.67 | 0.64 | 1.11 | 1.81 / 1.23 |
| L1/2 | 95A | 1.0 | 6 | 1.59 | 1.10 | 0.94 | 1.59 | 3.81 / 0.59 |
| L2/3 | 95A | 1.0 | 6 | 1.19 | 0.82 | 1.01 | 1.19 | 2.66 / 0.60 |
| L3/4 | 80A | 1.0 | 5 | 0.97 | 0.97 | 0.96 | 0.90 | 0.94 / 1.66 |
| L4/5 | 80A | 1.0 | 6 | 0.83 | 0.66 | 0.83 | 0.68 | 2.39 / 1.57 |
| L5/S1 | 80A | 1.0 | 6 | 1.08 | 0.56 | 0.61 | 1.08 | 9.20 / 2.25 |

## Lever taper family (sweep)

Uniform lever 41.5 mm; the windows share no value: largest violation 4.05 mm at the uniform end.

| Layout | T9/10 | T10/11 | T11/12 | T12/L1 | L1/2 | L2/3 | L3/4 | L4/5 | L5/S1 | Window violation mm |
|---|---|---|---|---|---|---|---|---|---|---|
| taper 0 | 41.5 | 41.5 | 41.5 | 41.5 | 41.5 | 41.5 | 41.5 | 41.5 | 41.5 | 4.05 |
| taper 0.25 | 39.2 | 39.3 | 39.5 | 40.7 | 41.8 | 42.8 | 42.9 | 43.4 | 42.8 | 2.84 |
| taper 0.5 | 36.9 | 37.0 | 37.5 | 39.8 | 42.1 | 44.0 | 44.2 | 45.2 | 44.0 | 1.62 |
| taper 0.75 | 34.6 | 34.7 | 35.5 | 38.9 | 42.4 | 45.3 | 45.5 | 47.0 | 45.2 | 0.41 |
| taper 1 | 32.3 | 32.4 | 33.4 | 38.0 | 42.7 | 46.5 | 46.8 | 48.8 | 46.4 | 0.00 |

### Sweep points (each at its own G2 sizing, p95 every mode)

| Point | Preload b / f / s | Standing squeeze | Peak squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Worst level error | Case | Largest jump | Unloaded full-bend T back / front | Peak T b / f / s | Factor x1.12 b / f / s | Print standing MPa | Print peak MPa | Window violation mm | Walk p95: levels on a stop | Walk p95: largest level swing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B|taper 0|T_full 300 | 1064 / 1600 / 600 | 3864 | 3932 | 0.95 | 0.81 | 0.55 | 8.50 | hang lean 30 L4/5 | 7.20 | 569 / 1511 | 2150 / 2330 / 1706 | 6.9 / 6.4 / 4.4 | 9.2 | 9.4 | 4.0 | 7 | 9.17 |
| B|taper 0|T_full 600 | 1121 / 1700 / 600 | 4021 | 4090 | 0.91 | 0.83 | 0.51 | 6.37 | hang lean 45 L4/5 | 4.85 | 412 / 1762 | 2135 / 2449 / 1539 | 7.0 / 6.1 / 4.8 | 9.6 | 9.8 | 4.0 | 5 | 7.09 |
| B|taper 0|T_full 1200 | 1178 / 1800 / 600 | 4178 | 4275 | 0.86 | 0.84 | 0.48 | 4.09 | reach lean 60 L4/5 | 3.83 | 46 / 2172 | 2152 / 2608 / 1237 | 6.9 / 5.7 / 6.0 | 10.0 | 10.2 | 4.0 | 3 | 4.83 |
| B|taper 0.25|T_full 300 | 1061 / 1600 / 600 | 3861 | 3935 | 0.32 | -0.14 | 0.28 | 8.50 | hang lean 30 L4/5 | 4.28 | 568 / 1509 | 2105 / 2328 / 1706 | 7.1 / 6.4 / 4.4 | 9.2 | 9.4 | 2.8 | 7 | 9.17 |
| B|taper 0.25|T_full 600 | 1118 / 1700 / 600 | 4018 | 4087 | 0.29 | -0.06 | 0.18 | 6.10 | side lean 45 L4/5 | 3.86 | 412 / 1760 | 2099 / 2455 / 1539 | 7.1 / 6.1 / 4.8 | 9.6 | 9.8 | 2.8 | 5 | 6.98 |
| B|taper 0.25|T_full 1200 | 1175 / 1800 / 600 | 4175 | 4278 | 0.30 | 0.21 | 0.07 | 3.60 | reach lean 45 L5/S1 | 3.43 | 46 / 2170 | 2130 / 2602 / 1237 | 7.0 / 5.7 / 6.0 | 10.0 | 10.2 | 2.8 | 2 | 4.48 |
| B|taper 0.5|T_full 300 | 1058 / 1600 / 600 | 3858 | 3933 | -0.26 | -1.03 | 0.91 | 7.88 | side lean 30 L4/5 | 4.37 | 567 / 1506 | 2079 / 2327 / 1706 | 7.2 / 6.4 / 4.4 | 9.2 | 9.4 | 1.6 | 7 | 9.17 |
| B|taper 0.5|T_full 600 | 1115 / 1700 / 600 | 4015 | 4084 | -0.27 | -0.81 | 0.69 | 5.34 | side lean 45 L4/5 | 4.10 | 411 / 1758 | 2068 / 2458 / 1539 | 7.2 / 6.1 / 4.8 | 9.6 | 9.8 | 1.6 | 4 | 6.83 |
| B|taper 0.5|T_full 1200 | 1115 / 1700 / 600 | 4015 | 4123 | -0.15 | -0.20 | 0.39 | 3.39 | reach lean 45 L5/S1 | 2.61 | 0 / 2090 | 2052 / 2495 / 1236 | 7.3 / 6.0 / 6.0 | 9.6 | 9.8 | 1.6 | 2 | 4.16 |
| B|taper 0.75|T_full 300 | 1056 / 1600 / 600 | 3856 | 3928 | -0.78 | -1.82 | 1.48 | 6.97 | side lean 30 L4/5 | 4.55 | 566 / 1504 | 2076 / 2328 / 1706 | 7.2 / 6.4 / 4.4 | 9.2 | 9.4 | 0.4 | 7 | 9.17 |
| B|taper 0.75|T_full 600 | 1113 / 1700 / 600 | 4013 | 4081 | -0.79 | -1.33 | 1.09 | 5.06 | side lean 30 L5/S1 | 3.92 | 411 / 1756 | 2063 / 2455 / 1539 | 7.2 / 6.1 / 4.8 | 9.6 | 9.7 | 0.4 | 4 | 6.61 |
| B|taper 0.75|T_full 1200 | 1113 / 1700 / 600 | 4013 | 4125 | -0.45 | -0.40 | 0.67 | 3.23 | side lean 45 L5/S1 | 2.50 | 0 / 2089 | 2034 / 2489 / 1236 | 7.3 / 6.0 / 6.0 | 9.6 | 9.9 | 0.4 | 1 | 3.85 |
| B|taper 1|T_full 300 | 1053 / 1600 / 600 | 3853 | 3920 | -1.27 | -2.13 | 1.86 | 6.37 | hang lean 45 L4/5 | 3.55 | 565 / 1501 | 2082 / 2324 / 1706 | 7.2 / 6.4 / 4.4 | 9.2 | 9.4 | 0.0 | 7 | 9.17 |
| B|taper 1|T_full 600 | 1110 / 1700 / 600 | 4010 | 4077 | -1.23 | -1.36 | 1.50 | 4.82 | side lean 30 L5/S1 | 4.96 | 410 / 1754 | 2061 / 2452 / 1539 | 7.2 / 6.1 / 4.8 | 9.6 | 9.7 | 0.0 | 3 | 6.37 |
| B|taper 1|T_full 1200 | 1110 / 1700 / 600 | 4010 | 4126 | -0.53 | -0.39 | 0.85 | 3.08 | side lean 45 L5/S1 | 2.40 | 0 / 2088 | 2016 / 2483 / 1236 | 7.4 / 6.0 / 6.0 | 9.6 | 9.9 | 0.0 | 1 | 3.57 |
| D_keyed|taper 0|x1 | 1007 / 1500 / 600 | 3707 | 3712 | 1.05 | 0.80 | 0.55 | 8.50 | hang lean 30 L4/5 | 4.17 | 679 / 1745 | 2171 / 2330 / 1671 | 6.9 / 6.4 / 4.5 | 8.1 | 8.1 | 4.0 | 8 | 9.14 |
| D_keyed|taper 0|x2 | 1064 / 1600 / 600 | 3864 | 3868 | 0.92 | 0.82 | 0.52 | 6.37 | hang lean 45 L4/5 | 5.09 | 513 / 2029 | 2148 / 2452 / 1465 | 6.9 / 6.1 / 5.1 | 8.4 | 8.4 | 4.0 | 6 | 8.20 |
| D_keyed|taper 0|x4 | 1121 / 1700 / 600 | 4021 | 4040 | 0.87 | 0.84 | 0.49 | 4.60 | reach lean 45 L5/S1 | 3.70 | 125 / 2497 | 2077 / 2625 / 1136 | 7.2 / 5.7 / 6.6 | 8.8 | 8.8 | 4.0 | 3 | 5.10 |
| D_keyed|taper 0.25|x1 | 1061 / 1600 / 600 | 3861 | 3866 | 0.31 | -0.17 | 0.28 | 8.20 | side lean 30 L4/5 | 4.44 | 730 / 1846 | 2199 / 2428 / 1651 | 6.8 / 6.1 / 4.5 | 8.4 | 8.4 | 2.8 | 8 | 9.11 |
| D_keyed|taper 0.25|x2 | 1061 / 1600 / 600 | 3861 | 3865 | 0.29 | -0.07 | 0.17 | 6.13 | hang lean 30 L5/S1 | 4.75 | 502 / 2034 | 2121 / 2453 / 1436 | 7.0 / 6.1 / 5.2 | 8.4 | 8.4 | 2.8 | 6 | 8.37 |
| D_keyed|taper 0.25|x4 | 1175 / 1800 / 600 | 4175 | 4195 | 0.33 | 0.23 | 0.04 | 4.60 | hang lean 45 L5/S1 | 4.45 | 162 / 2610 | 2112 / 2728 / 1111 | 7.1 / 5.5 / 6.7 | 9.1 | 9.2 | 2.8 | 2 | 4.76 |
| D_keyed|taper 0.5|x1 | 1001 / 1500 / 600 | 3701 | 3706 | -0.28 | -1.03 | 0.92 | 7.66 | hang lean 15 L5/S1 | 4.56 | 667 / 1749 | 2130 / 2323 / 1650 | 7.0 / 6.4 / 4.5 | 8.1 | 8.1 | 1.6 | 8 | 9.08 |
| D_keyed|taper 0.5|x2 | 1058 / 1600 / 600 | 3858 | 3862 | -0.28 | -0.76 | 0.69 | 6.13 | hang lean 30 L5/S1 | 4.29 | 491 / 2041 | 2109 / 2458 / 1436 | 7.1 / 6.1 / 5.2 | 8.4 | 8.4 | 1.6 | 5 | 8.36 |
| D_keyed|taper 0.5|x4 | 1172 / 1800 / 600 | 4172 | 4192 | -0.07 | -0.14 | 0.32 | 4.60 | hang lean 45 L5/S1 | 2.73 | 140 / 2625 | 2093 / 2722 / 1111 | 7.1 / 5.5 / 6.7 | 9.1 | 9.1 | 1.6 | 1 | 4.44 |
| D_keyed|taper 0.75|x1 | 999 / 1500 / 600 | 3699 | 3703 | -0.82 | -1.75 | 1.42 | 7.66 | hang lean 15 L5/S1 | 4.75 | 660 / 1751 | 2122 / 2319 / 1630 | 7.0 / 6.4 / 4.6 | 8.1 | 8.1 | 0.4 | 8 | 9.09 |
| D_keyed|taper 0.75|x2 | 1056 / 1600 / 600 | 3856 | 3860 | -0.78 | -1.12 | 1.09 | 6.13 | hang lean 30 L5/S1 | 3.65 | 479 / 2047 | 2085 / 2461 / 1402 | 7.1 / 6.0 / 5.3 | 8.4 | 8.4 | 0.4 | 4 | 8.36 |
| D_keyed|taper 0.75|x4 | 1113 / 1700 / 600 | 4013 | 4033 | -0.30 | -0.27 | 0.52 | 4.60 | hang lean 45 L5/S1 | 2.24 | 60 / 2541 | 2016 / 2608 / 1081 | 7.4 / 5.7 / 6.9 | 8.8 | 8.8 | 0.4 | 0 | 4.25 |
| D_keyed|taper 1|x1 | 996 / 1500 / 600 | 3696 | 3699 | -1.23 | -2.78 | 2.13 | 7.66 | hang lean 15 L5/S1 | 3.62 | 744 / 1686 | 2139 / 2297 / 1648 | 7.0 / 6.5 / 4.5 | 8.1 | 8.1 | 0.0 | 8 | 9.25 |
| D_keyed|taper 1|x2 | 1053 / 1600 / 600 | 3853 | 3856 | -1.25 | -2.10 | 1.79 | 6.13 | hang lean 30 L5/S1 | 3.55 | 630 / 1927 | 2121 / 2430 / 1460 | 7.0 / 6.1 / 5.1 | 8.4 | 8.4 | 0.0 | 5 | 8.14 |
| D_keyed|taper 1|x4 | 1110 / 1700 / 600 | 4010 | 4015 | -0.77 | -0.96 | 1.35 | 4.16 | side lean 45 L5/S1 | 2.72 | 339 / 2315 | 1990 / 2574 / 1169 | 7.5 / 5.8 / 6.4 | 8.8 | 8.8 | 0.0 | 2 | 4.44 |

D_keyed x2 and x4 scale the chosen discs' tilt stiffness only (axial and torsion unchanged); no disc in the option space was chosen to realise them. B's T_full sets the ring stiffness by k = T_full x lever / range; the ring's own strain is not checked.

Selection D_keyed: **D_keyed|taper 1|x4** (score max(|nod gov|/3, nod walk/1) = 1.35); candidate set: G2, G5 cables and short-term print, fit; no point meets the long-term print allowable (dropped, gate failed). Points meeting both nod bars among the candidates: none; any G2-sized point meeting both: yes.

Selection B: **B|taper 1|T_full 1200** (score max(|nod gov|/3, nod walk/1) = 0.85); candidate set: G2, G5 cables and short-term print, fit; no point meets the long-term print allowable (dropped, gate failed). Points meeting both nod bars among the candidates: B|taper 1|T_full 1200; any G2-sized point meeting both: yes.

## Family design points

| Family | Layout | Preload b / f / s | Standing squeeze | Peak squeeze | Nod gov upright | Nod gov mid | Nod walk p95 | Worst level error | Largest jump | Factor x1.12 b / f / s | Held N m/deg fe / side (couple) | Axial N/mm all taut / joints | Standing squeeze sized p95 / max / hold_pitch | Print standing MPa | Print peak MPa |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | taper 1 | 1110 / 1700 / 600 | 4010 | 4126 | -0.53 | -0.39 | 0.85 | 3.08 | 2.40 | 7.4 / 6.0 / 6.0 | 40.2 / 20.4 | 15061 / 5114 | 4010 / 4795 / 1840 | 9.6 | 9.9 |
| D_keyed | taper 1 | 1110 / 1700 / 600 | 4010 | 4015 | -0.77 | -0.96 | 1.35 | 4.16 | 2.72 | 7.5 / 5.8 / 6.4 | 30.5 / 20.2 | 10112 / 166 | 4010 / 4638 / 1840 | 8.8 | 8.8 |
| D_unbonded | ratio-matched | 996 / 1500 / 600 | 3696 | 3700 | -1.37 | -2.07 | 2.27 | 8.95 | 8.30 | 6.8 / 6.5 / 4.2 | 9.0 / 4.8 | 9848 / 135 | 3696 / 4324 / 1840 | 15.5 | 15.5 |
| K | round 1 (unmatched) | 1284 / 2200 / 600 | 4684 | 11272 | -0.37 | 2.35 | 0.83 | -3.48 | 3.22 | 3.4 / 2.6 / 1.6 | 37.5 / 18.3 | 13833 / 4179 | 4684 / 5440 / 2269 | 10.4 | 24.9 |
| K_3x4 | round 1 (unmatched) | 1489 / 2600 / 600 | 5289 | 16562 | -0.55 | 4.67 | 0.86 | -3.47 | 3.23 | 4.3 / 3.4 / 3.3 | 48.2 / 28.9 | 23232 / 4199 | 5289 / 6196 / 3625 | 11.7 | 36.6 |

### D_keyed design point discs (keyed FALLBACK: no option passes at some level; least largest strain ratio, share +/-25 %; share error 21 %)

| Level | Hardness | Scale | Pocket | t mm | Area mm2 | k axial N/mm | k fe N m/deg | k side N m/deg | Torsion N m/rad | Static strain | limit | Gov strain (0.16 Hz) | limit | Walk strain (0.32 Hz) | limit | Tensile edge | flag | Print MPa standing | peak |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 95A | 1.0 | 3 | 11.9 | 459 | 2936 | 2.83 | 3.17 | 108.2 | 0.115 | 0.10 | 0.153 | 0.20 | 0.154 | 0.10 | -0.074 | - | 8.7 | 8.7 |
| T10/11 | 95A | 1.0 | 3 | 12.5 | 458 | 2764 | 2.55 | 3.14 | 102.3 | 0.116 | 0.10 | 0.155 | 0.20 | 0.145 | 0.10 | -0.075 | - | 8.8 | 8.8 |
| T11/12 | 95A | 1.0 | 3 | 12.9 | 485 | 2839 | 2.72 | 3.32 | 108.5 | 0.109 | 0.10 | 0.156 | 0.20 | 0.129 | 0.10 | -0.063 | - | 8.3 | 8.3 |
| T12/L1 | 95A | 1.0 | 3 | 13.5 | 512 | 2861 | 2.67 | 3.67 | 112.4 | 0.104 | 0.10 | 0.148 | 0.20 | 0.121 | 0.10 | -0.059 | - | 7.8 | 7.8 |
| L1/2 | 95A | 1.0 | 6 | 18.7 | 465 | 1788 | 1.71 | 2.08 | 70.0 | 0.120 | 0.10 | 0.195 | 0.20 | 0.138 | 0.10 | -0.043 | - | 8.6 | 8.6 |
| L2/3 | 80A | 1.0 | 4 | 14.3 | 612 | 1309 | 1.33 | 1.92 | 56.7 | 0.214 | 0.15 | 0.367 | 0.35 | 0.238 | 0.20 | -0.058 | - | 6.6 | 6.6 |
| L3/4 | 80A | 0.9 | 6 | 18.5 | 637 | 1015 | 1.04 | 1.60 | 46.6 | 0.214 | 0.15 | 0.364 | 0.35 | 0.223 | 0.20 | -0.059 | - | 6.3 | 6.3 |
| L4/5 | 80A | 0.8 | 6 | 20.5 | 706 | 1011 | 0.99 | 1.93 | 48.5 | 0.194 | 0.15 | 0.345 | 0.35 | 0.216 | 0.20 | -0.039 | - | 5.7 | 5.7 |
| L5/S1 | 80A | 0.8 | 6 | 23.2 | 847 | 1072 | 1.19 | 2.35 | 58.4 | 0.161 | 0.15 | 0.265 | 0.35 | 0.212 | 0.20 | -0.055 | - | 4.7 | 4.7 |

### B: catalogue pivots at the B design point (standing 4010 N, peak 4126 N, ring T_full 1200 N)

Passing every check at every level: none. Chosen for the record: INA GE15-AX (least-bad: no catalogue pivot passes every check at every level).

| Pivot | Kind | mu (sourced) | Levels passing all | Failed checks (levels) | Bore mm | Tilt deg | Needs dia mm | Friction / ring moment, fwd, low mu to high mu | Stick band fwd deg | Rating margin at peak |
|---|---|---|---|---|---|---|---|---|---|---|
| DIN 6319 C+D M12 | washer | 0.08 to 0.22 | none | bore 9; fit 7; tilt 6 | 13 | 3.0 (recalled, unsourced) | 32 | 0.09 to 0.39 | 0.3 to 3.3 | 18.9 |
| DIN 6319 C+D M16 | washer | 0.08 to 0.22 | none | fit 9; tilt 6 | 17 | 3.0 (recalled, unsourced) | 38 | 0.12 to 0.50 | 0.4 to 4.2 | 30.0 |
| DIN 6319 C+D M20 | washer | 0.08 to 0.22 | none | fit 9; tilt 6 | 21 | 3.0 (recalled, unsourced) | 44 | 0.15 to 0.61 | 0.4 to 5.2 | 40.2 |
| INA GE10-AW | axial | 0.02 to 0.2 | none | bore 9; fit 9 | 10 | 10.0 (maker) | 38 | 0.02 to 0.33 | 0.1 to 2.8 | 21.3 |
| INA GE12-AW | axial | 0.02 to 0.2 | none | bore 9; fit 9 | 12 | 9.0 (maker) | 43 | 0.03 to 0.38 | 0.1 to 3.2 | 28.3 |
| INA GE15-AX | axial | 0.08 to 0.22 | none | fit 9; tilt 5 | 15 | 7.0 (maker) | 50 | 0.12 to 0.51 | 0.4 to 4.3 | 19.8 |
| INA GE15-UK | radial | 0.05 to 0.2 | none | fit 7; rating 9; tilt 3 | 15 | 8.0 (maker) | 34 | 0.04 to 0.23 | 0.1 to 1.9 | wrong type |
| INA GE17-UK | radial | 0.05 to 0.2 | none | fit 9; rating 9 | 17 | 10.0 (maker) | 38 | 0.04 to 0.26 | 0.1 to 2.2 | wrong type |
| igus KGLM-16 | polymer | 0.05 to 0.2 | none | fit 9; height 9; rating 9; tilt 9 | 16 | - (unsourced) | 40 | 0.04 to 0.25 | 0.1 to 2.1 | 0.7 |
| igus KGLM-20 | polymer | 0.05 to 0.2 | none | fit 9; height 9; tilt 9 | 20 | - (unsourced) | 48 | 0.05 to 0.31 | 0.2 to 2.6 | 1.2 |

| Level | Inscribed mm | Tilt need fe half-span / side / combined deg | Pre-tilt deg | Height available mm |
|---|---|---|---|---|
| T9/10 | 28.4 | 1.65 / 1.60 / 2.30 | 0.33 | 17.9 |
| T10/11 | 29.1 | 1.80 / 1.80 / 2.55 | 0.36 | 18.5 |
| T11/12 | 28.5 | 1.90 / 2.30 / 2.98 | 0.38 | 18.9 |
| T12/L1 | 27.7 | 2.10 / 2.20 / 3.04 | 0.42 | 19.5 |
| L1/2 | 27.0 | 4.95 / 5.20 / 7.18 | 1.14 | 18.7 |
| L2/3 | 29.1 | 5.75 / 5.70 / 8.10 | 3.09 | 18.3 |
| L3/4 | 34.0 | 6.10 / 5.70 / 8.35 | 5.16 | 18.5 |
| L4/5 | 36.5 | 7.35 / 4.30 / 8.52 | 5.39 | 20.5 |
| L5/S1 | 27.2 | 7.15 / 2.60 / 7.61 | 2.04 | 23.2 |

## Gates at the family design points

| Family | G2 | Lowest walking tension N | G5 | Least cable factor x1.12 | Print standing MPa vs allowable | Print peak MPa vs yield/1.5 | Other G5 parts | Not checked |
|---|---|---|---|---|---|---|---|---|
| B | yes | 27 | no | 6.00 | 9.6 vs 2.56 | 9.9 vs 13.3 | pivot_rating: yes | - |
| D_keyed | yes | 53 | no | 5.79 | 8.8 vs 2.56 | 8.8 vs 13.3 | disc_strain: no | - |
| D_unbonded | yes | 32 | no | 4.20 | 15.5 vs 2.56 | 15.5 vs 13.3 | disc_strain: no | - |
| K | yes | 38 | no | 1.56 | 10.4 vs 2.56 | 24.9 vs 13.3 | - | crown contact stress not recomputed in this pass (round 1's figures stand) |
| K_3x4 | yes | 14 | no | 3.33 | 11.7 vs 2.56 | 36.6 vs 13.3 | - | crown contact stress not recomputed in this pass (round 1's figures stand) |

