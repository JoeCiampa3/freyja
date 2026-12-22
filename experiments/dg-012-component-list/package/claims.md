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
`struct_sections.py`, `struct_bearings.py`, `struct_build.py` (after the leg, arm and trunk builders), `margins.py --only <stem>` per
shortlist, `r1_cable_strength.py`, `score.py`, the four `build_*.py`.

Revised after reviews 1 and 2. Three things hold for every load number below and are not repeated: (1) envelope rows are at 48 V and are
PROVISIONAL until record 0028 sets the minimum bus voltage (adr-0009 D4); each option carries `voltage_sensitivity` at 43.2 and 39 V
(`data/derived/voltage_sensitivity.json`). (2) The thermal row carries every recurring case as continuous (adr-0009 D5(a), adr-0046 D2); a
case given as single peaks enters at its peak, an upper bound. (3) Every rope or cable stage has a row `cable_strength_at_motor_peak`:
2 x pull at motor peak torque / breaking load x strands (`scripts/r1_cable_strength.py` -> `data/derived/cable_strength.json`); the 2 is
adr-0019 D2's factor on yield, put on breaking load, which is the lenient reading; equal sharing between strands is assumed and no
equaliser is designed.

## The list

C1: The list holds 375 rows in 10 segments and 42 drive options in 15 shortlist files. 43.2 % of all rows, and 33.0 % of the rows that
belong to no option, have a size with a source. "Source" is strict: a number the repo measured or Joe decided, a summarising fetch of a
maker page, or a package script run on such inputs. A first guess carried in Harmonia's own files (`bodyplan/allowances.yaml` and split
tenants with `confidence: estimate`), a number from the unreviewed sensor study that the study itself estimated, and a size a package
script builds from the package's own assumptions all count as `estimate`. Every cited file is in this commit (the sensor and spine-drive
studies' files are vendored under `vendor/`). Per segment: chest 48.4 %, belly 35.3 %, pelvis 34.3 %, thigh 47.9 %, upper arm 53.5 %,
shank 51.9 %; forearm, hand, foot, head and neck 0 to 25 %. Row kinds: repo 71, fetch-summary 70, derived 21, estimate 204, none 9.
`scripts/score.py` -> `data/derived/score.json#S1_all`, `#S1_common`, `#segments/<seg>/S1`.

C2: The ticket's "promising" gate is NOT met: no one of chest, belly, pelvis, thigh reaches 100 % sourced (34 to 48 %). Its second half
(every driven joint there has a passing option or a stated miss in numbers) IS met: the knee has no passing option and has its miss in
numbers (C15). `score.json#promising` is false; the rows short of a source are those with `source_kind: estimate` or `none`.

