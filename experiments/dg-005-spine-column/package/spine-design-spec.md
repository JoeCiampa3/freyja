# Freyja spine column: design spec for the 3D model

Status: research product of Daedalus run dg-005-spine-column (memo 118), for Joe's review. It revises the design doc "Freyja spine design"
(pinned copy: `experiments/dg-005-spine-column/inputs/spine-design-doc.md`) and is written to be the source for a Hephaestus brief that
builds the 3D spine model. Nothing here is accepted until Joe says so.

How to read it. Section 1 says what changed from the design doc and why. Sections 2 to 11 are the spec. Section 12 lists what the 3D model
must check, section 13 the dry rig, section 14 what is still open. Every number comes from the package's scripts
(`package/scripts/audit.py`, `candidates.py`, `levels.py`; outputs in `package/data/`) and is backed by a numbered claim in
`package/claims.md`, cited as (C12). A value marked `[design]` is a first cut chosen here, with its reason. A value marked `unsourced`
could not be traced to a source in this run.

All values are first cuts from first-order statics, one axis at a time. They are good enough to build the model and the dry rig, and not
good enough to cut metal without the checks in sections 12 and 13.

Words used. A **level** is the joint between two neighbouring vertebrae (T9/10 is the joint between T9 and T10). The **block** is T1 to T9,
one rigid piece. The **junction** is T9/10 to T12/L1. **Forward bend** is flexion, **back bend** is extension. A **tendon** is a cable a
drive pulls. The **spring cable** is the cable a spring keeps tight; it squeezes the column together and no drive touches it. The
**preload** is that squeeze, 1200 N `[design]`. The **governing load** is record 0049's largest forward-bending moment, 142.7 N m.

## 1. What changed from the design doc

| The design doc says | This spec says | Why |
|---|---|---|
| A rubber disc at every level, held by the cables' squeeze, sets how the bend is shared | A **hardened steel crown rolling on a flat steel plate** at every level sets it. The rubber disc becomes an option that is kept on file (section 3.4) | A disc soft enough to tilt squashes under the tendon force: the trunk nods 7.3 deg, against 2.0 to 2.4 deg with crowns (C1, C16). A disc hard enough to hold its shape needs 2.6 kN or more of constant squeeze to stay closed (C1, C29). A crown has no rubber in the load path, and its stiffness is squeeze times crown radius, set by geometry (C11, C12) |
| The discs decide the shape of the bend | The **stops and the tendon lever layout** decide the shape whenever the column carries load. The joints decide it only when it is lightly loaded | One tendon puts tension times lever on every level, but the load differs from level to level and from pose to pose. The mismatch is tens of N m; the joints can resist about 10 N m. Levels run onto their stops in sequence, with discs or crowns alike (C2, C13) |
| Front rims are the flexion stops (a check cable is the other option) | **Straps behind the joint** are the flexion stops (the check cable option) | A front rim sits 7 to 9 mm from the rolled contact: up to 8.6 kN on the rim, and a gap under 0.6 mm at the junction. A strap behind carries at most 1.1 kN and adjusts three times finer (C14) |
| Cables add little twist stiffness | Taut cables are the main twist spring: 108 N m/rad per level at the preload | Tension times radius squared over the free length (C9). The free cable length at each twisting level now sets the twist share (C12) |
| A tendon 50 mm behind the column | Back tendons **32 to 43 mm** behind, tapered | A 50 mm lever sits at the spinous tips at T10 to T12 (C4). A taper toward the top also suits the load better (C13) |
| One cable, about 2.9 kN, nod 2 to 3 deg | **Two 4 mm 7x19 steel cables** per tendon; nod 2.0 to 2.4 deg | One 3 mm cable has a factor of 1.64 on its breaking load (C4, C15, C16) |
| Springs per cable position give directional tuning | **One spring**, one looped spring cable; the direction comes from where the cable sits (1.6 to 7.2 mm behind centre) | A spring in series with a tendon sags 64 deg under load; separate springs at the sides must stroke 14 mm in side bend. A loop over an equalising pulley needs neither (C19, C20) |
| A torque shaft with a universal joint at every disc | A **two-joint shaft across the junction only** (block to T12), first cut; lower levels pass the twist through their facets | A joint is 34 mm long and four level pitches are shorter (C6). Twist lives at the top three levels anyway: the facets below T12 turn sideways and block it (C23). Open question 1 in section 14 |
| Splints seal the column for walking; bottom two or three levels free | **Clip-in gap blocks** seal a level; the **bottom three** levels stay free | Two levels give 6.9 deg of side bend; the gait model asks for 7.8 to 8.9 deg at 1.4 m/s; three give 12.6 deg (C7) |
| Three encoders and an IMU on the block | The same, plus **one IMU on L1** (recommended, open question 4) | Six signals cannot place 27 level angles; the block's position shifts 45 mm for every 10 deg of bend moved between the column's ends (C8) |

What did not change: the four zones, the rigid T1 to T9 block, full spine motion in V1 with the walking lock applied by hand, one drive
per axis with hard stops on the vertebrae, spinous processes as extension stops, printed vertebrae in V1, and no choice or placement of
actuators.

## 2. The column at a glance

The moving column runs from the first moving level down to L5/S1. The first moving level is a parameter: T9/10 (baseline in every table
here), T8/9 or T7/8 (section 10).

| | Baseline, first moving level T9/10 |
|---|---|
| Levels | 9: T9/10, T10/11, T11/12, T12/L1, L1/2, L2/3, L3/4, L4/5, L5/S1 |
| Separate vertebrae | 8: T10 to L5 (T9 is the block's bottom, S1 is the pelvis end) |
| Length, T9/10 to L5/S1 along the column | 265 mm |
| Forward bend | 57.1 deg (junction 9.0, lumbar 48.1) |
| Back bend | 20.4 deg |
| Side bend, each way | 31.4 deg |
| Twist, each way | 6.6 deg driven (T9/10 to T11/12) plus 5.5 deg of clearance below |
| Parts | 175 of 29 kinds; about 0.85 kg (C25) |

Note on range. Record 0049's governing pose bends the model's spine 90 deg forward. The real column gives 57.1 deg; the other 33 deg has to
come from the hips (C28). The loads are used as written.

Per-level motion (deg). Source: the design doc's per-level table (Morita 2013, Fujimori 2014, Fujimori 2012, Widmer 2019). The split of
each level's bend into forward and back is `unsourced` in the lumbar levels (Pearcy's 1984 ratios as usually quoted) and a `[design]` 60/40
at the junction.

