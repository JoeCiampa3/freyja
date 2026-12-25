# dg-013-spine-construction: Athena review 2 (commit cf7886c6)

## Bottom line

- Arithmetic reproduces exactly. The headline verdict does not.
- **A bushed ear passes reach, canal and cable factor at 10 mm**, using the package's own kind `bush50` (8 mm plain bush, 1.0 mm aluminium wall) and its own functions: reach 9.90 mm, canal 1.13 mm from the bush (0.13 mm from the ear's outer face), cable factor 4.035, stiffness kept 0.57, skin 20.2 mm, 3 flares short, 0 pad overlaps. So C8 and C26 ("Disproven at 10 mm for any boss that carries a bush") are false.
- Cause: `round2.py::one_kind` solves three back spacings, sorts them by largest minimum lever and joins only the last one (`backs[-1]`). The others are discarded before any canal, reach or cable check. For `bush50` at 10 mm it kept uniform 12 mm (factor 3.81) and dropped the per-level spacing (4.028).
- The same selection rule caused C18: the picks use a 9 mm back pair. At 12 or 13 mm the pads clear.
- This does not make anything "promising": flares (S6) still fail, and the 1.0 mm aluminium wall is not strength-checked. The cable margin is 0.9 %.

## What I ran

All in a copy inside the scratch directory, removed afterwards.

- `search, layouts, mouths, final, loadpath, ears, extras, round2, frontier` from a cache-free copy: all nine JSON files match the committed ones (0 differences over 1e-3). `tests/`: 120 passed.
- Back-spacing probe: `floor_spacing`, `search.solve_group` for back (per-level, uniform 9 to 13), front and side; `layouts.RHO_GRID`, `zigzag_cap`, exact reach, `canal_gap`, `load_score`, `mouths.one`, `conlib.skin`.

| kind, allowance | back spacing | admissible ratios | best cable factor | reach / canal (bush), mm |
|---|---|---|---|---|
| bush50, 10 | per-level | 8 | 4.028 | 9.97 / 1.27 |
| bush50, 10 | 13 mm | 8 | **4.035** | 9.90 / 1.13 |
| bush55, 10 | per-level (only one feasible) | 6 | 3.798 | 9.93 / 1.06 |
| print55, 10 | per-level (only one feasible) | 0 | - | - |
| print55, 11 | per-level, 13 mm | 0 | - | - |
| bush55, 11 | 12 mm | 9 | 4.170 (pick: 4.086) | 10.91 / 1.13, pads 0 of 9 |

- Ear wall against the canal. `canal_gap` measures from `r_metal` (the bush), not from the ear. Measured from the ear's outer face, the picks give: bushed ear (r 5.5) -0.44 mm, under 1.0 mm at 6 levels and inside the canal at 3; bushless ear (r 4.0) +0.03 mm. This is within the approved S3 wording (bush to canal) only if the ear is trimmed flat on the canal side. No claim says so and S1 draws it round. I reran `round2` with `r_metal = r_end` (no trimming):

| kind | smallest allowance, untrimmed ear | package |
|---|---|---|
| bush55 (1.5 mm wall) | 12 mm (at 10: back infeasible; at 11: no ratio) | 11 |
| bush50 (1.0 mm wall) | 11 mm (this run kept the same one-spacing rule) | 11 |
| liner40 | 10 mm (reach 9.98, factor 4.04, spacing 12 mm) | 10 |

- M3 screws, exact search for four positions 8 mm apart on each of the 18 faces (`ears.py` rules): 11 faces are short, exactly T9/10 to L1/2 both faces plus L2/3 upper. The greedy 12 overcounts by one; the T9 to L2 conclusion holds.
- Load path rows, round 3: at L5 (worst vertebra) stops 17.01 N m, friction 16.70 N m.
- Load path on the three picks (not in the package): 38.2, 38.6, 40.3 N m (factored 57.4, 57.8, 60.5). Same conclusion as round 3.

## Ticket items the claims do not deliver

Not verdicts on claims.

- **Disproven output.** The ticket asks for the smallest allowance level by level and its Harmonia litres. C26 gives one number for the column.
- **Problem 2.** Per-level boss reach relative to vertebra size is in the data, not in any claim.
- **Frozen records.** Every moved-in layout changes the L4/5 levers of accepted record 0056 D2 (48.80 / 27.82 / 31.30 mm). C25 reports the change but does not say it crosses a frozen record and so needs Joe to supersede it.
- **Head nod.** `load_score` computes round 3's nod check and no claim reports it. All picks fail it (walk p95 sealed 2.93 to 3.29 deg against a 1.0 deg bar; round 3 itself 1.78 sealed, 5.33 unsealed). Sealed nod gets 65 to 85 % worse than round 3; unsealed gets better.
- **Problem 7.** Side-cable angle and bearing load are still not given (C24 says so).
- **Cable factor.** Every pass at 4.0 to 4.2 uses a `fetch-summary` breaking load (8.34 kN) with no terminal efficiency.

