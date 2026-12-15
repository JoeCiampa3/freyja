# Freyja spine column: design spec for the 3D model (round 3)

Status: research product of Daedalus run dg-007-spine-column-r3, for Joe's review. It supersedes round 2's spec
(`experiments/dg-006-spine-column-r2/package/spine-design-spec.md`) and is the only source the Hephaestus 3D-model brief needs.
Nothing here is accepted until Joe says so. Every value cites a claim in `package/claims.md` as (C<n>), or a round 2 claim as
(C<n> of dg-006), or is marked **open** or `[design]`. Units: mm, N, N m, MPa, deg unless stated.

## For Joe: the first page

**What this spec is.** The inputs for the 3D vertebra model of the moving column T9/10 to L5/S1 and of the twist joint in the
block. It says what is settled enough to model now, what is a first cut, and what is open.

**The main job did not succeed.** No stock spring set shares the bend at the lower lumbar levels. Forward-back units fit at
T9/10 to L1/2 only; L2/3 to L5/S1 have no forward-back unit and L5/S1 has no side unit (C5, C24). The reason is energy: at
T_full 1200 N a lumbar level needs 4.06 J (L2/3) to 6.51 J (L4/5) of spring (C12), and a stock stack that stores it is 19 to 40 mm
longer than the plate-to-plate span (opposed stacks) or 3 to 17 mm longer (one stack in a push-pull cage) (C9). Round 2's ring
does not fit either (C39 of dg-006). The column that can be built today has no sharing element at L2/3 to L5/S1 and falls onto its
stops: 8 of 9 levels on a stop in every hold, 14.01 deg / 37.22 mm at hang lean 60 with no springs, 11.07 deg / 27.94 mm with the
stock springs that fit, against memo 121's 5.43 deg / 16.21 mm, which assumed the ring (C1, C6, C8). The ticket's Promising test
for the springs is not met by any case (C74).

**What did succeed, with conditions.** The twist joint at T8/9 works over the full 30.9 deg each way, but the ticket's Promising
test for it is **not met as written**: G4 as written fails (the housing stands 10.5 mm outside the bone outline, the shaft is inside
the vertebral bodies for 7 of its 77 mm, the sleeve reaches 12.25 mm into the canal), and G5 rests on fetch-summary bearing ratings
(static factor 1.60 against 1.5; a rating 6 % lower fails). It is met only if Joe accepts the reshaped block (a Negotiable crossing:
0 mm of visible difference under the skin from the housing, 20.8 mL of cage room, the unused canal) and the rating is confirmed from
the maker's table (C73, C75). The pivot seats now fit the real bone outline at 9 of 9 levels with front/back 0.57 held (C44, C45). Plates, bushes,
pads, cup material, the range table, the solver and slider page, the BOM, the tolerance table and the test plan exist (C4, C49,
C51, C52, C57, C64, C68).

**Status by sub-assembly.**

| Sub-assembly | Status | The number that decides it | Claim |
|---|---|---|---|
| Twist joint at T8/9 (shaft, two 6805, sleeve, stop, drive hub) | first cut: G4 as written fails, passes only with the block reshaped (Joe to accept) | static factor 1.60 against 1.5, ratings fetch-summary; housing 10.5 mm out of the bone outline | C34, C73, C75 |
| Block split at T8/9, ribs 9 and 10 riding with the chest | settled | rib clearance 1.94 mm against 1 mm | C36, C38 |
| Pivot seat position and sphere radius per level | settled | worst margin 0.00 mm, 9 of 9 fit | C44 |
| Cup material | first cut | Ertalyte TX standing ratio 0.7652 (borrowed allowable) | C49, C62 |
| Centre tube, 5 mm end plates, spools at T10 and T11 | first cut | plate 108.6 against 160.0 MPa (minimum yield unsourced) | C51 |
| Levers, 0.57 ratio | settled | ratio held at 9 of 9 | C45 |
| Tendon bosses | **open** | up to 17.9 mm outside the bone against 10 mm | C45 |
| Back bushes against the canal | **open** | least gap -1.17 mm against 1 mm | C45 |
| Tube mouths, flares | **open** | 5 mouths have no room for the 50 mm flare | C53 |
| Mouth bushes | first cut | print 2.41 MPa standing against 2.56 | C52 |
| Stop pads and backings | first cut, pads vs bosses **open** | overlap at 8 of 9 levels, up to 2.09 mm | C52 |
| Preload | first cut, **open** | searched with the ring, not re-searched without it | C46, C59 |
| Sharing element (springs or ring) | **open** | no stock unit at L2/3..L5/S1 forward-back, L5/S1 side | C5 |
| Column anti-twist below the joint | first cut | 1.61 deg play each way | C40 |
| Wiring sheaf | 10 mm settled; 12 mm and twist rate **open** | 427 deg/m against a recalled 180 | C42, C54 |
| G1 in house | **fails on one feature, on a guessed tolerance** | cup pocket depth +/-0.02 mm (a guess); at +/-0.05 G1 passes | C55 |
| Walking lock, sensing | frozen, carried | IMU on L1, bottom three levels free | C32 of dg-006 |
| Damping and wobble | not redone, carried | damping ratio 0.005 to 0.007 | C30 of dg-006 |

**What the 3D model may start on, and what it must reserve.**

- Start: the block with the twist joint at T8/9 (section 11); the junction and lumbar vertebrae T10 to L5 with the moved pivot
  seats, cups, domes, centre tubes, the T10 and T11 spools, 5 mm end plates, tendon tubes, bushes and stop pads (sections 3 to 7).
- Reserve: a mounting face (tab) on the **front** and on the **back** of each end plate for a sharing element that is still open
  (section 8). Keep the side sites clear.
- Do not model a spring set. None is chosen. The stock units in `data/spring_set.json` cover 12 of 18 level-axes and do not make
  the column pass (C5, C8, C24).

**Ten numbers that matter.**

| Quantity | This round (lead column as detailed) | Round 2 | Claim |
|---|---|---|---|
| Hang lean 60, redistribution / chest shift, buildable, no springs | 14.01 deg / 37.22 mm | 5.43 deg / 16.21 mm with a ring that does not fit | C1, C6 |
| Same, with the stock springs that fit | 11.07 deg / 27.94 mm | none | C8 |
| Levels on a stop in a hold, no springs / stock / ring | 8 / 4 / 2 of 9 | ring assumed | C60 |
| G2 dead band at reversal, no springs / stock | 3.815 / 0.07777 deg | 0.000 deg | C7, C61, C6 of dg-006 |
| Nod, walking p95 unsealed / sealed, no springs | 5.333 / 1.778 deg (bar 1.0) | 0.85 / 0.97 deg | C61, C14 of dg-006 |
| Preload back / front / side; standing squeeze | 941 / 1400 / 300 N; 2941 N | 882 / 1300 / 300 N; 2782 N | C59, C14 of dg-006 |
| Pivot seat on the real outline | 9 of 9 fit, worst 0.00 mm | 7 of 9 fail, worst -2.00 and -13.5 mm | C44, C39 of dg-006 |
| Largest standing pivot pressure; cup | 11.53 MPa (L1/2); Ertalyte TX at 0.7652 | 9.6 MPa; POM at 10 MPa unsourced | C62, C10 of dg-006 |
| Twist range each way; level; bearings | 30.9 deg; T8/9; two 6805 | 7.1 deg; T9/10; none | C32, C34, C25 of dg-006 |
| Cable factor at the x1.12 corner, least, no springs | 4.628 (bar 4.0) | 6.0 | C60, C19 of dg-006 |

**Decisions for Joe** (each also in section 18):

1. The sharing element. Recommended: keep modelling without it and reserve the tabs; choose a rescue lever (section 8.4).
   None is pulled here (C11).