| Level | Forward | Back | Side, each way | Twist, each way | Twist is limited by |
|---|---|---|---|---|---|
| T9/10 | 2.0 | 1.3 | 1.6 | 2.7 | facets, range set by the gap |
| T10/11 | 2.2 | 1.4 | 1.8 | 2.6 | facets, range set by the gap |
| T11/12 | 2.3 | 1.5 | 2.3 | 1.3 | facets, range set by the gap |
| T12/L1 | 2.5 | 1.7 | 2.2 | 0.5 | facets, clearance only |
| L1/2 | 6.1 | 3.8 | 5.2 | 1.0 | facets, clearance only |
| L2/3 | 8.8 | 2.7 | 5.7 | 1.0 | facets, clearance only |
| L3/4 | 11.3 | 0.9 | 5.7 | 1.0 | facets, clearance only |
| L4/5 | 12.7 | 2.0 | 4.3 | 1.0 | facets, clearance only |
| L5/S1 | 9.2 | 5.1 | 2.6 | 1.0 | facets, clearance only |

## 3. Geometry and the joint at each level

### 3.1 Where the shapes come from, and a warning

Level shapes were measured from the fitted skeleton meshes (`levels.py`, `data/levels.json`, figure `figures/levels.png`). **The mesh
copies used are stale below L1**: their L2 to L5 bodies sit 3.0, 7.6, 13.9 and 19.1 mm behind the committed
`data/skeleton/spine_column.json` (C27). Sizes of each level (depth, width, disc space) are sound. Lumbar positions measured between
neighbouring bones (spinous gaps, facet positions, canal centres at L2 and below) are first cuts. **The Hephaestus brief's first step is to
regenerate the meshes from the committed fit and rerun `levels.py`.** Level heights here already come from `spine_column.json`.

Frame at each level: origin at the disc centre; forward (anterior) positive, right positive. Sizes in mm.

| Level | Height above the floor | Disc depth | Disc width | Disc space | Pitch to the next level | Front rim, ahead of centre | Canal centre, behind | Canal, largest circle | Lamina back face, behind | Spinous tip, behind | Facets, behind | Facets, from the mid-line |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T7/8 | 1286.6 | 30.1 | 32.3 | 6.5 | 25.4 | 14.8 | 19.6 | 14.6 | 31.6 | 45.7 | 25.2 | 12.7 |
| T8/9 | 1261.6 | 29.1 | 32.1 | 6.2 | 27.0 | 15.2 | 20.1 | 13.7 | 33.7 | 47.9 | 25.1 | 12.2 |
| T9/10 | 1236.1 | 29.5 | 30.7 | 5.9 | 27.6 | 15.2 | 20.3 | 13.8 | 34.0 | 51.6 | 25.8 | 13.2 |
| T10/11 | 1209.5 | 29.3 | 31.4 | 6.5 | 29.1 | 14.7 | 19.8 | 13.6 | 34.3 | 49.9 | 25.9 | 10.2 |
| T11/12 | 1181.5 | 31.0 | 31.7 | 7.0 | 30.9 | 15.4 | 18.6 | 14.0 | 34.8 | 49.4 | 26.3 | 10.7 |
| T12/L1 | 1150.0 | 30.0 | 33.3 | 7.4 | 34.3 | 15.2 | 17.3 | 12.7 | 30.0 | 51.9 | 28.4 | 9.2 |
| L1/2 | 1116.9 | 30.7 | 31.3 | 6.4 | 33.3 | 15.1 | 19.1 | 14.5 | 36.8 | 75.0 | 26.1 | 8.1 |
| L2/3 | 1084.1 | 32.2 | 36.1 | 6.0 | 36.1 | 16.1 | 20.8 | 14.8 | 36.0 | 74.9 | 34.2 | 11.7 |
| L3/4 | 1049.2 | 35.0 | 41.0 | 6.3 | 35.8 | 15.7 | 23.1 | 16.6 | 39.1 | 70.4 | 34.3 | 16.7 |
| L4/5 | 1013.5 | 37.2 | 50.7 | 8.5 | 38.2 | 17.5 | not measured | not measured | not measured | 63.4 | 32.1 | 21.9 |
| L5/S1 | 978.2 | 39.5 | 54.7 | 11.5 | (pelvis) | 16.0 | not measured | not measured | not measured | 55.4 | 30.0 | 22.4 |

