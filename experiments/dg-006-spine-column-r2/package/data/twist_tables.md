# dg-006 twist mechanisms: tables

Written by `package/scripts/twist.py` (no hand editing). Angles deg each way, lengths mm, torques N m. In vivo: Fujimori 2012 T9/10..T12/L1, Fujii 2007 L1/2..L5/S1 (anatomy-dynamics.md S8, S9). Inputs used: {"B": {"ring": "column.json ring k_forward, k_side", "variant": "B matched"}, "D_keyed": {"k_joint": ["computed G J / t (95A, scale 0.8, t 5.9)", "computed G J / t (95A, scale 1.0, t 12.5)", "computed G J / t (95A, scale 1.0, t 12.9)", "computed G J / t (95A, scale 1.0, t 13.5)", "computed G J / t (95A, scale 0.8, t 12.7)", "computed G J / t (90A, scale 0.8, t 12.3)", "computed G J / t (80A, scale 0.8, t 16.5)", "computed G J / t (90A, scale 0.6, t 14.5)", "computed G J / t (80A, scale 0.6, t 11.2)"], "variant": "D matched, free-slip faces, least squash"}, "K": {"variant": "K crown (round 1 K2b, insert 2 mm forward)"}}

## Movement likeness and walking (m3), per option

| Option | Driven total | Joints in error vector | RMS err | Max err | Levels only RMS / max (round 2) | Largest at | deg | / vivo | Rib 10 (vivo 2.7) | Step mm / vivo mm (where) | Step ratio | Tip skin depth | Short of gait p95 by | Covers gait median |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| cardan_junction | 6.6 | 9 | 1.17 | 1.70 | 1.17 / 1.70 | T9/10 | 2.7 | 1.00 | 2.7 | 2.37 / 2.37 (T10/11) | 1.00 | 7.4 | 6.1 to 7.3 | no |
| cardan_junction_t12l1 | 7.1 | 9 | 1.15 | 1.70 | 1.15 / 1.70 | T9/10 | 2.7 | 1.00 | 2.7 | 2.37 / 2.37 (T10/11) | 1.00 | 7.4 | 5.6 to 6.8 | no |
| single_joint@T9/10 | 7.1 | 9 | 2.11 | 4.40 | 2.11 / 4.40 | T9/10 | 7.1 | 2.63 | 7.1 | 6.04 / 2.29 (T9/10) | 2.63 | 10.3 | 5.6 to 6.8 | no |
| single_joint@T10/11 | 7.1 | 9 | 2.15 | 4.50 | 2.15 / 4.50 | T10/11 | 7.1 | 2.73 | 0.0 | 6.48 / 2.37 (T10/11) | 2.73 | 7.4 | 5.6 to 6.8 | no |
| single_joint@T11/12 | 7.1 | 9 | 2.58 | 5.80 | 2.58 / 5.80 | T11/12 | 7.1 | 5.46 | 0.0 | 6.17 / 1.13 (T11/12) | 5.46 | 10.7 | 5.6 to 6.8 | no |
| single_joint@T12/L1 | 7.1 | 9 | 2.81 | 6.60 | 2.81 / 6.60 | T12/L1 | 7.1 | 14.20 | 0.0 | 6.20 / 0.44 (T12/L1) | 14.20 | 10.9 | 5.6 to 6.8 | no |
| spiral_junction | 6.6 | 9 | 1.17 | 1.70 | 1.17 / 1.70 | T9/10 | 2.7 | 1.00 | 2.7 | 2.37 / 2.37 (T10/11) | 1.00 | 7.4 | 6.1 to 7.3 | no |
| spiral_full | 14.8 | 9 | 0.00 | 0.00 | 0.00 / 0.00 | T9/10 | 2.7 | 1.00 | 2.7 | 2.37 / 2.37 (T10/11) | 1.00 | 7.4 | -2.1 to -0.9 | yes |
| torque_shaft_full | 14.8 | 9 | 0.00 | 0.00 | 0.00 / 0.00 | T9/10 | 2.7 | 1.00 | 2.7 | 2.37 / 2.37 (T10/11) | 1.00 | 7.4 | -2.1 to -0.9 | yes |
| base_yaw | 14.8 | 10 | 4.97 | 14.80 | 1.76 / 2.70 | base joint | 14.8 | 9.25 | 0.0 | 15.09 / 1.63 (sacral plate / pelvis (base joint)) | 9.25 | 15.4 | -2.1 to -0.9 | yes |

Error vector: one entry per joint that twists: the nine levels T9/10..L5/S1 (driven twist minus in vivo) plus, when the option adds one, the base joint under the sacral plate (driven twist minus 0, its in-vivo value); rms_error_deg and max_error_deg are over this vector (review 2 finding 1); the *_levels_only_deg keys are the round-2 nine-level numbers.

