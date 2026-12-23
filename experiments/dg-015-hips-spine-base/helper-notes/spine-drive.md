# Spine bend drives (fe, side) at the base of the spine: extracted facts

Refs. **A** = origin/claude/project-thread-he1d85 @71bb49c1; **B** = origin/claude/project-thread-zmmssi @8185e161; **C** = origin/claude/project-thread-6q06wh @140d2819; **W** = working tree.
dg8 = `experiments/dg-008-spine-drive`; dg12 = `experiments/dg-012-component-list`; dg13 = `experiments/dg-013-spine-construction`.
Tags: [est] = the source calls it an estimate; [fs] = fetch-summary in the source; **[calc]** = I computed it here (from repo functions or plain arithmetic), not printed by any source.
Memos 137, 143, 144, 147 are on side branches. None is a merged or accepted record. Record 0049 is accepted. Draft 0057 is `proposed`.

## 1. Geometry at the base

### 1.1 Frames
- Pelvis segment frame ("pelvis oracle frame"): mm, x forward, y left, z up, origin at the LJC plane height, x = 0 on the hip line (W:data/skeleton/pelvis_bone.json `frame`; W:data/envelope/pelvis.yaml `frame`).
- Memo 137 frame: CAD workbench, x anterior, **y up**, z right (A:dg8/package/data/room.json `frame`).
- Convert with `envelope.bodies.trunk_map` + `envelope.column.workbench_to_mesh` minus `liveorigin.live_origins()["pelvis"]` = (50.026, 0, 969.416), as W:analysis/pelvis_bone.py `run()` does. I ran it read-only. Hip centres map to exactly (0, +/-87.8, -97.8), a check. The rows marked [calc] use it.
- Abdomen segment frame: the fe shaft is written there as (-53.3, 0, -197.0) and in the pelvis as (-53.3, 0, -70.1), so abdomen z = pelvis z - 126.9 (W:bodyplan/placement.yaml `spine-fe-motor`, both segments).

### 1.2 Fixed points

| Point | Workbench mm (x, up, right) | Pelvis frame mm (x, y, z) | Source |
|---|---|---|---|
| Hip joint centres | 41.6, 874.2, +/-87.8 | **0, -/+87.8, -97.754** | A:dg8/package/data/room.json `hip_joint_centres_mm`; W:bodyplan/placement.yaml `hip-balls` |
| LJC in the skeleton fit | 19.7, 978.8, 0 | about (-21.9, 0, +6.8) [calc] | W:data/skeleton/torso_fit.json `lumbar.ljc_mm` |
| L5/S1 pivot centre, memo 137 | 18.6, 977.9, 0 | **(-23.0, 0, +5.9)** [calc] | A:dg8/package/data/room.json `s1_frame.pivot_mm` |
| L5/S1 pivot, spine model | 18.55, 977.86, -1.03 | same within 0.1 mm in x, z | W:data/skeleton/spine_model.json `levels[L5/S1].machine.pivot_mm` |
| S1 plate, memo 148 solid | - | centre (-25.7, 0, -7.0), dia 60 x 12, axis (0.379, 0, 0.925) | W:bodyplan/placement.yaml `s1-plate` |
| Plate underside | 12.78 mm below the pivot along the plate normal | (-27.9, 0, -5.9) [calc] | A:room.json `s1_frame.plate_underside_below_pivot_mm` |

- S1 plate frame in workbench: down-normal d = (-0.379, -0.925), forward f = (0.925, -0.379) (A:room.json `s1_frame`). So the plate tilts 22.3 deg, front edge down [calc from these].
- In the pelvis frame memo 148 used f = (0.934, 0, -0.357), tilt 20.9 deg (W:placement.yaml side set `rpy_deg` 20.92 / 69.08). The trunk map is not a pure translation, so the angle differs slightly.
- Cup: radius 13.5, 15 mm below the pivot. Pivot 1 mm behind and 1 mm below the disc centre (A:room.json `constants` cup_r, cup_below_pivot, pivot_ap, pivot_drop). r_p 12.0 mm (W:spine_model.json).

### 1.3 Where the shafts sit
Coordinates (f, d) = mm forward along the plate, mm down its normal, from the L5/S1 pivot. fe shaft axis is left-right (y). Side shaft axis is fore-aft along f. Both cross under the plate.

| Arrangement | fe (f, d) | side (f, d) | fe, pelvis frame [calc] | side, pelvis frame [calc] | Clearance; side tendon turn | Source |
|---|---|---|---|---|---|---|
| Draft 0057 D3, bearings 60 apart, link sectors on ("gentlest") | 0, 65 | 70, 50 | (-47.7, 0, -54.2) | (22.8, 0, -66.9) | 3.0 mm; 62.0 deg; 27.8 mL sacrum removed | A:room.json `pair_scan["A1 span 60 \| hip: none"]`; A:dg8/package/0057-spine-drive-interface.md D3 |
| Same, "best" | 0, 70 | 70, 30 | (-49.6, 0, -58.8) | (30.3, 0, -48.4) | 5.5 mm; 76.2 deg; 22.3 mL | same |
| Bearings 30 apart, "gentlest" (**what memo 148 used**) | 0, 80 | 60, 60 | (-53.4, 0, -68.1) | (9.7, 0, -72.3) | 2.2 mm; 51.8 deg; 13.5 mL | A:room.json `["A1 span 30 \| hip: none"]` |
| No link sectors, motor on each shaft (motor not modelled), 30 apart | 0, 65 | 20, 120 | (-47.7, 0, -54.2) | (-50.3, 0, -112.5) | 4.4 mm; **10.6 deg** | A:dg8/package/data/room_nolink.json `["A1 span 30 \| hip: none"]` |
| Same, 60 apart | 0, 65 | 50, 70 | - | - | 2.7 mm; 41.1 deg | same `["A1 span 60 \| hip: none"]` |
| Bearings 90 apart | only (25, 65) | 90, 35 | - | - | 2.3 mm; 76.1 deg, back/front turned 22 / 29 deg | A:room.json |

