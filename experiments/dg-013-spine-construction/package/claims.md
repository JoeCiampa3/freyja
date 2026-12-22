# dg-013-spine-construction: claims

Numbered claims, one per paragraph, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it and ends with machine-readable lines `check: <file under package/> :: <key path> == <value>` (the value as cited, at its cited precision; `tests/test_claims.py` evaluates every line). `nocheck:` says why a number has no key.

How to rerun, from the repo root, in this order (runtimes and inputs in `package/README.md`): `search.py`, `layouts.py`, `mouths.py`, `final.py`, `loadpath.py`, `ears.py`, `extras.py`, `round2.py`, `spacing.py`, `frontier.py`, `figures.py`. All of them need the bone and body meshes in `package/inputs/meshes/` (git-ignored; the export carries them through `--include`).

Names. "Round 3" is dg-007's column as detailed (memo 124): six 4 mm cables per level in printed bosses of 5.5 mm radius, front levers at 0.57 of the back. A "lever" is the distance from a level's pivot to a cable. "Reach" is the furthest point of a boss surface from the bone meshes (T8 to sacrum), in 3D. A "plate ear" is an ear of the aluminium end plate that holds a cable mouth, with only the lined cable between a vertebra's two plates. The ear kinds: `bush55` an 8 mm plain bush with 1.5 mm of aluminium round it (radius 5.5 mm), `bush50` the same with 1.0 mm (radius 5.0 mm), `liner40` no bush, the 6 mm liner in a bored ear with a 1.0 mm wall (radius 4.0 mm). Each comes two ways: "trimmed", the ear cut flat towards the canal so the 1.0 mm canal wall is measured from the bush or bore (round 3's rule), and "round" (suffix `r`), the ear left round and the canal wall measured from the ear's outer face. All ear walls are `[design]` values of this run; none is strength-checked. "Passes" without more means reach, canal and cable factor together, the ticket's words.

Changed after review 1. The first submission's lead layout (`data/final.json`, kinds `ear40` and `ear40u`) drew an 8 mm bush in an ear of 4.0 mm radius, which is no wall at all. That was an error. Every claim that rested on it is withdrawn; `round2.py` reruns the search with real walls, the back pair's spacing free per level and the allowance swept from 10 to 14 mm, and sections C to F below are rewritten on its output. `final.json` is kept only as the record of the first run.

Changed after review 2. `round2.py` solved three back spacings and joined only one; review 2 found a thin-walled bushed ear that passes at 10 mm among the ones it dropped. `spacing.py` joins every feasible back spacing, scores both ear conventions (trimmed and round), and picks on flares and pads as well. Sections C to H are rewritten on `spacing.json` and `frontier.json`; `round2.json` is cited only for the 13 and 14 mm rows.

Method limits that apply to every claim. The bone is the fitted BodyParts3D skeleton (memo 112), not a drawn machine vertebra. The skin is the body mesh posed by the committed linear-blend skin (`data/skeleton/spine_skin.json`), which moves the back skin with the bone and has no soft-tissue bulge. Loads come from round 3's solver (`r3/package/scripts`, vendored r2): first-order statics, rigid parts except cables, no friction except where a claim says so. Every catalogue number is `fetch-summary` or `maker-extract` as tagged in `data/layouts.json :: cables`. Nothing here was built or measured.

## A. The scorer reproduces round 3

C1: Round 3's canal cut comes back exactly: the worst back bush cuts 1.17 mm into the canal (`layouts.py`, candidate `r3`). Its cable factor is 4.63 and its peak pivot load 3695 N, as round 3 reported.
check: data/layouts.json :: candidates.r3.geometry.least_canal_gap_mm == -1.17
check: data/layouts.json :: candidates.r3.loads.cable_factor_min == 4.63
check: data/layouts.json :: candidates.r3.loads.peak_pivot_load_n == 3695

C2: Round 3's worst boss reach is 18.5 mm on this scorer against the 17.9 mm round 3 printed. The 0.6 mm difference is not explained: review 1 showed that sampling round 3's three stations on this scorer still gives 18.4 mm. The baseline is this scorer's 18.5 mm throughout.
check: data/layouts.json :: candidates.r3.geometry.worst_reach_mm == 18.5
nocheck: 17.9 is round 3's figure (the ticket); 0.6 = 18.5 - 17.9; 18.4 is review 1's rerun (reviews/review-1.md), not in the package data