C3: Seven rows are `settled` (Joe's decision on record and a sourced size), all in the chest and belly: the ribcage frame volume, the
spine column zones and the lower ribs. No row of any limb, the pelvis or any drive is settled, because every drive concept there is a
proposed record on an unmerged branch (0010, 0014, 0016) or has no record (elbow, yaw, neck). `score.json#segments/*/settled`.

## Driver boards and the bus

C4: A full 13S pack (54.6 V) is above the supply limit read for the boards most options use: CubeMars's external board 18 to 52 V,
moteus x1 / n1 54 V, ODrive S1 50.5 V. Five boards read are rated above it: ODrive Pro (58 V maximum; its store page says 12 to 56 V
operation), Flipsky 6.7 Pro (60 V; the maker calls only 4S to 12S safe), maxon EPOS4 60/20 (60 V, 72 V absolute, 40 A peak), SOLO UNO
and SOLO PICO (58 V). 14 of 42 options use a board that a full 13S pack exceeds; for 10 of those the limit (52 V, the built-in boards
of AK and AKH units) is ASSUMED from the two CubeMars manuals read. `data/drivers.yaml` (`supply_v`, `ok_13s`, notes),
`data/derived/build_decision_value.json` (`boards_ok_by_cells`).

C5: Every option's set lists motor, drive train, driver, mount and bearings with a size and mass (S3 = 1.0 over 42 options); a motor
with a built-in driver says so. Whether stacked kits on one shaft can share a board is unknown; one board per kit is counted.
`score.json#S3`, `data/drivers.yaml#motor_to_driver`.

## Spine drives (all rows lean on memo 137, unreviewed)

C6: The "253 N m needed against 222 N m peak" gap of the stand-in compares unlike things: 253 holds a 1.5 load factor
(`vendor/dg-008-spine-drive/`: `constants.json` `load_factor.value` 1.5; `interface.json` 252.83 at 1.5x, 178.45 at 1x), 222 is a
momentary rating. One AKH70-48 on the
forward-back shaft closes the tail row at 0.84 and fails the recurring rows against its continuous rating: 253 / 74 = 3.43 (two units
1.72, three 1.15). No catalog unit, up to three on a shaft, passes forward-back direct. `scripts/trunk_spine_screen.py` ->
`data/derived/trunk_spine_screen.json#jnt.spine.fe`; `data/load_basis/trunk.yaml`.

C7: With one further stage each spine axis has three options whose rows close UP TO THE DRIVE SHAFT (worst row of each, motor rows and
rope strength at motor peak together): forward-back 0.76 (RO100 lite kit + CSG-32-100 strain wave gear), 0.94 (AKE90-8 + 5.2:1 cable,
three 3.18 mm strands), 0.99 (two AKE90-8 + 2.6:1); side 0.30, 0.96, 0.72; twist 0.98, 0.78, 0.92. All seven cable stages (two forward-back, two side, three twist) carry two or
three parallel strands to close rope strength. At a 43.2 V bus the 0.76 option is 1.59. None is placed, and three things stand outside these rows: (a) the column's own
4 mm tendons (memo 137) fail at motor peak under every bend option, u 2.3 to 8.6 (`cable_strength.json#spine_tendons`), so no bend drive
is closed past the shaft; (b) two options exceed memo 137's proposed play budget (`spine-fe.2xake90-cable2.6` 3.46 against 2.2 arcmin,
`spine-lat.ak80-64-cable4` 2.57 against 1.9), reported in `play_arcmin`, not gated because the budget is an unreviewed proposal;
(c) the strain wave gear is not checked at motor peak (1200 N m against its 433 N m repeated-peak rating).
`data/derived/margins/trunk-spine-{fe,lat,twist}.json`, `data/derived/cable_strength.json`.

C8: The strain wave options rest on two soft things: efficiency 0.70 is an estimate, and adr-0046's T_rep = T_mom is applied to a
frameless kit behind a separate gear. On the strict reading (T_rep = T_cont) forward-back is 1.01 at efficiency 0.70 and 1.15 at 0.60. No
seller or single-unit price was read, so both are `obtain: unknown`. `scripts/trunk_strict.py` -> `data/derived/trunk_strict.json`.

C9: One forward-back set plus one side set take 2.54 to 3.44 l (smallest pair `spine-fe.2xake90-cable2.6` + `spine-lat.ro100-csg25`,
largest `spine-fe.ake90-cable5` + `spine-lat.ake90-cable5`) and 5.7 to 8.0 kg (lightest pair `spine-fe.ake90-cable5` +
`spine-lat.ak80-64-cable4`), kit volume counted once, against 1.04 l and 2.8 kg for the two stand-in cylinders Harmonia carries, which
have no driver, mount or stage. `data/derived/trunk_totals.json#options`; `score.json#options` (set sums).

## Trunk parts

C10: Power distribution itemised (contactor, e-stop relay, fuses, 48 to 24 V converter, brake resistor) is 1.26 l and 1.07 kg against
Harmonia's 0.4 l and 0.5 kg; 0.66 l of it is the converter as sold. The contactor outline is assembled from unlabelled drawing figures;
fuses, relay and resistor are estimates. `scripts/trunk_sizes.py`, `scripts/trunk_rows.py` -> `data/derived/trunk_totals.json#seg.abdomen`.

