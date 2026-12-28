# Memo 129r: She keeps to the arm's design limits, and measures her hips better

`STATE: base 73f367b6b756 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5207/5297 | dirty yes`

The two failing tests are the known font tests of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** The controller now knows what the arms are designed for: 222 degrees per second with an empty hand, 180 with 1 kg, the shoulder motors' own speed and torque limits, and 8.5 N m in the elbow. All gates pass with these limits, at every step.
- **She never needed the fast arms.** Before, the hardest backward shove was only survived with arms at 786 degrees per second. The reason was a foot that landed 1 to 2 cm too narrow. With that fixed she survives it with arms at 220.
- **She now measures her forward hips well.** The worse of her two forward hips used to come out 2.3 % wrong in the middle body and up to 10 % in the worst. Now it is 0.7 % and 3 %. That is why 82 of 100 bodies now stay up at 1.4 m/s instead of 74, and on 100 bodies she had never met 82 instead of 68.
- **The numbers that matter:**

| | now | memo 129q |
|---|---|---|
| the 100 known bodies that stay up at 1.4 m/s, all errors at once | 82 of 100 | 74 of 100 |
| 100 new bodies | 82 of 100 | 68 of 100 |
| 50 new bodies with errors 30 % larger | 18 of 50 | 17 of 50 |
| known bodies that manage every task: both walks, circle, four shoves | 69 of 100 | 61 of 100 |
| mean speed of the bodies that stay up | 1.33 m/s | 1.33 m/s |
| worse forward hip, middle body: known / new bodies | 0.7 % / 0.8 % wrong | 2.3 % / 2.6 % |
| bodies that fall while they measure themselves: known / new | 0 / 4 | 6 / 9 |
| fastest arm in any gate, perfect body (limit 222) | 220 °/s | 786 °/s |
| known bodies up at 1.4 m/s with forward hips at 110 instead of 138 N m | 72 of 100 | not tried |
| largest elbow torque allowed | 8.5 N m | 13 N m |
| gates | all seven passed, at both timesteps | all seven passed |

- **Decisions for you.**
  1. **Merge this?** I recommend yes. The arms now obey the limits you chose, and nothing got worse as a whole.
  2. **How strong must the forward hips be?** I recommend 138 N m for walking, which comes back in every step, and 180 N m for a few tenths of a second when she catches herself (all 16 shoves are caught with that). If that does not fit, 110 N m in walking is the first thing to give up: a perfect body still walks at 1.4 m/s, but 10 more of 100 imperfect bodies fall. It is in `docs/levers.md` as an open lever, not pulled.
  3. **What next?** I recommend measuring the tilt better, because that is what makes imperfect bodies fall in the slow walk now. The way to do it is known (section 5) and needs about a day, mostly for running the 100 bodies again.
- **What would change the picture.** All of this is simulation, with the error ranges you approved. The weaker hips were tried by cutting the torque only, so the motor's speed limit and heat are not in it. The shoves were tried on a perfect body only.

![The hardest backward shove, before and after](memo129-assets/arm_limits_shove_129r.webp)

*A shove of 0.5 m/s from the front, the gate's limit. Left before, with arms at up to 786 degrees per second. Right now, at 220.*

![Bodies that stay up at 1.4 m/s, and how well the hips are measured](memo129-assets/limits_129r.png)

## 1. The arm limits

- **What is limited.** The upper arm's speed against the trunk and the elbow's speed (222 empty, 180 with 1 kg, in between by the weight she feels in the hand); each shoulder motor's speed (1.75 times that, record 0025); each shoulder motor's torque (13.1, 16.7 and 7.9 N m for pitch, roll and yaw); the elbow's torque (8.5 N m).
- **Where it is checked.** On the motor axes you chose, not on the simulation's own shoulder joints, at every step of 2 ms, in every gate that has her stand, step, walk, turn or carry. The gate allows 100 % of each limit and she aims at 98 %.
- **What happens when it cannot be kept.** If no answer keeps every limit, she drops the speed limits for that one step of 2 ms and it is counted. In the hardest shove it never happened (two runs checked).
- **On imperfect bodies she still goes a little over.** 75 of the 164 bodies that stay up exceed 222 degrees per second at some moment, usually while stopping from the fast walk. I measured by how much on bodies 0 to 11: ten stay up, and six of them keep the limit. Three go over by 0.2, 3 and 11 %. Body 10 moves one elbow at 330 degrees per second, 49 % over, for 0.05 seconds. She does not know exactly how strong her arm motors are or how much her arms weigh, so she cannot hold the limit exactly. On the real robot the motor drivers have to enforce it.
- `fy proto arms`, which measures what a movement needs, still runs without the limits, because the limits came out of it.