C3: Round 3's cable mouths and stop pads come back as round 3 reported: 5 flares without room and 8 of 9 spinous pads overlapping the back bosses, by up to 2.09 mm (`mouths.py`, candidate `r3`).
check: data/mouths.json :: candidates.r3.n_flares_not_fitting == 5
check: data/mouths.json :: candidates.r3.pads.n_overlapping == 8
check: data/mouths.json :: candidates.r3.pads.largest_overlap_mm == 2.09
nocheck: 9 is the number of levels

## B. Joe's two questions

C4: The cables are not at one distance from the axis at every vertebra. Round 3's back lever is 33.5 mm at T9/10 and 48.8 mm at L4/5, so the upper levers are shorter (L5/S1, at 45.4 mm, is the one exception to the trend); as a share of the vertebra's body depth the back lever is 1.14 at T9/10, 1.39 at L1/2 and 1.29 at L4/5 (`extras.py`). The upper levels are not the worst. The largest reach is at L2, 18.5 mm, which is 0.58 of L2's body depth; at T9 the largest is 13.4 mm, 0.44 of its body.
check: data/extras.json :: levers[0].back.round3_mm == 33.5
check: data/extras.json :: levers[7].back.round3_mm == 48.8
check: data/extras.json :: levers[0].back.round3_share == 1.14
check: data/extras.json :: levers[4].back.round3_share == 1.39
check: data/extras.json :: levers[7].back.round3_share == 1.29
check: data/layouts.json :: candidates.r3.geometry.reach.L2.front.reach_mm == 18.5
check: data/layouts.json :: candidates.r3.geometry.reach.L2.front.share_of_body == 0.58
check: data/layouts.json :: candidates.r3.geometry.reach.T9.side.reach_mm == 13.4
check: data/layouts.json :: candidates.r3.geometry.reach.T9.side.share_of_body == 0.44
check: data/extras.json :: levers[8].back.round3_mm == 45.4

C5: No boss meets the back skin. With round 3's layout the nearest boss surface is 11.3 mm from the skin (L3, bent forward and to the side, every level on its stop); the bar is 5 mm (adr-0007 shell). The bone itself is closer to the back skin than any boss: 5.4 mm at L3's spinous process against 11.8 mm for L3's bosses, upright (`layouts.py`, `extras.py`). Limit: the skin is a linear-blend model with no soft-tissue bulge.
check: data/layouts.json :: candidates.r3.skin.least_gap_mm == 11.3
check: data/extras.json :: skin.L3.bone_to_back_skin_mm == 5.4
check: data/extras.json :: skin.L3.round3_boss_to_skin_mm == 11.8
nocheck: 5 is conlib.SHELL (adr-0007)

C6: The solid volume of round 3's bosses that stands beyond the 10 mm allowance is 0.031 litres (`extras.py`, Monte Carlo, 4000 points per boss piece; boss cylinders only, no flanges). If Harmonia instead has to move the whole allowance out, each extra millimetre over the column costs about 0.14 litres: 0.136 litres from 10 to 11 mm and 0.273 from 10 to 12 (`frontier.py`, T8 to the top of the sacrum, within 80 mm of the mid-line).
check: data/extras.json :: volume.round3_print55.beyond_10mm_l == 0.031
check: data/extras.json :: volume.n_mc_per_piece == 4000
check: data/frontier.json :: shell_volume_l.11 == 0.136
check: data/frontier.json :: shell_volume_l.12 == 0.273
nocheck: 10 is the ticket's allowance; 0.14 is 0.136 rounded; 80 is conlib.field's lateral cut

## C. What it takes to bring the bosses in

C7: Slimmer bosses alone do not do it. Round 3's levers with a bare 8 mm tube in place of the printed boss still reach 17.0 mm (`layouts.py`, candidate `r3_slim`). The cables have to move in.
check: data/layouts.json :: candidates.r3_slim.geometry.worst_reach_mm == 17.0

