# dg-012-component-list: report (memo 143)

## Decision summary

- **What it means.** Freyja now has one list of what each segment must hold: 375 parts and 42 drive options over 15 driven joints,
  each option a whole set (motor, drive train, driver board, mount, bearings). It is a far better guess than Harmonia's stand-ins,
  not a finished list: about 4 parts in 10 have a size from a real source.
- **Sourced share:** 43 % by the script, 40 % by the referee's stricter count; the ticket's own bar for "promising" was 60 %. Not met.
- **Drives that carry their load at 48 V:** 31 of 42. Of those, 3 are known to fit, 10 are known not to fit, 18 were never placed.
- **Joints with no option that carries the load and fits:** knee, upper-arm twist, elbow. The knee misses on heat by 1.68 to 1.77
  times its limit when stairs are treated as continuous; the arm pair is 77 mm too long for the upper arm.
- **Spine bend drive sets:** 2.54 to 3.44 l and 5.7 to 8.0 kg for the pair, against Harmonia's stand-ins of 1.04 l and 2.8 kg.
  One motor direct on the shaft fails by 3.43 times; every passing option needs a second stage.
- **Bus voltage:** a full 13-cell pack (54.6 V) is over the board limit in 14 of 42 options, and both hip axes stop working at 43 V
  (5.69 and 1.21 times their limits). No drive choice is safe until the voltage window is fixed.
- **Power parts and battery:** power distribution 1.26 l / 1.07 kg against Harmonia's 0.4 l / 0.5 kg; a 702 Wh pack 1.91 l / 3.27 kg
  against 1.6 l.
- **Structure:** bones are light (7075 femur tube 34 x 8 mm, 0.73 kg); pelvis box 0.27 to 0.47 kg and waist link 0.21 to 0.43 kg
  against Harmonia's 1.5 and 0.5 kg. Fall and stumble loads are missing, so these are floors.
- **Decisions for Joe, with recommendations:** (1) neck rigid in v1: yes, it removes 0.82 l from the chest; (2) fix the bus voltage
  window (record 0028) before any drive is chosen: yes, first; (3) spine bend form, gear on the shaft or cable stage: carry both,
  do not choose yet.
- **What would change the conclusion:** maker data sheets read directly instead of through a summarising fetch; a review of the hip,
  knee, ankle and spine-drive studies this builds on; a measured stairs duty for the knee; a placement run on the 18 unplaced options.

## Results, ranked by how much they move the body plan

1. **The chest and pelvis stand-ins in Harmonia are too small.** Spine bend sets are 2.4 to 3.3 times Harmonia's volume; power
   distribution is 3 times; the battery is 1.2 times. Memo 136 already found the chest 9.2 mm short with stand-ins.
   (`package/data/derived/trunk_totals.json`, `package/harmonia-rows.proposed.yaml`)
2. **The bus voltage decides which drives exist.** 14 of 42 options sit on boards a full 13-cell pack exceeds (10 of them on an
   assumed 52 V limit for built-in boards). Five boards are rated above 54.6 V. At 43.2 V the hip main axes, the chest shoulder
   pitch option (2.05) and the gear spine option (1.59) fail. (`package/data/drivers.yaml`, `data/derived/voltage_sensitivity.json`)
3. **Hip.** With record 0010's cable ratios the envelope row is open at 1.4 m/s (1.205 / 1.225 and 1.070 / 1.223). With ratios
   3.35 and 4.20 it closes at 48 V (0.913 / 0.892, 0.873 / 0.997). The second axis fails one of 17 leave-one-subject-out folds; two
   3 mm ropes give rope strength 0.92; the wheels are 50 and 63 mm in radius with no room check. Hip rotation closes with an AKE90-8
   and a 3:1 cable stage (0.589; 0.794 l, 2.162 kg), not placed.
4. **Knee.** No option closes. Two RI85 screws pass the envelope (0.751 to 0.849) and fail the heat row (1.68 / 1.77) with stairs as
   a continuous case. It closes if the stairs RMS is under 56.5 to 60 % of peak. Two RI85 on one shaft would be 0.71, unplaced.
5. **Ankle.** Three RO60 kits close (0.881 / 0.955), four with more margin (0.698 / 0.756). Screw life 0.78. At 39 V the three-kit
   option is 1.042 on the model basis.
