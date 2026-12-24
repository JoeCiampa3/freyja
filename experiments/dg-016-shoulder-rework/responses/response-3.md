# Response to review 3 (the last round of the cap)

Review 3: 20 upheld, 11 weakened, 1 refuted (C11). Every finding is accepted. The negative result stands. The corrections below were made after
the last round, so **no referee has checked them**; review 3's own refinement is the cross-check where it gives a number.

- **The fits outside the ribs used 14 trial axes and overstated the misses (C10 to C13, C22, C23, C25, C29 to C32).** `package/scripts/refined_fits.py`
  frees the axis and the centre together. With mounts:

  | Place, motor | Ribs in | Claimed | Now | Review 3 |
  |---|---|---|---|---|
  | In the fall's way, 87 mm | 0 | -6.2 | -2.0, travel 1.5 mm | -2.1, travel 1.5 |
  | same | 5 / 10 / 15 / 30 mm | +1.1 at 15, +7.9 at 30 | +0.1 / +2.9 / +5.2 / +11.0 | +4.0 at 15, +10.4 at 30 |
  | same, travel left | 15 / 30 mm | 6.5 / 16.0 | 13.0 / 25.0 | 9.0 / 21.5 |
  | Beside the fall path, 69 mm | 0 | -4.0 | -3.8 | -3.0 |
  | same | 5 / 10 / 15 mm | +0.1 at 15 | -0.8 / +1.2 / +3.4 | -1.1 / +1.2 / not run |
  | Beside the fall path, 87 mm | 0 / 15 / 30 mm | -14.6 / -9.0 / -2.0 | -13.4 / -1.9 / -0.4 | -13.4 / not run / -0.3 |

  Both searches give lower bounds, so the better of the two is the figure to use: the 69 mm motor behind the shoulder is 3.0 mm short today.
  Bare, without the 3 mm `[design]` mount allowance, both motors just fit today (+1.8 in the fall's way, +0.4 behind the shoulder).
- **C11 is withdrawn.** The bare 87 mm motor clears the joint ball. The travel left is 1.5 to 5 mm against 60 mm reserved, so the place is still
  dead on the fall.
- **C12, C29.** Travels of 13.0 and 25.0 mm need crush caps of 91 and 47 kN, not 182 and 74.
- **C5.** `scorecard.py` card A1 now holds a row with the ratio free, and its load row passes. The frozen-drum row is kept beside it.
- **C25 asked the wrong question.** Memo 154 (branch `claude/project-thread-hafvf9`) shows that this study already uses the body mesh's
  shoulder joint (`data/shoulder/room.json#/gates/G-B1`). `SCULPT_SHIFT` moved it back a second time. So the 42 mm mismatch changes nothing
  here, and the rows at the shifted joint, the ones that made the place behind the shoulder look worse included, should be ignored.
- **C31, C32.** The smallest rib change found for the 69 mm motor is about 7 to 10 mm, not 15.
- **C30.** The pocket is dropped on the fall alone; its 2 mm size miss is inside the mount allowance.
- **C32's "clears by 2.9 mm"** to the ball's pole is under the package's own 3 mm rule and is a property of the pole, not of the motor's place.
- **C17.** The yaw unit with its bearing (104 mm) is already longer than the 101.1 mm coaxial room, in the baseline too. Not stated before.
- **Not done:** loads on the motor and joint in a fall; a mount drawn to scale; yaw at its 24 V rating.
