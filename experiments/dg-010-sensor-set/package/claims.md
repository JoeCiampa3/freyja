# dg-010-sensor-set: claims (round 3)

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each
(`python <script>.py`; `python run_all.py` runs all ten in order); results are in `package/data/results/`. They need the repository's
`requirements.txt` (mujoco, numpy, pyyaml, matplotlib) and read only files inside the repository.

Sources and tags. Every sensor number is in `package/data/sensors/*.yaml` with its URL and the page's words, and every one of them is
`fetch-summary`: read through a summarising fetch, not from the raw page. The controller's numbers are in the vendored files
`package/inputs/controller/` (commit `e6eb18007b93` of PR 147). `[design]` marks this goal's own choices; they are listed once in
`package/data/sets.yaml` (`design`, `estimates`, `encoder_places`, `motor_ratio`, `wiring`, `foot_options`) and in `proposal.md` (the
scorer's thresholds). `unsourced` marks a number with no source.

What changed since round 2. Review 2's findings are taken into the scripts and the claims, with the claim ids unchanged: the
locked joints' chips get reader boards and their own failure unit (C5, C19); the position check is reported per axis and as a radius
(C3, C8); the motor-side encoder's ripple is carried into the capture point (C8); the sensitivity runs in single support with every
hinge; set A3 is stated as not tested as approved (C16); boards to be made are no longer counted as buyable (C5, C21). Set **R** is
the round 1 core set corrected after review 1 (sensors on the locked joints, two chips per toe, the small encoder calibrated, two
converter boards per foot). The products the ticket names are in the package: `0027-sensor-set.md` (draft, proposed),
`sensor-list.md`, `sensor-allowances.yaml`.

## What the controller reads

- **C1.** The controller prototype reads five things per control step and nothing else: `t`, `qpos`, `qvel`, `foot_force`, `command`
  (`controller_reads.py`: `obs_keys` equals `obs_keys_used_by_wbc`). On the model that is 33 hinge angles and speeds (23 driven, 8
  locked by the gates, 2 passive toes), the free base's pose and velocity, and a 3-component floor force per foot, at 500 Hz. The model
  has 0 sensors and 0 actuators. The lines it tests the force against are 31.85 N (0.05 body weight) and 50 N (touchdown).
- **C2.** The hip's lead actuator carries no encoder in the catalogue (`catalog/actuators/cubemars-ake90-8-kv35.md`:
  `encoder_count: null`), so joint angle sensing is not "already inside the motors" for that joint.

## The headline

- **C3.** As `proposal.md` writes the scorer, **no set is eligible**: `score.py`, `rank` is empty. Set R fails S1 on two rows: Q8
  (time; no clock accuracy figure was read, `unsourced`) and Q9 (delivered torque; a sourced error figure exists only for a low-ratio
  planetary drive, none for the screw drives at the knee and ankle). S1 for R is 7 of 9 (0.78). R's S2 pass depends on how
  "horizontal position" is read (C8): it passes per axis and fails as a radius.
- **C4.** On Q1 to Q7, with the position checks read per axis, R is the only scored set that passes S1, S2 and S4 (`score.py`,
  `rank_on_q1_to_q7` = `['R']`). What passes is R's joint sensing, not R as a whole: the referee gave R's encoders, two toe chips and
  two converters to A2b, A4 and A3 with the SRI sensor, and each then passed too (review 2; not in this package's scripts). The round 1
  sets fail as drawn because none senses the 8 locked joints and the uncalibrated small encoder (1.0 deg) misses the 0.25 deg joint
  bound. R was drawn after review 1, so its pass is not an independent test of the scorer.
- **C5.** R is 49 sensors and 4 reader boards: 401 g, 112 cm3, 5,107 USD for the lines that have a price (`totals.py`). 15 ring
  encoders (RLS AksIM-2 MB029: hips, knees, ankles, lumbosacral), 20 magnet-and-chip encoders (MagnTek MT6835: shoulders, elbows, the
  8 locked joints, two per toe), 2 IMUs (Xsens MTi-3: pelvis, L1), 8 button load cells (TE FX29, four per foot), 4 converter boards
  (TI ADS131M04, two per foot) and 4 reader boards for the locked joints' chips (one each in the thorax and the head, one per
  forearm; a locked joint has no drive to read its chip). Limits of that total: 43 of the 53 items carry an estimated mass
  (`[design]` in `sets.yaml` `estimates`); the converter and reader boards are boards to be made, the converter priced as its 9 USD
  chip only and the reader not priced; the MT6835's 15 USD is a guess for a small board (the chip is "From $3.5628", out of stock at
  the one seller read); the MTi-3 needs a carrier that is not priced; the load cell is priced as its I2C version (C12). 40 % of the
  part lines are a bought part with a dated price and a stock figure. The plates around the cells (40 g a foot, an estimate), the
  harness and a CAN FD interface for the computer are not in it.

