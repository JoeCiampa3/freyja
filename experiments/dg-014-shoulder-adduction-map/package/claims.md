# dg-014-shoulder-adduction-map: claims (round 2)

Each claim names its script and the number it rests on. Scripts are in `package/scripts/`, one entry point each; results are in
`package/data/`, figures in `package/figures/`. They need the repository's `requirements.txt` (mujoco, numpy, scipy, pyyaml, matplotlib) and
the envelope cache `envelope-cache-a7afe1727753` under `data/envelope/cache/` (`fy envelope cache pull`; gitignored, 267 MB, so it is not in
an export of the commit: `contact_map.py` cannot be rerun without it, `adduction_map.py`, `treatments.py` and the tests can).

- `contact_map.py`: the arm against the body. `--spacing-mm 2` wrote `data/spacing2/` (5 degree flexion step, 1 degree adduction step, with
  the convergence and sensitivity blocks, each for the whole arm and for the reference arm); `--spacing-mm 2 --map-only --keepout-offset-mm 25`
  and `50` wrote `data/keepout120/` and `data/keepout145/` (sensitivity grids with the keep-out moved down the arm); `--step-deg 2.5 --aa-step-deg 0.5 --spacing-mm 2 --map-only` wrote `data/fine/`, the reference
  grid; `--step-deg 1.25 --aa-step-deg 0.5 --spacing-mm 2 --map-only` wrote `data/finer/`, the check grid. The default (4 mm) run is
  `data/contact_map.json` and is kept only as the record of the run that fails convergence; no claim rests on it.
- `adduction_map.py`: reads `data/fine/`, `data/finer/`, `data/sources.yaml`, `data/shoulder/axis_search.json`, the model; writes
  `data/adduction_map.json` and `figures/adduction_map.png`.
