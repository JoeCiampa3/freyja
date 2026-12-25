# Memo 129c: stepping on straight legs (M2, session 2); the human swing costs time a shove does not leave

STATE: base bcbb76df3ce1 | brief architecture sha256:0253aa703783, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4337/4413 | dirty yes (this memo, its recordings and the M1 result, uncommitted)

## Decision summary

- **What this means for Freyja.** She now stands and steps on near-straight legs, as you asked, and the crouch is gone: knees at 3.6 to 4.2 degrees standing (the new gate line is 5), knee torque 2.2 N m RMS over the M1 runs (13.4 on the crouch, 4.7 at memo 129). The controller also passes all 48 published shoves in practice. But the swing leg still lifts nearly flat and stiff, a shuffle you have ruled out, and M2 is still not through its gate. No official M2 attempt was used (0 of 5).
- **The main finding.** A human swing, heel up and rolling over the ball before the foot leaves, works now for a first step: knee 23 degrees at lift (median), 31 at its peak, 7 at landing. But it takes 150 to 200 ms longer than the flat lift, and after a hard shove she does not have that time. The capture point runs about 1.9 times further away, the first step lands short, the second step starts from a heel-up foot and she falls: 33 of 48 published runs with it switched on. It ships switched off.
- **The numbers that matter.**

| | now | reference | note |
|---|---|---|---|
| knee bend standing still | 3.6 to 4.2 deg | gate 5 deg (your line); crouch was 20 | M1 rerun below |
| published shoves, practice | 48 of 48 | 48 | flat swing (default) |
| unseen shoves, practice | 213 of 240 (10 draws) | all 24 of one draw | 1 of 10 draws clean; fresh draws 23, 24 |
| swing knee at lift, flat swing | about 6 deg | people 46 deg at toe-off (memo 131) | the shuffle |
| swing knee at lift, human swing on | 23 deg first step | 46 | second step falls |
| unload to landing, flat / human swing | 248 / 400 to 450 ms | | the time cost |

- **One decision for you.** How should a *reactive* step (catching a shove) be human-like?
  1. **Recommended: a fast step for catching a shove, the full heel-roll swing for walking.** People do this too: a step that catches a fall often starts without the weight shift a planned step has (Liu et al. 2003). In walking the heel roll happens during double support and costs no time, so the walking loads that size the actuators keep the human swing. The fast step still has to lift on a bent knee, not a stiff leg; that is the next job. Estimate 1 to 2 sessions to an M2 attempt, not promised.
  2. Keep the heel-roll swing on every step and teach the step planner to budget its 150 to 200 ms (start earlier, step longer or wider). Estimate 1 to 2 sessions, lower confidence: the reach and width limits already bind.
- **What would change the conclusion.** If the fast step cannot be made to lift on a bent knee without tripping (passes 3 and 4 tripped trying it, before the toe fix of pass 5), option 2 or a planned-step controller becomes the way.

## 1. What changed since memo 129b

| Commit | What |
|---|---|
| d7c65d5 | Harness: a rerun of a gate that has already passed is logged but not counted (your answer to 129b decision 4). |
| 5ed4cf9 | Gate line `stand.quiet.knee_flexion_max_deg: 5` (your yes, 2026-12-17) with its metric `knee_bend` and a planted-crouch test. Straight-leg controller pass 1: no hip-height task; a gentle pull of the knee toward 3 deg; hip height free from the legs' reach; a bent knee only for a support leg that has to get shorter. |
| f8d8cdd | Pass 2: squaring steps that stay squaring steps, the standing foot's planned load rises at a limited rate at lift-off (the plan had thrown 570 N to the 764 N cap in one sample), lift-off and touchdown at 45 / 50 N, a small centring term after a step. |
| a4840ad | Passes 5 and 6: the plan now models the toe hinge, and the human pre-swing (switched off). |
| f2243db | Pass 7: the swing clock waits while the toe tip holds; a knee-profile bug. |
| this branch | M0 and M1 reruns (not counted), this memo. |

Passes 3 and 4 (a knee task in the swing; a change in which foot steps) were not committed: patches in the project folder.

**The toe finding (pass 5).** The plan treated a toe on the floor as a free, unloaded joint while the floor held it. It planned toe accelerations of 10,000 to 160,000 rad/s^2 that never happened, and through the coupling in the leg's mass matrix that put 5 to 75 N m of torque that did not exist onto the swing ankle, knee and hip. That is what pinned the foot and tripped her in passes 3 and 4. A toe on its stop is now held there in the plan. This fix alone took the published gate from 45 to 48 of 48.

**The toe spring is not a lever.** Pass 6 measured whether the toe's spring (14.3 N m/rad, a placeholder) holds the foot down: in a scratch copy of the model at 4, 8 and 14.3 N m/rad, the toe's force fell with stiffness but the outcome did not change. The cause was the controller (the plan asked nothing of the toe hinge, and its toe-tip points sat 8 mm inboard of where the floor touches). Nothing added to `docs/levers.md`.

## 2. Recordings

Strips are eight stills of the animation of the same name in `docs/memos/memo129-assets/` (suffix `_129c`). Red and blue dots: the feet's centres of pressure; green: the capture point. Replays for the PC viewer (`fy view --replay`) are in `sim/benchmarks/proto_replays/` under the same names. The three default recordings were made on f2243db; the human-swing one on the same code with `step_preswing` switched on in a scratch copy of `step.yaml`.

*Quiet stand (default).* Straight knees, still.

![quiet stand](memo129-assets/stand_quiet_s0_side_129c_strip.png)

