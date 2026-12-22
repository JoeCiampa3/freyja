# dg-010-sensor-set: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-010-sensor-set.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

## What the controller reads (the list every approach is scored against)

From the vendored controller files (`package/inputs/controller/`, commit `e6eb18007b93` of PR 147). `proto.py` hands the controller one
observation per control step: `t`, `qpos`, `qvel`, `foot_force`, `command`. `wbc.py`'s header says "Inputs are the contract's obs only".
All of it is perfect simulator state. The model has 40 position and 39 velocity coordinates: a free base (7 and 6) and 33 hinges.

| id | quantity the controller reads as perfect state | size | used for |
|---|---|---|---|
| Q1 | hinge angles | 33 | kinematics, mass matrix, every task |
| Q2 | hinge speeds | 33 | damping, momentum, capture point |
| Q3 | base orientation (pelvis) | 3 | gravity direction, every world-frame task |
| Q4 | base angular velocity | 3 | momentum, orientation damping |
| Q5 | base position | 3 | where the pelvis is over the feet; distance walked |
| Q6 | base linear velocity | 3 | capture point |
| Q7 | floor force on each foot, 3 components (the vertical one is read) | 2 x 3 | touchdown (50 N), loaded foot (31.9 N = 0.05 body weight), torque scaling by load |
| Q8 | time | 1 | the clock |

The controller commands one torque per actuated joint: 23 of the 33 hinges (the gates lock 8 and leave the 2 toes passive).
Whether the commanded torque arrives is not an observation today; it is listed as Q9 (delivered joint torque) because
a sensor set that cannot see it leaves the controller's central assumption unchecked.

## Scorer (proposed here; approved at J1 below)