- `treatments.py`: reads `data/adduction_map.json` and the model; writes `data/treatments.json`.
- Tests: `python -m pytest experiments/dg-014-shoulder-adduction-map/tests -q` (18 tests).
- `0043-shoulder-adduction.md`: the draft of record 0043, status `proposed`, with the recommendation and the sheet edit's values (D1, D2).
  The report with the cost of each negotiable item crossed is written after the referee loop (the charter's P4), outside this package.

What changed since round 1. Review 1's findings are taken into the scripts and the claims, with the claim ids unchanged: C17 and C20
are restated (the model does not collide the upper arm with the thorax at all; T2 is T1's model, so what it does to `rom_sweep` is said
plainly and the choice is put to Joe); C3 and C10 now quote the reference arm at 2 mm; C11 states the step's real bound; C12, C13 and C14
carry the keep-out sensitivity; C1, C2 and C8 say what is assumed and what is extrapolated; C19 is measured against the computed line.

Angles. `fe` is `shoulder_fe` (positive flexion), `aa` is `shoulder_aa` (positive adduction, toward the midline), degrees, right arm; the
left is the mirror. The humerus direction in thorax axes (x anterior, y left, z up) is (cos aa sin fe, sin aa, -cos aa cos fe). Rotation 0,
elbow straight, wrist 0, everything else at the model's zero pose, unless a claim says otherwise.

Sources and tags. Every literature number is in `data/sources.yaml` with the route it was read by and the words read. All of them were read
through a fetch tool that extracts page text with a small model, so each is `fetch-extract`: a row to be looked at on the paper's own page
before it is typed into the sheet. `[design]` marks this goal's own choices. Words used below: the **free line** is the first contact of
the arm's hard skin (upper arm below the keep-out, and forearm) with the rest of the body's hard skin; the **hard line** is the smaller of
the joint's own end and the forearm's first contact; between the two the upper arm is pressing into the chest.

## The sourced value (G1)

C1: The joint's own end for the sheet row is 47.1 degrees: horizontal flexion 137.1 (SD 9.2, n = 36 women, mean height 156.9 cm) in
Moromizato et al. 2016, J Physiol Anthropol 35:23, Table 1, row "Shoulder horizontal flexion", Female columns, less 90. Status against G1:
**not met as written.** The row was read twice by separate fetches of the PMC full text (PMC5045662) with the same numbers ("133.6 9.4
137.1 9.2 130.7 8.6": all, female, male), and the same table's female external rotation 94.5 (8.2) and internal rotation 67.4 (9.2) are the
values the repo already took from it (`docs/briefs/ariadne/stage2g-sheet-spec.md` section 3); but both reads went through a fetch tool that
extracts text with a small model, the publisher's and PMC's hosts are not reachable from this machine, and so the paper's own page was not
read directly. Two things the paper does not say (second fetch, Methods): the zero or starting position of horizontal flexion, and whether
the motion was passive or active. The "less 90" is therefore an assumption: the Japanese standard (JOA and JARM) measures horizontal
flexion from 90 degrees of abduction. If the zero were the sagittal plane the value would be 137.1 past it, which no shoulder reaches, so
the assumption is the only reading that gives a possible angle. Joe confirms the row on the page when he types it. Script:
`adduction_map.py` (`joint_end`), `data/adduction_map.json#/joint`.

C2: Independent comparison. The Japanese standard's reference value is 135, so 45.0 past the sagittal plane, 2.1 below C1 (a reference
value, not a sample mean; `data/sources.yaml`, `jarm_joa_standard`). Moromizato's men: 130.7, so 40.7. The same standard has a
supplementary adduction test, 75 degrees from the vertical with the arm at 20 or 45 degrees of flexion (read in a reprint, `secondary`); in
the model's angles that is aa 74.0 at fe 20 and 68.5 at fe 45 (`data/adduction_map.json#/joint/away_from_fe_90`). It says the joint's own
end at low flexion is past 47.1. Boone and Azen 1979, which the node and the sheet spec name, could not be read by any route, so it supports
nothing here, and whether the sheet's 182.7, 57.3, 99.6 and 67.1 are its older-than-19 group is neither confirmed nor refuted. No paper was
found that tabulates the adduction limit against flexion. Klopcar 2007's coupled limits (credited to Lenarcic and Umek 1994) make flexion
depend on abduction, not the reverse, and its rotation order puts abduction outside flexion, which is not the model's order; they are not
used and no number is taken from them. Engin and Chen 1986 and Haering 2014 were reached as abstracts only. So approach A2 gives no shape
for the joint's end. `package/sources.md`.

## The body's part of the map (G2)

C3: The contact map is reproducible and, for the free line, converged at 2 mm skin spacing. `contact_map.py --spacing-mm 2`
(`data/spacing2/contact_map.json`), gate 1.0 degree:

| line | halve the angle steps, shared angles | new angles against linear interpolation of the 5 degree grid | halve the skin spacing (2 to 1 mm) |
|---|---|---|---|
| free line, reference arm (`#/convergence_reference_arm`) | 0.05 | 0.50 at fe 147.5 | 0.38 |
| whole arm with the hand (`#/convergence`) | 0.21 | 1.33 at fe -12.5, over the gate | 0.38 |
| forearm alone, the hard line's arm (`#/convergence_forearm`) | 0.07 | 7.87 at fe 127.5, over the gate | 0.06 |

The two misses are between grid angles, where the first contact changes body (hand on thigh to thorax; forearm starts to meet the head):
the first-contact function steps there, so no angle step converges it and the hard line is given with its steps (C8, C11). At the
script's default 4 mm the spacing test fails (1.35 degrees at fe 140), so 4 mm is not used. Frames: the trunk bodies' oracle frames are the
model frames shifted by the cache's own `model_to_segment_mm` (x -43.187 mm; the head also z -265.93), the arm and thigh frames are the
model body frames; the model's shoulder joint centre then sits at y = -192.5 mm, the thorax region's own lateral edge above the axilla
(192.5 mm), and at x = -29.4 mm against the thorax's mid-depth of -26 mm at that height. The script's kinematics are checked against
`tools/envelope/joint_poses.relative_transforms` in `tests/test_contact_map.py`.

C4: The joint keep-out is 95 mm below the shoulder joint centre, by a rule that reads the zero pose alone (`choose_keepout`, called in
`run` before any sweep): the upper edge of the last 5 mm station bin in which a point of the arm's skin is inside the thorax with the arm
hanging (`data/fine/contact_map.json#/keepout`). Above it the arm and the thorax overlap by construction (up to 38 mm, in the 25 to 30 mm
bin). The rule is sharp: the next bin is clear by only 0.04 mm, and moving the keep-out by 5 mm moves the free line at fe 90 by about 2.6
degrees (C7 gives the larger moves). Tolerance 0.0 mm, hard on hard.

C5: At the zero pose the hand is inside the thigh. With the keep-out applied, the upper arm and forearm touch nothing (depth 0.0 mm, by the
keep-out's construction), but the hand's thumb is 23.7 mm inside the right thigh at 590 mm below the joint centre and the fingertips up to
7.1 mm (`data/fine/contact_map.json#/zero_pose_contact_outside_keepout`). G2's "the zero pose does not read as colliding" therefore fails
for the hand and holds for the rest of the arm. With the hand counted, the limit at fe 0 is -2.5 degrees. The hand is left out of the
reference arm [design, costed in the report]: its fingers are not a rigid design shape and the mesh's hand is in MakeHuman's relaxed pose.

C6: The free line (`data/adduction_map.json#/map`, `free_deg`): 13.6 at fe -57.3; 0.0 at fe 0; a minimum of -1.5 at fe 17.5 and below 0
from fe 2.5 to 32.5; 13.6 at fe 90; a maximum of 28.1 at fe 135 to 137.5; 17.2 at fe 172. The upper arm on the thorax sets it up to fe 145,
the forearm on the head from 147.5. The dip below 0 is the arm's skin 1 to 3 mm inside the chest just under the keep-out with aa = 0; the
envelope grid is 2 mm, so this reads as touching, not as a requirement to abduct.

C7: The upper-arm part of the free line is a statement about rigid skin just under the armpit, not a single hard limit. Wherever the upper
arm meets the thorax the contact is at 95.0 to 95.2 mm below the joint centre, the first skin past the keep-out. At fe 90 the limit is 13.6
with the keep-out at 95 mm, 22.8 at 120, 30.5 at 145, 47.0 at 195 (`data/spacing2/contact_map.json#/sensitivity_keepout`), and 60.4 with
only the forearm tested (`data/adduction_map.json#/map`, `forearm_deg`). Requiring 5 mm of clearance lowers the
line by about 3 degrees (10.5 at fe 90); allowing 10 mm of give raises it by about 6 (19.7 at fe 90).

C8: The hard line (`hard_deg`) is the smaller of the forearm's first contact and 47.1. The 47.1 is measured at fe 90 only; carrying it
as a constant from fe -57.3 to 172 is this goal's choice [design], and C2's anchors say it is on the low side at low flexion. With that
choice the 47.1 binds from fe -57.3 to -30 and from 65 to 125; between, the forearm meets the pelvis, thigh, abdomen and thorax (0.9 at
fe 0, on the right thigh; 17.8 at fe 30; 45.3 at fe 60); from fe 127.5 the forearm meets the head (28.6 at 145, 17.2 at 172). The forearm's
first contact steps from 29.2 to 11.6 between fe -17.5 and -15 (the forearm stops passing behind the pelvis) and from 67.1 to 46.8 between
125 and 127.5 (the head); each step's place is known to 2.5 degrees.

C9: The joint's own end cannot be reached with rigid skin and a fixed joint centre: at fe 90, aa 47.1 the upper arm's skin is 52.4 mm
inside the chest's (`data/adduction_map.json#/joint/depth_at_fe_90_mm`). A person gets there by the shoulder blade moving forward and soft
tissue giving way; the model has neither.

C10: Rotation and elbow, reference arm, 2 mm, 10 degree flexion grid (`data/spacing2/contact_map.json#/sensitivity_ier_elbow_reference_arm`;
rotation -60, -30, 0, 30, 60 by elbow 0, 45, 90). With the elbow straight, rotation moves the free line by at most 4.7 degrees (fe 100).
From fe 20 to 100 the lowest limit of all fifteen combinations is a straight arm's, so bending the elbow costs nothing there (13.6 to 18.3
at fe 90). Elsewhere a bent, internally rotated arm is far worse: with the elbow at 90 and rotation 60 the forearm meets the abdomen at
aa -33.6 at fe -20 (-19.6 at fe 0), and the head at -19.7 at fe 150. The map is for the straight arm; it does not protect a bent one.

## A form the repo can hold (G3)

C11: A table of 25 rows (`data/adduction_map.json#/table`), linear between rows, reproduces the free line within 0.79 degrees at all 185
flexion angles of the 1.25 degree check grid, and the hard line within 1.37 degrees at the 184 of them outside the one step interval the
table carries (fe -17.5 to -15). Inside that interval G3 is **not met**: the table reads the interval's lower end, 11.6, and the computed
value can be anything up to 29.2, so the table is under by up to 17.6 degrees there (4.7 at the one check angle inside, -16.25). The error
is on the safe side and 2.5 degrees of flexion wide. Gate 2.0. The rows are chosen by a greedy rule that stops at three quarters of the
gate [design]. The check grid shares the reference grid's skin points, so this tests the interpolation over flexion, not the geometry (C3
does that).

