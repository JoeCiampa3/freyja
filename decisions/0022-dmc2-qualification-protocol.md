---
id: adr-0022
status: accepted
date: 2026-12-04
links: [adr-0021, adr-0024]
---
## Context

This record closes rm.v1-dmc2-protocol. It sets the tests that qualify the DMC2 before any functional part is cut, with each test's method, instrument and pass threshold. It is written before the first qualification cut, so that the thresholds cannot be tuned to whatever the machine happens to do (the rule rm.v1-acceptance-protocol also follows). The thresholds are Joe's.

Settled in chat with Joe on 2026-12-03 and 2026-12-04. State of play:
- The DMC2 has cut nothing except its own bed facing, which left a height error of several thousandths of an inch along X.
- The coolant leak is contained by the catch pan (rm.v1-dmc2-coolant, signed off).
- The spindle runs to 24,000 rpm.
- The machine sits in an unheated barn that drops below freezing in winter, and sessions are limited to two or three hours of daylight.
- Instruments on hand: calipers, a 0.0001 in dial indicator, a magnetic base that attaches to the spindle, and 1-2-3 blocks. There is no surface plate.
- adr-0024 sets the provisional design rules this protocol must support. adr-0021 makes 6061-T6 the cut-test alloy and names outsourcing as the fallback for a capability the shop cannot hold.

The bench records this protocol asks for go under `bench/` (CONVENTIONS section 2: bench-run records, authored).

Tags are as in adr-0008: [design], [source: ...], [source needed], [derived].

## Decision

**D1 Thresholds are half of adr-0024's bands.** Every threshold in D4 to D8 is half the band adr-0024 lets a design assume [design], so that machine error uses at most half a part's tolerance. The one exception is T0. Its checks are setup conditions, not capabilities, and their thresholds are set directly.

**D2 Failure.**
- (a) A failed test is diagnosed and fixed (retram, gib adjustment, backlash compensation, tooling), then rerun in full. A test has at most three attempts [design].
- (b) A threshold here never moves after the first qualification cut.
- (c) After a third failure, one of two things happens:
  - adr-0023 sets that rule's band in adr-0024 to twice the spread the machine demonstrated, and flags every design that assumed the tighter band; or
  - the feature class goes to outsourcing under adr-0021 D4.
  Which one is Joe's ruling in adr-0023.

**D3 Temperature and records.**
- (a) **At the start of every session**, record the barn's air temperature, and run the spindle for 10 minutes before any qualification cut or measurement [design].
- (b) **Measurement temperature.** Parts and instruments are measured after they have equalised together at room temperature, and the temperatures are recorded. Dimensions are referenced to 20 °C. 6061 moves about 0.046 mm on 100 mm across 20 K [derived: 100 mm × 23 × 10⁻⁶ /K × 20 K], which is more than D7's whole bore band. A part measured in the barn straight off the machine is not a measurement under this protocol.
- (c) **One record per session**, `bench/dmc2/<date>-<test>.md`, until a bench record format exists. It holds:
  - the temperatures;
  - the instruments, with their identification and reference checks;
  - the attempt number;
  - a table of each measured value against its threshold;
  - pass or fail, and what was changed before any rerun.

**D4 T0: setup checks.** Recorded at the start of every session that runs T1 to T4. All must pass before those tests count.

| Check | Method | Threshold |
|---|---|---|
| Spindle tram | Indicator on the spindle's magnetic base, swept on a 100 mm diameter circle over a flat reference on the table, in X and in Y | ≤ 0.02 mm across the circle in each axis [design] |
| Spindle runout | Indicator on the h6 shank of a carbide end mill held in the collet, read at the collet face and 25 mm out | ≤ 0.01 mm TIR at both points [design] |
| Vise fixed jaw | Indicator swept along the fixed jaw in X | ≤ 0.01 mm across the jaw [design] |
| Vise floor | Indicator swept across the vise floor in X and Y | ≤ 0.01 mm [design] |
| Z drift | Indicator touching a fixed reference, read at the start and after 30 minutes of spindle running | ≤ 0.01 mm [design] |

**D5 T1: axes** (rm.v1-dmc2-axes). In X, Y and Z:

