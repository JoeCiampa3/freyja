# Athena review 2, dg-010-sensor-set (commit 5469a07)

## Result in short

The arithmetic reproduces. `run_all.py` rerun in place gave all 8 result JSON files byte-identical, and `sensor-list.md` and `sensor-allowances.yaml` unchanged. The problems are in what the scripts were told.

1. **Set A3 has no joint torque sensors.** `proposal.md` defines A3 as six-axis at the ankles plus joint torque sensors. The `sets.yaml` entry has `joint_torque: current`, and its parts list is encoders, 2 IMUs and 2 Bota units. The 15,472 USD in C16 and in `0027` contains no torque sensor. The catalogue has no priced one.
2. **The 8 locked joints have no drive.** R's chips on them have no motor encoder, no reader, no board, no price and no wiring. `kin_error.py` still gives them motor-encoder speed noise. `failure_model.yaml` gives them a motor-encoder fallback. `bus_load.py` says "read by that joint's drive". This is the review 1 toe defect again, on 8 joints.
3. **R's 5 mm pass is a per-axis reading.** `kin_error.py` takes `max(x, y)`. The proposal says "horizontal". The radial (root sum) value is 6.05 to 6.28 mm at three sigma, a fail. Per-axis can be defended, since `cop_margin_mm` shrinks a rectangle edge by edge, but the package never says it chose this.
4. **The pass also needs the MT6835 calibration**, which C8 does not list among its conditions. With the small encoders at 1.0 deg, the centre of mass is 5.08 to 5.24 mm (fail).

## What I ran

All scratch work is under `_scratch/` in the scratch directory.

**Radial against per-axis, R, three sigma, mm** (limit 5):

| pose | per-axis max | radial | radial with rings self-calibrated |
|---|---|---|---|
| stand | 4.64 | 6.18 | 1.05 |
| single | 4.72 | 6.28 | 1.07 |
| step | 4.55 | 6.05 | 1.03 |

**C8 allowances recomputed for R in its worst pose (single support).**
- Largest ring bound that passes: 0.159 deg uniform, 0.092 deg as one sigma (package: 0.162 and 0.093, standing only, locked joints excluded).
- Sole tilt allowance: 0.033 deg (package: 0.038).

**Small-encoder bound.** 0.5 deg gives at most 4.85 mm (passes). 1.0 deg gives 5.24 mm (fails).

**Capture point with the motor encoder's 1.2 deg INL**, which the package reports in C10 and leaves out of the C8 budget. My estimate treats the ripple as a sinusoid (rms = amplitude / sqrt 2) added in quadrature to the velocity error.

| support-ankle speed | capture point, three sigma, mm (limit 15) |
|---|---|
| 30 deg/s | 10.5 to 11.5 |
| 60 deg/s | 15.0 to 17.2 |
| 120 deg/s | 26 to 31 |

It is fixable (compensate the INL, or take speed from the ring), but the budget as written does not hold it. I did not extract the ankle speeds of the controller's walk.

**Fairness of "only R passes".** I gave A2b, A4 and A3 (with the SRI M3714B) R's joint suite, two toe chips and two converters. All three become eligible on Q1 to Q7: A2b at 5,107 USD (identical to R), A4 at 5,166, A3 with SRI at 4,714 with the six-axis unit unpriced (that total omits it). The result belongs to the encoder suite, not to R as a set.

**Toe fit.** `totals.py` compares the bare chip package (largest dimension 5.0 mm in the output) with the 25 mm toe box. The catalogue entry recommends a 10 x 2.5 mm magnet, and there are two chips on one on-axis magnet. No mounting that does this is shown.

**Bus and boards.** `bus_load.py` reproduces 122 to 149 %, 81 %, 61 %, 45.3 %, 90.7 % and 70 %. Adding boards for the locked chips to the trunk and arm buses would not break 50 %.

**Controller reads.** `proto.py:701` reads the true pelvis x for `Command`. That is confirmed.

## Ticket checks

