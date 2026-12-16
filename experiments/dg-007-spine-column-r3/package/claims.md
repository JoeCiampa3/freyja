# dg-007-spine-column-r3: claims

Numbered claims, one per paragraph, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it, the json file and key path, and the numbers it produces. Each claim ends with machine-readable lines: `check: <file under package/> :: <key path> == <value>` (the value as cited, at its cited precision; terms joined by ` / `, ` * `, ` - `, ` + ` are evaluated left to right) and, where a number has no json key, `nocheck:` with the reason. `tests/test_claims.py` reloads every check line and asserts that every number written in a claim is covered by one of its check or nocheck lines.

How to rerun, from the repo root, in this order (runtimes and inputs in `package/README.md`): `p1_explore.py`, `rom.py`, `materials.py`, `springs.py`, `spring_room.py`, `detail.py`, `spring_fit2.py`, `spring_fit3.py`, `twist_design.py`, `twist_fit.py` (or `twist_fit.py --choice-only` from the saved `twist_fit.json`), `bom.py`, `lead_column.py`, `build_spring_model.py`. Tests: `python -m pytest experiments/dg-007-spine-column-r3/tests -q -p no:cacheprovider`.

Names. The lead column is round 2's L2 (B_custom_core): an aluminium dome in a cup at each level, a `16 x 13` mm aluminium tube through each vertebra between aluminium end plates, front levers at 0.57 of the back. Round 2 ran it with a sphere radius of 12 mm, its own levers and preload back 882 / front 1300 / side 300 N, and a ring that does not fit. "As detailed" means this round's version: pivots moved, sphere radius per level, new levers and the J6 preload back 941 / front 1400 / side 300 N (C59). Redistribution is the lower-versus-upper shift of bend in degrees and chest shift the chest's displacement in mm, measured as memo 121's thread did; the reference to beat is 5.4 deg / 16 mm. Two share bases are used. `invivo` is the json key for the literature shares of this round's range table (`rom.json`): in vivo where it exists; the junction forward/back totals (T9/10 to T12/L1) come from a mostly in-vitro compilation (White and Panjabi Table 2-3, representative values, sources not given per value), and every flexion/extension split is unsourced or [design]. The key keeps its name so the scripts that read it do not change (`rom.json` `basis_labels`); in the prose below it is "the literature basis", and a conclusion that compares with the human says which part of the basis it rests on. `round2` is round 2's range shares, which memo 121 used. `T_full` is the spring force at the end of a level's range. Source tags: `primary` (read in the original, and for ranges an in vivo paper's own table), `compilation` (read in full, but a compilation of mostly in vitro values), `fetch-summary` (read through a summarising fetch tool), `[design]` (a choice), `unsourced` (recalled).

Method limits that apply to every claim. First-order statics, one bend axis at a time, small angles, rigid parts except tendons, ring and springs. Friction and spring axial stiffness are absent from the column solver except in the friction sweep (C7). No maker PDF was read: every catalogue row (springs, bearings, plastics, aluminium) is `fetch-summary` or `unsourced`.

## A. Springs

### Reference and basis

C1: The memo 121 reference is reproduced. `springs.py` -> `data/springs.json` `reference`: with round 2's ring and no springs, `hang lean 60` gives 5.43 deg of redistribution and 16.21 mm of chest shift (15.79 mm on the linear measure), against memo 121's 5.4 deg / 16 mm. `reproduced` is true. Linear springs of equal rate on the ring leave the angles unchanged (largest difference 0.0 deg). The worst level error in that hold is 3.065 deg.
check: data/springs.json :: reference.redistribution_deg == 5.43
check: data/springs.json :: reference.chest_shift_mm == 16.21
check: data/springs.json :: reference.chest_shift_linear_mm == 15.79
check: data/springs.json :: reference.reproduced == true
check: data/springs.json :: reference.linear_springs_equal_ring_max_angle_diff_deg == 0.0
check: data/springs.json :: reference.hold_detail.worst_level_error_deg == 3.065
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

C2: The reference column scores much worse on the literature basis than on round 2's. `springs.py` -> `data/springs.json` `reference.round2_basis`, `reference.invivo_basis`: over all holds the no-spring column's worst case is 5.53 deg / 16.46 mm on round 2's shares (`side lean 60`) and 11.41 deg / 34.03 mm on the literature shares (`side lean 75`). Its worst unloaded share error is 0.0151 on round 2's shares and 0.609 on the literature shares. So the 5.4 deg / 16 mm target was set on a basis that this round's range table replaces, and the same hardware is about twice as far from the literature basis. What that rests on: the worst case is a side lean, and side-bend shares are in vivo (Fujimori's and Pearcy and Tibrewal's tables); the forward-back shares at the junction rest on White and Panjabi's mostly in vitro compilation with an unsourced split, so "twice as far from the human" is shown only where the basis is in vivo. `spring_fit2.py` recomputes the same four numbers (`data/spring_fit2.json` `reference_recomputed`: 5.531 / 16.46 and 11.41 / 34.03).
check: data/springs.json :: reference.round2_basis.worst_redistribution_deg == 5.53
check: data/springs.json :: reference.round2_basis.worst_chest_shift_mm == 16.46
check: data/springs.json :: reference.invivo_basis.worst_redistribution_deg == 11.41
check: data/springs.json :: reference.invivo_basis.worst_chest_shift_mm == 34.03
check: data/springs.json :: reference.round2_basis.unloaded_share_worst == 0.0151
check: data/springs.json :: reference.invivo_basis.unloaded_share_worst == 0.609
check: data/spring_fit2.json :: reference_recomputed.round2.worst_redistribution_deg == 5.531
check: data/spring_fit2.json :: reference_recomputed.invivo.worst_chest_shift_mm == 34.03
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

C3: On the literature basis V1's junction stops set a floor no spring set can clear, but the floor's size is only as good as White and Panjabi's compilation values. `springs.py` -> `data/springs.json` `shares.stop_floor.invivo`: on the literature shares a level reaches its V1 stop early (T11/12 at 0.3967 of the flexion pose), so even a perfect spring set leaves a redistribution floor of 0.95 deg at `forward 45 deg lean`, 3.58 deg at `forward 60 deg lean` and 6.62 deg at `forward 75 deg lean`, and 1.91 deg at full side bend. On round 2's shares every floor is 0.0. The forward floors rest on the junction forward-back totals, which are White and Panjabi Table 2-3's representative values (tag `compilation`: representative values, mostly in vitro, sources not given per value) split 60/40 by an unsourced rule; no in vivo per-level junction forward-back figure is in the folder (`rom.json` `junction_fe_basis.in_vivo_per_level_data_in_folder` false). On the same table's printed limits of range the floor at `forward 75 deg lean` runs from 0.95 deg (low limits) to 11.79 deg (high limits) (`rom.py` -> `junction_fe_basis.bases`). So the floor at 75 deg is above the 5.4 deg target on the representative values (6.62) and on the high limits, and below it on the low limits; the direction (junction stops are tight) holds on every basis tried, its size does not. The side-bend floor (1.91 deg) rests on in vivo shares. Clearing the forward floor needs wider junction stops, which V1 fixes.
check: data/rom.json :: junction_fe_basis.in_vivo_per_level_data_in_folder == false
check: data/rom.json :: junction_fe_basis.tag == "compilation"
check: data/rom.json :: junction_fe_basis.bases.limit_low.stop_floor_forward_deg["forward 75 deg lean"] == 0.95
check: data/rom.json :: junction_fe_basis.bases.limit_high.stop_floor_forward_deg["forward 75 deg lean"] == 11.79
check: data/rom.json :: junction_fe_basis.bases.representative.stop_floor_forward_deg["forward 75 deg lean"] == 6.62
check: data/rom.json :: junction_fe_basis.flex_ext_split.junction == 0.6
nocheck: 60/40 is the junction flexion share 0.6 and its complement 40; 75 deg is the pose named in the checked key "forward 75 deg lean"
check: data/springs.json :: shares.stop_floor.invivo.first_stop.flex.least_pose_fraction_where_a_level_meets_its_stop == 0.3967
check: data/springs.json :: shares.stop_floor.invivo.first_stop.flex.level == "T11/12"
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 45 deg lean"] == 0.95
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 60 deg lean"] == 3.58
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["forward 75 deg lean"] == 6.62
check: data/springs.json :: shares.stop_floor.invivo.redistribution_floor_deg["side at 1 of range"] == 1.91
check: data/springs.json :: shares.stop_floor.round2.redistribution_floor_deg["forward 75 deg lean"] == 0.0
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4

### Solver and slider page

C4: The slider page's solver matches the Python solver, and every preset reproduces the package's result. `build_spring_model.py` -> `data/spring_model_check.json`: over 26 cases the largest angle difference is 0.0 deg, the largest redistribution difference 0.0 deg, the page's own metric port 0.0 deg, and the largest pivot load difference 0.000011 N (rounding). It reproduces the reference at 5.429835 deg / 16.214396 mm. The page's presets (the ring reference, no springs, the stock springs that fit, the balanced couple) reproduce `spring_set.json` in `hang lean 60` to within 0.004633 deg. A pose a set cannot reach is reported in words, not dropped: one case (the stock set with unit travel halved, full forward bend) reaches at most 51.98 of the 57.07 deg asked. The bar is 0.05 deg [design]; `gate.pass` is true. Both solvers leave out friction and spring axial stiffness, so the page agrees with a model that has the same blind spots. The check ran in node; the screenshots were taken in headless chromium.
check: data/spring_model_check.json :: n_cases == 26
check: data/spring_model_check.json :: max_abs_angle_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_redistribution_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_metric_port_redistribution_diff_deg == 0.0
check: data/spring_model_check.json :: max_abs_N_pivot_diff_n == 0.000011
check: data/spring_model_check.json :: reference_reproduced.ring_hang_lean_60_redistribution_v1_basis_deg == 5.429835
check: data/spring_model_check.json :: reference_reproduced.ring_hang_lean_60_chest_shift_v1_basis_mm == 16.214396
check: data/spring_model_check.json :: presets_reproduced.max_abs_redistribution_diff_deg == 0.004633
check: data/spring_model_check.json :: presets_reproduced.pass == true
check: len(data/spring_model_check.json :: unreachable_cases) == 1
check: data/spring_model_check.json :: unreachable_cases[0].preset == "stock"
check: data/spring_model_check.json :: gate.pass == true
nocheck: 51.98 and 57.07 deg are in the text of unreachable_cases[0].pose; the 0.05 deg bar is in the text of gate.criterion

### The spring set

C5: The spring set is a fallback: no complete stock set fits. `spring_fit3.py` -> `data/spring_set.json` `verdict`, `fallback`, `gates`: the verdict is `fallback`. Stock units fit at some levels only: spring_fit2's front outriggers (forward-back) at T9/10 to L1/2 and side units at T9/10 to L3/4, plus one push-pull disc pair for side bend at L4/5. The 4 levels L2/3 to L5/S1 are not complete (no forward-back unit fits; L5/S1 has no side unit either). The recorded reason: no stock disc stack fits the plate-to-plate span at the lumbar levels, and no stock disc fits the canal at any level. On this set G4 fails, G5 spring life is not shown (no maker fatigue rating read), G1 and G3 pass, and the units add 888.6 g.
check: data/spring_set.json :: verdict == "fallback"
check: data/spring_set.json :: fallback.reason == "no stock disc stack fits the plate-to-plate span at the lumbar levels, and no stock disc fits the canal at any level"
check: len(data/spring_set.json :: gates.G4.value.levels_not_fitting) == 4
check: data/spring_set.json :: gates.G4.value.levels_not_fitting[0] == "L2/3"
check: data/spring_set.json :: results.best_buildable.added_disc_units["L4/5"].kind == "push_pull"
check: data/spring_set.json :: gates.G4.pass == false
check: data/spring_set.json :: gates.G5_spring_life.pass == false
check: data/spring_set.json :: gates.G1.pass == true
check: data/spring_set.json :: gates.G3.pass == true
check: data/spring_set.json :: added_mass_g == 888.6

C6: Without springs (stops only, buildable today) the column is bang-bang: 8 of 9 levels sit on a stop in every hold. `spring_fit3.py` -> `data/spring_set.json` `buildable_today.springs_off`: on round 2's basis `hang lean 60` gives 14.01 deg / 37.22 mm and the worst hold 20.39 deg / 45.45 mm (several stop-bound holds tie at this value, so the hold named in the json depends on the machine and is not part of this claim); in vivo `hang lean 60` gives 19.68 deg / 53.33 mm. The cable factor is 4.628, the lowest pivot load 2420 N (no lift-off), nod 1.767 deg at the governing load and 5.333 deg in walking unsealed, which fails the 1.0 deg walking bar. That is 2.6 times memo 121's 5.43 deg, which assumed the ring.
check: data/spring_set.json :: buildable_today.springs_off.levels_on_stops.holds_max == 8
check: len(data/spring_set.json :: levers_back_mm) == 9
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.hang_lean_60.redistribution_deg == 14.01
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.hang_lean_60.chest_shift_mm == 37.22
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.worst_redistribution_deg == 20.39
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.worst_chest_shift_mm == 45.45
check: data/spring_set.json :: buildable_today.springs_off.invivo_basis.hang_lean_60.redistribution_deg == 19.68
check: data/spring_set.json :: buildable_today.springs_off.invivo_basis.hang_lean_60.chest_shift_mm == 53.33
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.cable_factor_min == 4.628
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.lowest_N_pivot_n == 2420
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.lift_off == false
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.nod.gov_largest_deg == 1.767
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.nod.walk_p95_unsealed_deg == 5.333
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.hang_lean_60.redistribution_deg / 5.43 == 2.6

C7: Without springs the lead column no longer has round 2's zero lost motion. `lead_column.py` -> `data/lead_column.json` `cases.no_springs.round2_basis.g2`: the G2 dead band is 3.815 deg. It is not free play with both tendons slack (that rotation is 0.0 deg). It is the largest of 8 confirmed jumps: load steps inside memo 123's signed bound (-18.83 to 19.28 N m of side bend, unsealed, counter-rotating) over which one level snaps from one stop to the other, so the block rotation jumps. Without friction the loop at that reversal spans 6.312 deg. With pivot and tube friction on the forward-back path to 142.7 N m and back (`friction_fe`, from `spring_fit3.json`), the dead band is 0.0 deg and the hysteresis 3.788 deg at friction 0.1 (pivot) / 0.05 (tube) and 1.85 deg at 0.2 / 0.2: friction holds each level where it was left. Round 2's ring column scores 0.0 deg (`cases.ring_reference`). `spring_set.json` carries the same 3.815; an earlier run gave 3.639, a value that depended on the sign of float noise, which `springlib.reference()` now snaps.
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.dead_band_deg == 3.815
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.both_slack_rotation_deg == 0.0
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.jumps_confirmed == 8
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.largest_jump_deg == 3.815
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.bound_lsj_nm[0] == -18.83
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.bound_lsj_nm[1] == 19.28
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.config == "unsealed"
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.governing_case.mode == "counter_rotate"
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.hysteresis_frictionless_largest_deg == 6.312
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu0.M_nm == 142.7
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu0.dead_band_deg == 0.0
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu0.hysteresis_deg == 3.788
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu0.mu_pivot == 0.1
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu0.mu_tube == 0.05
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu1.hysteresis_deg == 1.85
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu1.mu_pivot == 0.2
check: data/lead_column.json :: cases.no_springs.friction_fe.fe_mu1.mu_tube == 0.2
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.dead_band_deg == 0.0
check: data/spring_set.json :: buildable_today.springs_off.round2_basis.g2_dead_band_deg == 3.815
nocheck: 3.639 deg is the springs-off dead band of the run before the noise snap (not stored in any current json)

C8: The stock springs that fit improve the shape, but not to the reference. `spring_fit3.py` -> `data/spring_set.json` `fallback.best_buildable`: on round 2's basis `hang lean 60` gives 11.07 deg / 27.94 mm and the worst hold 14.63 deg (several stop-bound holds tie, so the hold named in the json depends on the machine and is not part of this claim) / 28.62 mm (`side lean 45`); in vivo `hang lean 60` gives 16.04 deg / 44.07 mm. At most 4 levels sit on a stop in any hold. The cable factor is 5.099; the lowest pivot load 610.1 N (no lift-off). Nod is 0.3876 deg governing and 0.1881 deg walking unsealed, but 1.736 deg walking sealed (fails 1.0). The G2 dead band is 0.07734 deg (fails the `1e-6` deg bar). The worst unloaded share error is 300 % on round 2's basis and 515.6 % in vivo, against 25 %.
check: data/spring_set.json :: fallback.best_buildable.hang_lean_60.redistribution_deg == 11.07
check: data/spring_set.json :: fallback.best_buildable.hang_lean_60.chest_shift_mm == 27.94
check: data/spring_set.json :: fallback.best_buildable.worst_redistribution_deg == 14.63
check: data/spring_set.json :: fallback.best_buildable.worst_chest_shift_mm == 28.62
check: data/spring_set.json :: fallback.best_buildable.worst_chest_hold == "side lean 45"
check: data/spring_set.json :: results.best_buildable.invivo_basis.hang_lean_60.redistribution_deg == 16.04
check: data/spring_set.json :: results.best_buildable.invivo_basis.hang_lean_60.chest_shift_mm == 44.07
check: data/spring_set.json :: fallback.best_buildable.holds_levels_on_stops_max == 4
check: data/spring_set.json :: fallback.best_buildable.cable_factor_min == 5.099
check: data/spring_set.json :: fallback.best_buildable.lowest_N_pivot_n == 610.1
check: data/spring_set.json :: fallback.best_buildable.lift_off == false
check: data/spring_set.json :: fallback.best_buildable.nod.gov_largest_deg == 0.3876
check: data/spring_set.json :: fallback.best_buildable.nod.walk_p95_unsealed_deg == 0.1881
check: data/spring_set.json :: fallback.best_buildable.nod.walk_p95_sealed_deg == 1.736
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/spring_set.json :: gates.G2.value == 0.07734
check: data/spring_set.json :: gates.G2.pass == false
check: data/spring_set.json :: gates.share_25pct.round2_basis.value_pct == 300
check: data/spring_set.json :: gates.share_25pct.invivo_basis.value_pct == 515.6
check: data/springs.json :: constants.share_gate_fraction.value == 0.25

