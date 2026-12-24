---
id: adr-0027
status: proposed
date: 2026-12-22
links: []
---
<!-- Written by Daedalus (dg-010-sensor-set, memo 139) and copied in by memo 148; Joe accepts or changes it. Every number is from
experiments/dg-010-sensor-set/package/data/results/ or the catalogue, now data/sensors/catalogue/ (all read through a summarising
fetch); experiments/dg-010-sensor-set/package/claims.md names the script behind each. -->
## Context

The controller prototype (PR 147, commit `e6eb18007b93`) walks in simulation on perfect state: every joint's angle and speed, the
pelvis's pose and velocity, and the floor force under each foot, 500 times a second. The model has no sensors. This record says what
the real body must measure to stand in for that state in the v1 walking test, with which sensors, how finely and how often. Joe fixed
one thing in advance: a second IMU on L1.

Two results shape everything below.

1. The controller keeps the centre of mass within 5 mm of the edge of the support area. No IMU read gives tilt well enough to place
   the centre of mass to that (it needs 0.10 deg; the best in the catalogue is 0.5 deg while moving, and the part chosen here gives 0.8). The position must come from the support
   foot lying flat on the floor, through the ankle, knee and hip encoders. That makes the support ankle's encoder the most important
   sensor on the body: 1.53 mm of centre of mass per 0.1 deg.
