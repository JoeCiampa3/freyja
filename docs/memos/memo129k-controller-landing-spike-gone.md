# Memo 129k: The landing torque spike is gone; her leg torques now stay inside what people's walking needs

STATE: base f7100f700f19 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4909/4997 | dirty yes (this memo)

## Decision summary

- **What this means for Freyja.** At 1.4 m/s her hip torque used to spike to 224 N m just after each landing. It now peaks at 138 N m, the most that people's walking needs on her body, at the same speed and with the same steps. Knee and ankle are inside people's range too. The gates at 1.4 and 0.5 m/s, catch steps and standing were rerun officially on this controller and all pass, at both timesteps.
- **How it was done.** Not by landing on the heel, which I tried first and which did not help. While she walks, the controller is now told that each leg joint may give at most what people's walking needs at that speed. It finds another way to do the same step.
- **The numbers that matter** (official runs; torque peaks from the published walk):

| | now | before (memo 129j) | people, on her body |
|---|---|---|---|
| speed at a command of 1.4 m/s | 1.353 / 1.352 / 1.353 m/s | 1.348 / 1.345 / 1.349 | gate 1.33 to 1.47 |
| hip swing torque, peak (hip_fe) | **138 N m** | 224 | 138 at most; 95 % of strides under 74 |
| knee torque, peak | 158 N m | 167 | 159 at most; 95 % of strides under 106 |
| ankle push torque, peak | 181 N m | 208 | 182 at most; 95 % of strides under 142 |
| hip swing torque, RMS | 63 N m | 65 | not tracked |
| lowest limits she still walks with, 1.4 m/s | hip 97, knee 111, ankle 127 N m | not measured | |

- **Read the peaks as a choice.** They now equal the limits I set, so 138 N m is not a measurement of what she needs. The last row is the measurement: with every leg limit 30 % lower she walked three times out of three without a fall, and with 40 % lower two of three walks fell. **At 1.4 m/s in this simulator her need is somewhere between 60 and 70 % of the limits.** At 0.5 m/s it is the same: 30 % lower walks, 40 % lower falls.
- **What is not right yet.** The hip sits on its limit after every landing, where people reach such a peak only in their hardest strides. She still lands flat, on a knee more bent than people's, and it gives 5 degrees more than theirs. The RMS torque, which heats a motor, hardly changed.
- **Decisions for you.**
  1. **Merge PR 179** after your review. I recommend yes: no model file, gate limit, check or dependency changes.
  2. **Use of these numbers for sizing.** I recommend not yet. The peaks and margins are fit to compare with your sizing numbers, but turning and carrying a load (M5, M6) come first, because they may ask more of the hip than straight walking does.
- **What would change the picture.** If turning or carrying needs more than these limits, the limits go up and the sizing case goes with them. In practice runs at 0.5 m/s with code that is not in this pull request, she turned and carried 1 kg in each hand inside the same leg limits. The official runs come next.

![Leg torque over one stride, before and now](memo129-assets/hip_landing_129k.png)

*Right leg, one stride at 1.4 m/s, the same published walk before (memo 129j) and now. Dashed: the most that people's walking needs on her body.*

![Scorecard at 1.4 m/s](memo129-assets/scorecard_walk-1p4.png)

*Recordings: `memo129-assets/walk-1p4_walk-1p4_s0_side_129k.webp`, `..._front_129k.webp` and `walk-0p5_walk-0p5_s0_side_129k.webp`.*

## 1. Official results

All from clean trees at commit 6f8871f8, with a fresh unseen draw. All are reruns after a pass, logged and not counted as attempts.

| milestone | result | against memo 129j |
|---|---|---|
| M4 walk 1.4 m/s | passed, 6 of 6; unseen walk 0.776 / 0.777 / 0.774 m/s for a command of 0.826 (within 10 %) | speed up 0.4 % |
| M3 walk 0.5 m/s | passed, 6 of 6: 0.503 m/s; unseen walk 0.499 m/s for 0.491 | the same speed |
| M2 catch steps | passed, 72 of 72 shoves | the published shoves end the same to the last digit I print |
| M1 standing shoves | passed, 75 of 75 runs | the same |
| M0 the test rig | passed | the same |

Repeated at half the timestep, no verdict changed in any of the five gates.

Practice walks before that: 12 of 12 seeds at 1.4 m/s pass every rule. At half the timestep 7 of 8 pass and none falls; seed 4 touches the floor with its leaving toe for 2.75 ms. **The old controller passed 8 of 8 there, so this one is slightly less clean.**

