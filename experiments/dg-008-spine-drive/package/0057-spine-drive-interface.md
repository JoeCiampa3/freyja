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
package (C1 to C27). The column is the no-springs column of dg-007 round 3 (nine pivots, six 4 mm tendons, twist joint at T8/9) and the
loads are record 0049's, walking at 1.4 m/s (record 0050).

The lead holds in part. The loads, strokes and speeds of a shaft per axis are settled below. "The motor can sit anywhere" holds for the
twist and not for the two bends: nothing here shows a bend motor working away from the pelvis, and even on the pelvis the mount under S1
and the route to it are not yet a working design (D3, D4).

## Decision (proposed)

**D1. Three shafts.** The forward-back and side-bend shafts sit under the S1 seat, carried by the pelvis. Each carries cable sectors
whose radii equal the tendons' own levers at L5/S1 (C9, C11). The twist is driven at the T8/9 joint by a sector on the lower piece, from
the chest block (C22). The rocker with pinned cable ends is rejected (C15), and sectors at the cable maker's 25-diameter rule do not fit
and overload the shaft (C10, C11, C12).

**D2. What each shaft asks of its drive.** Torque at the shaft; "rated" is the load x 1.5 at worst-case pivot friction.

| | Forward-back | Side | Twist |
|---|---|---|---|
| Shaft | 25 x 16 mm hardened, two bearings | same | the joint's own (dg-007) |
| Sector radius, mm | 45.4 back, 25.9 front | 33.35 | 50 (30 to 50 fits) |
| Rated torque, N m | 253 | 179 | 45.4 |
| Largest everyday torque, N m | 167 | 109 | 25.5 |
| Held while walking, N m (p95 / max) | 86 / 109 | 31 / 36 | about 8 / 10 (estimate) |
| Held standing, N m | 13 | 0 | 0 |
| Stroke, deg | +55.5 / -18.8 | +/-23.9 | +/-30.9 (stop 32.9) |
| Speed, rad/s | 2.23 | 0.90 | 1.26 |
| Peak power, W | 276 (at most 397) | 74 (at most 123) | 12 |
| Play allowed at the shaft, arcmin | 2.2 | 1.9 | 12 |

Sources: C1, C2, C6, C7, C8, C9, C16, C22. The play row is the whole budget for a reducer's backlash, the coupling and the link together.

**D3. Mounts: not settled.** As solids, both shafts fit under S1: forward-back shaft axis 65 mm below the L5/S1 pivot with bearings
60 mm apart; side shaft 50 mm below and 70 mm forward (3.0 mm clear, 27.8 mL of the sacrum's 160 mL replaced). But in that position the
side tendons arrive 62 degrees out of the sector's plane, so each needs two guide pulleys that are not designed (3.4 kN on each at the
everyday peak). With a motor directly on each shaft the side shaft can sit 120 mm below and 20 mm forward and the turn is 10.6 degrees.
No position was found with the side tendons in plane (C11). The twist sector sits on the front of the lower piece; left and right hit
rib 9 (C22).

**D4. Where a motor may sit.**
- Bend motors: carried by the pelvis. On friction alone an open pair of steel cables over ball-bearing idlers can run 313 mm
  forward-back and 192 mm side at worst-case friction with four idlers; the pelvis cavity is 130 mm away and an abdomen frame on the
  pelvis 147 mm (C18). No complete route is laid out: both places are on the column's side of the shafts, where the link's pull adds to
  the tendons' on the bearings (C12).
- Not in a conduit straight off a bend shaft, except a forward-back conduit with 45 degrees of bend if friction is as expected (C18).
- A bend motor in the chest is not shown to work at these sector sizes; an input sector of 78 to 117 mm or a reducer at the shaft is
  the lever that could reopen it (C19).
- Twist motor: in the chest block. Friction allows an open cable to 2.7 m and a conduit to 434 mm with 90 degrees of bend, 212 mm with
  180; a long run is soft (3.7 degrees of stretch at 2.7 m), so short is better (C22). No chest position exists yet to measure a route to.

**D5. The link's cost, for Harmonia.** A link at the sector's own radius carries the tendons' force: 3.7 kN forward-back, 3.3 kN side,
5.6 and 5.4 kN rated. That takes three 3.18 mm steel cables a strand sharing equally, preloaded to 2.1 kN (C17). Losses: at most 5 % open, 15 to 28 % in a
conduit (C20). The link stretches by 0.5 and 0.3 mm of tendon travel at the everyday peak, many times the lost-motion bar; it is spring,
not play, but it means a link does not lock the spine for walking (C26). A motor directly on the shaft has no link and none of this.

**D6. Overload.** Forward-back: a keyless clamp hub rated 390 to 400 N m slips at 1.54 times the rating; the back tendons break at
757 N m. Side: one side tendon breaks at 278 N m, below the hub, so the side axis needs two cables a side or a limiter set between 179
and 278 N m (C23). The twist takes a stock slip clutch whose range spans its rating.

## Open before this can be accepted

1. **Cable life on the sectors.** By the one formula available, the tendons last months to a year at 200 deep bends a day on any sector
   that fits, and the link's cables on their idlers have the same warning (C14, C27). The formula is outside its range for these cables,
   so this is a warning, not a measurement. Options: treat the cable ends as service parts and count bends; end each tendon in a chain or
   strap leader over the sector; or measure it on the pivot bench.
2. **Bearings.** Two 6905 fail in every arrangement laid out here: 1.42 and 1.30 against 1.5 with a motor on the shaft, 0.6 to 0.9
   with a link to either pelvis place (C12). The shafts need bearings rated 11.5 kN static (forward-back) and 8.0 kN (side), or 4.8 and
   5.3 kN with a motor on the shaft. None of that size has been fitted in the outline.
3. **Tendon factor in the moving cases**: 3.76 at the back, 2.56 at the side against 4.0 once pivot friction is counted (C13). Three back
   cables and two a side would meet it, and two a side also fixes D6.
4. **Side preload.** At round 3's 300 N the opposite side tendon is slack in 10 of 12 walking cases (C25). 540 N covers walking.
5. **Side tendon guides, the link's route and the link's sector** (D3, D4) are not designed. The sector drawn in the room check is
   12 mm wide; three cables a strand need about 19 mm in separate grooves, which overlaps the bearing by 4 mm (review 3).
6. **Hip actuators.** Their positions are not on main. With record 0010's proposed pelvis cans there is no room for these shafts (C11).
7. **Bends made while twisted** are in no load case here (C5), and **fall loads** are not in record 0049.

## Consequences

Harmonia's split that puts every spine actuator in the thorax, and any split with a bend actuator in the thorax, are not supported by
D4. Nothing in `bodyplan/` is changed by this draft; that is a Hephaestus integration brief's job after Joe rules on it.

## Changes

- 2026-12-22 dg-008-spine-drive (memo 137): drafted, proposed.
