# Leg helper notes (hip, knee, ankle; thigh, shank, foot, hip parts in the pelvis)

Walk data: 1.4 m/s only, 469 strides, 938 leg-strides, 17 subjects. u = demand over capability; 1.0 or less passes. "Dataset" is the dataset's own
sagittal moment, the sizing basis of `sim/runs/ENVELOPE.md`; "model" is A_filtered. Nothing here is placed: `passes` in the shortlists is about load.

## Findings

1. **The hip's envelope row closes at 1.4 m/s, but only with new cable ratios.** AKE90-8, T_rep = 55 N m, axes turned -27 deg, vendor chart:

   | | Ratio | Dataset | Model | Strides over (worst basis) |
   |---|---|---|---|---|
   | Axis 1, record 0010's ratio | 2.45 | 1.205 | 1.225 | 35 of 938, 3.7 % |
   | Axis 2, record 0010's ratio | 3.33 | 1.070 | 1.223 | 5 of 938, 0.5 % |
   | Axis 1, re-picked | 3.35 | **0.913** | 0.892 | 0 |
   | Axis 2, re-picked | 4.20 | **0.873** | **0.997** | 0 |

   Earlier worst with 1.6 m/s: 1.235 (`vendor/dg-001-hip-arch/results/turned_final_chart.json`, margin design). Dropping 1.6 m/s alone moves it by 0.01.
   What closes it is the room this makes for a higher ratio: the fastest sample is slower, so the rule "fastest sample at 0.90 of zero-torque speed"
   gives 3.35 and 4.20. On the two-point line the envelope values are the same. The shortlist carries the chart value of the worse basis.
