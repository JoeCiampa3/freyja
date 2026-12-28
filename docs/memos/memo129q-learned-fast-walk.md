# Memo 129q: She learned to walk fast on imperfect bodies

`STATE: base 6449ec715865 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5177/5267 | dirty yes`

The two failing tests are the known font tests of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** The fast walk at 1.4 m/s was the one thing most imperfect bodies could not do. Now 74 of the 100 bodies stay up instead of 18, and 68 of 100 bodies she has never met instead of 13. She walks at the same speed as before, and no body that stayed up before falls now.
- **What she learned.** As each foot lifts, she looks at how she is doing: is she ahead of her feet, drifting sideways, sinking, late? Then she changes that one step a little: where the foot lands (up to 6 cm ahead, 3 cm out) and how long it swings (up to 10 %). The rule for it has 27 numbers. They come from 88 practice walks on bodies with random errors.
- **This is smaller than the network you approved.** The plan was a network that corrects the torque of every joint. A first check showed it would not have got far: told almost everything about her true body, the old controller still kept only 11 of 20 bodies up. What was missing was a better reaction from step to step. So nothing was installed in the project, and PyTorch is not needed.
- **The numbers that matter**, bodies that stay up at 1.4 m/s with all errors at once, after measuring herself:

| | with what she learned | controller before |
|---|---|---|
| the 100 bodies of memo 129o | 74 of 100 | 18 of 100 |
| 100 new bodies | 68 of 100 | 13 of 100 |
| bodies of memo 129o that do everything: slow and fast walk, circle, four shoves | 61 of 100 | 15 of 100 |
| 50 new bodies, errors 30 % larger | 17 of 50 | 4 of 50 |
| mean speed of the bodies that stay up | 1.32 m/s | 1.32 m/s |
| a perfect body, 0.7 to 1.4 m/s | 28 of 28 pass every gate rule | |
| gates, both timesteps | all seven passed | all seven passed |

- **Decisions for you.**
  1. **Keep what she learned switched on?** I recommend yes. No body got worse in any test, everything slower than 1.2 m/s is exactly as before, and one line per scenario turns it off.
  2. **Should the hip motors get more than 138 N m forward-back for the fast walk?** With 200 N m, 7 of 24 bodies that still fall would stay up, and 1 of 24 bodies that stay up now would fall. That makes about 78 of 100 instead of 74, so it is a small gain. I changed nothing. I recommend keeping 138 as the walking load for now and measuring the hips better first, because that costs no motor size.
  3. **What comes next?** I recommend two steps. First teach the controller the arm's limits: when she stops from 1.4 m/s, her arms swing at 305 degrees per second, above your 222 (section 4). Then measure the forward hip motors better while she stands, because that is what most of the remaining falls have in common. Neither needs learning.
- **What would change the picture.** All of this is simulation. The errors are the ranges you approved, not measured ones. If real motors are wrong in another way, for example weaker when hot, she has to practise that too.

![Bodies that stay up](memo129-assets/learned_bodies_129q.png)

![Before and after](memo129-assets/learned_walk_129q.webp)

*Body 7 at 1.4 m/s, 12 to 17 seconds into the walk. Left the controller before, right with what she learned.*

## 1. Why she fell

- **She learned too much from single steps.** After each landing she corrected her idea of where the next one should go by about a third of the miss. On a floor with bumps most of a miss is chance, so she chased noise. She now takes a tenth at speed, and a third again while she slows down.
- **She got ahead of her feet and could not catch up.** Over 3 to 6 steps her body ran ahead, and then a foot landed 40 to 120 ms too late.
- **Her hips have no reserve at 1.4 m/s.** The forward-back hip torque is at its limit of 138 N m at some moment of every step. That limit is what people use at this speed. With 200 N m instead, 7 of the 24 measured bodies that still fall stay up (18, 19, 35, 47, 59, 64 and 97). Of 24 bodies that stay up at 138 (the first ones, 2 to 29), 23 also stay up at 200 and body 29 falls. Scaled to all 100 bodies that is about 78, an estimate. The learned numbers were not made again for the stronger hips.

## 2. What she learned

