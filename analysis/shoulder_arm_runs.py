"""analysis/shoulder_arm_runs.py (memo 161): the right shoulder's loads in the controller's simulated arm movements, as demand cases of the shoulder's
actuator map.

The runs are `fy proto arms`'s five movements (sim/scripts/protoarms.py, memo 129p; called, not copied) at the design speeds, standing and walking at
0.5 m/s: 180 deg/s with 1 kg, and 221.8 deg/s empty (protoarms names it 222). 331.8 deg/s empty (332), the row Joe gave up on 2026-12-26, is run too,
for the comparison only. Walking, a movement starts at MOMENTS different moments of the stride, SHIFT_S apart (protoarms' own seeds are 0.5 s apart).

What is kept, per run: angle, speed and torque of the model's three shoulder hinges from the movement's start to protoarms' REST_S after its end, on
SAMPLES points uniform in time, each the mean over HELD_S. The mean takes out jolts shorter than protometrics' held time (a motor is not sized by a
jolt of one control step, memo 129l section 5); `peaks` gives the raw, the 20 ms held and the kept peak beside each other, so what the mean and the
sampling remove can be read. The transform to the axes the motors drive is the drive map's own gimbal element (adr-0035; adr-0025 D2), not this script.

    python analysis/shoulder_arm_runs.py [--jobs 4]        about 40 minutes on 4 cores; finished runs are kept in .fy-cache/shoulder-arm-runs/

Writes data/shoulder/arm_runs/<case>.json (trials/1 with banner keys, generated, tracked, no timestamps). The runs depend on the controller; `sim_inputs`
holds the hashes of what they read. As with sim/benchmarks/proto_arms*.json a later controller does not make them wrong, only older: rerun to refresh.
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
sys.path[:0] = [str(ROOT / "sim" / "scripts")]

OUT_DIR = "data/shoulder/arm_runs"
CACHE = ROOT / ".fy-cache" / "shoulder-arm-runs"
HINGES = ("shoulder_fe", "shoulder_aa", "shoulder_ier")
CASES = {"loaded": {"speed_deg_s": 180.0, "kg": 1.0, "moments": 6},                   # adr-0025 D4(e): the loaded basis row
         "unloaded": {"speed_deg_s": 222.0, "kg": 0.0, "moments": 6},                 # the unloaded one since 2026-12-26
         "unloaded_332": {"speed_deg_s": 332.0, "kg": 0.0, "moments": 3}}             # the row given up: a comparison, in no drive file
MOVES = ("reach", "side", "face", "overhead", "wave")
WALK_START_S, SHIFT_S = 8.0, 0.25
SAMPLES = 401
HELD_S = 0.02                                                                          # protometrics.HELD_S


def key(move, speed, kg, walking, moment) -> str:
    return f"{move}_{speed:g}_{kg:g}_{int(walking)}_{moment}"


def run(job) -> str:
    """One movement, simulated unless its trace is kept; the seed is the moment's number."""
    move, speed, kg, walking, moment = job
    out = CACHE / f"{key(*job)}.npz"
    if out.is_file():
        return "kept"
    import protoarms as pa
    keep, real = {}, pa.measure

    def grab(trace, wanted):
        keep.update(trace=trace, wanted=wanted)
        return real(trace, wanted)
    pa.WALK_START_S, pa.WALK_SHIFT_S, pa.measure = WALK_START_S + SHIFT_S * moment, 0.0, grab
    try:
        row = pa.run_one(move, speed, kg, moment, walking=bool(walking))
    finally:
        pa.measure = real
    tr, w = keep["trace"], keep["wanted"]
    m = (tr["t"] >= w.at_s) & (tr["t"] <= w.stop_s)
    names = list(tr["joints"])
    ix = [names.index(f"{h}_right") for h in (*HINGES, "elbow")]
    CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out, t=tr["t"][m], q=tr["q"][m][:, ix], qd=tr["qd"][m][:, ix], tau=tr["tau"][m][:, ix], end_s=w.end_s,
                        outcome=row["outcome"], broken=json.dumps(row["broken_rules"]))
    return row["outcome"]


