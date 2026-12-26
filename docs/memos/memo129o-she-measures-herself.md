# Memo 129o: She measures her own tilt error and motor strength, and the 100 bodies again

`STATE: base 68bb4e5a7bf5 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5105/5195 | dirty no`

The two failing tests are the known font test of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures.

## Decision summary

- **What this means for Freyja.** Before learning anything, she can find and correct most of what made her fall in memo 129n. With all errors on at once, 88 of 100 bodies now walk at 0.5 m/s instead of 14, and 82 do the circle instead of 14. The fast walk at 1.4 m/s is still mostly a fall: 18 of 100.
- **How she does it.** Before any task she stands for about 40 seconds. She crouches, moves her weight slowly to the left, right, front and back, and bows a little. From the load cells under her feet and the torques she asks for, she works out how far her tilt sensor is off and how strong each leg motor really is. Then she corrects for both.
- **No new hardware.** It needs four load cells under each foot, and the planned sensor set already has them (record 0027).
- **The numbers that matter:**

| | after measuring herself | before (memo 129n) |
|---|---|---|
| walk at 0.5 m/s, bodies that stay up | 88 of 100 | 14 |
| circle of 1 m at 0.5 m/s | 82 of 100 | 14 |
| walk at 1.4 m/s | 18 of 100 | 0 |
| all four standing shoves | 98 of 100 | 87 |
| knee strength she is wrong about, middle body | 0.7 % | 9.9 % |
| tilt she is wrong about, middle body | 0.13 degrees | 0.44 degrees |

- **Decisions for you.**
  1. **What comes next.** I recommend the stage with arm movements: real arm loads, speeds and accelerations, shown on the clothed body so you can judge by eye. The slow walk is now robust enough to build on, and the arm speed is an open question for the motors today. Learning (Part B, with PyTorch) would come after that. Its job is now clear: the fast walk.
  2. **Keep the routine as part of her start-up.** I recommend yes. It is a separate step before each task and changes nothing in the controller or the gates.
- **What would change the picture.** A motor that is weak only when hot, or weaker at high torque than at low torque, would not be found by this routine. It also assumes that the motor still has the torque to give: a joint at 80 % is asked for 1.25 times as much.

![Before and after](memo129-assets/self_before_after_129o.png)

| Body 3 before: weak knees and a tilted sensor, she falls | The same body after measuring herself |
|---|---|
| ![Before](memo129-assets/bodies_all_fall_129n.webp) | ![After](memo129-assets/self_after_129o.webp) |

![The routine](memo129-assets/self_routine_129o.webp)

*The routine on body 3. In the small map the green circle is where her weight is heading, and the coloured dots are where each foot presses.*

## 1. How well she measures

| What she did not know | before, middle body | after, middle body | after, 95 of 100 within | worst |
|---|---|---|---|---|
| Knee strength | 9.9 % | 0.7 % | 1.9 % | 13 % |
| Ankle strength, forward and back | 8.6 % | 0.3 % | 0.9 % | 20 % |
| Ankle strength, sideways | 9.7 % | 0.7 % | 2.4 % | 13 % |
| Hip strength, forward and back | 9.8 % | 1.6 % | 6.5 % | 18 % |
| Hip strength, sideways | 9.5 % | 0.8 % | 2.8 % | 12 % |
| Hip strength, twist | 10.3 % | 7.7 % | 17 % | 23 % |
| Tilt | 0.44 degrees | 0.13 degrees | 0.31 degrees | 0.59 degrees |

- **98 of 100 bodies measured themselves.** 74 did every position. 24 had to step at some position and left out 1 to 6 of the 12.
- **Two bodies could not: 54 and 79.** They have to step within the first second of standing, before the first measurement. They keep all their errors, and they make every worst strength in the table except hip twist. Without them no knee is more than 3.2 % off and no ankle more than 3.8 %.
- **6 of 100 fell during the routine**, among them 54 and 79.
- Memo 129n put the limit for the tilt at about 0.3 degrees. 68 of 100 bodies were above it before, 7 after.
- The routine takes 36 seconds of standing for the middle body and 84 seconds at most.

## 2. What still makes her fall