- Memo 148's points: fe (-53.3, 0, -70.1); side (9.8, 0, -74.0), sliding 0 to 30.4 mm along (20.6, 0, 22.4) to the "70 forward, 30 under" pose (W:placement.yaml). These are **about 2 mm lower in z** than the live map gives. See section 10.
- Accuracy of memo 137 clearances: +/-1 mm (A:room.json `accuracy`). Must-stay solids: hip bones, L5 over its range, S1 plate. **Sacrum and coccyx are treated as replaceable** (`bone_rule`).
- Room scan: fe module straight below the pivot; side shift -60 to +100 by 10 mm, drop 20 to 170 by 5 mm (A:room.json `pair_scan.rule`). A pose "clears" at 2 mm.

### 1.4 Shaft hardware (memo 137)
- Shaft 25 x 16 mm hardened 52100, Misumi SPJ25, allowable 226.7 MPa carried from dg-007 (A:dg8/package/scripts/interface.py `DESIGN.shaft`; A:.../inputs/maker/shaft.md). Side shaft in room.py also 25 (`constants.side_shaft_d`).
- Bearings: two 6905 (25 x 42 x 9, C0 4.55 kN NSK), beside the sector. They fail, section 6.
- Real bearing-centre spacing: fe 69 mm (60 clear), side 39 mm (30 clear); link sector 21 mm off centre on fe (A:interface.py `LAYOUT` comment).
- fe sector 30 mm wide, side 12 mm wide, rim 2 mm outside the cable radius, link sector 12 mm (A:room.json `constants` fb_t, side_t, rim, link_t). The link needs about 19 mm (A:memo137 row C11).
- Shaft stress at 252.8 N m: 176 / 187 / 205 MPa at 30 / 60 / 90 mm spacing = 0.775 / 0.826 / 0.905 of allowable; side 0.553 / 0.603 / 0.678 at 178.8 N m (A:interface.json `modules.A1.*.shaft`). Referee at 69 mm centres: 0.85 alone, 0.91 linked (A:memo137 C12).
- At memo 147's 294.2 N m and 7137 N: 217 MPa = **0.95** at 60 mm, about 0.98 at 69 mm [calc, same formula scaled]. No source redid it. Little left on a 25 mm shaft.
- Clamp hub 390 to 400 N m [fs] (A:interface.json `coupling`): 0.65 at 253, 0.75 at 294 [calc].

### 1.5 Sector radii and how tendons arrive
- Six 4 mm tendons: two back, two front, one each side (A:drivelib.py docstring). fe shaft carries a stepped pair of sectors: back radius and front radius. Side shaft carries one sector for both side tendons.
- Memo 137's module A1: sector radius = tendon lever at L5/S1: back 45.4, front 25.88, side 33.35 mm (A:interface.json `modules.A1`). Back and front tendons drop straight in (turn 0 deg). Side tendons reach a fore-aft sector 52 to 62 deg out of plane, needing **two guides each, not designed**, 3.4 kN everyday and 5.5 kN rated on each; 0.6 / 1.0 kN at a 10.6 deg turn (A:interface.json `side_tendon_guides`; A:claims.md C11).
- Guide friction: +3 % on rollers, +38 % on plain bushes, in no torque below (same).
- 25 d radii (87.7 back / 50 front, module A2): no position for both shafts (A:claims.md C10, C11).

### 1.6 Range of motion
- Nine pivots T9/10 to L5/S1, deg: **57.07 forward, 20.43 back, 31.4 each side** (W:spine_model.json `machine.stop_sums_deg`; A:loads.json `travel_mm`).

| Stops, deg | Forward | Back | Side |
|---|---|---|---|
| L5/S1 | 9.19 | 5.11 | 2.6 |
| L4/5 | 12.74 | 1.96 | 4.3 |
| L3/4 | 11.26 | 0.94 | 5.7 |
| L2/3 | 8.84 | 2.66 | 5.7 |
| Sum L2/3 to L5/S1 | 42.0 | 10.7 | 18.3 |

  Source: W:spine_model.json `levels[].machine.stops_deg`; sum also in W:placement.yaml regions comment.
- The simulation model lumps the spine at the LJC: 69.9 forward, 40 back, 36.3 side, 38.5 twist (W:decisions/0049; W:sim/models/freyja.xml `lsj_*`). Loads are taken at the model's angles and speeds, then spread over the built column's travel.

## 2. Joe's settled cable positions
Joe accepted on 2026-12-23: move the cables in per memo 144 (bosses to 12 mm), drive pulleys kept at 45.4 / 22.2; cables are service parts; side "can probably go to" 2 x 4 mm per side. Source: project memory `spine-drive-interface.md` (from memory, dated 04:09Z) and /mnt/project-files/spine-design/opus-cad/memo145c-opus-cad-v3.md ("Joe accepted ... and **suggested** two 4 mm side cables a side"). The two-per-side part is a suggestion, not a decision.

### 2.1 Levers, mm (A:dg8/memo147/inputs/memo144.json `sturdy_12`; old: A:dg8/package/inputs/r3/levers.json)

| | L5/S1 lever old | L5/S1 lever new | L4/5 old -> new | **Drive sector radius, settled** | Sector minus lever |
|---|---|---|---|---|---|
| Back | 45.4 | 39.65 | 48.8 -> 41.25 | **45.4** | 5.75 lead-in shift |
| Front | 25.88 | 19.43 | 27.8 -> 20.2 | **22.246** (= 0.49 x 45.4) | 2.82 |
| Side | 33.35 | 31.6 | 31.3 -> 29.3 | **33.35** | 1.75 |

- Front/back ratio 0.57 -> 0.49. Back pair now 13 mm each side of the midline (was 9); front pair 6 mm, 9 at L5/S1 (`sturdy_12.levers_mm`).
- Because the sector is now larger than the lever, cables must be led out by the shift above. Memo 147: a pulley with no room to lead the cable on would lose the point (A:memo147 "What would change").
- Preloads: **memo 144 states none**. Memo 147 kept round 3's per cable: back 940.9, front 1400, side 300 N (A:memo147 "Tolerances"). 540 N side is needed to keep the slack side taut in walking (A:0057 "Open" 4).
- Cable: 4 mm 7x19 steel, break 8340 N, computed from a 3 mm row [fs, carried] (A:constants.json `tendon`).

