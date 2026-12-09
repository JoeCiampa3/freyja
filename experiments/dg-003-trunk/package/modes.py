"""dg-003-trunk approaches A1, A2 and the recomputed trunk modes (ticket scorer A, model results).

Inputs: `package/data/root_walk_treadmill.{npy,json}` and `_q0.npy` (the pelvis motion of every retargeted stride of `walk_treadmill`, method A_filtered,
exported on Joe's PC by `export_root.py`), the generated model, and, for one cross-check only, the hip goal's `trials_walk_treadmill_cr.npy`
(branch exp/daedalus-dg-001-hip-arch, commit 6b4215d; copied unchanged to `package/data/hip_cr_walk_treadmill.npy`: the lumbosacral hinges under the
pipeline's own counter_rotate, same stride order).

The lumbosacral torque of a prescribed motion is the inverse dynamics of the bodies above the joint only (`sim/scripts/dynamics.inverse_frame`, the pipeline's
own call): it depends on the pelvis motion and on what the three hinges do, not on the legs or the ground forces. So any trunk mode can be recomputed here from the
pelvis motion. Modes (the three hinges lsj_fe, lsj_lat, lsj_ax; the thoracic and cervical joints stay locked at the standing pose):

    rigid            hinges held at the standing pose (the pipeline's mode; reproduces the exported torques, the check of this script)
    hip_cr           the pipeline's counter_rotate angles, read from the hip goal's export (cross-check against its torques)
    counter_rotate   lateral and axial hinges hold the abdomen's stride-mean roll and yaw; flexion rigid            [this script's own decomposition]
    sagittal         the flexion hinge holds the abdomen's stride-mean pitch; lateral and axial rigid
    level            all three hinges hold the abdomen at its stride-mean orientation (the trunk translates, it does not rotate)

The hinge angles of the last three come from one decomposition: R_joint(t) = R_pelvis(t)^T R_target, R_target the stride mean of the rigid mode's abdomen
orientation, R_joint = Ry(fe) Rx(lat) Rz(ax) (the hinges' order in the model). Their rates and accelerations are the analytic derivatives of a periodic cubic
spline through the 100 phase points, as the pipeline does for its own compensation columns.

    python experiments/dg-003-trunk/package/modes.py [--cr FILE]   -> package/data/modes.json
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import mujoco  # noqa: E402

HINGES = ("lsj_fe", "lsj_lat", "lsj_ax")
LOCKED = ("tj_fe", "cj_fe")
MODES = ("rigid", "hip_cr", "counter_rotate", "sagittal", "level", "level_g80", "level_g50", "first_harmonic", "fh_level")
HJC_SHIFT_M = 0.05694 - 0.04347      # adr-0047 D1: thigh_right_pos_x 56.94 -> 43.47 mm
HIP_REF = "origin/exp/daedalus-dg-001-hip-arch:experiments/dg-001-hip-arch/package/data/trials_walk_treadmill_cr.npy"
# the reference module (catalog/actuators/cubemars-akh70-48-v1-kv41.md) and adr-0009 D4's factors
AKH70_48 = {"peak_nm": 222.0, "rated_nm": 74.0, "rated_rad_s": 28.0 * 2 * np.pi / 60.0, "no_load_rad_s": 35.0 * 2 * np.pi / 60.0}
AKH70_16 = {"peak_nm": 78.0, "rated_nm": 26.0, "rated_rad_s": 90.0 * 2 * np.pi / 60.0, "no_load_rad_s": 105.0 * 2 * np.pi / 60.0}
F_PEAK, F_RMS = 1.5, 1.25          # adr-0009 D4, balance class: envelope and recurring peak 1.5, thermal 1.25, tail 1.0


def rows_0009(t, w, unit):
    """adr-0009 D4's rows for torque samples t and speed samples w (strides, frames) of one actuator against one catalog unit. T_rep defaults to the
    continuous rating (adr-0009 D6: no repeated-peak rating is cited for the AKH70), T_mom to the datasheet peak. The ticket's own, looser, test
    (1.5 x p95 against the peak torque) is `ticket_peak`."""
    pk = np.abs(t).max(axis=1)
    p95, mx, rms = float(np.percentile(pk, 95)), float(pk.max()), float(np.sqrt((t ** 2).mean()))
    wk = np.abs(w).max(axis=1)
    return {"peak_p95_nm": p95, "peak_max_nm": mx, "rms_nm": rms, "speed_peak_p95_rad_s": float(np.percentile(wk, 95)), "speed_max_rad_s": float(wk.max()),
            "u_recurring_peak": F_PEAK * p95 / unit["rated_nm"], "u_tail": mx / unit["peak_nm"], "u_thermal": F_RMS * rms / unit["rated_nm"],
            "u_speed_p95_over_rated": float(np.percentile(wk, 95)) / unit["rated_rad_s"], "ticket_peak": F_PEAK * p95 / unit["peak_nm"]}


def load_root(data_dir: Path = HERE / "data"):
    meta = json.loads((data_dir / "root_walk_treadmill.json").read_text(encoding="utf-8"))
    return np.load(data_dir / "root_walk_treadmill.npy").astype(float), np.load(data_dir / "root_walk_treadmill_q0.npy").astype(float), meta


def load_hip_cr(path=None):
    local = HERE / "data" / "hip_cr_walk_treadmill.npy"       # a copy of the hip goal's file (sha256 70af6d82..., its commit 6b4215d), so the check runs without git
    if path is None and local.exists():
        path = local
    if path:
        return np.load(path).astype(float)
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "cr.npy"
        with open(f, "wb") as fh:
            subprocess.run(["git", "-C", str(REPO), "show", HIP_REF], check=True, stdout=fh)
        return np.load(f).astype(float)


class Model:
    def __init__(self):
        self.m = mujoco.MjModel.from_xml_path(str(REPO / "sim" / "models" / "freyja.xml"))
        self.d = mujoco.MjData(self.m)
        self.m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT) | int(mujoco.mjtDisableBit.mjDSBL_LIMIT)     # as dynamics.inverse_frame
        jid = lambda n: mujoco.mj_name2id(self.m, mujoco.mjtObj.mjOBJ_JOINT, n)
        self.qadr = {n: int(self.m.jnt_qposadr[jid(n)]) for n in HINGES + LOCKED}
        self.dof = {n: int(self.m.jnt_dofadr[jid(n)]) for n in HINGES + LOCKED}
        for n, ax in zip(HINGES, ([0, 1, 0], [1, 0, 0], [0, 0, 1])):
            assert np.allclose(self.m.jnt_axis[jid(n)], ax), f"{n}: the decomposition assumes the hinge order y, x, z"

    def inverse(self, qpos, qvel, qacc):
        d = self.d
        d.qpos[:], d.qvel[:], d.qacc[:] = qpos, qvel, qacc
        mujoco.mj_inverse(self.m, d)
        return d.qfrc_inverse


def periodic_derivatives(x, T):
    """x (N, k) at the N unique phase points of a cycle of duration T: (x', x'') from the periodic cubic spline."""
    n = len(x)
    t = np.linspace(0.0, T, n + 1)
    s = CubicSpline(t, np.vstack([x, x[:1]]), bc_type="periodic")
    return s(t[:-1], 1), s(t[:-1], 2)


def mean_rotation(R):
    """The rotation nearest the mean of a stack of rotation matrices (projection by SVD)."""
    u, _, vt = np.linalg.svd(R.mean(axis=0))
    if np.linalg.det(u @ vt) < 0:
        u[:, -1] *= -1
    return u @ vt


def hinge_angles(root_quat_wxyz, q_stand_hinges):
    """(N, 3) fe, lat, ax that hold the abdomen at the stride mean of its rigid-mode orientation, unwrapped about the standing values."""
    Rp = Rotation.from_quat(root_quat_wxyz[:, [1, 2, 3, 0]]).as_matrix()
    Rj0 = Rotation.from_euler("YXZ", q_stand_hinges).as_matrix()
    Rt = mean_rotation(Rp @ Rj0)
    ang = Rotation.from_matrix(np.transpose(Rp, (0, 2, 1)) @ Rt).as_euler("YXZ")
    return ang


def first_harmonic_angles(lat_cr, ax_cr, speed):
    """(N, 2) lateral and axial hinge angles of the pipeline's `first_harmonic` trunk reference at its median gain and lag for the speed, by the pipeline's
    own functions (`sim/scripts/retarget.py`: `trunk_joint_angles`, `FIRST_HARMONIC_DEFAULTS`). The pipeline's counter_rotate angles are exactly minus the
    pelvis's roll and yaw (`trunk_joint_angles` with zero gains), so the pelvis's roll and yaw are read from the hip goal's exported counter_rotate
    angles; the pelvis's pitch cancels in the formula and is set to zero."""
    sys.path.insert(0, str(REPO / "sim" / "scripts"))
    import retarget
    d = retarget.FIRST_HARMONIC_DEFAULTS[speed]
    gains, lags = (d["roll"]["median"][0], d["yaw"]["median"][0]), (d["roll"]["median"][1], d["yaw"]["median"][1])
    return retarget.trunk_joint_angles(np.zeros(len(lat_cr)), -np.asarray(ax_cr), -np.asarray(lat_cr), gains, lags)


def stride_series(M: Model, root, q0, T, hinge_q):
    """Inverse dynamics of one stride. root (N, 24); hinge_q (N, 3) or None for rigid. Returns tau (N, 5) for HINGES + LOCKED, q (N, 3), qd (N, 3)."""
    n = len(root)
    hq = np.tile([q0[M.qadr[h]] for h in HINGES], (n, 1)) if hinge_q is None else hinge_q
    hd, hdd = (np.zeros((n, 3)), np.zeros((n, 3))) if hinge_q is None else periodic_derivatives(hinge_q, T)
    tau = np.zeros((n, 5))
    qpos, qvel, qacc = q0.copy(), np.zeros(M.m.nv), np.zeros(M.m.nv)
    for k in range(n):
        qpos[:7] = root[k, :7]
        qvel[:6] = root[k, 7:13]
        qacc[:6] = root[k, 13:19]
        for i, h in enumerate(HINGES):
            qpos[M.qadr[h]], qvel[M.dof[h]], qacc[M.dof[h]] = hq[k, i], hd[k, i], hdd[k, i]
        f = M.inverse(qpos, qvel, qacc)
        tau[k] = [f[M.dof[h]] for h in HINGES + LOCKED]
    return tau, hq, hd


def rigid_terms(M: Model, root, q0):
    """The rigid mode's lumbosacral torque split by cause: gravity at the frame's orientation; plus the pelvis's linear acceleration; the full motion."""
    n = len(root)
    out = np.zeros((3, n, 3))
    qpos = q0.copy()
    for k in range(n):
        qpos[:7] = root[k, :7]
        zero = np.zeros(M.m.nv)
        lin = np.zeros(M.m.nv)
        lin[:3] = root[k, 13:16]
        full_v, full_a = np.zeros(M.m.nv), np.zeros(M.m.nv)
        full_v[:6], full_a[:6] = root[k, 7:13], root[k, 13:19]
        for j, (v, a) in enumerate(((zero, zero), (zero, lin), (full_v, full_a))):
            f = M.inverse(qpos, v, a)
            out[j, k] = [f[M.dof[h]] for h in HINGES]
    return out


def shift_root(root, dx_m):
    """The same stride with the pelvis origin moved dx forward in the pelvis frame (the retarget places the pelvis from the dataset's hip midpoint, so
    moving the HJC back by dx in the pelvis moves the pelvis origin, the LSJ, forward by dx relative to the measured hips): position, velocity and
    acceleration of the origin from the rigid-body relations, rotation unchanged."""
    out = root.copy()
    R = Rotation.from_quat(root[:, [4, 5, 6, 3]]).as_matrix()
    e = np.array([dx_m, 0.0, 0.0])
    w, al = root[:, 10:13], root[:, 16:19]                                    # body-frame angular velocity and acceleration (MuJoCo free joint)
    out[:, 0:3] += R @ e
    out[:, 7:10] += np.einsum("nij,nj->ni", R, np.cross(w, e))
    out[:, 13:16] += np.einsum("nij,nj->ni", R, np.cross(al, e) + np.cross(w, np.cross(w, e)))
    return out


def static_rows(M: Model, meta) -> dict:
    """The static rows the ticket's scorer A asks for: this package's inverse dynamics of the standing pose beside `stand_static` (sim/runs/DIGEST.md), the
    range-of-motion holds of `rom_sweep` (sim/runs/ENVELOPE.md, read from the files), and each against the reference unit's continuous rating (adr-0009 thermal row)."""
    import re
    stand = np.asarray(meta["stand_qpos"], float)
    f = M.inverse(stand, np.zeros(M.m.nv), np.zeros(M.m.nv)).copy()
    own = {h: float(f[M.dof[h]]) for h in HINGES + LOCKED}
    dig = (REPO / "sim" / "runs" / "DIGEST.md").read_text(encoding="utf-8")
    env = (REPO / "sim" / "runs" / "ENVELOPE.md").read_text(encoding="utf-8")
    out = {"standing_inverse_dynamics_nm": own, "stand_static_digest_nm": {}, "rom_sweep_envelope_nm": {}}
    sec = re.search(r"^## stand_static\n(.*?)(?=^## |\Z)", dig, re.M | re.S)
    dig = sec.group(1) if sec else ""
    run = re.search(r"Latest: (run\.[0-9-]+-stand_static)", dig)
    out["stand_static_run"] = run.group(1) if run else None
    for h in HINGES:
        m = re.search(rf"^\| {h} \| ([-0-9.]+) \| ([-0-9.]+) \|", dig, re.M)
        if m:
            out["stand_static_digest_nm"][h] = float(m.group(1))
        m = re.search(rf"^\| {h} \| ([-0-9.]+) \| (run\.[0-9-]+-rom_sweep) \|", env, re.M)
        if m:
            out["rom_sweep_envelope_nm"][h] = {"peak_nm": float(m.group(1)), "run": m.group(2)}
    ref = out["stand_static_digest_nm"].get("lsj_fe")
    if ref:
        out["standing_lsj_fe_relative_difference"] = abs(abs(own["lsj_fe"]) - abs(ref)) / abs(ref)
        out["standing_u_thermal_akh70_48"] = F_RMS * abs(ref) / AKH70_48["rated_nm"]
    out["rom_sweep_hold_u_thermal_akh70_48"] = {h: F_RMS * v["peak_nm"] / AKH70_48["rated_nm"] for h, v in out["rom_sweep_envelope_nm"].items()}
    return out


def ensemble_rms(tau, speeds, subjects) -> dict:
    """The statistic of Sibson et al. 2024, Table 4: per subject the RMS over the cycle of the subject's ensemble-averaged torque curve, then the mean
    and SD over subjects. (The pooled `rms_nm` of `stats` also holds the stride-to-stride variance.)"""
    out = {}
    speeds, subjects = np.asarray(speeds), np.asarray(subjects)
    for sp in sorted(set(speeds)):
        row = {}
        for i, h in enumerate(HINGES + LOCKED):
            v = []
            for sub in sorted(set(subjects[speeds == sp])):
                s = np.flatnonzero((speeds == sp) & (subjects == sub))
                v.append(float(np.sqrt((tau[s, :, i].mean(axis=0) ** 2).mean())))
            row[h] = {"mean_nm": float(np.mean(v)), "sd_nm": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0, "subjects": len(v)}
        out[sp] = row
    return out


def extract_check(doc) -> dict:
    """This package's rigid and hip_cr stride-peak statistics beside the committed extract's (sim/benchmarks/gait_extract.json)."""
    ex = json.loads((REPO / "sim" / "benchmarks" / "gait_extract.json").read_text(encoding="utf-8"))["results"]
    worst, rows = 0.0, {}
    for sp, r in ex.items():
        for mode_ex, mode_own in (("rigid", "rigid"), ("counter_rotate", "hip_cr")):
            if mode_ex not in r or mode_own not in doc["modes"] or sp not in doc["modes"][mode_own]:
                continue
            for h in HINGES:
                e = r[mode_ex]["joints"][h]["B"]["peak_torque_nm"]["all"]
                o = doc["modes"][mode_own][sp][h]
                d = max(abs(e["p95"] - o["peak_p95_nm"]), abs(e["max"] - o["peak_max_nm"]))
                rows[f"{sp}/{mode_ex}/{h}"] = {"extract_p95": e["p95"], "own_p95": o["peak_p95_nm"], "extract_max": e["max"], "own_max": o["peak_max_nm"]}
                worst = max(worst, d)
    fh, worst_fh = {}, 0.0
    lumb = json.loads((REPO / "sim" / "benchmarks" / "gait_extract.json").read_text(encoding="utf-8")).get("lumbosacral", {})
    if "first_harmonic" in doc["modes"]:
        for sp, r in lumb.items():
            for h in ("lsj_lat", "lsj_ax"):
                e = r[h]["first_harmonic median"]["peak_torque_nm"]
                o = doc["modes"]["first_harmonic"][sp][h]
                fh[f"{sp}/{h}"] = {"extract_p95": e["p95"], "own_p95": o["peak_p95_nm"], "extract_max": e["max"], "own_max": o["peak_max_nm"]}
                worst_fh = max(worst_fh, abs(e["p95"] - o["peak_p95_nm"]), abs(e["max"] - o["peak_max_nm"]))
    return {"largest_abs_difference_nm": worst, "rows": rows, "first_harmonic_largest_abs_difference_nm": worst_fh, "first_harmonic_rows": fh}


def stats(tau, qd, q, speeds, limits_deg):
    """Per speed and hinge: the extract's statistics (p95 and max over strides of the stride's peak |tau|), the pooled RMS, speed and power, and the
    utilisation of the reference module with adr-0009 D4's factors."""
    out = {}
    for sp in sorted(set(speeds)):
        s = np.flatnonzero(np.asarray(speeds) == sp)
        row = {"strides": int(len(s))}
        for i, h in enumerate(HINGES + LOCKED):
            t = tau[s, :, i]
            pk = np.abs(t).max(axis=1)
            r = {"peak_p95_nm": float(np.percentile(pk, 95)), "peak_max_nm": float(pk.max()), "rms_nm": float(np.sqrt((t ** 2).mean())),
                 "mean_nm": float(t.mean()), "rms_about_mean_nm": float(t.std())}
            if i < 3:
                w = qd[s, :, i]
                p = t * w
                wk = np.abs(w).max(axis=1)
                r.update({"speed_peak_p95_rad_s": float(np.percentile(wk, 95)), "speed_rms_rad_s": float(np.sqrt((w ** 2).mean())),
                          "power_peak_p95_w": float(np.percentile(np.abs(p).max(axis=1), 95)), "power_positive_mean_w": float(np.clip(p, 0, None).mean()),
                          "angle_min_deg": float(np.degrees(q[s, :, i].min())), "angle_max_deg": float(np.degrees(q[s, :, i].max())),
                          "angle_p2_5_deg": float(np.degrees(np.percentile(q[s, :, i], 2.5))), "angle_p97_5_deg": float(np.degrees(np.percentile(q[s, :, i], 97.5))),
                          "angle_swing_p95_deg": float(np.degrees(np.percentile(np.ptp(q[s, :, i], axis=1), 95))), "range_deg": limits_deg[h],
                          "util_peak": float(F_PEAK * r["peak_p95_nm"] / AKH70_48["peak_nm"]), "util_rms": float(F_RMS * r["rms_nm"] / AKH70_48["rated_nm"]),
                          "util_speed": float(np.percentile(wk, 95) / AKH70_48["rated_rad_s"]),
                          "unfactored_p95_over_peak": float(r["peak_p95_nm"] / AKH70_48["peak_nm"])})
                r["akh70_48"] = rows_0009(t, w, AKH70_48)
                r["akh70_16"] = rows_0009(t, w, AKH70_16)
            row[h] = r
        # an illustration of adr-0009 D2 (statistics after the map), not adr-0035's map: flexion and lateral bending shared by two equal actuators through a
        # unit differential (fe = (a + b) / 2, lat = (a - b) / 2), so each carries (tau_fe +- tau_lat) / 2 at the speed w_fe +- w_lat  [design, hypothetical]
        for name, sg in (("diff_a", 1.0), ("diff_b", -1.0)):
            row[name] = {"akh70_48": rows_0009((tau[s, :, 0] + sg * tau[s, :, 1]) / 2, qd[s, :, 0] + sg * qd[s, :, 1], AKH70_48)}
        out[sp] = row
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cr", default=None, help="the hip goal's trials_walk_treadmill_cr.npy (default: git show from its branch)")
    ap.add_argument("--no-hip", action="store_true", help="skip the cross-check against the hip goal's export")
    a = ap.parse_args(argv)
    root, q0, meta = load_root()
    M = Model()
    speeds = [s["speed"] for s in meta["strides"]]
    T = [s["duration_s"] for s in meta["strides"]]
    ns, nf = root.shape[:2]
    limits = {h: [float(x) for x in np.degrees(M.m.jnt_range[mujoco.mj_name2id(M.m, mujoco.mjtObj.mjOBJ_JOINT, h)])] for h in HINGES}
    stand = np.array([meta["stand_qpos"][M.qadr[h]] for h in HINGES])
    hip = None if a.no_hip else load_hip_cr(a.cr)

    res = {m: {"tau": np.zeros((ns, nf, 5)), "q": np.zeros((ns, nf, 3)), "qd": np.zeros((ns, nf, 3))} for m in MODES
           if not (m in ("hip_cr", "first_harmonic", "fh_level") and hip is None)}
    terms = np.zeros((ns, 3, nf, 3))
    shifted = {m: {"tau": np.zeros((ns, nf, 5)), "q": np.zeros((ns, nf, 3)), "qd": np.zeros((ns, nf, 3))} for m in ("rigid", "level")}
    for s in range(ns):
        ang = hinge_angles(root[s, :, 3:7], [q0[s, M.qadr[h]] for h in HINGES])
        rigid_q = np.tile([q0[s, M.qadr[h]] for h in HINGES], (nf, 1))
        plans = {"rigid": None,
                 "counter_rotate": np.column_stack([rigid_q[:, 0], ang[:, 1], ang[:, 2]]),
                 "sagittal": np.column_stack([ang[:, 0], rigid_q[:, 1], rigid_q[:, 2]]),
                 "level": ang,
                 # the level mode tracked only in part: the hinges make 80% and 50% of the compensating motion about the rigid pose
                 "level_g80": rigid_q + 0.8 * (ang - rigid_q), "level_g50": rigid_q + 0.5 * (ang - rigid_q)}
        if hip is not None:
            plans["hip_cr"] = np.column_stack([rigid_q[:, 0], hip[s, :, 3], hip[s, :, 6]])
            # the pipeline's human-like reference (trunk IMU first harmonic, median gain and lag), flexion rigid as the pipeline has it, and the same
            # with the flexion hinge holding the trunk's pitch as in the level mode
            fh = first_harmonic_angles(hip[s, :, 3], hip[s, :, 6], speeds[s])
            plans["first_harmonic"] = np.column_stack([rigid_q[:, 0], fh[:, 0], fh[:, 1]])
            plans["fh_level"] = np.column_stack([ang[:, 0], fh[:, 0], fh[:, 1]])
        for m, hq in plans.items():
            tau, q, qd = stride_series(M, root[s], q0[s], T[s], hq)
            res[m]["tau"][s], res[m]["q"][s], res[m]["qd"][s] = tau, q, qd
        terms[s] = rigid_terms(M, root[s], q0[s])
        rs = shift_root(root[s], HJC_SHIFT_M)
        ang_s = hinge_angles(rs[:, 3:7], [q0[s, M.qadr[h]] for h in HINGES])
        for m, hq in (("rigid", None), ("level", ang_s)):
            shifted[m]["tau"][s], shifted[m]["q"][s], shifted[m]["qd"][s] = stride_series(M, rs, q0[s], T[s], hq)
        if s % 200 == 0:
            print(f"stride {s}/{ns}", flush=True)

    doc = {"generated_by": "experiments/dg-003-trunk/package/modes.py", "source": {"root_npy_sha256": meta["npy_sha256"], "model_sha256": meta["model_sha256"],
                                                                                 "spec": meta["spec"], "method": meta["method"], "stand_pose": meta["stand_pose"]},
           "reference_module": {"name": "AKH70-48", **AKH70_48}, "second_module": {"name": "AKH70-16", **AKH70_16},
           "factors": {"peak": F_PEAK, "rms": F_RMS, "tail": 1.0, "source": "adr-0009 D4 (balance class); T_rep = the continuous rating by D6's default"},
           "stand_hinges_deg": [float(x) for x in np.degrees(stand)], "checks": {}, "modes": {}, "rigid_terms": {}}

    # check 1: this script's rigid torques against the exported ones (the pipeline's)
    exp = root[:, :, 19:24]
    d = res["rigid"]["tau"] - exp
    doc["checks"]["rigid_vs_export_max_abs_nm"] = {h: float(np.abs(d[:, :, i]).max()) for i, h in enumerate(HINGES + LOCKED)}
    # check 2: the hip goal's counter_rotate angles through this script against the hip goal's torques
    if hip is not None:
        dh = res["hip_cr"]["tau"][:, :, :3] - hip[:, :, [2, 5, 8]]
        doc["checks"]["hip_cr_vs_hip_export_max_abs_nm"] = {h: float(np.abs(dh[:, :, i]).max()) for i, h in enumerate(HINGES)}
        doc["checks"]["hip_cr_vs_hip_export_rms_nm"] = {h: float(np.sqrt((dh[:, :, i] ** 2).mean())) for i, h in enumerate(HINGES)}
        da = res["counter_rotate"]["q"][:, :, 1:] - res["hip_cr"]["q"][:, :, 1:]
        da = da - da.mean(axis=1, keepdims=True)
        doc["checks"]["own_counter_rotate_angles_vs_hip_cr_max_abs_deg_mean_removed"] = float(np.degrees(np.abs(da).max()))
    for m in res:
        doc["modes"][m] = stats(res[m]["tau"], res[m]["qd"], res[m]["q"], speeds, limits)
    doc["static"] = static_rows(M, meta)
    doc["checks"]["extract"] = extract_check(doc)
    doc["ensemble_rms"] = {m: ensemble_rms(res[m]["tau"], speeds, [x["subject"] for x in meta["strides"]]) for m in res}
    # adr-0047 sensitivity: the pelvis origin 13.47 mm forward of where the retarget put it (see shift_root)
    doc["hjc_x_shift"] = {"shift_m": HJC_SHIFT_M, "modes": {m: stats(shifted[m]["tau"], shifted[m]["qd"], shifted[m]["q"], speeds, limits) for m in shifted}}
    doc["hjc_x_shift"]["largest_p95_change_nm"] = max(abs(doc["hjc_x_shift"]["modes"][m][sp][h]["peak_p95_nm"] - doc["modes"][m][sp][h]["peak_p95_nm"])
                                                      for m in shifted for sp in doc["modes"][m] for h in HINGES)
    for sp in sorted(set(speeds)):
        s = np.flatnonzero(np.asarray(speeds) == sp)
        row = {}
        for i, h in enumerate(HINGES):
            g, gl, full = terms[s, 0, :, i], terms[s, 1, :, i], terms[s, 2, :, i]
            row[h] = {"gravity_mean_nm": float(g.mean()), "gravity_peak_p95_nm": float(np.percentile(np.abs(g).max(axis=1), 95)),
                      "gravity_plus_linear_peak_p95_nm": float(np.percentile(np.abs(gl).max(axis=1), 95)),
                      "full_peak_p95_nm": float(np.percentile(np.abs(full).max(axis=1), 95)),
                      "linear_term_rms_nm": float(np.sqrt(((gl - g) ** 2).mean())), "angular_term_rms_nm": float(np.sqrt(((full - gl) ** 2).mean())),
                      "gravity_rms_nm": float(np.sqrt((g ** 2).mean()))}
        doc["rigid_terms"][sp] = row
    (HERE / "data").mkdir(exist_ok=True)
    with open(HERE / "data" / "modes.json", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    np.savez_compressed(Path(tempfile.gettempdir()) / "dg-003-modes-series.npz", **{f"{m}_{k}": v.astype(np.float32) for m, r in res.items() for k, v in r.items()})

    print(json.dumps({k: v for k, v in doc["checks"].items() if k != "extract"}, indent=1))
    print("extract: largest |difference| of p95 or max", doc["checks"]["extract"]["largest_abs_difference_nm"],
          "; first_harmonic rows", doc["checks"]["extract"]["first_harmonic_largest_abs_difference_nm"])
    print("static", json.dumps({k: v for k, v in doc["static"].items()}, indent=None)[:900])
    print("hjc shift: largest p95 change", doc["hjc_x_shift"]["largest_p95_change_nm"],
          {m: {sp: [round(doc["hjc_x_shift"]["modes"][m][sp][h]["peak_p95_nm"], 1) for h in HINGES] for sp in ("1.4", "1.6")} for m in shifted})
    for m in res:
        for sp in ("1.4", "1.6"):
            r = doc["modes"][m][sp]
            print(f"{m:15s} {sp}  " + "  ".join(f"{h}: p95 {r[h]['peak_p95_nm']:6.1f} max {r[h]['peak_max_nm']:6.1f} rms {r[h]['rms_nm']:5.1f} w95 {r[h]['speed_peak_p95_rad_s']:5.2f}" for h in HINGES))
    for m in res:
        r = doc["modes"][m]["1.6"]
        print(f"{m:15s} 1.6 adr-0009 u(recurring peak / tail / thermal) AKH70-48: " + "  ".join(
            f"{h}: {r[h]['akh70_48']['u_recurring_peak']:.2f}/{r[h]['akh70_48']['u_tail']:.2f}/{r[h]['akh70_48']['u_thermal']:.2f}" for h in HINGES + ("diff_a", "diff_b")))
    for sp in ("1.4", "1.6"):
        print("terms", sp, json.dumps({h: {k: round(v, 1) for k, v in doc["rigid_terms"][sp][h].items()} for h in HINGES}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