C9: Two room limits stop a complete stock set: the canal is too narrow and the lumbar front stacks are too long. `spring_fit3.py` -> `data/spring_set.json` `levers_named`, `data/spring_fit3.json` `part2.sweep`: over the range the canal leaves 8.18 to 12.82 mm of diameter, against 13.5 mm for the smallest stock disc plus its gap, so no canal unit fits at any level. At the lumbar levels the front-face stacks are over the plate-to-plate span by 19.17 to 40.22 mm as opposed preloaded stacks (40.22 at L3/4) and by 2.94 to 17.43 mm as one stack in a push-pull cage.
check: data/spring_set.json :: levers_named[5].numbers.canal_room_d_mm[0] == 8.18
check: data/spring_set.json :: levers_named[5].numbers.canal_room_d_mm[1] == 12.82
check: data/spring_set.json :: levers_named[5].numbers.canal_need_d_mm == 13.5
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_opposed_mm[0] == 19.17
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_opposed_mm[1] == 40.22
check: data/spring_fit3.json :: part2.sweep["opposed|couple|1200"].levels["L3/4"].fe.front_face.len_over_mm == 40.22
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_push_pull_mm[0] == 2.94
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_push_pull_mm[1] == 17.43

C10: Balanced front and back units at every level (custom, not buildable) would come close to the reference, with no net axial force on the pivot. `spring_fit3.py` -> `data/spring_set.json` `hypothetical.couple_required_rates_1200`, `pivot_by_arrangement`: on round 2's basis `hang lean 60` gives 5.076 deg / 16.29 mm and the worst hold 5.16 deg / 16.54 mm (`side lean 60`), so it still misses 16 mm of chest shift; its cable factor is 2.84 (fails 4.0); nod passes (0.4996 deg governing, 0.963 deg walking sealed). The couple's net axial spring force is `2.274e-13` N (zero to rounding), where a front-only arrangement adds up to 1841 N and lifts a pivot off (lowest load -412.9 N) and a canal arrangement adds 2446 N (pivot load up to 4352 N). `buildable` is false: the back half of the couple sits in the canal, which is too narrow (C9).
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.hang_lean_60.redistribution_deg == 5.076
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.hang_lean_60.chest_shift_mm == 16.29
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.worst_redistribution_deg == 5.16
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.worst_chest_shift_mm == 16.54
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.worst_hold == "side lean 60"
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.cable_factor_min == 2.84
check: data/springs.json :: constants.cable_factor_min.value == 4.0
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.nod.pass == true
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.nod.gov_largest_deg == 0.4996
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.nod.walk_p95_sealed_deg == 0.963
check: data/spring_set.json :: pivot_by_arrangement.front.largest_spring_axial_n == 1841
check: data/spring_set.json :: pivot_by_arrangement.front.lowest_N_pivot_n == -412.9
check: data/spring_set.json :: pivot_by_arrangement.canal.largest_spring_axial_n == 2446
check: data/spring_set.json :: pivot_by_arrangement.canal.highest_N_pivot_n == 4352
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.buildable == false

C11: Seven levers could relax the fit; none is pulled. `spring_fit3.py` -> `data/spring_set.json` `levers_named`, each with what it buys and what it costs: a third column of outriggers for the lumbar forward-back units; custom-wound springs; zero-breakaway opposed pairs (share error 126 % with the stock preloads, 26 % with none, on round 2's basis); a smaller lumbar flexion range (spring energy scales with rate times range squared); a bell crank per unit that turns the stack across the column (front stacks now over by 19 to 40 mm opposed, 3 to 17 mm push-pull, C9; costs a crank, two pins and a bearing per unit and play at reversal); non-stock canal discs under 12.5 mm across; and accepting a breakaway with one stack in a push-pull cage (side pairs then fit at five levels and front units alone at two, at the cost of a breakaway step at zero). All seven are new from this round; they were added to `docs/levers.md` at the report step, with the junction range and twist housing levers.
check: len(data/spring_set.json :: levers_named) == 7
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_opposed_mm[0] == 19
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_opposed_mm[1] == 40
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_push_pull_mm[0] == 3
check: data/spring_set.json :: levers_named[4].numbers.lumbar_front_len_over_push_pull_mm[1] == 17
check: data/spring_set.json :: levers_named[6].source == "dg-007 spring_fit3; new"
nocheck: 126 % and 26 % are in the text of levers_named[2].buys; 12.5 mm is in levers_named[5].lever

C12: The springs must store several joules at each lumbar level, which is why their stacks are long. `spring_fit3.py` -> `data/spring_fit3.json` `part2.requirements.1200`: at `T_full` 1200 N the forward-back springs of a level store 0.6956 J over its flexion range at T9/10, rising to 2.612 J at L1/2, 4.062 J at L2/3, 5.524 J at L3/4, 6.513 J at L4/5 and 4.372 J at L5/S1; side bend needs 0.908 to 1.585 J at the lumbar levels. L4/5 needs 9.4 times T9/10's energy. A stock spring's energy is set by its volume at a given stress, so the lumbar stacks grow long for the diameters that fit (C9).
check: data/spring_set.json :: t_full_n == 1200
check: data/spring_fit3.json :: part2.requirements.1200["T9/10"].energy_flex_j == 0.6956
check: data/spring_fit3.json :: part2.requirements.1200["L1/2"].energy_flex_j == 2.612
check: data/spring_fit3.json :: part2.requirements.1200["L2/3"].energy_flex_j == 4.062
check: data/spring_fit3.json :: part2.requirements.1200["L3/4"].energy_flex_j == 5.524
check: data/spring_fit3.json :: part2.requirements.1200["L4/5"].energy_flex_j == 6.513
check: data/spring_fit3.json :: part2.requirements.1200["L5/S1"].energy_flex_j == 4.372
check: data/spring_fit3.json :: part2.requirements.1200["L5/S1"].energy_side_j == 0.908
check: data/spring_fit3.json :: part2.requirements.1200["L3/4"].energy_side_j == 1.585
check: data/spring_fit3.json :: part2.requirements.1200["L4/5"].energy_flex_j / data/spring_fit3.json :: part2.requirements.1200["T9/10"].energy_flex_j == 9.4

### Trade (round 2's levers and preload)

C13: No spring setting beats 5.4 deg / 16 mm on the literature basis while passing cables, pivot and nod; on round 2's basis some do. `springs.py` -> `data/springs.json` `verdict`, `trade_curve`: on the literature basis the stiffest A1 setting that passes cables, pivot and nod is `T_full` 1200 N, at 9.47 deg / 29.02 mm; 1600 N gives 8.44 deg / 24.58 mm but fails the cable gate. On round 2's basis A1 at 1600 N gives 4.42 deg / 13.36 mm and A1 with per-level levers at 1600 N 3.28 deg / 11.57 mm, both under the reference. Every setting on the literature basis fails the 25 % unloaded share gate. These are continuous rates that ignore fit (C21 to C25 show they do not fit). What the literature-basis verdict rests on: the forward holds' targets at the junction come from White and Panjabi's mostly in vitro compilation with an unsourced split, and the forward stop floor on that basis is itself 0.95 to 11.79 deg over the table's printed limits (C3), so "no setting beats 5.4 / 16 on the literature basis" is not shown for an in vivo junction basis, which the folder does not hold.
check: data/rom.json :: junction_fe_basis.bases.limit_low.stop_floor_forward_deg["forward 75 deg lean"] == 0.95
check: data/rom.json :: junction_fe_basis.bases.limit_high.stop_floor_forward_deg["forward 75 deg lean"] == 11.79
check: data/springs.json :: verdict.any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod.invivo == false
check: data/springs.json :: verdict.any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod.round2 == true
check: data/springs.json :: verdict.limits.invivo.A1.largest_t_full_passing_cable_pivot_nod == 1200
check: data/springs.json :: trade_curve[3].worst_redistribution_deg == 9.47
check: data/springs.json :: trade_curve[3].worst_chest_shift_mm == 29.02
check: data/springs.json :: trade_curve[4].t_full_n == 1600
check: data/springs.json :: trade_curve[4].worst_redistribution_deg == 8.44
check: data/springs.json :: trade_curve[4].worst_chest_shift_mm == 24.58
check: data/springs.json :: verdict.limits.invivo.A1.fails_there[3] == "G5_cables"
check: data/springs.json :: trade_curve[22].worst_redistribution_deg == 4.42
check: data/springs.json :: trade_curve[22].worst_chest_shift_mm == 13.36
check: data/springs.json :: trade_curve[28].worst_redistribution_deg == 3.28
check: data/springs.json :: trade_curve[28].worst_chest_shift_mm == 11.57
check: data/springs.json :: constants.share_gate_fraction.value == 0.25
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16
check: data/springs.json :: trade_curve[3].t_full_n == 1200

C14: The best A1 setting on the literature basis passes the hard gates but misses the share gate by a wide margin. `springs.py` -> `data/springs.json` `recommended` (`A1|invivo|1200`): it passes the hard gates (cables, pivot, nod, zero dead band) but its unloaded share error is 0.5511 at T11/12 (gate 0.25), and its worst case is 9.47 deg / 29.02 mm against the reference column's 11.41 / 34.03 on the same basis. The share error is worst in forward bend at T11/12 (the side-bend errors, on in vivo shares, are at most 0.0159), a junction level whose share target is White and Panjabi's compilation value split by an unsourced rule (C3), so the size of the miss rests on that part of the basis. Its cable factor is 4.06 against the 4.0 bar, a margin of 1.6 %. Nod at the governing load 0.44 deg (bar 3.0), walking 0.72 unsealed and 0.93 sealed (bar 1.0). `promising_here` is false.
check: data/springs.json :: recommended.label == "A1|invivo|1200"
check: data/springs.json :: recommended.passes_hard_gates == true
check: data/springs.json :: recommended.summary.unloaded_share_worst == 0.5511
check: data/springs.json :: recommended.summary.unloaded_share_worst_at[1] == "flex"
check: data/springs.json :: recommended.summary.unloaded_share_by_pose["lb 0.75"] == 0.0159
check: data/springs.json :: recommended.summary.worst_redistribution_deg == 9.47
check: data/springs.json :: recommended.summary.worst_chest_shift_mm == 29.02
check: data/springs.json :: reference.invivo_basis.worst_redistribution_deg == 11.41
check: data/springs.json :: reference.invivo_basis.worst_chest_shift_mm == 34.03
check: data/springs.json :: recommended.summary.cable_factor_min == 4.06
check: data/springs.json :: constants.cable_factor_min.value == 4.0
check: data/springs.json :: recommended.summary.cable_factor_min / 4.0 - 1 == 0.016
check: data/springs.json :: recommended.summary.nod_gov_deg == 0.44
check: data/springs.json :: constants.nod_governing_max_deg.value == 3.0
check: data/springs.json :: recommended.summary.nod_walk_unsealed_deg == 0.72
check: data/springs.json :: recommended.summary.nod_walk_sealed_deg == 0.93
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/springs.json :: trade_curve[3].beats_and_passes_cable_pivot_nod == false
check: data/springs.json :: constants.share_gate_fraction.value == 0.25

C15: On round 2's levers and preload the A1 springs at 1200 N add little standing squeeze but raise the peak pivot pressure. `springs.py` -> `data/springs.json` `recommended.summary`: the largest standing pivot load is 2848 N against the tendon squeeze of 2782 N; the springs add between -87.8 N (T9/10) and +65.6 N (L5/S1) per level. Standing pivot pressure 9.80 MPa (round 2's column 9.64), peak 19.08 MPa (round 2's 13.97), lowest pivot load 1158 N (no lift-off). These use round 2's levers, preload and sphere radius; C44 and C46 move them, and C59 to C63 evaluate the column as detailed.
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
check: data/springs.json :: recommended.summary.standing_tendon_squeeze_n == 2782
check: data/springs.json :: recommended.summary.standing_added_by_springs_n[0] == -87.8
check: data/springs.json :: recommended.summary.standing_added_by_springs_n[8] == 65.6
check: data/springs.json :: recommended.summary.pressure_standing_mpa == 9.80
check: data/springs.json :: reference.invivo_basis.pressure_standing_mpa == 9.64
check: data/springs.json :: recommended.summary.pressure_peak_mpa == 19.08
check: data/springs.json :: reference.invivo_basis.pressure_peak_mpa == 13.97
check: data/springs.json :: recommended.summary.lowest_N_pivot_n == 1158
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C16: The A1 springs keep zero dead band but do not make G2 pass as written. `springs.py` -> `data/springs.json` `recommended.summary`: dead band 0.0 deg; a bend tendon still goes slack at 59.2 N m forward-back (one direction) and 22.3 to 22.9 N m sideways, below round 2's reversal bound. Stiffness while one tendon is slack is 32.2 N m/deg against 65.4 taut. G2 here is the zero-dead-band reading, not the as-written reading.
check: data/springs.json :: recommended.summary.g2_dead_band_deg == 0.0
check: data/springs.json :: recommended.summary.g2_first_slack_fe_nm.minus == 59.2
check: data/springs.json :: recommended.summary.g2_first_slack_lat_nm.plus == 22.3
check: data/springs.json :: recommended.summary.g2_first_slack_lat_nm.minus == 22.9
check: data/springs.json :: recommended.summary.g2_least_stiffness_while_slack_nm_per_deg == 32.2
check: data/springs.json :: recommended.summary.g2_least_taut_stiffness_nm_per_deg == 65.4

C17: The transverse (side) units couple into forward bend, and at two levels they cannot sit where the side-bend target needs them. `springs.py` -> `data/springs.json` `A1.coupling.invivo`: at T9/10 the side units sit 30.5 mm from the pivot front-to-back where at most 29.5 mm keeps their forward-bend share on target (1.07 x over); at T11/12 they sit at 27.25 mm against at most 16.73 mm (2.65 x over). Putting the side units on the pivot line (`A1ap0`) removes the coupling but fails nod at every `T_full` on the in-vivo basis (largest passing setting: none).
check: data/springs.json :: A1.coupling.invivo[0].ap_mm == 30.5
check: data/springs.json :: A1.coupling.invivo[0].ap_max_mm == 29.5
check: data/springs.json :: A1.coupling.invivo[0].side_pair_over_forward_target == 1.07
check: data/springs.json :: A1.coupling.invivo[2].ap_mm == 27.25
check: data/springs.json :: A1.coupling.invivo[2].ap_max_mm == 16.73
check: data/springs.json :: A1.coupling.invivo[2].side_pair_over_forward_target == 2.65
check: data/springs.json :: verdict.limits.invivo.A1ap0.largest_t_full_passing_cable_pivot_nod == null
check: data/springs.json :: verdict.limits.invivo.A1ap0.fails_there[3] == "nod"

C18: Spring preload trades share accuracy for walking stiffness, and full preload locks the column. `springs.py` -> `data/springs.json` `A1.preload_effect`, `A1.preload`: with no preload the share error at small bend is 0.5513; at 50 % preload 0.646; at 100 % preload T9/10 is held by the preload and the share error is 1.0. At 10 % preload the breakaway moment per level is 0.85 to 1.10 N m. At 100 % preload the cable factor drops to 3.47, under the 4.0 bar.
check: data/springs.json :: A1.preload_effect["0"].share_error_at_0_05 == 0.5513
check: data/springs.json :: A1.preload_effect["50"].share_error_at_0_05 == 0.646
check: data/springs.json :: A1.preload_effect["100"].levels_held_at_0_05[0] == "T9/10"
check: data/springs.json :: A1.preload_effect["100"].share_error_at_0_05 == 1.0
check: data/springs.json :: A1.preload_effect["10"].breakaway_fe_nm[3] == 0.85
check: data/springs.json :: A1.preload_effect["10"].breakaway_fe_nm[8] == 1.10
check: data/springs.json :: A1.preload["preload|invivo|1200|100"].cable_factor_min == 3.47
check: data/springs.json :: constants.cable_factor_min.value == 4.0
nocheck: 10, 50 and 100 % are the preload_effect keys (spring preload as a share of the spring's end force)

C19: The results are not sensitive to the spring rates at the stock tolerance. `springs.py` -> `data/springs.json` `sensitivity`: the largest change of worst redistribution is 0.59 deg and of share error 0.08 over the rate and position perturbations tried.
check: data/springs.json :: sensitivity.largest_redistribution_change_deg == 0.59
check: data/springs.json :: sensitivity.largest_share_change == 0.08

C20: Matching A1 to stock rates changes almost nothing, but the stock match ignores fit. `springs.py` -> `data/springs.json` `stock`: 18 stock units replace the ideal rates with a largest rate error of 5.0 % and no unmatched unit; the column then scores 9.46 deg / 29.10 mm and share error 0.5505. Every catalogue row is `fetch-summary`, and this match did not check whether the unit fits in the room (C21 to C25 do).
check: len(data/springs.json :: stock.selection) == 18
check: data/springs.json :: stock.largest_rate_error == 0.050
check: data/springs.json :: stock.unmatched_units == 0
check: data/springs.json :: stock.summary.worst_redistribution_deg == 9.46
check: data/springs.json :: stock.summary.worst_chest_shift_mm == 29.10
check: data/springs.json :: stock.summary.unloaded_share_worst == 0.5505

### Placement and room

C21: The springs do not fit on the midline between the spinous processes. `spring_room.py` -> `data/spring_room.json` `levels[].sites.midline.d_max_for_len["20"]`: for a 20 mm long unit the largest diameter that fits on the midline is 1.46 mm at T9/10, 2.90 mm at T10/11, 0.24 mm at T11/12, 1.16 mm at T12/L1, 0.0 mm at L1/2 to L4/5 and 3.39 mm at L5/S1. The ticket's placement (one unit between neighbouring spinous processes) has no room at any level for any stock spring.
check: data/spring_room.json :: levels[0].sites.midline.d_max_for_len["20"] == 1.46
check: data/spring_room.json :: levels[1].sites.midline.d_max_for_len["20"] == 2.90
check: data/spring_room.json :: levels[2].sites.midline.d_max_for_len["20"] == 0.24
check: data/spring_room.json :: levels[3].sites.midline.d_max_for_len["20"] == 1.16
check: data/spring_room.json :: levels[4].sites.midline.d_max_for_len["20"] == 0.0
check: data/spring_room.json :: levels[7].sites.midline.d_max_for_len["20"] == 0.0
check: data/spring_room.json :: levels[8].sites.midline.d_max_for_len["20"] == 3.39
nocheck: 20 mm is the unit length named in the key d_max_for_len["20"]

C22: Behind the column, every posterior site together still fails at 1200 N. `spring_room.py` -> `data/spring_room.json` `summary_by_t_full["1200"]`, `gates`, `join`: forward-back units fit only at T9/10, T10/11 and T11/12 and side units at six levels (T10/11, T12/L1 to L4/5). The forward-back shortfall at the lower levels is 4.78 mm at T12/L1, 7.85 mm at L1/2, 6.88 mm at L2/3, 8.38 mm at L3/4. No `T_full` fits every level (`largest_t_full_all_levels_fit` null). G4 fit fails. G5 spring life at `10^7` cycles is not shown, because no maker life rating was read.
check: data/spring_room.json :: summary_by_t_full["1200"].levels_fe_fit[2] == "T11/12"
check: len(data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit) == 6
check: data/spring_room.json :: join[42].shortfall_mm == 4.78
check: data/spring_room.json :: join[54].shortfall_mm == 7.85
check: data/spring_room.json :: join[66].shortfall_mm == 6.88
check: data/spring_room.json :: join[78].shortfall_mm == 8.38
check: data/spring_room.json :: largest_t_full_all_levels_fit == null
check: data/spring_room.json :: gates.G4_fit_at_1200 == false
check: data/spring_room.json :: gates.G5_life_at_1e7_shown == false
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C23: Moving the back tendons out of the gutter does not make room. `spring_fit2.py` -> `data/spring_fit2.json` `gutter_tendon_study`: the gain at T10/11 is 0.27 mm, and no forward-back unit fits at 1200 N at any level with the back tendons moved. At L3/4 the gutter has 13.22 mm of room for a unit that needs more.
check: data/spring_fit2.json :: gutter_tendon_study.room["T10/11"].gain_mm == 0.27
check: data/spring_fit2.json :: gutter_tendon_study.fe_fits_at_1200_with_back_tendons_moved["T9/10"] == false
check: data/spring_fit2.json :: gutter_tendon_study.fe_fits_at_1200_with_back_tendons_moved["L3/4"] == false
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].misses.fe.gutter.largest_room_d_mm == 13.22
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C24: Front outriggers and a side site fit 12 of the 18 level-axes at 1200 N; the four lowest levels stay open. `spring_fit2.py` -> `data/spring_fit2.json` `sweep["plus_32_40|best_fit|1200"]`, `verdict`: forward-back units fit in front at T9/10 to L1/2 and side units at the side site at T9/10 to L3/4; L2/3 and L3/4 have no forward-back unit and L4/5 and L5/S1 have neither. At L3/4 the best front unit is 46.0 mm too long. At 1600 N five levels miss. The script's verdict is `fallback`; spring_fit3 adds a disc pair for side bend at L4/5 (C5).
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].fits_every_level == false
check: len(data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels_not_fitting) == 4
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L1/2"].fe.site == "front"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].lb.site == "side0"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L4/5"].lb == null
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L3/4"].misses.fe.front.len_over_mm == 46.0
check: len(data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].levels_not_fitting) == 5
check: data/spring_fit2.json :: verdict == "fallback"
check: 9 + 9 - 4 - 2 == 12
nocheck: 18 level-axes are 9 levels x 2 axes; 12 is counted from the per-level fe and lb entries of the sweep
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].t_full_n == 1600

