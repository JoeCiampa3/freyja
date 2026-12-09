STATE: base 1133279ae1fd | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests not run | dirty yes

# Memo 102: the knee's actuation concept and design load (Daedalus goal dg-002-knee)

Branch `claude/project-thread-rvc775`. Daedalus, in a cloud thread on Fable, with Athena as a fresh Sonnet subagent started only through
`fy agents package` (four rounds). Two records are proposed with this memo: `decisions/0003-knee-load-basis.md` and
`decisions/0014-knee-actuation-concept.md`. The research files are in `experiments/dg-002-knee/`; the claims and the scripts behind every
number are in `experiments/dg-002-knee/package/`. Nothing here is accepted until Joe says so.

## Decision summary

**What this means for Freyja.** The knee should be driven from the thigh, not from the knee itself. A CubeMars frameless motor (RI85-PH,
85 mm across, 0.41 kg) sits in the middle of the thigh and turns a 16 mm ball screw; the screw pushes a short crank at the back of the knee.
That drive passes every walking check with about 20 % in hand, fits inside the thigh with 14 mm to spare, and comes to about 1.35 kg. The
front of the knee stays empty on purpose: that is where the padding for a fall onto the knee has to go, and it is the reason no actuator can
sit on the knee axis. The AKH70 modules cannot drive the knee at all: they are about five times short, mostly because they are too slow.

All of this is sized on the dataset's own knee torque. The simulation's torque is 1.4 times higher and nobody has explained why. If the
higher one is right, the motor has to grow to the 108 mm class and it barely fits.

| What | Result | Reference |
|---|---|---|
| Walking knee torque at 1.6 m/s, the level 95 % of strides stay under | 80.6 N m on the dataset's torque, 114.3 N m on the simulation's | one published measurement is within 2 % of the dataset's; the simulation's is 47 % above it |
| Fastest knee speed in walking | 8.75 rad/s (about 500 degrees a second) | the old RI70 screw drive, at its stated ratio of 71, can only follow about 5.8 rad/s |
| AKH70-48 on the knee, worst check | 5.3 times over its limit | passes at 1.0 or less |
| Reference drive (RI85-PH and screw), worst check | 0.79, and still 0.79 with the battery voltage 10 % low | passes at 1.0 or less |
| Reference drive, room to the skin | 14.4 mm at the motor, 7.8 mm at the screw | 5 mm required |
| Knee torque left at a deep squat (140 degrees) | 34 N m | 211 N m at 60 degrees |
| Room at the front of the knee for the fall padding | 49.75 mm | the padding needs 14 mm at a 40 kN limit, 28 mm at 20 kN |

**Decisions for Joe**, each with my recommendation:

1. **Which torque sizes the knee?** Recommend the dataset's own (the lower one), with the simulation's reported beside it. One published
   measurement backs it, and the repo's envelope report already says the same. The cost if this is wrong: a bigger motor that barely fits.
2. **Accept the concept: motor in the thigh, screw, crank behind the knee, nothing on the knee axis?** Recommend yes.
3. **Does Freyja need to stand up from a full squat or from kneeling on her knee motors alone in v1?** Recommend no. One crank loses its
   leverage past about 120 degrees. The knee can still bend that far and hold the lower leg; it cannot lift the body from there.
4. **Accept two stand-in numbers for stairs and for standing up from a chair** (103 N m and 65 N m, from papers, not from our sims) until we
   simulate them? Recommend yes. Stairs, not walking, then set the knee's torque.
5. **Chase CubeMars for a repeated-peak rating on the AKE90-8?** It is the one off-the-shelf geared module that would pass if its peak torque
   could be used every stride. Recommend no for now: it is heavier, 108 mm across, and has backlash. Keep it as the fallback if building a
   housing for a frameless motor proves too much.

**What would change the conclusion.** The simulation's higher torque turning out to be real (decision 1). A requirement to rise from a deep
squat (decision 3). A knee joint whose axle and bearings cannot stay within 35.8 mm of the axis at the front. A hip design that takes more than
the top 120 mm of the thigh.

