"""dg-016: can the right shoulder be a ball and socket driven by cables? Searches cable layouts and writes data/ball_socket.json and
figures/ball_socket.png. No arguments, deterministic (fixed seeds, fixed generation counts).

Frame: thorax model frame relative to the SJC (x anterior, y left = medial for the right arm, z up), mm. Humerus rotation R = analysis/
shoulder_demand.anatomical(phi, theta, psi) with the swing-twist zero; the arm hangs along -z at R = I.

A cable runs from a thorax point A to a humeral point B, straight or over the ball (geodesic). Either way its unit-tension torque on the humerus is
parallel to B x A; the arm is the line's distance from the SJC, or r_ball when it wraps (contact forces on the ball pass through the centre).

Capacity is exact, not sampled: {M t, Tmin <= t_i <= Tmax} is a zonotope whose facet normals are the m_i x m_j. It contains the demand ellipsoid iff
its support beats the ellipsoid's at every facet normal w: Tmax P(w) - Tmin N(w) >= h_E(w), with P, N the sums of the positive and negative parts of
m_i . w. So the Tmax a pose needs is the largest (h_E + Tmin N) / P; P = 0 at any normal means no wrench closure. Checked against linprog in main().

Column rules ("variants"):
  strict  the brief's rule: a cable that enters the humeral column (r 22, from 30 mm out) other than at its own anchor fails the pose
  drum    kinder: such a cable may wind round the column in a groove at its anchor's depth and leave it at the tangent (one winding sense per cable)
  ghost   collisions ignored altogether (not buildable; shows what the moment geometry alone allows)
  strict_psi0  strict, but the ball never has to twist: axial rotation done by a separate yaw drive in the arm
"""
from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import itertools
import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PKG = HERE.parent
for p in (ROOT / "analysis", ROOT / "tools", HERE):
    sys.path.insert(0, str(p))

R_BALL = 25.0
RHO = 22.0                    # humeral anchor radius: on the column's surface (deeper would be inside the column, and a smaller arm)
L_LO, L_HI = 30.0, 110.0      # humeral anchor distance from the SJC along the arm
COL_FROM = 30.0
A_MARGIN, A_REACH = 3.0, 120.0
A_CLEAR = 34.0                # thorax anchors at least this far from the SJC: the largest ball tried (28) plus 6 mm for the guide
T_MIN, T_SET, T_CABLE = 20.0, (1000.0, 2000.0), 2733.0
T_OBJ = 2000.0
TAU_SWING, TAU_AX = 1.25 * 12.1, 1.25 * 6.0          # N m, semi-axes of the demand ellipsoid
W_SWING, W_SWING_LOADED, W_AX = math.radians(331.8), math.radians(180.0), 11.8     # rad/s
GIMBAL = {"pitch": (10.3, 13.1), "roll": (15.6, 5.2), "yaw": (6.0, 11.8)}
N_DIRS, N_PSI = 2000, 9
STAGE1 = dict(dirs=60, psi=3, pop=96, gens=150)
STAGE2 = dict(dirs=220, psi=5, pop=48, gens=60)
HIT_TOL = 0.02                # sine of the angle by which a cable may point into the column at its anchor (1.1 deg)
P_EPS = 1e-4                  # mm, below which a positive support counts as zero

JOBS = [(v, n, R_BALL) for v, ns in (("strict", (4, 5, 6, 8)), ("drum", (4, 5, 6, 8)), ("ghost", (4, 5, 6)), ("strict_psi0", (4, 5, 6))) for n in ns]
JOBS += [("strict", 6, 20.0), ("strict", 6, 28.0), ("drum", 6, 20.0), ("drum", 6, 28.0)]
SEEDS = (1, 2)

# hand-made layout, relative to the SJC: thorax point (snapped to the nearest allowed one), humeral azimuth (0 anterior, 90 medial, 180 posterior,
# -90 lateral) and depth, winding sense for the drum variant
MUSCLES = [
    ("middle deltoid", (0, 20, 45), -90, 60, 1),
    ("pectoral", (50, 55, -15), 0, 45, 1),
    ("latissimus", (-45, 55, -40), 45, 40, -1),
    ("infraspinatus", (-45, 50, 5), -120, 32, -1),
    ("front deltoid", (30, 20, 35), -45, 60, 1),
    ("rear deltoid", (-32, 20, 33), -135, 60, -1),
    ("supraspinatus", (-10, 45, 30), -90, 32, 1),
    ("subscapularis", (15, 55, 5), 20, 32, 1),
]


# ---- the required set -----------------------------------------------------------------------------------------------------------------