### 2.2 What the move changed (A:dg8/memo147/data/cable_life.json `options`)

| | Old (`current`) | Pulleys shrunk (`moved_in_follow`) | **Settled (`moved_in_large_pair`)** |
|---|---|---|---|
| fe rated torque, N m | 252.8 | 256.9 | **294.2** |
| side rated torque, N m | 178.8 | 177.5 | **187.3** |
| fe / side rated drive pull, N | 5569 / 5361 | 6479 / 5617 | 6479 / 5617 |
| fe brisk everyday, N m | 152.1 | 153.6 | 175.8 |
| side brisk everyday, N m | 94.8 | 97.2 | 102.6 |
| fe stroke fwd / back, deg | 55.5 / 18.8 | 56.5 / 19.6 | **49.3 / 17.1** |
| side stroke each way, deg | 23.9 | 23.8 | **22.5** |
| Back / front travel in a full forward bend, mm | 43.9 / 25.0 | 39.1 / 19.1 | 39.1 / 19.1 |
| Side travel each way, mm | 13.9 | 13.1 | 13.1 |
| Cable factor moving, back / front / side (bar 4.0) | 3.76 / 4.49 / 2.56 | 3.41 / 3.81 / 2.45 | same as shrunk |
| Same at worst friction | 3.60 / 4.40 / 2.05 | 3.24 / 3.33 / 1.95 | same |

- Two 4 mm side cables, load shared equally: factor 4.90 nominal, **3.91 at worst friction** [calc]; side break torque 556 N m (A:claims.md C23). Assumes the total side preload is unchanged.
- The second side cable was shown to fit **only at L4/5**, 13 mm apart fore-aft, and needs a tilting arm on each side; forward bend moves the two by 6.5 mm each over the column. So a sector for them needs the arm or an equaliser, and width about 20 mm not 12 (memo145c finding 1; C:dg12 trunk-pelvis.yaml `pelvis.spine-lat-sector` note).

## 3. Loads at the shafts

### 3.1 Rule
- Record 0049 D3 rows, N m at the lumbosacral joint: fe hold 92.7 empty / 125.0 payload; fe move 128.3 brisk / 142.7 calm payload; side hold 48.3 / 65.6 (arm out); side move 60.1 / 62.8; walking p95 (max) fe 85.8 (108.3), side 30.6 (36.0); extension hold 54.3, move 66.3 (W:decisions/0049-spine-load-basis.md D3).
- 0049 D2: bends are **recurring**; a hold is a continuous case. Payload 1.0 kg in each hand. Falls, stumbles, more payload and lean past 90 deg are not in it (D5). Combined corners are a check only.
- Factors are in 0009 D4, not 0049 (balance class): envelope 1.5 on T_rep, recurring peak 1.5 on T_rep, tail 1.0 on T_mom, thermal 1.25 on T_cont (W:decisions/0009, D4 table). 0049's consequences quote the 1.5 as "214 N m of T_rep" with no pivot friction.
- "Rated" in memo 137 = load profile x 1.5 with friction re-solved at worst mu 0.22; expected mu 0.15 (A:constants.json `mu_pivot`, `load_factor`; A:loads.py `compute`).
- "Everyday" in memo 137 (167 / 109) = largest recurring case at factor 1, mu 0.15. Memo 147's "everyday" is the empty brisk bend (152 / 95). **Two different meanings.**

### 3.2 Shaft torque, N m

| Case | fe old | **fe settled** | side old | **side settled** |
|---|---|---|---|---|
| Hold, no friction, x1, governing move/hold | 142.9 | 163.6 | 66.9 | 72.4 |
| x1, expected friction | 166.8 | 192.9 | 108.8 | 113.6 |
| x1, worst friction | 178.5 | 207.4 | 135.9 | 142.4 |
| x1.5, expected friction | 240.3 | 278.0 | 147.8 | 156.3 |
| **x1.5, worst friction = rated** | **252.8** | **294.2** | **178.8** | **187.3** |
| Static payload hold (lean 90, arms reaching; side: arm out 36.3 deg) | 125.2 | 143.4 | 66.9 | 72.4 |
| Back bend, x1 expected / x1.5 worst | 83.7 / 130.8 | 97.5 / 164.5 | - | - |
| Walking hold, p95 / max | 86.0 / 108.5 | 98.4 / 124.3 | 30.6 / 36.0 | 32.3 / 38.0 |
| Standing | 13.0 | not found | 0 | 0 |

- Old: A:interface.json `modules.A1.{fe,side}.torque_nm`, `walk_hold_torque_nm`, `standing_torque_nm`. Settled: 294.2 and 187.3 from A:cable_life.json; **every other settled number is [calc]** by calling `cable_life.solve_layout` with memo 144's levers and multiplying F by 45.4 / 33.35 mm.
- Memo 143's follow-up scaled by 294.2/252.8 instead: 194 / 208 / 280 / 294 and a hold of 145.7 (C:dg12/followup/repeated_peak.py, one_motor.py `HOLD`). Close; the hold is 1.6 % high.
- Governing cases: fe = calm forward bend with payload; side = the arm-out 36.3 deg side hold, returned from against friction (A:claims.md C1, C2). Pivot friction is 17 % of the fe pull and 63 % of the side pull (C3).

### 3.3 Speed, power, play

| | fe | side | Source |
|---|---|---|---|
| Peak shaft speed, old | 2.225 rad/s = 21.2 rpm | 0.905 rad/s = 8.6 rpm | A:interface.json `shaft_speed_rad_s` |
| Same from a 1 s minimum-jerk over the built travel | 1.81 rad/s | 0.78 rad/s | `shaft_speed_min_jerk_rad_s` |
| Peak speed, settled | 1.98 rad/s = 18.9 rpm [calc, x 49.32/55.45 as one_motor.py `SP`] | 0.855 rad/s = 8.2 rpm [calc, x 22.54/23.87] | - |
| Peak power (bound) | 276 W (397) | 74 W (123) | `peak_power_w`, `power_bound_w` |
| Play budget at the shaft | 2.2 arcmin | 1.9 arcmin | A:0057 D2, claims C16 |

