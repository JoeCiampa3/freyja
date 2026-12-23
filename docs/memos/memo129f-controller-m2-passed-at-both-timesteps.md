# Memo 129f: forward catch steps of middle size are fixed and M2 passed again at both timesteps (M2, session 3, passes 13 and 14)

STATE: base 233ba6857120 | brief architecture sha256:0253aa703783, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4354/4430 | dirty no (this memo and its files were staged, not yet committed)

## Decision summary

- **What this means for Freyja.** The stepping gate (M2) passed its official rerun, 72 of 72, and this time the repeat at half the timestep changed no verdict. M0 and M1 were rerun on the same controller and passed, so all three gate results are current again. The failures that memo 129e still listed on unseen shoves had one main cause, and it was not the one that memo named. After a forward catch step of middle size (landing 0.33 to 0.37 m ahead) the rear foot stayed flat on a stretched leg, the posture terms of that leg fought the balance law for about 0.2 s, and she took three or four more steps. Now the rear foot rolls onto its ball as soon as the capture point is ahead of it. That is one switch and no tuned number. It also removed the falls on the 30 degree diagonals that memo 129e put down to the choice of the first foot.
- **The numbers that matter** (frozen timestep / half timestep):

| | now (4a4f5e8) | before (01e7f20) | whose run |
|---|---|---|---|
| shove map, 168 shoves, noise seed 0 | 168 / 168 | 165 / 164 | mine at frozen, byte-identical to the builder's; half is the builder's |
| shove map, noise seed 1 | 167 / not run | 166 | mine |
| two unseen draws never run before | 48 of 48 / 48 of 48 | | mine |
| draw af99bfd7 (memo 129e cause 1) | 24 / 24 | 22 / 21 | mine |
| draws 58469072 and 6a0b0a10 (cause 3) | 48 / 48 | 46 / 46 | builder |
| draw 3f9a2c71 (cause 2) | 24 / 23 | 24 / 23 | mine; unchanged, see finding 1 |
| least depth of the capture point inside her support, 0.2 s after a forward landing (63 runs) | 30.8 mm, median 45.6 | -52.9 mm (outside), median 14.7 | builder |
| published step gate, practice | 48 of 48 / 48 of 48 | 48 / 48 | mine |
| stand gate, practice | 51 of 51 / 51 of 51 | 51 / 51 | mine |
| **official M0, M1, M2** | all passed; M2 72 of 72, half timestep: no verdict changed | M2 passed 72 of 72 on d814e00, half timestep: one verdict changed | harness |

- **Decisions for you: none.** The card of memo 129e is withdrawn: every option on it ended in an M2 rerun, and the evidence for running it now had changed from "a coin flip" to "about 4 in 5". I ran it and it passed, so I am going on to walking (M3), which is also where the card's recommended option led.
- **What is not fixed, plainly.**
  1. The hardest forward diagonals. A shove 30 degrees off straight ahead at the full size falls on one noise seed in three (1 fall in 60 runs over 20 to 40 degrees and their mirror, at 0.95 and 1.00 of the limit). At 45 degrees and full size she uses all three steps the gate allows. This is memo 129e's first-foot fault; it now costs a step, and rarely a fall.
  2. She ends a forward catch in a lunge: front foot flat, rear foot on its ball with the heel 18 to 33 degrees up, and stays there. She never brings the feet together afterwards. A person would lower the heel or step up. This is posture work for the walking milestone.
  3. One unseen run in the nine draws tried still fails at half the timestep on the 1 N line of the contact rule (finding 1).
- **New from the brief's shove map (experiment E1, section 5).** Forward she survives 0.78 m/s, against the gate's 0.50. Sideways she survives 0.31 to 0.33 m/s whether she steps or not, against the gate's 0.30: her side step adds nothing. That is the weakest direction and it matters for walking.
- **Two corrections to what I told you.** The swing knee on the forward shove you watched bends 24 degrees at 80 ms after lift-off (peak 26), not "about 28": 28 was the median over all twelve lift-offs of the published shoves (range 23.6 to 33.2; people: 47 at toe-off in walking). And memo 129e's headline, that the main cause needs a step planner, was wrong for most of the failing shoves (section 6).
- **What would change the conclusion.** A fresh draw that fails for a new reason. Nine draws are now clean at the frozen timestep and eight of nine at half; the two that had never been run were clean at both.