def required():
    import shoulder_axis_search as sas
    from thread import build as tb
    rom, inp = sas.read_rom(ROOT), sas.read_inputs(ROOT)
    D = sas.unique_dirs(sas.stack(sas.entries(rom, inp), sas.BASIS))
    b = tb.build_root(ROOT)
    ax = [float(b.resolve("snapshot#/shoulder_" + k)[1]) for k in ("external_rotation", "internal_rotation")]
    B = inp["required"]["B1"]
    flex, ext, abd = (float(rom[a]) for a in sas.ROM_ADDRESSES)
    seeds = [(0, 0), (90, flex), (-90, ext), (0, abd)] + [(p, B["elevation_max"]["value"]) for p in (B["plane_min"]["value"], B["plane_max"]["value"])]
    order = [int(np.argmax(D @ sas.d_of(p, t))) for p, t in seeds]
    near = np.max(D @ D[order].T, axis=1)
    while len(order) < N_DIRS:                       # farthest-point thinning: every prefix is well spread and holds the extremes
        i = int(np.argmin(near))
        order.append(i)
        near = np.maximum(near, D @ D[i])
    gap = math.degrees(math.acos(min(1.0, float(near.min()))))
    return D[order], (-ax[0], ax[1]), len(D), gap, sas


def poses(D, psis):
    import shoulder_axis_search as sas
    import shoulder_demand as sd
    ph, th = sas.phi_theta(D)
    PH, PS = np.meshgrid(ph, psis, indexing="ij")
    TH = np.broadcast_to(th[:, None], PH.shape)
    return sd.anatomical(PH.ravel(), TH.ravel(), PS.ravel())


def psi_grid(box, n, variant):
    return np.array([0.0]) if variant.endswith("psi0") else np.linspace(box[0], box[1], n)


# ---- cables --------------------------------------------------------------------------------------------------------------------------

def cables(A, beta, L, sig, R, r, variant):
    """Layouts (P, n) at poses (Q, 3, 3): torque arm vectors M (P, Q, n, 3) in the THORAX frame, mm; bad (P, Q, n); length; wrap angle, rad; departure azimuth."""
    e1, e2, d = R[:, :, 0], R[:, :, 1], -R[:, :, 2]
    A_ = A[:, None]                                                       # P 1 n 3
    Ax, Ay, Ad = np.einsum("pni,qi->pqn", A, e1), np.einsum("pni,qi->pqn", A, e2), np.einsum("pni,qi->pqn", A, d)
    L_ = L[:, None]

    def at(bt):
        cb_, sb_ = np.cos(bt), np.sin(bt)
        ar = Ax * cb_ + Ay * sb_                                          # A's radial part along B's azimuth
        a2 = np.broadcast_to(np.einsum("pni,pni->pn", A, A)[:, None], ar.shape)
        b2 = L_ * L_ + RHO * RHO
        ab = Ad * L_ + RHO * ar
        seg = np.sqrt(np.maximum(a2 + b2 - 2 * ab, 1e-9))
        cr = np.sqrt(np.maximum(a2 * b2 - ab * ab, 1e-6))
        wr = (cr / seg < r) & (ab < a2) & (ab < b2)
        s2 = r / np.sqrt(b2)
        ka = np.where(wr, r / cr, 1 / seg)
        kb = np.where(wr, -np.sqrt(1 - s2 * s2) / np.sqrt(b2) - r * ab / (b2 * cr), -1 / seg)
        return ka * ar + kb * RHO, cr, seg, wr, a2, b2, ab                 # first: direction . outward normal at B

    bt = np.broadcast_to(beta[:, None], Ax.shape).copy()
    f = at(bt)[0]
    bad = f < -HIT_TOL
    wound = np.zeros_like(bt)
    if variant == "drum":
        K = 16
        step = 2 * math.pi / K
        todo = bad.copy()
        f0 = f
        S = np.broadcast_to(sig[:, None], bt.shape)
        for k in range(1, K):
            if not todo.any():
                break
            f1 = at(bt + S * k * step)[0]
            hit = todo & (f1 >= 0)
            wound = np.where(hit, (k - 1 + np.clip(-f0 / np.maximum(f1 - f0, 1e-12), 0, 1)) * step, wound)
            todo &= ~hit
            f0 = f1
        bt = bt + S * wound
        bad = todo                                                         # no tangent exists: the arm sits on the thorax anchor
    elif variant == "ghost":
        bad = np.zeros_like(bad)
    _, cr, seg, wr, a2, b2, ab = at(bt)
    B = L_[..., None] * d[None, :, None] + RHO * (np.cos(bt)[..., None] * e1[None, :, None] + np.sin(bt)[..., None] * e2[None, :, None])
    X = np.cross(B, np.broadcast_to(A_, B.shape))
    M = X * (np.where(wr, r / cr, 1 / seg))[..., None]
    a, b = np.sqrt(a2), np.sqrt(np.broadcast_to(b2, a2.shape))
    gam = np.arctan2(cr, ab)
    wrap = np.where(wr, gam - np.arccos(np.minimum(1, r / a)) - np.arccos(np.minimum(1, r / b)), 0.0)
    ln = np.where(wr, np.sqrt(np.maximum(a2 - r * r, 0)) + np.sqrt(b2 - r * r) + r * wrap, seg) + RHO * wound
    return M, bad, ln, wrap, bt, gam