C25: The partial front set beats the reference on round 2's basis but not on the in-vivo basis, and it lifts the pivot off. `spring_fit2.py` -> `data/spring_fit2.json` `evaluations["plus_32_40|best_fit|1200|no_breakaway"]`: round 2's basis 4.19 deg / 12.42 mm with a share error of 25.93 % (gate 25 %); in-vivo basis 11.32 deg / 32.65 mm and 69.3 %. The lowest pivot load is -934 N: the dome lifts out of the cup in some hold, which the G5 pivot check forbids. With the selected stock parts and their breakaway friction (`as_selected`) the result is worse: 6.60 / 19.84 on round 2's basis and 12.78 / 37.33 in vivo. At 1600 N: 3.00 deg / 9.13 mm on round 2's basis, 10.03 / 29.33 in vivo, cable factor 4.01, lowest pivot load -1591 N. These units at zero breakaway are not buildable in the room; with the stock preloads and the moved levers they give C8's result.
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.worst_redistribution_deg == 4.19
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.worst_chest_shift_mm == 12.42
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].round2.unloaded_share_error_pct_worst == 25.93
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.worst_redistribution_deg == 11.32
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.worst_chest_shift_mm == 32.65
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.unloaded_share_error_pct_worst == 69.3
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.lowest_N_pivot_n == -934
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].round2.worst_redistribution_deg == 6.60
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].round2.worst_chest_shift_mm == 19.84
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].invivo.worst_redistribution_deg == 12.78
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|as_selected"].invivo.worst_chest_shift_mm == 37.33
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].round2.worst_redistribution_deg == 3.00
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].round2.worst_chest_shift_mm == 9.13
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.worst_redistribution_deg == 10.03
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.worst_chest_shift_mm == 29.33
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.cable_factor_min == 4.01
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1600|no_breakaway"].invivo.pivot.lowest_N_pivot_n == -1591
nocheck: the 25 % share gate is the ticket's Promising rule (springs.json constants.share_gate_fraction 0.25)
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1600"].t_full_n == 1600

C26: With the front units the standing pivot pressure passes POM-C on no basis that counts the springs. `spring_fit2.py` -> `data/spring_fit2.json` `evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot`: the largest standing pivot pressure is 11.62 MPa and the peak 18.46 MPa. POM-C on the ISO 604 route (11.18 MPa) gives a standing ratio of 1.039 (fails). Ertalyte TX (ratio 0.771) and bearing PEEK (0.520) pass on pressure but the check still fails them, because the pivot lifts off (C25).
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_standing_mpa == 11.62
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_peak_mpa == 18.46
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pom_c (ISO 604 x K_POM)"].long_term_allow_mpa == 11.18
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pom_c (ISO 604 x K_POM)"].ratio_standing == 1.039
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pet_p_tx (Ertalyte TX)"].ratio_standing == 0.771
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["pet_p_tx (Ertalyte TX)"].pass == false
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["peek_bearing (Ketron HPV)"].ratio_standing == 0.520
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.materials["peek_bearing (Ketron HPV)"].pass == false
nocheck: ISO 604 is a standard's name, not a result

C27: Units placed side by side collide, and the cage room is tight. `spring_fit2.py` -> `data/spring_fit2.json` `g4_between_units`, `harmonia`, `harmonia_claim_l`, `rods`: the side units at L2/3 and L3/4 overlap by 2.04 mm (fails). The springs claim 0.31 L in the thorax and 0.087 L in the abdomen; Harmonia's thorax is already 54.2 to 103.1 % filled (14.39 L usable), so the thorax claim may not fit on the fullest body plan. A rod-spring alternative at L3/4 needs 73 pultruded CFRP rods (903.9 square mm of bundle) and is not a candidate.
check: data/spring_fit2.json :: g4_between_units.least_clearance_mm == -2.04
check: data/spring_fit2.json :: g4_between_units.pass == false
check: data/spring_fit2.json :: harmonia_claim_l.thorax == 0.31
check: data/spring_fit2.json :: harmonia_claim_l.abdomen == 0.087
check: data/spring_fit2.json :: harmonia.thorax.fill_pct_least == 54.2
check: data/spring_fit2.json :: harmonia.thorax.fill_pct_most == 103.1
check: data/spring_fit2.json :: harmonia.thorax.usable_l == 14.39
check: data/spring_fit2.json :: rods.cfrp_pultruded[6].rods == 73
check: data/spring_fit2.json :: rods.cfrp_pultruded[6].bundle_area_mm2 == 903.9

C28: The two room studies disagree about which side-bend levels fit; spring_fit2's search rules. `spring_room.py` -> `data/spring_room.json` `summary_by_t_full["1200"].levels_lb_fit` lists L4/5 as fitting and T9/10 as not; `spring_fit2.py` -> `data/spring_fit2.json` `sweep["plus_32_40|best_fit|1200"].levels` has no side unit at L4/5 and a side unit at T9/10 (site `side0`, which `spring_room.py` did not search). `spring_set.json` `room_sources_note` states which supersedes: spring_fit2 (and spring_fit3's disc units), because it searched the sites the units use, about the moved pivots, against tendon tubes, bone over the full-range poses and the real stack length, where spring_room put a cylinder of no length at posterior sites about round 2's pivot against bone and skin only. A spring_room "fit" at L4/5 is not a unit that fits; spring_room was not rerun.
check: data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit[5] == "L4/5"
check: data/spring_room.json :: summary_by_t_full["1200"].levels_lb_fit[0] == "T10/11"
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["L4/5"].lb == null
check: data/spring_fit2.json :: sweep["plus_32_40|best_fit|1200"].levels["T9/10"].lb.site == "side0"
nocheck: which study supersedes is the text of spring_set.json room_sources_note (also in spring_fit3.json)

### Alternatives (A2 leaf, A3 lever profile and progressive)

C29: A2, a bending leaf, is not shown to work, and its rejection on strain rests on recalled limits. `springs.py` -> `data/springs.json` `A2`: one glass leaf at 1200 N strains to 1.7 % over the full range against an unsourced (recalled) 1.5 % static limit (fails); four steel leaves strain 0.62 % against 0.60 %, also unsourced (fails by a margin smaller than any source would settle). Both strain rejections are on recalled limits, not on a maker's figure. The 6 leaf variants that pass strain all fail the cables: the best cable factor among them is 0.3991 against 4.0 (two glass leaves: 1.35 % strain, cable factor 0.21, full-side tension on the right tendon 35025 N). The 8 "junction" variants have a 0 mm leaf (at T9/10 to T12/L1 the side pair already gives the whole forward-back target), so they are A1 itself and are listed as not evaluated (`A2.not_evaluated_empty_leaf`). Every leaf was sized to carry its level's full share; no leaf sized between the full share and none (a leaf beside A1 springs) was tried, so the cable failures say nothing about a smaller leaf.
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_strain_full_range_max == 0.017
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_static_limit == 0.015
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|1|alone"].leaf_strain_pass == false
check: data/springs.json :: A2.variants["leaf|invivo|1200|steel|4|alone"].leaf_strain_full_range_max == 0.0062
check: data/springs.json :: A2.variants["leaf|invivo|1200|steel|4|alone"].leaf_static_limit == 0.0060
check: len(data/springs.json :: A2.strain_passing_leaves.labels) == 6
check: data/springs.json :: A2.strain_passing_leaves.cables_pass == false
check: data/springs.json :: A2.strain_passing_leaves.cable_factor_min_largest == 0.3991
check: data/springs.json :: A2.strain_passing_leaves.cable_factor_gate == 4.0
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].leaf_strain_full_range_max == 0.0135
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].cable_factor_min == 0.21
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|alone"].full_side_tension_n.right == 35025
check: len(data/springs.json :: A2.not_evaluated_empty_leaf.labels) == 8
check: data/springs.json :: A2.variants["leaf|invivo|1200|gfrp|2|junction"].leaf_stack_t_mm_max == 0
check: data/springs.json :: recommended.label == "A1|invivo|1200"
nocheck: 1200 N is the T_full setting named in the keys

C30: A3, a progressive (knee) spring, improves shape but breaks the cables and the pivot. `springs.py` -> `data/springs.json` `A3.progressive["knee|invivo|1200|0.5|5"]`: 7.12 deg / 15.77 mm in vivo, under 16 mm of chest shift, but the cable factor is 1.20 (bar 4.0), the peak front tension 12460 N and the peak pivot load 19430 N. With levers added (`A3.combinations`) 7.34 deg, peak pivot pressure 83.8 MPa and a lowest pivot load of -1849 N (lift-off). Per-level lever profiles gain -0.20 deg in vivo and 1.49 deg on round 2's basis (`A3.lever_gain`).
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].worst_redistribution_deg == 7.12
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].worst_chest_shift_mm == 15.77
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].cable_factor_min == 1.20
check: data/springs.json :: constants.cable_factor_min.value == 4.0
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].peak_tension_n.front == 12460
check: data/springs.json :: A3.progressive["knee|invivo|1200|0.5|5"].peak_N_pivot_n == 19430
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].worst_redistribution_deg == 7.34
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].pressure_peak_mpa == 83.8
check: data/springs.json :: A3.combinations["combo|invivo|1200|levers + knee 0.5 x5"].lowest_N_pivot_n == -1849
check: data/springs.json :: A3.lever_gain["invivo|1200"].redistribution_gain_deg == -0.20
check: data/springs.json :: A3.lever_gain["round2|1200"].redistribution_gain_deg == 1.49
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16

## B. Twist joint

C31: The twist axis at T8/9 is derived from the bone, but the derivation methods spread widely. `twist_design.py` -> `data/twist_design.json` `axis`: the fitted circle centre at T8/9 sits 2.98 mm forward and 2.05 mm left of the reference, the methods disagree by 17.2 mm, and the axis leans 11.8 deg from vertical. The spread is 11.7 mm at T7/8 and 15.0 mm at T9/10. The body is 14.35 mm half-deep at T8/9, so the method spread is larger than the half-depth. The literature gives the axis only qualitatively (Xia 2010 is not in Joe's folder).
check: data/twist_design.json :: axis["T8/9"].fit.circle_centre_ap_ml_mm[0] == 2.98
check: data/twist_design.json :: axis["T8/9"].fit.circle_centre_ap_ml_mm[1] == -2.05
check: data/twist_design.json :: axis["T8/9"].fit.methods_distance_mm == 17.2
check: data/twist_design.json :: axis["T8/9"].angle_to_vertical_deg == 11.8
check: data/twist_design.json :: axis["T7/8"].fit.methods_distance_mm == 11.7
check: data/twist_design.json :: axis["T9/10"].fit.methods_distance_mm == 15.0
check: data/twist_design.json :: axis_statement.levels["T8/9"].body_half_depth_mm == 14.35
nocheck: Xia 2010 is a citation (inputs/literature/index.md)

C32: The joint is built for 30.9 deg each way, with the stop at 32.9 deg. `twist_design.py` -> `data/twist_design.json` `range`: the design range is the high end of the primary T1-S1 twist range (28.9 to 30.9 deg, C64), because the levels below are locked and the joint carries all of T1-S1 [design]. If the column below twisted passively the joint would need 15.8 to 17.8 deg. Walking humans twist the thorax against the pelvis 7.2 to 7.65 deg each way (`fetch-summary`). Round 2 and the ticket used 33 deg, which is unsourced and 6.8 to 14.2 % over the primary figure.
check: data/twist_design.json :: range.design_range_each_way_deg == 30.9
check: data/twist_design.json :: range.stop_deg == 32.9
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[0] == 28.9
check: data/twist_design.json :: range.joint_if_column_twists_passively_deg[0] == 15.8
check: data/twist_design.json :: range.joint_if_column_twists_passively_deg[1] == 17.8
check: data/twist_design.json :: range.walking_human_each_way_deg[0] == 7.2
check: data/twist_design.json :: range.walking_human_each_way_deg[1] == 7.65
check: data/twist_design.json :: range.walking_human_tag == "fetch-summary"
check: data/rom.json :: ar_t1_s1.round2_figure_deg == 33
check: data/rom.json :: ar_t1_s1.round2_figure_pct_over_primary[0] == 6.8
check: data/rom.json :: ar_t1_s1.round2_figure_pct_over_primary[1] == 14.2

C33: The twist about the joint axis is 1.72 times the ticket's 17 N m on the same (unfactored) basis; the package sizes the drive on 1.5 times that [design]. `twist_design.py` -> `data/twist_design.json` `levels["T8/9"]`, `twist_fit.py` -> `data/twist_choice.json` `recommended.drive`: about the joint axis at T8/9 the unfactored twist is 29.3 N m, 1.72 times the ticket's 17 N m. The ticket's 17 N m is the unfactored twist about the trunk axis at T12/L1, which the package reproduces (17.2 N m in `twist_design.json`, 17.03 N m in `twist_choice.json`); about the joint axis at T12/L1 it is 34.3 N m. The ticket puts its 1.5 factor on bends only; this package also applies it to the twist for the drive, bearing, shaft and stop sizing [design] (`factor_applied` 1.5), giving 44.0 N m. An earlier "2.59 times" compared that factored 44.0 with the unfactored 17. The bend at T8/9 is 60.6 N m unfactored and 90.8 N m factored. The loads match the sim's tj rows over 216 static cases to 0.0005 N m. P1's early estimate of the factored bend, 178.6 N m, was about twice the final figure.
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.twist_nm == 29.3
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.twist_nm / 17 == 1.72
check: data/twist_choice.json :: recommended.drive.unfactored_torque_nm == 29.3
check: data/twist_design.json :: loads_detail["T12/L1"].loads.unfactored.twist_about_trunk_axis_nm == -17.2
check: data/twist_choice.json :: recommended.drive.ticket_tj_ax_unfactored_nm == 17.03
check: data/twist_design.json :: loads_detail["T12/L1"].loads.unfactored.twist_nm == 34.3
check: data/twist_choice.json :: recommended.drive.factor_applied == 1.5
check: data/twist_choice.json :: recommended.drive.factored_torque_nm == 44.0
check: data/twist_design.json :: levels["T8/9"].loads.twist_nm == 44.0
check: data/twist_design.json :: levels["T8/9"].loads.twist_nm / 17 == 2.59
check: data/twist_design.json :: levels["T8/9"].loads_unfactored.bend_resultant_nm == 60.6
check: data/twist_design.json :: levels["T8/9"].loads.bend_resultant_nm == 90.8
check: data/twist_design.json :: cross_check_tj.static_cases == 216
check: data/twist_design.json :: cross_check_tj.static_max_abs_diff_nm == 0.0005
check: data/p1_explore.json :: twist_loads[1].bend_x1_5_nm == 178.6
check: data/p1_explore.json :: twist_loads[1].ax_nm == 17.0
nocheck: the ticket's figures (17 N m twist, the 1.5 factor on bends) are in the ticket's B section, line "Loads at the joint level"

C34: Two `6805-2RS` deep-groove bearings 45 mm apart carry the joint, on fetch-summary ratings. `twist_design.py` -> `data/twist_design.json` `loads_detail["T8/9"]`, `twist_fit.py` -> `data/twist_choice.json` `recommended`: 45 mm is the least spacing that passes, 60 mm the least for a static safety factor of 2. At 45 mm the factored peak radial load is 1973 N, the static factor 1.60 against a 1.5 bar, the life ratio 15.8, friction 0.068 N m. The C0 rating (3.15 kN) is `fetch-summary` from NSK product pages; no maker PDF was read.
check: data/twist_design.json :: loads_detail["T8/9"].sizing["6805"].smallest_passing_spacing_mm == 45
check: data/twist_design.json :: loads_detail["T8/9"].sizing["6805"].smallest_spacing_s0_2_mm == 60
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].housing.peak_radial_factored_n == 1973
check: data/twist_choice.json :: level_table[0].s0 == 1.60
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].life.life_ratio == 15.8
check: data/twist_design.json :: loads_detail["T8/9"].options["B1-6805x2-s45"].friction_torque_nm == 0.068
check: data/bearing_catalogue.json :: deep_groove[2].C0_r_kn == 3.15
check: data/bearing_catalogue.json :: deep_groove[2].tag == "fetch-summary"
check: data/twist_choice.json :: recommended.bearings[0].tag == "fetch-summary"
nocheck: the 1.5 static factor bar is twist_choice.json gates.G5.criterion text ("s0 >= 1.5 on x1.5 loads")

