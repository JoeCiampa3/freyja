# dg-016-shoulder-rework: claims (round 1)

Numbered claims, one per line, `C<n>:` first. Each names the script in `package/scripts/` that reproduces it and the number it produces.

How to run. Every script has one entry point (`python <script>.py`), reads only files inside the repository, and writes into `package/data/`
and `package/figures/`. They need the packages of the repository's `requirements.txt` (numpy, scipy, matplotlib, pyyaml) and the two envelope
cache files `data/envelope/cache/thorax.npz` and `data/envelope/cache/upper_arm_R.npz` (included in the copy under review; in a checkout,
`python tools/fy envelope cache pull`). `geom.py` keeps a scratch copy of its sampled fields in the system temp directory (`dg016/`); delete it
to rebuild from the cache files (about 3 minutes). Run times on 4 CPUs: `p1_numbers.py` about 3 min, `scorecard.py` about 2 min, `layout.py`
about 4 min, `ball_socket.py` about 7 min, the two figure scripts under 1 min each.

Frame and bounds. Thorax model frame, x forward, y to her left, z up, mm; the right shoulder. A place is "room" when it is at least 5 mm under
the skin (the shell, decisions/0007 D4), at least 2 mm clear of the ribcage wall of `data/skeleton/cage_wall.json` (`[design]`, geom.py
`RIB_GAP`), and clear of the reserved spine column. A motor is tested as its catalog cylinder plus 3 mm on the radius and 3 mm on each end for
mounts and tool room (`[design]`, scorecard.py `MOUNT_R`, `MOUNT_END`). A chest-fixed part must also stay outside the joint ball (28.94 mm,
`data/shoulder/room.json`) and outside the arm's hard column in every required pose: a flat-ended cylinder of 22 mm radius about the upper
arm's axis starting at the ball's surface (`[design]`, scorecard.py `R_ARM_COLUMN`), tested at the 19078 required arm directions of
`analysis/shoulder_axis_search.py`. The fit search is on a 2 mm lattice with 14 trial axes (the pitch axis u1, the collarbone line, 12 spread
over a hemisphere), so a margin is good to about 2 mm and an untested axis could be a little better.

Loads. Every load row is the baseline's own screen (`analysis/shoulder_packaging.py`: `Context`, `scan`; factors 1.25 on the envelope and the
recurring peak, 1.25 thermal), with only the ratio range and the efficiency changed. A row passes when its worst use `u` is at most 1.
`[assumed]` efficiencies: 0.98 per ball-bearing idler, 0.90 for a ball screw, friction 0.15 at a cable guide; none has a measured source, so
each open-cable row is repeated at a whole-path efficiency of 0.70. The cable is the catalog's 2.5 mm rope at its bend rule of 10 diameters
(`data/shoulder/inputs/packaging.yaml`), so no drum or pulley is under 12.5 mm radius.

Sources and tags. `published_shoulders.md` and `published_shoulders.yaml` were written by a helper from web fetches; every row there is
`fetch-summary` (read through a summarising fetch, not the raw page), whatever its own column says. `ball_socket.md` and `ball_socket.py` were
written by a helper and read by Daedalus; C17 to C19 rest on them.

## What the shoulder's room is (p1_numbers.py, fig_sections.py)

C1: Outside the ribs, the only room near the joint that is more than a thin band is one pocket: the largest sphere of room has 44.8 mm radius, centred 22.1 mm medial of the joint centre, and the 28.94 mm joint ball lies inside it (`p1_numbers.json#/pocket`, `figures/sections.png`).
C2: The joint ball reaches the ribcage wall after 45.0 mm of travel along the collarbone line, against the 57 mm that adr-0025 D7 reserves for a side fall (`p1_numbers.json#/lateral_stroke`; `scorecard.json#/A1/S4_fall`). By the rule of decisions/0037 D2 (s = 1.25 E / (0.6 F), E = 540 J), 45 mm supports a cap of 25.0 kN, not 20 kN; the 40 kN step of that record's series needs 29 mm (`layout.json#/fall_rule`). This holds for the baseline as much as for any layout here.
C3: The arm's hard column comes within 25.98 degrees of both ends of the pitch axis, so the pitch axis itself is inside the column, in some required pose, between 32.2 and 50.2 mm from the joint centre on each side; only 20.8 % of the joint ball's surface is never covered by the column (cone half angle 37.2 degrees), and the collarbone line is 59.9 degrees from the nearest required direction (`layout.json#/joint`).

## The baseline on the same card (scorecard.py, card A1)