2. The basis. This round's share basis is literature shares: in vivo where it exists; the junction forward-back totals come from
   White and Panjabi's compilation (6 to 12 deg, representative values, mostly in vitro), split by an unsourced rule, and no in
   vivo per-level junction figure is in the folder. V1's junction ranges are 45 to 68.3 % below those values, so on that basis no
   spring set can meet the share bar while those stops stand; the stop floor at a forward 75 deg lean is 6.62 deg on the
   representative values and 0.95 to 11.79 deg over the table's printed limits, so its size is only as good as the compilation
   (C3, C66). Recommended: rule which basis scores m1, and get an in vivo junction source before the floor decides anything.
3. Twist joint: accept T8/9, a reshaped block at the joint (G4 as written fails; the Negotiable crossing costs 0 mm of visible
   difference under the skin from the housing and 20.8 mL of cage), the 26.8 mm spinous step at full twist, retaining compound on
   two seats, ribs 9 and 10 riding with the chest (C73, C39, C43, C38). Recommended: yes to each (`twist-fit/README.md`), and
   confirm the 6805 rating from NSK's own table before calling the joint promising (C75).
4. G1: widen the cup pocket depth to +/-0.05 mm; the +/-0.02 band is a guess and G1 passes at +/-0.05 (C55). Recommended: yes.

**What would change the conclusion.** A stock or custom unit that stores 4 to 6.5 J inside a 21 to 37 mm span (C12); a ruling
that accepts custom balanced units (C10); a lumbar range reduction (C11); an in vivo junction forward-back source, which could
move the stop floor anywhere from about 1 to 12 deg (C3); the bearing maker's PDF giving a static rating 6 % lower than the
fetch-summary value, which would fail the twist joint (C75).

## Words used

| Word | Meaning here |
|---|---|
| Level | The joint between two neighbouring vertebrae. T9/10 joins T9 and T10 |
| Block | T1 to T9, rigid, printed. Split at T8/9 by the twist joint (upper piece T8 and above, lower piece T9) |
| Junction | T9/10 to T12/L1 |
| Lead column | Round 2's L2 as detailed this round: pivots moved, sphere radius per level, new levers, preload 941 / 1400 / 300 N (C59) |
| Sharing element | Whatever sets each level's stiffness so the bend spreads like a curve: round 2's ring, or springs. None fits (C5) |
| Redistribution, chest shift | Lower-versus-upper shift of bend in deg, and the chest's displacement in mm, measured as memo 121 did (C1) |
| Round 2 basis, literature basis | Round 2's per-level shares (memo 121's), and this round's range table's literature shares (`rom.json`, key `invivo`): in vivo where it exists; junction forward/back from a mostly in-vitro compilation, split by an unsourced rule (C2, C3) |
| T_full | The spring force at the end of a level's range (C12) |
| Dead band | Block rotation at a load reversal with nothing resisting it, here a level snapping stop to stop (C7) |
| Nod | Block rotation under load with the drive shafts held |

Round 2 section to this section: 1 to 1, 2 to 2, 3 to 3, 4.1 to 4.1, 4.2 (ring) to 8, 4.3 to 4.3, 4.4 to 4.4, 5 to 5, 6 to 6,
7 to 7, 8 to 9, 9 to 10, 10 to 11, 11 to 12, 12 to 13, 13 to 14, 14 to 15, 15 to 16, 16 to 17, 17 to 18.

## 1. What changed from round 2, and why

| Round 2 said | This spec says | Why (claims) |
|---|---|---|
| A cast urethane ring per level sets the stiffness | **No sharing element is specified.** Reserve front and back tabs on the end plates | No ring fits (C39 of dg-006). No stock spring set fits L2/3..L5/S1 (C5, C9, C12). Section 8 |
| Memo 121's 5.4 deg / 16 mm is the fallback | The buildable fallback is the column on its stops: 14.01 deg / 37.22 mm at hang lean 60, 3.815 deg dead band | Memo 121 assumed the ring (C6, C7) |
| Pivot centred on the disc centre, r_p 12 everywhere | Pivot moved forward up to 1.75 mm (L5/S1 1.0 mm back and 1.0 mm deeper); r_p 11.5 to 12 mm per level; fits 9 of 9 | C44 |
| Levers back 32.3 to 48.8, front 0.57 of back | Back 33.55 to 48.8, front 19.12 to 27.82, ratio 0.57 held | C45, C59 |
| Preload 882 / 1300 / 300 N, squeeze 2782 N | 941 / 1400 / 300 N, 2941 N, found by round 2's rule on the ring column | C46, C59 |
| POM cup, 10 MPa limit unsourced | Ertalyte TX (PET-P) cup; POM-C marginal (ratio 1.031 or 0.9889 by route) | C47, C49, C62 |
| End plates 6 mm `[design]` after 3 mm failed | 5 mm 6061-T6; T10 and T11 milled as one-piece spools | C51 |
| Mouth bushes "at least 5.2 mm", not sized | Flanged bush 8 OD x 6 bore x 5 long, flange 12 x 1 | C52 |
| Stop pads 50 mm2, urethane face | UHMW-PE pads on aluminium backings, sized to 10.5 MPa | C52 |
| Twist: single joint at T9/10, 7.1 deg | Two-bearing hollow shaft at T8/9 inside the block, 30.9 deg each way | C32, C34, C36 |
| Junction facets open for twist (6.6 deg undriven) | Facet stop faces with UHMW pads at every level: 1.61 deg play over the column | C40 |
| Twist range 33 deg T1-S1 (unsourced) | 28.9 to 30.9 deg from primary sources | C64 |
| 12 mm sheaf through 13 mm bores | 10 mm sheaf passes the 16 x 13 tube; 12 mm needs 18 x 14 and raises pivot pressure to 12.66 MPa | C54 |
| Every source fetch-summary | Range table from extracts read in full: in vivo where it exists, thoracic forward-back from a mostly in-vitro compilation; makers still fetch-summary | C64, C65, C69 |

What did not change (frozen): the pivot family; printed vertebrae in V1; T1 to T9 rigid apart from the twist split; the bottom
three levels free in walking; an IMU on L1; no crossed rollers; actuators are Harmonia's.

## 2. The column at a glance

