# dg-006 ring room and real-centre pivot fit (ringfit.py)

Carried L2: r_p 12 mm, pivot envelope r_i = r_p + 1.5 mm rim = 13.5 mm, standing squeeze 2782 N. Ring unbonded, one-sided, E_c = E0; full-range edge strain against the 0.16 Hz limit. Meshes: used.

## 1. Ring per level

| Level | Gap h mm | Target k fwd/back/side N m/deg | M full fwd/back/side N m | Room, spec writer mm | Room with rim mm | Room with rim, mesh mm | r_o needed 95A mm | r_o needed 60D mm | Circle: best k_avail/k | Oval footprint: best | Oval mesh: best | Any circular ring | Any oval ring |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 5.9 | 19.6/16.7/16.0 | 38.8/22.1/25.6 | 0.6 | 0.1 | -2.2 | 23.0 | 18.4 | 60D 0.01 | 60D 0.04 | 60D 0.15 | no | no |
| T10/11 | 6.5 | 18.0/15.4/14.4 | 38.9/22.2/26.0 | 0.3 | -0.2 | -1.2 | 23.0 | 18.4 | 95A 0.00 | 60D 0.03 | 60D 0.11 | no | no |
| T11/12 | 6.9 | 17.6/15.1/11.5 | 40.1/22.9/26.3 | 0.6 | 0.1 | -2.2 | 23.2 | 18.6 | 60D 0.01 | 60D 0.06 | 60D 0.16 | no | no |
| T12/L1 | 7.5 | 18.1/15.5/12.4 | 45.6/26.0/27.2 | 0.5 | 0.0 | -2.5 | 23.8 | 18.9 | 95A 0.00 | 60D 0.07 | 60D 0.13 | no | no |
| L1/2 | 6.7 | 8.4/7.7/5.0 | 51.3/29.2/26.0 | 0.4 | -0.1 | -3.0 | 19.8 | 16.4 | 95A 0.00 | 95A 0.02 | 95A 0.06 | no | no |
| L2/3 | 6.3 | 6.3/12.0/5.1 | 55.8/31.8/28.9 | 1.3 | 0.8 | -2.2 | 21.0 | 17.1 | 80A 0.02 | 80A 0.04 | 90A 0.04 | no | no |
| L3/4 | 6.5 | 5.0/34.1/5.6 | 56.2/32.0/31.9 | 2.9 | 2.4 | 0.8 | 26.6 | 20.9 | 80A 0.03 | 90A 0.04 | 90A 0.04 | no | no |
| L4/5 | 8.5 | 4.6/17.1/8.7 | 58.6/33.4/37.6 | 4.6 | 4.1 | 3.0 | 24.1 | 19.2 | 80A 0.08 | 80A 0.13 | 80A 0.14 | no | no |
| L5/S1 | 11.2 | 6.1/6.2/15.4 | 55.7/31.7/40.0 | 5.9 | 5.4 | -14.5 | 25.1 | 19.8 | 95A 0.26 | 95A 0.48 | 95A 0.16 | no | no |

k_avail/k: the least over the three directions of the stiffness a ring can give inside the strain limit at the gap height, over the target (1.00 = met). r_o needed: closed-form annulus outer radius for the stiffest direction at the gap height.

