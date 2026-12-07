"""
The live registration against the products built on an older one (pipeline guards brief 1, T1; memo 91 finding 2).

`analysis/shoulder_room.py`, `shoulder_fall_arc.py` and `fall_room.py` rerun the envelope registration live from `params/snapshot.csv`
(`trial.make_registration`, `bodies.trunk_map`) but read caches and `data/envelope/hip_registration.json` built earlier. Their old check
compared a cache's `inputs_sha256_12` with its ledger's, and both were old and equal, so on a stale cache `fall_room` moved every station
by 4.63 mm and nothing failed. A cache records where its body's frame origin sits in the conformed mesh (`origin_xyz`); the live
registration gives that same point. They are one number computed twice, so they must agree to rounding.

`live_origins` gives the origin the live registration puts each segment at, by the lines the builders use (`bodies.build_body`,
`trial.build_segment`, `arms.build_side`), without building a voxel field. `check` compares and raises `StopAndAsk` naming the segment,
both vectors and the difference. `TOL_MM` sits well above the 1.1e-13 mm a rebuild changes a field by (memo 91 T1) and far below the 4.63 mm
the hip move changed an origin by.
"""
from __future__ import annotations

import numpy as np

from . import bodies, trial, trunk
from .sheet import StopAndAsk

TOL_MM = 1e-6   # per coordinate; the rebuild noise measured in memo 91 is 1.1e-13 mm, the error this has to catch was 4.63 mm


def live_origins(inp, reg, tm) -> dict:
    """{cache name: (x, y, z) mm} of the frame origin the live registration gives each registration-dependent segment: the four trunk bodies, the
    three leg segments and the right upper arm (whose origin is the stack's zero, whatever the registration)."""
    sheet = trunk.sheet_nodes(inp.sheet)
    xs, ys = reg.target_xy
    out = {name: (float(xs), float(tm.shear_hjc[1]), float(sheet[upper])) for name, (upper, _) in bodies.PLANES.items()}
    for name in trial.SEGMENTS:
        out[f"{name}_R"] = (float(xs), float(ys), float(trial.segment_geometry(inp, reg, name)[2]))
    out["upper_arm_R"] = (0.0, 0.0, 0.0)
    return out


def check(label: str, cached: dict, live: dict, tol: float = TOL_MM) -> None:
    """Raise StopAndAsk when any coordinate of any named origin differs from the live registration's by more than `tol` mm. `cached` maps a segment
    name to an origin read from a cache's meta or from the hip report; every name in it must be a key of `live`."""
    for name in sorted(cached):
        if name not in live:
            raise StopAndAsk(f"{label}: no live origin for {name!r} (known: {', '.join(sorted(live))})")
        c, v = np.asarray(cached[name], float), np.asarray(live[name], float)
        d = c - v
        if c.shape != v.shape or np.abs(d).max() > tol:
            raise StopAndAsk(f"{label}: the {name} origin is {np.round(c, 6).tolist()} mm there and {np.round(v, 6).tolist()} mm in the live registration "
                             f"(difference {np.round(d, 6).tolist()} mm, limit {tol:g} mm per coordinate): it was built on another registration. "
                             "Rebuild it (`fy envelope build`, `fy envelope hip`) before this generator runs.")
