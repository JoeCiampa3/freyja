"""analysis/shoulder_demand.py (shoulder demand brief): torque and speed per hardware axis of the shoulder gimbal, for adr-0025's placement check.

The gimbal (memo 66, the brief's Conventions): three axes intersecting at the SJC, right arm, thorax model frame (x anterior, y left, z up).
  a1 = u1 (data/shoulder/axis_search.json#/basins/1/u1, normalised, upper end up-behind-lateral), fixed in the thorax;
  a2(q) = R(u1, q1) a2(0), a2(0) = unit(u1 x d0), d0 = (0, 0, -1);
  a3(q) = R(u1, q1) R(a2(0), q2) a3(0), a3(0) = (0, 0, 1), along the humerus pointing proximally.
  The humerus orientation is R(q) = R(u1, q1) R(a2(0), q2) R(a3(0), q3) applied to the neutral humerus frame, which is the model's upper-arm frame
  at q = 0 (humerus straight down; elbow at 90 deg puts the forearm anterior). Positive q3 is internal rotation.
Joint rates q_dot = A^-1 omega with A = [a1 a2 a3]. Joint torques tau_j = a_j . M for a moment M at the SJC.

The anatomical description of a pose is the humeral direction d(phi, theta) (ISB humerothoracic Y-X-Y, memo 66) and the axial rotation psi, whose
zero at each direction is the minimal swing from the neutral hanging arm (Joe's ruling this session): R = Rz(phi) Rx(-theta) Rz(psi - phi), i.e.
ISB's phi + psi. The ISB third angle and gimbal q3 are sensitivity rows of D2. The map to the gimbal is the inverse kinematics on R.

Mass properties are read by address from the snapshot (upper arm, forearm, hand); the payload is a point mass at the hand's centre of mass; the
gimbal's intermediate links are massless (decision 5). D2 is the gravity moment M = sum r_i x m_i g. D3 is the moment the shoulder supplies for a
rigid arm swinging about a fixed axis: M_req = I_O alpha + omega x (I_O omega) - sum r_i x m_i g (G6 pins this sign by energy).

No arguments. Writes data/shoulder/demand.json (generated, tracked, banner keys, no timestamp), and, when matplotlib is installed, untracked plots
in data/shoulder/map/.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import shoulder_axis_search as sas  # noqa: E402

INPUTS = "data/shoulder/inputs/demand.yaml"
OUT = "data/shoulder/demand.json"
MODEL = "sim/models/freyja.xml"
MAP_DIR = "data/shoulder/map"
INPUT_FILES = (INPUTS, sas.INPUTS, sas.OUT, "params/snapshot.csv", MODEL, "analysis/shoulder_demand.py", "analysis/shoulder_axis_search.py")
SEG_KEYS = ("mass", "com_x", "com_y", "com_z", "ixx", "iyy", "izz", "ixy", "ixz", "iyz", "pos_x", "pos_y", "pos_z", "length")
ELBOW_AXIS = np.array([0.0, -1.0, 0.0])   # in the upper-arm frame: positive flexion swings the forearm anterior (the brief's neutral); G3 checks
                                          # it against the model's elbow_right through the elbow torque
G3_JOINTS = ("shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right", "elbow_right")
PAYLOADS = ("design", "nominal", "none")

# tolerances: the brief's gates, and my choices (each set before any run, none moved after)
G1_TOL = 0.005                 # brief G1, N m
G2_TOL = 1e-9                  # brief G2, N m
G3_TOL = 1e-6                  # brief G3, N m
G3_CASES, G3_SEED = 5, 0       # brief G3: five random orientations, elbow 0 and 90; the seed is mine
G4_RT_TOL = 1e-12              # brief G4: IK then FK, max abs element of the rotation matrix
G4_SIGMA_TOL = 1e-9            # brief G4
G4_GAIN_TOL = 1e-3             # brief G4: the worst 1/sigma_min over R against memo 66 (Joe's ruling this session: G4 checks 1/sigma_min)
G4_NEUTRAL_TOL = 1e-12         # brief G4
SINGULAR_TOL = 1e-6            # brief: a pose whose A is singular to this is a finding
G5_TOL = 1e-9                  # brief G5
G6_TOL = 1e-6                  # brief G6, J
N_SAMPLES = 401                # D3: samples per stroke, uniform in time (step T/400); mine, chosen before any run; a refinement row reports
N_REFINE = 1601                #     the governing trials again at 1601
KEEP_EVERY = 4                 # D3: the stored (tau, q_dot) samples are every 4th, 101 per trial, rounded to 1e-4 (N m, rad/s)
SAMPLE_ROUND = 4
GL_NODES = 64                  # G6: Gauss-Legendre nodes for the work integral (the integrand is smooth; 64 nodes reach float precision)
FD_H = 0.01                    # G5: finite-difference step as a fraction of T; 7-point stencils, exact for the quintic profile
SPHERE_N = 10_000              # D2: Fibonacci directions for the whole-sphere maximum (spacing about 2 deg); the exact bound is closed form
SPHERE_AXIAL_STEP = 5.0        # D2: axial rotation over the full circle on the sphere, deg
PERCENTILES = (50, 95, 100)    # brief D1; numpy's default (linear) interpolation over R's distinct directions
SIG = 10                       # significant digits kept in the output


# ---- small helpers ----------------------------------------------------------------------------------------------------------------------------

def _r(x, sig: int = SIG):
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_r(v, sig) for v in x]
    x = float(x)
    return 0.0 if x == 0 else float(f"{x:.{sig}g}")


def rodrigues(axis, angle):
    """Rotation matrices about unit `axis` (3,) or (n, 3) by `angle` (scalar or (n,)), radians. Returns (3, 3) or (n, 3, 3)."""
    axis = np.asarray(axis, float)
    angle = np.asarray(angle, float)
    single = axis.ndim == 1 and angle.ndim == 0
    ax, an = np.atleast_2d(axis), np.atleast_1d(angle).reshape(-1)
    n = max(ax.shape[0], an.shape[0])
    ax, an = np.broadcast_to(ax, (n, 3)), np.broadcast_to(an, (n,))
    K = np.zeros((ax.shape[0], 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -ax[:, 2], ax[:, 1], -ax[:, 0]
    K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = ax[:, 2], -ax[:, 1], ax[:, 0]
    s, c = np.sin(an)[:, None, None], np.cos(an)[:, None, None]
    R = np.eye(3) + s * K + (1 - c) * (K @ K)
    return R[0] if single else R


def Rz(a):
    a = np.asarray(a, float)
    c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)


def Rx(a):
    a = np.asarray(a, float)
    c, s, z, o = np.cos(a), np.sin(a), np.zeros_like(a), np.ones_like(a)
    return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)


def d_of(phi_deg, theta_deg):
    return sas.d_of(phi_deg, theta_deg, "right")


def anatomical(phi_deg, theta_deg, psi_deg, zero: str = "swing_twist"):
    """Humerus orientation (n, 3, 3) from plane of elevation, elevation and axial rotation, degrees. `zero`: swing_twist (primary, Joe's ruling),
    isb (the ISB Y-X-Y third angle). Model frame: ISB's thorax Y is the model's z and ISB's Z is -y, a proper rotation, so the signs carry."""
    p, t, s = (np.radians(np.asarray(v, float)) for v in (phi_deg, theta_deg, psi_deg))
    base = Rz(p) @ Rx(-t)
    if zero == "swing_twist":
        return base @ Rz(s - p)
    if zero == "isb":
        return base @ Rz(s)
    raise ValueError(zero)


def forearm_direction(elbow_deg: float) -> np.ndarray:
    """The forearm's distal direction in the upper-arm frame at an elbow angle (0: straight down; 90: anterior)."""
    return rodrigues(ELBOW_AXIS, math.radians(elbow_deg)) @ np.array([0.0, 0.0, -1.0])


def gains(A):
    """Per-axis gain g_j = |row_j(A^-1)| (brief D1), (n, 3)."""
    return np.linalg.norm(np.linalg.inv(A), axis=2)


def min_jerk_constants() -> dict:
    """The peak velocity and acceleration factors of p(s) = 10 s^3 - 15 s^4 + 6 s^5, from the polynomial's critical points (brief G5)."""
    P = np.polynomial.Polynomial([0, 0, 0, 10, -15, 6])
    v, a, j = P.deriv(1), P.deriv(2), P.deriv(3)
    sv = [r.real for r in a.roots() if abs(r.imag) < 1e-12 and 0 < r.real < 1]
    sa = [r.real for r in j.roots() if abs(r.imag) < 1e-12 and 0 <= r.real <= 1]
    kv = max(abs(v(s)) for s in sv)
    ka = max(abs(a(s)) for s in sa)
    return {"peak_velocity": float(kv), "peak_velocity_at_s": float(sv[int(np.argmax([abs(v(s)) for s in sv]))]),
            "peak_acceleration": float(ka), "peak_acceleration_at_s": float(min(s for s in sa if abs(abs(a(s)) - ka) < 1e-12)),
            "P": P, "v": v, "a": a}


# ---- inputs -----------------------------------------------------------------------------------------------------------------------------------

class Arm:
    """The arm's mass properties in the upper-arm frame (metres, kg), from snapshot addresses."""

    def __init__(self, seg: dict):
        self.seg = seg
        u, f, h = seg["upper_arm_right"], seg["forearm_right"], seg["hand_right"]
        self.m_ua, self.m_fa, self.m_h = u["mass"], f["mass"], h["mass"]
        self.c_ua, self.c_fa, self.c_h = (np.array([s["com_x"], s["com_y"], s["com_z"]]) for s in (u, f, h))
        self.I_ua, self.I_fa, self.I_h = (self._I(s) for s in (u, f, h))
        self.E = np.array([f["pos_x"], f["pos_y"], f["pos_z"]])       # elbow centre in the upper-arm frame
        self.Hp = np.array([h["pos_x"], h["pos_y"], h["pos_z"]])      # wrist centre in the forearm frame
        self.L_ua, self.L_fa = u["length"], f["length"]

    @staticmethod
    def _I(s):
        return np.array([[s["ixx"], s["ixy"], s["ixz"]], [s["ixy"], s["iyy"], s["iyz"]], [s["ixz"], s["iyz"], s["izz"]]])

    def scaled_mass(self, which: str, k: float) -> "Arm":
        seg = {n: dict(v) for n, v in self.seg.items()}
        seg[f"{which}_right"]["mass"] *= k
        return Arm(seg)

    def points(self, elbow_deg: float, payload_kg: float):
        """[(mass, centre in the upper-arm frame, inertia about the centre in the upper-arm frame)] for the upper arm, forearm, hand, payload."""
        Re = rodrigues(ELBOW_AXIS, math.radians(elbow_deg))
        hand = self.E + Re @ (self.Hp + self.c_h)
        return [(self.m_ua, self.c_ua, self.I_ua), (self.m_fa, self.E + Re @ self.c_fa, Re @ self.I_fa @ Re.T),
                (self.m_h, hand, Re @ self.I_h @ Re.T), (payload_kg, hand, np.zeros((3, 3)))]

    def first_moment(self, elbow_deg, payload_kg) -> np.ndarray:
        return sum(m * c for m, c, _ in self.points(elbow_deg, payload_kg))

    def inertia_O(self, elbow_deg, payload_kg) -> np.ndarray:
        """The rigid arm's inertia about the SJC in the upper-arm frame."""
        J = np.zeros((3, 3))
        for m, c, I in self.points(elbow_deg, payload_kg):
            J += I + m * (c @ c * np.eye(3) - np.outer(c, c))
        return J

    def mass(self, payload_kg) -> float:
        return self.m_ua + self.m_fa + self.m_h + payload_kg


class Gimbal:
    def __init__(self, u1):
        u1 = np.asarray(u1, float)
        self.u1_raw = u1
        self.u1 = u1 / np.linalg.norm(u1)
        a = np.cross(self.u1, [0.0, 0.0, -1.0])
        self.a20 = a / np.linalg.norm(a)
        self.ez = np.array([0.0, 0.0, 1.0])
        self.q2_star = math.acos(self.u1[2])              # the angle from u1 to straight up: q2 = 0 at neutral on this branch

    def parts(self, q):
        q = np.atleast_2d(q)
        R1 = rodrigues(self.u1, q[:, 0])
        R2 = rodrigues(self.a20, q[:, 1])
        return R1, R2, Rz(q[:, 2])

    def fk(self, q):
        R1, R2, R3 = self.parts(q)
        return R1 @ R2 @ R3

    def axes(self, q):
        """A = [a1 a2 a3] at q, (n, 3, 3), columns the axes in the thorax frame."""
        R1, R2, _ = self.parts(q)
        n = R1.shape[0]
        A = np.empty((n, 3, 3))
        A[:, :, 0] = self.u1
        A[:, :, 1] = R1 @ self.a20
        A[:, :, 2] = (R1 @ R2) @ self.ez
        return A

    def ik(self, R):
        """q (n, 3) on the branch q2 = acos(u1_z) - acos(u1 . a3), which is 0 at neutral and continuous away from the singular line."""
        R = np.asarray(R, float)
        if R.ndim == 2:
            R = R[None]
        a3 = R[:, :, 2]
        c = np.clip(a3 @ self.u1, -1.0, 1.0)
        q2 = self.q2_star - np.arccos(c)
        v = np.cos(q2)[:, None] * self.ez + np.sin(q2)[:, None] * np.cross(self.a20, self.ez)
        pv = v - (v @ self.u1)[:, None] * self.u1
        pa = a3 - (a3 @ self.u1)[:, None] * self.u1
        q1 = np.arctan2(np.cross(pv, pa) @ self.u1, np.einsum("ni,ni->n", pv, pa))
        R1, R2, _ = self.parts(np.column_stack([q1, q2, np.zeros_like(q1)]))
        X = np.swapaxes(R1 @ R2, 1, 2) @ R
        q3 = np.arctan2(X[:, 1, 0], X[:, 0, 0])
        return np.column_stack([q1, q2, q3])


class Context:
    def __init__(self, root, inp, u1, memo66, arm, axial_deg, elbow_deg, gravity, payload_kg, rom, sas_inputs, keys):
        self.root, self.inp, self.arm, self.gravity = root, inp, arm, gravity
        self.gimbal = Gimbal(u1)
        self.memo66, self.axial_deg, self.elbow_deg, self.payload_kg = memo66, axial_deg, elbow_deg, payload_kg
        self.rom, self.sas_inputs, self.keys = rom, sas_inputs, keys

    @classmethod
    def load(cls, root=ROOT) -> "Context":
        from thread import build as tb
        root = Path(root)
        inp = yaml.safe_load((root / INPUTS).read_text(encoding="utf-8"))
        b = tb.build_root(root)

        def res(a):
            ok, v = b.resolve(a)
            if not ok:
                raise ValueError(f"{a} does not resolve: {v}")
            return v
        A = inp["addresses"]
        keys = []
        seg = {}
        for s in A["segments"]:
            seg[s] = {}
            for k in SEG_KEYS:
                addr = f"snapshot#/{s}_{k}"
                seg[s][k] = float(res(addr))
                keys.append(addr)
        u1 = [float(v) for v in res(A["u1"])]
        memo66 = {"rate_gain": float(res(A["memo66_rate_gain"])), "floor_deg": float(res(A["memo66_floor_deg"]))}
        ir, er, ee = float(res(A["internal_rotation"])), float(res(A["external_rotation"])), float(res(A["elbow_extension"]))
        keys += [A["internal_rotation"], A["external_rotation"], A["elbow_extension"]]
        rom = sas.read_rom(root)
        keys += list(rom)
        gravity = np.array(inp["gravity"]["value"], float)
        payload = {k: float(inp["payloads"][k]["value"]) for k in PAYLOADS}
        return cls(root, inp, u1, memo66, Arm(seg), (-er, ir), (-ee, float(inp["elbow"]["flexion_max"]["value"])), gravity, payload, rom,
                   sas.read_inputs(root), keys)

    def with_arm(self, arm: Arm) -> "Context":
        c = Context.__new__(Context)
        c.__dict__.update(self.__dict__)
        c.arm = arm
        return c


def grid(lo: float, hi: float, step: float) -> np.ndarray:
    """Multiples of `step` inside [lo, hi], with both ends appended when off the step (brief, Grids)."""
    v = np.arange(math.ceil(lo / step - 1e-9), math.floor(hi / step + 1e-9) + 1) * step
    return np.unique(np.concatenate([[lo], v, [hi]]))


def required_set(ctx: Context) -> dict:
    """R (A1, A2, A3, B1) and S1 to S4 as {name: (phi, theta, labels)}; A1 to A3 and B1, S1 to S3 through memo 66's own builder."""
    es = sas.entries(ctx.rom, ctx.sas_inputs, "right")
    out = {n: (es[n].phi, es[n].theta, es[n]) for n in ("A1", "A2", "A3", "B1", "S1", "S2", "S3")}
    s4 = ctx.inp["sensitivity"]["S4"]
    st = float(s4["step"]["value"])
    P, T = np.meshgrid(np.arange(s4["plane_min"]["value"], s4["plane_max"]["value"] + 1e-9, st),
                       np.arange(s4["elevation_min"]["value"], s4["elevation_max"]["value"] + 1e-9, st), indexing="ij")
    out["S4"] = (P.ravel().astype(float), T.ravel().astype(float), None)
    return out


def label(name, phi, theta):
    if name in ("A1", "A2"):
        return {"entry": name, "beta_deg": _r(theta)}
    if name == "A3":
        return {"entry": name, "alpha_deg": _r(theta)}
    return {"entry": name, "phi_deg": _r(phi), "theta_deg": _r(theta)}


# ---- gates G1 to G6 ---------------------------------------------------------------------------------------------------------------------------

def gate_g1(ctx: Context) -> dict:
    """Elbow static torque with the humerus hanging and the elbow at 90 (forearm horizontal), about the elbow axis, per payload."""
    out = {}
    g = ctx.gravity
    for k, mp in ctx.payload_kg.items():
        pts = ctx.arm.points(90.0, mp)[1:]
        Me = sum(np.cross(c - ctx.arm.E, m * g) for m, c, _ in pts)
        out[k] = abs(float(ELBOW_AXIS @ Me))
    ref = ctx.inp["gates"]["G1_elbow_static"]["value"]
    return {"values": {k: _r(v) for k, v in out.items()}, "reference": ref, "tolerance": G1_TOL, "pose": "humerus hanging, elbow 90 deg",
            "pass": all(abs(out[k] - ref[k]) <= G1_TOL for k in out)}


def gate_g2(ctx: Context) -> dict:
    """Arm horizontal (A3 at 90 deg, lateral), elbow straight, 1 kg: |M| against sum m_i g r_i along the arm. The axial rotation is the one that
    puts the off-axis part of the first moment vertical, where the two are equal; the largest |M| over axial rotation is reported beside it."""
    mp = ctx.payload_kg["design"]
    p = ctx.arm.first_moment(0.0, mp)
    S = anatomical([0.0], [90.0], [0.0])[0]
    d = S @ np.array([0, 0, -1.0])
    h = np.cross(d, [0, 0, 1.0])
    h /= np.linalg.norm(h)
    w = S.T @ h
    psi = math.atan2(w[1], w[0]) + math.pi / 2 - math.atan2(p[1], p[0])
    R = S @ Rz(psi)
    M = np.cross(R @ p, ctx.gravity)
    gn = float(np.linalg.norm(ctx.gravity))
    closed = gn * sum(m * -c[2] for m, c, _ in ctx.arm.points(0.0, mp))
    return {"M_Nm": _r(np.linalg.norm(M), 15), "closed_form_Nm": _r(closed, 15), "difference_Nm": _r(abs(np.linalg.norm(M) - closed)),
            "axial_deg": _r(math.degrees(psi)), "max_over_axial_Nm": _r(gn * math.hypot(p[2], math.hypot(p[0], p[1]))),
            "hand_estimate_Nm": ctx.inp["gates"]["G2_hand_estimate"]["value"], "tolerance": G2_TOL,
            "pass": bool(abs(np.linalg.norm(M) - closed) <= G2_TOL)}


def gate_g3(ctx: Context) -> dict:
    """The gravity moment at the shoulder (and elbow) against mujoco's inverse dynamics on the model, contacts and constraints disabled, at rest.
    The orientation is set through the model's shoulder joints and read back from the model (xmat), never re-chained here."""
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(ctx.root / MODEL))
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT) | int(mujoco.mjtDisableBit.mjDSBL_CONSTRAINT)
    d = mujoco.MjData(m)
    jid = {n: m.joint(n).id for n in G3_JOINTS}
    ua, th = m.body("upper_arm_right").id, m.body("thorax").id
    rng = np.random.default_rng(G3_SEED)
    cases, worst = [], 0.0
    for _ in range(G3_CASES):
        q = [rng.uniform(*m.jnt_range[jid[n]]) for n in G3_JOINTS[:3]]
        for e in (0.0, 90.0):
            d.qpos[:] = m.qpos0
            d.qvel[:] = 0.0
            d.qacc[:] = 0.0
            for n, v in zip(G3_JOINTS, q + [math.radians(e)]):
                d.qpos[m.jnt_qposadr[jid[n]]] = v
            mujoco.mj_inverse(m, d)
            Xth = d.xmat[th].reshape(3, 3)
            Rh = Xth.T @ d.xmat[ua].reshape(3, 3)
            g_th = Xth.T @ m.opt.gravity
            pts = ctx.arm.points(e, 0.0)
            M = sum(np.cross(Rh @ c, mm * g_th) for mm, c, _ in pts)
            elbow_th = Rh @ ctx.arm.E
            Me = sum(np.cross(Rh @ c - elbow_th, mm * g_th) for mm, c, _ in pts[1:])
            ours, theirs = [], []
            for n in G3_JOINTS:
                ax = Xth.T @ d.xaxis[jid[n]]
                ours.append(-float(ax @ (Me if n == "elbow_right" else M)))
                theirs.append(float(d.qfrc_inverse[m.jnt_dofadr[jid[n]]]))
            diff = max(abs(a - b) for a, b in zip(ours, theirs))
            worst = max(worst, diff)
            cases.append({"q_deg": _r(np.degrees(q)), "elbow_deg": e, "ours_Nm": _r(ours), "mujoco_Nm": _r(theirs), "difference_Nm": _r(diff)})
    return {"cases": cases, "max_abs_difference_Nm": _r(worst), "tolerance": G3_TOL, "gravity_model": _r(m.opt.gravity),
            "gravity_inputs": _r(ctx.gravity), "pass": bool(worst <= G3_TOL and np.allclose(m.opt.gravity, ctx.gravity, rtol=0, atol=1e-15))}


