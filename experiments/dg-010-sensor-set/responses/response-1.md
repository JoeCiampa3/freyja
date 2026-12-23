# Response to review 1 (dg-010-sensor-set)

Review 1: 5 upheld, 9 weakened, 3 refuted. Every point is accepted; none is disputed. The round 2 claims are renumbered (C1 to C21).

1. **The scorer was not run as written (S1 over Q1 to Q9).** Accepted; my fault. `score.py` now scores all nine rows. Result: no set
   is eligible as written (Q8 has no sourced clock figure, Q9 no sourced figure for a screw drive). That is now the headline (C3),
   with the Q1 to Q7 result beside it (C4).
2. **Toes have no motor-encoder backup; the 29 mm ring does not fit a 25 mm toe.** Accepted. A `toe-encoder` unit is in the failure
   model; set R carries two chips per toe; `totals.py` checks the toe fit and A2c fails it.
3. **The calibrated MT6835 figure flips the ranking.** Accepted. Set R uses the 0.07 deg figure and states it as a condition (C9);
   the round 1 sets keep the uncalibrated figure so the difference is visible.
4. **Locked joints are unsensed and not harmless.** Accepted. The locked group is no longer zeroed; R senses all eight (C9, D4).
5. **The level-floor assumption.** Accepted. `sensitivity.py` `sole_tilt`: 0.038 deg uses up the margin. Stated in C8 as one of three
   conditions under the pass.
6. **The 1,000 N FX29 does not exist; the priced part is the I2C version; hysteresis rescaling was an assumption.** Accepted, three
   mistakes of mine. The cell is now the 100 lbf range, hysteresis as specified, with the 200 lbf range scored beside it; the over-range
   peak and the part mismatch are stated (C11, C12).
7. **"A six-axis sensor does not pass" refuted by the SRI M3714B.** Accepted. All six-axis entries are scored (C13).
8. **Two-bus figure, traffic not counted.** Accepted. Per-set figures; what is not on a bus is named (C17).
9. **Speed claim left out encoder ripple; the 1.0 deg/s is not a requirement.** Accepted. Ripple and the torque it makes are
   computed and reported without a threshold (C10).
10. **Motor-current contact wording; Bledt 2018.** Accepted. "Cannot be shown", with the step-pose torques and Bledt's 99.3 % (C14).
11. **It is the harness that reads true pelvis position; drift figures are other robots'.** Accepted (C15).
12. **Missing products.** The draft record, the sensor list, the allowance rows, the per-quantity table (in the record, D1) and the
    conductor counts (C18) are in the package. Encoder fit is checked at the toe only; C20 says so.
13. **"26 % of mass from the catalogue" was by item count.** Accepted. C5 gives the count (39 of 49 items carry an estimated mass).