C35: A thin-section ring is the runner-up, on an unsourced rating rule. `twist_fit.py` -> `data/twist_choice.json` `thin_ring`, `twist_design.py` -> `data/twist_design.json`: the `CSXA020` ring gives a static factor of 4.39 and `CSXA025` 6.23, but the moment rating is not published in what was read (`bearing_catalogue.json` `thin_section[].moment_rating` null) and the factor uses an unsourced composite rule. It departs 24.25 mm from the bone against the 6805 pair's 10.5 mm.
check: data/twist_design.json :: loads_detail["T8/9"].options["B2-CSXA020"].s0 == 4.39
check: data/twist_design.json :: loads_detail["T8/9"].options["B2-CSXA025"].s0 == 6.23
check: data/bearing_catalogue.json :: thin_section[0].moment_rating == null
check: data/twist_choice.json :: thin_ring.departure_from_bone_mm == 24.25
check: data/twist_choice.json :: level_table[0].departure_from_bone_mm == 10.5
nocheck: 6805 is a bearing designation

C36: T8/9 is the chosen level; T9/10 fails this package's rib rule and its reading of the Frozen wording. `twist_fit.py` -> `data/twist_choice.json` `level_table`: T8/9 ranks first (4 ribs crossing, 41.6 cubic mm of spinous cut, rib gate 1.94 mm); T7/8 second (6 ribs, 107 cubic mm of spinous cut); T9/10 third with a rib gap of 0.23 mm against the 1 mm rule. The 1 mm rib rule is [design], and reading "one joint inside the rigid block, above the bend-tendon anchors" as excluding T9/10 (the first moving level) is this package's reading; the ticket named T9/10 as a candidate, and it was scored on the same metrics. A joint at T9/10 would also take 6 deg of forward-back bend and 1.6 deg of side bend out of the moving column (`twist_design.json` `t9_10_consequence`).
check: data/twist_choice.json :: level_table[0].level == "T8/9"
check: data/twist_choice.json :: level_table[0].n_ribs_crossing == 4
check: data/twist_choice.json :: level_table[0].spinous_cut_mm3 == 41.6
check: data/twist_choice.json :: level_table[0].rib_gate_mm == 1.94
check: data/twist_choice.json :: level_table[1].n_ribs_crossing == 6
check: data/twist_choice.json :: level_table[1].spinous_cut_mm3 == 107
check: data/twist_choice.json :: level_table[2].rib_gate_mm == 0.23
check: data/twist_choice.json :: level_table[2].fit_gates_pass == false
check: data/twist_choice.json :: level_table[2].frozen_ok == false
check: data/twist_design.json :: t9_10_consequence.fe_total_lost_deg == 6
check: data/twist_design.json :: t9_10_consequence.lb_each_way_lost_deg == 1.6
nocheck: the 1 mm rib clearance rule is twist_choice.json gates.G4_with_block_reshaped.criterion text

C37: The T8/9 shaft leaves the vertebral bodies after 7 of its 77 mm, and the housing enters the canal. `twist_fit.py` -> `data/twist_choice.json` `level_table[0]`, `recommended.housing`: 7.0 mm of the shaft is inside bone and 70.0 mm outside, breaking out at the back. The parts depart 10.5 mm from the bone outline, and the sleeve outline reaches 12.25 mm into the spinal canal's space. So G4 as the ticket writes it ("inside the fitted vertebra outlines on the real outline (not diameters), the body, and under the skin over the spinous row") fails on all three. What passes is the reading with the block reshaped: not visible, skin clearance 37.0 mm, 18.7 mm under the back envelope (C73).
check: data/twist_choice.json :: level_table[0].shaft_inside_body_mm == 7.0
check: data/twist_choice.json :: level_table[0].shaft_length_total_mm == 77
check: data/twist_choice.json :: level_table[0].shaft_outside_body_mm == 70.0
check: data/twist_choice.json :: level_table[0].shaft_breaks_out_sector == "back"
check: data/twist_choice.json :: level_table[0].departure_from_bone_mm == 10.5
check: data/twist_choice.json :: recommended.housing.outline_per_part.sleeve.canal_intrusion_mm == 12.25
check: data/twist_choice.json :: gates.G4_as_written.pass == false
check: data/twist_choice.json :: gates.G4.pass == false
check: data/twist_choice.json :: gates.G4_with_block_reshaped.pass == true
check: data/twist_choice.json :: level_table[0].skin_clearance_mm == 37.0
check: data/twist_choice.json :: level_table[0].under_back_envelope_mm == 18.7

C38: Ribs 9 and 10 have to be re-rooted and cut. `twist_fit.py` -> `data/twist_choice.json` `recommended.ribs`, `recommended.costal_margin`, `level_table[0]`: ribs L9, L10, R9 and R10 cross the joint and ride with the upper piece; their heads are released from the lower vertebrae by cutting 4698 cubic mm in all (1141, 1079, 1210 and 1268 cubic mm; about plus or minus 30 % from the voxel size). The housing runs up to 4.35 mm into the fitted rib heads above (R7). If the ribs flexed with the lower piece instead, the rib 9 front would move 54.2 mm, which the costal margin would tear.
check: data/twist_choice.json :: level_table[0].rib_cut_mm3 == 4698
check: data/twist_choice.json :: recommended.ribs[1].number == 1141
check: data/twist_choice.json :: recommended.ribs[2].number == 1079
check: data/twist_choice.json :: recommended.ribs[7].number == 1210
check: data/twist_choice.json :: recommended.ribs[8].number == 1268
check: data/twist_choice.json :: level_table[0].reroot_max_mm == 4.35
check: data/twist_choice.json :: recommended.costal_margin.L.rib9_front_moves_full_mm == 54.2
nocheck: the plus or minus 30 % is the text of twist_choice.json open[6] (voxel resolution of the rib cut)
nocheck: 9 and 10 are rib numbers

C39: The housing is hidden; the step is not. `twist_fit.py` -> `data/twist_choice.json` `recommended`, `level_table[0]`: at the chosen axis the upper spinous tip moves sideways 26.82 mm at full twist and 9.0 mm at 10 deg; in vivo the jog at that level is about 2.27 mm (`twist_design_tables.md`). The spinous processes first touch at +24 and -28 deg, inside the 30.9 deg range, so 41.6 cubic mm is cut. `twist-fit/README.md` now says both: the housing stays under the spinous envelope and away from the skin, and the spinous row's step shows under the skin at full twist. `twist_design.json` gives 26.68 mm about its own axis point (the facet-arc centre on the disc rather than twist_fit's midline point 3 mm ahead); its tables now cite the choice's 26.82 as the figure of record.
check: data/twist_choice.json :: recommended.jog_mm_at_full == 26.82
check: data/twist_choice.json :: level_table[0].jog_10deg_mm == 9.0
check: data/twist_choice.json :: level_table[0].spinous_first_contact_deg.positive == 24
check: data/twist_choice.json :: level_table[0].spinous_first_contact_deg.negative == -28
check: data/twist_design.json :: range.design_range_each_way_deg == 30.9
check: data/twist_choice.json :: level_table[0].spinous_cut_mm3 == 41.6
check: data/twist_design.json :: levels["T8/9"].logistics.jog_mm.full == 26.68
nocheck: the in vivo jog of 2.27 mm at T8/9 is in twist_design_tables.md "Visible jog, ribs"; the 3 mm offset of twist_fit's axis point is in the same table's note (point `ap+3.0`)
nocheck: 10 deg is the twist angle named in the key jog_10deg_mm