def gate_g4(ctx: Context, phi, th, R_all: np.ndarray) -> dict:
    gb = ctx.gimbal
    q = gb.ik(R_all)
    rt = float(np.abs(gb.fk(q) - R_all).max())
    A = gb.axes(gb.ik(anatomical(phi, th, np.zeros(len(phi)))))
    s = np.linalg.svd(A, compute_uv=False)[:, -1]
    c = np.einsum("i,ni->n", gb.u1, A[:, :, 2])
    sig = float(np.abs(s - np.sqrt(1 - np.abs(c))).max())
    worst = float((1 / np.sqrt(1 - np.abs(c))).max())
    g = gains(A)
    R0 = gb.fk(np.zeros((1, 3)))[0]
    neutral = max(float(np.abs(R0 - np.eye(3)).max()), float(np.abs(R0 @ forearm_direction(90.0) - [1, 0, 0]).max()))
    return {"round_trip_max": _r(rt), "round_trip_orientations": int(len(R_all)), "sigma_formula_max": _r(sig), "worst_rate_gain": _r(worst),
            "memo66_rate_gain": _r(ctx.memo66["rate_gain"]), "worst_per_axis_gain": _r(g.max(axis=0)), "neutral_max": _r(neutral),
            "least_sigma_min": _r(s.min()), "singular_poses": int((s < SINGULAR_TOL).sum()),
            "tolerances": {"round_trip": G4_RT_TOL, "sigma": G4_SIGMA_TOL, "gain": G4_GAIN_TOL, "neutral": G4_NEUTRAL_TOL},
            "note": "the worst gain is checked as 1/sigma_min, memo 66's rate gain (Joe's ruling this session); the per-axis g_j of D1 is reported beside it",
            "pass": bool(rt <= G4_RT_TOL and sig <= G4_SIGMA_TOL and abs(worst - ctx.memo66["rate_gain"]) <= G4_GAIN_TOL and neutral <= G4_NEUTRAL_TOL)}