C8: The smallest allowance at which one layout meets reach, canal (1.0 mm) and cable factor (4.0) together depends on the ear's wall (`spacing.py`, allowances 10, 11, 12 mm, four back spacings each, every admissible ratio). Round 3's printed boss: 12 mm. Bush with a 1.5 mm wall: 11 mm trimmed, 12 mm round. Bush with a 1.0 mm wall: 10 mm trimmed, 11 mm round. No bush: 10 mm either way. The search is a least-move heuristic from round 3's levers on four spacings, not exhaustive: a smaller allowance is not excluded for a layout it did not try.
check: data/spacing.json :: summary.print55.smallest_allowance_mm == 12
check: data/spacing.json :: summary.bush55.smallest_allowance_mm == 11
check: data/spacing.json :: summary.bush55r.smallest_allowance_mm == 12
check: data/spacing.json :: summary.bush50.smallest_allowance_mm == 10
check: data/spacing.json :: summary.bush50r.smallest_allowance_mm == 11
check: data/spacing.json :: summary.liner40.smallest_allowance_mm == 10
check: data/spacing.json :: summary.liner40r.smallest_allowance_mm == 10
nocheck: 1.0, 4.0, 1.5 are the canal wall, the cable bar and the ear walls; "four" is per-level plus uniform 9, 11, 13 mm

C9: Where a construction fails at 10 mm, this is why. The 1.5 mm trimmed ear has layouts inside 10 mm with the canal clear, but its best cable factor is 3.80, under 4.0: the cables sit too close to the pivots. Left round, neither bushed ear has any admissible layout at 10 mm (the 1.5 mm one has no feasible back position at all: its geometric floor at the back is 10.0 mm). The printed boss has a back position but no admissible joined layout at 10 or 11 mm.
check: data/spacing.json :: kinds.bush55.by_allowance.10.best_cable_factor == 3.80
check: data/spacing.json :: kinds.bush55.by_allowance.10.n_admissible == 6
check: data/spacing.json :: kinds.bush55r.by_allowance.10.n_back_spacings_feasible == 0
check: data/spacing.json :: kinds.bush55r.floor.worst_mm == 10.0
check: data/spacing.json :: kinds.bush50r.by_allowance.10.n_admissible == 0
check: data/spacing.json :: kinds.print55.by_allowance.10.n_admissible == 0
check: data/spacing.json :: kinds.print55.by_allowance.11.n_admissible == 0
nocheck: 1.5, 4.0, 10, 11 are the wall, the cable bar and allowances

C10: Thinner cable was not tested with real walls. The first submission's numbers (3.18 mm cable: 0.44 of round 3's stiffness kept, factor 3.96; two 2.38 mm cables: 0.52, factor 4.34; `layouts.py`, candidates `ears3`, `ears2x2`) were scored with the wall-less ear and with the doubled mouths not modelled. They say nothing reliable either way.
check: data/layouts.json :: candidates.ears3.stiffness_kept.least_forward_back == 0.44
check: data/layouts.json :: candidates.ears3.loads.cable_factor_min == 3.96
check: data/layouts.json :: candidates.ears2x2.stiffness_kept.least_forward_back == 0.52
check: data/layouts.json :: candidates.ears2x2.loads.cable_factor_min == 4.34

## D. The options, each at its smallest allowance

C11: Inside 10 mm, thin wall (`frontier.json`, pick `thin_bushed_10`: bush, 1.0 mm wall, ear trimmed at the canal, back pair 13 mm apart each side of the mid-line). Reach 9.90 mm, canal 1.13 mm, cable factor 4.04, skin 15.7 mm. It keeps 0.57 of round 3's forward-back cable stiffness at its worst level and 0.72 in side bending. The cable margin is under 1 per cent, and the breaking load behind it is a web summary with no allowance for the end fitting.
check: data/frontier.json :: picks.thin_bushed_10.worst_reach_mm == 9.90
check: data/frontier.json :: picks.thin_bushed_10.least_canal_gap_mm == 1.13
check: data/frontier.json :: picks.thin_bushed_10.cable_factor_min == 4.035
check: data/frontier.json :: picks.thin_bushed_10.skin_least_gap_mm == 15.7
check: data/frontier.json :: picks.thin_bushed_10.least_forward_back_kept == 0.57
check: data/frontier.json :: picks.thin_bushed_10.least_side_kept == 0.72
check: data/frontier.json :: picks.thin_bushed_10.levers_mm.back_pair_half_spacing[0] == 13
nocheck: 4.04 is 4.035 rounded; "under 1 per cent" is 4.035 against 4.0; 10 and 1.0 are the allowance and the wall