- **Two bodies never got to measure themselves** (54 and 79). They fall in every task, and they are the only ones that fall from a shove.
- **At 0.5 m/s the other 10 falls come late**, after 13 seconds or more. The forward hip motors matter most: of the 65 bodies whose hips she knows to 3 %, 61 walk. Of the 12 where she is more than 6 % off, 7 walk.
- **On the circle bumps matter most.** Of the 25 bodies with the flattest floors 24 finish, of the 25 with bumps above 8 mm 18.
- **At 1.4 m/s** 17 of the 18 bodies that stay up are among the 65 with well-known hips, and 9 of the 18 have the flattest floors. So both a better hip measurement and a better plan for the fast step are needed there. None of the 18 keeps every finer rule of the gate, such as no scuffing.
- **This is about the most that this stage could give.** Memo 129n found 17, 15 and 4 of the first 20 bodies on the three walks with perfect motors and a perfect tilt sensor. Now the same 20 give 17, 17 and 2.
- Four runs that worked before fail now: bodies 10 and 40 at 0.5 m/s, 14 and 71 on the circle. These bodies are close to the edge either way.

![A body that still falls](memo129-assets/self_still_falls_129o.webp)

*Body 21 after measuring herself: she walks for about 9 seconds and falls at 13.*

## 3. The control

20 bodies without any error went through the same routine and then walked. She found nothing wrong: the largest strength error was 2.2 %, the largest tilt 0.02 degrees. All 20 finished the 0.5 m/s walk, the circle and the 1.4 m/s walk. So measuring herself does no harm.

## 4. How it works

- **Tilt.** Two things tell her how she really stands. The floor is level, so both soles are level, and her leg angles then give the tilt of the pelvis. And at rest her weight is over the point where her feet press. Each has errors of its own: joint sensors up to 0.25 degrees off, and masses that differ from the model. She solves for all of them together, with how large each may be as the only given.
- **Motors.** In each position the floor's push and the weight of her body give the real torque in every leg joint. Compared with the torque she asked for, that gives the share each motor delivers. The load cells do not feel sideways forces, so these are solved for too.
- **What is corrected.** The tilt reading is turned back, and each leg joint is asked for 1 / share as much. This sits between the controller and the body. The controller, its limits, the model and the gates did not change, so all gate results stay valid.
- **If she has to step during the routine,** the position that made her step is left out, and she goes on with the next one, already corrected by what she knows.
- **Assumed sizes** (one standard deviation, chosen from the ranges of memo 129n before the final runs): share 10 %, tilt 0.4 degrees, joint sensors 0.15 degrees, mass 12 % per segment, load cells 0.5 %, soles level to 0.05 degrees.
- The commands are `fy proto selfmeasure` and `fy proto selfmeasure --record walk-0p5 --body 3`. The tracked result is `sim/benchmarks/proto_bodies_all-self-measured.json`.

## 5. My mistakes

1. **I first took her for perfectly still while she stood.** She still settles a little, and 1 N of sideways push is 0.9 N m at a hip. The sideways hip motors came out 10 to 20 % wrong, and 6 of the 8 bodies I tried fell. Now her small accelerations are part of the balance.
2. **My first tilt answer used only her weight.** I argued that errors in her masses belong in it. They do not: bodies 6 and 8 fell with that answer and walked with the true tilt. Now the level floor counts too.
3. **The routine itself made weak bodies fall at first.** It bowed them 10 degrees and moved their weight before their knees were known. Body 6 could not hold that bow even with every error known. Now the crouch comes first and the bow is 5 degrees.
4. I changed the routine several times while looking at bodies 0 to 19, so those 20 are not a clean test. The other 80 were never looked at before the final run. They do just as well: 71 of 80 at 0.5 m/s, 65 of 80 on the circle, 16 of 80 at 1.4 m/s, against 17, 17 and 2 of the first 20.

## 6. What this does not show

- Every motor is weak by the same share all the time. Heat, gear friction, play and noise are not in it.
- The load cells have a constant error of up to 1 % each and no noise. The floor under the routine is exactly level. A real floor would have to be level to about 0.1 degrees (my estimate), or its slope measured once with a spirit level.
- Hip twist, the lower back and the arms are not measured. Hip twist carries almost no load in standing.
- A body that falls during the routine is simply set up again for the task. A real one would need a safety line for its first measurement.

## 7. Tests

`tests/test_proto_selfmeasure.py`: 11 passed. `fy test` on the tool: 1205 passed, 2 failed (the font cases), 4 skipped in 61 files, 3990 tests in 215 files reused, 337.0 s. On the result: 644 passed, the same 2 failed, 2 skipped in 38 files, 4554 reused, 173.7 s.
