# Hip drives and thigh parts: extracted facts (helper notes, dg-015)

Refs: `T` = origin/claude/project-thread-tvkasd; `D1` = origin/exp/daedalus-dg-001-hip-arch:experiments/dg-001-hip-arch;
`Q` = origin/claude/project-thread-6q06wh:experiments/dg-012-component-list/package; `K` = origin/claude/project-thread-rvc775;
`WT` = working tree (branch claude/project-thread-6o2ic2). "computed" = I computed it here from the named files.
Frames. Model: x forward, y left, z up. H: origin at the RIGHT hip joint centre (HJC), same axes, +y is towards the midline.
E (Harmonia, seg.pelvis): x = 0 on the hip line, y = 0 midline, HJC at z = -97.754. Thigh frame: origin HJC, z down the leg is negative.
Status: records 0003, 0010, 0014 are PROPOSED; memo 143 is not accepted. 0009, 0019, 0037, 0044, 0046, 0047, 0050, 0053 are accepted.

## 1. Joint axes, ranges, hip centre
| Joint | Axis right / left | Range, deg | Source |
|---|---|---|---|
| hip_fe (+ flexion) | (0,-1,0) / (0,-1,0) | -31 .. 133.8 | WT:sim/models/freyja.xml L22, L52 |
| hip_aa (+ adduction, - abduction) | (1,0,0) / (-1,0,0) | -40.5 .. 25.6 | L23, L53 |
| hip_ier (+ internal) | (0,0,1) / (0,0,-1) | -44.2 .. 44.4 | L24, L54 |
| knee (+ flexion) | (0,1,0) both | -1.6 .. 141.9 | L30, L60 |

- Serial order: flexion (pelvis-fixed), then adduction, then rotation about the thigh's long axis; all through the HJC.
- HJC in the pelvis body frame (its origin is the lumbosacral pivot): (43.187, -/+87.8, -97.754) mm right/left. L19, L49. Hip to hip 175.6 mm.
- In frame E the same point is (0, -/+87.8, -97.754). WT:bodyplan/placement.yaml seg.pelvis/joint-spheres. Do not mix the two x origins.
- adr-0047 states 43.47 mm for x; the model has 43.187. WT:decisions/0047-hjc-anteroposterior.md D1.
- Hip to knee 398.374 mm (L26); knee to ankle 407.835 mm (L32).

## 2. Record 0010's architecture (T:decisions/0010-hip-actuation-architecture.md; PROPOSED)
**Axes (D1).** Axis 1 fixed in the pelvis; axis 2 carried by axis 1, perpendicular; axis 3 the thigh's long axis, carried by axis 2. All through the HJC.
- b1 = cos(phi)*(0,-1,0) + sin(phi)*(1,0,0); b2 = -sin(phi)*(0,-1,0) + cos(phi)*(1,0,0); b3 = (0,0,1). D1:package/hiparch/chain.py docstring, `axes`.
- phi = -25 to -27 deg, provisional. At -27: b1 = (-0.454, -0.891, 0) (D1(b)); b2 = (0.891, -0.454, 0) (computed). Left hip mirrored.
- Axis travel over the model's range at -27: axis 1 -38..148, axis 2 -49..53, axis 3 -97..54 deg (D1(e)). Recomputed with today's ranges: same.
  At -10: -35..138, -45..36, -62..48. At 0: the model's own ranges (computed).
- Conditioning at -27: smallest singular value 0.633, floor 0.5; turns beyond -33 deg are excluded (D1(d)).

**Units (D2).** One AKE90-8 per main axis, each through its own cable stage, no coupling. Record 0010's ratios, at 1.6 m/s sizing:
axis 1 2.5 to 2.7, axis 2 3.3 to 3.7 on the vendor chart (3.0-3.2 and 4.1-4.4 on the table line). Memo 143 names them 2.45 and 3.3314 (Q:scripts/leg_map_hip.py RECORD_N).
- **Drum and wheel diameters and widths: not found in 0010** ("the pulley radius is not decided here"). It uses an illustrative 45 mm joint pulley:
  2.5 and 3.0 kN at 114 and 136 N m (D2(e)). Sizes appear only in memo 143 (section 3).

