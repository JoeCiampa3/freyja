# dg-010-sensor-set: claims (round 2)

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each
(`python <script>.py`; `python run_all.py` runs all ten in order); results are in `package/data/results/`. They need the repository's
`requirements.txt` (mujoco, numpy, pyyaml, matplotlib) and read only files inside the repository.

Sources and tags. Every sensor number is in `package/data/sensors/*.yaml` with its URL and the page's words, and every one of them is
`fetch-summary`: read through a summarising fetch, not from the raw page. The controller's numbers are in the vendored files
`package/inputs/controller/` (commit `e6eb18007b93` of PR 147). `[design]` marks this goal's own choices; they are listed once in
`package/data/sets.yaml` (`design`, `estimates`, `encoder_places`, `motor_ratio`, `wiring`, `foot_options`) and in `proposal.md` (the
scorer's thresholds). `unsourced` marks a number with no source.

What changed since round 1. The scorer now runs as `proposal.md` writes it (S1 over Q1 to Q9). The sets of round 1 (A1 to A4, A2b,
A2c) are kept and scored; a new set **R** answers the review's findings (sensors on the locked joints, two chips per toe, the small
encoder calibrated, two converter boards per foot). The load cell is scored at a range the maker sells, with its hysteresis as
specified. Every six-axis entry is scored. The products the ticket names are in the package: `0027-sensor-set.md` (draft, proposed),
`sensor-list.md`, `sensor-allowances.yaml`.

## What the controller reads

- **C1.** The controller prototype reads five things per control step and nothing else: `t`, `qpos`, `qvel`, `foot_force`, `command`
  (`controller_reads.py`: `obs_keys` equals `obs_keys_used_by_wbc`). On the model that is 33 hinge angles and speeds (23 driven, 8
  locked by the gates, 2 passive toes), the free base's pose and velocity, and a 3-component floor force per foot, at 500 Hz. The model
  has 0 sensors and 0 actuators. The lines it tests the force against are 31.85 N (0.05 body weight) and 50 N (touchdown).
- **C2.** The hip's lead actuator carries no encoder in the catalogue (`catalog/actuators/cubemars-ake90-8-kv35.md`:
  `encoder_count: null`), so joint angle sensing is not "already inside the motors" for that joint.

## The headline

- **C3.** As `proposal.md` writes the scorer, **no set is eligible**: `score.py`, `rank` is empty. Set R fails S1 only, on two rows:
  Q8 (time; no clock accuracy figure was read, `unsourced`) and Q9 (delivered torque; a sourced error figure exists only for a
  low-ratio planetary drive, none for the screw drives at the knee and ankle). S1 for R is 7 of 9 (0.78). The controller reads Q1 to
  Q8; Q9 is what it commands and assumes delivered.
- **C4.** On Q1 to Q7, R is the only set that passes S1, S2 and S4 (`score.py`, `rank_on_q1_to_q7` = `['R']`). Every round 1 set fails
  S1 and S2 there: none senses the 8 locked joints, and the uncalibrated small encoder (1.0 deg) misses the 0.25 deg joint bound on
  the arms and toes (`kin_error.py`, `joint_angle_sigma_deg`).
- **C5.** R is 49 sensors, 385 g, 100 cm3, 5,107 USD (`totals.py`): 15 ring encoders (RLS AksIM-2 MB029: hips, knees, ankles,
  lumbosacral), 20 magnet-and-chip encoders (MagnTek MT6835: shoulders, elbows, the 8 locked joints, two per toe), 2 IMUs (Xsens
  MTi-3: pelvis, L1), 8 button load cells (TE FX29, four per foot) and 4 converter boards (TI ADS131M04, two per foot). Limits of
  that total: 39 of the 49 items carry an estimated mass (the rings 12 g, the chips 3 g, the boards 4 g, `[design]` in
  `sets.yaml` `estimates`); the MT6835's price is an estimate (15 USD a board; the chip is "From $3.5628" and was out of stock at the
  one seller read); the load cell is priced as its I2C version, which is not the version the converter reads (C12). 58 % of the part
  lines have a dated price and a stock figure. The plates around the cells (40 g a foot, an estimate) and the harness are not in it.

## Where the body is over its feet

- **C6.** The centre of mass's position over the support foot is set mostly by the support ankle's angle: 1.53 mm per 0.1 deg at the
  ankle, 0.84 mm at the knee, 0.22 mm at the hip and at the lumbosacral joint, standing (`kin_error.py`,
  `sensitivity_mm_per_0p1deg.stand`); the support ankle carries 74 % of the variance when every joint has the same encoder
  (`sensitivity.py`).
- **C7.** No IMU in the catalogue places the centre of mass by its fused tilt alone. The 5 mm margin needs tilt to 0.10 deg one sigma
  (`sensitivity.py`, `imu_alone`); the MTi-3's dynamic roll and pitch figure is 0.8 deg, which gives 40 mm at three sigma
  (`kin_error.py`, mode `ahrs`). So the estimate must take its tilt from the support foot lying flat on the floor, through the leg's
  encoders, and use the gyro between footfalls.
