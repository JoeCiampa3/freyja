# dg-013-spine-construction: claims

Numbered claims, one per paragraph, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it and ends with machine-readable lines `check: <file under package/> :: <key path> == <value>` (the value as cited, at its cited precision; `tests/test_claims.py` evaluates every line). `nocheck:` says why a number has no key.

How to rerun, from the repo root, in this order (runtimes and inputs in `package/README.md`): `search.py`, `layouts.py`, `mouths.py`, `final.py`, `loadpath.py`, `ears.py`, `extras.py`, `figures.py`. All of them need the bone and body meshes in `package/inputs/meshes/` (git-ignored; the export carries them through `--include`).

Names. "Round 3" is dg-007's column as detailed (memo 124): six 4 mm cables per level in printed bosses of 5.5 mm radius, front levers at 0.57 of the back. A "lever" is the distance from a level's pivot to a cable. "Reach" is the furthest point of a boss surface from the bone meshes (T8 to sacrum), in 3D. The "lead layout" is `data/final.json`: the same six 4 mm cables, each bush seated in an ear of the aluminium end plate instead of a printed boss, with the levers moved in.

Method limits that apply to every claim. The bone is the fitted BodyParts3D skeleton (memo 112), not a drawn machine vertebra. The skin is the body mesh posed by the committed linear-blend skin (`data/skeleton/spine_skin.json`), which moves the back skin with the bone and has no soft-tissue bulge. Loads come from round 3's solver (`r3/package/scripts`, vendored r2): first-order statics, rigid parts except cables, no friction except where a claim says so. Every catalogue number is `fetch-summary` or `maker-extract` as tagged in `data/layouts.json :: cables`. Nothing here was built or measured.

## A. The scorer reproduces round 3

C1: Round 3's canal cut comes back exactly: the worst back bush cuts 1.17 mm into the canal (`layouts.py`, candidate `r3`). Its cable factor is 4.63 and its peak pivot load 3695 N, as round 3 reported.
check: data/layouts.json :: candidates.r3.geometry.least_canal_gap_mm == -1.17
check: data/layouts.json :: candidates.r3.loads.cable_factor_min == 4.63
check: data/layouts.json :: candidates.r3.loads.peak_pivot_load_n == 3695

C2: Round 3's worst boss reach is 18.5 mm on this scorer against the 17.9 mm round 3 printed. The difference is the sampling: this scorer walks the whole tube every 1.5 mm, round 3 measured three stations.
check: data/layouts.json :: candidates.r3.geometry.worst_reach_mm == 18.5
nocheck: 17.9 is round 3's figure (dg-007 detail.json, the ticket); 1.5 is conlib.STATION

C3: Round 3's cable mouths and stop pads come back as round 3 reported: 5 flares without room and 8 of 9 spinous pads overlapping the back bosses, by up to 2.09 mm (`mouths.py`, candidate `r3`).
check: data/mouths.json :: candidates.r3.n_flares_not_fitting == 5
check: data/mouths.json :: candidates.r3.pads.n_overlapping == 8
check: data/mouths.json :: candidates.r3.pads.largest_overlap_mm == 2.09
nocheck: 9 is the number of levels

## B. Joe's two questions

C4: The cables are not at one distance from the axis at every vertebra, but the upper levers do not shrink with the bone. Round 3's back lever is 33.5 mm at T9/10 and 48.8 mm at L4/5; as a share of the vertebra's body depth it is 1.14 at T9/10, peaks at 1.39 at L1/2 and is 1.29 at L4/5 (`extras.py`). The worst reach is at L1 and L2, not at the top.
check: data/extras.json :: levers[0].back.round3_mm == 33.5
check: data/extras.json :: levers[7].back.round3_mm == 48.8
check: data/extras.json :: levers[0].back.round3_share == 1.14
check: data/extras.json :: levers[4].back.round3_share == 1.39
check: data/extras.json :: levers[7].back.round3_share == 1.29

C5: No boss meets the back skin. With round 3's layout the nearest boss surface is 11.3 mm from the skin (L3, bent forward and to the side, every level on its stop); the bar is 5 mm (adr-0007 shell). The bone itself is closer to the back skin than any boss: 5.4 mm at L3's spinous process against 11.8 mm for L3's bosses, upright (`layouts.py`, `extras.py`).
check: data/layouts.json :: candidates.r3.skin.least_gap_mm == 11.3
check: data/extras.json :: skin.L3.bone_to_back_skin_mm == 5.4
check: data/extras.json :: skin.L3.round3_boss_to_skin_mm == 11.8
nocheck: 5 is conlib.SHELL (adr-0007)

