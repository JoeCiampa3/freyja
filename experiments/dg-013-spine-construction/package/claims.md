# dg-013-spine-construction: claims

Numbered claims, one per paragraph, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it and ends with machine-readable lines `check: <file under package/> :: <key path> == <value>` (the value as cited, at its cited precision; `tests/test_claims.py` evaluates every line). `nocheck:` says why a number has no key.

How to rerun, from the repo root, in this order (runtimes and inputs in `package/README.md`): `search.py`, `layouts.py`, `mouths.py`, `final.py`, `loadpath.py`, `ears.py`, `extras.py`, `round2.py`, `frontier.py`, `figures.py`. All of them need the bone and body meshes in `package/inputs/meshes/` (git-ignored; the export carries them through `--include`).

Names. "Round 3" is dg-007's column as detailed (memo 124): six 4 mm cables per level in printed bosses of 5.5 mm radius, front levers at 0.57 of the back. A "lever" is the distance from a level's pivot to a cable. "Reach" is the furthest point of a boss surface from the bone meshes (T8 to sacrum), in 3D. A "plate ear" is an ear of the aluminium end plate that holds a cable mouth, with only the lined cable between a vertebra's two plates. "Bushed ear" is kind `bush55` (8 mm plain bush, 1.5 mm of aluminium round it, radius 5.5 mm); "bushless ear" is kind `liner40` (the 6 mm liner in a bored ear, 1.0 mm wall, radius 4.0 mm). "Passes" without more means reach, canal and cable factor together, the ticket's words.

Changed after review 1. The first submission's lead layout (`data/final.json`, kinds `ear40` and `ear40u`) drew an 8 mm bush in an ear of 4.0 mm radius, which is no wall at all. That was an error. Every claim that rested on it is withdrawn; `round2.py` reruns the search with real walls, the back pair's spacing free per level and the allowance swept from 10 to 14 mm, and sections C to F below are rewritten on its output. `final.json` is kept only as the record of the first run.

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

C4: The cables are not at one distance from the axis at every vertebra. Round 3's back lever is 33.5 mm at T9/10 and 48.8 mm at L4/5, so it shrinks with the bone from bottom to top; as a share of the vertebra's body depth it is 1.14 at T9/10, 1.39 at L1/2 and 1.29 at L4/5 (`extras.py`). The upper levels are not the worst: the largest reach is at L2 (18.5 mm).
check: data/extras.json :: levers[0].back.round3_mm == 33.5
check: data/extras.json :: levers[7].back.round3_mm == 48.8
check: data/extras.json :: levers[0].back.round3_share == 1.14
check: data/extras.json :: levers[4].back.round3_share == 1.39
check: data/extras.json :: levers[7].back.round3_share == 1.29
check: data/layouts.json :: candidates.r3.geometry.reach.L2.front.reach_mm == 18.5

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

C8: With real walls, no boss that carries a bush passes at 10 mm. `round2.py` finds, for each construction, the smallest allowance on a 1 mm grid at which one layout meets reach, canal (1.0 mm) and cable factor (4.0) together: 12 mm for round 3's printed boss, 11 mm for a bushed plate ear with either a 1.5 or a 1.0 mm wall, 10 mm only for the bushless ear. The search is a least-move heuristic from round 3's levers, not exhaustive: a smaller allowance is not excluded for a layout it did not try.
check: data/round2.json :: summary.print55.smallest_allowance_reach_canal_cable_mm == 12
check: data/round2.json :: summary.bush55.smallest_allowance_reach_canal_cable_mm == 11
check: data/round2.json :: summary.bush50.smallest_allowance_reach_canal_cable_mm == 11
check: data/round2.json :: summary.liner40.smallest_allowance_reach_canal_cable_mm == 10
nocheck: 1.0, 4.0, 1.5 are the canal wall, the cable bar and the ear wall

