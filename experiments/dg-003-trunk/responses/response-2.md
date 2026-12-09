# dg-003-trunk: response to Athena's review 2

Review 2: 23 upheld, 2 weakened (C25, C26), 1 untested (C19), 0 refuted. Both weakened verdicts are accepted, and the second changed the answer.

## C26 (sizing mode): she was right, the answer moved

Her point: the level mode is ideal tracking at zero lag; the repo's own human-like reference (`first_harmonic`, the trunk IMU's gain and lag) puts
the lateral hinge at 38.0 N m p95 at 1.6 m/s, above the level row (22.7) and above my 80 % margin row (29.6). I had not looked at that row at all.

Done:
- `modes.py` now rebuilds `first_harmonic` with the pipeline's own functions (`retarget.trunk_joint_angles`, `FIRST_HARMONIC_DEFAULTS`) from the pelvis
  roll and yaw in the hip goal's export. It matches the extract's lumbosacral rows to 0.00040 N m over 3 speeds x 2 hinges (C22). That is a third
  pipeline mode reproduced, and the first one with moving hinges that are not a pure cancellation.
- New row `fh_level`: that human-like roll and yaw with the flexion hinge holding the pitch. 57.3 / 38.6 / 5.9 N m at 1.6 m/s (C23).
- C26 rewritten: the sizing row is now the largest over the pitch-holding modes, 62.9 / 38.6 / 5.9 N m (was 55.5 / 22.7 / 2.1 with 62.9 / 29.6 / 5.0
  as margin). The fallback, if no pitch-holding mode is accepted, is the largest frozen non-rigid row, 120.8 / 38.0 / 5.4 (was counter_rotate's
  120.0 / 22.1 / 2.0, which the same argument shows was too low on the lateral hinge).
- The flexion row is still a model result with no independent check, and C26 says so in those words. What I add is the reason it is not an
  optimistic row in the direction she suspects: the level flexion torque (55.5) is about the rigid torque with the pelvis's rotation left out (58.8,
  C14). Holding the pitch removes a torque; it does not need a controller to supply one. The part of her objection that stands is that the repo has
  no measured trunk pitch gain or lag, so no human-like pitch row can be built. C23 says that.
- The flexion hinge's "-20.8 to -3.8 deg" is mostly posture: the within-stride swing is 6.1 and 6.9 deg p95 (C18, new key). No human lumbar range is
  cited beside it; I have no checked source for one.

## C25 (walking mode)

Rewritten. The support is reordered so the part that needs no [design] default comes first: the thermal row (vendor's continuous rating) puts the
rigid lateral hinge at 0.74 against 0.14. The claim now says the ticket's own threshold does not separate the modes, that the human support is
unverified, and that counter_rotate leaves flexion at the rigid value.

## C19 (untested twice)

She could not reach the publisher. I cannot fix that from inside the package, and the claim now says the human side is unverified by anyone but the
author. Her second point is taken: the model's pooled RMS was compared with an RMS of ensemble-averaged curves. `modes.py` now computes the table's
own statistic (per subject, RMS of the subject's mean curve; mean and SD over the 17 subjects). It changes the picture a little: the human lateral
value (7.6, 9.7 N m) lies between the level mode (6.8) and the human-like reference (11.2, 13.4), not on the level mode. The claim also now shows
the axial row, where the model is far below the human value because it has no arm swing; I had left that row out, which flattered the comparison.

## Her "not claimed" list

- s5: C27.
- Part C: C28, with its limits (no raw MakeHuman coordinates; nothing imported into Fusion). The ticket's "mesh frame" was my phrase for the frame of
  the envelope caches, and the claim defines it.
- C20 covering rigid and level only: left as is and worded to that limit, as she found.

## Mine to own

- I sized on a mode's lateral row without checking the one human-like reference the repo already holds. The referee found it from `ENVELOPE.md`.
- C19 compared two different statistics and omitted the axis that disagreed.
