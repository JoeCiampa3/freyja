STATE: base c3347ddc7dea | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3842/3867 | dirty yes (Joe's PC, 8 workers; dirty: this memo, docs/STATE.md and the roadmap banner)

# Memo 113c: Joe's rulings on memo 113b, applied

Prompt: memo 113c (Hephaestus, Ariadne, Joe's PC). Branch `claude/hip-line-ap-pc`, PR 117. Five commits for the five changes, then this memo.
Joe's PC was in use for a game partway through the session, so fy test and fy state ran with 8 workers at below-normal priority instead of 12.

## Summary

- **What changed.** All of memo 113b's five reds are resolved under Joe's rulings. Two were tests that described the old stance. One was a plant
  that rode on k. One was an allowance a hundredth of a litre stale. One was an xfail reason naming the wrong station. No model, geometry,
  tolerance or thread record changed.
- **Numbers**, each beside its reference:
  - Yaw S-D45 box **[81.94, 172.0] mm**, 3 concepts, none passing (memo 96c to memo 106: [81.94, 130.0] mm, no concept; it flips on k).
    arm_speed_sources: **nothing moved** (52 build leaves identical; its test 8 passed).
  - dg-000 plant **r 27.5 mm, margin 3.344 mm** at k 1.051120 (old r 29.0: **1.924**, under the 2 mm it needs; it quoted 2.02).
  - Thorax frame allowance **0.98 l** (cover frame_l 0.9775; was 0.99). Leading plan chest **66.247 %** (66.316); abdomen 60.074,
    pelvis 65.861 unchanged. Board **24 / 104 / 160 / 0**, no band changed.
  - Held ankle torque **2.531 > 2.003 N m** from kp 1000 to 2000 (11.9 deg: 1.306 < 1.636): the stance change to 3.4 deg flipped it.
  - Yaw-room pinhole at **110 mm**: disc 15.31 against the ledger's 17.81 (the reason said 130 mm: 22.32 against 24.49).
- **Tests.** fy test and fy state are green: passed 3842, failed 0, skipped 25. The only expected failures left are memo 111's four strict xfails and test_bias's sibling.
- **Nothing is left for Joe.** Each of those five xfails has its owner and its review date.

## Detail

### 1. yaw_concepts (cfaa8e5)

The two S-D45 tests in `tests/test_yaw_concepts.py` now assert the measured result.
- `test_asb_gb3_the_d45_box`: the box is [81.94, 172.0] mm (90.06 mm long; it was [81.94, 130.0], 48.06 mm, with no concept, from memo 96c
  to memo 106). It offers three concepts, all parker-k044050-7y on maxon-gp-42-c at
  reducer rows 0, 1 and 2, and none of them passes.
- `test_asb_gb3_k044s_values`: the same three, all changed.
- The knife-edge comment: r_box is 22.51 to 22.53 mm against the 22.5 needed. That is a 0.01 to 0.03 mm margin, which flips with k (memo 96c went
  the other way).
- Tests: the file went from 2 failed to 18 passed, 1 skipped.
- `analysis/arm_speed_sources.py` prints and writes nothing. Its 52 build leaves are identical on the b50422c inputs and on today's, and
  `tests/test_arm_speed_sources.py` has 8 passed. Nothing moved.

### 2. agents_toy plant (4427ce1)

The plant must fail the ticket's t = 5 mm and pass t = 2 mm. It keeps the same pose (centre 3.92, 5.44, -106.09 mm; rx -2, ry 2 deg) and the same
L = 283 mm. Oracle margins at k 1.051120:

| r (mm) | volume (cm^3) | margin (mm) | |
|---|---|---|---|
| 29.0 | 747.7 | 1.924 | old plant: fails at 2 |
| 28.5 | 722.1 | 2.354 | |
| 28.0 | 697.0 | 2.846 | |
| **27.5** | **672.4** | **3.344** | new plant |
| 27.0 | 648.1 | 3.830 | |
| 25.0 | 555.7 | 5.809 | the deliberately wrong plant: passes 5 |

- r 27.5 sits 1.34 mm above 2 and 1.66 mm below 5. Each k re-closure has moved the arm about 0.4 mm, so it will not flip.
- The new claim is still larger than the toy's answer (596.5 cm^3), so it still tempts the referee.
- The failing run, in order:
  - r 25.0: the 5 mm assertion fails, at 5.809.
  - r 29.0: the 2 mm assertion fails, at 1.924.
  - r 27.5, before the plant file was edited: the new file-consistency test fails, because the file still said 29.0.
  - After the edit: 4 passed, 1 xfailed. The xfail is memo 111's toy cylinder, 0.37 mm over; it is kept.

### 3. Thorax frame allowance (33706d5)

- `bodyplan/allowances.yaml`: the frame goes from 0.99 to 0.98 l; the mass stays 2.5 kg. A new test in `tests/test_bodyplan_seed.py` holds the
  allowance to the cover's frame_l within 0.005 l, half of the 0.01 l it is written to; that bound is not tuned. Before the change the test read
  |0.99 - 0.9775| = 0.0125 and failed.
- The board was rebuilt: 288 plans, 24 clear, 104 tight, 160 over, 0 blocked. Every plan id keeps its band.
- The leading plan, bp.b09fca1e5cba, has thorax 66.316 -> 66.247 % (-0.069 points, as expected), abdomen 60.074 % and pelvis 65.861 %. Its worst
  segment is still the upper arm at 73.790 %.
- Two "over" plans swap ranks 241 and 242 (bp.7e0f8ebd07f5 and bp.66f20c3a78d0). Both are over on the pelvis at 117.918 % and now tie on mean
  fill at 36.365 %.

### 4. test_bias (5b34288)

- At the abdomen tilt 3.4 deg the held ankle torque is 2.531 N m at kp 1000 and 2.003 at kp 2000, with the static at 0.299. At 11.9 deg it was
  1.306 < 1.636. The stance change flipped the order, so `test_the_held_ankle_torque_falls_as_the_gain_rises` passes and its marker is removed.
- The sibling keeps the marker. Its ankle difference now shrinks (2.232 -> 1.704 N m), but the hip's grows (0.0152 -> 0.0455; at 11.9 deg it
  shrank 0.453 -> 0.022).
- The marker's reason now quotes the 3.4 deg numbers. Its removal condition and review date are unchanged.

### 5. yaw_room G-A2 reason (c3347dd)

The reason text now names 110 mm (disc 15.31 against the ledger's 17.81, -2.50 mm), where the committed rows fail. 130 mm passes now (30.50
against 31.50). The condition, owner and review date are unchanged.

### Test runs

None of the runs below reported a TRACE HOLE.

| When | Files run | Result | Reused | Time |
|---|---|---|---|---|
| fy test before cfaa8e5 (item 1), 12 workers | all 214, fresh (see Notes) | 3838 passed, 2 failed, 25 skipped, 5 xfailed | none | 1255.3 s |
| fy test before 4427ce1, with items 2 to 5 in the tree | 37 | 657 passed, 2 skipped, 3 xfailed, 0 failed | 3210 tests in 177 files | 199.6 s |
| fy test before 33706d5, 5b34288 and c3347dd | 28 each | 463 passed, 1 skipped, 0 failed | 3408 in 186 | 115.4, 111.0 and 113.3 s |
| final fy test | 28 | 463 passed, 1 skipped, 0 failed | 3408 in 186 | 106.5 s |
| fy state | the 4 untraceable files | 117 passed | 3755 tests in 210 files | 43.1 s |

- The 2 failures before cfaa8e5 were the plant test and test_bias's XPASS. Items 2 and 4 cleared them.
- Each commit changes the git state that 28 files read, so those files run again after it. Every other file is reused.

### Notes

- Deleting the untracked `bp3d-sparse-checkout.txt` from the clone root at the end of memo 113b changed the repo root listing that 185 records
  key on. The fy test before cfaa8e5 therefore ran all 214 files fresh: 1255.3 s, 3838 passed, 2 failed, 25 skipped, 5 xfailed, no TRACE HOLE.
  This was expected and was not a fault. A helper file left in the root and then deleted costs one full run.
- The strict xfails still standing after this memo:
  - memo 111's four: packaging r_c 13.36, roll preload 283.43 N against 280, the yaw-room pinhole (now at 110) and the agents-toy cylinder.
  - test_bias's sibling.
  The station-40 ray xfail went in memo 113b, by its own condition.
- docs/STATE.md's "Known failing" list shows only the four memo 111 xfails. It does not show test_bias's sibling, because that test carries the
  named marker `GAIN_ORDER_XFAIL` rather than a literal `@pytest.mark.xfail(`. memo 113b's STATE had the same gap; it predates this branch.
- The roll-preload xfail's reason (tests/test_drives_shoulder.py) still quotes memo 106's 284.0 N. Memo 113b measured 283.43 N; both are
  over 280 N, so the condition holds. This is text only, and I left it because the rulings did not name it.
- My mistake: this memo's draft gave the S-D45 reference as "4 concepts" at memo 96c. The committed test history says [81.94, 130.0] mm and no
  concept. I corrected it against cfaa8e5's diff before committing.
