# dg-006 wiring sheaf: tables

Written by `package/scripts/sheaf.py` (no hand editing). Sheaf 12 mm [design], bore 14 mm, minimum bend radius 8 d = 96 mm [design], passages keep a 5 mm wall [design]. mm unless stated.

## w1: passage from the pelvis end into the block

| Vertebra | Centre passage (5 mm wall) | Canal, projected inscribed |
|---|---|---|
| T9 | 14.5 | 12.8 |
| T10 | 16.5 | 12.7 |
| T11 | 16.5 | 12.8 |
| T12 | 12.5 | 12.6 |
| L1 | 12.5 | 11.7 |
| L2 | 14.5 | 10.7 |
| L3 | 17.5 | 11.7 |
| L4 | 20.0 | 14.5 |
| L5 | 27.5 | 17.2 |
| block T8 | 14.5 | - |
| sacrum | no straight bore | 12.5 |

| Family | Centre route | Tightest | Passes 12 mm | Passes 14 mm bore | Radial clearance for the sheaf |
|---|---|---|---|---|---|
| D_keyed | 12.5 | L1, T12 | yes | no | 0.25 |
| B | 12.0 | every joint | yes | no | 0.00 |
| K | 0.0 | every joint | no | no | -6.00 |
| D_keyed_core | 13.0 | every tube bore | yes | no | 0.50 |
| B_custom_core | 13.0 | every tube bore | yes | no | 0.50 |

Core variants: tube 16 x 13 mm; print wall to the canal (mm): T10 5.25, T11 5.25, T12 3.25, L1 3.25, L2 4.25, L3 5.75, L4 7.00, L5 10.75; under 3 mm: none. no liner fits inside a 13 mm bore with a 12 mm sheaf (0.5 mm radial): the tube bore is the liner; deburr and chamfer the tube mouths.

Canal route: 10.7 mm at L2 (passes 12 mm: False). Level canals (section, smaller of upper and lower): T9/10 13.6, T10/11 13.6, T11/12 13.6, T12/L1 12.7, L1/2 12.7, L2/3 14.0, L3/4 14.8, L4/5 17.0, L5/S1 12.5.

S1: 16.0 mm of bone on the disc normal, no straight bore (max 0.0). straight on along the L5/S1 disc normal: the line leaves S1's front face after its bone span, so the sheaf exits forward into the pelvis with no bend inside the bone. The disc normal is 26.7 deg from vertical; at R 96 the turn to horizontal-forward takes a 106.1 mm arc, the turn to straight down 44.7 mm, both outside the bone; turning to horizontal inside the 16 mm of bone would need R 17.9.

## w2: length change over the full range (T9 block to the sacrum)

| Route | Length | forward | back | side | forward + side | back + side | twist | forward + side + twist |
|---|---|---|---|---|---|---|---|---|
| centre | 295.4 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| canal | 277.9 | 22.530 | -8.118 | -0.225 | 22.299 | -8.341 | -0.007 | 22.305 |
| anterior conduit (K) | 320.0 | -34.266 | 11.769 | -0.204 | -34.461 | 11.562 | 0.177 | -34.249 |

D's squash change at the design preload (column.json core_sleeve): {"front": 1500.0, "side": 600.0, "squash_change_with_mm": 0.023, "squash_change_without_mm": 0.025}.

### Bend each level imposes on the sheaf, and the bore flare (R 96 mm, half the angle each side of the pivot)