Start each vertebra from its fitted mesh for the outer surface and cut the features below into it (the design doc's plan). No mesh is a
closed solid, so volumes and masses here are approximate.

### 3.2 The crown and plate

Each level has two hardened steel inserts on the column's centre line:

- a **crown** set into the underside of the upper vertebra: a convex cap, 18 mm across `[design]`, with a 24 mm flange `[design]` that
  spreads its load into the print;
- a **plate** set into the top of the lower vertebra: flat, the same size.

The crown's highest point (its apex) touches the plate at the disc centre when the robot stands upright. When the level bends, the crown
rolls on the plate. Because the cables squeeze the two together, rolling is resisted by a moment of squeeze x (crown radius - 3 mm) x
angle (C11; the 3 mm is a quarter of the 12 mm free cable length). Nothing slides and nothing is rubber, so the stiffness does not drift
with temperature or age, and it rises with load because the tendon adds to the squeeze.

The crown is not a sphere. It has three radii, so that every level reaches its own range at the same tendon pull (C12):

- ahead of the apex (met in forward bend): R = 0.209 x back tendon lever / forward range;
- behind the apex (back bend): R = 0.209 x front tendon lever / back range;
- to each side: R = 0.210 x side tendon lever / side range.

The factors 0.209 and 0.210 are the largest that keep the contact on the 18 mm insert with 2 mm to spare `[design]`.

| Level | Crown radius ahead of the apex | behind the apex | to the side | Contact rolls forward | back | to a side | Crown height change over the forward roll |
|---|---|---|---|---|---|---|---|
| T9/10 | 194 | 193 | 160 | 6.7 | 4.4 | 4.5 | 0.116 |
| T10/11 | 179 | 172 | 145 | 6.8 | 4.3 | 4.6 | 0.127 |
| T11/12 | 172 | 169 | 114 | 6.9 | 4.5 | 4.6 | 0.137 |
| T12/L1 | 133 | 151 | 124 | 5.9 | 4.4 | 4.8 | 0.129 |
| L1/2 | 69 | 66 | 50 | 7.3 | 4.4 | 4.5 | 0.387 |
| L2/3 | 46 | 100 | 51 | 7.1 | 4.6 | 5.0 | 0.549 |
| L3/4 | 40 | 277 | 56 | 7.8 | 4.5 | 5.6 | 0.763 |
| L4/5 | 37 | 144 | 88 | 8.3 | 4.9 | 6.6 | 0.922 |
| L5/S1 | 57 | 52 | 154 | 9.1 | 4.6 | 7.0 | 0.729 |

What these mean for making them:

- **Material.** Contact pressure is 464 to 1119 MPa at the preload and up to 1752 MPa at the peak squeeze of 4.6 kN (C17). That needs a
  yield strength of about 1100 MPa, so the inserts are through-hardened steel (hardened bearing steel's static limit is 4200 MPa, a factor
  of 2.4). Printed plastic, aluminium and unhardened steel will dent.
- **Tolerance.** A junction crown is nearly flat: its whole shape is 0.12 to 0.14 mm of height over the forward roll. A 0.02 mm error is
  about a sixth of its stiffness. Junction crowns must be ground or lapped and measured, or the junction's share will not be what the table
  says. Lumbar crowns (0.4 to 0.9 mm) are five times less sensitive.
- **Stiffness for comparison.** The lumbar levels come out at 0.72 to 1.37 N m per degree at the preload. A human lumbar level is 0.88 to
  1.9 N m per degree (`sources/anatomy-prior-art.md` topic 3).

| Level | Bend stiffness at the preload, N m/deg | at the governing load | Moment that rolls it to its forward limit at the preload, N m | Contact pressure at the preload, MPa | at the peak squeeze |
|---|---|---|---|---|---|
| T9/10 | 4.00 | 14.32 | 8.0 | 464 | 727 |
| T10/11 | 3.69 | 13.23 | 8.1 | 498 | 780 |
| T11/12 | 3.55 | 12.72 | 8.2 | 543 | 851 |
| T12/L1 | 2.73 | 9.77 | 7.0 | 572 | 896 |
| L1/2 | 1.37 | 4.92 | 8.7 | 976 | 1529 |
| L2/3 | 0.90 | 3.23 | 8.5 | 1097 | 1719 |
| L3/4 | 0.76 | 2.74 | 9.3 | 1119 | 1752 |
| L4/5 | 0.72 | 2.57 | 9.9 | 982 | 1538 |
| L5/S1 | 1.12 | 4.02 | 10.9 | 729 | 1142 |

### 3.3 What keeps the crown from sliding: the facets

A rolling contact carries no sideways force except by friction. The weight above with a payload is 307 N; with only the preload on, holding
that by friction needs a coefficient of 0.26, more than greased steel on steel gives (0.16) (C18). So each level needs a keeper. The first
cut uses the facets, as the body does: each vertebra's two lower facets bear on the upper facets of the one below through low-friction pads
(8 mm x 10 mm `[design]`), always in light contact, and so carry forward and sideways shear. At the three twisting levels the facet faces
are set across the column (as thoracic facets are) so they carry forward shear and let the level twist; from T12/L1 down they face sideways
(as lumbar facets do) and block twist. Whether this holds the crown on its apex over many cycles is a dry-rig question (section 13).

Around each crown and plate goes a **dust skirt**: a soft closed-cell ring that fills the disc space, keeps grit off the contact and
cushions nothing. It carries no load and has no stiffness requirement.

### 3.4 The rubber-disc alternative, kept on file

If Joe keeps the disc as the lead, or the dry rig shows the crowns are not worth their trouble, this is the disc set that passes the
ticket's tests: closed at the governing load, inside the sourced strain limit for cast polyurethane (Gallagher's design guide), and matched
for share within 25 % (C29). Disc neutral at mid-range; plan shape is the level's own footprint scaled as shown.

| Level | Hardness | Footprint | Thickness | Pocket each side | Moment at full range, N m | Edge strain at the governing load | Squeeze to stay closed at every angle, N | Squash under the governing tendon, mm |
|---|---|---|---|---|---|---|---|---|
| T9/10 | 90A | full | 5.9 | 0 | 9.18 | 0.14 | 2720 | 0.29 |
| T10/11 | 95A | full | 6.5 | 0 | 9.06 | 0.16 | 2724 | 0.44 |
| T11/12 | 95A | full | 7.0 | 0 | 9.59 | 0.16 | 2821 | 0.46 |
| T12/L1 | 95A | full | 7.4 | 0 | 9.66 | 0.16 | 2928 | 0.47 |
| L1/2 | 95A | full | 16.4 | 5 | 13.82 | 0.15 | 3865 | 0.84 |
| L2/3 | 95A | 0.8 | 12.0 | 3 | 10.67 | 0.19 | 3757 | 0.77 |
| L3/4 | 95A | 0.8 | 16.3 | 5 | 12.02 | 0.18 | 3710 | 1.06 |
| L4/5 | 80A | 0.8 | 14.5 | 3 | 12.15 | 0.25 | 3493 | 1.28 |
| L5/S1 | 90A | 0.8 | 17.5 | 3 | 13.37 | 0.20 | 3797 | 1.19 |

Source: `data/candidates.json`, `K1.share_matched_set`. Strain limits at slow cycling (0.16 Hz, Gallagher): 35 % for 80A, 20 % for 95A; the 90A figure was not read and 95A's 20 % is used for it. Its costs: the discs squash 6.8 mm
under the governing tendon force, a nod of 7.8 deg at a 50 mm lever; staying closed in unloaded bends takes a preload of 2.6 kN or more,
which is about 6 MPa on the print all the time, too much for PETG and acceptable for PA12-CF (C1); twist passes only by friction, 5.6 N m
against 16.9 (C9). Soft 60A discs fail the strain limit at every level (46 to 66 % against 35 %). The claim that rubber loaded only in
compression has a long fatigue life could not be sourced (C3). Printed TPU was not carried: its compression set is 38 % at room temperature
(`sources/materials-hardware.md`).

