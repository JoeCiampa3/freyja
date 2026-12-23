# Controller prototype, brief 1: a whole-body controller that stands, recovers and walks

Track: Ariadne (simulation). Role: Hephaestus. Memo: 129 (then 129b, 129c, 129d). Roadmap: `rm.v1-controller-prototype` and its seven leaves.
Written with Joe in the thread "Plan the whole-body controller", 2026-12-16. Thresholds: `sim/scenarios/proto/gates.yaml` (shipped with this brief).

## Summary for Joe

Today Freyja's "walking" is recorded human motion replayed on her body. This brief replaces that with a controller that actually balances her MuJoCo model: it reads the simulator's state and decides every joint torque itself.

The work is a ladder of seven gates. Each gate is a test the computer scores, with numbers fixed before the run in one file the builder may not change. A gate must pass before the next one starts.

| Gate | What she must do | Roadmap leaf |
|---|---|---|
| M0 | The test rig itself works and is proven to catch failures | proto-harness |
| M1 | Stand 60 s; recover from shoves without moving her feet | proto-stand |
| M2 | Recover from bigger shoves by stepping | proto-step |
| M3 | Walk 10 m at 0.5 m/s, start and stop | proto-walk-0p5 |
| M4 | Walk 20 m at 1.4 m/s with a human step rhythm | proto-walk-1p4 |
| M5 | Walk a circle, and turn around on the spot | proto-turn |
| M6 | Hold 1 kg in each hand, standing and walking | proto-payload |

M0 to M3 are the priority. M4 to M6 are required eventually and may take later sessions. You get a report with recordings after M1 (work continues), and the session stops for your review after M3.

For every gate you get recordings of the passing run and of each problem met on the way, plus a file you can replay in the MuJoCo viewer on your PC at any speed.

## 1. What is being built

A prototype, not the v1 controller. It runs on `sim/models/freyja.xml` as it is (33 hinges and a floating base, 64.9 kg, no actuators: torque goes to `qfrc_applied`). It reads the full simulator state. It teaches us what the control architecture record (0030) should say, and its walks later feed `rm.v1-controller-walk-loads`.

**Approach, recommended and not frozen:** classical. A capture-point (DCM) planner for the centre of mass and the footsteps; under it a whole-body controller that solves a small optimisation (a QP) each control step for joint accelerations, contact forces and torques, with the friction cones, the centre of pressure and the torque limits as constraints. No learned parts. The builder may choose another classical method and says why in the memo. It may not change anything in sections 3 to 6.

## 2. The controller's contract

- **Inputs:** joint positions and speeds, floating-base state, the contact force on each foot, and the operator command `(forward speed, sideways speed, turn rate)` for the current instant only. Nothing else. It never sees the push schedule, the applied external forces, the scenario file or the command's future.
- **Outputs:** one torque per actuated joint.
- **Joints** (`gates.yaml`, `common.joints`):
  - Actuated: both legs' six joints, the lumbosacral joint's three, shoulders and elbows. How the controller uses the lumbosacral joint and the arms is its choice, and the memo says what it chose.
  - Locked: thoracic, cervical and wrist joints stay within 2 degrees of their starting angle (v1 walks with those rigid). The harness may lock them in a model derived in memory at load time, or the controller may hold them; the result file says which.
  - Passive: the toes keep the model's own spring. No controller torque.
- **Rate:** the controller picks its update rate, holds its output between updates, and reports the rate it needed. That number is an input to record 0030.
- **Tuning:** controller gains and weights are design parameters. Tune them freely; every value lives in the scenario or controller files. Gate thresholds and metric definitions are not tunable (section 4).

## 3. The gates

Every number is in `gates.yaml`. This section explains the rules; where the two differ, stop and ask.