## Where the body is over its feet

- **C6.** The centre of mass's position over the support foot is set mostly by the support ankle's angle: 1.53 mm per 0.1 deg at the
  ankle, 0.84 mm at the knee, 0.22 mm at the hip and at the lumbosacral joint, standing (`kin_error.py`,
  `sensitivity_mm_per_0p1deg.stand`); the support ankle carries 73 % of the variance when every joint has the same encoder
  (`sensitivity.py`, single support).
- **C7.** No IMU in the catalogue places the centre of mass by its fused tilt alone. The 5 mm margin needs tilt to 0.10 deg one sigma
  (`sensitivity.py`, `imu_alone`); the MTi-3's dynamic roll and pitch figure is 0.8 deg, which gives 40 mm at three sigma
  (`kin_error.py`, mode `ahrs`). So the estimate must take its tilt from the support foot lying flat on the floor, through the leg's
  encoders, and use the gyro between footfalls.
- **C8.** With that reference, R passes both position checks in the three poses when each horizontal axis is checked on its own:
  centre of mass 4.55 to 4.72 mm at three sigma (limit 5 mm), capture point 8.0 to 8.8 mm (limit 15 mm) (`kin_error.py`,
  `sets.R.poses`, modes `flat` and `gyro`). Per axis is this goal's reading of the proposal's "horizontal position", chosen because the
  controller's margin shrinks the support rectangle edge by edge; it was not stated in the proposal. As a radius the centre of mass
  figure is 6.05 to 6.28 mm, a fail (`com_3sigma_radial_mm`). The pass is narrow either way and rests on conditions, each of which
  turns it into a fail:
  - reading a maker's accuracy bound as a uniform error (sigma = bound / sqrt 3, `[design]`). The largest bound that passes on every
    joint, single support, is 0.159 deg on that reading and 0.092 deg if the bound is one sigma; the ring is 0.15 deg as installed, so
    it fails (8.2 mm) on the stricter reading (`sensitivity.py`);
  - a level floor and a sole lying flat on it. An unknown sole tilt of 0.032 deg one sigma uses up the margin; 0.05 deg gives 5.35 mm
    and 0.5 deg gives 25 mm (`sensitivity.py`, `sole_tilt`). With the rings self-calibrated to 0.025 deg the allowance is 0.099 deg.
    Nothing in this package measures how flat a real sole lies;
  - the small encoders calibrated to 0.07 deg (C9); at 1.0 deg the referee computed 5.08 to 5.24 mm (review 2);
  - the motor-side encoder's ripple compensated, or speed taken from the ring. Left in, at a support-ankle speed of 60 deg/s the
    capture point is 14.7 to 15.6 mm against the 15 mm limit, and it grows with speed
    (`capture_3sigma_mm_with_encoder_ripple_at_60dps`). The ankle speeds of the controller's walk were not extracted;
  - no flexing of the links and no play at the joints beyond the encoder's own figure.
  The honest reading: the 5 mm margin the controller uses today is at or past the edge of what joint encoders can support. The first
  thing to give is the margin, or the rings must be self-calibrated (1.0 to 1.4 mm on any reading).
- **C9.** The small encoder on the arms, toes and locked joints passes the 0.25 deg joint bound only after the maker's calibration run
  (0.07 deg against 1.0 deg; `encoders.yaml`, `encoder.magntek-mt6835`). The two figures are not like for like: 0.07 is typical at
  25 C, 1.0 is the maximum over temperature. The run needs the shaft turned at a steady speed, so it would be done on a jig before
  assembly, and a jig figure does not carry over if the magnet's alignment to the chip changes on assembly. Neither was established.
  On the locked thoracic joint the centre of mass moves 1.28 mm per 0.1 deg, so an unsensed locked joint is not harmless.

## Joint speed