## What the map says about the requirement and the gimbal

C12: The four daily tasks with a plane of elevation past 90 that were found sit past the free line: touching the other shoulder (fe 52.1,
aa 16.9; Sheikhzadeh 2008) has the upper arm's skin 25.3 mm inside the chest's; the other ear 12.0 mm; perineal care with the other-side
arm (Gates 2016) 16.4 mm; deodorant 9.6 mm. The free line at those flexion angles is 2.3 to 4.0 degrees (`data/adduction_map.json#/tasks`).
Three limits on this: the conversion assumes each paper's peak plane and peak elevation happen together; the depths are a straight arm's,
which at these flexion angles (52 to 62) is the same as a bent one's because the upper arm touches first (C10); and they depend on the
keep-out. With it at 120 mm all four are still past the line (23.2, 4.2, 9.5, 3.8 mm); at 145 mm the ear and deodorant tasks are free
(-2.0, -2.8 mm) and the other two are not (20.4, 4.2 mm) (`#/keepout_sensitivity`). Touching the other shoulder needs 20 mm or more at
every keep-out tried.

C13: adr-0025's required set B1 has a cross-body edge at plane 105. Of its 109 points (elevation 0 to 108), 92 are past the free line,
by up to 9.7 degrees (at fe 58.1, aa 12.8), with the skin up to 17.0 mm inside; 9 are past the hard line (`#/required_set_b1_cross_body_edge`).
With the keep-out at 120 mm, 70 points are past and the largest depth is 13.2 mm; at 145 mm, 46 and 7.9 mm (`#/keepout_sensitivity`). So at
every keep-out tried the accepted required set asks for poses a rigid-skinned arm cannot reach without 8 to 17 mm of give.

