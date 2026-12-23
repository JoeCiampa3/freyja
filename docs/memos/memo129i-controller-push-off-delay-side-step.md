# Memo 129i: She pushes off like a person, walks with a 4 ms delay and steps sideways usefully; the hip still asks for more than people's walking

STATE: base 9ae6adbe9bf5 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4793/4882 | dirty yes (this memo alone was not yet committed)

## Decision summary

- **What this means for Freyja.** The three things you put before 1.4 m/s are done. She now rolls over the ball of the trailing foot, bends that knee before the foot leaves and swings it through folded, as people do. The walk survives 4 ms between sensing and torque when the controller is told about it. A sideways catch step now buys something. All official gates pass on the new controller at both timesteps. No case that passed at Checkpoint B fails now; one of them, the slippery floor, did fail for a while and is fixed (section 6).
- **The numbers that matter** (walk at 0.5 m/s, seed 0; "people" is the 17-subject reference scaled to her leg):

| | now | Checkpoint B (memo 129h) | gate or people |
|---|---|---|---|
| mean speed, three seeds | 0.504 / 0.504 / 0.504 m/s | 0.501 / 0.502 / 0.501 m/s | gate 0.45 to 0.55 |
| knee when the foot leaves the ground | 40 deg | 7 | people 46 (35 to 57) |
| largest knee bend in swing | 58 deg | 39 | people 60 (50 to 69) |
| knee at landing | 11 deg | 8 | people 13 (6 to 20); you asked for 5 to 15 |
| time on both feet | 30 % | 43 | people 34 (28 to 40) |
| hip swing torque (hip_fe), peak / RMS | 80 / 27 N m | 102 / 43 | people's replay: 62 at most |
| knee torque, peak | 61 N m | 81 | people's replay: 62 at most |
| hardest shove survived, left / right | 0.42 / 0.44 m/s | 0.31 / 0.33 | the map's own limit is 1.0 |
| hardest shove survived, forward / back | 0.78 / 0.53 m/s | 0.78 / 0.53 | |

- **What is not right yet.** The hip's peak is still 1.3 times the most that people's walking needs on her body, though its average load fell by a third. **I would still not size the hip from this walk's peak.** The sideways hip load is 80 N m in steady walking, as before, but **the last steps of a stop now reach 130 N m** (81 at Checkpoint B). The knee is the good news: its steady peak is now just inside what people's walking needs, which it was not at Checkpoint B. The table is steady walking; with the start and the stop included the peaks are 105 N m for the hip swing (102 before) and 84 for the knee (95), so a sizing number has to say whether it includes them. The pelvis also rises and falls 32 mm a stride (people 14 to 27). The delay fix has almost no margin on the long side: told 4 ms, one walk of three falls at a real 4.5 ms and two of three at 5, while a real 2 ms is no problem. So she must be told the longest delay the drives can have, not the average.
- **Decisions for you.**
  1. **Go on to M4, walking at 1.4 m/s?** I recommend yes. I put its chance of passing within five attempts at about 2 in 3, a judgement.
  2. **Merge PR 168** after your review. I recommend yes: no model file, gate or tolerance changes.
- **What would change the picture.** If at 1.4 m/s the hip's peak does not come toward people's, the swing leg's control is wasteful and not just slow walking's artefact. If the real drives' delay varies by more than about 1 ms, being told the longest one may not be enough: only one gap on that side (2 ms, one seed) has been tried.

![One step before and after](memo129-assets/step_before_after_129i.png)

*One step of the right leg at Checkpoint B and now, from the two replay files, lined up at the largest knee bend.*

![The walk now, side view](memo129-assets/walk-0p5_walk-0p5_s0_side_129i_strip.png)

*Above: the published walk, seed 0, side view. The recording is `memo129-assets/walk-0p5_walk-0p5_s0_side_129i.webp`, the front view `..._front_129i.webp`.*

![Scorecard](memo129-assets/scorecard_walk-0p5.png)

## 1. Official results

All on commit f360c41, from a clean tree, with a fresh unseen draw. Reruns after a pass, logged and not counted (every milestone still stands at 1 of 5).

| milestone | result | against Checkpoint B |
|---|---|---|
| M3 walk 0.5 m/s | passed, 6 of 6: 0.5042 / 0.5043 / 0.5043 m/s; unseen walk 0.261 m/s for a command of 0.265 | loaded foot tips at most 1.60 deg (1.72; gate 3) |
| M2 catch steps | passed, 72 of 72; worst tipping 2.86 deg | the published shoves at 45 and 315 degrees changed, in 38 of 720 values; every other value is identical |
| M1 standing shoves | passed, 75 of 75; worst centre-of-pressure margin 17.7 mm (gate 5) | all 612 published values identical |

Repeated at half the timestep, no verdict changed in any of them.

M3 was also rerun officially on e33c713 and all three on 0727db2, and all passed. Each time a later check found a fault (the landing of section 4, the slippery floor of section 6), so I fixed it and ran them again. M0's result was not rerun: it tests the harness, and no file it depends on changed.

