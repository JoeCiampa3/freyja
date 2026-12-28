"""dg-017, memo 167e: fall_energy.py's fall again, with a pin at the breastbone end of the right collarbone that gives at a set twist and lets the shoulder swing back. How far does it turn, how much is left for the arm's cover,
and what happens when she lands more on her front (yaw below 0) or more on her back (above 0)? The arm is fixed to the collarbone. Only the shoulder meets the floor, and each run starts just above it at 4.7 m/s, because a body tipped from standing with a turn rolls onto its back on the way down. Usage: fall_pin.py; writes data/in17/fall_pin.json."""
import json
from multiprocessing import Pool
import mujoco as mj
import numpy as np
import fall_energy as fe
from paths import PKG
from fall_swing import HOME, W, axis, rot
DT = 1e-5                                                                  # the arm is light and the cover stiff: 1e-4 gives energy to the arm
PIVOT = np.array([0.0140, -0.1755, 1.348]) - W / 1000                      # joint 176 mm from the midline, less the collarbone
base = fe.model


def with_pin(az, twist):
    def model(weld=False):
        real = mj.MjSpec.compile

        def compile_(sp):
            b = sp.body("upper_arm_right"); b.add_joint(name="collar_pin", type=mj.mjtJoint.mjJNT_HINGE, pos=(PIVOT - np.array([0.014, -0.1925, 1.348])).tolist(), axis=axis(az).tolist()); return real(sp)
        mj.MjSpec.compile = compile_
        try:
            return base(weld)
        finally:
            mj.MjSpec.compile = real
    return model


def one(a):
    joints, az, twist, yaw, cap, mu = a; fe.MU = mu; fe.DT = DT; fe.AFTER = 0.1; fe.LAND = 4.7; step = mj.mj_step; seen = {"q": [0.0, 0.0]}
    if az is not None:
        fe.model = with_pin(az, twist)

        def go(m, d):
            j = m.joint("collar_pin").id; k = m.jnt_dofadr[j]; m.dof_frictionloss[k] = twist; m.dof_damping[k] = 0.5; step(m, d); q = float(d.qpos[m.jnt_qposadr[j]]); seen["q"] = [min(seen["q"][0], q), max(seen["q"][1], q)]
        mj.mj_step = go
    try:
        _, r = fe.sim(("", joints, cap, ("hand", "elbow", "hip", "knee", "head"), np.radians(yaw), {}))
    finally:
        fe.model = base; mj.mj_step = step
    o = {"energy_into_cover_J": r["energy_J"].get("shoulder", 0), "cover_crushed_mm": r["crushed_mm"].get("shoulder", 0), "finite": r["finite"]}
    if az is not None:
        a0, a1 = np.degrees(seen["q"]); q = a1 if a1 > -a0 else a0; o |= {"pin_turn_deg": round(float(q), 1), "pin_energy_J": round(float(twist * np.radians(a1 - a0))), "moves_mm": (rot(axis(az), q) @ W - W).round(0).tolist()}
    return f"{joints}, " + (f"pin at {az} deg giving at {twist} N m" if az is not None else "no pin") + f", cover {cap} kN, yaw {yaw}, floor friction {mu}", o


if __name__ == "__main__":
    Y = (-30, -20, -10, 0, 10, 20, 30)
    C = [("welded", az, tw, y, 20, mu) for az, tw, mu in ((None, 0, 0.4), (180, 600, 0.0), (180, 600, 0.4), (165, 420, 0.4), (180, 300, 0.4)) for y in Y] + [("held hard", az, tw, y, 20, 0.4) for az, tw in ((None, 0), (180, 300)) for y in Y]
    out = {}
    with Pool(4) as p:
        for k, v in p.imap(one, C):
            out[k] = v; print(k, json.dumps(v), flush=True)
    (HOME / "data/in17/fall_pin.json").write_text(json.dumps(out, indent=1))
