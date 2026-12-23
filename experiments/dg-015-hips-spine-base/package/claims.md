# dg-015-hips-spine-base: claims

Numbered claims, one per line, `C<n>:` first. Each names the script in this directory that reproduces it and the number it produces.

Frame E: the pelvis's frame, mm, x forward, y left, z up, origin on the hip line at the top of the pelvis; the right hip centre is (0, -87.8, -97.754).
"Slack" is the smallest margin of a layout in mm: 0 or more fits. Rules: 5 mm inside the skin at every sampled hip pose, 5 mm from the reserved lumbar
column over its nine poses, under the chest's lower face, outside the fall rooms, 5 mm between parts, and a pelvis-fixed part above the hip plane except
within 30 mm of the midline `[design]`. "Joint room": a ball kept free at each hip centre. All scripts run from the repo root with the repo's `.venv`;
`scripts/roomfield.py` builds the room's field first (about 2 minutes, cached in the system's temporary folder) and needs the envelope cache
(`python tools/fy envelope cache pull`). In a scratch copy beside the repo the interpreter is `../freyja/.venv/bin/python`. Run times: `roomfield.py` 12 min,
`cases.py` 4 min, `shaftmap.py` 2 min, `refine.py` 15 min, the rest under a minute.

## What the present parts need

C1: An AKE90-8 with its mounting plate has no place in the pelvis and belly with 53.3 mm joint rooms: 0 places of the 6 mm scan with its axis across the body, fore and aft or upright; best -0.8 mm. With a 25 mm drum on it: 0 places, best -8.5 mm. `scripts/roomfield.py` -> `data/slots.json` `pelvis_and_belly["joint room radius 53.3, floor plane"]`.
C2: The same motor's places grow only when the joint rooms shrink: with its plate, upright, 7 places at 45 mm, 90 at 35 mm, 901 with none; with plate and drum 0 at 45 mm (best -4.1), 3 at 35 mm (best +2.2), 327 with none. Same file, keys `joint room radius 45.0 | 35.0 | 0.0, floor plane`.
C3: Smaller motors have room at 53.3 mm joint rooms: an RI85 in its housing (91 x 56) 24 places (8 across the body, 16 upright, best +3.3 mm); an RO60 lite kit in a housing taken as 80 x 30 `[estimate]` 1264 places (232, 448, 584; best +15.7); two such kits on one shaft, 80 x 48 `[estimate]`, 316 places. Same file.
C4: The spine's forward-back drive as a flat cable stage (one AKE90-8, pulley arc of radius 20 n + 2 mm) misses alone by 25.6 mm at 5.65:1 and 22.5 mm at 4:1, and the miss is the same with 53.3, 45, 35 mm or no joint rooms. `scripts/cases.py` -> `data/cases.json` `cases[*].fe_alone.slack_mm`.
C5: The side drive as a flat cable stage (one AKH70-48 at 3:1, pulley arc 67.5 mm) misses alone by 19.5 mm with 53.3 mm joint rooms and 18.6 mm with smaller or none. Same file, `side_alone.slack_mm`.
C6: At memo 148's lower shaft pose the two stages miss by 23.9 and 22.4 mm. Same file, case `shaft pair at memo 148's lower pose`.
C7: The pulley arc that C4 and C5 draw sweeps 152.8 deg, which is less than any two-cable layout needs: 189 to 200 deg with crossed cables, 250 to 266 deg with cables that do not cross. So C4 to C6 are lower bounds on the misses. `scripts/arcsweep.py` (prints).
C8: No other place for a shaft in the midline plane makes a cable stage fit: over 108 shaft points (x -70 to 40, z -100 to -20, 10 mm apart) the best forward-back stage at 4:1 misses by 19.2 mm and the best side stage by 19.6 mm. `scripts/shaftmap.py` -> `data/shaftmap.json` `best`.

## A drive without the large wheel

C9: A screw lying along a tangent of a small arc on the shaft, with a band each way from its carriage onto the arc, carries the settled loads on kit motors and published ratings under the rules in force: forward-back on a 50 mm arc, 4 mm lead, two RO60 lite kits on a 2:1 belt, worst row 0.834 at 48 V and at 43.2 V; side on a 45 mm arc, one RO60 lite on a 2:1 belt, 0.936. For reference the same script gives the AKE90-8 at 5.65:1 0.997 and at 4:1 1.408, and the AKH70-48 at 3:1 0.888, as the earlier memos have them. `scripts/spineloads.py` -> `data/spine_drives.json` `drives["48 V" | "43.2 V"][*].u`.
C10: On that forward-back drive the carriage pulls 5884 N at the rated torque, 0.516 of the static rating of a 16 mm, 4 mm lead ball screw (Steinmeyer 1416, C0a 11.4 kN, read through dg-002's fetch summary); the screw's L10 life at the everyday bend is 7.7 years at 200 bends a day; a band made of three 3.18 mm cables is at 0.50 of the project's strength rule, on a bend of D/d 31. Same file, keys `carriage_force_rated_n`, `screw_static_share`, `screw_life_years_at_200_a_day`, `band_as_three_3.18_cables_share`, `cable_D_over_d`.
C11: Fit of the forward-back tangent screw alone, in the form whose loads pass (motor beside the screw on a belt), with a slim shaft set (tendon sectors and drive arc on one 34 mm wheel, two 38 x 20 needle bearings): -12.8 mm with 53.3 mm joint rooms, -8.8 at 45, -4.5 at 35, -1.1 at 25, and +4.8 with none. `scripts/refine.py` -> `data/refined.json` `forward_back_tangent_screw_alone[*]`, the best entry whose name does not say `inline`.
C12: With the motor in line with the screw and a 40 mm arc the same drive misses by only 1.4 mm at 53.3 mm, but in line there is no belt, and on a 4 mm lead its worst load row is then 2.085 (two RO60 lite) or 1.668 (one RI85). Fit and load do not meet in one layout. `data/refined.json` `["joint room 53.3"]["arc 40 mm, motor inline"]`; `data/spine_drives.json` keys `tangent screw on a 40 mm arc ... belt 1:1`.
C13: The side tangent screw alone misses by 13.6 mm at 53.3 mm joint rooms, 10.7 at 45 and 10.2 with none (35 mm arc, motor in line); in the forms whose loads pass (motor beside, belt 2 to 2.5:1) by 14.5 to 15.7 mm at 53.3. `data/refined.json` `side_tangent_screw_alone`.
C14: No shaft point of the 108 makes either tangent screw fit with 53.3 mm joint rooms: forward-back best -4.5 mm, side best -10.1 mm (a coarser search than C11 to C13: 20 deg steps). `data/shaftmap.json` `best`.
C15: The two tangent screws together, each drawn from its own best 40 layouts, miss by 22.4 mm; the side drive alone caps any pair at -13.6. `data/cases.json` `band[*].both.slack_mm`.

## The hips

C16: The walking demand at 1.4 m/s (938 strides) carried to a hip whose axes run turn, side swing, flexion keeps the orientation to 1e-9 and the power to 1e-6 (asserted in the script) and gives, unfactored, on the direct and the filtered torque basis: turn peak 61.0 / 67.5 N m, side swing 120.3 / 125.5, flexion 87.5 / 136.0; flexion speed 5.02 rad/s. `scripts/hiploads.py` -> `data/hip_loads.json` `demand.YRP`.
C17: With flexion last, one AKE90-8 on a rope wheel closes at a ratio of 3.2 with a worst row of 0.834 at 48 V on the direct basis (window 2.65 to 3.4; at 43.2 V 2.65 to 3.05). On the filtered basis it fails at every ratio (1.227 at 3.2), as it does in the model's own order (1.335 at 3.0). `data/hip_loads.json` `drives[*]["flexion: AKE90-8 on a rope wheel"]`.
C18: That motor with its plate and a 25 mm drum, taken as one 113.5 x 74.5 cylinder across the thigh, sits under the joint room with -0.3 mm (53.3 mm), +0.9 (45) and +1.0 (35); with memo 143's 35.3 mm drum -3.6, -3.1 and -2.3. `scripts/refine.py` -> `data/refined.json` `flexion_motor_in_the_thigh`.
C19: The two short-travel axes, each on a crank and a 4 mm screw, are within kit ratings in walking: turn on one RO60 lite 0.755 / 0.826 (direct / filtered), side swing on one RI85 0.556 / 0.568; side swing on one RO60 lite fails (1.173). These rows are for a single crank each; no linkage that carries both from the pelvis is drawn. `data/hip_loads.json` `drives`.

## Verdict

C20: No concept tried fits. Alone, each with the 53.3 mm joint rooms: the present hip motor with its drum -8.5 mm, the forward-back cable stage -22.5 to -25.6, the side cable stage -19.5, the forward-back tangent screw -12.8 (loads pass) or -1.4 (loads fail), the side tangent screw -13.6. The ticket's "disproven" branch applies. Collected from C1, C4, C5, C11, C12, C13.
C21: The joint rooms decide the hip motors (C2) and the forward-back tangent screw (C11); they do not decide the cable stages (C4, C5) or the side tangent screw (C13), which miss with no joint rooms at all.
C22: Not drawn, so not counted as fitting under the scorer's path line: the hip joint itself inside its room; the linkage for turn and side swing; the side tendons' guides to their arc (inherited from memo 137); the reeving of the bands. Not checked: gaps between the parts of one drive, tool room, the drive boards.
