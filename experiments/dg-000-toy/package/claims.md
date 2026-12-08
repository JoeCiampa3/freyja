# dg-000-toy: claims

Numbered claims. Each names the entry point of `run.py` (in this directory) that reproduces it. All at the ticket's t = 5 mm, skin only,
in the oracle's segment frame of `upper_arm_R`. `result.json` holds the full output of `run.py all` (A1 about 7 s, A2 about 90 s on 4 CPUs).

C1: A1 (straight axis along z, section distance transforms at 1 mm stations, r on a 0.5 mm grid) finds r = 24.5 mm, L = 150 mm, centre
(-1.88, 1.65, -173.0) mm, no tilt; volume 282,861 mm^3 (0.283 L); oracle feasible, margin 5.30 mm. Reproduce: `run.py a1`.

C2: A2 (oracle-scored compass search over centre, rx, ry and r from nine starts, the length by bisection) finds r = 25.5 mm, L = 292 mm,
centre (4.12, 4.65, -109.11) mm, rx = -2 deg, ry = 2 deg, rz = 0; volume 596,504 mm^3 (0.597 L); oracle feasible, margin 5.16 mm,
no slab overrun. This is the goal's answer. Reproduce: `run.py all` or `run.py check 25.5 292 4.122 4.651 -109.109 -2 2`.

C3 (revised after reviews 1 and 2): A1's 0.283 L is a shortfall of A1's section-distance-transform proxy, not of a straight axis.
A strictly z-parallel axis holds at least 0.546 L: r = 25.0 mm, L = 278 mm, centre (-1.61, 1.82, -106.03) mm, oracle feasible
(the pose review 2 found; `run.py check 25 278 -1.61 1.82 -106.03 0 0`). `run.py vertical`'s coarse grid (0.534 L) is not the best
straight axis. So C2's 2 deg tilt is worth at most 9.3% over a straight axis; this is a bound, not a measured optimum.

C4: The answer holds 71% of the segment's inner volume at t = 5 (0.597 of 0.835 L, `data/envelope/upper_arm_R.yaml`,
`inner_volume_l.t5`) and its length is 99.3% of the slab (292 of 294.2 mm).