C12: Inside 10 mm, no bush (pick `bushless_10`: liner in a bored ear, 1.0 mm wall, ear round). Reach 9.95 mm, canal 1.00 mm, cable factor 4.07, skin 15.9 mm, stiffness kept 0.64 forward-back and 0.75 sideways. Nothing in this package shows a PTFE liner bearing straight on an aluminium bore survives the mouth force.
check: data/frontier.json :: picks.bushless_10.worst_reach_mm == 9.95
check: data/frontier.json :: picks.bushless_10.least_canal_gap_mm == 1.00
check: data/frontier.json :: picks.bushless_10.cable_factor_min == 4.07
check: data/frontier.json :: picks.bushless_10.skin_least_gap_mm == 15.9
check: data/frontier.json :: picks.bushless_10.least_forward_back_kept == 0.64
check: data/frontier.json :: picks.bushless_10.least_side_kept == 0.75
nocheck: 10 and 1.0 are the allowance and the wall

C13: At 12 mm, sturdy ear (pick `sturdy_12`: bush, 1.5 mm wall, ear left round). Reach 11.98 mm, canal 1.04 mm from the ear's outer face, cable factor 4.37, skin 12.9 mm, stiffness kept 0.67 forward-back and 0.84 sideways. Its boss volume beyond 10 mm is 0.001 litres. Per vertebra it needs between 11.0 mm (T11) and 12.0 mm (L3).
check: data/frontier.json :: picks.sturdy_12.worst_reach_mm == 11.98
check: data/frontier.json :: picks.sturdy_12.least_canal_gap_mm == 1.04
check: data/frontier.json :: picks.sturdy_12.cable_factor_min == 4.37
check: data/frontier.json :: picks.sturdy_12.skin_least_gap_mm == 12.9
check: data/frontier.json :: picks.sturdy_12.least_forward_back_kept == 0.67
check: data/frontier.json :: picks.sturdy_12.least_side_kept == 0.84
check: data/frontier.json :: picks.sturdy_12.boss_volume_beyond_10mm_l == 0.001
check: data/frontier.json :: picks.sturdy_12.reach_by_vertebra_mm.T11 == 11.0
check: data/frontier.json :: picks.sturdy_12.reach_by_vertebra_mm.L3 == 12.0
nocheck: 12, 10 and 1.5 are allowances and the wall

C14: At 12 mm, round 3's printed boss (pick `printed_12`): reach 11.97 mm, cable factor 4.17, stiffness kept 0.63, skin 14.9 mm. Per vertebra it needs between 11.1 mm (T11) and 12.0 mm (sacrum).
check: data/frontier.json :: picks.printed_12.worst_reach_mm == 11.97
check: data/frontier.json :: picks.printed_12.cable_factor_min == 4.17
check: data/frontier.json :: picks.printed_12.least_forward_back_kept == 0.63
check: data/frontier.json :: picks.printed_12.skin_least_gap_mm == 14.9
check: data/frontier.json :: picks.printed_12.reach_by_vertebra_mm.T11 == 11.1
check: data/frontier.json :: picks.printed_12.reach_by_vertebra_mm.S == 12.0
nocheck: 12 is the allowance

C15: More allowance buys stiffness and cable margin. From `round2.json` (one back spacing, 9 mm, trimmed 1.5 mm ear): at least 0.74 of round 3's forward-back stiffness at 12 mm, 0.82 at 13 mm and 0.86 at 14 mm, with cable factors of 4.37, 4.58 and 4.63.
check: data/round2.json :: kinds.bush55.by_allowance.12.least_forward_back_kept == 0.74
check: data/round2.json :: kinds.bush55.by_allowance.13.least_forward_back_kept == 0.82
check: data/round2.json :: kinds.bush55.by_allowance.14.least_forward_back_kept == 0.86
check: data/round2.json :: kinds.bush55.by_allowance.12.cable_factor_min == 4.37
check: data/round2.json :: kinds.bush55.by_allowance.13.cable_factor_min == 4.58
check: data/round2.json :: kinds.bush55.by_allowance.14.cable_factor_min == 4.63
nocheck: 9 and 1.5 are the spacing and wall of those rows

