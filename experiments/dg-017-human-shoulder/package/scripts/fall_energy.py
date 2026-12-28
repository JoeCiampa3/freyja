"""dg-017, memo 167e: how much of a side fall's energy goes into her shoulder. Two answers.

rule   adr-0037 D1(c)'s own formula: every joint welded, m_eff at the contact from the whole body's inertia, speed from the rigid topple about the outer edge of the foot, E = m_eff v^2 / 2 + m g s.
sim    the model (sim/models/freyja.xml) toppled sideways from 10 degrees, its own contacts on for the feet only. Seven places on her right side meet the floor through a crushing pad: a force that rises to a set level in 2 mm, holds,
       and does not push back. The energy into each pad and how far it is crushed are read off, so nothing rests on MuJoCo's soft contacts. Joints: `welded` (none at all, as the rule), `stiff` (6000 N m a radian), `held hard` (friction of 150 N m), `held` (30 N m, a motor's rough hold), `limp` (2 N m). Joint limits are the model's own.
Places are the sculpt's outline with the arms hanging and the joint at 176 mm. Usage: fall_energy.py; writes data/fall_energy.json."""
import json
from multiprocessing import Pool
import mujoco as mj
import numpy as np
from paths import PKG, ROOT
G = 9.81; TILT = 10.0; DT = 1e-4; MU = 0.4; AFTER = 0.6; LAND = None
#            body, height, out from the midline, force level kN
PLACES = {"foot edge": ("foot_right", 0.01, 0.138, 5), "knee": ("shank_right", 0.45, 0.145, 10), "hip": ("pelvis", 0.88, 0.175, 20), "hand": ("hand_right", 0.80, 0.215, 3), "elbow": ("forearm_right", 1.08, 0.225, 10), "shoulder": ("upper_arm_right", 1.32, 0.222, 20), "head": ("head_and_neck", 1.60, 0.075, 5)}


def model(weld=False):
    sp = mj.MjSpec.from_file(str(ROOT / "sim/models/freyja.xml"))
    if weld:
        for x in list(sp.actuators) + list(sp.sensors) + [e for e in sp.equalities] + list(sp.keys) + [j for j in sp.joints if j.type == mj.mjtJoint.mjJNT_HINGE]:
            sp.delete(x)
    m = sp.compile(); feet = {i for i in range(m.nbody) if m.body(i).name.startswith(("foot", "toe"))}
    for g in range(m.ngeom):
        if m.geom_bodyid[g] and m.geom_bodyid[g] not in feet:
            m.geom_contype[g] = m.geom_conaffinity[g] = 0
    m.opt.timestep = DT; m.opt.integrator = mj.mjtIntegrator.mjINT_IMPLICITFAST; return m


def rule(m, name="shoulder"):
    d = mj.MjData(m); mj.mj_forward(m, d); M = m.body_mass.sum(); c = (m.body_mass[:, None] * d.xipos).sum(0) / M; I = 0.0
    for b in range(1, m.nbody):
        R = d.ximat[b].reshape(3, 3); r = d.xipos[b] - c; I += (R @ np.diag(m.body_inertia[b]) @ R.T)[0, 0] + m.body_mass[b] * (r[1] ** 2 + r[2] ** 2)
    edge = np.array([0, -0.138, 0.0]); _, z, y, F = PLACES[name]; p = np.array([0, -y, z]); a = np.arctan2(p[2], abs(p[1]) - 0.138); rot = lambda v: v[2] * np.cos(a) - (-v[1] - 0.138) * np.sin(a)               # noqa: E731  height once turned by a
    drop = np.hypot(c[2], 0.138) - rot(c); w = np.sqrt(2 * M * G * drop / (I + M * ((c - edge) ** 2)[1:].sum())); v = w * np.hypot(p[2], abs(p[1]) - 0.138)
    n = np.array([-np.sin(0), -np.sin(a), np.cos(a)]); n = np.array([0, np.sin(a), np.cos(a)]); r = p - c; tq = r[1] * n[2] - r[2] * n[1]; me = 1 / (1 / M + tq ** 2 / I); out = {}
    for f in (20, 40):
        s = 0.0
        for _ in range(60):
            E = 0.5 * me * v ** 2 + M * G * s; s = 1.25 * E / (0.6 * f * 1000)
        out[f"{f} kN"] = {"energy_J": round(float(min(E, 540))), "stroke_mm": round(1000 * 1.25 * min(E, 540) / (0.6 * f * 1000), 1)}
    return {"mass_kg": round(float(M), 1), "inertia_kgm2": round(float(I), 1), "effective_mass_kg": round(float(me), 1), "speed_m_s": round(float(v), 2)} | out


def mul(m, d):
    r = np.zeros(m.nv); mj.mj_mulM(m, d, r, d.qvel); return r