| Measure | Method | Threshold |
|---|---|---|
| Repeatability | 10 approaches from one direction to the same commanded position, read on the spindle-mounted indicator against a fixed block | spread ≤ 0.01 mm [design] |
| Backlash | Approach the same position from both directions. Recorded, then compensated in the controller | ≤ 0.02 mm after compensation [design] |
| Positional accuracy | 1-2-3 blocks stacked as steps at 25.4, 50.8 and 76.2 mm, plus two blocks end to end at 152.4 mm. The faces are approached in the same direction, so backlash and stylus size cancel | ±0.025 mm over 75 mm and ±0.05 mm over 150 mm [derived: D1 on adr-0024 D2's ±0.05 mm in one setup; the 150 mm row allows twice for scale error over length] |

Z is checked over the travel a part uses, up to the full stack the blocks give.

**D6 T2: flatness and finish** (rm.v1-dmc2-flatness).
- **Plate:** a 6061 plate about 100 × 75 mm, faced with the 10 mm insert mill in the vise.
- **Flatness** is measured off the machine and unclamped, so clamping distortion counts. The plate sits on a grade-B granite plate and is read with the indicator on a height stand. Threshold: ≤ 0.025 mm over 100 mm [derived: D1 on adr-0024 D2's 0.05 mm over 100 mm].
- **Finish** is checked against a roughness comparator. Threshold: Ra ≤ 3.2 µm on the faced surface, and Ra ≤ 1.6 µm on a finishing pass of a pocket wall [design; adr-0024 D2's values, since a comparator cannot resolve half of them].

**D7 T3: bores** (rm.v1-dmc2-bores). Three test blocks in 6061, each in a separate session.

| Measure | Method | Threshold |
|---|---|---|
| Interpolated bore size, Ø22 and Ø42 | One compensation cycle per block (cut, measure, adjust, recut). Measured with telescoping gauges and a micrometer reading 0.001 mm | All three blocks within ±0.015 mm of target [derived: D1 on adr-0024 D2's ±0.03 mm] |
| Roundness | Indicator on the spindle, swept around the bore with the spindle turned by hand | ≤ 0.01 mm [derived: D1 on 0.02 mm] |
| Coaxiality, one setup | Two bores on one axis, indicated without moving X or Y | ≤ 0.02 mm [design] |
| Coaxiality, across a flip | The block is flipped and re-indicated, the second bore cut from the other side, then both indicated | ≤ 0.05 mm. Recorded either way. A pass releases adr-0024 D8's "coaxial bores across setups" [design] |
| Reamed Ø3 and Ø5 H7 | Pin gauges at go and no-go: 3.000/3.010 and 5.000/5.012 mm | go enters, no-go does not, on every block [source: ISO 286, H7 at 3 and 5 mm] |

The Ø22 and Ø42 sizes bracket common small-bearing outside diameters and small frameless-motor housings [design]. A part that needs a seat outside that range rechecks it under adr-0023.

**D8 T4: cut test** (rm.v1-dmc2-cut-test). One coupon in 6061-T6, cut in two separate sessions. Each coupon exercises:
- facing with the insert mill;
- adaptive pocketing with the 6 mm and 3 mm aluminium end mills;
- finish contours;
- a 1.5 mm wall and a short 1.0 mm wall;
- 1 mm and 2 mm slots to 2 × D;
- drilled holes and reamed Ø3 and Ø5 holes;
- an M4 thread;
- a chamfer;
- a pattern of holes in one setup.

Pass, on both coupons:
- no chatter, no broken tool and no chip packing under flood;
- the walls within ±0.05 mm of their drawn thickness [design];
- the hole pattern within ±0.025 mm of position [derived: D1];
- the reamed holes and the M4 thread pass their gauges (pin gauges per D7; an M4 6H go/no-go plug, or the gauge the thread record names).

The feeds, speeds and engagement used for every tool go into a parameters record that later CAM work starts from. A pass qualifies the 1 mm and 2 mm tools under adr-0024 D7(b).

**D9 Instruments** (rm.v1-dmc2-metrology). The protocol names exactly these, and nothing more is bought under it:
- on hand: calipers, the 0.0001 in dial indicator, the spindle magnetic base, 1-2-3 blocks;
- to buy:
  - a grade-B granite plate, about 12 × 9 in;
  - a height stand for the indicator (its magnetic base cannot hold to granite);
  - telescoping gauges covering 13 to 50 mm;
  - outside micrometers for 0–25 and 25–50 mm, reading 0.001 mm;
  - pin gauges at 3.000, 3.010, 5.000 and 5.012 mm;
  - an M4 6H thread plug gauge;
  - a surface roughness comparator for milled finishes.

Each instrument is checked against a reference before its first use: the micrometers against their setting standards, the indicator against a 1-2-3 block step. The check is noted in the session record.

## Consequences

- rm.v1-dmc2-protocol closes on acceptance. rm.v1-dmc2-metrology is scoped to D9. rm.v1-dmc2-axes, -flatness, -bores and -cut-test now have thresholds, and are signed off from the session records.
- adr-0023 (rm.v1-design-rules) writes each confirmed or amended rule in adr-0024 and `data/design_rules/rules.yaml` from these records, under D2.
- The micrometers and bore gauging bought here are also what adr-0024 D8 needs for the first sized bore, so no second purchase is triggered.
- Open:
  - a bench record format, so these tests can be stamped in the thread rather than signed off by hand;
  - whether the vise floor and table surface need refacing before T0 can pass, given the bed facing's X error. That is Joe's December plan (reface with Y sweeps overrunning the edges), and T0 decides whether it worked.

## Rejected options, and why each one died

- *Thresholds equal to adr-0024's bands.* A part's whole tolerance would go to machine error, with nothing left for setup, tool wear or thermal drift.
- *Measuring flatness on the machine.* A spindle-mounted indicator swept over a clamped plate measures the machine's own travel, not the part's flatness once unclamped.
- *Measuring in the barn straight off the machine.* At barn temperatures the thermal error is larger than the bore band.
- *Bore gauging by calipers.* They cannot resolve a tenth of ±0.015 mm (adr-0024 D8).
- *Tuning thresholds after a failure.* It defeats the point of writing them first. D2 lets the design rules follow what the machine actually does instead.
- *One coupon, one session.* One run cannot show that the result repeats.

## Amendments
- 2026-12-19. adr-0058 adds two rows to D4 (T0): X-Y squareness and Z squareness, each ≤ 0.02 mm over 75 mm, measured on a 1-2-3 block by reversal. Joe chose it before any qualification cut.