- Bend times: **1 s brisk, empty hands; 2 s calm, reaching with payload** (0049 D1(c)). Model peak speeds: 2.29 / 1.14 rad/s fe, 1.19 / 0.59 side, 1.31 back bend (A:loads.json `rows[].peak_speed_rad_s`).
- Play budget = 0.05 deg lost motion per level from adr-0056, all charged to the drive at the shortest lever (0.0293 mm fe, 0.0186 mm side) [design] (C16). It covers gearbox + coupling + link together. Memo 137 decision 1 asks Joe whether to keep it. No answer found. dg-012 reports it and does not fail options on it.
- The play budget for the new levers was not recomputed: not found.
- A link of its own stretches 0.5 / 0.3 mm at the everyday peak (C26). That is spring, not play.
- Open cable runs allowed on friction, worst case, 4 idlers: 313 mm fe, 192 mm side at a link radius equal to the sector radius; run grows with input radius squared (C18, C19). Distances from the fe shaft: pelvis cavity 130 mm, abdomen frame 147 mm, chest 338 mm (A:room.json `motor_zones`).

## 4. Drive options studied

### 4.1 Rule sets in play
- **R1 (in force):** 0009 with T_rep = T_cont for geared units: 1.5 x bend against the continuous rating.
- **R2 (proposed to Joe 2026-12-23, not decided):** plain bend at worst friction against T_rep; 1.5 x bend against the momentary peak (C:followup/README.md; one_motor.py docstring).
- **R3:** R2 with T_rep = 110 N m for the AKH70-48 [est].
- Voltage: 48 V; 43.2 V is a sensitivity that does not gate until record 0028 fixes the minimum bus (C:shortlists `voltage_sensitivity.gates: false`).

### 4.2 fe

| Option | Loads used | Result (u <= 1 passes) | Size, mass | Source |
|---|---|---|---|---|
| 1 AKH70-48 on the shaft | old, R1 | **fail 3.43** | 1.40 kg | C:data/derived/trunk_spine_screen.json |
| 2 / 3 AKH70-48 on the shaft | old, R1 | fail 1.72 / 1.15 | 2.79 / 4.19 kg | same |
| 1 AKH70-48 + stage | old, R1 | fail, best 2.51 | | same |
| 2 AKH70-48 on the shaft | settled, R3 | **pass 0.94 / 0.66** (43.2 V: 0.94 / 0.68); 1.99 on R1 | 1.02 l of cans [calc] | [calc] with one_motor.worst; memory quotes 0.94 / 0.69 and 0.81 |
| same, payload hold | settled | 72.9 of 74 N m continuous each, before the 1.25 | | [calc] |
| 1 AKH70-48 + stage | settled, R3 | fail at 1 s; passes 2.1 to 2.8 only if the brisk bend is slowed to 2 s | | one_motor.py output, 4.5 |
| **1 AKE90-8 at 4:1** | settled, R2 | **pass, just**: 0.994 (rep), 0.72 / 0.75 (peak, 48 / 43.2 V), hold 0.70 (0.87 with 1.25) | motor 0.395 l, 1.4 kg | one_motor.py; u values [calc] |
| 1 AKE90-8 at 5.65:1 | settled, R1 | **pass, just**: 0.997 at 48 and 43.2 V; window 5.65 to 9.35 (8.15 at 43.2 V) | | [calc] |
| 1 AKE90-8 at 5.2:1 | old, R1 | pass 0.94; on settled loads **fails 1.08** [calc] | set 1.47 l, 3.19 kg [est]; wheel 212 x 32 mm | C:shortlists/trunk-spine-fe.yaml; C:helper-notes/trunk.md |
| 2 AKE90-8 at 2.6:1 | old, R1 | pass 0.93; play 3.5 arcmin, over; not rescored on settled loads | 1.52 l, 4.09 kg [est]; wheel 118.4 x 24 | same |
| RO100 lite kit + CSG-32-100 strain wave on the shaft | old, R1 (kit T_rep = T_mom, 0046) | pass 0.76 at 48 V; **1.59 at 43.2 V**; gear 0.58 repeated, 0.56 average | 1.82 l, 4.49 kg [est]; gear 138 x 62 mm, 3.2 kg; motor 108.3 x 28 | same |
| AK80-64 + stage | settled, R2 | fail at 1 s; 4.6 to 4.75 with a 2 s brisk bend, 48 V only | | one_motor.py output |

### 4.3 Side

| Option | Loads used | Result | Size, mass | Source |
|---|---|---|---|---|
| 1 AKH70-48 on the shaft | old, R1 | fail 2.42 | | screen json |
| same | settled, R3 | fail: 142.4 / 110 = 1.29 (peak row 0.84) | | [calc] |
| 2 / 3 AKH70-48 on the shaft | old, R1 | fail 1.21 / pass 0.81 | 2.79 / 4.19 kg | screen json |
| **1 AKH70-48 at 3:1** | settled, R1 | **pass 0.89** at 48 and 43.2 V; window 2.7 to 3.7 (3.3 at 43.2 V) | motor 0.512 l, 1.40 kg | [calc] with repeated_peak.u_env("lat", 187.3, 74, ...) |
| 1 AK80-64 at 4.2:1 | old, R1 | pass 0.96; about 1.00 on settled [calc, x 187.3/178.8] | 0.97 l, 1.67 kg [est]; wheel 172 x 24 | C:shortlists/trunk-spine-lat.yaml |
| 1 AKE90-8 at 5:1 | old, R1 | pass 0.68 (ok from 3.45:1) | 1.13 l, 2.63 kg [est]; wheel 204 x 32 | same |
| 1 AKH70-16 + stage | old, R1 | pass 7.3 to 11.5:1, best 0.66 | motor 0.385 l, 0.88 kg | screen json |
| 1 AK60-39 V3 + stage | old, R1 | pass 7.95 to 9.75:1, best 0.86 | motor 0.75 kg | screen json |
| RO100 lite + CSG-25-100 on the shaft | old, R1 | pass 0.30; gear 0.88 repeated peak | 1.28 l, 2.69 kg [est]; gear 107 x 52, 1.5 kg | shortlist; helper-notes/trunk.md |

