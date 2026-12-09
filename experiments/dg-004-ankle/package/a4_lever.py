"""dg-004-ankle A4: frameless motors in the calf, each in line with a ball screw on a trunnion (adr-0035 `ballscrew_lever`), each driving a rod to a
pin on the foot behind (or beside) the ankle. Writes out/a4_lever.json and prints a summary.

Run: python experiments/dg-004-ankle/package/a4_lever.py     (needs data/envelope/cache/shank_R.npz and foot_R.npz; A4_WORKERS processes, default 4)

The knee's counterpart is experiments/dg-002-knee/package/a4_lever.py and a4_holdout.py; this script follows their rows, screw, life, bus-sag and
reference rules but imports nothing from that package (anklelib / anklegeom are this package's copies).

Kinematics (exact, 3-D). An actuator is the line from a trunnion P (fixed in the shank frame) to a pin A (fixed in the foot frame, carried by the
two hinges with anklegeom's convention A_s = AJC + R_y(-pf) R_x(ie) A_f). Its length l(pf, ie) = |A_s - P|; a screw of lead L turns the motor by
2 pi l / L, so the port Jacobian is J[k, h] = (2 pi / L_k) dl_k/dq_h, with analytic derivatives (tested against central differences).
SIGN CONVENTION: pf > 0 is dorsiflexion (toes up). For a pin behind the ankle axis the heel goes DOWN in dorsiflexion, so dl/dpf > 0:
LENGTHENING the actuator DORSIFLEXES, shortening plantarflexes. Push-off (a plantarflexion moment, negative in the model's sign) is therefore
carried with the rod in TENSION (an Achilles-like pull); a push on the heel pin dorsiflexes. The brief's statement "pushing the heel pin down
(actuator lengthening) plantarflexes" is contradicted by the model's hinge sign; the test asserts the geometric fact and the memo reports it.
Nut force F = tau / (dl/dq) (N, ideal, as the knee's element reports it): F > 0 compression (push), F < 0 tension.

Admissibility (numbers stored for each; t = 5 mm skin margin):
  B1 pin:    anklegeom.margin_foot at the pin centre >= pin radius + 5.
  B2 rod:    a capsule of the rod diameter (10 and 12 mm) from the screw tube's end to the pin keeps anklegeom.union_margin >= 5 over the pose set
             pf {-37,-30,-20,-10,0,10,20,27} x ie {-25,-12,0,12,17} ("full"); also reported: pf {-19,-10,0,10,22} at ie 0 ("reduced") and the full
             pf list at ie 0 ("ie0", a concept that locks inversion). GRID METHOD: union_margin on the rod axis at 1 mm less the rod radius (the
             field is a distance field, so this equals the surface minimum to the field's interpolation); the references are re-checked on the
             oracle's capsule surface sampling (1 mm) and both numbers are stored. Admission uses the 10 mm rod; the 12 mm rod is reported.
  B3 motor:  the housed motor (anklegeom.housing's [est.] allowances) as a cylinder centred at P with its axis on the actuator line, oracle margin
             on shank_R (tools/envelope/oracle.clearance, 1 mm) at pf/ie (0,0), (-37,-25), (-37,17), (27,-25), (27,17), (-62.1,0), (25,0), no slab
             overrun, and every point >= 42 mm from the knee axis (the knee concept's keep-out, a3_fit_survey). Speed-up: a body whose margin
             on anklegeom's 3 mm surface sample is below 4 mm keeps that screen value (`exact: false`; the sparser sample can only read high, so
             such a body cannot reach 5 mm on the oracle). The two 91 mm housed kits
             (RI80-v2, RI85-PH) are scored with their housed margin and ALSO bare (catalog dimensions), flagged `fit_basis: bare`.
  B4 tube:   the screw tube, 20 mm diameter (16 mm screw + wall [est.]), from the motor's lower face over stroke + 40 mm (nut [est.]), axis margin
             (union) less 10 >= 5 over the full pose set; and the tube's end stays >= ROD_END_MM [est.] from the pin centre at the shortest length.
             The stroke is the range of l over the full pose set, the model's pf range -62.1..25 at ie 0 and ie -25..36.2 at pf 0.
  B5 no dead centre: |dl/dpf| at ie 0 stays >= 20 % of its maximum over pf -62.1..25 (0.5 deg); the least ratio and where it occurs are stored.
  B6 (stacked pairs): the upper actuator's rod and screw tube clear the lower motor housing and screw tube by >= 2 mm at every pose of the full set.
             Segment-to-segment distance less both radii, i.e. each cylinder is taken as a capsule (conservative at the flat ends by up to its radius).

Rows: adr-0009 D3/D4 through anklelib (map_1dof / map_2dof, rows(), worst of the 1.4 and 1.6 m/s cases row by row), bases A and D. The screw:
eta 0.90 [est.] (sensitivity 0.85), its inertia a solid 16 x 200 mm steel shaft added at the port (the knee script's constants, [est.]).
Bus sag: both cited speeds x 0.90 (the knee's round-2 variant: [design], adr-0028 unwritten, scaling both speeds with voltage [est.]).
Screw life (knee rule): cubic-mean nut force weighted by screw revolutions at 1.4 m/s, 5e7 strides (adr-0019), u = F_m (revs/1e6)^(1/3) / Ca.
Ca is cited only for the 16 mm Steinmeyer 1416 at leads 4 and 5 mm (dg-002-knee/package/sources.md, the same data reused here); for leads 2,
2.5 and 3 mm no Ca is cited: the required Ca is reported and u_life is null ([source needed]).

C1 (concept A3, one actuator, pf only, ie locked or passive -> map_1dof): grid below. reference_D: among the admissible geometries (B1-B5,
full pose set) that pass every row on basis D at the bus sag, the lowest worst row on D at the sag; reference_A likewise on basis A at the sag.
If none passes, the lowest is reported with `passes: false`. The same picks on the ie-locked admissibility (B2 on the ie0 set) are reported too.
Holdout (dg-002 a4_holdout's split): subjects sorted, alternately in two groups; the reference rule is applied on one group's trials and the pick
is scored on the other's, both ways, for the motor of the overall reference_D and of the overall reference_A.
C2 (concept A4, two equal actuators, both hinges) and C3 (concept A5, the C1 reference plus a small drive to a lateral pin): stacked trunnions,
grid below; their motor fits are screened on anklegeom's 3 mm surface sample (shank_margins) and the selected geometry is re-checked on the
oracle. Per (pin offset, motor) one geometry is selected: among the fully admissible (incl. B6) the one with the largest pf lever of the worse
actuator; if none, the best compromise (largest least slack over the mm constraints, B1 and B5 required) with its binding constraint.
"""
from __future__ import annotations

import itertools
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import anklegeom as g
import anklelib as k

OUT = k.HERE / "out"
T5 = g.SHELL_MM
PRE = "cubemars-"

# ---- the screw (dg-002-knee/package/a4_lever.py and sources.md: Steinmeyer 1416, 16 mm, 3 circuits; reused unchanged)
SCREWS = {4.0: {"Ca_N": 8900.0, "C0a_N": 11400.0}, 5.0: {"Ca_N": 10100.0, "C0a_N": 12000.0}}
LEADS = (2.0, 2.5, 3.0, 4.0, 5.0)
SCREW_D_MM, SCREW_LEN_MM, STEEL = 16.0, 200.0, 7850.0          # [est.] the knee's solid-shaft inertia stand-in
J_SCREW = math.pi / 32.0 * STEEL * (SCREW_D_MM / 1000.0) ** 4 * (SCREW_LEN_MM / 1000.0)
ETA_SCREW, ETA_SENS = 0.90, 0.85                                # [est.]
LIFE_STRIDES = 5e7                                              # adr-0019
BUS_SAG = 0.90                                                  # [design] / [est.], the knee's round-2 variant
TUBE_D_MM, NUT_MM = 20.0, 40.0                                  # [est.] screw + wall; nut length allowance
ROD_END_MM = 20.0                                               # [est.] room from the tube's end to the pin centre (rod-end eye on an 8 mm pin)
RODS = (10.0, 12.0)
KNEE_R = 42.0                                                   # a3_fit_survey's knee keep-out
B5_RATIO, B6_GAP = 0.20, 2.0
AXIAL_GAP = 5.0

# ---- poses (degrees)
PF_SET = (-37.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 27.0)
IE_SET = (-25.0, -12.0, 0.0, 12.0, 17.0)
PF_RED = (-19.0, -10.0, 0.0, 10.0, 22.0)
POSES = [(p, i) for p in PF_SET for i in IE_SET] + [(-19.0, 0.0), (22.0, 0.0)]
I_FULL = [j for j, (p, i) in enumerate(POSES) if p in PF_SET and i in IE_SET]
I_RED = [POSES.index((p, 0.0)) for p in PF_RED]
I_IE0 = [POSES.index((p, 0.0)) for p in PF_SET]
PF_MODEL = (-62.1, 25.0)                                        # sim/models/freyja.xml ankle_pdflex_right
IE_MODEL = (-19.2, 36.2)                                        # ankle_ie_right
MOTOR_POSES = [(0.0, 0.0), (-37.0, -25.0), (-37.0, 17.0), (27.0, -25.0), (27.0, 17.0), (-62.1, 0.0), (25.0, 0.0)]
N_ANGLES = (-62.1, -37.0, -20.0, 0.0, 15.0, 25.0, 27.0)
DC_PF = np.radians(np.arange(PF_MODEL[0], PF_MODEL[1] + 1e-9, 0.5))
STROKE_POSES = POSES + [(float(p), 0.0) for p in np.arange(-62.0, 25.1, 1.0)] + [(-62.1, 0.0)] + \
    [(0.0, float(i)) for i in np.arange(-25.0, 36.3, 1.0)] + [(0.0, 36.2)]