C6: The part of round 3's bosses that stands beyond the 10 mm allowance is 0.031 litres in total (`extras.py`, Monte Carlo, 4000 points per boss piece). That is the whole cost to Harmonia of leaving round 3 as drawn.
check: data/extras.json :: volume.round3_print55.beyond_10mm_l == 0.031
check: data/extras.json :: volume.n_mc_per_piece == 4000
nocheck: 10 is the ticket's allowance

## C. What can and cannot bring the bosses inside 10 mm

C7: Slimmer bosses alone do not do it. Round 3's levers with an 8 mm metal tube in place of the printed boss still reach 17.0 mm (`layouts.py`, candidate `r3_slim`).
check: data/layouts.json :: candidates.r3_slim.geometry.worst_reach_mm == 17.0

C8: Printed bosses cannot meet the reach and the canal together at the back. The search (`search.py`, 0.25 mm grid, least move from round 3) finds no back position for the 5.5 mm printed boss at 10 mm: L3/4 is in conflict and the best try still cuts 0.31 mm into the canal. Moving the printed bosses in anyway (candidate `print_in`) leaves no front-to-back ratio that works and a cable factor of 3.71, under the bar of 4.
check: data/search.json :: rows[0].kind == "print55"
check: data/search.json :: rows[0].feasible_all_levels == false
check: data/search.json :: rows[0].least_canal_gap_mm == -0.31
check: data/layouts.json :: candidates.print_in.no_admissible_ratio == true
check: data/layouts.json :: candidates.print_in.loads.cable_factor_min == 3.71
nocheck: 5.5 and 10 and 4 are round 3's boss radius, the allowance and the cable bar

C9: With the bush in a plate ear (4 mm radius of metal at each mouth, bare lined cable between) the same search finds a back position at every level at 10 mm, provided the back mouths of the top three levels are plain radiused holes without a bush (kind `ear40u`). With a bush at every mouth (`ear40`) it misses by 0.04 mm at two vertebrae.
check: data/search.json :: rows[36].kind == "ear40u"
check: data/search.json :: rows[36].feasible_all_levels == true
check: data/search.json :: rows[24].kind == "ear40"
check: data/search.json :: rows[24].vertebrae_over_mm.L1 == 0.04
nocheck: 4 and 10 are the ear radius and the allowance; "top three" is T9/10, T10/11, T11/12 (KINDS.ear40u.r_metal_by_level)

C10: Spreading the back pair wider does not help: at 12 and 15 mm half-spacing the printed boss still has a level in conflict (`search.py` rows 1 and 2).
check: data/search.json :: rows[1].pair_half_spacing_mm == 12
check: data/search.json :: rows[1].feasible_all_levels == false
check: data/search.json :: rows[2].pair_half_spacing_mm == 15
check: data/search.json :: rows[2].feasible_all_levels == false

C11: Thinner cable is not worth it. On 3.18 mm cable the layout passes the reach but keeps only 0.44 of round 3's forward-back stiffness at its worst level and its cable factor is 3.96, under the bar; two 2.38 mm cables per position keep 0.52 with a factor of 4.34 (`layouts.py`, candidates `ears3`, `ears2x2`).
check: data/layouts.json :: candidates.ears3.stiffness_kept.least_forward_back == 0.44
check: data/layouts.json :: candidates.ears3.loads.cable_factor_min == 3.96
check: data/layouts.json :: candidates.ears2x2.stiffness_kept.least_forward_back == 0.52
check: data/layouts.json :: candidates.ears2x2.loads.cable_factor_min == 4.34

## D. The lead layout

C12: The lead layout (`final.py`) stays inside the allowance everywhere: worst reach 9.97 mm, least canal wall 1.03 mm (bar 1.0), nearest boss to the skin 18.9 mm at any limit pose. No boss volume lies beyond 10 mm.
check: data/final.json :: layout.geometry.worst_reach_mm == 9.97
check: data/final.json :: layout.geometry.least_canal_gap_mm == 1.03
check: data/final.json :: layout.skin.least_gap_mm == 18.9
check: data/final.json :: layout.geometry.S1_pass == true
check: data/final.json :: layout.geometry.S3_pass == true
check: data/extras.json :: volume.lead.beyond_10mm_l == 0.000
nocheck: 1.0 and 10 are the canal wall bar and the allowance