Gait model lumbosacral twist peaks: p95 12.68 to 13.87, median 7.49 to 8.01 (reversal.json). Human thorax-pelvis each way: {"S12_1p41_self": 7.2, "S12_1p4_m_s": 7.65, "S13_1p06": 3.0} (anatomy-dynamics.md S12, S13, halved).

## Per-level twist at full drive

| Option | T9/10 | T10/11 | T11/12 | T12/L1 | L1/2 | L2/3 | L3/4 | L4/5 | L5/S1 |
|---|---|---|---|---|---|---|---|---|---|
| in vivo | 2.7 | 2.6 | 1.3 | 0.5 | 1.3 | 1.4 | 1.7 | 1.7 | 1.6 |
| cardan_junction | 2.7 | 2.6 | 1.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| cardan_junction_t12l1 | 2.7 | 2.6 | 1.3 | 0.5 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| single_joint@T9/10 | 7.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| single_joint@T10/11 | 0.0 | 7.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| single_joint@T11/12 | 0.0 | 0.0 | 7.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| single_joint@T12/L1 | 0.0 | 0.0 | 0.0 | 7.1 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| spiral_junction | 2.7 | 2.6 | 1.3 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| spiral_full | 2.7 | 2.6 | 1.3 | 0.5 | 1.3 | 1.4 | 1.7 | 1.7 | 1.6 |
| torque_shaft_full | 2.7 | 2.6 | 1.3 | 0.5 | 1.3 | 1.4 | 1.7 | 1.7 | 1.6 |
| base_yaw | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |

## Distributed options: designed free cable lengths, facet gaps, torque, sensitivity

### cardan_junction, D_keyed

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 16.4 | 17.2 | 1.36 | 29.0 | 3.85 | 0.37 | 1.35 | 1.34 | 1.18 |
| T10/11 | 18.3 | 18.3 | 1.26 | 27.9 | 4.00 | 0.45 | 1.23 | 1.36 | 1.09 |
| T11/12 | 7.0 | 19.9 | 0.65 | 28.7 | 8.00 | 0.24 | 0.72 | 0.60 | 1.03 |

Torque to full twist 10.40 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 27.30; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 11 %, x2 8 %, uniform 12 mm gaps 59 %.

### cardan_junction, B

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 2.44 | 0.00 | 1.35 | 1.35 | 1.13 |
| T10/11 | 16.7 | 18.3 | 1.26 | 27.9 | 2.53 | 0.00 | 1.30 | 1.30 | 1.11 |
| T11/12 | 8.8 | 19.9 | 0.65 | 28.7 | 5.06 | 0.00 | 0.65 | 0.65 | 1.06 |