## 4. Cables

### 4.1 Pattern

Seven cables in eight tubes through every vertebra (C19):

| Cable | Count | Where in each vertebra | Job |
|---|---|---|---|
| Back tendons | 2 | behind the lamina, 9 mm either side of the mid-line `[design]`, at the lever in the table below | bend forward under control; hold the trunk against gravity |
| Front tendons | 2 | in a boss 6 mm ahead of the front rim `[design]`, 9 mm either side of the mid-line | bend back; hold a backward lean |
| Side tendons | 2 | one each side, in a boss 6 mm outside the disc edge `[design]`, level with the centre | side bend |
| Spring cable | 1, looped: up one side, down the other | in the same side bosses, 1.6 to 7.2 mm behind the centre | the preload; no drive touches it |

Joe's three examples, scored: "4" has one back cable with a factor of 2.7 on its breaking load at 4 mm; "2 on each side" cannot bend the
column forward at all (its cables sit within 14.7 mm of the centre, 9.2 kN for the governing bend); "6" is strong enough but makes the
preload by having the drives pull against each other, 600 N each, all the time. The pattern above is "6" plus the spring loop.

| Level | Back tendon lever | Room for it (lamina to 12 mm short of the tip) | Front tendon lever | Side tendon lever | Spring cable behind centre | Free cable at the level | Largest kink at a tube mouth, deg | Flare length | Flare depth |
|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 32.0 | 32.0 to 39.6 | 21.2 | 21.4 | 1.6 | 12.0 | 7.5 | 8.3 | 0.69 |
| T10/11 | 32.3 | 32.3 to 37.9 | 20.7 | 21.7 | 2.1 | 11.6 | 7.6 | 8.3 | 0.70 |
| T11/12 | 32.8 | 32.8 to 37.4 | 21.4 | 21.9 | 2.7 | 6.0 | 7.4 | 8.2 | 0.67 |
| T12/L1 | 28.0 | 28.0 to 39.9 | 21.2 | 22.6 | 3.4 | 12.0 | 1.8 | 3.3 | 0.11 |
| L1/2 | 34.8 | 34.8 to 63.0 | 21.1 | 21.6 | 4.1 | 12.0 | 4.3 | 5.5 | 0.30 |
| L2/3 | 34.0 | 34.0 to 62.9 | 22.1 | 24.1 | 4.8 | 12.0 | 5.3 | 6.4 | 0.41 |
| L3/4 | 37.1 | 37.1 to 58.4 | 21.7 | 26.5 | 5.6 | 12.0 | 6.5 | 7.4 | 0.54 |
| L4/5 | 39.6 | 36.0 to 51.4 | 23.5 | 31.4 | 6.4 | 12.0 | 7.2 | 8.0 | 0.65 |
| L5/S1 | 43.4 | 36.0 to 43.4 | 22.0 | 33.4 | 7.2 | 12.0 | 5.9 | 6.9 | 0.47 |

Reasons. The back lever tapers toward the top because the load does (57.7 N m at T9/10 against 142.9 N m at L5/S1 in the governing
bend); behind the lamina it can only taper from 43 mm to 32 mm, and the load would like 17 mm at the top. Running the top tubes through the
pedicles would reach that, at the price of a worse shape when holding a payload upright (section 7). The 28.0 mm at T12/L1 is that level's
measured room, not a choice: treat the back lever as a smooth 32 to 43 mm taper when modelling. The free cable length is shorter at T11/12
so that the three twisting levels reach their different twist limits at the same torque, about 2.2 N m.

### 4.2 Forces and cable

| Tendon | Force used for sizing, N | Cable | Factor on breaking load |
|---|---|---|---|
| Back (pair) | 3100 (the solved holds peak at 1949) | 2 x 4 mm 7x19 steel | 5.4 |
| Front (pair) | 3411 | 2 x 4 mm 7x19 steel | 4.9 |
| Each side | 2011 | 1 x 4 mm 7x19 steel | 4.1 |
| Spring cable | 600 in each run | 3 mm 7x19 steel | 7.8 (C20) |

The largest squeeze on the column is 4.6 kN. A full forward bend with no load needs 318 N in the back tendons (C15). The 4 mm breaking
load (8.34 kN) is scaled from a sourced 3 mm row; confirm it from a 4 mm data sheet before buying.

Cable type. Steel 7x19: minimum bend diameter 25 times the cable (50 mm radius at 4 mm), sourced. Steel 7x7 is stiffer and needs 40
times. Vectran 12-strand is stronger for its size (12.5 kN at 3 mm) and its makers describe it as low-creep, but the stiffness figure used
here is `unsourced` and no bend-fatigue numbers were found for any small cable. First cut: steel 7x19 everywhere; revisit after the dry rig.

### 4.3 Tube mouths

Each tube ends in a trumpet cut at the cable's minimum radius (50 mm for 4 mm cable), long enough for the level's largest kink plus 2 deg
`[design]`: at most 8.3 mm long and 0.70 mm deep (table above; C22). Line the tubes (PTFE or similar): at a friction coefficient of 0.1
`[design]` a tendon loses 17 % of its tension between the drive and the block at full bend with full twist; bare steel on steel would lose
more than half (C2). The design doc's kink figures hold (8.0 deg at 30 mm from the centre, 13.3 deg at 50 mm) (C5).

### 4.4 How the cables end

- **At the block:** all six tendons end in the block's bottom face (swaged ends in pockets). Both ends of the spring loop end there too.
- **At the pelvis end:** the six tendons pass through the sacral plate and on to the drives, wherever those sit (not decided here). The
  spring loop turns around an equalising pulley carried by the preload spring and its screw, mounted under the sacral plate.

## 5. Preload and spring

