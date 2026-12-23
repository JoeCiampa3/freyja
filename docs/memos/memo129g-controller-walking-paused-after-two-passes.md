# Memo 129g: walking after two passes, paused. She walks 10 m at 0.41 m/s; M3 is not passed yet (a pause note, not Checkpoint B)

STATE: base 5af2aff8b521 | brief architecture sha256:0253aa703783, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4366/4442 | dirty no (this memo and its files were staged, not yet committed)

## Decision summary

- **What this means for Freyja.** Work is paused here at your request, with everything pushed. She walks: from standing she follows the speed command for 10 m, stops and stands, on all three noise seeds and at both timesteps, and every walking rule passes (no slip, no short contact, no flight, no fall). Two things are not good enough yet. She walks at 0.41 m/s where the gate asks 0.45 to 0.55, so M3's case fails on speed alone. And she walks crouched, on short quick steps. No official M3 attempt has been made (0 of 5 used).
- **Standing and stepping are untouched.** The walking code runs only while a speed is commanded. With no command, every one of the 720 and 612 values of the published M2 and M1 cases is identical to the official results.
- **The numbers that matter** (seed 0 unless said; "people" is the 17-subject reference at 0.5 m/s scaled to her leg, memo 128):

| | pass 2 (now) | pass 1 | gate or people |
|---|---|---|---|
| mean speed over 2 to 10 m, three seeds | 0.413 / 0.414 / 0.412 m/s | 0.349 / 0.351 / 0.349 | gate 0.45 to 0.55 |
| the same at half the timestep | 0.409 / 0.413 / 0.412 | 0.351 / 0.351 / 0.348 | |
| sideways wander from the start line | 0.07 m | 0.06 m | gate 0.20 |
| step length | 0.28 m | 0.25 m | people 0.38 |
| cadence | 90 steps a minute | 84 | people 80 (band 66 to 94) |
| time on both feet | 21 % | 24 % | people 34 % |
| stance knee at mid-stance | 19 deg | 21 deg | she stands at 4; a crouch |
| loaded foot tipping sideways, worst | 2.35 deg | 1.64 deg | gate 3 |
| peak joint torque, share of the sanity ceiling | 0.34 | 0.40 | 1 |

  The speed, wander, tipping and torque rows are my own runs (pass 1 at half the timestep is the builder's); the gait rows are the builder's.
- **Decisions for you: none.**
- **One thing to know.** The controller's files changed, so the harness now calls the three tracked gate results (M0, M1, M2) stale. Nothing they tested has changed (the identical values above). I did not rerun them today: a rerun draws new unseen shoves, and I did not want to end the week on a new result while pausing. They are rerun before Checkpoint B.
- **What would change the picture.** If the speed shortfall turns out to need the heel-roll push-off (off today: with it on she fell within three steps), the order of the next passes changes. I do not expect that: the measured cause is timing in the plan (section 3).

![The walk after pass 2, side view](memo129-assets/walk-0p5_walk-0p5_s0_side_129g_strip.png)

*`walk-0p5` seed 0. Standing at 0 s; walking from 4.6 s to 23 s at 0.38 to 0.40 m/s against 0.50 commanded, on bent knees and short steps, trunk upright; slowing at 27.9 s; standing square at 32.6 s.* Recording: `memo129-assets/walk-0p5_walk-0p5_s0_side_129g.webp`; replay `sim/benchmarks/proto_replays/walk-0p5_walk-0p5_s0_129g.npz`. The recorder labels the run FAIL because of the speed.

## 1. What was built (pass 1, commit 7ee6fbd)

A new file, `sim/controllers/wbc_walk.py`. While a forward speed is commanded it:
1. keeps a reference path by adding up the command from where she stood, so she holds her start line without knowing the gate;
2. plans the next three footsteps every control step, with step time and length from the human lines at the commanded speed;
3. turns that plan into a moving target for the capture point, including the weight shift from foot to foot;
4. re-plans the landing spot during each swing from where the capture point actually is;
5. starts with a half-second weight shift and ends with a step that brings the feet together.

It reuses the stepping machinery of M2. `sim/scenarios/proto/walk-0p5.yaml` is new and holds the same parameters as the stand and step scenarios; a test keeps the three equal.

## 2. Pass 2: speed (commit 5af2aff)

My brief said the likely cause of the slow walk was the swing leg's angular momentum at lift-off. **That was wrong, and the builder showed it with a measurement:** the angular-momentum term is about 2 mm. What happens instead: the knee fold at lift-off, sized for a catch step, asks more than the plan can give in a walking step, and the centre of mass does not get the acceleration the balance law asks for (the delivered point sits 75 mm ahead of the asked one for a tenth of a second). 18 mm of capture point was lost per step.

Changes in pass 2:
- The fold of a walking step takes 0.4 s (0.2 before). The loss at lift-off is gone (now a 3 mm gain).
- The landing rule is the consistent one again: the foot lands where the plan itself wants it relative to the capture point. Pass 1 had shipped a mixed rule that disagreed with the plan by about 80 mm at every touchdown.
- The balance term's weight while walking is 300 (100 before).

Both numbers were chosen by trial and then checked on all three seeds at both timesteps. Tried and dropped: a third landing rule that removes a jump of the target at touchdown (0.42 m/s, but one seed fell at half the timestep); a higher balance gain while walking (no gain, or a fall); weight 1000 (fell).

A slower walk, 0.3 m/s over 6 m, one seed: 0.311 m/s, inside the unseen case's band of 0.27 to 0.33.

## 3. Why she is still slow (measured, not yet fixed)

The capture point runs 32 to 42 mm behind its target through each step and the balance law does not close that in the 0.14 s she has on both feet. Two timing mismatches feed it:
- The plan reserves 0.12 s for unloading the leaving foot. In fact that foot already carries almost nothing and lifts after about 12 ms. The target jumps 14 to 20 mm at every lift-off.
- After a short step the re-built plan starts from a different place than the old plan ended: a 40 mm jump of the target at every touchdown.

Planning the unload as it really happens was tried alone and fell; it brings a longer time on both feet that needs its own work. That is the next pass.

## 4. What is next, in order

1. **Speed:** make the plan's timing match what the stepping machinery does, and the target continuous at touchdown. Target: the gate's case passes on all three seeds at both timesteps.
2. **The crouch:** stance knee from 19 degrees to near straight. While walking, the leg joints are only damped, not pulled toward straight, and the hip height is capped for the planned touchdown. This is the pass that matters most for the actuator numbers.
3. **The heel-roll push-off** (built, off): swing knee at toe-off toward the human 46 degrees.
4. **Side steps** (memo 129f: a side step adds nothing today), because walking balance from side to side depends on them.
5. The scorecard against memos 128 and 131, the official M3 run, experiments E2 and E3, the M0 to M2 reruns, Checkpoint B.

## 5. Tolerances and parameters

- New in pass 1: `walk_leg_m`, `walk_step_line`, `walk_double_support_line` (from `walk_spatiotemporal.json`); `walk_line_min_speed_mps` 0.48 (the bottom of the data's speed range; below it the step time is held and the step shortens); `walk_preview_steps` 3; `walk_start_shift_s` 0.5 and `walk_shift_min_s` 0.05 (first choices, not tuned); `walk_first_swing` left (arbitrary); `walk_preswing` false.
- Tuned by trial: `walk_w_com_xy` 300, `walk_swing_fold_s` 0.4 (pass 2), each checked on three seeds at both timesteps.
- `walk_landing: consistent`; `mixed` and `touchdown` stay selectable for the next pass and are not used.
- No gate, metric, model or harness file changed.

## 6. Mistakes

- **Mine: the angular-momentum reading** in pass 2's brief, and the arithmetic built on it (that removing the lift-off loss would restore the whole step). The loss was real and is fixed; the speed rose only from 0.35 to 0.37 from that alone.
- **Mine: pass 1's brief promised "one law" for catch steps and walking steps.** As built, the walking planner is simply off at zero command. That is the safer design and I accepted it.
- **Builder's, pass 1:** several edits to tracked files by script instead of the editor (against rule 1); one crashed a run before it was fixed. **Pass 2:** tests written after the experimental code; half-timestep runs of the step and stand cases were made before the last parameter switch (a walk-only parameter) and not repeated by the builder.
- **Not verified by me:** the gait rows of the table (step length, cadence, knee angles) and the 0.3 m/s walk are the builder's. The step and stand cases at half the timestep on pass 2's tree are the builder's runs (48 of 48 and 51 of 51); at the frozen timestep they are mine.

## 7. Where everything is

- Branch `claude/project-thread-qbsaf1`, PR 147. Controller: `sim/controllers/wbc_walk.py`. Tests: `tests/test_proto_walk.py`.
- Practice run: `python tools/fy proto gate walk-0p5 --dev --jobs 3` (about 90 s).
- Briefs, patches, logs and measuring scripts of both passes: the project folder, `controller/wip/m3p1/` and `controller/wip/m3p2/`.
