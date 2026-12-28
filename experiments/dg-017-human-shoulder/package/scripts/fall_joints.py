"""dg-017, memo 167e: how much of the 'joints give' saving survives once the joints carry their motors' own turning inertia and hold harder. fall_pin.py's landing (starts just above the floor at 4.7 m/s, only the shoulder lands, 20 kN), no pin.
The model has no motor inertia, so each hinge gets the same added inertia (kg m2 at the joint, a bracket, not a design value) and the same holding torque. Writes data/fall_joints.json."""
import json
from multiprocessing import Pool
import mujoco as mj
import numpy as np
import fall_energy as fe
from fall_swing import HOME
base = fe.model


def one(a):
    arm, hold, yaw = a; fe.DT = 2e-5; fe.AFTER = 0.1; fe.LAND = 4.7; step = mj.mj_step

    def model(weld=False):
        m = base(weld); m.dof_armature[6:] = arm; return m

    def go(m, d):
        m.dof_frictionloss[6:] = hold; step(m, d)
    fe.model = model; mj.mj_step = go
    try:
        _, r = fe.sim(("", "held hard", 20, ("hand", "elbow", "hip", "knee", "head"), np.radians(yaw), {}))
    finally:
        fe.model = base; mj.mj_step = step
    return f"inertia {arm}, holding {hold} N m, turned {yaw}", {"energy_into_shoulder_J": r["energy_J"].get("shoulder", 0), "crushed_mm": r["crushed_mm"].get("shoulder", 0), "energy_before_J": r["energy_before_J"], "energy_after_J": r["energy_after_J"], "finite": r["finite"]}


if __name__ == "__main__":
    C = [(i, h, y) for i in (0.0, 0.02, 0.1, 0.3, 1.0) for h in (30, 150) for y in (0, 20)] + [(0.1, 300, y) for y in (0, 20)]; out = {}
    with Pool(4) as p:
        for k, v in p.imap(one, C):
            out[k] = v; print(k, json.dumps(v), flush=True)
    (HOME / "data/fall_joints.json").write_text(json.dumps(out, indent=1))
