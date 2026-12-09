# dg-001-hip-arch: claims

Numbered claims, one per line, `C<n>:` first. Each names the script in this directory that reproduces it and the number it produces.

## How to run

From the repo root with the repo's `.venv`. `python experiments/dg-001-hip-arch/package/summary.py` prints every number below from `results/*.json` in a few seconds and computes
nothing. `python -m pytest experiments/dg-001-hip-arch/tests -q -p no:cacheprovider` runs 29 tests in about 30 s. The fit scripts need the envelope caches
`data/envelope/cache/{pelvis,thigh_R,abdomen}.npz` (included in this package's copy). Every study writes each entry as it finishes and resumes from its results file, so deleting
one entry of a results file and rerunning recomputes only that entry. Times on 4 CPUs:

| Command (in `package/`) | Writes | Time |
|---|---|---|
| `study_load.py demand` | `results/demand.json` | 10 s |
| `study_load.py direct` | `results/catalog_direct.json` | 1 min |
| `study_load.py sweep [--boundary chart]` | `results/catalog_sweep[_chart].json` | 15 min / 2 min |
| `study_load.py candidates [--boundary chart]` | `results/candidates[_chart].json` | 25 min / 12 min |
| `study_turned.py scan [--boundary chart]` | `results/turned_scan[_chart].json` | 30 min / 12 min |
| `study_turned.py final [--trep t_pk] [--boundary chart]` | `results/turned_final[_t_pk][_chart].json` | 4 min |
| `study_turned.py needed [--boundary chart] [--basis dataset_direct_fe]` | `results/trep_needed[_dataset_direct_fe][_chart].json` | 15 to 25 min |
| `study_turned.py coupled --boundary chart` | `results/turned_coupled_ake90-8_t_cont_chart.json` | 30 min |
| `study_turned.py holdout [--boundary chart]` | `results/turned_holdout[_chart].json` | 3 min |
| `study_fit.py probe` | `results/fit_probe.json` | 2 min |
| `study_fit.py packs --only <id>` | one pack of `results/fit_packs.json` | 5 to 20 min a pack |
| `study_fit.py packs --deep --only <id>` | one pack of `results/fit_packs_deep.json` (second stage, from the first stage's placement) | 5 to 15 min a pack |
| `figures.py speed`, `turn`, `fit <id>` | `../figures/*.png` | 1 min |

## Terms

- **Utilization `u`.** Demand over allowance on a row of adr-0009 D4; a row closes at `u <= 1`. `u_L` of a layout is the largest `u` over the rows that close (envelope, recurring
  peak, tail peak, tail boundary, thermal) over the ticket's cases: walking at 1.4 and 1.6 m/s (method A_filtered, both limbs pooled: 938 and 1038 limb-strides of 469 and 519
  strides) and the two static rows (`stand_static` 1.31 / 0.60 / 0.00 N m and `rom_sweep` 35.64 / 23.42 / 0.01 N m on flexion / adduction / rotation, `sim/runs/DIGEST.md`,
  typed in `candidates.py` `STATIC`, each a one-sample continuous case at the zero pose).
- **Frozen rule.** `T_rep = T_cont` for a geared unit (adr-0009 D6 default; the ticket freezes it). A row marked "what-if `T_rep = T_pk`" is not a verdict.
- **Two boundaries.** "Two-point": the ticket's, the straight line through the catalog entry's no-load and rated points at 48 V [design, this goal]. "Chart": the speed trace of the
  vendor's 48 V test chart in `catalog/actuators/actuator-torque-curves/`, read by `hiparch/curves.py` (two units have one calibrated: AKE90-8 and AK10-9 V3). The ticket's
  verdicts are given under the two-point line; the chart is the better evidence and gives a different answer, so both are stated wherever they differ.
- **Model axes, turned axes.** The model's hip is three hinges through the hip joint centre: flexion, then adduction, then rotation. A "turned" hip has its two main axes turned by
  an angle about the vertical: axis 1, fixed in the pelvis, is the model's flexion axis turned toward its adduction axis; axis 2 is carried by axis 1 and perpendicular to it at the
  zero pose; axis 3 is the thigh's long axis as in the model. The same thigh orientation is reached with other angles, and the rate and torque map between the model's hinges and
  the mechanism's axes depends on the pose (`hiparch/chain.py`). A negative turn runs axis 1 from the front-inside to the back-outside of the right hip.
- **Speed margin** [design, this goal]. The best ratio of an axis puts its fastest sample on the boundary, where the allowed torque is near zero. A "margin" number holds every
  ratio at or below the one that puts the fastest sample at 0.90 of the unit's zero-torque speed (`study_turned.SPEED_MARGIN`). adr-0009 puts no factor on speed; the margin is
  reported beside the bare optimum and is not a gate.
- **Fit.** Frame H: origin the right hip joint centre, x forward, y left, z up, mm. Parts are cylinders (an actuator's catalog diameter and length) and a joint keep-out sphere of
  45 mm radius at the hip joint centre [design, this goal; 35 and 55 run as a sensitivity]. Owner P: fixed in the pelvis. C: on the "carrier", the link between the two main axes and
  the rotation axis (the thigh's skin turns about the thigh's axis over it). T: fixed in the thigh. Terms (mm): `skin` at the neutral pose (5 required: the ticket's `m_F`), `pair`
  (parts of one body, and every part against the joint sphere), `mirror` (against the other hip's parts), `reserved` (against the spine modules, with their 5 mm clearance),
  `rom_pair` (moving parts against fixed parts over the 590 sampled hip poses), `slab`, and `rom_skin` (every part inside the rigid union of pelvis and turned thigh skin over the
  590 poses; reported and required at 0 in the searches, although adr-0007 D5 and the ticket judge the neutral pose only). "Slack" is the least of term minus requirement.

## Demand

C1: The export this goal scores reproduces the tracked gait record and gives these hip demands (per-stride peak, 95th percentile / largest over limb-strides, method A_filtered): at 1.4 m/s flexion 70.7 / 138.7, adduction 87.0 / 122.6, rotation 23.5 / 57.0 N m, peak speed 4.60 / 5.33, 2.48 / 2.87, 2.91 / 4.24 rad/s; at 1.6 m/s 78.3 / 125.4, 86.9 / 115.3, 26.6 / 43.8 N m and 5.10 / 6.19, 2.48 / 4.54, 3.00 / 4.87 rad/s; RMS 21.4 / 34.2 / 5.7 and 25.4 / 33.8 / 6.4 N m. Script `study_load.py demand`, file `results/demand.json`; test `test_export_reproduces_the_tracked_gait_record` (18 of 18 values of `sim/benchmarks/gait_extract.json`).

C2: Not reproducible from this package: moving the hip joint centre 13.47 mm back (adr-0047) changes no hip torque. The export was rerun on the project PC with `export_trials.py --hjc-x-mm 43.47` on a 2-strides-per-trial subset and every hip and knee channel equalled the unshifted subset export; only the three lumbosacral torques moved (up to 6.0 N m). The files did not reach this branch. The argument: method A takes the hip torque from the leg below the hip and the foot's force, neither of which the shift touches.

## Catalog screen (the model's axes, one port a hinge)

C3: Direct drive is out on the recurring-peak row. With one unit on its hinge and no external ratio, the least recurring-peak utilization of any of the 25 housed geared catalog units that is also fast enough (speed row <= 1) is 2.15 on flexion and 2.38 on adduction (AKE90-8); the ticket's kill line is 1.5. The AKH70-48 is at 1.82 and 1.88 but its no-load speed is 3.67 rad/s against the hip's 5.33 to 6.19 (speed row 1.69). Script `study_load.py direct`, file `results/catalog_direct.json`.

C4: Through an external ratio (97 ratios from 0.25 to 16, efficiency 0.95, two-point boundary, frozen rule) the best single unit per hinge is the AKE90-8 at u = 1.30 / 0.83 / 0.47 (flexion / adduction / rotation), then the AK10-9 V3 at 2.43 / 1.63 / 0.90 and V2 at 2.53 / 1.70 / 0.97; every other unit is above 2.9 on flexion (AKH70-16 4.85, AKH70-48 5.26). The envelope row is the binding row of all 25 units on all three hinges. Under the what-if `T_rep = T_pk`: AKE90-8 0.96 / 0.46 / 0.26, AK10-9 V3 1.19 / 0.60 / 0.32. 28 catalog entries are not scored (frameless kits and entries without a complete rating; listed under `skipped`). Script `study_load.py sweep`, file `results/catalog_sweep.json`.

C5: The vendor's 48 V chart of the AKE90-8 is slower than the line through its table points: the chart's speed trace reads 172 rpm at zero torque, 132 rpm at 55 N m, 97 rpm at 108 N m and 54 rpm at 170 N m, against the table's 210 rpm no-load and 120 rpm at 55 N m. The AK10-9 V3's chart reads 235.6 rpm at its rated 18 N m against the table's 235 (the check that the reader's typed axis calibration is right) and 245 rpm at zero against the table's 320. Script `hiparch/curves.py` (`read`), tests `test_chart_reads_the_printed_rated_point`, `test_chart_boundary_in_a_unit`. With the chart as boundary the single-unit screen of C4 becomes AKE90-8 1.48 / 0.97 / 0.51 and AK10-9 V3 2.93 / 2.06 / 1.05 on the 97-ratio grid (`results/catalog_sweep_chart.json`).

C6: On the model's own axes, named layouts with continuous ratios (seeded searches, two seeds), frozen rule, two-point / chart: one AKE90-8 per main hinge 1.283 / 1.434; two on flexion and one on adduction 0.822 / 0.949; a cable differential with two AKE90-8 1.228 / 1.466, with four 0.639 / 0.749; AK10-9 V3 three on flexion and two on adduction 0.859 / 1.038; AKH70-16 one per hinge 4.80, two per hinge 2.43 (two-point; what-if `T_rep = T_pk` 0.92); AKH70-48 one per hinge 5.13 through its best ratio and not feasible on speed without one. Script `study_load.py candidates`, files `results/candidates.json`, `results/candidates_chart.json` (key `pairs.<id>.frozen.u_L`). The field `t_rep_needed` in those files keeps the `T_pk` what-if's ratios and overstates the need; C12 replaces it.

## The turned chain

C7: `hiparch/chain.py` is the model's kinematics and keeps power: the rotation built from the three hinge axes equals MuJoCo's over the 590 sampled hip poses to 1e-9; at any turn the mechanism's angles reach the model's orientation to 1e-9, hinge power equals mechanism power to 1e-9, and the rate map is the derivative of the angle map to 1e-6; at a zero turn it is the identity. Tests `test_chain_model_rotation_is_mujocos`, `test_chain_at_zero_turn_is_the_model_and_keeps_power`, `test_chain_at_the_zero_pose_is_the_constant_rotation`.

C8: Turning the two main axes shares the load between two units. One AKE90-8 per main axis, frozen rule, ratios continuous, turns scanned every 5 degrees from -45 to 45 and every degree near the best, restricted to turns whose conditioning floor is at least 0.5 (C9): the best turn is -27 degrees under both boundaries, where the pair is at 0.957 / 0.951 (axis 1 / axis 2; two-point, ratios 3.23 and 4.44) and 1.123 / 1.117 (chart, ratios 2.71 and 3.69), against 1.283 / 0.823 and 1.434 / 0.950 on the model's axes. Under the what-if `T_rep = T_pk`: 0.584 at -31 degrees (two-point) and 0.397 at -30 (chart). AK10-9 V3 pair at its best turn: 1.875 (two-point), 2.386 (chart). AKH70-16 pair: 3.894 (two-point). Script `study_turned.py scan`, files `results/turned_scan.json`, `results/turned_scan_chart.json` (keys `sets.<unit>|<rule>.best`, `model_axes_phi_0`). Figure `figures/turn_angle.png`.

C9: Verdict K. At a turn of -27 degrees the smallest singular value of the hinge-to-mechanism rate map, each mechanism axis's row scaled to unit length, is 0.633 over the 590 sampled poses of the model's hip range (the ticket asks at least 0.5); it is 1 on the model's axes, 0.581 at -30, 0.490 at -35 and 0.535 at +25. The mechanism's angles over that range are -38.3 to 148.4 (axis 1), -49.2 to 52.6 (axis 2) and -96.6 to 54.0 degrees (axis 3), against the model's -31.0 to 133.8, -40.5 to 25.6 and -44.2 to 44.4: the turned hip's rotation axis travels 151 degrees where the model's travels 89. Script `study_turned.py scan` (`k_floor`), key `sets.ake90-8|t_cont.best.K`.

C10: At the chart optimum of C8 only the envelope row is open. Rows of the two main units (largest over the two walking cases): envelope 1.123 and 1.117, recurring peak 0.858 and 0.769, thermal 0.230 and 0.228, tail peak 0.242 and 0.241, tail boundary 0.743 and 0.735; the static rows are at most 0.26. The envelope row is exceeded on 1.35 % of the limb-strides at 1.6 m/s and 0.32 % at 1.4 m/s on axis 1, and 0.19 % and 0.21 % on axis 2. Read at the 95th percentile of the strides' worst samples (a what-if, not adr-0009's row) the pair is at 0.94 with the speed margin. Script `study_turned.py final --boundary chart`, file `results/turned_final_chart.json` (keys `rows`, `strides_outside`, `sensitivity_u_L_pair.held`). Figure `figures/torque_speed.png`.

C11: With the speed margin the turned AKE90-8 pair is at 1.027 (two-point, ratios 2.99 and 4.06) and 1.235 (chart, ratios 2.45 and 3.33), and that point is not sensitive to the unknowns tried. Chart, margin ratios held: cable efficiency 0.90 gives 1.302 and 1.00 gives 1.253; a unit friction of 0.8 or 2.2 N m (the entry cites none) 1.257 or 1.295; the unit's inertia doubled 1.280; the flexion torque from the dataset's own moment 1.290; the turn off by 3 or 5 degrees 1.267 to 1.324; walking at 0.5 m/s alone 0.814. Two-point, the same rows: 1.080, 1.022, 1.048, 1.087, 1.096, 1.086, 1.051 to 1.085, 0.669. At the bare optimum the fastest sample sits on the boundary, where the allowed torque is near zero, so with the ratios held any torque added at that sample raises the utilization without limit; the margin point is the one whose held-ratio rows mean something, and the rows with the ratios chosen again for each change are kept beside them (`again`, `again_with_margin`). Script `study_turned.py final [--boundary chart]`, files `results/turned_final.json`, `results/turned_final_chart.json` (keys `margin_design`, `sensitivity_u_L_pair`).

C12: PENDING_NEEDED

C13: No coupling of the two main units beats the turned, uncoupled pair, and the turn can be traded for a cable routing. Chart, frozen rule, two AKE90-8, exact map, seeded searches at turns of -30, -25, -20, -10 and 0 degrees: the best of any invertible 2 x 2 coupling is 1.124 to 1.128 at every turn, the same as the uncoupled pair at -27 degrees (1.123). Both units fixed in the pelvis, unit 2's cable passing axis 1 on an idler (rows [n1, 0], [n2 c, n2], |c| >= 0.25 [design]): 1.131 on the model's own axes with c = 0.49 and 1.128 at -10 degrees with c = 0.31, rising to 1.298 at -25 and 1.352 at -30. Both units on the link below the joint, unit 1's cable passing axis 2 (rows [n1, n1 c], [0, n2]): 1.145 at -25 degrees and 1.165 at -30, 1.480 on the model's axes. Conditioning floors of these 0.57 to 0.87, all above 0.5. Script `study_turned.py coupled --boundary chart`, file `results/turned_coupled_ake90-8_t_cont_chart.json`. An earlier constant-map search of all 3 x 3 couplings of three AKE90-8 (two-point, `results/families.json`) reached 0.794 on one seed and 1.077 on the other: unconverged, and under the proposal's 20 % rule against the two-unit 0.957 it is not pursued.

C14: PENDING_HOLDOUT

C15: The rotation unit, on its own axis at the -27 degree turn, frozen rule: no housed geared unit closes without an external ratio (best direct 1.54, AKE90-8). Through a cable ratio the lightest that closes is the AK10-9 V3 under the two-point boundary (0.94 kg, u = 0.912 at 6.70:1) and the AKE90-8 under the chart (1.40 kg, 0.528 at 3.55:1; AK10-9 V2 1.00, V3 1.07). Under the what-if `T_rep = T_pk` the AK10-9 V3 is at 0.36 (chart). The choice is record 0013's; this goal fixes only that the rotation unit sits on the thigh's long axis below the joint. Script `study_turned.py final [--boundary chart]`, key `rotation_menu`.

C16: Reported, not gated, for the turned AKE90-8 pair: main units 2.8 kg a hip (two at 1.4 kg) plus the rotation unit (0.94 or 1.40 kg), against a model thigh of 9.49 kg and pelvis of 9.49 kg; largest torque about the mechanism's axes 113.9 and 135.7 N m (95th percentile of stride peaks 74.7 and 90.7), which is 2.5 and 3.0 kN of cable tension on a 45 mm joint pulley (3.3 and 3.9 kN on 35 mm); copper loss while walking 3.5 W a main unit at 1.6 m/s (chart ratios); rotor inertia reflected to the mechanism's axes 0.16 and 0.29 kg m^2 at the chart ratios (rotor only: the gear's inertia is not published). Script `study_turned.py final --boundary chart`, key `reported`.

## Fit

C17: The fit engine reproduces what it stands on: its union skin equals `tools/envelope/oracle.clearance_union` at the neutral pose to 1e-9 mm, its 590 hip rotations equal `tools/envelope/foreign.foreign_poses` to 1e-6 mm, the reserved modules land where `data/envelope/reserved/pelvis.yaml` puts them, the trunk goal's shortlist maps onto them by one shift (to 0.01 mm), and a carrier part follows the two main axes and not the third. Tests `tests/test_fit.py` (11 tests).

C18: The spine modules as reserved on main today sit on the hip joint, and one of the trunk goal's five shortlisted arrangements does too. A 45 mm joint sphere at the hip joint centre has 29.8 mm of skin margin and overlaps reserved module 2 (centre 29.1 mm ahead of, 3.4 mm inside and 41.1 mm above the hip joint centre; 42.6 mm ahead after adr-0047) by 44.2 mm, 49.2 mm short of its 5 mm clearance. Against the trunk goal's arrangements (its branch at commit 55e2c94, copied to `data/trunk_shortlist.json`): `t3` and `t3t` put nothing in the pelvis; `tp` and `m2p` put one module on the pelvis midline, 2.6 and 2.8 mm short of the 5 mm clearance to a 45 mm sphere (clear by 7.4 and 7.2 mm for a 35 mm sphere); `p3` puts a pair behind the hips and is 49.1 mm short. Script `study_fit.py probe`, file `results/fit_probe.json`, key `joint_sphere`.
