STATE: base 9f823babce11 | brief architecture sha256:cbb8d3e98538, ariadne sha256:4513767c67df | snapshot sha256:492fe816e6d8 | tests 3063/3067 | dirty no

(Filled under the brief's Amendment 1, B0: the line of `docs/STATE.md` at 9f823ba, which predates this memo's commits 441a782 and 69a1834. `fy state` was not run at Checkpoint A. The full suite on the Group A tree: 3055 passed, 29 skipped, 1 xfailed, 947.94 s.)

# Memo 81: yaw concept brief, Group A: the humerus's coaxial room for the yaw actuator

Brief: `docs/briefs/ariadne/yaw-concept-brief.md`, sha256 `4513767c67df…`, matching the prompt's 4513767C67DF (LF, no mismatch). Group A, Checkpoint A. You answered four method questions this session (2026-12-02): continue with G-A2 reported failing; coaxial means on axis 3; M3 is recomputed and checked against its file; A2 steps at 1 mm. Each answer is written where it acts, in `data/shoulder/inputs/yaw_room.yaml` or the script's rules block.

Nothing changed in the model, sheet, template, `pre_processor`, `tools/envelope/`, `reservations.yaml`, any registry, decision record, roadmap node, thread record or catalog file. Nothing is stamped.

Commits: 441a782 (Group A), then this memo alone. `fy state` was not run: Joe's uncommitted Amendment 1 was in the tree, and he asked for the memo to be committed now, its STATE line left for his B0.

## Decision summary

- **What this means for Freyja.**
  - **The pinch is not real.** The ledger's 19.2 mm "pinch" at 84 mm below the SJC is a labelling hole in the arm's voxel cache. It is not skin and not the armpit fold.
  - **The room is smaller than the ledger's radius suggests.** Axis 3 runs 6 to 9 mm lateral of the arm's section centre from 44 to 114 mm below the SJC, so the lateral skin sets the coaxial radius. It is 24.0 mm from 84 to 144 mm below the SJC, not the 32 to 35 mm inscribed radius quoted so far.
  - **The usable cylinder.** After the column's 1.5 mm wall it is about Ø45 for 100 mm. Nothing of Ø50 or more has a usable length.
  - **The distal third is closed.** The elbow's flexion keep-out (memo 65's M3) closes axis 3 to any rigid coaxial part from 179 mm below the SJC down to the elbow zone.
