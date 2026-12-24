# dg-015-hips-spine-base: Athena review 2

Commit under review: f35f978249be8a479fab265a1344a5eac10c6c15.

## Bottom line

- Every script reproduces: all JSON in `data/` is byte-identical on rerun. The errors are in what the searches did not try.
- **The AKE90-8 with its plate and 25 mm drum does fit at 53.3 mm joint rooms.** C1 and C2 drew the drum at the motor's 113.5 mm diameter and then reported "no place". Drawn as the package itself sizes it (30 x 25), it fits in all three axis directions. This holds for one motor. It does not give two.
- **The side screw drive passes loads in line on the sourced 4 mm screw** (two RO60 lite, u 0.889, a row in the package's own `spine_drives.json`). C14 and C24 say no in-line form does. The side drive on the sourced screw misses by 4.8 mm, not 9.8.
- C24's one "change that closes a drive" is a 70 mm motor housing round a 70.5 mm rotor.
- I found no layout where the two spine drives fit together, and none where either fits alone at 53.3 mm. The "disproven" verdict is not overturned. Its margins and its list of smallest changes are wrong in places.

## Method

Scratch venv (numpy 2.4.6, scipy 1.17.1), envelope cache rebuilt with `fy envelope build`, my own room field under a scratch TMPDIR.

| script | result |
|---|---|
| `roomfield`, `cases` (and `--bands`), `shaftmap`, `refine`, `closers`, `pairs`, `spineloads`, `hiploads` | JSON byte-identical |
| `arcsweep` | numbers as claimed |

`slots.json` is no longer stale (review 1's finding is fixed). Added checks: exact distances (not the 4 mm field) for every fit I assert; finer and wider searches using the package's own `room()`, `self_gap()`, `fe_band`, `side_band`; an independent finite-difference check of C16.

## Findings

### 1. Hip motor with drum (C1, C2, C18, C21)

`roomfield.SIZES` draws "plate and a 25 mm drum" as one 113.5 x 74.5 cylinder and calls it "an upper bound on the stack's room". An upper bound cannot support "no place". I drew plate 113.5 x 6, can 107.5 x 43.5, drum 30 x 25 (the source line's own "30 x 25 drum"; `refine.thigh_parts` draws exactly these three). Same rules, 53.3 mm joint rooms, perineum floor, exact distances:

| axis | stack middle (x, y, z) | smallest margin |
|---|---|---|
| across the body | (-42, -8.5, -59.5) | +0.83 (+0.83 with 1.5 mm surface sampling) |
| upright | (-46, 0, -44.5) | +0.58 (-0.02 on the fall room at 1.5 mm sampling: a fraction of a mm of shift) |
| fore and aft | (40.5, -1.5, -33) | +0.13 |

A 44 mm drum still fits upright and fore and aft (+0.70, +0.06 on the field). At 45 mm joint rooms the across-body stack has +5.7. So "with a 25 mm drum no place on any axis (best -8.4)" and "0 places at 45 mm" are both false.

The plated motor without drum also fits upright (-43, 0, -31.5): exact +0.47. C1's "upright none (-0.8)" is the 6 mm scan step, the same artefact review 1 found in C18.

In the thigh, the stepped stack with the 35.3 mm drum has +7.4 (exact), and +4.6 to +6.4 with drum diameters of 44 to 60. C18's "-2.93, does not fit" is false. Its "+0.85 fits" is a low bound (+10.3 stepped).

Limits: one motor, on or near the midline, so two hips still cannot both have one in the pelvis. No wheel, rope path or bearing is drawn. The joint room still matters to the margin, but it does not "decide" these motors.

### 2. In line on the sourced screw (C14, C20, C24)

`data/spine_drives.json`, side, 45 mm arc, 2 x RO60 lite, in line, lead 4 mm: **u 0.889** at 48 V and 43.2 V. The fit for that motor (80 x 48, the package's "two RO60 lite stacked" housing) was never searched; `refine` and `closers` use 80 x 30 for the side. Forward-back also has an in-line row that passes at 2.5 mm, not 2 mm (40 mm arc, one RI85, 0.991; fit not checked, and probably worse).

### 3. Side drive misses (C13, C20, C24)

| form | arc, motor | shaft (x, z) | settings | slack | loads |
|---|---|---|---|---|---|
| in line, 4 mm lead | 45, 80 x 48 (two kits) | (-40, -70) | psi 80, arc front, motor end +1, radial | -4.84 | 0.889 |
| belt 2:1 | 50, 80 x 30 (one kit) | (-5, -45) | psi 348, arc rear, motor end +1, motor fore, radial | -5.88 | 0.842 |

The package's figure for "loads pass on the sourced screw" is -9.8. `refine` stops the side arcs at 45 and only searches near the map's best point. The motor and belt clear the arc's swept wedges by more than 12 mm in both.

In line with 80 x 30 I got -3.26 (claim -3.2). Forward-back alone: -2.0 in line and -5.2 on a belt (claims -1.7 and -5.6). Those agree.

### 4. The pair (C23)

A random-restart climb over the two drives together (same `room()`, `pairs.gap()`, `self_gap()`, 53.3 mm, compact set), about 9 minutes each:

- package's own arcs (forward-back 40/50, side 35/45): **-13.24** (forward-back shaft (45, -75), side (-45, -90)); it was still improving.
- with a 25 mm side arc added (loads not established for it): -11.94.

C23 says -14.7. The search is not exact: it keeps 12 layouts per shaft place, at 20 degree steps and y0 of -6, 0, 6. The conclusion "do not fit together" survives; the number does not. The second half (today's places, -21.7 at every room size) reproduces.

### 5. Smallest changes (C24)

- (3): a "forward-back motor housing 70 mm across" closes by +0.2. The motor is two RO60 lite kits, outer diameter **70.5 mm** (`catalog/actuators/cubemars-ro60-kv115-lite.md`). The housing is smaller than the rotor. At 74 mm (1.75 mm wall) it misses by 1.3.
- (2): "a 2 mm lead screw: needed for any in-line form" is false (finding 2).
- "No change tried closes the side drive": true of my searches too.
- (1) reproduces (6.7 and 10.8 mm). Tendons to a moved shaft are undrawn, as said.
- The ticket asks for the smallest change "to a part, a load or a spec". No load change was tried or offered.

### 6. Cable stages (C4 to C8)

`fe_set` and `side_set` fix the centre distance at its minimum, so "lower bound" needed a check. I varied the extra distance (3, 30, 60, 100, 150 mm) at 5 degree steps: the minimum is best (-22.54 at 4:1, -25.65 at 5.65:1, -19.47 side). The claims hold.

### 7. Hips and loads

- C16: the script's power assertion holds by construction for any M = B^-1 A, so it checks nothing about A or B. My check does: central differences of the new angles against the mapped rates give 0.030 rad/s maximum error, the same as the source data's own 0.031. Upheld.
- C17: reproduced. The quoted ratio 3.2 does not close at 43.2 V (u 3.15), and nothing closes on the filtered basis.
- C9, C10: reproduced. The shaft demands (294.2, 187.3 N m and the rest) come from memo 147 and a fact sheet that are not in this export. I did not verify them.
- RO60 lite ratings are for a bare frameless kit. The forward-back governing row (hold, 0.834) depends on its continuous torque in an undrawn housing.

### 8. Not said in the package

The shaft bearing loads are computed (up to 13.0 kN, tendons plus carriage, `shaft_bearing_load_n`) and never compared with a rating. Scorer line 6 names bearing loads. The NKI 25/20 rating is stated as not in the sources; C22's list of what is unchecked does not name the bearing loads. C21 and C24(4) lean on memo 153 figures that are unrefereed and not in the export.

## Not checked

Cable or band life, tool room, assembly and service, figures, frozen cable positions against memo 147 (absent). I did not read `helper-notes/`, `RESUME.md` or `tests/`. All rerun outputs, the venv and the rebuilt cache were removed or restored afterwards.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | refuted | Stepped stack with the 30 x 25 drum fits at 53.3 mm on all three axes (exact +0.83, +0.58, +0.13); plated motor also fits upright (+0.47). Holds only for the full-diameter drum envelope and the 6 mm scan. |
| C2 | refuted | Same error: stepped stack fits at 53.3 (+0.8) and 45 mm (+5.7), so it does not "gain a place only when the joint rooms shrink". |
| C3 | upheld | `slots.json` byte-identical: RI85 163, RO60 1751, stacked 506. Housings are tagged estimates. |
| C4 | upheld | -25.6 / -22.5 rerun; 5 degree search and longer centre distances find nothing better. |
| C5 | upheld | -19.5 rerun and in my finer search. |
| C6 | upheld | Rerun -23.9 and -22.4. |
| C7 | upheld | 189.2 to 200.1 and 249.5 to 266.1 against 152.8. |
| C8 | upheld | `shaftmap.json` identical: -19.2, -19.6 over 108 points. |
| C9 | upheld | Rows 0.834, 0.936, 0.997, 1.408, 0.888 at both voltages; demand inputs not verifiable from this export. |
| C10 | upheld | 5884 N, 0.516, 7.7 y, 0.50, D/d 31 recomputed; screw rating from a fetch summary, as disclosed. |
| C11 | upheld | Self-gap rule verified on the best layouts, motor and belt also clear the arc wedges; offsets 21.6 to 30 mm; guide moment disclosed as unsized. |
| C12 | upheld | -1.7 / -5.6 rerun; my search gives -2.0 in line and -5.2 on a belt. The -1.7 is on the compact set C11 calls not a design (-5.6 otherwise). |
| C13 | weakened | In line -3.2 holds; on a belt a 50 mm arc gives -5.9 (loads 0.842), not -9.8. |
| C14 | refuted | "Loads pass only on a finer screw" is false for the side: 2 x RO60 lite in line on the 4 mm screw scores 0.889 in the package's own data. |
| C15 | upheld | -8.4, -12.8, -14.0, -18.7 rerun; a 50 mm side arc at today's place does not improve them. |
| C16 | upheld | Peaks and 5.02 rad/s identical; independent finite-difference check of the mapped rates passes. |
| C17 | upheld | 0.834 direct at 48 V, 1.227 filtered, 1.335 model order, windows identical. |
| C18 | weakened | "Fits with 25 mm drum" holds (low bound); "with the 35.3 mm drum it does not (-2.93)" is false: stepped stack +7.4 exact. |
| C19 | upheld | 0.755 / 0.826, 0.556 / 0.568, 1.173 reproduce; load rows only, as stated. |
| C20 | weakened | No fit found by me either, but side -9.8 should be -4.8 to -5.9 with loads passing, pair -14.7 should be -13.2 or less, and the side does not need an unsourced lead. |
| C21 | weakened | Spine series reproduce at their fixed shaft places; "the joint room decides the hip motors with their drums" is false (finding 1). |
| C22 | weakened | What it lists is true; it omits that shaft bearing loads up to 13 kN were computed and checked against nothing. |
| C23 | weakened | Do not fit together, but the best pair is -13.2 on the package's own arcs, not -14.7; today's -21.7 reproduces. |
| C24 | refuted | The closing change (70 mm housing) is smaller than the 70.5 mm rotor; "2 mm lead needed for any in-line form" is false; no load change offered. |