2. **It is thin.** Ratios that close on both bases, chart: axis 1 3.05 to 3.55, axis 2 4.20 to 4.65 (line: 3.05 to 4.0, 4.2 to 5.6).
   Axis 2 fails at 0.90 cable efficiency (1.048), with doubled rotor inertia (1.069) and at 43.2 V (1.21). Axis 1 fails at 43.2 V at ratio 3.35 (5.69: past the
   motor's speed) and has only 3.05 to 3.15 there. At 39 V (13S empty) neither closes. The subject split fails axis 2 in 1 of 17 cases. -25 deg balances
   better: 0.923 and 0.964. On the dataset basis alone no turn is needed (0 deg: 0.777 and 0.696); on the model's, 0 deg gives 1.335.
3. **The new ratios cost room at the hip joint.** With a 3 mm rope on a 30 mm drum the joint wheels are 50 mm (axis 1) and 63 mm (axis 2) in RADIUS. The earlier fit
   kept a ball of 45 mm radius free with 4.1 mm to spare, and was 1.9 mm short at 55 mm. A 2.5 mm rope gives 42 and 52 mm, but breaks at 0.60 of motor
   peak torque. So the hip closes on load and is open on fit.
4. **Hip rotation: direct drive fails (1.545, 1.4 % of strides); a 3:1 cable stage passes (0.589).** Any ratio from 1.6 to 4.2 closes with an AKE90-8. The torque is the
   model's only (no dataset moment), and ENVELOPE.md calls it provisional.
   - AKE90-8 + 3:1 cable: 0.794 l, 2.162 kg with board (corrected by r2; this note first gave the set with one rope, 0.69 l and 2.02 kg, whose rope fails at the motor peak). Motor and wheel side by side need about 159 mm; the thigh has about 130 mm at 110 mm down. So the motor
     lies across and two idlers turn the rope. Unplaced.
   - AKE90-8 + Neugart PLE080 4:1 in line: 0.486, but 177 mm long against about 127 mm. 50 mm too long.
   - AK10-9 V3 at 6:1 cable: 0.969, chart window only 5.7 to 6.0; a 150 mm wheel against 130 mm. With a stock 5:1 box 1.068; at 7:1 past the chart's speed.
   - AKE90-8 with a 2:1 spur pair: 0.794. KHK KSG2-20 and -40 ground gears hold the load (82.6 N m bending on the small one) but have the same side-by-side problem.
5. **Knee: a drive with a nut that is in stock passes.** Dataset basis; stairs binds.

   | | Walk | Stairs | Sit-to-stand | Screw life | Walk, model |
   |---|---|---|---|---|---|
   | RI85, 4 mm lead, 30 mm crank (0014) | 0.751 (was 0.791, `a4_lever.json`) | 0.805 | 0.561 | 0.67 (4 circuits) | 1.520, 1.0 % over |
   | RI85, 5 mm lead, 36 mm crank | 0.789 | 0.849 | 0.574 | 0.43 (Rexroth) | 1.624, 1.2 % over |
   | AKE90-8, rod 2.45:1 | 1.083, 0.4 % over | 1.269 | 0.803 | none | 1.904 |

   On the model's torque no option passes, and dropping 1.6 m/s does not help: a 1.4 stride sets 1.520. Both screw drives hold at 39 V.
   The RI75-PH (70 mm, 0.35 kg) comes to 1.06 on stairs: close.
6. **Ankle: three kits now pass on both bases, and the screw life closes.** Three: 0.881 dataset, 0.955 model (were 0.904 and 1.049). Four: 0.698 and 0.756 (were
   0.714 and 0.828; `vendor/dg-004-ankle/out/`). The Rexroth 16 x 5 nut (C 14.8 kN) gives life 0.78 (0.83 model); the earlier goal had 1.14 on 10.1 kN. At 39 V three kits
   give 0.947 and 1.042. No single motor in the catalog is clearly better: RI85-PH 1.14.
7. **Leg mass from these rows, one side:** thigh about 7.0 kg (hip 2 set 2.05, rotation set 2.02, knee set 1.5 to 1.6, the rest 1.4, of which skin 0.91); shank 3.0 to
   3.5 kg; foot 0.34 kg without frame, springs or toe. Pelvis: 4.316 kg for both hip-1 sets (corrected by r2, was 3.94 with one rope; the thigh figure above also predates the rope change, see `package/score.md` for the current sets). No bones, no main joint bearings.

## Misses and levers

| Miss | Number | Lever |
|---|---|---|
| Hip wheels past the 45 mm ball | 5 and 18 mm in radius | Rope of 2.5 mm with a lower torque limit in the board; axis 1 ratio 3.05 (46 mm); a sector instead of a disc |
| Hip at low bus voltage | axis 1 5.69, axis 2 1.21 at 43.2 V | Regulated bus, or more cells in series (boards limit it) |
| Three-unit hip | 4.4 mm short (record 0010) | Not needed while the two-unit hip closes |
| Rotation in line with PLE080 | 50 mm | Short in-house planetary; knee motor lower |
| Rotation with AK10-9 V3 | 20 mm | Two-step stage |
| Knee AKE90-8 with rod | stairs 1.27 | None at this T_rep |
| Knee on the model's torque | 1.52 | Settle which torque is right; more motor does not fit |

Levers I do not see in `docs/levers.md`: hip cable ratio against joint wheel size; lowest bus voltage the legs are sized at; hip axis turn angle; joint ball size;
number of ankle kits (four to three saves 0.16 l and 0.46 kg a leg); one board for all ankle kits (saves 0.28 kg and 0.11 l with three, unproven).

## Blockers

- Side-tilt hinge of the ankle: no spring rate, range or stop load. The model's moment is 47 N m p95, 113 N m peak, unverified.
- Toe hinge: stiffness an open sweep (0.1 to 0.7 N m/deg), damping has no source (record 0001).
- Foot frame: waits on both hinges and the structure script.
- Knee fall absorber: volume (0.1 l) and mass (0.4 kg) are reservations, not a design.

## Forces for the structure helper (`data/derived/leg_forces.json`)

Unfactored, 1.4 m/s. Largest sample, dataset / model. Joint contact forces are NOT in the vendored data; they need body weight and ground force from another source.

- Hip hinges: flexion 82 / 139 N m, adduction 123 N m, rotation 57 N m (model only for the last two). Joint wheel ropes 2.27 kN (axis 1), 2.15 kN (axis 2), 1.27 kN (rotation); each rope 11.3 kN at motor peak.
- Knee: 83 / 159 N m, stairs 103. Nut force 3.4 / 9.1 kN, stairs 3.8, at motor peak 7.9 kN (4 mm lead) or 6.3 kN (5 mm lead). The model's 9.1 kN is more than the motor can make.
- Ankle: 150 / 182 N m. Rod 4.3 / 5.1 kN, nut side force 0.96 / 1.05 kN, at motor peak 9.0 kN (three kits) or 12.1 kN (four).

## What I am not sure of

- Mounts, linear guide, rope length (150 mm between centres) and wheel fill (45 %) are estimates. The rope rule (SF 3, D/d 10) is the shoulder's; bend life and creep were not checked for the hip.
- Knee fit at the 36 mm crank was not re-run. The trunnion bearings make the knee housing about 109 mm wide against about 114 mm inside the thigh at 200 mm down: tight.
- The Rexroth nut's flange is 48 mm; the ankle fit assumed a 30 mm carrier. Not re-checked.
- At four kits the M10 rod end (static 16.6 kN) has 1.4 against motor peak, under 1.5. Three kits: 1.8.
- Screw life is for walking only, 5e7 strides, at 90 % reliability.
- AKE90-8, RI85 and RO60 have no rotor sensor: I added memo 139's chip as a row. Its fit at the rotor is not checked.
- Motor prices for RI85 and RO60 are not in the catalog. I set `obtain: buy-single` on the 5 mm knee option because its nut is; its motor row says `unknown`.
- `estimate` rows here keep the "every thigh and pelvis row sourced" gate from passing: the mounts, the PLE adapter, the rod linkage.
- Mistake: I first set the knee rod to the record's 2.5:1, which runs past the chart's zero-torque speed. 2.45 is the best chart ratio.

## Shared scripts

- `margins.py` has only the two-point line. The hip and rotation envelope rows come from `leg_map_hip.py`, with the vendored chart reader.
- `margins.py` runs the dataset basis only. Its envelope for axis 2 is 0.873; the shortlist shows the model's 0.997 because record 0010 sizes on the worse of the two.
- It pools the 95th percentile over all cases of a joint and does not weight the thermal row by time in each case.

## Not finished

- No placement of any hip wheel, idler, board or rope run.
- No life rating for the CubeMars units (none published; 1,000 h endurance test per their 2026-12-11 answer).
- The hip has no stairs or sit-to-stand case, the ankle no stairs case: no source.