C9: What stops the bushed ear at 10 mm is the cable factor, not the geometry. A bushed-ear layout with reach 9.93 mm and the canal clear exists (back pair spacing set per level), but its cables are then so close to the pivots that the factor is 3.80, under 4.0, and it keeps 0.52 of round 3's forward-back stiffness at its worst level. The geometric floor of the back bosses, at the smallest levers the canal allows, is 8.8 mm for both the printed boss and the bushed ear.
check: data/round2.json :: kinds.bush55.by_allowance.10.worst_reach_mm == 9.93
check: data/round2.json :: kinds.bush55.by_allowance.10.passes.canal == true
check: data/round2.json :: kinds.bush55.by_allowance.10.cable_factor_min == 3.80
check: data/round2.json :: kinds.bush55.by_allowance.10.least_forward_back_kept == 0.52
check: data/round2.json :: kinds.bush55.floor.worst_mm == 8.8
check: data/round2.json :: kinds.print55.floor.worst_mm == 8.8

C10: The printed boss at 10 and 11 mm: the back group alone can be placed, but no front-to-back ratio on the grid gives a joined layout inside the allowance with the canal clear (`round2.py`, 0 admissible ratios at both).
check: data/round2.json :: kinds.print55.by_allowance.10.n_admissible_ratios == 0
check: data/round2.json :: kinds.print55.by_allowance.11.n_admissible_ratios == 0
check: data/round2.json :: kinds.print55.by_allowance.10.back_feasible == true

C11: Thinner cable does not rescue 10 mm on the first submission's numbers: 3.18 mm cable keeps 0.44 of round 3's forward-back stiffness with a cable factor of 3.96; two 2.38 mm cables per position keep 0.52 with 4.34 (`layouts.py`, candidates `ears3`, `ears2x2`). Both were scored with the wall-less ear and with the doubled mouths not modelled, so they are indications only; neither was rerun with real walls.
check: data/layouts.json :: candidates.ears3.stiffness_kept.least_forward_back == 0.44
check: data/layouts.json :: candidates.ears3.loads.cable_factor_min == 3.96
check: data/layouts.json :: candidates.ears2x2.stiffness_kept.least_forward_back == 0.52
check: data/layouts.json :: candidates.ears2x2.loads.cable_factor_min == 4.34

## D. The three constructions at their smallest allowance

C12: Bushed plate ear at 11 mm (`frontier.json`, pick `bushed_ear`): worst reach 10.98 mm, canal wall 1.06 mm, cable factor 4.09, nearest boss to the skin 13.1 mm at any limit pose with the mouths grown by their bells. It keeps between 0.68 and 1.05 of round 3's forward-back cable stiffness (worst at L4/5) and between 0.76 and 0.86 in side bending, on one front-to-back ratio of 0.44 in place of 0.57. Its boss volume beyond 10 mm rounds to 0.000 litres.
check: data/frontier.json :: picks.bushed_ear.worst_reach_mm == 10.98
check: data/frontier.json :: picks.bushed_ear.least_canal_gap_mm == 1.06
check: data/frontier.json :: picks.bushed_ear.cable_factor_min == 4.09
check: data/frontier.json :: picks.bushed_ear.skin_least_gap_mm == 13.1
check: data/frontier.json :: picks.bushed_ear.least_forward_back_kept == 0.68
check: data/frontier.json :: picks.bushed_ear.forward_back_kept[0] == 1.05
check: data/frontier.json :: picks.bushed_ear.least_side_kept == 0.76
check: data/frontier.json :: picks.bushed_ear.side_kept[5] == 0.86
check: data/frontier.json :: picks.bushed_ear.rho == 0.44
check: data/frontier.json :: picks.bushed_ear.boss_volume_beyond_10mm_l == 0.000
nocheck: 11 is the pick's allowance; 0.57 is round 3's ratio; 10 the ticket's allowance

