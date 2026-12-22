# dg-013-spine-construction: Athena review 1 (commit fd5276cc)

## Bottom line

- The arithmetic reproduces. The design it describes does not exist. The "plate ear" has radius 4.0 mm round an 8 mm bush, so zero wall, and it ignores the bush's 12 x 1 flange (`r3/package/scripts/detail_route.py` FLANGE_EXTRA = 4; bom.py "flanged 6 x 8 x 5, flange 12 x 1"; record 0056 D2). The lead layout's margins are 0.03 mm on reach (9.97 against 10) and 0.03 mm on canal (1.03 against 1.0), so any wall fails both.
- Three "cannot" or "misses" statements (C8, C9, C10) are wrong. They come from uniform pair spacing, and `layouts.py` only ever joins the 9 mm back row. `search.json` itself shows `ear40` and `tube40` feasible at 12 mm.
- By the approved scorer (promising = S1, S2, S3, S5, S6, S7 all pass) the lead layout fails S6 and S7. "Promising in part" is not supported. "Disproven" is not shown either.

## What I ran

All in a scratch copy, removed afterwards.

- `search`, `layouts`, `mouths`, `final`, `loadpath`, `ears`, `extras` from a deleted-cache start: all seven JSON files match the committed ones (no numeric difference over 1e-3). `tests/`: 105 passed. The `check:` lines only compare claims with the committed JSON, so the rerun is what counts.
- `final.py` with the cable-factor repair rule disabled: factor 3.924, same back levers. The hard-coded `first_run_without_cable_rule` is genuine.

## Probes

### 1. Real ear and flange on the lead levers (`conlib.reach`, exact; `canal_gap`)

