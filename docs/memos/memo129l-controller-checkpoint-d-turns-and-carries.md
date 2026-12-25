# Memo 129l: She turns, and carries 1 kg in each hand (Checkpoint D)

STATE: base fbed4da8d979 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4958/5046 | dirty yes (this memo)

## Decision summary

- **What this means for Freyja.** The controller now does everything the brief asked for. She walks a full circle, turns around on the spot, and holds or carries 1 kg in each hand. Both new milestones passed officially on the first of five attempts, and again at half the timestep. The earlier milestones were rerun on the same controller and all still pass.
- **How she carries.** Nobody tells her that she holds a weight. She feels it within 3 seconds from how her arms move, then leans back against it as people do.
- **The numbers that matter** (official runs, worst of the three seeds):

| | result | the gate |
|---|---|---|
| circle at 0.5 m/s, radius | 0.96 to 0.97 m | 0.8 to 1.2 m |
| turning around on the spot | 6.2 s, drifting 0.13 m | within 8 s and 0.2 m |
| 5 m out and 5 m back, distance from the start | 0.03 m | 0.3 m |
| holding the weights for 30 s, sway of her centre of mass | 3.5 mm | 10 mm |
| walking 10 m with both weights | 0.506 m/s, 0.08 m off the line | 0.45 to 0.55 m/s, 0.20 m |
| leg torque peaks, turning and carrying | inside the 0.5 m/s walking limits: hip 62, knee 62, ankle 122 N m | a limit I set, memo 129k |
| lower back bending torque, carrying while walking | 82 N m at most, under 38 for 99 % of the time | 125 N m, record 0049's bending hold with the same weights |

- **Neither task needs stronger legs than straight walking** at the same speed. That was the open question for sizing in memo 129k. The lower back does work harder: 82 N m against 29 when she walks empty-handed.
- **She passes the gates, but just outside them she falls.** At 0.5 m/s she fell on all 3 circles of 0.7 m radius that I tried, and on 2 of 3 circles while carrying. The falls come as she slows down to stop. Heavier weights (2 kg per hand) and wider or slower circles are fine. Section 6 has the list.
- **The other thing that is not right yet.** In a turn, the arm and spine-twist torques jump to their limits for a few thousandths of a second, a few times per run (twist 33 N m, against 9 for 99.9 % of the time). That is the controller jolting, not a load, so **do not size the arms or the spine twist from these peaks.** The thin margins of memo 129k are still there.
- **Decisions for you.**
  1. **Merge PR 181** after your review. I recommend yes. It changes no model file, gate limit or dependency. It adds the arm pose input you approved on December 23 and two measures of my own (section 4).
  2. **What comes next.** The brief ends here. I recommend one short round first that fixes stopping out of a turn, removes the jolts and builds a load table for sizing, and then the learning stage of the draft plan.
  3. **The shoulder's dead spot** (section 3). I recommend that the shoulder design keeps it away from poses she uses often. It costs nothing to know now.
- **What would change the picture.** The official runs are at 0.5 m/s only, on a flat floor, with 1 kg per hand. Turning at 1.4 m/s could need more than these limits.

![Footprints while turning, and the weight she feels](memo129-assets/turn_and_carry_129l.png)

*Left and middle: her footprints and the path of her hips, seen from above. Right: the mass she works out for her left hand while she lifts and carries it.*

![Walking with 1 kg in each hand](memo129-assets/payload_walk-both-forward_s0_side_129l_strip.png)

*Recordings, all in `memo129-assets/`: `turn_circle-left_s0_side_129l.webp`, `turn_out-and-back-left_s0_side_129l.webp`, `payload_walk-both-forward_s0_side_129l.webp`, `payload_hold-both-forward_s0_side_129l.webp` and `payload_hold-right-side_s0_front_129l.webp`.*

## 1. Official results

All from clean trees at commit 6fc3c9d5. The first official runs were on ae133ae0, where both new gates passed on their first attempt. I then had to fix a crash in the controller file (section 7), so every gate ran again. No torque changed.

| milestone | result | against memo 129k |
|---|---|---|
| M5 turning | **passed, 12 of 12, attempt 1 of 5** | new |
| M6 carrying | **passed, 9 of 9, attempt 1 of 5** | new |
| M4 walk 1.4 m/s | passed, 6 of 6: 1.353 / 1.352 / 1.353 m/s; unseen walk 1.206 / 1.207 / 1.209 m/s for a command of 1.255 | the published walk is the same to the last digit |
| M3 walk 0.5 m/s | passed, 6 of 6: 0.503 m/s; unseen walk 0.307 / 0.306 / 0.307 m/s for a command of 0.305 | the same |
| M2 catch steps | passed, 72 of 72 shoves | the published shoves are the same to the last digit |
| M1 standing shoves | passed, 75 of 75 runs | the same to the last digit |
| M0 the test rig | passed | the same |

Repeated at half the timestep, no verdict changed in any of the seven gates.

The brief wants unseen cases at every gate, but `gates.yaml` lists none for turning and carrying, so these two gates hold only the published ones. That is why I tried others myself (section 6). In practice runs 12 of 12 seeds of the carrying walk passed.

## 2. Turning (M5)

What it took, each found from a fall or a broken rule:

- Footsteps, the box a step may land in and the trunk's heading follow the commanded curve, not a straight line in the present heading.
- The leaving foot keeps its heading until its toe is off the floor. Turned earlier, the legs hit each other.
- On a curve the swinging foot goes round the other one with at least 0.13 m between them.
- On the spot she stands 0.20 m wide, starts with the inner foot and uses no push-off.

## 3. Carrying (M6)