## 2. The push-off

**What she does now.** From the fourth step on, the trailing foot rolls onto its ball when the other foot lands. Its knee follows people's curve (memo 131), the ball lifts 0.10 s before the double support ends, and the tip of the toe rolls off while the weight shifts. The leg leaves the ground already folded.

**Why it stands now when about 40 earlier trials fell.** Three changes, found from the one earlier trial that had passed (memo 129h, corrected section 4):

1. The weight shift leaves a small share (0.12) for the toe's tip to carry after the ball lifts. Before, the plan gave it nothing while the toe's spring still pressed the floor.
2. The balance limits count what the leaving foot still carries.
3. The swinging foot's target starts from the foot's own motion instead of jumping to a fixed path.

**A fault that was in the controller you merged.** In every walking step the solver that turns balance into joint torques had no valid answer for the last 20 to 30 ms on both feet (398 of 14,285 solves), and the controller repeated its last answer. The cause is the first point above. It was counted in the statistics and nothing checked the count, which is my oversight. A test now requires zero.

## 3. The 4 ms delay

Memo 129h: with 4 ms between sensing and torque she fell on two of three seeds and broke a rule on the third. The controller planned for where she was, not for where she would be when the torque arrived. Told the delay, it now carries the measured state forward by the torques already on their way.

| 4 ms delay, walk at 0.5 m/s | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| Checkpoint B | finishes, fails one rule | falls | falls |
| now, not told | falls at 5.9 s | falls at 5.4 s | falls at 5.1 s |
| **now, told 4 ms** | **passes, 0.507 m/s** | **passes, 0.507** | **passes, 0.506** |

Not told, she falls sooner than before: the push-off leaves less room for a late torque. So on hardware the delay has to be told.

Told 4 ms while the real delay differs (my own runs on the final controller):

| real delay | seed 0 | seed 1 | seed 2 |
|---|---|---|---|
| 2 ms | walks | not run | not run |
| 4.5 ms | walks | falls | walks |
| 5 ms | falls | falls | walks |
| 5.5 and 6 ms | falls | not run | not run |

**There is almost no margin on the long side.** On hardware she should be told the longest delay, since a shorter real one did no harm. Before the fix of section 6, seed 0 still walked at 5 ms; the other seeds were not tried there, so I cannot say whether that fix cost margin. The delay is a parameter (`torque_delay_s`), 0 in every scenario.

## 4. The landing knee: a fault of the push-off, found and fixed

With the push-off as first committed she landed every step with the knee on its stop: -1.3 to -1.7 degrees, the stop being -1.6. The gate allows it. You had asked for 5 to 15 degrees, and a real knee should not hit its stop at every step.

The foot gets ahead of the hip a tenth of a second before it lands and waits there, so the leg was fully stretched. Lowering the hips toward the landing (6 to 40 mm) changed nothing. What works is to forbid the landing knee from straightening past 10 degrees, the value the scenario files already held for your request. That costs 3 mm of leg length. She now lands at 11 degrees and gives to 14 (people 13 and 17).

## 5. The side step

Memo 129f found that sideways a step bought nothing: 0.31 and 0.33 m/s survived with or without one. The landing was limited to 0.40 m from the stance foot, which is level with the point she has to get beyond. It may now be 0.55 m wide.

![Shove map](memo129-assets/shove_map.png)

| direction (0 forward, 90 to her left) | 0 | 22.5 | 45 | 67.5 | 90 | 112.5 | 135 | 157.5 | 180 | 202.5 | 225 | 247.5 | 270 | 292.5 | 315 | 337.5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| before (memo 129f), m/s | 0.78 | 0.48 | 0.41 | 0.34 | 0.31 | 0.34 | 0.39 | 0.50 | 0.53 | 0.53 | 0.39 | 0.36 | 0.33 | 0.34 | 0.44 | 0.66 |
| now, m/s | 0.78 | 0.48 | **0.48** | 0.34 | **0.42** | **0.44** | **0.44** | 0.50 | 0.53 | 0.53 | 0.39 | **0.47** | **0.44** | 0.34 | **0.45** | **0.67** |

A sideways shove of 0.5 m/s still knocks her over, to either side.

No direction got worse. The weakest directions are now 67.5 and 292.5 degrees (0.34 m/s), diagonally forward and out, unchanged by this fix.

Two wider rules were tried and dropped, because they also let forward steps land 18 and 55 mm further out, and forward survival fell from 0.78 to 0.45 m/s with the second. **Forward steps are sensitive to 2 cm of landing distance**, which matters for hardware.

## 6. The other experiments

Official, 306 runs on f360c41, three seeds each, no retuning. The standing shoves pass 48 of 48 in all five.

