"""What each bend axis's drive must pull, from record 0049's cases mapped onto the nine-level column. Writes data/loads.json.

Entry point: python package/scripts/loads.py

For every hold (216) and every move row (24) of sim/benchmarks/spine_articulation.json, and for the 1.4 m/s walk's signed p95 and
max (spine_gait_signed.json), the per-level moment profile is built with round 2's moment_at, and drivelib.differential gives the
drive differential F that moves every level against it: frictionless, and with pivot friction at the nominal and bound mu.
The sizing set is record 0049 D1's: single-axis holds and the moves; combined corners are a check.
Twisted cases (lumbosacral twist not zero) are left out of the bend axes: the model twists at the lumbosacral joint, which turns the
thoracolumbar hinge axes, so its "side" moment there is the forward moment seen from a turned frame. The built column twists only at
T8/9, above every bend level, so that mapping does not apply; the twisted cases are the twist axis's (twist_loads.py). Walking is a hold for the
drive (the column is locked in gait): it enters as a held load and a cycle count, not as travel.
"""
from __future__ import annotations

import drivelib as dl
from drivelib import sl

OUT = dl.DATA / "loads.json"


def profile(lv, lsj, tj, payload):
    return [sl.moment_at(l["height"], lsj, tj, payload) for l in lv]


def compute(col=None, pre=None, k=None):
    """The whole load table for one column. Defaults: round 3's levers, preloads and lever ratio (this package's own result). Another
    layout passes its own rows (same keys as drivelib.column's), preloads and a constants dict with its rho."""
    k = dl.C() if k is None else k
    col0, lv, lead = dl.column()
    col = col0 if col is None else col
    pre = dl.val(k["preload_n"]) if pre is None else pre
    mus = dl.val(k["mu_pivot"])
    f = dl.val(k["load_factor"])
    art = dl.load(dl.INP / "sim" / "spine_articulation.json")
    gait = dl.load(dl.INP / "sim" / "spine_gait_signed.json")["table"]["1.4"]
    cases = []
    for c in art["static"]["cases"]:
        t = c["torque_nm"]
        single = sum(1 for v in (c["theta_deg"], c["lat_deg"], c["ax_deg"]) if v != 0) <= 1
        cases.append({"name": f"hold {c['arms']} lean {c['theta_deg']:g} side {c['lat_deg']:g} twist {c['ax_deg']:g}", "kind": "hold", "sizing": single and c["ax_deg"] == 0, "twisted": c["ax_deg"] != 0,
                      "fe": [-m for m in profile(lv, t["lsj_fe"], t["tj_fe"], sl.payload_of(c["arms"]))],
                      "lat": [abs(m) for m in profile(lv, t["lsj_lat"], t["tj_lat"], sl.payload_of(c["arms"]))]})
    for m in art["moves"]["rows"]:
        t = m["peak_torque_nm"]
        sg = -1.0 if m["move"].startswith("extension") else 1.0     # the file's peaks are magnitudes; only the extension moves load the front pair
        cases.append({"name": f"move {m['move']} {m['speed']} {m['arms']} from {m['from']}", "kind": "move", "sizing": "twist" not in m["move"], "twisted": "twist" in m["move"],
                      "fe": [sg * x for x in profile(lv, abs(t["lsj_fe"]), abs(t["tj_fe"]), sl.payload_of(m["arms"]))],
                      "lat": [abs(x) for x in profile(lv, abs(t["lsj_lat"]), abs(t["tj_lat"]), sl.payload_of(m["arms"]))],
                      "peak_speed_rad_s": m["peak_speed_rad_s"], "duration_s": m["duration_s"]})
    for mode, g in gait.items():
        for stat in ("p95", "max"):
            for sg, tag in ((1.0, "flexing"), (-1.0, "extending")):        # the stride peak is taken on both sides [design: the signed file's abs peak]
                cases.append({"name": f"walk 1.4 {mode} {stat} {tag}", "kind": "walk", "sizing": stat == "p95", "twisted": False,
                              "fe": [sg * abs(x) for x in profile(lv, g["lsj_fe"]["abs_peak_nm"][stat], g["tj_fe"]["abs_peak_nm"][stat], 0.0)],
                              "lat": [abs(x) for x in profile(lv, g["lsj_lat"]["abs_peak_nm"][stat], g["tj_lat"]["abs_peak_nm"][stat], 0.0)],
                              "stride_hz_median": g["stride_hz"]["median"]})

    def solve(prof, axis, factor):
        p = [max(x, 0.0) * factor for x in prof]
        return {"hold": dl.differential(p, col, axis, pre, k, 0.0, moving=False),
                "move_nominal": dl.differential(p, col, axis, pre, k, mus["nominal"]),
                "move_bound": dl.differential(p, col, axis, pre, k, mus["bound"])}

    rows = []
    for c in cases:
        r = {kk: c[kk] for kk in ("name", "kind", "sizing", "twisted")}
        r["lsj_fe_nm"], r["lsj_lat_nm"] = c["fe"][-1], c["lat"][-1]
        ax = "fe_flexing" if c["fe"][-1] >= 0 else "fe_extending"
        prof = c["fe"] if ax == "fe_flexing" else [-x for x in c["fe"]]
        r["fe_axis"] = ax
        r["fe"] = {"x1": solve(prof, ax, 1.0), "x1_5": solve(prof, ax, f)}
        r["side"] = {"x1": solve(c["lat"], "side", 1.0), "x1_5": solve(c["lat"], "side", f)}
        for kk in ("peak_speed_rad_s", "duration_s", "stride_hz_median"):
            if kk in c:
                r[kk] = c[kk]
        rows.append(r)

    def worst(axis, pred, fac, key):
        best = None
        for r in rows:
            d = r["side"] if axis == "side" else (r["fe"] if r["fe_axis"] == axis else None)
            if d is None or not pred(r):
                continue
            if best is None or d[fac][key]["F_n"] > best[1][fac][key]["F_n"]:
                best = (r, d)
        r, d = best
        return {"case": r["name"], "lsj_nm": r["lsj_lat_nm"] if axis == "side" else r["lsj_fe_nm"], "x1": d["x1"], "x1_5": d["x1_5"]}

    summary = {}
    for axis in ("fe_flexing", "fe_extending", "side"):
        summary[axis] = {
            "sizing": worst(axis, lambda r: r["sizing"] and r["kind"] != "walk", "x1", "move_nominal"),
            "sizing_holds_only": worst(axis, lambda r: r["sizing"] and r["kind"] == "hold", "x1", "hold"),
            "corner_check": worst(axis, lambda r: r["kind"] == "hold" and not r["sizing"] and not r["twisted"], "x1", "move_nominal"),
            "walk_p95": worst(axis, lambda r: r["kind"] == "walk" and r["sizing"], "x1", "hold"),
            "walk_max": worst(axis, lambda r: r["kind"] == "walk", "x1", "hold")}
    tr = dl.travel(col)
    out = {"schema": "dg-008/loads/1", "generated_by": "package/scripts/loads.py", "travel_mm": tr, "summary": summary,
           "levers": [{kk: c[kk] for kk in ("level", "l_back", "l_front", "l_side", "r_p")} for c in col],
           "n_twisted_left_out": sum(1 for r in rows if r["twisted"]), "n_cases": {"hold": 216, "move": len(art["moves"]["rows"]), "walk": 12}, "rows": rows,
           "note": "F_n is the drive differential (N): fe T_back_pair - 0.57 T_front_pair (flexing load) or its mirror; side T_loaded - T_other. "
                   "x1 unfactored, x1_5 with the load profile x 1.5 and friction re-solved at the factored squeeze."}
    return out