**Rules that apply at every gate**
- *Fall:* pelvis below 60 % of its starting height, trunk tilted past 45 degrees (the runner's existing defaults), or anything but a foot touching the floor.
- *Torque sanity:* no joint above twice the human reference for that joint (legs: twice the largest torque any of the 17 subjects produced walking at 1.4 m/s; spine: twice record 0049's rows; arms: twice the shoulder map's peak). This is a ceiling drawn from people, not from any actuator, so Harmonia's slate stays clean. The controller knows these limits and may use them as constraints.
- *Legs do not hit each other.* Arm-to-body contacts are counted and reported only, because the body primitives are coarse.
- *Not a knife edge:* every case runs three times with slightly different starting poses, and all three must pass.
- *Held-out cases:* each gate also runs cases the builder could not tune on. Their random seed comes from the commit the gate runs on, so changing the controller changes the cases. A milestone gets at most five gate attempts, each logged.

**Standing rules (M1, M6 holds):** each loaded foot keeps its centre of pressure at least 5 mm inside its sole; no foot lifts or moves.

**Walking rules (M2 after the shove, M3 to M6):** no foot slides more than 10 mm or twists more than 5 degrees while planted; a loaded foot does not tip sideways more than 3 degrees; no foot contact shorter than 0.1 s (a scuff); one foot is always on the ground. Rolling from heel to toe is allowed and wanted.

**M0, harness.** Extend the existing scenario runner (`sim/scripts/simrun.py`, `drive: controller`), do not build a second one. It gains: shoves, operator commands, the gate metrics, result files, recordings and replay files. Pass: the existing `pd_hold` stands 10 s through it; every metric catches its planted violation; both negative controls fail as they should (section 5); a recording is written.

**M1, stand and shove.** 60 s of quiet standing with the centre of mass staying within 10 mm. Then shoves of 0.1 s at the pelvis from eight directions, up to 0.15 m/s of velocity change front and back and 0.20 m/s sideways. She must recover without stepping and be back within 20 mm and still within 3 s. The controller may choose where over her feet she stands, and reports it.

**M2, stepping.** Shoves up to 0.50 m/s front and back and 0.30 m/s sideways. No fall, at most three steps, standing still within 5 s. The largest front and back shoves are sized to need a step (figure: `controller-prototype-assets/push-sizes.png`); surviving one without stepping is reported as a finding, not a fail.

**M3, walk 0.5 m/s.** From standing, follow a speed command up to 0.5 m/s for 10 m, stop, stand 3 s. Average speed 0.45 to 0.55 m/s, within 0.20 m of a straight line. Held-out: a second walk at a random slower speed.

**M4, walk 1.4 m/s.** The same at 1.4 m/s over a 20 m section, average 1.33 to 1.47 m/s. Cadence between 116.9 and 138.0 steps a minute, the human band scaled to Freyja's leg (memo 128, piecewise form). Step length is not gated separately: at a fixed speed it follows from cadence. Trunk pitch swing under 10 degrees. Held-out: a walk at a random speed between 0.7 and 1.4 m/s.

**M5, turning.** A full circle of 1 m radius at 0.5 m/s in each direction. Then walk 5 m, turn 180 degrees on the spot within 8 s, walk back, ending within 0.3 m of the start. This runs on the model as it is: section 6 explains why no foot-friction change is needed.

**M6, payload.** 1 kg added at a hand (record 0008, as record 0049 uses it), at load time, not in the model file. Raise to each of record 0049's two loaded arm poses, hold 30 s, lower. Then walk 10 m at 0.5 m/s with both loaded arms forward.

## 4. Locked for the run

The builder stops and asks before touching any of these. A gate that cannot be met is a result to report, never a reason to change one.

1. `gates.yaml`. A test pins its hash.
2. The model, the template, the sheet, friction, foot size, masses, gravity. No armature or joint damping is added: that would be an actuator property, and actuators are deliberately unselected.
3. The metric code after M0. A metric bug found later is fixed, said plainly in the memo, and every gate already passed is run again.
4. Numerical settings (timestep, integrator, friction cone, solver settings) are set once at M0, in the proto scenarios' shared options, with the evidence for the choice in the memo, and are then frozen for every gate. `hold_pose.yaml` documents why the model's 2 ms step is too coarse for stiff feedback on the light joints. Each gate's passing run is repeated once at half the timestep and the verdict reported; a changed verdict is a finding.
5. The controller's inputs (section 2).

Already approved by Joe: the dependency `osqp` (1.1.3, with the four small packages it brings: jinja2, joblib, markupsafe, setuptools), pinned in `requirements.txt`. Check that a Windows wheel for Python 3.13 exists and say so in the memo.

## 5. The rig must prove it can fail

The builder writes both the controller and its examiner, so the examiner is built and proven first, at M0, before any controller exists.

- **Planted violations.** For each metric (fall, slip, twist, tip, scuff, flight, centre of pressure, torque, locked joint, self contact, cadence, speed, drift) a test feeds a short hand-made trajectory containing that fault and one without it. The metric must flag the first and pass the second.
- **Negative controls.** A zero-torque controller must fail M0's stand. The existing `pd_hold` must fail M1's shoves. If either passes, the gate has no teeth: stop.
- **Result files.** `sim/benchmarks/proto_<milestone>.json`: `passed` 0 or 1, every measured value beside its threshold, each case's verdict, the held-out seed, the attempt count, and `inputs` (hashes of the controller, harness, metrics, scenarios, `gates.yaml` and the model). No timestamps. A test checks each tracked file against its schema, checks `passed` against the measured values, and marks it stale when an input hash changes. Results are not expected to match byte for byte across Linux and Windows, so no test asks for that.
- **Loads.** Every result file carries, per joint, the peak and RMS torque, peak speed and peak positive power of the passing runs. These are the product Harmonia and the actuator maps read later.
- **Tests stay fast.** Unit tests and simulations of a few seconds go in `fy test`. Full gate runs are a command (`fy proto gate <milestone>`), never a pytest test.

## 6. Things checked while writing this (2026-12-16, main a38f472)

- **Foot twist grip needs no model change.** A box the size of the sole carrying body weight on this floor resists 40 N m of twist with 1.6 degrees of creep in a second with the contact as it is today, and lets go between 60 and 80 N m; raising `condim` to 4 or 6 did not reduce the creep (1.6, 2.5 and 2.9 degrees for `condim` 3, 4 and 6). The grip comes from the four corner contacts. So M5 runs on the unchanged model. If a recording shows a twist slip that a contact change would fix, report it; Joe has pre-approved that one change, as its own commit.
- **Shove sizes come from the foot, not from taste.** Capture point shift = velocity change / 3.2 per second. The sole reaches 95 mm front and back from mid-foot and 138 mm sideways from the midline. M1's shoves land about half way to the edge. M2's front and back shoves land 155 mm out, past the sole.
- **Recordings work in the cloud** after `apt-get update && apt-get install -y libegl1 libosmesa6 libgl1-mesa-dri`, with `MUJOCO_GL=egl`: 640 x 480 at about 60 ms a frame. The model has no camera and a plain floor, so the recorder sets a tracking camera and draws its own ground grid and overlays in the scene. None of that goes in the model.
- **The solver is fast enough:** osqp solved a problem of this size in 0.4 ms on a cloud CPU.
- **Self contact is on** in the model (default collision settings), and nothing touches at the neutral pose.
- **The thoracic and cervical joints have no limits** in the model, which is why they are locked here.

## 7. What Joe sees

For each gate, in the memo and attached in the thread:
1. **Recordings** of the passing run from the side and the front, and one of each problem met on the way (a fall, a slip, the centre of pressure at the edge), each placed next to the finding it shows. Overlays: centre of pressure, capture point, support area, shove arrow, commanded and actual speed. Animated WebP, at most 4 MB each, in `docs/memos/memo129-assets/`, with a strip of eight still frames in the memo itself.
2. **A replay file** per recording (`sim/benchmarks/proto_replays/`, joint positions at 100 Hz, under 1 MB) and `fy view --replay <file>`, so Joe can watch it in the live viewer on his PC at any speed and from any angle.
3. **A scorecard** for the walking gates: one figure comparing her walk with the human band. Cadence, double-support share, step width, trunk pitch, and each leg joint's peak torque against the dataset's 95th percentile and maximum, each marked inside or outside. Only cadence at M4 is a gate. The rest tells us whether the loads are believable. A classical controller often walks with bent knees, which passes a gate but inflates knee torque; the scorecard is where that shows, and the memo says it plainly if so.
4. **A shove map** after M2: a polar plot of the largest shove survived in each direction, on the spot and with stepping.

Before claiming a pass, the builder looks at its own frame strips and writes one line on what each shows.

## 8. Extra experiments (report only, never a gate)

Run only after the named gate has passed, once each, with the controller as it is (no retuning), and reported as pass or fail with a recording.

- **E1, after M2:** the shove map of section 7, including sideways shoves of 0.50 m/s.
- **E2, after M3:** ankle roll switched off (zero torque on `ankle_ie`), M1's shoves and M3's walk. The ankle research (PR 104) proposes an undriven ankle roll; this shows what that costs.
- **E3, after M3:** floor friction 0.6; a 4 ms delay between sensing and torque; 10 % more thorax mass. M1 and M3 again.
- **E4, after M4:** the lumbosacral joint held rigid against free, at 1.4 m/s. Feeds `rm.v1-trunk-modes-decided`.

## 9. Reports, checkpoints and stop rules

- **Report A, after M1:** memo 129 with recordings. Push it, then continue to M2 without waiting.
- **Checkpoint B, after M3 and E1 to E3:** memo 129b. Stop. Joe reviews, and the time estimate for M4 to M6 is made then, from what M0 to M3 actually took.
- **Checkpoint C, after M4 and E4:** memo 129c. Stop.
- **Checkpoint D, after M5 and M6:** memo 129d. Stop.
- **Stop early, with a memo and the failure recordings,** when: a milestone has used its five gate attempts; two attempts in a row improved no measured value; a negative control passes; the model hash differs from `gates.yaml`; or a result contradicts a record, a memo or CONVENTIONS.md (CLAUDE.md rule 4). The memo gives the closest approach to each threshold and what the builder thinks would close the gap. It never loosens a gate and never skips ahead.
- Every memo opens with the STATE line and a plain summary: one line per gate, the recordings, the decisions for Joe.

## 10. Housekeeping

- CLAUDE.md applies in full: tests first, one commit per task, `fy test` before each commit, stage by path, `fy state` at checkpoints. This brief becomes the current Ariadne brief.
- New generated files (`proto_*.json`, the replay files, the memo assets) and the new scenario keys get their CONVENTIONS.md rows in the commit that adds them.
- Cloud session: push after every commit (the container is temporary); run long gates in the background with a timeout; use the shared test records (memo 111).
- Do not merge main in the middle of a milestone. The body-mesh work (branch `claude/body-mesh`) may change the model's visual geometry: merge only at a checkpoint, and if the model hash changed, stop and report before rerunning anything.
- Create no thread records and edit no roadmap node. The seven leaves read `/passed` from the result files by themselves.