## E. What is still not solved on any of them

C16: Cable mouths (S6, the approved rule: each flare gets half the vertebra's cable run). All five picks have 3 flares without room, against round 3's 5. The first submission's "sum rule" is withdrawn as a pass criterion.
check: data/frontier.json :: picks.thin_bushed_10.flares_short_half_rule == 3
check: data/frontier.json :: picks.bushless_10.flares_short_half_rule == 3
check: data/frontier.json :: picks.bushed_trimmed_11.flares_short_half_rule == 3
check: data/frontier.json :: picks.sturdy_12.flares_short_half_rule == 3
check: data/frontier.json :: picks.printed_12.flares_short_half_rule == 3
check: data/mouths.json :: candidates.r3.n_flares_not_fitting == 5

C17: The mouth's bell is in none of the reach numbers above, nor in round 3's. A cable that leaves a mouth at a kink needs a flared guide of depth Rc (1 - cos kink) for its 50 mm bend radius: up to 4.7 mm on the sturdy pick. Counted as a bell the same depth all round each mouth, an overestimate, the worst reach becomes 13.7 mm on the thin-walled 10 mm pick, 13.1 mm on the bushless one, 15.3 mm on the sturdy 12 mm pick and 13.0 mm on the printed one. A bell that opens only where the cable bears would add less; that needs the guide drawn.
check: data/frontier.json :: picks.sturdy_12.largest_bell_mm == 4.7
check: data/frontier.json :: picks.thin_bushed_10.worst_reach_with_bell_mm == 13.7
check: data/frontier.json :: picks.bushless_10.worst_reach_with_bell_mm == 13.1
check: data/frontier.json :: picks.sturdy_12.worst_reach_with_bell_mm == 15.3
check: data/frontier.json :: picks.printed_12.worst_reach_with_bell_mm == 13.0
nocheck: 50 is the bend radius (25 cable diameters); 10 and 12 are allowances

C18: Stop pads. The overlap between the spinous pad backing and the back bosses (8 of 9 levels, 2.09 mm in round 3) comes from the back pair sitting 9 mm each side of the mid-line. Every pick has the pair at 11 or 13 mm and no overlap at any level.
check: data/mouths.json :: candidates.r3.pads.n_overlapping == 8
check: data/frontier.json :: picks.thin_bushed_10.pads_overlapping == 0
check: data/frontier.json :: picks.bushless_10.pads_overlapping == 0
check: data/frontier.json :: picks.bushed_trimmed_11.pads_overlapping == 0
check: data/frontier.json :: picks.sturdy_12.pads_overlapping == 0
check: data/frontier.json :: picks.printed_12.pads_overlapping == 0
check: data/frontier.json :: picks.bushless_10.levers_mm.back_pair_half_spacing[0] == 11
check: data/frontier.json :: picks.sturdy_12.levers_mm.back_pair_half_spacing[0] == 13
nocheck: 9 levels, 9 mm spacing and 2.09 are round 3's (C3)

C19: Ear arms on the sturdy 12 mm pick (`frontier.py` calling `ears.py`; the arm is the flat 5 mm strap from the pivot seat to the ear ring, and the ring itself is in the reach measure). If the arm's edge may use the whole 12 mm, every one of the 108 arms has a path at least 8.9 mm wide and stays under 166 MPa on the worst-direction bound, against 184 MPa. Keeping 2 mm spare, every arm still has a path at least 6.3 mm wide but two back arms are over the limit (392 MPa). The thin-walled 10 mm picks were not checked this way.
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.least_arm_width_mm == 8.9
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.largest_bending_mpa == 166
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.n_not_strong == 0
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.side.n_not_strong == 0
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.front.n_not_strong == 0
check: data/frontier.json :: ears_bushed.by_group.back.least_arm_width_mm == 6.3
check: data/frontier.json :: ears_bushed.by_group.back.n_not_strong == 2
check: data/frontier.json :: ears_bushed.by_group.back.largest_bending_mpa == 392
check: data/ears.json :: design.limit_mpa == 184
nocheck: 108 = 3 groups of 36; 5 is the plate; 12, 2 and 10 are the allowance and the spare

C20: Head nod. Round 3's solver also gives a head-nod check, which round 3 itself fails (walking, 95th percentile, 1.78 degrees with the joint friction sealed). Every pick fails it by more: 2.74 degrees on the sturdy 12 mm pick, 3.77 on the thin-walled 10 mm pick. Moving the cables in makes this open item worse.
check: data/layouts.json :: candidates.r3.loads.nod.walk_p95_sealed_deg == 1.78
check: data/frontier.json :: picks.sturdy_12.nod.walk_p95_sealed_deg == 2.74
check: data/frontier.json :: picks.thin_bushed_10.nod.walk_p95_sealed_deg == 3.77
check: data/layouts.json :: candidates.r3.loads.nod.pass == false
nocheck: 95 is the percentile; 10 and 12 are allowances

## F. The vertebra's own load path

C21: A vertebra does not have to pass the column's 121 to 214 N m through its plates and tube in bending. Each level's moment is carried by its cables and stops; what crosses one vertebra in the bending planes is pivot friction, the difference between the stops above and below, and the cable mouth forces. For T10 to L5 on round 3's layout that sum is at most 39.2 N m (L5), 58.8 N m with the 1.5 factor (`loadpath.py`, friction coefficient 0.22, which is the bench's pass bar, not a measurement). Not computed: T9 and the sacrum, the twist torque through the facets (20.3 N m factored, record 0056 B4, about the long axis), the couple from sideways pivot shear, and twist cases. The picks were not rerun in the package; review 2 got 38.2 to 40.3 N m on round 2's.
check: data/loadpath.json :: candidates.r3.worst_total_nm == 39.2
check: data/loadpath.json :: candidates.r3.worst_total_factored_nm == 58.8
check: data/loadpath.json :: candidates.r3.constants.mu == 0.22
check: data/loadpath.json :: candidates.r3.level_design_moments_nm[0] == 121
check: data/loadpath.json :: candidates.r3.level_design_moments_nm[2] == 214
check: len(data/loadpath.json :: candidates.r3.rows) == 8
nocheck: 1.5 is the ticket's factor; 20.3 is record 0056 B4 and 38.2, 40.3 are review 2's figures (reviews/review-2.md)