# ---- strokes ----------------------------------------------------------------------------------------------------------------------------------

FAMILIES = {"sagittal": np.array([0.0, -1.0, 0.0]),     # flexion positive (A1); negative angles are extension (A2)
            "abduction": np.array([-1.0, 0.0, 0.0])}    # A3


def stroke_starts(ctx: Context) -> dict:
    A = float(ctx.inp["swing"]["amplitude"]["value"])
    st = float(ctx.inp["swing"]["start_step"]["value"])
    flex, ext, abd = (ctx.rom[a] for a in sas.ROM_ADDRESSES)
    arcs = {"sagittal": (-ext, flex), "abduction": (0.0, abd)}
    return {f: [float(v) for v in grid(lo, hi - A, st) if abs(v / st - round(v / st)) < 1e-9] for f, (lo, hi) in arcs.items()}, A


class Stroke:
    """A rigid 90 deg minimum-jerk rotation of the arm from the neutral frame about a family's fixed axis, at peak arm speed omega_pk."""

    def __init__(self, ctx: Context, family: str, start_deg: float, amp_deg: float, wpk_deg: float, s=None):
        self.ctx, self.family, self.start, self.amp, self.wpk = ctx, family, start_deg, amp_deg, wpk_deg
        k = min_jerk_constants()
        self.k = k
        A = math.radians(amp_deg)
        self.T = k["peak_velocity"] * A / math.radians(wpk_deg)
        self.s = np.linspace(0.0, 1.0, N_SAMPLES) if s is None else np.asarray(s, float)
        self.t = self.s * self.T
        self.axis = FAMILIES[family]
        self.beta = math.radians(start_deg) + A * k["P"](self.s)
        self.bdot = A * k["v"](self.s) / self.T
        self.bddot = A * k["a"](self.s) / self.T ** 2
        self.R = rodrigues(self.axis, self.beta)
        self.w = self.bdot[:, None] * self.axis
        self.al = self.bddot[:, None] * self.axis
        q = ctx.gimbal.ik(self.R)
        q[:, 0], q[:, 2] = np.unwrap(q[:, 0]), np.unwrap(q[:, 2])
        self.q = q
        self.A = ctx.gimbal.axes(q)
        self.qdot = np.linalg.solve(self.A, self.w[:, :, None])[:, :, 0]

    def moment(self, elbow_deg: float, payload_kg: float, gravity_sign: float = 1.0):
        """M_req(t) = I_O alpha + omega x (I_O omega) - sum r x m g, thorax frame, (n, 3)."""
        arm = self.ctx.arm
        J = self.R @ arm.inertia_O(elbow_deg, payload_kg) @ np.swapaxes(self.R, 1, 2)
        Jw = np.einsum("nij,nj->ni", J, self.w)
        Ja = np.einsum("nij,nj->ni", J, self.al)
        Mg = np.cross(self.R @ arm.first_moment(elbow_deg, payload_kg), self.ctx.gravity)
        return Ja + np.cross(self.w, Jw) - gravity_sign * Mg

    def tau(self, elbow_deg, payload_kg, gravity_sign: float = 1.0):
        return np.einsum("nij,ni->nj", self.A, self.moment(elbow_deg, payload_kg, gravity_sign))


