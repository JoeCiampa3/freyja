---
id: adr-0049
status: accepted
date: 2026-12-13
links: [adr-0005, adr-0008, adr-0009, adr-0019, adr-0037, adr-0048]
---
## Context

Joe asked (2026-12-13) for the spine's three load numbers (forward/back bend, side bend, twist) to be rerun and locked, so that the Harmonia
spine fit-outs, which carry one deliberately oversized AKH70-48 per axis, can be replaced by actuators sized on real loads. The only numbers
until now were the sizing row of record 0005 (proposed on PR 100, dg-003): 120.8 / 38.0 / 5.4 N m at the 95th percentile of walking at
1.6 m/s. They are walking only, they predate records 0047 and 0048 (the hip moved forward) and the design-stance changes since, and every
pipeline mode held the lumbosacral flexion fixed, so the trunk pitched with the pelvis. Nothing covered bending toward the motion limits.
Joe's question on the thread was whether deep bending could need more than walking. It can.

This record is the spine's load basis, the analogue of record 0008 for the elbow: which cases, from what source, with what statistic and
recurrence. It does not choose the walking trunk mode (record 0005's question) or any actuator (a later Harmonia fit-out choice). The
numbers are in `sim/benchmarks/spine_articulation.json` and `sim/benchmarks/spine_gait.json` (`sim/scripts/spine_loads.py`), read by
memo 117 and memo 117b.

The model lumps the spine into the lumbosacral joint (three hinges, flexion 69.9 / extension 40 / lateral 36.3 / axial 38.5 degrees, the
sheet's whole-spine ranges), a free thoracolumbar joint and a free cervical joint. Its lumbosacral moment is the moment the whole column
must carry at its base, whatever the spine's mechanism turns out to be; the thoracolumbar moment is the one at the T12/L1 junction. Mass
carried above the lumbosacral joint: 29.3 kg.

## Decision

Accepted by Joe on 2026-12-13 (project thread, memo 117's four recommendations), with the walking sizing speed set to 1.4 m/s the same day (D1(a)).

**D1. Cases.** Three families, every one evaluated at the lumbosacral (sizing) and thoracolumbar (structure) joints:

(a) *Walking.* The gait pipeline's retargeted Camargo strides (walk_treadmill, every subject-stride, design stance) at 1.4 m/s, in
the trunk modes `counter_rotate`, `first_harmonic` (T3c.2 median, the human-like margin record 0005 used) and `hold_pitch` (new in memo 117:
the three lumbosacral hinges hold the trunk at its stride-mean pitch, no roll or yaw). 1.4 m/s is v1's fastest design walk (Joe, 2026-12-13:
1.6 m/s retired from the design envelope, `docs/levers.md`, Pulled); the 1.6 m/s rows stay computed in `spine_gait.json` as a reference, not
for sizing. 0.5 m/s stays an acceptance speed.

(b) *Bending holds.* Static, the pelvis prescribed, no ground. The trunk leans forward by up to 90 degrees (horizontal), the lumbosacral
flexion taking 69.9/90 of it and the pelvis turning about the hips by the rest; back to the extension limit; side bend and twist to their
limits. Three arm poses: hanging; both arms reaching forward, 90 degrees from hanging (clipped at the shoulder limit), with the design
payload of record 0008 (1.0 kg) in each hand; the right arm out to the side with the payload, the left hanging. The sizing set is the
single-axis holds (one of lean, side bend and twist away from zero). The combined corners (full lean, side bend and twist together) are
reported as a check, not sized on.

(c) *Bending moves.* Minimum-jerk moves (Flash and Hogan 1985) from upright to each single-axis limit and back, and side bend and twist
while bent horizontal, at Joe's two speeds (memo 117 card, 2026-12-13): brisk, 1 s with empty hands; calm, 2 s reaching with the payload.

**D2. Statistic and recurrence.** Walking enters as adr-0009 D4's recurring rows: the 95th percentile across subject-strides of each stride's
peak for the recurring-peak row, the maximum for the tail row. A bending case is a single designed trial: its peak is its 95th percentile
and its maximum (adr-0009 D1). Bending moves and holds are **recurring** [design: Freyja bends and reaches many times a day; record 0019
counts 200 arm payload lifts a day, so the same count for bending is above adr-0009's 10^4 rare limit within months]. A hold is a
continuous case for adr-0009's thermal row; its share of powered time is set when the actuator is selected [design; open, see consequences].

**D3. The rows today** (N m at the lumbosacral joint, about the model's hinge axes; walking from `sim/benchmarks/spine_gait.json`,
memo 117b, 469 subject-strides at 1.4 m/s):

| axis | walking 1.4 m/s p95 (max) | bending hold, empty / payload | bending move, brisk / calm with payload | governs |
|---|---|---|---|---|
| forward/back (flexion) | 84.5 (106.9) counter_rotate, 85.8 (108.3) first_harmonic, 41.4 (49.8) `hold_pitch` | 92.7 / 125.0 | 128.3 / 142.7 | bending move (payload) |
| side bend | 21.0 (27.9) counter_rotate, 30.6 (36.0) first_harmonic, 18.9 (28.0) `hold_pitch` | 48.3 / 65.6 (arm out to the side) | 60.1 / 62.8 | bending |
| twist | 0.59 (0.86) counter_rotate, 2.39 (3.15) first_harmonic, 0.59 (0.84) `hold_pitch` | 0.1 / 16.3 (side-bent, reaching with payload) | 1.7 / 16.9 | bending with payload |

Extension: hold 54.3 N m (empty, at the 40 degree limit), brisk move 66.3. Combined corners (check only): 125.2 / 73.8 / 18.0. Peak joint
speeds in the moves: 2.29 rad/s flexion (brisk forward bend), 1.19 side bend, 1.26 twist; walking reaches 1.43 and 1.37 rad/s on the side
and twist hinges (counter_rotate, p95). Thoracolumbar (T12/L1): 87.8 N m flexion hold with payload, 54.5 walking p95 (counter_rotate).
Reference only, 1.6 m/s p95 (max): flexion 108.0 (149.4) / 109.0 (148.1) / 44.2 (84.5), side bend 23.7 / 38.2 / 21.4, twist 0.66 / 2.42 / 0.65
(counter_rotate / first_harmonic / hold_pitch).

**D4. The flexion row's walking entry is fixed by memo 117b.** Record 0005 D4's trigger is met by `hold_pitch`: its 95th percentile at
1.4 m/s, 41.4 N m (max 49.8, 469 subject-strides, `spine_gait.json`; 44.2 at 1.6 m/s), replaces the 55 to 63 N m model estimate in record 0005's discussion. Because the bending moves govern the flexion axis either way,
the choice of walking mode no longer sets the flexion actuator's class; it sets its fatigue and thermal duty.

**D5. Not in this basis.** Falls and stumbles (record 0037's basis, its own cases), lifting more than the 1 kg design payload per hand,
sit-to-stand, arm swing while walking, any lean past horizontal (the static moment falls past it), running.

## Consequences

- Every spine axis is now set by bending, not walking: flexion by about 70 % (142.7 against 84.5), side bend by 2.1 to 3.1 times, and twist
  from about 2 to about 17 N m. The twist load comes from the arms' weight off the spine's long axis when side-bent and reaching, not from
  twisting itself (a brisk empty twist needs 1.7 N m).
- Against record 0005's row (120.8 / 38.0 / 5.4): flexion +18 %, side bend +65 %, twist about three times. The Harmonia fit-outs' AKH70-48 per
  axis is still a deliberate over-approximation on the two smaller axes; this record does not size anything.
- With adr-0009 D4's factor 1.5 on the recurring-peak row, the flexion demand is 214 N m of T_rep from the calm payload bend, against 127
  from walking at 1.4 m/s (162 at 1.6). Whether the payload bend is recurring is the lever that moves the flexion size most (D2).
- The same holds put 88 N m through the T12/L1 junction in flexion: a load for `rm.v1-torso-structure` and for the junction's design.
- The hip carries the trunk in the forward bend as well; its bending rows are not computed here (the pelvis is prescribed).
- Open: the share of powered time for holds and the daily count of bends (adr-0009 D5b, c); whether the combined corners should size.

## Rejected options, and why each one died

**Size on walking only (record 0005's row).** Bending exceeds it on every axis.

**Size on the combined corners.** Full lean, full side bend and full twist at once is beyond anything Freyja is asked to do, and it adds 0.2 to
12 % over the single-axis rows; it stays a check.

**Hold the pelvis still while bending.** The lumbosacral joint's 69.9 degrees cannot bring the trunk to horizontal alone; humans bend at the
hips as well, and the static moment is the same for any split, so the split only changes the inertia slightly.

**A fast 0.7 s bend.** Offered on the card; Joe chose 1 s and 2 s.

**Size walking at 1.6 m/s.** Joe retired it on 2026-12-13: 1.4 m/s covers normal indoor walking, and 1.6 constrained the whole body for
little benefit. Here it would not change any governing row.
