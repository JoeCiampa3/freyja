# dg-000-toy: report (P4)

Branch `exp/daedalus-dg-000-toy`. Daedalus on Opus 5.5 (the ticket's `daedalus_model`; brief 2 Decision 5 names Fable, which this
thread could not switch to). Athena on Sonnet in all three rounds, a fresh subagent each round, started only with the prompt
`fy agents package` printed. The loop stopped on **cap** (3 rounds of the ticket's 3): round 3 changed C3 from weakened to upheld, so it
was not stable.

## Decision summary

The largest right circular cylinder inside the right upper arm's envelope at t = 5 mm is r = 25.5 mm, L = 292 mm, centred at
(4.12, 4.65, -109.11) mm in the segment frame, axis tilted -2 deg about x and +2 deg about y: 596,504 mm^3 (0.597 L), oracle margin
5.16 mm, no slab overrun. It holds 71% of the segment's inner volume at t = 5 (0.835 L) and runs 99.3% of the slab.

- A straight z-parallel axis holds at least 0.546 L (r 25.0, L 278), so the tilt is worth at most 9.3%.
- A1 (section-distance-transform proxy) is disproven by the ticket's line: 0.283 L, 47% of the answer.
- Athena refuted the round-1 claim C9 (r 29.0 at a 2.02 mm margin) as infeasible at the ticket's 5 mm.
- Athena's three independent searches (3000 local perturbations, 1500 wide random samples, a 200-start multistart) found
  nothing above 596,504 mm^3; the best was 594,461 (0.35% below).
- Not shown in the package: the ticket's "within 5% of brute force" bar, which needs a brute-force search the package does not hold.

## Results, ranked

1. A2, oracle-scored compass search from nine tilt starts: 0.597 L (C2). Status promising, pending the brute-force comparison.
2. Straight axis: at least 0.546 L (C3, the pose review 2 found).
3. A1: 0.283 L (C1). Disproven (under 50% of the best).

## What failed and why

A1's section proxy put the run at 150 mm where the oracle allows 278 mm on a straight axis. The proxy fixes the axis at one raster
point over all stations and takes the 2-D distance transform less half a raster cell; its window search did not find the line the
oracle accepts. The ledger's first diagnosis (centre drift) was wrong; review 1 caught it.

## What looked promising and the next check

A2's answer. The next check is a brute-force grid over the same seven parameters, independent of the package.

## Cost section

No negotiable item was crossed (the ticket lists none).

## Athena's final verdict table (review 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run.py check` and the A1 rerun reproduce r 24.5, L 150, 282,861 mm^3, feasible, margin 5.296 |
| C2 | upheld | check pose is feasible with margin 5.157 and no overrun; the A2 rerun gives the same 596,503.6 mm^3 in 8355 calls; my independent multistart found at most 594,461 mm^3, nothing above C2. Global optimality is not proven, and the package claims only "the goal's answer" |
| C3 | upheld | the z-parallel pose (r 25, L 278) is feasible with margin 5.086, giving 0.546 L; the 9.3% bound follows (596,504 / 545,862 = 1.093); the claim says it is a bound and not a measured optimum |
| C4 | upheld | 0.5965 / 0.8351 = 71.4%; 292 / 294.22 = 99.25%; the yaml value is confirmed |

## Questions for Joe

1. J1: the card asked to approve A1 then A2; the run proceeded on that recommendation before an answer. Does the answer change anything?

## Models, rounds, clock

Daedalus Opus 5.5; Athena Sonnet (rounds 1 to 3: 6.3, 7.4 and 16.9 min each, about 58,000 tokens each). Rounds 3, stop: cap.
Wall clock from the branch's commit times: P1 about 4 min (ticket commit to proposal commit, plus reading the section table), P2 3 min,
P3 45 min (three Athena rounds, two responses, the `vertical` run), P4 4 min; 56 min from ticket to report. The clock written in
status.json before this commit was estimated by hand and overstated P1 to P3 (15, 20 and 65 min); this commit replaces it with the
commit-time measurement. Turns are counted from the thread, to about +-20%.