def gate_g5(ctx: Context) -> dict:
    """The constants from the polynomial; one stroke's omega and alpha recovered numerically from its rotation matrices (7-point stencils on the
    rotation angle, exact for the quintic) at the two peak instants."""
    k = min_jerk_constants()
    amp, wpk = 90.0, 360.0
    st = Stroke(ctx, "abduction", 0.0, amp, wpk, s=[0.0])
    T, A = st.T, math.radians(amp)
    h = FD_H

    def angle(sv):
        R = rodrigues(FAMILIES["abduction"], A * k["P"](np.asarray(sv)))
        ax = FAMILIES["abduction"]
        sn = 0.5 * np.einsum("i,ni->n", ax, np.stack([R[:, 2, 1] - R[:, 1, 2], R[:, 0, 2] - R[:, 2, 0], R[:, 1, 0] - R[:, 0, 1]], -1))
        cs = 0.5 * (np.trace(R, axis1=1, axis2=2) - 1)
        return np.arctan2(sn, cs)
    off = np.arange(-3, 4) * h
    c1 = np.array([-1, 9, -45, 0, 45, -9, 1]) / 60.0
    c2 = np.array([2, -27, 270, -490, 270, -27, 2]) / 180.0
    w_num = float(c1 @ angle(k["peak_velocity_at_s"] + off)) / (h * T)
    a_num = float(c2 @ angle(k["peak_acceleration_at_s"] + off)) / (h * T) ** 2
    w_ref, a_ref = k["peak_velocity"] * A / T, k["peak_acceleration"] * A / T ** 2
    return {"peak_velocity_factor": _r(k["peak_velocity"]), "peak_acceleration_factor": _r(k["peak_acceleration"]),
            "peak_velocity_at_s": _r(k["peak_velocity_at_s"]), "peak_acceleration_at_s": _r(k["peak_acceleration_at_s"]),
            "stroke": {"family": "abduction", "start_deg": 0.0, "amplitude_deg": amp, "omega_pk_deg_s": wpk, "T_s": _r(T)},
            "omega_numeric_rad_s": _r(w_num), "omega_reference_rad_s": _r(w_ref), "omega_difference": _r(abs(w_num - w_ref)),
            "alpha_numeric_rad_s2": _r(a_num), "alpha_reference_rad_s2": _r(a_ref), "alpha_difference": _r(abs(a_num - a_ref)),
            "tolerance": G5_TOL, "pass": bool(abs(w_num - w_ref) <= G5_TOL and abs(a_num - a_ref) <= G5_TOL)}


