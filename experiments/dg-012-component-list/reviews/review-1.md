# dg-012-component-list: Athena review 1 (commit 1eaa1578)

## What was run

- All package scripts in the order `claims.md` gives (`leg_map_*`, `leg_build`, `arm_*`, `trunk_*`, `struct_*`, `margins.py` per shortlist,
  `score.py`, four `build_*.py`) on a copy of the export. Every exit code 0; `diff -rq` against the untouched package: no difference.
  The numbers reproduce. Reproduction says nothing about the rules inside the scripts; most findings below are there.
- Read: `margins.py`, `score.py`, the leg maps, `trunk_spine_loads/screen`, `trunk_sizes`, `struct_sections`, `struct_bearings`, parts of
  `arm_map`, the shortlists and load bases, against records 0009, 0046 and 0053.
- Extra checks of mine: frameless thermal rows over all cases; strand tension at motor peak; waist link and pelvis box at spine motor peak.

## Findings that would change a decision

1. **Knee thermal row drops the stairs and sit-to-stand cases.** `leg.yaml` marks both `continuous: false`. 0009 D5(a): every case is
   continuous unless the load basis gives a bounded duration and rest and the catalog cites a thermal model; neither exists. 0046 D2 makes
   the frameless kit's T_rep = T_mom conditional on every case that loads it entering the thermal row. 1.25 x screw torque / 2.0 N m:
   stairs **1.68** (4 mm lead) and **1.77** (5 mm), sit-to-stand **1.17 / 1.20**. Both screw knees fail as the records are written. The
   only knee options that "close" do so by omitting a row. (`margins.py`'s docstring says frameless thermal carries every case; the code
   does not.) The stairs row is a single peak at zero speed, so the number is conservative; the remedy is a sourced duration, not omission.
   With T_rep = T_cont instead, the envelope fails too.
2. **Hip drive has no voltage margin at all.** `leg_hip.json`: axis 1 goes to u **5.69** at 43.2 V, axis 2 to 1.21; at 39 V (13S empty)
   both are unbounded. The ratio rule puts the fastest sample at 0.90 of zero-torque speed and is picked from the samples it is judged on:
   leaving one subject out, axis 2 fails 1 of 17 folds (unbounded). C13 reports only axis 2's 1.21.
3. **Cables are not checked at motor peak torque (0019 D1(a) case; 0036 credits no current limit).** Strand tension = T_pk / drum radius,
   against breaking load x strands: spine side AKE90 cable **0.92**, twist AK80-64 **0.85**, twist AKE90 **0.96**, twist AK60-39 **1.02**,
   side AK80-64 1.30, forward-back 1.84 and 2.03. Three of six cable options on side and twist would part the rope, and the fourth twist/side
   twist option has no margin. Hip ropes sit at 1.09 (`leg_parts.json#sf_on_motor_peak`). 0019 asks a factor of 2 on static cases.
4. **Play budget.** `trunk_sizes.json#play_arcmin`: forward-back 2 x AKE90 3.46 against 2.2; side AK80-64 2.57 against 1.9. Both are still
   `passes: true` and counted. The component list states it; the claims do not.
5. **Spine motor peaks exceed the 0053 ceilings too** (forward-back 884 to 1200 N m against 714; side 504 to 1200 against 544; twist 200 to
   240 against 121). C22 and C24 flag hips only. Rerunning `struct_sections` functions at those peaks: waist link (60 mm OD 6061) 0.24 to
   0.42 kg, pelvis 60 x 60 box 0.32 to 0.47 kg.

## Smaller findings

- Envelope rows use the 48 V boundary. 0009 D4 asks minimum bus voltage and allows rated voltage provisionally until 0028; the claims do not
  say the rows are provisional. Ankle three-kit model basis is 1.04 at 39 V.
- Reducer spine sets count the motor kit's volume twice (0.26 l each, admitted in row notes, not in C9).
- S1 counts as `derived` rows whose numbers come from the package's own `[A]` assumptions (`trunk_sizes.py`: harness runs, cooling rule,
  cable wheels at 60 % solid, mounts). The ticket asks for `[design]` or `unsourced`. 260 of 375 rows are option alternatives; without
  them S1 is 0.739, not 0.784.
- Femur ceiling uses the dataset peaks only (98.5, 118.2 N m). 0053 D2 says every case and variant; the model basis (113.9, 135.7) gives
  455 and 543 N m, not 394 and 473.
- Femur and tibia at the claimed 32 mm deflect 4.8 to 5.6 mm and 2.2 mm (7075) against 0019 D3's advisory 1 mm; the package's own
  `stiff_1mm` sizes are 49.5 x 11 (1.49 kg) and 39 x 9 (0.97 kg). Advisory, but omitted.
- `score.py` "Coverage 15 of 15 have a passing option" counts load only: every elbow option that passes does not fit, and so does the only
  passing yaw option.
- Not checked: maker numbers against maker pages (all `fetch-summary`), memo 137 `constants.json` (not vendored), arm conduit cable
  strength, decision-value rows beyond ranks 1 to 4 and 8.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | Counts and per-segment S1 reproduce; "sourced" includes script outputs built on the package's own assumptions, and option alternatives lift 0.739 to 0.784. |