- **Play, gearbox only:** AKE90-8 at 5.2:1 1.73, at 4:1 **2.25 (just over 2.2)** [calc 9/4], at 5.65:1 1.59 [calc]; AKH70-48 at 3:1 **4.0 against 1.9** [calc 12/3], at 1:1 12; AK80-64 at 4.2:1 2.57; strain wave 0 [design claim] (C:data/derived/trunk_sizes.json `spine.play_arcmin`).
- Nobody has scored a preloaded pair, or a brake, for play. Memo 137 only lists a holding brake as an idea (A:dg8/ideas.md).

### 4.4 Pulley and drum sizes
- 176 = 4.0 x 44 and 249 = 5.65 x 44: "With a 44 mm drum the big pulley is 176 or 249 mm across", 24 mm wide (W:docs/briefs/ariadne/body-plans-brief3.md section 1). Side: 135 = 3 x 45 (W:bodyplan/splits/sys.spine.yaml).
- The 44 mm drum comes from dg-012: **20 mm cable radius + 2 mm rim** on 3.18 mm 7x19 steel, D/d 12.6 (C:package/scripts/trunk_sizes.py; trunk_sizes.json `fe_ake90x1.drum`). dg-012's own wheel formula is 2 x (ratio x 20 + 2): 164 mm at 4:1 and 230 mm at 5.65:1 [calc]. Memo 148 multiplied the outside diameter, so its wheels are 12 and 19 mm too large for a 20 mm cable radius.
- Cable for that stage: 3 x 3.18 mm a strand (break 7829 N each, Loos [fs]), 32 mm wide. At motor peak 170 N m on a 20 mm radius the pull is 8500 N: 2 cables fail at 1.09, 3 give 0.72 (rule: 2 x pull / total break, C:package/scripts/r1_cable_strength.py). At a 22 mm cable radius, 2 cables give 0.99 (`fe_ake90x2`). An equaliser is assumed and not designed.
- Stage efficiency 0.95 (memo 137 C20, open pair, 4 idlers, worst case [fs, extrapolated]).
- Life of the stage cable at D/d 12.6: 5,600 to 13,900 bends [est] (A:claims.md C27; C:helper-notes/trunk.md 4).
- Memo 148: drum 30 mm in place of 44 gives 4:1 with a 120 mm wheel "at some cost in cable life", not scored (W:memo148 section 3).
- Swept half disc is what memo 148 placed. The settled stroke is only 49 + 17 = 66 deg for fe and 45 deg for side, so a sector pulley sweeping under half a disc is not yet modelled.

### 4.5 Links, gears, screws
- Rocker with pinned cable ends (A3): killed, 10.8 to 19.7 mm sideways shift against 1 mm (A:claims.md C15). It is a rocker for the **tendons**, not a rod drive of the shaft.
- Cable link at the sector's own radius: three 3.18 mm a strand at 2.1 kN preload, no complete route, overloads the bearings (C12, C17, C18). Conduit off a bend shaft: 51 / 31 mm of run, fails.
- Rigid rod or four-bar from motor to shaft: not found. Spur or ring gear on the shaft (other than strain wave): not found. **Screw drives for the spine: not found** in any of the files read.
- Chain or strap leader over the sector: idea only, not scored (A:ideas.md; A:memo147 F5; 06B breaks at 9.0 kN, 08B at 18.0 kN [fs]).

### 4.6 Scoring functions, and whether they run here

