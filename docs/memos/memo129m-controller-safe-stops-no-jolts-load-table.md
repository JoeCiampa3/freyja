# Memo 129m: Safe stops out of tight turns, no torque jolts, a better catch step, and a load table for sizing

`STATE: base 095fa72751fe | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4969/5057 | dirty yes`

The two failing tests are the known font test of the workbench's top bar in the cloud.

## Decision summary

- **What this means for Freyja.** Both weak points of memo 129l are fixed. She used to fall when she stopped out of a tight circle, or out of a circle while carrying. Now she stops cleanly in all 12 runs of that kind. The short torque jolts that made the arm and spine numbers useless while turning are gone. So there is now a first table of joint loads from her own movements, for you and the actuator work to read.
- **One thing caused each problem.** The falls: near the end of each step in a curve, her body rolls inward for a moment, and she mistook that for falling inward. She put the foot too close in, then corrected too far, and that grew from step to step. The jolts: the planned height of the moving foot had a corner in it, and following the corner took a kick through the whole body.
- **The numbers that matter** (official runs):

| | before (memo 129l) | now | reference |
|---|---|---|---|
| hard stops out of turns (practice, section 7) | falls in 5 of 6 on the two worst circles | 12 of 12 clean, those two included | no fall |
| shoulder swing torque while turning, peak | 33.9 N m | 10.4 N m | 12.6 walking straight at 0.5 m/s |
| lower back twist torque while turning, peak | 33.3 N m | 6.4 N m | 4.7 walking straight at 0.5 m/s |
| elbow torque while turning, peak | 12.7 N m (its limit) | 4.1 N m | 5.2 walking straight at 0.5 m/s |
| catch step runs that pass | 72 of 72, but falls on a shove not drawn then | 72 of 72, and that shove too | 72 of 72 |
| 48 hard shoves close to that one (practice) | 3 falls | no fall | none |

