# Athena review 2: dg-008-spine-drive (commit 98c006cf065d872ca23add347afbcb3a746ed4e2)

## What was rerun

- In a scratch copy: `vendor.py --check`, `loads.py`, `twist_loads.py`, `interface.py`, `routes.py`, `score.py`. All outputs are identical
  to the committed ones (only `__pycache__` differs). 19 tests pass.
- `room.py` does not run: `trimesh` absent, `inputs/meshes/` absent, and it imports `meshlib` and reads `detail.json` and
  `twist_choice.json` from `experiments/dg-007-spine-column-r3/`, which is not in the export. The ticket says to vendor other-goal code
  before round 1. It is still not vendored. No bone, rib, skin or hip clearance in C11 or C22 is reproduced.
- My own checks: the side-tendon path from `room.py`'s `tangent()` and `side_module()`; the angle of the link pull from
  `room.json` `s1_frame` and `motor_zones`; bearing reactions from the axial offsets `room.py` itself uses; bearing loads at worst-case
  pivot friction from `loads.json`.

## Findings that matter most

**1. The side shaft as drawn cannot take its tendons (C11, D3).** `side_module` draws each side tendon as a straight line from the S1
plate exit to the tangent point on a sector whose axis is fore-aft, 70 mm forward of the exit. The cable reaches that sector **62 deg out
of the sector's plane** (52 deg at the 30 mm spacing, 11 deg in the no-link pose). A grooved sector takes a degree or two of fleet angle.
No guide solid exists anywhere in `room.py`; "turned 62 degrees over guides" (D3) is text. It needs either:

- two guides per tendon (turn at the plate, turn back into the sector plane), none of them placed, or
- a side shaft tilted by about 60 deg, which is not the arrangement that was fitted. A turn at the plate is still needed.

Consequences not carried anywhere: a guide reaction of about 2 T sin 31 deg = 3.4 kN per turn at 3263 N; friction on the turn, absent
from F, torque, tendon factor and link sizing (a plain bush at mu 0.15 over 62 deg is +18 %); cable bending over a small guide; and, as
drawn, an axial thrust on the side shaft bearings of 2.9 kN recurring and 4.75 kN rated, which no script analyses.

**2. Both motor zones are on the column side of the shaft, so the link pull adds (C12, C18, D4).** The package's own rule is that the
6905 pair passes only if the link leaves away from the column. The tendons pull the forward-back shaft up along the S1 normal. The pelvis
cavity point (74, 966, 50) and abdomen point (70, 994, 58) are both above the shaft (y 904 to 918). Angle between link pull and tendon
pull:

| shaft pose | to pelvis cavity | to abdomen | 6905 factor, shared equally (bar 1.5) |
|---|---|---|---|
| D3 (65 drop, 60 span) | 37 deg | 23 deg | 0.78 to 0.83 |
| pose `motor_zones` routed from (80 drop) | 32 deg | 20 deg | 0.77 to 0.82 |

"Adds" is 0.78. So the routes C18 measures are very nearly the worst case. Leaving downward needs a turn-back idler below the shaft, not
placed, not in the 130 / 147 mm, with about 2 x 4 kN reaction and its own wind-up. Also the routed lengths come from the 80 mm drop,
30 mm span pose, not the pose D3 chooses.

**3. Bearing loads are wrong in the optimistic direction (C12).**

- `interface.py` halves the radial load between the two bearings. `room.py` puts the link sector 21 mm off mid-span (60 mm span). The near
  bearing takes 0.85 of the link pull: factor **0.57 to 0.63** toward the motor zones, 0.80 square.
- The side tendon sector is off centre (bearings at -13.5 and +25.5 mm). The near bearing takes 0.65 of the tendon pull: factor **1.57
  recurring-friction, 1.31 at the rating**, tendons alone. C12 and `score.md` pass it at 2.05.
- `radial_load_factored_n` uses `x1_5_move_nominal`, but the rating is `x1_5_move_bound`. At the rating: side radial 5361 N, not 4431;
  side shared-equally factor 1.70 alone, 1.20 square, 0.85 adding; C0 needed about 8040 N side and 8970 N forward-back, not 6650 and 8700.

**4. The idlers behind "expected friction" are 119 mm in diameter (C18, C20).** `loss_nom` is the D/d 37.5 row (119 mm for 3.18 cable);
`loss_bnd` is D/d 12.5 (40 mm). No idler of either size is placed. C27 says the link cable fails the life count at all of them.

**5. The chest "disproof" is a statement about R_in <= 75 mm only (C19).** L_max scales as R_in squared (force falls and referral ratio
rises): table gives 102 mm at R 45.4 and 278 mm at R 75, 45 deg, bound. Passing 338 mm needs R_in about 83 mm (45 deg) or 117 mm
(90 deg). The ticket's Disproven wording asks which lever rescues it; this one is in the package's own formula and is not stated.

## Other checks