| What | File : function | Inputs | Runs in this container? |
|---|---|---|---|
| fe, any motor and ratio, settled loads | C:dg12/followup/one_motor.py : `worst(e, cap, peak, R, units, V, slow_fast, slow_pay)` | e = `margins.entry("catalog/actuators/<id>.md")`; cap = T_rep or T_pk; peak = 207.7 or 294.2 | **yes** |
| side or fe, AKH70-48 only | C:followup/repeated_peak.py : `u_env(ax, peak, cap, ratio, units, volts, slow)` | ax "fe" / "lat"; motor constants fixed at module top | **yes**, json reproduced byte for byte |
| All 0009 rows | C:package/scripts/margins.py : `rows_for(option, basis)`, `entry(path)` | data/load_basis/trunk.yaml (old loads) | imported and `entry` used; `trunk_spine_screen.py` itself not run |
| Stage sizes, cable strength | C:package/scripts/trunk_sizes.py, r1_cable_strength.py | - | not run |
| Loads for any lever set | A:dg8/package/scripts/loads.py : `compute(col, pre, k)` | levers, preloads, rho | **yes** |
| Shaft, bearing, life for A1 / A2 | A:.../interface.py | data/*.json | **yes**, data identical |
| Cable link runs | A:.../routes.py | | **yes** |
| Room under S1 | A:.../room.py | meshes and dg-007's meshlib | **no**: `ModuleNotFoundError: meshlib` (not vendored) |

How to run (needs catalog/, decisions/, data/ beside experiments/): `git archive origin/claude/project-thread-6q06wh experiments/dg-012-component-list catalog decisions data | tar x -C <dir>`, then `/home/user/freyja/.venv/bin/python <dir>/experiments/dg-012-component-list/followup/one_motor.py`. Importing one_motor runs its table loop once.
- `u_env` returns a large number or inf when the speed is past the motor's line. The trial files keep the **old** stroke speeds; one_motor.py applies `SP` = 49.32/55.45, `u_env` does not (side speeds are about 6 % conservative).

one_motor.py output, exit 0, ratios that pass R2 (columns: brisk bend s / payload bend s):

| Motor, T_rep | V | 1 / 2 | 1.5 / 2 | 2 / 2 | 2 / 3 | 3 / 3 |
|---|---|---|---|---|---|---|
| AKH70-48, 74 rated | 48 | none | none | none | 3.0-3.05 | 3.0-4.8 |
| AKH70-48, 74 rated | 43.2 | none | none | none | none | 3.0-4.2 |
| AKH70-48, 110 [est] | 48 | none | none | 2.1-2.8 | 2.1-3.05 | 2.1-4.8 |
| AKH70-48, 110 [est] | 43.2 | none | none | 2.1-2.4 | 2.1-2.65 | 2.1-4.2 |
| **AKE90-8, 55 rated** | 48 | **4.0-9.35** | 4.0-10 | 4.0-10 | 4.0-10 | 4.0-10 |
| **AKE90-8, 55 rated** | 43.2 | **4.0-8.15** | 4.0-10 | 4.0-10 | 4.0-10 | 4.0-10 |
| AK80-64, 48 rated | 48 | none | none | 4.6-4.75 | 4.6-5.95 | 4.6-9.65 |
| AK80-64, 48 rated | 43.2 | none | none | none | 4.6-4.9 | 4.6-8.35 |

(10 is the top of the search grid.)

## 5. Motor data (W:catalog/actuators/cubemars-*.md; 48 V rows)

| | AKH70-48 | AKE90-8 | AKH70-16 | AK80-64 |
|---|---|---|---|---|
| Diameter x length, mm | 90 x 80.5 (table 81.5) | 107.5 x 43.5 | 90 x 60.5 | 98 x 61.9 |
| Volume, l [calc] | 0.512 | 0.395 | 0.385 | 0.467 |
| Mass, kg | 1.396 | 1.400 | 0.879 | 0.850 |
| Rated / peak torque, N m | 74 / 222 | 55 / 170 | 26 / 78 | 48 / 120 |
| Rated / no-load speed, rpm | 28 / 35 | 120 / 210 | 90 / 105 | 48 / 75 |
| Backlash, arcmin | 12 | 9 | 12 | 10.8 |
| Gear | 48 planetary | 8 planetary | 16 planetary | 64 planetary |
| Own bearing C / C0, N | 5680 / 8680 | not given | 6350 / 5550 | 2000 / 2520 |
| Bore, mm | 7 | not given | not given | not given |
| Driver / encoder inside | yes / 2 | **no / none** | yes / 2 | yes / 1 |
| Price, USD (CubeMars page read 2026-12-03) | 698.90 | 483.90 (RobotShop 546.81) | 598.90 | 889.90 |

- AKE90-8 speed line: record 0010 (proposed) says CubeMars's chart reads 172 rpm at zero torque, not 210, and 132 rpm at 55 N m, not 120 (origin/claude/project-thread-tvkasd:decisions/0010-hip-actuation-architecture.md, Context). The spine scripts use the table line. At 4:1 the fe shaft needs 75.7 rpm [calc], so either line passes there.
- AKE90-8 needs an outside driver: ODrive Pro 64 x 51 x 17.5 mm, 0.14 kg, 58 V, 100 A peak, needs cooling above 20 A [fs] (C:trunk-pelvis.yaml `pelvis.fe-b-driver`), and a rotor encoder.
- Repeated torque: 0009 D6 default T_rep = T_cont for geared units. 0046 gives T_rep = T_mom **only** to gearless frameless kits.
- 110 N m for the AKH70-48 [est, not refereed]: Neugart 1.6 x rated = 118; Harmonic Drive about half of momentary = 111 [both fs]; gear life scaled from 1000 h at rated on an AKE90-8: 113 to 200 N m for 10 years at 200 bends a day (C:followup/README.md, repeated_peak.json `gears`). No such estimate was made for the AKE90-8.
- Heat, AKH70-48 [est, assumed thermal values]: 125 N m reaches the rated winding temperature in 26 to 336 s from cold (repeated_peak.json `heat`).

## 6. Bearings (bar: static factor 1.5 on x1.5 worst-friction loads [design])

| | Tendon pull on the shaft, N | Drive on the shaft: worst bearing, N / 6905 factor / C0 needed, kN | With a cable link: factor / C0 needed (link pull adds), kN |
|---|---|---|---|
| fe old | 6396 | 3198 / 1.42 / 4.80 | 0.60 to 0.62 / 11.5 |
| fe settled | 7137 | 3568 / **1.28** / **5.35** | 0.53 to 0.54 / **13.2** |
| side old | 5361 | 3505 / 1.30 / 5.26 | 0.88 to 0.90 / 8.0 |
| side settled | 5617 | 3673 / **1.24** / **5.51** | 0.84 to 0.86 / **8.4** |

Source: A:cable_life.json `options[].bearings`; function `cable_life.bearings(L, zone_angle)`. Load shares in A:interface.py `LAYOUT` (fe 0.5 of the tendon pull and 0.804 of the link's; side 0.654 and 0.346).
- **Why two 6905 fail:** C0 is 4.55 kN each (NSK; SKF lists 4.3). The two tendon groups' tensions add on the shaft; the link pull (6.5 / 5.6 kN) lands nearly in the same direction because both motor places are on the column's side (23 to 40 deg between pulls, `zone_angle`).
- The link radius is assumed equal to the sector radius. **A bigger input wheel cuts the link pull in proportion** (88 mm radius at 4:1 against 45.4: about 3.3 kN of drive force rather than 6.5 [calc], plus preload). Bearing loads for the 4:1 or 5.65:1 stages: not found.
- Candidates in the maker extracts: 6906 (30 x 47 x 9) C0 5.0 kN: **misses 5.35 and 5.51** (it passed the old fe 4.8). Nothing in the extracts passes on the settled loads (A:inputs/maker/bearings.md).
- dg-012 stand-ins, ratings **not read from a maker**: fe 25 x 62 x 17 (6305 envelope), side 25 x 52 x 15 (6205 envelope) [est] (C:trunk-pelvis.yaml). Those are the sizes memo 148 drew.
- A 30 mm shaft bore (6906 family) and spacing wider than 69 / 39 mm were not scored for the side shaft beyond room_nolink's 60.

## 7. Cable life

- Function: A:dg8/package/scripts/interface.py `feyrer(S, d, Dd, cset)`: S tension per cable N, d cable mm, Dd = 2 x cable radius / d. log10 N = b0 + (b1 + b3 log10 Dd) log10(S/d^2) + b2 log10 Dd.
- Constant sets [fs] from `cable_life.fey_sets()`: a) Warrington 8x19: b0 -2.064, b1 1.588, b2 8.056, b3 -2.577; b) 8x36 discard: 0.188, 0.377, 6.232, -1.75 (A:sources.json). Core factor 0.905 and other factors taken as 1.
- Outside its range: valid for 6 mm rope and up and bent lengths over 10 d (A:memo147). **Every bend count is [est].** Battelle's test points suggest real life may be 2 to 7 times longer.
- Script: `python experiments/dg-008-spine-drive/memo147/scripts/cable_life.py`; rewrites memo147/data/cable_life.json; ran here on a copy, output byte-identical. For another geometry call `option(name, layout, L, everyday, pre, rho, r_b, r_s, k, fey, mouths, zone_angle)` with new r_b (back sector) and r_s (side sector); for a different cable call `feyrer` directly.
- Target: 730,000 bends (200 a day, 10 years) is memo 137's placeholder. Joe's goal is a yearly change = 73,000 bends (project memory `spine-drive-interface.md`).

Life in bends at the everyday bend, settled layout (low to high of the two sets):

| Cable | Tension, N (% of break) | Radius, D/d | Bends | For 73,000 |
|---|---|---|---|---|
| Back, each of 2 | 2297 (28 %) | 45.4, 22.7 | 21,500 to 56,000 | short |
| Front, each of 2 | 736 (9 %) | 22.25, 11.1 | 19,500 to 33,300 | short |
| Side, 1 x 4 mm | 3076 (37 %) | 33.35, 16.7 | 6,040 to 16,400 | short |
| **Side, 2 x 4 mm** | 1538 (18 %) | 33.35, 16.7 | **20,500 to 48,500** [calc] | short |
| Side, 2 x 4 mm on R 45 | 1538 | 45, 22.5 | 46,800 to 117,000 [calc] | inside the band |

- Back sector sweep, settled loads, back / front life and fe rated torque (A:cable_life.json `sector_sweep_moved_in`): R 50: 27k-71k / 27k-48k, 324 N m; R 55: 35k-90k / 37k-69k, 356; R 60: 43k-112k / 49k-95k, 389; R 70: 62k-165k / 82k-170k, 454.
- What sets it: pull (25 to 37 % of break; long-life advice is 7 % or less, pulley over 20 d) and D/d (exponent about 4 to 6 on radius at these pulls). Bending at the column's own mouths (50 mm radius) allows at least 14,900 on the side and 27,300 on the back, so bigger pulleys stop helping there (A:memo147 F3).
- Other gains [est]: two 3.18 mm for each 4 mm x 2.5 to 3.3; nylon jacket x 2.9 to 3.8, from a test at 1 % of break (F5).

## 8. What must stay clear, and conflicts

- Memo 137: 5 mm inside the skin; L5 over its own range; the S1 plate and cup; hip bones; every tendon to the other module; 45 mm ball at each hip centre (A:room.json `constants`, `bone_rule`, `pair_scan.rule`). The sacrum may be cut.
- What binds: fe set at d = 65 is on the plate (3.0 mm), at 70 on the hip bones (5.5), at 80 on the skin (2.2); side set at (70, 50) on the hip bones (5.5).
- **Record 0010 (proposed), pelvis can:** each hip has one AKE90-8 in the pelvis with centre at workbench (16.5, 942.4, +/-57.5) = pelvis frame (-25, +/-57.5, -29.6) [calc], axis nearly vertical. With it **no position exists for the two spine shafts**, any bearing spacing, with or without link sectors (A:room.json and room_nolink.json, `pelvis_can` rows null). It overlaps the fe set by 7.9 mm; sliding it 15 to 30 mm forward still leaves 6.0 mm (`pelvis_can_moved_forward`).
- Record 0010's "both on link" (no hip can in the pelvis) and a can on the hip centre leave the shaft positions as they are, for 30 and 60 mm spacing (A:room.json).
- 0010's own fit numbers are with no spine module in the pelvis (0010 Context, "research ticket's verdicts").
- **Hip wheel room:** memo 148 keeps a 53.3 mm ball at each hip centre for the 100.5 mm wheel at 3.35:1 (W:placement.yaml `hip-balls`). Memo 137 used 45 mm, so its 3.0 mm is not against memo 148's ball. Hip centre to fe shaft is 107 mm in a straight line (A:room.json `motor_zones`).
- With the balls gone: hip motors alone go from -10.3 to +6.2 mm; with the fe drive from -16.1 to -10.9. With the fe set gone and the balls kept: -10.9 (W:bodyplan/PLACEMENT.md, "What moves the answer").
- fe set alone against wheel size: 249 mm -30.2; 176 mm -15.0; 140 mm -8; 120 mm or less -6, where the **shaft itself** meets the hip balls (W:memo148 section 3).
- Fall room boxes in the pelvis corners: centres (-114.4, +/-46.7, -70.7) and (-5.0, +/-143.8, -88.5) [est] (W:placement.yaml `fall-zones`).
- Belly parts on the pelvis must stay under four bend planes at the full bend (W:placement.yaml regions `on the pelvis`), and nothing may hang on the moving lumbar vertebrae.
- Side tendon guides and any idlers: no place reserved in memo 137 or 148 (`not_placed`).

## 9. How memo 148 modelled the drive

### 9.1 Shapes (W:bodyplan/placement.yaml, W:bodyplan/splits/sys.spine.yaml; sizes from memo 143, [est] unless "known")

| Part | Shape, mm | Position rule | l, kg |
|---|---|---|---|
| s1-plate (fitout fo.pelvis.bone-mounted-a) | dia 60 x 12 | fixed | 0.034, 0.27 |
| spine-fe-set 4:1 | tendon disc 94.8 x 30; bearings 62 x 17 at y -24 and +48.5; shaft 25 x 110 at y +12; half disc of the 176 wheel, 24 wide, at y +27.5, as 4 boxes | posed at (-53.3, 0, -70.1); slides +/-15 along y only; wheel faces one of 5 ways: forward-up, forward, forward-down, down, back-down | 0.664, 1.3 |
| spine-fe-set 5.65:1 | same with a 249 half disc | same | 0.961, 1.8 |
| spine-side-set 3:1 | tendon disc 70.7 x 12; bearings 52 x 15 at +/-14; shaft 25 x 110; half disc of the 135 wheel, 24 wide, 34 mm to front or rear | posed at (9.8, 0, -74.0); slides 0 to 30.4 toward (30.4, 0, -51.6); 8 ways: front or rear wheel x up, down, left, right | 0.339, 0.9 |
| spine-fe-motor (AKE90-8) | 107.5 x 43.5 | centre within 200 of the shaft point, axis within 10 deg of y, either way; tool room 20 in front of the plate; plate within 25 of a bone (pelvis) or the lower rim (belly) | 0.395, 1.4 known |
| spine-fe-mount | plate 113.5 x 6, drum 44 x 24, outboard bearing 42 x 9, all on the motor axis | rigid with the motor | 0.110, 0.3 |
| spine-fe-board | 64 x 51 x 17.5 | free near a bone | 0.029, 0.14 |
| spine-side-motor (AKH70-48) | 90 x 81.5 | within 150 of (9.8, 0, -74), axis within 10 deg of (0.93, 0, -0.36), near a bone | 0.518, 1.4 known |
| spine-side-mount | plate 96 x 6, drum 45 x 24 | rigid with the motor | 0.082, 0.22 |

- Totals [calc]: fe drive at 4:1 1.20 l, 3.14 kg; at 5.65:1 1.49 l, 3.64 kg; side 0.94 l, 2.52 kg.
- Rules: 5 mm between parts, to the skin and to the spine; sets may cross the hip plane. The sacrum is not a keep-out for the pelvis parts, it is something to hold on to (regions `near a bone`: only `hold`). Cable paths are not checked anywhere.
- `spine-side-top` (side drive on the piece below T8/9): out, at least 34 mm short (W:memo148 decision 4).

### 9.2 Results, mm (negative = short) (W:bodyplan/PLACEMENT.md, W:memo148 section 2)

| Pelvis content | Slack | What binds |
|---|---|---|
| Hip motors only | -10.3 | hip motor mounts on the s1-plate |
| + fe drive all in pelvis, 4:1 (`split-4to1`) | -16.1 | hip motor mounts on the hip balls |
| fe motor in the belly; side drive and fe shaft in the pelvis, 4:1 (`belly-4to1`) | -20.0 | fe set against side set; side set against side motor |
| Both drives in the pelvis, 4:1 (`pelvis-4to1`) | -26.7 | fe set against fe motor |
| Any layout at 5.65:1 | -30.5 | fe set against the skin |
| Belly: electronics + fe motor, 0 / 2 / 4 packs | -21.3 / -23.5 / -25.6 | converter against L5 and the skin |

- Each alone in the pelvis: fe set -14.7 (4:1; proof along its line -15.0), -30.2 (5.65:1); side set -2.5 (proof -2.7); fe motor + mount **-10.8** in the pelvis, **-16.9** in the belly; side motor + mount **-9.7**; hip motor + mount -10.1 (PLACEMENT.md, "Parts that miss even with nothing else").
- So even with no pulley at all, the fe motor held across the body and the side motor held fore-aft each miss by about 10 mm under these rules. Memo 148's summary does not mention those two.
- Best whole layout: belly beats both-in-pelvis, -21.3 against -26.7 (whole body plan).
- Bare motors, no mounts (memo 136): one 90 x 81.5 spine can with the hips -1.4, three -6.4 (-2.3 / -10.7 with the corrected measure).

## 10. Contradictions and surprises
1. **Memo 148 uses the 30 mm-spacing pose** (fe 80 down, side 60/60), while draft 0057 D3 and dg-012's rows use the 60 mm one (fe 65 down, side 70/50). The fe set was allowed to slide sideways but never up or down, so its "proof" of -15 mm holds for one depth only; the higher pose moves the shaft about 14 mm up.
2. Memo 148's shaft points sit about 2 mm lower than the live frame map puts them (-70.1 against -68.1; -74.0 against -72.3) [calc].
3. The 176 / 249 mm wheels multiply the drum's outside diameter; on its 20 mm cable radius they would be 164 / 230 mm. Also 24 mm wide holds two cables, which fail at motor peak (1.09) on 20 mm.
4. 4:1 passes only under a rule Joe has not accepted. Under 0009 as written the AKE90-8 needs 5.65:1; dg-012's 5.2:1 pick fails on the settled cables.
5. Memo 148 drew the old sector radii. For the back sector (45.4) and side (33.35) that is still right; two side cables need about 20 mm of width, not 12.
6. dg-012 quotes 6906 (5.0 kN) as good for the fe shaft with the drive on it. On settled loads it needs 5.35 kN: no longer.
7. "Everyday" means the governing payload bend in memo 137 (167) and the empty brisk bend in memo 147 (152 / 176).
8. AKH70-48 at 3:1 has 4 arcmin of play against the 1.9 budget; AKE90-8 at 4:1 has 2.25 against 2.2. Memo 148 does not mention play.
9. Memo 144 claimed the front cable pulls 43 to 58 % harder; memo 147's solve gives +18 % (+32 % at worst friction).
10. Memo 137 recommends the drive directly on each shaft; no geared unit passes that alone on fe, and only the strain wave gears (4.5 kg fe and 2.7 kg side sets [est], never placed) do it with no play.
