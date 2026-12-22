# dg-010-sensor-set: claims

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each
(`python <script>.py`; `python run_all.py` runs all nine in order); results are in `package/data/results/`. They need the repository's
`requirements.txt` (mujoco, numpy, pyyaml, matplotlib) and read only files inside the repository.

Sources and tags. Every sensor number is in `package/data/sensors/*.yaml` with its URL and the page's words, and every one of them is
`fetch-summary`: read through a summarising fetch, not from the raw page. The controller's numbers are in the vendored files
`package/inputs/controller/` (commit `e6eb18007b93` of PR 147). `[design]` marks this goal's own choices; they are listed once in
`package/data/sets.yaml` (`design`, `estimates`, `encoder_places`, `motor_ratio`) and in `proposal.md` (the scorer's thresholds).
`unsourced` marks a number with no source.

## What the controller reads

- **C1.** The controller prototype reads five things per control step and nothing else: `t`, `qpos`, `qvel`, `foot_force`, `command`
  (`controller_reads.py`: `obs_keys` equals `obs_keys_used_by_wbc`). On the model that is 33 hinge angles and speeds (23 driven, 8
  locked by the gates, 2 passive toes), the free base's pose and velocity, and a 3-component floor force per foot, at 500 Hz. The model
  has 0 sensors and 0 actuators (`controller_reads.json`, `model`). The lines it tests the force against are 31.85 N (0.05 body
  weight) and 50 N (touchdown).
- **C2.** The hip's lead actuator carries no encoder in the catalogue (`catalog/actuators/cubemars-ake90-8-kv35.md`:
  `encoder_count: null`, "No encoder is listed"), so joint angle sensing is not "already inside the motors" for that joint; it comes
  with whatever drive board is chosen, plus what this set adds.

## Where the body is over its feet

- **C3.** The centre of mass's position over the support foot is set almost entirely by the support ankle's angle: 1.53 mm per 0.1 deg
  at the ankle, 0.84 mm at the knee, 0.22 mm at the hip, standing (`kin_error.py`, `sensitivity_mm_per_0p1deg.stand`); the support
  ankle's two encoders carry 74 % of the error's variance when every joint has the same encoder (`sensitivity.py`,
  `share_of_variance_from_the_support_ankle`).
- **C4.** No IMU in the catalogue can place the centre of mass by its fused tilt alone. The 5 mm margin needs the tilt to 0.10 deg, one
  standard deviation (`sensitivity.py`, `imu_alone`); the best dynamic roll and pitch figure read is 0.5 deg (Xsens MTi-630,
  MicroStrain 3DM-CV7), 0.8 deg for the MTi-3, which gives 39 to 40 mm at three standard deviations (`kin_error.py`, sets A2 to A4,
  mode `ahrs`, `com_3sigma_mm`), eight times the margin.
- **C5.** Referenced to a flat support foot through the leg's ring encoders, and carried by the rate gyro for 0.4 s `[design]` between
  such references, the same quantity is 4.74 mm at three standard deviations against 5 mm, and the capture point 8.8 mm against 15 mm,
  in all three poses (`kin_error.py`, set A2c, modes `flat` and `gyro`). The gyro's part in it is under 0.01 mm: the MTi-3's 6 deg/h
  and 0.003 deg/s/sqrt(Hz) are far inside what is needed, so the IMU is not the critical part; the ankle encoders are.
- **C6.** C5's pass is narrow and rests on one reading. With the ring encoder's as-installed bound of 0.15 deg read as a uniform error
  it passes (4.64 mm standing); read as one standard deviation it fails (8.04 mm); at the maker's before-installation figure
  (0.05 deg) or after self-calibration (0.025 deg) it passes under every reading (2.68 and 1.34 mm at worst) (`sensitivity.py`,
  `table`). The largest encoder bound that passes under the scorer's reading is 0.16 deg.
- **C7.** The scorer's joint angle rule (0.25 deg) is met by the ring encoder as installed (0.15 deg) and failed by every on-axis
  magnetic chip as installed: 0.8 to 1.2 deg for the AS5047P, AS5048A and MA732, 1.0 deg for the MT6835, which reaches 0.07 deg only
  after a calibration run (`data/sensors/encoders.yaml`; `kin_error.py`, `joint_angle_sigma_deg`, `passes_0p25deg`).
- **C8.** Joint speed taken from a 14-bit motor-side encoder (0.068 deg noise) through an 8 to 1 drive is 0.44 deg/s when limited to
  100 Hz `[design]`, against 6.0 deg/s for a plain difference at the control rate (`kin_error.py`, `joint_speed_sigma_dps`). The
  gates start every run with 1.0 deg/s of joint speed noise. The speed estimate therefore belongs in the drive, at its own sample
  rate, and not in the controller.

## The floor force