def tmax_needed(M, d, tau_ax=TAU_AX):
    """Exact smallest Tmax (N) per layout and pose, inf where there is no wrench closure. M in mm; d (Q, 3)."""
    n = M.shape[2]
    out = np.zeros(M.shape[:2])
    rank = np.zeros(M.shape[:2], bool)
    for i, j in itertools.combinations(range(n), 2):
        w = np.cross(M[:, :, i], M[:, :, j])
        nw = np.linalg.norm(w, axis=-1)
        ok = nw > 1e-3
        w = w / np.maximum(nw, 1e-12)[..., None]
        g = np.einsum("pqni,pqi->pqn", M, w)
        g[:, :, i] = 0
        g[:, :, j] = 0
        pos, neg = np.maximum(g, 0).sum(-1), np.maximum(-g, 0).sum(-1)
        wd = np.einsum("pqi,qi->pq", w, d) ** 2
        h = 1e3 * np.sqrt(TAU_SWING ** 2 * np.maximum(1 - wd, 0) + tau_ax ** 2 * wd)          # N mm
        for a, b in ((pos, neg), (neg, pos)):
            t = np.where(a > P_EPS, (h + T_MIN * b) / np.maximum(a, P_EPS), np.inf)
            out = np.where(ok, np.maximum(out, t), out)
        rank |= ok
    return np.where(rank, out, np.inf)


# ---- search --------------------------------------------------------------------------------------------------------------------------

_G = {}


def room():
    """Allowed thorax anchor points relative to the SJC."""
    from geom import Grid, Shoulder
    s = Shoulder()
    G = Grid(s)
    Q = G.P[G.field("T").ravel() >= A_MARGIN]
    Q = Q[s.margin(Q, "T") >= A_MARGIN] - s.sjc
    rr = np.linalg.norm(Q, axis=1)
    return Q[(rr >= A_CLEAR) & (rr <= A_REACH)], s


def decode(X, n):
    """X (P, 6n) in [0, 1]: A in the room's box snapped to the nearest allowed point; azimuth; depth; winding sense."""
    Z = X.reshape(len(X), n, 6)
    lo, hi = _G["Q"].min(0), _G["Q"].max(0)
    A = _G["Q"][_G["tree"].query((lo + Z[..., :3] * (hi - lo)).reshape(-1, 3))[1]].reshape(len(X), n, 3)
    return A, 2 * math.pi * Z[..., 3], L_LO + Z[..., 4] * (L_HI - L_LO), np.where(Z[..., 5] > 0.5, 1.0, -1.0)


def encode(A, beta, L, sig):
    lo, hi = _G["Q"].min(0), _G["Q"].max(0)
    return np.concatenate([(A - lo) / (hi - lo), (beta / (2 * math.pi) % 1)[:, None], ((L - L_LO) / (L_HI - L_LO))[:, None],
                           np.where(sig > 0, 0.75, 0.25)[:, None]], axis=1).ravel()


def score(X, n, R, r, variant):
    out = np.empty(len(X))
    for i in range(0, len(X), 16):
        A, be, L, sg = decode(X[i:i + 16], n)
        M, bad, *_ = cables(A, be, L, sg, R, r, variant.replace("_psi0", ""))
        T = tmax_needed(M, -R[:, :, 2])
        ok = ~bad.any(-1)
        cov = ((T <= T_OBJ) & ok).mean(1)
        out[i:i + 16] = cov + 0.05 * (1 - bad.mean((1, 2))) + 0.10 * np.minimum(1, T_OBJ / T).mean(1)    # the small terms only give the search a slope
    return out