def jobs() -> list:
    return [(m, c["speed_deg_s"], c["kg"], w, k) for c in CASES.values() for w in (0, 1) for k in range(c["moments"] if w else 1) for m in MOVES]


def held_mean(x, n: int):
    """The centred mean over n samples along axis 0; at the ends over the samples there are."""
    x = np.asarray(x, float)
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, axis=0)])
    i = np.arange(len(x))
    a, b = np.maximum(i - n // 2, 0), np.minimum(i + n // 2 + 1, len(x))
    return (c[b] - c[a]) / (b - a)[:, None]


def resample(t, x, n: int = SAMPLES):
    grid = np.linspace(t[0], t[-1], n)
    return np.array([np.interp(grid, t, x[:, j]) for j in range(x.shape[1])])


def held(tau, dt) -> list:
    import protometrics as pm
    return [float(v) for v in pm._held_torque(tau, round(HELD_S / dt))]


def case_doc(name: str, load) -> dict:
    """The case's trials/1 document; `load(job)` gives a run's trace."""
    c = CASES[name]
    kin, trials, peaks = [], [], []
    for walking in (0, 1):
        for moment in range(c["moments"] if walking else 1):
            for move in MOVES:
                job = (move, c["speed_deg_s"], c["kg"], walking, moment)
                z = load(job)
                t, dt = np.asarray(z["t"], float), float(z["t"][1] - z["t"][0])
                n = max(1, round(HELD_S / dt))
                q, qd, tau = (held_mean(z[k][:, :3], n) for k in ("q", "qd", "tau"))
                k = len(kin)
                kin.append({"id": k, "T_s": round(float(t[-1] - t[0]), 9), "theta": np.round(resample(t, q), 7).tolist(), "omega": np.round(resample(t, qd), 6).tolist()})
                kept = resample(t, tau)
                label = f"{move}, {'walking, moment ' + str(moment) if walking else 'standing'}"
                trials.append({"kin": k, "label": label, "tau": np.round(kept, 5).tolist()})
                e = np.asarray(z["tau"], float)[:, 3:4]
                peaks.append({"label": label, "outcome": str(z["outcome"]), "broken_rules": json.loads(str(z["broken"])),
                              "hinge_torque_Nm": {"raw": [round(float(v), 3) for v in np.abs(z["tau"][:, :3]).max(0)], "held_20ms": [round(v, 3) for v in held(z["tau"][:, :3], dt)],
                                                  "kept": [round(float(v), 3) for v in np.abs(kept).max(1)]},
                              "elbow_torque_held_20ms_Nm": round(held(e, dt)[0], 3)})
    return {"schema": "trials/1", "generated_by": "analysis/shoulder_arm_runs.py", "case": name, "speed_deg_s": c["speed_deg_s"], "payload_kg": c["kg"],
            "hinges": [f"{h}_right" for h in HINGES], "s": np.round(np.linspace(0.0, 1.0, SAMPLES), 9).tolist(), "peaks": peaks, "kinematics": kin, "trials": trials}


def sim_inputs() -> dict:
    import protoarms as pa
    return {"standing": pa.inputs(False), "walking": pa.inputs(True), "script": hashlib.sha256((ROOT / "analysis/shoulder_arm_runs.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]}


def render(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The simulated arm movements as demand cases of the shoulder's actuator map.")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    work = jobs()
    with ProcessPoolExecutor(max_workers=a.jobs) as pool:
        todo = {pool.submit(run, j): j for j in work}
        for f in as_completed(todo):
            print(f"  {key(*todo[f])} {f.result()}", flush=True)
    inputs = sim_inputs()
    (ROOT / OUT_DIR).mkdir(parents=True, exist_ok=True)
    for name in CASES:
        doc = case_doc(name, lambda j: np.load(CACHE / f"{key(*j)}.npz"))
        doc["sim_inputs"] = inputs
        doc["inputs"] = "sha256:" + hashlib.sha256(json.dumps(inputs, sort_keys=True).encode()).hexdigest()[:12]
        with open(ROOT / OUT_DIR / f"{name}.json", "w", encoding="utf-8", newline="\n") as fh:
            fh.write(render(doc))
        print(f"wrote {OUT_DIR}/{name}.json: {len(doc['trials'])} runs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