| Level | Oval: edge strain at full range fwd/back/side | E needed over the whole oval at gap h, MPa | Materials whose 0.16 Hz limit covers that strain | Ring squeeze share % (90A) | Ring static strain (90A) | Strain per 0.01 mm height error |
|---|---|---|---|---|---|---|
| T9/10 | 0.082/0.053/0.068 | 2739/5002/1822 | forward: 80A, 85A, 90A, 95A, 60D, 60A; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 85A, 90A, 95A, 60D, 60A | 0.11 | 0.0017 | 0.0017 |
| T10/11 | 0.081/0.048/0.071 | 2442/7640/1408 | forward: 80A, 85A, 90A, 95A, 60D, 60A; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 85A, 90A, 95A, 60D, 60A | 0.11 | 0.0015 | 0.0015 |
| T11/12 | 0.088/0.052/0.087 | 871/3443/765 | forward: 80A, 85A, 90A, 95A, 60D, 60A; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 85A, 90A, 95A, 60D, 60A | 0.19 | 0.0015 | 0.0014 |
| T12/L1 | 0.087/0.053/0.080 | 1119/3122/629 | forward: 80A, 85A, 90A, 95A, 60D, 60A; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 85A, 90A, 95A, 60D, 60A | 0.21 | 0.0013 | 0.0013 |
| L1/2 | 0.223/0.127/0.199 | 1029/3133/468 | forward: 80A, 85A, 90A, 60A; back: 80A, 85A, 90A, 95A, 60A; side: 80A, 85A, 90A, 95A, 60A | 0.12 | 0.0015 | 0.0015 |
| L2/3 | 0.379/0.105/0.269 | 192/661/115 | forward: none; back: 80A, 85A, 90A, 95A, 60A; side: 80A, 60A | 0.46 | 0.0016 | 0.0016 |
| L3/4 | 0.489/0.040/0.299 | 95/713/61 | forward: none; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 60A | 0.82 | 0.0016 | 0.0015 |
| L4/5 | 0.478/0.071/0.214 | 49/213/48 | forward: none; back: 80A, 85A, 90A, 95A, 60D, 60A; side: 80A, 85A, 90A, 60A | 1.21 | 0.0012 | 0.0012 |
| L5/S1 | 0.290/0.150/0.107 | 53/70/77 | forward: 80A, 60A; back: 80A, 85A, 90A, 95A, 60A; side: 80A, 85A, 90A, 95A, 60A | 1.20 | 0.0009 | 0.0009 |

## 2. Alternative (b): smaller r_p at T9/10..T12/L1 (standing 2782 N, peak 3110 N; limits 10 / 66.7 MPa, POM long-term 10 MPa [design, unsourced]; short-term 100 MPa recalled, unsourced, / 1.5)

| Level | Case | r_p mm | p standing MPa | p peak MPa | Circle room mm | Circle best k_avail/k | Oval best k_avail/k |
|---|---|---|---|---|---|---|---|
| T9/10 | r_p_12 | 12.00 | 9.34 | 11.09 | 0.10 | 60D 0.01 | 60D 0.04 |
| T9/10 | r_p_10 | 10.00 | 17.42 | 21.14 | 2.10 | 60D 0.21 | 60D 0.27 |
| T9/10 | r_p_min_standing | 11.74 | 10.00 | 11.90 | 0.36 | 60D 0.04 | 60D 0.08 |
| T10/11 | r_p_12 | 12.00 | 9.35 | 11.18 | -0.20 | 95A 0.00 | 60D 0.03 |
| T10/11 | r_p_10 | 10.00 | 17.43 | 21.35 | 1.80 | 60D 0.17 | 60D 0.24 |
| T10/11 | r_p_min_standing | 11.74 | 10.00 | 11.98 | 0.06 | 60D 0.01 | 60D 0.05 |
| T11/12 | r_p_12 | 12.00 | 9.36 | 11.33 | 0.10 | 60D 0.01 | 60D 0.06 |
| T11/12 | r_p_10 | 10.00 | 17.46 | 21.74 | 2.10 | 60D 0.20 | 60D 0.27 |
| T11/12 | r_p_min_standing | 11.74 | 10.00 | 12.13 | 0.36 | 60D 0.04 | 60D 0.09 |
| T12/L1 | r_p_12 | 12.00 | 9.36 | 11.35 | 0.00 | 95A 0.00 | 60D 0.07 |
| T12/L1 | r_p_10 | 10.00 | 17.46 | 21.80 | 2.00 | 60D 0.16 | 60D 0.26 |
| T12/L1 | r_p_min_standing | 11.75 | 10.00 | 12.15 | 0.25 | 60D 0.03 | 60D 0.10 |

## 3. Alternative (c): springs or tie pairs, first-cut rate at the outline's extreme on the closing side