C13: Bushless ear at 10 mm (pick `bushless_ear`): reach 9.91 mm, canal 1.03 mm, cable factor 4.03, skin 15.0 mm, stiffness kept from 0.67. It is the only construction found inside 10 mm, and it has almost no margin on reach, canal or cable. Nothing in this package shows a PTFE liner bearing straight on an aluminium bore survives the mouth force; that is unchecked.
check: data/frontier.json :: picks.bushless_ear.worst_reach_mm == 9.91
check: data/frontier.json :: picks.bushless_ear.least_canal_gap_mm == 1.03
check: data/frontier.json :: picks.bushless_ear.cable_factor_min == 4.03
check: data/frontier.json :: picks.bushless_ear.skin_least_gap_mm == 15.0
check: data/frontier.json :: picks.bushless_ear.least_forward_back_kept == 0.67
nocheck: 10 is the allowance

C14: Round 3's printed boss at 12 mm (pick `printed`): reach 12.00 mm, cable factor 4.17, stiffness kept from 0.70, skin 12.1 mm.
check: data/frontier.json :: picks.printed.worst_reach_mm == 12.00
check: data/frontier.json :: picks.printed.cable_factor_min == 4.17
check: data/frontier.json :: picks.printed.least_forward_back_kept == 0.70
check: data/frontier.json :: picks.printed.skin_least_gap_mm == 12.1
nocheck: 12 is the pick's allowance

C15: More allowance buys the stiffness back. The bushed ear keeps at least 0.74 of round 3's forward-back stiffness at 12 mm, 0.82 at 13 mm and 0.86 at 14 mm, with cable factors of 4.37, 4.58 and 4.63.
check: data/round2.json :: kinds.bush55.by_allowance.12.least_forward_back_kept == 0.74
check: data/round2.json :: kinds.bush55.by_allowance.13.least_forward_back_kept == 0.82
check: data/round2.json :: kinds.bush55.by_allowance.14.least_forward_back_kept == 0.86
check: data/round2.json :: kinds.bush55.by_allowance.12.cable_factor_min == 4.37
check: data/round2.json :: kinds.bush55.by_allowance.13.cable_factor_min == 4.58
check: data/round2.json :: kinds.bush55.by_allowance.14.cable_factor_min == 4.63

## E. What is still not solved on any of them