## Findings

Each finding opens with one plain line. The numbers are in `experiments/dg-002-knee/package/claims.md` (C1 to C20) and reproduce from the
scripts beside it.

**F1. The two knee torque series differ by a factor of 1.4, and the lower one matches a published measurement.**
Basis A (method A_filtered) against basis D (dataset-direct), 95th percentile / maximum of per-stride extension peaks: 94.9 / 159.0 against
67.3 / 82.8 N m at 1.4 m/s; 114.3 / 174.9 against 80.6 / 96.5 at 1.6 m/s. The excess is broad (18.6 % of stride-limbs from 11 of 17
subjects exceed D's maximum at 1.6 m/s), with one subject (AB15, left) owning the extreme tail. Lerner et al. 2013, interpolated to 1.4 m/s at
Freyja's mass, give 44.8 N m as a mean (SE 5.2 to 6.5); the mean of subject means here is 45.8 on D and 65.9 on A. One paper, one speed, read
through a text extraction. (C2, C3, C17.)

**F2. Walking asks the knee for its highest torque and its highest speed at the same knee angles.**
The extension peak falls at 22 to 44 degrees of flexion and the fastest samples (8.75 rad/s) in the 20 to 45 degree band. A linkage whose ratio
changes with angle therefore cannot give torque in one place and speed in another. (C2.)

**F3. No integrated geared module in the catalog passes; the AKH70 family is far out.**
Under adr-0009 as written, the best is the AKE90-8 with a 2.5:1 stage: 1.24 on D, 2.14 on A. AKH70-48: 5.32 and 9.42. AKH70-16: 5.12 and 9.07.
An ideal lossless linkage with an angle-dependent ratio still leaves the AKE90-8 at 1.06 on D. Three entries (AKE90-8, AK10-9 V3 and V2) fail
only on adr-0009 D6's rule that a geared unit's repeatable torque is its continuous rating: with the datasheet peak the AKE90-8 has 0.57 on D.
The AKH70s fail either way (1.77 and 1.71). (C4, C5.)

**F4. CubeMars frameless motors pass, and the old RI70 screw drive does not.**
At one fixed ratio with a 0.90-efficient stage: RI85-PH 0.72 and RI100 0.69 on D (ratio about 48 to 51); on A only RO100 lite 0.90, RO100
standard 0.97 and RI115-PH 0.85. The RI70's no-load speed on 48 V allows a ratio of 46.8 at most against the legacy's stated 71, and the RI70
fails at its best ratio (1.32 on D). The legacy geometry is from the project's notes, not a repo file. (C6, C7.)

**F5. Nothing that passes fits on the knee axis, and the front of the knee is needed for the fall padding.**
Bare catalog bodies on the axis at 5 mm: RI85-PH 4.14 mm, RO80 lite 2.99, all larger ones negative, AKH70-48 -11.70. At the zero pose the room
from the axis to the inner shell at the front of the knee is 49.75 mm; adr-0037's strokes leave a hard core of at most 35.8 mm radius at
40 kN and 21.8 mm at 20 kN, and nothing at 10 kN. For a flexed knee those figures rest on a rule I chose (below), because the mesh has no
flexed pose. (C8, C9.)

**F6. A screw in the thigh on a crank behind the knee passes on the dataset's torque, fits, and keeps the front of the knee free.**
RI85-PH, 16 mm screw with a 4 mm lead, 30 mm crank, trunnion 200 mm above the knee: envelope 0.79, recurring peak 0.70, tail 0.53, thermal
0.47, screw life 0.86, stairs 0.80, sit-to-stand 0.56; fastest sample at 0.89 of no-load speed; 0.79 at a 10 % bus sag. Motor margin 14.4 mm
with its top 172 mm below the hip joint centre; tube 7.8 mm, rod end 13.8 mm. No part of it lies in the fall contact fan. On A it has 1.52.
(C10, C16.)

**F7. The same drive on the simulation's torque is not shown to work.**
On A the motors that fit housed all miss (RI85-PH 1.37, RI100 1.34, RO80 lite 1.51 at best). The RO100 lite passes (0.88) but fits in line
only with bare catalog dimensions (5.7 mm); with my housing allowance it has 3.1 mm. Not shown possible, not shown impossible. (C12.)

**F8. One crank gives little torque at the end of the range.**
Ratio 22.2 at full extension, 47.1 at 66 degrees, 25.3 at 120, 7.6 at 140. Torque at T_rep: 211 N m at 60 degrees, 114 at 120, 34 at 140;
continuous at 140 degrees 14 N m. (C11.)

**F9. The pass holds on subjects that were not used to pick the geometry, for torque; the speed margin depends on who is in the set.**
Subjects split 9 / 8. Picked on the 9 and scored on the 8: 0.79, and 0.79 at the sag. Picked on the 8 and scored on the 9: 0.75, and a fail at
the sag, because the 9 hold the fastest knees. So the geometry must be picked on all subjects, and the knee has no speed reserve beyond the
bus assumption. (C20.)

**F10. The knee's fall padding has a named home; its force limit is not yet shown.**
Home: a thigh-fixed absorber at the front of the knee, so a knee strike goes into the thigh and bypasses the bearing, the screw and the shank.
It holds the 40 kN stroke if the knee joint's core stays within 35.8 mm of the axis at the front (30.8 mm if the drop is 0.55 m), and the
20 kN stroke within 21.8 mm. No axle, bearing or absorber is designed, so the record enters no cap and keeps the 0.40 kg claim. (C19.)

**F11. A tendon over a knee pulley and a strain-wave reducer in the thigh were set aside.**
The tendon's loaded side runs through the fall zone, and the pulley the fall stroke allows makes the tension 5.6 kN at 20 kN (C14). The
reducer: the catalog has none of the knee's class; the one cited stand-in (CSG-25-50) passes D by 5 % and weighs 1.1 kg against 0.39 kg for a
screw and nut. That claim (C15) is the one the referee left weakened: the unit's limits are an unchecked text extraction.

## The referee

Four rounds, the ticket's cap. Round 1: 9 upheld, 6 weakened. Round 2: 12 and 6. Round 3: 16 and 4. Round 4: 19 upheld, 1 weakened (C15), none
refuted in any round. Athena reran every script each round and got byte-identical outputs. She could not regenerate the trial arrays (the raw
dataset is not in the cloud) and could not check any outside source. What her reviews changed:

- The first reference geometry ran the motor at 0.998 of its no-load speed. It was picked by the basis A row, which pushes the ratio up. The
  reference is now picked on basis D with a 10 % bus sag.
- "No stroke home at any cap" for a coaxial actuator held only for a linear stroke. It now says so.
- I had called the coaxial approach disproven. By the ticket's letter it is not (the bare RI85-PH keeps 4.14 mm, above the 3 mm kill line,
  and passes D). It is abandoned as not promising.