G6_TRIAL = {"family": "abduction", "start_deg": 0.0, "omega_pk_deg_s": 360.0, "elbow_deg": 90.0, "payload": "none"}   # mine: lifts the arm 90 deg


def gate_g6(ctx: Context, gravity_sign: float = 1.0) -> dict:
    """The work sum_j tau_j q_dot_j over the stroke, through the gimbal, against the change in kinetic plus potential energy."""
    x, w = np.polynomial.legendre.leggauss(GL_NODES)
    s = 0.5 * (x + 1)
    tr = G6_TRIAL
    amp = float(ctx.inp["swing"]["amplitude"]["value"])
    st = Stroke(ctx, tr["family"], tr["start_deg"], amp, tr["omega_pk_deg_s"], s=s)
    mp = ctx.payload_kg[tr["payload"]]
    tau = st.tau(tr["elbow_deg"], mp, gravity_sign)
    work = float(0.5 * st.T * np.sum(w * np.einsum("nj,nj->n", tau, st.qdot)))
    ends = Stroke(ctx, tr["family"], tr["start_deg"], amp, tr["omega_pk_deg_s"], s=[0.0, 1.0])
    p = ctx.arm.first_moment(tr["elbow_deg"], mp)
    pe = [-float(ctx.gravity @ (R @ p)) for R in ends.R]
    J = ctx.arm.inertia_O(tr["elbow_deg"], mp)
    ke = [0.5 * float(wv @ (R @ J @ R.T) @ wv) for R, wv in zip(ends.R, ends.w)]
    dE = (pe[1] + ke[1]) - (pe[0] + ke[0])
    return {"trial": tr, "work_J": _r(work, 15), "delta_energy_J": _r(dE, 15), "delta_potential_J": _r(pe[1] - pe[0]), "delta_kinetic_J": _r(ke[1] - ke[0]),
            "difference_J": _r(abs(work - dE)), "nodes": GL_NODES, "tolerance": G6_TOL, "pass": bool(abs(work - dE) <= G6_TOL)}


# ---- D1: speed --------------------------------------------------------------------------------------------------------------------------------

def unique_rows(D):
    _, idx = np.unique(np.round(D, 13), axis=0, return_index=True)
    return np.sort(idx)


def d1(ctx: Context, rs: dict, speeds: list, sourced: list) -> dict:
    gb = ctx.gimbal
    out = {"basis": "R = A1, A2, A3, B1; distinct directions; the gains do not depend on axial rotation (A has no q3)", "entries": {}}
    names = ("A1", "A2", "A3", "B1")
    phi = np.concatenate([rs[n][0] for n in names])
    th = np.concatenate([rs[n][1] for n in names])
    lab = [(n, p, t) for n in names for p, t in zip(rs[n][0], rs[n][1])]
    D = d_of(phi, th)
    keep = unique_rows(D)
    R0 = anatomical(phi, th, np.zeros_like(phi))
    A = gb.axes(gb.ik(R0))
    g = gains(A)
    sig = np.sqrt(1 - np.abs(np.einsum("i,ni->n", gb.u1, A[:, :, 2])))
    axes = {}
    for j in range(3):
        gj = g[keep, j]
        top = gj.max()
        at = [label(*lab[i]) for i in keep if g[i, j] >= top - 1e-9]
        axes[str(j + 1)] = {"max": _r(top), "where": at[:8], "n_at_max": len(at),
                            "percentiles": {str(p): _r(np.percentile(gj, p)) for p in PERCENTILES}}
    out["axes"] = axes
    out["rate_gain_1_over_sigma"] = {"max": _r((1 / sig[keep]).max()), "percentiles": {str(p): _r(np.percentile(1 / sig[keep], p)) for p in PERCENTILES},
                                     "note": "the bound on |q_dot| (the whole vector) per unit |omega|; memo 66's 'rate gain'"}
    out["least_angle_to_singular_line_deg"] = _r(math.degrees(math.acos(np.abs(np.einsum("i,ni->n", gb.u1, A[keep, :, 2])).max())))
    out["n_directions"] = int(len(keep))
    for n in ("S1", "S2", "S3", "S4"):
        p_, t_ = rs[n][0], rs[n][1]
        An = gb.axes(gb.ik(anatomical(p_, t_, np.zeros_like(p_))))
        gn = gains(An)
        i = int(np.argmax(gn[:, 0]))
        cn = np.abs(np.einsum("i,ni->n", gb.u1, An[:, :, 2]))
        out["entries"][n] = {"g_max": _r(gn.max(axis=0)), "where": label(n, p_[i], t_[i]), "rate_gain_max": _r((1 / np.sqrt(1 - cn)).max()),
                             "least_angle_deg": _r(math.degrees(math.acos(cn.max())))}
    gm = g[keep].max(axis=0)
    rg = (1 / sig[keep]).max()
    rows = []
    family_sourced = {float(s["speed_deg_s"]) for s in ctx.inp["speed"]["family"]["source"] if isinstance(s, dict)}
    named = [(f"{'sourced' if v in family_sourced else 'design'} {v:g} deg/s", v) for v in speeds]
    for name, w in named + sourced:
        wr = math.radians(w)
        rows.append({"row": name, "omega_pk_deg_s": _r(w), "per_axis_rad_s": _r(gm * wr), "per_axis_rpm": _r(gm * wr * 60 / (2 * math.pi)),
                     "vector_norm_bound_rad_s": _r(rg * wr)})
    out["joint_speed"] = rows
    return out, (phi, th, g, keep, lab)


