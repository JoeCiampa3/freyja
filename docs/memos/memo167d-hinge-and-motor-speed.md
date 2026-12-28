STATE: base memo 167c | asked for by Joe 2026-12-28, no pull request | tests: none run, experiment files only | nothing in the sheet or model changed

# Memo 167d: the hinge halves the twist motor's speed, if the axes are chosen again around it

![Motor speeds](memo167d-assets/speeds.png)

## Decision summary

- **Yes, the hinge eats most of the gimbal multiplier.** With the hinge geared to roll and the axes chosen again, the twist motor's worst case falls from 2.04 times the arm's speed to 1.04, and pitch's from 2.27 to 1.48. No third motor is needed.
- **An off-the-shelf twist actuator comes into reach: CubeMars AK45-36** (55 mm across, 56.5 mm long, 0.35 kg). Twist needs 230 degrees per second; its rated speed is 240. On today's axes twist needs 452, or 388 with the slow-down.
- **Torque is the open point.** It is rated 8 N m, 24 at peak. The design strokes need 7.5 with the project's margin, so they pass. Walking with 1 kg needs 7.9, or 9.9 with the margin, which passes only if short peaks may go 24 % above the rating.
- **It fits the upper arm only if the shoulder joint moves in to 176 mm,** with about 1.5 to 3 mm to spare all round under a 5 mm skin.
- **The slow-down is no longer needed** in the design strokes: pitch stays under its 1.75 limit.
- **Without the hinge, new axes do not help.** The best fixed gimbal gets twist to 1.61 but then nearly locks up in other strokes.
- **Price:** the ribs go in 38 mm at worst (30 in memo 167c), and the shoulder is 20 / 29 / 29 mm off a human reaching / side / overhead (9 / 31 / 28). Side falls are still unsolved.

| Worst case, times the arm's speed | Twist | Pitch | Roll | Hinge |
|---|---|---|---|---|
| Today's axes, no hinge | 2.04 | 2.27 | 0.90 | none |
| Memo 167c's axes, hinge geared to roll | 1.65 | 1.77 | 0.74 | 0.39 |
| **New axes, hinge geared to roll** | **1.04** | **1.48** | **0.74** | **0.39** |
| New axes, hinge with its own motor | 1.00 | 1.40 | 0.72 | 0.80 |

**Decision for Joe:** none yet. I recommend carrying these axes as the hinge layout's axes, and asking CubeMars what short peaks the AK45-36 may repeat.

**What would change this:** a side fall that rules the hinge out, the joint staying at 192.5 mm, or a rule that peaks may never pass the rated torque.

## Findings

**1. Why it works.** A gimbal's motors race when the arm points near the pitch axis's line. The hinge turns the whole gimbal with the arm, so the arm stays further from that line in the strokes that matter. The new pitch axis points out to the side, 43 degrees up and 20 back. Its least angle to any direction she must reach is 26 degrees, as today, but the design strokes no longer pass near it.

**2. The strokes.** The multipliers come from the project's 47 design strokes (forward, back and side raises). Today's row reproduces memo 161's 2.27 and 502 and 452 degrees per second. The new row was computed two ways, with the same result to three decimals.
- I added 150 random strokes between directions she must reach. With the new geared axes the worst twist is 1.38 and 95 % stay below 0.82; about 1 in 100 pass what the AK45-36 can do. Those need a slow-down.
- In memo 161's simulated movements, walking included, twist peaks at 226 degrees per second empty and 185 with 1 kg (267 and 218 on today's axes).

**3. The actuator.** Numbers are from the repo's catalogue entry, at 24 V: 8 N m and 240 degrees per second rated, 312 with no load, 24 N m peak. Holding 1 kg in the worst pose takes 4.7 N m, 5.9 with margin: 74 % of the rating.
- Speed alone does not rescue the slimmer designs. In the 30 to 44 mm boxes no concept passes the walking loads at any twist speed I tried. The best stays at 119 %, because torque limits it.
- The twist torque does not change with the axes, because it acts about the upper arm's own line.

**4. Room.** At 176 mm the arm hangs centred on its joint. A round part on the twist axis can have a radius of 30.5 mm from 55 to 111 mm below the joint and 29 from 75 to 131; the actuator's is 27.5. At today's joint place the room study (memo 81) allows 44 mm across, 46 for a 35 mm length. Not counted: a housing, bearings, wiring, the elbow drive, and the pitch wheel's sweep through the top of the arm.

**5. The drive on the new axes.** One of two searches gave a sound layout: skin out 3 mm at worst, no directions lost, ribs in 35 mm standing and 38 at worst. It reaches 2 mm into the zone where parts are not allowed, and its fixed parts would stand 14 mm out if the skin did not move with the arm (6 in memo 167c). The second search was worse. Peak torques stay close to memo 167c's: with 1 kg, pitch 19.0 N m (16.6), and roll with hinge 33.5 (34.3).

## Limits

- Not reviewed. The parts were placed for this axis with the hinge on its own rule, then checked geared; placing them for the geared case may do better.
- The hinge's ratio (0.527) was fitted for memo 167c's axes and not fitted again.
- The arm's speed is 222 degrees per second. At 332, twist needs 344 and the AK45-36 fails.
- One of my choices: the search kept the arm at least 26 degrees from the pitch axis, today's figure.

Scripts in `experiments/dg-017-human-shoulder/package/scripts/`: `gimbal_speed.py`, `speed_moves.py`, `fit_axis.py`. Results in `package/data/in17/`: `gimbal_speed.json`, `coupled_loads-slow1.json`, `fit/hinge-in17-slow1-geared.json`.