C16: Cable mouths (S6, the approved rule: each flare gets half the vertebra's cable run). Every round 2 layout still has 3 or 4 flares without room, against round 3's 5; the three picks have 3 each. The first submission's "sum rule" is withdrawn as a pass criterion.
check: data/frontier.json :: picks.bushed_ear.flares_short_half_rule == 3
check: data/frontier.json :: picks.bushless_ear.flares_short_half_rule == 3
check: data/frontier.json :: picks.printed.flares_short_half_rule == 3
check: data/mouths.json :: candidates.r3.n_flares_not_fitting == 5
nocheck: "3 or 4" is the range of flares_short_half_rule over round2.json's rows

C17: The mouth's bell is in none of the reach numbers above, nor in round 3's. A cable that leaves a mouth at a kink needs a flared guide of depth Rc (1 - cos kink) for its 50 mm bend radius: up to 3.4 mm on the bushed-ear pick. Counted as a bell the same depth all round each mouth, the bushed ear's worst reach is 13.0 mm instead of 11.0, the bushless ear's 12.1 instead of 9.9 and the printed boss's 13.3 instead of 12.0; no round 2 layout stays inside its own allowance on that measure. A bell that opens only where the cable bears would add less; that needs the guide drawn.
check: data/frontier.json :: picks.bushed_ear.largest_bell_mm == 3.4
check: data/frontier.json :: picks.bushed_ear.worst_reach_with_bell_mm == 13.0
check: data/frontier.json :: picks.bushless_ear.worst_reach_with_bell_mm == 12.1
check: data/frontier.json :: picks.printed.worst_reach_with_bell_mm == 13.3
check: data/round2.json :: summary.bush55.smallest_allowance_with_bell_mm == null
check: data/round2.json :: summary.liner40.smallest_allowance_with_bell_mm == null
check: data/round2.json :: summary.print55.smallest_allowance_with_bell_mm == null
nocheck: 50 is the bend radius (25 cable diameters); 11.0, 9.9, 12.0 are C12 to C14's reaches rounded

C18: Stop pads. With a real 5.5 mm ear the spinous pad backing overlaps the back ears at 8 of 9 levels by 2.09 mm, exactly as in round 3. Moving the cables in does not fix it; the pad backing has to change.
check: data/frontier.json :: picks.bushed_ear.pads_overlapping == 8
check: data/frontier.json :: picks.bushed_ear.pad_largest_overlap_mm == 2.09
nocheck: 9 levels; 5.5 is the ear radius

C19: Back ears as flat arms are not shown makeable. On the bushed-ear pick, keeping 2 mm of the allowance spare, 8 of 36 back arms have no path 6 mm wide round the canal; using the whole 10 mm every arm has one (least 6.3 mm) but two are over the bending limit on the worst-direction bound (329 against 184 MPa). Front and side arms have a path at least 6.2 mm wide and stay under 131 MPa (`frontier.py` calling `ears.py`; the ear ring itself, radius 5.5 mm, is in the reach measure, the arm is the strap from the pivot seat to it).
check: data/frontier.json :: ears_bushed.by_group.back.n_not_fitting == 8
check: data/frontier.json :: ears_bushed.by_group.back.n == 36
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.least_arm_width_mm == 6.3
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.n_not_strong == 2
check: data/frontier.json :: ears_bushed.by_group_at_full_allowance.back.largest_bending_mpa == 329
check: data/frontier.json :: ears_bushed.by_group.side.least_arm_width_mm == 6.2
check: data/frontier.json :: ears_bushed.by_group.side.largest_bending_mpa == 130
check: data/ears.json :: design.limit_mpa == 184
nocheck: 2 = 10 - 8 (ears.ARM_REACH); 6 is ears.ARM_MIN; 131 is 130.3 rounded up; 5.5 the ear radius

## F. The vertebra's own load path

C20: A vertebra does not have to pass the column's 121 to 214 N m through its plates and tube in bending. Each level's moment is carried by its cables and stops; what crosses one vertebra in the bending planes is pivot friction, the difference between the stops above and below, and the cable mouth forces. That sum is at most 39.2 N m for round 3 (L5), 58.8 N m with the 1.5 factor (`loadpath.py`, friction coefficient 0.22). Not in the sum: the twist torque through the facets (20.3 N m factored, record 0056 B4, about the long axis), the couple from sideways pivot shear, and twist cases. The moved-in layouts were not rerun; the first submission's wall-less layout gave 39.0 N m.
check: data/loadpath.json :: candidates.r3.worst_total_nm == 39.2
check: data/loadpath.json :: candidates.r3.worst_total_factored_nm == 58.8
check: data/loadpath.json :: candidates.final.worst_total_nm == 39.0
check: data/loadpath.json :: candidates.final.constants.mu == 0.22
check: data/loadpath.json :: candidates.final.level_design_moments_nm[0] == 121
check: data/loadpath.json :: candidates.final.level_design_moments_nm[2] == 214
nocheck: 1.5 is the ticket's factor; 20.3 is record 0056 B4 as cited by review 1

C21: Friction is the largest part, 17 to 22 N m of round 3's sum at each vertebra. The pivot bench's phase A measures that coefficient, so the bench result sizes this joint.
check: data/loadpath.json :: candidates.r3.rows[7].friction_nm == 17
check: data/loadpath.json :: candidates.r3.rows[0].friction_nm == 22

C22: The CAD session's clamp of four M3 screws (50 N m, the CAD log's figure, not recomputed) covers the unfactored sum and misses the factored one; the unclamped plate-tube-plate stack (19 N m at round 3's worst vertebra) and the centre tube in bending (27 N m) cover neither.
check: data/loadpath.json :: candidates.r3.capacity_nm.stack_4xM3 == 50
check: data/loadpath.json :: candidates.r3.capacity_nm.stack_unclamped_at_worst == 19
check: data/loadpath.json :: candidates.r3.capacity_nm.tube_bending_at_worst == 27

C23: Four M3 screws do not fit in the plates from T9 to L2. Counting positions inside the body outline, clear of the pivot seat and the cable holes, the greedy count finds fewer than four on 12 of the 18 plate faces and only 1 on the smallest (`ears.py` rules on the bushed-ear pick). The count is a lower bound: review 1 found four on one face where it finds three, which makes 11 of 18. Either way every face from T9 to L2 is short, so those vertebrae need a joint that is not screws through the plate.
check: len(data/frontier.json :: ears_bushed.plates_under_4_m3) == 12
check: data/frontier.json :: ears_bushed.n_plates == 18
check: data/frontier.json :: ears_bushed.least_m3_positions == 1
nocheck: 11 is review 1's count

## G. Side effects on the drive (memo 137) and the L4/5 bench

C24: If the pelvis shafts keep memo 137's rule (sector radius equal to the L5/S1 lever), the bushed-ear layout shrinks the front sector from 25.9 to 18.1 mm, the back from 45.4 to 41.2 mm and the side from 33.4 to 30.6 mm. For the same shaft torque the front cable then pulls 1.43 times as hard and wraps 4.5 cable diameters instead of 6.5. This is a scaling of memo 137's numbers; its solver was not rerun, and the side cable's angle and the bearing loads were not recomputed.
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_mm == 25.9
check: data/frontier.json :: picks.bushed_ear.levers_mm.front[8] == 18.1
check: data/extras.json :: drive.sector_at_l5s1.back.round3_radius_mm == 45.4
check: data/frontier.json :: picks.bushed_ear.levers_mm.back[8] == 41.2
check: data/extras.json :: drive.sector_at_l5s1.side.round3_radius_mm == 33.4
check: data/frontier.json :: picks.bushed_ear.levers_mm.side[8] == 30.6
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_mm / data/frontier.json :: picks.bushed_ear.levers_mm.front[8] == 1.43
check: data/frontier.json :: picks.bushed_ear.levers_mm.front[8] / 4 == 4.5
check: data/extras.json :: drive.sector_at_l5s1.front.round3_radius_over_d == 6.5

C25: The L4/5 pivot bench. Record 0056's bench is drawn on round 3's L4/5 levers: back 48.8, front 27.8, side 31.3 mm. Every layout in this package that passes moves them: the bushed ear at 11 mm to 42.4, 18.7 and 28.3 mm, and turns the printed bosses into plate ears. Phase A of the bench (the pivot alone on a centre tie, no cables) does not use the levers and is unchanged. The cable parts of phase B (tubes, bushes, plate outlines with ears) would change if Joe adopts any moved-in layout.
check: data/extras.json :: levers[7].back.round3_mm == 48.8
check: data/extras.json :: levers[7].front.round3_mm == 27.8
check: data/extras.json :: levers[7].side.round3_mm == 31.3
check: data/frontier.json :: picks.bushed_ear.levers_mm.back[7] == 42.4
check: data/frontier.json :: picks.bushed_ear.levers_mm.front[7] == 18.7
check: data/frontier.json :: picks.bushed_ear.levers_mm.side[7] == 28.3
nocheck: 11 is the pick's allowance

## H. Verdict against the ticket's words

C26: Disproven at 10 mm for any boss that carries a bush, with the smallest allowance found: 11 mm for a bushed metal plate ear, 12 mm for the printed boss (C8). The cost to Harmonia is under 0.001 litres if only the bosses pass the 10 mm line (C12) and 0.136 litres per millimetre if the whole allowance moves (C6). A bushless ear meets the ticket's words at 10 mm on paper (C13) but is not shown to work. On every layout the mouth flares (C16), the bell (C17), the stop pads (C18), the back ear arms (C19) and the plate joint from T9 to L2 (C22, C23) are still open, so nothing here is ready to build.
nocheck: a summary of the claims it names; 10, 11, 12 are allowances; 0.001 and 0.136 are C12's and C6's figures
