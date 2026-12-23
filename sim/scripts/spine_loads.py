"""
Spine loads (memo 117): the torques the trunk's joints carry, for the spine's load basis. Two parts, two tracked files.

    python sim/scripts/spine_loads.py articulation [--write]     cloud: bending holds and bending moves, no dataset
    python sim/scripts/spine_loads.py gait [--workers N] [--write]   PC: every Camargo subject-stride, with the processed arrays
    python sim/scripts/spine_loads.py gait-signed [--workers N] [--write]   PC: the same strides, signed (memo 123), a third file

The model lumps the spine's motion into three joints: the lumbosacral joint (lsj_*, three hinges at the base of the lumbar spine, the only
limited ones), the thoracolumbar joint (tj_*, the abdomen-to-thorax joint) and the cervicothoracic joint (cj_*). Torque is about the model's
own hinge axes (flexion first, then lateral bending, then axial rotation, each axis carried by the one before it), the inverse-dynamics joint
row with contacts and limits disabled, so it is the moment the joint must make, not an actuator's torque.

Articulation. The pelvis is prescribed (a gantry: no ground, so no foot loads are claimed), and only what sits above it matters for these
joints. The trunk bends by `theta`, the added forward inclination of everything above the pelvis: the lumbosacral flexion takes the share
LSJ_FE_SHARE of it and the pelvis turns forward about the hip-centre midpoint by the rest, so the lumbosacral joint reaches its own flexion
limit exactly when the trunk is horizontal (theta 90). Backward (theta < 0) the lumbosacral extension takes all of it. Lateral bending
`lat` and axial rotation `ax` are the lumbosacral hinges' own angles. The arms take one of three poses, all with the elbow and wrist at the
standing pose: `hang` (the upper arms keep their standing world direction while the trunk bends: shoulder flexion grows by theta), `reach`
(both upper arms turned 90 degrees forward of `hang`, clipped at the shoulder's flexion limit, with the design payload at each hand) and
`side` (the right upper arm abducted 90 degrees from the standing pose with the design payload, the left at `hang`). The payload is a point
mass at the hand's centre of mass, record 0008's convention. Holds are static (no velocity); moves are minimum-jerk profiles (Flash and Hogan
1985) between two poses in a set time, with the inertia of every body included.

Gait. The joint rows of the gait pipeline's retargeted strides (sim/scripts/retarget.py) for the trunk modes counter_rotate, first_harmonic at
the T3c.2 median gain and lag, and hold_pitch (the trunk held at its stride-mean world orientation), on every subject-stride of the gait spec,
reduced like the gait extract's lumbosacral rows: the median, 95th percentile and maximum across subject-strides of each stride's peak.

Gait, signed (memo 123, for dg-006's reversal bound). The same torque histories, kept signed: per stride the signed minimum and maximum, the
stride mean and the swings above and below it (max - mean, mean - min), the stride frequency, the sign changes counted around the cycle (the
stride's N_FRAMES unique samples are one period, so the count is even), the minority-side magnitude (the smaller of |min| and max when the
torque changes sign, else 0), the largest |torque| at the instants the joint velocity changes sign (linear interpolation between the
bracketing samples; a fixed hinge has none), the amplitudes of the first HARMONICS harmonics at the stride frequency, and the thoracolumbar
torque at the frame of the signed lumbosacral peak on the same axis. Across subject-strides: min, p5, median, p95 and max of the signed
quantities, median, p95 and max of the magnitudes and counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import mujoco
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dynamics  # noqa: E402
import gait  # noqa: E402

REPO = gait.REPO
MODEL_FILE = REPO / "sim" / "models" / "freyja.xml"
ARTICULATION_FILE = REPO / "sim" / "benchmarks" / "spine_articulation.json"
GAIT_FILE = REPO / "sim" / "benchmarks" / "spine_gait.json"
GAIT_SIGNED_FILE = REPO / "sim" / "benchmarks" / "spine_gait_signed.json"
SIGNED_SCHEMA = "spine-gait-signed/1"
GENERATED_BY = "sim/scripts/spine_loads.py"

JOINTS = ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "tj_lat", "tj_ax", "cj_fe", "cj_lat", "cj_ax")
SPINE = ("lsj_fe", "lsj_lat", "lsj_ax")
HORIZONTAL_DEG = 90.0
PAYLOAD_KG = 1.0  # per hand: the design payload, record 0008 D2 (Joe's household task list), at the hand's centre of mass
HANDS = ("hand_right", "hand_left")
ARMS = ("hang", "reach", "side")
REACH_DEG = 90.0
SIDE_DEG = 90.0

# the static grid: every combination
THETA_DEG = (-40.0, 0.0, 15.0, 30.0, 45.0, 60.0, 75.0, 90.0)
# the moves: (name, start pose, end pose), each run both ways, at each speed case. A pose is (theta, lat, ax) in degrees; "L" and "A" stand for
# the lumbosacral lateral and axial limits of the model (sign +).
MOVES = (
    ("forward bend", (0.0, 0.0, 0.0), (HORIZONTAL_DEG, 0.0, 0.0)),
    ("extension", (0.0, 0.0, 0.0), ("E", 0.0, 0.0)),
    ("side bend", (0.0, 0.0, 0.0), (0.0, "L", 0.0)),
    ("twist", (0.0, 0.0, 0.0), (0.0, 0.0, "A")),
    ("side bend while bent forward", (HORIZONTAL_DEG, 0.0, 0.0), (HORIZONTAL_DEG, "L", 0.0)),
    ("twist while bent forward", (HORIZONTAL_DEG, 0.0, 0.0), (HORIZONTAL_DEG, 0.0, "A")),
)
# Joe, 2026-12-13 (memo 117 card): a brisk move in 1 s with empty hands and a calm move in 2 s holding the design payload
SPEEDS = (
    {"name": "brisk", "duration_s": 1.0, "arms": "hang"},
    {"name": "calm with payload", "duration_s": 2.0, "arms": "reach"},
)
MOVE_FRAMES = 201

GAIT_SPEC = "walk_treadmill"
GAIT_VARIANTS = ("counter_rotate", "first_harmonic median", "hold_pitch")
GAIT_JOINTS = ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "tj_lat", "tj_ax")
AXES = ("fe", "lat", "ax")
HARMONICS = 4  # harmonics of the stride frequency; the second is the step frequency (dg-006 claim C30)


# ------------------------------------------------------------------------------ helpers

def _jid(model, name):
    j = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
    if j < 0:
        raise KeyError(name)
    return j


def _adr(model, name):
    j = _jid(model, name)
    return int(model.jnt_qposadr[j]), int(model.jnt_dofadr[j])


def _bid(model, name):
    return mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)


def minimum_jerk(tau):
    """s, ds/dtau, d2s/dtau2 of the minimum-jerk profile 10 t^3 - 15 t^4 + 6 t^5 on [0, 1]."""
    t = np.clip(np.asarray(tau, float), 0.0, 1.0)
    return (10 * t**3 - 15 * t**4 + 6 * t**5, 30 * t**2 - 60 * t**3 + 30 * t**4, 60 * t - 180 * t**2 + 120 * t**3)


def limits_deg(model) -> dict:
    """The lumbosacral limits in degrees: flexion F, extension E (negative), lateral L and axial A (positive sides)."""
    fe, lat, ax = (np.degrees(model.jnt_range[_jid(model, n)]) for n in SPINE)
    return {"F": float(fe[1]), "E": float(fe[0]), "L": float(min(-lat[0], lat[1])), "A": float(min(-ax[0], ax[1]))}


def payload_model(model_path=MODEL_FILE, kg=PAYLOAD_KG, hands=HANDS):
    """A fresh model with `kg` added at the centre of mass of each named hand (a point mass there adds no inertia about that point)."""
    m = mujoco.MjModel.from_xml_path(str(model_path))
    for h in hands:
        m.body_mass[_bid(m, h)] += kg
    return m


class Articulator:
    """Poses, rates and accelerations of the trunk's articulation about a standing pose (the design stance of the gait pipeline)."""

    def __init__(self, model, stand):
        self.model, self.stand = model, np.asarray(stand, float).copy()
        self.lim = limits_deg(model)
        self.share = self.lim["F"] / HORIZONTAL_DEG  # LSJ_FE_SHARE: the lumbosacral flexion reaches its limit as the trunk reaches horizontal
        self.sign = {n: float(gait.leanpose.flexion_sign(model, n)) for n in ("lsj_fe", "shoulder_fe_right", "shoulder_fe_left")}
        d = mujoco.MjData(model)
        d.qpos[:] = self.stand
        mujoco.mj_kinematics(model, d)
        self.hip_mid = 0.5 * (d.xpos[_bid(model, "thigh_right")] + d.xpos[_bid(model, "thigh_left")])
        self.adr = {n: _adr(model, n) for n in ("lsj_fe", "lsj_lat", "lsj_ax", "shoulder_fe_right", "shoulder_fe_left", "shoulder_aa_right")}
        self.sh_hi = {n: float(model.jnt_range[_jid(model, n)][1 if self.sign[n] > 0 else 0]) for n in ("shoulder_fe_right", "shoulder_fe_left")}
        aa = _jid(model, "shoulder_aa_right")
        # abduction: the polarity file names adduction positive for the right shoulder (checks/joint_polarity.yaml)
        self.abd_sign = -float(gait.leanpose.flexion_sign(model, "shoulder_aa_right"))
        self.aa_range = model.jnt_range[aa]

    def resolve(self, pose):
        """(theta, lat, ax) in degrees, with the letters E, L, A replaced by the model's limits."""
        out = []
        for v in pose:
            if isinstance(v, str):
                out.append(self.lim[v.lstrip("-")] * (-1.0 if v.startswith("-") else 1.0))
            else:
                out.append(float(v))
        return tuple(out)

    def split(self, theta):
        """(lumbosacral flexion, pelvis pitch, d lumbosacral / d theta, d pelvis / d theta), degrees, for an added trunk inclination theta."""
        if theta >= 0:
            return self.share * theta, (1 - self.share) * theta, self.share, 1 - self.share
        return theta, 0.0, 1.0, 0.0

    def frame(self, theta, lat, ax, arms, dtheta=0.0, dlat=0.0, dax=0.0, ddtheta=0.0, ddlat=0.0, ddax=0.0):
        """qpos, qvel, qacc for the pose (degrees) and its first and second time derivatives (degrees per second and per second squared)."""
        if arms not in ARMS:
            raise ValueError(f"arms must be one of {ARMS}")
        m = self.model
        q, qd, qdd = self.stand.copy(), np.zeros(m.nv), np.zeros(m.nv)
        r = np.deg2rad
        f, p, kf, kp = self.split(theta)
        # the pelvis: a turn by p about the world lateral axis through the hip-centre midpoint (the stance's pelvis already holds its tilt)
        phi, dphi, ddphi = r(p), r(kp * dtheta), r(kp * ddtheta)
        y = np.array([0.0, 1.0, 0.0])
        Ry = np.array([[np.cos(phi), 0, np.sin(phi)], [0, 1, 0], [-np.sin(phi), 0, np.cos(phi)]])
        R0 = np.zeros(9)
        mujoco.mju_quat2Mat(R0, self.stand[3:7])
        R = Ry @ R0.reshape(3, 3)
        rel = Ry @ (self.stand[:3] - self.hip_mid)
        q[:3] = self.hip_mid + rel
        quat = np.zeros(4)
        mujoco.mju_mat2Quat(quat, R.ravel())
        q[3:7] = quat
        w = dphi * y
        qd[:3] = np.cross(w, rel)
        qd[3:6] = R.T @ w
        qdd[:3] = np.cross(ddphi * y, rel) + np.cross(w, np.cross(w, rel))
        qdd[3:6] = R.T @ (ddphi * y)  # the angular velocity keeps its world direction, so the body-frame rate is R^T times the world one
        s = self.sign["lsj_fe"]
        for name, v, dv, ddv in (("lsj_fe", s * f, s * kf * dtheta, s * kf * ddtheta), ("lsj_lat", lat, dlat, ddlat), ("lsj_ax", ax, dax, ddax)):
            a, dof = self.adr[name]
            q[a] += r(v)
            qd[dof], qdd[dof] = r(dv), r(ddv)
        # the arms
        for side in ("right", "left"):
            name = f"shoulder_fe_{side}"
            a, dof = self.adr[name]
            sg = self.sign[name]
            extra = REACH_DEG if (arms == "reach") else 0.0
            target = self.stand[a] + sg * r(theta + extra)
            hi = self.sh_hi[name]
            clipped = (target > hi) if sg > 0 else (target < hi)
            q[a] = hi if clipped else target
            qd[dof] = 0.0 if clipped else sg * r(dtheta)
            qdd[dof] = 0.0 if clipped else sg * r(ddtheta)
        if arms == "side":
            a, dof = self.adr["shoulder_aa_right"]
            q[a] = float(np.clip(self.stand[a] + self.abd_sign * r(SIDE_DEG), *self.aa_range))
        return q, qd, qdd

    def clipped(self, theta, arms) -> bool:
        """Whether the shoulder flexion limit stops the arms short of the pose `arms` asks for at this theta."""
        q, _, _ = self.frame(theta, 0.0, 0.0, arms)
        a = self.adr["shoulder_fe_right"][0]
        return bool(q[a] == self.sh_hi["shoulder_fe_right"] and arms == "reach")