| | Value | Reason |
|---|---|---|
| Preload | 1200 N `[design]`, 600 N in each run of the loop | Enough rolling stiffness to hold the shape when lightly loaded (7 to 11 N m to roll a level to its limit). Half or double changes the loaded shape error only from 5.7 to 4.1 deg (C13), so it is not critical |
| Spring | one, on the equalising pulley; at most 40 N/mm, 30 mm deflection at the preload | A full forward bend lengthens both runs 9.1 mm; 40 N/mm keeps the rise to 30 % `[design]`. 13 N/mm would keep it to 10 % but needs 91 mm of deflection |
| Screw travel | 45 mm for half to double the preload | the tuning range |
| Why a loop | Side bend moves 13.9 mm of cable from one side to the other through the pulley, and the spring does not move | Two separate springs would each have to stroke 13.9 mm and would fight the side bend |
| Back bias | The spring cable sits 1.6 mm (T9/10) to 7.2 mm (L5/S1) behind the crown's apex | So the preload alone carries the standing moment at each level (1.9 to 8.6 N m) and the tendons are slack when standing |
| Column compression | 1200 N standing; 4300 N in the governing bend; 4611 N peak | Under an insert's 24 mm flange: 2.7 MPa all the time, 10.2 MPa at the peak (C24) |
| Stretch and squash | Under the governing tension the trunk nods 2.0 deg (PA12-CF) or 2.4 deg (PETG). The margin to 3 deg is thin in PETG: 2.83 deg with the back tendons at the pedicle limit, 2.63 deg with the first joint at T8/9, 2.90 deg at T7/8 | 0.79 mm cable stretch, 0.32 or 0.53 mm print squash, 0.11 mm at the contacts (C16, C26; `data/candidates.json` `K2b_sensitivity`) |

Print material. PETG's strength across its layers is 13.4 MPa, so the 10.2 MPa peak leaves a factor of 1.3, and the 2.7 MPa standing load
is near the 3.4 MPa that a 25 % sustained-load rule allows (`unsourced` rule; no creep data found). PA12-CF has 52.2 MPa. First cut: PETG
is good enough for the 3D model's fit checks and a hand-cranked rig at the preload; anything that sees the governing load should be PA12-CF
or better.

## 6. Stops

Stops matter more than the design doc assumed: under load they are what sets the column's shape (section 7), so they carry real force
every day.

| Motion | Stop | Why this feature |
|---|---|---|
| Forward bend | A **strap** between the spinous processes of the two vertebrae (a short loop of low-stretch cord with an adjuster), slack when upright and tight at the level's forward limit | It works at a 38 to 56 mm lever from the rolled contact. A front rim works at 7 to 9 mm |
| Back bend | **Spinous process against spinous process**, through a hard pad on an adjusting screw | Frozen decision; lever 27 to 44 mm |
| Side bend | A **strap each side** between the transverse processes | Same reason as forward bend; a side rim gap would be 0.4 to 1.8 mm |
| Twist | **Facet faces**, with a set gap at the three twisting levels and a running fit below | As in the body |

Gaps to set (mm), and how fine the adjustment must be:

| Level | Forward strap slack | Back-bend gap at the spinous pad | Spinous gap in the fit today | Fill (+) or trim (-) needed | Side strap slack | Twist gap at the facet | Degrees per 0.1 mm at a strap | at a front rim, for comparison |
|---|---|---|---|---|---|---|---|---|
| T9/10 | 1.56 | 0.91 | 10.0 | +9.1 | 0.87 | 1.36 | 0.13 | 0.48 |
| T10/11 | 1.38 | 0.78 | 9.1 | +8.3 | 0.76 | 1.26 | 0.16 | 0.51 |
| T11/12 | 1.43 | 0.80 | 12.1 | +11.3 | 0.81 | 0.64 | 0.16 | 0.48 |
| T12/L1 | 1.52 | 0.86 | 13.8 | +12.9 | 0.75 | 0.26 | 0.17 | 0.47 |
| L1/2 | 5.48 | 3.04 | -2.6 (overlap) | -5.6 | 2.57 | 0.48 | 0.11 | 0.50 |
| L2/3 | 6.32 | 1.63 | 5.2 | +3.6 | 3.22 | 0.63 | 0.14 | 0.46 |
| L3/4 | 9.57 | 0.70 | 4.5 | +3.8 | 3.65 | 0.67 | 0.12 | 0.48 |
| L4/5 | 10.53 | 1.39 | 4.7 | +3.3 | 3.26 | 0.68 | 0.12 | 0.43 |
| L5/S1 | 8.19 | 3.94 | 3.3 | -0.6 | 2.48 | 0.65 | 0.11 | 0.50 |

