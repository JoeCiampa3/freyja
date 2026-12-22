# dg-013-spine-construction: report

Goal: collect every known problem with how the spine column is built and find a fix for each that Joe can make, or show none exists. Ticket: `docs/briefs/daedalus/dg-013-spine-construction.md`. Claims: `package/claims.md` (27, as the referee last saw them). Referee: three rounds, cap reached; the last round upheld 19, weakened 4 and refuted 4. The corrections to those eight are in `responses/response-3.md` and in this report; they have not been refereed.

## The short answer

The cable bosses can come inside the 10 mm allowance, but only just, and only with thin-walled metal ears; nothing found is ready to build.

- Round 3's bosses reach 18.5 mm from the bone on this run's measure (17.9 in round 3's). They do not touch the skin: the nearest is 11.3 mm from it, and the bone's own spinous tips are closer (5.4 mm).
- Slimming the boss is not enough (17.0 mm). The cables have to move 4 to 9 mm closer to the pivots, and the bush has to sit in an ear of the aluminium end plate instead of a printed boss.
- At 10 mm that works only with a 1.0 mm ear wall or no bush at all, with the cable strength 1 per cent over its bar and 57 to 64 per cent of round 3's cable stiffness at the worst level.
- With a 1.5 mm ear wall or the printed boss it takes 11 to 12 mm. At 12 mm the sturdy ear keeps 67 per cent of the stiffness with a cable factor of 4.37.
- On every layout three cable mouths still lack room for their flare, the flare's bell is not in any reach number, and the upper vertebrae (T9 to L2) have no room for the four clamp screws.

## Problem by problem

| # | Problem (ticket) | What this run found | Fix | Confidence |
|---|---|---|---|---|
| 1 | Bosses up to 17.9 mm out, allowance 10 | Reproduced (18.5 on denser measure). Beyond-10 mm boss volume is 0.031 l | Move the cables in and seat the bushes in plate ears. 10 mm with a 1.0 mm wall; 11 to 12 mm with 1.5 mm | Medium for 12 mm, low for 10 mm (1 % cable margin, wall not strength-checked) |
| 2 | Upper vertebrae smaller; canal cut -1.17 mm | The levers are not the same at every level (33.5 mm at T9/10, 48.8 at L4/5) and the upper levels are not the worst (L2 is). The canal cut is real and reproduced | Every moved-in layout keeps 1.0 mm to the canal | High for the measurement; the canal fix depends on problem 1's choice |
| 3 | Skin contact | No boss or bare cable meets the skin at any limit pose: 11.3 mm (round 3), 12.9 to 15.9 mm (options); bar 5 mm | None needed | Medium: the skin model has no soft-tissue bulge |
| 4 | Stiffness trade | Moving in costs cable stiffness: worst level keeps 0.57 (10 mm, thin bush), 0.64 (10 mm, no bush), 0.67 (12 mm, sturdy), 0.63 (12 mm, printed). Per level in `frontier.json` | A choice, not a fix: more allowance buys it back | Medium (stiffness taken as cable area x lever squared) |
| 5 | Stop pads overlap bosses; flares lack room | Pads: the overlap comes from the back pair at 9 mm; at 11 to 13 mm it is gone at all nine levels. Flares: 3 still short on every option (round 3: 5); the bell they need (up to 4.7 mm) is in no reach number | Pads: widen the back pair. Flares: not fixed | Pads medium-high; flares open |
| 6 | CAD log: load path, screws, plate fastening, bush creep | A vertebra passes about 39 to 43 N m in bending (59 to 64 factored), not 121 to 214: the cables and stops carry the level moment. Four M3 (50 N m) cover the unfactored figure only, and do not fit at all on 11 of 18 plate faces (T9 to L2). Bushes in metal ears remove the printed-seat creep by construction; no number computed | T9 to L2 need a joint that is not screws through the plate (round 3 already makes T10 and T11 one-piece spools). Not designed here | Load number medium (terms missing, see limits); screw count high; joint open |
| 7 | Drive side effects | L5/S1 levers shrink, so memo 137's sectors shrink: front 25.9 to 19.4 mm, pull x1.33 for the same torque (sturdy 12 mm option). Peak front cable tension rises 43 to 58 % (referee's figure) | None proposed (table only, as the ticket asks). Side angle and bearing load not recomputed | Low to medium: a scaling, not a rerun |

## The options at a glance

All on six 4 mm cables, one front-to-back ratio for the column, back pair 11 or 13 mm each side of the mid-line. Numbers from `package/data/frontier.json`.

