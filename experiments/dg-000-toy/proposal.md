# dg-000-toy: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-000-toy.md`. Daedalus on Opus 5.5 (the ticket's `daedalus_model`; brief 2 Decision 5 names Fable, which
this thread cannot switch to). P1 wall clock about 15 min.

## Bound

From `data/envelope/upper_arm_R_sections.csv` (generated, t = 0 Chebyshev radius `cheb_r_mm`, every 10 mm): the inscribed radius is
36 to 38.7 mm at s = 90 to 130 mm and falls to 31.0 to 31.4 mm at s = 220 to 280 mm, then 22.75 mm at s = 290 mm. At t = 5 the
section-wise bound is about cheb_r - 5: 26 to 26.4 mm over s = 220 to 280, the binding stretch. The slab is 294.2 mm long. A straight
cylinder of r = 26 mm over the 100 to 285 mm stretch (L about 185 mm) holds pi 26^2 185 = 0.39 L; a longer one at smaller r trades
r^2 for L. Upper bound on any cylinder: the inner volume at t = 5, 0.835 L (`upper_arm_R.yaml`, `inner_volume_l.t5`). Expected answer:
0.4 to 0.6 L.

## Approaches

### A1. Straight axis along the segment z, section distance transform

- **Idea.** For an axis parallel to z through (cx, cy), the largest radius allowed at station s is the 2-D distance from (cx, cy) to the
  edge of the section's {sd >= 5} mask (Euclidean distance transform of each section at the field's 0.5 mm section raster). For each r
  the longest run of stations whose allowed radius is >= r is the length; score pi r^2 L; search (cx, cy) over the mask and r over its
  range. Confirm the best with `oracle.clearance(required_mm = 5)`, shortening 1 mm at a time if the oracle disagrees.
- **Expected scorer behaviour.** 0.4 to 0.55 L, axis near the Chebyshev centres of s = 150 to 280.
- **Kill criterion.** The oracle refuses the A1 optimum by more than 1 mm of margin (the section raster is then not a fair proxy).
- **Cost.** Under 5 min of compute (300 sections at 2 mm spacing, one EDT each).

### A2. Tilted axis, refined with the oracle

- **Idea.** The Chebyshev centres drift by about 3 mm in x and y between s = 100 and s = 280 (the csv's `cheb_cx_mm`, `cheb_cy_mm`). An
  axis tilted by a few degrees to follow them may allow a longer or fatter cylinder. Start at A1's optimum and search rx, ry in
  [-6, 6] deg (2 deg steps), centre within 4 mm, r in 0.5 mm steps, L in 1 mm steps, scoring every candidate with the oracle itself.
- **Expected scorer behaviour.** 0 to 10% over A1.
- **Kill criterion.** No tilt beats A1 by more than one oracle sample's worth (1 mm of length, about 0.4%).
- **Cost.** About 10 to 20 min of compute (a few thousand oracle calls at about 0.1 s each).

## Pruned in P1

- **A3. Global optimiser over all seven parameters** (differential evolution on r, L, centre, rx, ry). The oracle's margin is
  piecewise in the 1 mm surface sampling, so gradient-free methods would chase sampling noise; A1 then A2 covers the same space with a
  bounded grid. Pruned: no gain over A2 at about 5 times the oracle calls.
- **A4. Fit a line through the section Chebyshev centres.** A cheaper seed for A2, but A1's distance-transform search already places
  the axis by the binding stretch rather than by every station's centre. Pruned as redundant with A1.
- **A5. Curved or segmented axes.** Out of the ticket: the shape is a plain cylinder (frozen).

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Answered on the J1 card by Joe's tap, 2026-12-08 17:34 UTC (after P2 and P3 had run on the recommended option): A1 approve, A2 approve, in that order. A3 and A4 stay pruned. This matches what was run.