| Level | fwd: r mm / spring N/mm / force N / travel mm / tie squeeze N | back | side |
|---|---|---|---|
| T9/10 | 14.0 / 5723 / 2769 / 0.48 / 2769 | 13.6 / 5185 / 1625 / 0.31 / 1625 | 14.3 / 4455 / 1785 / 0.40 / 1785 |
| T10/11 | 14.0 / 5262 / 2777 / 0.53 / 2777 | 13.3 / 4985 / 1666 / 0.33 / 1666 | 14.7 / 3853 / 1773 / 0.46 / 1773 |
| T11/12 | 15.3 / 4308 / 2623 / 0.61 / 2623 | 13.6 / 4662 / 1682 / 0.36 / 1682 | 14.9 / 2936 / 1762 / 0.60 / 1762 |
| T12/L1 | 14.8 / 4730 / 3079 / 0.65 / 3079 | 13.5 / 4861 / 1924 / 0.40 / 1924 | 15.7 / 2878 / 1735 / 0.60 / 1735 |
| L1/2 | 14.1 / 2427 / 3637 / 1.50 / 3637 | 13.4 / 2447 / 2181 / 0.89 / 2181 | 14.7 / 1328 / 1771 / 1.33 / 1771 |
| L2/3 | 15.5 / 1504 / 3599 / 2.39 / 3599 | 14.3 / 3354 / 2224 / 0.66 / 2224 | 17.1 / 998 / 1693 / 1.70 / 1693 |
| L3/4 | 16.2 / 1090 / 3470 / 3.18 / 3470 | 15.9 / 7730 / 2015 / 0.26 / 2015 | 19.6 / 838 / 1630 / 1.94 / 1630 |
| L4/5 | 18.3 / 786 / 3200 / 4.07 / 3200 | 17.6 / 3158 / 1897 / 0.60 / 1897 | 24.3 / 848 / 1546 / 1.82 / 1546 |
| L5/S1 | 20.3 / 842 / 2743 / 3.26 / 2743 | 18.9 / 997 / 1679 / 1.68 / 1679 | 26.4 / 1270 / 1519 / 1.20 / 1519 |

For scale (round 1 rows, not sized): die spring 16 red 25 75.7 N/mm, long life 379 N; disc spring 16 1000 N at 0.26 mm (3846 N/mm).

## 4. Alternative (d): junction ring stiffness scaled (carried preload; achievable scale in the circular room 0.000)

| Scale | m1 loaded deg | at | m1 unloaded deg | m2 jump deg | Nod gov upright / mid deg | Nod walk p95 deg | G2 as written / hold_pitch |
|---|---|---|---|---|---|---|---|
| 1.000 | 3.06 | L5/S1 | 0.06 | 2.37 | -0.53 / -0.39 | 0.85 | FAIL / pass |
| 0.500 | 3.06 | L5/S1 | 0.90 | 2.86 | -0.87 / -1.16 | 1.22 | FAIL / pass |
| 0.250 | 2.95 | L5/S1 | 1.45 | 2.30 | -0.86 / -1.24 | 1.46 | FAIL / pass |
| 0.000 | 2.97 | L5/S1 | 2.16 | 4.04 | 0.49 / -0.50 | 2.74 | FAIL / pass |
| every_level_oval_footprint_best | 9.38 | L3/4 | -5.87 | 13.92 | -0.25 / -3.31 | 2.50 | FAIL / pass |

## 5. Pivot fit with real centres (r_p 12 + 1.5 mm rim; need radius 13.5 mm)

