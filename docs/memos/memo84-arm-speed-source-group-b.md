STATE: base 50c88868e5e8 | brief architecture sha256:cbb8d3e98538, ariadne sha256:bb73f457593c | snapshot sha256:492fe816e6d8 | tests 3150/3154 | dirty yes

(dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. `fy state` reported the full suite run on this tree content without repeating it (tree key 3cb40ddb7ac2): 3125 passed, 29 skipped, 1 xfailed in 1031.85 s under `fy test`; 3150/3154 as `fy state` counts, the 25 `inputs` tests not run again because their inputs are unchanged since they last passed; one strict xfail, memo 81's G-A2.)

# Memo 84: arm speed source brief, Amendment 1, Group B: the yaw screen at the sourced basis

Brief: `docs/briefs/ariadne/arm-speed-source-brief.md`, sha256 `bb73f457593c…`, matching the prompt's BB73F457593C (LF), Amendment 1. Group B (T4 to T6), Checkpoint B.

Nothing changed in the model, sheet, template, `pre_processor`, `tools/envelope/`, any registry, decision record, roadmap node or thread record. Nothing is stamped. The packaging rerun for pitch and roll is not done (decision 5); its numbers below are report-only, from a scratch script that writes nothing.

Commits:
- 06a313b: T4 and T5 (one commit, coupled: the demand change and what it stales). The sourced rows in `demand.yaml#/speed/family`, `demand.json` regenerated, `tests/test_demand_sourced_rows.py` (G-B1); `packaging.json` and `yaw_concepts.json` regenerated for their inputs line only.
- 50c8886: T6. `analysis/yaw_concepts.py` reads its basis, information bases and two sensitivities from `data/shoulder/inputs/yaw_concepts.yaml` (`yaw-concepts-inputs/2`, output `yaw-concepts/2`, CONVENTIONS rows in the same commit); three Parker K044 entries in `catalog/actuators/` with their index rows; `analysis/arm_speed_sources.py` finds memo 82's 540 deg/s row by speed and payload; `packaging.json` regenerated because the catalog grew (no verdict moved).
- Then this memo with `docs/STATE.md`.

## Decision summary

- **No yaw concept passes at the sourced basis (180 deg/s with 1 kg; 331.8 deg/s unloaded), in any box, or under either sensitivity.** 0 of 195 at the basis, 0 under S-H, 0 of 12 at S-D45, 0 at S-D45 with S-H. Memo 82's 180 / 540 is reproduced as information: 0 pass there too.
- **The closest is now K032100 + GP 32 HP 79:1 (3 stages), Ø32 box, f 0.5: worst u 1.25** (memo 82's closest in that box: the 51:1 at 1.75). It fails two rows:
  - the gear input at 331.8 deg/s turns at 10,013 rpm against maxon's 8000 rpm (u 1.25);
  - the motor peak at 180 deg/s with 1 kg (u 1.13), with T_rep = T_cont (adr-0009 D6).
  Both limits are defaults, not published maxima. maxon prints only a continuous input speed; Parker prints no repeated peak.
- **Why the K032100 + 3-stage GP 32 HP pair has no ratio that works** (η 0.70): the loaded peak needs N ≥ 89.4; the 331.8 deg/s input speed needs N ≤ 63.4; the static hold on the motor needs N ≥ 70.5. The window is empty. At 540 it was emptier (N ≤ 38.9).
- **The sourced row helps, but not enough.** 5 of 195 concepts score lower than at 180 / 540; 190 are unchanged; none score higher. 183 of 195 bind on the motor peak at the loaded 180 row, which the unloaded row does not touch. 9 more bind on the reducer's rated torque against the 5.92 N·m static hold, which does not depend on speed at all.
- **S-H (the hold carried by a brake) can't change a K032 verdict.** With T_rep = T_cont, the motor-peak row it keeps is 1.27 × the continuous row it drops (7.51 / 5.92 N·m). maxon publishes no repeated peak, so the hold is still checked against the rated torque. Only the 9 CSF-8 concepts improve, the best to 1.57 (K032050 + CSF-8 100:1, Ø44: reducer peak 7.51 N·m against 4.8).
- **S-D45 adds nothing.** The Ø45 box is 97.67 mm long (44.33 to 142.0 mm below the SJC), and it touches the profile: radial margin 0.00 mm at the profile's 0.01 mm resolution. Only the 12.7 mm K044050 fits it. The 3-stage GP 32 HP (55.0 mm) does not, since half the box is 48.8 mm. Best: 1.88 (K044050 + GP 32 HP 33:1, reducer peak); with S-H, 1.57 (K044050 + CSF-8 100:1).
- **Pitch and roll get better at the sourced row** (report only). Of pitch's 9 top-three entries, 7 fail at 180 / 540; all 7 pass at 180 / 331.8 (u 0.61 to 0.71, from 1.02 to 1.18). Roll's 3 pass at both (u now 0.31 to 0.54).
- **Decisions for you** (recommendation first):
  1. **Ask the vendors for the two defaults that bind.** Recommended: Parker's repeated-peak (duty) torque for the K032100, and maxon's maximum intermittent input speed for the GP 32 HP. With both, two concepts pass with no new hardware:
     - the 79:1 passes with no brake if T_rep ≥ 0.135 N·m and the input allows ≥ 10,013 rpm;
     - the 51:1 passes with a brake (S-H) if T_rep ≥ 0.210 N·m (Parker's p. 9 peak is 0.28). Its worst row would then be the reducer peak, at 0.94.
  2. **Ø45 and the K044:** stop there (recommended). No concept passes at Ø45, even with S-H, and the box has no radial margin.
  3. **The pitch and roll packaging rerun at 180 / 331.8** (decision 5, a later brief): worth doing. It moves 7 pitch entries from fail to pass.
  4. Sign off the gate table.
- **What would change this:**
  - a vendor T_rep for the K032 or a maximum input speed for the GP 32 HP (above);
  - a lower loaded row, since 180 deg/s with 1 kg is [design] and binds 192 of 195 concepts;
  - a duty cycle, which would let S-H drop the motor's continuous row on evidence rather than by sensitivity.

## Gates (Group B)

| Gate | Result | Numbers |
|---|---|---|
| G-B1 the demand rows | pass | `tests/test_demand_sourced_rows.py` (06a313b). The family is 180, 221.8, 331.8, 360, 540, 720, and each sourced value equals its closed form by address to 1e-9. Every existing D1 / D3 / D4 row is byte-identical, matched by key, to `d1` and `d3` run on the old family: 1128 trials, 188 kinematics rows, every sample. The new rows follow the closed form: D1 is linear in ω; T = 1.875 × A / ω; 12 random trials are recomputed through `Stroke` and `_peaks`. |
| G-B2 the basis is the inputs file's | pass | Setting the inputs file's basis to [basis_loaded, info_unloaded_540] moves the inputs hash. Each concept's basis verdict (pass, worst u, row, at) then equals its committed `memo82_180_540` information verdict, and its S-H basis equals its S-H information. Nothing else moves: every row's utilisations, the demand rows' numbers, boxes, candidates, stack lines, arm inertia, information block and elbow demand. Verdicts moved: 5 of 195 basis concepts, 0 of 12 S-D45 (every S-D45 concept binds at the loaded row; finding 6). |
| G-B3 S-D45's box and the K044 | pass | `d45_box` (yaw_room's `samples` then `boxes` over the committed profile from the stage face to the elbow zone, at the profile's step) reproduces every committed Group A a2 baseline box, Ø30 to Ø44, in all four zones (overall, above, through, below) to the printed value. At Ø45 it gives s 80.33 to 178.0, 97.67 mm. Each K044's O.D., length, mass, rated torque and rotor inertia equal its entry; the speed limit is min(10,000, 48000 / (√2 K_e)). K044050's rated torque 0.18 → 0.36 moves the hash and the rows of K044050's S-D45 concepts only; the basis screen does not move. |
| G-B4 S-H, synthetic | pass | A reducer rated 4 N·m with an 8 N·m repeated peak, under a 5 N·m hold: fails the basis on reducer_cont (u 1.25 = 5 / 4), passes S-H (reducer_hold 0.625 = 5 / 8), with motor_cont and reducer_cont dropped and 20.0 mm unused. A motor failing only its continuous row passes S-H; one failing its peak row fails both. |
| G-B5 hashing, determinism | pass | G-H1 runs on `yaw_concepts`, with its new addresses (the rows, basis, information bases, the S-D45 and S-H entries, `yaw_room.json#/values/station_step_mm`): unread edits leave the hash, every read address moves it. Two builds are byte-identical and equal the committed file, for `yaw_concepts.json` and `demand.json`. `packaging.json`'s committed hash equals a fresh one. |

Joe signs off this table.

## The trade table at the sourced basis

### Demand (by address, `data/shoulder/demand.json`, axis 3)

| Row | Swing peak, N·m | T_out_pk = 1.25 × | Static (1 kg) | T_out_cont = 1.25 × | ω_out, rad/s |
|---|---|---|---|---|---|
| 180 deg/s, 1 kg (**basis**) | 6.0102 | 7.5128 | 4.7392 | 5.9240 | 7.171 |
| 331.8 deg/s, unloaded (**basis**, R2) | 3.1900 | 3.9875 | 4.7392 | 5.9240 | 13.219 |
| 540 deg/s, unloaded (information) | 5.7587 | 7.1983 | 4.7392 | 5.9240 | 21.513 |
| 360 deg/s, 1 kg (information) | 9.8252 | 12.2814 | 4.7392 | 5.9240 | 14.342 |
| 221.8 deg/s, unloaded (information, R1) | 2.3282 | 2.9103 | 4.7392 | 5.9240 | 8.836 |

- The unloaded 331.8 row's peak torque (3.99 N·m) is below the continuous hold (5.92 N·m). That is why the continuous rows, not the peak rows, set the unloaded verdicts.

### Per box (0 pass in every box)

| Yaw box (Group A, baseline) | Closest concept | Worst u (row, at) | Memo 82 (180 / 540) | Length, mass, unused | Elbow left at the concept's lower end |
|---|---|---|---|---|---|
| Ø30 × 113.7 | none fits | n/a | n/a | n/a | n/a |
| Ø32 × 112.7 | K032100 + GP 32 HP 79:1, f 0.5 | **1.25** (reducer speed, 331.8) | 2.04 (reducer speed, 540) | 102.6 mm, 333 g, 10.1 mm | Ø36 × 37 (150 to 187 mm below the SJC) |
| Ø34 to Ø42 | K032100 + GP 32 HP 33:1, f 0.5 | 2.52 (motor peak, 180 loaded) | 2.52, the same | 95.9 mm, 298 g, 5.8 to 13.8 mm | Ø36 × 37 (150 to 187) |
| Ø44 × 100.7 | RI30 or K032050 + CSF-8 100:1, f 0.5 (tied) | 2.47 (reducer cont, 180 loaded) | 2.47, the same | 59.5 mm, 160 g, 41.2 mm (RI30); 80.4 mm, 190 g, 20.3 mm (K032050) | Ø44 × 62 (110 to 172) (RI30); Ø44 × 42 (130 to 172) (K032050) |
| Ø45 × 97.67 (S-D45) | K044050 + GP 32 HP 33:1, f 0.5 | 1.88 (reducer peak, 180 loaded) | 1.88, the same | 86.7 mm, 278 g, 11.0 mm | not computed (the elbow room is for the baseline boxes) |

- Ø44: memo 82 named the K032050 at 2.47. The RI30 now ties it: memo 82's 540 row failed the RI30 harder on motor speed, and at 331.8 both bind on the same reducer row. The file lists the RI30 first by id.

### Every failing basis row of the closest concepts (u − 1, %)

| Box | Concept | 180 deg/s, 1 kg | 331.8 deg/s, unloaded |
|---|---|---|---|
| Ø32 | K032100 + GP 32 HP 79:1 | motor peak +12.7 | reducer speed +25.2 |
| Ø32 | K032100 + GP 32 HP 103:1 | none (worst 0.94, reducer peak) | reducer speed +61.7, motor speed +5.6 |
| Ø32 | K032050 + GP 32 HP 103:1 | motor cont +3.2, motor peak +30.9 | motor cont +3.2, motor speed +3.5, reducer speed +61.7 |
| Ø34 to Ø42 | K032100 + GP 32 HP 33:1 | motor cont +99.1, motor peak +152.5, reducer cont +48.1, reducer peak +87.8 | motor cont +99.1, motor peak +34.0, reducer cont +48.1 |
| Ø44 | RI30 + CSF-8 100:1 | motor cont +11.3, motor peak +41.2, motor speed +9.7, reducer cont +146.8, reducer peak +56.5 | motor cont +11.3, motor speed +102.3, reducer cont +146.8, reducer speed +48.5 |
| Ø44 | K032050 + CSF-8 100:1 | motor cont +5.8, motor peak +34.2, reducer cont +146.8, reducer peak +56.5 | motor cont +5.8, motor speed +1.0, reducer cont +146.8, reducer speed +48.5 |

### Memo 82's closest concept, K032100 + GP 32 HP 51:1 (3 stages), Ø32, f 0.5, on every row

| Row | motor cont | motor peak | motor speed | reducer cont | reducer peak | reducer speed |
|---|---|---|---|---|---|---|
| 180 deg/s, 1 kg (basis) | **1.3763** | **1.7454** | 0.2864 | 0.7405 | 0.9391 | 0.4386 |
| 331.8 deg/s, unloaded (basis) | **1.3763** | 0.9264 | 0.5279 | 0.7405 | 0.4984 | 0.8085 |
| 540 deg/s, unloaded (memo 82) | **1.3763** | **1.6723** | 0.8591 | 0.7405 | 0.8998 | **1.3159** |
| 360 deg/s, 1 kg | **1.3763** | **2.8533** | 0.5728 | 0.7405 | **1.5352** | 0.8773 |
| 221.8 deg/s, unloaded | **1.3763** | 0.6761 | 0.3529 | 0.7405 | 0.3638 | 0.5405 |

- **Binding at 540 and no longer at 331.8:** the reducer input speed (1.3159 → 0.8085; 10,527 → 6,468 rpm) and the unloaded motor peak (1.6723 → 0.9264).
- **Not dependent on the speed row:** motor cont (1.3763) and reducer cont (0.7405). Both come from the 5.92 N·m static hold, which is the same in every row.
- **Still binding at the basis:** motor peak at 180 deg/s with 1 kg (1.7454: 0.209 N·m at the motor against T_rep = T_cont = 0.12) and motor cont (1.3763).
- Worst u: 1.7454 at the basis, the same as at memo 82's basis. The loaded row binds both times.
- The 103:1 sibling passes the loaded row (worst 0.94) and fails only at 331.8, on speed (12,940 rpm at the gear input; u 1.6175). Its unloaded limit is memo 83's 205.13 deg/s. At R1 (221.8) its reducer speed u is 1.0813 = 221.8 / 205.13.
- The 79:1 is the only concept that passes the R1 row (221.8 unloaded) on its own: worst 0.889 (motor cont).

### The requirement at the new basis (memo arithmetic, η 0.70, K032100 T_cont 0.12 N·m, maxon 8000 rpm)

- Loaded peak: 7.5128 / (0.70 N) ≤ 0.12 → N ≥ 89.4.
- Hold on the motor: 5.9240 / (0.70 N) ≤ 0.12 → N ≥ 70.5.
- Gear input at 331.8: N × 13.219 rad/s ≤ 8000 rpm → N ≤ 63.4 (at 540: N ≤ 38.9).
- With S-H and Parker's T_rep, the bound becomes T_rep ≥ 7.5128 / (0.70 N): 0.169 N·m at N = 63.4. The 51:1 needs 0.2095.
- An actuator with no reducer speed limit needs about 3,787 rpm at N = 30 for 331.8 deg/s (13.219 × 30 rad/s).

## S-H: the hold carried by a brake

- **Rule** (from the inputs file): drop motor_cont. Keep the peak rows. Check the reducer's hold against its repeated-peak torque where published, else its rated torque (reducer_hold). The brake is not sized; each concept reports its unused length.
- **The motor's continuous duty is unchecked under S-H** until a duty cycle exists (adr-0009's recurrence class).
- **Passing: 0** (basis); 0 at 180 / 540. No concept passes under S-H that failed at the basis.
- **Where the others still fail.** S-H lowers the worst u of 9 of 195 concepts, all on the CSF-8, since only HD publishes a repeated peak:

| Concept (Ø44, f 0.5) | Basis worst | S-H worst (row, at) |
|---|---|---|
| K032050 or K032100 + CSF-8 100:1 | 2.4683 (reducer cont) | 1.5652 (reducer peak, 180 loaded) |
| RI30 + CSF-8 100:1 | 2.4683 | 2.0229 (motor speed, 331.8) |
| K032100 + CSF-8 50:1 | 3.2911 | 2.2766 (reducer peak) |
| K032050 + CSF-8 50:1 | 3.2911 | 2.6831 (motor peak) |
| RI30 + CSF-8 50:1 | 3.2911 | 2.8244 (motor peak) |
| K032100 + CSF-8 30:1 | 6.5822 | 4.1738 (reducer peak) |
| K032050 + CSF-8 30:1 | 6.5822 | 4.4719 (motor peak) |
| RI30 + CSF-8 30:1 | 6.5822 | 4.7073 (motor peak) |

- **Every other box's closest concept is unchanged by S-H:**
  - Ø32: 79:1 at 1.2517 (reducer speed, 331.8);
  - Ø34 to Ø42: 33:1 at 2.5248 (motor peak, 180 loaded).
- **Why S-H can't move a K032 verdict:** under T_rep = T_cont, motor_peak / motor_cont = T_out_pk / T_out_cont = 7.5128 / 5.9240 = 1.268 at the loaded row. Every concept that fails its continuous row fails its peak row by more.
- **Unused length (room for a brake):**
  - Ø32: 10.07 mm for the K032100 + GP 32 HP 3-stage set;
  - Ø44: 20.27 mm for K032050 + CSF-8, 41.17 mm for RI30 + CSF-8, 7.57 mm for K032100 + CSF-8;
  - Ø45: 13.77 mm for K044050 + CSF-8.

## S-D45: a Ø45 box with Parker's K044

- **The box** (`yaw_room.boxes` over `yaw_room.json#/profile`, stage face to the elbow zone at the profile's 1 mm step, as Group A's a2 baseline):
  - overall and through: s 80.33 to 178.0, **97.67 mm**, 44.33 to 142.0 mm below the SJC;
  - above the pinch: 29.67 mm; below it: 48.0 mm (94 to 142).
- **Radial margin 0.00 mm.** The profile's r_box is 22.50 mm exactly from 120 to 142 mm below the SJC (s 156 to 178), at its 0.01 mm resolution, and drops to 22.42 at 143.
  - Memo 82 finding 5's "Ø45.0 from 84 to 144 mm" was a coarser reading of the same profile. Down to 84 mm below the SJC, r_box is 22.52 or more.
- **Motors** (entered as the K032s were: `actuator-spec/v1`, 7Y winding, Parker K Series catalog pp. 6, 10, 14):

| Entry | Stack, mm | Length, mm | T_r / T_cs / T_pk, N·m | Mass, g | Fits Ø45 × 97.67 |
|---|---|---|---|---|---|
| K044050 | 12.7 | 38.4 | 0.18 / 0.21 / 0.42 | 100 | yes, at f 0.5 (motor ≤ 48.8) |
| K044100 | 25.4 | 51.1 | 0.29 / 0.36 / 0.72 | 220 | no: 51.1 > 48.8 at f 0.5; at f 0.3 to 0.4 no reducer fits |
| K044200 | 50.8 | 76.5 | 0.40 / 0.59 / 1.2 | 400 | no |

- **Reducers that fit Ø45:** CSF-8 (envelope 43.42), GP 32 HP and GP 42 C by diameter. By length at f 0.5, only the GP 32 HP 2-stage, GP 42 C 1-stage and CSF-8 fit; the 3-stage GP 32 HP (55.0 mm) does not.
- **12 concepts, 0 pass**, at the basis, at 180 / 540, and with S-H. All 12 bind at the 180 deg/s loaded row (so the basis edit in G-B2 moves none):
  - best at the basis: K044050 + GP 32 HP 33:1, f 0.5, 1.8782 (reducer peak: 7.51 N·m against 4.0). Motor peak 1.6832, motor cont 1.3272, reducer cont 1.481;
  - CSF-8 100:1: 2.4683 (reducer cont). Under S-H it falls to 1.5652 (reducer peak), with the 331.8 row at motor speed 1.2623 and reducer speed 1.4851.
- **The K044's gain over the K032 is wasted here.** Its 0.18 N·m (12.7 mm stack) is 1.5 × the K032100's 0.12, but the Ø45 box is 15 mm shorter than Ø32's. That excludes the 8 N·m 3-stage GP 32 HP, so the reducer binds.

## Pitch and roll at the sourced row (report only)

`analysis/shoulder_packaging.py`'s own `build_screen` and `speed_sensitivity`, with the sensitivity pairs set to (180, 331.8) beside the committed (180, 540) and (360, 540), for the top three screened entries of each governing option. The scratch script reproduces every committed (180, 540) and (360, 540) value exactly. 41 s; writes nothing.

| Option (axis) | Entry | 180 / 540 | 180 / 331.8 |
|---|---|---|---|
| direct (pitch) | AK10-9 v2, v3, AKA10-9 | 1.1798 fail (envelope) | 0.7135 pass |
| stage (pitch) | RI115 connector, welded | 1.0161 fail (envelope) | 0.6145 pass |
| stage (pitch) | AK10-9 v2 | 0.8920 pass | 0.5442 pass |
| Bowden, r 29.33, μ 0.1 (pitch) | AKE90-8 | 0.7199 pass | 0.4388 pass |
| Bowden, r 29.33, μ 0.1 (pitch) | AK10-9 v2, v3 | 1.0586 fail (envelope) | 0.6200 pass |
| Bowden, r 29.33, μ 0.1 (roll) | AKE90-8 | 0.5184 pass | 0.3138 pass |
| Bowden, r 29.33, μ 0.1 (roll) | AK10-9 v2, v3 | 0.9081 pass | 0.5419 pass |

- **Pitch improves:** 7 of its 9 top-three entries fail at 180 / 540, and all pass at 180 / 331.8.
- **Roll is unchanged in verdict** (all pass) and lower in u.
- No verdict worsens.
- The committed `packaging.json` verdicts are unchanged by this group. Its rows stay 360 / 720 as authored, and the K044s are listed but not screened, like the K032s.

## Findings

1. **No concept passes at the sourced basis, under S-H or at S-D45.** Numbers above.
2. **The two rows that bind the closest concepts are defaults:**
   - T_rep = T_cont for the K032 (adr-0009 D6; Parker prints a peak, 0.28 N·m for the K032100 on p. 9, and no duty);
   - maxon's 8000 rpm, printed as a continuous input speed, used as the limit because no maximum is published (`source_needed` in the reducer entry).
   Vendor values for either could move the 79:1 or the 51:1 (with S-H) to a pass (decision 1).
3. **The loaded 180 deg/s row, not the unloaded row, now decides 192 of 195 concepts:** 183 on the motor peak, 9 on the reducer's rated torque against the hold. Only 3 bind at 331.8, all on reducer input speed. At memo 82's basis it was 190 loaded and 5 at 540.
4. **The K032100 + 3-stage GP 32 HP ratio window is empty** at the basis: N ≥ 89.4 (loaded peak) against N ≤ 63.4 (331.8 input speed).
5. **S-H can't move a K032 verdict** while T_rep = T_cont (ratio 1.268). It moves only the 9 CSF-8 concepts, and none to a pass.
6. **Every S-D45 concept binds at the loaded row.** The Ø45 box excludes the 3-stage GP 32 HP, so the K044's torque advantage goes unused (best 1.88, against the Ø32 box's 1.25).
7. **The Ø45 box has 0.00 mm radial margin** over 120 to 142 mm below the SJC (r_box 22.50 at 0.01 mm resolution). Any tolerance on the profile closes it.
8. **K044 datasheet:**
   - the continuous ratings assume a housing with 0.25 in aluminium walls on a plate (p. 10 footnote), so they are optimistic in a bare box;
   - p. 6 and p. 10 disagree on peak torque, as they do for the K032 (p. 10 kept, as for the K032);
   - p. 10's inductance row is labelled "Motor Weight";
   - K044100's 7Y line-to-line resistance prints 4.5 Ω, above its 8Y's 2.4 Ω (kept as printed, in `suspect_fields`).
9. **Pitch's packaging verdicts improve at 180 / 331.8:** 7 entries go from fail to pass. Roll is unchanged. Report only.
10. **`demand.json` grew from 3.6 to 5.4 MB** with the two new rows (1128 → 1692 trials; 188 → 282 kinematics rows).
11. **The pooled RMS swing torque (`D3/rms_Nm/all`, and `D4/<j>/rms_swing_pooled_Nm`) moved** from [9.8495, 12.4292, 2.4044] to [8.1816, 10.3242, 2.0731] N·m. It pools every family speed by definition, so adding two slow rows lowers it. No per-speed row moved (G-B1). Nothing reads the pooled value for a verdict that I found; `fy thread impact` on the family address lists no work item or output.
12. **T5: the demand change stales nothing in the thread.**
    - `fy thread build`: 74 files, 0 changed, rework 0.
    - `fy thread impact` on `demand.yaml#/speed/family`: no work items, no outputs.
    - `upper_arm.json` reads only `#/gravity/value` and stays current.
    - `packaging.json` and `yaw_concepts.json` were regenerated in T5 for their inputs line only.
13. Memo 82 finding 11 still applies: concept lengths carry no coupling or bearing allowance, so the unused lengths are optimistic.

## What every number is

- **Read by address:**
  - the demand rows (`demand.json#/D3/trials`, `#/D4/3/static_Nm/design`, `#/D4/3/D1_peak_speed_rad_s/<w>`);
  - the box profile and ends (`yaw_room.json`);
  - every catalog value (front matter, hashed as texts);
  - the basis, information bases and sensitivity rules (`data/shoulder/inputs/yaw_concepts.yaml`, each with its source).
- **Computed by the committed scripts:** every u, verdict, box, length, mass and unused length.
- **Memo arithmetic:** the ratio bounds, the T_rep thresholds, the 1.268 ratio, and the 3,787 rpm at N = 30.
- **Scratch:** the pitch and roll table (above). Nothing from it is committed.

## Tolerances and choices

- G-B1: 1e-9 on the closed forms (the brief's); byte equality on existing rows, matched by key, not position: the inserted rows shift list positions.
- The Ø45 box: no tolerance chosen. `yaw_room.boxes` at the profile's own step (`station_step_mm`, 1 mm, read by address) and its own pinch rule.
- K044 at f 0.3 / 0.4 / 0.5: the yaw concept brief's fractions, unchanged.
- S-H's reducer hold: repeated peak where published, else rated (the brief). For maxon that is the rated torque, so its hold row equals its old continuous row.
- Matching concepts across builds: by (box, motor, reducer, reducer row, fraction).

## My mistakes

1. **My draft G-B2 test asserted that the basis edit moves a verdict in each block.** In the S-D45 block that is false: every concept binds at the loaded row. I changed the assertion to "moves at least one verdict over both blocks". The per-concept equality to the information verdict is unchanged and is the gate. I'm reporting it here because a gate's test changed while I was making it pass.
2. **My draft test and a code comment assumed the JSON keeps `ROW_NAMES`'s order.** `render` sorts keys. I fixed the test to compare sorted names and the comment to say so.
3. **In T4, `shoulder_demand.py` keyed rows by `str(int(w))`,** which would have filed 221.8 as "221". I caught it before the commit and changed it to `f"{w:g}"`, which is identical for integer speeds.
4. **I edited the T6 inputs file in the repo before the T4/T5 commit.** I parked it in the scratchpad and restored the file, so the T4/T5 suite ran on the T4/T5 tree only.
5. **`arm_speed_sources.py` hard-coded "basis_unloaded" as memo 82's 540 row.** It broke when that row was renamed to an information row. It now finds the row by speed and payload.

## Questions for Joe

1. Ask Parker for the K032100's repeated-peak (or duty-cycle) torque, and maxon for the GP 32 HP's maximum intermittent input speed? (Decision 1, recommended yes.)
2. Close the Ø45 / K044 line? (Decision 2, recommended yes.)
3. Brief the pitch and roll packaging rerun at 180 / 331.8? (Decision 3.)
4. Sign off the gate table.

## Timings (6 logical CPUs)

- `demand.json`: 75 s.
- `packaging.json`: 4 min 1 s (T5) and 4 min 2 s (T6).
- `yaw_concepts.json`: 4.5 s.
- The pitch and roll script: 41 s.
- Full suite:
  - T4/T5: 3118 passed, 29 skipped, 1 xfailed in 981.79 s;
  - T6: 3125 passed, 29 skipped, 1 xfailed in 1031.85 s (25 `inputs` tests skipped on unchanged inputs).
- `--quick`:
  - T4/T5: 1427 passed, 1 skipped in 227.95 s;
  - T6: 1427 passed, 1 skipped in 227.98 s.
- The three T6 test files: 38 passed in 29.35 s.