6. **Arm.** Chest-mounted shoulder pitch (AK10-9, 0.96) and roll (AKE90-8 0.67, AK60-39 0.93) close at 48 V. No twist option has
   both load and room, no twist and elbow pair fits in line, and pitch on the joint is 21.6 mm too long. The neck has no load basis.
7. **Structure.** Sections above; at a stress concentration of 2 the tibia has no passing section; leg deflection is 4.6 / 2.2 mm
   against the advisory 1 mm; the shortlisted hip, spine, shoulder and RI30 elbow motors exceed the 0053 ceiling, which flags
   redesign. Needle and tapered bearings pass, ball bearings do not (6008 at the hip 0.49 to 0.78).
8. **What each open decision is worth, chest plus pelvis:** shoulder concept 1.67 l (0.66 l among live options), spine bend form
   0.47 to 1.23 l, neck 0.82 l, computer form 0.43 l, 13 or 12 cells 0.13 l; battery energy 1.36 l; bones 2.02 l over the whole
   body depending on arrangement (tube with the actuator inside adds 0.16 to 0.20 l at the knee, a separate bone more).
   (`package/decision-value.md`)

## What failed

- The promising gate (60 % sourced in the six exact segments). Chest 41 to 48 %, belly 35 %, pelvis 31 to 34 %, thigh 48 %,
  upper arm 54 %.
- "Exact size and shape" for the six segments: 83 of 320 rows there have a volume and no shape.
- Any room verdict for 18 of the 31 load-passing options. Placement was out of scope, so "shortlist of what fits" is answered on
  load only for those.
- The knee, the upper-arm twist and the elbow have no passing option.
- Five claims did not survive as written in round 3 (C1, C3, C4, C24, C25: see the table), and the corrections were not refereed.

## What looked promising

- Chest-mounted shoulder pitch and roll by Bowden cable close on load with catalogue units.
- Three RO60 kits at the ankle close with a known screw.
- The hip closes at 48 V by changing only the two cable ratios, with the same motors as record 0010.
- A strain-wave gear on each spine bend shaft is the smallest set (2.68 l for the pair), if its four stated risks clear.
- Limb bones and frames are light enough that structure is not the mass problem.

## Negotiables crossed

None. No lever was pulled and no frozen item was changed. Levers found that are not yet in `docs/levers.md` (for the integration
brief to add; Joe decides): a 12-cell pack; a power cap on the computer; a board-mounted converter; the spine play budget; payload
bend as a rare case; hip cable ratio against wheel size; a minimum bus voltage for the legs; hip turn angle; joint ball size; ankle
kit count; one board for stacked kits; elbow pulley radius; knee motor fixed in the femur; leg stiffness target; 7075 against 6061.