C40: The column below is kept from twisting by facets with UHMW pads; the dome key fails. `twist_fit.py` -> `data/twist_choice.json` `recommended.anti_twist_below.totals`: the facets leave 1.61 deg of twist play each way and up to 16.4 N m of friction against bend (0.86 N m in walking). The 34.8 MPa in the totals is the bare facet patch at the factored twist, not the pad: each facet is built up to a UHMW pad of up to 9.07 mm square, sized so the factored peak puts 10.5 MPa on it, UHMW's ISO 604 stress at 2 % strain (`fetch-summary`). Checked against `materials.json`'s UHMW allowables (`recommended.anti_twist_below.pad_check`): short-term 13.79 MPa (compressive strength over 1.5, `fetch-summary`) passes at the peak; long-term 3.159 MPa (tag `borrowed`: POM's creep factor, unconservative for UHMW) passes in walking at 0.62 MPa, a margin of 5.1 times that rests on no UHMW creep figure; held at the peak twist the pad would fail it 3.32 times, and for a held twist the 6061 metal pad passes (257.3 MPa allowed, `fetch-summary`). So UHMW is the pad for stops hit in motion; whether the twist is ever held at its peak is open. The dome key's POM slot sees 335 MPa (fails), and a third option (rods) leaves 0.60 deg of play on 5.58 mm rods. This round's first pass had recommended the dome key (`twist_design.json` `lower_column_lock_first_pass`), which the full check overturned.
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_play_each_way_deg == 1.61
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_pressure_mpa == 34.8
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_uhmw_side_mm == 9.07
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_bend_friction_nm == 16.4
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_worst_walking_bend_friction_nm == 0.86
check: data/twist_choice.json :: recommended.anti_twist_below.totals.b_worst_pom_slot_mpa == 335
check: data/twist_choice.json :: recommended.anti_twist_below.totals.b_all_pass == false
check: data/twist_choice.json :: recommended.anti_twist_below.totals.c_play_each_way_deg == 0.60
check: data/twist_choice.json :: recommended.anti_twist_below.totals.c_worst_rod_d_mm == 5.58
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.bare_facet_patch_pressure_mpa == 34.8
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.pad_pressure_factored_peak_mpa == 10.5
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.sizing_allowable_mpa == 10.5
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.short_term_allow_mpa == 13.79
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.passes_short_term_at_peak == true
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.long_term_allow_mpa == 3.159
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.long_term_tag == "borrowed"
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.pad_pressure_walking_p95_mpa == 0.62
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.long_term_margin_in_walking == 5.1
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.passes_long_term_in_walking == true
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.ratio_peak_to_long_term == 3.32
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.passes_long_term_at_peak == false
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.metal_pad_allow_mpa == 257.3
check: data/twist_choice.json :: recommended.anti_twist_below.pad_check.metal_pad_all_pass == true
nocheck: ISO 604 is a standard's name; 2 % strain and 1.5 are the definitions of the two allowables (materials.json uhmw_pe compressive_stress_2pct_mpa, pivot_cup_verdict short_term_basis "D695 / 1.5"); 6061 is the aluminium alloy's name (pad_check.metal_pad_tag)

C41: The drive needs 44.0 N m factored (29.3 N m unfactored) with a stop force of 1759 N at 25 mm. `twist_fit.py` -> `data/twist_choice.json` `recommended.drive`: factored torque 44.0 N m, the unfactored 29.3 times the package's 1.5 [design] (C33); walking p95 only 2.28 N m; the stop at 32.9 deg takes 1759 N at a 25 mm radius. The shaft is a bought hardened steel tube 25 mm across with a 16 mm bore; misalignment 1.37 arcmin. Its stress: 71.5 MPa von Mises in the governing load case (the largest bend at the joint plane, 90.8 N m), which is bending and axial (71.5 MPa) with only that case's own 1.33 N m of twist; with the factored drive twist of 44.0 N m taken at the same time (17.2 MPa of shear) the von Mises stress is 77.5 MPa. Both are against 226.7 MPa allowed, and G5's shaft item uses the larger.
check: data/twist_choice.json :: recommended.drive.factored_torque_nm == 44.0
check: data/twist_choice.json :: recommended.drive.unfactored_torque_nm == 29.3
check: data/twist_choice.json :: recommended.drive.factor_applied == 1.5
check: data/twist_choice.json :: recommended.drive.walking_torque_p95_nm == 2.28
check: data/twist_choice.json :: recommended.drive.stop_deg == 32.9
check: data/twist_choice.json :: recommended.drive.stop_force_n == 1759
check: data/twist_choice.json :: recommended.drive.stop_radius_mm == 25
check: data/twist_choice.json :: recommended.shaft.od_mm == 25
check: data/twist_choice.json :: recommended.shaft.bore_mm == 16
check: data/twist_choice.json :: recommended.shaft.von_mises_mpa == 71.5
check: data/twist_choice.json :: recommended.shaft.bending_axial_mpa == 71.5
check: data/twist_choice.json :: recommended.shaft.case_moment_nm == 90.8
check: data/twist_choice.json :: recommended.shaft.case_torque_nm == 1.33
check: data/twist_choice.json :: recommended.shaft.factored_twist_nm == 44.0
check: data/twist_choice.json :: recommended.shaft.factored_twist_shear_mpa == 17.2
check: data/twist_choice.json :: recommended.shaft.von_mises_with_factored_twist_mpa == 77.5
check: data/twist_choice.json :: gates.G5.items.shaft_steel == true
check: data/twist_choice.json :: recommended.shaft.allow_mpa == 226.7
check: data/twist_choice.json :: recommended.shaft.misalignment_arcmin == 1.37

C42: The wiring sheaf twists faster through the shaft than an unsourced cable rating allows; it is an open item, not a gate. `twist_fit.py` -> `data/twist_choice.json` `recommended.drive.sheaf`, `gates.open_items.wiring_twist_rate`: over the 77 mm of shaft the sheaf twists 427 deg per m each way against a recalled 180 deg per m; meeting it needs 182.8 mm between clamps. The 16 mm bore passes a 10 mm and a 12 mm sheaf by diameter. Because the rating is recalled, the twist rate is listed beside the gates with `gate` false and the chosen cable's data sheet decides the clamp spacing (C73).
check: data/twist_choice.json :: recommended.drive.sheaf.shaft_length_above_clamp_mm == 77
check: data/twist_choice.json :: recommended.drive.sheaf.twist_deg_per_m_each_way == 427
check: data/twist_choice.json :: recommended.drive.sheaf.rating_deg_per_m_unsourced == 180
check: data/twist_choice.json :: recommended.drive.sheaf.free_length_needed_mm == 182.8
check: data/twist_choice.json :: recommended.drive.sheaf.passes_rating_over_shaft == false
check: data/twist_choice.json :: gates.open_items.wiring_twist_rate.gate == false
check: data/twist_choice.json :: gates.open_items.wiring_twist_rate.rating_tag == "unsourced (recalled)"
check: data/twist_choice.json :: recommended.drive.sheaf.bore_mm == 16
check: data/twist_choice.json :: recommended.drive.sheaf.passes_10mm == true
check: data/twist_choice.json :: recommended.drive.sheaf.passes_12mm == true
nocheck: 10 and 12 mm are the sheaf diameters named in passes_10mm and passes_12mm

C43: The milled sleeve cannot hold the bearing maker's fit, and its two seats need a flip. `twist_fit.py` -> `data/twist_choice.json` `recommended.housing`, `gates.G1.sleeve_bores`: the maker's N7 fit is beyond the mill (`mill_holds_maker_fit` false), so the bore is a 37.00 to 37.06 mm clearance fit with a retainer compound, in a 43 mm sleeve. The two seats span 55.0 mm end to end, past the 10 mm tool's 40 mm pocket reach, so they are not cut in one setup: the far seat is cut after a flip and their coaxiality waits on adr-0022 T3. `bom.py` -> `data/bom.json` carries the same flip in `gates.G1.qualifications_needed`; the BOM's separate finding about it is gone, since both now say the same thing.
check: data/twist_choice.json :: recommended.housing.mill_holds_maker_fit == false
check: data/twist_choice.json :: recommended.housing.sleeve_od_mm == 43
check: data/twist_choice.json :: gates.G1.sleeve_bores.one_setup == false
check: data/twist_choice.json :: gates.G1.sleeve_bores.seats_end_to_end_mm == 55.0
check: data/twist_choice.json :: gates.G1.sleeve_bores.pocket_reach_mm == 40.0
check: data/twist_choice.json :: gates.G1.sleeve_bores.waits_on == "adr-0022 T3 coaxiality across a flip (D7)"
check: data/bom.json :: gates.G1.qualifications_needed[2] == "adr-0022 T3 coaxiality across a flip (D7)"
nocheck: the 37.00 to 37.06 mm bore and N7 are in recommended.housing.remedy and maker_fit text; the 10 mm tool is in gates.G1.sleeve_bores.route text

## C. Detail of the lead column

C44: Moving the pivots fixes the seat fit at every level. `detail.py` -> `data/detail.json` `pivot_fit`: with round 2's centred seats 7 levels fail, worst margin -3.47 mm; with the pivots moved forward by up to 1.75 mm (and at L5/S1 dropped 1.0 mm into S1) every level fits at a margin of 0.0 mm. At L1/2 the sphere radius drops to 11.5 mm and the standing pressure at 2782 N rises to 10.91 MPa.
check: len(data/detail.json :: pivot_fit.levels_failing_before) == 7
check: data/detail.json :: pivot_fit.worst_margin_before_mm == -3.47
check: data/detail.json :: pivot_fit.worst_margin_chosen_mm == 0.0
check: data/detail.json :: pivot_fit.levels[4].chosen.ap_mm == 1.75
check: data/detail.json :: pivot_fit.levels[8].chosen.pivot_drop_mm == 1.0
check: data/detail.json :: pivot_fit.levels[4].chosen.r_p_mm == 11.5
check: data/detail.json :: pivot_fit.levels[4].chosen.pressure_standing_mpa == 10.91
check: data/detail.json :: headline.old.standing_squeeze_n == 2782

C45: The lever ratio holds in the facet windows, but the tendon bosses stick out of the vertebra and the canal is touched. `detail.py` -> `data/detail.json` `levers`, `gates.G4`: front/back 0.57 holds at every level (a free fit would give 0.53); if the front boss centre may sit only 4.5 mm off the bone surface, the ratio does not hold everywhere. The largest boss protrusion is 17.9 mm against a 10 mm allowance [design], and the least gap to the canal is -1.17 mm. G4 fails.
check: data/detail.json :: levers.ratio_held_everywhere == true
check: data/detail.json :: levers.rho == 0.57
check: data/detail.json :: levers.free_rho_on_r2_grid == 0.53
check: data/detail.json :: levers.allowance_on_boss_surface.front_boss_centre_max_mm == 4.5
check: data/detail.json :: levers.allowance_on_boss_surface.ratio_holds_everywhere == false
check: data/detail.json :: gates.G4.tendon_bosses.largest_protrusion_mm == 17.9
check: data/detail.json :: clearances.boss_max_mm == 10
check: data/detail.json :: gates.G4.canal.least_gap_mm == -1.17
check: data/detail.json :: gates.G4.pass == false

C46: The moved pivots need more preload, and the standing squeeze rises to 2941 N; that preload was searched with the ring. `detail.py` -> `data/detail.json` `headline`: under round 2's preload rule (least grid preload with a 300 N floor, both nod bars, zero dead band) the new levers need back 941 / front 1400 / side 300 N, standing squeeze 2941 N (round 2: 2782 N), peak 3269 N (3110), cable factor 6.03, nod -0.51 deg upright, pivot pressure 10.19 MPa standing and 14.69 MPa peak at sphere radius 12. Round 2's gate list at this preload still names G2, G4, G5 pivot pressure, G5 core plate and G5 print remaining (`fails`); the core plate entry is round 2's 3 mm plate, which C51 replaces. The search ran on round 2's family B, which carries the ring's joint stiffness, so this headline (zero dead band, nod inside the bars) describes a ring column; `lead_column.py` reproduces it only with the ring (C59). The spring results in A (C13 to C30) were computed with round 2's levers and preloads, not these.
check: data/detail.json :: headline.new_rule_j6.preload.back == 941
check: data/detail.json :: headline.new_rule_j6.preload.front == 1400
check: data/detail.json :: headline.new_rule_j6.preload.side == 300
check: data/detail.json :: headline.new_rule_j6.standing_squeeze_n == 2941
check: data/detail.json :: headline.old.standing_squeeze_n == 2782
check: data/detail.json :: headline.new_rule_j6.peak_squeeze_n == 3269
check: data/detail.json :: headline.old.peak_squeeze_n == 3110
check: data/detail.json :: headline.new_rule_j6.cable_factor_min_x1_12 == 6.03
check: data/detail.json :: headline.new_rule_j6.fails[4] == "G5 print_remaining"
check: data/detail.json :: headline.new_rule_j6.nod_gov_upright_deg == -0.51
check: data/detail.json :: headline.new_rule_j6.pivot_pressure_standing_mpa == 10.19
check: data/detail.json :: headline.new_rule_j6.pivot_pressure_peak_mpa == 14.69
check: data/springs.json :: constants.r_p_mm.value == 12
check: data/lead_column.json :: reproduces_detail_headline.standing_close == true
nocheck: 2 and 3 in "round 2's 3 mm plate" are the round number and round 2's plate thickness (dg-006 C14)

C47: The pivot pressure fails round 2's POM limit, and three different POM limits are in use. `detail.py` -> `data/detail.json` `pivot_pressure_new`, `gates.G5.pivot_pressure`: with the moved pivots at 2941 N the largest standing pressure is 11.53 MPa and the peak 16.06 MPa (ring column). The gate uses round 2's 10 MPa [design, unsourced] and fails. `materials.py` -> `data/materials.json` gives POM-C 11.18 MPa (ISO 604 route) and 11.66 MPa (own creep route), both `fetch-summary`; 11.53 passes the second and fails the first. C62 gives the same check for every case and cup.
check: data/detail.json :: pivot_pressure_new.largest_standing_mpa == 11.53
check: data/detail.json :: pivot_pressure_new.largest_peak_mpa == 16.06
check: data/detail.json :: pivot_pressure_new.pom_long_term_r2_mpa == 10
check: data/detail.json :: gates.G5.pivot_pressure.pass == false
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa == 11.18
check: data/materials.json :: pivot_cup_verdict[0].long_term_allow_mpa == 11.66
check: data/materials.json :: pivot_cup_verdict[0].tag == "fetch-summary"
check: data/detail.json :: headline.new_rule_j6.standing_squeeze_n == 2941
nocheck: ISO 604 is a standard's name

C48: The materials verdict's spring allowances (+36 %, +58 %) are not what the springs add to the standing load. `materials.py` -> `data/materials.json` `pivot_cup_verdict`, `load_case`: at round 2's 9.6 MPa POM-C is at 0.82 to 0.86 of its limit; with the lead's brief's spring allowance of +36 % it is at 1.12 to 1.17 and with +58 % at 1.30 to 1.36 (fails). The computed springs add far less to the standing load: 2.4 % on round 2's levers (2848 over 2782 N, C15) and at most 3.909 % on the lead column as detailed (`lead_column.json` `spring_squeeze.largest_standing_rise_pct`, C63). The allowances only bracket the short-term peak (C63). On the ISO 604 route POM-C passes only if the standing pressure stays within about 16 % above round 2's 9.6 MPa; the front set of C26 reaches 11.62 MPa.
check: data/materials.json :: load_case.p_stand_mpa == 9.6
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_9_6 == 0.82
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_9_6 == 0.86
check: data/materials.json :: load_case.spring_allowance["36pct"] == 0.36
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_spring_36pct == 1.12
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_spring_36pct == 1.17
check: data/materials.json :: load_case.spring_allowance["58pct"] == 0.58
check: data/materials.json :: pivot_cup_verdict[0].ratio_at_spring_58pct == 1.30
check: data/materials.json :: pivot_cup_verdict[1].ratio_at_spring_58pct == 1.36
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n / data/springs.json :: recommended.summary.standing_tendon_squeeze_n - 1 == 0.024
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
check: data/springs.json :: recommended.summary.standing_tendon_squeeze_n == 2782
check: data/lead_column.json :: spring_squeeze.largest_standing_rise_pct == 3.909
check: data/spring_fit2.json :: evaluations["plus_32_40|best_fit|1200|no_breakaway"].invivo.pivot.largest_standing_mpa == 11.62
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa / 9.6 - 1 == 0.16
nocheck: load_case.source reads "lead's brief (round 2 leadcheck)"; ISO 604 is a standard's name

C49: The cup material moves to Ertalyte TX (PET-P), on borrowed and recalled numbers. `bom.py` -> `data/bom.json` `meta.cup_material`, `materials.py` -> `data/materials.json`: the rule [design] takes the first of POM-C, Ertalyte TX and bearing PEEK whose worst long-term allowable covers 11.53 MPa; POM-C's worst is 11.18 (fails), Ertalyte TX 15.07 (passes, ratio 0.64 at 9.6 MPa) and is chosen. Its allowable is POM's ISO 604 route scaled to PET-P (tag `borrowed`), and the claim that PET-P creeps less than POM is unsourced. So the move is not made on a sourced limit: the ticket's G5 asks for the print's and every contact's sourced long-term strength, and no cup candidate has one here (POM-C's two routes are `fetch-summary` with a derived creep factor, C47), so G5's pivot item as written is not shown for any cup; "passes on the chosen cup" (C62, C72) is a pass on borrowed numbers. Against the springs' +58 % allowance it is at 1.007 (fails by a hair), but that allowance overstates the standing load (C48). Wear on a steel counterface is 16.1 um per million cycles for PET-P against 361.9 for POM-C (`pivot_cup_sliding`, derived from fetch-summary).
check: data/bom.json :: meta.cup_material.chosen == "PET-P (Ertalyte TX)"
check: data/bom.json :: meta.cup_material.largest_standing_mpa == 11.53
check: data/bom.json :: meta.cup_material.candidates[0].long_term_allow_mpa_worst == 11.18
check: data/bom.json :: meta.cup_material.candidates[1].long_term_allow_mpa_worst == 15.07
check: data/materials.json :: pivot_cup_verdict[4].ratio_at_9_6 == 0.64
check: data/materials.json :: pivot_cup_verdict[4].tag == "borrowed"
check: data/materials.json :: pivot_cup_verdict[4].ratio_at_spring_58pct == 1.007
check: data/materials.json :: pivot_cup_sliding.rows[1].wear_um_per_1e6_cycles_at_9_6mpa == 16.1
check: data/materials.json :: pivot_cup_sliding.rows[0].wear_um_per_1e6_cycles_at_9_6mpa == 361.9
check: data/materials.json :: load_case.p_stand_mpa == 9.6
check: data/materials.json :: load_case.spring_allowance["58pct"] == 0.58
nocheck: ISO 604 is a standard's name

C50: No source was found for carbon fibre rubbing on carbon fibre. `materials.py` -> `data/materials.json` `cf_on_cf`: every tribology paper reached tests carbon fibre against metal; `self_mated_source_found` is false. The advice to put a dissimilar pad on one face is unsourced practice.
check: data/materials.json :: cf_on_cf.self_mated_source_found == false
nocheck: no number in the claim; the advice tag is the text of cf_on_cf.advice_tag

C51: The end plates are 5 mm, sized on a minimum yield that is itself unsourced, and T10 and T11 become one-piece spools. `detail.py` -> `data/detail.json` `plate_choice`, `gates.G5.end_plates`, `height_stack`: at peak load plus 1.6 kN the 5.0 mm 6061 plate sees 108.6 MPa against 160.0 MPa (the specified minimum yield, 240 MPa, over 1.5; tagged `unsourced`), and passes. A 4.0 mm plate passes only on the typical yield of 276 MPa (limit 184.0 MPa), which the data source marks as not for design. With 5 mm plates T10 and T11 leave less than the 3 mm spool flag of centre tube between their plates, so each is milled in one piece with its plates; `bom.json` carries 5 mm plates and a spool row for those 2 vertebrae. If the minimum yield proves lower than 240 MPa the thickness is open again. Round 2's 3 mm plate reproduces at 583.7 MPa.
check: data/detail.json :: plate_choice.thickness_mm == 5.0
check: data/detail.json :: gates.G5.end_plates.thickness_mm == 5.0
check: data/detail.json :: gates.G5.end_plates.stress_mpa == 108.6
check: data/detail.json :: gates.G5.end_plates.limit_mpa == 160.0
check: 240 / 1.5 == 160.0
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.value == 240
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.tag == "unsourced"
check: data/detail.json :: plate_choice.yield_min_spec_tag == "unsourced"
check: data/detail.json :: plate_choice.thickness_on_typical_yield_mm == 4.0
check: data/materials.json :: materials.al_6061_t6.yield_mpa.value == 276
check: data/materials.json :: materials.al_6061_t6.yield_mpa.conditions == "AA typical, not for design"
check: data/detail.json :: gates.G5.end_plates.limit_typical_yield_mpa == 184.0
check: data/detail.json :: height_stack.spool_flag_mm == 3.0
check: data/detail.json :: plate_choice.one_piece_spool_vertebrae[1] == "T11"
check: data/bom.json :: bom[7].count == 2
check: data/detail.json :: plates.r2_reproduction_3mm_with_ring_mpa == 583.7
nocheck: 1.6 kN is the plate criterion's added load (gates.G5.end_plates.criterion text); 6061 is the alloy designation

C52: Bushes keep the bearing pressure on the printed tube mouths low; the spinous stop pads collide with the back bosses, and G4 counts it. `detail.py` -> `data/detail.json` `bushes`, `pads`, `gates.G4.stop_pads_vs_back_bosses`: an 8 mm bush brings the print bearing pressure to 2.41 MPa standing and 10.58 MPa peak (17.64 MPa peak without a bush). The stop force at flexion is 1428 N. The spinous stop pad overlaps the back tendon bosses at 8 of 9 levels, by up to 2.09 mm (only L1/2 clears, by 0.71 mm); G4's item for it fails. The urethane pad thickness is left open (null).
check: data/detail.json :: bushes.design.od8.print_bearing_standing_mpa == 2.41
check: data/detail.json :: bushes.design.od8.print_bearing_peak_mpa == 10.58
check: data/detail.json :: bushes.unbushed_24mm2_peak_mpa == 17.64
check: data/detail.json :: pads.rows[0].force_used_n == 1428
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.n_overlapping == 8
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.n_levels == 9
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.largest_overlap_mm == 2.09
check: data/detail.json :: pads.plan_clearance_spinous_to_back_bosses[2].clearance_to_back_boss_mm == -2.09
check: data/detail.json :: pads.plan_clearance_spinous_to_back_bosses[4].clearance_to_back_boss_mm == 0.71
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.pass == false
check: data/detail.json :: pads.rows[0].pads[0].thickness_mm == null

C53: Five tube mouths have no room for the cable flare. `detail.py` -> `data/detail.json` `routing`, `gates.G5.cable_bend_radius`: at the 50 mm cable bend radius the flare does not fit half the tube at 5 mouths (G5 cable bend radius fails). The bisected routing has a largest kink of 26.0 deg and a least gap of 3.31 mm; the plain placement had 38.7 deg and 0.44 mm. The worst capstan loss is 0.35 at high friction (back right tendon, back-side pose).
check: data/detail.json :: gates.G5.cable_bend_radius.mouths_failing == 5
check: data/detail.json :: gates.G5.cable_bend_radius.pass == false
check: data/detail.json :: routing.rc_mm == 50
check: data/detail.json :: routing.largest_kink_deg == 26.0
check: data/detail.json :: routing.least_gap_mm == 3.31
check: data/detail.json :: routing_normal_placement.largest_kink_deg == 38.7
check: data/detail.json :: routing_normal_placement.least_gap_mm == 0.44
check: data/detail.json :: routing.worst_capstan.loss_high_mu == 0.35

C54: A 12 mm wiring sheaf needs a larger tube and pushes the pivot pressure higher. `detail.py` -> `data/detail.json` `sheaf`: on round 2's geometry a 12 mm sheaf fails at L1/2, L2/3, L4/5 and L5/S1; with an `18 x 14` mm tube and a 15 mm joint bore it passes, but the standing pivot pressure rises to 12.66 MPa (peak 18.13). The 10 mm sheaf passes in the present tube at 11.53 MPa. The rule is a bend radius of 8 sheaf diameters [design].
check: len(data/detail.json :: sheaf.full["12"].r2_geometry.levels_failing) == 4
check: data/detail.json :: sheaf.chosen["12"].joint_bore_mm == 15
check: data/detail.json :: sheaf.chosen["12"].pivot_pressure.standing_mpa == 12.66
check: data/detail.json :: sheaf.chosen["12"].pivot_pressure.peak_mpa == 18.13
check: data/detail.json :: sheaf.chosen["10"].pivot_pressure.standing_mpa == 11.53
check: data/detail.json :: sheaf.rule_per_d == 8
nocheck: 10 and 12 mm are the sheaf diameters the keys are named for

C55: G1 fails on one feature, the cup pocket depth, and that failure rests on a guessed tolerance. `bom.py` -> `data/bom.json` `gates.G1`, `gates.G1.cup_pocket_depth`: of 31 parts checked 30 have a route on Joe's equipment (the facet pads are faced on the DMC2); the cup plate's pocket depth at plus or minus 0.02 mm cannot be held in one setup (the shop holds plus or minus 0.05 mm now and 0.025 mm after adr-0022 T1). That band's status in `detail.json` is "guess". Both readings computed: at plus or minus 0.02 mm G1 is FAIL; at plus or minus 0.05 mm the feature holds today and G1 passes. Choosing the band is a design change not made here. 14 of 40 feature rows wait on a qualification, across 8 named qualifications, one of them the sleeve's coaxiality across a flip (C43).
check: data/bom.json :: gates.G1.result == "FAIL"
check: data/bom.json :: gates.G1.parts_checked == 31
check: data/bom.json :: gates.G1.parts_pass == 30
check: data/bom.json :: gates.G1.failing[0].features[0] == "cup pocket depth (pivot height)"
check: data/bom.json :: gates.G1.result_if_design_change_remedies_accepted == "pass"
check: data/bom.json :: gates.G1.rows_waiting_on_qualification == 14
check: data/bom.json :: gates.G1.rows == 40
check: len(data/bom.json :: gates.G1.qualifications_needed) == 8
check: data/bom.json :: gates.G1.cup_pocket_depth.band_status_in_detail_json == "guess"
check: data/bom.json :: gates.G1.cup_pocket_depth.shop_now_mm == 0.05
check: data/bom.json :: gates.G1.cup_pocket_depth.after_qualification_mm == 0.025
check: data/bom.json :: gates.G1.cup_pocket_depth["verdict_at_pm_0.02"] == "cannot hold"
check: data/bom.json :: gates.G1.cup_pocket_depth["g1_result_at_pm_0.02"] == "FAIL"
check: data/bom.json :: gates.G1.cup_pocket_depth["verdict_at_pm_0.05"] == "holds"
check: data/bom.json :: gates.G1.cup_pocket_depth["g1_result_at_pm_0.05"] == "pass"
nocheck: 0.02 and 0.05 mm are the two bands named in the keys g1_result_at_pm_0.02 and g1_result_at_pm_0.05