C14: The gimbal's lower singular end (adr-0025 D2b, -u1) is at fe 32.3, aa 34.8. A straight arm there has its skin 72.8 mm inside the body.
The nearest pose on the free side is 34.7 degrees away (30.9 with the keep-out at 120 mm, 27.9 at 145), with 10 mm of give 29.2 degrees,
and the nearest pose under the hard line 10.8 degrees (`#/singular_end`, `#/keepout_sensitivity`). adr-0025's own worst angle over the
required set is 25.98 degrees. So with hard skin the body keeps the arm further from that singular direction than the required set does;
the hard line alone does not.

## The treatment options on the model (G4)

C15: T0, keep 0. The standing arm is on the stop (margin 0.0 degrees, memo 25 item 4), and the box forbids every cross-body pose including
the free ones (up to 28.1 degrees at fe 135). Disproven by the ticket's first criterion. `data/adduction_map.json#/treatments`.

C16: T1, the box moved to 47.1 and nothing else. The standing arm's margin becomes 47.1. The box is past the free line at every flexion
angle and past the hard line at 60 percent of them. `rom_sweep` sweeps each joint over 99 percent of its range with the others at neutral,
so its adduction leg would go to 46.6 degrees at fe 0, where the arm is 96.9 mm inside the body. Disproven by the ticket's second criterion
unless something tells the tools where the body is.