- **C8.** With that reference, R passes both position checks in the three poses: centre of mass 4.55 to 4.72 mm at three sigma (limit
  5 mm), capture point 8.0 to 8.8 mm (limit 15 mm) (`kin_error.py`, `sets.R.poses`, modes `flat` and `gyro`). The pass is narrow, and
  it rests on three things this goal chose or assumed, each of which can turn it into a fail:
  - reading a maker's accuracy bound as a uniform error (sigma = bound / sqrt 3, `[design]`). The largest ring-encoder bound that
    passes is 0.162 deg on that reading, 0.093 deg if the bound is one sigma; the ring is 0.15 deg as installed, so it fails (8.0 mm)
    on the stricter reading (`sensitivity.py`, `largest_bound_that_passes_deg`, `table`);
  - a level floor and a sole lying flat on it. An unknown sole tilt of 0.038 deg one sigma uses up the margin; 0.05 deg gives 5.26 mm
    and 0.5 deg gives 25 mm (`sensitivity.py`, `sole_tilt`). With the rings self-calibrated to their 0.025 deg figure the allowance
    rises to 0.10 deg. Nothing in this package measures how flat a real sole lies;
  - no flexing of the links, no play at the joints beyond the encoder's own figure.
  The honest reading: the 5 mm margin the controller uses today is at the edge of what joint encoders can support, and the first
  thing to give is the margin, not the encoder.
- **C9.** The small encoder on the arms, toes and locked joints passes the 0.25 deg joint bound only after the maker's calibration run
  (0.07 deg against 1.0 deg uncalibrated; `encoders.yaml`, `encoder.magntek-mt6835`). The run needs the shaft turned at a steady
  speed; whether that can be done on an assembled joint with a limited range was not established. On the locked thoracic joint the
  centre of mass moves 1.28 mm per 0.1 deg, so an unsensed locked joint is not harmless: a joint locked by a brake or a pin still
  needs its angle known once.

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
- **C16.** Delivered joint torque (Q9) is not measured by any set. It is inferred from motor current, with a sourced error for a
  planetary drive only (about 10 % static on Cheetah 3, Katz 2018). Joint torque sensors (set A3) would measure it at 15,472 USD for
  the set and were not shown to be needed by anything the controller reads.

## Wiring and the bus

- **C17.** Classic CAN at 1 Mbit/s cannot carry the legs at 500 Hz: 122 to 149 % load on a leg's bus, 81 % on an arm's, 61 % on the
  trunk's, against a 50 % limit (`bus_load.py`). CAN FD on five buses (one per limb, one for the trunk) passes for every set, R at
  45 % on a leg. The computer's two own CAN controllers are not enough: both legs on one gives 91 % for R, arms and trunk on the
  other 70 % (`two_buses`), so R needs a five-port CAN FD adapter or a board per limb. Frame sizes are `[design]`. The IMUs (serial
  lines) and the toe chips (read by the foot's board) are not on a bus.
- **C18.** Conductors crossing a joint, on the plan in `sets.yaml` `wiring` (`[design]`; sensors report to a board in their own
  segment, boards share the limb's bus): 4 at each limb joint and at L1, 12 at the lumbosacral joint (`totals.py`, `wiring`).

## Single failures

- **C19.** With R, 1 kind of single sensor failure loses a quantity outright (a drive's current sensing: Q9), and none loses a
  quantity the controller reads; the round 1 sets have 1 to 2 that do (`failures.py`). The reasoning per unit is in
  `data/failure_model.yaml` and is argument, not test: for example that a toe's second chip covers the first, and that a foot's two
  converter boards split heel and ball. The pelvis IMU has no spare in R: its loss degrades Q3 to Q6 (the L1 IMU and the flat-foot
  reference carry on at lower quality). Set A4's spare IMUs on the feet were not shown to buy more than that.

## Size and fit

- **C20.** Largest share of a segment's inner volume: the foot, 4.1 % for both feet's sensors (`totals.py`, `per_segment`); every
  other segment is under 0.6 %. The 29 mm ring does not fit the toe (toe box 25 mm high), so the toe uses the chip
  (`toe_encoder_fit`). Whether a 29 mm ring fits around each hip, knee, ankle and lumbosacral axis was not checked: the joints have
  no shaft geometry yet. The ring also comes in 22 to 80 mm sizes (`encoders.yaml`).
- **C21.** Every part in R can be bought one at a time from a named seller except where stated in C5 and C12 (the MT6835 board and the
  millivolt load cell). Two parts first chosen were out of stock when read and were swapped before any result was computed
  (MicroStrain 3DM-CV7 to MTi-3, ICM-42688-P to a BNO085 board).
