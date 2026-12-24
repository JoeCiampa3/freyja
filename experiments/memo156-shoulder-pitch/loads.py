"""Memo 156, loads: which catalog motors carry today's arm (1 kg at 180 deg/s, empty at 331.8 deg/s) through open cable stages.

Every drive goes through analysis/shoulder_packaging.py's own screen (adr-0009 D4 factors, the baseline's). Two ways to split the work:
  own axis      n equal motors on pitch, or n on roll: each gives 1/n of the torque at the axis's speed;
  differential  two groups of n motors share BOTH axes. Group A turns with (pitch + k roll), group B with (pitch - k roll), k = roll wheel radius over
                pitch wheel radius. Power balance: tau_A = (tau_p + tau_r / k) / 2, tau_B = (tau_p - tau_r / k) / 2.
Utilisation u <= 1 passes. A whole-path efficiency is assumed, not measured, so four are run.
Writes data/loads.json.
"""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "tools"), str(ROOT / "experiments/dg-016-shoulder-rework/package/scripts")]
import scorecard as sc  # noqa: E402
import shoulder_packaging as sp  # noqa: E402

ETAS = (0.95, 0.90, 0.80, 0.70)
BEND = sc.sp_bend_radius()                                       # 12.5 mm: the least drum radius for the 2.5 mm rope
WHEEL_R = {"pitch": 24.0, "roll": 22.0, "diff": 18.0}            # joint wheels inside the 28.9 mm ball: memo 152's two, and [design] 18
STAGES = {"1stage": 1.0, "2stage": 2.0}                          # a stepped idler of 2:1 doubles the reach (memo 152)
UNITS = ["cubemars-ake60-8-kv80", "cubemars-ake80-8-kv30", "cubemars-ak60-39-v3-kv80", "cubemars-ak80-9-v3-kv100", "cubemars-ak70-9-v3-kv60"]


def main():
    ctx = sp.Context(ROOT)
    cases = {k: ctx.case(*v) for k, v in ctx.rows.items()}
    st = ctx.dem.static

    def demand(kind, n, k):
        """[(hulls by case, static hold)] of one motor, per group."""
        def hull(c, tau, qd):
            return sp.Hull(tau / n, qd, c["s"], c["durations_s"])
        if kind != "diff":
            a = {"pitch": 1, "roll": 2}[kind]
            return [({m: hull(c, c["tau"][:, a - 1], c["qdot"][:, a - 1]) for m, c in cases.items()}, st[a] / n)]
        return [({m: hull(c, (c["tau"][:, 0] + g * c["tau"][:, 1] / k) / 2, c["qdot"][:, 0] + g * k * c["qdot"][:, 1]) for m, c in cases.items()},
                 (st[1] + st[2] / k) / 2 / n) for g in (1.0, -1.0)]          # the two worst holds added: an upper bound, they are different poses

    drives = {f"{kind}_x{n}": demand(kind, n, 1.0) for kind in ("pitch", "roll") for n in (1, 2)}
    drives |= {f"diff_k{k:g}_x{n}": demand("diff", n, k) for k in (1.0, 1.25, 1.5) for n in (1, 2)}
    out = {}
    for eid in UNITS:
        e = sc.entry_of(ctx, eid)
        row = {"od_mm": e["od_mm"], "length_mm": e["length_mm"], "mass_g": e["mass_g"], "drives": {}}
        for name, groups in drives.items():
            for stage, reach in STAGES.items():
                Ns = sp.ratio_grid(BEND / (e["od_mm"] / 2), reach * WHEEL_R[name.split("_")[0]] / BEND, ctx.step)
                res = {}
                for eta in ETAS:
                    best = None
                    for r in sp.rated(e):
                        u = [sp.screen_rows(r, h, hold, Ns, eta, 1.0, ctx.factors, ctx.gearless(e)) for h, hold in groups]
                        w = np.max(np.vstack([v[x] for v in u for x in sp.ROWS if x in v]), axis=0)
                        i = int(np.argmin(w))
                        if best is None or w[i] < best["u"]:
                            best = {"u": round(float(w[i]), 3), "ratio": round(float(Ns[i]), 2), "volts": r["voltage_v"]}
                    res[f"{eta:.2f}"] = best
                row["drives"][f"{name}_{stage}"] = res
        out[eid] = row
    d = {"units": out, "static_Nm": {"pitch": st[1], "roll": st[2]},
         "peak_Nm": {m: {"pitch": float(np.abs(c["tau"][:, 0]).max()), "roll": float(np.abs(c["tau"][:, 1]).max()),
                         "differential_group_k1": float((np.abs(c["tau"][:, 0]) + np.abs(c["tau"][:, 1])).max() / 2)} for m, c in cases.items()}}
    (HERE / "data").mkdir(exist_ok=True)
    (HERE / "data/loads.json").write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d["peak_Nm"]))
    for eid, r in out.items():
        print(eid, r["od_mm"], r["length_mm"], r["mass_g"])
        for n, v in r["drives"].items():
            print("   ", n, [(x["u"], x["ratio"]) for x in v.values()], v["0.95"]["volts"])


if __name__ == "__main__":
    main()
