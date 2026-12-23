"""
The evidence for the prototype's numerical settings (controller prototype brief 1, section 4.4): `fy proto numerics`.

For each candidate setting (timestep, integrator, friction cone, impratio; the solver stays MuJoCo's Newton with the
model's iterations and tolerance) it measures, on the derived model of gate M0:

  stand      pd_hold (harness.yaml's params) standing 10 s: survived, the largest sole-centre travel and heading change of
             either foot over the run (creep), the solver warnings, the most solver iterations a step took and how many
             steps hit the cap, and the harness's wall-clock seconds per simulated second.
  twist      the statue (every hinge locked: one rigid body on two feet) under a vertical moment TWIST_NM for HOLD_S after
             SETTLE_S: the foot's heading change.
  push       the statue under a horizontal force PUSH_BW x body weight at PUSH_H_M above the floor through the CoM's vertical,
             for HOLD_S after SETTLE_S: the sole centre's travel. Friction is 1.0, so this is well inside it.
  shove      pd_hold, a SHOVE_DV forward shove at the pelvis at SHOVE_AT_S for 0.1 s, 3 s: the largest horizontal distance
             between the CoM path and the same run at half the timestep. pd_hold scales its gains with the timestep
             (kp <= I (cap / dt)^2), so the half-step run gets stability_cap / 2 and therefore the same gains.

Nothing here is a gate; the choice is Joe's (memo 129). Writes .fy-cache/proto/numerics.json.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import proto

TIMESTEPS = (0.002, 0.001, 0.0005, 0.00025)
INTEGRATORS = ("euler", "implicitfast")
CONES = ("pyramidal", "elliptic")
IMPRATIOS = (1.0, 10.0)        # 1 is MuJoCo's default; 10 the value MuJoCo's documentation suggests to stop slip with elliptic cones
STAND_S = 10.0
SETTLE_S, HOLD_S = 0.5, 2.0
TWIST_NM = 20.0                # about a third of the two-foot stance's friction couple (mu W x 0.088 m half stance width = 56 N m, plus each sole's own)
PUSH_BW, PUSH_H_M = 0.3, 0.10  # 0.3 of the friction limit (mu = 1); the CoP moves F h / W = 30 mm, well inside the 128 mm to the toe edge
SHOVE_AT_S, SHOVE_DV, SHOVE_RUN_S = 1.0, 0.15, 3.0   # M1's largest fore-aft shove
EXTRA_KEYS = ("noslip_iterations", "iterations", "tolerance")
FALLBACK_KP = (500.0, 150.0)   # N m/rad: pd_hold's kp cap when harness.yaml's 2000 cannot stand at a step (creep and shove need a standing run)


def grid():
    return [{"timestep_s": dt, "integrator": i, "cone": c, "impratio": r} for dt in TIMESTEPS for i in INTEGRATORS for c in CONES for r in IMPRATIOS]


# the solver settings beside the grid, around the provisional choice: noslip on, and a looser solver
VARIANTS = [{"timestep_s": dt, "integrator": "implicitfast", "cone": "elliptic", "impratio": 10.0, **extra}
            for dt in (0.0005, 0.00025) for extra in ({"noslip_iterations": 10}, {"iterations": 20, "tolerance": 1e-6})]


def _options(cand):
    return {**proto.load_options(), **cand}


def _creep(trace):
    mm = deg = 0.0
    for s in proto.SIDES:
        f = trace["feet"][s]
        mm = max(mm, float(np.max(np.linalg.norm(f["centre_xy"] - f["centre_xy"][0], axis=1))) * 1000.0)
        deg = max(deg, float(np.max(np.abs(np.degrees(f["yaw"] - f["yaw"][0])))))
    return mm, deg


def _iter_probe(model, stats):
    cap = int(model.opt.iterations)

    def on_row(k, m, d, rec):
        n = int(np.max(d.solver_niter))
        stats["max_iter"] = max(stats["max_iter"], n)
        stats["at_cap"] += int(n >= cap)
    return on_row


def _stand(cand, gates, scn, params):
    su = proto.setup(scn, 0, gates=gates, options=_options(cand))
    drv = proto.make_driver(proto.simrun.load_controller(scn["controller"]), su, params)
    stats = {"max_iter": 0, "at_cap": 0}
    sim = proto.simulate(su, drv, duration_s=STAND_S, fall=gates["common"]["fall"], on_row=_iter_probe(su.derived.model, stats))
    mm, deg = _creep(sim.trace)
    t = sim.steps * cand["timestep_s"]
    return {"survived": sim.outcome == "completed", "simulated_s": round(t, 4), "creep_mm": mm, "creep_deg": deg, "warnings": sim.warnings,
            "solver_iter_max": stats["max_iter"], "steps_at_iter_cap": stats["at_cap"], "wall_s_per_sim_s": sim.wall_s / max(t, 1e-9)}


def _statue(cand, gates, scn, kind):
    su = proto.setup(scn, 0, gates=gates, options=_options(cand), lock_all=True)
    model = su.derived.model
    dt = float(model.opt.timestep)
    k0, k1 = int(round(SETTLE_S / dt)), int(round((SETTLE_S + HOLD_S) / dt))
    pelvis = proto.simrun._body_id(model, "pelvis")
    weight = float(model.body_mass.sum() * abs(model.opt.gravity[2]))

    def disturb(k, m, d):
        if k0 <= k < k1:
            if kind == "twist":
                d.xfrc_applied[pelvis, 5] += TWIST_NM
            else:
                f = np.array([PUSH_BW * weight, 0.0, 0.0])
                p = np.array([d.subtree_com[0][0], d.subtree_com[0][1], PUSH_H_M])
                d.xfrc_applied[pelvis, :3] += f
                d.xfrc_applied[pelvis, 3:] += np.cross(p - d.xipos[pelvis], f)

    sim = proto.simulate(su, None, duration_s=SETTLE_S + HOLD_S, disturb=disturb)
    f = sim.trace["feet"]["right"]
    if kind == "twist":
        return float(abs(np.degrees(f["yaw"][-1] - f["yaw"][k0])))
    return float(np.linalg.norm(f["centre_xy"][-1] - f["centre_xy"][k0])) * 1000.0


def _shove_path(cand, gates, scn, params, half):
    opts = _options(cand)
    params = dict(params)
    if half:
        opts["timestep_s"] = cand["timestep_s"] / 2.0
        params["stability_cap"] = float(params.get("stability_cap", 0.25)) / 2.0    # the same gains at half the step
    su = proto.setup(scn, 0, gates=gates, options=opts)
    drv = proto.make_driver(proto.simrun.load_controller(scn["controller"]), su, params)
    shove = proto.Shove(SHOVE_AT_S, 0.1, 0.0, SHOVE_DV)
    sim = proto.simulate(su, drv, duration_s=SHOVE_RUN_S, shove=shove, fall=gates["common"]["fall"])
    return sim.trace, sim.outcome


def measure(cand: dict) -> dict:
    gates, scn = proto.load_gates(), proto.load_scenario("harness")
    t0 = time.perf_counter()
    out = {**cand, "twist_deg": _statue(cand, gates, scn, "twist"), "push_mm": _statue(cand, gates, scn, "push")}
    for kp in (None, *FALLBACK_KP):   # harness.yaml's gains first; if pd_hold cannot stand with them at this step, softer ones
        params = dict(scn["params"]) if kp is None else {**scn["params"], "kp_nm_per_rad": kp}
        out["stand"] = _stand(cand, gates, scn, params)
        out["stand_kp"] = params["kp_nm_per_rad"]
        if out["stand"]["survived"]:
            break
    a, oa = _shove_path(cand, gates, scn, params, False)
    b, ob = _shove_path(cand, gates, scn, params, True)
    n = min(len(a["t"]), len(b["t"][::2]))
    diff = np.linalg.norm(a["com_xy"][:n] - b["com_xy"][::2][:n], axis=1) * 1000.0 if n else np.array([math.nan])
    out["shove"] = {"outcome": oa, "outcome_half": ob, "com_diff_mm": float(np.max(diff)), "compared_s": round(n * cand["timestep_s"], 4)}
    out["wall_s"] = time.perf_counter() - t0
    return out


def table(rows) -> str:
    head = f"{'dt ms':>6} {'integrator':>12} {'cone':>9} {'imp':>4} | {'stand':>6} {'kp':>5} {'creep mm':>8} {'creep deg':>9} {'iter max':>8} {'at cap':>6} | {'twist deg':>9} {'push mm':>7} | {'shove d mm':>10} | {'wall/s':>6} other, warnings"
    lines = [head, "-" * len(head)]
    for r in rows:
        s = r["stand"]
        ok = "10 s" if s["survived"] else f"{s['simulated_s']:.2f}s"
        sh = r["shove"]
        shove = f"{sh['com_diff_mm']:10.3f}" if sh["outcome"] == sh["outcome_half"] == "completed" else f"{sh['outcome'][:4]}/{sh['outcome_half'][:4]}".rjust(10)
        lines.append(f"{r['timestep_s'] * 1000:6.2f} {r['integrator']:>12} {r['cone']:>9} {r['impratio']:4.0f} | {ok:>6} {r['stand_kp']:5.0f} {s['creep_mm']:8.3f} {s['creep_deg']:9.4f} "
                     f"{s['solver_iter_max']:8d} {s['steps_at_iter_cap']:6d} | {r['twist_deg']:9.4f} {r['push_mm']:7.3f} | {shove} | {s['wall_s_per_sim_s']:6.2f} "
                     f"{' '.join(f'{k}={v}' for k, v in r.items() if k in EXTRA_KEYS) or '-'}, {','.join(f'{k[8:]}={v}' for k, v in s['warnings'].items()) or '-'}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto numerics", description="Measure the candidate numerical settings (evidence for options.yaml).")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", default=str(proto.CACHE_DIR / "numerics.json"))
    ap.add_argument("--only", help="a comma list of timesteps in ms, e.g. 0.5,0.25")
    ap.add_argument("--variants", action="store_true", help="only the solver variants (noslip, a looser solver) beside the provisional choice")
    args = ap.parse_args(argv)
    cands = VARIANTS if args.variants else grid() + VARIANTS
    if args.only:
        keep = {float(x) / 1000.0 for x in args.only.split(",")}
        cands = [c for c in cands if any(abs(c["timestep_s"] - k) < 1e-12 for k in keep)]
    with ProcessPoolExecutor(max_workers=max(1, args.jobs)) as ex:
        rows = list(ex.map(measure, cands))
    print(table(rows))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"schema": "proto-numerics/1", "settings": {"stand_s": STAND_S, "twist_nm": TWIST_NM, "push_bw": PUSH_BW, "push_h_m": PUSH_H_M,
                                                                          "shove_dv_mps": SHOVE_DV, "shove_run_s": SHOVE_RUN_S}, "rows": rows},
                              indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"numerics: {len(rows)} candidates -> {out}")
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