def de(X, n, R, r, variant, gens, rng, wrapdim):
    """Differential evolution, current-to-best/1 with per-member random F and CR (vectorised)."""
    S = score(X, n, R, r, variant)
    P, m = X.shape
    for _ in range(gens):
        top = np.argsort(-S)[:max(3, P // 8)]
        best = X[rng.choice(top, P)]
        i1, i2 = rng.integers(0, P, P), rng.integers(0, P, P)
        F, CR = rng.uniform(0.3, 0.9, (P, 1)), rng.uniform(0.1, 0.9, (P, 1))
        V = X + F * (best - X) + F * (X[i1] - X[i2])
        V = np.where(wrapdim, V % 1.0, np.where((V < 0) | (V > 1), rng.random((P, m)), V))
        V = np.where((rng.random((P, m)) < CR) | (np.arange(m) == rng.integers(0, m, (P, 1))), V, X)
        SV = score(V, n, R, r, variant)
        up = SV >= S
        X[up], S[up] = V[up], SV[up]
    return X, S


def hand(n):
    A = np.array([_G["Q"][_G["tree"].query(m[1])[1]] for m in MUSCLES[:n]], float)
    return A, np.radians([float(m[2]) for m in MUSCLES[:n]]), np.array([float(m[3]) for m in MUSCLES[:n]]), np.array([float(m[4]) for m in MUSCLES[:n]])


def full_eval(lay, R, r, variant):
    A, be, L, sg = (np.asarray(v, float)[None] for v in lay)
    parts = []
    for i in range(0, len(R), 2000):
        M, bad, ln, wrap, bt, gam = cables(A, be, L, sg, R[i:i + 2000], r, variant.replace("_psi0", ""))
        parts.append((M[0], bad[0], ln[0], wrap[0], bt[0], gam[0], tmax_needed(M, -R[i:i + 2000, :, 2])[0]))
    return [np.concatenate(v) for v in zip(*parts)]


def job(a):
    variant, n, r, seed, starts = a
    D, box = _G["D"], _G["box"]
    rng = np.random.default_rng([seed, n, int(r), sum(map(ord, variant))])
    wrapdim = np.tile([False, False, False, True, False, False], n)
    X = rng.random((STAGE1["pop"], 6 * n))
    X[0] = encode(*hand(n))
    for k, lay in enumerate(starts):                                       # smaller layouts already found, padded by repeating their cables: more cables can only help
        for c in range(3):
            i = np.r_[np.arange(len(lay[0])), rng.integers(0, len(lay[0]), n - len(lay[0]))]
            X[1 + 3 * k + c] = encode(*[v[i] for v in lay])
    X, S = de(X, n, poses(D[:STAGE1["dirs"]], psi_grid(box, STAGE1["psi"], variant)), r, variant, STAGE1["gens"], rng, wrapdim)
    X = X[np.argsort(-S)[:STAGE2["pop"]]]
    X, S = de(X, n, poses(D[:STAGE2["dirs"]], psi_grid(box, STAGE2["psi"], variant)), r, variant, STAGE2["gens"], rng, wrapdim)
    R = poses(D, psi_grid(box, N_PSI, variant))
    best = None
    for x in X[np.argsort(-S)[:4]]:
        lay = [v[0] for v in decode(x[None], n)]
        res = full_eval(lay, R, r, variant)
        c = float(((res[6] <= T_OBJ) & ~res[1].any(1)).mean())
        if best is None or c > best[0]:
            best = (c, lay)
    return a[:4], best


# ---- numbers -------------------------------------------------------------------------------------------------------------------------

def _r(v, k=3):
    if isinstance(v, dict):
        return {a: _r(b, k) for a, b in v.items()}
    if isinstance(v, (list, tuple, np.ndarray)):
        return [_r(b, k) for b in v]
    if isinstance(v, (float, np.floating)):
        return round(float(v), k) if math.isfinite(v) else None
    return v.item() if isinstance(v, np.generic) else v


def describe(lay, D, box, r, variant, sas):
    psis = psi_grid(box, N_PSI, variant)
    R = poses(D, psis)
    M, bad, ln, wrap, bt, gam, T = full_eval(lay, R, r, variant)
    d = -R[:, :, 2]
    clear = ~bad.any(1)
    closed = np.isfinite(T)
    ax = np.abs(np.einsum("qni,qi->qn", M, d))
    sw = np.sqrt(np.maximum(np.einsum("qni,qni->qn", M, M) - ax ** 2, 0))
    ok = clear & (T <= T_OBJ)
    use = ok if ok.any() else np.ones(len(ok), bool)             # speeds and strokes over the poses the layout can hold (all, for the brief's set, below)
    v_all = (sw * W_SWING + ax * W_AX) / 1e3
    v = np.maximum(sw * W_SWING, ax * W_AX) / 1e3
    Tw = T[clear & closed]
    by_dir = lambda m: m.reshape(len(D), len(psis))
    ph, th = sas.phi_theta(D)
    p2 = by_dir(ok)
    sectors = {}
    names = (("behind the frontal plane (phi < -20)", ph < -20), ("abduction (|phi| <= 20)", np.abs(ph) <= 20), ("forward (20 < phi <= 100)", (ph > 20) & (ph <= 100)),
             ("across the chest (phi > 100)", ph > 100))
    for nm, sel in names:
        for lo, hi in ((0, 45), (45, 90), (90, 181)):
            q = sel & (th >= lo) & (th < hi)
            if q.any():
                sectors[f"{nm}, elevation {lo} to {min(hi, 180)}"] = {"directions": int(q.sum()), "pose_coverage": float(p2[q].mean()),
                                                                       "whole_axial_range": float(p2[q].all(1).mean())}
    q = {f"p{k}": (float(np.quantile(np.where(clear, T, np.inf), k / 100, method="higher"))) for k in (50, 75, 90, 95)}
    t_full = float(T.max()) if (clear & closed).all() else math.inf
    t_ref = t_full if math.isfinite(t_full) else T_OBJ
    peak = v[use].max(0)
    out = {
        "variant": variant, "n": len(lay[0]), "r_ball_mm": r,
        "cables": [{"thorax_anchor_rel_sjc_mm": _r(a, 1), "thorax_anchor_mm": _r(a + _G["sjc"], 1), "humeral_azimuth_deg": _r(math.degrees(b) % 360, 1), "humeral_depth_mm": _r(l, 1),
                    **({"winding": int(s)} if variant == "drum" else {})} for a, b, l, s in zip(*lay)],
        "coverage": {"no_cable_through_column": clear.mean(), "wrench_closure_ignoring_column": closed.mean(), "clear_and_closed": (clear & closed).mean(),
                     **{f"passes_at_{int(t)}N": (clear & (T <= t)).mean() for t in (*T_SET, T_CABLE)},
                     "directions_held_over_whole_axial_range_at_2000N": p2.all(1).mean(), "directions_with_no_axial_angle_held_at_2000N": (~p2.any(1)).mean()},
        "by_axial_angle_at_2000N": {str(round(float(a), 1)): float(p2[:, i].mean()) for i, a in enumerate(psis)},
        "where": sectors,
        "tmax_needed_N": {"full_coverage": t_full, "quantiles_over_all_poses": q, "worst_among_clear_and_closed": float(Tw.max()) if len(Tw) else math.inf},
        "per_cable": {"stroke_mm_all_poses": np.ptp(ln, axis=0), "stroke_mm_held_poses": np.ptp(ln[use], axis=0), "arm_mm_max": np.sqrt(sw ** 2 + ax ** 2)[use].max(0),
                      "peak_speed_m_s": peak, "peak_speed_m_s_swing_and_axial_together": v_all[use].max(0), "peak_speed_m_s_loaded_180deg_s": (sw[use] * W_SWING_LOADED / 1e3).max(0)},
        "corner": {"tension_N": t_ref, "each_W": t_ref * peak, "sum_W": float(t_ref * peak.sum())},
        "pose_diagnostics": {"cable_within_10deg_of_flipping_sides": float((gam[use] > math.radians(170)).any(1).mean()), "max_wrap_deg": float(np.degrees(wrap[use].max()))},
    }
    return _r(out), dict(ok=p2, clear=by_dir(clear), closed=by_dir(closed), T=by_dir(T), R=R, bt=bt)


def leaves_body(lay, det, r, s, stride=37):
    """Of the held poses (every `stride`-th), the share where the free cable (thorax point to ball or humerus) is outside both skins, or behind the ribcage wall."""
    A = lay[0]
    idx = np.flatnonzero(det["ok"].ravel())[::stride]
    if not len(idx):
        return None
    out, cage = np.zeros(3), 0
    for q in idx:
        R = det["R"][q]
        P = []
        for i in range(len(A)):
            bt = det["bt"][q, i]
            B = R @ np.array([RHO * math.cos(bt), RHO * math.sin(bt), -lay[2][i]])
            X = A[i] + np.linspace(0, 1, 25)[:, None] * (B - A[i])
            nr = np.linalg.norm(X, axis=1)
            nrm = np.cross(A[i], B)
            if np.linalg.norm(np.cross(A[i], B - A[i])) / np.linalg.norm(B - A[i]) < r and nr.min() < r:       # wrapped: push the chord out to the ball (close enough to a 1 mm test)
                X = X * np.maximum(1, r / np.maximum(nr, 1e-6))[:, None]
            P.append(X)
        P = np.vstack(P) + s.sjc
        sk = np.maximum(np.maximum(s.sd_thorax(P), s.sd_arm(P, R)), s.R_B - np.linalg.norm(P - s.sjc, axis=1))
        out += [(sk < -e).any() for e in (0, 5, 10)]
        cage += bool((s.wall(P) < 0).any())
    return {"poses_sampled": int(len(idx)), "share_with_a_cable_outside_the_skin_by_more_than_0_5_10_mm": _r(out / len(idx)), "share_with_a_cable_through_the_ribcage_wall": _r(cage / len(idx))}


def lp_check(D, box):
    """The closed form against scipy's linprog: the least Tmax for sampled torques on the ellipsoid never exceeds it, and reaches it to within the sampling."""
    from scipy.optimize import linprog
    rng = np.random.default_rng(0)
    R = poses(D[:40], np.array([0.0]))
    worst, ratios = 0.0, []
    lay = hand(6)
    M, *_ , T = full_eval(lay, R, R_BALL, "ghost")
    cl_bad = 0
    for q in range(len(R)):
        res = linprog(np.zeros(6), A_eq=M[q].T, b_eq=np.zeros(3), bounds=[(1, None)] * 6)
        cl_bad += (res.status == 0) != bool(np.isfinite(T[q]))
        if not np.isfinite(T[q]) or T[q] > 1e5:
            continue
        best = 0.0
        for u in rng.normal(size=(150, 3)):
            u /= np.linalg.norm(u)
            tau = R[q] @ (u * np.array([TAU_SWING, TAU_SWING, TAU_AX]) * 1e3)
            z = linprog(np.r_[np.zeros(6), 1.0], A_eq=np.c_[M[q].T, np.zeros(3)], b_eq=tau, A_ub=np.c_[np.eye(6), -np.ones(6)], b_ub=np.zeros(6), bounds=[(T_MIN, None)] * 6 + [(0, None)])
            best = max(best, z.fun)
        ratios.append(best / T[q])
    return {"poses": len(R), "closure_disagreements": int(cl_bad), "poses_compared": len(ratios), "sampled_over_exact_min": _r(min(ratios)) if ratios else None, "sampled_over_exact_max": _r(max(ratios)) if ratios else None}


# ---- figure --------------------------------------------------------------------------------------------------------------------------

def figure(maps, D, sas):
    """maps: [(title, line under it, result, detail, layout), ...]; the sketch shows the last one."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ink, sub = "#0b0b0b", "#52514e"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "text.color": ink, "axes.labelcolor": sub, "xtick.color": sub, "ytick.color": sub})
    ph, th = sas.phi_theta(D)
    fig = plt.figure(figsize=(14.5, 7.4), facecolor="#fcfcfb")
    kinds = [("Held at every twist of the arm", "#2a78d6", "o"), ("Fails: a cable is blocked by the arm bone", "#eb6834", "s"),
             ("Fails: cables cannot push back in some direction", "#4a3aa7", "^"), ("Fails: needs more than 2000 N in a cable", "#1baf7a", "D")]
    for k, (title, line, best, det, lay) in enumerate(maps):
        causes = np.c_[(~det["clear"]).mean(1), (det["clear"] & ~det["closed"]).mean(1), (det["clear"] & det["closed"] & (det["T"] > T_OBJ)).mean(1)]
        kind = np.where(det["ok"].all(1), 0, 1 + np.argmax(causes, axis=1))
        ax = fig.add_axes([0.045 + 0.345 * k, 0.06, 0.27, 0.56], projection="polar", facecolor="#fcfcfb")
        for i, (lb, c, mk) in enumerate(kinds):
            m = kind == i
            ax.scatter(np.radians(ph[m]), th[m], s=9, c=c, marker=mk, lw=0, label=lb if k == 0 else None)
        ax.set_rlim(0, 185)
        ax.set_rticks([45, 90, 135, 180])
        ax.set_yticklabels(["45°", "90° level", "135°", "180° up"], fontsize=8, color=sub)
        ax.set_rlabel_position(215)
        ax.set_xticks(np.radians([0, 90, 180, 270]))
        ax.set_xticklabels(["out to\nthe side", "forward", "across\nthe body", "back"], fontsize=8.5)
        ax.tick_params(axis="x", pad=8)
        ax.grid(color="#e1e0d9", lw=0.7)
        ax.spines["polar"].set_color("#c3c2b7")
        x = 0.025 + 0.345 * k
        fig.text(x, 0.755, title, fontsize=11.5, weight="bold")
        fig.text(x, 0.70, line + f"\nHeld: {100 * best['coverage']['passes_at_2000N']:.0f}% of poses; {100 * (kind == 0).mean():.0f}% of directions at every twist.", fontsize=9, color=sub)
        if k == 0:
            fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.015, 0.875), ncol=4, frameon=False, fontsize=9.5, markerscale=2.2, columnspacing=1.6, handletextpad=0.3)
    fig.text(0.025, 0.945, f"No cable layout found holds the ball shoulder in every arm pose", fontsize=16, weight="bold")
    fig.text(0.025, 0.90, "Each dot is a direction the upper arm must point; the centre is the arm hanging down. A failed dot is coloured by its most common failure over the twist range.", fontsize=9.5, color=sub)
    best, lay = maps[-1][2], maps[-1][4]
    fig.text(0.715, 0.755, "Where those 6 cables attach", fontsize=11.5, weight="bold")
    fig.text(0.715, 0.70, "Black dot: chest end. Blue square: arm end. Same numbers.\nDrawn straight; a real cable bends over the ball.", fontsize=9, color=sub)
    for k, (i, t, xl) in enumerate(((1, "From the front", "outward   (mm)   to spine"), (0, "From the side", "back   (mm)   front"))):
        a = fig.add_axes([0.735 + 0.135 * k, 0.10, 0.115, 0.52], facecolor="#fcfcfb")
        a.add_patch(plt.Circle((0, 0), best["r_ball_mm"], fc="#e1e0d9", ec="#898781"))
        a.add_patch(plt.Rectangle((-RHO, -125), 2 * RHO, 125 - COL_FROM, fc="#f0efec", ec="#c3c2b7"))
        a.text(0, -121, "arm bone", ha="center", fontsize=7.5, color=sub)
        for q in range(best["n"]):
            A = lay[0][q]
            B = np.array([RHO * math.cos(lay[1][q]), RHO * math.sin(lay[1][q]), -lay[2][q]])
            a.plot([A[i], B[i]], [A[2], B[2]], color="#2a78d6", lw=1.5, alpha=0.7)
            a.plot(A[i], A[2], "o", ms=6, color=ink)
            a.plot(B[i], B[2], "s", ms=5, color="#2a78d6")
            a.annotate(str(q + 1), (A[i], A[2]), xytext=(4 + 7 * (q % 3) - 7, 5 + 6 * (q % 2)), textcoords="offset points", fontsize=8.5)
        a.set_xlim((-40, 115) if i == 1 else (-90, 90))
        a.set_ylim(-128, 85)
        a.set_aspect("equal")
        a.set_title(t, fontsize=9.5)
        a.set_xlabel(xl, fontsize=8)
        a.tick_params(labelsize=7.5)
        for sp in ("top", "right"):
            a.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            a.spines[sp].set_color("#c3c2b7")
    out = PKG / "figures/ball_socket.png"
    out.parent.mkdir(exist_ok=True)
    fig.savefig(out, dpi=140, metadata={"Software": None})
    plt.close(fig)


def deep(n=6, variant="drum", gens=6):
    """One-off, not part of main(): `gens` times the search, restarted from the tracked best, to see whether the coverage has levelled off."""
    from scipy.spatial import cKDTree
    D, box, *_ = required()
    Q, s = room()
    _G.update(D=D, box=box, Q=Q, tree=cKDTree(Q), sjc=s.sjc)
    b = json.loads((PKG / "data/ball_socket.json").read_text())["best"][f"{variant}_n{n}"]
    lay = [np.array([c["thorax_anchor_rel_sjc_mm"] for c in b["cables"]]), np.radians([c["humeral_azimuth_deg"] for c in b["cables"]]),
           np.array([c["humeral_depth_mm"] for c in b["cables"]]), np.array([float(c.get("winding", 1)) for c in b["cables"]])]
    STAGE1["gens"] *= gens
    STAGE2["gens"] *= gens
    with Pool(4) as pool:
        for a, (c, _) in pool.map(job, [(variant, n, R_BALL, sd, st) for sd in (11, 12) for st in ([lay], [])], chunksize=1):
            print(a, round(c, 4), flush=True)


def main():
    from scipy.spatial import cKDTree
    D, box, n_all, gap, sas = required()
    Q, s = room()
    _G.update(D=D, box=box, Q=Q, tree=cKDTree(Q), sjc=s.sjc)
    got, best = [], {}
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        waves = [[j for j in JOBS if j[1] == 4], [j for j in JOBS if j[1] == 5], [j for j in JOBS if j[1] == 6 and j[2] == R_BALL], [j for j in JOBS if j[1] == 8 or j[2] != R_BALL]]
        for wave in waves:
            todo = []
            for v, n, r in wave:
                have = [best[k] for k in best if k[0] == v and k[1] <= n]
                todo += [(v, n, r, sd, have) for sd in SEEDS]
            todo.sort(key=lambda a: -a[1] * (3 if a[0] == "drum" else 1))
            res = pool.map(job, todo, chunksize=1)
            got += res
            for v, n, r in wave:
                best[(v, n, r)] = max((b for a, b in res if a[:3] == (v, n, r)), key=lambda b: b[0])[1]
    out = {"inputs": {
        "sjc_mm": _r(s.sjc), "required_directions": {"count": n_all, "used": len(D), "largest_gap_deg": _r(gap), "from": "analysis/shoulder_axis_search.py entries A1, A2, A3, B1",
                                                     "thinning": "farthest-point, started from neutral, the three arc ends and the two B1 corners"},
        "axial_box_deg": {"external": box[0], "internal": box[1], "samples": N_PSI, "from": "snapshot#/shoulder_external_rotation, snapshot#/shoulder_internal_rotation (data/shoulder/inputs/demand.yaml, axial.box over_R, swing-twist zero)"},
        "demand_ellipsoid_Nm": {"swing": TAU_SWING, "axial": TAU_AX, "from": "task: 1.25 x 12.1 and 1.25 x 6.0"}, "speeds": {"swing_deg_s": 331.8, "swing_loaded_deg_s": 180.0, "axial_rad_s": W_AX, "from": "task"},
        "tension_N": {"min": T_MIN, "tested": T_SET, "cable_allowed": T_CABLE, "allowed_from": "docs/memos/memo94-actuator-map.md"},
        "humeral_anchor": {"radius_mm": RHO, "depth_mm": [L_LO, L_HI]}, "thorax_anchor": {"margin_mm": A_MARGIN, "reach_mm": [A_CLEAR, A_REACH], "lattice_points": int(len(Q)), "from": "scripts/geom.py margin(P, 'T')",
                                                                                         "most_lateral_point_mm": _r(float(Q[:, 1].min()))},
        "search": {"stage1": STAGE1, "stage2": STAGE2, "seeds": SEEDS, "larger_n_started_from_smaller_best": True, "layouts_per_job": len(SEEDS) * (STAGE1["pop"] * (STAGE1["gens"] + 1) + STAGE2["pop"] * (STAGE2["gens"] + 1))}},
        "lp_check": lp_check(D, box), "best": {}, "hand_made": {}}
    keep = {}
    for v, n, r in JOBS:
        runs = [b for a, b in got if a[:3] == (v, n, r)]
        c, lay = max(runs, key=lambda b: b[0])
        res, det = describe(lay, D, box, r, v, sas)
        res["coverage_at_2000N_per_seed"] = _r([b[0] for b in runs])
        res["paths"] = leaves_body(lay, det, r, s)
        key = f"{v}_n{n}" + ("" if r == R_BALL else f"_r{int(r)}")
        out["best"][key] = res
        keep[key] = (res, det, lay)
    for v in ("strict", "drum"):
        for n in (4, 5, 6, 8):
            res, _ = describe(hand(n), D, box, R_BALL, v, sas)
            res["muscles"] = [m[0] for m in MUSCLES[:n]]
            out["hand_made"][f"{v}_n{n}"] = res
    corners = {k: t * w for k, (t, w) in GIMBAL.items()}
    out["gimbal"] = _r({"axes": 3, "corners_W": corners, "sum_W": sum(corners.values())})
    (PKG / "data").mkdir(exist_ok=True)
    (PKG / "data/ball_socket.json").write_text(json.dumps(_r(out), indent=1) + "\n", encoding="utf-8", newline="\n")
    top = max(("strict_n4", "strict_n5", "strict_n6"), key=lambda k: keep[k][0]["coverage"]["passes_at_2000N"])
    figure([(f"Plain cables ({keep[top][0]['n']})", "A cable may bend over the ball but not cut through the bone.", *keep[top]),
            ("Cables that may wind round the bone (6)", "Kinder rule: grooves on the bone let cables wind round it.", *keep["drum_n6"])], D, sas)
    for sect in ("best", "hand_made"):
        for k, b in out[sect].items():
            c = b["coverage"]
            print(sect, k, {a: c[a] for a in c}, "T", b["tmax_needed_N"]["full_coverage"], b.get("coverage_at_2000N_per_seed"), b.get("paths"), b["corner"]["sum_W"])
    print(out["lp_check"], out["gimbal"], out["inputs"]["required_directions"], len(Q))


if __name__ == "__main__":
    main()