C13: It carries record 0049's loads with the cable factor exactly on the bar: 4.00 against 4.0 (front pair). There is no margin: the repair that makes the cable mouths fit was stopped by this bar, and the first run of `final.py`, without the bar in the repair rule, ended at 3.92.
check: data/final.json :: layout.loads.cable_factor_min == 4.00
check: data/final.json :: layout.loads.S5_pass == true
check: data/final.json :: first_run_without_cable_rule.cable_factor_min == 3.92

C14: The price is stiffness. One front-to-back ratio of 0.44 replaces round 3's 0.57, and the cables' stiffness in forward-back bending falls to between 0.67 and 0.98 of round 3's (worst at L4/5), in side bending to between 0.75 and 0.87 (`final.py`; stiffness taken as cable area times lever squared).
check: data/final.json :: layout.rho == 0.44
check: data/final.json :: layout.stiffness_kept.least_forward_back == 0.67
check: data/final.json :: layout.stiffness_kept.forward_back[0] == 0.98
check: data/final.json :: layout.stiffness_kept.least_side == 0.75
check: data/final.json :: layout.stiffness_kept.side[8] == 0.87
nocheck: 0.57 is round 3's ratio (detail.json levers.rho)

C15: Two more millimetres of allowance buy most of it back. At 12 mm the same construction keeps at least 0.84 of round 3's forward-back stiffness at every level, at 14 mm at least 0.88 (`layouts.py`, `by_allowance.ears4`).
check: data/layouts.json :: by_allowance.ears4.12.forward_back_kept[7] == 0.84
check: data/layouts.json :: by_allowance.ears4.14.forward_back_kept[7] == 0.88