| Level | Diameter-only margin mm (radial) | (i) disc centre, levels.json bounds mm | (i) mesh exact mm | (i) | (ii) at [ap, ml] mm | (ii) bounds mm | (ii) mesh exact mm | (ii) | (ii) back / front lever mm, ratio if tubes stay, front tube move to keep ratio mm | Best point [ap, ml], margin mm | r_p max with rim at disc centre mm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 0.70 | -1.31 to 0.70 | -1.25 | fail | [2.0, 0.2] | -0.33 to 0.70 | -0.06 | fail | 34.3 / 16.4 / 0.478 / 3.1 | [1.5, -0.2] 0.25 | 10.75 |
| T10/11 | 1.05 | -0.33 to 1.05 | -0.25 | fail | [0.5, 0.8] | 0.21 to 1.05 | 0.25 | pass | 32.9 / 18.0 / 0.546 / 0.8 | [1.0, 0.8] 0.61 | 11.75 |
| T11/12 | 0.75 | -1.50 to 0.75 | -1.25 | fail | [1.0, 0.2] | -0.48 to 0.75 | -0.25 | fail | 34.4 / 18.1 / 0.524 / 1.6 | [1.5, 0.5] 0.25 | 10.75 |
| T12/L1 | 0.35 | -1.59 to 0.35 | -1.50 | fail | [1.8, 0.5] | -0.61 to 0.35 | 0.25 | pass | 39.8 / 19.8 / 0.499 / 2.8 | [1.8, -0.8] 0.27 | 10.50 |
| L1/2 | 0.00 | -2.15 to 0.00 | -2.00 | fail | [2.0, -0.8] | -0.20 to 0.00 | -0.06 | fail | 44.7 / 22.4 / 0.500 / 3.1 | [2.0, -0.5] 0.00 | 10.00 |
| L2/3 | 1.05 | -1.50 to 1.05 | -1.25 | fail | [2.5, 0.5] | 0.00 to 1.05 | 1.06 | pass | 49.0 / 24.0 / 0.490 / 3.9 | [2.5, 0.5] 1.06 | 10.75 |
| L3/4 | 3.50 | 1.53 to 3.50 | 1.75 | pass | [1.8, -0.8] | 1.76 to 3.50 | 1.84 | pass | 48.6 / 24.9 / 0.512 / 2.8 | [1.0, 0.0] 2.75 | 13.75 |
| L4/5 | 4.75 | 3.47 to 4.75 | 4.00 | pass | [0.8, 1.0] | 3.15 to 4.75 | 4.75 | pass | 49.6 / 27.0 / 0.545 / 1.3 | [0.8, 0.8] 4.75 | 16.00 |
| L5/S1 | 0.10 | -16.59 to 0.10 | -13.50 | fail | [-2.5, 16.5] | -10.54 to 0.10 | -2.75 | fail | 43.9 / 28.9 / 0.659 / -3.9 | [-3.2, 14.8] -0.92 | -1.50 |

S1 sections below the face: 3 mm: clearance at the disc centre 0.00 mm (margin -13.50), largest 13.59 mm at [-2.8, 16.8]; 5 mm: clearance at the disc centre 6.58 mm (margin -6.92), largest 15.01 mm at [-1.2, 13.8]; 8 mm: clearance at the disc centre 14.50 mm (margin 1.00), largest 17.11 mm at [-2.8, 0.2]


## 6. Reconciliations

(i) Pivot pressure: gate 13.97 MPa peak at 3110 N (full solve); selection estimate 16.00 MPa at 3562 N (quick_peak). Quote: the gate figure: 13.97 MPa peak at 3110 N and 9.64 MPa standing at 2782 N, r_p 12, against 66.7 and 10 MPa; the 16.0 MPa figure is the selection loop's estimate at quick_peak's 3562 N and is not a design value.

(ii) r_p: job5() runs J5's declared rule at column.json's B design point (standing 4010 N, peak 4126 N: G2 sized at the 85.8 N m p95 bound without a core) and gives r_p 14 (least-bad). That r_p is used by job 2's pivot friction, job 4's core checks and the J3 rows. carry_B starts from it, sizes L2's preload (2782 N standing), re-runs the same rule at L2's own standing and quick_peak squeeze (pivot_options), gets r_p 12, and repeats until r_p repeats (history [14, 12]). r_p 12 applies to L2 and to every carried.B_custom_core number; r_p 14 applies to job2/job3/job4/job5 rows only.

(iii) Base-yaw bearing: McMaster 2010N12: twist.py states the base-yaw loads (288 N axial, 142.7 N m bend, 65.6 N m side, 16.9 N m twist) against it; a single thin deep-groove ball bearing has no stated moment rating either and hardware.md itself says the 61806 cannot carry the squeeze axially. parts.py changed to the 2010N12 row (price unsourced).