C22: Pivot friction is 17 to 22 N m of that sum at each vertebra, the largest part everywhere except L5, where the stops' difference (17.0 N m) just exceeds it (16.7 N m). The pivot bench's phase A measures the friction coefficient, so the bench result sizes this joint.
check: data/loadpath.json :: candidates.r3.rows[7].friction_nm == 16.7
check: data/loadpath.json :: candidates.r3.rows[7].stops_nm == 17.0
check: data/loadpath.json :: candidates.r3.rows[0].friction_nm == 22
nocheck: 17 is 16.7 rounded

C23: The CAD session's clamp of four M3 screws (50 N m, the CAD log's figure, not recomputed) covers the unfactored sum and misses the factored one; the unclamped plate-tube-plate stack (19 N m at round 3's worst vertebra) and the centre tube in bending (27 N m) cover neither.
check: data/loadpath.json :: candidates.r3.capacity_nm.stack_4xM3 == 50
check: data/loadpath.json :: candidates.r3.capacity_nm.stack_unclamped_at_worst == 19
check: data/loadpath.json :: candidates.r3.capacity_nm.tube_bending_at_worst == 27

C24: Four M3 screws do not fit in the plates from T9 to L2. Counting positions inside the body outline, clear of the pivot seat and the cable holes, the greedy count finds fewer than four on 12 of the 18 plate faces and only 1 on the smallest (`ears.py` rules on the sturdy pick). The greedy count is one high: review 2's exact search finds 11 faces short, every face from T9/10 to L1/2 and the upper face of L2/3. Those vertebrae need a joint that is not four screws through the plate.
check: len(data/frontier.json :: ears_bushed.plates_under_4_m3) == 12
check: data/frontier.json :: ears_bushed.n_plates == 18
check: data/frontier.json :: ears_bushed.least_m3_positions == 1
nocheck: 11 is review 2's exact count

## G. Side effects on the drive (memo 137) and the L4/5 bench

C25: If the pelvis shafts keep memo 137's rule (sector radius equal to the L5/S1 lever), the sturdy 12 mm pick shrinks the front sector from 25.9 to 19.4 mm, the back from 45.4 to 39.6 mm and the side from 33.4 to 31.6 mm. For the same shaft torque the front cable then pulls 1.33 times as hard and its sector radius is 4.9 cable diameters instead of 6.5. This is a scaling of memo 137's numbers; its solver was not rerun, and the side cable's angle and the bearing loads (the rest of the ticket's problem 7) were not recomputed.
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_mm == 25.9
check: data/frontier.json :: picks.sturdy_12.levers_mm.front[8] == 19.4
check: data/extras.json :: drive.sector_at_l5s1.back.round3_radius_mm == 45.4
check: data/frontier.json :: picks.sturdy_12.levers_mm.back[8] == 39.6
check: data/extras.json :: drive.sector_at_l5s1.side.round3_radius_mm == 33.4
check: data/frontier.json :: picks.sturdy_12.levers_mm.side[8] == 31.6
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_mm / data/frontier.json :: picks.sturdy_12.levers_mm.front[8] == 1.33
check: data/frontier.json :: picks.sturdy_12.levers_mm.front[8] / 4 == 4.9
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_over_d == 6.5

