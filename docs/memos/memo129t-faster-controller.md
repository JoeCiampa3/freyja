# Memo 129t: The same walk from a controller almost three times as fast

`STATE: base c588f78e689d | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5289/5379 | dirty yes`

Two tests fail in this run, the known font tests of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** The controller now finds its answer in about 2.9 ms in the fast walk instead of 7.9, and she moves the same. A real robot allows 2 ms, so this is closer but not there yet. Standing is right at the limit.
- **The slow answers are gone.** Before, one answer in twenty took over 23 ms and the slowest of a whole walk took 68. Now one in twenty takes over 4.1 and the slowest takes 5.9. For a real robot this matters more than the middle value, because one late answer is a missed one.
- **What is left is mostly Python.** The equations themselves take about 0.8 ms of the 2.9. The rest is bookkeeping in a slow language, and a real robot would run the same sums as compiled code.
- **The numbers that matter:**

| | now | memo 129s |
|---|---|---|
| time for one answer in the fast walk, middle (a real robot allows 2 ms) | **2.9 ms** | 7.9 ms |
| the slowest one in twenty takes over | 4.1 ms | 23 ms |
| slowest answer of the whole walk | **5.9 ms** | 68 ms |
| time for one answer standing, middle | 2.0 ms | 4.1 ms |
| the equations alone, middle | about 0.8 ms | about 4 ms |
| known bodies that manage every task | 92 of 100 | 93 of 100 |
| 100 new bodies, fast walk | 92 of 100 | 95 of 100 |
| speed in the fast walk | 1.35 m/s | 1.35 m/s |

- **Decisions for you.**
  1. **Merge this?** I recommend yes. All seven gates pass at both timesteps.
  2. **What next?** I recommend teaching her to react to bumps and slippery floors, which is what still brings imperfect bodies down. The other choice is to move the controller to compiled code, which should bring it under 2 ms. That needs a compiler in the project, and it only pays off once there is a robot computer to run on.
- **You decided on 2026-12-28** that one test may ignore foot load peaks shorter than 2 ms. The raw peak is 1.41 times her weight for half a millisecond (section 3).
- **What would change the picture.** The body model itself is about to change: the skeleton refit moves the shoulders and makes the upper arms 15 mm longer (270 mm, your choice). When that lands, every gate and body has to run again on it. And all times are from a cloud machine; the robot's own computer will differ.

![Time per answer, and the same motion](memo129-assets/speed_129t.png)

## 1. Where the time went

Every 2 ms the controller asks: which joint torques bring her closest to the motion I want, without a foot slipping, a motor over its limit or a joint past its stop? That is one set of equations with 55 unknowns and 124 limits. The old solver (osqp) creeps up on the answer in small steps, 175 in the middle and up to 4000, and stops when it is close enough. That was three quarters of the time, and nearly all of the slow answers.

The new solver (`sim/controllers/wbc_dual.py`) works out which limits she is leaning on right now and then solves for the answer directly. From one answer to the next that set hardly changes, so it starts from the last one and is mostly right at once. It is a published method (Goldfarb and Idnani, 1983), written with numpy and scipy, so there is nothing new to install. A scenario chooses it with `qp_solver: dual`; without that line the old solver runs as before.

The rest came from the step planning and the arm limits, which do the same sums with less overhead.

## 2. Does she still move the same?

Yes, to the eye and to the gates. The graph shows her right knee in the fast walk with both versions laid over each other. Over that whole walk the joints differ by 0.08 degrees on average and 2.7 at most, and her pelvis is never more than 23 mm from where it was.

- **All seven gates pass** at the full and at half the timestep, with new random starts.
- **What the gates measure hardly moved.** In the published fast walk the speed is 1.35 m/s before and now, and the steps per minute are the same. Measured against what is allowed, the largest change for the worse is the roll of a loaded foot in the fast walk, 1.11 degrees before and 1.65 now, where 3 are allowed. The largest for the better is the room her balance keeps at the edge of the foot after one light sideways shove, 33 mm before and 38 now, where 5 are needed.
- **The loads for motor sizing hardly moved** (`sim/benchmarks/PROTO_LOADS.md`, made again). The largest are the same: hip forward and back 271.5 N m in a catch step before and now, hip sideways 168.0 and 168.8, knee 175.3 and 175.1, lower back 213.5 and 213.5. Of the loads held for 20 ms, the largest change is the hip's turning axis in the slow walk, 21.0 N m before and 17.8 now; everything else is within 3 N m. Part of that is the new random start of each official run.
- **The shoves she can catch are the same on average**: with a step 0.49 m/s, over 16 directions, before and now. In single directions the limit moves by up to 0.03 m/s, and in one (to the right and slightly forward, 292.5°) by 0.14, because just below the limit she catches some shoves and not others.
- **The five experiments come out as before**: rolling off the ankle still makes her fall in the slow walk, and a slippery floor, a 4 ms delay and a heavier chest still pass or fail the same cases.