def torques(model, q, qd, qdd, joints=JOINTS) -> dict:
    """The inverse-dynamics joint rows (N m) of the named hinges."""
    f = dynamics.inverse_frame(model, q, qd, qdd)
    return {j: float(f[_adr(model, j)[1]]) for j in joints}


def gravity_moment(model, q, joint) -> float:
    """The static moment about a hinge's axis of the weight of everything the hinge carries, from the subtree centre of mass alone (an
    independent check of the inverse dynamics)."""
    d = mujoco.MjData(model)
    d.qpos[:] = q
    mujoco.mj_forward(model, d)
    j = _jid(model, joint)
    b = int(model.jnt_bodyid[j])
    anchor, axis = d.xanchor[j], d.xaxis[j]
    bodies = [k for k in range(model.nbody) if _is_desc(model, k, b)]
    mass = sum(model.body_mass[k] for k in bodies)
    com = sum(model.body_mass[k] * d.xipos[k] for k in bodies) / mass
    g = model.opt.gravity
    return float(-np.dot(np.cross(com - anchor, mass * g), axis))


def _is_desc(model, k, b):
    while k > 0:
        if k == b:
            return True
        k = int(model.body_parentid[k])
    return False


# ------------------------------------------------------------------------------ articulation

def _r(x, nd=3):
    return float(round(float(x) + 0.0, nd))


