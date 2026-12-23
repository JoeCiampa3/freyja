"""cases.py (dg-015): the spine base's two bend drives placed together with the room kept free at each hip joint, with each lever of the
goal moved one at a time. The answer to "how far does it miss, and what is the smallest change".

The hips are taken at their least: only the joint's own room (a ball at each hip centre) stays in the pelvis, every hip motor is elsewhere.
So a miss here is a miss for every hip concept, and a fit here is room a hip concept may then spend.

Each drive is drawn as a flat cable stage, every part in one plane, so its path from motor to shaft is two straight rope runs and nothing
is assumed:
    forward-back   the shaft across the body with its tendon disc and two bearings; a pulley arc of radius 20 n + 2 mm (dg-012's rule: a
                   20 mm cable radius on the motor's drum and a 2 mm rim), 32 mm wide for three 3.18 mm cables; one AKE90-8 with its plate,
                   drum and outboard bearing, its axis across the body, at a centre distance d from the shaft in the direction theta.
    side           the shaft fore and aft (memo 137's tilt) with its tendon disc and bearings; a pulley arc of radius 67.5 mm (3:1 on a
                   22.5 mm drum), 24 mm wide; one AKH70-48 with its plate and drum (Joe's lead of 2026-12-23), its axis along the shaft.
A pulley arc is the rim the cables lie on over the stroke and 10 deg past it at each end [design]; what it sweeps is that arc turned through
the stroke. Memo 148 placed a half disc.

Rules: roomfield.py's field (skin at every hip pose, column over its bends, the chest's lower face, fall rooms), the joint rooms, the
pelvis's floor, and 5 mm between parts of different sets. Tool room is not asked here (it can only make a miss larger).

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/cases.py
Writes package/data/cases.json and package/figures/case-*.png.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402

PKG = f.PKG
POSES = {   # shaft points in E: (forward-back shaft, side shaft)
    "high (memo 137, bearings 60 apart)": ((-47.7, 0.0, -54.2), (22.8, 0.0, -66.9)),
    "low (memo 148, bearings 30 apart)": ((-53.3, 0.0, -70.1), (9.8, 0.0, -74.0)),
}
SIDE_AXIS = np.array([0.93, 0.0, -0.36]) / np.linalg.norm([0.93, 0.0, -0.36])        # bodyplan/placement.yaml spine-side-motor tilt
FE_STROKE, SIDE_STROKE, PAST = 49.3 + 17.1, 45.0, 10.0                                # deg (memo 147's strokes); PAST [design]
Y = np.array([0.0, 1.0, 0.0])


def box(name, link, centre, axis, along, half):
    """A box whose thickness (half[2]) is along `axis` and whose length (half[0]) is along `along` (a direction across the axis)."""
    p = f.Part(name, link, {"type": "box", "half": list(half)}, centre, axis=tuple(axis))
    e0, e1 = p.R[:, 0], p.R[:, 1]
    spin = np.degrees(np.arctan2(np.dot(along, e1), np.dot(along, e0)))
    return f.Part(name, link, {"type": "box", "half": list(half)}, centre, axis=tuple(axis), spin=float(spin))


def cyl(name, at, axis, d, L):
    return f.Part(name, "pelvis", {"type": "cylinder", "diameter": d, "length": L}, at, axis=tuple(axis), mirror=False)


def fan(prefix, hub, axis, u, v, mid_deg, half_deg, R, thick, n=8):
    """The room a pulley arc sweeps: n wedges of boxes about `axis` at `hub`, from mid - half to mid + half, in the plane of u and v."""
    out = []
    step = 2 * half_deg / n
    for i in range(n):
        a = np.radians(mid_deg - half_deg + (i + 0.5) * step)
        dirn = np.cos(a) * u + np.sin(a) * v
        w_out = R * np.tan(np.radians(step / 2))
        out.append(box(f"{prefix}.arc{i}", "pelvis", hub + dirn * R * 0.75, axis, dirn, (R * 0.25, w_out, thick / 2)))
        out.append(box(f"{prefix}.web{i}", "pelvis", hub + dirn * R * 0.25, axis, dirn, (R * 0.25, w_out / 2 + 2.0, thick / 2)))
    for p in out:
        p.mirror = False
    return out


def fe_set(shaft, n, theta_deg, y0, extra=3.0):
    """The forward-back drive: every part in E. theta: the direction from the shaft to the motor in the sagittal plane (0 forward, 90 up)."""
    S = np.array(shaft, float) + y0 * Y
    R = 20.0 * n + 2.0
    d = max(R + 22.0 + extra, 56.75 + 47.4 + f.CLEAR)                  # drum beside the rim; the plate clear of the tendon disc
    ux, uz = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    a = np.radians(theta_deg)
    Mc = S + d * (np.cos(a) * ux + np.sin(a) * uz)
    half = (FE_STROKE + 2 * PAST) / 2 + FE_STROKE / 2
    parts = [cyl("fe.shaft", S, Y, 25, 105), cyl("fe.tendon-disc", S - 17 * Y, Y, 94.8, 30),
             cyl("fe.bearing-a", S - 42.5 * Y, Y, 62, 17), cyl("fe.bearing-b", S + 42.5 * Y, Y, 62, 17)]
    parts += fan("fe", S + 16 * Y, Y, ux, uz, theta_deg, half, R, 32.0)
    parts += [cyl("fe.drum", Mc + 16 * Y, Y, 44, 32), cyl("fe.outboard", Mc + 36.5 * Y, Y, 42, 9),
              cyl("fe.plate", Mc - 3 * Y, Y, 113.5, 6), cyl("fe.can", Mc - 27.75 * Y, Y, 107.5, 43.5)]
    return parts, {"motor_centre": [round(float(v), 1) for v in Mc], "pulley_radius_mm": R, "centre_distance_mm": round(d, 1)}


def side_set(shaft, psi_deg, end, R=67.5, extra=3.0):
    """The side drive. psi: the direction from the shaft to the motor in the plane across the shaft (0 toward her left, 90 up)."""
    S = np.array(shaft, float)
    ax = SIDE_AXIS
    u = Y
    v = np.cross(ax, u)
    v = v / np.linalg.norm(v) * (1 if np.cross(ax, u)[2] > 0 else -1)
    a = np.radians(psi_deg)
    d = R + 22.5 + extra
    s0 = 34.0 * end                                                    # the pulley at the front (+1) or the rear (-1) end of the shaft
    Mc = S + d * (np.cos(a) * u + np.sin(a) * v)
    half = (SIDE_STROKE + 2 * PAST) / 2 + SIDE_STROKE / 2
    parts = [cyl("side.shaft", S, ax, 25, 110), cyl("side.tendon-disc", S, ax, 70.7, 20),
             cyl("side.bearing-a", S - 19 * ax, ax, 52, 15), cyl("side.bearing-b", S + 19 * ax, ax, 52, 15)]
    parts += fan("side", S + s0 * ax, ax, u, v, psi_deg, half, R, 24.0, n=6)
    parts += [cyl("side.drum", Mc + s0 * ax, ax, 45, 24), cyl("side.plate", Mc + (s0 - end * 15) * ax, ax, 96, 6),
              cyl("side.can", Mc + (s0 - end * (18 + 40.75)) * ax, ax, 90, 81.5)]
    return parts, {"motor_centre": [round(float(v), 1) for v in Mc], "pulley_radius_mm": R, "centre_distance_mm": d}


BAND_T = 3.2                    # mm: the band's thickness on the arc (three 3.18 mm cables side by side)
SELF_GAP = 1.0                  # mm kept between a drive's own screw, motor and belt and its shaft set [design]


def _screw_place(R, at, r_bearing, r_wheel=None):
    """Where the screw's 40 x 40 box sits against the band's line, which is tangent to the arc at radius R + BAND_T / 2.
    "radial": outside the arc, its inner face on the band (the carriage clamps the band on that face). With the arc beside the tendon
    wheel the box is moved 12 mm along the shaft, clear of the wheel's side; with the arc cut into the wheel (r_wheel given) it sits
    outside the wheel's rim instead. "beside": level with the band's line but past the arc along the shaft, over the bearing, which it
    must clear. Returns (how far the box centre is outside radius R, how far along the shaft from the arc's middle, the distance from
    the band's line to the screw's axis: the arm of the moment the carriage's guide has to carry)."""
    if at == "radial":
        dr, dy = (20.0 + BAND_T, 12.0) if r_wheel is None else (max(20.0 + BAND_T, r_wheel + SELF_GAP + 20.0 - R), 0.0)
    else:
        dr, dy = max(BAND_T / 2, r_bearing + SELF_GAP + 20.0 - R), 30.0
    return dr, dy, float(np.hypot(dr - BAND_T / 2, dy))


def fe_band(shaft, beta_deg, y0, e, m, R=50.0, motor=(80.0, 48.0), at="radial", arc="separate"):
    """The forward-back drive as a screw lying along a tangent of a small arc on the shaft, two bands (or cable sets) from its carriage onto
    the arc, one for each way, and the motor beside the screw on a toothed belt or in line with it. beta: the direction from the shaft to
    the tangent point. e: the end of the screw the motor is at (+1: the forward-bend end). m: where the motor lies ("out": beside the
    screw, away from the shaft; "left", "right": beside it, along the shaft; "inline": on the screw's own axis past that end).
    at: where the screw sits against the band's line (see _screw_place).
    The two bands leave the same tangent point in opposite directions and wrap opposite ways, so they share one groove width (18 mm for
    three 3.18 mm cables). The shaft set, along the shaft, arc "separate": a needle bearing of 38 x 20 (NKI 25/20 size; its rating is not
    in the project's sources), the tendon wheel (94.8 across, 34 wide), the drive arc (18 wide) and the second bearing, 100 mm in all
    [design]. arc "shared": the arc cut into the tendon wheel's own width, 80 mm in all; whether the band and the tendon sectors can
    share that wheel is not drawn, so this set is a lower bound on size, not a design."""
    S = np.array(shaft, float) + y0 * Y
    ux, uz = np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    b = np.radians(beta_deg)
    nvec = np.cos(b) * ux + np.sin(b) * uz
    t = np.cross(Y, nvec)                                              # the carriage's travel for a forward bend (shaft turning about +y)
    stroke = np.radians(FE_STROKE) * R
    L = stroke + 70.0                                                  # carriage 40 and a bearing block at each end [design]
    half = (FE_STROKE + 2 * PAST) / 2 + FE_STROKE / 2
    if arc == "separate":
        ya = 26.0                                                      # the arc's middle along the shaft: wheel to 17, arc 17 to 35
        parts = [cyl("fe.shaft", S + 9 * Y, Y, 25, 100), cyl("fe.wheel", S, Y, 94.8, 34),
                 cyl("fe.bearing-a", S - 29 * Y, Y, 38, 20), cyl("fe.bearing-b", S + 47 * Y, Y, 38, 20)]
        dr, dy, arm = _screw_place(R, at, 19.0)
    else:
        ya = 8.0                                                       # the arc inside the wheel's width, at its +y side
        parts = [cyl("fe.shaft", S, Y, 25, 80), cyl("fe.wheel", S, Y, 94.8, 34),
                 cyl("fe.bearing-a", S - 29 * Y, Y, 38, 20), cyl("fe.bearing-b", S + 29 * Y, Y, 38, 20)]
        dr, dy, arm = _screw_place(R, at, 19.0, r_wheel=47.4)
    parts += fan("fe", S + ya * Y, Y, ux, uz, beta_deg, half, R, 18.0, n=6)
    mid = S + (ya + dy) * Y + (R + dr) * nvec + t * np.radians((49.3 - 17.1) / 2) * R
    scr = box("fe.screw", "pelvis", mid, Y, t, (L / 2, 20.0, 20.0))
    scr.mirror = False
    parts.append(scr)
    if m == "inline":
        mc = mid + e * t * (L / 2 + 8.0 + motor[1] / 2)                # a coupling of 8 mm [design]
        parts.append(cyl("fe.motor", mc, t, motor[0], motor[1]))
    else:
        off = {"out": nvec, "left": Y, "right": -Y}[m] * (motor[0] / 2 + 20.0 + f.CLEAR)
        mc = mid + e * t * (L / 2 - motor[1] / 2) + off
        belt = box("fe.belt", "pelvis", mid + e * t * (L / 2 + 6.0) + off / 2, t, off, (np.linalg.norm(off) / 2 + 20.0, 20.0, 6.0))
        belt.mirror = False
        parts += [belt, cyl("fe.motor", mc, t, motor[0], motor[1])]
    return parts, {"arc_radius_mm": R, "screw_stroke_mm": round(float(stroke), 1), "screw_unit_length_mm": round(float(L), 1),
                   "motor_centre": [round(float(v), 1) for v in mc], "motor_where": m, "motor_end": int(e), "screw_at": at,
                   "arc": arc, "band_line_to_screw_axis_mm": round(arm, 1)}


def side_band(shaft, psi_deg, end, e, m, R=45.0, motor=(80.0, 30.0), at="radial"):
    """The side drive the same way: a tangent screw across the shaft, in the plane of an arc at one end of the shaft."""
    S = np.array(shaft, float)
    ax = SIDE_AXIS
    u = Y
    v = np.cross(ax, u)
    v = v / np.linalg.norm(v)
    a = np.radians(psi_deg)
    nvec = np.cos(a) * u + np.sin(a) * v
    t = np.cross(ax, nvec)
    stroke = np.radians(SIDE_STROKE) * R
    L = stroke + 70.0
    s0 = 37.0 * end                                                    # disc to 10, bearing 11.5 to 26.5, arc 28 to 46
    dr, dy, arm = _screw_place(R, at, 26.0 if at == "radial" else 12.5)
    mid = S + (s0 + dy * end) * ax + (R + dr) * nvec
    half = (SIDE_STROKE + 2 * PAST) / 2 + SIDE_STROKE / 2
    parts = [cyl("side.shaft", S, ax, 25, 110), cyl("side.tendon-disc", S, ax, 70.7, 20),
             cyl("side.bearing-a", S - 19 * ax, ax, 52, 15), cyl("side.bearing-b", S + 19 * ax, ax, 52, 15)]
    parts += fan("side", S + s0 * ax, ax, u, v, psi_deg, half, R, 18.0, n=6)
    scr = box("side.screw", "pelvis", mid, ax, t, (L / 2, 20.0, 20.0))
    scr.mirror = False
    parts.append(scr)
    if m == "inline":
        mc = mid + e * t * (L / 2 + 8.0 + motor[1] / 2)
        parts.append(cyl("side.motor", mc, t, motor[0], motor[1]))
    else:
        off = {"out": nvec, "fore": ax, "aft": -ax}[m] * (motor[0] / 2 + 20.0 + f.CLEAR)
        mc = mid + e * t * (L / 2 - motor[1] / 2) + off
        belt = box("side.belt", "pelvis", mid + e * t * (L / 2 + 6.0) + off / 2, t, off, (np.linalg.norm(off) / 2 + 20.0, 20.0, 6.0))
        belt.mirror = False
        parts += [belt, cyl("side.motor", mc, t, motor[0], motor[1])]
    return parts, {"arc_radius_mm": R, "screw_stroke_mm": round(float(stroke), 1), "screw_unit_length_mm": round(float(L), 1),
                   "motor_centre": [round(float(v), 1) for v in mc], "motor_where": m, "motor_end": int(e), "arc_end": "front" if end > 0 else "rear",
                   "screw_at": at, "band_line_to_screw_axis_mm": round(arm, 1)}


def self_gap(parts):
    """The smallest gap between a drive's own screw, motor and belt and its shaft, wheel and bearings (the arc's own swept wedges are left
    out: the band runs on them and on the carriage's face). A layout counts only when this is SELF_GAP or more."""
    mov = [p for p in parts if p.name.split(".")[1] in ("screw", "motor", "belt")]
    fix = [p for p in parts if p.name.split(".")[1] in ("shaft", "wheel", "tendon-disc", "bearing-a", "bearing-b")]
    g = np.inf
    for a in mov:
        sa = surf(a)
        for b_ in fix:
            g = min(g, float(b_.sdf(sa).min()), float(a.sdf(surf(b_)).min()))
    return g


def best_band(kind, shaft, F, r_ball, floor_mode, Rs, ms, step=15, y0s=(0,), motor=None, ats=("radial", "beside"), arc="separate"):
    """The best layout of one tangent-screw drive alone in the room: (slack, binding part and rule, the layout's settings, parts), over
    the tangent point's direction, the motor's end and place, the arc radius and the screw's place. Layouts whose own parts touch
    are left out."""
    best = (-np.inf, ("", ""), None, None)
    if kind == "fe":
        grid = itertools.product(Rs, ats, ms, range(0, 360, step), y0s, (1, -1))
    else:
        grid = itertools.product(Rs, ats, ms, range(0, 360, step), (1, -1), (1, -1))
    for R, at, m, ang, q, e in grid:
        if kind == "fe":
            parts, info = fe_band(shaft, ang, q, e, m, R=R, at=at, arc=arc, **({"motor": motor} if motor else {}))
            info = dict(beta_deg=ang, y0_mm=q, **info)
        else:
            parts, info = side_band(shaft, ang, q, e, m, R=R, at=at, **({"motor": motor} if motor else {}))
            info = dict(psi_deg=ang, end=q, **info)
        mm = room(parts, F, r_ball, floor_mode, bound=best[0])
        if mm[0] > best[0] and self_gap(parts) >= SELF_GAP:
            best = (mm[0], mm[1:], info, parts)
    return best


def solve_band(F, pose, r_ball, floor_mode, fe_motor=(80.0, 48.0), side_motor=(80.0, 30.0), fe_R=50.0, side_R=45.0):
    """Both tangent-screw drives at one shaft pose: each alone, then together (the 40 best layouts of each joined, a weak search)."""
    fe_shaft, side_shaft = POSES[pose]
    fes, sds = [], []
    for at, be, y0, e, m in itertools.product(("radial", "beside"), range(0, 360, 15), (-8, 0, 8), (1, -1), ("out", "left", "right", "inline")):
        parts, info = fe_band(fe_shaft, be, y0, e, m, R=fe_R, motor=fe_motor, at=at)
        mm = room(parts, F, r_ball, floor_mode)
        if mm[0] > -40 and self_gap(parts) >= SELF_GAP:
            fes.append((mm[0], dict(beta_deg=be, y0_mm=y0, **info), parts, mm))
    for at, psi, end, e, m in itertools.product(("radial", "beside"), range(0, 360, 15), (1, -1), (1, -1), ("out", "fore", "aft", "inline")):
        parts, info = side_band(side_shaft, psi, end, e, m, R=side_R, motor=side_motor, at=at)
        mm = room(parts, F, r_ball, floor_mode)
        if mm[0] > -40 and self_gap(parts) >= SELF_GAP:
            sds.append((mm[0], dict(psi_deg=psi, **info), parts, mm))
    fes.sort(key=lambda q: -q[0])
    sds.sort(key=lambda q: -q[0])
    out = {"fe_alone": {"slack_mm": round(fes[0][0], 1), "binds": list(fes[0][3][1:]), **fes[0][1]},
           "side_alone": {"slack_mm": round(sds[0][0], 1), "binds": list(sds[0][3][1:]), **sds[0][1]}}
    best = (-np.inf, None, None, "")
    for a in fes[:40]:
        for b in sds[:40]:
            cap = min(a[0], b[0])
            if cap <= best[0]:
                continue
            g = between(a[2], b[2])
            sl = min(cap, g[0])
            if sl > best[0]:
                best = (sl, a, b, g[1] if g[0] < cap else (a[3][1] + " in " + a[3][2] if a[0] < b[0] else b[3][1] + " in " + b[3][2]))
    sl, a, b, why = best
    out["both"] = {"slack_mm": round(float(sl), 1), "binds": why, "fe": a[1], "side": b[1]}
    return out, a[2] + b[2]


def room(parts, F, r_ball, floor_mode, bound=-np.inf):
    """(the smallest margin of the parts in the room, the part and the rule that bind). bound: a search's best so far; the count stops
    as soon as the margin is at or under it (the value returned is then only known to be no better than the bound)."""
    worst = (np.inf, "", "")
    for p in sorted(parts, key=lambda q: 0 if q.name.endswith(("motor", "screw", "belt")) else 1):
        S = surf(p)
        for rule, v in (("room", rf.sample(F, S).min()), ("hip joint room", rf.ball(S, r_ball).min()), ("floor", rf.floor(S, floor_mode).min())):
            if v < worst[0]:
                worst = (float(v), p.name, rule)
        if worst[0] <= bound:
            return worst
    return worst


def surf(p):
    if getattr(p, "_S", None) is None:
        p._S = p.surface()
    return p._S


def between(A, B):
    """The smallest gap between two sets, less the clearance."""
    best = (np.inf, "")
    SA = [(p, surf(p)) for p in A]
    SB = [(p, surf(p)) for p in B]
    for (a, sa), (b, sb) in itertools.product(SA, SB):
        if np.linalg.norm(a.at - b.at) - a.reach() - b.reach() > 30:
            continue
        d = min(b.sdf(sa).min(), a.sdf(sb).min()) - f.CLEAR
        if d < best[0]:
            best = (float(d), f"{a.name} | {b.name}")
    return best


def solve(F, pose, n, r_ball, floor_mode, side=True):
    fe_shaft, side_shaft = POSES[pose]
    fes = []
    for th, y0 in itertools.product(range(0, 360, 10), (-12, -6, 0, 6, 12)):
        parts, info = fe_set(fe_shaft, n, th, y0)
        m = room(parts, F, r_ball, floor_mode)
        fes.append((m[0], th, y0, parts, info, m))
    fes.sort(key=lambda t: -t[0])
    out = {"fe_alone": {"slack_mm": round(fes[0][0], 1), "theta_deg": fes[0][1], "y0_mm": fes[0][2], "binds": list(fes[0][5][1:]), **fes[0][4]}}
    if not side:
        return out, fes[0][3]
    sds = []
    for psi, end in itertools.product(range(0, 360, 10), (1, -1)):
        parts, info = side_set(side_shaft, psi, end)
        m = room(parts, F, r_ball, floor_mode)
        sds.append((m[0], psi, end, parts, info, m))
    sds.sort(key=lambda t: -t[0])
    out["side_alone"] = {"slack_mm": round(sds[0][0], 1), "psi_deg": sds[0][1], "pulley_end": "front" if sds[0][2] > 0 else "rear",
                         "binds": list(sds[0][5][1:]), **sds[0][4]}
    best = (-np.inf, None, None, "")
    for a in fes[:60]:
        for b in sds[:30]:
            cap = min(a[0], b[0])
            if cap <= best[0]:
                continue
            g = between(a[3], b[3])
            s = min(cap, g[0])
            if s > best[0]:
                best = (s, a, b, g[1] if g[0] < cap else (a[5][1] + " in " + a[5][2] if a[0] < b[0] else b[5][1] + " in " + b[5][2]))
    s, a, b, why = best
    out["both"] = {"slack_mm": round(float(s), 1), "binds": why, "fe": {"theta_deg": a[1], "y0_mm": a[2], **a[4]},
                   "side": {"psi_deg": b[1], "pulley_end": "front" if b[2] > 0 else "rear", **b[4]}}
    return out, a[3] + b[3]


def _band_job(job):
    name, kw = job
    return solve_band(rf.cached()["M"], **kw)[0]


COLOURS = {"fe": "#c0392b", "side": "#2874a6", "hip": "#7f8c8d"}


def draw(parts, w, r_ball, out, title):
    balls = [f.Part("hip.joint-room", "pelvis", {"type": "capsule", "radius": r_ball, "length": 0.2}, f.HJC, kind="sweep")] if r_ball > 0 else []
    c = f.Concept(title, parts + balls)
    f.picture(c, w, out, title, COLOURS, zlim=(-200, 150))


def main() -> int:
    w = f.World()
    F = rf.cached(w)["M"]
    doc = {"schema": "dg-015-cases/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/cases.py", "cases": {}}
    base = dict(pose="high (memo 137, bearings 60 apart)", n=5.65, r_ball=53.3, floor_mode="perineum")
    levers = {
        "as the rules stand (5.65:1, 53.3 mm joint rooms)": {},
        "the hip plane as the floor everywhere": {"floor_mode": "plane"},
        "shaft pair at memo 148's lower pose": {"pose": "low (memo 148, bearings 30 apart)"},
        "4:1 on the forward-back drive (needs the rule change put to Joe on 2026-12-23)": {"n": 4.0},
        "joint rooms 45 mm": {"r_ball": 45.0},
        "joint rooms 35 mm": {"r_ball": 35.0},
        "no joint rooms (a bound: nothing at the hips at all)": {"r_ball": 0.0},
        "4:1 and 45 mm joint rooms": {"n": 4.0, "r_ball": 45.0},
        "4:1 and no joint rooms": {"n": 4.0, "r_ball": 0.0},
    }
    only_bands = "--bands" in sys.argv
    if only_bands:
        doc = json.loads((PKG / "data/cases.json").read_text(encoding="utf-8"))
    for i, (name, ch) in enumerate({} if only_bands else levers.items()):
        kw = {**base, **ch}
        res, parts = solve(F, **kw)
        doc["cases"][name] = {"settings": {k: v for k, v in kw.items()}, **res}
        print(f"{name:80s} fe alone {res['fe_alone']['slack_mm']:+6.1f}  side alone {res['side_alone']['slack_mm']:+6.1f}  both {res['both']['slack_mm']:+6.1f}  ({res['both']['binds']})", flush=True)
        if i in (0, 3):
            draw(parts, w, kw["r_ball"], PKG / f"figures/case-{i}.png", f"{name}: slack {res['both']['slack_mm']:+.1f} mm")
    doc["band"] = {}
    bands = {
        "tangent screws, RO60 lite motors (two on forward-back, one on side), 53.3 mm joint rooms": dict(r_ball=53.3),
        "the same, 45 mm joint rooms": dict(r_ball=45.0),
        "the same, 35 mm joint rooms": dict(r_ball=35.0),
        "the same, no joint rooms": dict(r_ball=0.0),
        "the same, 53.3 mm, no floor under the pelvis but the skin": dict(r_ball=53.3, floor_mode="none"),
        "the same, 53.3 mm, hip plane as the floor everywhere": dict(r_ball=53.3, floor_mode="plane"),
        "the same, 53.3 mm, memo 148's lower shaft pose": dict(r_ball=53.3, pose="low (memo 148, bearings 30 apart)"),
        "tangent screws, one RI85 on each, 53.3 mm": dict(r_ball=53.3, fe_motor=(91.0, 56.0), side_motor=(91.0, 56.0)),
    }
    from multiprocessing import Pool
    jobs = [(name, {**dict(pose=base["pose"], r_ball=53.3, floor_mode="perineum"), **ch}) for name, ch in bands.items()]
    with Pool(4) as pool:
        results = pool.map(_band_job, jobs)
    for i, ((name, kw), res) in enumerate(zip(jobs, results)):
        doc["band"][name] = {"settings": {k: (list(v) if isinstance(v, tuple) else v) for k, v in kw.items()}, **res}
        print(f"{name:80s} fe alone {res['fe_alone']['slack_mm']:+6.1f}  side alone {res['side_alone']['slack_mm']:+6.1f}  both {res['both']['slack_mm']:+6.1f}  ({res['both']['binds']})", flush=True)
        if i in (0, 1, 2):
            fe_shaft, side_shaft = POSES[kw["pose"]]
            a, b = res["both"]["fe"], res["both"]["side"]
            parts = fe_band(fe_shaft, a["beta_deg"], a["y0_mm"], a["motor_end"], a["motor_where"], R=a["arc_radius_mm"], motor=kw.get("fe_motor", (80.0, 48.0)), at=a["screw_at"])[0] + \
                side_band(side_shaft, b["psi_deg"], 1 if b["arc_end"] == "front" else -1, b["motor_end"], b["motor_where"], R=b["arc_radius_mm"], motor=kw.get("side_motor", (80.0, 30.0)), at=b["screw_at"])[0]
            draw(parts, w, kw["r_ball"], PKG / f"figures/band-{i}.png", f"{name}: slack {res['both']['slack_mm']:+.1f} mm")
    (PKG / "data/cases.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
