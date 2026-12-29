STATE: base c029da07 | brief none (project thread, 2026-12-29) | snapshot sha256:08f442c49af1 | tests: see the end | dirty no

# Memo 172b: a 270 mm upper arm, and the code that takes the shoulder from the bones

Follows memo 172. No brief; Joe's messages of 2026-12-29 in the project. Cloud, Opus. **The model, the sheet, the envelope and the CAD workbench are still unchanged.** They change
when the sheet does.

## Decision summary

- **You picked the 270 mm upper arm** (06:56 UTC), with the shoulder joint where the bones put it and the forearm as it is. The new body has it: her hands sit 7 mm higher and
  her torso doesn't move.
- **The twist motor is safe.** Walking with 1 kg, the twist load is 7.5 N·m at 255, 270 and 280 mm alike. The 21 % in memo 172 was the upper arm's own resistance to being swung end over end, which
  hardly loads the twist motor.
- **Pitch and roll go up about 3 %** against the sheet's 255 mm arm, on the same walks.
- **The motor's 61 mm core fits**, with 0.8 mm to spare. That is tight, and it doesn't include wires or the 13 mm side-fall pad.
- **The 280 mm arm is on file as a fallback**, with everything needed to go back to it (below, and a row in `docs/levers.md`).
- **The code can now read the shoulder from the bones and the skin depth by region.** It switches itself on only for the new body, so nothing the repo makes today has changed.

| | Sheet today, 255 mm | **270 mm** | 280 mm | Compare with |
|---|---|---|---|---|
| Upper arm against the average for women, 270 mm at 1.70 m | 5 % short | average | 4 % long | de Leva 1996, Table 4 |
| Twist, walking with 1 kg (N·m) | 7.53 | 7.54 | 7.54 | AK45-36: 8 rated |
| Pitch, same (N·m) | 17.7 | 18.3 | 18.7 | today's committed 17.7 |
| Roll, same (N·m) | 17.8 | 18.4 | 18.9 | today's committed 17.9 |
| Clear core for the twist motor (mm) | 61.7 | 61.8 | 61.5 | 61 needed |

**For you, when you are at your PC:** look at the 270 mm body in Blender. Please leave the sheet alone until I say the switch is ready.

**The sheet cells, for later.** These replace the table in memo 172.

| Cell | What | Now | Type |
|---|---|---|---|
| 'Design Inputs'!B25 | chest lean, standing (degrees) | 3.8 | 1.0 |
| 'MuJoCo Reference'!B55 | shoulder, forward of the neck joint (m) | formula, 0.0138 | -0.0076 |
| 'MuJoCo Reference'!D55 | shoulder, above the neck joint (m) | formula, -0.0776 | -0.0691 |
| 'MuJoCo Reference'!E55 | shoulder, sideways (m) | formula, 0.1925 | 0.1686 |
| 'MuJoCo Reference'!F55 | the same in the model's axes | formula on row 37 | =B55 |
| 'MuJoCo Reference'!G55 | the same in the model's axes | formula on row 37 | =-E55 |
| 'MuJoCo Reference'!H55 | the same in the model's axes | formula on row 37 | =D55 |
| 'BSIP Reference'!D10 | upper arm length (mm) | formula, 255.4 | 270 |

**What would change this:** you dislike the 270 mm body in Blender, or a measured shoulder position in a standing woman.

## Findings

Frame: the CAD workbench, mm: x forward, y up, z to her right, in the mesh's posture.

**1. The joint and the arm.** `data/skeleton/skeleton_refit.json`, run on the 270 mm body.

| | 270 mm body | 280 mm body (memo 172) |
|---|---|---|
| Shoulder joint | 24.5, 1365.5, 168.6 | 24.4, 1365.2, 168.6 |
| Elbow | 25.7, 1154.3, 337.2 | 25.5, 1147.0, 344.7 |
| Shoulder to elbow | 270.2 | 280.5 |
| Least room between any bone and the inner skin | 0.03 | 0.04 |
| Largest shift over five refits (forward, up, out) | 5.8, 8.3, 10.8 | 12.0, 8.5, 15.0 |

