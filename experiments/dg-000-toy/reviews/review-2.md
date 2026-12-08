# Review 2: dg-000-toy (Athena, commit 8730331)

Python deps present; no package file edited (I ran `a2`, `vertical`, `check` only, not `all`, so result.json is untouched). Scratch scripts and outputs are in `scratch/`.

## What I checked

1. **Reruns.** `run.py a1`/`a2`: A1 = r 24.5, L 150, 282,861 mm^3, margin 5.296; A2 = r 25.5, L 292, centre (4.122, 4.651, -109.109), rx -2, ry 2, 596,503.6 mm^3, 8355 oracle calls (86 s). Bit-identical to result.json.
2. **Oracle on each claimed pose** (`check`, required_mm = 5, skin only, t = 5 as ticket):
   - C1 pose: feasible, margin 5.296 mm.
   - C2 pose: feasible, margin 5.157 mm, overrun 0. L = 293 at the same pose: infeasible (slab overrun 0.47 mm), so C2's length is slab-limited (slab 294.22 mm), not margin-limited. Slack on margin is 0.157 mm.
   - C3 pose (24.5, 283, -1, 1, -109.109, 0, 0): feasible, margin 5.021; L = 284: infeasible, margin 4.944. Matches.
3. **C3 rerun** (`vertical`, ~4 min): r 24.5, L 283, centre (-1, 1, -109.109), 533,664.7 mm^3. Identical. But the search is a coarse grid (centre 1 mm, z three values, r 0.5 mm, r in 22..27). "Best strictly z-parallel axis" is therefore not shown. My own 700-sample random vertical search (rx = ry = 0 exactly; centre ~N((-1,1),1.5 mm), z within +-8 mm of mid, r in {24.5, 25, 25.5}, L by oracle bisection, `scratch/vf.py`) found strictly vertical feasible cylinders of 545,852 mm^3 (r 25.0, L 278, centre (-1.61, 1.82, -106.03)) and 543,888 mm^3, 2.3% above the package's "best". Tilt is therefore worth at most 596,504/545,852 - 1 = 9.3% over the vertical axis (not 10.5%), and likely less with a finer search. Review 1's near-straight result (573,341 mm^3, tilt -0.5 deg) also bounds it at 4% for a near-straight axis. The direction of C3 (A1 proxy fell short, tilt adds a few percent) stands; the specific figures (533,665; 89.5%; "the best") are not.
4. **Is C2 the best (the goal's answer)?** The ticket's Promising bar is within 5% of a brute-force search over the same parameters. The package contains no brute-force baseline; A2 is a compass search from nine starts. I ran an independent wide random search (`scratch/rs.py`, 1500 samples: centre x,y in [-2, 10], z +-30 mm of mid, tilts uniform +-6 deg, r in 24..28 by 0.5, L by oracle bisection): best 549,519 mm^3 (r 25.5, L 269), 7.9% below A2. Review 1's 3000-sample local perturbation found nothing above A2 either. Neither is a brute force; this is local plus sparse-global evidence that 596,504 is at least near the top, not proof of the 5% bar. A2's volume is slab-limited in L (292 of 294.2), so the remaining headroom is in r: r = 26.0 would need a tilt-and-centre pose I did not find; not tested exhaustively.
5. **C4 numbers.** `upper_arm_R.yaml` `inner_volume_l.t5` = 0.8351; slab length 294.22. 0.5965/0.8351 = 71.4% (the claim's 71% and 0.597 round correctly); 292/294.22 = 99.25%. The ratio is descriptive: the inner volume bounds any shape, it does not bound a cylinder.
6. **Ticket/frozen compliance.** t = 5, plain cylinder, committed cache and oracle, skin only, no registry, no negotiable items. Station spacing is tagged `[design]` in run.py. Not circular: the oracle is the ticket's scorer and A2 optimises directly against it. Residual risk: the optimum sits 0.157 mm above the 5 mm threshold on a 1 mm surface sampling; feasibility is as the oracle judges it, which is what the ticket asks. Note the claims do not state the Promising/Disproven verdicts against the ticket; on the numbers in hand, A2 is Promising only conditional on the missing baseline, and A1 (47% of A2, 282,861/596,504) would fall under the Disproven 50% line as a stand-alone approach, which the package does not say.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun and `check`: r 24.5, L 150, 282,861 mm^3, feasible, margin 5.296 mm; identical to result.json. |
| C2 | upheld | Rerun identical (596,503.6 mm^3, 8355 calls); oracle feasible, margin 5.157; L 293 fails on slab overrun 0.47. Independent 1500-sample wide random search peaked at 549,519 (below). Global optimality / 5% bar vs brute force not shown. |
| C3 | weakened | Rerun reproduces 533,665 mm^3, but it is not the best strictly vertical axis: my random vertical search found 545,852 mm^3 (r 25, L 278, oracle feasible), so the tilt is worth <= 9.3%, not 10.5%. |
| C4 | upheld | 0.5965/0.8351 = 71.4%; 292/294.22 = 99.25%; yaml t5 value confirmed. |
