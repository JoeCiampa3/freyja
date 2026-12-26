# Memo 129n: One hundred bodies that differ from what the controller is told

`STATE: base 0d13e4903143 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5093/5183 | dirty no`

The two failing tests are the known font test of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures.

## Decision summary

- **What this means for Freyja.** The controller works on the perfect simulated body and would mostly fall on a real one. I gave it 100 bodies with the kinds of error I expect in a real build, all at once, and told it nothing. 14 of 100 walk at 0.5 m/s, 14 do the circle, and none walk at 1.4 m/s. Standing is much safer: 87 of 100 hold all four shoves.
- **Two errors cause most of it: weak motors and the tilt sensor.** Both stay constant in this test, so I expect that she can measure them herself while standing, without learning. I have not tried that yet.
- **The rest is fine at walking pace.** Delay, slippery floors, bumps up to 10 mm, joint sensors and wrong masses gave one fall in 200 runs at 0.5 m/s and on the circle.
- **The numbers that matter:**

| | bodies that stay up | reference |
|---|---|---|
| all errors, walk at 0.5 m/s | 14 of 100 | the perfect body passes its gate |
| all errors, circle of 1 m at 0.5 m/s | 14 of 100 | the perfect body passes its gate |
| all errors, walk at 1.4 m/s | 0 of 100 | 20 of 20 in the control without errors |
| all errors, four standing shoves | 87 of 100 | the perfect body passes its gate |
| all errors at a quarter of their size, 0.5 m/s and circle | 20 of 20 on both | 16 and 8 of 20 at half size |
| the same without weak motors and tilt error, 0.5 m/s / circle / 1.4 m/s | 17 / 15 / 4 of 20 | 4 / 4 / 0 of the same 20 with all errors |

- **Decisions for you.**
  1. **What comes next.** I recommend a short stage before any learning: she stands still for some seconds, measures her tilt sensor's error and each leg motor's real strength, and corrects for both. Then these same 100 bodies run again. It needs no new dependency. The most it can give at 0.5 m/s is about 17 of 20 on the straight and 15 of 20 on the circle, up from 4 and 4. If it works, the learning stage has a much smaller job.
  2. **Part B of the plan (learning, with PyTorch).** I recommend waiting until that rerun is done.
  3. **The error sizes.** They are my guesses from the plan. If you know better numbers for the motors or the sensors, tell me and I run the bodies again.
- **What would change the picture.** Motors that turn out within 5 % of what she asks, or a tilt known to 0.3 degrees, would each remove most of the falls they cause at 0.5 m/s. At 1.4 m/s that is not enough (section 3).

![One error at a time](memo129-assets/bodies_one_error_129n.png)

*Each mark is one body on one task, sorted by the size of its error. Blue: she stays up to the end. Orange cross: she falls.*

| Typical fall: weak motors only | Typical fall: tilt sensor off by 0.6 degrees only |
|---|---|
| ![Weak motors](memo129-assets/bodies_knees_129n.webp) | ![Tilt](memo129-assets/bodies_tilt_129n.webp) |

| All errors, falls | All errors, copes |
|---|---|
| ![Body 3](memo129-assets/bodies_all_fall_129n.webp) | ![Body 10](memo129-assets/bodies_all_ok_129n.webp) |

## 1. The tolerance list for the build

This is what the controller of today stands without being told. Each row is one error alone, 20 bodies.

| Error | Range I tried | 0.5 m/s and circle | 1.4 m/s |
|---|---|---|---|
| Motor strength | up to 20 % weak, each joint its own | about 8 % at the knees at 0.5 m/s; about 5 % on the circle (at up to 10 %, 4 of 20 fall) | not even 5 %: half of the bodies fall |
| Tilt sensor | up to 0.8 degrees | 0.3 degrees | 0.3 degrees |
| Bumps, lowest to highest point | up to 10 mm | 10 mm, no limit found | 3.5 mm |
| Mass of each segment | up to 20 % off | 20 % (one fall in 40 runs) | below 10 %: at up to 10 % off 3 of 20 fall |
| Delay | 2 to 4 ms, told 4 | no limit found | no limit found |
| Floor friction | 0.5 to 1.0, told 1.0 | no limit found | no limit found |
| Joint sensors | up to 0.25 degrees | no limit found | no limit found |

- **With everything wrong at once, a quarter of these ranges is safe at 0.5 m/s:** masses within 5 %, motors within 5 %, tilt within 0.2 degrees, joint sensors within 0.06 degrees, bumps up to 2.5 mm, friction from 0.88 up. All 20 bodies walk and do the circle. At half the ranges 16 of 20 walk at 0.5 m/s and 8 of 20 do the circle.
- These limits come from 20 bodies each, so read them as "about".

## 2. Why she falls

