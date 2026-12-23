# Coupon plan that follows from the method

Draft, for the two recipe records (`rm.v1-composites-recipe`, `rm.v1-forged-recipe`) to adopt or change. Counts and loads are
from `scripts/basis_table.py` (`data/results/coupon_plan.json`, `basis.json`; claims C12 for the counts table and C13 for the
loads and frames); the choices are `[design]`.

## What the coupons must measure

| # | coupon | what is recorded | why the method needs it |
|---|---|---|---|
| L1 | plain strip, tension, cut along the fibre-rich direction | failure load, width, thickness, strain against load up to about a third of failure | tension design value; the modulus the FEA stiffness is scaled to; failure strain |
| L2 | plain strip, compression, supported against buckling | failure load, width, thickness (no strain reading) | compression design value; its failure strain is this strength over L1's modulus (D6c) |
| L3 | strip with a centred hole, tension | failure load, gross width, thickness, hole diameter | open-hole tension value for small holes, hidden damage and ply ends; with L1 it fixes the read distance d0 for larger holes (D6c) |
| L4 | strip with a centred hole, compression | the same | the same in compression |
| L5 | short beam, three-point bending, span about 4 x thickness | failure load, width, thickness | interlaminar shear; the cheapest check that a panel cured properly |
| every panel | weight and thickness of a measured rectangle | density; fibre volume from ply count and the fabric's areal weight | the roadmap asks for fibre fraction and voids; a panel off the recipe's band is not a coupon panel |
| F1 to F4 | forged carbon: plain tension, plain compression, tension with a hole one third of the width, compression with the same hole; strips 38 mm wide at the thinnest structural wall | failure load, width, thickness, hole; on F1 (plain tension) also strain against load up to about a third of failure, for the modulus the FEA model uses (D7e, D9) | D7: the allowable is the smaller of the plain and the notched net-section value |

The hole in L3 and L4 sets the largest hole the simple read covers (D6c read 1): drill it at the size of the commonest hole in
the parts, 6 mm here `[design]`. The forged strip is 38 mm wide because that is the width the published strips had; a loaded
forged feature narrower than that needs strips of its own width.

Only when a part needs it: a +-45 strip in tension (in-plane shear, for a laminate with only the minimum 10 % of +-45 plies; the
method's shear check is argued, not scored), a pin-bearing coupon (a bolt bearing on laminate), a corner coupon bent open (a
loaded shell corner), an open-hole compression strip with a second, larger hole (no published compression series was read). Not needed: any one-direction ply coupon, any 90 degree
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

(90 % coverage, C12. For adr-0019's 95 % class at 10 coupons: 0.83, 0.71, 0.56. For its 99 % class: 0.76, 0.60, 0.40.) Going
from 6 to 10 buys 4, 6 and 10 points in the three columns; from 10 to 18 another 2, 4 and 5. A leg or pelvis part (99 % class) from a 15 % scatter process keeps
only 40 % at 10 coupons, 49 % at 18 and 54 % at 30: under the 50 % "starved" line until about 30 coupons per type, so there the
scatter has to come down. More coupons are a poor fix for a noisy process.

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
| plain tension / compression, the same laminate | 15 x 1.5 mm | 32.1 / 18.7 kN |
| forged, tension / compression | 38 x 4 mm | 42.6 / 53.8 kN |

| frame | breaks | does not break |
|---|---|---|
| 50 kN | quasi-isotropic standard strips; fibre-rich laminates on 15 x 1.5 mm strips; forged strips up to 3.7 mm thick | fibre-rich standard strips (71 kN); 38 x 4 mm forged strips (54 kN) |
| 100 kN | everything in the table (forged up to 7.4 mm thick) | |

(The strongest quasi-isotropic strip in any source read is 929 MPa, 46.5 kN at 25 x 2 mm: still inside 50 kN.)

These are upper bounds from aerospace prepreg; a vacuum-bagged fabric laminate will be lower (one paper puts wet layup at 58 to
76 % of autoclave prepreg). Coupons are cut along the fibre-rich direction (D6a), so a laminate with half its plies one way is
the 71 kN row, not the 46 kN one. The frame question for the recipe record (adr-0021 Consequences): 50 kN with small strips for
fibre-rich laminates and forged walls kept to 3.7 mm or tested outside, or 100 kN for everything as drawn. A 15 x 1.5 mm strip is
smaller than the usual test strip for a multi-direction laminate, at an unknown cost in scatter `[design]`. Tension needs grips
that hold a strip without crushing it; compression needs side support. Both are fixture jobs for the DMC2 or an outsourced test.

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