## Checks that would settle the open question

1. Rerun `round2.py` joining every feasible back spacing (and searching spacing jointly with the ratio), for all kinds and allowances, then re-pick on flares and pads too.
2. Fix the S3 convention for ears (trimmed or round, and the minimum ear wall), then apply it to S1 and S3.
3. A bearing and ring-stress check of the 1.0 mm ear under the mouth force.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: canal -1.17 mm, cable factor 4.63, pivot load 3695 N. |
| C2 | upheld | Rerun: 18.5 mm; the 0.6 mm difference is stated as unexplained. |
| C3 | upheld | Rerun: 5 flares, 8 of 9 pads, 2.09 mm. |
| C4 | upheld | 33.55 / 48.8 mm, shares 1.14 / 1.39 / 1.29, L2 18.5 reproduce. "Shrinks bottom to top" fails at the bottom level: L5/S1 is 45.4 mm, under L4/5 and L3/4. |
| C5 | upheld | Rerun: 11.3, 5.4, 11.8 mm. Linear-blend skin, as stated. |
| C6 | upheld | Rerun: 0.031 L, 0.136 and 0.273 L. Cylinder volume and bone-offset shell only, as stated. |
| C7 | upheld | Rerun: 17.0 mm. |
| C8 | refuted | `bush50` (bushed ear, 1.0 mm wall) passes at 10 mm: reach 9.90, canal 1.13, factor 4.035. round2 discarded that back spacing before testing it. Separately, an untrimmed 1.5 mm ear needs 12 mm, not 11. |
| C9 | weakened | 9.93 mm / 3.80 / 0.52 reproduce for the 1.5 mm wall only; the 1.0 mm bushed ear clears the cable bar at 10 mm. The 8.8 mm floor assumes the ear is trimmed at the canal; round ear floor is 10.0 mm. |
| C10 | upheld | 0 admissible ratios at 10 and 11 mm, also with the other back spacings I tried. |
| C11 | weakened | Numbers reproduce, but from wall-less first-run geometry with doubled mouths not modelled; "does not rescue 10 mm" is not tested, and a 4 mm bushed ear does reach 10 mm (C8). |
| C12 | weakened | Rerun matches (10.98, 1.06, 4.09, 0.68). The 1.06 mm is bush to canal; the drawn 5.5 mm ear is 0.44 mm inside the canal unless trimmed, which is not stated. |
| C13 | weakened | Numbers reproduce (9.91, 1.03, 4.03, 0.67). "The only construction found inside 10 mm" is false: `bush50` also passes. Ear face to canal is 0.03 mm. |
| C14 | upheld | Rerun: 12.00, 4.17, 0.70, 12.1. Zero reach margin. |
| C15 | upheld | Rerun: 0.74 / 0.82 / 0.86 and 4.37 / 4.58 / 4.63. |
| C16 | upheld | Every round2 row has 3 or 4 short flares; picks 3; round 3 has 5. |
| C17 | upheld | Rerun: 3.4, 13.0, 12.1, 13.3 mm; no row is inside its allowance with the all-round bell, a stated overestimate. |
| C18 | refuted | "Moving does not fix it; the pad backing has to change": the overlap is set by the 9 mm back pair. A passing 5.5 mm bushed ear at 11 mm with 12 mm spacing has 0 of 9 overlaps (factor 4.17, reach 10.91); at 10 mm the 1.0 mm ear with 13 mm also has 0. |
| C19 | upheld | Rerun: 8 of 36 back arms, 6.3 mm, 2 over at 329 MPa; side 6.2 mm / 130 MPa. |
| C20 | weakened | 39.2 / 58.8 N m reproduce, but `loadpath.py` covers T10 to L5 only (`range(1, 9)`); T9 and the sacrum, which the ticket names, are not computed. |
| C21 | weakened | "Friction is the largest part at each vertebra" is false at L5, the worst one: stops 17.0 against friction 16.7 N m. The 0.22 is a test bar, not a measurement. |
| C22 | upheld | Rerun: 50 (cited), 19, 27 N m against 39.2 and 58.8. |
| C23 | upheld | Exact search: 11 of 18 faces short, all T9 to L2 included. The greedy 12 is one high. |
| C24 | upheld | 18.1 / 41.2 / 30.6 mm and 1.43 reproduce; a scaling only, as stated. "4.5 cable diameters" is radius over d. |
| C25 | upheld | Levers match record 0056 D2 and the picks; phase A has no cables. "Turns the printed bosses into plate ears" does not apply to the 12 mm printed pick. |
| C26 | refuted | A bushed ear meets the ticket's words at 10 mm (see C8), so "Disproven at 10 mm for any boss that carries a bush" and "11 mm for a bushed metal plate ear" are both false; the per-level allowance the ticket asks for is absent. |