def static_cases(art_by_payload) -> list:
    """Every combination of THETA_DEG, lateral (-L, 0, L), axial (-A, 0, A) and arm pose."""
    rows = []
    for arms in ARMS:
        art = art_by_payload[arms]
        L, A = art.lim["L"], art.lim["A"]
        for th in THETA_DEG:
            for lat in (-L, 0.0, L):
                for ax in (-A, 0.0, A):
                    q, qd, qdd = art.frame(th, lat, ax, arms)
                    t = torques(art.model, q, qd, qdd)
                    rows.append({"theta_deg": th, "lat_deg": _r(lat, 2), "ax_deg": _r(ax, 2), "arms": arms, "arms_clipped": art.clipped(th, arms),
                                 "torque_nm": {j: _r(v) for j, v in t.items()}})
    return rows


def move_rows(art, move, speed) -> dict:
    """One move one way: the peak |torque| of each joint over the move, its static part (the same poses held still) and the peak joint speeds."""
    name, a, b = move
    a, b = art.resolve(a), art.resolve(b)
    T = float(speed["duration_s"])
    tau = np.linspace(0.0, 1.0, MOVE_FRAMES)
    s, ds, dds = minimum_jerk(tau)
    delta = np.array(b) - np.array(a)
    peak, static, speedmax = {j: 0.0 for j in JOINTS}, {j: 0.0 for j in JOINTS}, {j: 0.0 for j in SPINE}
    for k in range(MOVE_FRAMES):
        pose = np.array(a) + s[k] * delta
        vel, acc = delta * ds[k] / T, delta * dds[k] / T**2
        q, qd, qdd = art.frame(*pose, speed["arms"], *vel, *acc)
        t = torques(art.model, q, qd, qdd)
        t0 = torques(art.model, *art.frame(*pose, speed["arms"]))
        for j in JOINTS:
            peak[j] = max(peak[j], abs(t[j]))
            static[j] = max(static[j], abs(t0[j]))
        for j in SPINE:
            speedmax[j] = max(speedmax[j], abs(qd[art.adr[j][1]]))
    return {"move": name, "from": [_r(v, 2) for v in a], "to": [_r(v, 2) for v in b], "speed": speed["name"], "duration_s": T, "arms": speed["arms"],
            "peak_torque_nm": {j: _r(v) for j, v in peak.items()}, "static_part_nm": {j: _r(v) for j, v in static.items()},
            "peak_speed_rad_s": {j: _r(v) for j, v in speedmax.items()}}


