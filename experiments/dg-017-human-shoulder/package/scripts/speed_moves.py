"""dg-017, memo 167d: peak speed of each motor axis in memo 161's simulated arm movements (standing and walking), converted from the model's hinges to each set of axes. Usage: speed_moves.py"""
from gimbal_speed import *                                                                   # noqa: F403  puts analysis/ on the path
import shoulder_motor_class as mc
el = mc.gimbal_element(); C = np.array(json.loads((HOME / "data/in17/fit/hinge-in17-geared.json").read_text())["pitch_axis"])
AXES = (("today", CTX.gimbal.u1, "none"), ("memo 167c, geared", C, "geared"), ("new axes, geared", np.array([-.252, -.686, .683]), "geared"), ("new axes, hinge motor", np.array([-.035, -.718, .695]), "rule"))
for case in ("unloaded", "loaded"):
    top = {}
    for k in json.loads((mc.ROOT / mc.RUNS / f"{case}.json").read_text())["kinematics"]:
        R = el.hinge_fk(np.array(k["theta"]))
        for n, u, kind in AXES:
            v = np.degrees(np.abs(np.gradient(solve(sd.Gimbal(u), R, kind), np.linspace(0, k["T_s"], len(R)), axis=0))).max(0); top[n] = np.maximum(top.get(n, 0), v)
    for n, v in top.items():
        print(case, n, "hinge / pitch / roll / twist, deg/s", v.round(0))