Loads the stops must carry (worst of record 0049's single-axis cases, with the drive holding all it can):

| Level | Forward stop moment, N m | Strap force, N | (front rim instead, N) | Back stop moment, N m | Force on the spinous pad, N |
|---|---|---|---|---|---|
| T9/10 | 0.0 | 0 | 0 | 8.2 | 219 |
| T10/11 | 7.4 | 186 | 932 | 6.1 | 212 |
| T11/12 | 14.9 | 379 | 1746 | 11.3 | 403 |
| T12/L1 | 32.8 | 876 | 3512 | 18.1 | 666 |
| L1/2 | 31.2 | 565 | 3991 | 25.3 | 582 |
| L2/3 | 42.8 | 961 | 4764 | 31.1 | 949 |
| L3/4 | 48.1 | 915 | 6061 | 38.6 | 959 |
| L4/5 | 55.1 | 1070 | 5981 | 44.9 | 1173 |
| L5/S1 | 59.5 | 1070 | 8601 | 54.7 | 1306 |

Side-bend stops carry up to 42.6 N m (C14). Design every strap and its anchors for 1.5 kN `[design]`, and check each spinous process as a
beam under 1.3 kN at its pad in the model's later stress work.

Pads. A hard cast polyurethane pad (95A, static strain limit 10 %, sourced) 2 mm thick on each spinous screw and each facet face; nothing
softer, because a soft pad makes the stop angle depend on load.

How the fitted shapes must change (C30):

- **Spinous processes.** The fitted gaps are 3.3 to 13.8 mm and the stops need 0.7 to 3.9 mm. Fill 8.3 to 12.9 mm between the processes
  at the four junction levels (a screw boss on the lower edge of the upper process is enough), 3.3 to 3.8 mm at L2/3 to L4/5; trim 5.6 mm
  at L1/2 and 0.6 mm at L5/S1. The fill is between the processes, not on their tips. At the junction it sits 8 to 19 mm ahead of the line joining
  the two tips, so its back face is 17 to 31 mm under the skin where the tips are 7 to 13 mm under it (memo 115): it shortens the groove
  between two tips and should not show, but that is a geometric estimate and the model must confirm it (check 4). Lumbar values are from
  the stale meshes: recompute after regenerating.
  | Level | Fill (+) or trim (-), mm | Stop sits ahead of the tip line by, mm | Tips under the skin (upper, lower), mm | Skin over the stop, mm |
  |---|---|---|---|---|
  | T9/10 | +9.1 | 8.2 | 10.3, 7.4 | 17.1 |
  | T10/11 | +8.3 | 17.9 | 7.4, 10.7 | 26.9 |
  | T11/12 | +11.3 | 16.9 | 10.7, 10.9 | 27.7 |
  | T12/L1 | +12.9 | 18.9 | 10.9, 12.9 | 30.8 |
  | L1/2 | -5.6 | 10.7 | 12.9, 5.6 | 20.0 |
  | L2/3 | +3.6 | 21.2 | 5.6, 5.2 | 26.6 |
  | L3/4 | +3.8 | 8.4 | 5.2, 10.8 | 16.4 |
  | L4/5 | +3.3 | 1.5 | 10.8, 15.4 | 14.6 |
  | L5/S1 | -0.6 | -7.3 | 15.4 | 8.1 |

- **Bosses.** Tendon tubes sit in bosses up to 6 mm outside the bone ahead of and beside each body, inside memo 115's 10 mm allowance.
- **Facets.** Faces reshaped to flat pads as described in 3.3. If the print is PETG, move the lumbar facets out to 20 mm from the
  mid-line: where the fit puts them (8 to 22 mm) the governing twist puts up to 1050 N and 13.1 MPa on a pad, at PETG's limit; at 20 mm it
  is 422 N and 5.3 MPa (C23).
- **Strap anchors.** A cross-hole or hook near each spinous root and transverse tip.

## 7. How the column behaves under load (what the model and the rig should expect)

The drive sets a tendon length, so it sets the sum of the level angles. How that sum is shared depends on the load. Unloaded, every level
takes its share by the crown rule. Loaded, it does not (C13):

- **Leaning forward** with the arms hanging, the lumbar levels lead and the junction lags. At half range the lumbar levels are at 32.1 deg
  where an even share would be 24.0, and the junction is at -3.6 deg (on its back-bend stops) where an even share would be +4.5. The worst
  single level is L4/5, 4.7 deg ahead. The junction catches up only in the last sixth of the range. People bend in the same order, lumbar
  first, so this may look right; the 3D model should show it.
- **Holding a payload out in front while upright**, the column stays within 3.2 deg of straight at every level, with the junction 2.5 deg
  forward and the lumbar levels 2.5 deg back.
- **At full forward bend** every level is on its forward stop, and the stops carry up to 59.5 N m.

| Back tendon layout | Worst level error, deg | In which hold | Worst junction error, deg | Mid-range holds with a level on a stop |
|---|---|---|---|---|
| Uniform 50 mm (the doc) | 6.4 | lean 45, arms hanging | -10.3 | 15 of 18 |
| Uniform, just behind the lamina | 6.4 | lean 45, arms hanging | -9.9 | 14 of 18 |
| **Tapered behind the lamina (this spec)** | 4.7 | lean 45, arms hanging | -8.9 | 13 of 18 |
| Tapered through the pedicles | -5.1 | upright, payload held out | +6.7 | 4 of 18 |

The rubber-disc column gives 6.2 to 6.4 deg on the same test. No passive joint that fits can fix this, because the mismatch between what
one tendon gives each level and what the load asks is tens of N m. It would take a second tendon per direction ending part-way up, which
"one actuator per axis" rules out, or accepting the shape. This spec accepts it and makes the stops strong enough.

## 8. Drive geometry

No drive is chosen or placed here. This section says what a drive has to do at the column's own interface.

| Axis | Tendon travel | Smallest pulley the cable allows | Shaft torque at that size | Shaft stroke |
|---|---|---|---|---|
| Forward and back | back pair 40.7 mm to full forward, 12.1 mm to full back; front pair 18.1 and 8.6 mm | 50 mm radius (front), 112 mm (back) | 349 N m | 20.8 deg forward, 6.2 deg back |
| Side | 27.8 mm end to end on each side tendon | 50 mm radius, both on one pulley | 101 N m | 15.9 deg each way |
| Twist | a shaft, not a cable | | 16.9 N m | 6.6 deg each way |

Larger pulleys trade torque for stroke in proportion (C31). A thinner or synthetic tendon would allow smaller pulleys; that is part of the
cable decision.

**The forward-and-back pair needs a profiled pulley and a take-up** (C21). Because each contact rolls toward the working tendon, the back
and front tendon lengths do not stay in a fixed ratio. A plain stepped pulley (radius ratio 2.25) leaves the idle tendon up to 7 mm out,
which is 12 deg of lost motion when the load reverses. A back pulley whose radius follows the even-motion curve leaves at most 2.0 mm in
the loaded holds; a sprung idler on the front tendons takes that up. That is still up to 5.2 deg of lost motion when the load reverses,
more than the nod, and it is not solved here (open question 12). On fixed pivots the same test gives 2.6 deg, so a disc column has
about half the problem. The side
pair is symmetric and needs neither.

**Twist drive, first cut** (C23). A shaft in the canal from the block to T12, with two universal joints (13 mm across, 34 mm long, 65 N m
static break, a factor of 3.8) and a sliding section (3.6 mm of travel). Each joint bends about 3.2 deg. It twists the block against T12
across the three twisting levels; from T12 down the facets pass the torque to the pelvis. The canal at T9 to T12 must open from 13.6 mm to
about 16 mm for the joints, and the wiring that the canal was reserved for has to share it or go around (open question 5). This choice
touches actuator placement, which is not decided here: see open question 1.

**Column input interface.** Six tendon ends at the sacral plate with the travels and forces above, and one twist shaft end at the block.
Joe's module idea (input shafts on the column, all tension set inside the module) fits these numbers: one shaft for forward-and-back
carrying the profiled pulley pair, one for side bend, one for twist, and the preload spring inside. It stays an option.

## 9. Walking lock and sensing

**Walking lock** (C7). Frozen: no lock mechanism; the column is sealed by hand and the base joint stays active.

- **Free levels:** L3/4, L4/5 and L5/S1. Together they give 12.6 deg of side bend each way and 33.2 deg of forward bend. Two levels give
  6.9 deg of side bend, short of the 7.8 to 8.9 deg (p95) the gait model uses at 1.4 m/s.
- **Sealed levels:** T9/10 to L2/3. Each is sealed by four clip-in gap blocks (front, back, left, right) that fill the stop gaps, held by
  the preload and a retaining clip. The blocks only push, so the drives must stay powered and holding while walking: the sealed part sees
  54.5 N m (p95) and 70.1 N m (max) of forward-bending moment at T12/L1, and at the preload alone a front block can resist only about
  18 N m `[design]` (1200 N at a 15 mm lever). With the drive holding, the back tendon carries it (about 1.6 kN). If walking with the spine
  drives off is ever wanted, replace the back block with a bolted bar along the spinous processes.
- **Twist in walking is a hole.** The gait model turns its base joint to a peak of 12.7 to 13.9 deg from neutral (p95 of strides; the
  median stride peaks at 7.5 to 8.0 deg; `inputs/spine_gait.json`, 1.4 m/s, all three trunk modes). The three free levels have 4.0 to
  7.6 deg each way in the body (C7), are built here with 1.0 deg of facet clearance each, and are not driven in twist. With the junction's
  twist left free and driven in walking the column gives 6.6 deg each way under control, and at most 12.1 deg if all 5.5 deg of undriven
  facet clearance below it is counted: enough for the median stride, and 0.6 to 1.8 deg short of the p95 stride even then. So the
  junction's twist stays free and driven, and the gait's trunk twist is capped at what the column gives. Open question 3.

**Sensing** (C8). Three encoders on the input shafts and an IMU on the block give the block's three angles twice. They do not say where
along the column the bend sits, and that moves the block 45 mm per 10 deg. Recommended: a second IMU on L1. With the block's IMU it splits
every angle into a junction part and a lumbar part, which is the split section 7 says will vary with load.

## 10. The first moving level as a parameter

| First moving level | Levels | Column length, mm | Forward / back / side, deg | Driven twist each way, deg | Parts | Nod, deg | Worst level error under load, deg |
|---|---|---|---|---|---|---|---|
| T9/10 (baseline) | 9 | 265 | 57.1 / 20.4 / 31.4 | 6.6 | 175 | 2.0 to 2.4 | 4.7 |
| T8/9 | 10 | 292 | 58.7 / 21.5 / 32.7 | 9.1 | 194 | 2.2 to 2.6 | 5.2 |
| T7/8 | 11 | 318 | 59.8 / 22.3 / 34.4 | 11.4 | 213 | 2.5 to 2.9 | 5.5 |

Tendon forces do not change. Going higher buys twist (6.6 to 11.4 deg each way) and almost nothing else, and costs 19 parts and 27 mm of
column per level, a longer twist shaft (88, 115, 140 mm), and a junction that lags further in a lean (C26). Nothing here forces the choice.

**Block bottom face.** To keep the choice open, the block's bottom face is a standard vertebra underside: a crown seat on the centre line,
eight tube positions (six tendon anchors, two spring-loop anchors), two lower facet pads, the upper anchor of the forward strap and of the
two side straps, the spinous stop screw, and the twist shaft's upper end in the canal. Moving the first level means reprinting the block
with that face at another height and adding or removing vertebrae.

**Pelvis end.** The sacral plate is the same interface turned over: a plate seat, eight tube positions (six pass-throughs with trumpets,
two for the spring loop), two upper facet pads, strap anchors. In the committed fit the S1 endplate centre is at (-7.5, 974.8, -3.9) mm and
tilts 25.7 deg; the preload spring, its screw and the equalising pulley hang under it.

**Canal.** 12.7 to 16.6 mm across where measured. From T12 down it is free for wiring. From the block to T12 the twist shaft is in it.

## 11. Parts list (baseline)

| Part | Count | Kinds |
|---|---|---|
| Printed vertebrae, T10 to L5 | 8 | 8 |
| Crowns | 9 | 9 (each level's own three radii) |
| Plates | 9 | 1 |
| Tendons (back 2, front 2, side 2) | 6 | 1 cable type |
| Spring cable, spring, screw, equalising pulley | 1 set | 1 |
| Tube liners | 64 | 2 |
| Forward straps | 9 | 1 |
| Side straps | 18 | 1 |
| Spinous stop screws with pads | 9 | 1 |
| Facet pads | 36 | 1 |
| Twist shaft: 2 joints, slider | 1 set | 2 |

The scripts count 175 parts of 29 kinds and about 0.85 kg: 351 g of vertebrae if printed solid, 216 g of inserts, 133 g of cable and a
150 g allowance `[design]` (C25).

## 12. What the 3D model must check

In this order. Each has the number that says pass.

1. **Regenerate the meshes** from the committed fit and rerun `levels.py`. Pass: body centres within 1 mm of `spine_column.json` at every
   level. Then rerun `candidates.py` and take the new tables.
2. **Rolling kinematics.** Model each level as a crown rolling without slip on its plate, with the radii in 3.2. Pass: at every level's
   limit in each direction the contact is at least 2 mm inside the 18 mm insert.
3. **Stops give the range.** With the gaps in section 6, each level stops within 0.3 deg of its range in forward bend, back bend, side
   bend and twist, one axis at a time. Then in pairs (forward with side, side with twist): no other contact happens first.
4. **Collisions.** At full range in every axis and pair: no contact between bodies, laminae, bosses, straps, tubes or the twist shaft
   other than the intended stops. The pinch points to watch: front bosses of neighbours in forward bend at L3/4 to L5/S1 (they close by
   about 4 mm), side bosses in side bend at L2/3 and L3/4, the spinous fill at the junction.
5. **Cable paths.** Each cable's length through all tubes over the full range; the kink at every tube mouth. Pass: kink at most the
   table's value plus 2 deg; trumpet inside the vertebra with at least 1.5 mm of wall; back tendon travel within 2 mm of 40.7 and 12.1 mm,
   front within 2 mm of 18.1 and 8.6 mm, side within 2 mm of 27.8 mm.
6. **Back tendon room.** Tubes at the tabled lever pass behind the lamina and at least 12 mm short of the spinous tip at every level, and
   clear the strap and the stop screw.
7. **Facet pads.** Light contact through the whole range at every level (no gap over 0.3 mm, no interference).
8. **Twist shaft.** Fits the opened canal from the block to T12 at every pose; joint angles at most 5 deg; slide at most 5 mm.
9. **Envelope.** The column with bosses, straps and spring sits inside memo 115's column allowance and the body envelope.
10. **Shape under load, by eye.** Pose the column at the level angles in `data/candidates.json` (`K2b.shape_rows`) for lean 45 and for
    full bend, beside an even-share pose. This is the check on whether the lumbar-first bend looks right.
11. **Rigid block.** As the design doc asks: whether the rigid T1 to T9 block is readily noticeable. Not analysed here.

## 13. The dry rig

Two steps. The first is cheap and answers the question this spec leans on most.

**Rig A: one level, L4/5** (the largest range and nearly the highest contact pressure). Two printed vertebrae, one hardened crown and
plate, the eight cables, the spring loop on its screw, a forward strap, facet pads. Load by hand with a lever arm and a luggage scale;
measure angle with a phone inclinometer or dial gauge.

| Measure | Expect | Pass | Fail means |
|---|---|---|---|
| Bend stiffness at 1200 N | 0.72 N m/deg | within 20 % | the rolling model or the crown grind is off |
| Stiffness at 600 N and 2400 N | half and double | within 20 % of proportional | something other than rolling is carrying moment (pads, tubes) |
| Friction loop over a full cycle | small | under 1 N m (10 % of the 9.9 N m full-roll moment) | pads or tubes drag; share will not follow the crowns |
| Return to neutral after 100 full cycles with 300 N across the joint | no creep | within 0.3 deg and 0.2 mm | facets are not holding the crown; a positive keeper is needed |
| Strap engages | 12.7 deg | within 0.5 deg, holds 1.5 kN without slipping | adjuster or anchor needs work |
| Marks on crown and plate after 4.6 kN | none | no visible dent | steel too soft |
| Swap in the rubber disc from 3.4 | squash 1.28 mm under 2.9 kN | measure it | compares the two concepts on one rig |

**Rig B: the whole column, T9 to sacrum**, hand-cranked on three shafts, on a bench with the block free.

| Measure | Expect | Pass |
|---|---|---|
| Back tendon force for a full unloaded forward bend | 318 N | under 480 N |
| Every level's angle at half and full unloaded bend | its share | within 25 % of its share |
| Level angles with weights that copy lean 45 (arms hanging) | section 7: L4/5 4.7 deg ahead, junction at -3.6 deg | within 1.5 deg of the predicted angles |
| Nod under 3.1 kN in the back tendons | 2.0 to 2.4 deg | under 3 deg |
| Tension at the block against tension at the crank, full bend with full twist | 17 % lost | under 25 % |
| Preload rise over a full forward bend | 30 % | under 35 % |
| Torque to reach each twist stop | 2.2 N m at each of the three levels | within 30 %, all three within 20 % of each other |
| Front tendon length against back tendon length over the range | the profiled-pulley curve | within 2 mm |
| Sealed for walking, 70 N m applied at T12/L1 with the back tendon held | no visible motion above L3 | under 0.5 deg |

## 14. Still open

Each with a recommended answer and what would settle it.

1. **Where the twist comes from, and what it is braced against.** Recommended: drive the junction only (block against T12), 6.6 deg each
   way, and treat the lower levels' 5.5 deg as clearance. This needs the twist input at the block or at T12, which is an actuator
   placement question for Harmonia. The alternative, a shaft the whole length braced at the pelvis, drives 12.1 deg but needs joints that
   do not fit the junction's pitches and 20 mm of slide. Settled by: Joe's call on whether a twist input at the block is acceptable to
   Harmonia; the 3D model's check 8.
2. **Crown or disc as the lead.** Recommended: crowns in the model, both on Rig A. Settled by Rig A.
3. **Walking twist.** Recommended: keep the junction's twist free and driven in walking and seal only bend and side bend above L3. That
   gives 6.6 deg each way under control (12.1 deg with all the facet clearance) against a p95 stride peak of 12.7 to 13.9 deg (median 7.5
   to 8.0), so the gait's trunk twist also needs a cap.
   Settled by: rerunning the gait rows with the twist placed at the junction and capped, in the spine-loads work.
4. **A second IMU on L1.** Recommended: yes. Settled by Joe.
5. **Wiring through the junction** now that the shaft is in the canal. Recommended: beside the shaft in a canal widened sideways (about 20 mm, `[design]`).
   Settled by the 3D model.
6. **Back tendon layout.** Recommended: tapered behind the lamina. Through the pedicles is better in a lean and worse when carrying.
   Settled by the model's check 10 and Rig B.
7. **Crown manufacture.** Three radii per crown, hardened, junction crowns held to about 0.02 mm. Recommended: turn and mill soft, harden,
   lap the junction crowns against a gauge; or buy ground blanks. Settled by a quote or a trial on the mill.
8. **Shear keeper.** Recommended: facet pads. Settled by Rig A's creep test.
9. **Cable.** Recommended: 4 mm 7x19 steel now. Open: the 4 mm breaking load (scaled), bend-fatigue life at 25 d, and whether a synthetic
   tendon allows smaller pulleys. Settled by data sheets and a bend-cycle test on the rig.
10. **Print material.** Recommended: PA12-CF for anything loaded past the preload. Open: creep. Settled by a 1000 hour creep coupon at
    3 MPa across the layers.
11. **Unsourced inputs to confirm:** the forward/back split of each lumbar level's range (Pearcy 1984; changes the crown radii behind the
    apex and the spinous gaps); universal joint backlash (0.5 to 1.0 deg assumed) and the catalogue rows; liner friction (0.1 assumed);
    fatigue of rubber in compression (only matters if the disc returns).
12. **Lost motion when the load reverses** (C21). Up to 5.2 deg with a profiled pulley and a 2 mm take-up. Recommended: hold a bias
    tension in the idle pair with the sprung idler (about 200 N `[design]` resists a 4 N m reversal at every level before any motion), and
    measure the rest on Rig B. Settled by Rig B, or by a second drive on this axis if Joe relaxes one actuator per axis.
13. **Not covered here:** combined-axis loads (record 0049's corners add up to 12 %), dynamics, fall loads, the neck, the ribcage, and
    any actuator.