C16: Cable mouths. Counting the two flares on one vertebra against the cable run they share (this run's "sum rule"), every flare of the lead layout has room; round 3's layout has 5 short on the same rule. On round 3's own rule (each flare gets half the run) the lead layout still has 3 short, against round 3's 5. The largest cable kink is 21.1 degrees against round 3's 26.0.
check: data/final.json :: mouths.sum_rule.n_not_fitting == 0
check: data/mouths.json :: candidates.r3.sum_rule.n_not_fitting == 5
check: data/final.json :: mouths.n_flares_not_fitting == 3
check: data/final.json :: mouths.largest_kink_deg == 21.1
check: data/mouths.json :: candidates.r3.largest_kink_deg == 26.0

C17: Stop pads. The spinous pad backing still overlaps the back ears at 7 of 9 levels, but by 0.59 mm instead of 2.09 mm; a backing 1.2 mm narrower clears it (not checked for strength).
check: data/final.json :: mouths.pads.n_overlapping == 7
check: data/final.json :: mouths.pads.largest_overlap_mm == 0.59
nocheck: 9 levels; 2.09 is checked in C3; 1.2 is twice the overlap, rounded up, a proposal

## E. The vertebra's own load path

C18: A vertebra does not have to pass the column's 121 to 214 N m through its plates and tube. Each level's moment is carried by its cables and stops; what crosses one vertebra is pivot friction, the difference between the stops above and below, and the cable mouth forces. The upper bound of that sum is 39.2 N m for round 3 (L5) and 39.0 N m for the lead layout (L1), 58.8 and 58.4 N m with the 1.5 factor (`loadpath.py`, friction coefficient 0.22).
check: data/loadpath.json :: candidates.r3.worst_total_nm == 39.2
check: data/loadpath.json :: candidates.final.worst_total_nm == 39.0
check: data/loadpath.json :: candidates.r3.worst_total_factored_nm == 58.8
check: data/loadpath.json :: candidates.final.worst_total_factored_nm == 58.4
check: data/loadpath.json :: candidates.final.constants.mu == 0.22
check: data/loadpath.json :: candidates.final.level_design_moments_nm[0] == 121
check: data/loadpath.json :: candidates.final.level_design_moments_nm[2] == 214
nocheck: 1.5 is the ticket's factor (constants.factor)

C19: Friction is the largest part: 18 to 23 N m of the lead layout's bound. The pivot bench's phase A measures that coefficient, so the bench result sizes this joint.
check: data/loadpath.json :: candidates.final.rows[7].friction_nm == 18
check: data/loadpath.json :: candidates.final.rows[3].friction_nm == 23

C20: The CAD session's clamp of four M3 screws (50 N m, from its log) covers the unfactored bound and misses the factored one; the unclamped plate-tube-plate stack (26 N m) and the centre tube in bending (24 N m) cover neither.
check: data/loadpath.json :: candidates.final.capacity_nm.stack_4xM3 == 50
check: data/loadpath.json :: candidates.final.capacity_nm.stack_unclamped_at_worst == 26
check: data/loadpath.json :: candidates.final.capacity_nm.tube_bending_at_worst == 24

C21: Four M3 screws do not fit above L3 at all. Counting positions inside the body outline, clear of the pivot seat and the cable holes, 12 of the 18 plate faces fit fewer than four, and the smallest fits 1 (`ears.py`). The vertebrae from T9 to L2 need a joint that is not screws through the plate.
check: len(data/ears.json :: plates_under_4_m3) == 12
check: len(data/ears.json :: plates) == 18
check: data/ears.json :: least_m3_positions == 1

## F. Can the ears be made as flat plate arms

C22: Front and side ears: yes. Every front arm is at least 8.2 mm wide and under 32 MPa; 35 of 36 side arms are at least 6 mm wide and all are under 158 MPa, against a limit of 184 MPa (`ears.py`; the mouth force is taken square to the arm, the worst direction).
check: data/ears.json :: by_group.front.least_arm_width_mm == 8.2
check: data/ears.json :: by_group.front.largest_bending_mpa == 32
check: data/ears.json :: by_group.side.n_not_fitting == 1
check: data/ears.json :: by_group.side.largest_bending_mpa == 158
check: data/ears.json :: design.limit_mpa == 184
check: data/ears.json :: design.arm_min_mm == 6
nocheck: 35 of 36 is n - n_not_fitting

C23: Back ears: not shown. A flat 5 mm arm has to pass round the canal. Keeping 2 mm of the allowance spare, 8 of 36 back arms have no path 6 mm wide. Using the whole 10 mm every arm has one (least 6.3 mm), but the two at L1/2 are then over the bending limit on the worst-direction bound (up to 318 MPa). The back ears need a thicker or bridged arm at those places; this run did not design it.
check: data/ears.json :: by_group.back.n_not_fitting == 8
check: data/ears.json :: at_full_allowance_10mm.by_group.back.n_not_fitting == 0
check: data/ears.json :: at_full_allowance_10mm.by_group.back.least_arm_width_mm == 6.3
check: data/ears.json :: at_full_allowance_10mm.by_group.back.n_not_strong == 2
check: data/ears.json :: at_full_allowance_10mm.by_group.back.largest_bending_mpa == 318
check: data/ears.json :: design.arm_reach_mm == 8
nocheck: 5 is the plate thickness, 2 = 10 - 8, 36 is n

## G. Side effects on the drive (memo 137)

C24: If the pelvis shafts keep memo 137's rule (sector radius equal to the L5/S1 lever), the lead layout shrinks the front sector from 25.9 to 18.2 mm, so the front cable pulls 1.42 times as hard for the same shaft torque and wraps a radius of 4.6 cable diameters instead of 6.5. The back sector goes from 45.4 to 41.4 mm (pull 1.10 times) and the side from 33.4 to 31.1 mm (1.07 times). Cable travel over the full forward bend falls from 43.9 to 39.3 mm (`extras.py`; a scaling of memo 137's numbers, not a rerun).
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_mm == 25.9
check: data/extras.json :: drive.sector_at_l5s1.front.lead_radius_mm == 18.2
check: data/extras.json :: drive.sector_at_l5s1.front.pull_for_same_torque_ratio == 1.42
check: data/extras.json :: drive.sector_at_l5s1.front.lead_radius_over_d == 4.6
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_over_d == 6.5
check: data/extras.json :: drive.sector_at_l5s1.back.round3_radius_mm == 45.4
check: data/extras.json :: drive.sector_at_l5s1.back.lead_radius_mm == 41.4
check: data/extras.json :: drive.sector_at_l5s1.back.pull_for_same_torque_ratio == 1.10
check: data/extras.json :: drive.sector_at_l5s1.side.round3_radius_mm == 33.4
check: data/extras.json :: drive.sector_at_l5s1.side.lead_radius_mm == 31.1
check: data/extras.json :: drive.sector_at_l5s1.side.pull_for_same_torque_ratio == 1.07
check: data/extras.json :: drive.travel.round3.back_flex_mm == 43.9
check: data/extras.json :: drive.travel.lead.back_flex_mm == 39.3

## H. Verdict against the ticket's words

C25: Promising in part. One layout, differing by level, stays within 10 mm of the bone, clears the skin at every limit pose, keeps the canal clear and carries record 0049's loads at the cable bar (C12, C13). Three things stand between it and a design Joe can build: the back ears are not shown makeable as flat arms (C23), the vertebrae from T9 to L2 have no plate-to-plate joint (C21), and the cable bar has no margin (C13).
nocheck: a summary of C12, C13, C21, C23; 10 is the allowance
