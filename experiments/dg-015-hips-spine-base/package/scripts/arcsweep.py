"""arcsweep.py (dg-015): how much a pulley arc sweeps when two cables drive it from a drum, against the 153 deg that cases.py draws.

Two cables, one for each way, leave the arc at the two tangent points of the drum. With R the arc's cable radius, r the drum's and d the
distance between centres, the tangent points sit at +-phi from the line of centres: cos(phi) = (R - r) / d for cables that do not cross,
cos(phi) = (R + r) / d for cables that cross. Each cable needs rim from its tangent point over the whole stroke and PAST deg more for its
anchor. The arc then spans 2 phi + stroke + 2 PAST on the wheel, and sweeps that plus the stroke.

Run: python experiments/dg-015-hips-spine-base/package/scripts/arcsweep.py
"""
import math

STROKE, PAST = 49.3 + 17.1, 10.0
for n in (4.0, 5.65):
    R, r = 20.0 * n, 20.0
    d = max(R + 2 + 22 + 3, 56.75 + 47.4 + 5)
    for name, c in (("cables that do not cross", (R - r) / d), ("cables that cross", (R + r) / d)):
        phi = math.degrees(math.acos(min(1.0, c)))
        print(f"{n}:1  {name:26s} tangent points at +-{phi:5.1f} deg  arc on the wheel {2 * phi + STROKE + 2 * PAST:6.1f} deg  sweep {2 * phi + 2 * STROKE + 2 * PAST:6.1f} deg")
print(f"cases.py draws {STROKE + 2 * PAST + STROKE:.1f} deg (no allowance for the tangent points): a lower bound on any cable arc")