# ---- D2: static -------------------------------------------------------------------------------------------------------------------------------

TIE_REL, TIE_ABS = 1e-9, 1e-12   # memo 96c: maxima within float noise are ties (testkit.attest's NOISE_REL and NOISE_ABS), broken by the search order


def _noise(x: float) -> float:
    return max(TIE_ABS, TIE_REL * abs(x))


def first_max(a) -> int:
    """The flat index of the first element within float noise of the maximum: |M| is constant over a family of poses, and a plain argmax lets the last
    bit, which differs between platforms, pick the pose (memo 96c)."""
    f = np.asarray(a, float).ravel()
    m = float(f.max())
    return int(np.flatnonzero(f >= m - _noise(m))[0])


def beats(v: float, best: float) -> bool:
    """v is a new maximum only beyond float noise of the one held, so a tie keeps the earlier pose."""
    return v > best + _noise(best)


def static_max(ctx: Context, phi, th, labels, axial, elbows, payload_kg, zero: str):
    """max |tau_j| and |M| over directions x axial x elbow, with the pose of each maximum."""
    gb = ctx.gimbal
    n = len(phi)
    D0 = anatomical(phi, th, np.zeros(n))
    A = gb.axes(gb.ik(D0))
    if zero == "gimbal_q3":
        base = gb.fk(np.column_stack([gb.ik(D0)[:, :2], np.zeros(n)]))
    else:
        base = Rz(np.radians(phi)) @ Rx(-np.radians(th))
    P = np.stack([ctx.arm.first_moment(e, payload_kg) for e in elbows], -1)        # (3, ne)
    best = np.full(4, -1.0)
    arg = [None] * 4
    for psi in axial:
        if zero == "swing_twist":
            rot = Rz(np.radians(psi - phi))
        elif zero == "isb":
            rot = Rz(np.full(n, math.radians(psi)))
        else:
            rot = Rz(np.full(n, math.radians(psi)))
        Rp = base @ (rot @ P)                                                       # (n, 3, ne)
        M = np.cross(Rp, ctx.gravity[None, :, None], axis=1)
        tau = np.abs(np.einsum("nij,nie->nje", A, M))
        vals = np.concatenate([tau, np.linalg.norm(M, axis=1)[:, None, :]], 1)    # (n, 4, ne)
        for j in range(4):
            flat = vals[:, j, :]
            i = first_max(flat)
            v = flat.flat[i]
            if best[j] < 0 or beats(v, best[j]):
                di, ei = divmod(i, flat.shape[1])
                best[j], arg[j] = v, (di, psi, elbows[ei])
    out = {}
    for j, key in enumerate(("1", "2", "3", "M")):
        di, psi, e = arg[j]
        pose = {**labels(di), "axial_deg": _r(psi), "elbow_deg": _r(e)}
        out[key] = {"max_Nm": _r(best[j]), "pose": pose}
    return out


def fibonacci_sphere(n: int) -> np.ndarray:
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    r = np.sqrt(1 - z * z)
    a = math.pi * (3 - math.sqrt(5)) * i
    return np.column_stack([r * np.cos(a), r * np.sin(a), z])


def d2(ctx: Context, rs: dict) -> dict:
    names = ("A1", "A2", "A3", "B1")
    phi = np.concatenate([rs[n][0] for n in names])
    th = np.concatenate([rs[n][1] for n in names])
    lab = [(n, p, t) for n in names for p, t in zip(rs[n][0], rs[n][1])]
    ax_step = float(ctx.inp["axial"]["step"]["value"])
    el_step = float(ctx.inp["elbow"]["step"]["value"])
    axial = grid(*ctx.axial_deg, ax_step)
    elbows = grid(*ctx.elbow_deg, el_step)
    sph = fibonacci_sphere(SPHERE_N)
    sp_phi, sp_th = sas.phi_theta(sph, "right")
    sph_axial = np.arange(-180.0, 180.0, SPHERE_AXIAL_STEP)
    out = {"grid": {"directions": int(len(phi)), "axial_deg": _r(axial), "elbow_deg": _r(elbows), "axial_zero": "swing_twist"}, "payloads": {}}
    gn = float(np.linalg.norm(ctx.gravity))
    for k, mp in ctx.payload_kg.items():
        row = {"payload_kg": mp}
        res = static_max(ctx, phi, th, lambda i: label(*lab[i]), axial, elbows, mp, "swing_twist")
        row["axes"] = {j: res[j] for j in ("1", "2", "3")}
        row["M"] = res["M"]
        row["sensitivity_axial_zero"] = {}
        for z in ("isb", "gimbal_q3"):
            r2 = static_max(ctx, phi, th, lambda i: label(*lab[i]), axial, elbows, mp, z)
            row["sensitivity_axial_zero"][z] = {j: r2[j]["max_Nm"] for j in ("1", "2", "3", "M")}
        bound = gn * max(float(np.linalg.norm(ctx.arm.first_moment(e, mp))) for e in elbows)
        row["sphere_bound_M_Nm"] = _r(bound)
        sres = static_max(ctx, sp_phi, sp_th, lambda i: {"entry": "sphere", "phi_deg": _r(sp_phi[i]), "theta_deg": _r(sp_th[i])},
                          sph_axial, elbows, mp, "swing_twist")
        row["sphere"] = {"note": f"upper bound: {SPHERE_N} Fibonacci directions x the full axial circle at {SPHERE_AXIAL_STEP} deg x the elbow grid; "
                                 "sphere_bound_M_Nm is the exact bound g max_e |first moment|",
                         **{j: sres[j] for j in ("1", "2", "3", "M")}}
        row["exceeds_bound"] = bool(res["M"]["max_Nm"] > bound + 1e-9)
        out["payloads"][k] = row
    return out