## 1. Pass 13: the 2 ms re-touch is the shove ending (no code change)

Memo 129e cause 2: on `3f9a2c71 held-4` seed 1 the lifting foot is pressed back onto the floor with 38 N for under 2 ms, 1.8 ms after lift-off, and the verdict turns on my 1 N line (1.1 N between the touches at the frozen timestep, 0.91 N at half). I had written that the push-back was a controller defect. The builder measured it: the foot happens to lift at the instant the 0.1 s shove ends. A pushing force of 243 N disappears, the body rocks back, and the floor meets the foot again. Nothing in the lift-off command does it. A change that let the lifting foot keep turning instead of holding its lift-off attitude was tried and not adopted.

A census of every lift-off, at both timesteps: 3 of 36 on the published shoves re-touch (12 to 16 N, 4 to 5 ms after lift-off, all on the forward full shove) and 4 of 16 on draw 3f9a2c71 (5 to 7 N at 14 ms, and the 38 N case). All but the 38 N one are under the contact line of 32 N and are merged by the rule.

I am leaving the 1 N line where it is. The case is real (a foot that has just left is pushed back for 2 ms), the cause is the test's own shove, and moving a line because one run sits on it is the tuning rule 3 forbids. The cost is a known risk: about one fresh draw in ten has a run like it, and it shows only at half the timestep.

## 2. The shove map as the yardstick

