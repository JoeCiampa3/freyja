"""A made-up segment for the placement tests: a straight round tube of flesh, whose distance field is known exactly."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import field  # noqa: E402
from placement import bodies as bd, solve, space  # noqa: E402

H = 4.0


def tube(radius, length):
    """The skin is a cylinder of `radius` that runs on past both end planes (z 0 and -length)."""
    n = 2 * (int(radius // H) + 3)
    nz = int(length // H) + 12
    o = np.array([-n / 2 * H, -n / 2 * H, -length - 6 * H])
    c = [o[i] + H * (np.arange(m) + 0.5) for i, m in enumerate((n, n, nz))]
    X, Y, Z = np.meshgrid(*c, indexing="ij")
    sd = (radius - np.hypot(X, Y)).astype(np.float32)
    inside = (Z <= 0) & (Z >= -length)
    return space.Space(field.Segment(o, H, sd, (sd > 0) & inside, float(length), 0.0, ((c[2] <= 0) & (c[2] >= -length)).astype(float)), shell=5.0)


def problem(sp, shapes, clearance=5.0):
    movers = [bd.Body(f"part {i}", f"part-{i}", [(s, np.zeros(3))], clearance) for i, s in enumerate(shapes)]
    return solve.Problem(sp, movers, [[solve.Choice(b.shapes, "any")] for b in movers], [])


def cylinder(d, length):
    return {"type": "cylinder", "diameter": float(d), "length": float(length)}