# ---- D3: swing --------------------------------------------------------------------------------------------------------------------------------

def _peaks(st: Stroke, tau: np.ndarray) -> dict:
    qd, P = np.abs(st.qdot), np.abs(tau * st.qdot)
    out = {}
    for j in range(3):
        iq, it, ip = int(np.argmax(qd[:, j])), int(np.argmax(np.abs(tau[:, j]))), int(np.argmax(P[:, j]))
        out[str(j + 1)] = {"qdot_rad_s": _r(qd[iq, j]), "tau_Nm": _r(abs(tau[it, j])), "tau_at_s": _r(st.s[it]),
                           "power_W": _r(P[ip, j]), "power_at_t_s": _r(st.t[ip])}
    return out


def d3(ctx: Context, speeds: list) -> dict:
    starts, amp = stroke_starts(ctx)
    elbows = [float(e) for e in ctx.inp["swing"]["elbow"]["value"]]
    kin, trials, samples = [], [], {"s": _r(np.linspace(0, 1, N_SAMPLES)[::KEEP_EVERY], 6), "kinematics": [], "torque": []}
    rms_sum, rms_t = {}, {}
    for fam in FAMILIES:
        for s0 in starts[fam]:
            for w in speeds:
                st = Stroke(ctx, fam, s0, amp, w)
                kid = len(kin)
                kin.append({"id": kid, "family": fam, "start_deg": s0, "omega_pk_deg_s": w, "T_s": _r(st.T),
                            "qdot_peak_rad_s": _r(np.abs(st.qdot).max(axis=0)), "q_span_deg": _r(np.degrees(st.q.max(0) - st.q.min(0)))})
                samples["kinematics"].append(np.round(st.qdot[::KEEP_EVERY].T, SAMPLE_ROUND).tolist())
                wt = np.full(N_SAMPLES, 1.0)
                wt[[0, -1]] = 0.5
                wt *= st.T / (N_SAMPLES - 1)
                for e in elbows:
                    for pk, mp in ctx.payload_kg.items():
                        tau = st.tau(e, mp)
                        pk_ = _peaks(st, tau)
                        trials.append({"kin": kid, "family": fam, "start_deg": s0, "omega_pk_deg_s": w, "elbow_deg": e, "payload": pk, "peaks": pk_})
                        samples["torque"].append(np.round(tau[::KEEP_EVERY].T, SAMPLE_ROUND).tolist())
                        for key in ("all", f"{w:g}|{pk}"):
                            rms_sum[key] = rms_sum.get(key, 0.0) + (wt[:, None] * tau ** 2).sum(0)
                            rms_t[key] = rms_t.get(key, 0.0) + st.T
    rms = {k: _r(np.sqrt(rms_sum[k] / rms_t[k])) for k in rms_sum}
    return {"starts_deg": starts, "amplitude_deg": amp, "elbow_deg": elbows, "n_trials": len(trials), "kinematics": kin, "trials": trials,
            "rms_Nm": rms, "samples": samples}


def governing(trials, j: str, key: str, where=lambda t: True):
    best = max((t for t in trials if where(t)), key=lambda t: t["peaks"][j][key])
    return best["peaks"][j][key], {k: best[k] for k in ("family", "start_deg", "omega_pk_deg_s", "elbow_deg", "payload")}


def refine(ctx: Context, tr: dict, amp: float) -> dict:
    """The same trial at N_REFINE samples: the peaks' change, a check on the 401-sample grid."""
    a = Stroke(ctx, tr["family"], tr["start_deg"], amp, tr["omega_pk_deg_s"])
    b = Stroke(ctx, tr["family"], tr["start_deg"], amp, tr["omega_pk_deg_s"], s=np.linspace(0, 1, N_REFINE))
    mp = ctx.payload_kg[tr["payload"]]
    pa, pb = _peaks(a, a.tau(tr["elbow_deg"], mp)), _peaks(b, b.tau(tr["elbow_deg"], mp))
    return {j: {k: _r(abs(pb[j][k] - pa[j][k])) for k in ("qdot_rad_s", "tau_Nm", "power_W")} for j in pa}


def d4(ctx: Context, d1o: dict, d2o: dict, d3o: dict, speeds) -> dict:
    out = {}
    tr = d3o["trials"]
    for j in ("1", "2", "3"):
        row = {"D1_peak_speed_rad_s": {f"{w:g}": r["per_axis_rad_s"][int(j) - 1] for w, r in zip(speeds, d1o["joint_speed"])},
               "D1_where": d1o["axes"][j]["where"][:3],
               "D3_swing_peak_speed_rad_s": {}, "static_Nm": {}, "static_pose": {}, "swing_peak_1kg_Nm": {}, "swing_trial": {},
               "rms_swing_pooled_Nm": d3o["rms_Nm"]["all"][int(j) - 1]}
        for w in speeds:
            v, t = governing(tr, j, "qdot_rad_s", lambda x, w=w: x["omega_pk_deg_s"] == w)
            row["D3_swing_peak_speed_rad_s"][f"{w:g}"] = {"value": v, "trial": t}
        for k in PAYLOADS:
            row["static_Nm"][k] = d2o["payloads"][k]["axes"][j]["max_Nm"]
            row["static_pose"][k] = d2o["payloads"][k]["axes"][j]["pose"]
        for w in (360.0, 720.0):
            v, t = governing(tr, j, "tau_Nm", lambda x, w=w: x["omega_pk_deg_s"] == w and x["payload"] == "design")
            row["swing_peak_1kg_Nm"][str(int(w))] = v
            row["swing_trial"][str(int(w))] = t
        out[j] = row
    return out


# ---- build ------------------------------------------------------------------------------------------------------------------------------------