- **C10.** Joint speed from the motor-side encoder, band-limited to 100 Hz, has 0.44 deg/s of noise at the joint; a naive difference
  at 500 Hz has 6.0 deg/s (`kin_error.py`, `joint_speed_sigma_dps`). The gates file's 1.0 deg/s is the starting noise of the
  simulator's state, not a requirement on a sensor. The motor-side encoder's nonlinearity (1.2 deg, AS5047P, uncompensated) adds a
  ripple once per motor turn: 1.26, 2.51 and 4.19 deg/s at joint speeds of 60, 120 and 200 deg/s (`speed_ripple_from_motor_encoder_inl`).
  Through the controller's damping gain that is 1.19 N m of torque ripple at the hip at 120 deg/s, 0.22 N m at the knee and 0.003 N m
  at the ankle (`torque_ripple_through_damping`), against torque sanity limits of 277 to 363 N m. The proposal sets no threshold on
  speed; these are reported, not passed. The motor-side encoder is whatever the chosen drive carries; AS5047P is an assumption.

## The floor force

- **C11.** Four button load cells per foot, 100 lbf (444.8 N) each, read by a 24-bit converter, with their hysteresis as specified
  (0.8 % of range): landing after a swing-phase zero, 0.016 N of error; lifting off after stance, 3.56 N a cell, 7.12 N as a root sum
  of squares against the 8.0 N limit, 14.2 N if all four err the same way (`contact_force.py`, `load_cells`). So the check passes on
  the root sum and would fail on the worst sum. Total force at body weight errs by 8.1 N (1.3 %); the centre of pressure by 1.1 mm
  along the foot and 0.6 mm across.
- **C12.** The cell choice has three open ends, none closed here. (a) The peak design load (1.5 body weights on one foot, `[design]`)
  puts 478 N on each cell of a pair, 7 % over the 444.8 N range; the cell survives (overload 1,112 N) but reads past its range. (b)
  The next range, 200 lbf (889.6 N), holds the peak but fails the lift-off check as specified (14.2 N), passing only if hysteresis
  scales with the load excursion, which is an assumption (`load_cells_larger_range`). (c) The priced part (RS, 34.95 GBP, 29 in
  stock) is the I2C version; the converter board needs the millivolt version, whose single-piece price and stock were not confirmed.
  A 1,000 N FX29 does not exist; round 1 was wrong to use one.
- **C13.** Six-axis sensors at the ankle, each scored the same way (`contact_force.py`, `six_axis`): SRI M3714B passes at 8.0 N
  (hysteresis 0.5 % of 1,600 N), exactly at the limit, with no price read; Bota SensONE T15 fails at 24 N (its 2 % accuracy; no
  hysteresis figure read) at 5,050 EUR each; Kunwei KWR75D gives 3.5 N but its 700 N range is under the 956 N peak; ATI Mini45 and
  Bota Rokubi have no usable figure. Round 1's "a six-axis sensor does not pass" was wrong as a general statement. A 70 mm by 23 to
  35 mm sensor takes 35 to 53 % of the 65 mm between the ankle axis and the floor (`totals.py`, `fit`); the load-cell stack takes
  17 %.
- **C14.** Contact from motor current alone cannot be shown to meet the controller's 31.85 N line. That force makes 1.05 N m at the
  ankle, knee or hip when standing (0.6 to 0.8 % of the reference peak torques), and 4.1 N m at the knee and 7.1 N m at the hip in the step pose (the ankle still 1.05)
  (`contact_force.py`, `motor_current`). The one sourced friction figure (Katz 2018, a 6:1 planetary unit: 0.09 N m plus 4 % of
  torque) gives 0.90 N m of error on the 20.3 N m an ankle holds on one foot, 86 % of the signal; no figure was read for a screw
  drive. Against that, Bledt 2018 reports 99.3 % correct contact detection on a quadruped without foot sensors, by fusing gait phase,
  foot height and a force estimate; that is a detection rate, not a force accuracy, and it is on low-ratio drives.

## What no sensor in the set gives

- **C15.** Heading and place on the floor are not measured by any set. The controller itself reads neither as an absolute: it is the
  test harness's `Command` (in `proto.py`) that reads the true pelvis position to steer. On the real body the base's position and
  velocity come from leg odometry, relative to the support foot; the drift figures in the catalogue (1.67 to 3.4 % of distance) are
  other robots' with other sensor suites, and none is this set's. A camera or a marker system would close it; both were pruned in P1.
- **C16.** Delivered joint torque (Q9) is not measured by any set scored. It is inferred from motor current, with a sourced error for
  a planetary drive only (about 10 % static on Cheetah 3, Katz 2018). The approved approach A3 included joint torque sensors; no
  priced one was found, so A3 was scored without them (six-axis sensors at the ankles only, 15,472 USD) and **A3 was not tested as
  approved**. What joint torque sensing would cost or buy is unknown here.

## Wiring and the bus

