---
id: adr-0057
status: proposed
date: 2026-12-22
links: [adr-0009, adr-0035, adr-0049, adr-0050, adr-0056]
---
## Context

Joe's lead for driving the V1 spine (2026-12-13, option only): each axis ends in a drive shaft with the spine's cables pre-tensioned on
it, so that a motor only has to turn the shaft and can sit anywhere. Harmonia chooses and places the three spine actuators and needs to
know what each axis asks of whatever is coupled to it, and where that thing may sit. This record is that interface. It does not choose a
motor, a reducer or a position, and it changes nothing in `bodyplan/`.

It is a draft kept in the research package of goal dg-008-spine-drive (memo 137). Every number cites a claim in `claims.md` of that
package (C1 to C24). The column is the no-springs column of dg-007 round 3 (nine pivots, six 4 mm tendons, twist joint at T8/9) and the
loads are record 0049's, walking at 1.4 m/s (record 0050).

The lead holds in part. A shaft with pre-tensioned cables works for all three axes. "The motor can sit anywhere" holds for the twist and
not for the two bends: those motors have to ride on the pelvis.

## Decision (proposed)

**D1. Three shafts.** The forward-back and side-bend shafts sit under the S1 seat, carried by the pelvis. Each carries cable sectors
whose radii equal the tendons' own levers at L5/S1, so the tendons drop straight onto them (C9, C11). The twist is driven at the T8/9
joint by a sector on the lower piece, from the chest block (C22). The rocker with pinned cable ends is rejected (C15), and sectors at
the cable maker's 25-diameter rule do not fit and overload the shaft (C10, C11, C12).

**D2. What each shaft asks of its drive.** Torque at the shaft; "rated" is the load x 1.5 at worst-case pivot friction.

| | Forward-back | Side | Twist |
|---|---|---|---|
| Shaft | 25 x 16 mm hardened, two 6905 | same | the joint's own (dg-007) |
| Sector radius, mm | 45.4 back, 25.9 front | 33.35 | 50 (30 to 60 fits) |
| Rated torque, N m | 253 | 179 | 45.4 |
| Largest everyday torque, N m | 167 | 109 | 25.5 |
| Held while walking, N m (p95 / max) | 86 / 109 | 31 / 36 | at most 8.1 / 9.9 |
| Held standing, N m | 13 | 0 | 0 |
| Stroke, deg | +55.5 / -18.8 | +/-23.9 | +/-30.9 (stop 32.9) |
| Speed, rad/s | 1.81 | 0.78 | 1.26 |
| Peak power, W | 276 | 74 | 12 |
| Play allowed at the shaft, arcmin | 2.2 | 1.9 | 12 |

Sources: C1, C2, C6, C7, C8, C9, C16, C22. The play row is the whole budget for a reducer's backlash, the coupling and the link together.

**D3. Mounts.** Forward-back shaft axis 65 mm below the L5/S1 pivot, bearings 30 to 60 mm apart; side shaft 125 mm below and 20 mm
forward. They take 19.5 mL of the sacrum's 160 mL and clear everything else by 2.1 to 2.9 mm (C11, accuracy about 1 mm). The twist sector
sits on the front of the lower piece; left and right hit rib 9 (C22).

**D4. Where a motor may sit.**
- Bend motors: on the pelvis (the pelvis cavity, 119 mm of cable run) or on a frame the pelvis carries in the abdomen (129 mm), joined to
  the shaft by an open pair of steel cables over ball-bearing idlers. The longest run that keeps the lost motion under adr-0056's 0.05 deg
  is 223 mm forward-back and 160 mm side at worst-case friction with four idlers, 446 and 320 mm with two (C18).
- Not in a conduit straight off a bend shaft: 36 and 26 mm at a 90 degree bend, worst case (C18).
- Not in the chest for a bend axis: the route crosses nine moving levels and misses the bar by about nine times (C19).
- Twist motor: anywhere in the chest block. Open cable to 2.7 m, conduit to 434 mm with 90 degrees of bend, 212 mm with 180 (C22).

**D5. The link's cost, for Harmonia.** A link at the sector's own radius carries the tendons' force: 3.7 kN forward-back, 3.3 kN side,
which takes two 3.18 mm steel cables a strand, preloaded to 1.9 and 1.7 kN (C17). Losses: at most 5 % open, 15 to 28 % in a conduit (C20).
Dyneema is ruled out for these links by creep (C21). A motor directly on the shaft has no link and no distance.

**D6. Overload.** A keyless clamp hub rated 390 to 400 N m joins the drive to a bend shaft and slips at 1.54 times the rating; the back
tendons break at 757 N m, so the tendon is never the fuse (C23). The twist takes a stock slip clutch whose range spans its rating.

## Open before this can be accepted

1. **Cable life on the sectors.** By the one formula available, the tendons last months to a year at 200 deep bends a day on any sector
   that fits (C14). The formula is outside its range for a 4 mm cable, so this is a warning, not a measurement. Options: treat the tendon
   ends as service parts and count bends; end each tendon in a chain or strap leader over the sector; or measure it on the pivot bench.
2. **Bearing factor 1.44 against 1.5** on the forward-back shaft (C12). A third bearing or a 6005 pair would cover it.
3. **Tendon factor in the moving cases**: 3.76 at the back, 2.56 at the side against 4.0 once pivot friction is counted (C13). Three back
   cables and two a side would meet it; or the bar is ruled to apply to holds only.
4. **Hip actuators.** Their positions are not on main. Record 0010's proposed pelvis cans overlap the forward-back shaft by 9.3 mm (C11).
5. **Fall loads** are not in record 0049; D6 only orders what gives first.

## Consequences

Harmonia's split that puts every spine actuator in the thorax, and the split with two in the thorax and one in the pelvis where a thorax
one is a bend axis, do not pass D4. Nothing in `bodyplan/` is changed by this draft; that is a Hephaestus integration brief's job after Joe
rules on it.

## Changes

- 2026-12-22 dg-008-spine-drive (memo 137): drafted, proposed.