C26: The L4/5 pivot bench and record 0056. Accepted record 0056 (D2) draws the bench on round 3's L4/5 levers: back 48.8, front 27.8, side 31.3 mm. Every option in this package that passes moves them, so adopting any of them crosses a frozen record and needs Joe to supersede D2: the sturdy 12 mm pick puts them at 41.2, 20.2 and 29.3 mm, the thin-walled 10 mm pick at 38.5, 18.1 and 27.8 mm. Phase A of the bench (the pivot alone on a centre tie, no cables) does not use the levers and is unchanged. The cable parts of phase B (tubes, bushes, plate outlines) would change.
check: data/extras.json :: levers[7].back.round3_mm == 48.8
check: data/extras.json :: levers[7].front.round3_mm == 27.8
check: data/extras.json :: levers[7].side.round3_mm == 31.3
check: data/frontier.json :: picks.sturdy_12.levers_mm.back[7] == 41.2
check: data/frontier.json :: picks.sturdy_12.levers_mm.front[7] == 20.2
check: data/frontier.json :: picks.sturdy_12.levers_mm.side[7] == 29.3
check: data/frontier.json :: picks.thin_bushed_10.levers_mm.back[7] == 38.5
check: data/frontier.json :: picks.thin_bushed_10.levers_mm.front[7] == 18.1
check: data/frontier.json :: picks.thin_bushed_10.levers_mm.side[7] == 27.8
nocheck: 10 and 12 are allowances

## H. Verdict against the ticket's words

C27: Neither of the ticket's two outcomes holds cleanly. On its words for Promising (inside 10 mm, skin clear, canal clear, record 0049's loads with their factors) two layouts pass: the thin-walled bushed ear (C11) and the bushless ear (C12). Both pass by about 1 per cent on the cable factor, on ear walls of 1.0 mm that are not strength-checked, at 0.57 to 0.64 of round 3's stiffness. On the approved proposal's fuller scorer nothing passes: every layout fails the flare rule (C16), and the bell (C17), the head nod (C20) and the plate joint from T9 to L2 (C23, C24) are open. For the constructions that do not fit in 10 mm the smallest allowance is 12 mm (sturdy ear or printed boss, C13, C14), needed at about 11 to 12 mm at every vertebra, at a cost to Harmonia of 0.001 litres if only the bosses pass the 10 mm line and 0.273 litres if the whole spine allowance moves to 12 mm (C6). Nothing here is ready to build.
nocheck: a summary of the claims it names; the figures are theirs