WALK_PF = np.radians(np.arange(-37.0, 27.01, 0.5))

# ---- C1 grid
C1_MOTORS = ["ri75-ph-kv70-welded", "ri70-kv95", "ri60-kv120", "ri85-ph-kv85-welded", "ri80-v2-kv75"]
WIDE = ("ri85-ph-kv85-welded", "ri80-v2-kv75")                  # 91 mm housed: scored housed and bare, flagged
PIN_X = tuple(float(x) for x in range(-20, -45, -4))
PIN_Z = tuple(float(z) for z in range(10, -41, -5))
STATIONS = (75.0, 90.0, 105.0, 120.0, 135.0, 150.0, 160.0)
DXS = (-10.0, 0.0, 10.0)
PIN_R1 = 8.0

# ---- C2 / C3 grids
C2_MOTORS = ["ri75-ph-kv70-welded", "ri70-kv95", "ri60-kv120", "ri50-kv100"]
C2_YP = (8.0, 10.0, 12.0)
C2_PIN_R = (6.0, 8.0)
C2_X = tuple(float(x) for x in range(-12, -45, -4))
C2_Z = (10.0, 0.0, -10.0, -20.0, -30.0, -40.0)                 # coarsened from 5 to 10 mm
C2_UP_ST = (75.0, 90.0)
C2_OFF = (-10.0, 0.0, 10.0)                                     # trunnion (dx, dy) about the section's largest-circle centre
IE_SCALES = (0.0, 0.25, 0.5, 1.0)
C3_SMALL = ["ri50-kv100", "ri60-kv120"]
C3_OFF = (-12.0, -6.0, 0.0, 6.0, 12.0)
C3_Z = (10.0, 5.0, 0.0, -5.0, -10.0)

_MOTOR: dict = {}
_CYL: dict = {}
_LC: dict = {}


def rnd(x, nd=3):
    if isinstance(x, dict):
        return {str(a): rnd(b, nd) for a, b in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, nd) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (int, np.integer)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), nd) + 0.0
    if isinstance(x, np.ndarray):
        return rnd(x.tolist(), nd)
    return x


def fmt(v):
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return "-"
    if isinstance(v, (bool, np.bool_)):
        return "1" if v else "0"
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    return f"{float(v):.3g}" if abs(float(v)) < 10 else f"{float(v):.1f}"


def motor(eid: str) -> dict:
    if eid not in _MOTOR:
        _MOTOR[eid] = k.motor(PRE + eid)
    return _MOTOR[eid]


def sag(m: dict) -> dict:
    return dict(m, w_noload=m["w_noload"] * BUS_SAG, w_rated=m["w_rated"] * BUS_SAG)


def body(eid: str, bare=False) -> tuple:
    m = g.motor(PRE + eid)
    return (m["od_mm"], m["length_mm"]) if bare else g.housing(m)


def lc_centre(station: float) -> list:
    key = round(float(station), 1)
    if key not in _LC:
        _LC[key] = g.largest_circle(key)
    return _LC[key]["centre_mm"]


# ---------------------------------------------------------------------------------------------------------------- kinematics

def pin_shank(a_foot, pf, ie):
    """Pin position in the shank frame and its derivatives with respect to pf and ie (radians, broadcast). Returns (A, dA/dpf, dA/die), each (..., 3)."""
    ax, ay, az = (float(v) for v in a_foot)
    pf, ie = np.broadcast_arrays(np.asarray(pf, float), np.asarray(ie, float))
    ci, si, cp, sp = np.cos(ie), np.sin(ie), np.cos(pf), np.sin(pf)
    bx = np.full(pf.shape, ax)
    by, bz = ay * ci - az * si, ay * si + az * ci
    dby, dbz = -ay * si - az * ci, ay * ci - az * si
    zj = float(g.ajc()[2])
    A = np.stack([bx * cp - bz * sp, by, bx * sp + bz * cp + zj], axis=-1)
    dpf = np.stack([-bx * sp - bz * cp, np.zeros(pf.shape), bx * cp - bz * sp], axis=-1)
    die = np.stack([-dbz * sp, dby, dbz * cp], axis=-1)
    return A, dpf, die


def length_grad(P, a_foot, pf, ie):
    """l (mm) and dl/dpf, dl/die (mm/rad) of the actuator from trunnion P (shank frame) to the foot pin a_foot; pf, ie in radians."""
    A, dpf, die = pin_shank(a_foot, pf, ie)
    d = A - np.asarray(P, float)
    l = np.linalg.norm(d, axis=-1)
    return l, (d * dpf).sum(-1) / l, (d * die).sum(-1) / l


def jac_1dof(P, a_foot, lead):
    """map_1dof's jac: d(motor angle)/d(pf) at ie = 0, rad/rad."""
    return lambda q: 2.0 * math.pi / lead * length_grad(P, a_foot, q, 0.0)[1]


def jac_2dof(acts):
    """map_2dof's jac2: acts = [(P, a_foot, lead), (P, a_foot, lead)]; returns (..., 2, 2), J[k, h] = d(motor k angle)/d(hinge h)."""
    def f(qpf, qie):
        rows = []
        for P, a, lead in acts:
            _, dp, di = length_grad(P, a, qpf, qie)
            rows.append(np.stack([dp, di], axis=-1) * (2.0 * math.pi / lead))
        return np.stack(rows, axis=-2)
    return f


def direction(P, a_foot, pf_deg, ie_deg):
    A = pin_shank(a_foot, math.radians(pf_deg), math.radians(ie_deg))[0]
    d = A - np.asarray(P, float)
    return d / np.linalg.norm(d)


def euler_for(u) -> tuple:
    """(rx, ry) degrees such that the oracle's R = Rz Ry Rx maps local z onto the axis u (a cylinder is symmetric, so u and -u are the same)."""
    u = np.asarray(u, float)
    if u[2] < 0:
        u = -u
    return -math.degrees(math.asin(max(-1.0, min(1.0, u[1])))), math.degrees(math.atan2(u[0], u[2]))


def kin_summary(P, a_foot) -> dict:
    """Stroke and dead-centre numbers of one line (motor and lead independent)."""
    pf = np.radians([p for p, _ in STROKE_POSES])
    ie = np.radians([i for _, i in STROKE_POSES])
    l_all = length_grad(P, a_foot, pf, ie)[0]
    _, dl, _ = length_grad(P, a_foot, DC_PF, 0.0)
    a = np.abs(dl)
    j = int(np.argmin(a))
    sign_change = bool((np.sign(dl) != np.sign(dl[0])).any())
    lw = length_grad(P, a_foot, WALK_PF, 0.0)[0]
    lm = length_grad(P, a_foot, np.radians(np.arange(PF_MODEL[0], PF_MODEL[1] + 1e-9, 0.5)), 0.0)[0]
    l0, dl0, di0 = length_grad(P, a_foot, 0.0, 0.0)
    return {"stroke_mm": float(l_all.max() - l_all.min()), "l_min_mm": float(l_all.min()), "l_max_mm": float(l_all.max()),
            "stroke_walk_mm": float(lw.max() - lw.min()), "stroke_model_mm": float(lm.max() - lm.min()),
            "dc_ratio": 0.0 if sign_change else float(a.min() / a.max()), "dc_at_deg": float(np.degrees(DC_PF[j])), "sign_change": sign_change,
            "lever_pf_mm": float(dl0), "lever_ie_mm": float(di0), "l0_mm": float(l0)}


def line_profile(P, a_foot, step=1.0) -> list:
    """Per pose of POSES: (l, s, margin) with s the distance from P along the line (1 mm) and margin anklegeom.union_margin on the axis."""
    P = np.asarray(P, float)
    out = []
    for pf, ie in POSES:
        A = pin_shank(a_foot, math.radians(pf), math.radians(ie))[0]
        d = A - P
        l = float(np.linalg.norm(d))
        s = np.append(np.arange(0.0, l, step), l)
        pts = P + s[:, None] * (d / l)
        out.append((l, s, g.union_margin(pts, pf, ie)))
    return out


def segment_margins(prof, lm: float, tube_len: float) -> dict:
    """Per pose: least axis margin of the tube (s in [lm/2, lm/2 + tube]) and of the rod (s in [tube end, l]); and the rod-end room."""
    s0, s1 = lm / 2.0, lm / 2.0 + tube_len
    tube, rod, room = [], [], []
    for l, s, m in prof:
        tm = m[(s >= s0) & (s <= s1)]
        rm = m[s >= s1]
        tube.append(float(tm.min()) if len(tm) else np.inf)
        rod.append(float(rm.min()) if len(rm) else np.inf)
        room.append(l - s1)
    tube, rod = np.array(tube), np.array(rod)
    res = {"tube_mm": float(tube[I_FULL].min() - TUBE_D_MM / 2.0), "rod_end_room_mm": float(min(room) - ROD_END_MM)}
    for d in RODS:
        r = rod - d / 2.0
        res[f"rod{d:.0f}"] = {"full": float(r[I_FULL].min()), "reduced": float(r[I_RED].min()), "ie0": float(r[I_IE0].min()),
                              "worst_pose": list(POSES[I_FULL[int(np.argmin(r[I_FULL]))]])}
    return res


def cyl_points(od, length, step):
    key = (od, length, step)
    if key not in _CYL:
        _CYL[key] = g.cylinder_points(od, length, step)
    return _CYL[key]