C11: The 39-cell (3P, 702 Wh) pack is 1.91 l and 3.27 kg with 1 mm webs, 5 mm at the cell ends and a 3 mm wall (those three allowances
are this package's, so the row is `estimate`), against Harmonia's 1.6 l; 2P (468 Wh) 1.36 l, 4P (936 Wh) 2.55 l. The repo holds no power
budget, so run time is given at assumed draws only. `scripts/trunk_sizes.py` -> `data/derived/trunk_sizes.json#battery`.

## Hip, knee, ankle at 1.4 m/s (candidates from proposed records; trials vendored under `vendor/`)

C12: At 48 V the hip's envelope row stays open with record 0010's cable ratios (2.45 and 3.33): axis 1 1.205 dataset / 1.225 model, axis 2
1.070 / 1.223 (vendor chart, AKE90-8, axes turned -27 deg, T_rep 55 N m), and closes with ratios 3.35 and 4.20: axis 1 0.913 / 0.892,
axis 2 0.873 / 0.997. The ratios were picked on the same strides they are judged on; leaving one subject out, axis 2 fails 1 of 17 folds.
With two 3 mm ropes per stage, rope strength at motor peak is 0.92 (one rope: 1.84). `scripts/leg_map_hip.py` ->
`data/derived/leg_hip.json#axis1`, `#axis2` (incl. `leave_one_subject_out`); `data/derived/cable_strength.json`.

C13: The hip is not closed as a drive. (a) It has no voltage margin: at 43.2 V axis 1 is 5.69 and axis 2 1.21; at 39 V (13S empty) both are
past the unit's top speed. (b) Axis 2 reopens at cable efficiency 0.90 (1.048). (c) Room is undecided, so every main-axis option is
`not-placed`: the joint wheels are 50.25 mm (axis 1) and 63.0 mm (axis 2) in radius; the only evidence is the earlier search, which kept a
45 mm ball with 4.06 mm to spare and failed a 55 mm ball by 1.90 mm from two seeds, and a ball is not a 35 mm wide wheel, so that search
shows neither fit nor misfit. (d) The drum bearing (6905, C0 4.55 kN) sees about 5.7 kN at motor peak on an assumed even split.
`data/derived/voltage_sensitivity.json`, `data/derived/leg_hip.json`, `data/shortlists/leg-hip-axis{1,2}.yaml` (`fit_state`, `fit_note`).

C14: Hip rotation, never sized before: direct drive fails (1.545); an AKE90-8 through a 3:1 cable stage closes (motor rows 0.589, rope
strength 0.92 with two 3 mm ropes; set 0.794 l, 2.162 kg) and is not placed (motor and wheel side by side need about
159 mm in a thigh about 130 mm wide there); the in-line PLE080 4:1 gearbox is 50 mm too long; the AK10-9 V3 at 6:1 needs a wheel 20 mm too
big. `data/derived/leg_hip.json#rotation`; `data/shortlists/leg-hip-rotation.yaml`.

C15: No knee option closes its rows as the records are written. The RI85-PH screw drives close walking (0.751 with a 4 mm lead and 30 mm
crank; 0.789 with a 5 mm lead and 36 mm crank, dataset basis) and the stairs envelope (0.805, 0.849), but with stairs and sit-to-stand
carried as continuous cases their thermal rows are 1.68 and 1.77 (stairs) and 1.17 and 1.20 (sit-to-stand). Those two cases are single
literature peaks, so the numbers are upper bounds: a sourced stairs trajectory would close the row if its RMS is under 60 % of its peak
(4 mm lead) or 56.5 % (5 mm lead). On
the model's torque both also fail the envelope (1.52, 1.62). The AKE90-8 with a rod fails stairs (1.27). No single catalog kit closes
every row (nearest RI115-PH 1.03, with 1.0 mm to the thigh's inner outline); two RI85-PH on one shaft close at 0.71, not placed.
`data/derived/margins/leg-knee.json`, `data/derived/leg_knee.json#options`, `#larger_motor_screen`.

C16: Ankle: three RO60 lite kits close on both bases at 48 V (0.881 dataset, 0.955 model), four give 0.698 / 0.756; screw life closes at
0.78 with a 16 x 5 nut of 14.8 kN dynamic rating (dataset basis; 0.83 model). Three kits reach 1.04 on the model basis at 39 V.
`scripts/leg_map_ankle.py` -> `data/derived/leg_ankle.json#options`; `data/derived/voltage_sensitivity.json`.

## Shoulder, elbow, neck (per surviving concept; none picked)

C17: No pair of yaw and elbow drives fits in line in the upper arm. The shortest pair of any kind (AK45-36 V3 yaw + RI30 elbow screw) is
169.3 mm, 2.8 mm over the measured room, and neither member closes its load rows; the shortest pair whose members both close load
(K032100 yaw + K044050 elbow screw) is 264.8 mm, 77.2 mm over. Elbow screw options on load: K044050 0.91 and EC-i 30 0.84 close; the RI30
fails the thermal row (1.14). All three are `does-not-fit`. `scripts/arm_build.py` -> `data/derived/arm_checks.json#series`,
`#series_summary`; `data/derived/margins/arm-elbow-screw.json`.

C18: No yaw option has both load and room: the RI30 at its 24 V rating is 3.7 % too slow in the fastest pose of the required set
(u 1.037), the K032100 closes load and is 21.5 mm too long with its brake, the AK45-36 V3 is 11 mm too wide and too slow.
`data/derived/arm_checks.json#yaw.*`; `data/shortlists/arm-shoulder-yaw.yaml`.

C19: Record 0025's chest drive closes on load at 48 V for pitch as a preloaded closed cable loop (AK10-9 V3: worst row 0.96, rope strength;
motor rows 0.92 at conduit friction 0.20, which has no source) and for roll (AKE90-8 0.67 with two 3 mm ropes, AK60-39 V3 0.93). An
AKE90-8 on both axes needs eight conduits past the clavicle, which leave 1.0 mm by a packing rule taken from memory. Pitch on the joint
does not fit (AK10-9 V3 21.6 mm over in radius). Roll by screw closes on load for two of three options and has no place record 0025
allows. `data/derived/margins/arm-shoulder-*.json`, `data/derived/arm_checks.json#pitch.*`, `#roll.*`, `data/derived/cable_strength.json`.

C20: The neck has no load basis in the repo. On a stand-in (head held horizontal, 6.54 N m) Harmonia's placeholder AK60-6 is 51 % over
and an AK45-36 V3 at 2:1 closes at 0.57 on torque; head speed is not set, so speed is unchecked; the AK45-36 is a 24 V unit and its
supply for three neck motors is not sized. `data/derived/arm_checks.json#neck.*`; `data/load_basis/arm.yaml`.

## Structure (barrels at their strength limit; ends, holes and bonds not modelled, so masses are floors)

C21: On record 0053's ceilings taken over both torque bases (hip 455.5 and 542.6 N m, knee 635.8, ankle 728), with NO stress
concentration, every limb bone has a passing strength section inside its segment in 7075: femur 34 x 8 mm (0.73 kg), tibia 34 x 7.5
(0.72 kg), humerus 22 x 4.5, forearm 22 x 4.5; 6061 gives no tibia. Three things qualify that. (a) adr-0019 requires a stress
concentration; at a factor of 2 the tibia has no passing section in any of the three materials (solid 7075 bar u 1.13), the femur grows
to 1.20 kg and the humerus to 0.30 kg in 7075. (b) The humerus section is at u 1.20 at the high edge of the fall moment on the elbow
bar. (c) At the strength sections the femur deflects 4.6 mm and the tibia 2.2 mm against adr-0019 D3's advisory 1 mm, which needs
50 x 11.5 mm and 1.56 kg in 7075 for the femur and is not reachable in 7075 inside the tibia's 39.5 mm neck. A femur made the housing of
the 85 mm knee kit needs a 2 mm wall in CFRP (adds 0.203 l, 0.34 kg) or 1.5 mm in 7075 (0.158 l, 0.42 kg); that needs the motor fixed in
the bone, which the proposed knee drive (motor on trunnions) is not. Each bone row carries these as `range` entries with what each
assumes; CFRP entries are static only (no fatigue method) and rest on one maker's values halved.
`scripts/struct_sections.py` -> `data/derived/struct_sections.json#members` (incl. `with_kt_2`, `u_at_high_elbow_moment`), `#deflection_mm`.

C22: Shortlisted motors exceed record 0053's ceilings at the hip (569.5 to 986 N m against 455.5; 714 to 850 against 542.6; rotation 318
to 680 against 227.8), at all three spine axes (forward-back 884 to 1200 against 714; side 850 and 1200 against 543.6, the third option at 504 is under; twist 200 to 240
against 121) and at most shoulder pitch and roll options; knee, ankle and yaw options stay under. Selecting any of them triggers 0053
D5's redesign flag: femur 34 to 42 mm (0.73 to 1.04 kg). `data/derived/struct_sections.json#ceiling_against_shortlisted_motor_peak`.

