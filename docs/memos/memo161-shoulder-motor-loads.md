# Memo 161: The simulated arm loads on the shoulder's motor axes, and what the slower arm buys

`STATE: base 5508876412a5 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5245/5252 | dirty yes`

The base is the head of PR 190, which this branch starts from. The test count is from the last `fy test` before the commit (1272 passed, 2 failed, 4 skipped and 1 expected failure in 66 files; 3973 tests reused in 212 files), typed into the line because `fy state` was run with `--no-run` and `docs/STATE.md` is left as main has it. The two failures are the known font tests of the workbench's top bar, which fail only in the cloud.

## Decision summary

- **What this means for Freyja.** The arm loads from the whole-body simulation are now on the three axes the shoulder motors drive. It was a change of coordinates, so no model rebuild was needed. The shoulder's motor map now runs at 222 degrees per second with an empty hand and includes the walking loads.
- **Your condition: 222 on its own does not change the class of any shoulder motor.** The smallest motors that pass are the same at 332 and at 222. The small 69 mm motor you would want for pitch goes from 57 to 76 % over its limit at 332 to 5 to 18 % over at 222. That is close, and it is still a miss.
- **222 is one of two things the small motor needs.** With 222 and either half the payload (0.5 kg) or a kinder rule for short repeated peaks, the 69 mm motor passes on pitch, or misses by 1 % with the lossier cable. At 332 it fails by at least 34 % in both cases.
- **Walking asks more of the shoulder than the strokes we designed for,** by 5 % on pitch, 12 % on roll and 31 % on twist, with 1 kg.
- **The numbers that matter** (a motor passes at 100 % or less; each range is a cable path that passes on 90 % to 80 % of the power, which nobody has measured):

| | 332 empty | 222 empty |
|---|---|---|
| pitch, 69 mm motor (AKE60-8, 0.26 kg) | 157 to 176 % | 105 to 118 % |
| pitch, 87 mm motor (AKE80-8, 0.57 kg) | 88 to 93 % | 72 to 76 % |
| roll, 69 mm motor | 136 to 153 % | 136 to 153 % (set by the 1 kg load) |
| roll, 87 mm motor | 72 to 76 % | 60 to 64 % |
| twist, best design of the 2 December study, walking loads | 123 % | 119 % |
| elbow, largest torque with 1 kg, walking | not run with 1 kg | 8.37 N m, against 8.5 you approved |

- **Decision for you. The speed cut is reopened, by your own condition. What should it be?** I recommend keeping 222 as the least the motors must do, for now. If the 87 mm motor ends up on pitch, it also carries 332, so the headroom comes back at no cost. Going back to 332 today closes off the 69 mm motor before its two open numbers are known.
- **Changed without asking you, and easy to reverse: the pull held in the roll cable went from 280 to 320 N.** You approved 280. With 1 kg while walking the loop needs 313 N to stay tight on both sides, and 320 follows the rounding rule you approved with it. The coordinator made the call as one of the small ones you handed over.
- **What would change the picture.** A bench test of the cable path (at about 95 % the 69 mm motor just passes at 222, before its own spinning parts are counted), and CubeMars' answer on short repeated peaks.

![Pitch motor load at both speeds](memo161-assets/pitch-motor-load.png)

![Torque on each motor axis](memo161-assets/axis-torque.png)

## 1. The conversion

The model's shoulder has three hinges of its own. The motors drive adr-0025 D2's axes: pitch fixed in the chest, roll on it, twist along the upper arm. The drive map's own gimbal element already converts angle, speed and torque from the hinges to these axes, so the runs enter the map as cases at the hinges and no new conversion was written.

Check: on every kept sample of the 70 design runs, power is the same on both sets of axes to within 1e-9 W, and the turning moment the motor torques add up to is the model's to within 1e-9 N m (`tests/test_shoulder_arm_runs.py`). The gimbal is never near its singular pose in these movements.

The axes are the ones of 29 November. Your answer on whether they still stand is pending. If they change, only the conversion and the maps are redone; the simulations hold.

## 2. The runs

`analysis/shoulder_arm_runs.py` repeats memo 129p's five movements (reach, side lift, hand to face, overhead, wave), because that memo kept peaks only. Each is run once standing and at six moments of the stride at 0.5 m/s: 35 runs with 1 kg at 180 degrees per second, 35 empty at 222. All 70 finish and break no rule. One run repeated with the committed script came out identical, bit for bit. A further 20 runs at 332 (three moments) are for comparison only; she falls in one of them (side lift, first moment), as memo 129p found, and it is left out.

Peak torque, as a mean over 20 ms, in N m:

| | pitch | roll | twist |
|---|---|---|---|
| 1 kg at 180, design strokes | 10.3 | 15.6 | 6.0 |
| 1 kg at 180, standing | 7.9 | 12.6 | 6.7 |
| 1 kg at 180, walking | **10.8** | **17.4** | **7.9** |
| empty at 222, design strokes | 5.9 | 9.0 | 2.3 |
| empty at 222, standing | 4.6 | 7.0 | 3.0 |
| empty at 222, walking | 5.8 | 9.4 | 3.4 |
| empty at 332, design strokes | 8.7 | 13.3 | 3.2 |
| empty at 332, standing or walking | 11.3 | 13.0 | 5.9 |