## 2. What did not work: the heel first

I had recommended a heel-first landing. I tried it, and the spike stayed. The spike came from the controller, not from the foot: about 45 ms after a landing it asked the hip for 200 N m and more because nothing told it that this was expensive.

## 3. What the limits cost, and what I changed for it

With the limits alone, one walk in twelve sped up step by step and fell. The old controller never did. Three seeds, which is what the gate runs, would not have shown it.

1. **The rear foot pushes less when she is too fast.** With 2 to 6 % too much speed, its largest load falls to 0.9 of body weight. Correcting the landing spot instead only traded one fall for another.
2. **The arms are held more firmly in a fast walk.** The arms took over what the hip could no longer give and swung wider with every step. At 0.5 m/s the firmer hold bent her landing knee to 17 degrees, outside the 5 to 15 you asked for, so it fades in with speed.
3. **The leaving toe.** Its tip is held on the floor until it lets go, and in the slowing steps before a stop it straightens in 0.035 s instead of about 0.07. Before, it hung on the floor at 30 to 34 N, right at the 31.9 N that counts as contact.
4. **The solver continues** when it runs out of iterations under the limits, up to three times.

## 4. How low the limits can go

Every leg limit was lowered by the same share, on this controller, with nothing retuned.

| limits | 1.4 m/s, three seeds | 0.5 m/s, two seeds |
|---|---|---|
| 100 % (hip 138 / 62 N m) | all pass (12 seeds) | all pass |
| 90 % | all pass | not run |
| 80 % | no falls; one toe touch of 2.5 ms | all pass |
| 70 % (hip 97 / 43) | no falls; one toe touch of 0.25 ms | all pass |
| 60 % (hip 83 / 37) | **2 of 3 fall** | **2 of 2 fall** |

These are few walks, straight ahead on a flat floor and unloaded. They are a first look, not a sizing basis.

## 5. The brief's extra experiments

| change | walk at 0.5 m/s now | in memo 129j |
|---|---|---|
| 4 ms delay, not told | passes 3 of 3, 0.507 m/s | passed 3 of 3 |
| 4 ms delay, told | passes 3 of 3, 0.505 m/s | passed 3 of 3 |
| 10 % heavier thorax | passes 3 of 3, 0.502 m/s | passed 3 of 3 |
| friction 0.6 | walks all 3; **one breaks the scuff rule** with a floor touch of 0.5 ms | the same |
| ankle roll off | falls 3 of 3, at 4.4 to 6.4 s | fell 3 of 3 |

All 48 standing shoves pass in each of the five.

**Rigid lower back (experiment E4), 1.4 m/s.** With the lumbosacral joint held rigid she now passes 3 of 3 walks (1 of 3 in memo 129j), at 1.339 m/s against 1.353 with the joint free. The leg peaks stay at their limits either way; the sideways hip peak rises from 78 to 89 N m and the elbows' from 9 to 13, because the arms and hips take over what the lower back did. With the joint free it peaks at 81 N m in bending (RMS 30), 34 sideways and 10 in twist.

**Shove map.** 228 runs. Every limit is the same as in memo 129j, for shoves in 16 directions: the leg limits work only while she walks, so standing and catch steps are untouched.

## 6. Values I chose, and why

All are in the four scenario files, the same in each, with a reason beside them.

- The limits are people's largest strides from `sim/benchmarks/gait_extract.json`, rounded down to a whole N m, at 0.5 and at 1.4 m/s. Between the two speeds they grow with the walk's other fast settings. They apply only while she walks: standing and catch steps keep the full actuator torque.
- **By trial:** the rear foot's 0.9 of body weight and its 2 to 6 %, the arm hold (0.15 against 0.05), the 0.035 s for a toe bent less than 8 degrees. 0.035 s in every step made the steady steps' toe touch again, and 0.028 s much more so.

## 7. My mistakes, and what is weaker than it looks

- **I made one fault worse before I fixed it.** My first quicker toe-off ended before the foot could follow, and 6 of 12 walks then touched the floor. I had tested it on the two failing walks only.
- The speed is 1.7 % above the gate's lower limit. That is still thin.
- The toe's margin is still thin: it leaves at up to 31 N against a line of 31.9 N.
- The first commit of this work (6f8871f8) was pushed before the repo's full test pass, because you asked for everything to be saved at once. The full pass ran right after, on the same code: 1070 passed and 2 failed (the known font failures of this cloud machine) in the 47 files it ran, 3891 tests in 213 files reused.