## 3. The foot load peak

One test of mine says that after a hard backward shove the standing foot carries at most 1.3 times her weight. With the new solver it reached **1.41 for 0.5 ms**, 80 ms after the shove, as the raised front corner of her rolled foot comes down and taps the floor. The joint torques are the same as before within about 1 N m.

It is not the new solver's doing. The old one gives exactly the same 1.41 at the same moment when it is told to be ten times more exact. Its usual rounding had hidden the tap.

You chose on the card to ignore peaks shorter than 2 ms, the same rule as for gaps in the foot contact. The limit of 1.3 stays for any load that lasts 2 ms or longer. To undo it, set `HELD_S` to 0 in that test (`tests/test_proto_step.py`), or revert commit c588f78e.

A milder shove at the same angle (push-180-0p70) has a peak of 1.49 that lasts 2.5 to 2.75 ms. No test or gate looks at it, and this rule would not excuse it. The old solver, told to be more exact, shows that one too (1.49).

## 4. The bodies

All errors at once, after measuring herself, as in memo 129s. She measures herself with the new controller too, so everything here ran again.

| | now | memo 129s |
|---|---|---|
| 100 known bodies: every task | 92 | 93 |
| slow walk, 0.5 m/s | 97 | 99 |
| circle | 97 | 97 |
| fast walk, 1.4 m/s | 94 | 94 |
| all four shoves | 98 | 98 |
| 100 new bodies, fast walk | 92 | 95 |
| 50 new bodies with errors 30 % larger, fast walk | 29 | 31 |

A few bodies fewer stay up in three rows. That could be chance, or the new solver could be a little worse, so I checked. I took the seven cases at normal errors that ended differently in a walk (bodies 21 and 54 in the slow walk; 19, 25, 108, 121 and 180 in the fast walk) and let each walk from six other random starts, once with the new solver and once with the old one.

**It looks like chance.** From the same 42 starts they stay up 28 times with the new solver and 22 times with the old one. In 9 starts only the new one stays up, in 3 only the old one. These are bodies at the edge of falling: whether one stays up depends on how a run happens to start. The bodies are the ones that looked bad for the new solver in the first place, so if it were clearly worse, it would show here.

## 5. Details

- **Limits that cannot all be met.** The new solver gives a little on each (one part in 10 billion of a scaled limit per unit of push) and so finds the compromise that breaks them least. The size of that give is my choice (`SOFT`, 1e-10), and it matters a little: ten times stiffer changes a joint torque by more than 0.3 N m at 4 of 4000 moments of the fast walk (1.2 N m at most), ten times softer at 55 (3.2 N m at most). An answer counts only if it meets the old solver's own accuracy rule; otherwise the last good answer is used, as before.
- **When there is no answer.** Both solvers agree on which of the recorded moments have none.
- **How the times were taken.** Processor time on one core of the cloud machine (2.6 GHz), with nothing else running, over one whole run of each task. The machine's own speed varies: the middle time of the same fast walk came out between 3.0 and 3.6 ms now, and between 8.2 and 8.5 before. Every run gives exactly the same answers again, so I ran each two or three times and took the least time of each answer. That is why the old fast walk reads 7.9 ms here and 8 in memo 129s, and why the slowest answers are lower than in a single run (12.6 ms now, 117 before).
- **My mistakes.** The first version of the solver called some steps impossible that were not, and it was fixed before any official run. The notes in `protoselfmeasure.py` said standing to measure herself takes 42 s; it is 33 s.
- **Tests.** `tests/test_proto_qp.py` is new, with 60 tests: the new solver against the conditions an exact answer must meet, against the old solver told to be exact, against trying every combination on small problems, and the rewritten helpers against the plain way of doing the same sum.
