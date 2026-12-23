# Response to review 3 (the cap; these corrections are not refereed)

Review 3: 17 upheld, 2 weakened (C8, C16), 1 refuted (C15), 1 untested (C14). `fy agents verdicts`: cap after 3 rounds. Every
finding is taken. The corrections below were made after the last review and no referee has seen them.

| finding | correction |
|---|---|
| 1. The plan records no strain on forged coupons, yet D7(e) and D9.1 need the forged modulus | F1 (plain tension) now records strain against load, as L1 does. |
| 2. D6(e) quotes 34 % and 18 % from the two-modulus scoring | Recomputed by `score_coverage.py` with one modulus: 41 % and 23 % (`claims_numbers.json`, `one_modulus`). D6(e) and C7 now give both. |
| 3. "54 % ... below or at 50 %", "6 to 10 points", "4 to 5" | Rewritten from the table: 4, 6 and 10 points; 2, 4 and 5; under the starved line until about 30 coupons. |
| 3. "small strips everywhere, about 32 kN" | Removed; forged strips stay 38 mm wide. |
| 3. No claim ids in the coupon plan | The plan now cites C12 and C13; C15 reworded to say what carries an id. |
| 3. Goodman sentence unscored | Rejected options now says it was not scored and what it rests on (the slopes of C11), else `unsourced`. |
| 4. Non-blind forged cases are 9 of 21, not 5; the notched coupon governs only in compression | Computed (`notched_coupon_binds`: 9 compression, 0 tension). C8(e), C16 and D7(c) now say the compression half of the forged rule has no blind test, and that the 12 blind tension cases are the approved plain-coupon rule (1.20 to 1.62 on design values). Added to the draft's open list. |
| 6. One-modulus rows lacked n = 10 | Added (`tension_modulus_for_every_check_plan_count`): own coupons tops 1.24 / 1.33 / 1.54, transfer 2.29 / 2.41 / 2.70. The review's own run gave the same. |
| 6. C7 uses a separate compression modulus without saying | C7 says so and gives the one-modulus figures. |

Not done: a forged data set not used to form the compression rule, and a hole-size series on a laminate that is not
quasi-isotropic. Neither was found.