- **C9.** Four 1000 N load cells per foot read by a 24-bit converter resolve the floor force to 0.04 N of noise at 4000 samples a
  second; zeroed while the foot is in the air, that is the whole error at touchdown. Coming down from the stance load the four cells'
  hysteresis leaves 7.6 N (root sum of squares) against the 8.0 N rule, and 15.3 N if all four err the same way; without zeroing in
  swing the cells' zero repeatability gives 16 N, which fails (`contact_force.py`, `load_cells`). The centre of pressure on a foot
  carrying body weight is known to 1.1 mm along the foot.
- **C10.** A six-axis sensor does not do better on these lines by the figures read: the Bota SensONE T15's accuracy (under 2 % of
  1200 N), treated as the cells' hysteresis is, leaves 19.1 N at lift-off; it is 35 mm high, 53 % of the 65.5 mm between the floor and
  the ankle's axis, and 70 mm across on a 100 mm sole (`contact_force.py`, `six_axis`; `totals.py`, `fit`). The load-cell stack is
  about 11 mm (17 %), of which 6 mm is an estimate for the plates.
- **C11.** Motor current alone cannot be shown to see the controller's force line: 31.85 N under the sole's centre makes 1.05 N m at
  the ankle, knee and hip in the standing pose, 0.6 to 0.8 % of those joints' reference peak torques (`contact_force.py`,
  `motor_current`). No sourced figure for torque-from-current accuracy was found at all (`data/sensors/drivers.yaml`, the three `lit.`
  entries are empty), so set A1 has no sourced floor force.

## Wiring and failures

- **C12.** One command and one reply per drive per control step does not fit classic CAN at 1 Mbit/s on any limb (a leg's six drives
  need 122 % of the bus, with the foot boards 149 %); on CAN FD at 5 Mbit/s five buses (two legs, two arms, trunk) carry it at 45 % or
  less, inside the 50 % rule (`bus_load.py`). The computer module's two CAN controllers are not enough: both legs on one bus is 84 %
  (`bus_load.py`, `two_buses`; `data/sensors/addendum.yaml`, `compute.nvidia-jetson-thor-can`). Frame lengths are textbook
  approximations, `unsourced`.
- **C13.** With each foot's four cells on one converter board, that board is the one single sensor failure that loses a quantity the
  controller reads (that foot's force). Splitting each foot's cells over two boards (heel pair, ball pair) removes it; so does a spare
  IMU in each foot, less surely. No other single sensor failure in the core sets loses a read quantity: every joint has two encoders
  and the pelvis IMU is backed by the L1 IMU through the spine's encoders (`failures.py`; reasoning in `data/failure_model.yaml`).

## The ranking

- **C14.** Under the scorer as written in `proposal.md`, one set is eligible: A2c, ring encoders on all 23 driven joints and both
  toes, two MTi-3 IMUs, eight load cells on four converter boards. 39 sensors, about 0.45 kg (26 % of the items by catalogue mass, the
  rest estimated), 0.10 litre, 7,197 US dollars at single-unit prices read on 2026-12-22 (`score.py`, `rank`; `totals.py`).
  A2, A2b and A4 fail only the 0.25 deg rule on the arms' and toes' on-axis chips and cost about 4,950 dollars; A3 fails the force
  rule and costs 15,472; A1 covers 2 of the 8 read quantities with a sourced figure.
- **C15.** The sensors take little room: the largest share of a segment's inner volume is 4.1 % in the foot; every other segment is
  under 0.6 % (`totals.py`, `per_segment`, `share_of_inner_volume`, against `data/envelope/<body>.yaml` `inner_volume_l.t5`).
- **C16.** Every line of A2c had a dated single-unit price and a stock line on 2026-12-22: the ring encoder set at 221.27 euro (MAB
  Robotics, "InStock"), the MTi-3 at 326.74 pounds (Digi-Key UK, 471), the FX29 cell at 34.95 pounds for the 100 lbf part (RS, 29;
  the 200 lbf range the sizing uses was not priced), the converter at 12.98 Canadian dollars (Digi-Key, 3,349)
  (`totals.py`, `lines`). The MicroStrain 3DM-CV7-AHRS first chosen for the pelvis showed 0 in stock and was replaced.

## What no sensor in the set gives

- **C17.** Heading and the place on the floor are not measured by any body-mounted sensor in the sets. Leg odometry gives position
  relative to the support foot; published drift is 1.67 % of distance on Atlas and 3.4 % on ANYmal, under 5 % in a third source
  (`data/sensors/reference-robots.yaml`, `lit.camurri-2020-pronto`, `lit.hartley-2020-invariant-ekf`): 0.17 to 0.5 m over the walking
  test's 10 m. The controller at this commit steers by the pelvis's position along the walk, so it must take that from odometry and
  must not need heading.