- **Weak motors.** She asks a joint for a torque and gets less. At the stance knee this is the torque that holds her up, so she sags. In the recording above her hips are 2 cm lower in the first steps than in a walk that works, and her knees bend 35 degrees instead of 20. Of the 20 bodies, all 14 with the weaker knee at 88 % or less fell. Five of the six at 91 % or more walked. In single tries with one joint group 10 % weak, only the knees made her fall; ankles, hips and lower back did not.
- **It is strength against weight that counts.** Among the 100 bodies, sorted by knee strength divided by body weight, the weakest fifth gives 0 walkers of 20 and the strongest fifth 7 of 20. Lighter bodies do better.
- **Tilt sensor.** If the sensor is off by 0.5 degrees, she thinks her weight is about 8 mm from where it is, and she steps to the wrong place each time. Every body with an error up to 0.3 degrees did all three tasks. 13 of the 14 above that fell in at least one.
- **This agrees with memo 139.** It says the leg encoders must tell where the body is over the feet, because the chosen tilt sensor allows 0.8 degrees. The controller still uses the tilt sensor for this. So this is a gap in the controller, not a reason to buy another sensor.
- **Shoves while standing.** 12 of the 13 bodies that fell have an ankle joint at 84 % strength or less. 61 of the 100 bodies have one that weak, so it is a risk and not a rule.
- **What is left without those two.** 6 of 20 bodies still fall at 0.5 m/s or on the circle, although the remaining errors one at a time gave only one fall there. All six have bumps of 5 mm or more. The falls come later, mostly after 10 s, so small errors add up from step to step.

## 3. Why 1.4 m/s is so much harder

- Masses alone make 9 of 20 fall there, motors only 5 % weak make 10 of 20 fall, bumps above about 6.5 mm make all of them fall. No single joint or segment explains it.
- With perfect motors and a perfect tilt sensor, but all the other errors, 4 of 20 stay up there.
- So self-measuring motors and tilt will probably not bring 1.4 m/s back. That is where learning, or a better plan for the fast step, has its real job.

## 4. All sets

| Set | Bodies | 0.5 m/s | circle | 1.4 m/s |
|---|---|---|---|---|
| all errors | 100 | 14 | 14 | 0 |
| all errors, half size | 20 | 16 | 8 | 3 |
| all errors, quarter size | 20 | 20 | 20 | 8 |
| all but motors and tilt | 20 | 17 | 15 | 4 |
| motors only | 20 | 5 | 5 | 0 |
| motors only, half size (10 %) | 20 | 20 | 16 | 2 |
| motors only, quarter size (5 %) | 20 | 20 | 20 | 10 |
| tilt only | 20 | 11 | 13 | 9 |
| bumps only | 20 | 20 | 20 | 6 |
| masses only | 20 | 20 | 19 | 11 |
| masses only, half size (10 %) | 20 | | | 17 |
| delay only | 20 | 20 | 20 | 20 |
| friction only | 20 | 20 | 20 | 20 |
| joint sensors only | 20 | 20 | 20 | 20 |
| control: the bumpy floor with bumps under 0.01 mm | 20 | | | 20 |

- "Stays up" means no fall to the end of the run. The gates' finer rules (scuffing, foot slip and so on) are counted in the result file and do not decide here. Of the 14 bodies that walk, 8 also keep every gate rule; on the circle 9 of 14.
- The standing shoves are the four directions at the size of the stand gate: forward 96, back 99, left 93, right 93 of 100.
- 8 bodies do both the walk and the circle. The middle fall at 0.5 m/s comes at 6.4 s, about 4 s after the walk begins.

## 5. How it was done

- `fy proto bodies` draws each body from a fixed seed, so every body is the same in every set. The controller gets the drawn model, as in the gates, and one new fact: a delay of 4 ms.
- Nothing in the controller, the model, the gates or the scoring changed. All gate results stay valid.
- The tracked result is `sim/benchmarks/proto_bodies_all.json` with all 700 runs. The smaller sets are practice runs and are not in the repo; every one can be repeated with one command, for example `fy proto bodies --only tilt --bodies 0-19 --tasks walk-0p5,walk-1p4,circle --dev`.
- `fy proto bodies --record walk-0p5 --body 3` makes the recording of one body.

## 6. My mistakes

1. **My first bumpy floor was wrong, and it cost about two hours of runs.** I built it as a height map. The simulator meets a flat sole on a height map at a few points only, so she fell even with bumps of 0.03 mm. I had the control run too late. The first count (5, 2 and 0 of 100, shoves 62) is thrown away. Now each foot meets a flat patch with the height and slope of the floor below it.
2. **The plan said the controller is told 3 ms of delay; it is told 4 ms.** The controller only takes whole steps of 2 ms, and memo 129i showed that a real delay above the told one makes her fall.
3. One body fell before the walking rules begin, and my scoring crashed on it. It counts as a fall now.

## 7. What this does not show

- Each footprint is flat, so a sole never rocks on a single bump. The flat patch leaves out 0.9 mm in the middle case and 1.8 mm for one footprint in 20.
- The start is flat, so the standing shoves do not see the bumps.
- A weak motor is weak by the same share all the time. No heat, no friction in the gears, no play, no noise.
- Her speed is still known exactly, except for the turn that the tilt error gives it.
- Shoves while walking were not tried.

## 8. Tests

`fy test` on this memo and the result: 615 passed, 2 failed (the font cases), 2 skipped in 37 files, 4571 tests in 238 files reused, 173.2 s. The merge of main before it: 1273 passed, the same 2 failed, 3 skipped in 62 files, 3912 reused, 271.5 s.