2. With the best affordable encoder as installed (0.15 deg), the 5 mm check passes at 4.55 to 4.72 mm along each axis and fails as a
   radius (6.05 to 6.28 mm), with no room for a sole that lies 0.03 deg off flat. Either the margin widens or the ring encoders are
   self-calibrated (then 0.8 to 1.9 mm, depending on how the maker's bound is read).

## Decision

**D1. What is measured, by what.** (Quantities Q1 to Q9 are those of `experiments/dg-010-sensor-set/proposal.md`.)

| | Quantity | Sensor | Resolution | Error figure used | Rate |
|---|---|---|---|---|---|
| Q1 | Joint angle: hips, knees, ankles, lumbosacral (15) | ring encoder on the joint's output, RLS AksIM-2 MB029 | 17 to 20 bit | 0.15 deg as installed (0.025 deg after its self-calibration) | 500 Hz used (44 kHz available) |
| Q1 | Joint angle: shoulders, elbows (8); locked thoracic, neck, wrists (8); toes (2, two chips each) | magnet and chip on the joint's output, MagnTek MT6835 | 21 bit | 0.07 deg after the maker's calibration run (1.0 deg without) | 500 Hz |
| Q2 | Joint speed (driven joints) | motor-side encoder inside each drive | set by the drive | 0.44 deg/s noise at the joint at 100 Hz bandwidth; ripple up to 2.5 deg/s at 120 deg/s if uncompensated | 10 kHz in the drive, 500 Hz reported |
| Q2 | Toe speed | the toe's chip, differenced | 21 bit | 0.08 deg/s at 100 Hz bandwidth | 500 Hz |
| Q3 | Pelvis tilt | flat support foot through the leg encoders, carried by the pelvis gyro between footfalls | | centre of mass to 4.7 mm per axis, 6.3 mm as a radius, at three sigma | 500 Hz |
| Q4 | Pelvis turning rate | IMU on the pelvis, Xsens MTi-3 | | 0.003 deg/s per root Hz; bias 6 deg/h | up to 1 kHz |
| Q3, Q4 | The same for the trunk above the lumbar joint | IMU on L1, Xsens MTi-3 (Joe's fixed item) | | as the pelvis IMU | up to 1 kHz |
| Q5, Q6 | Pelvis position and velocity | leg odometry from Q1 to Q4 and Q7 | | relative to the support foot only | 500 Hz |
| Q7 | Floor force per foot | four button load cells under each sole, TE FX29 100 lbf, two 24-bit converter boards per foot (heel pair, ball pair) | 24 bit | 0.016 N at landing; 7.1 N at lift-off (limit 8.0) | 4 kHz sampled, 500 Hz reported |
| Q8 | Time | the computer's clock | | not sourced; not a risk | |
| Q9 | Delivered joint torque | motor current in each drive | | about 10 % on a planetary drive (one source); nothing for a screw drive | 500 Hz |

**D2. The set.** 49 sensors and 4 reader boards: 15 ring encoders, 20 chip encoders, 2 IMUs, 8 load cells, 4 converter boards, and a
reader board for each group of locked joints (a locked joint has no drive to read its chip); about 0.40 kg, 0.11 l and 5,100 USD
for the lines that have a price, with the limits `data/sensors/sensor-list.md` states (most masses are estimates; the converter and
reader boards are to be made). The living list is that file; the rows for
Harmonia are `data/sensors/sensor-allowances.yaml`.

**D3. The bus.** CAN FD, one bus per limb and one for the trunk (five), 500 Hz. Classic CAN cannot carry a leg at that rate (122 to
149 % load). The computer's two CAN controllers are not enough (91 % with both legs on one), so a five-port CAN FD interface is part
of the set's cost and is not priced here. Conductors crossing a joint for the sensors, by the plan in `sets.yaml`: 4 at each limb
joint and at the neck, 12 at the lumbosacral joint, 16 at the thoracolumbar joint if the computer sits in the chest (both leg buses
and both IMU lines pass it).

**D4. Locked joints are sensed.** The eight joints the walking test locks (thoracic, neck, wrists) each carry a chip encoder, read by a
reader board per group. A chip or board failure loses that joint's angle; the lock holding the last known angle is the only cover. An
unsensed locked thoracic joint moves the centre of mass estimate 0.13 mm per 0.1 deg (1.3 mm per degree), so a lock that sits a
degree or two off its nominal angle matters and a tenth of a degree does not.

**D5. What the controller must do without.**
- Heading and place on the floor. No sensor in the set gives either. Walking a straight 10 m line will drift; other robots report
  1.7 to 3.4 % of distance with their own sensor suites. A camera or floor markers close it and are outside this record.
- A measured joint torque. The controller must treat its torque command as approximately delivered, and the drive choice
  (rm.v1-joint-controllers) must say how well, above all for the screw drives.
- A tilt reference when no foot is flat on the floor (heel-to-toe roll, a fall). For those moments the gyro carries the estimate: over one
  0.4 s single support the checks still pass (4.7 mm), and at the maker's 6 deg/h bias figure 0.1 deg is used up in about a
  minute. The gyro's bias at switch-on was not read.

**D6. Conditions this record rests on.** Each is unproven and would change it:
- the chip encoder can be calibrated in place to 0.07 deg on a joint with limited travel;
- the load cell's millivolt version is buyable singly, and reading 7 % over range at the peak design load is acceptable, or a pair of
  cells is not asked to carry 1.5 body weights;
- the controller's 5 mm support margin is widened, or the ring encoders are self-calibrated and the soles are shown to lie flat to
  0.1 deg;
- the drives compensate their motor-side encoder's once-per-turn error, or joint speed is taken from the ring: uncompensated, the
  capture point check sits at its 15 mm limit with the support ankle alone moving at 60 deg/s, and fails (16.6 to 17.2 mm, the
  referee's figure) with the ankle, knee and hip all moving at that speed.

## Placeholders (not decided here)

Hands and skin: v1's walking test needs no touch sensing; a later record sizes fingertip force and any skin contact sensing, and
Harmonia should hold nothing for it yet beyond what the hand fit-out already states. Head: cameras and microphones belong to the
cognitive suite's records (0059 on) and would also close D5's first gap.

## Alternatives scored

`experiments/dg-010-sensor-set/package/data/results/score.json`. Lean (motor encoders, a hobby IMU, no foot sensor; 59 USD): cannot place the centre of mass or
detect the 32 N contact line with any sourced figure. The round 1 core set and its variants (4,938 to 7,197 USD): leave the locked
joints unsensed and the arm and toe encoders uncalibrated. Six-axis sensors at the ankles (15,472 USD; scored without the joint torque sensors the
approach was approved with, because no priced one was found): the six-axis unit priced fails the lift-off check at 24 N; one unpriced unit passes at exactly 8.0 N; they take 35 to 53 % of the ankle's
height. Spare IMUs on the feet: no failure case found that they cover and the recommended set does not. What separates the recommended set
from the other load-cell sets is its joint sensing; those, given the same encoders, pass the same checks.

## Consequences

- Harmonia gains one small tenant per segment; the largest is 4.1 % of the feet's inner volume, then 1.1 % of the forearms'.
- The drive choice must offer a second encoder input (the ring or chip on the output) and CAN FD.
- An estimator has to be written (out of this goal's scope); the adequacy numbers above are first-order error budgets, not a tested
  estimator.
- As the scorer was written before the run, no set meets it in full (Q8 and Q9 have no sourced error figure). The recommended set is
  the only one scored that meets it on the seven quantities a sensor can be asked for, reading the position check per axis.