| boss radius at the mouths | worst reach front / side / back, mm | tubes over 10 mm | least canal, mm |
|---|---|---|---|
| 4.0 (as claimed) | 9.36 / 9.44 / 9.97 | 0 | 1.03 |
| 5.0 (1.0 mm wall) | 10.14 / 10.37 / 10.49 | 12, on 8 vertebrae | -0.97 |
| 5.5 (1.5 mm wall, round 3's) | 10.49 / 10.85 / 10.93 | 20, on 10 vertebrae | -1.47 |
| 6.0, flange faces only | worst 10.89 | not counted | about -1 to -2 |

With r_end 5.5 the pad overlap is 8 of 9 levels, 2.09 mm: identical to round 3. With r_end 6.0 it is 8 of 9, 2.59 mm.

`ears.py` accepts arms 6 mm wide that end at an 8 mm bush hole. Arms under 8 mm: front 0/36, side 17/36, back 18/36. Arms under 11 mm (8 mm bush plus 1.5 mm each side): front 11, side 31, back 34.

### 2. Back-boss feasibility (reach and canal)

Method: set each level to the smallest lever that keeps 1.0 mm to the canal, then measure exact reach.

| boss | back pair half-spacing | worst back reach, mm |
|---|---|---|
| print55 (r 5.5), uniform | 9 to 16 mm | 10.37 to 11.81, never passes |
| print55, per level [13,10,10,8,14,15,15,14,13] | differs by level (ticket allows it) | **9.67, passes, canal 1.0** |
| ear40 (bush at every mouth), uniform | 10 mm | **9.93, passes** |
| r 5.5 ears, per level [15,13,10,8,15,12,14,8,15] | differs by level | **9.95, passes** |

The per-level layouts are geometry only. I did not check their flares, frontal-plane slant, pads or side-boss clashes. The print55 one fails S5 at the minimum-canal levers (factor 2.97 to 3.44). So C8's geometric statement is false. Whether a printed layout passes everything is untested.

### 3. The wider spacing the package computed and never scored

`ear40` (no bushless mouths) with `search.json`'s 12 mm back row, the package's own join and `load_score`: at rho 0.48, reach 9.87, canal 1.30, cable factor **4.21**, forward-back stiffness kept 0.62. At 15 mm, rho 0.48: 9.98, 1.70, 4.16, 0.59. So "no margin" is a property of the 9 mm choice, and the top-level bushless mouths (A7) are not needed for reach and canal. These have the same zero-wall fault. Flares were not checked.

### 4. Flares

The sum rule is not in the approved proposal and was introduced after 3 flares failed. The lead design has no guide part between the ears, only a 6 mm liner. 27 of 54 level-tendon rows need a flare longer than the 6 mm ear. The worst is 18.0 mm long with 3.4 mm lateral offset (L1/2 back_R, 21.1 deg, Rc 50), against r_mid 3.0 mm. None of that offset is in the reach or canal measures.

### 5. Other

- S2 on bare cable spans across the discs (the ticket names them; the package measured only the in-vertebra bosses): least skin gap 14.6 mm on round 3 and 20.8 mm on the lead, r = 2, all poses. Passes.
- C2: three stations on this scorer give 18.43 mm, not 17.9. Sampling explains 0.08 of the 0.6 mm.
- M3 packing, 400 random-order greedy trials per face: the L3 upper face (L2/3 lower) fits 4, not 3.

## Ticket items the claims do not cover

These are not verdicts on claims.

- **L4/5 bench.** The ticket requires a plain statement whether any finding changes the bench, because Joe is about to buy material. No claim says so. The lead layout moves L4/5 from 48.8 / 27.8 / 31.3 mm (record 0056 D2, frozen) to 42.1 / 18.5 / 28.6 mm, and turns printed bosses into plate ears.
- **Disproven output.** The smallest allowance per level and its Harmonia litres are not given for any layout with a real wall.
- **Problem 7.** Side-cable angle and bearing load are not reported. C24 scales pull, travel and D/d only.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: canal -1.17 mm, cable factor 4.63, pivot load 3695 N. |
| C2 | weakened | 18.5 reproduces, but the stated cause is wrong: round 3's three stations on this scorer give 18.43, not 17.9. |
| C3 | upheld | Rerun: 5 flares, 8 of 9 pads, 2.09 mm. |
| C4 | weakened | Numbers reproduce. "Worst reach at L1 and L2" is false: the data give L2 18.5, L4 17.7, L1 17.4. T9/10 to L5/S1 the lever ratio is 0.74 and the depth ratio 0.72, so the upper levers do shrink with the bone end to end. |
| C5 | upheld | Rerun: 11.3, 5.4 and 11.8 mm. The unmeasured cable spans also clear (14.6 mm). Limit: linear-blend skin. |
| C6 | weakened | 0.031 L reproduces as solid volume of the boss cylinders. It omits flanges (small), and nothing shows that solid volume is Harmonia's "whole cost" rather than a keep-out envelope. |
| C7 | upheld | Rerun: 17.0 mm with r 4.0. |
| C8 | refuted | Per-level back spacing gives a print55 layout at 9.67 mm reach with canal 1.0 (probe 2). The search tried uniform 9, 12, 15 only. Passing S5 as well is untested. |
| C9 | refuted | "Bush at every mouth misses by 0.04" holds only at 9 mm; `search.json` has `ear40` feasible at 12 and 15 mm, and 10 mm passes. The "ear" also has zero wall. |
| C10 | refuted | The cited printed rows are right, but wider spacing does help: `tube40` and `ear40` go from infeasible at 9 to feasible at 12 and 15 mm in the same file, and per-level spacing makes print55 pass. |
| C11 | weakened | Numbers reproduce (0.44 / 3.96, 0.52 / 4.34). The doubled mouths are not modelled in reach, which the claim omits. With real walls the smaller bush matters more, and 2 x 2.38 has the better cable factor (4.34 against 4.00). "Not worth it" is not established. |
| C12 | refuted | Passes only with zero ear wall and no flange. At 1.0 mm wall: reach 10.49, canal -0.97, 8 vertebrae over (probe 1). |
| C13 | upheld | 4.0007 and the 3.924 first run both reproduce. No margin on this layout. It rests on a fetch-summary breaking load (8.34 kN) with no terminal efficiency, and wider spacing gives 4.21 (probe 3). |
| C14 | upheld | Rerun: rho 0.44, 0.67 to 0.98 forward-back, 0.75 to 0.87 side. It is an EA r^2 proxy on levers that need a buildable boss (C12). |
| C15 | upheld | Rerun: least 0.84 at 12 mm and 0.88 at 14 mm. I also got cable factor 4.63 at both. Flares and ear wall are unchecked. |
| C16 | refuted | "Every flare has room" rests on a new rule that assumes a guide the design does not have. 27 of 54 rows need flares longer than the 6 mm ear. On the approved rule 3 fail. |
| C17 | refuted | 0.59 mm follows from the 4.0 radius. At 5.5 it is 2.09 mm on 8 levels, the same as round 3, and a 1.2 mm narrower backing does not clear it. |
| C18 | weakened | Numbers reproduce, but it is not an upper bound. It omits the facet twist torque (20.3 N m factored, record 0056 B4), the couple from transverse pivot shear (not computed), and twist cases. |
| C19 | upheld | Friction is 18.1 to 23.0 N m across the lead rows and the largest term on every row. |
| C20 | upheld | 26.0, 24.0 and 50 against 39.0 and 58.4 reproduce. The 50 N m is the CAD log's design figure, not recomputed. |
| C21 | weakened | The greedy count is a lower bound: the L3 upper face fits 4, so 11 of 18 faces, not 12. The conclusion for T9 to L2 holds. |
| C22 | refuted | A 6 mm arm floor cannot hold an 8 mm bush hole. 17 of 36 side arms are under 8 mm wide, and with 1.5 mm wall 11 front and 31 side arms are too narrow. |
| C23 | upheld | The negative result reproduces (8 of 36; 2 over stress at full allowance) and only gets worse with a real ear. |
| C24 | upheld | Round 3 sector radii 45.4 / 25.9 / 33.4 match `inputs/drive/interface.json` A1. The ratios reproduce. It is a scaling only, as stated. |
| C25 | refuted | S6 fails (3 flares) and S7 fails (58.4 against 50 N m, and the screws do not fit), so the proposal's own gate for promising is not met. S1 and S3 fail with any ear wall (C12). |

## Checks that would settle the open question

1. Re-run the search with each boss radius including its wall and flange (or a flangeless bush with a cited source), per-level back spacing free, all spacings joined, then S5 and S6 on the approved rule.
2. Model the flared guide's solid in S1 and S3.
3. If no layout passes, give the smallest allowance per level from the same run.