def motor_fit(P, a_foot, od, length, exact=True) -> dict:
    """Housed (or bare) motor centred at P, axis on the actuator line, at MOTOR_POSES: least margin (oracle on shank_R, 1 mm; or the 3 mm screen),
    slab overrun, binding station, and the knee keep-out clearance (>= 0 clears). A slab overrun makes the margin -overrun."""
    poses = []
    for pf, ie in MOTOR_POSES:
        rx, ry = euler_for(direction(P, a_foot, pf, ie))
        poses.append([float(P[0]), float(P[1]), float(P[2]), rx, ry, 0.0])
    poses = np.array(poses)
    if exact:
        m, ov = g.shank_margins(cyl_points(od, length, 3.0), poses)       # screen: a body > 1 mm short of 5 mm on the 3 mm sample keeps its screen value
        if min(float(m.min()), -float(ov.max()) if ov.max() > 1e-9 else np.inf) < T5 - 1.0:
            exact = False
    if exact:
        from envelope import oracle
        o = oracle.clearance(g.segments()[0], [{"type": "cylinder", "diameter": od, "length": length, "name": "motor"}], poses)
        mg, over, st = o["margin_mm"], o["slab_overrun_mm"], o["station_mm"]
    else:
        m, ov = g.shank_margins(cyl_points(od, length, 3.0), poses)
        mg, over, st = float(m.min()), float(ov.max()), None
    kc = float(g.knee_clearance(cyl_points(od, length, 2.0 if exact else 3.0), poses, KNEE_R).min())
    eff = mg if over <= 1e-9 else min(mg, -over)
    return {"margin_mm": eff, "raw_margin_mm": mg, "slab_overrun_mm": over, "binding_station_mm": st, "knee_clearance_mm": kc, "exact": exact}


def capsule_check(P, a_foot, lm, tube_len, dia) -> dict:
    """The rod as the oracle's capsule surface sample (1 mm) from the tube's end to the pin, union_margin at every pose of POSES."""
    from envelope import oracle
    out = []
    for pf, ie in POSES:
        A = pin_shank(a_foot, math.radians(pf), math.radians(ie))[0]
        d = A - np.asarray(P, float)
        l = float(np.linalg.norm(d))
        u = d / l
        top = np.asarray(P, float) + u * (lm / 2.0 + tube_len)
        L = float(np.linalg.norm(A - top))
        pts = oracle.sample_shape({"type": "capsule", "diameter": dia, "length": L})
        z = np.array([0.0, 0.0, 1.0])
        kx = np.cross(z, u)
        s, c = np.linalg.norm(kx), float(z @ u)
        if s < 1e-12:
            R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
        else:
            kx = kx / s
            K = np.array([[0, -kx[2], kx[1]], [kx[2], 0, -kx[0]], [-kx[1], kx[0], 0]])
            R = np.eye(3) + s * K + (1 - c) * K @ K
        out.append(float(g.union_margin(pts @ R.T + (top + A) / 2.0, pf, ie).min()))
    out = np.array(out)
    return {"full": float(out[I_FULL].min()), "reduced": float(out[I_RED].min()), "ie0": float(out[I_IE0].min())}


def seg_seg(p1, q1, p2, q2):
    """Least distance between segments p1q1 and p2q2 (arrays (..., 3)), Ericson's clamped closed form."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e = (d1 * d1).sum(-1), (d2 * d2).sum(-1)
    b, c, f = (d1 * d2).sum(-1), (d1 * r).sum(-1), (d2 * r).sum(-1)
    den = a * e - b * b
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(den > 1e-9, np.clip((b * f - c * e) / den, 0.0, 1.0), 0.0)
        t = (b * s + f) / e
        s = np.where(t < 0.0, np.clip(-c / a, 0.0, 1.0), np.where(t > 1.0, np.clip((b - c) / a, 0.0, 1.0), s))
    t = np.clip(t, 0.0, 1.0)
    return np.linalg.norm(p1 + d1 * s[..., None] - (p2 + d2 * t[..., None]), axis=-1)


def segments_at_poses(P, a_foot, lm, tube_len):
    """Per pose of the full set: motor axis (P +- lm/2 u), tube (lm/2 .. lm/2 + tube), rod (tube end .. pin). Arrays (n, 3) each end."""
    P = np.asarray(P, float)
    mot0, mot1, tub1, pins = [], [], [], []
    for j in I_FULL:
        pf, ie = POSES[j]
        A = pin_shank(a_foot, math.radians(pf), math.radians(ie))[0]
        u = (A - P) / np.linalg.norm(A - P)
        mot0.append(P - u * lm / 2.0)
        mot1.append(P + u * lm / 2.0)
        tub1.append(P + u * (lm / 2.0 + tube_len))
        pins.append(A)
    return {"motor": (np.array(mot0), np.array(mot1)), "tube": (np.array(mot1), np.array(tub1)), "rod": (np.array(tub1), np.array(pins))}


def b6(up, lo, od_lo, rod_d=RODS[0]) -> dict:
    """Upper rod and tube against lower motor housing and tube: least clearance (mm) over the full pose set, capsule approximation."""
    pairs = {"rod_vs_motor": ("rod", rod_d / 2.0, "motor", od_lo / 2.0), "rod_vs_tube": ("rod", rod_d / 2.0, "tube", TUBE_D_MM / 2.0),
             "tube_vs_motor": ("tube", TUBE_D_MM / 2.0, "motor", od_lo / 2.0), "tube_vs_tube": ("tube", TUBE_D_MM / 2.0, "tube", TUBE_D_MM / 2.0)}
    out = {}
    for name, (a, ra, b_, rb) in pairs.items():
        out[name] = float((seg_seg(*up[a], *lo[b_]) - ra - rb).min())
    out["rod_vs_rod"] = float((seg_seg(*up["rod"], *lo["rod"]) - rod_d).min())
    out["min_mm"] = min(out[x] for x in pairs)
    return out


# ---------------------------------------------------------------------------------------------------------------- rows

_TR: dict = {}


def trials(group=None) -> dict:
    """{speed: trials}; group 0 / 1 = the holdout halves (subjects sorted, alternately)."""
    if group not in _TR:
        full = {sp: k._trials(sp) for sp in k.SIZING_SPEEDS}
        if group is None:
            _TR[None] = full
        else:
            subjects = sorted(set(full["1.4"]["subject"]) | set(full["1.6"]["subject"]))
            keep_s = set(subjects[group::2])
            _TR[group] = {sp: subset(tr, keep_s) for sp, tr in full.items()}
    return _TR[group]


def subset(tr: dict, subjects: set) -> dict:
    keep = np.array([s in subjects for s in tr["subject"]])
    return {key: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == keep.shape else v) for key, v in tr.items()}


def rows_1dof(m, basis, P, a_foot, lead, trs, eta=ETA_SCREW, cache=None) -> dict:
    per = {}
    for sp, tr in trs.items():
        key = (sp, id(tr["q_pf"]))
        if cache is not None and key in cache:
            dl = cache[key]
        else:
            dl = length_grad(P, a_foot, tr["q_pf"], 0.0)[1]
            if cache is not None:
                cache[key] = dl
        arr = 2.0 * math.pi / lead * dl
        per[sp] = k.rows(k.map_1dof(tr, basis, m, lambda q, arr=arr: arr, eta, J_SCREW), m)
    return k._combine(per)


def rows_task(args):
    """All motors x leads of one C1 geometry: worst u on A and D, nominal and (when the nominal passes) at the bus sag."""
    gi, P, a_foot, motors, group = args
    trs = trials(group)
    cache = {}
    out = []
    for eid in motors:
        m = motor(eid)
        ms = sag(m)
        for lead in LEADS:
            rec = {"gi": gi, "motor": eid, "lead": lead}
            for basis in ("A", "D"):
                r = rows_1dof(m, basis, P, a_foot, lead, trs, cache=cache)
                rec[basis], rec[basis + "_row"] = r["worst_u"], r["worst_row"]
                rec[basis + "_sag"] = rows_1dof(ms, basis, P, a_foot, lead, trs, cache=cache)["worst_u"] if r["worst_u"] <= 1.0 else None
            out.append(rec)
    return out


def life(tr, basis, P, a_foot, lead) -> dict:
    dl = length_grad(P, a_foot, tr["q_pf"], 0.0)[1] / 1000.0                 # m / rad
    F = k.tau_pf(tr, basis) / dl                                              # N, ideal; > 0 compression
    w = 2.0 * math.pi / (lead / 1000.0) * dl * tr["qd_pf"]                   # screw speed, rad/s
    Fm = k.cubic_mean(F, w, tr["T"])
    revs = float((np.abs(w) * (np.asarray(tr["T"]) / 100.0)[:, None]).sum(axis=1).mean() / (2.0 * math.pi))
    need = LIFE_STRIDES * revs
    ca_req = Fm * (need / 1e6) ** (1.0 / 3.0)
    Ca = SCREWS.get(lead, {}).get("Ca_N")
    return {"cubic_mean_force_n": Fm, "revs_per_stride": revs, "required_revs": need, "required_Ca_n": ca_req,
            "Ca_n": Ca, "u_life": None if Ca is None else ca_req / Ca, "Ca_source": "Steinmeyer 1416 (dg-002 sources.md)" if Ca else "[source needed]",
            "peak_force_p95_n": float(np.percentile(np.abs(F).max(axis=1), 95)), "peak_force_max_n": float(np.abs(F).max()),
            "max_tension_n": float(-F.min()), "max_compression_n": float(F.max())}


def ref_detail(eid, P, a_foot, lead, bare_flag=False) -> dict:
    """Full rows (with detail) of one C1 geometry for the references."""
    m = motor(eid)
    trs = trials()
    out = {}
    for basis in ("A", "D"):
        r = rows_1dof(m, basis, P, a_foot, lead, trs)
        rs = rows_1dof(sag(m), basis, P, a_foot, lead, trs)
        sens = rows_1dof(m, basis, P, a_foot, lead, trs, eta=ETA_SENS)
        out[basis] = {**{x: r[x] for x in k.ROWS}, "worst_row": r["worst_row"], "worst_u": r["worst_u"], "at_speed": r["at_speed"],
                      "at_bus_sag": {**{x: rs[x] for x in k.ROWS}, "worst_row": rs["worst_row"], "worst_u": rs["worst_u"]},
                      "eta_0.85_worst_u": sens["worst_u"], "life": life(trs["1.4"], basis, P, a_foot, lead),
                      "dissipation_w": {sp: d["dissipation_w"] for sp, d in r["detail"].items()},
                      "omega_max_over_noload": max(d["omega_max"] / d["omega_noload"] for d in r["detail"].values()),
                      "inertia_share_of_peak_p95": {sp: d["inertia_share_of_peak_p95"] for sp, d in r["detail"].items()}}
    N = {f"{a:g}": abs(2.0 * math.pi / lead * float(length_grad(P, a_foot, math.radians(a), 0.0)[1])) for a in N_ANGLES}
    out["N"] = N
    out["torque_at_T_rep_nm"] = {a: k.rep_torque(m) * n * ETA_SCREW for a, n in N.items()}
    out["torque_at_T_cont_nm"] = {a: m["T_cont"] * n * ETA_SCREW for a, n in N.items()}
    return out


# ---------------------------------------------------------------------------------------------------------------- C1 geometry

def c1_geom_task(args):
    gi, pin, P, station, dx = args
    kin = kin_summary(P, pin)
    rec = {"gi": gi, "pin": pin, "P": P, "station": station, "dx": dx, "kin": kin, "motors": {}}
    if kin["dc_ratio"] < B5_RATIO:
        return rec
    prof = line_profile(P, pin)
    tube_len = kin["stroke_mm"] + NUT_MM
    for eid in C1_MOTORS:
        od, lm = body(eid)
        fit = motor_fit(P, pin, od, lm)
        mr = {"housed": fit, **segment_margins(prof, lm, tube_len)}
        if eid in WIDE:
            bod, blm = body(eid, bare=True)
            mr["bare"] = motor_fit(P, pin, bod, blm)
        rec["motors"][eid] = mr
    return rec


def geom_ok(rec, eid, pose_set="full") -> tuple:
    """(admissible, fit_basis) of one C1 geometry for one motor; B1 was applied before the geometry was built."""
    if rec["kin"]["dc_ratio"] < B5_RATIO or eid not in rec["motors"]:
        return False, None
    mr = rec["motors"][eid]
    basis = "housed"
    fit = mr["housed"]
    if fit["margin_mm"] < T5 and eid in WIDE:
        basis, fit = "bare", mr["bare"]
    ok = (fit["margin_mm"] >= T5 and fit["knee_clearance_mm"] >= 0.0 and mr["tube_mm"] >= T5 and mr["rod_end_room_mm"] >= 0.0
          and mr["rod10"][pose_set] >= T5)
    return bool(ok), basis


# ---------------------------------------------------------------------------------------------------------------- stacked pairs (C2, C3)

def act_record(P, pin, eid, exact=False, prof=None, kin=None) -> dict:
    """Everything one actuator of a stacked pair needs: kinematics, margins, coarse or exact motor fit, its segments."""
    kin = kin or kin_summary(P, pin)
    od, lm = body(eid)
    tube_len = kin["stroke_mm"] + NUT_MM
    prof = prof if prof is not None else line_profile(P, pin)
    return {"P": list(map(float, P)), "pin": list(map(float, pin)), "motor": eid, "kin": kin, "od": od, "lm": lm, "tube_len": tube_len,
            "margins": segment_margins(prof, lm, tube_len), "fit": motor_fit(P, pin, od, lm, exact=exact),
            "segs": segments_at_poses(P, pin, lm, tube_len)}


def ie_dc(P, pin) -> float:
    """B5 for a drive meant for ie: least |dl/die| / max over ie -25..36.2 at pf 0."""
    _, _, di = length_grad(P, pin, 0.0, np.radians(np.arange(-25.0, 36.21, 0.5)))
    a = np.abs(di)
    return 0.0 if (np.sign(di) != np.sign(di[0])).any() else float(a.min() / a.max())


def pair_slacks(up, lo, pin_r, pin_margins, b6r, dc_kind=("pf", "pf")) -> dict:
    """Slack of every constraint of a stacked pair (>= 0 passes): mm constraints and the B5 ratios."""
    s = {}
    for tag, a, pm, kind in (("up", up, pin_margins[0], dc_kind[0]), ("lo", lo, pin_margins[1], dc_kind[1])):
        s[f"{tag}_pin"] = pm - (pin_r + T5)
        s[f"{tag}_rod10"] = a["margins"]["rod10"]["full"] - T5
        s[f"{tag}_tube"] = a["margins"]["tube_mm"] - T5
        s[f"{tag}_rod_end"] = a["margins"]["rod_end_room_mm"]
        s[f"{tag}_motor"] = a["fit"]["margin_mm"] - T5
        s[f"{tag}_knee"] = a["fit"]["knee_clearance_mm"]
        s[f"{tag}_dc"] = (a["kin"]["dc_ratio"] if kind == "pf" else a["ie_dc"]) - B5_RATIO
    s["b6"] = b6r["min_mm"] - B6_GAP
    return s


def slack_score(s) -> tuple:
    """(admissible, least mm slack, binding) with the pin and dead-centre constraints required for a compromise."""
    hard = [x for x in s if x.endswith("_pin") or x.endswith("_dc")]
    soft = [x for x in s if x not in hard]
    bind = min(soft, key=lambda x: s[x])
    hard_ok = all(s[x] >= 0 for x in hard)
    return hard_ok and s[bind] >= 0, (s[bind] if hard_ok else -1e3), bind


def lower_station(up, lo_lm) -> float:
    """The lower motor's centre: the upper's lower face + tube, 5 mm axial gap, half the lower motor; rounded up to 5 mm (the section cache)."""
    s = -up["P"][2] + up["lm"] / 2.0 + up["tube_len"] + AXIAL_GAP + lo_lm / 2.0
    return float(math.ceil(s / 5.0) * 5.0)


def c2_upper_task(args):
    """One upper line of C2 (pin pair, side, trunnion), each motor's coarse fit and margins."""
    key, pin, P = args
    kin = kin_summary(P, pin)
    prof = line_profile(P, pin)
    out = {}
    for eid in C2_MOTORS:
        out[eid] = act_record(P, pin, eid, prof=prof, kin=kin)
    return key, out