C17: T3a, the contact the model already has, cannot hold the map. Every geom has contype and conaffinity 1 and there are no excludes,
but MuJoCo does not collide a body with its parent, and the upper arm's parent is the thorax (`#/treatments/model_primitive_pairs`:
`upper_arm_parent_is_thorax` true, the parent filter on, no arm contact at all at fe 90, aa 47, where the map has the upper arm 50 mm into
the chest). So the pair that sets the free line up to fe 145 is never tested. What the model does stop is the forearm and hand on its
primitive trunk shapes, and the upper arm on the head, and that line is between 11.3 degrees before and 48.5 degrees after the sculpt's
forearm line, depending on flexion (`model_primitive_minus_forearm_deg`). In the trial the arm rests up to 45.5 degrees past the free line
(`data/treatments.json`, T3a).

C18: T3b, fixed tendons, cannot hold this map. Tendon ranges intersect, so they keep a convex region of (fe, aa); the region under the map
is not convex (13.6 at the back end, 0.0 at the hanging arm, 28.1 at fe 135). A straight cut through the hanging arm steep enough to reach
the front maximum has slope 0.21 and stands at -4.1 degrees at 20 degrees of extension, forbidding aa = 0 there; a flat cut is today's box
(`data/treatments.json#/T3b_fixed_tendons`). Not simulated.

C19: T3c, the upper stop of `shoulder_aa` set from the 25-row table at every step (a runner change, no template change), contacts off so
the stop alone is seen: under a 5 N m adduction torque the arm rests within 0.04 degrees of the table and within 0.66 degrees of the
computed free line at nine flexion angles, and stays within 0.41 degrees of the table and 1.13 of the computed line through an 8 s sweep
of flexion from 120 to -40 (`data/treatments.json`). The step time against T0 measured 0.9 to 1.5 over five runs of this harness, which is
the harness's own noise: no cost was resolved. Its cost in changed results: the free line is below 0 from fe 2.5 to 32.5 (C6), so a stop on
it would push a forward-swinging arm out by up to 1.5 degrees.

C20: T2, the box at 47.1 plus the map as a data file, is T1's model: inside the simulation nothing differs, and nothing reads the map
today. It is not disproven by the ticket's first criterion (the standing arm is off the stop) and it is not cleared of the second:
`rom_sweep`'s adduction leg still goes to 46.6 degrees with the arm hanging, 96.9 mm inside the body, unless a reader is added. Two
readers were costed, neither run on the repo's runner. (a) `rom_sweep` ends its adduction leg at the free line at its flexion angle: the
top becomes 0.0 and the depth 0.0 mm (`#/treatments/rom_sweep_adduction_leg/with_a_cap_at_the_free_line`), so the committed sweep would not
change with the sheet edit; but `check.sim.rom_reachable` requires every swept joint to reach 99 percent of the sheet's range and would
then fail for `shoulder_aa` unless that check were changed. (b) `rom_sweep` is left alone and a check names that leg as a single-axis
sweep, not a pose. No option on the table meets the ticket's second criterion without touching `rom_sweep` and the existing check; that is
reported as it is, and the choice between (a) and (b) is Joe's. The draft record takes (b).

## The picture (G5)

C21: `figures/adduction_map.png` shows the free line, the pressing zone with its 10, 20 and 30 mm depths, the hard line and what sets it,
today's box (0) and the proposed one (47.1), the standing arm, the four daily tasks and the gimbal's singular direction. The arm-swing bar
is illustrative: the committed gait runs hold the arms at the standing pose (memo 25 item 4), so no swing extent is sourced. The label
"free: nothing touches" was moved clear of the arm-swing caption after review 1.

