# Coupon plan that follows from the method

Draft, for the two recipe records (`rm.v1-composites-recipe`, `rm.v1-forged-recipe`) to adopt or change. Counts and loads are
from `scripts/basis_table.py` (`data/results/coupon_plan.json`, `basis.json`); the choices are `[design]`.

## What the coupons must measure

| # | coupon | what is recorded | why the method needs it |
|---|---|---|---|
| L1 | plain strip, tension, cut along the fibre-rich direction | failure load, width, thickness, strain against load up to about a third of failure | tension design value; the modulus the FEA stiffness is scaled to; failure strain |
| L2 | plain strip, compression, supported against buckling | failure load, width, thickness | compression design value and strain |
| L3 | strip with a centred hole, tension | failure load, gross width, thickness, hole diameter | open-hole tension value: every hole, cut-out, fastener, ply end |
| L4 | strip with a centred hole, compression | the same | open-hole compression value |
| L5 | short beam, three-point bending, span about 4 x thickness | failure load, width, thickness | interlaminar shear; the cheapest check that a panel cured properly |
| every panel | weight and thickness of a measured rectangle | density; fibre volume from ply count and the fabric's areal weight | the roadmap asks for fibre fraction and voids; a panel off the recipe's band is not a coupon panel |
| F1 to F4 | forged carbon: plain tension, plain compression, tension with a hole one third of the width, compression with the same hole; strips at the thinnest structural wall | failure load, width, thickness, hole | D7: the allowable is the smaller of the plain and the notched net-section value |

Only when a part needs it: a +-45 strip in tension (in-plane shear, for a laminate without +-45 plies), a pin-bearing coupon (a bolt
bearing on laminate), a corner coupon bent open (a loaded shell corner). Not needed: any one-direction ply coupon, any 90 degree
coupon, any fracture-toughness coupon.

## How many

10 coupons per type, from 3 panels laid up on different days (4, 3 and 3), so that panel-to-panel differences are inside the
number. One laminate: 50 coupons. One forged wall thickness: 40.

Why 10: the design value is the average less a margin that shrinks with the count.

| coupons per type | usable share of the average at 5 % scatter | at 10 % | at 15 % |
|---|---|---|---|
| 6 | 0.82 | 0.70 | 0.55 |
| 10 | 0.86 | 0.76 | 0.65 |
| 18 | 0.88 | 0.80 | 0.70 |

(90 % coverage. For adr-0019's 95 % class at 10 coupons: 0.83, 0.71, 0.56. For its 99 % class: 0.76, 0.60, 0.40.) Going from
6 to 10 buys 6 to 10 points; from 10 to 18 another 4 to 5. A leg or pelvis part (99 % class) from a 15 % scatter process keeps
only 40 % at 10 coupons: there, either the scatter comes down or the count goes to 18 (0.49).

The scatter to expect is not known. Published autoclave and oven prepreg laminates show 2 to 9 % (median 4.6 %), published forged
strips 3 to 19 % (median 8 %). No figure for hand layup was found. **The first panel's 4 coupons per type are the cheapest way to
find out**, before the other two panels are laid up.

## What the test frame must reach

| coupon | strip | largest published failure load |
|---|---|---|
| plain tension, quasi-isotropic | 25 x 2 mm | 45.8 kN |
| the same | 15 x 1.5 mm | 20.6 kN |
| plain compression, quasi-isotropic | 25 x 2 mm | 30.0 kN |
| plain tension, a laminate with half its plies along the load | 25 x 2 mm | 71.3 kN |
| forged, tension / compression | 38 x 4 mm | 42.6 / 53.8 kN |

These are upper bounds from aerospace prepreg; a vacuum-bagged fabric laminate will be lower (one paper puts wet layup at 58 to
76 % of autoclave prepreg). So the frame question for the recipe record (adr-0021 Consequences) is: about 50 kN for standard
strips, or about 20 kN with small laminate strips, with forged strips then cut narrower than three chip widths at a known cost in
scatter. Tension needs grips that hold a strip without crushing it; compression needs side support. Both are fixture jobs for the
DMC2 or an outsourced test.

## Thresholds to set before testing

The roadmap wants thresholds fixed before the test. The method supplies the rule, the recipe sets the numbers:

- scatter per coupon type: at or below 10 % to design on it without comment; above 15 % the sample is treated as a process problem
  before it is treated as a design value `[design]`;
- every coupon failing in the gauge length (a grip or tab failure is not a data point);
- fibre volume and density inside the recipe's band on every panel.

## Fatigue

No fatigue coupon is required: the life line is taken from published tests (D8). One check is worth making when a frame exists:
three open-hole strips cycled at the allowed share for 1e6 cycles (about 56 hours each at 5 Hz) and then pulled to failure. It
cannot prove 5e7 cycles; it can catch a laminate that is far worse than the published ones.