| | Value | Claim |
|---|---|---|
| Moving levels | 9: T9/10, T10/11, T11/12, T12/L1, L1/2, L2/3, L3/4, L4/5, L5/S1 | |
| Separate printed vertebrae | 8: T10 to L5 (T9 is the block's lower piece, S1 the pelvis) | `bom.json` `bom` (no claim) |
| Twist joint | T8/9, inside the block, 30.9 deg each way, stop at 32.9 deg | C32 |
| Forward / back / side range (V1 stops) | 57.1 / 20.4 / 31.4 deg, carried from round 2 | C2 of dg-006 |

Per-level range, deg. V1 is the stop each level is built to (carried from round 2, C3 of dg-006). "Literature" is this round's
range table (`data/rom.json`, key `in_vivo`): the junction forward-back totals are White and Panjabi Table 2-3's representative
values, a compilation, mostly in vitro (tag `compilation`); lumbar totals, side bend and twist are in vivo. The forward/back split
inside each total is `unsourced` (C70, C71).

| Level | V1 forward | V1 back | V1 total | Literature total (`fe_total_deg`; junction a compilation) | V1 under literature | V1 side each way | In-vivo side (`lb_each_way_deg`) | In-vivo twist each way (`twist_design.json` `range.in_vivo_per_level_deg`) | Twist play built, deg (`anti_twist_below.per_level.play_deg`) |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 1.98 | 1.32 | 3.30 | 6.0 | -45 % | 1.6 | 1.6 | 2.7 | 0.20 |
| T10/11 | 2.16 | 1.44 | 3.60 | 9.0 | -60 % | 1.8 | 1.8 | 2.6 | 0.20 |
| T11/12 | 2.28 | 1.52 | 3.80 | 12.0 | -68.3 % | 2.3 | 2.3 | 1.3 | 0.20 |
| T12/L1 | 2.52 | 1.68 | 4.20 | 12.0 | -65 % | 2.2 | 2.2 | 0.5 | 0.19 |
| L1/2 | 6.09 | 3.81 | 9.90 | 9.9 | 0 | 5.2 | 5.0 | 1.0 | 0.20 |
| L2/3 | 8.84 | 2.66 | 11.50 | 11.5 | 0 | 5.7 | 5.5 | 1.0 | 0.17 |
| L3/4 | 11.26 | 0.94 | 12.20 | 12.2 | 0 | 5.7 | 5.0 | 1.5 | 0.15 |
| L4/5 | 12.74 | 1.96 | 14.70 | 14.7 | 0 | 4.3 (+43.3 %) | 3.0 | 1.5 | 0.13 |
| L5/S1 | 9.19 | 5.11 | 14.30 | 14.3 | 0 | 2.6 (+73.3 %) | 1.5 | 1.0 | 0.16 |

Sources: C66 (differences, T9/10 total 6 deg `compilation`), C64 (twist), C40 (play). The junction totals are White and Panjabi
Table 2-3, representative values, mostly in vitro, sources not given per value (`rom-table.md`); no in vivo per-level junction
forward-back figure is in the folder (C3). Per-level values other than those C66 names have no claim of their own.

What T1 to T9 rigid gives up: 37 deg of forward-back bend (26.7 % of T1-S1, on the compilation), 9.9 deg of side bend each way
(26.2 %, in vivo), 14.3 deg of twist each way (52.2 %, in vivo); the twist joint returns the twist (C65).

Gates for the lead column as detailed (computed in `data/lead_column.json` `cases.<case>.gates`, C72):

| Gate | No springs | Stock springs that fit | Claim |
|---|---|---|---|
| G1 in house | FAIL: cup pocket depth +/-0.02 mm | FAIL, same | C55, C72 |
| G2 no lost motion (memo 123 signed bound) | FAIL: 3.815 deg | FAIL: 0.07777 deg | C7, C61 |
| G3 no bonded per-level assembly | pass | pass | C72 |
| G4 fit | FAIL: canal -1.17 mm, pads over bosses at 8 of 9, bosses 17.9 mm out | FAIL, same, plus 4 levels with no unit | C45, C52, C72 |
| G5 strength | FAIL: cable bend radius at 5 mouths | FAIL, same, plus spring life not shown | C53, C72 |
| Nod bars | FAIL: 5.333 deg walking unsealed | FAIL: 1.736 deg walking sealed | C61 |

## 3. Geometry and frames

| Item | Value | Source |
|---|---|---|
| Repo state the package was computed on | main at 9848887 (PRs 130 and 132 merged); literature extracts from `claude/spine-r3-literature` at c08bce3 | `proposal.md` (no claim) |
| Meshes | regenerated from the committed skeleton fit into `inputs/meshes/` (gitignored), never `/mnt/project-files/` copies. Per-file hashes are not recorded in the package: **open** | conventions; `scripts/meshlib.py` `sha12` |
| Frame | mm; global x anterior, y up, z right (CAD workbench, mesh posture). Level-local [ap, n, ml]: origin at the disc centre, ap forward positive, ml right positive | round 2 `levels.json` (C1 of dg-006) |
| Mesh accuracy | 2 mm decimated meshes: about +/-1 mm on every distance; rib cuts about +/-30 % on volume | C38, `twist-fit/fit-tables.md` |

Level geometry is carried from round 2 unchanged (C1 of dg-006). The model starts each vertebra from its regenerated mesh.

| Level | Height above floor | Disc depth | Disc width | Disc space | Front rim ahead | Canal centre behind | Lamina back face behind | Spinous tip behind | Facets behind / from mid-line |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 1236.1 | 29.5 | 30.7 | 5.9 | 15.2 | 19.8 | 34.3 | 51.3 | 25.7 / 13.3 |
| T10/11 | 1209.5 | 29.4 | 31.3 | 6.5 | 14.7 | 20.4 | 34.4 | 49.9 | 25.9 / 10.4 |
| T11/12 | 1181.5 | 30.9 | 31.9 | 6.9 | 15.2 | 19.1 | 33.8 | 49.5 | 26.4 / 11.1 |
| T12/L1 | 1150.0 | 30.4 | 33.4 | 7.5 | 15.3 | 18.2 | 29.8 | 51.7 | 28.4 / 9.1 |
| L1/2 | 1116.9 | 29.5 | 31.4 | 6.7 | 15.1 | 20.4 | 35.5 | 67.1 | 25.7 / 8.1 |
| L2/3 | 1084.1 | 31.9 | 36.1 | 6.3 | 16.5 | 20.7 | 33.5 | 68.6 | 33.2 / 11.8 |
| L3/4 | 1049.2 | 34.1 | 41.1 | 6.5 | 16.7 | 23.2 | 39.3 | 65.5 | 34.2 / 16.6 |
| L4/5 | 1013.5 | 37.9 | 50.6 | 8.5 | 18.6 | 25.5 | 42.2 | 60.8 | 33.2 / 22.0 |
| L5/S1 | 978.2 | 41.2 | 54.7 | 11.2 | 16.6 | 26.6 | 47.6 | 58.4 | 30.6 / 23.0 |

S1 face rule (new): the S1 face at the disc centre lies 8.78 mm below the disc mid-plane against a mean half-disc of 5.60 mm, so
the seat is cut 3 mm inside the real face, not the mean plane `[design]` (`detail.json` `pivot_fit.levels[8].faces.lower`, C44).

## 4. The joint at each level

### 4.1 The pivot and its seat

Each level: an aluminium dome on the upper vertebra's lower end plate in a cup seated in the lower vertebra's upper end plate
behind a rim (carried family, C2 of dg-006). The seat is moved to fit the real outline with a 1.0 mm print wall `[design]` (C44).

| Level | Seat moved forward (ap) | Dropped | r_p | Rim | Seat OD | Margin before (round 2 seat) | Margin now | Standing / peak MPa at 2941 / 3269 N |
|---|---|---|---|---|---|---|---|---|
| T9/10 | +1.25 | 0 | 11.75 | 1.0 | 25.5 | -1.38 | 0.13 | 10.54 / 12.47 |
| T10/11 | +1.25 | 0 | 12.00 | 1.5 | 27.0 | -1.25 | 0.00 | 9.88 / 11.75 |
| T11/12 | +1.50 | 0 | 11.75 | 1.0 | 25.5 | -2.25 | 0.00 | 10.56 / 12.74 |
| T12/L1 | +1.75 | 0 | 11.75 | 1.0 | 25.5 | -2.50 | 0.00 | 10.56 / 12.76 |
| L1/2 | +1.75 | 0 | 11.50 | 1.0 | 25.0 | -2.02 | 0.23 | **11.53** / 16.06 |
| L2/3 | +1.50 | 0 | 12.00 | 1.5 | 27.0 | -1.33 | 0.17 | 10.16 / 14.41 |
| L3/4 | 0 | 0 | 12.00 | 1.5 | 27.0 | 1.70 | 1.70 | 10.18 / 14.58 |
| L4/5 | 0 | 0 | 12.00 | 1.5 | 27.0 | 4.28 | 4.28 | 10.19 / 14.69 |
| L5/S1 | -1.00 | 1.0 | 12.00 | 1.5 | 27.0 | -3.47 | 0.00 | 10.12 / 14.11 |

Keys: `detail.json` `pivot_fit.levels[].chosen`, `pivot_pressure_new` (C44, C47); `lead_column.json` `as_detailed.r_p_mm`,
`pivot_shift_mm` (C59). Peak here is the ring column's 3269 N; without springs the largest pivot load is 3695 N and the peak
pressure 18.15 MPa (C62, C63). Per-level pressures other than L1/2's have no claim of their own.

- **Margins are zero at 5 of 9 levels.** The model gets no tolerance from the seat diameter there (section 17, check 2).
- **Tilt.** Round 2's cup tilt and pre-tilt per level were for r_p 12 on the disc centre (C10 of dg-006). Not recomputed for the
  moved seats: **open**, recompute in the model.
- **Friction.** Pivot friction band per level at 2941 N: 9.088 N m at mu 0.1, 18.18 N m at mu 0.2 (`spring_set.json`
  `buildable_today.springs_off.friction_band_nm`, no claim). With no sharing element any level whose net moment is inside that
  band stays where it was left (C7).
- **The pivot is untested.** Creep, wear, friction and stick-slip are rig items (`test-plan.md` Stage 1, C68).

### 4.2 Cup material

Rule `[design]`: the first of POM-C, Ertalyte TX, bearing PEEK whose worst long-term allowable covers 11.53 MPa (C49).

| Cup | Long-term allowable, MPa | Tag | Standing ratio, no springs / stock | Verdict | Claim |
|---|---|---|---|---|---|
| POM-C, ISO 604 route | 11.18 | fetch-summary | 1.031 / 1.041 | fails at L1/2 only | C62 |
| POM-C, own creep route | 11.66 | fetch-summary | 0.9889 / 0.9985 | passes by 1.1 % / 0.15 % | C62 |
| Round 2's POM limit | 10 | `[design, unsourced]` | 1.153 / 1.164 | fails at 8 of 9 | C62 |
| **Ertalyte TX (PET-P), chosen** | 15.07 | `borrowed` | 0.7652 / 0.7726 | passes | C49, C62 |
| Bearing PEEK (Ketron HPV) | 22.36 | `borrowed` | 0.5157 / 0.5207 | passes | C62 |

Largest peak ratio to a short-term limit: 0.3752 (C62). Wear on steel: PET-P 16.1 um per million cycles, POM-C 361.9 (derived
from fetch-summary, steel counterface, not anodised aluminium) (C49, C70). PET-P creeping less than POM is `unsourced` (C49).

### 4.3 The centre path

| Part | Spec | Numbers | Claim |
|---|---|---|---|
| Tube | 6061-T6 16 x 13 mm, bought, cut, faced; one per vertebra L1 to L5 and T12 (6) | 68.9 MPa at peak + 1.6 kN against 184.0; Euler margin 2783 (`detail.json` `tubes`, no claim) | C51 |
| Spool | T10 and T11: tube and both plates milled as one piece, because under 3 mm of tube is left between 5 mm plates | 2 spools | C51 |
| End plates | 6061-T6, **5 mm**, 18 in all (9 dome plates, 9 cup plates; the S1 anchor plate is L5/S1's cup plate) | 108.6 MPa at peak + 1.6 kN against 160.0 (240 MPa minimum yield `unsourced` / 1.5). 4 mm passes only on the 276 MPa typical yield | C51, C70 |
| Bore | 14 mm through dome, cup and plate | carried | C28 of dg-006 |

Height left for the tube per vertebra at 5 mm plates (body height less cup recess less two plates; `detail.json`
`height_stack.rows`, C51):

| Vertebra | T10 | T11 | T12 | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|
| Body height | 21.4 | 22.4 | 23.6 | 27.6 | 27.1 | 29.3 | 27.5 | 27.2 |
| Cup recess | 9.49 | 9.50 | 8.99 | 8.69 | 8.77 | 9.60 | 9.50 | 8.50 |
| Tube left at 5 mm | **1.91** | **2.90** | 4.61 | 8.91 | 8.33 | 9.70 | 8.00 | 8.70 |

If the minimum yield of 6061-T6 proves lower than 240 MPa, the plate thickness is open again (C51).

### 4.4 Shear and the facets

The cup carries shear (carried, C2 of dg-006). The facets now carry the column's anti-twist: a 6061 stop-face backing and a
replaceable UHMW-PE pad on each side of each level, 18 of each (C40, C58). Per level (`twist_choice.json`
`recommended.anti_twist_below.per_level`; C40 covers the totals):

| Level | Facet force at 1.5 x twist, N | Facet lever, mm | UHMW face needed, mm square | Play each way, deg | Bend friction walking, N m |
|---|---|---|---|---|---|
| T9/10 | 849 | 28.6 | 8.99 | 0.20 | 0.71 |
| T10/11 | 856 | 28.1 | 9.03 | 0.20 | 0.70 |
| T11/12 | 856 | 29.1 | 9.03 | 0.20 | 0.71 |
| T12/L1 | 863 | 29.8 | **9.07** | 0.19 | 0.72 |
| L1/2 | 838 | 28.6 | 8.93 | 0.20 | 0.72 |
| L2/3 | 653 | 33.4 | 7.89 | 0.17 | 0.86 |
| L3/4 | 562 | 38.0 | 7.32 | 0.15 | 0.73 |
| L4/5 | 472 | 43.1 | 6.70 | 0.13 | 0.69 |
| L5/S1 | 531 | 36.4 | 7.11 | 0.16 | 0.79 |

Total play 1.61 deg each way; worst bend friction 16.4 N m at factored twist, 0.86 N m walking (C40). The bone's own facet patch
would bear 34.8 MPa, so each facet face must be built up to the pad size (C40). The pad itself sees 10.5 MPa at the factored peak
(UHMW short-term 13.79 MPa: passes) and 0.62 MPa in walking (UHMW long-term 3.159 MPa, `borrowed`: passes); if a twist were held at
its peak UHMW would fail its long-term limit 3.32 times, and a 6061 pad would be needed (C40). The BOM carries 10 x 10 x 2 mm pads (C58). The dome
key alternative fails at 335 MPa in its POM slot (C40).

## 5. Tendons

### 5.1 Pattern

Six 4 mm 7x19 stainless tendons: back pair 9 mm either side of the mid-line, front pair 9 mm either side, one each side; back and
front on one stepped pulley at 0.57; the side pair on one pulley. Carried from round 2 (C12 of dg-006, C19 of dg-006).

### 5.2 Levers and bosses

| Level | Pivot ap | Back lever | Front lever (0.57) | Side lever | Front boss ahead of body | Back window at 0.57 |
|---|---|---|---|---|---|---|
| T9/10 | +1.25 | 33.55 | 19.12 | 21.35 | 5.17 | 33.55 to 40.55 |
| T10/11 | +1.25 | 33.65 | 19.18 | 21.65 | 5.73 | 33.65 to 39.15 |
| T11/12 | +1.50 | 33.92 | 19.33 | 21.95 | 5.63 | 33.30 to 39.00 |
| T12/L1 | +1.75 | 38.51 | 21.95 | 22.70 | 8.40 | 29.55 to 41.32 |
| L1/2 | +1.75 | 40.96 | 23.35 | 21.70 | 10.00 | 35.25 to 40.96 |
| L2/3 | +1.50 | 43.86 | 25.00 | 24.05 | 10.00 | 33.00 to 43.86 |
| L3/4 | 0 | 46.84 | 26.70 | 26.55 | 10.00 | 37.30 to 46.84 |
| L4/5 | 0 | 48.80 | 27.82 | 31.30 | 9.22 | 40.20 to 48.80 |
| L5/S1 | -1.00 | 45.40 | 25.88 | 33.35 | 8.28 | 44.60 to 45.40 |

Levers from the pivot centre (`lead_column.json` `as_detailed.levers_back_mm`, `levers_front_mm`, C59; `detail.json`
`levers.layout.rows`, C45). A free fit would give 0.53 (C45).

**The bosses do not fit (G4 fails).** With an 8 mm bush and a 1.5 mm print wall the boss surface stands up to 17.9 mm outside the
bone (front, L2) against the 10 mm allowance `[design]` (C45). Worst per vertebra, mm (`gates.G4.tendon_bosses.over_allowance`):

| Vertebra | T9 | T10 | T11 | T12 | L1 | L2 | L3 | L4 | L5 | S |
|---|---|---|---|---|---|---|---|---|---|---|
| Front | 11.6 | 14.1 | 13.8 | 15.0 | 17.5 | **17.9** | 16.3 | 17.7 | 14.0 | 15.4 |
| Side | 12.0 | 13.8 | 13.6 | 13.8 | 13.5 | 13.7 | 14.5 | 14.2 | 13.8 | - |
| Back | - | - | - | 10.1 | 12.1 | 12.1 | 12.5 | 11.7 | 11.6 | 11.8 |

If the 10 mm allowance applies to the boss surface (front tube centre at most 4.5 mm ahead of the body), 0.57 has no window at 6
levels (`levers.allowance_on_boss_surface`, C45 covers the gate only).

**The back bushes enter the canal.** Least gap -1.17 mm (T9/10 lower section, back left); also -0.95 (T9/10), -0.74 and -0.64
(T10/11) against a 1 mm print wall (C45; `clearances.endplate_sections`). **Open.**

### 5.3 Forces and cable

| | No springs | Stock that fits | Ring (comparison) | Claim |
|---|---|---|---|---|
| Least cable factor at x1.12, holds and full-range poses | 4.628 (left side tendon) | 5.099 | 6.043 | C60 |
| Bar | 4.0 `[design]` | | | C6 |

Cable: 4 mm 7x19 AISI 316, breaking load 8.34 kN (`fetch-summary`) (C70). Swaging costs about 10 % (`materials.json`
`cable.swage_reduction`, no claim). Bend rule 25 d, 50 mm radius (carried, C21 of dg-006).

### 5.4 Tubes, mouths, bushes, flares

| Item | Spec | Numbers | Claim |
|---|---|---|---|
| Liner | PTFE 6 OD x 4.5 ID, 48 | | C57 |
| Mouth bush | Flanged plain bush d 6 x D 8 x L 5, flange 12 x 1, bought (sintered bronze or iglidur class), pressed into an undersize printed bore, 96 | print 2.41 MPa standing (2.56 limit), 10.58 peak (13.33); 4.02 / 17.64 without a bush | C52 |
| Mouth placement | On the end-plate planes, on the bisector of the two tube directions, set back where facing mouths came within 3 mm | largest kink 26.0 deg (38.7 on the disc normal); least free cable 3.31 mm (0.44) | C53 |
| Capstan loss | Worst 34.6 % at mu 0.2 (back right, back-side pose) | | C53 |

**Five mouths have no room for the flare (G5 cable bend radius fails, open).** Flare length Rc sin(kink), room half the tube
(`routing.flares_not_fitting`, C53):

| Level | Tendon | Kink, deg | Flare upper / room | Flare lower / room |
|---|---|---|---|---|
| L1/2 | back L | 21.0 | 17.9 / 12.9 | 11.5 / 10.4 |
| L1/2 | back R | 26.0 | 22.0 / 12.9 | 10.7 / 10.3 |
| L2/3 | back R | 17.8 | 15.3 / 10.3 | 7.2 / 12.4 |
| L4/5 | back L | 13.4 | 11.4 / 10.4 | 11.6 / 8.8 |
| L4/5 | back R | 13.8 | 11.2 / 10.3 | 11.9 / 8.9 |

### 5.5 Ends and adjusters

Carried from round 2: M6 swage studs and locknuts at the block end; swaged terminals at the S1 anchor plate; the tendons run on to
Harmonia's drive module (C21 of dg-006; BOM rows, C57).

## 6. Preload

| | Value | Claim |
|---|---|---|
| Preload back / front / side | 940.9 / 1400 / 300 N | C59 |
| Standing squeeze | 2941 N in every case | C59 |
| Peak squeeze, ring column | 3269 N | C46 |
| Largest pivot load: no springs / stock / ring | 3695 / 4818 / 3269 N | C60, C63 |
| Lowest pivot load: no springs / stock / ring | 2420 / 610.1 / 1436 N (no lift-off) | C60 |

**This preload is not valid for the buildable column (open).** It is round 2's rule (least grid preload with a 300 N floor, both
nod bars, zero dead band) searched on family B, which carries the ring's stiffness (C46, C59). Without the ring the nod bars fail
at it (C61). No preload was searched for a column without the ring (C76). Retention: 614 N of squeeze per 0.1 mm of loop shortening
(C18 of dg-006); at the predicted PET-P wear, 10 % of the squeeze is lost after 331000 cycles (C68).

## 7. Stops and pads

Stop types carried from round 2: flexion strap between spinous processes, spinous process against spinous process through a pad,
side straps between transverse processes; every stop acts before the dome meets its rim (C20 of dg-006).

| Stop | Force, N | Pad | Pad size, dia x thickness | Stop shift at 1.5 mm thickness | Claim |
|---|---|---|---|---|---|
| Flexion strap anchor | 1428 | UHMW-PE (TIVAR 1000) on a 6061 backing | 13.2 dia x 2.0 | 0.054 deg | C52 |
| Side strap anchor | 915 | same | 10.5 dia x 1.5 | 0.100 deg | `detail.json` `pads.rows`, no claim |
| Spinous stop | 1031 | same | 11.2 dia x 2.0 | 0.054 deg | `detail.json` `pads.rows`, no claim |

No cast urethane grade keeps the stop within 0.1 deg at 1.5 mm thickness, so urethane pad thickness is open (C52). The backing is
at least the pad diameter, so the print under it bears at most 10.5 MPa, under 13.3 (`detail_tables.md` section 3).

**The spinous pads overlap the back tendon bosses at 8 of 9 levels (G4 fails, open).** In plan on the disc mid-plane, mm
(`pads.plan_clearance_spinous_to_back_bosses`, C52):

| Level | T9/10 | T10/11 | T11/12 | T12/L1 | L1/2 | L2/3 | L3/4 | L4/5 | L5/S1 |
|---|---|---|---|---|---|---|---|---|---|
| Clearance | -0.5 | -2.1 | -2.1 | -2.1 | +0.7 | -1.7 | -2.1 | -2.1 | -2.1 |

The two may sit at different heights; the CAD decides (C52). Per-level stop gaps for the new levers: **open**, recompute in the
model as stop lever x the level's range (round 2's rule, section 7 of round 2's spec).

## 8. The sharing element

**It does not exist for L2/3 to L5/S1. Nothing that fits stores enough energy.** Each level must reach its forward range at the
same tendon tension T_full (round 2's rule, C12 of dg-006). At T_full 1200 N the forward-back springs store (C12):

| Level | T9/10 | T10/11 | T11/12 | T12/L1 | L1/2 | L2/3 | L3/4 | L4/5 | L5/S1 |
|---|---|---|---|---|---|---|---|---|---|
| Energy, J | 0.6956 | 0.8 | 0.8 | 1.0 | 2.612 | 4.062 | 5.524 | 6.513 | 4.372 |

(T10/11 to T12/L1 from `spring_fit3.json` `part2.requirements.1200`, one decimal, no claim.) Side bend needs 0.908 to 1.585 J at
the lumbar levels (C12).

### 8.1 What was tried

| Site or unit | Result | Claim |
|---|---|---|
| Ring (round 2) | no listed urethane fits at any level | C39 of dg-006 |
| Midline between spinous processes (the ticket's placement) | 0 to 3.39 mm of diameter for a 20 mm unit; no stock spring fits at any level | C21 |
| All posterior sites (midline, gutter, transverse) | forward-back fits T9/10..T11/12 only; short by 4.78 to 8.38 mm at T12/L1..L3/4 | C22 |
| Gutter with back tendons moved | gain 0.27 mm; no forward-back unit fits | C23 |
| Front outriggers + side site, centring cartridges | 12 of 18 level-axes; L2/3..L5/S1 forward-back open | C24 |
| Front face, disc stacks, short lever | over the span by 19.17 to 40.22 mm (opposed), 2.94 to 17.43 mm (push-pull) | C9 |
| Canal, disc stacks | 8.18 to 12.82 mm of room against 13.5 mm needed | C9 |
| Balanced front + canal couple (custom rates) | 5.16 deg / 16.54 mm worst; no axial force on the pivot; not buildable | C10 |
| Leaf (A2) | strain or cable gate fails | C29 |
| Progressive knee spring (A3) | cable factor 1.20 | C30 |

### 8.2 What fits where (stock units, `data/spring_set.json` `levels`)

| Level | Forward-back | Side | Claim |
|---|---|---|---|
| T9/10 to L1/2 | front outrigger cartridge fits | side-site cartridge fits | C24 |
| L2/3, L3/4 | none | side-site cartridge fits (but L2/3 and L3/4 side units overlap by 2.04 mm) | C24, C27 |
| L4/5 | none | push-pull disc pair | C5 |
| L5/S1 | none | none | C5 |

The model does **not** place these units. They add 888.6 g by `spring_set.json` and 523.7 g by `bom.json` (the two disagree; C5,
C57). They improve the shape and the unsealed walking nod but turn no failing gate or bar into a pass (C8, C61, C72).

### 8.3 The interface to reserve `[design]`

| Item | What the model reserves | Number behind it | Claim |
|---|---|---|---|
| Front tab | a flat mounting face on the front of each end plate, ahead of the body `[design]` | a front-only unit pushes up to 1841 N into the pivot axis | C10 |
| Back tab | a mounting face on the back of each end plate beside the canal | a canal unit adds up to 2446 N | C10 |
| Span | the plate-to-plate distance between facing tabs is the unit's length budget | 21 to 37 mm per level (`spring_fit3_tables.md` section 4, no claim) | |
| Balance | front and back tabs on the same plate so a balanced pair puts no net axial force on the pivot | 2.274e-13 N for the couple | C10 |
| Volume | the cage zones beside the column; Harmonia's thorax is 54.2 to 103.1 % filled | 0.31 L thorax, 0.087 L abdomen for the units that fit | C27 |

The tab faces must not collide with the bosses or the stop pads (section 17, check 9). Their load rating is **open** until a unit
is chosen.

### 8.4 Rescue levers, none pulled (C11)

1. A third column of outriggers for the lumbar forward-back units.
2. Custom-wound or custom disc springs (not stock). The custom balanced couple gives 5.076 deg / 16.29 mm at hang lean 60, worst
   5.16 / 16.54, with cable factor 2.84 against 4.0 (C10).
3. Zero-breakaway opposed pairs: share error 126 % with stock preloads, 26 % with none (C11).
4. Reduced lumbar flexion range (energy scales with rate x range squared) (C11).
5. A bell crank per unit, turning the stack across the column (C11).
6. Non-stock canal discs under 12.5 mm (C11).
7. Accepting a breakaway with one stack in a push-pull cage (C11).

Ideas outside this goal, not computed: a second driven cable segment, or a kinematic coupling between neighbouring levels in place
of springs (`ideas.md`, no claim). None of the seven is yet in `docs/levers.md` (C11).

## 9. How the column behaves under load

Three cases of the lead column as detailed (`lead_column.json` `cases.<case>.round2_basis`), and the not-buildable couple.

| | No springs | Stock that fits | Ring (does not fit) | Couple (not buildable) | Claim |
|---|---|---|---|---|---|
| Hang lean 60, deg / mm, round 2 basis | 14.01 / 37.22 | 11.07 / 27.94 | 5.304 / 16.4 | 5.076 / 16.29 | C60, C10 |
| Hang lean 60, in vivo | 19.68 / 53.33 | 16.04 / 44.07 | 10.22 / 32.59 | 10.23 / 32.47 (no claim) | C60 |
| Worst hold, deg / mm | 20.39 / 45.45 | 14.63 / 28.62 | 5.39 / 16.67 | 5.16 / 16.54 | C60, C10 |
| Most levels on stops in a hold | 8 | 4 | 2 | 2 (no claim) | C60 |
| Standing: on stops / held by spring preload | 9 / 0 | 2 / 7 | 0 / 0 | - | C60 |
| Worst unloaded share error, in vivo | 3939 % | 515.6 % | 59.87 % | 515.6 % (no claim) | C60 |
| G2 dead band | 3.815 deg | 0.07777 deg | 0.0 | 0.0 (no claim) | C61 |
| First slack, back bend / side, N m | 50.72 / 18.29 to 19.72 | 50.72 / 21.03 to 21.34 | 63.41 / 22.35 to 22.86 | - | C61 |
| Nod governing / walk unsealed / walk sealed | 1.767 / 5.333 / 1.778 | 0.3876 / 0.1883 / 1.736 | 0.5135 / 0.8007 / 0.9584 | 0.4996 / - / 0.963 | C61, C10 |
| Held pitch stiffness sealed / unsealed, N m/deg | none (on stops) | none | 164.4 / 45.11 | - | C61 |

"None" means the +/-1 N m probe does not move the block because every level is on a stop or held by a preload; the real stiffness
is then the stop pads' compliance, which is not modelled (C61). The dead band without springs is a level snapping stop to stop over
-18.83 to 19.28 N m of side bend (memo 123's signed bound); with pivot and tube friction it becomes 3.788 deg of hysteresis at
mu 0.1 / 0.05 and 1.85 deg at 0.2 / 0.2 (C7).

Per-level angle at hang lean 60, round 2 basis, deg (`spring_fit3_tables.md` section 2, figure `figures/spring_fit3_shape.png`; no
claim per level):

| Level | Human share of the same total | Ring | No springs | Stock that fits |
|---|---|---|---|---|
| T9/10 | 1.3 | 0.1 | -1.3 | -0.4 |
| T10/11 | 1.4 | 0.5 | -1.4 | 0.0 |
| T11/12 | 1.5 | 0.8 | -1.5 | 0.0 |
| T12/L1 | 1.7 | 1.1 | -1.7 | 0.0 |
| L1/2 | 4.1 | 3.0 | 2.0 | 0.0 |
| L2/3 | 5.9 | 4.9 | 8.8 | 5.2 |
| L3/4 | 7.5 | 8.0 | 11.3 | 11.3 |
| L4/5 | 8.5 | 10.4 | 12.7 | 12.7 |
| L5/S1 | 6.1 | 9.2 | 9.2 | 9.2 |

What this means for Freyja: without a sharing element the junction sits on its back-bend stops while the lumbar levels sit on their
forward stops; the chest is 37 mm from where a human's would be. Figures: `figures/spring_fit3_column.png`,
`figures/spring_model_default.png`, `figures/spring_model_overlay.png`, `figures/spring_model_loaded.png`; the slider page
`spring-model.html` reproduces these to 0.004633 deg (C4).

## 10. Drive interface

| Axis | Shaft stroke, deg | Largest shaft torque, N m | Standing, N m | Claim |
|---|---|---|---|---|
| Forward-back, no springs | +22.85 / -15.55 (no claim) | 172.6 | 12.54 | C60 |
| Forward-back, stock set | +17.27 / -21.69 (no claim) | 165.6 | 12.54 | C60 |
| Forward-back, ring | +29.18 / -9.795 (no claim) | 114.8 (round 2: 113.4) | 12.54 | C60, C21 of dg-006 |
| Side, each way | 15.92 / 16.78 / 16.59 (no claim) | - | - | |
| Twist, at T8/9 | 30.9 each way | 44.0 factored (29.3 unfactored); walking 2.28 | - | C41 |

Pulley radii and tendon travel are round 2's (back 87.7, front 50.0, side 50.0 mm; C21 of dg-006) and were not recomputed for the
new levers: **open**. Twist drive: actuator body on the upper piece, output to the shaft top or the lower flange; stop lug at 25 mm
takes 1759 N (C41). Force at radius 15 / 20 / 30 / 40 / 50 mm: 2931 / 2198 / 1466 / 1099 / 879 N (`twist_choice.json`
`recommended.drive`, no claim). Where the actuator sits is Harmonia's.

## 11. Twist joint

**It works at full range, but G4 as the ticket writes it fails and G5 rests on fetch-summary bearing ratings, so the Promising
test is not met as written** (C73, C75). G4 as written ("inside the fitted vertebra outlines on the real outline, the body, and
under the skin over the spinous row") fails on the outline (10.5 mm out), the body (shaft inside for 7 of 77 mm) and the canal
(12.25 mm); it passes with the block reshaped at the joint, a Negotiable crossing whose cost is 0 mm of visible difference under the
skin from the housing, 20.8 mL of cage room and the canal, which this robot does not use. Model the reshaped block only once Joe
accepts it. Figure: `twist-fit/recommended.png`.

| Item | Spec | Claim |
|---|---|---|
| Level | T8/9, inside the block; upper piece T8 and above, lower piece T9 and the column | C36 |
| Axis | through a point 3.0 mm ahead of the disc centre on the mid-line, along the disc normal, 11.8 deg from vertical, top back. Methods disagree by 17.2 mm against a 14.35 mm half-depth | C31 |
| Range | 30.9 deg each way (high end of 28.9 to 30.9 primary T1-S1); hard stop 32.9 deg | C32, C64 |
| Bearings | two 6805-2RS (25 x 37 x 7), 45 mm apart; static factor 1.60 against 1.5 on x1.5 loads; life ratio 15.8; friction 0.068 N m; factored peak radial 1973 N | C34 |
| Shaft | bought induction-hardened steel tube 25 OD, 16 bore, 77 long; 71.5 MPa von Mises in the governing bend case (its own twist only), 77.5 MPa with the factored 44.0 N m twist at once, against 226.7; misalignment 1.37 arcmin | C41 |
| Sleeve | 6061, OD 43, seats 37.00 to 37.06 mm with retaining compound (maker's N7 fit is beyond the mill); seats span 55.0 mm, cut from both ends | C43 |
| Axial | lower bearing located (DIN 471 ring, screwed cover); upper outer ring floats on a wave spring `[design]` | `twist_choice.json` `recommended.shaft.axial` |
| Loads at T8/9 | twist 29.3 N m unfactored about the joint axis (1.72 x the ticket's 17); bend 60.6 unfactored, 90.8 factored | C33 |
| Ribs | L9, L10, R9, R10 ride with the chest; heads released from the lower vertebrae by 4698 mm3 of cuts; housing runs 4.35 mm into R7's head (re-root) | C38 |
| Spinous row | processes touch at +24 / -28 deg; 41.6 mm3 cut; step 26.82 mm at full twist, 9.0 at 10 deg (in vivo about 2.27) | C39 |
| Visibility | housing hidden: 37.0 mm to skin, 18.7 mm under the back envelope | C37 |
| Departure | parts up to 10.5 mm outside the bone outline; sleeve 12.25 mm into the canal outline; shaft inside the bodies for 7.0 of 77 mm: G4 as written fails; the reshaped block takes 20.8 mL of cage | C37, C73 |
| Stop | lug on a collar clamped to the shaft top, against two faces in the sleeve, UHMW pads, 1759 N at 25 mm | C41 |
| Anti-twist below | facet stop faces with UHMW pads (section 4.4); 1.61 deg play | C40 |

Level comparison and the thin-ring runner-up are in `comparison.md` section (e). T9/10 fails the rib gate (0.23 mm against 1 mm)
and crosses the Frozen wording; it would also cost 6 deg of forward-back and 1.6 deg of side bend (C36).

Gates (C73): G1 pass; G3 pass only "on the words" (retaining compound on the two seats is a bond); G4 as written FAIL (10.5 mm
departure, 12.25 mm into the canal, shaft 7.0 of 77 mm in bone); G4 with the block reshaped pass; G5 as written not shown (ratings
fetch-summary), on those ratings pass. Open items beside the gates: wiring twist rate; the 26.82 mm step.

## 12. Wiring sheaf

| Item | Value | Claim |
|---|---|---|
| Route | through the 13 mm tube bores and 14 mm joint bores on the bend axis, block to S1 plate (carried) | C28 of dg-006 |
| Sheaf diameter | 10 mm passes every level and pose in the 16 x 13 tube; rule bend radius 8 x d `[design]` | C54 |
| 12 mm sheaf | fails at L1/2, L2/3, L4/5, L5/S1 in the present tube; passes with an 18 x 14 tube and 15 mm joint bore, which raises standing pivot pressure to 12.66 MPa | C54 |
| Through the twist shaft | 16 mm bore; 427 deg/m each way over 77 mm against a recalled 180 deg/m; clamps 182.8 mm apart would meet it | C42 |
| Bottom exit | along the L5/S1 disc normal, turning outside the bone (carried) | C28 of dg-006 |
| Connectors | at the block and pelvis ends only (carried) | C28 of dg-006 |

## 13. Walking lock and sensing

Frozen: bottom three levels free, the rest sealed by hand-fitted gap blocks; a second IMU on L1 (C32 of dg-006).

| Item | Value | Claim |
|---|---|---|
| Free levels' side bend each way | 12.6 deg against the gait's 8.92 deg p95 | C67 |
| Free levels' twist | 4.0 deg (7.6 high) against 12.68 to 13.87 deg in the gait model; the twist joint covers it (30.9 deg) | C67, C32 |
| Human thorax-pelvis twist in walking | 7.65 deg each way at 1.4 m/s (`fetch-summary`) | C67 |
| Nod sealed walking, no springs / stock | 1.778 / 1.736 deg against 1.0 | C61 |
| Twist drive in walking | 2.28 N m | C41 |

## 14. Building it in house

### 14.1 Custom parts (326 parts: 291 milled on the DMC2, 8 printed, 27 cut from bought stock; C57)

| Part | Count | Process | Waits on |
|---|---|---|---|
| Printed vertebra T10..L5, PETG, 100 % infill | 8 | FDM, Neptune 4 Plus | rm.v1-printing-qualified |
| Dome with its 5 mm plate | 9 | DMC2, 3D contour, 4 mm ball | adr-0022 T1 axes |
| Cup, Ertalyte TX, 3 mm wall | 9 | DMC2, 4 mm ball | adr-0022 T1 (cut to the measured dome) |
| Cup plate with rim (S1 anchor plate at L5/S1) | 9 | DMC2, pocket interpolated | **cannot hold pocket depth +/-0.02 mm** (C55) |
| Spool T10, T11 | 2 | DMC2 from bar | adr-0022 |
| Stop pad backing / UHMW pad | 36 / 36 | DMC2 / cut and faced | |
| Facet backing / UHMW pad | 18 / 18 | DMC2 / cut and faced | C58 |
| Twist sleeve, lower flange, stop collar, drive hub, cover | 5 | DMC2 | adr-0022 T3 coaxiality across a flip (C43) |

Source: `bom.json` `bom` (C57, C58). No lathe: the shaft is bought ground, the bushes bought (C43, C57).

### 14.2 Bought parts

| Part | Count | Spec | Price |
|---|---|---|---|
| Deep-groove bearing 6805 | 2 | 25 x 37 x 7, 2RS or ZZ, normal clearance (NSK row fetch-summary) | not priced |
| Hollow shaft | 1 | ground 25 h6, bore 16, 77 long, flats both ends | not priced |
| 4 mm 7x19 AISI 316 rope | 6 tendons | MBL 8.34 kN (fetch-summary) | not priced |
| Centre tube 16 x 13 6061-T6 | 6 | specification only | not priced |
| Mouth bush 6 x 8 x 5, flange 12 x 1 | 96 | ISO 2795 / iglidur class | not priced |
| PTFE liner 6 x 4.5 | 48 | | not priced |
| Swage stud, locknut, terminal | 6 each | M6 | not priced |

None of the 31 bought rows is priced (C57). Every maker number is `fetch-summary`; the proxy refused every maker host (C69).

### 14.3 Tolerances against the shop (`data/tolerances.json`)

| Feature | Needs | Verdict | Claim |
|---|---|---|---|
| Dome and cup, radial mismatch | 0 to 0.110 mm (cup cut to the measured dome) | holds after adr-0022 T1 | `tolerances.json`, no claim |
| Cup pocket depth | +/-0.02 mm (a guess) | **cannot hold**; widen to +/-0.05 mm passes | C55 |
| Cup pocket diameter | +0.02 / +0.05 mm | holds after adr-0022 T3 bores | `tolerances.json`, no claim |
| Tendon tube position | +/-0.256 mm all one way, +/-0.647 mm random; print +/-0.2 mm guess gives 0.313 worst, inside 0.4 | holds after printing qualified | C56 |
| Plate thickness / flatness | +/-0.05 mm / 0.02 mm | holds after adr-0022 T4 / holds | `tolerances.json`, no claim |
| Sleeve bearing seats | 37 +0.000 / +0.060 | holds | C43 |
| Sleeve seats coaxial | across a flip | after adr-0022 T3 | C43 |

G1: 30 of 31 parts have a route; 14 of 40 feature rows wait on 8 named qualifications (C55).

### 14.4 Stringing and zeroing

Carried from round 2's section 13.4 (C21 of dg-006), with this round's bench tensions **open**: round 2's bench values were for
882 / 1300 / 300 N, and the bench values at 941 / 1400 / 300 N were not computed.

## 15. Damping and wobble

Not redone this round. Carried: the cables hold 0.988 of the strain energy; shock passes through (1.01 to 1.04); damping ratio 0.005
to 0.007; the drives must damp the trunk (C29 of dg-006, C30 of dg-006). New: the ring column's held pitch frequency is 8.201 Hz
sealed and 4.246 Hz unsealed (C61); without a sharing element the held stiffness is set by the stop pads, not modelled (C61), so the
frequencies of the buildable column are **open**. The largest single-level swing in sealed walking is 13.98 deg without springs,
13.0 with the stock set, 2.345 with the ring (`lead_column.json` `walking_sealed_largest_level_swing_deg`, no claim).

## 16. Mass and parts

| Group | Parts | Mass, g | Claim |
|---|---|---|---|
| Pivots, vertebrae and core, stops, tendons (round 2's scope) | 346 | 866.9 | C57 |
| Twist joint | 13 | 346 | C57 |
| Fasteners | 370 | 339.2 | C57 |
| Spring units (stock, partial; not to be modelled) | 440 | 523.7 | C57 |
| **All** | **1169 of 162 kinds** | **2076**, 22.2 % estimated | C57 |
| Round 2, B_custom_core | 208 | 858 | C57, C31 of dg-006 |

The column as specified here is every group but the spring units (`bom.json` `totals.by_group`). The 9 open spring level-axes are
not in the totals (C57).

## 17. What the 3D model must check

Tick each. The number that says pass is beside it.

1. [ ] **Meshes.** Regenerate from the committed fit; record each mesh's sha256 in the model brief. Pass: round 2's `levels.json`
   values reproduced within 1 mm (C1 of dg-006).
2. [ ] **Pivot seats.** Each seat at its moved position and r_p (section 4.1) inside both real endplate sections with a 1.0 mm
   print wall. Pass: margins at least those of `detail.json` (0.00 at 5 levels) (C44).
3. [ ] **Cup tilt.** Recompute each cup's tilt and pre-tilt for the moved seat and r_p; every stop acts before the dome meets the
   rim (section 4.1, open).
4. [ ] **Height stack.** 5 mm plates, cup recess and tube inside each body; T10 and T11 as spools. Pass: tube left 1.91 / 2.90 mm
   or more, spool where under 3 mm (C51).
5. [ ] **Plates.** With the real outline and the cup seat: stress at peak + 1.6 kN under 160 MPa (C51).
6. [ ] **Levers.** Tubes at the section 5.2 levers. Pass: front/back 0.57 within the tolerance of C56; lever error under
   +/-0.256 mm one way.
7. [ ] **Bosses.** Pass: boss surface within 10 mm of the bone. Expected to fail up to 17.9 mm (C45); report per boss.
8. [ ] **Canal.** Pass: at least 1 mm print between any bush and the canal. Expected -1.17 mm at T9/10 (C45).
9. [ ] **Reserved tabs.** Front and back tab faces on every end plate, clear of bosses, bushes, pads and neighbours over the full
   range by 1 mm `[design]`; report the plate-to-plate span at each level (section 8.3).
10. [ ] **Stop pads.** Spinous pad backing against back bosses: separate them in height or plan. Expected overlap up to 2.09 mm at
    8 of 9 (C52).
11. [ ] **Stop gaps.** Each gap = stop lever x level range (section 2); each level stops within 0.3 deg of its V1 range.
12. [ ] **Mouths and flares.** Every flare at the 50 mm cable radius inside half the tube. Expected to fail at 5 mouths (C53).
13. [ ] **Facet anti-twist faces.** Each facet built up to the UHMW pad (9.07 mm square worst) with play 0.13 to 0.20 deg per level
    (C40, section 4.4).
14. [ ] **Twist joint.** Shaft, bearings, sleeve and stop on the T8/9 axis. Pass (reshaped-block reading, once Joe accepts it):
    skin at least 5 mm, not visible behind the spinous envelope, rib clearance at least 1 mm over +/-30.9 deg (C73); report the
    departure from the bone outline, the canal intrusion and the shaft length in bone (G4 as written fails on them, C73); measure
    the 26.82 mm step (C39).
15. [ ] **Ribs 9 and 10.** Heads released from the lower piece; struts to the rib above; R7 head re-rooted (C38).
16. [ ] **Sheaf.** A 10 mm rod passes block to S1 at every pose with no bend under 80 mm radius (C54); through the twist shaft
    bore 16 mm (C42).
17. [ ] **Collisions.** At full range in every axis and pair: no contact other than intended stops.
18. [ ] **Envelope.** Column with bosses, bushes, plates and tabs inside memo 115's allowance and the body.

## 18. Still open

Each with the check that would close it.

1. **The sharing element.** No stock unit at L2/3..L5/S1 forward-back or L5/S1 side (C5). Closed by: Joe's choice of a rescue lever
   (section 8.4), then a unit design and a rerun of `lead_column.py` with it.
2. **The basis for m1.** On the literature shares the V1 junction stops set a floor of 3.58 deg at forward 60 deg lean and 6.62 deg
   at 75 (C3); V1 junction totals are 45 to 68.3 % under White and Panjabi's compilation, mostly in vitro (C66). Over that table's
   printed limits the floor at 75 deg runs 0.95 to 11.79 deg (C3). Closed by: an in vivo junction forward-back source, then Joe's
   ruling on the basis and the junction ranges.
3. **Preload without the ring.** Closed by: a preload search on the column without the ring (C59, C76).
4. **G2.** 3.815 deg dead band without springs (C7). Closed by: a sharing element, or a ruling that friction-held hysteresis (3.788
   deg) counts (C7).
5. **G4 bosses and canal.** 17.9 mm and -1.17 mm (C45). Closed by: smaller bushes or a different boss rule, then check 7 and 8.
6. **Pads over bosses.** 8 of 9 levels (C52). Closed by: check 10.
7. **Five mouth flares.** (C53). Closed by: longer bushes, rerouting, or a smaller cable radius from a sourced bend rule; check 12.
8. **G1 cup pocket depth.** The +/-0.02 mm band is a guess; G1 fails on it and passes at +/-0.05 (C55). Closed by: Joe accepting
   +/-0.05 mm.
9. **Plate yield.** 240 MPa minimum `unsourced` (C51). Closed by: a 6061-T6 stock certificate.
10. **Cup material.** Ertalyte TX allowable `borrowed`; POM-C stands on its creep route (C49, C62). Closed by: test plan Stage 1
    creep and wear (C68).
11. **Twist bearing ratings.** fetch-summary; 6 % lower fails; G5 as written not shown (C73, C75). Closed by: the maker's PDF.
12. **Wiring twist rate.** 427 against a recalled 180 deg/m (C42). Closed by: the chosen cable's data sheet.
13. **Twist joint words.** G4 as written fails, passes with the block reshaped (a Negotiable crossing); T9/10 alternative crosses
    the Frozen wording as this package reads it; retaining compound and G3; the visible step (C36, C39, C73). Closed by: Joe.
14. **Spring life.** Not shown for any unit (C5). Closed by: a maker fatigue chart, if springs return.
15. **Mesh hashes.** Not recorded (section 3). Closed by: check 1.
16. **Pulley radii, tendon travel, bench tensions, stop gaps, cup tilt** for the new levers. Closed by: the model (sections 4.1, 7,
    10, 14.4).
17. **Inputs not delivered.** Morita 2013, Fujii 2007, Pearcy, Portek and Shepherd 1984 (the forward/back split), Xia 2010 (C71).
