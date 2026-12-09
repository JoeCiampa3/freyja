# dg-002-knee: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (cloud, about 45 min)

- Deviations from the charter, forced by the dispatch and the harness: the branch is `claude/project-thread-rvc775`, not `exp/daedalus-dg-002-knee`
  (the session may push to no other branch); J1 was answered by Daedalus under Joe's standing rule (see `proposal.md`); the final memo is
  `docs/memos/memo102-*.md` and a PR against main is Joe's review vehicle (the dispatch asks for both).
- Raw gait data cannot be reached from the cloud (the dataset hosts are blocked). `package/emit_knee_trials.py` ran on Joe's PC in its own
  worktree (49.9 s, 12 workers) and committed `package/data/knee_trials_{0p5,1p4,1p6}.npy` and `knee_trials.json`: 2570 stride-limbs.
- Cross-check, not a claim: the hip goal (dg-001, branch `exp/daedalus-dg-001-hip-arch`, commit 6b4215d) exported the same strides by its own
  script. Its knee channels agree with mine frame by frame to the int16 rounding: angle 0.005 deg, speed 0.0005 rad/s, torque A 0.005 N m,
  torque D 0.005 N m (with D = per-kg moment x 64.935 kg x leg-length ratio). The two files' `spec_sha256` differ (9da7d4a14e5a there,
  4f1ee8497051 here): mine hashes the file as checked out on Windows, so line endings are the likely cause; the numbers agree, not chased.
- First screen (fixed ratio, best ratio per entry, both speeds): numbers in `proposal.md` A2 and A4.
- Known wart: `emit_knee_trials.py`'s last print fails when `--out` is outside the repo (`relative_to`); the arrays are written before it.

## P2 (cloud, about 60 min)

- a1_demand: A/D ratio 1.41 to 1.42; the A excess is broad (18.6 % of stride-limbs above D's maximum at 1.6 m/s), the extreme tail is AB15.
- a2_screen: first run 5.5 min; AKH70-48 came out inf because the ratio grid stopped at 0.5 (it needs 0.4): grid widened to 0.2. Added the
  angle-only linkage bound after seeing that the per-sample bound (cvt) does not disprove the AKE90-8 (0.80 / 0.44). Second run about 7 min.
- a3_knee_fit: 9 s. The swept-section rule for the flexed knee is mine; the mesh has no flexed pose.
- a4_lever: first version put the RI85-PH trunnion at x = -30 mm where the motor cannot be (the thigh is only 57 mm deep behind the hip-knee
  line). My mistake: the search had no motor fit in it. Added the oracle check of the housed motor to admissibility and moved the grid forward
  (px -10..20). 3 min 49 s. The RO100 lite and RI115-PH then have no in-line position at all.
- a4_thigh_fit: 2 min 39 s. a5_a6_checks: seconds.
- Not done: a slider-crank (nut carrier in a thigh tube, the legacy layout) as its own geometry; the trunnion element stands in. A four-bar from
  a rotary actuator (the AKE90-8 option) is not modelled; its numbers are the fixed-ratio screen's.
- System Python had no scipy; installed the requirements' version so Athena's rerun works in her scratch copy.

## P3 round 1 (Athena on Sonnet, 12 min, 150k tokens)

- 9 upheld, 6 weakened, 0 refuted. All six weakenings accepted (responses/response-1.md). The one that mattered: my C10 reference ran at 0.9976
  of the motor's no-load speed, an artefact of picking the geometry by the basis A row. Second reference rule added (bus sag 0.90).
- a4_lever rerun 7 min 27 s (896 geometries, sag rows for the admissible ones); a4_thigh_fit 3 min. The cloud environment restarted once
  mid-run; nothing was lost but the background run, which was repeated in the foreground.
- New evidence for the basis: Lerner et al. 2013, D at 1.02 times the literature mean, A at 1.47 times.

## P3 round 2 (Athena on Sonnet, 9 min, 129k tokens)

- 12 upheld, 6 weakened, 0 refuted. C5, C7, C12 recovered. Accepted the rest (responses/response-2.md).
- My mistake in round 2's C8: I argued A3's disproof through fit plus a reducer width I had no source for. The ticket's second condition
  (every candidate that fits at 5 mm fails the rows on both bases) is the one that holds; C8 now rests on it.
- a4_holdout: 1 min 8 s. The split shows the speed margin is set by the fastest subjects; picked on the slower group it fails at the sag on
  the other. Not a refutation of C10 (the full-set geometry passes everywhere) but a real limit, now C20.
- The 20 kN cap is not shown; the record will enter 40 kN and name 20 kN as a target.

## P3 round 3 (Athena on Sonnet, 9 min, 115k tokens)

- 16 upheld, 4 weakened, 0 refuted. Accepted all four (responses/response-3.md).
- My mistakes: (1) C18 quoted DIGEST's hold_pose knee row (1.49) as stand_static (0.78 / 0.79); (2) C8 called A3 disproven on a reading of
  "fitting" that the ticket does not state. A3 is abandoned, not disproven. (3) C19 said "shows" where the truth is "names, conditional".
- Round 4 is the cap; the loop stops after it whatever the verdicts.

## P3 round 4 and P4

- Round 4 (Athena on Sonnet, 10 min, 91k tokens): 19 upheld, 1 weakened (C15), 0 refuted. `fy agents verdicts`: cap, stop and report.
- Two wording points from review 4 not turned into another round (the cap is reached): "no reducer in the catalog" should read "none of the
  knee's torque class" (fixed in record 0014, left in C8 and C15 as reviewed); C18 calls the stair and sit-to-stand values "no source" where it
  means the shares and classes have no source and the torques are from papers (record 0003 says it correctly).
- P4: report.md, decisions 0003 and 0014 (proposed), memo 102.
