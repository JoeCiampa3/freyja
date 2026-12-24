# Memo 153: What the hip joint carries, its bearing, and the ball it needs

STATE: base 9a30f545345a | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4886/4974 | dirty no

## Decision summary

- **What this is.** Your three asks for the hip: the torque and speed each axis needs, what the joint's bearings must carry, and how small the ball kept free at the hip can be. It is a script and a table, and no part was placed. Everything is walking at 1.4 m/s plus two rule cases (every motor at its limit, and a stumble). Stairs and standing up are not covered, because the repo holds no torque curve for them.
- **What each axis needs** (walking, before any safety factor; "hard" is the stride only 1 in 20 exceeds, "worst" is the largest of 938):

  | Axis (record 0010's turned axes) | Torque, hard / worst | Top speed | Memo 101, on the model's own axes |
  |---|---|---|---|
  | Forward and back | 71 / 114 N m | 4.8 rad/s | 71 / 139 N m, 5.3 rad/s |
  | Sideways | 90 / 136 N m | 3.8 rad/s | 87 / 123 N m, 2.9 rad/s |
  | Thigh rotation | 24 / 57 N m | 4.3 rad/s | 24 / 57 N m, 4.2 rad/s |

  The December numbers stand. The moved hip centres (records 0047, 0048) changed the peaks by under 0.3 %.
- **What the bearings carry.** The big force on a hip bearing is the pull of the joint's own cable, not her weight: 2.7 kN of rope pull in the worst walking stride against about 0.8 kN passed down the leg. On top of that each axis's bearings resist the twisting of the other two axes: 115 to 154 N m in the worst walking stride, and 510 to 710 N m under today's rule that every motor may push at its limit at the same instant.
- **Bearing.** Needle roller bearings in pairs are the only catalogue type I found that passes today's rules in a small space: two SKF NA 4905 (25 × 42 × 17 mm) on a 25 mm steel pin, per axis. Where the two level axes cross, the pairs stand 68 and 73 mm apart (7075 housings) and each bearing carries up to 14.5 kN against a 34.5 kN rating. Ball bearings are enough for walking alone but need 120 mm or more between them under the rules. Cross-roller rings up to 80 mm across fail.
- **Housing.** The wall round each of those bearings comes to 9 to 10 mm in 6061 or 5 to 6 mm in 7075 under the rules. Walking alone, on the smaller NA 4903, needs 4.0 mm or 2.5 mm.
- **Ball.** It does not shrink under today's rules. The joint's own bearings and housings need a ball of **55 mm (7075) to 60 mm (6061)**, against the 53 mm kept free today and the 45 mm I assumed in December. On walking loads alone it is 39 to 41 mm. In between, a hard torque limit at 2 × the walking peak instead of 4 × would give 42 to 47 mm. **This replaces the 45 to 50 mm (and 34 mm) I posted earlier today**, which was wrong: see my mistakes.
- **The 53 mm was only ever the wheel, and the wheel and the bearings cannot share it.** The forward-back axis's cable wheel (100 mm across) was the reason for the 53 mm ball. The bearings need that same spot, so the wheel has to sit beside them. It is fixed in the pelvis, so it needs a disc (278 cm³), not a second ball. Hanging it 65 mm outside its bearings loads them harder and takes the ball to 58 mm (7075) or 66 mm (6061). So **the room reserved at each hip today is too small**, and memo 148's misses in the pelvis get worse, not better.
- **A finding against the December motors.** An AKE90-8 through the parts list's wheels gives 570 and 714 N m at the two main axes. The ceiling the rules allow before a motor is chosen is 456 and 543 N m (4 × the walking peak). Record 0053 says that flags the structure for redesign. With those motors the ball is 56 to 63 mm.
- **Decisions for you:**
  1. *Which load sizes the hip joint's bearings.* Recommended: keep today's rule and plan on 55 mm for now. Easing it is the one thing that shrinks the ball much, and it is now a lever in `docs/levers.md`. It would need a slip clutch or a breakaway link, because a firmware limit earns no credit. I would have the hips and spine base work price that part before you decide.
  2. *7075 for the hip bearing housings.* Recommended: yes for these few parts. It is worth 6 mm of ball radius. It needs its own cut test.
  3. *What Harmonia keeps free at each hip.* Recommended: a 55 mm ball for the bearings plus a disc beside it for the wheel, instead of the 53 mm ball. Even this leaves out the yokes that carry the bearings.
  4. *Stairs and standing up.* Recommended: one run on your PC to pull hip, knee and ankle torque curves from the Camargo stairs trials. The knee needs the same curve.
  5. *Where this lives.* Memo 153 rides on PR 103, because this thread may push only to its own branch. Merging PR 103 brings memo 101, proposed record 0010 and this memo together.
- **What would change the conclusion.** Loads that turn out to act at right angles, not all one way, take 6 to 9 mm off, so choosing the rope's direction well is worth real room. SKF's own sheet may print lower ratings than the seller's page I read, but no pass depends on it (the crossing bearings are at 0.42 of their rating). A different joint, such as a ball and socket held by cables, would need none of this. This memo has not been through the referee.

![Ball radius by load rule](memo153-assets/hip_ball_by_rule.png)

![The joint core to scale, and the wheel](memo153-assets/hip_joint_section.png)

![Torque and speed through the stride](memo153-assets/hip_demand.png)

## What was built

| File | What |
|---|---|
| `analysis/hip_joint.py` | The calculation. Takes no arguments, writes `data/hip/joint_loads.json`. |
| `data/hip/inputs/joint.yaml`, `data/hip/inputs/bearings.yaml` | Every input with its source, and the 15 catalogue bearings tried. |
| `data/hip/walk_1p4_hip.npz`, `walk_1p4_hip.md` | The 469 strides at 1.4 m/s (17 subjects, both legs, 938 trials) cut from December's export, and where they came from. |
| `analysis/hip_joint_figures.py` | The three figures above. |
| `tests/test_hip_joint.py` | 23 tests: each formula on a hand-built case, the December and later numbers reproduced, the crossing housings never sharing space, two builds byte-identical. |
| `CONVENTIONS.md`, `docs/levers.md` | Rows for the new files (rule 7); three new levers. |

## Findings

### 1. The torque and speed numbers of December stand, and three independent runs now agree

The script rebuilds the hip's moment as a vector from the three hinge torques and angles of every frame, then reads it on any three serial axes. On the model's own hinges it returns memo 101's numbers. On record 0010's axes turned 27° it returns the parts list's (dg-012). On the order the hips and spine base thread uses it returns that thread's claim C16. Those two runs wrote their own code.

| Order | Axis | Torque p95 / max N m | Dataset's own flexion: p95 / max | RMS | Speed p95 / max rad/s | Travel per stride | Peak power W |
|---|---|---|---|---|---|---|---|
| Record 0010, turned 27° | forward-back | 71.3 / 113.9 | 78.1 / 98.5 | 22.3 | 4.29 / 4.82 | 91° | 287 |
| | sideways | 89.5 / 135.7 | 89.3 / 118.2 | 33.5 | 3.03 / 3.84 | 53° | 209 |
| | rotation | 23.5 / 57.0 | same | 5.7 | 2.99 / 4.27 | 36° | 77 |
| Model hinges | flexion | 70.7 / 138.7 | 66.9 / 82.0 | 21.5 | 4.60 / 5.33 | 95° | 414 |
| | side | 87.0 / 122.5 | same | 34.2 | 2.48 / 2.87 | 36° | 147 |
| | rotation | 23.5 / 57.0 | same | 5.7 | 2.91 / 4.24 | 32° | 81 |
| Rotation first (dg-015) | rotation | 33.2 / 67.5 | 32.7 / 61.0 | 8.3 | 2.35 / 3.27 | 34° | 62 |
| | side | 84.6 / 125.5 | 85.1 / 120.3 | 33.6 | 2.15 / 2.77 | 35° | 146 |
| | flexion | 68.4 / 136.0 | 68.3 / 87.5 | 21.4 | 4.54 / 5.02 | 94° | 406 |

- These are walking only. They carry no factor. Record 0009's rows (worst stride × 1.5, and so on) apply on top, as memo 101 did.
- The strides are December's export, made on the model before records 0047 and 0048 moved the hip centres. The current model's gait extract (`sim/benchmarks/gait_extract.json`) gives 138.4, 122.5 and 56.8 N m at the peaks against 138.7, 122.6 and 57.0 here: within 0.3 %. Per-stride arrays on the current model need your PC and were not rebuilt.
- The walking controller's 224 N m landing spike is not used anywhere.

### 2. Each axis's bearings carry the other two axes' twisting, and the cable's pull

In a joint of three axes in a row, an axis is free about its own line and stiff about the other two. So whatever torque the other two motors make passes through its bearings as a moment that tries to tilt them. The cable adds a second load: the motor pulls on the wheel with a force of torque ÷ wheel radius, and the bearings hold the wheel against that pull. That pull plays the part muscles play in a human hip.

| Record 0010's order | Moment on its bearings, walking p95 / max | Rope pull, walking p95 / max | Every motor at the 4 × ceiling: moment, rope pull | With AKE90-8 and the parts list's wheels |
|---|---|---|---|---|
| forward-back (wheel 100.5 mm) | 91 / 137 N m | 1.87 / 2.72 kN | 588 N m, 9.5 kN | 877 N m, 11.8 kN |
| sideways (wheel 126 mm) | 71 / 115 N m | 1.85 / 2.58 kN | 509 N m, 9.0 kN | 764 N m, 11.8 kN |
| rotation (wheel 90 mm) | 94 / 154 N m | 0.78 / 1.52 kN | 708 N m, 5.3 kN | 913 N m, 11.6 kN |

- Force passed down the leg in walking: 1.2 body weights, 765 N. **This is my estimate, not a sourced number**; the export carries no force. It hardly matters: at 2.0 body weights no ball radius moves by more than 0.6 mm.
- Reference: rope pull plus leg force on the forward-back axis is 3.5 kN, 5.5 body weights. Instrumented human hips read 2.4 to 4.8 body weights in walking (EFORT Open Reviews 2017, table 1; read through a summarising fetch). Same order, as it should be if the cable stands in for muscle.
- Along the leg the bearings see thrust, not side load: 765 N on the rotation axis in walking and 3.2 kN in a 5 body weight stumble. On the two level axes I took 0.2 of the leg force as thrust (estimate).
- The torque ceilings are 456, 543 and 228 N m: 4 × the worst walking stride per axis (record 0053). Walking is the only case behind them, because the hip has no drive map yet.

### 3. Needle roller pairs pass today's rules in a small space; ball bearings and cross-roller rings do not

What each bearing of the pair must be rated for, per axis, with two bearings 48 mm apart, the closest an NA 4905 pair can stand. The rotation axis can use that. The two level axes stand wider where they cross (finding 5) and carry about a fifth to a quarter less:

| Load | Per bearing, side load | Rating it is checked against |
|---|---|---|
| Walking, hard stride (life and housing fatigue) | 2.4 to 2.7 kN | dynamic rating 3.0 to 4.9 kN needed for 5e7 strides at 99 % |
| Walking, worst stride | 3.6 to 4.0 kN | static rating at least 2 × that: 8.0 kN |
| Every motor at the ceiling, standing on one leg | 15.5 to 17.5 kN | static rating at least that |
| The same in a 5 body weight stumble | 16.7 to 18.6 kN | static rating at least that |
| The same with the December motors and wheels | 22.1 to 24.9 kN | static rating at least that |

A single bearing per axis would instead need a static moment rating of 115 to 154 N m for walking and 510 to 710 N m under the rules, with the rope pull on top.

"Span" is the closest the pair can stand and pass, on the forward-back axis alone. "Ball" is for both level axes nested so that their housings clear each other, 6061 / 7075.

| Bearing (pair unless said) | Size d × D × B | Static / dynamic rating | Walking only: span, ball | Today's rules: span, ball |
|---|---|---|---|---|
| SKF NA 4903 needle | 17 × 30 × 13 | 16.3 / 11.4 kN | 36 mm, 41 / 39 mm | fails (pin bends) |
| SKF NA 4904 needle | 20 × 37 × 17 | 28.0 / 21.6 kN | 43 mm, 48 / 46 mm | 87 mm, 62 / 60 mm (pin governs) |
| **SKF NA 4905 needle** | 25 × 42 × 17 | 34.5 / 28.0 kN | 48 mm, 51 / 50 mm | **48 mm, 60 / 55 mm** |
| NSK 6205 ball | 25 × 52 × 15 | 7.85 / 15.4 kN | 50 mm, 56 / 55 mm | fails |
| NSK 6907 ball | 35 × 55 × 10 | 7.25 / 11.6 kN | 58 mm, 56 / 54 mm | fails |
| NSK 6007 ball | 35 × 62 × 14 | 10.3 / 17.6 kN | 55 mm, 62 / 61 mm | 150 mm, 94 / 92 mm |
| NSK 6908 ball | 40 × 62 × 12 | 10.0 / 15.0 kN | 58 mm, 61 / 60 mm | fails on the forward-back axis |
| NSK 6906 ball | 30 × 47 × 9 | 5.0 / 7.95 kN | 134 mm, 79 / 79 mm | fails |
| NSK 6805, 6905, 6806 ball | 25 to 30 bore, thin | 3.15 to 4.55 kN static | fail | fail |
| THK RB5013 ring, one per axis | 50 × 80 × 13 | 20.9 / 16.7 kN | 75 / 72 mm (layout guessed) | fails by 1.4 to 1.5 |
| THK RB3010 to RB4010 | 30 to 40 bore | 8.4 to 10.6 kN | fail | fail |

- Life never governs. The hip only swings 91°, 53° and 36° per stride, so 5e7 strides are 5 to 13 million turns. The static cases decide.
- Needle rollers take no thrust. Each level axis needs a thrust washer for about 150 N in walking and 640 N in a stumble. The rotation axis needs a real thrust bearing for 765 N walking and 3.2 kN in a stumble. Not sized here.
- Swings this short can wear needle tracks by fretting. That needs a grease and a relubrication choice at design time. Not assessed.
- A fall goes round the bearings by record 0037's bypass. The NA 4905 pair's own force capacity is 69 kN, above the 15, 30 or 60 kN the hip mounts must take for the three candidate caps, so the bearings stop being the weak link. The pin and housing were not checked at fall loads.

### 4. The housing wall, not the bearing, is what the alloy changes

Under record 0019 the housing is checked at its peak local stress with a factor of 2 on yield. With a stress concentration of 3 at the bore, the level axes' NA 4905 need 9.2 and 10.0 mm of 6061 under the rules (12.5 and 13.7 kN), or 5.2 and 5.5 mm of 7075 (13.6 and 14.5 kN, because thinner walls let the pairs stand closer). The rotation axis, at 48 mm, needs 13.0 or 6.8 mm. For walking alone fatigue governs: 3.7 to 4.0 mm of 6061 or 2.5 mm of 7075 round an NA 4903. A 25 mm steel pin is at 0.72 or less of its allowed bending stress under the rules, and at 0.97 or less with the December motors.

**Every material number here is from memory, not a sheet**: 6061-T6 240 MPa yield, 7075-T6 462 MPa, pin steel 655 MPa, fatigue strengths 97 and 159 MPa with a 0.7 knock-down. Record 0019 already says the stock entries are missing from `catalog/`. The concentration of 3 is an estimate; 2.5 to 3.5 moves the ball by −2.0 to +1.9 mm in 6061.

### 5. The ball: 55 to 60 mm under today's rules, 39 to 41 mm for walking alone

The ball holds the bearing housings of the two axes that cross at the joint centre. The third axis's bearings sit outside it (down the thigh in record 0010's order, above the joint in dg-015's). One level pair has to stand outside the other's housings, with a 1.5 mm running gap (my estimate). The script tries both ways round and widens the inner pair as well, because a wider pair carries less and its walls thin. All three axis orders give the same radius within 0.7 mm.

| NA 4905 under today's rules | 6061 | 7075 |
|---|---|---|
| Inner pair (sideways axis): distance apart, wall | 80 mm, 9.2 mm | 68 mm, 5.2 mm |
| Outer pair (forward-back axis): distance apart, wall | 80.5 mm, 10.0 mm | 72.5 mm, 5.5 mm |
| Ball radius | 60.3 mm | 54.6 mm |
| Same bearings if the housings could share space (not buildable) | 49.6 mm | 45.3 mm |

The steel cross in the middle has room to be 45 mm thick or more between the bearings. At the centre it reaches 100 MPa at most, against 328 allowed.

| One input changed (record 0010's order), 6061 / 7075 | Walking only | Today's rules | With December's motors |
|---|---|---|---|
| Baseline | 40.9 / 39.1 mm | 60.3 / 54.6 mm | 63.2 / 56.4 mm |
| Torque ceiling 3 × walking, not 4 | same | 54.8 / 49.9 | same |
| Torque ceiling 2 × walking | same | 46.8 / 41.9 | same |
| Stumble 3 body weights, not 5 | same | 58.5 / 54.3 | same |
| Loads at right angles, not all one way | 39.5 / 38.2 | 51.0 / 49.0 | 56.5 / 54.0 |
| Wheel hung 20 mm off the middle of its pair | 42.0 / 39.7 | 62.4 / 55.7 | 65.5 / 57.7 |
| Wheel hung outside its pair, 65 mm off the middle | 44.4 / 41.3 | 66.4 / 58.3 | 70.3 / 62.0 |
| Bearings far enough apart for the wheel between them | 41.1 / 40.4 | same | same |
| Leg force in walking 2.0 body weights | 41.5 / 39.4 | same | same |
| Slack rope held at 0.3 of the walking peak, not 0.1 | 41.9 / 39.5 | 60.7 / 54.7 | 63.5 / 56.4 |
| End cover 5 mm, not 3 | 42.7 / 40.9 | 62.1 / 56.4 | 65.0 / 58.1 |
| Gap where the housings cross 3 mm, not 1.5 | 42.2 / 40.2 | 61.3 / 55.7 | 64.1 / 57.4 |

- Against the hips and spine base thread's sweep of joint rooms (53.3, 45, 35, 25 mm, none): 53.3 mm is 1.3 mm short under the rules in 7075 and 7 mm short in 6061. 45 mm is reachable at a 2 × ceiling in 7075, or on walking loads. 35 and 25 mm are not reachable with this kind of joint, even on walking loads alone.
- The ball is a round number for a shape that is not round: a cross with four lumps. Harmonia could hold the four housings themselves, but they swing with the leg, so what the ball gives away is smaller than the picture suggests. Not measured.
- The yokes that join the housings to the pelvis and the thigh are not in the ball. No part was placed, so their room is not counted.
- The wheels are separate shapes. Forward-back wheel: disc 278 cm³, the ball round it 631 cm³; a sector for its full 165° of travel would be 127 cm³. Sideways wheel (126 mm): rim corner 65.4 mm, disc 436 cm³. Rotation wheel (90 mm): rim corner 48.3 mm.
- **Where the forward-back wheel goes is open.** The row "wheel between them" only spreads the bearings to 58 mm; it does not check that a 100 mm wheel there clears the other axis's housings, and it would not. Beside the pair, about 65 mm off the middle, is the arrangement that can be built, and it is the dearer row. A wheel large enough to go round the whole core (over 120 mm across) is the other way out. Not sized.

## Tolerances and choices I made, and why

- **Static factor 2 on the worst walking stride** for the bearing's static rating: record 0019's factor carried over; THK prints 1 to 2 for normal and 2 to 3 for impact load. It never governs (dropping it to 1 changes nothing).
- **Static factor 1.0 for the motor-limit and stumble cases**: record 0037 gives 1.0 for the fall cap; no record covers bearings in the other two cases, so I carried it over. Not tuned: the chosen bearing sits at 0.54 at its worst axis.
- **Loads added in one direction.** The rope's direction is a layout choice nobody has made, so the leg force share, the rope share and the tilting couple are summed. The right-angle reading is in the table.
- **Wheel midway between its bearings, slack rope at 0.1 of the walking peak, 3 mm end cover, 3 mm shoulder at the cross, 1.5 mm running gap where the housings cross.** Mine; all but the shoulder are in the table.
- **Reliability factor 0.25 for 99 %** (ISO 281) and the ball-bearing thrust factors: from memory.
- No tolerance was chosen by looking at a result.

## Sources and how each was read

- In the repo, read verbatim earlier on your PC: NSK 6805, 6905, 6806, 6906 (`data/maker-extracts/spine-r4/bearings.md`).
- Read today through a fetch tool that summarises (`fetch-summary`; check before buying): NSK 6907, 6908, 6205, 6007 (nsk.com part pages); SKF NA 4903, 4904, 4905 (RS Components' pages, a seller, because SKF's own page did not load); THK cross-roller rings (catalogue 510E p. A18-22 and the B18 load formulas); human hip contact forces (EFORT Open Reviews 2017;2(5):189-194, table 1).
- For NA 4905 the seller prints 34.5 / 28 kN. My memory of SKF's catalogue is 31.5 / 24.2 kN. Unresolved. At the lower figure the bearing is at 0.59, not 0.54.
- Not found: a stairs or sit-to-stand hip torque curve. Two fetches failed (Riener 2002 and one PubMed page) and one was refused by the fetch service's shared limit.

## What is not covered

- **Stairs, standing up, running, carrying.** No torque data in the repo. The only sourced pointer is the human contact force table: stairs up 250 and down 260 % of body weight against 240 to 480 walking, standing up 190, an unexpected stumble 870. That puts stairs and standing up near walking and a stumble at 1.8 to 3.6 times walking, inside the 4 × ceiling. It is a human hip, read through a summary, so treat it as a hint.
- **Falls** beyond the bypass statement in finding 3.
- **Other joint kinds.** A ball and socket held by cables carries force but no moment, and its ball could be near the size of a human femoral head. It needs every motor to act across the joint. Motors in line with the axes bring their own bearings (the AKE90-8's is a 6810). Neither was sized. The hips and spine base thread owns the concept.
- **Stiffness** (record 0019 D3), the thrust bearings, seals, the rope anchors, and whether a 25 mm pin and 42 mm bores can be held coaxial on the DMC2 (record 0024 D4).

## My mistakes

- **The ball I posted at 4:07 PM ET today (45 to 50 mm, 34 mm walking only) was too small by 5 to 11 mm.** I sized each axis alone and took the larger, which let the two level axes' housings occupy the same space at the centre. I found it while checking the memo, before any commit of the memo, but after telling you and the hips and spine base thread. That thread has the correction. A test now fails if the housings overlap.
- December's 45 mm ball was an assumption I never sized. It is 10 mm short under the rules.
- The first full test run used a body cache from 9 December on this machine and failed three shoulder tests. I pulled the current cache and ran again.
- I started the 90-minute test run before checking that main had moved again, and had to restart it after merging PR 173.
- Commit `55b9a108` on this branch was made without a finished `fy test`, when you asked every thread to save before the usage limit. Its message says so.
- An early version of the script wrote a nonsense line for the bypass force. Fixed before any commit.

## Questions for you

The five decisions in the summary. Nothing else is blocked on you.
