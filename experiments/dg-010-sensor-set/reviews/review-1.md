# Athena review 1, dg-010-sensor-set (commit 9fd7324)

## Result in short

The arithmetic reproduces: `run_all.py` in a scratch copy gave all 8 result JSON files byte-identical. The headline does not survive. "One set is eligible, A2c, with no single failure losing a read quantity" fails on four counts.

1. `score.py` computes S1 over Q1 to Q8. `proposal.md` defines S1 over Q1 to Q9 and requires 1.0. Q9 (delivered torque) has no sourced error, so no set reaches 1.0 as written.
2. The toes have one encoder each and no motor encoder. Losing one loses Q1 and Q2 for that joint, so S3 is not 0.
3. A2c's 29 mm ring encoder is put on a toe whose model box is 25 mm high.
4. A2c beats A2b only because the MT6835 is scored uncalibrated. With its autocal figure, A2b ranks first at 4,957 USD against 7,197.

## Checks against the ticket

- **First product missing.** The ticket asks for a draft `decisions/0027-sensor-set.md`, status `proposed`. No such file exists in the export, in the package or in `decisions/`.
- **Living sensor list.** It is not assembled as a ready-to-copy item. It exists only spread over `data/sets.yaml` and `data/results/totals.json`.
- **Resolution and rate.** The ticket asks what must be measured "at what resolution and rate". The package gives thresholds for CoM, capture point, angle and force, but no per-quantity resolution and rate table.
- **Approved scorer only partly run.** S4 "conductors leaving each segment" is not computed (ticket: "wiring and bus load"). S2 "torque ripple from speed noise through the damping gains: reported" is not computed. S6 "largest dimension against where it must sit" is done for the foot force parts only, not for any encoder.
- **Promising line.** Eight of the 33 hinges (tj, cj, wrist) have no sensor. `kin_error.py` sets their error to 0, so S1 counts them as covered. They are not "measured or estimated by a named sensor with a sourced error figure".
- **Frozen items.** The L1 IMU is present. No violation found.

## Numbers from my checks

**Rank sensitivity.** I reran the full package with MT6835 `accuracy_user_autocal_deg` = 0.07. Rank became A2b (4,957), A4 (4,997), A2c (7,197), A2 (4,938, one S3 loss). The catalogue also holds `encoder.same-sky-amt222b` at 0.2 deg (price and size unread), which passes the 0.25 rule and was not scored. A check that settles it: state whether per-joint calibration counts as a "sourced error", then score both.

**Locked joints.** Standing CoM sensitivity per 0.1 deg: tj_fe and tj_lat 1.28 mm, against ankle 1.53, knee 0.84, hip 0.22. With A2c encoders, an unsensed locked-joint bound of 0.5 deg gives 4.85 mm (3 sigma) and 1.0 deg gives 5.22 mm, a fail.

**Level floor.** The C5 pass leaves no room for an unmodelled sole tilt. A 1-sigma tilt of 0.035 deg gives 5.03 mm (fail), 0.1 deg gives 6.9 mm and 0.5 deg gives 25 mm.

**Toe fit.** `sim/models/freyja.xml` toe geom half-height is 0.0125 m, so 25 mm total, with the hinge along y. MRA029 is 29 mm OD (`encoders.yaml`), before the readhead. The v3 skin near the toe hinge is about 25 to 30 mm thick (rough vertex slice), so less inside the 5 mm shell. MRA022 (21.5 mm OD) is listed but not priced or specified in the set, and its system thickness is 12.45 mm.

**Load cell capacity.** The largest FX29 is 200 lbf = 889.6 N, not 1000 N. The "1000 N" comes from the maker's rounded "50N to 1000N"; `te-fx1901` in the same file converts 200 lbf to 890. The sizing peak is 955 N, so the `sets.yaml` rule "each cell sized to carry a whole foot's peak alone" is not met.

**Load cell part.** The priced line `foot.te-fx29-100lbf` is described in `addendum.yaml` as the digital 14-bit I2C part (444.8 N). The design reads an unamplified mV/V output with an ADS131M04. An I2C part cannot do that. Its range is also below the 477.8 N per-cell peak the script computes. The other FX29 price (ZAR, `...040B...`) is also a 100 lbf part.

**Hysteresis.** The maker gives 0.8 % of span. Read as written, four cells give 14.2 N rss (890 N span) or 16 N (1000 N), a fail against 8 N. The 7.6 N pass rests on the `[design]` rescaling to the 478 N excursion.

**Six-axis comparison.** `foot.sri-m3714b` in the package's own `foot.yaml` has 0.5 % FS hysteresis, 1600 N, 70 x 23 mm. Treated exactly as the cells are, it gives 4.8 N. Even at full scale it gives 8.0 N, which passes. C10 compared only the Bota, using its 2 % "accuracy" figure against the cells' hysteresis alone.

**Two-bus figure.** `bus_load.py` `two_buses` assumes one converter per foot (2 boards). A2c has 4, so both legs on one bus is 2 x 45.3 = 90.7 %, not 84 %. The traffic also omits both IMUs (the MTi-3 has no CAN) and any board for the toe encoders.