- **Room profile, coaxial on axis 3** (box Ø after the column wall; reference: the ledger's free-centre `cheb_r_t5`, 26 to 35 mm):

| mm below the SJC | 34 | 44 | 54 | 74 | 84 to 134 | 144 | 154 | 164 | 174 | 179 to 230 |
|---|---|---|---|---|---|---|---|---|---|---|
| coaxial radius at the skin | 27.5 | 26.5 | 25.5 | 24.5 | 24.0 | 24.0 | 24.2 | 24.15 | 24.3 | 24.3 to 25.5 |
| box Ø | 52.0 | 50.0 | 48.0 | 46.0 | 45.0 | 44.8 | 34.8 | 24.8 | 12.7 | none (M3 on the axis) |

  - The 34 and 44 mm columns lie above the baseline's start; they belong to the room without the proxy only.
  - The baseline room begins at **44.3 mm** below the SJC: the yaw stage proxy's lower face, R_B 29.33 + 15 mm. Without the proxy it begins at 29.3 mm.
  - It ends at the elbow zone, 230.2 mm below the SJC.
  - The zones: above the pinch zone (above 74 mm), through it (74 to 94 mm), below it (below 94 mm). Since there is no pinch, the zones differ only by where they are cut.
- **Longest box** (baseline / without the proxy; reference: memo 75's catalog units, Ø79 mm and up):
  - **Ø30:** 113.7 / 128.7 mm.
  - **Ø38:** 105.7 / 120.7 mm.
  - **Ø50:** 0.7 / 15.7 mm.
  - **Ø60:** none / none.
  - Every box from Ø30 to Ø44 ends between 145 and 158 mm below the SJC, where M3 takes over.
- **The pinch.** The ledger's t5 circle at station 120 (19.21 mm) is bounded by an unlabelled piece of 5 voxels:
  - 31.6 mm inside the skin, with 24 or 25 of each voxel's 26 neighbours labelled;
  - 13.8 mm below the thorax ledger's axilla height;
  - with the hole ignored, the section's inscribed radius there is 31.70 mm, against the ledger's 19.21.
- **Decisions for you** (recommendation first):
  1. **M3 against the column** (finding 3). Recommended: Group B keeps M3 as a hard keep-out. It only trims the boxes' lower ends (145 to 158 mm below the SJC). The question of a column through M3 goes to the elbow drive's concept, which owns that volume.
  2. **G-A2** (finding 1). Recommended: accept its failure as explained. It is recorded as a strict xfail with you as owner, until `tools/envelope`'s pinholes are fixed (memo 75's question 6).
  3. **Group B.** Name the loaded speed row (the brief's prerequisite) and sign off this checkpoint. The baseline gives Group B boxes of Ø30 to Ø44 over 100 to 114 mm, and nothing usable at Ø46 or more.
- **What would change this:**
  - axis 3's position: the elbow node's 7 mm anteroposterior bar moves M3's reach, but not the lateral skin to first order;
  - a different M3 definition;
  - another shell t;
  - a rebuilt cache. A fix to the pinholes changes only the ledger's rows 120 and 130, not the coaxial room under the pinhole rule.

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G-A1 | pass | The free-centre radius on the ledger's own mask (sd ≥ t and the region label everywhere, `field.Section`'s raster) equals `cheb_r_t5_mm` by address at all 31 rows, 0 to 291.2. Largest difference 0.005 mm, the ledger's rounding (tolerance 0.005, half its 0.01 print). |
| G-A2 | **fail at 120 and 130** (strict xfail) | The 1 mm disc about the ledger's centre, bisected on the oracle's samples (memo 75's dip check), held by the pinhole rule, against the ledger's inscribed radius. 100: 32.84 vs 32.71. 110: 31.67 vs 32.01. **120: 16.87 vs 19.21 (−2.34). 130: 18.81 vs 21.11 (−2.30).** 140: 30.50 vs 30.67. Tolerance one voxel, 2 mm. Region-held, the same discs read 3.23, 14.14, 16.48, 18.03 and 30.50: memo 75's oracle, reproduced to its digits. Cause: finding 1. |
| G-A3 | pass | A synthetic tube (R 40 mm, t 5, 2 mm voxels). It has the column wall, a box keep-out 12 mm off the axis over stations 140 to 180, the Ø6 harness, a joint ball of 20 mm, a 15 mm stage and a 25 mm elbow zone. Within 2 mm of the analytic values: the budget at 8 stations, the binding item, and the free lengths with and without the proxy (Ø20: 160 and 175 mm). Also the Ø30 box in each zone. A one-voxel region hole on the axis outside the zones leaves the pinhole rule's radius at 35 and drops the ledger rule's below 5. Inside the ball and the elbow zone the label is used. |
| G-A4 | pass | `tests/test_analysis_inputs_hash.py` G-H1 on `yaw_room`, in a root holding only the declared files. A comment, another entry, and an unread cell of the sections CSV leave the hash. Each of the 81 read values moves it, as does the model or polarity file. |
| G-A5 | pass | Two in-process builds are byte-identical and equal the committed file. |
| M3 (your ruling) | pass | The recomputed set's summary equals `upper_arm_flexion_clearance.json#/keep_out/upper_arm_R` and the clearance script's own `keep_out()`: 0.0970 l, stations 163.0 to 265.0, deepest 26.49 mm, ant/med/post/lat 0.0606 / 0.0119 / 0.0033 / 0.0212 l. |

Joe signs off this table.

## A1: the budget r(s), at the ledger's stations

Upper-arm field frame, mm. Below SJC = station − 36.0, the ledger's joint station; the CAD y is its negative.

- **Columns.**
  - "Coaxial skin": the radius about axis 3 under the pinhole rule.
  - "Ledger's rule": the same with the region label everywhere.
  - "Tube outer": the column's outer radius, the least of the skin, M3 and harness limits.
  - "Box Ø": twice the bore.
- **Rows.** \* marks rows above the baseline's start (the room without the proxy only).
- **The harness** sits outside the column at every row, on the medial side to station 190 and posterior from 200. Its limit, 30.3 to 44.0 mm from the axis, never binds.

| Station | Below SJC | Ledger cheb_r_t5 | Free centre, pinhole rule | Coaxial skin (side) | Coaxial, ledger's rule | M3 | Tube outer | Wall (rule) | Box Ø | Binds |
|---|---|---|---|---|---|---|---|---|---|---|
| 70\* | 34 | 27.74 | 36.37 | 27.52 (lat) | 27.43 | none | 27.52 | 1.50 (floor) | 52.0 | skin |
| 80\* | 44 | 34.75 | 34.75 | 26.52 (lat) | 26.52 | none | 26.52 | 1.50 (floor) | 50.0 | skin |
| 90 | 54 | 33.71 | 33.71 | 25.52 (lat) | 25.52 | none | 25.52 | 1.50 (floor) | 48.0 | skin |
| 100 | 64 | 32.71 | 32.71 | 25.02 (lat) | 25.02 | none | 25.02 | 1.50 (floor) | 47.0 | skin |
| 110 | 74 | 32.01 | 32.01 | 24.52 (lat) | 24.52 | none | 24.52 | 1.50 (floor) | 46.0 | skin |
| 120 | 84 | 19.21 | 31.70 | 24.02 (lat) | **3.35** | none | 24.02 | 1.50 (floor) | 45.0 | skin |
| 130 | 94 | 21.11 | 31.22 | 24.02 (lat) | **7.61** | none | 24.02 | 1.50 (floor) | 45.0 | skin |
| 140 | 104 | 30.67 | 30.67 | 24.02 (lat) | 24.02 | none | 24.02 | 1.50 (floor) | 45.0 | skin |
| 150 | 114 | 30.11 | 30.11 | 24.02 (lat) | 24.02 | none | 24.02 | 1.50 (floor) | 45.0 | skin |
| 160 | 124 | 29.35 | 29.35 | 24.00 (lat) | 24.00 | none | 24.00 | 1.50 (floor) | 45.0 | skin |
| 170 | 134 | 28.54 | 28.54 | 24.00 (lat) | 24.00 | 28.91 | 24.00 | 1.50 (floor) | 45.0 | skin |
| 180 | 144 | 27.98 | 27.98 | 24.00 (lat) | 24.00 | 23.91 | 23.91 | 1.50 (floor) | 44.8 | M3 |
| 190 | 154 | 27.64 | 27.64 | 24.22 (lat) | 24.22 | 18.92 | 18.92 | 1.50 (floor) | 34.8 | M3 |
| 200 | 164 | 27.26 | 27.26 | 24.15 (lat) | 24.15 | 13.91 | 13.91 | 1.51 (area) | 24.8 | M3 |
| 210 | 174 | 27.04 | 27.04 | 24.32 (lat) | 24.32 | 8.94 | 8.94 | 2.60 (area) | 12.7 | M3 |
| 220 | 184 | 26.68 | 26.68 | 24.35 (lat) | 24.35 | 3.92 | 3.92 | cannot | 0 | column |
| 230 to 260 | 194 to 224 | 26.16 to 26.48 | as ledger | 24.50 to 25.47 (lat) | as pinhole | 0.03 | 0.03 | cannot | 0 | column |

- The free-centre radius equals the ledger's at every row but three:
  - at 120 and 130, the ledger is limited by pinholes;
  - at 70, it is limited by the arm/girdle label boundary, which the pinhole rule ignores outside the ball (finding 7).
- The coaxial radius is 6.1 to 8.2 mm under the free one from 44 to 114 mm below the SJC, and 0.8 to 5.4 mm under it distally. The free centre sits 6.2 to 9.2 mm medial of axis 3 over the first range, and 1.2 to 5.7 mm medial distally.

## A2: the longest coaxial box

1 mm stations, both range faces sampled. Length in mm, with its span in mm below the SJC. The zones are split at the ledger's pinch rows: the pinch zone is stations 110 to 130, 74 to 94 mm below the SJC.

**Baseline** (with the yaw stage proxy; the room Group B uses):

| D (mm) | Longest | Above the pinch zone | Through it | Below it |
|---|---|---|---|---|
| 30 | 113.7 (44.3 to 158.0) | 29.7 (44.3 to 74.0) | 113.7 (44.3 to 158.0) | 64.0 (94.0 to 158.0) |
| 32 | 112.7 (44.3 to 157.0) | 29.7 | 112.7 | 63.0 (94.0 to 157.0) |
| 34 | 109.7 (44.3 to 154.0) | 29.7 | 109.7 | 60.0 |
| 36 | 108.7 (44.3 to 153.0) | 29.7 | 108.7 | 59.0 |
| 38 | 105.7 (44.3 to 150.0) | 29.7 | 105.7 | 56.0 |
| 40 | 104.7 (44.3 to 149.0) | 29.7 | 104.7 | 55.0 |
| 42 | 101.7 (44.3 to 146.0) | 29.7 | 101.7 | 52.0 |
| 44 | 100.7 (44.3 to 145.0) | 29.7 | 100.7 | 51.0 (94.0 to 145.0) |
| 46 | 36.7 (44.3 to 81.0) | 29.7 | 0 | 0 |
| 48 | 13.7 (44.3 to 58.0) | 13.7 | 0 | 0 |
| 50 | 0.7 (44.3 to 45.0) | 0.7 | 0 | 0 |
| 52 to 70 | 0 | 0 | 0 | 0 |

**Without the proxy** (from the ball's lower face; reported only):

| D (mm) | Longest | Above the pinch zone | Through it | Below it |
|---|---|---|---|---|
| 30 | 128.7 (29.3 to 158.0) | 44.7 (29.3 to 74.0) | 128.7 | 64.0 |
| 38 | 120.7 (29.3 to 150.0) | 44.7 | 120.7 | 56.0 |
| 44 | 115.7 (29.3 to 145.0) | 44.7 | 115.7 | 51.0 |
| 46 | 51.7 (29.3 to 81.0) | 44.7 | 0 | 0 |
| 48 | 28.7 (29.3 to 58.0) | 28.7 | 0 | 0 |
| 50 | 15.7 (29.3 to 45.0) | 15.7 | 0 | 0 |
| 52 | 4.7 (29.3 to 34.0) | 4.7 | 0 | 0 |
| 54 to 70 | 0 | 0 | 0 | 0 |

The odd diameters to Ø42 are in `data/shoulder/yaw_room.json#/a2/without_proxy`. The proxy costs exactly its 15 mm at every diameter up to Ø44.

## A3: the pinch

- **Where.** The ledger's one pinch row is station 120: 84 mm below the SJC, CAD y −84.0. Its t5 circle has radius 19.21 mm, centred (15.16, 11.73) in the field frame.
- **What bounds it.** The circle's nearest excluded pixel is at field (−2.34, 3.23), CAD (−2.34, −84.0, −3.23). It is not skin: sd = 32.05 mm there.
  - The pixel is excluded by the region label alone. The two unlabelled voxels beside it, (−3.09, 2.98, −85.0) and (−3.09, 2.98, −83.0), belong to one 5-voxel unlabelled piece.
  - Each voxel sits 31.6 to 31.7 mm inside the skin, with 24 and 25 of its 26 neighbours labelled.
  - Seen from the circle's centre, the pixel lies posterior.
- **Height.** In the mesh, the pixel is at z 1280.2: **13.8 mm below** the thorax ledger's axilla (1294.0). The axis point at the station is at 1282.2.
- **The binding skin's side.** None, at the ledger's pinch: the bound is not skin. Under the pinhole rule the station's coaxial radius is 24.02 mm.
  - It is bound by the **lateral** skin at CAD (0.16, −84.0, 24.27), whose voxel carries the arm's region label. Its mesh height is 1296.8, 2.8 mm above the axilla's height, but on the lateral side of the arm, the side of the section opposite the fold.
  - The free inscribed radius is 31.70 mm, at (0.16, 8.23).
- **The axillary fold.** No. The binding element is an interior voxel, not the fold's skin. The brief's stop condition, "medial skin at axillary height", does not occur.
- **Memo 70 R6.** The hanging-pose relabel could not remove this pinch any more than the pinhole rule already does, because it is not a fold artefact: it is a hole in the label inside the arm. As far as this data says, a relabel would leave the coaxial room unchanged, because the lateral skin binds it. Whether the hanging pose moves that lateral skin, this data cannot say.

## Findings

1. **The ledger's pinch is a region pinhole, and G-A2 fails because of it** (your ruling: report the failure).
   - The ledger's own rows 120 and 130 are pinhole-limited, at both t = 0 and t = 5. At 120, the t = 0 circle (21.66 mm at (15.66, 15.73)) moves to 36.52 mm at (0.66, 7.73) with the label ignored, and the t5 circle from 19.21 to 31.70.
   - Memo 75 placed its disc at the displaced t = 0 centre, 22 mm off axis 3, where skin binds at 16.48 mm. So its "skin (10 samples)" was true of that disc, not of the section. The brief's premise ("memo 75 confirmed skin at a pinch of 19.2 mm") does not hold.
   - The pinhole rule's disc at that same centre reads 16.87 and 18.81 mm, 2.3 mm under the ledger: G-A2 fails at 120 and 130 by 0.34 and 0.30 mm beyond its 2 mm tolerance.
   - The test `test_ga2_the_pinhole_rules_disc_is_within_a_voxel_of_the_ledger_at_100_to_140` is a strict xfail: owner Joe; removed when the cache's pinholes are fixed and the ledger rebuilt; review by 2027-01-31. `docs/STATE.md` lists it.
   - It also answers adr-0025's open item, "the dip at 85 to 95 mm: fold or cut artefact": neither. It is an unlabelled hole inside the arm.
2. **Coaxial on axis 3, the lateral skin binds at every station, and the room is about Ø48 at the skin, not Ø64 to Ø70.**
   - The arm's section centre sits 6.2 to 9.2 mm medial of the SJC-to-elbow line from 44 to 114 mm below the SJC.
   - So the coaxial radius is 24.0 to 25.5 mm wherever M3 does not bind, against 26.2 to 34.8 mm for the free centre.
   - The 32 to 35 mm of adr-0025 D4(f) and memo 75 is the free-centre radius. An actuator turning about axis 3 cannot use it.
3. **M3 reaches axis 3, and no coaxial column fits from 179 mm below the SJC to the elbow zone** (the brief's "column cannot carry 125 mm²" finding, in a stronger form).
   - From station 180 (144 mm below the SJC) M3 binds before the skin. Its distance from the axis falls about 0.5 mm per mm: 23.9, 18.9, 13.9, 8.9, 3.9 mm at 144, 154, 164, 174, 184 mm.
   - At 179 mm it drops below 6.31 mm, the least outer radius that can hold 125 mm² at any wall. From 192 mm it covers the axis, to the elbow zone at 230.
   - The column and the housing being one part would not resolve this. Under M3 no rigid part may sit on axis 3 for the last 51 mm above the elbow zone, and the humerus's column must.
   - M3 is the forearm's 5 mm inner shell swept to 157°: soft tissue against soft tissue (memo 65 finding 1). As a keep-out for the column it is stricter than any real elbow allows.
   - It does not block Group A, and Group B's boxes end above it. It is a question for the elbow drive's concept (decision 1).
4. **The column, reported, not sized.**
   - Where the skin binds, the floor wall of 1.5 mm governs: the area wall at R 24 is 0.84 mm.
   - The elbow stop's 316.53 N·m (band 210.80 to 422.32, `upper_arm.json`) gives **128 MPa** on that tube (band 85 to 171), against σ_y 240 MPa [source needed].
   - Where M3 thins the tube it reaches 211 MPa at 154 mm below the SJC, 406 at 164 and 754 at 174. The worst sample in the baseline range is 1255 MPa at 178 mm, R 6.9 mm. These rows show only that a column cannot follow M3.
5. **The harness never binds.** The section's medial bulge holds the Ø6 bundle outside the column at every station (its limit 30.3 to 44.0 mm from the axis, against tube radii of at most 27.5). The rule "the side that leaves the most coaxial room" therefore costs nothing.
6. **`part.arm.upper_member`** (the CAD placeholder; `components/cad/upper_arm_R.yaml`): a box of half-widths 14.98 and 14.99 mm about axis 3, from the SJC to the elbow, i.e. its Ø30 tube's bounding box. Every coaxial box overlaps it. It is reported, not subtracted, as the brief says.
7. **Between the ball's lower face and station 80 the pinhole rule ignores the arm/girdle label boundary.** The unlabelled girdle piece reaches within 1.3 mm of the axis above station 79. At station 70 the coaxial radius differs by only 0.09 mm between the rules (27.52 against 27.43), so the room without the proxy is not inflated by it. The free-centre radius there, 36.37, is.
8. **I changed an existing test helper.** In `tests/test_analysis_inputs_hash.py`, G-H1's "another entry" step for a CSV edited a row no address reads. `yaw_room` reads `cheb_r_t5_mm` on every row (G-A1), so there was none, and the step raised. When every row is read, it now edits an unread column of a read row. The other four scripts take the old branch unchanged and pass.
9. **Axis 3's position carries the elbow node's 7 mm anteroposterior bar** (adr-0045 D6(a)), up to 1.6° of tilt. The lateral skin, which binds the free stations, moves little with an AP shift. M3, 63 % anterior, moves with it. Not measured here.

## What every number is

- **Read by address** (81 values, through `INPUTS_DECL`):
  - R_B, from `room.json`;
  - t and the 30 kN rating, from the upper-arm inputs;
  - the stop moment and its band, from `upper_arm.json`;
  - the harness, from the packaging inputs;
  - M3's summary, sweep and step, from the clearance file;
  - the joint station, length, zone, pinch rows and voxel, from the arm ledger;
  - the axilla, from the thorax ledger;
  - every row's `cheb_r_t5_mm`, and the centres at 100 to 140, from the sections CSV;
  - the member's primitive, from the CAD registry;
  - the inputs file's 9 entries.
- **Read whole:** the model and `checks/joint_polarity.yaml` (the poses).
- **Caches:** sha256 `d05153baaee7…` (upper arm) and `cb4c985d6127…` (forearm). Each is checked against `room.json` and the clearance file, and its inputs hash against its ledger's `770c1272e683`. The field's top equals the ledger's joint station (36.0), so the SJC is its origin.
- **Computed** (`analysis/yaw_room.py`):
  - `Room.station`: every radius, wall and box;
  - `m3_set`: M3, from `elbow_flexion_clearance`'s `Clipped`, `poses`, `_apply` and probe check;
  - `dip`: G-A2;
  - `pinch`: A3;
  - `boxes` and `longest_run`: A2.
- **Output:** `data/shoulder/yaw_room.json` (`yaw-room/1`), inputs `sha256:` as committed. 23 s per build.

## Tolerances and choices

- **From the brief:**
  - t = 5;
  - the stage height of 15 mm;
  - σ_y 240 MPa (source needed);
  - the 1.5 mm wall floor;
  - Ø30 to Ø70 in 2 mm steps;
  - the lead diameters;
  - G-A2's and G-A3's one voxel (2 mm).
- **From you this session:**
  - coaxial on axis 3;
  - M3 recomputed and checked;
  - 1 mm box stations;
  - the zones split at the ledger's pinch rows ±10 mm (one ledger station);
  - G-A2 reported failing.
- **Mine:**
  - **The raster.** `field.Section`'s 0.5 mm raster, and a radius is the nearest excluded pixel less half a pixel. This is the ledger's own Chebyshev convention, so G-A1 compares like with like. Resolution about 0.35 mm.
  - **G-A1's tolerance:** 0.005 mm, half the ledger's print precision.
  - **M3 at a point:** trilinear on its voxel set, held at 0.49, as the region label.
  - **The harness:**
    - its centre's room checked on the held piece that holds the axis;
    - M3 excluded from it as well (conservative: a bundle in tissue the forearm sweeps would be pinched);
    - outside the column or inside the bore, whichever leaves the larger box.
  - **The ledger length check** at 0.005 mm: the ledger prints `length_mm` 291.23, and the field holds 291.2347.
  - **G-A2** uses memo 75's dip-check machinery (`shoulder_room`'s disc, bisection to 0.5 mm, the CSV's centre), so its numbers are comparable with 3.2 and 14.1.

## My mistakes

- **My first build stopped on my own check:** the field's length against the ledger's at 1e-6 mm, where the ledger prints 0.01. I set it to the ledger's precision; no number moved.
- **My synthetic pinhole was first placed at station 130,** midway between two voxel layers, where a one-voxel hole interpolates to 0.5 and the 0.49 threshold still holds it. I saw it before the first run and moved it to a voxel-centre layer, station 131; the test's comment says why.
- **The tests failed first only at collection** (no script). The script's design came from a scratch exploration earlier in the session, so "test first" held for the repo, not for the method.
- **G-H1 failed on my script because of the helper's assumption** (finding 8). I changed the helper, not the script.

## Questions for Joe

1. Sign off the gate table, with G-A2's failure as explained (finding 1)?
2. M3 against the column (finding 3): keep M3 hard for Group B and send the column question to the elbow concept (recommended), or rule now?
3. The loaded speed row for Group B: 180 or 360 deg/s (the brief's prerequisite)?
4. The `tools/envelope` pinhole fix (memo 75 question 6): it would correct the ledger's rows 120 and 130 and retire this memo's xfail. When, and under which brief?
5. adr-0025's open item on the dip at 85 to 95 mm, and D4(f)'s "inscribed radius 32 to 35 mm": an Amendments line pointing here (findings 1 and 2)? That record is yours to amend.

## Timings

| Run | Result |
|---|---|
| `analysis/yaw_room.py` | 23 s |
| `tests/test_yaw_room.py` with `tests/test_analysis_inputs_hash.py` | 41 passed, 1 xfailed, 152.7 s |
| `fy test`, before the task commit | 3055 passed, 29 skipped (25 on unchanged inputs), 1 xfailed, 947.94 s, 6 logical CPUs |
| `fy test --quick`, task commit | 1427 passed, 1 skipped, 243.24 s |