*Forward full shove, default (passes).* One long step; the rear foot rolls onto its ball and she holds the split stance on straight legs. The swing foot left nearly flat with the knee barely bent: the shuffle.

![forward shove, default](memo129-assets/step_push-000-1p00_s0_side_129c_strip.png)

*Forward-diagonal full shove, default, front (passes).* A wide step out and a squaring step; straight stance legs, little swing-knee bend.

![diagonal shove, default](memo129-assets/step_push-315-1p00_s0_front_129c_strip.png)

*Forward full shove, human swing switched on (falls).* At +0.20 s the heel is up and the swing knee is bent, as a person's would be. The step lands short; the second step starts from a heel-up rear foot, both knees fold, she falls forward at +0.9 s.

![forward shove, human swing on](memo129-assets/step_push-000-1p00_s0_side_preswing-on_129c_strip.png)

## 3. Gates

- **M0 rerun** at f2243db: passed, held-out seed f2243db5, half-step repeat unchanged. Logged, not counted (attempts still 1 of 5).
- **M1 rerun** on the straight-leg controller with the new knee line, at bcbb76d: passed, 75 of 75 runs, held-out seed bcbb76df. Smallest centre-of-pressure margin 15.9 mm (push-135-1p00; limit 5; 18.1 on the crouch). Quiet-stand knee bend 3.6 to 4.2 deg (limit 5). Knee torque RMS 2.2 N m, peak 38 N m. Half-step repeat: no verdict changed. Logged, not counted (attempts still 1 of 5).
- **M2, practice** (`--dev`, no attempt): published 48 of 48; unseen, 3 seeds per shove, 24 runs per draw:

| draw | runs passed | | draw | runs passed |
|---|---|---|---|---|
| 3f9a2c71 | 18 | | 72cfeae7 | 18 |
| b04e5d18 | 21 | | af99bfd7 | 20 |
| a01728fd | 23 | | a1a93a62 (fresh) | 23 |
| 186429e5 | 22 | | b4a88702 (fresh) | 24 |
| 88b91d65 | 23 | | | |
| 5cdd8198 | 21 | | total | 213 of 240 |

  Failures: scuffs (a foot re-touching for a few ms) 26, extra steps 14, foot slip 13, foot roll 7, falls 6. An official attempt needs all 24 of the draw the commit hash picks; 1 draw in 10 is clean today, so I did not spend one.

## 4. How the human swing fails (pass 7, measured on push-000-1p00 and push-315-1p00, seed 0)

1. *Time.* Unload to landing is 248 ms with the flat swing and 400 to 450 ms with the human one (130 ms pre-swing, 40 to 140 ms on the toe tip, then the swing). The capture point grows by e^(3.2 x 0.2), about 1.9 times, in the extra time.
2. *The first step lands short* (by 204 mm before pass 7's fix of the swing clock; the fix helps the knee but not the pass count).
3. *The second step starts from a heel-up foot*: heel 84 mm up at lift, knee 35 deg, landing knee 16 deg (median), and the standing knee bends to 17 to 34 deg (median 20).
4. *The standing knee is asked to bend.* After a step, the hip-height limit from the rear foot's reach on its ball lowers the hips about 30 mm, so the front knee's target is 18 to 31 deg. That needs its own fix whichever option you pick.
5. *No third step on push-315*: the second step is cut short by the 0.40 m width limit and no foot can reach the capture point without crossing.

## 5. Tolerances and parameters I chose (your standing instruction: I decide these and state them)

- Knee pull toward 3 deg (gains 100 / 20, weight 1): below the 5 deg line with margin; people's straightest stance knee is 9.8 deg in the Camargo data, which reads 5 to 10 deg more flexed than textbook (memo 131, kept as information).
- Lift-off 45 N, touchdown 50 N: above the 31.9 N contact line, so a lift is not counted as several touches.
- Squaring margins 0.045 / 0.04 m, centring 1.0 /s capped at 0.03 m: reasoned, checked on published cases.
- Human swing: memo 131's 0.5 m/s knee curve from heel lift to stride end, scaled by step length / 0.376 m (clamped 0.5 to 1); pre-swing share 0.52 of the swing, from memo 131's phases; toe-tip friction capped at 0.1 of the floor's (one value, not tuned).
- No value was tuned against the unseen draws.

## 6. Mistakes

- **Mine.** I set pass 3's swing-knee target (15 deg) before measuring what the leg's geometry allowed (12 to 19 deg with the foot held flat); the test it wrote was later replaced. I told you the controller ignored the toe; it had a push-off rule for the toe, and the real fault was that it planned the toe as a free joint. I read your 2026-12-18 05:09Z message as answers to memo 131; it was meant for another thread, and you corrected it.
- **The build helpers'** (one at a time, each reported its own): several edits of tracked files with sed or scripts instead of the editor (all checked afterwards), one test written after its implementation (pass 6), budgets overrun by up to 50 minutes, held-out draws run on a subset in passes 5 and 6.

## 7. What is next

On your choice: option 1 is a fast reactive step that lifts on a bent knee (now possible to try again with the toe fix), the standing-knee target after a step, then the unseen-shove scuffs and extra steps, then an official M2 attempt. The heel-roll swing stays in the code, switched off, for walking at M3.

Sources: Liu W, Kim SH, Long JT, Pohl PS, Duncan PW (2003), "Anticipatory postural adjustments and the latency of compensatory stepping reactions in humans", Neurosci Lett 336(1):1-4: compensatory stepping "often occurs without an anticipatory postural adjustment" (abstract; full text not read). Memo 131 for every human number.