**Placement (D4b).** Motor 1 in the pelvis above the joint; motor 2 on the link between axis 2 and the rotation axis; rotation unit in the thigh.
Best pose, frame H, mm, right hip (D1:package/results/fit_packs.json#packs/"hip/ake90-8x2+ak80-64/PC/none/turn-27"/parts):
| Part | Moves with | Centre | Can axis | Can |
|---|---|---|---|---|
| motor 1 | pelvis | (-25.1, 30.3, 68.2), 78.8 from HJC | (-0.038, 0.059, 0.998) | 107.5 x 43.5 |
| motor 2 | carrier (follows axes 1 and 2, not rotation) | (6.3, -2.7, -101.3) | (0.378, -0.277, 0.884) | 107.5 x 43.5 |
| rotation unit | thigh | (15.0, -3.4, -189.4) | (0.154, -0.168, 0.974) | 98 x 61.9 (AK80-64) |
| joint keep-out | joint | (0,0,0) | - | sphere, 45 mm RADIUS |

Variant with an AKE90-8 as rotation unit ("hip/ake90-8x2+ake90-8/PC/none/turn-27"): motor 1 (-16.9, 21.5, 68.9), motor 2 (5.4, -3.4, -100.9),
rotation (8.5, -1.1, -180.5), slack +3.11 mm.

- Slack +4.06 mm (motor 1 against the ball). Other terms: motor 2 against motor 1 over the range 4.38, the two pelvis cans 5.21 apart at midline,
  neutral skin margin 9.16 (5 required), skin over the range 5.03 (same file, `verified/terms`).
- Motor 1 lies flat, 46 to 90 mm above the HJC (D4(b)). The can axes are free: they are NOT parallel to the axes they drive (D4(e)).
- Ball radius 35 mm: +5.99; 45 mm: +4.06; 55 mm: -1.90 mm (`.../rj35`, `.../rj55`).
- Both main units below the joint (CC, phi -25): +2.39 (fits). Both in the pelvis (PP): -7.72. One pelvis, one thigh below rotation (PT): -9.38.
  Three AKE90-8: -4.37 / -4.59. Same file.
- Placed: motor cans and the ball, in the sculpted skin less 5 mm, 590 hip poses, NO spine module in the pelvis.
  NOT placed: structure, bearings, pulleys, cables, rotation ratio stage, drivers, encoders, wiring (D4(e)).

**Conditionality (D5).** At T_rep = 55 N m the pair fails the envelope row (1.12 to 1.29). It closes at T_rep 62 to 71 N m. That included 1.6 m/s; memo 143 closes it at 1.4 m/s.

## 3. Memo 143's revision (Q; memo: origin/claude/project-thread-6q06wh:docs/memos/memo143-component-list.md)
Ratio rule: the largest ratio that keeps the fastest 1.4 m/s sample at or below 0.90 of the chart's zero-torque speed, rounded down to 0.05 (Q:scripts/leg_map_hip.py `pick`).

| Cable stage | Axis 1 | Axis 2 | Rotation | Source: Q:data/derived/leg_parts.json |
|---|---|---|---|---|
| Ratio | 3.35 | 4.20 | 3.0 | `ratio` |
| Wheel diameter, mm | 100.5 | 126.0 | 90.0 | `wheel_od_mm` |
| Wheel and drum width, mm | 35.27 | 31.64 | 32.08 | `width_mm` |
| Rim corner from HJC, mm | 53.25 | 64.96 | 47.77 | `corner_radius_mm` |
| Drum diameter, mm | 30 | 30 | 30 | `drum_od_mm` |
| Rope tension at 1.4 m/s peak, N | 2266 | 2153 | 1266 | `tension_demand_n` |
| Rope tension at motor peak 170 N m, N | 11333 | 11333 | 11333 | `tension_at_motor_peak_n` |
| Radial load on drum bearing, N | 2719 | 2584 | 1519 | `bearing_radial_n` |

- Rope: 2 x 3 mm per side, Marlow D12 DM20 (12x1 Dyneema), 12.3 kN a strand, D/d = 10. Needs an equaliser that is not designed. Q:data/shortlists/leg-hip-axis1.yaml.
- Strength: u = 2 x tension at motor peak / total break = 0.9214 on every AKE90-8 stage; one strand was 1.8428. Q:data/derived/cable_strength.json.
- Alternatives at the same strength rule (`choices`; diameter x width, mm):
  | Rope | u | Drum | Axis 1 wheel | Axis 2 wheel | Rotation wheel |
  |---|---|---|---|---|---|
  | 4 x 2.5 mm | 0.829 | 25 | 83.75 x 56.1 | 105 x 50.1 | 75 x 50.8 |
  | 2 x 3 mm (chosen) | 0.921 | 30 | 100.5 x 35.3 | 126 x 31.6 | 90 x 32.1 |
  | 1 x 4 mm | 0.837 | 40 | 134 x 24.8 | 168 x 22.4 | 120 x 22.7 |
  | 1 x 5 mm | 0.519 | 50 | 167.5 x 30.1 | 210 x 27.0 | 150 x 27.4 |
- Full discs are listed; "a sector covering the travel would do on axes 1 and 2" (leg-pelvis.yaml, pelvis.hip1.wheel note).
- Creep and bend life not checked. Rope length assumes 150 mm between centres.
- No wheel was ever placed; the axis 1 and axis 2 wheels share one joint centre (leg-hip-axis1.yaml `fit_note`).

**Part rows, two-motor hip.** "repo" = a file in the repo; "fetch" = summarising web fetch; "estimate" = the source's own label; "derived" = computed there.
Pelvis counts are for both sides, thigh counts per side. Every row's `status` is `estimated`.
| Part | Qty | Shape, mm | kg each | Kind |
|---|---|---|---|---|
| pelvis.hip1.motor AKE90-8 | 2 | cyl 107.5 x 43.5 | 1.4 | repo |
| pelvis.hip1.drum | 2 | cyl 30 x 35.27 | 0.067 | estimate |
| pelvis.hip1.wheel | 2 | cyl 100.5 x 35.27 | 0.34 (45 % fill) | estimate |
| pelvis.hip1.rope | 2 | 0.017 l | 0.016 | estimate |
| pelvis.hip1.drum-bearing 6905 | 2 | 25 x 42 x 9 | 0.042 | repo |
| pelvis.hip1.mount | 2 | 0.056 l (6 mm plate, 117.5 across) | 0.15 | estimate |
| pelvis.hip1.driver ODrive Pro | 2 | 64 x 51 x 17.5 | 0.14 | fetch |
| pelvis.hip1.rotor-encoder | 2 | 0.002 l | 0.003 | estimate |
| pelvis.hip-joint-room (half of each 45 mm ball) | 1 | 0.3 l | 0 | estimate |
| pelvis.hip-encoders (29 mm ring) | 6 | 0.003 l | 0.012 | estimate |
| pelvis.struct-frame, box hip to hip | 1 | 60 x 175.6 x 60, 2.5 wall 6061 | 0.273 (0.474 at hip and spine motor peak) | derived |
| pelvis.main-bearing-hip-axis1 NKI 25/20 | 4 | 25 x 38 x 20, pair 50 apart (assumed) | 0.066 | derived |
| thigh.hip2.motor AKE90-8 | 1 | cyl 107.5 x 43.5 | 1.4 | repo |
| thigh.hip2.drum | 1 | cyl 30 x 31.64 | 0.06 | estimate |
| thigh.hip2.wheel | 1 | cyl 126 x 31.64 | 0.479 | estimate |
| thigh.hip2.rope | 1 | 0.018 l | 0.017 | estimate |
| thigh.hip2.drum-bearing 6905 | 1 | 25 x 42 x 9 | 0.042 | repo |
| thigh.hip2.mount / driver / rotor-encoder | 1 each | as pelvis | 0.15 / 0.14 / 0.003 | est / fetch / est |
| thigh.main-bearing-hip-axis2 NKI 25/20 | 2 | 25 x 38 x 20, 50 apart | 0.066 | derived |
| thigh.hiprot.motor AKE90-8 | 1 | cyl 107.5 x 43.5 | 1.4 | repo |
| thigh.hiprot.drum | 1 | cyl 30 x 32.08 | 0.061 | estimate |
| thigh.hiprot.wheel | 1 | cyl 90 x 32.08 | 0.248 | estimate |
| thigh.hiprot.rope | 1 | 0.016 l | 0.016 | estimate |
| thigh.hiprot.drum-bearing 6905 | 1 | 25 x 42 x 9 | 0.042 | repo |
| thigh.hiprot.mount / driver / rotor-encoder | 1 each | as above | 0.15 / 0.14 / 0.003 | est / fetch / est |
| thigh.hiprot.idlers, turn the rope 90 deg | 2 | cyl 30 x 10 | 0.03 | estimate |
| thigh.hiprot.idler-bearings 6805 | 2 | 25 x 37 x 7 | 0.021 | repo |
| thigh.main-bearing-hip-rotation 32006 X | 2 | 30 x 55 x 17, pair 60 apart (assumed) | 0.145 | derived |
| thigh.knee.motor RI85-PH kit | 1 | cyl 85 x 31.5 | 0.411 | repo |
| thigh.knee.housing with trunnions | 1 | 91 x 55.5 outside | 0.27 | estimate |
| thigh.knee.screw 16 x 4 | 1 | cyl 16 x 148.7 | 0.235 | estimate |
| thigh.knee.nut Steinmeyer 1416 | 1 | cyl 28 x 53, flange ~48 | 0.15 (est.) | fetch |
| thigh.knee.push-tube | 1 | 24/19 x 95.7 | 0.044 | estimate |
| thigh.knee.rod-end M10 | 1 | 26 x 14 x 56 | 0.075 (est.) | fetch |
| thigh.knee.driver / rotor-encoder | 1 each | 64 x 51 x 17.5 / 0.002 l | 0.14 / 0.003 | fetch / est |
| thigh.knee.screw-bearings 7201B | 2 | 12 x 32 x 10 | 0.038 | fetch |
| thigh.knee.trunnion-bearings 6905 | 2 | 25 x 42 x 9 | 0.042 | repo |
| thigh.main-bearing-knee NKI 20/16 | 2 | 20 x 32 x 16, 65 apart (assumed) | 0.04 | derived |
| shank.knee.crank, 30 mm arm | 1 | 0.024 l | 0.101 | estimate |
| thigh.bone 7075 | 1 | tube 34/18 x 398.4 | 0.7315 | derived |
| thigh.knee-fall-absorber | 1 | 0.1 l | 0.4 | estimate |
| thigh.harness / shell-skin / knee-encoder | 1 each | 0.03 l / 0 / 0.003 l | 0.08 / 0.909 / 0.012 | estimate |

Sources: Q:data/components/{leg-pelvis,leg-thigh,leg-shank,struct-pelvis,struct-thigh}.yaml, by id.
- Bearing static safety (at 0053 ceilings / at motor peak): axis 1 2.53 / 1.79; axis 2 2.84 / 1.98; rotation 2.98 / 2.06; knee 1.90 / 3.93.
  Deep-groove 6008 fails (0.68 / 0.77 / 0.78 hip). Needles take no thrust: washers needed. Q:data/derived/struct_bearings.json, struct yamls.
- The drum bearing 6905 is under-rated at motor peak: about 5.7 kN against C0 4.55 kN (leg-pelvis.yaml note).
- Joint torque at motor peak against the 0053 ceiling, N m: axis 1 569.5 / 455.5; axis 2 714 / 542.6; rotation 510 / 227.8; knee 235.6 / 635.8.
  All three hip axes exceed it. Q:data/derived/struct_sections.json#ceiling_against_shortlisted_motor_peak.
- Listed but not the primary: hip1x2 (2 motors, 2.9:1, wheel 87), hip2t15 (5.0:1, wheel 150), hiprotple (PLE080 80 x 133.5, 2.15 kg, 5 mm too long),
  hiprotak10 (AK10-9 V3, 6:1, wheel 150), kneel5 (5 mm lead, 36 mm crank), kneerod (AKE90-8, 2.45:1).

## 4. Demand at 1.4 m/s, UNFACTORED
938 leg-strides, 17 subjects, 100 frames a stride. Basis D = `dataset_direct_fe` (dataset's own flexion moment; adduction and rotation stay the model's).
Basis A = `a_filtered` (model). ENVELOPE.md names D as the sagittal sizing basis; the hip's u is the worse of the two.
Torque columns match Q:data/derived/leg_forces.json; signs, p95 speeds, power and angles are computed here with Q:scripts/leg_hiplib.py.

**Joint space (model hinges, phi = 0)** torque in N m, speed in rad/s
| Axis | Basis | Peak (+ / -) | p95 of stride peaks | RMS | Speed max / p95 | Power max / min, W | Angle, deg |
|---|---|---|---|---|---|---|---|
| Flexion | D | 82.0 (+72.8 / -82.0) | 66.9 | 27.7 | 5.33 / 4.60 | 265 / -93 | -32.6..49.7 |
| Flexion | A | 138.7 (+138.7 / -106.2) | 70.7 | 21.5 | 5.33 / 4.60 | 414 / -152 | same |
| Adduction | D = A | 122.6 (+65.3 / -122.6) | 87.0 | 34.2 | 2.87 / 2.48 | 147 / -109 | -25.7..11.3 |
| Rotation | D = A | 57.0 (+57.0 / -26.8) | 23.5 | 5.7 | 4.24 / 2.91 | 54 / -81 | -31.7..18.5 |

**Mechanism axes, phi = -27**
| Axis | Basis | Peak (+ / -) | p95 | RMS | Speed max / p95 | Power max / min, W | Angle, deg |
|---|---|---|---|---|---|---|---|
| Axis 1 | D | 98.5 (+98.5 / -81.3) | 78.1 | 28.4 | 4.82 / 4.29 | 216 / -168 | -28.8..49.5 |
| Axis 1 | A | 113.9 (+113.9 / -78.8) | 71.3 | 22.3 | 4.82 / 4.29 | 287 / -173 | same |
| Axis 2 | D | 118.2 (+64.2 / -118.2) | 89.3 | 33.5 | 3.84 / 3.03 | 175 / -107 | -29.5..26.2 |
| Axis 2 | A | 135.7 (+112.7 / -135.7) | 89.5 | 33.5 | 3.84 / 3.03 | 209 / -120 | same |
| Axis 3 | D = A | 57.0 (+57.0 / -26.8) | 23.5 | 5.7 | 4.27 / 2.99 | 49 / -77 | -35.8..16.5 |

**Knee** (Q:data/derived/leg_forces.json#knee): D 82.8 peak, 67.3 p95, 20.3 RMS; A 159.0 / 94.9 / 25.5; speed 7.86 rad/s; flexion to 77.7 deg.
Stand-ins: stairs 102.6 N m at 40-90 deg, sit-to-stand 64.9 N m at 85-100 deg (literature; Q:data/load_basis/leg.yaml).

**Static hip cases** (flexion, adduction, rotation, N m): standing 1.31, 0.60, 0.00; range-of-motion sweep 35.64, 23.42, 0.01. Q:scripts/leg_hiplib.py STATIC.
No stairs, sit-to-stand, stumble, running or fall case exists for the hip (T:0010 "Not covered"; Q:data/load_basis/leg.yaml).
WT:sim/runs/ENVELOPE.md (today's model, left leg, A) reads flexion 138.4, adduction 122.5, rotation right 56.8 N m: within 0.3 of the table. Adduction and rotation rows there are flagged "provisional, outside band".

**Rows (WT:decisions/0009-actuator-sizing-method.md D4).** Hip and knee are class "balance". Pass at u <= 1.
| Row | Demand | Factor | Against |
|---|---|---|---|
| Envelope | every (torque, speed) sample | 1.5 on torque, none on speed | torque-speed boundary, capped at T_rep |
| Recurring peak | p95 of stride peaks | 1.5 | T_rep |
| Tail | largest sample | 1.0 | T_mom = T_pk, and the boundary |
| Thermal | RMS, each case taken as continuous | 1.25 | T_cont |
| Life | cubic mean | 1.0 | unrated: no catalog life rating |

- Geared unit: T_rep = T_cont (0009 D6 default). AKE90-8: T_rep = T_cont = 55, T_pk = 170 N m.
- Gearless frameless kit: T_rep = T_pk (WT:decisions/0046). 1.4 m/s is the only sizing speed (0050).

**Memo 143 scores, vendor chart at 48 V** (Q:data/derived/leg_hip.json)
| | Envelope D / A | Peak (worse) | Thermal | Ratio window that closes | 43.2 V | 39 V |
|---|---|---|---|---|---|---|
| Axis 1, n 3.35 | 0.9131 / 0.8921 | 0.733 | 0.212 | 3.05 to 3.55 | 5.69 | past top speed |
| Axis 2, n 4.20 | 0.8731 / 0.9968 | 0.656 | 0.199 | 4.20 to 4.65 | 1.21 | past top speed |
| Rotation, n 3.0 | 0.589 | 0.237 | 0.050 | 1.6 to 4.2 | 0.59 | 0.59 |

- Axis 2 also opens at cable efficiency 0.90 (1.048) or doubled rotor inertia (1.069), and fails 1 of 17 leave-one-subject-out folds (AB15). Same file.
- Rotation direct on the axis fails: 1.545. Same file, `rotation`.
- Knee, RI85 with 4 mm screw: envelope 0.805, peak 0.610, tail 0.537, thermal 1.677 (stairs taken as continuous). Fails as written. Q:data/shortlists/leg-knee.yaml.

**Turn scan** (each at its own rule ratio, AKE90-8, chart, envelope; Q:data/derived/leg_hip.json#turn_scan_chart)
| phi | axis 1: n, D, A | axis 2: n, D, A |
|---|---|---|
| 0 | 3.00, 0.777, 1.335 | 5.65, 0.696, 0.696 |
| -5 | 3.10, 0.790, 1.252 | 5.65, 0.694, 0.710 |
| -10 | 3.25, 0.807, 1.146 | 5.70, 0.695, 0.729 |
| -15 | 3.25, 0.851, 1.090 | 5.25, 0.743, 0.798 |
| -20 | 3.30, 0.880, 1.009 | 4.70, 0.809, 0.891 |
| -25 | 3.35, 0.902, 0.923 | 4.35, 0.853, 0.964 |
| -27 | 3.35, 0.913, 0.892 | 4.20, 0.873, 0.997 |
| -30 | 3.35, 0.931, 0.852 | 4.05, 0.890, 1.033 |

On basis D alone every turn from 0 to -30 closes. Only basis A forces the turn.

## 5. Load check: can it be re-run here? YES
- **Entry points:** Q:scripts/leg_map_hip.py `main()` (whole hip study); Q:scripts/leg_hiplib.py `score(unit, cases, axis, ratio, eta)` for one motor,
  ratio and axis; `turned(basis, phi)` maps the strides to any turn. Core: Q:vendor/dg-001-hip-arch/hiparch/{chain,rows,catalog,curves,demand}.py.
- **Per-stride arrays ARE in the branch, not only on Joe's PC:** Q:vendor/dg-001-hip-arch/data/trials_walk_1p4.npy, 4 502 528 bytes, float32, 469 strides x 100
  frames x 24 channels (angle, speed, model torque, dataset moment; both legs), with trials_walk_1p4.json (85 281 bytes).
  Full set with 1.4 and 1.6 m/s: D1:package/data/trials_walk_treadmill.npy (33.9 MB). Knee: Q:vendor/dg-002-knee/data/knee_trials_1p4.npy (938 128 bytes).
  They are not in the working tree: extract the branch.
- **It also needs** catalog/actuators/ and its chart image, at the same repo-relative path. The scripts WRITE into the package, so run them on a copy.

```
mkdir -p /tmp/hx/q && cd /home/user/freyja
git archive origin/claude/project-thread-6q06wh experiments/dg-012-component-list catalog | tar x -C /tmp/hx/q
cd /tmp/hx/q && /home/user/freyja/.venv/bin/python -B experiments/dg-012-component-list/package/scripts/leg_map_hip.py
```
- **Ran once, 48 s. Reproduced:** axis 1 n 3.35 u = 0.91312; axis 2 n 4.20 u = 0.99681. Every file in data/derived/ came out byte-identical.
- **Any other ratio, motor or turn** (add Q:scripts to sys.path in the copy):
```
from leg_hiplib import *
U = catalog.load("cubemars-ake90-8-kv35", 48, "chart")   # or another catalog id with "two_point"
T = turned("dataset_direct_fe", -10.0)                   # or "a_filtered"; phi in deg
s = score(U, T, 0, 3.25)                                 # axis index 0/1/2, ratio
```
  Tried: phi 45, n 3.0 / 3.0 gives axis 1 1.007 D / 1.250 A and axis 2 1.176 D / 1.078 A. phi -27, n 2.0 / 2.0 gives 1.455 / 1.502 and 1.727 / 1.979.
- **Limits.**
  - `turned` turns axes 1 and 2 about the vertical only, both perpendicular, axis 3 along the thigh. A tilted, reordered or non-perpendicular set needs new kinematics
    (extend chain.py `axes`/`solve`). A constant 2 x 2 or 3 x 3 coupling already works through `rows.Layout(J)`.
  - Charts exist in the reader for AKE90-8 and AK10-9 V3 only (curves.py CALIB); every other motor uses the straight line through its two table points.
  - Frameless kits: `catalog.load` sets T_rep = T_cont for ALL units. Use `.with_trep(U.t_pk, "adr-0046")` for a gearless kit or the score is wrong.
  - Fit is separate: D1:package/hiparch/fit.py and study_fit.py. I did not run them.

## 6. Motors (WT:catalog/actuators/cubemars-<id>.md front matter, 48 V; torque and speed at the unit's output)
| Motor | OD x L, mm | kg | Rated / peak, N m | Rated / no-load, rpm | T_rep used | Price, USD |
|---|---|---|---|---|---|---|
| AKE90-8 KV35 (8:1; no driver, no encoder) | 107.5 x 43.5 | 1.400 | 55 / 170 | 120 / 210 (chart 172) | 55 | 483.90 |
| AKH70-16 (driver, 2 encoders) | 90 x 60.5 | 0.879 | 26 / 78 | 90 / 105 | 26 | 598.90 |
| AKH70-48 (driver, 2 encoders) | 90 x 80.5 | 1.396 | 74 / 222 | 28 / 35 | 74 | 698.90 |
| AK10-9 V3 (driver, 2 encoders) | 98 x 61.7 | 0.940 | 18 / 53 | 235 / 320 | 18 | 698.90 |
| AK10-9 V2 (driver, 2 encoders) | 98 x 61.7 | 0.960 | 18 / 48 | 228 / 320 | 18 | 698.90 |
| AK80-64 (driver, 1 encoder; fit stand-in for rotation) | 98 x 61.9 | 0.850 | 48 / 120 | 48 / 75 | 48 | 889.90 |
| RI85-PH KV85 kit, welded (connector: L 32) | 85 x 31.5 | 0.411 | 2 / 5 | 3042 / 4080 | 5 | not found |
| RI115-PH KV40 kit, welded | 115 x 41 | 1.108 | 5.5 / 16 | 1430 / 1920 | 16 | 199.90 |
| RO100 KV55 lite kit (standard: 113.5 x 36.2, 0.71 kg) | 108.3 x 28 | 0.525 | 4 / 12 | 2000 / 2550 | 12 | not found |
| RO60 KV115 lite kit (standard: 73.8 x 23, 0.248 kg) | 70.5 x 15 | 0.195 | 0.8 / 2.4 | 4200 / 5520 | 2.4 | not found |
| RI100 KV105 kit | 104 x 26 | 0.500 | 1.76 / 4.95 | 2825 / 4368 | 4.95 | not found |

- All motor numbers above are catalog files in the repo, not fetch summaries. Prices are single units read 2026-12-03.
- AKE90-8 chart: image catalog/actuators/actuator-torque-curves/cubemars-ake90-8-kv35.jpg, read by curves.py: 18.05 rad/s (172 rpm) at zero torque, about 132 rpm at 55 N m.
  At the joint that is 5.39 rad/s at 3.35:1 and 4.30 rad/s at 4.2:1, against demands of 4.82 and 3.84 (computed).
- No vendor repeated-peak rating for the AKE90-8: CubeMars's 2026-12-11 answer names only a 1000 h endurance test at rated torque (quoted in Q:data/shortlists/leg-hip-axis1.yaml `life`; the answer itself: not found).
- RO60 is shortlisted for the ankle only, not the hip or knee (Q:data/shortlists/leg-ankle.yaml).
- Frameless on the hip axes at 1.4/1.6 m/s, record 0010 D5(e): RI115 u 0.48-0.50, RO100 lite 0.52-0.55, RI85 0.63-0.67, motor rows only. Needs 23:1 to 87:1 and a gear stage that has no catalog entry, size or mass.
- AKH70 units fail the hip: 48 is too slow (3.67 rad/s no-load), 16 scores 4.80 (T:0010 Rejected options; claim C3, C6).

## 7. The thigh row
**Second hip motor** ("on the link below the joint"): the carrier between axis 2 and the rotation hinge, inside the top of the thigh's skin. It follows flexion and adduction,
not rotation: the thigh turns round it. 0010 places it at (6.3, -2.7, -101.3) mm from the HJC. Its cable drives axis 2.
Memo 148 treats it as a plain thigh part (seg.thigh `hip2-motor`), fixed to the thigh. That loses the relative rotation (my reading of placement.yaml; no rule there turns it).

**Rotation.** Wheel 90 x 32 mm, 3:1, on the thigh axis, with two 32006 X bearings beside it. Motor and wheel side by side need about 159 mm; the thigh gives 130 mm at 110 mm down,
so the motor lies elsewhere and two idlers turn the rope 90 deg (Q:data/shortlists/leg-hip-rotation.yaml). 0010 D3(a) puts the unit's body 80 to 230 mm below the HJC.

**Knee** (K:decisions/0014-knee-actuation-concept.md D1-D7, proposed).
- RI85-PH housed 91 x 56 mm on a trunnion 200 mm above the knee, 10 mm forward of the hip-knee line, top 172 mm below the HJC. In line with the thigh; it swings on the trunnion.
- 16 mm screw, 4 mm lead, 56 mm stroke, 30 mm crank on the shank, theta0 125 deg, BEHIND the knee axis; the link pushes to extend. Ratio 22.2 at 0, 47.1 at 66, 25.3 at 120, 7.6 at 140 deg.
- Margin to skin: motor 14.4, screw tube 7.8, rod end 13.8 mm (on the envelope before adr-0047's hip move; the record asks for a rerun).
- With the top 120 mm of thigh left to the hip, the motor fits in line at centre stations 150 to 320 mm below the HJC (D7). It may move down if the hip needs room.
- **Front of the knee stays empty:** the fan from 30 deg above the front of the knee to 30 deg past the front of the shank, at any flexion. Hard core of the joint within 35.8 mm of the axis
  (40 kN cap, 14 mm stroke), target 21.8 mm (20 kN, 28 mm). Room there 49.75 mm (D3, D4).
- Fallback AKE90-8 across the thigh with a 2.45:1 rod, stations 180 to 260 mm; fails stairs (1.27).

**Driver boards.** Three ODrive Pro per thigh (hip 2, rotation, knee), 64 x 51 x 17.5 mm, 0.14 kg, need a cooled face; one per side in the pelvis.

**Room in the thigh:** largest circle inside a 5 mm shell, radius in mm, by depth below the HJC (WT:data/envelope/thigh_R_sections.csv `cheb_r_t5_mm`)
| 0 | 40 | 60 | 80 | 100 | 120 | 150 | 200 | 250 | 300 | 350 | 398 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 78.8 | 80.9 | 74.1 | 69.0 | 66.3 | 63.5 | 59.8 | 56.9 | 54.5 | 50.6 | 46.1 | 41.6 |

The circle's centre is 21 mm behind the HJC at 0, 11 behind at 80, 4 behind at 150 (`cheb_cx_mm`). An AKE90-8 (r 53.75) has 3 mm of radius to spare at 200 mm.

**Memo 148's parts as placed** (rules WT:bodyplan/placement.yaml seg.thigh; sizes splits/jnt.hip.yaml sp.hip.ake90-mounted, jnt.knee.yaml sp.knee.ri85-mounted, fitouts/fo.thigh.femur-a.yaml;
poses from WT:bodyplan/placements/pl.2329b57a084a.json, a run that does NOT fit, -20.51 mm). In-line motors carry a 4 mm casing in the run.
| Tenant | Shape, mm | Rule | Centre in that run |
|---|---|---|---|
| hip2-motor | cyl 107.5 x 43.5 | within 150 of HJC, 20 mm tool room | (-29.1, -7.9, -72.4) |
| hip2-mount (rigid with it) | plate 113.5 x 6; drum 30 x 31.6; bearing 42 x 9, stacked on the output end | attached | - |
| rotation-motor | cyl 107.5 x 43.5 | z -250..-115, axis within 5 deg of vertical | (33.2, -7.5, -178.7) |
| rotation-mount | plate 113.5 x 6; drum 30 x 32.1; bearing 42 x 9 | attached | - |
| rotation-stage | wheel 90 x 32 + bearings 55 x 34, 33 apart | on the axis, z -230..-80 | (0, 0, -145.6) |
| knee-drive | cyl 91 x 55.5, 0.68 kg | z -300..-150, tilt <= 15 deg | (6.1, -4.2, -228.0) |
| knee-drive-screw | cyl 28 x 149 | attached | - |
| hip-boards x 2, knee-board | box 64 x 51 x 17.5 | beside the bone | (6,33,-326) (-6,57,-45) (51,-12,-91) |
| hip-ball | sphere r 65.0 (axis 2 wheel's rim corner) | fixed at HJC | (0,0,0) |
| bone | tube 34 across, 398.4 | wall | thigh axis |
| knee-fall-zone | box 15.6 x 80 x 80 | reserved | (43.6, 0, -358.4) |
| knee-bearings 0.026 l; sensors 0.003 l; harness | no shape | spread | - |

- Not placed: hip ropes, rotation ropes and idlers, knee crank and rod, board cables (`not_placed`).
- What each part costs (WT:bodyplan/PLACEMENT.md L295-302): all -20.5; without hip2-motor -12.7; without rotation-stage -9.1; without rotation-motor -7.0; without knee-drive -5.2 mm.
- Each alone in the thigh: hip2 +5.4, rotation motor +1.2, rotation stage +13.3, knee drive +8.6, boards +10.9 mm (`room_alone`).
- Bare motors only (memo 136 rules): +5.6 to +6.6 mm (PLACEMENT.md L288-291).

## 8. Room the hip needs, and conflicts with the spine
**Clearance rules.** 5 mm shell and 5 mm grown on every part (WT:bodyplan/policy.yaml `clearance_mm`); parts held within 25 mm of bone; 20 mm tool room; mounting plate 3 mm wider all round (memo 148).
Memo 148 checks the hip at the neutral pose only ("joint motion other than the spine's bend over the belly" is not checked).
The only hip sweep is dg-001's: 590 poses, cans and ball only (section 2). No swept volume with a wheel, cable or structure: not found.

**Keep-outs at each hip centre:** r 45 mm (0010); r 53.3 mm in the pelvis and r 65.0 mm in the thigh (memo 148, whole balls round the wheel corners).

**Fall zones, frame E, mm** (placement.yaml seg.pelvis/fall-zones; estimate, 0.1 l each):
- Buttock: box 29 x 58.7 x 58.7 at (-114.4, -/+46.7, -70.7). Hip side: box 58.7 x 29 x 58.7 at (-5.0, -/+143.8, -88.5).
- WT:decisions/0037 D3: hip lateral and buttock each 540 J, stroke 113 / 57 / 29 mm at 10 / 20 / 40 kN; interface rated 1.5 x the cap, 60 kN through the pelvis box at 40 kN. No cap set (0044).
- 0037 also calls the top 40 mm of the thigh the "hip zone", 81.25 mm radius. The 29 mm boxes are the 40 kN stroke with nothing for the absorber's own depth.

**Pelvis results, memo 148** (WT:bodyplan/PLACEMENT.md, docs/memos/memo148-mounted-parts.md)
| Pelvis holds | Slack, mm |
|---|---|
| Hip motor alone on the bones, with plate, drum, bearing | -10.1 |
| Hips only | -10.3 (binds on s1-plate, buttock zones and hip balls) |
| Hips, hip balls removed | +6.2 |
| Hips + forward-back drive 4:1 (176 mm pulley) | -16.1; -10.9 without the balls |
| Hips + forward-back shaft + side shaft and motor, 4:1 | -20.0 |
| Hips + both spine motors, 4:1 | -26.7 |
| Any 5.65:1 layout (249 mm pulley) | -30.5 |
| Hips, bare motors, memo 136 rules | +4.3 |

- Spine forward-back shaft set alone: -14.7 (176 mm pulley), -7.7 (140), -6.4 (120 or less), -30.2 (249). WT:docs/levers.md L67.
- Spine shafts sit at E (-53.3, 0, -70.1) across the body and from (9.8, 0, -74.0) fore-aft; the forward-back one is only 28 mm above and 53 mm behind the hip line. placement.yaml spine-fe-set, spine-side-set.
- s1-plate: disc 60 x 12 at (-25.7, 0, -7.0).
- When the balls are removed the hip motor lands at E (-32.2, -/+64.0, -75.0), axis vertical (pl.f69d4f215737.json): on the hip joint itself. So +6.2 is not a usable layout, only a measure of the balls' cost.
- 0010 D6: the old reserved spine module sits 0.31 mm above the HJC; the 0010 layout is 10.0 mm short with it, 5.3 mm short with one module on the midline (`tp`).
- Open levers listed (levers.md L67, L72): smaller hip wheel, a wheel that sweeps only its arc, a 30 mm spine drum, a smaller rotation motor, a shorter knee screw.

## 9. Surprises and contradictions
1. The hip closes with no voltage margin: axis 1 is 0.913 at 48 V and 5.69 at 43.2 V. Memo 143 puts an empty 13-cell pack at 39 V, past the motor's top speed on both axes.
2. Axis 2's 4.20 is the bottom edge of its window (4.20 to 4.65): a smaller axis 2 wheel through less ratio fails at once. Axis 1 can go down to 3.05 (45.8 mm radius wheel).
3. On the dataset basis (the one ENVELOPE.md names) no turn is needed: phi 0 scores 0.777 / 0.696. The -27 deg turn exists only to survive the model's flexion torque (1.335 at phi 0).
4. 0010's "45 mm" is a ball RADIUS; memo 143's wheels (corners at 53.3 and 65.0) do not fit in it, and both wheels sit at the same centre. No search has held either wheel.
5. 0010 says its layout fits by 4.1 mm; under Harmonia's rules the same pose is about 1 mm short, though a fresh search gives +4.3 (WT:docs/memos/memo136-harmonia-placement.md P4).
6. Splits still say rotation is an AK10-9 V3 (sp.hip.two-ake90-turned), but at 1.4 m/s it needs a 150 mm wheel that does not fit; memo 143 moved to an AKE90-8.
7. 0010's rotation unit in the winning fit is an AK80-64 can (98 mm), which is not the recommended motor. With an AKE90-8 can the slack is 3.1 mm.
8. All three hip axes exceed the 0053 torque ceiling (section 3), so choosing AKE90-8 there triggers a structure redesign flag.
9. Knee: 0014 says thermal 0.47 passes; memo 143 says 1.68 fails. Same drive; the difference is only whether stairs count as continuous.
10. Harmonia fixes hip motor 2 to the thigh; 0010 puts it on the link above the rotation hinge, so its clearance to the rotation stage must hold over 151 deg.
