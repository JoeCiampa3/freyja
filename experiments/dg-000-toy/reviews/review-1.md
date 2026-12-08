# Review 1: dg-000-toy (Athena, commit 718537f)

## What I checked

Environment: scipy/numpy/pyyaml installed so `run.py` imports; no package file edited. Scratch scripts in `scratch/`.

1. **Oracle recheck of each claimed pose** (`run.py check`, t = 5 mm via `oracle.clearance(required_mm=5)`, skin only, as the ticket says):
   - C1 pose (24.5, 150, -1.878, 1.651, -173, 0, 0): feasible, margin 5.296 mm. Matches.
   - C2 pose (25.5, 292, 4.122, 4.651, -109.109, -2, 2): feasible, margin 5.157 mm, no slab overrun. Matches.
   - **C9 pose (29.0, 283, 3.92, 5.44, -106.09, -2, 2): `feasible: false`, margin 2.0175 mm.** The package reports the same 2.02 mm itself and still calls it feasible. The ticket's scorer demands margin >= 5 mm; 2.02 < 5. An infeasible candidate scores nothing. The claim also says "oracle.clearance reports feasible", which is false as run. C9 has no entry point in `run.py` and its search is not in the package ("refined pass" is not reproducible), nor in result.json. It cannot supersede C2.
2. **Full rerun** of A1 and A2 (`a1`, then `a2` from A1; 94 s here). Bit-identical to result.json: A1 24.5 / 150 / 282,861 mm^3; A2 25.5 / 292 / 596,503.6 mm^3, 8355 oracle calls.
3. **Is A2 actually the best?** The ticket's "Promising" bar is within 5% of a brute-force search; the package contains no brute-force baseline, only the compass search from nine starts. I ran 3000 random perturbations around the A2 optimum (Gaussian: centre 2/2/4 mm, tilts 1.5 deg, r on 0.5 mm grid, L by oracle bisection). None beat 596,504 mm^3. That is local evidence only; global optimality and the 5% bar are not shown by the package. Note the C2 margin is 0.157 mm above the threshold, so the optimum sits on the sampling-noise edge the proposal itself warned about (A3 pruning reason).
4. **Straight-axis comparison (C3).** I ran the package's own `a2` with the start tilt restricted to (0, 0). It converged to r = 25.0, L = 292, volume 573,341 mm^3 (rx = -0.5 deg, ry = 0). So an axis within 0.5 deg of straight reaches 96% of the "tilted" answer. The A1 shortfall (150 mm vs 292 mm) comes from A1's section-EDT proxy at fixed 1 mm stations, with the axis exactly along z and the proxy radius, not from axis drift. A1's own oracle margin was 5.30 mm, i.e. 0.3 mm slack, but the proxy was far from tight on length. The ratio 596,504 / 282,861 = 2.109 is arithmetically right; the stated cause and the "straight axis loses more than half" conclusion are not supported. (A strictly 0/0 axis I did not isolate; the compass search at 0.5 deg floor moved to -0.5 deg. Expect near 573k from this result.) Positions quoted: deepest point y at s=90 is 9.65 mm, at s=270 is 0.65 mm (my EDT at 0.5 mm raster): matches 9.7 and 0.7.
5. **C4 numbers.** `upper_arm_R.yaml` `inner_volume_l.t5` = 0.8351. 0.5965/0.8351 = 71.4%; 292/294.218 = 99.25%. Both right. The inner volume is a bound on any shape, not a comparison cylinder, so the ratio is descriptive only.
6. **Frozen/ticket parameters.** t = 5 throughout, plain cylinder, committed cache and oracle used, skin only; no component registry. No negotiable items. Citations: package numbers are tagged `[design]` for station spacing in run.py; the proposal's 0.4 to 0.6 L expectations were met (0.597). The "within 5% of brute force" and "Disproven" tests are not stated in the claims; no brute-force baseline is supplied. Circularity: A2 is scored by the oracle which is also the final judge, which is what the ticket asks; A1's section proxy is checked by the oracle, not circular.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun gives r 24.5, L 150, 282,861 mm^3, oracle feasible, margin 5.296 mm; identical to result.json. |
| C2 | upheld | Rerun identical (596,503.6 mm^3, 8355 calls); `check` gives feasible, margin 5.157 mm. 3000 random perturbations found nothing larger. Optimality vs a brute-force baseline is not shown (local search, 0.16 mm slack). |
| C3 | weakened | Ratio 2.109 is correct, but a near-straight axis (rx -0.5, ry 0) scored by the oracle gets r 25, L 292, 573,341 mm^3 (96% of A2); the loss is A1's proxy, not axis drift. |
| C4 | upheld | 0.5965/0.8351 = 71.4%, 292/294.22 = 99.25%; yaml t5 value confirmed. |
| C9 | refuted | `oracle.clearance` at required_mm = 5 returns feasible: false, margin 2.0175 mm (< 5); infeasible scores nothing, so it cannot supersede C2; no reproduction path in run.py. |