- C1: the pivot squeeze N is cable tension only; body and payload compression on the pivots is left out. About 1 to 2 % low on friction.
- C8: the "walking bound" excludes the step from T12/L1 to T8/9 (up to 2.25 N m on holds) and the lower thorax moment
  (`twist_loads.json` `walking.not_included`). It is not an upper bound.
- C9: the "at most" powers use expected pivot friction. At the bound they are about 397 W and 122 W.
- C17: factors assume three parallel cables share equally with no equaliser; margin at the rating is 5 % (4.22 against 4).
- C21: `sources.json` `dyneema_creep_dm20` reads "under 0.3 in 100 days at 70 C". The claim (and `routes.json` `creep_note`) says "under
  0.3 % in all". That is a misquote.
- C22 / D4: "open cable to 2.7 m" has 3.24 mm of elastic give there, 3.7 deg of twist against the 0.20 deg bar. `score.md` shows it;
  C22, D4 and D5 do not.
- S3 as the ticket words it (life at walking cycles) is still not done. The proposal's S3 cites `data/duty.json`, which does not exist.
- The module removes 27.8 mL of 160 mL of sacrum and then puts up to 12 kN of bearing reaction into what is left. No check of that part.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical: 3148 / 3675 / 3931 N, x1.5 5292 / 5569; body-weight squeeze omitted (1 to 2 % of friction). |
| C2 | upheld | Rerun identical for all six forces and both cases; column-side pull only, no guide loss. |
| C3 | upheld | 17 % and 63 % reproduce; friction arm exceeds side lever at exactly six levels, T9/10 to L2/3. |
| C4 | upheld | Rerun identical: 43.94 / 14.88 / 13.89 mm; first-order, as labelled. |
| C5 | upheld | 152 twisted rows left out, confirmed by rerun; the uncovered pose is stated as untested. |
| C6 | upheld | Rerun identical: 1893 / 2390 and 918 / 1080 N; torques follow from the radii. |
| C7 | upheld | mujoco rerun identical: 30.2 thorax-carried, 26.2 as-built, 25.5 sizing set, all stated. |
| C8 | weakened | Speed, torque and power reproduce; 8.13 / 9.91 is not a bound, since two terms are excluded (one up to 2.25 N m). |
| C9 | weakened | Torques, strokes and speeds reproduce; "at most 371 W / 98 W" holds at expected friction only (397 / 122 at the bound). |
| C10 | upheld | Rerun identical: 322 / 489 and 163 / 268 N m. |
| C11 | refuted | Side tendons enter the fore-aft sector 62 deg out of plane with no guide modelled; the fitted arrangement does not work. Clearances also not reproducible from the export. |
| C12 | refuted | Equal bearing sharing is wrong for the offset sectors (side alone 1.31 at the rating, fb with link to the motor zones about 0.6); bearing loads use nominal friction against a bound-friction rating; C0 6650 should be about 8040 or more. |
| C13 | upheld | Rerun identical: 3.76 (3.60), 2.56 (2.05), 4.15, 4.49. |
| C14 | upheld | Numbers reproduce and caveats are stated; order of magnitude only, outside the formula's diameter range, no walking cycles. |
| C15 | upheld | r(1 - cos) gives 19.65 and 10.78 mm against 1 mm. |
| C16 | upheld | 2.22, 1.92 and 12 arcmin check by hand. |
| C17 | upheld | 3.88, 5.82, 4.22, preload 2069 / 2144 reproduce; assumes equal sharing among three cables. |
| C18 | refuted | Friction arithmetic reproduces, but the routes reach zones on the column side of the shaft, where C12's own bearing condition fails (0.77 to 0.83); no admissible route, idler or turn-back was laid out. |
| C19 | weakened | "Not shown to work" holds; "disproven for a conduit at worst-case friction" holds only up to R_in 75: about 83 mm at 45 deg passes, since L goes as R_in squared. |
| C20 | upheld | Rerun identical efficiencies; open "expected" assumes 119 mm idlers, loss extrapolated from 33 N, conduit mu unsourced. |
| C21 | weakened | Strains and months reproduce and steel as headline is defensible, but the DM20 source is misquoted: 100 days at 70 C, not "in all". |
| C22 | weakened | Forces and friction reach reproduce; clearances not reproducible, no chest route exists, and 3.7 deg of elastic give at 2.7 m is omitted. |
| C23 | weakened | Break, hub and side-shaft torques reproduce; the fall order ignores the bearings, which at the factored load are already under static factor 1 when linked as in C18, and so give first. |
| C24 | weakened | "Promising not met" holds, and by more than stated; "reaches motors carried by the pelvis" is not shown (findings 2 and 3), and the side module lacks its guides (finding 1). |
| C25 | upheld | Recounted: side 22 of 58 holds, 58 of 58 moving, 10 of 12 walking; forward-back 2 and 4; 540 and 1632 N. |
| C26 | upheld | 0.51 and 0.28 mm reproduce; bend axes only, twist give (3.24 mm) is left to `score.md`. |
| C27 | upheld | Rerun identical: all idler sizes fall short of 730000 bends; same order-of-magnitude caveat as C14. |