- **What she looks at (9 numbers):** how far her balance point is off, ahead and sideways; her speed error; her sideways drift; how late the last foot landed; how far off its spot she expects to be; the height of her hips; her sideways lean and how fast it changes.
- **What she does.** The two strongest rules can be read directly. When she is 3 cm ahead of where she should be, she makes the swing about 4 % shorter, so the foot is there sooner. When she drifts 3 cm outward, the foot lands about 1.2 cm further out.
- **How she practised.** 88 walks on bodies 1000 to 1087, with a small random change added to every step. From that comes a simple model of how one step leads to the next, and from the model the best linear answer. It is used at half strength: at full strength the changes ran into their limits and she fell.
- **It works only from 1.2 m/s on**, not in the first two steps and not in the last one. Slower walks, standing, turning and carrying are exactly as before.
- **How much each part gives**, on 20 practice bodies she was not trained on (perfect motors and tilt sensor): 11 stayed up before, 13 with the smaller corrections alone, 19 with the learned part as well.

## 3. What still makes her fall

Of the first 100 bodies 26 still fall:

- **A forward hip motor she is more than 3.6 % wrong about:** 11 of 25 such bodies stay up, against 63 of the other 75. Measuring the hips better is the next gain.
- **Bumps over 8 mm:** 13 of 25 stay up, against 61 of 75.
- Bodies 54 and 79 step before they can measure themselves, as in memo 129o.

## 4. Finding: stopping from 1.4 m/s swings her arms harder than you want to build them

While she walks steadily the shoulder's forward swing peaks at about 110 degrees per second. In the last second of the stop both arms swing at 305, above the 222 you chose for an empty hand. On the axes of adr-0025 D2 the pitch motor would turn at 425, above the 388 of the slow-down rule (memo 161). The torques peak in the same moment (memo 129m): 32 N m in the shoulder's forward swing against a design value of 18.3 (memo 129p), and 12.7 in the elbow, its limit in the simulation, against 8.5. All of this was the same before this work (311 degrees per second, 34 and 12.7 N m). The controller does not know the arm's design limits yet.

## 5. The tests

- **On new bodies she falls less than half as often:** 32 falls of 100 instead of 87. The plan asked for at most half.
- **With every error range 30 % wider she still falls less often than before:** 33 of 50 instead of 46. The plan asked for fewer. These bodies are out of reach for most of the fast walk, so do not read 17 of 50 as good.
- **The bodies measure themselves exactly as before.** For all 100 bodies every number of the standing routine is the same with both controllers. So I ran it once for the new bodies and used it for both.
- **The slower tasks of the 100 bodies are untouched:** 88 walk at 0.5 m/s, 82 walk the circle and 98 take all four shoves. All 300 results are the same as before in every number.
- **All gates were run again at both timesteps.** All seven pass, with the unseen cases, and the half timestep changed no verdict. The listed cases of standing, catch steps, the 0.5 m/s walk, turning and carrying give the same numbers as before, digit for digit. Only the 1.4 m/s walk changed.
- **The other reports were made again too.** The shove map and the 306 experiment runs are the same as before in every number. With a rigid lower back she still passes 3 of 3 fast walks (1.34 m/s). The fast walk's scorecard has 5 knee rows outside the human range, 6 before, and none is further out except the knee bend as the foot leaves the ground (1.2 degrees outside, 0.5 before).
- **The joint loads of the fast walk hardly change** in the gate, on a perfect body. No joint's peak torque goes up by more than 5 %. The lower back's forward-back peak goes from 94 to 84 N m, and the toes' top speed from 18.6 to 15.2 rad/s. The right hip's sideways power peak rises from 76 to 99 W.

## 6. My mistakes and choices

- **The first version was partly slower, not better.** It kept 20 of 20 practice bodies up, but walked 1.29 m/s when asked for 1.4, under the gate's 1.33. One of two calmer corrections caused it. I dropped that one.
- **Four training runs, not three.** Two used my trial scripts and two the project's tool. The plan was to stop after three if they did not beat Part A. They did beat it, and the fourth was only for the corrected setting.
- **I called the practice bodies' errors "what self-measuring leaves".** That was too kind: it leaves the hips 2 to 6 % wrong. That is why 19 of 20 in practice became 74 of 100 in the test.
- Values I chose, by trial on practice bodies only: half strength, the limits of the changes, and the tenth in section 1.

## 7. What was built

- `sim/controllers/wbc_learn.py`: the rule. `sim/scenarios/proto/learned.yaml`: its numbers, a generated file. The six gate scenarios take it over with one line, `params.param_file`. Without that line she is the controller of memo 129p.
- `fy proto learn` practises and fits (about 35 minutes), and `fy proto learn --fit` makes the numbers again from the stored steps in `sim/benchmarks/proto_learned.json`. A test checks that they match.
- `CONVENTIONS.md` has a row for the two generated files.