def _articulators(model_path=MODEL_FILE):
    plain = mujoco.MjModel.from_xml_path(str(model_path))
    stand = gait.Context(model_path).stand
    return {"hang": Articulator(plain, stand), "reach": Articulator(payload_model(model_path), stand),
            "side": Articulator(payload_model(model_path, hands=("hand_right",)), stand)}


def summarise_static(rows) -> dict:
    """Per joint, the largest |torque| over the whole grid and over the single-axis cases (at most one of theta, lat, ax away from zero, theta
    counted as one axis), each with its case."""
    out = {}
    for j in JOINTS:
        def best(sel):
            r = max(sel, key=lambda x: abs(x["torque_nm"][j]))
            return {"torque_nm": _r(abs(r["torque_nm"][j])), "case": {k: r[k] for k in ("theta_deg", "lat_deg", "ax_deg", "arms")}}
        single = [r for r in rows if sum(1 for k in ("theta_deg", "lat_deg", "ax_deg") if r[k] != 0) <= 1]
        out[j] = {"all": best(rows), "single_axis": best(single)}
    return out


def summarise_moves(rows) -> dict:
    out = {}
    for j in JOINTS:
        r = max(rows, key=lambda x: x["peak_torque_nm"][j])
        out[j] = {"torque_nm": r["peak_torque_nm"][j], "move": r["move"], "speed": r["speed"], "from": r["from"], "to": r["to"]}
    return out