- "Shows the stroke home at 40 kN" overstated it. It is named and conditional.

## My mistakes

- C18 quoted the knee's standing torque as 1.5 N m. That is the `hold_pose` row; `stand_static` gives 0.78 and 0.79. Athena caught it.
- The first lever search had no motor fit in it and put the motor where the thigh is 57 mm deep. Found before round 1; the search now checks
  the housed motor with the oracle.
- The first catalog screen's ratio grid stopped at 0.5 and showed the AKH70-48 as infinite; it needs 0.4. Grid widened.
- Two claims were worded past their evidence (the coaxial disproof, the 40 kN "shows"). Both corrected in round 4.

## Tolerances, rules and estimates I chose

None was tuned toward a result; where one was changed after a result, the reason is given.

- Motor housing allowance: 3 mm of wall on an inrunner's stator, 5 mm around an outrunner's rotor, 24 mm of length. [est.]
- Screw efficiency 0.90 with a sensitivity at 0.85; external stage efficiency 0.90 in the catalog screen. [est.]
- Crank lug 8 mm radius, 16 mm wide; nut tube 32 mm; rod end 16 mm. [est.]
- Bus sag 0.90 on both cited motor speeds. [design]; added after review 1 showed the first reference had no speed margin.
- Hip reserve: the top 120 mm of the thigh.
- The fall contact fan: 30 degrees above the front of the knee to 30 degrees past the front of the shank.
- The flexed-knee rule: the skin over the front of a flexed knee is the zero-pose section at the knee swept about the axis. It is an assumption;
  the flexed room is constant by construction and is not a measurement.