C23: Deep-groove ball bearings tried at the hip do not reach a static safety of 1.5 at the ceilings (6008: 0.68, 0.77, 0.78 on axis 1, axis 2 and rotation); needle roller
pairs (NKI 25/20 hip, NKI 20/16 knee and ankle) and a 32006 X tapered pair for hip rotation do (lowest 1.67, ankle). Joint contact forces
are not in the repo; the load is the drive's own pull, the 985 N peak ground force and the other axes' couple over an assumed spacing.
`scripts/struct_bearings.py` -> `data/derived/struct_bearings.json`.

C24: Pelvis frame and waist link as plain 6061 sections are 0.27 kg (60 x 60 x 2.5 mm box) and 0.21 to 0.26 kg at the ceilings, and 0.47 kg
and 0.43 kg at the largest shortlisted spine motor peaks, against Harmonia's 1.5 and 0.5 kg guesses; hubs, shaft seats and mounts are not
in them. Missing from the repo and therefore not checked: a sourced stumble load, fall force caps for hip, buttock and knee, the fall
moment on the shoulder mounts, a CFRP fatigue method. `data/derived/struct_sections.json#members`.

## What each open decision is worth

C25: Ranked by litres of spread in the chest and pelvis (largest case less smallest, both sides): shoulder concept 1.67 l (0.66 l over
options that close load and are not shown not to fit), spine bend drive form 1.23 l, neck moves or rigid 0.82 l (0.58 l live), computer
form 0.43 l, 13 or 12 cells 0.13 l. Outside the chest and pelvis: bone arrangement 2.02 l and 3.26 kg over the whole body (compact
strength sections against tubes round an actuator, added volume compared with added volume), battery run time 1.36 l wherever the pack
sits. The knee and the elbow have no live option, so no answer of Joe's about them removes uncertainty yet.
`scripts/build_decisions.py` -> `data/derived/build_decision_value.json`, `decision-value.md`.

C26: Of 42 options, 31 close their load rows at 48 V; 3 of those have a room check on record (two chest pitch units, one chest roll unit),
and those checks cover the motor and its cables or housing, not drums, mounts or boards; 10 options are shown not to fit against a
measured room; 11 of 15 shortlist files have an option that closes load and is not shown not to fit, which for the hip main axes means
only that nobody has placed them. No knee, yaw or elbow option is in that set. Several options that close at 48 V do not at 43.2 V
(chest pitch AK10-9 V3 2.05, chest roll AK60-39 V3 1.80, forward-back strain wave 1.59, both hip axes).
`score.json#options_pass_load`, `#options_pass_load_and_fit_checked`, `#options_do_not_fit`, `#files_with_live_option`;
`data/derived/voltage_sensitivity.json`.

## Against the ticket's wording

C27: The ticket asks for at most three options per driven joint. Every shortlist file holds at most three; shoulder pitch and shoulder
roll each have two files (two surviving concepts, as the ticket's "list and size what each surviving concept would need" asks), so six
options each. `data/shortlists/arm-shoulder-*.yaml`.