def inputs_hash(paths) -> str:
    h = hashlib.sha256()
    for p in paths:
        h.update(Path(p).read_bytes().replace(b"\r\n", b"\n"))
    return "sha256:" + h.hexdigest()[:12]


def articulation(model_path=MODEL_FILE) -> dict:
    arts = _articulators(model_path)
    art = arts["hang"]
    static = static_cases(arts)
    moves = []
    for speed in SPEEDS:
        a = arts[speed["arms"]]
        for mv in MOVES:
            moves.append(move_rows(a, mv, speed))
            moves.append(move_rows(a, (mv[0] + " (return)", mv[2], mv[1]), speed))
    m = art.model
    above = [k for k in range(m.nbody) if _is_desc(m, k, int(m.jnt_bodyid[_jid(m, "lsj_fe")]))]
    return {
        "generated_by": GENERATED_BY + " articulation",
        "inputs": inputs_hash([model_path, Path(__file__), REPO / "sim/scripts/dynamics.py", REPO / "params/snapshot.csv"]),
        "schema": "spine-articulation/1",
        "units": "torque N m about the model's hinge axes (inverse dynamics, contacts and limits off); angles deg; speed rad/s",
        "limits_deg": {k: _r(v, 2) for k, v in art.lim.items()},
        "lsj_fe_share_of_theta": _r(art.share, 4),
        "mass_above_lsj_kg": _r(sum(m.body_mass[k] for k in above), 3),
        "payload_kg_per_hand": PAYLOAD_KG,
        "speeds": [dict(s) for s in SPEEDS],
        "static": {"grid": {"theta_deg": list(THETA_DEG), "lat": "-L, 0, L", "ax": "-A, 0, A", "arms": list(ARMS)}, "summary": summarise_static(static), "cases": static},
        "moves": {"summary": summarise_moves(moves), "rows": moves},
    }


# ------------------------------------------------------------------------------ gait (needs the processed Camargo arrays)

def gait_variant_kwargs(variant, speed) -> dict:
    import gait_extract
    if variant == "hold_pitch":
        return {"trunk": "hold_pitch"}
    return gait_extract._variant_kwargs(variant, speed)


def gait_history(task: dict):
    """One subject-stride, one trunk variant: (context, qpos, qvel, inverse-dynamics rows). qpos and qvel hold the grid's N_FRAMES + 1 phase
    points (the last repeats the first); the inverse-dynamics rows hold the N_FRAMES unique ones."""
    import retarget
    c = gait._ctx(task["model_path"])
    z = gait._subject_arrays(task["processed"], task["subject"])
    sp, i, sub = task["speed"], task["index"], task["subject_info"]
    hip = sub.get("hip_in_pelvis_os_m")
    cyc = retarget.Cycle(c.model, c.mapping, c.stand, z[f"{sp}_ik"][i], float(z[f"{sp}_duration_s"][i]), retarget.leg_length_ratio(c.model, sub["height_m"]),
                         cutoff_hz=retarget.CUTOFF_HZ, root_rule="pelvis_dataset", hip_in_pelvis_os=hip, root_ref="hip_midpoint" if hip is not None else "pelvis_origin",
                         pitch_mean="measured", pelvis_frame_offset_deg=gait.frame_offset_deg(task["pelvis_frame_offset"], sub),
                         **gait_variant_kwargs(task["variant"], sp))
    q, qd, qdd = cyc.grid()
    qfrc = np.array([dynamics.inverse_frame(c.model, q[k], qd[k], qdd[k]) for k in range(gait.N_FRAMES)])
    return c, q, qd, qfrc