C56: The tendon tube positions need about plus or minus 0.256 mm, not 0.05 mm. `detail.py` -> `data/detail.json` `tolerances[3]`: the 0.57 lever match holds the 0.4 mm budget with tube positions within 0.256 mm if every error runs one way, or 0.647 mm if the errors are random (root-sum-square). A print at plus or minus 0.2 mm [guess, unsourced] gives 0.313 mm worst mismatch and 0.124 mm root-sum-square, inside 0.4 (`pass_print_guess` true). The status line had said 0.05 mm; it is now computed from these numbers.
check: data/detail.json :: tolerances[3].numbers.e_worst_mm == 0.256
check: data/detail.json :: tolerances[3].numbers.e_rss_mm == 0.647
check: data/detail.json :: tolerances[3].numbers.budget_mm == 0.4
check: data/detail.json :: tolerances[3].numbers.mismatch_at_print_0_2_worst_mm == 0.313
check: data/detail.json :: tolerances[3].numbers.mismatch_at_print_0_2_rss_mm == 0.124
check: data/detail.json :: tolerances[3].pass_print_guess == true
check: data/detail.json :: levers.rho == 0.57
nocheck: 0.05 mm was the old status text; 0.2 mm is the print guess named in the key mismatch_at_print_0_2

C57: The BOM has 1169 parts and 2.076 kg, and nothing is priced. `bom.py` -> `data/bom.json` `totals`: 1169 parts of 162 kinds, 2.076 kg (22.2 % of the mass estimated), 326 custom and 843 bought. The round 2 scope alone is 346 parts and 0.867 kg (round 2 counted 208 parts and 0.858 kg); the spring units add 440 parts and 523.7 g, the twist joint 13 parts and 346 g, fasteners 370 parts and 339.2 g. None of the 31 bought rows is priced. The only prices seen anywhere are on HPC die springs, `fetch-summary`, with no currency stated. 9 spring unit positions (front and back at L2/3 to L5/S1, side at L5/S1) have no stock unit and are not in the totals (`meta.open_spring_level_axes`).
check: data/bom.json :: totals.parts == 1169
check: data/bom.json :: totals.kinds == 162
check: data/bom.json :: totals.mass_kg == 2.076
check: data/bom.json :: totals.mass_estimated_share == 0.222
check: data/bom.json :: totals.custom_parts == 326
check: data/bom.json :: totals.bought_parts == 843
check: data/bom.json :: totals.core_like_round2.parts == 346
check: data/bom.json :: totals.core_like_round2.mass_kg == 0.867
check: data/bom.json :: totals.round2_b_custom_core.parts == 208
check: data/bom.json :: totals.round2_b_custom_core.mass_kg == 0.858
check: data/bom.json :: totals.by_group["5 spring units"].parts == 440
check: data/bom.json :: totals.by_group["5 spring units"].mass_g == 523.7
check: data/bom.json :: totals.by_group["6 twist joint"].parts == 13
check: data/bom.json :: totals.by_group["6 twist joint"].mass_g == 346
check: data/bom.json :: totals.by_group["7 fasteners (class)"].parts == 370
check: data/bom.json :: totals.by_group["7 fasteners (class)"].mass_g == 339.2
check: data/bom.json :: totals.bought_rows == 31
check: data/bom.json :: totals.bought_rows_priced == 0
check: len(data/bom.json :: meta.open_spring_level_axes) == 9

C58: The BOM's cup has no dome-key slot, and the facet pads are listed. `bom.py` -> `data/bom.json` `bom[1]`, `bom[3]`, `bom[4]`: the cup row reads "cup, 3 mm wall" (the dome key fails at 335 MPa in its slot, C40). The anti-twist of the column below is 18 facet stop face backings in 6061 and 18 replaceable UHMW-PE pads, a pair per level, matching the facet lock chosen in `twist_choice.json`.
check: data/bom.json :: bom[1].item == "cup, 3 mm wall"
check: data/twist_choice.json :: recommended.anti_twist_below.totals.b_worst_pom_slot_mpa == 335
check: data/bom.json :: bom[3].count == 18
check: data/bom.json :: bom[4].count == 18
check: data/bom.json :: bom[4].item == "facet stop pad, UHMW-PE 10 x 10 x 2 mm, replaceable (anti-twist of the column below), pair per level"
check: data/twist_choice.json :: level_table[0].anti_twist == "a_facets_uhmw_pad"
nocheck: 3 mm is the cup wall in the quoted item text; 6061 is the alloy designation

## D. The lead column as detailed (one evaluation)

