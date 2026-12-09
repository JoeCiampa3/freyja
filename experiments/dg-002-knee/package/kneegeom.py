"""dg-002-knee: envelope geometry around the right knee. Nothing here writes a file.

Frames (data/envelope/thigh_R.yaml): the thigh frame has its origin at the hip joint centre, x anterior, y left, z up; the knee joint centre (KJC)
is at z = -thigh length; the shank frame is parallel with its origin at the KJC. The knee axis is the line through the KJC along y. Flexion by
phi turns a shank-fixed point about that axis so that the foot goes back: p_thigh = KJC + R_y(phi) p_shank.

`Segment.signed_distance` (tools/envelope/field.py) is the distance to the skin, positive inside; "t = 5 mm" means signed distance >= 5.

The envelope describes the zero pose. For a flexed knee this module uses one stated rule and nothing else:
    a point above the KJC plane of the thigh is measured in the thigh; a point below the shank's own top plane (turned with the shank) is
    measured in the shank; a point in both takes the larger value (as the oracle's union does); a point in neither, which is the wedge that
    opens at the front of a flexed knee, is turned about the knee axis back to the thigh's KJC plane and measured there (the skin over the
    front of the flexed knee is taken as the KJC section swept about the axis) [est.: the mesh has no flexed pose].
At zero flexion the rule is the oracle's union of the two segments (tools/envelope/oracle.clearance_union) and no wedge exists.
"""
from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))

SHELL_MM = 5.0


@lru_cache(maxsize=1)
def segments(cache_dir: str = ""):
    from envelope import field
    cache = Path(cache_dir) if cache_dir else ROOT / "data" / "envelope" / "cache"
    thigh, shank = field.Segment.load(cache / "thigh_R.npz"), field.Segment.load(cache / "shank_R.npz")
    return thigh, shank


def kjc() -> np.ndarray:
    thigh, shank = segments()
    return np.array(shank.meta["origin_xyz"], float) - np.array(thigh.meta["origin_xyz"], float)


def rot_y(deg: float) -> np.ndarray:
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def shank_to_thigh(p_shank, flex_deg: float) -> np.ndarray:
    return np.atleast_2d(p_shank) @ rot_y(flex_deg).T + kjc()


def knee_sd(p_thigh, flex_deg: float = 0.0) -> np.ndarray:
    """Signed distance to the skin (mm, positive inside) of points given in the thigh frame, with the knee flexed by flex_deg (module docstring)."""
    thigh, shank = segments()
    p = np.atleast_2d(np.asarray(p_thigh, float))
    k = kjc()
    rel = p - k
    ps = rel @ rot_y(flex_deg)            # R^T applied: the same points in the shank frame
    in_thigh, in_shank = rel[:, 2] >= 0.0, ps[:, 2] <= 0.0
    sd_t, sd_s = thigh.signed_distance(p), shank.signed_distance(ps)
    out = np.where(in_thigh & in_shank, np.maximum(sd_t, sd_s), np.where(in_thigh, sd_t, sd_s))
    wedge = ~in_thigh & ~in_shank
    if wedge.any():
        r = np.hypot(rel[wedge, 0], rel[wedge, 2])
        swept = np.column_stack([r, rel[wedge, 1], np.zeros(wedge.sum())]) + k
        out[wedge] = thigh.signed_distance(swept)
    return out


def polar(r, beta_deg, y) -> np.ndarray:
    """Thigh-frame points at radius r from the knee axis, direction beta from anterior (+x) toward distal (-z), at lateral position y."""
    r, b, y = np.broadcast_arrays(np.asarray(r, float), np.radians(np.asarray(beta_deg, float)), np.asarray(y, float))
    return np.column_stack([(r * np.cos(b)).ravel(), y.ravel(), (-r * np.sin(b)).ravel()]) + kjc()


def radial_room(beta_deg: float, flex_deg: float, y_lo: float, y_hi: float, shell: float = SHELL_MM, step: float = 0.25, reach: float = 90.0) -> float:
    """The largest radius from the knee axis, in direction beta, at which every point of the lateral band y_lo..y_hi (and every smaller radius)
    keeps signed distance >= shell."""
    rs = np.arange(0.0, reach + 1e-9, step)
    ys = np.arange(y_lo, y_hi + 1e-9, 2.0)
    R, Y = np.meshgrid(rs, ys, indexing="ij")
    sd = knee_sd(polar(R, beta_deg, Y), flex_deg).reshape(R.shape)
    ok = (sd >= shell).all(axis=1)
    bad = np.flatnonzero(~ok)
    return float(rs[-1]) if len(bad) == 0 else float(rs[bad[0] - 1]) if bad[0] > 0 else 0.0


def housing(m: dict) -> tuple:
    """(outer diameter, length) in mm of a housed frameless kit or of an integrated unit as the catalog gives it. [est.] allowances for a kit: 3 mm
    of wall on an inrunner's stator, 5 mm (gap and wall) around an outrunner's rotor, 24 mm of length for two bearings and end caps."""
    if not m["gearless"]:
        return m["od_mm"], m["length_mm"]
    wall = 5.0 if "outrunner" in m["category"] else 3.0
    return m["od_mm"] + 2.0 * wall, m["length_mm"] + 24.0


def thigh_cyl_margins(od: float, length: float, poses) -> np.ndarray:
    """Oracle margins (tools/envelope/oracle.clearance on thigh_R, mm, one per pose) of a cylinder whose own axis is its local z. Poses are
    [tx, ty, tz, rx, ry, rz] in the thigh frame, degrees; a point beyond the thigh's slab makes the pose's margin -inf."""
    from envelope import oracle
    thigh, _ = segments()
    out = oracle.clearance(thigh, [{"type": "cylinder", "diameter": od, "length": length, "name": "cyl"}], np.atleast_2d(poses))
    m = np.array(out["margins_mm"], float)
    m[np.array(out["slab_overruns_mm"]) > 1e-9] = -np.inf
    return m
