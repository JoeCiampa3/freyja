# Response to review 1

Athena's five decision-changing findings are all accepted; nothing is contested.

| Finding | Answer |
|---|---|
| 1 Knee thermal row drops stairs and sit-to-stand | Accepted. `margins.py` now carries every recurring case as continuous. Both screw knees fail (1.68, 1.77). C15 rewritten: no knee option closes. C2, C25, C26 follow. |
| 2 Hip has no voltage margin; ratio fitted to judged samples | Accepted. `voltage_sensitivity` on every option; leave-one-subject-out stored. C12, C13 rewritten; C13's wrong fit statement corrected from the numbers (both primary options now `does-not-fit`, 1.2 and 13.9 mm). |
| 3 Cables not checked at motor peak | Accepted. New gating row `cable_strength_at_motor_peak` on every rope stage; ropes resized by a rule fixed before the numbers (parallel strands, up to three). New finding: the column's own tendons fail the same case (2.3 to 8.6), reported in C7, not resized. |
| 4 Play budget | Reported per option (`play_arcmin`) and in C7 and C9; not gated, because memo 137's budget is an unreviewed proposal. |
| 5 Spine peaks exceed 0053 ceilings | Accepted. C22 and C24 extended; pelvis box and waist link sized at those peaks as range entries. |
| 48 V provisional | Stated once in the claims' head for every envelope row. |
| Kit volume twice | Fixed in the generator; C9 restated. |
| S1 counts assumption-built script outputs | Accepted. 79 rows relabelled `estimate`; S1 0.784 to 0.576 (all), 0.739 to 0.643 (common). C1, C2 rewritten. |
| Femur ceiling on dataset only; deflection omitted | Accepted. Both bases; deflection and the 1 mm section in C21 and the rows. |
| Coverage counts load only | `score.py` now prints files with an option that closes load and is not shown not to fit (9 of 15). |
| C17 shortest pair, 0.98 feed force | Corrected from `arm_checks.json#series_summary`. |
| C4 wording on Flipsky and ODrive | Corrected. |

Not done: no equaliser or bend derating for ropes; spine tendons and hip drum bearing not resized; no new placement search.
