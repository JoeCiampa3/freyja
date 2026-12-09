---
id: adr-0005
status: proposed
date: 2026-12-09
links: [adr-0009, adr-0035, adr-0040, adr-0047]
---
## Context

v1's torso is one 3-DOF lumbosacral joint (hinges `lsj_fe`, `lsj_lat`, `lsj_ax`), unlocked and actuated in gait; the thoracolumbar and cervicothoracic joints are rigid. The gait envelope carries three trunk modes (`sim/scripts/retarget.py`, `TRUNK_MODES`) and `sim/runs/ENVELOPE.md` says "no mode is the v1 headline". The roadmap node `rm.v1-trunk-modes-decided` asks this record for two things: the mode v1 walks in, picked from the envelope's modes, and the mode the lumbosacral hardware is sized for. It feeds `rm.v1-lsj-concept` and `rm.v1-lsj-actuator-map`.

The work behind this record is the research goal `dg-003-trunk` (`experiments/dg-003-trunk/report.md`, claims in `package/claims.md`, numbers in `package/data/modes.json`, memo 103). It recomputed the lumbosacral torques stride by stride from an export of the pipeline's pelvis motion (1285 Camargo strides, method A_filtered) and reproduced the pipeline on all three modes: rigid to 2e-5 N m against the exported torques, and every p95 and maximum of the committed extract (`sim/benchmarks/gait_extract.json`) to 0.0004 N m. A referee (Athena, three rounds) reran every script; her final verdicts on the claims this record uses are quoted where they are not "upheld".

**What the three modes do.** `rigid` locks all three hinges. `counter_rotate` moves the lateral and axial hinges to cancel the pelvis's roll and yaw and leaves the flexion hinge fixed. `first_harmonic` is a human-like reference: the trunk keeps the fraction of the pelvis's roll and yaw the trunk IMU measured (gain 0.63 and 0.76 at 1.6 m/s, lagging 116 and 65 degrees), flexion hinge fixed. So in all three the trunk pitches with the pelvis.

