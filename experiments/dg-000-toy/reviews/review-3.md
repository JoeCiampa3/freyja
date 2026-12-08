# Review 3 of dg-000-toy (Athena, commit 070390e)

## What I checked

1. Reran the oracle on the three poses the claims name (`run.py check`). Every number matches the claims.
   - C1 pose: feasible, margin 5.2961, no slab overrun.
   - C2 pose: feasible, margin 5.1571, no slab overrun.
   - C3 pose (r 25, L 278, centre -1.61, 1.82, -106.03, no tilt): feasible, margin 5.0862, no slab overrun.
2. Reran `run.py a2`, which runs A1 and then A2 from scratch. Both give identical numbers to `result.json`: A1 282,861 mm^3, A2 596,503.6 mm^3 with 8355 oracle calls. A1 took 6 s and A2 80 s, matching the stated "about 7 s" and "about 90 s".
3. Looked for a feasible cylinder that beats C2, without using the package's optimiser.
   - Method: random multistart with a stochastic hill-climb on centre, rx and ry, with the length found by bisection on the real oracle (`required_mm = 5`).
   - Setup: 40 starts at each of r = 25, 25.5, 26, 26.5 and 27 mm. Starts were drawn with centre x and y in [-2, 8], z within 15 mm of mid-segment, and tilts within ±6 deg, which is wider than A2's ±4 deg starts.
   - Best volume per radius: 571,377 (25.0), 594,461 (25.5), 564,909 (26.0), 520,659 (26.5), 400,789 (27.0) mm^3.
   - The overall best was r = 25.5, L = 291, rx -2.56, ry 1.80, at 594,461 mm^3. That is 0.35% below C2.
   - Nothing larger than C2 turned up. This is a heuristic search, not an exhaustive one. It supports C2 as near-optimal but does not prove it.
4. Checked the ticket parameters.
   - t = 5 mm and skin only, via `required_mm = 5` and no component registry.
   - The shape is a plain cylinder.
   - The oracle, segment and cache are used as committed, and `run.py` imports them unmodified.
   - There is no negotiable item and `docs/agents/frozen.md` is respected. The candidate is judged only by the committed oracle, and the package changes no segment, mesh or decision.
5. Checked the arithmetic in C4. 0.5965 L / 0.8351 L = 71.4%, which reads as 71%. 292 / 294.22 = 99.25%, which reads as 99.3%. `inner_volume_l.t5 = 0.8351` is in `upper_arm_R.yaml`.
6. Checked the volumes. pi * 25.5^2 * 292 = 596,504 mm^3. pi * 25^2 * 278 = 545,862 mm^3, i.e. 0.546 L. The ratio is 1.093, which is the "9.3%" in C3.

## Findings

- **No brute-force baseline.** The ticket's "Promising" test is within 5% of a brute-force search over the same parameters. The package supplies no such search. A1 is a proxy, the `vertical` grid is a restricted z-parallel search, and A2 is a local compass search from nine starts. My independent multistart (item 3) is the only check, and it found 0.35% less than C2. So C2 being within 5% of the brute-force best is probable but unproven. Also, A2's step floors (0.25 mm in r, 0.5 mm / 0.5 deg elsewhere) and its whole-mm length are coarser than the problem's local structure. The margin function is piecewise, which the proposal admits.
- **C1 is a proxy shortfall, and the package says so.** The proposal's kill criterion for A1 was that the oracle refuses A1's optimum by more than 1 mm of margin. It did not: the margin is 5.30 and A1 needed no trimming. A1's low volume is not a section-raster failure but a search-space one. It is a z-parallel axis with the cylinder constrained to the 0.5 mm radius grid, and it loses on length (150 mm, against 278 mm for the z-parallel pose in C3). A1 is therefore not a fair baseline for "a straight axis", and C3 concedes this. C1's own statement is accurate.
- **C3 is stated correctly.** The "at most 9.3%" bound on the tilt's gain over a straight axis follows from a feasible 0.546 L pose that I reran. It does not claim the straight optimum is 0.546 L. It is weaker evidence that tilt matters at all: the straight pose I reran is 0.546 L against C2's 0.597 L, so tilt may be worth anything from 0 to 9.3%.
- **Margins are close to the limit.** C2's margin is 5.157 mm, 0.157 mm above the requirement, and C3's is 5.086 mm. The oracle samples the surface at about 1 mm, so these poses sit within sampling resolution of infeasible. That is the same sampling the ticket's scorer uses, so it is not a defect of the package.
- **Slab length.** C4's 99.3% is true, but the slab (294.2 mm) is the stretched segment length, longer than the mesh (254.8 mm) and the sheet length (256.2 mm). The cylinder fills the slab; it is not a statement about the physical arm length. This is a property of the committed oracle, not a package error.
- **Citations.** Every number in the claims is either reproduced by a script or taken from `upper_arm_R.yaml`. The `[design]` tag appears on `STATION_MM`. The step sizes and floors in A2 are untagged `[design]`-type choices with no justification beyond the code comment. This is minor.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run.py check` and the A1 rerun reproduce r 24.5, L 150, 282,861 mm^3, feasible, margin 5.296 |
| C2 | upheld | check pose is feasible with margin 5.157 and no overrun; the A2 rerun gives the same 596,503.6 mm^3 in 8355 calls; my independent multistart found at most 594,461 mm^3, nothing above C2. Global optimality is not proven, and the package claims only "the goal's answer" |
| C3 | upheld | the z-parallel pose (r 25, L 278) is feasible with margin 5.086, giving 0.546 L; the 9.3% bound follows (596,504 / 545,862 = 1.093); the claim says it is a bound and not a measured optimum |
| C4 | upheld | 0.5965 / 0.8351 = 71.4%; 292 / 294.22 = 99.25%; the yaml value is confirmed |