Torque to full twist 6.58 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 26.26; friction per level 2.77 (stick band per level up to 1.14 deg = 42 % of that level's range; torque dead band at reversal 5.55). Largest share error at half range: preload x0.5 0 %, x2 0 %, uniform 12 mm gaps 63 %; keyed-ring bracket: torque 14.59.

### cardan_junction, K

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 3.20 | 0.00 | 1.35 | 1.35 | 1.10 |
| T10/11 | 16.5 | 18.3 | 1.26 | 27.9 | 3.32 | 0.00 | 1.30 | 1.30 | 1.10 |
| T11/12 | 8.2 | 19.9 | 0.65 | 28.7 | 6.64 | 0.00 | 0.65 | 0.65 | 1.10 |

Torque to full twist 8.63 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 25.53; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 0 %, x2 0 %, uniform 12 mm gaps 69 %.

### cardan_junction_t12l1, D_keyed

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 16.4 | 17.2 | 1.36 | 29.0 | 3.85 | 0.37 | 1.25 | 1.27 | 1.09 |
| T10/11 | 18.3 | 18.3 | 1.26 | 27.9 | 4.00 | 0.45 | 1.14 | 1.29 | 1.00 |
| T11/12 | 7.0 | 19.9 | 0.65 | 28.7 | 8.00 | 0.24 | 0.66 | 0.57 | 0.95 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 10.57 | 0.19 | 0.50 | 0.42 | 0.50 |

Torque to full twist 10.40 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 27.30; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 100 %, x2 67 %, uniform 12 mm gaps 100 %.

### cardan_junction_t12l1, B

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 2.44 | 0.00 | 1.31 | 1.31 | 1.04 |
| T10/11 | 16.7 | 18.3 | 1.26 | 27.9 | 2.53 | 0.00 | 1.26 | 1.26 | 1.03 |
| T11/12 | 8.8 | 19.9 | 0.65 | 28.7 | 5.06 | 0.00 | 0.63 | 0.63 | 0.98 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 9.02 | 0.00 | 0.35 | 0.35 | 0.50 |

Torque to full twist 6.58 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 26.26; friction per level 2.77 (stick band per level up to 1.14 deg = 62 % of that level's range; torque dead band at reversal 5.55). Largest share error at half range: preload x0.5 41 %, x2 41 %, uniform 12 mm gaps 100 %; keyed-ring bracket: torque 14.59.

### cardan_junction_t12l1, K

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 3.20 | 0.00 | 1.25 | 1.25 | 1.01 |
| T10/11 | 16.5 | 18.3 | 1.26 | 27.9 | 3.32 | 0.00 | 1.21 | 1.21 | 1.02 |
| T11/12 | 8.2 | 19.9 | 0.65 | 28.7 | 6.64 | 0.00 | 0.60 | 0.60 | 1.02 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 8.32 | 0.00 | 0.48 | 0.48 | 0.50 |

Torque to full twist 8.63 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 25.53; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 93 %, x2 93 %, uniform 12 mm gaps 100 %.

### spiral_junction, D_keyed

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 16.4 | 17.2 | 1.36 | 29.0 | 3.85 | 0.37 | 1.35 | 1.34 | 1.18 |
| T10/11 | 18.3 | 18.3 | 1.26 | 27.9 | 4.00 | 0.45 | 1.23 | 1.36 | 1.09 |
| T11/12 | 7.0 | 19.9 | 0.65 | 28.7 | 8.00 | 0.24 | 0.72 | 0.60 | 1.03 |

Torque to full twist 10.40 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 27.30; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 11 %, x2 8 %, uniform 12 mm gaps 59 %.

### spiral_junction, B

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 2.44 | 0.00 | 1.35 | 1.35 | 1.13 |
| T10/11 | 16.7 | 18.3 | 1.26 | 27.9 | 2.53 | 0.00 | 1.30 | 1.30 | 1.11 |
| T11/12 | 8.8 | 19.9 | 0.65 | 28.7 | 5.06 | 0.00 | 0.65 | 0.65 | 1.06 |

Torque to full twist 6.58 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 26.26; friction per level 2.77 (stick band per level up to 1.14 deg = 42 % of that level's range; torque dead band at reversal 5.55). Largest share error at half range: preload x0.5 0 %, x2 0 %, uniform 12 mm gaps 63 %; keyed-ring bracket: torque 14.59.

### spiral_junction, K

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 3.20 | 0.00 | 1.35 | 1.35 | 1.10 |
| T10/11 | 16.5 | 18.3 | 1.26 | 27.9 | 3.32 | 0.00 | 1.30 | 1.30 | 1.10 |
| T11/12 | 8.2 | 19.9 | 0.65 | 28.7 | 6.64 | 0.00 | 0.65 | 0.65 | 1.10 |

Torque to full twist 8.63 (gaps inside window: True); drive torque with the 16.9 load and pivot friction 25.53; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 0 %, x2 0 %, uniform 12 mm gaps 69 %.

### torque_shaft_full, D_keyed

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 16.4 | 17.2 | 1.36 | 29.0 | 3.85 | 0.37 | 1.15 | 1.42 | 1.09 |
| T10/11 | 18.3 | 18.3 | 1.26 | 27.9 | 4.00 | 0.45 | 1.04 | 1.44 | 1.01 |
| T11/12 | 7.0 | 19.9 | 0.65 | 28.7 | 8.00 | 0.24 | 0.61 | 0.63 | 0.95 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 10.57 | 0.19 | 0.48 | 0.47 | 0.50 |
| L1/2 | 8.3 | 24.1 | 0.61 | 26.9 | 8.00 | 0.08 | 0.70 | 0.58 | 0.91 |
| L2/3 | 10.4 | 24.6 | 0.86 | 35.2 | 7.43 | 0.08 | 0.76 | 0.62 | 0.80 |
| L3/4 | 13.5 | 25.4 | 1.13 | 38.1 | 6.12 | 0.09 | 0.90 | 0.76 | 0.76 |
| L4/5 | 15.1 | 26.1 | 1.18 | 39.9 | 6.12 | 0.07 | 0.92 | 0.76 | 0.69 |
| L5/S1 | 14.1 | 27.1 | 1.07 | 38.3 | 6.50 | 0.10 | 0.85 | 0.72 | 0.69 |

Torque to full twist 10.40 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 27.30; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 92 %, x2 86 %, uniform 12 mm gaps 100 %.

### torque_shaft_full, B

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 2.44 | 0.00 | 1.33 | 1.33 | 1.23 |
| T10/11 | 16.7 | 18.3 | 1.26 | 27.9 | 2.53 | 0.00 | 1.28 | 1.28 | 1.21 |
| T11/12 | 8.8 | 19.9 | 0.65 | 28.7 | 5.06 | 0.00 | 0.64 | 0.64 | 1.15 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 9.02 | 0.00 | 0.36 | 0.36 | 0.50 |
| L1/2 | 12.6 | 24.1 | 0.61 | 26.9 | 5.06 | 0.00 | 0.64 | 0.64 | 0.81 |
| L2/3 | 16.0 | 24.6 | 0.86 | 35.2 | 4.70 | 0.00 | 0.69 | 0.69 | 0.68 |
| L3/4 | 20.3 | 25.4 | 1.13 | 38.1 | 3.87 | 0.00 | 0.84 | 0.84 | 0.65 |
| L4/5 | 23.1 | 26.1 | 1.18 | 39.9 | 3.87 | 0.00 | 0.84 | 0.84 | 0.57 |
| L5/S1 | 20.9 | 27.1 | 1.07 | 38.3 | 4.11 | 0.00 | 0.79 | 0.79 | 0.60 |

Torque to full twist 6.58 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 26.26; friction per level 2.77 (stick band per level up to 1.14 deg = 62 % of that level's range; torque dead band at reversal 5.55). Largest share error at half range: preload x0.5 44 %, x2 44 %, uniform 12 mm gaps 100 %; keyed-ring bracket: torque 14.59.

### torque_shaft_full, K

| Level | Free cable | max | Facet gap | Facet r | k N m/deg | Joint share of k | Half range @ preload x0.5 | @ x2 | @ uniform 12 mm |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 17.2 | 17.2 | 1.36 | 29.0 | 3.20 | 0.00 | 1.30 | 1.30 | 1.02 |
| T10/11 | 16.5 | 18.3 | 1.26 | 27.9 | 3.32 | 0.00 | 1.25 | 1.25 | 1.02 |
| T11/12 | 8.2 | 19.9 | 0.65 | 28.7 | 6.64 | 0.00 | 0.63 | 0.63 | 1.02 |
| T12/L1 | 6.0 | 22.7 | 0.26 | 29.8 | 8.32 | 0.00 | 0.50 | 0.50 | 0.50 |
| L1/2 | 8.6 | 24.1 | 0.61 | 26.9 | 6.64 | 0.00 | 0.63 | 0.63 | 0.98 |
| L2/3 | 10.3 | 24.6 | 0.86 | 35.2 | 6.17 | 0.00 | 0.68 | 0.68 | 0.88 |
| L3/4 | 14.3 | 25.4 | 1.13 | 38.1 | 5.08 | 0.00 | 0.82 | 0.82 | 0.77 |
| L4/5 | 17.5 | 26.1 | 1.18 | 39.9 | 5.08 | 0.00 | 0.82 | 0.82 | 0.63 |
| L5/S1 | 18.0 | 27.1 | 1.07 | 38.3 | 5.39 | 0.00 | 0.77 | 0.77 | 0.58 |

Torque to full twist 8.63 (gaps inside window: False); drive torque with the 16.9 load and pivot friction 25.53; friction per level 0.00 (stick band per level up to 0.00 deg = 0 % of that level's range; torque dead band at reversal 0.00). Largest share error at half range: preload x0.5 100 %, x2 100 %, uniform 12 mm gaps 100 %.

## Cardan shafts

### cardan_junction: joints at ['T9/10', 'T11/12'], end axis ['T11/12', 'T12/L1']

| Pose | Joint angles | Slider change | Mid-shaft off canal guide | Bend-induced twist | Transmission error over range |
|---|---|---|---|---|---|
| neutral | 3.09 / 1.90 | 0.00 | 0.18 / 0.18 | 0.000 | 0.006 |
| full forward | 6.13 / 5.27 | 2.19 | 0.48 / 0.47 | -0.073 | 0.010 |
| full back | 1.09 / 0.37 | -1.47 | 0.04 / 0.04 | 0.048 | 0.001 |
| full side | 4.18 / 3.61 | -0.02 | 0.31 / 0.31 | 0.117 | 0.008 |
| full forward + side | 6.74 / 6.11 | 2.17 | 0.54 / 0.54 | 0.013 | 0.012 |
| full forward + side + twist | 6.18 / 7.57 | 2.18 | 0.82 / 0.65 | - | - |
| full back + side | 3.04 / 3.07 | -1.49 | 0.24 / 0.24 | 0.188 | 0.003 |
| full back + side + twist | 1.17 / 5.51 | -1.48 | 0.63 / 0.40 | - | - |

| Joint | OD | L | Rated | Basis | HPC factor | Rated at angle | / 16.9 | Peak | Joint spacing | Fits length | Canal opening |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ruland US10 | 15.7 | 57.2 | 15.3 | angle and speed basis not stated | 1.12 | 17.2 | 1.01 | 76.3 | 56.6 | no | 5.1 |
| Ruland US14 | 22.1 | 76.2 | 28.2 | angle and speed basis not stated | 1.12 | 31.6 | 1.87 | 142.4 | 56.6 | no | 11.5 |
| HPC JCS02/SS | 16.0 | 58.0 | 8.6 | at 10 deg, 100 rpm (lowest listed speed) | 1.12 | 9.6 | 0.57 | - | 56.6 | no | 5.4 |

| Vertebra (US10) | Canal insc (projected) | Needed | Opening | Wall canal to 14 mm bore | after | Lamina | after |
|---|---|---|---|---|---|---|---|
| T9 | 12.8 | 17.7 | 4.9 | 6.4 | 4.0 | 5.6 | 3.1 |
| T10 | 12.7 | 17.7 | 5.0 | 6.6 | 4.1 | 4.2 | 1.8 |
| T11 | 12.8 | 17.7 | 4.9 | 6.4 | 4.0 | 5.9 | 3.5 |
| T12 | 12.6 | 17.7 | 5.1 | 5.4 | 2.9 | 6.8 | 4.2 |

Largest joint angle 7.57 (full forward + side + twist); backlash 0.93 to 1.50 deg = 14 to 23 % of the each-way range (6.6); slider -1.49 to 2.19 mm (stroke 3.68); transmission error 0.012 deg, bend-induced twist 0.188 deg.

### cardan_junction_t12l1: joints at ['T9/10', 'T12/L1'], end axis ['T12/L1', 'L1/2']

| Pose | Joint angles | Slider change | Mid-shaft off canal guide | Bend-induced twist | Transmission error over range |
|---|---|---|---|---|---|
| neutral | 3.76 / 4.85 | 0.00 | 0.34 / 0.68 / 0.34 | 0.000 | 0.010 |
| full forward | 8.00 / 0.72 | 2.91 | 0.95 / 1.89 / 0.98 | -0.073 | 0.069 |
| full back | 0.97 / 7.96 | -1.99 | 0.03 / 0.07 / 0.05 | 0.049 | 0.068 |
| full side | 5.43 / 5.93 | -0.06 | 0.61 / 1.25 / 0.64 | 0.174 | 0.021 |
| full forward + side | 8.90 / 3.52 | 2.85 | 1.08 / 2.18 / 1.14 | 0.054 | 0.074 |
| full forward + side + twist | 8.32 / 4.99 | 2.80 | 1.47 / 2.63 / 1.32 | - | - |
| full back + side | 4.06 / 8.65 | -2.05 | 0.49 / 1.03 / 0.52 | 0.256 | 0.079 |
| full back + side + twist | 2.48 / 9.35 | -2.09 | 1.06 / 1.74 / 0.81 | - | - |

| Joint | OD | L | Rated | Basis | HPC factor | Rated at angle | / 16.9 | Peak | Joint spacing | Fits length | Canal opening |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Ruland US10 | 15.7 | 57.2 | 15.3 | angle and speed basis not stated | 1.03 | 15.8 | 0.94 | 76.3 | 88.1 | yes | 6.0 |
| Ruland US14 | 22.1 | 76.2 | 28.2 | angle and speed basis not stated | 1.03 | 29.1 | 1.72 | 142.4 | 88.1 | yes | 12.4 |
| HPC JCS02/SS | 16.0 | 58.0 | 8.6 | at 10 deg, 100 rpm (lowest listed speed) | 1.03 | 8.9 | 0.53 | - | 88.1 | yes | 6.3 |

| Vertebra (US10) | Canal insc (projected) | Needed | Opening | Wall canal to 14 mm bore | after | Lamina | after |
|---|---|---|---|---|---|---|---|
| T9 | 12.8 | 17.7 | 4.9 | 6.4 | 4.0 | 5.6 | 3.1 |
| T10 | 12.7 | 17.7 | 5.0 | 6.6 | 4.1 | 4.2 | 1.8 |
| T11 | 12.8 | 17.7 | 4.9 | 6.4 | 4.0 | 5.9 | 3.5 |
| T12 | 12.6 | 17.7 | 5.1 | 5.4 | 2.9 | 6.8 | 4.2 |
| L1 | 11.7 | 17.7 | 6.0 | 4.9 | 1.9 | 7.0 | 4.0 |

Largest joint angle 9.35 (full back + side + twist); backlash 0.93 to 1.50 deg = 13 to 21 % of the each-way range (7.1); slider -2.09 to 2.91 mm (stroke 4.99); transmission error 0.079 deg, bend-induced twist 0.256 deg.

### torque_shaft_full: Cardan chain

| Joint | Joints at | n | Largest angle | Rated at angle | Load | Slider per segment | Shaft off canal | Backlash | Canal opening | Levels with no joint |
|---|---|---|---|---|---|---|---|---|---|---|
| Ruland US10 | T9/10, T12/L1, L5/S1 | 3 | 34.8 | 5.8 | 27.3 | -2.1..2.9 / -9.1..21.5 | 17.4 | 1.4 to 2.2 | 7.0 | T10/11, T11/12, L1/2, L2/3, L3/4, L4/5 |
| Ruland US14 | T9/10, T12/L1, L5/S1 | 3 | 34.8 | 10.7 | 27.3 | -2.1..2.9 / -9.1..21.5 | 17.4 | 1.4 to 2.2 | 13.4 | T10/11, T11/12, L1/2, L2/3, L3/4, L4/5 |

### torque_shaft_full: bought flexible shaft

| Shaft | Core | Min bend r | Torque range | Load | Canal smallest bend r (any full pose) | OK | Wind-up at load (same / opposite) | Canal opening | Source |
|---|---|---|---|---|---|---|---|---|---|
| HPC FDS9 | 9.52 | 200 | 13.0 to 28.0 | 27.3 | 107 | no | 22.8 / 47.8 | 4.8 | twist-hardware.md FS1 |
| HPC FDS13 | 12.70 | 250 | 23.0 to 56.0 | 27.3 | 107 | no | 8.3 / 15.2 | 8.0 | twist-hardware.md FS2 |
| McMaster 5/8 in | 15.90 | 305 | 17.9 to 26.6 | 27.3 | 107 | no | unsourced | 11.2 | twist-hardware.md FS4 |

Canal path 277.9 mm.

## Single twist joint

| Level | Family | Twist | Disc space | Pitch | Body height | Stack | Endplate d x w | Fits plan (42 mm OD) | e at governing | Ring kern | Facet gap | Drive torque |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | D_keyed | 7.1 | 5.9 | 27.5 | 21.4 | 12.2 | 28.8 x 31.5 | no | 15.6 | 8.4 | 3.59 | 40.6 |
| T9/10 | B | 7.1 | 5.9 | 27.5 | 21.4 | 0.0 | 28.8 x 31.5 | yes | - | - | 3.59 | 44.5 |
| T9/10 | K | 7.1 | 5.9 | 27.5 | 21.4 | 0.0 | 28.8 x 31.5 | yes | - | - | 3.59 | 49.4 |
| T10/11 | D_keyed | 7.1 | 6.5 | 29.1 | 22.4 | 12.2 | 29.5 x 31.5 | no | 17.9 | 8.4 | 3.45 | 40.9 |
| T10/11 | B | 7.1 | 6.5 | 29.1 | 22.4 | 0.0 | 29.5 x 31.5 | yes | - | - | 3.45 | 44.8 |
| T10/11 | K | 7.1 | 6.5 | 29.1 | 22.4 | 0.0 | 29.5 x 31.5 | yes | - | - | 3.45 | 49.3 |
| T11/12 | D_keyed | 7.1 | 6.9 | 30.8 | 23.6 | 12.2 | 29.8 x 32.8 | no | 20.4 | 8.4 | 3.55 | 42.1 |
| T11/12 | B | 7.1 | 6.9 | 30.8 | 23.6 | 0.0 | 29.8 x 32.8 | yes | - | - | 3.55 | 46.0 |
| T11/12 | K | 7.1 | 6.9 | 30.8 | 23.6 | 0.0 | 29.8 x 32.8 | yes | - | - | 3.55 | 49.3 |
| T12/L1 | D_keyed | 7.1 | 7.5 | 34.6 | 27.6 | 12.2 | 28.8 x 34.0 | no | 23.2 | 8.4 | 3.69 | 47.5 |
| T12/L1 | B | 7.1 | 7.5 | 34.6 | 27.6 | 0.0 | 28.8 x 34.0 | yes | - | - | 3.69 | 51.7 |
| T12/L1 | K | 7.1 | 7.5 | 34.6 | 27.6 | 0.0 | 28.8 x 34.0 | yes | - | - | 3.69 | 46.4 |

Tendons passing T9/10 at the full single-joint twist (D_keyed levers):

| Tendon | Radius | Free length | Lateral offset | Kink | Length change | Added tension | Preload |
|---|---|---|---|---|---|---|---|
| back | 33.5 | 12.0 | 4.16 | 19.1 | 0.699 | 1215 | 498 |
| back | 33.5 | 17.2 | 4.16 | 13.6 | 0.495 | 860 | 498 |
| front | 20.5 | 12.0 | 2.54 | 11.9 | 0.266 | 462 | 750 |
| front | 20.5 | 17.2 | 2.54 | 8.4 | 0.186 | 324 | 750 |
| side | 21.4 | 12.0 | 2.65 | 12.4 | 0.288 | 501 | 600 |
| side | 21.4 | 17.2 | 2.65 | 8.7 | 0.202 | 352 | 600 |

Sheaf on the axis: pure twist 7.1 deg over the disc space (1.20 deg/mm); in the canal: 2.45 mm lateral at 19.8 mm.

## Spiral tendons

| Option | Turns | Length | Helix angle | N mm per N | T for 16.9 | T for 16.9 + elastic | Added squeeze | Capstan loss % (helix) | % (lead's rule) | % helix + full bend | Common dL full fwd | Induced twist full side, pair held | Crossings behind the body wall |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| spiral_junction | 0.25 turn | 85.4 | 24.7 | 10.45 | 1618 | 2614 | 2375 | 6.4 | 14.5 | 7.4 | 0.07 | 12.39 | none |
| spiral_junction | 0.5 turn | 85.4 | 42.6 | 16.92 | 999 | 1613 | 1187 | 19.2 | 27.0 | 20.1 | 0.11 | 5.54 | T11/12 |
| spiral_full | 0.25 turn | 294.3 | 7.6 | 3.31 | 5111 | 8257 | 8184 | 2.1 | 14.5 | 11.3 | 6.15 | 219.26 | none |
| spiral_full | 1 turn | 294.3 | 28.1 | 11.77 | 1436 | 2319 | 2046 | 25.6 | 46.7 | 32.7 | -0.35 | -17.21 | T12/L1, L1/2, L2/3 |

Lead's hand check (r 25, 265 mm): quarter turn 3.67 N mm/N, 4.61 kN; full turn 1.33 kN, capstan loss 27.4 % with wrap = sin(helix angle) x turn angle, 46.7 % with wrap = turn angle (the lead's).

## Ranking rows (not collapsed; best per row)

| Row | cardan_junction | cardan_junction_t12l1 | single_joint@T9/10 | single_joint@T10/11 | single_joint@T11/12 | single_joint@T12/L1 | spiral_junction | spiral_full | torque_shaft_full | base_yaw | Best |
|---|---|---|---|---|---|---|---|---|---|---|---|
| m3 distribution RMS error, deg | 1.17 | 1.15 | 2.11 | 2.15 | 2.58 | 2.81 | 1.17 | 0.00 | 0.00 | 4.97 | spiral_full, torque_shaft_full |
| m3 distribution max error, deg | 1.70 | 1.70 | 4.40 | 4.50 | 5.80 | 6.60 | 1.70 | 0.00 | 0.00 | 14.80 | spiral_full, torque_shaft_full |
| m3 largest single-level twist / in vivo | 1.00 | 1.00 | 2.63 | 2.73 | 5.46 | 14.20 | 1.00 | 1.00 | 1.00 | 9.25 | cardan_junction, cardan_junction_t12l1, spiral_full, spiral_junction, torque_shaft_full |
| m3 rib 10 rotation minus in vivo 2.7, |deg| | 0.00 | 0.00 | 4.40 | 2.70 | 2.70 | 2.70 | 0.00 | 0.00 | 0.00 | 2.70 | cardan_junction, cardan_junction_t12l1, spiral_full, spiral_junction, torque_shaft_full |
| m3 visible step / in vivo | 1.00 | 1.00 | 2.63 | 2.73 | 5.46 | 14.20 | 1.00 | 1.00 | 1.00 | 9.25 | cardan_junction, cardan_junction_t12l1, spiral_full, spiral_junction, torque_shaft_full |
| walking: driven each way vs p95 | 7.27 | 6.77 | 6.77 | 6.77 | 6.77 | 6.77 | 7.27 | 0.00 | 0.00 | 0.00 | base_yaw, spiral_full, torque_shaft_full |

Order per row, best first:

- m3 distribution RMS error, deg: spiral_full 0.00, torque_shaft_full 0.00, cardan_junction_t12l1 1.15, cardan_junction 1.17, spiral_junction 1.17, single_joint@T9/10 2.11, single_joint@T10/11 2.15, single_joint@T11/12 2.58, single_joint@T12/L1 2.81, base_yaw 4.97
- m3 distribution max error, deg: spiral_full 0.00, torque_shaft_full 0.00, cardan_junction 1.70, cardan_junction_t12l1 1.70, spiral_junction 1.70, single_joint@T9/10 4.40, single_joint@T10/11 4.50, single_joint@T11/12 5.80, single_joint@T12/L1 6.60, base_yaw 14.80
- m3 largest single-level twist / in vivo: cardan_junction 1.00, cardan_junction_t12l1 1.00, spiral_full 1.00, spiral_junction 1.00, torque_shaft_full 1.00, single_joint@T9/10 2.63, single_joint@T10/11 2.73, single_joint@T11/12 5.46, base_yaw 9.25, single_joint@T12/L1 14.20
- m3 rib 10 rotation minus in vivo 2.7, |deg|: cardan_junction 0.00, cardan_junction_t12l1 0.00, spiral_full 0.00, spiral_junction 0.00, torque_shaft_full 0.00, base_yaw 2.70, single_joint@T10/11 2.70, single_joint@T11/12 2.70, single_joint@T12/L1 2.70, single_joint@T9/10 4.40
- m3 visible step / in vivo: cardan_junction 1.00, cardan_junction_t12l1 1.00, spiral_full 1.00, spiral_junction 1.00, torque_shaft_full 1.00, single_joint@T9/10 2.63, single_joint@T10/11 2.73, single_joint@T11/12 5.46, base_yaw 9.25, single_joint@T12/L1 14.20
- walking: driven each way vs p95: base_yaw 0.00, spiral_full 0.00, torque_shaft_full 0.00, cardan_junction_t12l1 6.77, single_joint@T10/11 6.77, single_joint@T11/12 6.77, single_joint@T12/L1 6.77, single_joint@T9/10 6.77, cardan_junction 7.27, spiral_junction 7.27

## Mechanical verdict per option

- **cardan_junction** (round 1's shaft, T9/10..T11/12): distribution matches in vivo on the three driven levels and leaves T12/L1 and the lumbar at zero (RMS 1.17 deg); 6.6 deg each way is 6.1 to 7.3 short of the gait p95. The joint spacing T9/10 to T11/12 is 56.6 mm against 67.2 needed for two US10 joints and a slider: it does not fit. Worst operating angle 7.57 deg (with twist), US10 rated 17.2 N m there if HPC's angle rule applies (basis unstated) against a drive torque of 27.3 N m (D_keyed); every sourced joint needs the canal opened by about 5.1 mm, leaving 1.8 mm of lamina at the thinnest. Backlash 0.93 to 1.50 deg (14 to 23 % of the range). Slider stroke 3.68 mm.
- **cardan_junction_t12l1**: adds T12/L1's 0.5 deg and makes the spacing fit (88.1 mm), at a worst joint angle of 9.35 deg and a 6.0 mm opening at L1; T12/L1's 0.5 deg needs a free cable shorter than the 6 mm minimum, so its share is set by its facet, not its stiffness.
- **single_joint**: RMS 2.11 (T9/10) to 2.81 (T12/L1) deg, ahead of base_yaw's 4.97 once its base joint is in the error vector; 7.1 deg at one level is 2.63 to 14.20 x the in-vivo level, a 6.0 mm spinous step at T9/10, and rib 10 turns 7.1 deg (vivo 2.7) at T9/10 or 0 elsewhere. D_keyed needs a thrust pair whose 42 mm OD does not fit the 28.8 x 31.5 mm endplate; one row would lift off at the governing moment (e 15.6 mm against a 8.4 mm kern), so the stack is a clamped pair, 12.2 mm high. B needs no bearing: its pivot twists, so the level is an opened facet plus a drive. Tendons crossing a 7.1 deg level at 12 mm free length kink up to 19.1 deg and gain up to 1215 N.
- **spiral_junction**: the junction run is only 85.4 mm, so a quarter turn at r 25 gives 10.45 N mm/N (2614 N with the elastic torque); but a full side bend with the pair held demands 12.4 deg of twist, so the pair cannot be held across side bend without its own compensation. Distribution as cardan_junction.
- **spiral_full**: matches in vivo at every level at full drive and covers the gait p95, but a quarter turn over 294.3 mm needs 8.26 kN (adding about that to the squeeze) and a full turn 2.32 kN with 33 % capstan loss at full bend, and a full turn crosses the canal and the posterior elements at r 25. Not buildable as drawn.
- **torque_shaft_full**: best on distribution (every level by its own stiffness to its facet, in vivo at full drive) and covers the gait p95. A Cardan chain cannot place a joint at each level (sourced joints 57.2 to 76.2 mm long, pitches 27.5 to 37.1): with 3 joints the worst angle is 34.8 deg and the shaft leaves the canal line by 17.4 mm. The sourced flexible shafts need a 200 to 305 mm bend radius against 107 mm in the canal at full range, and wind up 8.3 to 47.8 deg at the load (unit uncertain). No sourced part makes this option today.
- **base_yaw**: simplest and best on walking range and service; on likeness RMS 4.97 deg and max error 14.80 deg over ten joints (the base joint counted against 0 in vivo), rank 10 of 10 on RMS; no vertebral level twists, rib 10 does not move, and the whole 14.8 deg appears as a 15.1 mm step between L5 and the sacrum (9.2 x in vivo). The bearing carries the trunk's bend moments; its moment rating is unsourced.
- **Family notes**: B's pivot friction (2.77 N m per level) against its cable-only twist stiffness leaves a stick band up to 1.14 deg per level (42 % of a level's range) in every distributed option: the distribution is not deterministic in B. D_keyed's disc carries 24 to 45 % of the junction levels' twist stiffness, so its share drifts 11 % at half preload; B and K (cables only) do not drift with preload.