| Level | Combined angle | Disc space | R if bent over the disc | Flare length each side | Flare depth | Mouth d | Passage above / below | Fits | Half body heights | Flare length fits |
|---|---|---|---|---|---|---|---|---|---|---|
| T9/10 | 2.5 | 5.9 | 132.8 | 2.1 | 0.02 | 14.05 | 14.5 / 16.5 | yes | 10.4 / 10.7 | yes |
| T10/11 | 2.8 | 6.5 | 132.5 | 2.4 | 0.03 | 14.06 | 16.5 / 16.5 | yes | 10.7 / 11.2 | yes |
| T11/12 | 3.2 | 6.9 | 122.1 | 2.7 | 0.04 | 14.08 | 16.5 / 12.5 | no | 11.2 / 11.8 | yes |
| T12/L1 | 3.3 | 7.5 | 128.5 | 2.8 | 0.04 | 14.08 | 12.5 / 12.5 | no | 11.8 / 13.8 | yes |
| L1/2 | 8.0 | 6.7 | 47.9 | 6.7 | 0.23 | 14.47 | 12.5 / 14.5 | no | 13.8 / 13.6 | yes |
| L2/3 | 10.5 | 6.3 | 34.3 | 8.8 | 0.40 | 14.81 | 14.5 / 17.5 | no | 13.6 / 14.7 | yes |
| L3/4 | 12.6 | 6.5 | 29.5 | 10.6 | 0.58 | 15.16 | 17.5 / 20.0 | yes | 14.7 / 13.8 | yes |
| L4/5 | 13.5 | 8.5 | 36.2 | 11.2 | 0.66 | 15.32 | 20.0 / 27.5 | yes | 13.8 / 13.6 | yes |
| L5/S1 | 9.6 | 11.2 | 67.2 | 8.0 | 0.33 | 14.67 | 27.5 | yes | 13.6 | yes |

## Connector room inside each vertebra (10 x 25 mm [design])

| Vertebra | Body height | Straight between flares | Centre passage | Centre fits | Height fits (no flares) | Canal | Canal fits |
|---|---|---|---|---|---|---|---|
| T9 | 20.9 | 18.8 | 14.5 | no | no | 12.8 | no |
| T10 | 21.4 | 16.9 | 16.5 | no | no | 12.7 | no |
| T11 | 22.4 | 17.3 | 16.5 | no | no | 12.8 | no |
| T12 | 23.6 | 18.1 | 12.5 | no | no | 12.6 | no |
| L1 | 27.6 | 18.1 | 12.5 | no | yes | 11.7 | yes |
| L2 | 27.1 | 11.6 | 14.5 | no | yes | 10.7 | yes |
| L3 | 29.3 | 9.9 | 17.5 | no | yes | 11.7 | yes |
| L4 | 27.5 | 5.7 | 20.0 | no | yes | 14.5 | yes |
| L5 | 27.2 | 8.0 | 27.5 | no | yes | 17.2 | yes |

## w3: conflict with the twist options

| Twist option | Mechanism in the canal | Largest sheaf twist at one level | At the base joint | D_keyed / B | K |
|---|---|---|---|---|---|
| cardan_junction | yes | 2.7 | - | centre route free | canal shared with the twist shaft: no room (shaft or joint OD 8 to 15.7 mm in a 10.7 to 12.8 mm projected canal) |
| cardan_junction_t12l1 | yes | 2.7 | - | centre route free | canal shared with the twist shaft: no room (shaft or joint OD 8 to 15.7 mm in a 10.7 to 12.8 mm projected canal) |
| single_joint@T9/10 | no | 7.1 | - | centre route passes the thrust stack's 25 mm bore | canal only: tightest projected canal below the sheaf (see w1) |
| single_joint@T10/11 | no | 7.1 | - | centre route passes the thrust stack's 25 mm bore | canal only: tightest projected canal below the sheaf (see w1) |
| single_joint@T11/12 | no | 7.1 | - | centre route passes the thrust stack's 25 mm bore | canal only: tightest projected canal below the sheaf (see w1) |
| single_joint@T12/L1 | no | 7.1 | - | centre route passes the thrust stack's 25 mm bore | canal only: tightest projected canal below the sheaf (see w1) |
| spiral_junction | no | 2.7 | - | centre route free | canal only: tightest projected canal below the sheaf (see w1) |
| spiral_full | no | 2.7 | - | centre route free | canal only: tightest projected canal below the sheaf (see w1) |
| torque_shaft_full | yes | 2.7 | - | centre route free | canal shared with the twist shaft: no room (shaft or joint OD 8 to 15.7 mm in a 10.7 to 12.8 mm projected canal) |
| base_yaw | no | 0.0 | 14.8 | centre route free | canal only: tightest projected canal below the sheaf (see w1) |

## w4: volume moved out of the spine (K, or any family whose passage fails)

Anterior conduit 16 mm: length 320.0 mm (100.3 in the thorax), 64.3 cm3 (20.2 thorax = 2.2 % of 0.926 l; 44.2 abdomen = 7.1 % of 0.620 l). Its length change range 46.2 mm needs a service loop of 423.0 cm3 (46 % of the thorax allowance, 68 % of the abdomen's) or a sprung bobbin of 543.7 cm3.