**The new input.** The controller now also gets the wanted arm angles as they are at that moment (`obs["arms"]`, empty when no arm is commanded). The brief locks the controller's inputs; Joe approved this one on 2026-12-23. She is not told that she carries anything, or how much.

- **She feels the weight.** What the arm did over the last 2 ms, against the torques it was given, is explained by a mass at the hand. Her own model takes it on: 1.00 kg in each hand after about 3 s. Without this the arms hung 17 degrees below the pose (10 allowed).
- **She leans back.** Holding both arms and 2 kg in front puts her centre of mass a few centimetres ahead of her hips. Her feet then landed about 0.03 s late, she sped up from step to step and fell. Leaning the thorax back by up to 12 degrees, as people do against a load in front, ends this. **My first explanation was wrong:** I took the hip's torque limit for the cause, raised it, and she fell in 5 of 6 walks.
- **An arm straight out to the side is a dead spot of the shoulder.** At 90 degrees the first and third shoulder axes lie on one line. Turning about it then moves no mass in the model, and the arm cannot be held still. She stops at 87 degrees. **This is a property of the joint order, so the real shoulder will have the same dead spot at the same place.** There the motors' own inertia and friction will damp it, which the model leaves out.

## 4. What I added to the checks

| measure | limit | why |
|---|---|---|
| leg_length (turning) | 5 m within 0.3 m | gates.yaml names the leg but no tolerance; I used the gate's own final-position limit |
| arm_pose (carrying) | 10 degrees, from 5 s after the arms are up | gates.yaml names none; I used the turning gate's heading limit |

Both were set before the official runs, and neither was changed after a result.

## 5. Joint loads

Peaks over every official run at 0.5 m/s, in N m, larger side. "Mostly under" is the value the torque stays below for 99.9 % of one recorded run (circle left, and the carrying walk).

| joint | walking | turning, peak (mostly under) | carrying, peak (mostly under) |
|---|---|---|---|
| hip swing (hip_fe) | 62 | 62 (62) | 62 (62) |
| hip sideways (hip_aa) | 81 | 81 (81) | 81 (74) |
| hip twist (hip_ier) | 21 | 21 (21) | 21 (17) |
| knee | 62 | 62 | 62 |
| ankle push (ankle_pdflex) | 122 | 122 | 122 |
| lower back bending (lsj_fe) | 29 | 29 (28) | **82** (44) |
| lower back sideways (lsj_lat) | 20 | 30 (14) | 14 (10) |
| lower back twist (lsj_ax) | 6 | **33** (9) | 8 (5) |
| shoulder swing (shoulder_fe) | 33 | 34 (13) | 25 (20) |
| elbow | 12.7 | 12.7 (5) | 12.7 (8) |

The leg rows are all limits I set (memo 129k), so they say that the limits are enough, not what she needs. The arm peaks of 33 and 12.7 N m while walking empty-handed are the same few-millisecond jolts. Holding the weights still in front takes about 12 N m at each shoulder.

## 6. Runs outside the gates

**Turns and loads she was never tuned on** (practice runs, one seed each unless noted, nothing retuned):

| what | result |
|---|---|
| circle at 0.3 m/s, 1.0 m radius | fine |
| circle at 0.5 m/s, 1.4 m radius | fine |
| circles at 0.35 and 0.4 m/s, 0.7 and 0.8 m radius | fine |
| circle at 0.5 m/s, 0.8 m radius | completed both ways; to the right her legs touch |
| circle at 0.5 m/s, 0.7 m radius | **falls 3 of 3** |
| walking at 0.5 m/s with 0.5, 1.5 and 2 kg in each hand | fine |
| walking at 0.35 m/s with 1 kg in each hand | fine |
| circle at 0.5 m/s, 1.0 m radius, with 1 kg in each hand | **falls 2 of 3** |
| circle at 0.3 m/s, 1.0 m radius, with 1 kg in each hand | fine |

She completes most of the circle in every fall. The trouble starts during the last two seconds, while she slows down out of the turn, and she falls then or just after. I have not looked for the cause yet, and I did not change the controller after seeing this.

![Falling out of a tight circle](memo129-assets/turn_circle-tight-0p7m_s3_front_129l_strip.png)

*Recordings: `turn_circle-tight-0p7m_s3_front_129l.webp` and `turn_circle-while-carrying_s3_front_129l.webp`.*

**The brief's extra experiments** give the same result as in memo 129k: the walks agree to the last digit, because none of the new code acts while she walks straight with her arms down. Walking at 0.5 m/s passes 3 of 3 with a 4 ms delay (told or not) and with a 10 % heavier thorax. On friction 0.6 one walk in three breaks the scuff rule with a touch of 0.5 ms. With ankle roll off she falls 3 of 3. All 48 standing shoves pass in each. With the lower back held rigid she passes 3 of 3 at 1.4 m/s.

**The shove map** (228 runs in 16 directions) has the same limits as in memo 129k, from 0.34 m/s at 67.5 and 292.5 degrees to 0.78 m/s forward.

## 7. My mistakes, and what is weaker than it looks

- **I started the official runs before trying every extra experiment.** The carrying code crashed when the lower back is held rigid, and I found that only after all seven gates had run. The fix changes nothing else, but the gates had to run twice. The experiments now run before the gates.
- The wrong first explanation of the falls while carrying (section 3) cost one round of runs.
- The commit message of the landing-spike merge (3d4a0f8f) says the same 2 tests failed. That run had 3; the third is a timing test that passed when run again. Pull request 179 says it correctly.
- The path check of the carrying walk is the only one she takes with her arms up. I did not test shoves while she carries.
