"""analysis/shoulder_joint_force.py (memo 165): the force across the right shoulder joint in the controller's simulated arm movements.

analysis/shoulder_arm_runs.py (memo 161) keeps the shoulder's three hinge torques, which give the whole moment across the joint, but not the force. This
script repeats its two design cases (`loaded`, `unloaded`) with its own jobs, and reads the force and the moment the upper arm gets from the thorax from
MuJoCo (cfrc_int after mj_rnePostConstraint), moved to the shoulder centre and turned into the thorax frame. The force does not depend on where the motor axes
point; analysis/shoulder_joint_loads.py splits it on them.

Two things are checked before anything is written, on every run: the moment MuJoCo reports is the one the kept hinge torques add up to (MOMENT_TOL), and
those torques are the ones committed in data/shoulder/arm_runs/ (TORQUE_TOL). The second fails when the controller has changed since: rerun
analysis/shoulder_arm_runs.py first, then this.

    python analysis/shoulder_joint_force.py [--jobs 4]      about 12 minutes on 4 cores; finished runs are kept in .fy-cache/shoulder-joint-force/

Writes data/shoulder/arm_runs/joint_force.json (generated, tracked, banner keys, no timestamps).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "tools"), str(ROOT / "sim" / "scripts")]

import shoulder_arm_runs as sar  # noqa: E402

OUT = "data/shoulder/arm_runs/joint_force.json"
CACHE = ROOT / ".fy-cache" / "shoulder-joint-force"
CASES = ("loaded", "unloaded")
EVERY = 1                    # rows kept while a run goes: every step, as the committed torques were averaged
MOMENT_TOL = 0.05            # N m: MuJoCo's moment against the hinge torques', every kept row; set before the runs
TORQUE_TOL = 0.05            # N m: the hinge torques of this run against the committed ones, as 20 ms means on the committed samples


def jobs() -> list:
    speeds = {sar.CASES[c]["speed_deg_s"] for c in CASES}
    return [j for j in sar.jobs() if j[1] in speeds]


def run(job) -> str:
    out = CACHE / f"{sar.key(*job)}.npz"
    if out.is_file():
        return "kept"
    import mujoco as mj
    import proto
    import protoarms as pa
    move, speed, kg, walking, moment = job
    rows, keep, simulate, measure = [], {}, proto.simulate, pa.measure

    def on_row(k, m, d, rec):
        if k % EVERY:
            return
        mj.mj_rnePostConstraint(m, d)
        arm, thorax = (mj.mj_name2id(m, mj.mjtObj.mjOBJ_BODY, n) for n in ("upper_arm_right", "thorax"))
        centre = d.xanchor[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, "shoulder_fe_right")]
        force, about = d.cfrc_int[arm, 3:].copy(), d.subtree_com[m.body_rootid[arm]]
        R = d.xmat[thorax].reshape(3, 3)
        rows.append(np.r_[k, R.T @ force, R.T @ (d.cfrc_int[arm, :3] + np.cross(about - centre, force))])

    def grab(trace, wanted):
        keep.update(trace=trace, wanted=wanted)
        return measure(trace, wanted)
    pa.WALK_START_S, pa.WALK_SHIFT_S, pa.measure = sar.WALK_START_S + sar.SHIFT_S * moment, 0.0, grab
    proto.simulate = lambda *a, **kw: simulate(*a, on_row=on_row, **kw)
    try:
        row = pa.run_one(move, speed, kg, moment, walking=bool(walking))
    finally:
        proto.simulate, pa.measure = simulate, measure
    tr, w = keep["trace"], keep["wanted"]
    r = np.array([x for x in rows if x[0] < len(tr["t"])])
    k = r[:, 0].astype(int)
    m = (tr["t"][k] >= w.at_s) & (tr["t"][k] <= w.stop_s)
    k, ix = k[m], [list(tr["joints"]).index(f"{h}_right") for h in sar.HINGES]
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, t=tr["t"][k], force=r[m, 1:4], moment=r[m, 4:7], q=tr["q"][k][:, ix], tau=tr["tau"][k][:, ix], outcome=row["outcome"])
    return row["outcome"]


def case_rows(name: str, load, element) -> list:
    """The case's runs in the order of its arm_runs file: force (thorax frame) as a 20 ms mean on that file's samples."""
    c, doc, out = sar.CASES[name], json.loads((ROOT / sar.OUT_DIR / f"{name}.json").read_text(encoding="utf-8")), []
    order = [(mv, c["speed_deg_s"], c["kg"], w, k) for w in (0, 1) for k in range(c["moments"] if w else 1) for mv in sar.MOVES]
    for job, trial in zip(order, doc["trials"]):
        z = load(job)
        n = max(1, round(sar.HELD_S / float(z["t"][1] - z["t"][0])))
        H = element.hinge_matrix(z["q"].T)
        whole = np.linalg.solve(np.swapaxes(H, 1, 2), z["tau"][..., None])[..., 0]
        off = float(np.abs(whole - z["moment"]).max())
        moved = float(np.abs(sar.resample(z["t"], sar.held_mean(z["tau"], n)) - np.array(trial["tau"])).max())
        if off > MOMENT_TOL:
            raise SystemExit(f"{name}, {trial['label']}: MuJoCo's moment and the hinge torques' differ by {off:.3f} N m")
        if moved > TORQUE_TOL:
            raise SystemExit(f"{name}, {trial['label']}: the hinge torques are {moved:.3f} N m off the committed ones: rerun analysis/shoulder_arm_runs.py")
        out.append({"label": trial["label"], "outcome": str(z["outcome"]), "force_N": np.round(sar.resample(z["t"], sar.held_mean(z["force"], n)), 3).tolist(),
                    "raw_peak_N": round(float(np.linalg.norm(z["force"], axis=1).max()), 3), "raw_peak_moment_Nm": round(float(np.linalg.norm(z["moment"], axis=1).max()), 3),
                    "moment_check_Nm": round(off, 4), "torque_check_Nm": round(moved, 4)})
    return out


def inputs() -> dict:
    sha = lambda p: hashlib.sha256((ROOT / p).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]  # noqa: E731
    return {p: sha(p) for p in ("analysis/shoulder_joint_force.py", *(f"{sar.OUT_DIR}/{c}.json" for c in CASES))}


def digest(d: dict) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:12]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The force across the shoulder in the simulated arm movements.")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    from shoulder_motor_class import gimbal_element
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        todo = {pool.submit(run, j): j for j in jobs()}
        for f in as_completed(todo):
            print(f"  {sar.key(*todo[f])} {f.result()}", flush=True)
    el, read = gimbal_element(), inputs()
    doc = {"schema": "shoulder-joint-force/1", "generated_by": "analysis/shoulder_joint_force.py", "inputs": digest(read), "read": read,
           "frame": "thorax model frame (x anterior, y left, z up), right arm; the force the thorax puts on the arm at the shoulder centre, mean over 20 ms",
           "sim_inputs": sar.sim_inputs(), "cases": {c: case_rows(c, lambda j: np.load(CACHE / f"{sar.key(*j)}.npz"), el) for c in CASES}}
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(sar.render(doc))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
