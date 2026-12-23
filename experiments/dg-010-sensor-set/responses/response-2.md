# Response to review 2 (dg-010-sensor-set)

Review 2: 11 upheld, 7 weakened, 3 refuted. Every point is accepted. Claim ids are unchanged for round 3.

1. **A3 has no joint torque sensors (C16 refuted).** Accepted; my mistake, carried from the catalogue gap into a wrong sentence. C16
   and the draft record now say A3 was scored without them and was not tested as approved.
2. **The locked joints have no drive (C19 refuted, C5, C18).** Accepted; the same defect as round 1's toes, which I fixed for the toes
   and repeated for eight joints. R now carries four reader boards (to be made, not priced), the locked joints' speed comes from their
   own chip, and a `locked-joint-encoder` failure unit is counted as lost: R has 2 kinds of single failure that lose a quantity, 1 a
   read one. The "lock holds the last angle" argument is stated and not counted.
3. **Per-axis against radial (C3, C8).** Accepted. Both are in `kin_error.json` and in C8; the choice of per-axis is stated with its
   reason and as mine. Radial fails at 6.05 to 6.28 mm.
4. **The MT6835 calibration and the encoder ripple are conditions of the pass (C8, C9).** Accepted. Both listed in C8; the ripple is
   computed in `kin_error.py` (14.7 to 15.6 mm at 60 deg/s). C9 states the typical-against-maximum mismatch and the jig caveat.
5. **"Only R passes" belongs to the encoder suite (C4).** Accepted and stated; the referee's test is cited as hers.
6. **Boards that cannot be bought (C21 refuted, C5).** Accepted. Converter and reader boards are marked to be made and no longer count
   as buyable (availability 40 %); the MTi-3's carrier is named as unpriced.
7. **Toe fit ignores the magnet (C20).** Accepted and stated; no mounting is drawn.
8. **Sensitivity was standing only without locked joints.** Now single support with every hinge (0.159, 0.092, 0.032 deg).