**Demand at the sizing speeds** (95th percentile over strides of the stride's peak torque, N m, flexion / lateral / axial; in brackets the maximum):

| mode | 1.4 m/s | 1.6 m/s | RMS at 1.6 m/s |
|---|---|---|---|
| rigid | 97.0 / 94.7 / 17.8 | 119.4 / 113.3 / 21.4 (144.6 / 168.0 / 46.7) | 33.2 / 43.6 / 7.2 |
| counter_rotate | 98.0 / 21.3 / 1.8 | 120.0 / 22.1 / 2.0 (142.5 / 72.7 / 5.7) | 33.5 / 8.0 / 0.7 |
| first_harmonic, median gain and lag | 99.1 / 30.0 / 4.8 | 120.8 / 38.0 / 5.4 (143.9 / 80.0 / 6.3) | 33.8 / 14.2 / 2.4 |

Static rows: standing 16.15 N m on the flexion hinge (`stand_static`); range-of-motion holds 78.05 / 48.66 / 0.06 N m (`rom_sweep`). Hinge motion in counter_rotate at 1.6 m/s: 13.9 and 19.3 degrees of swing and 1.62 and 1.68 rad/s (p95) on the lateral and axial hinges, inside the model's ranges and the AKH70-48's rated 2.93 rad/s.

**Against a rating.** adr-0009 D4's recurring-peak row is u = 1.5 x p95 / T_rep, and D6 defaults T_rep to the continuous rating [design] until a vendor states it. For one AKH70-48 (74 N m continuous, 222 N m peak) directly on each hinge at 1.6 m/s: rigid 2.42 / 2.30 / 0.43; counter_rotate 2.43 / 0.45 / 0.04; first_harmonic 2.45 / 0.77 / 0.11. The thermal row (1.25 x RMS / 74, no [design] default in it) is 0.56 / 0.74 / 0.12 rigid and 0.57 / 0.14 / 0.01 counter_rotate. Against the peak torque instead of T_rep every mode passes (largest 0.82), so the conclusion about the flexion hinge is exactly as strong as D6's default: it needs a T_rep of 181 N m today.

**The finding that this record does not decide.** The flexion hinge's 120 N m is mostly the cost of pitching the trunk with the pelvis: gravity alone gives 29.8 N m p95 at 1.6 m/s, gravity plus the pelvis's linear acceleration 58.8, and the pelvis's rotation takes it to 119.4. A model mode in which the flexion hinge holds the trunk's stride-mean pitch gives 55.5 N m (all three hinges holding, "level"), 57.3 N m (pitch held, human-like roll and yaw) and 62.9 N m (level at 80 % of the motion), with 6.9 degrees of flexion swing and 1.09 rad/s. No envelope mode moves the flexion hinge, so nothing independent checks these three rows, and their RMS (21.5 N m by the table's statistic) is 1.7 times the one published human table found (Sibson et al. 2024, Sci. Rep. 14:234, Table 4; read by the author only, the referee could not open it). The referee weakened the claim that proposed sizing on them, for those reasons and because a sizing row from a mode v1 does not walk in contradicts the walking mode.

## Decision

Proposed; Joe to accept, amend or decline each point.

**D1. v1 walks in `counter_rotate`.** The lateral and axial hinges cancel the pelvis's roll and yaw; the flexion hinge holds its standing angle.

**D2. The lumbosacral hardware is sized for the same mode, with the human-like reference as the margin on the two hinges that move.** The gait sizing row at 1.6 m/s is 120.8 / 38.0 / 5.4 N m p95 (maxima 143.9 / 80.0 / 6.3), the larger of `counter_rotate` and `first_harmonic` on each hinge, with the 1.4 m/s row 99.1 / 30.0 / 4.8. A real trunk will not cancel the pelvis exactly; the IMU reference is the repo's only measurement of what it keeps, and its quartile corners span 32.1 to 41.4 N m lateral and 4.3 to 7.6 N m axial. The static rows above enter adr-0009's rows as their own cases.

**D3. `rigid` is not a sizing case.** It stays in the envelope as the bracket it is now. No lumbosacral hardware is sized on its lateral or axial rows.

**D4. The flexion row is decided again when a pitch-holding mode exists in the pipeline.** Trigger: a mode in `sim/scripts/retarget.py` in which `lsj_fe` holds the trunk's stride-mean pitch, run on the Camargo strides, with its row in the extract. If that row confirms 55 to 63 N m, a new record moves both D1 and D2's flexion entry to it together. Until then `rm.v1-lsj-concept` carries the flexion demand as 120.8 N m with 55 to 63 N m as the unconfirmed alternative, and does not freeze the flexion actuator class on either.

## Consequences

- `sim/runs/ENVELOPE.md` and `sim/scripts/gait.py` say no mode is the headline; after acceptance the headline is `counter_rotate` (a builder change to the generated text's source, not made here).
- By adr-0009's default rule one AKH70-48 covers the lateral hinge (u 0.77) and the axial hinge (0.11; an AKH70-16 would sit at 0.31 on its 26 N m). The flexion hinge needs 2.45 units' worth of T_rep today, and 1.13 to 1.27 if D4's mode is confirmed. A two-actuator differential sharing flexion and lateral bending ((flexion ± lateral) / 2 each; an illustration of adr-0009 D2, not adr-0035's map) sits at u 1.31 and 1.22 today and 0.65 to 0.83 with the pitch held. The concept record chooses; this one only says the flexion class turns on D4.
- The range-of-motion flexion hold (78.05 N m) is 1.32 of one unit's continuous rating if held indefinitely. It is a posture case for adr-0009's thermal row with a stated duty, not a gait row.
- The rigid thoracolumbar joint carries 83.9 N m p95 in flexion at 1.6 m/s in this mode (37 N m with the pitch held): a load for `rm.v1-torso-structure`.
- adr-0047's hip move changes these rows by 1.2 N m at most (first-order check: the pelvis origin moved 13.47 mm on every stride; the retarget rerun of memo 104 will replace it).
- The hip goal's stride export used `counter_rotate`; the two goals are on the same mode.

## Rejected options, and why each one died

**Walk rigid.** The lateral hinge carries 113.3 N m p95 against 22.1 and 43.6 N m RMS against 8.0, five times the load for no function; thermal use 0.74 of an AKH70-48 against 0.14.

**Size on rigid as the conservative case.** It asks 179 and 170 N m of T_rep on flexion and lateral. D2's reference row already covers a trunk that keeps most of the pelvis's motion; rigid is beyond anything the hinges would be commanded to do.

**Walk in `first_harmonic`.** It is a diagnostic at an IMU's median gain and lag, with the lateral alignment its weakest axis (median correlation 0.70, `retarget.py`). It is the margin in D2, not a command.

**Size the flexion hinge on the pitch-holding rows now (62.9 / 38.6 / 5.9 N m).** This was the research goal's round-2 and round-3 answer. The referee weakened it twice: a model row with no independent check, 1.7 times the one human table in RMS, from a mode v1 cannot walk in. D4 keeps it as the alternative with a trigger.

**Decide on the goal ticket's own threshold (1.5 x p95 against the peak torque).** Every mode passes it, so it decides nothing; it was the ticket author's misreading of adr-0009 D4.