The forearm is 260.6 mm on both. De Leva's women have 264.3 mm at 173.5 cm, which is 259 mm at 1.70 m, so it stays.

**2. The joint is steadier in the repo than in the fit.** Tried with the neck joint 0.45 mm higher, which is where the new chest lean puts it, the fit gave a ball 2.9 mm away and an arm of 272.9 mm: the
collarbone and shoulder blade settle against other ribs. That is noise, well inside the 6 to 11 mm above. So the two heights the fit hangs on are now typed in `skeleton_refit_inputs.yaml`, and a test fails when
the repo's own have drifted 2 mm from them. Otherwise every small change of scale would have asked you for new sheet cells.

**3. The body.** The length comes from MakeHuman's own arm slider (`WEIGHTS["upper"]` in `analysis/makehuman_v4.py`), the one the October stretch used, with less of it.
Against the 280 mm body, 4146 points move, by 10.3 mm at most. The hands rise 7.3 mm, not 10, because the arm hangs at an angle in the mesh. No point within 120 mm of her midline moves and no face flips.

**4. Twist hardly depends on the upper arm.** Each walk was simulated once with today's model and controller; the same motion was then put through inverse dynamics on models with each arm length.
Today's length gives the committed peaks back (7.53, 17.7, 17.8 against 7.534, 17.73, 17.907). The controller itself was not run on the longer arms: its gates refuse a changed model, and I left that guard alone. So these
numbers assume the arm follows the same angles.

| Design strokes, against 255 mm | 270 mm | 280 mm |
|---|---|---|
| Pitch and roll, holding 1 kg | +3.3 % | +5.7 % |
| Pitch and roll, holding an empty arm level | +4.0 % | +6.9 % |
| Pitch and roll, 180 deg/s with 1 kg | +4.2 % | +7.3 % |
| Pitch and roll, 222 deg/s empty | +5.2 % | +9.0 % |
| Twist, holding | -0.3 % | -0.5 % |
| Twist, moving, worst | +1.4 % | +2.5 % |

**5. An artefact in the sheet.** The sheet scales all three inertias of the upper arm with length squared, the lengthwise one too (0.17 L squared, times the mass). A longer arm of the same mass and girth should not
get harder to twist about its own length. The effect is 0.0005 kg m² at 280 mm, too small to see in the twist loads. I changed nothing.

**6. The motor's core.** Radius of the largest circle on the arm's axis inside the regional inner skin, worst over 60 mm starting 50 mm below the joint: 61.8 mm at 270. At least 61 mm is clear from 20 to 155 mm below the
joint at 270, to 160 at 280 and to 145 at 255. A core moved off the axis but parallel to it could be about 69 mm.

**7. What the code does now.** Nothing here acts on the v3 body the repo still reads.
- `tools/envelope/bodies.py` and `arms.py`: the mesh's shoulder joint, elbow and wrist come from `skeleton_refit.json` when it was run on the body being read. Before, the joint was computed from the sheet's
  shoulder, so a sheet edit would have moved it on the mesh (memo 154).
- `tools/envelope/cover.py`: the depth by region on the envelope's grid. `ledger.py` and `masses.py` report the room under it next to the old 5 mm column. The room, fall, sensor and placement analyses ask one place for
  the inner skin.
- `data/skeleton/skeleton_refit_inputs.yaml` keeps the old joint, so the refit can't feed on its own answer.

**8. What the new skin depths and arms cost or give.** Usable room per part, from a full rebuild on a private copy of the sheet with the 270 mm cells typed in. Nothing of that rebuild is committed.

| Part | Today | New body and skin depths | Change |
|---|---|---|---|
| Chest | 14.39 l | 13.76 l | -4.4 % |
| Belly | 4.01 l | 3.84 l | -4.4 % |
| Pelvis | 5.10 l | 4.74 l | -7.1 % |
| Thigh, each | 5.57 l | 5.02 l | -9.9 % |
| Upper arm, each | 0.84 l | 1.13 l | +35 % |
| Forearm, each | 0.43 l | 0.59 l | +38 % |
| Hand, each | 0.12 l | 0.17 l | +43 % |
| Head and neck | 2.97 l | 2.84 l | -4.1 % |
| Shank, foot | 1.94, 0.37 l | 1.94, 0.37 l | 0, +1 % |