Peak speed in the runs on pitch / roll / twist is 262 / 179 / 219 degrees per second with 1 kg and 324 / 213 / 267 empty at 222. The design strokes ask for more on pitch and twist (502 and 452 at 222), because they include poses where the motor axes turn faster than the arm.

## 3. The motor class

`analysis/shoulder_motor_class.py` puts every catalogue motor through the packaging screen's rules on pitch and roll, over one open cable whose ratio is limited by the smallest drum the rope allows, doubled by a stepped idler as in memos 152, 156 and 157.

- **Pitch.** The smallest diameter that passes is 79 mm (AK60-39, but it is 67 mm long and 0.75 kg), and the lightest flat one is 87 mm (AKE80-8). Both pass at both speeds. If the cable path passes on only 70 %, the 87 mm motor fails at 332 (103 %) and passes at 222 (81 %). That margin is the real gain of the cut under today's rules.
- **Roll.** The empty speed does not matter for the 69 mm motor: the 1 kg load at 180 sets it. The 87 mm motor passes at both speeds, but only with the stepped idler (113 to 127 % without it).
- **The second key.** With the 69 mm motor on pitch, at 90 % to 80 %:

| | 332 | 222 |
|---|---|---|
| today's rules, 1 kg | 157 to 176 % | 105 to 118 % |
| repeated peaks to 1.6 times the rating | 134 to 151 % | 92 to 101 % |
| 0.5 kg payload (strokes only) | 134 to 151 % | 87 to 92 % |
| today's rules with the motor's own spinning parts | 162 to 183 % | 109 to 123 % |
| without the stepped idler | 157 to 176 % | 149 to 168 % |

  The 1.6 is memo 157's trial value. Nobody has pulled that lever and no maker has confirmed it. At 222 the kinder rule with the spinning parts counted gives 92 to 102 %.
- **Memo 157's 215 degrees per second** was read off a line between two speeds with the kinder rule and 80 % cable efficiency. At 222 the same case gives 101 %, which agrees.
- **Twist.** On the design strokes, 222 is the first empty speed at which any concept of the yaw study passes: five do, the best at 94 % (32 mm across). The walking loads undo that. At 7.9 N m no concept passes at either speed (119 % at 222, 123 % at 332). The best concepts were not searched again for the new load; the peak rows of the existing ones were scaled.

## 4. The motor map

- The fit check of pitch and roll in the chest was rebuilt at 222. Pitch gains two passing motors (12, was 10); the motors the drive file reads are unchanged.
- The drive map holds four cases now: the two rows of strokes and the two sets of runs. Peak torque at the motor's side of the cable, over all four: pitch 13.1 N m (was 16.0), roll 16.7 (was 18.3), twist 7.9 (was 6.0). Pitch and roll drop because the slower empty arm lets the placed motors gear down further.
- **At 280 N the roll cable goes slack with 1 kg while walking.** The pair needs 300.3 N, and 312.6 N once the capstan's own loss is counted, which was already 3 N short before this memo. The preload is therefore 320 N, the next 10 N above, by memo 94b's rule. To reverse it, set the value in `drives/jnt.shoulder.yaml` back to 280 and rerun `fy drive map jnt.shoulder`; both preload tests then fail. The loop test's expected-failure mark (memo 111) is gone, because that test passes now.

## 5. The records

- adr-0025, Amendments: the empty speed row is 221.8 (your ruling), the runs join the demand, and your reopening condition is written down.
- adr-0008, Amendments: the elbow's design torque is 8.5 N m. The largest in these runs is 8.37, so the margin is 0.13 N m.
- adr-0053 and the upper arm's torque ceiling: elbow 34.0 N m (was 25.4), pitch 52.4 (64.0), roll 66.6 (73.2), twist 31.4 (24.1). The upper arm's structure must carry these.
- `docs/levers.md` is untouched. Its row still says the maps are at 331.8 until rerun; they are rerun now.
- The controller's own elbow limit is 13 N m, twice the old 6.3. It was left alone.

## 6. Choices, limits and mistakes

- **Chosen, not sourced:** the 20 ms mean (the controller's own rule for a held load), 401 samples per run, six moments of the stride 0.25 s apart, cable efficiency 70 to 95 %. None was tuned to a result.
- **Not covered:** 1.4 m/s walking, stumbles, the left arm, bodies that differ from the design, 332 with 1 kg, and whether any of these motors fits the chest with its cable (memos 152 and 156).
- **My mistakes.** The tests were written after the scripts, not before. My first class table left out the stepped idler, which made the 69 mm motor look far worse than memos 152 to 157 have it; I found it by comparing with them.