Until this session each fix was judged on a handful of random draws, and every fresh draw found something new. I replaced that with a fixed map: 24 directions by 7 sizes (0.70 to 1.00 of the gate's limit, the range the unseen shoves are drawn from), one run each. It showed at once where the failures sit: straight ahead at 0.80 to 0.85 of the limit, and the 30 degree diagonals at 0.90 to 0.95. Backward and sideways were already solid.

![The shove map before and after pass 14](memo129-assets/shove-map-before-after_129f.png)

*Each cell is one shove. Blue is the number of steps she took; red is a failed run. Before: three failures, all forward. After: none on this noise seed.*

The map is a scratch tool (`gridsweep.py` in the project folder), not a gate. The brief's own shove map (experiment E1, `fy proto shovemap`) runs once after M2 and is a different product: the largest shove survived in each direction.

## 3. Pass 14: the cause and the fix (commit 4a4f5e8)

Cause, measured by the builder on the map's shove straight ahead at 0.85 and on the unseen `6a0b0a10 held-1` (7.6 degrees, 0.417 m/s):
- The catch step lands 0.36 m ahead. That is too long to square up (squaring is forbidden above 0.30 m), so she must come to rest in the split stance.
- The rule that lets a trailing foot roll onto its ball asked for the capture point to be at least 0.20 m ahead of that foot's front edge. Here it is 165 to 185 mm ahead, so the rear foot stayed flat. From 0.39 m on (the full shove) it is 230 mm or more ahead and the foot rolls, which is why the published full shove passed and this band did not.
- With the rear foot flat and its leg stretched, the knee and pelvis terms ask for accelerations the balance law does not want (13 to 18 rad/s^2 of pelvis residual, against under 1 with the foot rolling). The plan's centre of pressure sits 130 to 180 mm ahead of where the law asks for it. The capture point runs about 100 mm straight back, leaves the narrow diagonal support, and she steps again: four or five steps and a contact of 3 to 44 ms.

Fix: `toe_off_trailing_after_step`. After a step, the foot that did not land rolls onto its ball while the capture point is ahead of its front edge at all. Before any step, and for the foot that landed, the 0.20 m condition stays, so a quiet staggered stance is still held flat.

| `6a0b0a10 held-1` seed 0, before | after |
|---|---|
| ![before](memo129-assets/step_6a0b0a10-held-1_s0_side_before_129f_strip.png) | ![after](memo129-assets/step_6a0b0a10-held-1_s0_side_after_129f_strip.png) |

*Before: the catch step at 8.3 s is fine, then she staggers back through three more steps (arms out at 9.1 s) and ends square; the run fails on a 3 ms contact and on four steps. After: one step, and she has settled by about 9.1 s, in the lunge that "what is not fixed" item 2 describes.* Recordings: `memo129-assets/step_6a0b0a10-held-1_s0_side_before_129f.webp` and `..._after_129f.webp`; replay files of the same names in `sim/benchmarks/proto_replays/`.

Why the 30 degree falls went too: on those shoves the first step also lands long, and the second and third steps came from the same flat-rear-foot stance. With the rear foot rolling, the map's 30 and 330 degree columns need one step up to 0.95 of the limit.

## 4. My verification

The builder's report was complete and its numbers reproduced. My own runs, on the builder's tree with the patch (sha256 72827c17) and none of them the builder's:
- Practice step gate 48 of 48, and 48 of 48 at half the timestep. Practice stand gate 51 of 51 at both.
- Map, noise seed 0, frozen: 168 of 168, the file byte-identical to the builder's. That identity is my evidence that the builder's half-timestep map (168 of 168) was run on the same tree; I did not rerun it.
- Map, noise seed 1, frozen: 167 of 168 (166 before). The straight-ahead and 330 degree failures are gone; 30 degrees at full size now falls, where it passed on three steps before.
- A closer sweep of that corner (20 to 40 and 320 to 340 degrees, 0.95 and 1.00, three seeds): 59 of 60, the same single fall.
- Two draws that no run had touched (72827c17, 96f6c7ff, taken from the patch's hash so I could not pick them): 24 of 24 each, at both timesteps.
- The draws that failed before: af99bfd7 24 and 24 (22 and 21 before); 3f9a2c71 24 and 23 (unchanged, finding 1).
- `fy test`: 769 passed, 1 failed (the known container-only workbench test), 2 expected failures, 36 files.

## 5. Gates

All official, each on a clean tree, in this order.

| gate | run on | result | half timestep | attempt |
|---|---|---|---|---|
| M0 harness | 4a4f5e8 | passed, all five parts | no verdict changed | 5th in the log, not counted |
| M1 stand | 48cb1ba | passed, 75 of 75 | no verdict changed | 5th in the log, not counted |
| M2 step | 4cae94d | passed, 72 of 72 | no verdict changed | 2 of 5 |

On the attempt count: the harness logs a rerun after a pass as not counted (your memo 129b decision 4). I told you I would count this one, because the first pass carried a finding. By that count M2 has used 2 of its 5.

M1's numbers are where they were: least centre-of-pressure margin 17.7 mm (limit 5), quiet-stand knee bend 3.65 to 4.17 degrees (limit 5), knee torque 2.1 N m RMS.

M2's worst values over the 72 runs:

| | worst | limit | where |
|---|---|---|---|
| foot slide while planted | 5.2 mm | 10 | backward full shove |
| foot twist while planted | 1.7 deg | 5 | unseen shove 6 |
| loaded foot tipping sideways | 2.88 deg | 3 | unseen shove 4 (232 deg, 0.31 m/s), one seed |
| steps | 3 | 3 | both forward diagonals at full size |
| shortest foot contact | 0.40 s | at least 0.1 | |
| joint torque, share of the sanity ceiling | 0.98 | 1 | backward full shove; 0.98 is the controller's own cap, so read it as "at the cap" |
| speed at rest | 0.003 m/s | 0.05 | |

Two of these have no room: the sideways tip at 2.88 of 3 degrees, and the three steps on the diagonals. The eight unseen shoves of this draw were 0.22 to 0.46 m/s; the nearest to the corner that is still fragile were 31 degrees at 0.74 of the limit and 350 degrees at 0.95. So this draw did not test that corner. A later draw that lands in it can still fall: 1 of the 60 runs I made there did.

Recordings of the passing run, and what each strip shows:

![forward full shove, side](memo129-assets/step_push-000-1p00_s0_side_129f_strip.png)

*`push-000-1p00` seed 0, side. One catch step, down by 5.4 s. She is at rest by 6.2 s in a lunge, rear heel up, and holds it to the end.*

![315 degree full shove, front](memo129-assets/step_push-315-1p00_s0_front_129f_strip.png)

*`push-315-1p00` seed 0, front. Three steps (the limit) between 5.1 and 6.2 s, through a wide diagonal stance at 5.7 s; she stands square by 6.2 s.*

Files: `memo129-assets/step_push-000-1p00_s0_side_129f.webp`, `step_push-315-1p00_s0_front_129f.webp`, and replay files of the same names in `sim/benchmarks/proto_replays/`.

### E1, the shove map (report only, not a gate)

Run once on 233ba68, straight after the gate and with the controller as it is: `fy proto shovemap`, 228 runs. For each of 16 directions it searches for the largest shove she survives, to the nearest 0.025 m/s, on one noise seed.

![The largest shove survived in each direction](memo129-assets/shove_map.png)

| direction | on the spot | with stepping | step gate's limit |
|---|---|---|---|
| forward | 0.22 | 0.78 | 0.50 |
| forward diagonals (45 deg left / right) | 0.30 / 0.31 | 0.41 / 0.44 | 0.36 |
| sideways (left / right) | 0.31 / 0.33 | 0.31 / 0.33 | 0.30 |
| backward diagonals (left / right) | 0.27 / 0.33 | 0.39 / 0.39 | 0.36 |
| backward | 0.27 | 0.53 | 0.50 |

All in m/s of velocity change at the pelvis. What it shows:
1. **Forward she has room:** 0.78 against the gate's 0.50.
2. **Sideways, stepping buys nothing.** The largest sideways shove she survives is the same with a step as without one, 0.31 to 0.33 m/s, which is 4 to 9 % above the gate's 0.30. The brief's extra case, 0.50 m/s sideways, fails to both sides under both sets of rules. A person takes a side step or a cross-over step here. Her side step does not catch more than her ankles and hips already do. This matters for walking, where balance from side to side is kept by where the feet land, so it goes to the top of M3's list.
3. **Backward the margin is 6 %** (0.53 against 0.50), and on the diagonals 7 to 20 %.
4. **Left and right differ.** At 22.5 degrees off straight ahead she survives 0.48 to her left and 0.66 to her right. The model is symmetric, so this is the first-foot rule and the noise seed: the same weakness as the 30 degree corner.

Files: `sim/benchmarks/proto_shove_map.json` (every evaluation is stored), `memo129-assets/shove_map.png`.

## 6. Tolerances and parameters

- `toe_off_trailing_after_step`: a switch, no number. `toe_off_xi_ahead_m` (0.20 m) is unchanged and still applies before a step and to the landed foot.
- Pass 14's test targets, fixed by me before the pass: the two named shoves pass every gate rule with at most two steps at the frozen timestep (measured: one step each).
- The contact rule's 1 N and 20 ms stand (section 1).
- Nothing else changed.

## 7. Mistakes

- **Mine: memo 129e's diagnosis.** I wrote that the main cause of the unseen failures was the choice of the first foot and that it needed a step planner, and I recommended going on to walking on that basis. The first-foot choice is real, but most of those failures came from what happened after the first step. I accepted pass 12's reading of one shove (af99bfd7 held-2) as the cause of a class. The map would have shown it; I built the map one pass too late.
- **Mine: "about 28 degrees".** I gave you the median over all lift-offs as if it were the number for the recording you were watching (24). Memo 129d has the same sentence.
- **Mine: "a real defect in the controller"** for the 2 ms re-touch, written in memo 129e without a measurement. It is the shove ending.
- **Mine: pass 13's brief** carried the same wrong 28 degree baseline for one of its targets.
- **Mine: the card.** I left a decision card open for four and a half hours on a premise I was at that moment working to overturn. It would have been better posted after the map.
- **Builder's, pass 14:** none found. It reported that no run squares up after a forward catch, so that code path is untested by any shove today.

## 8. What is next

M3, walking at 0.5 m/s. The plan in one paragraph: a step planner that lays out the next few footsteps from the speed command and re-plans them every control step; the heel-roll push-off that was built in session 2 and that you chose to keep for walking; and the scorecard against the human numbers of memos 128 and 131 from the first walk on. Its first test is a standing start, so the first-foot choice is in scope from day one. After M3: experiments E2 and E3, then Checkpoint B and stop. Lowering the rear heel in a held lunge, and bringing the feet together after a catch, go into M3's posture work.

The standing-knee run for your main PC (memo 134) is independent of all of this and still open.
