# Memo 129 (Report A): the controller harness and the standing gate both pass

STATE: base 95c428a4fdb0 | brief architecture sha256:0253aa703783, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4223/4299 | dirty yes (this memo, the M1 result and the recordings, uncommitted)

## Decision summary

- **What this means for Freyja.** She now stands in the simulator under a real balance controller and takes a shove from any of eight directions without moving her feet. The test bench that judges this was built and proven first, before any controller existed. Work continues to M2 (stepping) without waiting, as the brief says.
- **One line per gate.**
  - **M0, harness: passed, attempt 1 of 5** (commit bd84379). The old PD hold stands 10 s, all 35 planted violations are caught, a robot with no torque falls in 0.4 s, and the PD hold fails 11 of the 16 shoves, as it should.
  - **M1, stand: passed, attempt 1 of 5** (commit 95c428a). 17 published cases and 8 held-out shoves, 3 noise seeds each, 75 runs, every one a pass.
  - Both gates repeated at half the time step: no verdict changed.
- **The numbers that matter (M1, worst of the 75 runs, beside the gate's limit).**

| | worst run | limit | where |
|---|---|---|---|
| centre of pressure to the sole's edge | 9.3 mm | at least 5 mm | full shove toward the back left |
| quiet stand, 60 s: drift of the centre of mass | 0.0006 mm | 10 mm | |
| back to the start after a shove | 0.22 mm | 20 mm | full shove to the right |
| speed 3 s after a shove | 0.0006 m/s | 0.02 m/s | |
| sole lifted / moved | 1.4 mm / 0.3 mm | 5 mm / 10 mm | the lift is the landing at t = 0, not the shove |
| largest joint torque, share of its sanity ceiling | 0.17 (hip abduction 42.6 N m of 245) | 1.0 | |

- **What the recordings show** (section 2 has the eight-frame strips; the animations are attached in the thread).
  - *Full shove toward the back left, side and front:* the shove arrow lands, the pressure point runs to the heel corner of one foot within 0.2 s, she is upright again by 1.2 s and still from 2 s. No foot moves.
  - *Quiet stand, 60 s:* nothing moves. It is a dull recording, which is the pass.
  - *The same kind of shove on the old PD hold (the control that must fail):* she rocks heel to toe for more than 3 s with the pressure point on the sole's edge.
  - *No torque (the other control):* she folds at the knees and is down in 0.4 s.
- **Decisions for Joe.** None of them blocks M2.
  1. *The metric definitions I had to choose* (section 4), for example "a foot is in contact above 1 N" and "slip is counted per stance from where the stance began". Recommended: accept them as written. Changing one later means rerunning every passed gate.
  2. *The walking rules start at the shove (M2) or when she starts to move (M3).* In the first 6 ms of every run neither foot carries 0.2 of body weight yet, so judged from t = 0 every run would count as "flight". The gates file says "M2 after the push, M3 to M6 while moving", and I followed that. Recommended: accept.
  3. *M3's "stop, stand 3 s" has no number in the gates file.* Recommended: I report the speed and the pressure margin over those 3 s and gate nothing on them; you add a threshold to `gates.yaml` if you want one.
  4. *`fy test` in the cloud throws its records away on every container restart* (section 6, finding 2). It cost about 3 hours here. Recommended: one loose-ends item, to key the records on a cleaned PATH.
- **What would change the conclusion.** A bug in a metric. They are locked from here; a fix would be stated in a memo and every passed gate rerun. The centre-of-pressure margin is the tight number: 9.3 mm against 5, on the two diagonal backward shoves.

## 1. What was built

| Commit | What |
|---|---|
| bf391e7 | The brief, its figure and `sim/scenarios/proto/gates.yaml`, byte for byte, and CLAUDE.md's brief line. Hashes checked first: brief 97e5b717332b, gates 10f795fef094, figure 8c14c2309765, model a13a1de34867. |
| 1bb799a | The gate metrics (`sim/scripts/protometrics.py`), 35 planted violations with a near miss each (`protoplants.py`) and their tests. Written by me, before any controller. |
| 58ce84c, bd84379 | The M0 harness (`proto.py`, `protogate.py`, `protoresult.py`, `protorecord.py`, `protonumerics.py`, `fy proto ...`, `fy view --replay`) and the M1 controller (`sim/controllers/wbc*.py`, `sim/scenarios/proto/stand.yaml`). Built by one Opus helper per milestone; I reviewed the harness line by line and reran its gate. |
| 0895575, 95c428a | The official M0 result and the roadmap rebuild it causes (`rm.v1-proto-harness` now reads done). |
| this commit | The official M1 result, both half-step repeats, the recordings, the replays and this memo. |

**The controller in three sentences.** A balance law watches the capture point (where she would have to put her pressure to stop) and asks for a pressure point that pushes it back to the middle of her feet, never closer than 25 mm to the edge. A small optimisation, solved 500 times a second (0.9 ms each, osqp), then finds the joint torques that give that pressure while keeping both feet flat, the floor forces inside a friction cone of 0.6, the pelvis and chest upright, and every torque under its ceiling. It sees only what the brief allows: time, joint positions and speeds, the two foot forces and the command. It never sees the shove schedule.

**Where she stands.** Centre of mass 33 mm ahead of the ankles, over the middle of the sole. The lumbosacral joint is free and used (peak 23.7 N m bending forward and back, 285 allowed); the arms hang and are only held in place.

**How to replay on the PC.** `python tools/fy view --replay sim/benchmarks/proto_replays/stand_push-135-1p00_s0.npz` (any speed, any angle). `python tools/fy proto status` lists every result file.

## 2. Recordings

Each strip is eight stills from the animation beside it (`docs/memos/memo129-assets/`, same name with `.webp`). In every frame: red and blue dots are the right and left foot's centre of pressure, green is the capture point, the orange outline is the support area, the orange arrow is the shove. The white inset is the same seen from above.

**M1, the hardest published shove (0.17 m/s toward the back left), from the side.** Passing run. The arrow is in frame 2. In frame 3 the right foot's pressure point is at its back outer corner (margin 9.3 mm). By frame 6 (+1.2 s) the capture point is back between the feet.

![stand, shove at 135 degrees, side](memo129-assets/stand_push-135-1p00_s0_side_strip.png)

**The same run from the front.** The whole body leans away by a few millimetres and returns. Neither sole leaves the floor.

![stand, shove at 135 degrees, front](memo129-assets/stand_push-135-1p00_s0_front_strip.png)

**M1, quiet stand, 60 s.** Passing run. Frames 2 to 8 are indistinguishable. Frame 1 shows the landing: the model starts a fraction of a millimetre above the floor, so the pressure points start at a corner for a few milliseconds.

![stand, quiet](memo129-assets/stand_quiet_s0_side_strip.png)

**M0, the PD hold standing 10 s.** Passing run; the harness's own recording.

![harness, PD hold](memo129-assets/harness_stand-10s_s0_side_strip.png)

**Problem shown: a shove on the PD hold (0.15 m/s forward).** This control must fail and does. She does not fall, but she rocks: forward speed swings from +0.08 to −0.09 m/s, the pressure point sits on the toe edge and then the heel edge (frames 3 to 8), and she is still moving 3.5 s later. This is what "centre of pressure at the edge" looks like, and what the M1 controller removes.

![harness, PD hold shoved](memo129-assets/harness_push-000-1p00_s0_side_strip.png)

**Problem shown: no torque.** The other control. Down in 0.4 s.

![harness, zero torque](memo129-assets/harness_zero-torque_s0_side_strip.png)

**Not shown: a failing M1 run.** The helper's first set of gains already passed every case, so no version of this controller ever failed a shove. Its smallest margin on the way was 6.6 mm (forward shove, first gains) against 9.3 mm now; that recording was made from gains that are no longer in the tree, so it is not committed.

## 3. Results in detail

**M0 parts** (`sim/benchmarks/proto_harness.json`, held-out seed bd84379f, 54 runs): `pd_hold_stand` 1, `metric_self_tests` 1 (35 of 35 plants caught, 35 near misses passed, 4 look-alikes not flagged), `zero_torque_falls` 1, `pd_hold_fails_stand_pushes` 1, `recording_written` 1.

**The PD hold against the M1 shoves.** It fails 11 of 16 on balance: the pressure margin in all 11, the recovery speed in 6. The five it survives are half-size shoves (0, 45, 90, 270, 315 degrees). It also puts torque on the toes in every case, which the passive-toe rule flags; that alone is not counted as a balance failure, so the control is judged on balance only.

**M1 centre-of-pressure margin by case** (mm, smallest of 3 seeds; limit 5):

| direction | half shove | full shove |
|---|---|---|
| 0 (forward) | 49.6 | 11.9 |
| 45 | 44.6 | 20.4 |
| 90 (left) | 39.5 | 18.7 |
| 135 | 44.9 | 9.3 |
| 180 (backward) | 49.8 | 18.4 |
| 225 | 44.9 | 9.6 |
| 270 (right) | 39.3 | 20.3 |
| 315 | 44.5 | 20.6 |

Quiet stand: 49.8. Held-out shoves (8 random directions at 0.54 to 0.88 of the limit, drawn from the commit hash): 17.3 to 47.7.

The diagonal backward shoves are the tight ones because the heel is short: the sole reaches 171 mm ahead of the ankle line and only 19 mm behind it.

**Peak joint torques over all passing M1 runs** (N m): hip abduction 42.6, ankle flexion 42.3, hip flexion 41.7, knee 40.0, lumbosacral flexion 23.7, lumbosacral side bend 17.1. Quiet-stand effort is in the RMS column of the result file: ankle flexion 10.5, lumbosacral flexion 11.7, knee 4.8.

**Speed.** 1.21 s of wall clock per simulated second with four runs side by side (M1); the 75-run gate takes 4.5 minutes.

## 4. Definitions and tolerances I chose

The gates file gives thresholds; these are the readings I had to fix to compute them. All are in `protometrics.py`'s docstrings and pinned by tests.

- A foot is **in contact** above 1 N of floor force. A contact episode cut off by the start or end of the run is not judged as a scuff.
- **Slip and yaw slip** are measured per stance, over the steps where the foot carries more than 0.2 body weight, as the largest excursion from where that stance began. Path length is reported, not gated.
- **Flight** is no foot above 0.2 body weight. A **step** is a contact episode that begins after the shove.
- **Quiet drift** is measured from 5 s on, against the mean position over 5 to 10 s.
- **Recovery** is judged from 3 s after the shove to the end of the run, against the mean position over the second before the shove. **At rest** is judged over the sixth second after the shove.
- **No step:** lift is any sole corner more than 5 mm above the floor; move is the sole centre more than 10 mm from its start.
- **Shove size between the published directions** follows an ellipse through the fore-aft and lateral sizes.
- **Walking rules** apply from the shove's onset (M2) or the end of the opening stand (M3 on). See decision 2.
- **A result file is "stale"** when the code it names has changed. A stale file is a warning (`fy proto status`), not a test failure; at each checkpoint I rerun the earlier gates on the final commit.
- **Negative control:** the PD hold "fails" a case only on a balance metric (pressure margin, recovery, fall, step), not on the toe-torque rule.

## 5. Numerics (set once here, frozen from now)

`sim/scenarios/proto/options.yaml`: 0.25 ms step, implicitfast, elliptic friction cone, impratio 10, Newton. Evidence from `fy proto numerics`:

| question | measured |
|---|---|
| Largest step at which the stiff PD hold stands | 0.25 ms. At 0.5 ms it diverges in 0.01 s; at 1 and 2 ms it falls. |
| Integrator | euler and implicitfast give the same motion at 0.25 ms |
| Foot creep under 20 N m of twist and a 0.3 body-weight push, 2 s | pyramidal cone 1.57 deg and 4.5 mm; elliptic 0.76 deg and 2.1 mm; elliptic with impratio 10: 0.08 deg and 0.21 mm |
| Half the step again, after a 0.15 m/s shove | the centre of mass differs by 0.011 to 0.030 mm |
| Solver warnings | none |

The 2 ms step of the older scenarios is too coarse for a stiff hold on the light joints, as the brief expected. No armature, damping, friction or mass was changed.

## 6. Findings

1. **One test is red in this container and nowhere else I can check.** `tests/test_workbench.py::test_t2_the_top_bar_has_room_for_the_panes[1100]` is 13 px over. It fails the same way on bf391e7, before any of this work, and uses its own fixture app, so it is the container's fonts. Every other test passes: the last full run was 4218 passed, 4 failed, 76 skipped; the other three reds were mine and are fixed (an unkeyed environment read, an unstaged schema, an untracked brief).
2. **`fy test` keys its records on PATH, and a cloud session's PATH holds a random directory.** So every container restart, and every new session, discards all records and adopts none from the shared folder (0 of 230). The container restarted once mid-run. I now run `fy` through a wrapper with a fixed PATH; a full run is 59 to 81 minutes on 4 CPUs, an incremental one about 2 minutes.
3. **Joint limits in the model are soft.** With no torque the ankle goes 4.9 degrees past its range before the limit pushes back. The joint-range rule (1 degree) is therefore something the controller has to respect itself; it does (worst 0.19 degrees, a shoulder at its starting pose).
4. **The statue test hops when pushed just past sliding.** A rigid body on these feet slides and then hops at a push slightly above friction times weight. It matters only for reading the creep table above, not for any gate.
5. **Known gaps in the controller for walking,** to be closed in M2 and M3: the optimisation does not yet force the passive toe's torque row to zero (the passive-toe rule measures 0 N m in every run today), and the torque scaling by floor load is whole-body where walking needs it per foot.
6. **osqp 1.1.3 has a Windows wheel for Python 3.13** (checked with `pip download`), so the PC can install `requirements.txt` as it is. It brings Jinja2, joblib, MarkupSafe and setuptools.

## 7. My mistakes

- I wrote `protometrics.py` before its tests. The tests then covered it (86, including a check that a toothless version of each of the 22 metrics is caught), but the order was wrong under rule 1.
- Commit 58ce84c left out six tracked files, because a `git stash` had unstaged them and I did not read `git diff --cached --stat`. bd84379 adds them; 58ce84c does not run alone.
- The helper began M1 before M0's official gate had run, because the M0 commit was waiting on the long test pass. The development gate had passed on identical code, and the official one then passed at the first attempt, but the order in the brief is gate first.
- The official M1 gate's first launch was refused because the M0 commit had left the regenerated roadmap files uncommitted. No attempt was logged.
- From the helpers: the M1 controller was written before its tests, and one file was appended with a shell heredoc (checked afterwards, intact).

## 8. Time so far

About 4.3 hours of wall clock from dispatch to this memo, of which about 3 went to the test runs in finding 2. M0 took one helper pass and M1 one helper pass; neither gate needed a second attempt.

## 9. Next

M2 (stepping), then M3 (walk at 0.5 m/s), experiments E1 to E3, and Checkpoint B (memo 129b), where the session stops.