def gait_task(task: dict) -> dict:
    """One subject-stride, one trunk variant: the peak torque and speed of each trunk joint (gait_extract._lsj_task with more joints)."""
    import gait_extract
    c, q, qd, qfrc = gait_history(task)
    sp, nf = task["speed"], gait.N_FRAMES
    out = {}
    for j in GAIT_JOINTS:
        adr, dof = c.hinge[j]
        out[j] = gait_extract.joint_metrics(q[:nf, adr], qd[:nf, dof], qfrc[:, dof])
    return {"subject": task["subject"], "speed": sp, "variant": task["variant"], "metrics": out}


def gait_tasks(spec, manifest) -> list:
    tasks = []
    for sp in [str(s) for s in spec["speeds_mps"]]:
        for s in manifest["subjects"]:
            for i in range(manifest["subjects"][s]["strides"][sp]):
                for v in GAIT_VARIANTS:
                    tasks.append({"model_path": str(MODEL_FILE), "processed": str(REPO / spec["dataset"]["processed"]), "subject": s, "speed": sp, "index": i,
                                  "subject_info": manifest["subjects"][s], "variant": v, "pelvis_frame_offset": spec["pelvis_frame_offset"]})
    return tasks


def gait_table(rows, speeds) -> dict:
    """{speed: {variant: {joint: {metric: {median, p95, max}}}}} across subject-strides, rounded."""
    import gait_extract
    out = {}
    for sp in speeds:
        out[sp] = {}
        for v in GAIT_VARIANTS:
            R = [r["metrics"] for r in rows if r["speed"] == sp and r["variant"] == v]
            if not R:
                continue
            out[sp][v] = {"strides": len(R)}
            for j in GAIT_JOINTS:
                out[sp][v][j] = {k: {s: _r(x, 2) for s, x in gait_extract.distribution([m[j][k] for m in R]).items()} for k in R[0][j]}
    return out