| experiment | walk at 0.5 m/s now | Checkpoint B |
|---|---|---|
| E3 floor friction 0.6 | **passes, 3 of 3**, 0.505 to 0.506 m/s | passes, 3 of 3 |
| E3 4 ms delay, told | **passes, 3 of 3**, 0.506 to 0.507 m/s | did not exist |
| E3 4 ms delay, not told | falls, 3 of 3 | 2 of 3 fall, one breaks a rule |
| E3 thorax 10 % heavier, not told | finishes at 0.505 m/s, fails one rule: a foot touches again for 3 to 4 ms just after a lift-off (3.4 s) | the same rule, 35 to 43 ms |
| E2 ankle roll switched off | falls, 3 of 3, after 3.0 to 4.0 s | falls, 3 of 3, at 4.0 s |

The heavier thorax's touch is ten times shorter than it was, but it is still a fail. Ankle roll stays necessary for walking with this controller.

### The slippery floor: a step back, found and fixed

The first official experiments of this session (commit 0727db2) showed that the push-off had cost something: on a floor of friction 0.6 two of three walks fell, where all three had passed at Checkpoint B.

The controller limits friction separately along each foot axis, at 0.6 of the load. Along the diagonal that adds up to 0.85. A floor of 0.6 does not have that, and the push-off asked for it. Two changes fix it:

- The foot that pushes off now plans for 0.6 of that limit, so that its diagonal (0.51) stays inside such a floor.
- The swinging foot's task comes in over 20 ms when the toe leaves the floor. It used to switch on at once, and on that floor it drove the lower back's sideways torque to its limit of 128 N m for up to 10 ms.

Limiting both feet instead gave the same torque jolts on the normal floor, so I dropped that.

## 7. Numbers I chose, and why

None is a gate threshold or a check tolerance. All are in `sim/scenarios/proto/*.yaml` with their reasons.

| parameter | value | how chosen |
|---|---|---|
| `walk_pushoff_from` | 3 | the first three steps start the walk; by trial, three seeds |
| `walk_tip_s`, `walk_tip_share` | 0.10 s, 0.12 | by trial on seed 0, then three seeds at both timesteps |
| `walk_handover_s` | 0.10 s | by trial |
| `walk_swing_knee_base_deg` | 11.6 | people's straightest stance knee on the dataset's zero. **Outcome-informed:** her own 3.4 also walks, with the toe-off knee at 30 instead of 39 |
| `walk_swing_knee_release_from`, `_share` | 0.35, 0.45 | by trial on seed 0 |
| `walk_pushoff_mu_share` | 0.6 | geometry: keeps the diagonal at 0.51, inside a floor of 0.6; one value tried |
| `walk_handover_weight_s` | 0.02 s | by trial, one value tried |
| `step_width_max_m` | 0.55 | geometry: far enough past the capture point at 0.40 m/s |
| `step_reach_side_m` | 0.20 | what the old limit left at its widest, so no old landing moves |
| landing knee | 10 deg | your 5 to 15, its middle; the parameter existed |

## 8. Mistakes, mine first

- **The solver fault of section 2 shipped in PR 147.** The count was in the statistics from the first walk and I never looked at it.
- **I had written that every push-off trial fell; one had passed.** Corrected in memo 129h before you merged it.
- **My first side step rule made forward shoves worse**, and I had only tried sideways shoves before starting the full map. The map caught it.
- **The push-off was committed with the knee on its stop.** I had checked toe-off and swing, not the landing. The scorecard caught it after an official M3 rerun, which I then had to repeat.
- **I ran the official gates before the experiments.** The experiments then found the slippery floor, and all three gates had to be run again, about an hour of machine time. Next time the experiments go first.
- **I put a wrong number in a code comment and a commit message** (4b06d72): the lower back's sideways peak on the normal floor as 54 N m before the fix. That was from the slippery floor. The right numbers are 18, 40 and 14 before and 18, 13 and 18 after, seeds 0 to 2; f360c41 corrects the comment.
- **I stopped an official M1 rerun after 14 minutes** to fix the landing first. It had produced no result.
- **A test of mine first judged the wrong steps** (the short steps of the stop land on more bend, 12 to 17 degrees, with either controller); it now judges the first three.

## 9. Questions for Joe

1. Go on to M4 at 1.4 m/s (recommended)?
2. Merge PR 168 after review (recommended)?

## 10. Housekeeping

- Commits on this branch: solver fix f365ed0, delay fe0f76d, push-off 356c816, side step e33c713, landing knee 0727db2, slippery floor 4b06d72 and f360c41, then results.
- `CONVENTIONS.md` changed in one place: the experiment row names the new variant `e3-delay-4ms-told`.
- Known failures of `fy test` on this cloud machine: the two font tests of `test_workbench` (loose ends). `test_t8_g_b5`, a browser test, failed twice under load, also in the state line's run, and passed each time I reran it alone. So 3 of the 4882 failed there; the other 86 are skipped.
- No model file, sheet, gate, brief, thread record or roadmap node was touched. No lever was pulled or added.