C4: The baseline's two chest motors take 0.794 l (AK10-9 with AK60-39) or 0.860 l (AK10-9 with AKE90-8) per side and weigh 1690 or 2340 g (`layout.json#/inside/against_the_baseline`); memo 148 (not on main) has the pitch motors alone missing the chest by 8.2 mm.
C5: Through its Bowden conduits the baseline's pitch unit passes the screen at the nominal friction (u 0.689) and fails it at the friction bound (u 1.111, envelope row); the roll unit AK60-39 passes at both (0.760, 0.953) (`scorecard.json#/A1/S3_loads`). The drive file's own roll preload check fails (283.4 N needed, 280 N set; `data/drives/jnt.shoulder.json`).
C6: The baseline's path to the joint is not worked out by this goal's standard either: its drive file books the whole 28.94 mm ball radius for each of its two joint capstans, pitch is one pull cable although its torque reverses (memo 94 decision 3, open), and the conduit's bend at the collarbone pivot is not placed (adr-0025 amendment 2026-11-29 (5)).

## Open cables and one motor type (layout.py, `loads`)

C7: On an open cable stage, one AKE80-8 (87 mm across, 32 mm long, 570 g, 0.190 l) carries pitch: u 0.853 at ratio 1.33 with no idler (efficiency 0.95), 0.871 with two idlers per strand (0.912). It fails at a whole-path efficiency of 0.70 (u 1.029, envelope row) (`layout.json#/loads`).
C8: The same unit does not carry roll on one cable stage: the rope's bend rule caps the ratio at 1.76 (22 mm roll pulley over a 12.5 mm drum) and u is 1.104 at the path's efficiency of 0.837 (0.972 at an ideal 0.95). With a stepped idler of 25 over 12.5 mm beside the motor it passes: u 0.722 at ratio 2.83 and efficiency 0.795, and 0.769 at efficiency 0.70; with the roll pulley cut to 17 mm it still passes (0.751) (`layout.json#/loads`).
C9: Two AKE80-8 per side are 0.380 l and 1140 g, against the baseline's 0.794 to 0.860 l and 1690 to 2340 g, and one motor type instead of two (`layout.json#/inside/against_the_baseline`).

## Joe's idea 1: the pitch motor in the pocket where the fall stroke is (scorecard.py card A2, layout.py `pocket`)

C10: With today's ribs the AKE80-8 does not fit outside the ribs at any tested axis: best margin -6.2 mm (limits: ribcage wall -6.2, joint ball -6.1, skin shell -4.0); parallel to the pitch axis, which is what a cable loop with no idler needs, -14.5 mm; in the plane of a ring round the ball's equator, no place at all. Parallel to the pitch axis every larger unit that carries pitch is worse (-28.4 to -35.1 mm; AK10-9 no place) (`layout.json#/pocket/0`, `scorecard.json#/A2/units`).
C11: A motor fixed in the pocket takes the side-fall travel: with the AKE80-8 at its best place the joint ball has 0 mm before it meets the motor, against 45 mm today (`layout.json#/pocket/0/fall`).
C12: Moving the ribcage wall in does not rescue it. Wall in by 15 mm: the pitch motor fits (+1.1 mm), 6.5 mm of fall travel is left, the roll motor beside it does not fit (-16.1 mm). Wall in by 30 mm: pitch +7.9 mm, fall travel 16.0 mm (a 70 kN cap by the rule of C2), roll -5.0 mm. The chest volume between the two walls within 120 mm of the joint is 0.281 l at 15 mm and 0.431 l at 30 mm, more than the 0.190 l motor it would move out (`layout.json#/pocket/15`, `/pocket/30`).
C13: With the motor riding on the collarbone's end instead (moving with the joint in a fall), the joint and motor together have 0, 6.0 and 17.5 mm of travel before the wall at 0, 15 and 30 mm of relief (`layout.json#/pocket/*/fall`).

## Joe's idea 2: a roll screw in the collarbone with cables from the nut (scorecard.py card A3, layout.py `joint`)

C14: A cable pair led along the pitch axis is not moved by pitch: over the 232.6 degree pitch range both strands change length by the same amount (0.99 mm at 22.9 mm of free length, 0.51 mm at 45 mm), so the roll error from pitch is zero; the strands' fleet angle reaches 16.5 degrees (8.6 at 45 mm) and their clear gap falls to 1.7 mm at an 8 mm spacing (`layout.json#/joint/twist_inside_the_ball`, `/twist_at_45mm_for_comparison`). No published life or friction figure for such a twisted pair was found (`published_shoulders.md`, question B).
C15: The smallest screw unit that carries roll (RI50 frameless motor, 2 mm lead, 22 mm roll pulley, path efficiency 0.81) is 124.2 mm long in a 58 mm tube. The longest rider that still leaves the 57 mm stroke before the sternal pivot is 80.5 mm, so it is 43.7 mm too long and leaves 13.3 mm of stroke; the tube is 11.4 mm into the arm's sweep; and at 0.33 l it is larger than the 0.190 l rotary unit of C8. 31 of the 50 motor, lead and brake rows pass the load screen, and none is shorter than 111.7 mm (`scorecard.json#/A3`).
C16: The roll pair cannot be turned onto the pitch axis from outside the ball: a 12.5 mm idler at the pole that faces the chest is 10.1 mm into the arm's sweep at its best position, and none of 24 positions round the pole is clear (`layout.json#/joint/pole_idler`). The turn has to be made inside the 28.94 mm ball, which no layout here, and not the baseline, has drawn.