Seven measures, covering the ticket's list. Thresholds are fixed here, before any number is computed, from the controller's own gates and
parameters; each is `[design]` (this goal's choice), with its reason.

- **S1 coverage.** Share of Q1 to Q9 that have a named, buyable sensor or a named estimate from named sensors, each with a sourced error
  figure. The ticket's "promising" needs 1.0.
- **S2 adequacy.** The sourced errors pushed through the model (`sim/models/freyja.xml`) by script, against:
  - foot force: noise plus resolution, one standard deviation, at most 8.0 N. `[design]`: a quarter of the gates' loaded-foot line
    (0.05 body weight = 31.9 N), the usual 4 to 1 ratio of a measurement to the line it tests.
  - centre of mass over the support foot, horizontal: three standard deviations at most 5 mm. `[design]`: the standing gate's
    centre-of-pressure margin (`cop_margin_mm: 5`), the smallest position margin in the gates and parameters.
  - capture point over the support foot (position plus velocity over the pendulum rate 3.225 /s): three standard deviations at most
    15 mm. `[design]`: the controller's smallest contact inset (`contact_inset_m: 0.015`).
  - joint angle, absolute: at most 0.25 deg. `[design]`: a quarter of the gates' range overshoot (1.0 deg).
  - torque ripple from speed noise through the controller's own damping gains: reported against the gates' torque sanity values; no
    threshold (no gate names one), so it ranks and does not pass or fail.
- **S3 single failure.** For every sensor in the set: with it dead, which of Q1 to Q9 are lost, which are degraded (still estimated from
  other named sensors) and whether the failure shows up in a cross-check. Score: the count of single failures that lose a quantity.
- **S4 wiring and bus.** Conductors leaving each segment, and the bus load at the controller's 500 Hz as a share of the bit rate, per
  bus. At most 50 % per bus. `[design]`: head room for retries and for commands on the same bus.
- **S5 mass**, **S6 volume**: totals and per segment, from the sourced sensor figures; the volume also as a share of the segment's inner
  volume in the body ledgers, and each sensor's largest dimension against where it must sit.
- **S7 price and availability.** Single-unit prices with seller and date; the share of line items that have a dated single-unit price
  and a stock line.

Rank: a set must reach S1 = 1.0 and pass S2 and S4. Among those, fewest S3 losses first, then price, then mass. No weighted sum.

## Approaches

### A1. Lean: what the motors and one small board give

Motor-side encoders in each drive, a hobby-grade fused IMU on the pelvis and a second on L1 (frozen), no foot sensor: contact is inferred
from motor current.

- Expected scorer behaviour: cheapest and lightest. S1 short of 1.0 unless current-based contact holds for a ball-screw knee and a
  screw ankle; S2 doubtful on absolute joint angle (a motor-side encoder does not know the output angle at power-on, and does not see
  cable or screw compliance).
- Kill criterion: the foot-force error from current, pushed through the leg Jacobian with a sourced friction share, is over 8.0 N; or no
  sourced way to get absolute joint angle at power-on.
- Cost: 30 min (it falls out of the other approaches' scripts).

### A2. Core: an absolute encoder at every driven joint, a better pelvis IMU, load cells in the feet

Output-side absolute encoders on the driven joints, motor-side encoders for speed, an attitude-grade IMU on the pelvis plus the L1 IMU,
three or four small load cells under each foot read by a fast converter, one CAN FD bus per limb.

- Expected scorer behaviour: S1 = 1.0 apart from the two quantities no body-mounted sensor gives absolutely (heading and floor
  position, see Disproven). S2 passes if the encoder accuracy after mounting is near the makers' figures. Middle price.
- Kill criterion: load cells that are buyable singly do not fit the foot's height or do not reach 8.0 N at the rate; or the encoders'
  sourced accuracy fails 0.25 deg.
- Cost: 90 min.

### A3. Instrumented: six-axis force-torque sensors at the ankles, torque sensing at the joints

A2 with a six-axis force-torque sensor between each shank and foot in place of the load cells, and joint torque sensors on the leg
joints.

- Expected scorer behaviour: best S2 and S3 (redundant force information); expected to lose on price, mass and availability.
- Kill criterion: none on physics; it is scored and ranked. Excluded only if no six-axis unit that carries the ankle's design load is
  buyable singly.
- Cost: 30 min on top of A2.

### A4. A2 with spare inertial sensors on the legs

A2 plus a small IMU on each shank or foot, so that the loss of the pelvis IMU or of one leg's joint sensing is survivable, and so that
foot attitude and impact are measured where they happen.

- Expected scorer behaviour: same S1 and S2 as A2, fewer S3 losses, a small price and bus cost.
- Kill criterion: the added IMUs remove no S3 loss that the L1 IMU does not already remove.
- Cost: 20 min on top of A2.

## Pruned in P1

- **Magnetometer heading.** A motor lead carrying 30 A `[design]` at 50 mm `[design]` makes a field of 2e-7 x 30 / 0.05 = 120 microtesla,
  against the Earth's 25 to 65 microtesla (unsourced, textbook range). The heading would follow the motors. Heading is treated as not
  measured (see Disproven in the ticket's sense: named, with what the controller must do without it).
- **Satellite positioning.** The v1 walking test is indoors; no signal. Not scored.
- **External motion capture.** Not on the body; the estimator node asks for "the sensor channels alone". Kept only as the bench's
  ground truth for qualifying the set.
- **Cameras or lidar for odometry.** The controller at this commit steers by the pelvis's position along the walk (Q5); leg odometry
  from Q1, Q3 and Q7 gives that with drift of order 1 % of distance (to be sourced in P2), 0.1 m over the test's 10 m. Vision is not
  needed for the walking test; the head's sensors are a placeholder paragraph, as the ticket says for hand and skin.

## Joe

Answered by Daedalus under Joe's standing rule of 2026-12-09 (project memory: Daedalus runs autonomously and answers J1 itself; Joe
reviews only the final product). No card was posted. The ticket repeats the rule ("answer J1 yourself and record the reasoning").

- Scorer: approve as written above.
- A2: approve, first. It is the conventional set and the one the ticket's "promising" line describes.
- A1: approve, second, as the floor: it shows what the cheaper set cannot see, which is the argument for A2's extra parts.
- A3: approve, third, scored on paper only (no extra scripts beyond the shared scorer).
- A4: approve, fourth, as a variant of A2.
- Order: A2, A1, A3, A4.

Reasoning: the four differ only in parts, so one shared scorer run over four parts lists settles the ranking; none needs its own
experiment. Running all four costs little more than running one.