- **Products.** The draft `0027` and the sensor list now exist. The draft repeats the errors: "joint torque sensors (15,472 USD)", and D4 senses the locked joints with chips that nothing reads.
- **"Every sensor".** The list leaves out the 23 motor encoders and the current sensing (declared). It has no reader boards for the 8 locked-joint chips or the toe chips, so Harmonia gets no room for them.
- **Frozen.** The L1 IMU is present. I found no violation.
- **Sources.** Every web figure is `fetch-summary`. I checked no URL.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: obs keys match `wbc.py`; 33 hinges (23/8/2), 0 sensors, 0 actuators. |
| C2 | upheld | `cubemars-ake90-8-kv35.md` has `encoder_count: null` and "No encoder is listed". |
| C3 | weakened | `rank` is empty and R's S1 = 0.778 reproduce, so "no set eligible" holds. "R fails S1 only" holds only per-axis; radial CoM is 6.05 to 6.28 mm, so R would fail S2 too. |
| C4 | weakened | `rank_on_q1_to_q7 = ['R']` reproduces, but A2b, A4 and A3+SRI with R's encoder suite also pass. R's locked-joint speed comes from motor encoders that do not exist. Radial reading: none pass. |
| C5 | weakened | 49 items, 385 g, 100 cm3 and 5,107 USD reproduce. No reader board, mass or price for the 8 locked-joint chips. The "4 converter boards" are priced as bare 9 USD ADC chips. |
| C6 | upheld | 1.53, 0.84, 0.22 mm per 0.1 deg and the 74 % ankle share reproduce. |
| C7 | upheld | 0.10 deg needed against 0.8 deg for the MTi-3; consistent with review 1's catalogue sweep (0.5 to 2.5 deg). |
| C8 | weakened | 4.55 to 4.72 and 8.0 to 8.8 mm reproduce per-axis only; radial is 6.05 to 6.28 (fail). Omits the MT6835 calibration as a condition (5.24 mm without it) and the INL ripple (capture 15 to 17 mm at 60 deg/s). Worst-pose tilt allowance is 0.033 deg, not 0.038. |
| C9 | weakened | The 0.07 (typical, 25 C) against 1.0 (max, over temperature) comparison is not like for like. `sets.yaml` says calibrate on a jig before assembly while C9 says feasibility is not established; a jig figure does not carry over if magnet-to-chip alignment changes on assembly. 1.28 mm reproduces. |
| C10 | upheld | 0.44 and 6.0 deg/s, 1.26/2.51/4.19 deg/s and 1.19/0.22/0.003 N m reproduce. Its ripple is not carried into C8. |
| C11 | upheld | 0.016, 3.56, 7.12, 14.2, 8.1 N and 1.1/0.6 mm reproduce. Creep and thermal zero shift are not counted. |
| C12 | upheld | 477.8 N against 444.8 N (7.4 % over), 14.2 N for the 889.6 N range, and the I2C price line all check against the data files. |
| C13 | upheld | SRI 8.0 N, Bota 24 N, Kunwei 3.5 N (700 N range against 956 N peak) and the 35 to 53 % height share reproduce. |
| C14 | upheld | 1.05 N m, 4.1 and 7.1 N m, 0.90 N m and 86 % reproduce. |
| C15 | upheld | No set has a sourced heading or floor position; `proto.py:701` confirms the harness reads the true pelvis position. |
| C16 | refuted | A3 as scored has `joint_torque: current` and no torque sensor in its parts list; 15,472 USD buys two Bota six-axis units, encoders and IMUs. A3 was not tested as approved. |
| C17 | upheld | All bus loads reproduce; frame sizes are `[design]`. Locked-chip traffic is absent but too small to cross 50 % on CAN FD. |
| C18 | weakened | 4 and 12 are restatements of the `[design]` plan. The plan says each sensor reports to a board in its own segment, and the locked-joint chips have none. |
| C19 | refuted | A single locked-joint chip failure loses that joint's angle and speed: no drive, no motor encoder, one chip. So R has at least 2 kinds of single failure that lose a quantity, and 1 that loses a read quantity, not 0. Toe chip redundancy also depends on which foot board reads them, which is not specified. |
| C20 | weakened | 4.1 % and under 0.6 % reproduce and 29 mm does not fit 25 mm. Volumes omit load-cell plates and locked-chip boards; the toe chip fit check ignores the magnet and boards. |
| C21 | refuted | The converter board cannot be bought (`sets.yaml`: "a board to be made"; only the bare ADC was priced and stocked) and it is not among the stated exceptions. The MTi-3 also needs an unpriced carrier. |