**Speed ripple (C8).** The 0.44 deg/s is white noise only. A once-per-rev INL of 1.2 deg on the motor encoder gives a joint speed error of about 1.3, 2.5 and 4.2 deg/s at 60, 120 and 200 deg/s of joint speed. The figure does not depend on the gear ratio for the first harmonic. The gates' 1.0 deg/s is `initial_noise` (initial-condition perturbation), not a running sensor-noise budget.

**Controller attribution (C17).** The thing that "steers by the pelvis's position" is the harness `Command` in `proto.py`, which reads the true `data.xpos` outside `obs`. `wbc_walk` integrates its own path from the command, starting from the feet's heading, and then needs an odometry pose and a relative heading consistent with that path.

## Not checked

Web sources (every figure is `fetch-summary`; I checked no URL), the lit. drift and contact numbers against their papers, and CAN frame lengths.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `obs()` in `proto.py` and the `obs[...]` uses in `wbc.py` give the five keys; rerun gives 33 hinges (23/8/2), 0 sensors, 0 actuators, 31.85 and 50 N. |
| C2 | upheld | Catalogue file has `encoder_count: null` and "No encoder is listed"; that the AKE90-8 is the hip's "lead" is a concept, not a decision record I found. |
| C3 | weakened | 1.53, 0.84, 0.22 mm and 74 % reproduce, but "almost entirely the ankle" omits tj_fe/tj_lat at 1.28 mm per 0.1 deg (above the knee), which have no sensor; the 74 % is one ankle encoder on the worst axis. |
| C4 | upheld | Every catalogue IMU with a dynamic figure is 0.5 to 2.5 deg against 0.10 needed; MTi-3 sets give 38.9 to 40.3 mm. Seven entries have no figure. |
| C5 | weakened | A2c is 4.72 mm (4.74 is A2), capture 8.8 reproduces; holds only with zero locked-joint error and a perfectly level, rigid sole: 0.035 deg 1-sigma tilt fails 5 mm. |
| C6 | upheld | 4.64, 8.04, 2.68, 1.34 mm and 0.16 deg reproduce (standing pose; the single-support pose is slightly worse, 4.72 and 0.159). |
| C7 | upheld | Ring 0.15 passes, on-axis magnetic chips 1.0 to 1.2 deg fail as installed, MT6835 0.07 after autocal; MA732 optimum is 0.7, so "0.8 to 1.2" is slightly off. |
| C8 | weakened | 0.44 and 6.0 deg/s reproduce, but omit motor-encoder INL ripple (1.3 to 4.2 deg/s at 60 to 200 deg/s); ratio and 10 kHz are unsourced or design; 1.0 deg/s is initial noise only. |
| C9 | weakened | Noise 0.036 N reproduces; 1000 N cell does not exist (890 N < 955 N peak); 7.6 N pass needs a design rescaling (14 to 16 N as specified); priced part is I2C and cannot feed the converter. |
| C10 | refuted | The package's SRI M3714B (0.5 % FS hysteresis) gives 4.8 to 8.0 N by the cells' own treatment, passing and beating or matching them; only the Bota was compared, on a different error term. |
| C11 | weakened | 1.05 N m and 0.6 to 0.8 % reproduce for standing; step pose gives 4.1 to 7.1 N m, unmentioned; `lit.bledt-2018` (99.3 % contact detection without foot sensors) is in the catalogue and ignored; torque papers were unread (fetch budget), not absent. |
| C12 | weakened | 122, 149 and 45.3 % reproduce, but "both legs on one bus is 84 %" is for one converter per foot; A2c is 90.7 %. IMU and toe-encoder traffic omitted. |
| C13 | refuted | Toe joints have no motor encoder (`kin_error.py` says so), so one toe encoder failure loses Q1 and Q2; `failure_model.yaml` wrongly gives every joint encoder a motor-encoder fallback. |
| C14 | refuted | Under the proposal as written S1 spans Q1 to Q9 and `score.py` drops Q9, so no set reaches 1.0; A2c's S3 = 0 is false (toes) and its toe ring does not fit; MT6835 autocal flips the rank to A2b at 4,957 USD. "26 %" is of item count (mass share is about 11 %). |
| C15 | weakened | 4.1 % foot and under 0.6 % elsewhere reproduce, but encoder and board volumes are estimates, wiring and readheads are excluded, and a volume share hides that the 29 mm toe ring does not fit a 25 mm toe. |
| C16 | weakened | Listed prices and stock strings match the data, but the cell line is the wrong part (100 lbf, I2C), the converter is a bare chip with no board, the MTi-3 needs a carrier, and the ring set's size for that price is unknown. |
| C17 | weakened | 1.67, 3.4 and under 5 % match the entries, but come from other sensor suites (the note says Atlas used foot F/T contact) and a quadruped, not this MEMS set; the pelvis-position steering is the harness reading truth, not the controller. |
