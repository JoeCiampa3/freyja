# dg-010-sensor-set: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (about 40 min)
- Read the ticket, charter, frozen list; memo 139 and record 0027 unused on main and on 22 remote branches.
- Controller branch at e6eb18007b93 vendored read only. obs = t, qpos, qvel, foot_force, command.
- J1 answered by Daedalus (standing rule 2026-12-09): A2, A1, A3, A4.

## P2
1. Three Sonnet helpers read the catalogue (IMU; encoders and drives; foot force and reference robots). The shared web fetch allowance
   (100 an hour) ran out; gaps: torque-from-current literature (all empty), CubeMars AK encoder bits, Netzer, Robotous, several prices.
   Cost: about 31 min wall clock, 440k helper tokens.
2. kin_error.py first run: AHRS tilt alone 25 mm (CV7 0.5 deg) against 5 mm. Flat-foot reference plus gyro 4.7 mm. Ankle dominates.
3. Pelvis IMU changed from 3DM-CV7-AHRS (0 in stock, backorder into 2027) to MTi-3 (471 in stock). Not a result-driven change: the
   gyro mode passes with either; the ticket wants parts buyable now. Foot IMU of A4 changed from ICM-42688-P (0 in stock, no bias
   figure) to the BNO085 board (in stock).
4. First scorer run: no set eligible; A2, A2b, A3, A4 fail the 0.25 deg joint rule on the MT6835 as installed (1.0 deg) at arms and
   toes. Threshold kept. Added A2c (ring encoder everywhere), which passes. Added A2b (two converter boards per foot) after the
   failure tally showed the converter board as the one single-point loss.
5. Six-axis force rule first scored on its full-scale accuracy (24 N) against the cells' tare-and-hysteresis treatment: unfair.
   Rescored with the same treatment (19.1 N). Still fails.
6. Own extra reads (addendum.yaml): FX29 size and RS price, Jetson Thor CAN controller count, MT6835 chip at LCSC.
7. Mistake: sensorlib rounded to 4 decimals and turned the 0.00025 s timestep into 0.0003; now 6.

## P3 round 1 (Sonnet referee; scripts reproduced byte for byte)
8. Review 1: 5 upheld, 9 weakened, 3 refuted. All accepted (responses/response-1.md). The big ones: I had not run S1 as I wrote it
   (Q8, Q9 dropped); the 1,000 N FX29 I scored does not exist; a six-axis unit (SRI) does pass; locked joints and toes were waved
   through; the flat-floor assumption carries the 5 mm pass.
9. Rework: score.py over Q1 to Q9; set R added (chips on the 8 locked joints, two per toe, calibrated figure, two converter boards a
   foot); cell at 444.8 N as specified and 889.6 N beside it; every six-axis entry scored; sole-tilt sensitivity; encoder INL ripple;
   Katz 2018 friction; per-set two-bus load; wiring conductors. R is a set designed after seeing the review, so its pass on Q1 to Q7
   is not an independent test of the scorer: said in the report.
10. Not done: sourcing a clock figure for Q8 (trivial, not a risk; left as the stated gap rather than spend a fetch); encoder ring fit
    at hip, knee, ankle (no shaft geometry exists).
11. deliverables.py writes sensor-list.md and sensor-allowances.yaml from totals.json; 0027 draft written by hand from the results.

## P3 round 2
12. Review 2: 11 upheld, 7 weakened, 3 refuted; all accepted (responses/response-2.md). Scripts again byte-identical on her rerun.
    My repeat mistake: the locked joints got chips with nothing to read them, the toe defect of round 1 over again. Also a false
    sentence about A3 (it never had torque sensors in sets.yaml), and boards to be made counted as buyable.
13. Rework: reader boards and a locked-joint failure unit; radial figure and encoder ripple in kin_error.py; sensitivity in single
    support with every hinge; to_be_made lines. R: 53 parts, 401 g, 112 cm3; failures (2, 1); radial CoM 6.05 to 6.28 mm (fail);
    capture with ripple 14.7 to 15.6 mm at 60 deg/s. No threshold changed.

## P3 round 3 and P4
14. Review 3: 13 upheld, 5 weakened, 3 refuted; cap reached. Text errors, one of them 10x (1.28 for 0.128 mm per 0.1 deg). Corrected
    in the products and in a closing section of claims.md; the claims themselves left as reviewed. Report and memo 139 written.