## 2. The hardest backward shove

Her first catch step crosses the feet, and the second has to land beside the first. The rule that keeps the second foot from landing on the first one pushed it to a corner of its allowed area, 1 to 2 cm closer to the standing foot than she had planned. She then tipped over that foot and saved herself with her arms. The rule may now move the foot along or outward, never inward.

## 3. Measuring the hips

She stands, crouches, leans and bows for about 33 seconds and compares what she asks of each motor with what the floor and her weight say it gave. Before, the worse forward hip of each body came out 2.3 % wrong in the middle one of the 100 known bodies and up to 9.6 % in the worst. Now it is 0.7 % and 3.2 %. (Memo 129o's 1.6 % counted every hip, not the worse one.) Bodies 54 and 79 are left out here: they still step before they can measure themselves. Five things were in the way:

- **Standing hardly loads a forward hip** (5 N m, against 138 in the fast walk). She now also bows by 10 degrees, which asks about 17.
- **A leg sensor that is 0.1 degree off looked like a hip that is 2 % weak.** Everything unknown is now solved for together instead of one after the other.
- **A straight knee rests on its end stop.** The stop carries a little torque that no motor gives, 0.7 N m, and that looked like a hip that is 11 % weak. A real knee has a stop too, so the real robot needs this as well.
- **In the bow her weight crept 3 to 7 cm forward** until she had to step, and then nothing was measured. She now bows more slowly, with her weight 2 cm further back, and corrects the creep.
- **A foot that settles off a bump gives a wrong reading**, up to 146 N off. Those readings are left out.

Hip twist still cannot be felt while standing (12 % off, as before).

**What still makes her fall at 1.4 m/s.** It is no longer mainly the hips. Of the 200 bodies, 36 fall:

- **Bumps:** with bumps under 3 mm 46 of 50 stay up, over 8 mm only 33 of 50.
- **The hips, less than before:** of the quarter with the best measured hips 43 of 50 stay up, of the worst quarter 36 of 50.
- **Eight bodies stayed up before and fall now** (21, 25, 29, 80 and 142, 161, 166, 181); 30 fell before and stay up now. Without the arm limits three of the eight (25, 29, 142) stay up again, so the limits explain three. The other five fall without the limits too, so for them it is the new measuring; I did not look further.
- **Larger errors still beat her.** With every error 30 % larger, 18 of 50 new bodies stay up, 17 before. Better hips do not help there.

## 4. How weak may the forward hips be?

You said that even 138 N m does not fit the envelope, so I cut the forward hips' torque and let her walk at 1.4 m/s. Nothing else was changed, and she is told the lower limit.

| forward hip limit | perfect body, 4 runs each |
|---|---|
| 138 N m (today) | all walk |
| 124, 110, 97, 83 N m | all walk, at 1.35 to 1.37 m/s |
| 70, 55 N m | falls in both runs made |

At 83 N m the other joints hardly work harder: the hip's mean load goes from 52 to 47 N m (root mean square), knee and ankle stay at the limits they already have, and the lower back stays at 81 N m.

**With imperfect bodies weaker hips do cost something.** I ran the same 100 known bodies, all errors at once, with 110 N m: 72 stay up, 82 with 138. Twelve fall that stayed up before, two the other way round, so this is hardly chance (p = 0.013). My reading, not tested: a body with a weak hip motor, a tilt error and bumps at once needs some reserve. Below 110 I ran only the perfect body.

**Catching herself needs more, but only for a moment.** 138 N m is the limit while she walks. When she is shoved the controller may use up to 271 N m, and it does: in the hardest backward shove she is above 138 for 0.3 seconds in all, in the hardest forward shove for 0.1. So I capped the hips there too and ran the gate's 16 listed shoves:

| forward hip limit in the shoves | caught |
|---|---|
| 138, 110, 97 and 83 N m | 15 of 16 each; the hardest forward shove brings her down |
| that forward shove alone, 3 runs each: 160 N m | 1 of 3 |
| 180, 200 and 230 N m | 3 of 3 each |
| all 16 shoves at 180 N m | 16 of 16 |

With 110 N m one more shove breaks a rule without a fall (arm speed in the hardest backward shove). With 138 the lower back has to give 255 N m in that shove instead of 211; with 180 it gives 178.

## 5. The tests

- **The 100 known bodies, task by task**, now and before: fast walk 82 and 74, slow walk 87 and 88, circle 83 and 82, all four shoves 98 and 98. Shove by shove it is 98, 98, 100 and 99, and before 98, 98, 99 and 99. So the slower walks did not gain from the better hips.
- **What decides the slow walks is the tilt.** I took four bodies that now fall in the slow walk (0, 12, 22, 24) and told her their true tilt: three of them walk. True hip twist changes nothing (two bodies tried), and the arm limits are not the reason (bodies 0 and 12). Her tilt error is about as large as before, 0.12 degrees in the middle body.
- **The new tilt measurement has a small sideways bias**, 0.03 degrees on the known bodies and 0.06 on the new ones. It may be why the circles now differ by side: 37 of 50 to the left (41 before) and 46 of 50 to the right (41 before).
- **There is a way to measure the tilt better.** She takes both soles as exactly level, but on a bump a sole tips by up to 0.8 degrees. Giving such a sole less weight cuts the sideways tilt error from 0.15 to 0.12 degrees on 13 recorded bodies. It is not built in, because all body runs would have to be made again.
- **All six gates that judge the arm limits pass**, with their unseen cases, at both timesteps, and the half timestep changed no verdict. The largest use of a limit is 99 % (arm speed and pitch torque, in the hardest backward shove). In the fast walk it is 92 % of the speed and 98 % of the pitch torque.
- **The report-only experiments gave the same verdicts as in memo 129m** (306 runs). With 10 % more trunk mass, or sensors 4 ms late, every case passes. Without torque sideways at the ankles she stands but cannot walk (0 of 3). On a floor with friction 0.6 the slow walk scuffs a foot in 1 of 3 runs, and all shoves pass.
- **The shove map hardly moved** (228 runs): the largest shove she survives changes by at most 0.02 m/s in any direction, less than the map's resolution. Straight ahead it is still 0.56 m/s.
- **The controller got slower.** Side by side on the same machine, the fast walk takes 37 % more computing time than before and a catch step 17 % more. On the real robot it has to answer within 2 ms and it is several times over that, so making it fast is work that still has to be done.
- **With a rigid lower back** she still passes 3 of 3 fast walks (1.34 m/s, 1.35 with it free).

## 6. My mistakes and choices

- **I first blamed the wrong things for the bad hips.** I thought a foot tipped on a bump was the cause and wrote a correction for it. It changed nothing, so I took it out.
- **One pose made bodies fall while they measured themselves.** That was a bow in a deep crouch. It told her almost nothing (0.2 points at most), so it is gone. I found this on body 2, after the official run had started, and started the run again.
- **I overwrote the new result of the standing gate** while sorting files, so I ran that gate again. It passed both times.
- **138 N m is not the whole hip load.** In earlier reports I named 138 N m as what her forward hips give at most. That holds for walking. The 271 N m of a catch step stood only in memo 129m's load table, and I should have said it next to the 138.
- **Two of the tracked 100 bodies, 2 and 18, helped me find faults in the measuring routine.** The 100 new bodies did not, so their number is the clean one.
- Values I chose, each with one value tried: she aims at 98 % of the arm limits, may close in on a speed limit within 0.02 s, and brakes an arm at up to 200 rad/s². In the routine: readings more than 3 N off her weight are left out, and the creep is corrected at a rate of 2 per second.

## 7. What was built

- `sim/controllers/wbc_arms.py`: the limits as rows of the controller's own optimisation. `sim/scenarios/proto/arm_limits.yaml`: their values. `gates.yaml` has the same values under `common.arm_limits`, and a test holds both to the records.
- `sim/scripts/protoselfmeasure.py`: the new routine and calculation.
- `CONVENTIONS.md` has one new sentence, on what the gates file judges.