- **C17.** Classic CAN at 1 Mbit/s cannot carry the legs at 500 Hz: 122 to 149 % load on a leg's bus, 81 % on an arm's, 61 % on the
  trunk's, against a 50 % limit (`bus_load.py`). CAN FD on five buses (one per limb, one for the trunk) passes for every set, R at
  45 % on a leg. The computer's two own CAN controllers are not enough: both legs on one gives 91 % for R, arms and trunk on the
  other 70 % (`two_buses`), so R needs a five-port CAN FD adapter or a board per limb. Frame sizes are `[design]`. The IMUs (serial
  lines) and the toe chips (read by the foot's board) are not on a bus.
- **C18.** Conductors crossing a joint, on the plan in `sets.yaml` `wiring` (`[design]`, a plan and not a result): 4 at each limb
  joint and at L1, 12 at the lumbosacral joint (`totals.py`, `wiring`). The plan has each sensor report to a board in its own
  segment; for the locked joints' chips that board is the reader board of C5, which is on the limb's or the trunk's bus and whose
  traffic is not in C17's load (the referee judged it too small to cross 50 %).

## Single failures

- **C19.** With R, 2 kinds of single failure lose a quantity outright: a drive's current sensing (Q9), and a locked joint's chip or
  its reader board (that joint's angle; a quantity the controller reads) (`failures.py`). The second has one mitigation that is an
  argument about the lock and not a second sensor, so it is not counted: a locked joint keeps its last known angle. The round 1 sets
  count 2 to 3 and 1 to 2, without sensing the locked joints at all. The reasoning per unit is in `data/failure_model.yaml` and is
  argument, not test; the toe's two chips cover each other only because each is read by a different one of the foot's two converter
  boards (`sets.yaml`, R). The pelvis IMU has no spare in R: its loss degrades Q3 to Q6. Set A4's spare IMUs on the feet were not
  shown to buy more than that.

## Size and fit

- **C20.** Largest share of a segment's inner volume: the feet, 4.1 %; the forearms, 1.1 %; every other segment under 0.6 %
  (`totals.py`, `per_segment`). Those volumes leave out the load-cell plates, the magnets' mounts and the harness. The 29 mm ring
  does not fit the toe (toe box 25 mm high), so the toe uses the chip; the toe check compares only the chip's package (5 mm) with the
  toe box, not the 10 by 2.5 mm magnet the maker recommends nor two chips sharing one magnet, and no mounting is drawn. Whether a
  29 mm ring fits around each hip, knee, ankle and lumbosacral axis was not checked: the joints have no shaft geometry yet. The ring
  comes in 22 to 80 mm sizes (`encoders.yaml`).
- **C21.** Bought singly from a named seller with a stock figure when read: the ring encoder, the MTi-3 module, the I2C load cell, the
  converter chip. Not buyable as drawn: the converter boards and the reader boards (to be made), a board for the MT6835 (none read),
  the MTi-3's carrier (not priced), the millivolt load cell (not confirmed). Two parts first chosen were out of stock when read and
  were swapped before any result was computed (MicroStrain 3DM-CV7 to MTi-3, ICM-42688-P to a BNO085 board).
## Corrections after review 3 (the last round; not refereed)

Review 3 found errors in the claims above. The claims are left as reviewed; the corrections are here and in the products.

- **C9.** The locked thoracic joint moves the centre of mass 0.128 mm per 0.1 deg, not 1.28 (that is per degree). A locked joint
  needs its angle known to about a degree, not a tenth.
- **C5.** The 401 g includes the load-cell plates (80 g, an estimate); the sensors and boards alone are 321 g. 3,585 of the 5,107 USD
  is the ring encoder at one seller's set price, which the page does not tie to a ring size.
- **C8.** With self-calibrated rings the centre of mass figure is 0.8 to 1.9 mm over the readings, not "1.0 to 1.4 on any reading".
  The ripple figure is the mildest case (support ankle only); with ankle, knee and hip at 60 deg/s the referee gets 16.6 to 17.2 mm.
- **C12.** "A 1,000 N FX29 does not exist" is unsupported: 200 lbf is 889.6 N and the maker rounds it to 1,000 N.
- **C16.** No joint torque sensor was catalogued at all; "no priced one was found" overstated the search.
- **C18.** By the plan's own rules: 4 conductors at the neck (the head's reader board), and 16 at the thoracolumbar joint if the
  computer is in the chest, not 4.
- **C19.** A toe's two chips share one magnet (a single failure not counted), and a joint that has lost its output encoder loses its
  absolute angle at the next power-off.
- **C21.** One swap (the pelvis IMU) came after a first run had computed results with the earlier part; the gyro-mode result passes
  with either. The MT6835 chip was out of stock at the one seller read.