| Option | Allowance | Reach | Canal wall | Cable factor (bar 4.0) | Stiffness kept, worst level (fwd-back / side) | Skin gap | Flares short | Pads overlapping |
|---|---|---|---|---|---|---|---|---|
| Round 3 as drawn | 18.5 needed | 18.5 mm | -1.17 mm | 4.63 | 1.00 / 1.00 | 11.3 mm | 5 | 8 of 9 |
| Bush, 1.0 mm wall, ear trimmed at the canal | 10 mm | 9.90 | 1.13 | 4.04 | 0.57 / 0.72 | 15.7 | 3 | 0 |
| No bush, liner in a bored ear, 1.0 mm wall | 10 mm | 9.95 | 1.00 | 4.07 | 0.64 / 0.75 | 15.9 | 3 | 0 |
| Bush, 1.5 mm wall, ear trimmed | 11 mm | 10.97 | 1.48 | 4.12 | 0.61 / 0.76 | 14.9 | 3 | 0 |
| Bush, 1.5 mm wall, round ear ("sturdy") | 12 mm | 11.98 | 1.04 | 4.37 | 0.67 / 0.84 | 12.9 | 3 | 0 |
| Printed boss (round 3's) moved in | 12 mm | 11.97 | 1.15 | 4.17 | 0.63 / 0.73 | 14.9 | 3 | 0 |

Each allowance figure is good to about 1 mm. The referee's last round showed that dropping one of my smoothing rules (neighbouring levels' back levers within 1.0 mm of each other's mean) lets the round 1.0 mm ear pass at 10 mm and the round 1.5 mm ear at 11 mm, at the price of 11 to 12 flares short and 2 to 3 pad overlaps. The printed boss is 0.8 % under the cable bar at 11 mm.

What the allowance costs Harmonia: the bosses of the 12 mm options put 0.001 litres beyond the 10 mm line. Moving the whole spine allowance costs 0.136 litres per millimetre (0.273 litres for 12 mm).

## Figures

- `package/figures/column_views.png`: side and back view, round 3 against the sturdy 12 mm option, each boss against the bone, the 10 mm line and the skin.
- `package/figures/stiffness_kept.png`: stiffness kept per level on the sturdy 12 mm option.

## What changes for the L4/5 bench

- Phase A (pivot alone on a centre tie, no cables): unchanged. Buying its material is not affected by anything here.
- Phase B cable parts: would change. Accepted record 0056 D2 draws L4/5 with levers 48.8 / 27.8 / 31.3 mm (back / front / side). Every option above moves them (sturdy 12 mm: 41.2 / 20.2 / 29.3; thin 10 mm: 38.5 / 18.1 / 27.8), widens the back pair and turns the printed bosses into ears. Record 0056 is frozen: none of these is an option unless Joe supersedes D2.
- Phase A's friction result sizes the vertebra's joint (friction is 17 to 23 N m of the 39 to 43 N m it must pass).
- Peak front cable tension rises to 3333 to 3691 N; the bench's 4040 N load case still covers it (referee's check).

## Negotiables crossed (levers found; none pulled)

For `docs/levers.md` at integration, Joe decides each:

1. Spine route allowance for the cable bosses, 10 mm (memo 115): 11 or 12 mm buys a 1.5 mm ear wall, about 10 points of stiffness and 8 % of cable margin. Cost 0.001 l (bosses only) or 0.136 l per mm (whole shell).
2. Ear wall thickness, 1.0 against 1.5 mm, and trimming the ear flat at the canal: worth about 1 mm of allowance each.
3. Bushless mouths (liner straight in an aluminium bore): worth about 1 mm of allowance; liner pressure unchecked.
4. Back pair spacing, 9 mm (round 3) to 11 or 13 mm: clears the stop pads, changes record 0056 D2.
5. One front-to-back ratio for the column, 0.57 (round 3) to 0.44 to 0.49: changes the stepped pulley and memo 137's sectors.
6. Cable factor bar 4.0 on a web-summary breaking load of 8.34 kN: every 10 mm option sits within 1 % of it.
7. The canal wall of 1.0 mm (round 3) and whether the canal is needed at all at the plate planes.

## Limits

- The bone is the fitted BodyParts3D skeleton, not a drawn machine vertebra; the ear and arm checks are on plane sections of it.
- The search is a least-move heuristic from round 3's levers on four back spacings and one column ratio. It can miss layouts (the referee found two in three rounds). A per-level front-to-back ratio (approved approach A4) was not run; thinner or doubled cables were not rerun with real walls.
- The mouth flare and its bell are not solved. Counted as an all-round bell the worst reach is 13.0 to 15.3 mm on the options; that is an overestimate, and the true figure needs the guide drawn.
- Load path: T10 to L5 only, mouth forces on rest geometry, pivot shear couple and twist (16.9 N m, record 0049) left out.
- Head nod: round 3's solver's check fails on everything (bar 1.0 degree): round 3 5.33 degrees, options 2.74 to 3.77. Better, not passing; an open item from round 3 (no springs in the first prototype).
- No ear wall, arm or joint is strength-checked beyond a worst-direction bending bound on the arms of the sturdy option (all under 166 MPa against 184 if the arm may use the whole 12 mm).
- Every catalogue number is a web summary or a transcribed maker row. Nothing was built or measured.

## Referee record

| round | upheld | weakened | refuted | what broke |
|---|---|---|---|---|
| 1 | 11 | 6 | 8 | my first plate ear had no wall round its bush; three "cannot" claims rested on one spacing |
| 2 | 17 | 6 | 3 | my rerun joined only one back spacing and dropped a passing 10 mm layout |
| 3 | 19 | 4 | 4 | an unnamed smoothing rule moves each smallest allowance by about 1 mm; I read the head-nod check's wrong column |

All data files reproduced exactly in every round.

## My mistakes

1. Drew an 8 mm bush in an ear of 4.0 mm radius (no wall) and built the first lead layout on it.
2. Introduced the flare "sum rule" after the approved rule failed and used it as a pass. Withdrawn.
3. `round2.py` discarded two of three back spacings before testing them.
4. Did not name the zigzag cap in the claims although it decides which layouts are admissible.
5. Reported the sealed head-nod figure where the check's bar is the worse of sealed and unsealed, and so got the direction wrong.
6. The first ear-arm check measured distance to bone inside the section instead of in 3D (caught before the first review).
7. The clock in this container was unreliable; phase minutes in `status.json` are estimates.
