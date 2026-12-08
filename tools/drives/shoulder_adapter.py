"""
The `shoulder-demand/1` adapter (adr-0035 D4): data/shoulder/demand.json's D3 trials, on the gimbal axes, entering at the gimbal's output.

The case names, by address, its speed row's peak arm speed and payload (the packaging inputs' speed rows) and the gimbal's u1. The adapter selects
every D3 trial with that speed and payload. demand.json keeps, per trial, the gimbal torques and, per kinematics row (a stroke: family, start,
peak speed), the gimbal rates, at 101 samples (s = t / T, every 4th of 401), rounded to 1e-4. It keeps no joint angles, so the adapter recomputes
them from each row's own definition through shoulder_demand.py's `Stroke` (called, not copied) on the same 401-sample grid, keeps every 4th, and
checks the recomputed rates against the stored ones and the recomputed stroke duration against the stored T_s. The file is never rewritten.

The torques and rates entering the map are demand.json's stored values, not the recomputation.
"""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from . import adapters
from .elements import DriveError
from .gimbal import demand_module

QDOT_ROUND = 0.5e-4        # demand.json rounds q_dot to 1e-4 rad/s (shoulder_demand.SAMPLE_ROUND): the recomputation may differ by half that
FLOAT_SLACK = 1e-9         # on top, for two float computations of the same quantity
CODE = ("analysis/shoulder_demand.py", "analysis/shoulder_axis_search.py")   # the code the recomputation calls: hashed with the map's inputs
T_REL = 1e-9               # demand.json writes T_s to 10 significant digits (shoulder_demand.SIG)


def shoulder_demand_v1(drive, case: dict, n: int) -> adapters.Trials:
    sd = demand_module()
    spec = case["trials"]
    src = spec["demand"]
    speed = float(drive.resolve(spec["speed"]))
    payload = str(drive.resolve(spec["payload"]))
    u1 = drive.resolve(spec["u1"])
    D3 = {k: drive.resolve(f"{src}#/D3/{k}") for k in ("kinematics", "trials", "amplitude_deg")}
    samples = drive.resolve(f"{src}#/samples")
    s = np.array(samples["s"], float)
    keep = int(round((sd.N_SAMPLES - 1) / (len(s) - 1)))
    if n != 3:
        raise DriveError(f"case {case['id']}: shoulder-demand/1 enters on the 3 gimbal axes, the entry has {n}")
    ctx = SimpleNamespace(gimbal=sd.Gimbal(u1))
    amp = float(D3["amplitude_deg"])
    kin, worst_qd, worst_T = {}, 0.0, 0.0
    trials = []
    for i, t in enumerate(D3["trials"]):
        if float(t["omega_pk_deg_s"]) != speed or t["payload"] != payload:
            continue
        kid = t["kin"]
        if kid not in kin:
            row = D3["kinematics"][kid]
            if row["id"] != kid:
                raise DriveError(f"{src}: kinematics row {kid} carries id {row['id']}")
            st = sd.Stroke(ctx, row["family"], float(row["start_deg"]), amp, float(row["omega_pk_deg_s"]))
            if not np.allclose(st.s[::keep], s, rtol=0, atol=1e-12):
                raise DriveError(f"{src}: the stored sample grid is not every {keep}th of the stroke's")
            stored_qd = np.array(samples["kinematics"][kid], float)
            worst_qd = max(worst_qd, float(np.abs(st.qdot[::keep].T - stored_qd).max()))
            worst_T = max(worst_T, abs(st.T - float(row["T_s"])) / st.T)
            kin[kid] = {"id": kid, "T_s": float(row["T_s"]), "theta": st.q[::keep].T.copy(), "omega": stored_qd,
                        "meta": {"family": row["family"], "start_deg": float(row["start_deg"]), "omega_pk_deg_s": float(row["omega_pk_deg_s"])}}
        trials.append({"kin": kid, "tau": np.array(samples["torque"][i], float),
                       "meta": {"demand_trial": i, "elbow_deg": float(t["elbow_deg"]), "payload": t["payload"]}})
    if not trials:
        raise DriveError(f"case {case['id']}: no D3 trial in {src} at {speed:g} deg/s with payload {payload!r}")
    if worst_qd > QDOT_ROUND + FLOAT_SLACK:
        raise DriveError(f"case {case['id']}: the recomputed q_dot differs from {src}'s stored one by {worst_qd:.3g} rad/s (> {QDOT_ROUND:g}): "
                         "the stroke definitions do not reproduce the stored samples")
    if worst_T > T_REL:
        raise DriveError(f"case {case['id']}: a recomputed stroke duration differs from the stored T_s by {worst_T:.3g} relative")
    tr = adapters.Trials(s, [kin[k] for k in sorted(kin)], trials, files=list(CODE),
                         checks={"speed_deg_s": speed, "payload": payload, "trials": len(trials), "kinematics": len(kin),
                                 "qdot_max_abs_difference_rad_s": float(np.round(worst_qd, 12)), "qdot_tolerance_rad_s": QDOT_ROUND + FLOAT_SLACK,
                                 "T_max_relative_difference": float(np.round(worst_T, 15)), "T_tolerance": T_REL,
                                 "theta": "recomputed by shoulder_demand.Stroke from each kinematics row's family, start and speed; tau and omega as stored"})
    adapters._check(tr, n, src)
    return tr


adapters.ADAPTERS["shoulder-demand/1"] = shoulder_demand_v1