def sim(a):
    label, joints, shoulder_kN, skip, yaw, seedpose = a; m = model(joints == "welded"); fr = {"welded": 0.0, "stiff": 0.0, "held": 30.0, "held hard": 150.0, "limp": 2.0}[joints]; hinge = m.jnt_type == 3
    for j in np.where(hinge)[0]:
        k = m.jnt_dofadr[j]; m.dof_damping[k] = 5.0 if joints == "stiff" else 0.5; m.dof_frictionloss[k] = fr; m.jnt_stiffness[j] = 6000.0 if joints == "stiff" else 0.0; m.qpos_spring[m.jnt_qposadr[j]] = 0.0
    d = mj.MjData(m); t = np.radians(TILT if LAND is None else 85.0); q = d.qpos
    for n, v in seedpose.items():
        q[m.jnt_qposadr[m.joint(n).id]] = v; m.qpos_spring[m.jnt_qposadr[m.joint(n).id]] = v
    mj.mj_forward(m, d); loc = {}
    for k, (b, z, y, f) in PLACES.items():
        i = m.body(b).id; w = np.array([m.geom_pos[0][0] * 0 + d.xipos[i][0], -y, z]); loc[k] = (i, d.xmat[i].reshape(3, 3).T @ (w - d.xpos[i]), 1000.0 * (shoulder_kN if k == "shoulder" else f))
    e = np.array([0, -0.138, 0.0]); Ry = np.array([[np.cos(yaw), -np.sin(yaw), 0], [np.sin(yaw), np.cos(yaw), 0], [0, 0, 1]]); Rx = np.array([[1, 0, 0], [0, np.cos(t), -np.sin(t)], [0, np.sin(t), np.cos(t)]])
    p0 = q[:3].copy(); q[:3] = Rx @ (Ry @ p0 - e) + e; Q = np.zeros(4); mj.mju_mat2Quat(Q, (Rx @ Ry).ravel()); q0 = q[3:7].copy(); mj.mju_mulQuat(q[3:7], Q, q0); q[2] += 0.002
    if LAND is not None:                                  # start 1 mm above the floor, turning about the foot's edge so that the shoulder comes down at LAND m/s
        mj.mj_forward(m, d); i, r, _ = loc["shoulder"]; h = (d.xpos[i] + d.xmat[i].reshape(3, 3) @ r); q[2] += 0.001 - h[2]; w = LAND / abs(h[1] - e[1]); c = q[:3] - e; d.qvel[:3] = np.cross([w, 0, 0], c); d.qvel[3:6] = d.xmat[1].reshape(3, 3).T @ [w, 0, 0]
    mj.mj_forward(m, d); M0 = float(m.body_mass.sum()); E0 = M0 * G * float(d.subtree_com[1][2]); deep = {k: 0.0 for k in loc}; J = dict(deep); first = {}; v0 = {}; peak = 0.0; mj.mj_forward(m, d); jac = np.zeros((3, m.nv))
    while d.time < 3.0:
        d.qfrc_applied[:] = 0
        for k, (i, r, f) in loc.items():
            if k in skip: continue                                                                        # noqa: E701
            w = d.xpos[i] + d.xmat[i].reshape(3, 3) @ r; x = -w[2]
            if x <= 0: continue                                                                           # noqa: E701
            mj.mj_jac(m, d, jac, None, w, i); vz = jac[2] @ d.qvel; vh = jac[:2] @ d.qvel; first.setdefault(k, d.time); v0.setdefault(k, -vz)
            F = f * min(1, x / 0.002) if x >= deep[k] else max(0.0, f * min(1, deep[k] / 0.002) - (deep[k] - x) * f / 0.002); F = F if vz < 0 or x < deep[k] else F
            if x > deep[k]: deep[k] = x                                                                   # noqa: E701
            J[k] += F * -vz * m.opt.timestep; d.qfrc_applied[:] += jac[2] * F - MU * F * np.tanh(vh / 0.05) @ jac[:2]
        mj.mj_step(m, d)
        if first and d.time > min(first.values()) + AFTER: break                                            # noqa: E701
    return label, {"order": sorted(first, key=first.get), "speed_m_s": {k: round(float(v), 2) for k, v in v0.items()}, "energy_J": {k: round(v) for k, v in J.items() if v > 0.5}, "energy_after_J": round(float(0.5 * d.qvel @ mul(m, d) + M0 * G * d.subtree_com[1][2]), 0), "energy_before_J": round(E0), "crushed_mm": {k: round(1000 * v, 1) for k, v in deep.items() if v > 0}, "finite": bool(np.isfinite(d.qpos).all())}


if __name__ == "__main__":
    m = model(); names = [m.joint(j).name for j in range(m.njnt)]; print(names); out = {"rule": rule(m)}; print(out)
    ALONE = ("hand", "elbow", "hip", "knee", "head"); ALL = ("welded", "stiff", "held hard", "held", "limp")
    C = [(f"{j}, 20 kN", j, 20, (), 0.0, {}) for j in ALL] + [(f"{j}, 20 kN, shoulder alone", j, 20, ALONE, 0.0, {}) for j in ALL] + [(f"{j}, {f} kN, shoulder alone", j, f, ALONE, 0.0, {}) for j in ("welded", "held hard", "held") for f in (5, 10, 40)]
    C += [(f"{j}, 20 kN, hand and elbow out of the way", j, 20, ("hand", "elbow"), 0.0, {}) for j in ("welded", "held hard", "held")] + [(f"{j}, 20 kN, turned {y} deg, shoulder alone", j, 20, ALONE, np.radians(y), {}) for j in ("held hard", "held") for y in (-20, -10, 10, 20)]
    with Pool(4) as p:
        for k, v in p.imap(sim, C):
            out[k] = v; print(k, json.dumps(v), flush=True)
    (PKG / "data/fall_energy.json").write_text(json.dumps(out, indent=1))