In the belly the wider waist gives 0.10 l and the thicker skin takes 0.28 l. The chest loses 0.19 l because the shoulder joint, where the arm's room starts, moved in; the rest is skin.

**9. Two things that will come up at the switch.**
- The envelope's trunk map puts the neck joint about 8 mm lower than the CAD workbench does. `analysis/shoulder_room.py` compares the two shoulders to 0.01 mm, and with the joint taken from the bones it will fail
  by that 8 mm. I will bring the number, not loosen the check.
- The upper arm now hangs from a point 24 mm nearer the midline. In the model's straight pose it presses into the side of the chest; the arm has to stand out about 15 degrees to clear it. The numbers
  follow in memo 172c.
- Putting her own vertebrae (T1 to L1) into the spine column moves the spine's reserved space. L2 to L5 stay a blend, because she has six lumbar vertebrae.

## The 280 mm arm, kept as a fallback

You asked for this to be logged. To go back to it:

| What | 280 mm value |
|---|---|
| Body | `WEIGHTS["upper"] = 0.381365` in `analysis/makehuman_v4.py`; also in the project files, `body-remodel/upper-arm-length/freyja-body-v4-upperarm280.obj` |
| Shoulder joint, elbow | 24.4, 1365.2, 168.6 and 25.5, 1147.0, 344.7; run `analysis/skeleton_refit.py` again to write them |
| Sheet | 'BSIP Reference'!D10 = 280.5, 'MuJoCo Reference'!B55 = -0.0075, D55 = -0.0697 for that ball by memo 172's method; recompute it from the placed neck joint first |
| Twist motor core | 61.5 mm, clear from 20 to 160 mm below the joint |
| Loads against 255 mm | pitch and roll +6 % walking with 1 kg, up to +9 % at 222 deg/s empty; twist the same |
| Against 270 mm | 10 mm more length for parts along the arm; hands 7 mm lower; 4 % over the average |

255 mm is on file the same way: weight 0.026058, core 61.7 mm.

## Choices I made

| Choice | Value | Why |
|---|---|---|
| Length the slider weight was solved for | 270.0 mm ball to elbow | your number; the refit then gives 270.2 |
| When the code takes the joint from the bones | only if `skeleton_refit.json` names the same body | v3 outputs stay byte for byte the same |
| Drift allowed between the typed heights and the repo's | 2 mm | 0.7 % of the span between them; the joint is good to 6 mm at best |
| Twist core window | 60 mm long from 50 mm below the joint | where the motor was sized to sit |

## Limits and mistakes

- Memo 172 listed sheet cells for 280 mm. They are out of date; use the table above.
- The coordinator told you her hands would sit 10 mm higher. It is 7 mm.
- The loads assume the arm moves the same way at every length. The controller's gates on the new model are still to run.
- I did not look at any picture of the body.

## Tests

First commit (the code): `fy test` ran 130 files (2329 passed, 3 failed, 13 skipped, 3 xfailed) and reused 157 (3005 tests). One failure was a stale inputs hash in `data/shoulder/motor_class.json`; rebuilt, and 33
files rerun (565 passed, 2 failed). Second commit (the 270 mm body): 84 files run (1602 passed, 4 failed, 6 skipped; 5718 s, 2 workers), 204 files (3745 tests) reused. Two of the four were `test_ui_library.py`,
because record 0065 was not staged yet; staged, all 10 pass. With this memo in place, 35 files rerun (584 passed, 3 failed,
2 skipped) and 253 files (4768 tests) reused; the third failure, `test_workbench.py`'s trace-rate readout, timed out while another run shared the 4 CPUs and passes alone. The two left are the known cloud font failures, `test_workbench.py` top-bar widths 1100 and 1280.