def c2_lower_task(args):
    key, pin, P, eid = args
    a = act_record(P, pin, eid)
    return key, a


def strip(a) -> dict:
    return {x: a[x] for x in ("P", "pin", "motor", "kin", "od", "lm", "tube_len", "margins", "fit") if x in a} | (
        {"ie_dc": a["ie_dc"]} if "ie_dc" in a else {})


def j_neutral(acts):
    return jac_2dof(acts)(np.array(0.0), np.array(0.0))


def hold_torques(acts, motors) -> dict:
    """At pf = ie = 0: the largest ie torque (pf torque 0) and pf torque (ie torque 0) the pair holds at T_rep and at T_cont (static hold:
    f / eta <= T at each actuator; f = J^-T tau)."""
    J = j_neutral(acts)
    Minv = np.linalg.inv(J.T)
    out = {}
    for name, col in (("ie", 1), ("pf", 0)):
        for tname, fn in (("T_rep", k.rep_torque), ("T_cont", lambda m: m["T_cont"])):
            lim = [fn(m) * ETA_SCREW / abs(Minv[i, col]) if abs(Minv[i, col]) > 1e-12 else np.inf for i, m in enumerate(motors)]
            out[f"{name}_nm_at_{tname}"] = float(min(lim))
    return out


def rows2_task(args):
    """Rows of one stacked pair: leads x ie_scales x bases (the second actuator's lead varied; for C2 both leads equal)."""
    tag, acts_base, eids, lead_mode = args
    motors = [motor(e) for e in eids]
    out = []
    for lead in LEADS:
        acts = [(acts_base[0][0], acts_base[0][1], lead if lead_mode == "both" else acts_base[0][2]), (acts_base[1][0], acts_base[1][1], lead)]
        jf = jac_2dof(acts)
        for ie_s in IE_SCALES:
            rec = {"tag": tag, "lead": lead, "ie_scale": ie_s}
            for basis in ("A", "D"):
                r = k.worst_over_speeds_2dof(motors, basis, ie_s, jf, ETA_SCREW, (J_SCREW, J_SCREW))
                rec[basis] = {"worst_u": r["worst_u"], "worst_actuator": r["worst_actuator"], "worst_row": r["worst_row"],
                              "per_actuator": [{x: a[x] for x in (*k.ROWS, "worst_row", "worst_u")} for a in r["actuators"]]}
                if r["worst_u"] <= 1.0:
                    rs = k.worst_over_speeds_2dof([sag(m) for m in motors], basis, ie_s, jf, ETA_SCREW, (J_SCREW, J_SCREW))
                    rec[basis]["at_bus_sag"] = rs["worst_u"]
            out.append(rec)
    return out


# ---------------------------------------------------------------------------------------------------------------- main