def run():
    out = compute()
    summary, tr = out["summary"], out["travel_mm"]
    dl.dump(OUT, out)
    for axis, s in summary.items():
        z = s["sizing"]
        print(f"{axis:13s} sizing: {z['case']:55s} lsj {z['lsj_nm']:7.1f} N m | F x1 hold {z['x1']['hold']['F_n']:6.0f} nom {z['x1']['move_nominal']['F_n']:6.0f} bound {z['x1']['move_bound']['F_n']:6.0f}"
              f" | x1.5 nom {z['x1_5']['move_nominal']['F_n']:6.0f} bound {z['x1_5']['move_bound']['F_n']:6.0f} N at {z['x1_5']['move_nominal']['level']}"
              f" | loaded group {z['x1_5']['move_nominal']['T_loaded_group_n']:.0f} N, pivot {z['x1_5']['move_nominal']['N_pivot_n']:.0f} N")
        print(f"{'':13s} walk p95 hold {s['walk_p95']['x1']['hold']['F_n']:6.0f} N ({s['walk_p95']['case']}), max {s['walk_max']['x1']['hold']['F_n']:6.0f}; corner nom {s['corner_check']['x1']['move_nominal']['F_n']:6.0f}; holds only {s['sizing_holds_only']['x1']['hold']['F_n']:.0f} ({s['sizing_holds_only']['case']})")
    print("travel", {kk: round(v, 2) for kk, v in tr.items()})


if __name__ == "__main__":
    run()
