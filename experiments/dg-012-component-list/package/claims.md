# dg-012-component-list: claims

Goal: every component each body segment must hold, with sizes and sources; at most three drive options per driven joint with margins
recomputed by script; first-cut structure; what each open decision is worth. Nothing is placed. Ticket:
`docs/briefs/daedalus/dg-012-component-list.md`. Data schema: `SCHEMA.md`. Scorer: `scripts/score.py` -> `score.md`.

Words. **u** (utilization) = factor x demand / capability on an adr-0009 D4 row; a row closes at u <= 1. **passes** on an option means
its load rows close; room is the separate field `fit_state` (`fits-checked`, `not-placed`, `does-not-fit`). T_rep = T_cont for every
geared unit (frozen). All walking demand is the 1.4 m/s strides only (record 0050). "Dataset" and "model" are the two sagittal torque bases
(`sim/runs/ENVELOPE.md` names the dataset's own moment as the sizing basis). Every maker number was read through a summarising fetch
(`sources/*.md`) and is `fetch-summary`, not `maker`. Rerun order: the `leg_map_*.py`, `leg_build.py`, `arm_entries.py`, `arm_map.py`,
`arm_build.py`, `trunk_spine_loads.py`, `trunk_spine_screen.py`, `trunk_sizes.py`, `trunk_rows.py`, `trunk_strict.py`,
`struct_sections.py`, `struct_bearings.py`, `struct_build.py`, `margins.py --only <stem>` per shortlist, `score.py`, the four `build_*.py`.

## The list

C1: The list holds 375 rows in 10 segments and 42 drive options in 15 shortlist files; 78.4 % of rows have a size with a source
(repo file, fetch-summary or a script in this package), per segment: chest 74.6 %, belly 64.7 %, pelvis 82.1 %, thigh 90.1 %, upper arm
69.8 %, shank 92.6 %. Script `scripts/score.py`, numbers `data/derived/score.json#S1_all` and `#segments/<seg>/S1`.

C2: The ticket's "promising" gate is NOT met: no one of chest, belly, pelvis, thigh reaches 100 % sourced. The rows that keep it open are
motor mounts, housings, harness, fuses, relay, brake resistor, battery management board and parts whose concept is not chosen; none has a
design to measure. `data/derived/score.json#promising` is false; the unsourced rows are those with `source_kind: estimate` in
`data/components/*.yaml`.

C3: Seven rows are `settled` (Joe's decision on record and a sourced size), all in the chest and belly: the ribcage frame volume, the
spine column zones and the lower ribs. No row of any limb, the pelvis or any drive is settled, because every drive concept there is a
proposed record on an unmerged branch (0010, 0014, 0016) or has no record (elbow, yaw, neck). `score.json#segments/*/settled`.

## Driver boards and the bus

C4: A full 13S pack (54.6 V) is above the supply limit read for most candidate driver boards: CubeMars's external board 18 to 52 V,
moteus x1 / n1 54 V, ODrive S1 50.5 V; ODrive Pro (58 V) and Flipsky 6.7 Pro (60 V) take it. 14 of 42 options use a board that a full
13S pack exceeds; for 10 of those the limit (52 V, the built-in boards of AK and AKH units) is ASSUMED from the two CubeMars manuals read,
not read for those units. `data/drivers.yaml` (`supply_v`, `ok_13s`), `scripts/build_decisions.py` ->
`data/derived/build_decision_value.json` (the 13S / 12S entry), `sources/trunk-sources.md`.

C5: Every motor without a built-in driver now has a driver row with a size and mass in each option's set (score S3 = 1.0: all 42 options
list motor, drive train, driver, mount and bearings). Whether stacked kits on one shaft can share a board is unknown; one board per kit
is counted. `score.json#S3`, `data/drivers.yaml#motor_to_driver`.

## Spine drives (all rows lean on memo 137, unreviewed)

C6: The "253 N m needed against 222 N m peak" gap of the stand-in is a comparison of unlike things: 253 holds adr-0009's 1.5 envelope
factor (memo 137 `constants.json` `load_factor`), 222 is a momentary rating. One AKH70-48 on the forward-back shaft closes the tail row
at 0.84 and fails the recurring rows against its continuous rating: 253 / 74 = 3.43 (two units 1.72, three 1.15). No catalog unit, up to
three on a shaft, passes forward-back direct. `scripts/trunk_spine_screen.py` -> `data/derived/trunk_spine_screen.json#jnt.spine.fe`;
load reading in `data/load_basis/trunk.yaml`.

C7: With one further stage every spine axis has three options that close their load rows: forward-back worst u 0.76 (RO100 lite kit
+ CSG-32-100 strain wave gear on the shaft), 0.94 (one AKE90-8 + 5.2:1 cable stage), 0.93 (two AKE90-8 + 2.6:1); side 0.30, 0.96, 0.68;
twist 0.95, 0.66, 0.92. None is placed. `scripts/margins.py` -> `data/derived/margins/trunk-spine-{fe,lat,twist}.json`.

C8: The strain wave options rest on two soft things: efficiency 0.70 is an estimate, and adr-0046's T_rep = T_mom is read as applying to a
frameless kit behind a gear. On the strict reading (T_rep = T_cont) forward-back is 1.01 at efficiency 0.70 and 1.15 at 0.60. No seller or
single-unit price was read, so both are `obtain: unknown`. `scripts/trunk_strict.py` -> `data/derived/trunk_strict.json`.

C9: The two bend drive sets together take 2.4 to 3.1 l and 4.9 to 7.2 kg in the pelvis, against 1.04 l and 2.8 kg for the two stand-in
cylinders Harmonia carries (which have no driver, mount or stage). `scripts/trunk_rows.py` -> `data/derived/trunk_totals.json#options`;
set sums in `score.json#options`.

## Trunk parts

C10: Power distribution itemised (contactor, e-stop relay, fuses, 48 to 24 V converter, brake resistor) is 1.26 l and 1.07 kg against
Harmonia's 0.4 l and 0.5 kg; 0.66 l of it is the converter as sold. `scripts/trunk_sizes.py`, `scripts/trunk_rows.py` ->
`data/derived/trunk_totals.json#seg.abdomen`; rows `abdomen.*` in `data/components/trunk-abdomen.yaml`.

C11: The 39-cell (3P, 702 Wh) pack is 1.91 l and 3.27 kg with 1 mm webs, 5 mm at the cell ends and a 3 mm wall, against Harmonia's 1.6 l;
the 2P pack (468 Wh) 1.36 l, the 4P (936 Wh) 2.55 l. The repo holds no power budget, so run time is given at assumed draws only.
`scripts/trunk_sizes.py` -> `data/derived/trunk_sizes.json#battery`.

## Hip, knee, ankle at 1.4 m/s (candidates from proposed records; trials vendored under `vendor/`)

C12: With record 0010's cable ratios (2.45 and 3.33) the hip's envelope row stays open at 1.4 m/s: axis 1 1.205 dataset / 1.225 model,
axis 2 1.070 / 1.223 (vendor chart, AKE90-8, axes turned -27 deg, T_rep 55 N m). With ratios re-picked for the slower fastest sample
(3.35 and 4.20) it closes on both bases: axis 1 0.913 / 0.892, axis 2 0.873 / 0.997, no stride over. `scripts/leg_map_hip.py` ->
`data/derived/leg_hip.json#axis1`, `#axis2`.

C13: That closure is thin and costs room: axis 2 reopens at cable efficiency 0.90 (1.048) and at 43.2 V (1.21); the joint wheels grow to
50 and 63 mm radius with a 3 mm rope on a 30 mm drum, where the earlier fit kept a 45 mm ball with 4.1 mm to spare. Both hip options are
therefore `passes: true`, `fit_state: does-not-fit`. `data/derived/leg_hip.json` (sensitivity entries),
`data/shortlists/leg-hip-axis{1,2}.yaml`.

C14: Hip rotation, never sized before: direct drive fails (1.545); an AKE90-8 through a 3:1 cable stage closes at 0.589 (set 0.69 l,
2.02 kg) but is not placed (motor and wheel side by side need about 159 mm in a thigh about 130 mm wide there); the in-line PLE080 4:1
gearbox is 50 mm too long; the AK10-9 V3 at 6:1 needs a wheel 20 mm too big. `scripts/leg_map_hip.py` ->
`data/derived/leg_hip.json#rotation`; `data/shortlists/leg-hip-rotation.yaml`.

C15: Knee, RI85-PH on a screw and crank, dataset basis: walking 0.751 (4 mm lead, 30 mm crank) with stairs binding at 0.805; a 5 mm lead
with a 36 mm crank and an in-stock nut gives 0.849 with screw life 0.43. On the model's torque both fail (1.52, 1.62). The AKE90-8 with a
rod fails stairs (1.27). `scripts/leg_map_knee.py` -> `data/derived/leg_knee.json#options`;
`data/derived/margins/leg-knee.json`.

C16: Ankle: three RO60 lite kits now close on both bases (0.881 dataset, 0.955 model), four give 0.698 / 0.756; screw life closes at 0.78
with a 16 x 5 nut of 14.8 kN dynamic rating. `scripts/leg_map_ankle.py` -> `data/derived/leg_ankle.json#options`.

## Shoulder, elbow, neck (per surviving concept; none picked)

C17: No pair of obtainable yaw and elbow drives fits in line in the upper arm: the shortest pair (RI30 yaw unit 94.0 mm, RI30 elbow screw
112.8 mm) is 32.8 mm longer than the measured room below the yaw unit. All three elbow screw options close their load rows (0.90, 0.72,
0.98) and all are `does-not-fit`. `scripts/arm_build.py` -> `data/derived/arm_checks.json#series`, `#room`, `#elbow.*`.

C18: No yaw option closes: the RI30 at its 24 V rating is 3.7 % too slow in the fastest pose of the required set (u 1.037), the K032100
with a brake is 21.5 mm too long, the AK45-36 V3 is 11 mm too wide and too slow. `data/derived/arm_checks.json#yaw.*`;
`data/shortlists/arm-shoulder-yaw.yaml`.

C19: Record 0025's chest drive closes on load for pitch as a preloaded closed cable loop (AK10-9 V3 0.92 at conduit friction 0.20) and for
roll (AKE90-8 0.42, AK60-39 V3 0.93). Pitch on the joint does not fit (AK10-9 V3 is 21.6 mm over in radius against 54.8 mm of room across).
Roll by screw closes on load and has no place record 0025 allows. `data/derived/margins/arm-shoulder-*.json`,
`data/derived/arm_checks.json#pitch.*`, `#roll.*`.

C20: The neck has no load basis in the repo. On a stand-in (head held horizontal, 6.54 N m) Harmonia's placeholder AK60-6 is 51 % over
and an AK45-36 V3 at 2:1 closes at 0.57 on torque; head speed is not set, so speed is unchecked.
`scripts/arm_build.py` -> `data/derived/arm_checks.json#neck.*`; `data/load_basis/arm.yaml`.

## Structure (barrels at their strength limit; ends, holes and bonds not modelled, so masses are floors)

C21: Every limb bone has a passing section inside its segment in 7075: femur 32 x 7.5 mm (0.65 kg), tibia 32 x 7, humerus 22 x 4.5,
forearm 22 x 4.5. A CFRP femur made the housing of the 85 mm knee motor needs a 1.5 mm wall and adds 0.16 l and 0.26 kg, against 0.32 to
0.61 l for a compact bone beside the motor; that arrangement needs the motor fixed in the bone, which the proposed knee drive (motor on
trunnions) is not. Each bone row carries its range by arrangement. `scripts/struct_sections.py` ->
`data/derived/struct_sections.json#members`.

C22: The shortlisted hip motors exceed record 0053's ceilings: peak torque at the joint 570 / 714 / 510 N m against 394 / 473 / 228
(4 x demand). Selecting them triggers 0053 D5's redesign flag; the 7075 femur then grows to 37 mm and 0.82 kg.
`data/derived/struct_sections.json#ceiling_against_shortlisted_motor_peak`.

C23: Deep-groove ball bearings tried at the hip, knee and ankle do not reach a static safety of 1.5 at the ceilings (largest tried, 6008:
0.77 to 0.87); needle roller pairs (NKI 25/20 hip, NKI 20/16 knee and ankle) and a 32006 X tapered pair for hip rotation do (1.9 to 3.3).
Joint contact forces are not in the repo; the load is the drive's own pull, the 985 N peak ground force and the other axes' couple over an
assumed spacing. `scripts/struct_bearings.py` -> `data/derived/struct_bearings.json`.

C24: Pelvis frame and waist link as plain 6061 sections are 0.27 kg (60 x 60 x 2.5 mm box) and 0.26 kg against Harmonia's 1.5 and 0.5 kg
guesses; hubs, shaft seats and mounts are not in them. Missing from the repo and therefore not checked: a sourced stumble load, fall force
caps for hip, buttock and knee, the fall moment on the shoulder mounts, a CFRP fatigue method. `data/derived/struct_sections.json#members`.

## What each open decision is worth

C25: Ranked by litres of spread in the chest and pelvis (largest case less smallest, both sides): shoulder concept 1.36 l (0.35 l counting
only options that pass load and are not shown not to fit), neck moves or rigid 0.82 l, bone arrangement 0.76 l (6.98 l over the whole
body), spine bend drive form 0.44 l, computer form 0.43 l. Battery run time is 1.36 l wherever the pack sits.
`scripts/build_decisions.py` -> `data/derived/build_decision_value.json`, `decision-value.md`.

C26: Of 42 options, 34 close their load rows; 4 of those have a room check on record (two chest pitch units, one chest roll unit, the
4 mm knee screw), and those checks cover the motor and its cables or housing, not drums, mounts or boards; 12 options are shown not to fit.
No elbow and no yaw option has both load and room. `score.json#options_pass_load`, `#options_pass_load_and_fit_checked`,
`#options_do_not_fit`.