## Joe's idea 3 and the rework (scorecard.py card A5, ball_socket.py)

C17: Roll as a linear actuator in the upper arm is still blocked on length, not diameter: the roll screw unit (124.2 mm), the yaw unit with its brake (94 mm), its bearing (10 mm) and the elbow drive (100 to 130 mm) are 328 to 358 mm in series, against 293.4 mm from the joint centre to the elbow and a coaxial room of about 101 mm. With the arm 10 or 20 mm wider the total is the same (`scorecard.json#/A5`).
C18: A ball and socket pulled by cables did not hold the required poses in the search run: with 6 plain cables 6, 11 and 12.5 % of poses at 1000, 2000 and 2733 N per cable; with cables allowed to wind round the bone 57, 84 and 86 %. This is a search result, not a proof (`ball_socket.json`, `ball_socket.md`).
C19: The best winding layout needs six actuators of 2000 N with 127 to 159 mm of stroke, 2802 W summed at their corners against 287 W for the gimbal's three, and it fails with the arm hanging straight down (`ball_socket.md`).

## The lead layout: the same two motors inside the ribs (layout.py `inside`, fig_layout.py)

C20: Inside the ribs and outside the fall reservation of adr-0025 D8(b), the nearest places where an AKE80-8 fits with its mounts are 123.7 mm from the joint centre for the first (margin +1.2 mm, axis along the collarbone) and 183.6 mm for the second (+0.1 mm). No place inside the ribs lets the pitch motor sit parallel to the pitch axis in the ring's plane, so its loop needs two idlers per strand (C7's 0.871 row). These margins are against the ribs, the spine column, the fall reservation and each other only; no other chest part is placed (`layout.json#/inside`).
C21: The straight spans from those places to the joint are clear of the skin shell, the arm's sweep and the other motor by at least 3 mm (pitch: 9.4 mm to the sweep over 123.7 mm; roll: 5.2 mm to the sweep and 3.2 mm to the pitch motor over 104.8 mm to the pole) and each crosses the ribcage wall once; the joint keeps its 45.0 mm of fall travel, during which both cables go slack (`layout.json#/inside/pitch_path`, `/roll_path`, `/fall`). The idlers' places, the passage through the ribs and the turn inside the ball (C16) are not designed, so by the ticket's rule this layout's path is partly assumed and the layout is not "promising".

## Verdict rows

C22: At today's shape no layout of this goal takes either chest motor out of the ribcage with every path worked out. Ranked by what is left: the lead layout (C7 to C9, C20, C21) halves the motors' volume and removes the conduits but stays inside the ribs and has the ball's interior open; the pocket motor misses by 6.2 mm and removes the fall travel (C10 to C13); the collarbone screw is 43.7 mm too long (C15); the upper-arm screw is 35 to 65 mm too long (C17); the cable ball and socket holds at most 86 % of poses (C18).
C23: The +10 and +20 mm upper-arm line changes none of C10 to C16 or C20 (they bind on the chest's skin, the ribs and the joint ball, not on the arm) and not C17 (`scorecard.json#/A5/by_arm_diameter`).
C24: Arm specifications, reported apart and not pulled: the 69 mm AKE60-8 (25 mm long, 260 g) fails pitch at u 1.485 and roll at u 1.395, both on the envelope row, so it would need the torque demand at about 67 % and 72 % of today's. It fits the pocket with today's ribs (+0.7 mm) and leaves 8.0 mm of fall travel (`layout.json#/lever_arm_specs_reported_apart`).
C25: The 42 mm question: with the joint centre moved to the body mesh's own shoulder (41.8 mm back, 9.2 mm down, memo 127), the pocket fit of the AKE80-8 is -8.2 mm instead of -6.2 mm and the ball's travel to the ribs is 52.0 mm instead of 45.0 mm. It does not move the verdict (`layout.json#/joint_centre_at_the_body_mesh_shoulder`).