def main() -> None:
    t0 = time.time()
    workers = int(os.environ.get("A4_WORKERS", "4"))
    g.segments()
    ajc = g.ajc()
    res = {"schema": "dg-004-ankle-a4/1", "shell_mm": T5, "ajc_shank_frame_mm": ajc.tolist(),
           "constants": {"eta_screw": ETA_SCREW, "eta_sensitivity": ETA_SENS, "screw_inertia_kgm2": J_SCREW, "screws": {f"{a:g}": b for a, b in SCREWS.items()},
                         "leads_mm": LEADS, "bus_sag": BUS_SAG, "tube_d_mm": TUBE_D_MM, "nut_mm": NUT_MM, "rod_end_mm": ROD_END_MM, "rods_mm": RODS,
                         "knee_keepout_mm": KNEE_R, "b5_ratio": B5_RATIO, "b6_gap_mm": B6_GAP, "axial_gap_mm": AXIAL_GAP, "life_strides": LIFE_STRIDES,
                         "est_tags": ["eta_screw", "screw_inertia (16 x 200 mm solid)", "tube_d_mm", "nut_mm", "rod_end_mm", "housing allowances (anklegeom)",
                                      "bus_sag scaling"]},
           "poses": {"full": [POSES[j] for j in I_FULL], "reduced": [POSES[j] for j in I_RED], "ie0": [POSES[j] for j in I_IE0],
                     "motor": MOTOR_POSES, "pf_model_deg": PF_MODEL, "ie_model_deg": IE_MODEL},
           "sign_convention": "pf > 0 dorsiflexion; for a pin behind the ankle dl/dpf > 0: lengthening dorsiflexes, push-off is carried in tension "
                              "(F < 0). Nut force F = tau / (dl/dq), > 0 compression."}
    pool = Pool(workers)

    # ---------------- C1 geometry
    pins = []
    pin_tab = []
    for x, z in itertools.product(PIN_X, PIN_Z):
        mf = float(g.margin_foot([[x, 0.0, z]])[0])
        pin_tab.append([x, z, mf])
        if mf >= PIN_R1 + T5:
            pins.append([x, 0.0, z])
    trunnions = []
    for st in STATIONS:
        cx, cy = lc_centre(st)
        for dx in DXS:
            trunnions.append((st, dx, [cx + dx, cy, -st]))
    tasks = [(gi, pin, P, st, dx) for gi, (pin, (st, dx, P)) in enumerate(itertools.product(pins, trunnions))]
    geoms = pool.map(c1_geom_task, tasks, chunksize=4)
    t_geom = time.time() - t0

    # ---------------- C1 rows (pruned: ie-locked admissibility for at least one motor)
    gate = {}
    for rec in geoms:
        ms = [e for e in C1_MOTORS if geom_ok(rec, e, "ie0")[0]]
        if ms:
            gate[rec["gi"]] = ms
    rtasks = [(gi, geoms[gi]["P"], geoms[gi]["pin"], ms, None) for gi, ms in gate.items()]
    rows_all = [r for chunk in pool.map(rows_task, rtasks, chunksize=2) for r in chunk]
    t_rows = time.time() - t0

    c1 = {"grid": {"pin_x_mm": PIN_X, "pin_z_mm": PIN_Z, "pin_y_mm": 0.0, "pin_radius_mm": PIN_R1, "stations_mm": STATIONS, "dx_mm": DXS,
                   "trunnion_rule": "x, y = the 5 mm section's largest-circle centre at the station (+ dx); z = -station", "motors": C1_MOTORS},
          "pins": {"columns": ["x", "z", "margin_foot"], "rows": [" ".join(fmt(v) for v in p) for p in pin_tab], "admissible": len(pins)},
          "trunnions": [[st, dx, rnd(P, 2)] for st, dx, P in trunnions],
          "geometries_total": len(geoms), "geometries_dead_centre_ok": sum(r["kin"]["dc_ratio"] >= B5_RATIO for r in geoms)}
    gcols = ["gi", "pin_x", "pin_z", "station", "dx", "lever_pf_mm", "stroke_mm", "stroke_walk", "stroke_model", "dc_ratio", "dc_at_deg"]
    c1["geometry_columns"] = gcols
    c1["geometries"] = [" ".join(fmt(v) for v in (r["gi"], r["pin"][0], r["pin"][2], r["station"], r["dx"], r["kin"]["lever_pf_mm"], r["kin"]["stroke_mm"],
                                                 r["kin"]["stroke_walk_mm"], r["kin"]["stroke_model_mm"], r["kin"]["dc_ratio"], r["kin"]["dc_at_deg"])) for r in geoms]
    mcols = ["gi", "motor_margin", "knee_clear", "tube", "rod_end_room", "rod10_full", "rod10_reduced", "rod10_ie0", "rod12_full", "rod12_reduced",
             "rod12_ie0", "bare_motor_margin", "adm_full", "adm_ie0"]
    rcols = ["gi", "lead", "A", "D", "A_sag", "D_sag"]
    c1["motor_columns"], c1["rows_columns"] = mcols, rcols
    c1["motors"] = {}
    rows_by = {}
    for r in rows_all:
        rows_by.setdefault(r["motor"], []).append(r)
    refs_overall = {}
    for eid in C1_MOTORS:
        lines = []
        for rec in geoms:
            if eid not in rec["motors"]:
                continue
            mr = rec["motors"][eid]
            lines.append(" ".join(fmt(v) for v in (rec["gi"], mr["housed"]["margin_mm"], mr["housed"]["knee_clearance_mm"], mr["tube_mm"], mr["rod_end_room_mm"],
                                                   mr["rod10"]["full"], mr["rod10"]["reduced"], mr["rod10"]["ie0"], mr["rod12"]["full"], mr["rod12"]["reduced"],
                                                   mr["rod12"]["ie0"], mr["bare"]["margin_mm"] if "bare" in mr else None,
                                                   geom_ok(rec, eid, "full")[0], geom_ok(rec, eid, "ie0")[0])))
        rr = rows_by.get(eid, [])
        adm_full = [r for r in rr if geom_ok(geoms[r["gi"]], eid, "full")[0]]
        adm_ie0 = rr
        hb = max((rec["motors"][eid]["housed"]["margin_mm"] for rec in geoms if eid in rec["motors"]), default=None)
        entry = {"best_housed_motor_margin_mm": hb, "fit_basis": "housed" if hb is not None and hb >= T5 else "bare (flagged: housed misses 5 mm)",
                 "geometries_scored": len(lines), "fits": lines,
                 "rows": [" ".join(fmt(v) for v in (r["gi"], r["lead"], r["A"], r["D"], r["A_sag"], r["D_sag"])) for r in rr]}
        for tag, pool_rows in (("full", adm_full), ("ie0", adm_ie0)):
            entry[f"counts_{tag}"] = {"admissible_geometries": len({r["gi"] for r in pool_rows}), "admissible_with_lead": len(pool_rows),
                                      "pass_D": sum(r["D"] <= 1 for r in pool_rows), "pass_D_sag": sum((r["D_sag"] or 9) <= 1 for r in pool_rows),
                                      "pass_A": sum(r["A"] <= 1 for r in pool_rows), "pass_A_sag": sum((r["A_sag"] or 9) <= 1 for r in pool_rows),
                                      "best_A": min((r["A"] for r in pool_rows), default=None), "best_D": min((r["D"] for r in pool_rows), default=None)}
            for name, b in (("reference_D", "D"), ("reference_A", "A")):
                if not pool_rows:
                    continue
                passing = [r for r in pool_rows if r[b + "_sag"] is not None and r[b + "_sag"] <= 1.0]
                best = min(passing, key=lambda r: r[b + "_sag"]) if passing else min(pool_rows, key=lambda r: r[b])
                entry[f"{name}_{tag}"] = {"gi": best["gi"], "lead": best["lead"], "passes": bool(passing), "rank_value": best[b + "_sag"] if passing else best[b],
                                          "rank_on": f"{b} at bus sag" if passing else f"{b} nominal (nothing passes at the sag)"}
                key = (name, tag)
                cand = (bool(passing), -(best[b + "_sag"] if passing else best[b]))
                if eid not in WIDE and (key not in refs_overall or cand > refs_overall[key][0]):
                    refs_overall[key] = (cand, eid, best["gi"], best["lead"])
        c1["motors"][eid] = entry

    # ---------------- reference details (main process)
    def full_ref(eid, gi, lead):
        rec = geoms[gi]
        mr = rec["motors"][eid]
        bare = (mr["housed"]["margin_mm"] < T5 and eid in WIDE)
        od, lm = body(eid)
        tube_len = rec["kin"]["stroke_mm"] + NUT_MM
        d = {"motor": eid, "gi": gi, "pin_foot_mm": rec["pin"], "pin_margin_foot_mm": float(g.margin_foot([rec["pin"]])[0]), "pin_radius_mm": PIN_R1,
             "trunnion_mm": rec["P"], "station_mm": rec["station"], "dx_mm": rec["dx"], "lead_mm": lead, "kin": rec["kin"],
             "housed_mm": [od, lm], "tube_len_mm": tube_len, "fit_basis": "bare" if bare else "housed",
             "B": {"B1_pin_margin_minus_radius_mm": float(g.margin_foot([rec["pin"]])[0]) - PIN_R1, "B2_rod_axis": {f"{d_:.0f}": mr[f"rod{d_:.0f}"] for d_ in RODS},
                   "B2_rod_capsule_oracle": {f"{d_:.0f}": capsule_check(rec["P"], rec["pin"], lm, tube_len, d_) for d_ in RODS},
                   "B3_motor_housed": mr["housed"], "B3_motor_bare": mr.get("bare"), "B4_tube_mm": mr["tube_mm"], "B4_rod_end_room_mm": mr["rod_end_room_mm"],
                   "B5_dc_ratio": rec["kin"]["dc_ratio"], "B5_dc_at_deg": rec["kin"]["dc_at_deg"]},
             "admissible_full": geom_ok(rec, eid, "full")[0], "admissible_ie0": geom_ok(rec, eid, "ie0")[0]}
        d.update(ref_detail(eid, rec["P"], rec["pin"], lead))
        return d

    for eid in C1_MOTORS:
        e = c1["motors"][eid]
        for key in [x for x in list(e) if x.startswith("reference_")]:
            e[key].update(full_ref(eid, e[key]["gi"], e[key]["lead"]))
    c1["overall"] = {f"{n}_{t}": {"motor": v[1], "gi": v[2], "lead": v[3], "passes": v[0][0]} for (n, t), v in refs_overall.items()}
    qd_max = max(float(np.abs(tr["qd_pf"]).max()) for tr in trials().values())
    c1["speed_bound"] = {"pf_speed_max_rad_s": qd_max, "note": "the envelope row is infinite where the port speed passes the no-load speed: N(q) < w0 / "
                         "|qd| at every sample; at the peak speed this caps N at the values below (nominal bus, then at the sag)",
                         "N_cap": {e: [motor(e)["w_noload"] / qd_max, BUS_SAG * motor(e)["w_noload"] / qd_max] for e in C1_MOTORS}}

    # lever vs rod margin trade: per pin x, the best rod margin over z, trunnions and motors (geometries with no dead centre)
    trade = {}
    for x in PIN_X:
        best = {}
        for rec in geoms:
            if rec["pin"][0] != x or not rec["motors"]:
                continue
            for eid, mr in rec["motors"].items():
                for st in ("full", "reduced", "ie0"):
                    v = mr["rod10"][st]
                    if st not in best or v > best[st][0]:
                        best[st] = (v, rec["pin"][2], rec["station"], rec["dx"], eid, rec["kin"]["lever_pf_mm"])
        trade[f"{x:g}"] = {st: {"rod10_margin_mm": v[0], "pin_z": v[1], "station": v[2], "dx": v[3], "motor": v[4], "lever_pf_mm": v[5]} for st, v in best.items()}
    c1["lever_vs_rod_margin"] = trade

    # ---------------- holdout
    hold = []
    for (name, tag), v in sorted(refs_overall.items()):
        if tag != "full" and ("full" in [t for (n2, t) in refs_overall if n2 == name]):
            continue
        eid = v[1]
        b = "D" if name == "reference_D" else "A"
        pool_g = [r for r in rows_by.get(eid, []) if geom_ok(geoms[r["gi"]], eid, tag)[0]]
        gis = sorted({r["gi"] for r in pool_g})
        per_group = []
        for grp in (0, 1):
            chunks = pool.map(rows_task, [(gi, geoms[gi]["P"], geoms[gi]["pin"], [eid], grp) for gi in gis], chunksize=2)
            per_group.append({(r["gi"], r["lead"]): r for c in chunks for r in c})
        for pick, held in ((0, 1), (1, 0)):
            P_, H_ = per_group[pick], per_group[held]
            passing = [kk for kk, r in P_.items() if r[b + "_sag"] is not None and r[b + "_sag"] <= 1.0]
            kb = min(passing, key=lambda kk: P_[kk][b + "_sag"]) if passing else min(P_, key=lambda kk: P_[kk][b])
            hs, ps = dict(H_[kb]), dict(P_[kb])
            for rec_, grp_ in ((hs, held), (ps, pick)):
                if rec_[b + "_sag"] is None:          # rows_task skips the sag when the nominal fails; the holdout reports it anyway
                    rec_[b + "_sag"] = rows_1dof(sag(motor(eid)), b, geoms[kb[0]]["P"], geoms[kb[0]]["pin"], kb[1], trials(grp_))["worst_u"]
            hold.append({"rule": name, "admissibility": tag, "motor": eid, "picked_on_group": pick, "scored_on_group": held, "gi": kb[0], "lead": kb[1],
                         "passes_on_picking_group": bool(passing),
                         "in_sample": {b: ps[b], b + "_sag": ps[b + "_sag"]}, "held_out": {"A": hs["A"], "D": hs["D"], b + "_sag": hs[b + "_sag"]},
                         "candidates": len(P_), "passing_on_picking_group": len(passing),
                         "of_those_passing_held_out_at_sag": sum((H_[kk][b + "_sag"] or 9) <= 1.0 for kk in passing)})
    full_tr = trials()
    subjects = sorted(set(full_tr["1.4"]["subject"]) | set(full_tr["1.6"]["subject"]))
    c1["holdout"] = {"groups": [subjects[0::2], subjects[1::2]], "picks": hold,
                     "stride_limbs": {f"group{gp}": {sp: int(len(trials(gp)[sp]["T"])) for sp in k.SIZING_SPEEDS} for gp in (0, 1)}}
    res["c1"] = c1
    t_c1 = time.time() - t0

    # ---------------- C2: two equal actuators, stacked
    c2 = {"grid": {"y_p_mm": C2_YP, "pin_radius_mm": C2_PIN_R, "pin_x_mm": C2_X, "pin_z_mm": C2_Z, "upper_stations_mm": C2_UP_ST,
                   "trunnion_offsets_mm": C2_OFF, "motors": C2_MOTORS, "ie_scales": IE_SCALES,
                   "coarsened": "pin z step 10 mm (not 5); trunnion offsets dx, dy in {-10, 0, 10} about the largest-circle centre; lower station rounded up to 5 mm; "
                                "motor fits on the 3 mm screen, oracle on the selected geometry"}}
    pin_pairs = []
    for yp, pr in itertools.product(C2_YP, C2_PIN_R):
        for x, z in itertools.product(C2_X, C2_Z):
            mp, mn = (float(v) for v in g.margin_foot([[x, yp, z], [x, -yp, z]]))
            if min(mp, mn) >= pr + T5:
                pin_pairs.append({"yp": yp, "r": pr, "x": x, "z": z, "m": (mp, mn)})
    c2["pin_pairs_feasible"] = {f"yp{yp:g}_r{pr:g}": [[p["x"], p["z"]] for p in pin_pairs if p["yp"] == yp and p["r"] == pr] for yp, pr in itertools.product(C2_YP, C2_PIN_R)}
    up_tasks = []
    ups_P = []
    for st in C2_UP_ST:
        cx, cy = lc_centre(st)
        for dx, dy in itertools.product(C2_OFF, C2_OFF):
            ups_P.append((st, dx, dy, [cx + dx, cy + dy, -st]))
    # geometry depends on (x, yp, z) and side, not on the pin radius: build each line once
    pin_keys = sorted({(p["x"], p["yp"], p["z"]) for p in pin_pairs})
    for (x, yp, z), side, (st, dx, dy, P) in itertools.product(pin_keys, (1.0, -1.0), ups_P):
        up_tasks.append(((x, yp, z, side, st, dx, dy), [x, side * yp, z], P))
    upper = dict(pool.map(c2_upper_task, up_tasks, chunksize=4))
    low_needed = {}
    for (x, yp, z, side, st, dx, dy), per in upper.items():
        for eid in C2_MOTORS:
            sl = lower_station(per[eid], body(eid)[1])
            for ldx, ldy in itertools.product(C2_OFF, C2_OFF):
                low_needed[(x, yp, z, -side, sl, ldx, ldy, eid)] = None
    for key in list(low_needed):
        x, yp, z, side, sl, ldx, ldy, eid = key
        if sl > 300:
            low_needed.pop(key)
    lo_tasks = []
    for key in low_needed:
        x, yp, z, side, sl, ldx, ldy, eid = key
        cx, cy = lc_centre(sl)
        lo_tasks.append((key, [x, side * yp, z], [cx + ldx, cy + ldy, -sl], eid))
    lower = dict(pool.map(c2_lower_task, lo_tasks, chunksize=8))
    t_c2g = time.time() - t0

    c2_tables = {}
    c2_sel = {}
    for p in pin_pairs:
        for (st, dx, dy, P) in ups_P:
            for side in (1.0, -1.0):
                ukey = (p["x"], p["yp"], p["z"], side, st, dx, dy)
                for eid in C2_MOTORS:
                    up = upper[ukey][eid]
                    sl = lower_station(up, body(eid)[1])
                    tb = c2_tables.setdefault((p["yp"], p["r"], eid), {"combos": 0, "admissible": 0, "adm_without_b6": 0, "best_b6_given_rest": None, "best": None})
                    pm = (p["m"][0], p["m"][1]) if side > 0 else (p["m"][1], p["m"][0])
                    for ldx, ldy in itertools.product(C2_OFF, C2_OFF):
                        lk = (p["x"], p["yp"], p["z"], -side, sl, ldx, ldy, eid)
                        if lk not in lower:
                            continue
                        lo = lower[lk]
                        b6r = b6(up["segs"], lo["segs"], lo["od"])
                        s = pair_slacks(up, lo, p["r"], pm, b6r)
                        adm, score, bind = slack_score(s)
                        tb["combos"] += 1
                        rest_ok = all(v >= 0 for kk, v in s.items() if kk != "b6")
                        if rest_ok:
                            tb["adm_without_b6"] += 1
                            if tb["best_b6_given_rest"] is None or b6r["min_mm"] > tb["best_b6_given_rest"][0]:
                                tb["best_b6_given_rest"] = (b6r["min_mm"], ukey, lk)
                        lever = min(abs(up["kin"]["lever_pf_mm"]), abs(lo["kin"]["lever_pf_mm"]))
                        cand = (adm, lever if adm else score, -abs(lever))
                        if adm:
                            tb["admissible"] += 1
                        if tb["best"] is None or cand > tb["best"][0]:
                            tb["best"] = (cand, ukey, lk, bind, s, b6r)
    # select per (yp, motor): over both pin radii, the best entry
    c2["by_yp_motor"] = {}
    rows2_jobs = []
    for yp, eid in itertools.product(C2_YP, C2_MOTORS):
        cands = [(c2_tables[(yp, pr, eid)], pr) for pr in C2_PIN_R if (yp, pr, eid) in c2_tables and c2_tables[(yp, pr, eid)]["best"] is not None]
        if not cands:
            c2["by_yp_motor"][f"yp{yp:g}/{eid}"] = {"note": "no feasible pin pair"}
            continue
        tb, pr = max(cands, key=lambda c: c[0]["best"][0])
        cand, ukey, lk, bind, s, b6r = tb["best"]
        up_c, lo_c = upper[ukey][eid], lower[lk]
        up_x = act_record(up_c["P"], up_c["pin"], eid, exact=True)
        lo_x = act_record(lo_c["P"], lo_c["pin"], eid, exact=True)
        pmar = [float(v) for v in g.margin_foot([up_c["pin"], lo_c["pin"]])]
        s_x = pair_slacks(up_x, lo_x, pr, pmar, b6r)
        adm_x, score_x, bind_x = slack_score(s_x)
        acts = [(up_c["P"], up_c["pin"], 4.0), (lo_c["P"], lo_c["pin"], 4.0)]
        tag = f"c2/yp{yp:g}/{eid}"
        c2["by_yp_motor"][tag[3:]] = {
            "pin_radius_mm": pr, "counts": {f"r{r_:g}": {x: (rnd(c2_tables[(yp, r_, eid)][x]) if x != "best_b6_given_rest" else
                                                           (None if c2_tables[(yp, r_, eid)][x] is None else rnd(c2_tables[(yp, r_, eid)][x][0])))
                                                          for x in ("combos", "admissible", "adm_without_b6", "best_b6_given_rest")}
                                             for r_ in C2_PIN_R if (yp, r_, eid) in c2_tables},
            "selected_by": "admissible, largest pf lever" if cand[0] else "best compromise (largest least mm slack)",
            "screen": {"admissible": bool(cand[0]), "binding": bind, "slacks": s},
            "oracle": {"admissible": bool(adm_x), "binding": bind_x, "least_slack_mm": score_x, "slacks": s_x},
            "upper": strip(up_x), "lower": strip(lo_x), "b6": b6r, "upper_drives_side": "+y" if ukey[3] > 0 else "-y",
            "J_neutral_per_mm_lead": (j_neutral(acts) * 4.0 / (2 * math.pi)).tolist(),
            "hold_at_lead": {f"{L:g}": hold_torques([(a[0], a[1], L) for a in acts], [motor(eid)] * 2) for L in LEADS}}
        rows2_jobs.append((tag, acts, [eid, eid], "both"))
    # ---------------- C3: the C1 reference plus a small drive to a lateral pin
    c3 = {}
    ref = c1["overall"].get("reference_D_full") or c1["overall"].get("reference_D_ie0")
    if ref is not None:
        rm = c1["motors"][ref["motor"]].get("reference_D_full") or c1["motors"][ref["motor"]]["reference_D_ie0"]
        mainP, mainpin, mainlead, maineid = rm["trunnion_mm"], rm["pin_foot_mm"], rm["lead_mm"], rm["motor"]
        lat = {}
        xs = np.arange(-40.0, 30.01, 1.0)
        ys = np.arange(0.0, 45.01, 0.5)
        for pr in (8.0, 6.0):
            for sgn, name in ((1.0, "+y (medial)"), (-1.0, "-y (lateral)")):
                best = None
                for z in C3_Z:
                    X, Y = np.meshgrid(xs, ys, indexing="ij")
                    pts = np.column_stack([X.ravel(), sgn * Y.ravel(), np.full(X.size, z)])
                    ok = g.margin_foot(pts) >= pr + T5
                    if not ok.any():
                        continue
                    yy, xx = np.abs(pts[ok, 1]), pts[ok, 0]
                    j = np.lexsort((np.abs(xx), -yy))[0]
                    c = (float(yy[j]), -abs(float(xx[j])), z)
                    if best is None or c > best[0]:
                        best = (c, [float(xx[j]), float(sgn * yy[j]), float(z)])
                lat[f"r{pr:g}/{name}"] = None if best is None else {"pin_foot_mm": best[1], "offset_mm": best[0][0]}
        c3["lateral_pin_scan"] = {"rule": "max |y| with margin_foot >= r + 5 at z in " + str(list(C3_Z)) + ", x -40..30 (1 mm), y 0.5 mm; tie: smallest |x|",
                                  "result": lat}
        c3["main"] = {"motor": maineid, "trunnion_mm": mainP, "pin_foot_mm": mainpin, "lead_mm": mainlead}
        main_up = act_record(mainP, mainpin, maineid, exact=True)
        c3["by_small"] = {}
        for side_name in ("+y (medial)", "-y (lateral)"):
            sp_ = lat.get(f"r8/{side_name}")
            if sp_ is None:
                continue
            spin = sp_["pin_foot_mm"]
            for seid in C3_SMALL:
                best_all = []
                for order in ("small_below", "small_above"):
                    if order == "small_below":
                        upr = main_up
                        sl = lower_station(upr, body(seid)[1])
                        cands = []
                        for dx, dy in itertools.product(C3_OFF, C3_OFF):
                            cx, cy = lc_centre(min(sl, 400.0))
                            lo = act_record([cx + dx, cy + dy, -sl], spin, seid)
                            lo["ie_dc"] = ie_dc(lo["P"], spin)
                            cands.append((upr, lo))
                    else:
                        cands = []
                        for dx, dy in itertools.product(C3_OFF, C3_OFF):
                            cx, cy = lc_centre(75.0)
                            upr = act_record([cx + dx, cy + dy, -75.0], spin, seid)
                            upr["ie_dc"] = ie_dc(upr["P"], spin)
                            sl = lower_station(upr, body(maineid)[1])
                            mcx, mcy = lc_centre(min(sl, 400.0))
                            lo = act_record([mcx + (mainP[0] - lc_centre(-mainP[2])[0]), mcy, -sl], mainpin, maineid)
                            cands.append((upr, lo))
                    for upr, lo in cands:
                        small_is_up = order == "small_above"
                        b6r = b6(upr["segs"], lo["segs"], lo["od"])
                        pm = [float(v) for v in g.margin_foot([upr["pin"], lo["pin"]])]
                        s =pair_slacks(upr, lo, 8.0, pm, b6r, dc_kind=("ie", "pf") if small_is_up else ("pf", "ie"))
                        adm, score, bind = slack_score(s)
                        small = upr if small_is_up else lo
                        best_all.append(((adm, abs(small["kin"]["lever_ie_mm"]) if adm else score), order, upr, lo, s, b6r, bind))
                best_all.sort(key=lambda c: c[0], reverse=True)
                cand, order, upr, lo, s, b6r, bind = best_all[0]
                small_is_up = order == "small_above"
                upx = act_record(upr["P"], upr["pin"], upr["motor"], exact=True)
                lox = act_record(lo["P"], lo["pin"], lo["motor"], exact=True)
                (upx if small_is_up else lox)["ie_dc"] = ie_dc((upx if small_is_up else lox)["P"], spin)
                s_x = pair_slacks(upx, lox, 8.0, [float(v) for v in g.margin_foot([upr["pin"], lo["pin"]])], b6r,
                                  dc_kind=("ie", "pf") if small_is_up else ("pf", "ie"))
                adm_x, score_x, bind_x = slack_score(s_x)
                main_a, small_a = (lox, upx) if small_is_up else (upx, lox)
                acts = [(main_a["P"], main_a["pin"], mainlead), (small_a["P"], small_a["pin"], 4.0)]
                tag = f"c3/{side_name[:2]}/{seid}"
                c3["by_small"][tag[3:]] = {
                    "order": order, "small_pin_foot_mm": spin, "small_offset_mm": sp_["offset_mm"],
                    "selected_by": "admissible, largest ie lever of the small drive" if cand[0] else "best compromise (largest least mm slack)",
                    "screen": {"admissible": bool(cand[0]), "binding": bind, "slacks": s},
                    "oracle": {"admissible": bool(adm_x), "binding": bind_x, "least_slack_mm": score_x, "slacks": s_x},
                    "main": strip(main_a), "small": strip(small_a), "b6": b6r,
                    "J_neutral_rad_per_rad_at_small_lead_4": j_neutral(acts).tolist(),
                    "hold_at_small_lead": {f"{L:g}": hold_torques([acts[0], (acts[1][0], acts[1][1], L)], [motor(maineid), motor(seid)]) for L in LEADS}}
                rows2_jobs.append((tag, acts, [maineid, seid], "second"))
    t_c3g = time.time() - t0
    rows2 = [r for chunk in pool.map(rows2_task, rows2_jobs, chunksize=1) for r in chunk]
    pool.close()
    pool.join()
    for r in rows2:
        tgt = c2["by_yp_motor"] if r["tag"].startswith("c2/") else c3["by_small"]
        tgt[r["tag"][3:]].setdefault("rows", []).append({x: r[x] for x in ("lead", "ie_scale", "A", "D")})
    for d in list(c2["by_yp_motor"].values()) + list(c3.get("by_small", {}).values()):
        if "rows" not in d:
            continue
        best = {}
        for r in d["rows"]:
            for b in ("A", "D"):
                kk = f"{b}/{r['ie_scale']:g}"
                if kk not in best or r[b]["worst_u"] < best[kk]["worst_u"]:
                    best[kk] = {"lead": r["lead"], **r[b]}
        d["best_lead_by_basis_ie_scale"] = best
    res["c2"], res["c3"] = c2, c3
    OUT.mkdir(exist_ok=True)
    (OUT / "a4_lever.json").write_text(json.dumps(rnd(res), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    summary(rnd(res))
    print(f"wall seconds (not stored): C1 geometry {t_geom:.0f}, C1 rows {t_rows:.0f}, C1 total {t_c1:.0f}, C2 geometry {t_c2g:.0f}, "
          f"C3 geometry {t_c3g:.0f}, total {time.time() - t0:.0f}")


def summary(res: dict) -> None:
    c1 = res["c1"]
    print(f"C1: {c1['pins']['admissible']} of {len(c1['pins']['rows'])} heel pins keep r 8 + 5 mm; {c1['geometries_total']} geometries, "
          f"{c1['geometries_dead_centre_ok']} without dead centre (|J| >= 20 % of max over -62.1..25)")
    for eid, e in c1["motors"].items():
        cf, ci = e["counts_full"], e["counts_ie0"]
        print(f"  {eid:22} housed best {fmt(e['best_housed_motor_margin_mm'])} mm ({e['fit_basis']}) | full: adm {cf['admissible_geometries']} geo "
              f"({cf['admissible_with_lead']} w/ lead) pass D {cf['pass_D']} D_sag {cf['pass_D_sag']} A {cf['pass_A']} A_sag {cf['pass_A_sag']} best A "
              f"{fmt(cf['best_A'])} D {fmt(cf['best_D'])} | ie-locked: adm {ci['admissible_geometries']} pass D_sag {ci['pass_D_sag']} A_sag {ci['pass_A_sag']} "
              f"best A {fmt(ci['best_A'])} D {fmt(ci['best_D'])}")
    for eid, e in c1["motors"].items():
        r = e.get("reference_D_full") or e.get("reference_D_ie0")
        if r:
            print(f"  ref_D {eid:22} pin ({r['pin_foot_mm'][0]:g}, {r['pin_foot_mm'][2]:g}) station {r['station_mm']:g} dx {r['dx_mm']:g} lead {r['lead_mm']:g} "
                  f"lever {r['kin']['lever_pf_mm']:.1f} | D {r['D']['worst_u']} ({r['D']['worst_row']}) sag {r['D']['at_bus_sag']['worst_u']} A {r['A']['worst_u']} | "
                  f"motor {r['B']['B3_motor_housed']['margin_mm']} ({r['fit_basis']}) rod10 full {r['B']['B2_rod_axis']['10']['full']}")
    sb = c1["speed_bound"]
    print(f"  speed bound: pf speed max {sb['pf_speed_max_rad_s']} rad/s -> N cap (nominal / sag) " +
          " ".join(f"{e.split('-')[0]}:{v[0]:.0f}/{v[1]:.0f}" for e, v in sb["N_cap"].items()))
    print("  overall:", ", ".join(f"{k_} {v['motor']} gi {v['gi']} lead {v['lead']} passes {v['passes']}" for k_, v in sorted(c1["overall"].items())))
    shown = set()
    for k_, v in sorted(c1["overall"].items()):
        r = c1["motors"][v["motor"]][k_]
        sig = (v["motor"], r["gi"], r["lead"])
        if sig in shown:
            print(f"  {k_}: same as above")
            continue
        shown.add(sig)
        B = r["B"]
        print(f"  {k_}: {r['motor']} pin {r['pin_foot_mm']} trunnion {r['trunnion_mm']} (station {r['station_mm']}, dx {r['dx_mm']}) lead {r['lead_mm']} "
              f"lever {r['kin']['lever_pf_mm']} mm stroke walk/model/tube {r['kin']['stroke_walk_mm']}/{r['kin']['stroke_model_mm']}/{r['kin']['stroke_mm']} mm")
        print(f"     B1 {B['B1_pin_margin_minus_radius_mm']} | rod10 axis full/red/ie0 {B['B2_rod_axis']['10']['full']}/{B['B2_rod_axis']['10']['reduced']}/"
              f"{B['B2_rod_axis']['10']['ie0']} capsule {B['B2_rod_capsule_oracle']['10']['full']}/{B['B2_rod_capsule_oracle']['10']['reduced']}/"
              f"{B['B2_rod_capsule_oracle']['10']['ie0']} rod12 axis full {B['B2_rod_axis']['12']['full']} | motor {B['B3_motor_housed']['margin_mm']} "
              f"knee {B['B3_motor_housed']['knee_clearance_mm']} | tube {B['B4_tube_mm']} | dc {B['B5_dc_ratio']} at {B['B5_dc_at_deg']} | basis {r['fit_basis']}")
        for b in ("A", "D"):
            x = r[b]
            lf = x["life"]
            print(f"     {b}: env {x['envelope']} rec {x['recurring_peak']} tail {x['tail']} therm {x['thermal']} worst {x['worst_u']} ({x['worst_row']}) | "
                  f"sag {x['at_bus_sag']['worst_u']} ({x['at_bus_sag']['worst_row']}) | eta.85 {x['eta_0.85_worst_u']} | w/w0 {x['omega_max_over_noload']} | "
                  f"F p95/max {lf['peak_force_p95_n']:.0f}/{lf['peak_force_max_n']:.0f} N (tension {lf['max_tension_n']:.0f}, compr {lf['max_compression_n']:.0f}) "
                  f"| life u {lf['u_life']} req Ca {lf['required_Ca_n']:.0f} N")
        print("     N " + " ".join(f"{a}:{n:.0f}" for a, n in r["N"].items()) + " | T_rep Nm " +
              " ".join(f"{a}:{n:.0f}" for a, n in r["torque_at_T_rep_nm"].items()) + " | T_cont Nm " +
              " ".join(f"{a}:{n:.0f}" for a, n in r["torque_at_T_cont_nm"].items()))
    print("  lever vs rod10 margin (best over z, trunnion, motor): " + "; ".join(
        f"x {x}: full {v['full']['rod10_margin_mm']} (z {v['full']['pin_z']}, lever {v['full']['lever_pf_mm']}) ie0 {v['ie0']['rod10_margin_mm']}"
        for x, v in c1["lever_vs_rod_margin"].items() if "full" in v))
    for h in c1["holdout"]["picks"]:
        print(f"  holdout {h['rule']}/{h['admissibility']} {h['motor']}: picked on {h['picked_on_group']} gi {h['gi']} lead {h['lead']} in-sample "
              f"{h['in_sample']} -> held out {h['held_out']}; {h['passing_on_picking_group']}/{h['candidates']} pass on picking half, "
              f"{h['of_those_passing_held_out_at_sag']} of them held out")
    print("C2 (two equal, stacked): per y_p and motor, selected geometry and best-lead rows by ie_scale (worse actuator, u D / A)")
    for tag, d in res["c2"]["by_yp_motor"].items():
        if "oracle" not in d:
            print(f"  {tag}: {d.get('note')}")
            continue
        h = d["hold_at_lead"]["4"]
        print(f"  {tag} r{d['pin_radius_mm']}: {d['selected_by']}; oracle adm {d['oracle']['admissible']} binding {d['oracle']['binding']} "
              f"({d['oracle']['least_slack_mm']} mm), B6 {d['b6']['min_mm']} mm; counts " +
              " ".join(f"{r_}: {c['combos']}/{c['admissible']}/{c['adm_without_b6']}/b6 {c['best_b6_given_rest']}" for r_, c in d["counts"].items()) +
              f" | levers pf {d['upper']['kin']['lever_pf_mm']}/{d['lower']['kin']['lever_pf_mm']} ie {d['upper']['kin']['lever_ie_mm']}/"
              f"{d['lower']['kin']['lever_ie_mm']} mm | hold ie at lead 4 T_rep/T_cont {h['ie_nm_at_T_rep']}/{h['ie_nm_at_T_cont']} Nm")
        bl = d.get("best_lead_by_basis_ie_scale", {})
        print("     " + "  ".join(f"ie{s:g}: D {fmt(bl[f'D/{s:g}']['worst_u'])} (L{bl[f'D/{s:g}']['lead']:g}) A {fmt(bl[f'A/{s:g}']['worst_u'])}"
                                  for s in IE_SCALES if f"D/{s:g}" in bl))
    c3 = res["c3"]
    if c3:
        print(f"C3 (C1 reference + small drive): main {c3['main']}; lateral pins: " +
              "; ".join(f"{k_}: {v['pin_foot_mm'] if v else None}" for k_, v in c3["lateral_pin_scan"]["result"].items()))
        for tag, d in c3["by_small"].items():
            h = d["hold_at_small_lead"]["4"]
            print(f"  {tag} {d['order']}: oracle adm {d['oracle']['admissible']} binding {d['oracle']['binding']} ({d['oracle']['least_slack_mm']} mm), "
                  f"B6 {d['b6']['min_mm']} mm | small levers pf {d['small']['kin']['lever_pf_mm']} ie {d['small']['kin']['lever_ie_mm']} mm | "
                  f"hold ie at small lead 4 T_rep/T_cont {h['ie_nm_at_T_rep']}/{h['ie_nm_at_T_cont']} Nm")
            bl = d.get("best_lead_by_basis_ie_scale", {})
            print("     " + "  ".join(f"ie{s:g}: D main/small {fmt(bl[f'D/{s:g}']['per_actuator'][0]['worst_u'])}/{fmt(bl[f'D/{s:g}']['per_actuator'][1]['worst_u'])} "
                                      f"(L{bl[f'D/{s:g}']['lead']:g}) A {fmt(bl[f'A/{s:g}']['per_actuator'][0]['worst_u'])}/"
                                      f"{fmt(bl[f'A/{s:g}']['per_actuator'][1]['worst_u'])}" for s in IE_SCALES if f"D/{s:g}" in bl))


if __name__ == "__main__":
    if "--summary" in sys.argv:          # re-print the summary of the written json without recomputing
        summary(json.loads((OUT / "a4_lever.json").read_text(encoding="utf-8")))
    else:
        main()