| C2 | weakened | Gate not met (confirmed, 56 estimate/none rows in the four segments). The explanation is wrong: harness rows are `derived`, not blocking; IMU, strain wave units, bearings are listed as `estimate` though they are bought parts, so "none has a design to measure" is false. |
| C3 | upheld | Seven `settled` rows, chest and belly only, each with a repo source and a dated choice or zone file; no limb, pelvis or drive row. |
| C4 | weakened | 14 of 42 and 10 assumed reproduce. `drivers.yaml` says Flipsky calls only 4S to 12S safe (spikes under 60 V), so it does not simply "take" a 13S pack; ODrive's store page says 56 V operation. |
| C5 | upheld | All 42 sets have five entries; each option without a driver row states a built-in one; one board per kit. |
| C6 | upheld | 253/74 = 3.43, 1.72, 1.15 and tail 0.84 reproduce; screen skips only non-48 V small units that cannot reach the torque. The 1.5 factor in 253 is read from `interface.json` field names, `constants.json` not vendored. |
| C7 | weakened | u values reproduce as motor load rows only. Side AKE90 and two twist stages have strand tension above breaking load at motor peak (0.85 to 0.96), twist AK60-39 1.02; two options exceed the package's own play budget. |
| C8 | upheld | 1.01 and 1.15 reproduce. 0046 D1 does cover a frameless kit with a separate reducer, and the thermal rows carry every recurring case. |
| C9 | weakened | 1.04 l / 2.8 kg stand-in correct; the 3.1 l top includes the RO100 kit twice (0.52 l for the pair). Corrected range is about 2.4 to 2.65 l. Low end uses the side drive that fails play. |
| C10 | upheld | Five rows sum to 1.264 l and 1.07 kg; `allowances.yaml` has 0.4 l, 0.5 kg. Contactor outline is assembled from unlabelled figures. |
| C11 | upheld | 39 x 71 g x 1.18 = 3.27 kg, 1.91 l, 702 Wh; 2P and 4P match the one-layer layouts; Harmonia 1.6 l. |
| C12 | weakened | All eight u values reproduce, at 48 V only, with the ratio fitted to the judged samples; leave-one-subject-out fails 1 of 17 folds on axis 2; rope at motor peak has SF 1.09. |
| C13 | refuted | The two primary hip options are `fit_state: not-placed`, not `does-not-fit` (only the fallbacks are). Sensitivity omits axis 1 at u 5.69 at 43.2 V and both axes unbounded at 39 V. |
| C14 | upheld | 1.545, 0.589, 0.69 l / 2.02 kg reproduce; the PLE080 and AK10-9 misses match the shortlist and script; AKE90 cable option is unplaced with a 159 vs 130 mm conflict. |
| C15 | refuted | Envelope numbers reproduce, but the thermal row omits stairs and sit-to-stand against 0009 D5(a) and 0046 D2: 1.68 / 1.17 (4 mm) and 1.77 / 1.20 (5 mm). Neither screw knee closes. |
| C16 | upheld | 0.881/0.955, 0.698/0.756 and screw life 0.78 (dataset basis; 0.83 model) reproduce at 48 V; three kits reach 1.04 at 39 V. |
| C17 | weakened | No pair fits (holds), but the shortest pair is not RI30 + RI30 (206.8 mm): AK45-36 yaw + RI30 screw is 169.3 mm, 2.8 mm over the measured room, and RI30 yaw fails load as AK45-36 does. 0.98 is a separate feed-force check, not the margin row (0.84). |
| C18 | upheld | 1.037, 21.5 mm long, 11 mm wide reproduce; no yaw option has both load and room. |
| C19 | upheld | 0.92, 0.42, 0.93 and 21.6 mm reproduce, preload friction included. "Roll by screw closes" is two of three (RI60 1.029). Conduit friction 0.20 unsourced. |
| C20 | upheld | 6.54 N m stand-in; AK60-6 1.513, AK45-36 0.567 reproduce; no speed row, as stated. |
| C21 | weakened | Strength sections and CFRP-cased numbers reproduce. Femur sized on dataset-only ceilings, and at 32 mm it deflects about 5 mm against a 1 mm advisory (stiff size 49.5 mm, 1.49 kg); neither is stated. |
| C22 | upheld | 569.5/714/510 against 394/473/228, femur 37 x 8, 0.82 kg reproduce. Spine exceedances are omitted (see C24). |
| C23 | upheld | Needle and tapered picks s0 1.91 to 3.33, hip 1.79 to 2.06 at motor peak; 6008 0.77 to 0.87 at the hip (it was not admissible at knee or ankle). |
| C24 | weakened | 0.27 and 0.26 kg reproduce at 4 x demand, but every forward-back option's motor peak exceeds that ceiling (0053 D5): 0.32 to 0.47 kg pelvis box, up to 0.42 kg waist link at 60 mm. |
| C25 | upheld | 1.36 / 0.82 / 0.76 / 0.44 / 0.43 l reproduce. Neck 0.82 includes the failing AK60-6 (live 0.58); spine spread survives removing the double-counted kit volume. |
| C26 | weakened | 34 / 4 / 12 reproduce from the flags; the two knee screws fail the omitted thermal cases, giving 32 closing and 3 room-checked, and several spine cable options fail strength or play. |