def gait_loads(workers=1) -> dict:
    import gait_extract
    spec = gait.load_spec(GAIT_SPEC)
    manifest_path = REPO / spec["dataset"]["manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = gait_extract._pool(gait_task, gait_tasks(spec, manifest), workers)
    speeds = [str(s) for s in spec["speeds_mps"]]
    return {
        "generated_by": GENERATED_BY + " gait",
        "inputs": inputs_hash([MODEL_FILE, Path(__file__), REPO / "sim/scripts/retarget.py", REPO / "sim/scripts/dynamics.py", manifest_path,
                               REPO / "sim/scenarios/gait" / f"{GAIT_SPEC}.yaml", REPO / "params/snapshot.csv"]),
        "schema": "spine-gait/1",
        "spec": GAIT_SPEC,
        "attribution": "Camargo, Ramanathan, Flanagan & Young (2021), J. Biomech. 119:110320, CC BY 4.0; processed here, not endorsed by the authors",
        "statistic": "per subject-stride the peak over the stride; median, p95 and max across subject-strides (no exclusion)",
        "variants": list(GAIT_VARIANTS),
        "table": gait_table(rows, speeds),
    }


# ------------------------------------------------------------------------------ gait, signed (memo 123)

def _nonzero_crossings(x):
    """[(a, b)]: the cyclically consecutive nonzero samples of the periodic history x whose signs differ (zero samples skipped)."""
    x = np.asarray(x, float)
    idx = np.flatnonzero(x)
    if idx.size < 2:
        return []
    nxt = np.roll(idx, -1)
    return [(int(a), int(b)) for a, b in zip(idx, nxt) if np.sign(x[a]) != np.sign(x[b])]


def sign_changes(x) -> int:
    """The sign changes of a periodic history counted around the cycle (the last sample's successor is the first), zeros skipped."""
    return len(_nonzero_crossings(x))


def at_reversals(x, y) -> np.ndarray:
    """y at each instant the periodic history x changes sign: the instant is where the straight line between the two bracketing nonzero
    samples of x crosses zero, and y is linearly interpolated there (cyclically, in sample index)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n, out = len(x), []
    for a, b in _nonzero_crossings(x):
        s = (a + x[a] / (x[a] - x[b]) * ((b - a) % n)) % n
        k = int(np.floor(s))
        w = s - k
        out.append((1 - w) * y[k] + w * y[(k + 1) % n])
    return np.array(out)


def signed_metrics(tau, qvel, harmonics=HARMONICS) -> dict:
    """One joint over one stride, from its unique samples (one period): the signed extremes, the stride mean and the swings about it, the
    sign changes, the minority-side magnitude, the largest |torque| where the velocity changes sign (None for a hinge that never reverses)
    and the amplitudes of the first `harmonics` harmonics (2 |X_k| / N of the discrete Fourier transform)."""
    tau, qvel = np.asarray(tau, float), np.asarray(qvel, float)
    lo, hi = float(tau.min()), float(tau.max())
    rev = at_reversals(qvel, tau)
    spec = np.fft.rfft(tau) / len(tau)
    mean = float(spec[0].real)
    return {"signed_min_nm": lo, "signed_max_nm": hi, "abs_peak_nm": float(np.abs(tau).max()), "mean_nm": mean,
            "swing_up_nm": hi - mean, "swing_down_nm": mean - lo, "sign_changes": sign_changes(tau),
            "minority_side_nm": max(0.0, min(-lo, hi)), "positive_dominant": bool(hi >= -lo),
            "velocity_reversals": int(len(rev)), "torque_at_velocity_reversal_nm": float(np.abs(rev).max()) if len(rev) else None,
            "harmonic_nm": [float(2 * abs(spec[k])) for k in range(1, harmonics + 1)]}


def simultaneous(lsj, tj) -> dict:
    """The thoracolumbar torque at the frame of the signed lumbosacral peak (the largest |torque|), and its ratio to that peak."""
    lsj, tj = np.asarray(lsj, float), np.asarray(tj, float)
    k = int(np.argmax(np.abs(lsj)))
    return {"tj_at_lsj_peak_nm": float(tj[k]), "tj_over_lsj_at_lsj_peak": float(tj[k] / lsj[k])}


def gait_signed_task(task: dict) -> dict:
    """One subject-stride, one trunk variant: the signed metrics of each trunk joint and the simultaneous pair of each axis."""
    c, q, qd, qfrc = gait_history(task)
    nf = gait.N_FRAMES
    tau = {j: qfrc[:, c.hinge[j][1]] for j in GAIT_JOINTS}
    sig = {j: signed_metrics(tau[j], qd[:nf, c.hinge[j][1]]) for j in GAIT_JOINTS}
    pair = {ax: simultaneous(tau[f"lsj_{ax}"], tau[f"tj_{ax}"]) for ax in AXES}
    duration = float(gait._subject_arrays(task["processed"], task["subject"])[f"{task['speed']}_duration_s"][task["index"]])
    return {"subject": task["subject"], "speed": task["speed"], "variant": task["variant"], "stride_hz": 1.0 / duration, "signed": sig,
            "simultaneous": pair}


def _spread(values, nd=2) -> dict:
    v = np.asarray(values, float)
    return {"min": _r(v.min(), nd), "p5": _r(np.percentile(v, 5), nd), "median": _r(np.median(v), nd), "p95": _r(np.percentile(v, 95), nd),
            "max": _r(v.max(), nd)}


def _dist(values, nd=2) -> dict:
    v = np.asarray(values, float)
    return {"median": _r(np.median(v), nd), "p95": _r(np.percentile(v, 95), nd), "max": _r(v.max(), nd)}


def signed_table(rows, speeds) -> dict:
    """{speed: {variant: {strides, joint: {...}, simultaneous: {axis: {...}}}}} across subject-strides, rounded."""
    out = {}
    for sp in speeds:
        out[sp] = {}
        for v in GAIT_VARIANTS:
            R = [r for r in rows if r["speed"] == sp and r["variant"] == v]
            if not R:
                continue
            n = len(R)
            cell = {"strides": n, "stride_hz": _spread([r["stride_hz"] for r in R], 3)}
            for j in GAIT_JOINTS:
                M = [r["signed"][j] for r in R]
                rev = [m["torque_at_velocity_reversal_nm"] for m in M if m["velocity_reversals"]]
                reversing = sum(1 for m in M if m["sign_changes"] > 0)
                cell[j] = {
                    "signed_min_nm": _spread([m["signed_min_nm"] for m in M]),
                    "signed_max_nm": _spread([m["signed_max_nm"] for m in M]),
                    "mean_nm": _spread([m["mean_nm"] for m in M]),
                    "swing_up_nm": _dist([m["swing_up_nm"] for m in M]),
                    "swing_down_nm": _dist([m["swing_down_nm"] for m in M]),
                    "abs_peak_nm": _dist([m["abs_peak_nm"] for m in M]),
                    "reversing_strides": reversing,
                    "reversing_fraction": _r(reversing / n, 4),
                    "sign_changes": _dist([m["sign_changes"] for m in M]),
                    "minority_side_nm": _dist([m["minority_side_nm"] for m in M]),
                    "positive_dominant_strides": sum(1 for m in M if m["positive_dominant"]),
                    "velocity_reversal_strides": len(rev),
                    "torque_at_velocity_reversal_nm": _dist(rev) if rev else None,
                    "harmonic_nm": {str(k + 1): _dist([m["harmonic_nm"][k] for m in M]) for k in range(HARMONICS)},
                }
            cell["simultaneous"] = {ax: {"tj_at_lsj_peak_nm": _spread([r["simultaneous"][ax]["tj_at_lsj_peak_nm"] for r in R]),
                                         "tj_over_lsj_at_lsj_peak": _spread([r["simultaneous"][ax]["tj_over_lsj_at_lsj_peak"] for r in R], 3)}
                                    for ax in AXES}
            out[sp][v] = cell
    return out


def gait_signed(workers=1) -> dict:
    import gait_extract
    spec = gait.load_spec(GAIT_SPEC)
    manifest_path = REPO / spec["dataset"]["manifest"]
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows = gait_extract._pool(gait_signed_task, gait_tasks(spec, manifest), workers)
    speeds = [str(s) for s in spec["speeds_mps"]]
    return {
        "generated_by": GENERATED_BY + " gait-signed",
        "inputs": inputs_hash([MODEL_FILE, Path(__file__), REPO / "sim/scripts/retarget.py", REPO / "sim/scripts/dynamics.py", manifest_path,
                               REPO / "sim/scenarios/gait" / f"{GAIT_SPEC}.yaml", REPO / "params/snapshot.csv"]),
        "schema": SIGNED_SCHEMA,
        "spec": GAIT_SPEC,
        "attribution": "Camargo, Ramanathan, Flanagan & Young (2021), J. Biomech. 119:110320, CC BY 4.0; processed here, not endorsed by the authors",
        "statistic": ("per subject-stride over its unique samples (one period): the signed minimum and maximum, the mean and the swings above "
                      "and below it (max - mean, mean - min), the stride frequency, the largest |torque| (abs_peak, spine_gait.json's peak), "
                      "the sign changes counted around the cycle, the minority-side magnitude (the smaller of |min| and max when the torque "
                      "changes sign, else 0), the largest |torque| where the joint velocity changes sign, the harmonic amplitudes, and the "
                      "thoracolumbar torque at the frame of the signed lumbosacral peak on the same axis; across subject-strides min, p5, "
                      "median, p95 and max of the signed quantities and median, p95 and max of the magnitudes and counts (no exclusion)"),
        "units": ("torque N m about the model's hinge axes (inverse dynamics, contacts and limits off); harmonic k is the amplitude at k times the "
                  "stride frequency, 2 |X_k| / N over the stride's N unique samples; ratios dimensionless"),
        "frames_per_stride": gait.N_FRAMES,
        "harmonics": HARMONICS,
        "variants": list(GAIT_VARIANTS),
        "table": signed_table(rows, speeds),
    }


def dumps(obj) -> str:
    return json.dumps(obj, indent=1, sort_keys=True) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("articulation")
    a.add_argument("--write", action="store_true")
    g = sub.add_parser("gait")
    g.add_argument("--workers", type=int, default=1)
    g.add_argument("--write", action="store_true")
    gs = sub.add_parser("gait-signed")
    gs.add_argument("--workers", type=int, default=1)
    gs.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "articulation":
        out, path = articulation(), ARTICULATION_FILE
        for j in SPINE:
            s, mv = out["static"]["summary"][j], out["moves"]["summary"][j]
            print(f"{j}: hold {s['single_axis']['torque_nm']:.1f} single-axis / {s['all']['torque_nm']:.1f} any corner; move {mv['torque_nm']:.1f} ({mv['move']}, {mv['speed']})")
    elif args.cmd == "gait-signed":
        out, path = gait_signed(args.workers), GAIT_SIGNED_FILE
        for sp, t in out["table"].items():
            for v, row in t.items():
                print(sp, v, row["strides"], " ".join(f"{j} minority p95 {row[j]['minority_side_nm']['p95']:.1f}"
                                                      f" reversing {row[j]['reversing_fraction']:.2f}" for j in ("lsj_fe", "lsj_lat")))
    else:
        out, path = gait_loads(args.workers), GAIT_FILE
        for sp, t in out["table"].items():
            for v, row in t.items():
                print(sp, v, " ".join(f"{j} {row[j]['peak_torque_nm']['p95']:.1f}" for j in SPINE))
    if args.write:
        path.write_text(dumps(out), encoding="utf-8", newline="\n")
        print("wrote", path.relative_to(REPO) if path.is_relative_to(REPO) else path)


if __name__ == "__main__":
    main()