- The stair and sit-to-stand rows, their angle bands and their 2 % share of time. [design], from papers read through text extraction.

## Deviations from the Daedalus charter

- The branch is `claude/project-thread-rvc775`, not `exp/daedalus-dg-002-knee`: the cloud thread may push to one branch only.
- J1 was not put to Joe. Under his standing rule for Daedalus runs I answered it myself; `proposal.md` records that under `## Joe`.
- The charter keeps Daedalus's branch out of main. The dispatch asked for a PR with the proposed records and this memo, so the PR carries the
  goal directory as well. If Joe would rather merge only the two records and the memo, a Hephaestus brief can split them.
- The trial arrays were emitted on Joe's PC by a Remote Control job in its own worktree (branch `claude/dg-002-knee-trials`, merged here).

## Assumptions about the hip, and the hip joint centre's move

- The top 120 mm of the thigh is left for one AKH70-class hip module. With that, the RI85-PH fits in line at stations 150 to 320 mm (C13), so
  there is room to move down if the hip needs more.
- adr-0047 moves the hip joint centre 13.47 mm back. The thigh frame starts at the hip joint centre, and the envelope used here predates the
  change. The knee-axis results do not depend on it. The thigh fit numbers (14.4 mm, the station ranges) should be rerun after memo 104.

## Tests

**Interim: the full `fy test` run had not finished when this memo was first committed. This section is replaced when it does.**

- The goal's own tests: `experiments/dg-002-knee/tests/test_knee_package.py`, 7 passed. `fy test` does not collect them (`pytest.ini` lists
  `tests` and `checks` only).
- This change adds no code under `tools/`, `sim/` or `tests/`. It adds the goal directory, two proposed records, this memo, and the thread and
  roadmap files that `fy thread build` and `fy roadmap build` regenerate from them.
- First `fy test` run in a fresh cloud container (no records, so all 202 files): the container was restarted when 133 files had finished, and
  the runner writes its records only at the end, so that run left none. Of those 133 files, 129 passed and 4 had failures (5 tests). All 5 fail
  the same way on main at dd2b1cd in an untouched worktree:
  `test_characterization_file::test_gf5` (the unstamped upper-arm work item), `test_bias` (2, hold gains), `test_drives_shoulder::test_g6`
  (roll loop slack), `test_shoulder_packaging::test_g5` (13.36 against 8.68).
- The files that run had not reached and that read the thread, the app or the state (55 files: `test_thread_*`, `test_ui_*`,
  `test_state`, `test_snapshot*`, `test_stage2*`, `test_split_audit`, `test_template`, `test_watch`, `test_testkit_untraceable`) were run
  directly with pytest: 945 passed, 12 failed, 5 skipped. 10 of the 12 fail the same way on main (9 show the upper-arm work items as stale,
  1 memo-date test). The other 2 (`test_ui_library`, the decision list) failed only because the two new records were not yet tracked by
  git; they pass once the files are staged.
- A second full run is in progress. Its counts and the `fy state` line go here when it ends.
- Deviation from rule 1: this commit was made before a complete `fy test`, on the dispatcher's instruction to push finished work before a
  long job because the cloud container can restart. Nothing in it is code.