C59: One script now evaluates the lead column as detailed, and it shows that `detail.json`'s headline is a ring column. `lead_column.py` -> `data/lead_column.json` `as_detailed`: pivots moved forward by up to 1.75 mm (L5/S1 -1.0), sphere radius 11.5 to 12 mm per level, `detail.json`'s levers (back 33.55 to 48.8 mm, front 0.57 of back) and the J6 preload back 940.9 / front 1400 / side 300 N, for three cases: no springs, the stock springs that fit (`spring_set.json`'s buildable set) and round 2's ring (comparison only; it does not fit). The standing squeeze is 2941 N in all three. `detail.json`'s headline (2941 N, nod inside the bars, zero dead band) is reproduced only with the ring: 2941 against 2941 N standing, walking sealed nod 0.9584 against 0.9629 deg. So the J6 preload was never searched for a column without the ring's stiffness.
check: data/lead_column.json :: as_detailed.pivot_shift_mm["L1/2"] == 1.75
check: data/lead_column.json :: as_detailed.pivot_shift_mm["L5/S1"] == -1.0
check: data/lead_column.json :: as_detailed.r_p_mm["L1/2"] == 11.5
check: data/lead_column.json :: as_detailed.r_p_mm["L2/3"] == 12
check: data/lead_column.json :: as_detailed.levers_back_mm[0] == 33.55
check: data/lead_column.json :: as_detailed.levers_back_mm[7] == 48.8
check: data/detail.json :: levers.rho == 0.57
check: data/lead_column.json :: as_detailed.cable_preload_n.back == 940.9
check: data/lead_column.json :: as_detailed.cable_preload_n.front == 1400
check: data/lead_column.json :: as_detailed.cable_preload_n.side == 300
check: data/lead_column.json :: cases.no_springs.round2_basis.squeeze.standing_n == 2941
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.squeeze.standing_n == 2941
check: data/lead_column.json :: reproduces_detail_headline.standing_squeeze_n[0] == 2941
check: data/lead_column.json :: reproduces_detail_headline.standing_squeeze_n[1] == 2941
check: data/lead_column.json :: reproduces_detail_headline.nod_walk_p95_sealed_deg[0] == 0.9584
check: data/lead_column.json :: reproduces_detail_headline.nod_walk_p95_sealed_deg[1] == 0.9629

C60: Shape and loads of the lead column as detailed, three cases. `lead_column.py` -> `data/lead_column.json` `cases.<case>.round2_basis` (in-vivo row from `invivo_basis`):

| | no springs | stock that fits | ring (reference) |
|---|---|---|---|
| `hang lean 60`, deg / mm | 14.01 / 37.22 | 11.07 / 27.94 | 5.304 / 16.4 |
| `hang lean 60` in vivo, deg / mm | 19.68 / 53.33 | 16.04 / 44.07 | 10.22 / 32.59 |
| worst hold, deg / mm | 20.39 / 45.45 | 14.63 / 28.62 | 5.39 / 16.67 |
| most levels on stops in a hold | 8 | 4 | 2 |
| standing: levels on stops / held by spring preload | 9 / 0 | 2 / 7 | 0 / 0 |
| largest standing pivot load, N | 2941 | 3056 | 2941 |
| peak / lowest pivot load, N | 3695 / 2420 | 4818 / 610.1 | 3269 / 1436 |
| cable factor, holds and unloaded full-range poses | 4.628 | 5.099 | 6.043 |
| drive shaft torque standing / largest, N m | 12.54 / 172.6 | 12.54 / 165.6 | 12.54 / 114.8 |
| worst unloaded share error in vivo, % | 3939 | 515.6 | 59.87 |

The ring row differs from memo 121's 5.43 deg / 16.21 mm because the levers and preload are the detailed ones. The stock set's cable factor over the holds alone is 5.19.
check: data/lead_column.json :: cases.no_springs.round2_basis.shape.hang_lean_60.redistribution_deg == 14.01
check: data/lead_column.json :: cases.no_springs.round2_basis.shape.hang_lean_60.chest_shift_mm == 37.22
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.shape.hang_lean_60.redistribution_deg == 11.07
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.shape.hang_lean_60.chest_shift_mm == 27.94
check: data/lead_column.json :: cases.ring_reference.round2_basis.shape.hang_lean_60.redistribution_deg == 5.304
check: data/lead_column.json :: cases.ring_reference.round2_basis.shape.hang_lean_60.chest_shift_mm == 16.4
check: data/lead_column.json :: cases.no_springs.invivo_basis.shape.hang_lean_60.redistribution_deg == 19.68
check: data/lead_column.json :: cases.no_springs.invivo_basis.shape.hang_lean_60.chest_shift_mm == 53.33
check: data/lead_column.json :: cases.stock_that_fits.invivo_basis.shape.hang_lean_60.redistribution_deg == 16.04
check: data/lead_column.json :: cases.stock_that_fits.invivo_basis.shape.hang_lean_60.chest_shift_mm == 44.07
check: data/lead_column.json :: cases.ring_reference.invivo_basis.shape.hang_lean_60.redistribution_deg == 10.22
check: data/lead_column.json :: cases.ring_reference.invivo_basis.shape.hang_lean_60.chest_shift_mm == 32.59
check: data/lead_column.json :: cases.no_springs.round2_basis.shape.worst_redistribution.value == 20.39
check: data/lead_column.json :: cases.no_springs.round2_basis.shape.worst_chest_shift.value == 45.45
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.shape.worst_redistribution.value == 14.63
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.shape.worst_chest_shift.value == 28.62
check: data/lead_column.json :: cases.ring_reference.round2_basis.shape.worst_redistribution.value == 5.39
check: data/lead_column.json :: cases.ring_reference.round2_basis.shape.worst_chest_shift.value == 16.67
check: data/lead_column.json :: cases.no_springs.round2_basis.shape.levels_on_stops_max == 8
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.shape.levels_on_stops_max == 4
check: data/lead_column.json :: cases.ring_reference.round2_basis.shape.levels_on_stops_max == 2
check: data/lead_column.json :: cases.no_springs.round2_basis.standing_levels_on_stops == 9
check: data/lead_column.json :: cases.no_springs.round2_basis.standing_levels_held_by_preload == 0
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.standing_levels_on_stops == 2
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.standing_levels_held_by_preload == 7
check: data/lead_column.json :: cases.ring_reference.round2_basis.standing_levels_on_stops == 0
check: data/lead_column.json :: cases.no_springs.round2_basis.squeeze.standing_largest_N_pivot_n == 2941
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.squeeze.standing_largest_N_pivot_n == 3056
check: data/lead_column.json :: cases.no_springs.round2_basis.squeeze.peak_largest_N_pivot_n == 3695
check: data/lead_column.json :: cases.no_springs.round2_basis.squeeze.lowest_N_pivot_n == 2420
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.squeeze.peak_largest_N_pivot_n == 4818
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.squeeze.lowest_N_pivot_n == 610.1
check: data/lead_column.json :: cases.ring_reference.round2_basis.squeeze.peak_largest_N_pivot_n == 3269
check: data/lead_column.json :: cases.ring_reference.round2_basis.squeeze.lowest_N_pivot_n == 1436
check: data/lead_column.json :: cases.no_springs.round2_basis.cables.factor_min == 4.628
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.cables.factor_min == 5.099
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.cables.factor_min_holds_only == 5.19
check: data/lead_column.json :: cases.ring_reference.round2_basis.cables.factor_min == 6.043
check: data/lead_column.json :: cases.no_springs.round2_basis.drive.shaft_torque_standing_nm == 12.54
check: data/lead_column.json :: cases.no_springs.round2_basis.drive.shaft_torque_largest_nm == 172.6
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.drive.shaft_torque_largest_nm == 165.6
check: data/lead_column.json :: cases.ring_reference.round2_basis.drive.shaft_torque_largest_nm == 114.8
check: data/lead_column.json :: cases.no_springs.gates.share_25pct_invivo.value_pct == 3939
check: data/lead_column.json :: cases.stock_that_fits.gates.share_25pct_invivo.value_pct == 515.6
check: data/lead_column.json :: cases.ring_reference.gates.share_25pct_invivo.value_pct == 59.87
check: data/spring_set.json :: results.reference_ring.memo_121.hang_lean_60_redistribution_deg == 5.43
check: data/spring_set.json :: results.reference_ring.memo_121.hang_lean_60_chest_shift_mm == 16.21

C61: Reversal, nod and held stiffness of the lead column as detailed, three cases. `lead_column.py` -> `data/lead_column.json` `cases.<case>.round2_basis.g2`, `.nod`, `.held_stiffness`:

| | no springs | stock that fits | ring (reference) |
|---|---|---|---|
| G2 dead band at reversal, deg | 3.815 | 0.07777 | 0.0 |
| first slack, back bend, N m | 50.72 | 50.72 | 63.41 |
| first slack, side bend each way, N m | 18.29 / 19.72 | 21.34 / 21.03 | 22.86 / 22.35 |
| least stiffness while a tendon is slack, N m/deg | 24.56 | 30.99 | 32.06 |
| nod governing / walking unsealed / walking sealed, deg | 1.767 / 5.333 / 1.778 | 0.3876 / 0.1883 / 1.736 | 0.5135 / 0.8007 / 0.9584 |
| held pitch stiffness sealed / unsealed, N m/deg | none | none | 164.4 / 45.11 |
| held pitch frequency sealed / unsealed, Hz | none | none | 8.201 / 4.246 |

"None" means the plus or minus 1 N m probe does not move the block at standing, because every level sits on a stop or is held by a spring preload; with rigid stops the model's held stiffness is unbounded and the real one is set by the stop pads' compliance, which is not modelled. Nod fails without springs (5.333 deg walking unsealed) and with the stock set (1.736 sealed) against 1.0. The stock set's dead band here (0.07777 deg) differs from `spring_set.json`'s 0.07734 because the preload is taken at full precision here.
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.dead_band_deg == 3.815
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.dead_band_deg == 0.07777
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.dead_band_deg == 0.0
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.first_slack_fe_nm.minus == 50.72
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.first_slack_fe_nm.minus == 50.72
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.first_slack_fe_nm.minus == 63.41
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.first_slack_lat_nm.minus == 18.29
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.first_slack_lat_nm.plus == 19.72
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.first_slack_lat_nm.minus == 21.34
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.first_slack_lat_nm.plus == 21.03
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.first_slack_lat_nm.minus == 22.86
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.first_slack_lat_nm.plus == 22.35
check: data/lead_column.json :: cases.no_springs.round2_basis.g2.least_stiffness_while_slack_nm_per_deg == 24.56
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.least_stiffness_while_slack_nm_per_deg == 30.99
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.least_stiffness_while_slack_nm_per_deg == 32.06
check: data/lead_column.json :: cases.no_springs.round2_basis.nod.gov_largest_deg == 1.767
check: data/lead_column.json :: cases.no_springs.round2_basis.nod.walk_p95_unsealed_deg == 5.333
check: data/lead_column.json :: cases.no_springs.round2_basis.nod.walk_p95_sealed_deg == 1.778
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.nod.gov_largest_deg == 0.3876
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.nod.walk_p95_unsealed_deg == 0.1883
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.nod.walk_p95_sealed_deg == 1.736
check: data/lead_column.json :: cases.ring_reference.round2_basis.nod.gov_largest_deg == 0.5135
check: data/lead_column.json :: cases.ring_reference.round2_basis.nod.walk_p95_unsealed_deg == 0.8007
check: data/lead_column.json :: cases.ring_reference.round2_basis.nod.walk_p95_sealed_deg == 0.9584
check: data/lead_column.json :: cases.no_springs.round2_basis.held_stiffness.sealed.pitch_couple_nm_per_deg == null
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.held_stiffness.sealed.pitch_couple_nm_per_deg == null
check: data/lead_column.json :: cases.ring_reference.round2_basis.held_stiffness.sealed.pitch_couple_nm_per_deg == 164.4
check: data/lead_column.json :: cases.ring_reference.round2_basis.held_stiffness.unsealed.pitch_couple_nm_per_deg == 45.11
check: data/lead_column.json :: cases.ring_reference.round2_basis.held_stiffness.sealed.pitch_hz == 8.201
check: data/lead_column.json :: cases.ring_reference.round2_basis.held_stiffness.unsealed.pitch_hz == 4.246
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/spring_set.json :: gates.G2.value == 0.07734
nocheck: the plus or minus 1 N m probe is in the text of held_stiffness.sealed.note

C62: Pivot pressure per cup material for the lead column as detailed. `lead_column.py` -> `data/lead_column.json` `cases.<case>.round2_basis.pivot_pressure`: the largest standing pressure is at L1/2 (sphere radius 11.5 mm): 11.53 MPa without springs or with the ring, 11.64 MPa with the stock set; the peak is 18.15 MPa without springs, 23.28 MPa with the stock set and 16.06 MPa with the ring. Standing ratio to each cup's long-term allowable, no springs / stock set: POM-C on the ISO 604 route (11.18 MPa) 1.031 / 1.041, fails at L1/2 only; POM-C on its own creep route (11.66 MPa) 0.9889 / 0.9985, passes by 1.1 % and 0.15 %; round 2's POM 10 MPa [design, unsourced] 1.153 / 1.164, fails at 8 of 9 levels; Ertalyte TX (15.07 MPa, `borrowed`) 0.7652 / 0.7726; bearing PEEK (22.36 MPa, `borrowed`) 0.5157 / 0.5207. The largest peak ratio to a short-term limit is 0.3752 (stock set, POM-C). So pivot pressure passes on the chosen PET-P cup in every case and decides nothing between them; POM-C stands or falls on which creep route is right.
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.largest_standing_level == "L1/2"
check: data/lead_column.json :: as_detailed.r_p_mm["L1/2"] == 11.5
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.largest_standing_mpa == 11.53
check: data/lead_column.json :: cases.ring_reference.round2_basis.pivot_pressure.largest_standing_mpa == 11.53
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.largest_standing_mpa == 11.64
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.largest_peak_mpa == 18.15
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.largest_peak_mpa == 23.28
check: data/lead_column.json :: cases.ring_reference.round2_basis.pivot_pressure.largest_peak_mpa == 16.06
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["POM-C, ISO 604 x K_POM"].long_term_allow_mpa == 11.18
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["POM-C, ISO 604 x K_POM"].ratio_standing == 1.031
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["POM-C, ISO 604 x K_POM"].ratio_standing == 1.041
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["POM-C, ISO 604 x K_POM"].levels_over_standing[0] == "L1/2"
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["POM-C, own creep modulus"].long_term_allow_mpa == 11.66
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["POM-C, own creep modulus"].ratio_standing == 0.9889
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["POM-C, own creep modulus"].ratio_standing == 0.9985
check: 1 - data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["POM-C, own creep modulus"].ratio_standing == 0.011
check: 1 - data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["POM-C, own creep modulus"].ratio_standing == 0.0015
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["old POM 10 MPa [design]"].long_term_allow_mpa == 10
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["old POM 10 MPa [design]"].ratio_standing == 1.153
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["old POM 10 MPa [design]"].ratio_standing == 1.164
check: len(data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["old POM 10 MPa [design]"].levels_over_standing) == 8
check: len(data/lead_column.json :: as_detailed.levers_back_mm) == 9
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["PET-P Ertalyte TX"].long_term_allow_mpa == 15.07
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["PET-P Ertalyte TX"].tag == "borrowed"
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["PET-P Ertalyte TX"].ratio_standing == 0.7652
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["PET-P Ertalyte TX"].ratio_standing == 0.7726
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["bearing PEEK Ketron HPV"].long_term_allow_mpa == 22.36
check: data/lead_column.json :: cases.no_springs.round2_basis.pivot_pressure.by_cup["bearing PEEK Ketron HPV"].ratio_standing == 0.5157
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["bearing PEEK Ketron HPV"].ratio_standing == 0.5207
check: data/lead_column.json :: spring_squeeze.largest_short_term_ratio == 0.3752
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.pivot_pressure.by_cup["PET-P Ertalyte TX"].pass == true
nocheck: ISO 604 is a standard's name

C63: What the springs really add to the pivot load. `lead_column.py` -> `data/lead_column.json` `spring_squeeze` (largest pivot load at any level over standing, every hold of record 0049 and the unloaded full-range poses, round 2 basis): without springs the largest is 3695 N (`reach lean 0`), standing 2941 N. The stock set raises the largest to 4818 N (+30.38 %, T9/10, `reach lean -40`) and the standing largest to 3056 N (+3.909 %). The not-buildable couple raises the largest to 5240 N (+41.79 %, L3/4, full side bend) at +0.1871 % standing; the A1 formula springs at 1200 N to 4575 N (+23.81 %) at +2.323 % standing. The ring lowers the peak (-11.53 %). So the +36 % and +58 % allowances in `materials.json` (C48) are not real for the long-term standing check, where the springs add at most 3.909 %; for the short-term peak +36 % covers the stock set and +58 % covers the couple, and the largest peak ratio to a short-term limit is 0.3752.
check: data/lead_column.json :: spring_squeeze.no_springs.largest_N_pivot_n == 3695
check: data/lead_column.json :: spring_squeeze.no_springs.at == "reach lean 0"
check: data/lead_column.json :: spring_squeeze.no_springs.standing_largest_N_pivot_n == 2941
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.largest_N_pivot_n == 4818
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.rise_over_no_springs_largest_pct == 30.38
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.level == "T9/10"
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.at == "reach lean -40"
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.standing_largest_N_pivot_n == 3056
check: data/lead_column.json :: spring_squeeze.with_springs.stock_that_fits.rise_over_no_springs_standing_pct == 3.909
check: data/lead_column.json :: spring_squeeze.with_springs.couple_hypothetical.largest_N_pivot_n == 5240
check: data/lead_column.json :: spring_squeeze.with_springs.couple_hypothetical.rise_over_no_springs_largest_pct == 41.79
check: data/lead_column.json :: spring_squeeze.with_springs.couple_hypothetical.level == "L3/4"
check: data/lead_column.json :: spring_squeeze.with_springs.couple_hypothetical.rise_over_no_springs_standing_pct == 0.1871
check: data/lead_column.json :: spring_squeeze.with_springs.a1_formula_1200.largest_N_pivot_n == 4575
check: data/lead_column.json :: spring_squeeze.with_springs.a1_formula_1200.rise_over_no_springs_largest_pct == 23.81
check: data/lead_column.json :: spring_squeeze.with_springs.a1_formula_1200.rise_over_no_springs_standing_pct == 2.323
check: data/lead_column.json :: spring_squeeze.with_springs.ring_reference.rise_over_no_springs_largest_pct == -11.53
check: data/lead_column.json :: spring_squeeze.largest_standing_rise_pct == 3.909
check: data/lead_column.json :: spring_squeeze.materials_allowances_pct[0] == 36
check: data/lead_column.json :: spring_squeeze.materials_allowances_pct[1] == 58
check: data/lead_column.json :: spring_squeeze.smallest_allowance_covering.peak_stock == "+36 %"
check: data/lead_column.json :: spring_squeeze.smallest_allowance_covering.peak_any == "+58 %"
check: data/lead_column.json :: spring_squeeze.largest_short_term_ratio == 0.3752
check: data/spring_set.json :: t_full_n == 1200

## E. Range table

C64: The twist range of T1-S1 is 28.9 to 30.9 deg each way from primary sources, not round 2's 33 deg. `rom.py` -> `data/rom.json` `ar_t1_s1`: Fujimori 2012 measured T1-L1 whole at 24.9 deg against a per-level sum of 21.4; adding Pearcy's lumbar gives 28.9 to 30.9 deg. The per-level sum over T1-S1 is 27.4 deg, of which T1-T9 is 14.3 and T9-S1 13.1 (round 2 used 14.8). V1's column twists 13.1 deg (high 19.2), so a passive column below would leave the joint 15.8 to 17.8 deg.
check: data/rom.json :: ar_t1_s1.fujimori_t1_l1_direct_deg == 24.9
check: data/rom.json :: ar_t1_s1.fujimori_t1_l1_per_level_sum_deg == 21.4
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[0] == 28.9
check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[1] == 30.9
check: data/rom.json :: ar_t1_s1.round2_figure_deg == 33
check: data/rom.json :: ar_t1_s1.t1_s1_per_level_sum_deg == 27.4
check: data/rom.json :: ar_t1_s1.t1_t9_per_level_sum_deg == 14.3
check: data/rom.json :: ar_t1_s1.t9_s1_per_level_sum_deg == 13.1
check: data/rom.json :: ar_t1_s1.round2_t9_s1_deg == 14.8
check: data/rom.json :: ar_t1_s1.column_v1_each_way_deg == 13.1
check: data/rom.json :: ar_t1_s1.column_v1_each_way_high_deg == 19.2
check: data/rom.json :: ar_t1_s1.twist_joint_needs_each_way_deg[0] == 15.8
check: data/rom.json :: ar_t1_s1.twist_joint_needs_each_way_deg[1] == 17.8
nocheck: Fujimori 2012 is a citation

C65: The rigid block T1-T9 gives up a large share of human motion; the bend figure rests on a compilation, the side bend and twist on in vivo data. `rom.py` -> `data/rom.json` `zones["T1-T9 (rigid block)"]`: 37 deg of forward-back bend (26.7 % of T1-S1), 9.9 deg of side bend each way (26.2 %) and 14.3 deg of twist each way (52.2 %). The forward-back figure sums White and Panjabi Table 2-3's representative values (tag `compilation`: representative values, mostly in vitro, sources not given per value); no in vivo per-level thoracic forward-back figure is in the folder. Side bend (Fujimori's side-bend table) and twist (Fujimori's twist table) are in vivo, supine. The twist joint returns the twist; the bend is not returned.
check: data/rom.json :: zones["T1-T9 (rigid block)"].fe_total_deg.given_up == 37
check: data/rom.json :: zones["T1-T9 (rigid block)"].fe_total_deg.given_up_pct_of_t1_s1 == 26.7
check: data/rom.json :: zones["T1-T9 (rigid block)"].lb_each_way_deg.given_up == 9.9
check: data/rom.json :: zones["T1-T9 (rigid block)"].lb_each_way_deg.given_up_pct_of_t1_s1 == 26.2
check: data/rom.json :: zones["T1-T9 (rigid block)"].ar_each_way_deg.given_up == 14.3
check: data/rom.json :: zones["T1-T9 (rigid block)"].ar_each_way_deg.given_up_pct_of_t1_s1 == 52.2
check: data/rom.json :: zones["T1-T9 (rigid block)"].fe_total_deg.tags[0] == "compilation"
check: data/rom.json :: zones["T1-T9 (rigid block)"].lb_each_way_deg.tags[0] == "primary"
check: data/rom.json :: zones["T1-T9 (rigid block)"].ar_each_way_deg.tags[0] == "primary"
check: data/rom.json :: junction_fe_basis.in_vivo_per_level_data_in_folder == false

C66: Round 2's range targets differ from this round's literature values by more than 25 % in 14 of 37 rows. `rom.py` -> `data/rom.json` `differences_from_round2`: round 2's junction forward-back totals are 45 % (T9/10), 60 % (T10/11), 68.3 % (T11/12) and 65 % (T12/L1) under White and Panjabi Table 2-3's representative values, a compilation (tag `compilation`: representative values, mostly in vitro, sources not given per value), not an in vivo measurement; round 2's own junction figures (Morita) are `fetch-summary`, so at the junction neither side is in vivo data read in the original. Its lumbar side bend is 43.3 % over at L4/5 and 73.3 % over at L5/S1, against in vivo values (`primary`, Pearcy and Tibrewal). The T9/10 forward-back total is 6 deg (`compilation`). These are the junction ranges whose stops set the floor in C3.
check: len(data/rom.json :: differences_from_round2) == 37
check: data/rom.json :: differences_from_round2[0].pct == -45.0
check: data/rom.json :: differences_from_round2[3].pct == -60.0
check: data/rom.json :: differences_from_round2[6].pct == -68.3
check: data/rom.json :: differences_from_round2[9].pct == -65.0
check: data/rom.json :: differences_from_round2[28].pct == 43.3
check: data/rom.json :: differences_from_round2[33].pct == 73.3
check: data/rom.json :: in_vivo.fe_total_deg["T9/10"].value == 6
check: data/rom.json :: in_vivo.fe_total_deg["T9/10"].tag == "compilation"
check: data/rom.json :: differences_from_round2[0].literature_tag == "compilation"
check: data/rom.json :: differences_from_round2[28].literature_tag == "primary"
check: data/rom.json :: v1_target.fe_total_deg["T9/10"].tag == "fetch-summary"
nocheck: 14 is the count of over_25pct true in differences_from_round2 (counted by test reading, not a stored key); 25 % is the differences_rule threshold

C67: V1 covers walking side bend but not walking twist on its free levels. `rom.py` -> `data/rom.json` `walking.v1`: the three free levels give 12.6 deg of side bend each way against the gait model's 8.92 deg p95 (covers); they give 4.0 deg of twist each way (7.6 high) against 12.68 to 13.87 deg in the model (does not cover). So the walking twist the model asks for needs the twist joint, not only the free levels. Human thorax-pelvis twist in walking is 7.65 deg each way at 1.4 m/s (`fetch-summary`); `rom-table.md` prints the same 7.65.
check: data/rom.json :: walking.v1.side_each_way_deg == 12.6
check: data/rom.json :: walking.v1.model_side_p95_max_deg == 8.92
check: data/rom.json :: walking.v1.covers_model_side_p95 == true
check: data/rom.json :: walking.v1.twist_each_way_free_levels_deg == 4.0
check: data/rom.json :: walking.v1.twist_each_way_free_levels_high_deg == 7.6
check: data/rom.json :: walking.v1.model_twist_p95_range_deg[0] == 12.68
check: data/rom.json :: walking.v1.model_twist_p95_range_deg[1] == 13.87
check: data/rom.json :: walking.v1.covers_model_twist_p95_with_free_levels_only == false
check: data/rom.json :: walking.in_vivo.thorax_pelvis_round2.each_way_deg["1.4 m/s"] == 7.65
check: data/rom.json :: walking.in_vivo.thorax_pelvis_round2.tag == "fetch-summary"
nocheck: 1.4 m/s is the gait speed named in the key

## F. Test plan

C68: The test plan's numbers come from the detail, spring set and materials files. `bom.py` -> `data/bom.json` `test_plan`, `test-plan.md`: the rig squeezes a cup at 2941 N standing (`detail.json` J6, the same in every case of C59), expects a friction torque of 5.29 to 7.76 N m at a friction coefficient of 0.15 to 0.22, and runs a wear test of one million cycles (277.8 h at 1 Hz) on Ertalyte TX, where 16.08 um per million cycles predicts a retension every 331000 cycles. The test triple by stock fit is T10/11 to T12/L1. The Stage 1 spring unit is the L3/4 side-bend centring cartridge, `DSC 15.0x5.2x0.70 BR` discs stacked `19s x 1p`, rate 102.3 N/mm (from `spring_set.json`). The twist drive line states 43.97 N m factored and 29.31 N m unfactored, with the factor of 1.5 named.
check: data/bom.json :: test_plan.squeeze_standing_n == 2941
check: data/bom.json :: test_plan.friction_torque_expected_nm[0] == 5.29
check: data/bom.json :: test_plan.friction_torque_expected_nm[1] == 7.76
check: data/bom.json :: test_plan.mu_range[0] == 0.15
check: data/bom.json :: test_plan.mu_range[1] == 0.22
check: data/bom.json :: test_plan.wear_cycles == 1000000
check: data/bom.json :: test_plan.wear_hours_at_1hz == 277.8
check: data/bom.json :: test_plan.wear_um_per_1e6 == 16.08
check: data/bom.json :: test_plan.retension_cycles_at_predicted_wear == 331000
check: data/bom.json :: test_plan.triple_by_stock_fit[0] == "T10/11"
check: data/bom.json :: test_plan.stage1_unit.level == "L3/4"
check: data/bom.json :: test_plan.stage1_unit.axis == "lb"
check: data/bom.json :: test_plan.stage1_unit.unit == "centring_cartridge"
check: data/bom.json :: test_plan.stage1_unit.part_no == "DSC 15.0x5.2x0.70 BR"
check: data/bom.json :: test_plan.stage1_unit.stack == "19s x 1p"
check: data/bom.json :: test_plan.stage1_unit.rate == 102.3
check: data/bom.json :: test_plan.twist.drive_torque_nm == 43.97
check: data/bom.json :: test_plan.twist.drive_torque_unfactored_nm == 29.31
check: data/bom.json :: test_plan.twist.drive_factor == 1.5
nocheck: 1 Hz is the cycle rate in the key name wear_hours_at_1hz

## Sources

C69: Nothing from a maker was read in the original, and only one primary-tagged material property exists. `materials.py` -> `data/materials.json` `tag_counts_props`: of the material properties 84 are `fetch-summary`, 12 `unsourced`, 1 `primary` and 1 derived. All 164 spring catalogue rows are `fetch-summary` (`spring_catalogue.json` `n_rows`). The bearing catalogue's `6805` row is `fetch-summary`. The proxy refused direct downloads from every maker host tried (HTTP 403: nsk, skf, schaeffler, kaydon, misumi, ntn, koyo, mcmaster, rs-online, spirol, hpceurope, Mitsubishi Chemical).
check: data/materials.json :: tag_counts_props["fetch-summary"] == 84
check: data/materials.json :: tag_counts_props.unsourced == 12
check: data/materials.json :: tag_counts_props.primary == 1
check: data/materials.json :: tag_counts_props.derived == 1
check: data/spring_catalogue.json :: n_rows == 164
check: data/bearing_catalogue.json :: deep_groove[2].tag == "fetch-summary"
nocheck: HTTP 403 and the host list are from sources/bearings.md, springs.md and materials.md

C70: Every verdict above that depends on an input tagged other than primary, by topic. Springs: every rate, free length, solid height and price (`fetch-summary`); spring life at `10^7` cycles (not read: G5 spring life not shown); glass and steel leaf strain limits (`unsourced`, recalled). Pivot: POM long-term 10 MPa (round 2, [design, unsourced]); POM-C 11.18 / 11.66 MPa (`fetch-summary` plus derived creep factor 0.486); Ertalyte TX and PEEK allowables (`borrowed` from POM's route); wear rates (derived from fetch-summary, steel counterface, not anodised aluminium); peak limit 100 / 1.5 MPa (`unsourced`). Aluminium: 6061 typical yield 276 MPa (`fetch-summary`, not for design) and minimum 240 MPa (`unsourced`), which now sets the end plate thickness (C51). Cable: 4 mm 7x19 break load 8.34 kN (`fetch-summary`). Twist: `6805` ratings (`fetch-summary`), on which the joint's Promising result rests (C75), the housing fit table (`fetch-summary`), ISO 286 deviations and the shaft fit (`unsourced`), the hollow shaft's bore (16 mm [design]), the thin-section moment rule (`unsourced`), the cable twist rating 180 deg per m (`unsourced`), walking thorax-pelvis twist 7.2 to 7.65 deg (`fetch-summary`). Range: thoracic forward-back totals T1/2 to T12/L1, the junction included (`compilation`, White and Panjabi Table 2-3, mostly in vitro), on which the literature basis's junction shares, the stop floor (C3) and the rigid block's forward-back loss (C65) rest; every flexion/extension split (lumbar: round 2's shares, `unsourced`; thoracic: 60/40 [design]); lumbar forward-back split (`fetch-summary` V1 target) and T1-T9 extension (`unsourced`).
nocheck: 60/40 is the thoracic flexion share 0.6 and its complement (rom.json junction_fe_basis.flex_ext_split.junction)
check: data/materials.json :: k_pom.value == 0.486
check: data/materials.json :: cable.steel_7x19.mbl_kn["4.0"] == 8.34
check: data/materials.json :: materials.al_6061_t6.yield_mpa.value == 276
check: data/materials.json :: materials.al_6061_t6.yield_mpa_min.value == 240
check: data/materials.json :: pivot_cup_verdict[1].long_term_allow_mpa == 11.18
check: data/materials.json :: pivot_cup_verdict[0].long_term_allow_mpa == 11.66
check: data/detail.json :: pivot_pressure_new.pom_long_term_r2_mpa == 10
check: data/twist_choice.json :: recommended.drive.sheaf.rating_deg_per_m_unsourced == 180
check: data/twist_choice.json :: recommended.shaft.bore_mm == 16
check: data/twist_design.json :: range.walking_human_each_way_deg[0] == 7.2
check: data/twist_design.json :: range.walking_human_each_way_deg[1] == 7.65
check: data/rom.json :: zones["T1-T9 (rigid block)"].ext_deg.tags[0] == "unsourced"
nocheck: 100 / 1.5 MPa is the peak criterion in springs.json recommended.summary gates text; 4 mm is the cable size key; ISO 286 is a standard's name
nocheck: 6061 is the alloy designation

C71: Several of the ticket's Inputs were not delivered. Papers named in the job and absent from Joe's folder (`inputs/literature/index.md`, "Named in the job but not in the folder"): Morita 2013, Fujii 2007, Huthwelker 2023, Luu 2021, and Pearcy, Portek and Shepherd 1984 (the per-level lumbar flexion and extension split, so that split stays unsourced). Xia 2010 (the lumbar twist axis) is cited but absent. Maker data the ticket asked for (Misumi springs and bearings, INA thin-section, POM and urethane data sheets) was not fetched as PDF: the proxy refused every maker host (C69). Of 39 files in the folder, most hold no spine data.
nocheck: names and years are citations; 39 is the file count stated in inputs/literature/index.md
nocheck: citation years Morita 2013, Fujii 2007, Huthwelker 2023, Luu 2021, Pearcy 1984, Xia 2010

## Gates and the Promising tests

C72: The lead column as detailed fails the ticket's gates in both buildable cases; the gates are computed in `lead_column.py` -> `data/lead_column.json` `cases.<case>.gates`. G1: FAIL on the cup pocket depth (C55). G2: dead band 3.815 deg without springs and 0.07777 deg with the stock set, against the `1e-6` deg bar inside memo 123's signed bound; only the ring (0.0) passes. G3: pass (no glue per level). G4: FAIL in every case on the canal (gap -1.17 mm), the spinous stop pads over the back bosses (8 of 9 levels, up to 2.09 mm) and the tendon bosses (17.9 mm out against 10); with the stock set, 4 levels have no spring unit that fits. G5: FAIL on the cable bend radius (5 mouths); with the stock set also on spring life (not shown). Pivot pressure passes on the chosen PET-P cup (C62), on a `borrowed` allowable. Nod fails without springs and with the stock set (C61). Where the computed gates are narrower than the ticket's text (none of these turns a fail into a pass, since G4 and G5 fail anyway): G4's tendon-boss item allows a boss up to 10 mm outside the bone (a [design] route allowance) where the ticket says inside the fitted outline, and no skin check is computed for the column's own parts; G5's items are checked against ratings that are not sourced as the ticket asks (cable break load `fetch-summary`, cup allowables `fetch-summary` or `borrowed`, end-plate minimum yield `unsourced`, print limits round 2's `fetch-summary`, UHMW stop pads `fetch-summary`), so a G5 item that passes here passes on those ratings, not on sourced ones.
check: data/bom.json :: gates.G1.result == "FAIL"
check: data/lead_column.json :: cases.no_springs.gates.G2.value_deg == 3.815
check: data/lead_column.json :: cases.no_springs.gates.G2.pass == false
check: data/lead_column.json :: cases.stock_that_fits.gates.G2.pass == false
check: data/lead_column.json :: cases.stock_that_fits.round2_basis.g2.dead_band_deg == 0.07777
check: data/lead_column.json :: cases.ring_reference.gates.G2.pass == true
check: data/lead_column.json :: cases.ring_reference.round2_basis.g2.dead_band_deg == 0.0
check: data/lead_column.json :: cases.no_springs.gates.promising_part_a.items.G3 == true
check: data/lead_column.json :: cases.no_springs.gates.G4.pass == false
check: data/lead_column.json :: cases.stock_that_fits.gates.G4.pass == false
check: data/lead_column.json :: cases.ring_reference.gates.G4.pass == false
check: data/lead_column.json :: cases.no_springs.gates.G4.column_failing[0] == "canal"
check: data/detail.json :: gates.G4.canal.least_gap_mm == -1.17
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.n_overlapping == 8
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.n_levels == 9
check: data/detail.json :: gates.G4.stop_pads_vs_back_bosses.largest_overlap_mm == 2.09
check: data/detail.json :: gates.G4.tendon_bosses.largest_protrusion_mm == 17.9
check: data/detail.json :: clearances.boss_max_mm == 10
check: len(data/lead_column.json :: cases.stock_that_fits.gates.G4.springs.levels_not_fitting) == 4
check: data/lead_column.json :: cases.no_springs.gates.G5.failing[0] == "cable_bend_radius"
check: data/detail.json :: gates.G5.cable_bend_radius.mouths_failing == 5
check: data/lead_column.json :: cases.stock_that_fits.gates.G5.failing[1] == "spring life"
check: data/lead_column.json :: cases.stock_that_fits.gates.G5.cups_passing[0] == "PET-P Ertalyte TX"
check: data/lead_column.json :: cases.no_springs.gates.nod.pass == false
check: data/lead_column.json :: cases.stock_that_fits.gates.nod.pass == false
check: data/materials.json :: pivot_cup_verdict[4].tag == "borrowed"

C73: The twist joint's own gates, computed with the items the earlier "all pass" left out. `twist_fit.py` -> `data/twist_choice.json` `gates`: G1 pass, with the sleeve's two seats cut from both ends (55.0 mm against a 40 mm reach) and their coaxiality waiting on adr-0022 T3 (C43); G2 null (the column's gate; the facets leave 1.61 deg of play); G3 pass on the words (one retainer compound in one sleeve). G4 as the ticket writes it ("Inside the fitted vertebra outlines on the real outline (not diameters), the body, and under the skin over the spinous row"; `gates.G4_as_written`, inside = within 1 mm [design], the meshes' stated accuracy): FAIL, because the housing stands 10.5 mm outside the bone outline, the shaft is outside the vertebral bodies for 70.0 of its 77 mm (inside for 7.0) and the sleeve reaches 12.25 mm into the canal; the least failing margin is 9.5 mm, so the 1 mm choice does not decide it; only "under the skin" passes (skin 37.0 mm). G4 with the block reshaped (`gates.G4_with_block_reshaped`): pass on skin (37.0 mm), visibility behind the spinous/transverse envelope and rib clearance (1.94 mm). That reading crosses the ticket's Negotiable item "departures from the fitted vertebra shapes (cost: visible difference under the skin)"; its cost: 0.0 mm of visible difference under the skin from the housing by the visibility check, the canal (unused in this robot; the wiring runs through the shaft bore), and 20.8 mL of cage room inside the cage. It needs Joe's acceptance. G5 as written ("within its sourced rating"): not shown (null), because the bearing ratings are `fetch-summary`; on them G5 passes (static factor 1.60 against 1.5, so a rating 6 % lower fails; shaft 77.5 MPa against 226.7 with the factored twist, C41). Open items listed beside the gates, with numbers and not gated: the wiring twist rate, 427 deg per m against a recalled 180 deg per m (clamps 182.8 mm apart would meet it); the spinous row's jog, 26.82 mm at full twist and 9.03 mm at 10 deg. The `open` list has 8 items.
check: data/twist_choice.json :: gates.G1.pass == true
check: data/twist_choice.json :: gates.G1.sleeve_bores.seats_end_to_end_mm == 55.0
check: data/twist_choice.json :: gates.G1.sleeve_bores.pocket_reach_mm == 40
check: data/twist_choice.json :: gates.G2.pass == null
check: data/twist_choice.json :: recommended.anti_twist_below.totals.a_play_each_way_deg == 1.61
check: data/twist_choice.json :: gates.G3.pass == true
check: data/twist_choice.json :: gates.G4.pass == false
check: data/twist_choice.json :: gates.G4_as_written.pass == false
check: data/twist_choice.json :: gates.G4_as_written.items.inside_fitted_vertebra_outline.value_mm == 10.5
check: data/twist_choice.json :: gates.G4_as_written.items.inside_fitted_vertebra_outline.limit_mm == 1
check: data/twist_choice.json :: gates.G4_as_written.items.inside_the_body.value_mm == 70.0
check: data/twist_choice.json :: gates.G4_as_written.items.inside_the_body.inside_body_mm == 7.0
check: data/twist_choice.json :: gates.G4_as_written.items.inside_the_body.shaft_length_mm == 77
check: data/twist_choice.json :: gates.G4_as_written.items.clear_of_the_canal.value_mm == 12.25
check: data/twist_choice.json :: gates.G4_as_written.items.under_the_skin_over_the_spinous_row.pass == true
check: data/twist_choice.json :: gates.G4_as_written.least_failing_margin_mm == 9.5
check: data/twist_choice.json :: gates.G4_with_block_reshaped.pass == true
check: data/twist_choice.json :: gates.G4_with_block_reshaped.values.skin_offset_5mm == 37.0
check: data/twist_choice.json :: gates.G4_with_block_reshaped.values.rib_clearance_other_piece_1mm == 1.94
check: data/twist_choice.json :: gates.G4_with_block_reshaped.cost.visible_difference_under_skin_from_housing_mm == 0.0
check: data/twist_choice.json :: gates.G4_with_block_reshaped.cost.cage_volume_ml == 20.8
check: data/twist_choice.json :: gates.G4_with_block_reshaped.cost.canal_used_mm == 12.25
check: data/twist_choice.json :: gates.G5_as_written.pass == null
check: data/twist_choice.json :: gates.G5.pass == true
check: data/twist_choice.json :: gates.G5.rating_sourced == false
check: data/twist_choice.json :: gates.G5.s0_margin_pct == 6
check: data/twist_choice.json :: recommended.shaft.von_mises_with_factored_twist_mpa == 77.5
check: data/twist_choice.json :: recommended.shaft.allow_mpa == 226.7
check: data/twist_choice.json :: level_table[0].s0 == 1.60
check: data/twist_choice.json :: gates.open_items.wiring_twist_rate.value_deg_per_m_each_way == 427
check: data/twist_choice.json :: gates.open_items.wiring_twist_rate.rating_deg_per_m == 180
check: data/twist_choice.json :: gates.open_items.wiring_twist_rate.clamp_spacing_needed_mm == 182.8
check: data/twist_choice.json :: gates.open_items.jog.full_range_mm == 26.82
check: data/twist_choice.json :: gates.open_items.jog.at_10deg_mm == 9.03
check: len(data/twist_choice.json :: open) == 8
nocheck: 10 deg is the twist angle named in the key at_10deg_mm; 1.5 is the s0 bar in gates.G5.criterion text

C74: The ticket's part A Promising test is not met, by any case. `lead_column.py` -> `data/lead_column.json` `cases.<case>.gates.promising_part_a` (the ticket's criterion: with the lead column, G1 to G5 pass, every level's unloaded share within 25 % of its in-vivo share, every hold of record 0049 below 5.4 deg and 16 mm, nod within 3.0 deg governing and 1.0 deg in walking): `pass` is false without springs and with the stock set, which each fail 7 of the items (G1, G2, G4, G5, the reference, nod, share), and false for the ring reference, which fails 5 (G1, G4, G5, the reference, share). The not-buildable couple (C10) would still miss the reference (16.54 mm against 16) and the cables (2.84 against 4.0).
check: data/lead_column.json :: cases.no_springs.gates.promising_part_a.pass == false
check: data/lead_column.json :: cases.stock_that_fits.gates.promising_part_a.pass == false
check: data/lead_column.json :: cases.ring_reference.gates.promising_part_a.pass == false
check: len(data/lead_column.json :: cases.no_springs.gates.promising_part_a.failing) == 7
check: len(data/lead_column.json :: cases.stock_that_fits.gates.promising_part_a.failing) == 7
check: len(data/lead_column.json :: cases.ring_reference.gates.promising_part_a.failing) == 5
check: data/springs.json :: constants.share_gate_fraction.value == 0.25
check: data/springs.json :: constants.reference_redistribution_deg.value == 5.4
check: data/springs.json :: constants.reference_chest_shift_mm.value == 16
check: data/springs.json :: constants.nod_governing_max_deg.value == 3.0
check: data/springs.json :: constants.nod_walk_max_deg.value == 1.0
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.worst_chest_shift_mm == 16.54
check: data/spring_set.json :: hypothetical.couple_required_rates_1200.round2_basis.cable_factor_min == 2.84
check: data/springs.json :: constants.cable_factor_min.value == 4.0

C75: The ticket's twist-joint Promising test is not met as written; it is met only if Joe accepts the reshaped block and the bearing rating is confirmed from the maker's table. `twist_fit.py` -> `data/twist_choice.json` `gates.promising`: as written it fails on G4 as written (the housing 10.5 mm outside the bone outline, the shaft inside the vertebral bodies for 7.0 of its 77 mm, the sleeve 12.25 mm into the canal; C73) and on G5, which rests on `fetch-summary` bearing ratings (NSK product pages; the ticket asks for sourced ratings): the static factor is 1.60 against 1.5, so a static rating 6 % lower would fail it. With G4 read with the block reshaped (a Negotiable crossing, costed in C73) and G5 on the fetch-summary ratings, every item passes (`pass_if_reshaped_block_accepted_and_rating_confirmed` true): the joint works over the full 30.9 deg each way; G1 and G3 pass and G2 is the column's gate (null); the ribs at 9 ride with the upper piece (`rib9_handled` true); the spinous row is handled by a 41.625 cubic mm cut; only stock bearings (`6805-2RS`) are needed; T8/9 keeps the Frozen wording as this package reads it (C36).
check: data/twist_choice.json :: gates.promising.pass == false
check: data/twist_choice.json :: gates.promising.pass_if_reshaped_block_accepted_and_rating_confirmed == true
check: data/twist_choice.json :: gates.promising.fails_as_written_on[0] == "G4 as written"
check: data/twist_choice.json :: gates.promising.fails_as_written_on[1] == "G5 on sourced ratings (not shown)"
check: data/twist_choice.json :: gates.G4_as_written.items.inside_fitted_vertebra_outline.value_mm == 10.5
check: data/twist_choice.json :: gates.G4_as_written.items.inside_the_body.inside_body_mm == 7.0
check: data/twist_choice.json :: gates.G4_as_written.items.inside_the_body.shaft_length_mm == 77
check: data/twist_choice.json :: gates.G4_as_written.items.clear_of_the_canal.value_mm == 12.25
check: data/twist_choice.json :: gates.promising.full_range_each_way_deg == 30.9
check: data/twist_choice.json :: gates.promising.G1_to_G5.G2 == null
check: data/twist_choice.json :: gates.promising.rib9_handled == true
check: data/twist_choice.json :: gates.promising.spinous_row_handled == true
check: data/twist_choice.json :: gates.promising.spinous_cut_mm3 == 41.625
check: data/twist_choice.json :: gates.promising.stock_bearings == true
check: data/twist_choice.json :: gates.promising.bearing_tag[0] == "fetch-summary"
check: data/twist_choice.json :: level_table[0].s0 == 1.60
check: data/twist_choice.json :: level_table[0].s0 / 1.5 - 1 == 0.06
nocheck: 9 is the rib number; the 1.5 bar is gates.G5.criterion text

## My own limits

C76: What this claims file does not cover. The squeeze and pivot pressure of the lead column as detailed come from one evaluation (C59 to C63); the earlier figures, 2782 N (round 2) and 2848 N (A1 springs on round 2's levers), stay in C15 and C48 as history. The J6 preload was searched with the ring (C46, C59) and was not re-searched for a column without it. Friction is in the column solver only through the friction sweep (C7); spring axial stiffness is absent. The slider page was checked in node and photographed in headless chromium (C4). The rib cuts carry about plus or minus 30 % from the voxel size (C38). No result here was checked against a built part.
check: data/springs.json :: reference.round2_basis.standing_tendon_squeeze_n == 2782
check: data/springs.json :: recommended.summary.standing_N_pivot_largest_n == 2848
nocheck: plus or minus 30 % is twist_choice.json open[6] text

## Added in review round 1

C77: The package runs without round 2's tree. `r2_manifest.py` -> `r2/MANIFEST.json`: the 15 round 2 files the scripts and tests import or read at run time (5 modules, 8 data files, one input and round 2's claims) are vendored under `package/r2/` in round 2's own layout, byte for byte (no copy edited, every copy's sha256 equal to its source's); every script and test reaches them through `scripts/r2path.py` only. An open-file trace over every entry point, the full `twist_fit.py` and the tests opened no file under another goal's folder. With round 2's tree removed from a copy of the repo, the tests and three entry points run (reported in this round's hand-off, not in a json key). Rerunning every entry point after the repoint changed no number in any data file.
check: r2/MANIFEST.json :: n_files == 15
check: r2/MANIFEST.json :: files[0].identical == true
check: r2/MANIFEST.json :: schema == "dg-007-r2-manifest/1"
nocheck: 5, 8 and one are counts of the manifest's rows by folder (tests/test_r2_vendor.py checks the rows); "round 1" names the review
