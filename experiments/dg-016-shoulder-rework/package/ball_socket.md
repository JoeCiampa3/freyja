# Could the shoulder be a cable-driven ball and socket?

**No, not found: no layout of 4, 5, 6 or 8 cables with its ends inside the body holds the joint over the whole required set, at any tension.** With plain cables it is 11% of poses; if the cables may also wind round the arm bone in grooves it is 84% (89% in a longer search), at about ten times the gimbal's corner power and with cables outside the skin in most poses.

**Numbers** (`scripts/ball_socket.py`, `data/ball_socket.json`, `figures/ball_socket.png`; a pose is a direction plus a twist, 18 000 poses, r_ball 25)

| Best layout found | wrench closure and no blocked cable | pass at 1000 N | pass at 2000 N | directions held at every twist (2000 N) | corner sum at 2000 N |
|---|---|---|---|---|---|
| plain, 4 / 5 / 6 cables | 8 / 11 / 15% | 2 / 7 / 6% | 6 / 10 / 11% | 0 / 0 / 0% | 1.9 / 2.4 / 2.9 kW |
| winding, 4 / 5 / 6 cables | 73 / 81 / 88% | 36 / 52 / 57% | 62 / 77 / 84% | 51 / 51 / 63% | 2.0 / 2.8 / 2.8 kW |
| 8 cables, plain / winding | 15 / 89% | 9 / 75% | 14 / 87% | 0 / 72% | 3.9 / 3.6 kW |
| hand-made anatomical, 6, plain / winding | 1 / 44% | 0 / 5% | 0.1 / 25% | 0 / 1% | 2.6 / 3.2 kW |

- **T_max for full coverage: none exists** for any layout (some poses have no wrench closure). The allowed 2733 N gives 12.5% plain, 86% winding (6 cables).
- **Why plain cables fail.** The required twist is 166.7° (99.6 external, 67.1 internal). A straight cable that stays clear of the bone through it needs its chest end at least 22 / cos 83.35° = 190 mm from the arm's axis; the limit is 120 mm. Ball-wrapped cables have no such proof, but 0 of 2000 directions are held at every twist.
- **Where the winding layout fails** (6 cables): the hanging arm itself, at every twist; elevation under 45° behind (59% held) and forward (52%); across the chest under 45° (0%). The arm swings onto the low chest anchors, or closure is lost. Sideways at 45 to 90° it holds 99.8%.
- **Actuators, winding, 6 cables:** six at 2000 N, 0.20 to 0.31 m/s, 127 to 159 mm stroke over the held poses, 395 to 626 W each, 2802 W together. The gimbal: three, 134.9 + 81.1 + 70.8 = 287 W. Both sums overstate real power (peak load and peak speed never coincide); the cables also pay for pulling against each other.
- **Ball size** (6 cables, 2000 N): r 20 / 25 / 28 gives 9 / 11 / 16% plain, 67 / 84 / 87% winding.
- **Twist given to a separate yaw drive in the arm:** plain cables then hold 19 / 24 / 29% of directions (4 / 5 / 6). It does not rescue them.
- **Skin:** in the held poses of the 6-cable winding layout a free cable is more than 10 mm outside the rigid skin in 92% of 411 sampled. This was not a fail rule, so every coverage above is generous.

**Assumptions and tolerances**
- Directions: 19 078 thinned to 2000 by farthest-point picking, started from the hanging arm, the three arc ends and the two B1 corners; largest gap 2.0°. Coverage is therefore roughly by area. Nine twists. Twist range: `snapshot#/shoulder_{external,internal}_rotation`, swing-twist zero (`data/shoulder/inputs/demand.yaml`).
- Torque: ellipsoid 15.1 N·m swing, 7.5 N·m twist; T_min 20 N. Capacity is exact (zonotope facet normals, not sampled directions); linprog agrees on closure in 40 of 40 poses, and torques sampled on the ellipsoid need 0.946 to 1.000 of its tension in the 16 poses compared.
- Arm anchors on the 22 mm surface (deeper would be inside the bone), 30 to 110 mm out. Chest anchors at margin 3 mm or more, 34 to 120 mm from the SJC (28 mm ball plus 6 mm for a guide [assumed]).
- A cable may point 1.1° into the bone at its anchor before it counts as blocked (numerical allowance). The 180° wrap limit never binds: the shortest path cannot exceed it.
- Speeds: 331.8 deg/s swing or 11.8 rad/s twist, the larger, not both at once (both together: up to 0.57 m/s).
- Search: differential evolution, 34 848 layouts per case, 2 seeds, larger counts started from the best smaller one. The JSON's `ghost` rows ignore the bone altogether: still 87% at 2000 N with 6 cables.

**What would change the conclusion:** a cut twist range or a set without the low and cross-chest poses; anchors outside today's room, lateral of the joint (the outermost allowed point is about level with it); cables allowed outside the skin; or a layout with moving or pose-switched guides, which was not modelled.

**Doubts and mistakes**
- The search has not levelled off: the first run of the 6-cable winding case gave 74.5%, better starts 84%, six times the search 81 to 89% (`deep()`, one-off, not in the JSON). The optimum is probably above 89%. "None reaches 100%" is a search result, not a proof.
- The winding model is idealised: a groove at one fixed depth, no friction, no groove-edge force, no cable-to-cable contact. Its stroke is approximate; its speeds come from the moment arms and are not affected.
- Not checked: the socket cup's own room and how cables pass it, joint reaction force, cable bend life on a 25 mm radius, and where six motors would go. All of them count against the ball and socket.