def inputs_hash(root: Path) -> str:
    h = hashlib.sha256()
    for rel in INPUT_FILES:
        h.update(rel.encode())
        h.update((Path(root) / rel).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def senses(ctx: Context) -> dict:
    """What a small positive step of each axis does at neutral: the elbow point's motion as (plane of elevation, elevation rate) and the axial part."""
    gb = ctx.gimbal
    A = gb.axes(np.zeros((1, 3)))[0]
    d0 = np.array([0, 0, -1.0])
    out = {}
    for j in range(3):
        a = A[:, j]
        dd = np.cross(a, d0)
        n = np.linalg.norm(dd)
        out[str(j + 1)] = {"axis": _r(a), "elbow_point_moves": _r(dd), "axial_part_internal_positive": _r(a[2]),
                           "plane_of_elevation_deg": None if n < 1e-12 else _r(math.degrees(math.atan2(dd[0], -dd[1])))}
    return out


def build(root: Path = ROOT) -> dict:
    root = Path(root)
    ctx = Context.load(root)
    gb = ctx.gimbal
    speeds = [float(v) for v in ctx.inp["speed"]["family"]["value"]]
    k = min_jerk_constants()
    sourced = []
    for row in ctx.inp["speed"]["sourced"]:
        sourced.append((f"{row['id']} (as given: a mean)", float(row["value"])))
        sourced.append((f"{row['id']} x {k['peak_velocity']:.4g} (memo arithmetic: the minimum-jerk peak of a stroke with that mean)",
                        float(row["value"]) * k["peak_velocity"]))
    rs = required_set(ctx)
    d1o, (phi, th, g, keep, lab) = d1(ctx, rs, speeds, sourced)
    # G4's grid: every direction of R x the axial box at its step (swing-twist zero)
    axial = grid(*ctx.axial_deg, float(ctx.inp["axial"]["step"]["value"]))
    PH, AX = np.meshgrid(phi, axial, indexing="ij")
    TH = np.broadcast_to(th[:, None], PH.shape)
    R_all = anatomical(PH.ravel(), TH.ravel(), AX.ravel())
    g4 = gate_g4(ctx, phi, th, R_all)
    d2o = d2(ctx, rs)
    d3o = d3(ctx, speeds)
    amp = d3o["amplitude_deg"]
    d4o = d4(ctx, d1o, d2o, d3o, speeds)
    refine_rows = {}
    for j, row in d4o.items():
        for w, t in row["swing_trial"].items():
            refine_rows[f"axis {j} swing peak {w}"] = refine(ctx, t, amp)
    samples = d3o.pop("samples")
    return {
        "schema": "shoulder-demand/1", "generated_by": "analysis/shoulder_demand.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
        "frame": "thorax model body frame: x anterior, y left, z up; right arm; moments about the SJC; SI units, angles in degrees",
        "inputs_file": INPUTS, "addresses": sorted(set(ctx.keys)) + [ctx.inp["addresses"]["u1"]],
        "u1": _r(gb.u1), "u1_unit_residual": _r(abs(np.linalg.norm(gb.u1_raw) - 1)), "a2_0": _r(gb.a20),
        "senses_at_neutral": senses(ctx),
        "segments": {"upper_arm_kg": ctx.arm.m_ua, "forearm_kg": ctx.arm.m_fa, "hand_kg": ctx.arm.m_h,
                     "upper_arm_length_m": _r(ctx.arm.L_ua), "forearm_length_m": _r(ctx.arm.L_fa)},
        "ranges": {"axial_deg": list(ctx.axial_deg), "elbow_deg": list(ctx.elbow_deg)},
        "constants": {"samples_per_stroke": N_SAMPLES, "refine_samples": N_REFINE, "kept_every": KEEP_EVERY, "gauss_legendre_nodes": GL_NODES,
                      "sphere_directions": SPHERE_N, "percentiles": list(PERCENTILES), "min_jerk": {"peak_velocity": _r(k["peak_velocity"]),
                                                                                                   "peak_acceleration": _r(k["peak_acceleration"])}},
        "gates": {"G1": gate_g1(ctx), "G2": gate_g2(ctx), "G3": gate_g3(ctx), "G4": g4, "G5": gate_g5(ctx), "G6": gate_g6(ctx),
                  "G7": "tests/test_shoulder_demand.py builds twice and compares both with this file"},
        "D1": d1o, "D2": d2o, "D3": d3o, "D4": d4o, "D3_refinement": refine_rows,
        "samples": {"note": "(tau_j, q_dot_j) of every D3 trial, every 4th sample (s = t / T), rounded to 1e-4; q_dot depends only on the kinematics "
                            "(family, start, omega_pk) and is stored once per kinematics id; trials[i] has torque[i] and kinematics[trials[i].kin]",
                    **samples},
    }


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def render(result: dict) -> str:
    """indent=1 JSON, except that each D3 trial, kinematics row and sample block is written on one line (size and diffs)."""
    r = json.loads(json.dumps(result, default=_default))
    compact = {}

    def mark(lst, tag):
        for i, v in enumerate(lst):
            key = f"@@{tag}{i}@@"
            compact[key] = json.dumps(v, sort_keys=True, separators=(",", ":"))
            lst[i] = key
    mark(r["D3"]["trials"], "t")
    mark(r["D3"]["kinematics"], "k")
    mark(r["samples"]["kinematics"], "q")
    mark(r["samples"]["torque"], "u")
    text = json.dumps(r, indent=1, sort_keys=True)
    for key, v in compact.items():
        text = text.replace(f'"{key}"', v, 1)
    return text + "\n"


def plot(result: dict, root: Path) -> list:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    ctx = Context.load(root)
    gb = ctx.gimbal
    B = ctx.sas_inputs["required"]["B1"]
    P, T = np.meshgrid(np.arange(B["plane_min"]["value"], B["plane_max"]["value"] + 1e-9, 1.0),
                       np.arange(B["elevation_min"]["value"], B["elevation_max"]["value"] + 1e-9, 1.0), indexing="ij")
    g = gains(gb.axes(gb.ik(anatomical(P.ravel(), T.ravel(), np.zeros(P.size))))).reshape(P.shape + (3,))
    out = []
    (root / MAP_DIR).mkdir(parents=True, exist_ok=True)
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    for j in range(3):
        im = axs[j].pcolormesh(P, T, g[:, :, j], shading="auto", vmin=1.0, vmax=float(g.max()))
        axs[j].set_title(f"axis {j + 1}: g_{j + 1} = |row(A^-1)|, max {g[:, :, j].max():.3f}")
        axs[j].set_xlabel("plane of elevation (deg)")
        axs[j].set_ylabel("elevation (deg)")
    fig.colorbar(im, ax=axs, shrink=0.8)
    p = root / MAP_DIR / "demand_gain_B1.png"
    fig.savefig(p, dpi=110)
    plt.close(fig)
    out.append(p)
    s = result["samples"]
    fig, axs = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    for i, t in enumerate(result["D3"]["trials"]):
        if t["payload"] != "design" or t["omega_pk_deg_s"] not in (360.0, 720.0):
            continue
        col = "tab:blue" if t["omega_pk_deg_s"] == 360.0 else "tab:red"
        qd = s["kinematics"][t["kin"]]
        for j in range(3):
            axs[j].plot(qd[j], s["torque"][i][j], ".", ms=1, color=col, alpha=0.3)
    for j in range(3):
        axs[j].set_title(f"axis {j + 1}: (q_dot, tau), 1 kg; blue 360, red 720 deg/s")
        axs[j].set_xlabel("q_dot (rad/s)")
        axs[j].set_ylabel("tau (N m)")
    p = root / MAP_DIR / "demand_tau_qdot.png"
    fig.savefig(p, dpi=110)
    plt.close(fig)
    out.append(p)
    return out


def main(argv) -> int:
    if argv:
        print("analysis/shoulder_demand.py takes no arguments", file=sys.stderr)
        return 2
    res = build(ROOT)
    (ROOT / OUT).write_text(render(res), encoding="utf-8", newline="\n")
    print(f"wrote {OUT}")
    for p in plot(res, ROOT):
        print(f"wrote {p.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # test economy brief 1, T12: the run attests what it wrote, for the rebuild test
    sys.exit(attest.cli(main, __file__))