- **Two official passes failed a gate, and I fixed the cause each time.** The gates draw new cases from every commit, and two draws found weak spots that the controller of memo 129l has too. First, 1 catch step in 72 fell (section 3). Later, in an unseen walk at 1.24 m/s, neither foot carried a fifth of her weight for 2 thousandths of a second while she was stopping, which counts as flight (section 4). All seven gates pass now, also at half the timestep.
- **One step back, outside the gates.** For a shove straight forward her largest safe one now reads 0.56 m/s, where the last map said 0.78. The gate asks for 0.50. The old number was too good: the old controller also fell at 0.60 and 0.65. Diagonally forward she now takes more (section 7).
- **How to use the load table.** Section 6 has it for every joint and task. A number marked * is the limit I gave the controller, so it says "this much was enough", not "this much is needed". That covers most of the leg peaks. The arms and the lower back reach a limit only in catch steps, and the elbow also in the stop from 1.4 m/s. Everywhere else they are real loads for the first time.
- **Decisions for you.**
  1. **Merge this pull request** after your review. I recommend yes. It changes no model file, gate limit or dependency. The only change to the gates file is the contact rule you approved.
  2. **Which leg numbers to size from.** I recommend that you do not switch the leg sizing to this table yet. The leg rows marked * are limits I set, and at 1.4 m/s she still walks less smoothly than a person. The arms and lower back can be compared with today's numbers now.
  3. **The learning stage.** The detailed plan is written: [First learning stage for the controller](https://claude.ai/artifact/HpdveqTapyubRE3dtmZSxq). I recommend a yes to its Part A, which needs no learning and no new dependency. Nothing starts before your answer.
- **What would change the picture.** Everything here is on a flat floor, with perfect sensors and motors. A tighter turn than 0.7 m radius at 0.5 m/s is still not clean (section 7), and turning at 1.4 m/s is untested.

![Footprints and torque, before and after](memo129-assets/turn_stop_129m.png)

*Left and middle: footprints and the path of her hips on a circle of 0.7 m radius, from above. Right: the torque in one shoulder on the 1 m circle of the gate.*

![The tight circle, before and after](memo129-assets/turn_circle-tight-0p7m_s3_front_before-after.webp)

## 1. Why she fell, and the fix

- The controller steers by the capture point, the spot she has to step to in order to come to rest. It is worked out from where her centre of mass is and how fast it moves.
- In a curve, the trunk and the swinging leg roll inward at the end of every step. That roll moves the measured spot 12 to 19 mm sideways for a moment, and then gives it back.
- The landing followed the measured spot. The outer foot landed at the narrowest width she is allowed (0.11 m) on every step. A centimetre lost there grows about twelvefold by the next landing, so the next step came out 6 to 12 cm too wide. While she walks a steady circle this stays bounded. While she slows down it grows, and she falls.
- **Now the landing counts the sideways roll as something that comes back** (`walk_turn_spin_share` 1.0, so all of it). It acts only on a curve.
- Two smaller changes: in a turn she may press 27 mm instead of 15 mm to the side under the foot, and her last steps already face the way she will stand. Without the second one, the left foot stood twisted by 11 degrees and brushed the other leg as it lifted.

What I tried and dropped: a wider stance in curves (0.20 to 0.24 m), closing the feet only once she is calm, leaning against the pull of the curve, and a stronger pull back to the path. Each helped some cases and broke others, which is how I knew they were not the cause.

## 2. Where the jolts came from

- The moving foot's height is planned for its lowest point. As the foot tips from toe-down to heel-down, that lowest point jumps from the toe to the heel, and the planned height had a corner there. The plan asked for 65 to 71 m/s² for one control step (2 ms).
- To follow it, the whole-body solver kicked with every joint that had torque to spare, mostly the arms and the spine twist.
- **Now the corner is rounded** over 2 degrees of foot angle on each side. The height at a level foot is unchanged.

| peak on the same run, N m | before | now |
|---|---|---|
| shoulder swing, circle | 33.7 | 10.2 |
| elbow, circle | 12.7 (its limit) | 3.8 |
| lower back twist, circle | 32.9 | 4.2 |
| lower back sideways, circle | 28.2 | 14.2 |
| lower back bending, walking with both weights | 73 to 82 | 45 |
| elbow, walking with both weights | 12.7 (its limit) | 8.5 |

At 1.4 m/s the elbow still touches its limit of 12.7 N m and the shoulder still peaks at 34. Those are not this corner, and they are real: they come in the last half second of the stop, last 20 to 30 ms, and are her arms swinging to catch the last of her speed. While she walks steadily at 1.4 m/s the elbow needs 6.5 and the shoulder 17.5 N m at most (one seed).

## 3. The catch step that fell

- The shove: 0.39 m/s, forward and to the right (327 degrees), 96 % of the strongest shove she has to take in that direction. She fell in one of its three runs, 2.4 s after the shove. The gate's other 71 runs passed.
- Her right foot carried her, so she stepped with the left one, across her front. A rule kept her feet at least 0.15 m apart sideways, so the foot landed 4 cm too far to the left of where she was falling. She came to rest at the very edge of what her two feet can hold, drifted over it, and lifted a foot that still carried 60 % of her weight.
- **Now that least width falls evenly to 0.11 m the further ahead the foot lands**, the same as in her walk. Her soles keep the 2 cm gap wherever they are side by side. Steps back and to the side are as before.
- On 48 shoves close to that one (within 2.3 degrees and 2 % of strength): **3 falls with the old rule, none with the new one.**

What I tried and dropped: letting her press closer to the edge of her soles (1 fall in 16 with it and without it), a longer first step (falls on this shove or on a straight forward one), 0.11 m for steps back too (falls on 3 of 3 full shoves straight back), and 0.12 m ahead (1 fall in 24).

![The shove that made her fall, before and after](memo129-assets/step_failed-shove_s1_front_before-after.webp)

## 4. The heel that was ordered back down

- At walking speeds above 0.85 m/s the standing foot rolls onto its ball just before the other foot lands. Whether it does was worked out anew in every control step from her present speed.
- In that walk she slowed down past 0.85 m/s just 12 thousandths of a second before a foot landed. The heel had been up for 40. It was ordered back to the floor within one control step, and the push of that leg dropped from 1.3 to 0.2 times her weight.
- **Now each step settles this once**, just before the heel would let go, and keeps it until the other foot lands. This was one more jolt of the kind this round is about.
- The failed walk now passes 3 of 3, and the lowest load on her fuller foot is 0.47 of her weight instead of 0.19. The old controller came to 0.28 there, against 0.20 allowed.
- To be ready for the next draw I ran 32 speeds from 0.71 to 1.39 m/s: no fall, no such moment, and every one within 10 % of its speed. **I should have run such a sweep before the first official pass.**

## 5. Official results

The last pass is from clean trees at commit 095fa727. It took four, because each fix and your change to `gates.yaml` make every earlier result outdated. Every attempt is in the gates' logs, the failed ones too.

| pass | why it was needed | result |
|---|---|---|
| 7f091f53 | the turn stops and the jolts fixed | **M2 failed, 71 of 72** (section 3); M3 to M6 passed; stopped there |
| 3ed089db | the catch step fixed | all seven gates passed, also at half the timestep |
| fd2de6da | the contact limits in `gates.yaml` | **M4's unseen walk failed, 2 of 3** (section 4); M2, M5, M6 passed; stopped there |
| 095fa727 | the heel fixed | all seven gates passed, also at half the timestep |

| milestone | the last pass, 095fa727 |
|---|---|
| M0 the test rig | passed, 3 of 3 |
| M1 standing shoves | passed, 75 of 75, with eight newly drawn shoves |
| M2 catch steps | passed, 72 of 72, with eight newly drawn shoves |
| M3 walk 0.5 m/s | passed, 6 of 6: 0.503 / 0.503 / 0.502 m/s; unseen walk 0.260 m/s for a command of 0.257 |
| M4 walk 1.4 m/s | passed, 6 of 6: 1.353 / 1.352 / 1.354 m/s; unseen walk 1.006 / 1.007 / 1.007 m/s for a command of 1.062 |
| M5 turning | passed, 12 of 12: circle radius 0.96 to 0.97 m, turning around on the spot in 6.2 s |
| M6 carrying | passed, 9 of 9: 0.506 m/s, sway 3.5 mm while holding |
| E4 lower back held rigid at 1.4 m/s | 3 of 3, free 3 of 3 |

At half the timestep all seven gates pass too. Between the last three passes no listed case changed in any digit, except the 1.4 m/s walk, where the fix of section 4 acts.

Her walk beside people's is almost as before ([scorecard at 1.4 m/s](memo129-assets/scorecard_walk-1p4.png)): the trunk now rocks 1.9 degrees within a stride instead of 2.7. The knee still bends more after landing than people's (42 degrees, people 21 to 37).

## 6. The load table

`python tools/fy proto loads` writes it to `sim/benchmarks/PROTO_LOADS.md` from the gate results, and refuses a result that failed or is out of date. "Held" is the largest torque a joint keeps up for 20 ms without a break, so a spike of a few milliseconds cannot set it. I chose 20 ms because it is 10 control steps, shorter than any real muscle or motor load in a step, and longer than every jolt found so far (8 ms at most). I did not tune it.

Torque held for 20 ms, and in brackets the peak, N m, the larger of left and right. \* means the peak is the limit she was given in that task. RMS, speed and power are in the file.

| joint | standing, shoved | catch steps | walking 0.5 m/s | turning | carrying 2 x 1 kg | walking 1.4 m/s |
|---|---|---|---|---|---|---|
| hip_fe | 15.9 (16.4) | 271.5 (271.5*) | 59.0 (62.0*) | 54.4 (57.2) | 62.0 (62.0*) | 138.0 (138.0*) |
| hip_aa | 43.0 (43.2) | 142.2 (154.2) | 70.5 (81.0*) | 81.0 (81.0*) | 71.8 (81.0*) | 76.6 (86.2) |
| hip_ier | 1.7 (1.7) | 40.8 (48.0) | 21.0 (21.0*) | 21.0 (21.0*) | 19.4 (21.0*) | 56.0 (56.0*) |
| knee | 19.9 (19.9) | 163.9 (166.5) | 62.0 (62.0*) | 62.0 (62.0*) | 62.0 (62.0*) | 131.4 (158.0*) |
| ankle_pdflex | 44.0 (44.7) | 75.4 (124.8) | 99.0 (122.0*) | 101.4 (122.0*) | 97.2 (122.0*) | 121.9 (181.0*) |
| ankle_ie | 12.8 (13.1) | 18.5 (30.3) | 16.5 (25.7) | 20.0 (29.7) | 18.4 (25.5) | 15.7 (29.5) |
| lsj_fe | 23.6 (23.9) | 206.4 (216.1) | 27.3 (28.5) | 27.0 (30.0) | 40.1 (44.9) | 62.0 (94.2) |
| lsj_lat | 17.1 (17.2) | 90.7 (128.4*) | 8.2 (10.1) | 13.1 (15.5) | 14.4 (14.4) | 15.6 (21.5) |
| lsj_ax | 0.5 (0.5) | 33.3 (33.3*) | 1.9 (4.3) | 2.8 (6.4) | 3.8 (7.0) | 8.5 (9.9) |
| shoulder_fe | 1.3 (1.3) | 36.0 (36.3*) | 10.5 (14.2) | 9.2 (10.4) | 18.7 (20.3) | 30.4 (33.7) |
| shoulder_aa | 1.5 (2.0) | 14.7 (24.6) | 1.2 (2.4) | 1.6 (2.0) | 12.3 (12.3) | 2.0 (2.8) |
| shoulder_ier | 0.0 (0.0) | 0.8 (1.2) | 0.1 (0.1) | 0.1 (0.1) | 0.2 (0.2) | 0.2 (0.2) |
| elbow | 0.3 (0.3) | 12.7 (12.7*) | 3.9 (5.8) | 3.4 (4.1) | 7.8 (8.5) | 12.3 (12.7*) |

**How to read it.**

- **Catch steps set the largest held torque in 10 of the 13 joints.** They last about a second, so they size strength and not heat. Several are at the limits I gave her, so a smaller limit might do as well. I have not tried.
- **Walking at 1.4 m/s sets the heat in the legs and the lower back**, together with the slow walks for the hip sideways (all about 28 N m RMS). The RMS in the file averages over whole runs, standing still included, so it reads low. During steady walking at 1.4 m/s alone (the official lower back runs, three seeds) it is: hip swing 62, knee 45, ankle push 38, hip sideways 31, lower back bending 30, hip twist 16, shoulder swing 4.2 and elbow 1.5 N m.
- **Turning at 0.5 m/s adds little.** Its one largest torque is the ankle sideways, 20.0 against 18.5 N m in catch steps. It does set the fastest hip twist, 6.1 rad/s.
- **Carrying 1 kg per hand is what loads the arms for long**: RMS 9 N m in shoulder swing, 6.5 sideways, 3.7 in the elbow.

## 7. Runs outside the gates

| what (practice runs) | before | now |
|---|---|---|
| circle at 0.5 m/s, 0.7 m radius, both ways | falls 3 of 3 | fine |
| circle at 0.5 m/s, 0.8 m radius, both ways | completed, legs touch to the right | fine |
| circle at 0.5 m/s, 1.0 m radius, 1 kg in each hand, both ways | falls 2 of 3 | fine |
| circle at 0.5 m/s, 0.83 m radius both ways, and 0.7 m radius, 1 kg in each hand | not tried | fine |
| circle at 0.3 m/s, 0.6 m radius, both ways, and at 0.35 m/s, 0.7 m radius | the second was fine | fine |
| circle at 0.4 m/s, 0.5 m radius | not tried | fine |
| circle at 0.5 m/s, 0.63 m radius | not tried | no fall; one of the runs has a leg touch of 20 ms |
| circle at 0.5 m/s, 0.56 m radius | not tried | no fall; the foot slips 10.4 mm (10 allowed) in 2 of 2 |

"Fine" means every rule passed. The first three rows are 12 runs over six seeds. The others are one or two seeds each.

**Many seeds of the gate cases:** 34 runs, no fall, 33 pass every rule. One of 16 seeds at 1.4 m/s (seed 4) fails the scuff rule: the toe touches the floor again for one simulator step of 0.25 ms, just above the 31.9 N line. The strongest such touch is 31 N on the old controller too, so this margin was already thin. **An official run with an unlucky seed could fail the 1.4 m/s gate on this**, although the published seeds pass.

**The brief's extra experiments** (official, three seeds each) come out as in memo 129l. They change something she is not told about, except for the told delay:

| change | walk at 0.5 m/s now | in memo 129l |
|---|---|---|
| 4 ms delay, not told | passes 3 of 3, 0.507 m/s | the same |
| 4 ms delay, told | passes 3 of 3, 0.505 m/s | the same |
| 10 % heavier thorax | passes 3 of 3, 0.502 m/s | the same |
| friction 0.6 | walks all 3; **one breaks the scuff rule** with a floor touch of 0.5 ms | the same |
| ankle roll off | falls 3 of 3 | the same |

All 48 standing shoves pass in each of the five.

**The shove map** (228 runs, 16 directions, one seed) shows one step back and four steps forward. Standing without a step is unchanged. With steps:

| shove towards | before | now | the gate asks |
|---|---|---|---|
| straight forward (0) | 0.78 m/s | **0.56 m/s** | 0.50 |
| 22.5 and 337.5 degrees | 0.48 and 0.67 | 0.70 and 0.70 | 0.45 |
| 45 and 315 degrees | 0.48 and 0.45 | 0.50 and 0.50 | 0.36 |
| the other 11 directions | | the same, weakest 0.34 at 67.5 and 292.5 degrees | |

- **The old 0.78 was never a safe limit.** I ran forward shoves from 0.50 to 0.80 m/s with both rules, two seeds each. With the old rule she falls at 0.60 and 0.65 too, in all 4 runs, and then stands again at 0.70 and 0.75 (one of those 4 runs breaks the joint range rule by 0.05 degrees). With the new rule she falls from 0.60 up. So both are safe to 0.56, and the new rule loses the lucky band above it.
- **The map hides such holes.** It halves the interval between a pass and a fail, so it never tried 0.60 last time. Its limits in the other directions, in this memo and the earlier ones, may have holes as well. A map that climbs in steps from the gate's limit would show them. I have not changed it, because the gates do not use it.

![Shove map](memo129-assets/shove_map.png)

![A circle with 1 kg in each hand, before and after](memo129-assets/turn_circle-while-carrying_s3_front_before-after.webp)

## 8. Two findings of audit 6

- **The floor contact rule.** The 1.4 m/s pass depends on ignoring gaps under 2 ms, which you chose on December 23. It needs that rule: about 40 such gaps in each 20 m walk. It does not depend on the 0.1 mm height limit that I added. The foot rises at most 0.013 mm in such a gap, and any limit from 0.015 mm up, or none at all, gives the same result on all three seeds. You chose on December 24 to write both into `gates.yaml` (`walking_rules.contact_gap`), each marked with who chose it. The checks now read them there and hold no copy of their own. The values are the same, but every gate ran again, because the file is one of their recorded inputs (section 5).
- **Two known failing controller tests** (`tests/test_proto_step.py`) now name an owner, what removes them and a review date (February 28, 2027).

## 9. My mistakes, and what is weaker than it looks

- In memo 129l I called the jolts "the controller jolting, not a load" without knowing the cause. That was right, but only a guess at the time.
- I announced a fix for the failed catch step that did not fix it: it passed the failed shove, but on 16 close ones she fell as often as before. My own test, which asked for one step and got three, showed it. That cost about an hour.
- I reset the folder with the failed result before it was logged. I noticed, and put it back, so the gate's log shows the failed attempt.
- Four of my first fixes for the falls treated the symptom (section 1). They cost most of the first two hours.
- The fix for the roll counts all of it (share 1.0). That is the plain physical reading, and I did not search for a better number.
- Memos 129f to 129l gave 0.78 m/s as the limit for a forward shove. That was wrong as a safe limit (section 7).
- The load table holds only what the gates contain. There is no stair, no getting up, no uneven floor and no shove while carrying.
- Speed at 1.4 m/s is still only 1.7 % above the lower limit of its gate, and the margin for an untold delay is as thin as in memo 129i.