## Athena's final verdicts (round 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 375 / 42 / 15, 43.2 / 33.0 % reproduce; at least 12 "sourced" rows rest on the package's own assumptions or a Harmonia estimate: 40.0 / 27.8 %. |
| C2 | upheld | Gate not met (34 to 48 %); every driven joint in the four segments has a passing option or a stated miss in `score.py`. |
| C3 | refuted | Six rows are `settled`, not seven (YAML count, `score.json`, `score.md`). |
| C4 | weakened | Limits, five boards above 54.6 V, 14 of 42 and 10 assumed reproduce; "the boards most options use" contradicts 14 of 42. |
| C5 | upheld | S3 = 1.0 over 42; driver counts match motor counts per side; built-in drivers stated. |
| C6 | upheld | 3.43, 1.72, 1.15, tail 0.84 reproduce. |
| C7 | upheld | Nine u values, seven cable stages with 2 or 3 strands, tendons 2.3 to 8.6, play figures, 1.59 at 43.2 V reproduce. |
| C8 | upheld | 1.01 and 1.15 reproduce; obtain `unknown`. |
| C9 | upheld | 2.54 to 3.44 l, 5.7 to 8.0 kg reproduce from `trunk_totals.json#options`. |
| C10 | upheld | 1.264 l and 1.07 kg against 0.4 l, 0.5 kg; three of five rows are estimates, as said. |
| C11 | upheld | 1.91 l, 3.27 kg, 702 Wh; 1.36 and 2.55 l reproduce. |
| C12 | upheld | 1.205/1.225, 1.070/1.223, 0.913/0.892, 0.873/0.997, rope 0.92, 1 of 17 folds reproduce; 48 V only and ratios fitted on judged strides, as said. |
| C13 | upheld | 5.69, 1.21, unbounded at 39 V, 1.048 at eta 0.90; all main-axis options `not-placed`. |
| C14 | upheld | 1.545, 0.589, rope 0.92, set 0.794 l / 2.162 kg reproduce; unplaced, as said. |
| C15 | upheld | 0.751/0.789, 0.805/0.849, thermal 1.68/1.77 and 1.17/1.20, model-basis 1.52/1.62, rod 1.27 reproduce. |
| C16 | upheld | 0.881/0.955, screw life 0.777/0.832, 1.042 at 39 V reproduce (`voltage_sensitivity.json` shows the dataset basis only). |
| C17 | upheld | 0.91, 0.84, 1.14 and the two pair lengths reproduce; no pair fits. |
| C18 | upheld | 1.037, long and wide misses reproduce; no yaw option has both. |
| C19 | upheld | 0.96, 0.92, 0.67, 0.93 reproduce at 48 V; same pitch option 2.05 at 43.2 V (in C26). |
| C20 | upheld | 6.54 N m stand-in, 1.513, 0.567; no speed row, as stated. |
| C21 | upheld | Sections, Kt 2 results, humerus 1.20, deflections 4.6 / 2.2, casing 0.203 l 0.34 kg and 0.158 l 0.42 kg reproduce. |
| C22 | upheld | Hip, spine, shoulder figures and femur 34 to 42 mm reproduce; omits that the RI30 elbow also exceeds (26.0 against 25.4). |
| C23 | upheld | 6008 0.68 / 0.77 / 0.78; needle and tapered picks, lowest 1.67, reproduce. |
| C24 | weakened | All four masses reproduce; the 0.47 kg pelvis box is set by the hip motor peak, not the spine motor peaks. |
| C25 | weakened | Figures reproduce, but the spine 1.23 l is the spread over nine motor pairs (form alone 0.47 to 1.23 l), and shoulder's live 0.66 l lies wholly inside one concept. |
| C26 | upheld | 31 of 42, 3 room-checked, 10 do not fit, 11 of 15, and the 43.2 V figures reproduce. |
| C27 | upheld | No file has more than three; pitch and roll have two files each. |

Corrections accepted after round 3 are in `responses/response-3.md`. They are not refereed.

## Questions for Joe

1. Is the neck rigid in v1? Recommended: yes.
2. Will you fix the bus voltage window (record 0028, 12 or 13 cells) before any drive is chosen? Recommended: yes, as the next
   decision.
3. Spine bends: gear on the shaft or cable stage? Recommended: carry both in Harmonia until the voltage window and a seller for the
   gear are known.
4. May a Hephaestus brief copy `package/harmonia-rows.proposed.yaml` into Harmonia in place of the stand-ins? Recommended: yes,
   after you have looked at the picture, because placement runs on the stand-ins are optimistic.
5. How long must a battery charge last? Each cell in parallel is about 0.6 l; the answer needs a power budget the repo does not have.

## How to rerun

From the repo root, each as `python experiments/dg-012-component-list/package/scripts/<name>.py`: leg_map_hip, leg_map_knee,
leg_map_ankle, leg_build, arm_entries, arm_map, arm_build, trunk_spine_loads, trunk_spine_screen (about 4 minutes), trunk_sizes,
trunk_rows, trunk_strict, struct_sections, struct_bearings, struct_build, `margins.py --only <stem>` for each shortlist,
r1_cable_strength, score, build_list, build_figures, build_decisions, build_harmonia_rows.

## Run facts

- Models: Daedalus Fable; nine Opus helper runs, at most three at once; Athena Sonnet, as a subagent through `fy agents package`.
- Rounds: 3 of a cap of 3. Round 1: 14 upheld, 10 weakened, 2 refuted. Round 2: 14, 10, 2. Round 3: 22, 4, 1.
- Wall clock by phase, from commit times: P1 5 min, P2 40 min, P3 80 min, P4 about 25 min. One turn per phase.
- No `fy test` or `fy state` run on the goal's files (charter). Nothing outside `experiments/dg-012-component-list/`, the ticket
  copy and memo 143 was written.
