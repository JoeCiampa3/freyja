"""Screen the whole actuator catalog against the three spine shafts: 1 to 3 units on a shaft, direct or through one further stage.
Uses margins.py's own functions. Writes data/derived/trunk_spine_screen.json and prints the passing combinations.
Run: python experiments/dg-012-component-list/package/scripts/trunk_spine_screen.py

Efficiencies: 1.0 direct; 0.95 for a cable stage (memo 137 C20: open pair, 4 idlers, worst case); 0.70 for a strain wave gear [estimate: the
maker prints efficiency as graphs only]. A frameless kit is scored as adr-0046 says (T_rep = T_mom) and must have a rated reducer; the
reducer's own check is `reducer()`: the maker's repeated-peak, average and momentary torques, no credit beyond them.
Each unit is given its best ratio on a 0.05 grid (1 to 12 geared, 10 to 160 frameless).
"""
import json, sys
from pathlib import Path
import numpy as np
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
import margins as m

PKG = m.PKG
AXES = ("jnt.spine.fe", "jnt.spine.lat", "jnt.spine.twist")
# Harmonic Drive CSG-2UH, maker PDF through a summarising fetch: ratio -> (rated TN, average TA, repeated peak TR, momentary TM), N m
CSG = {20: {50: (33, 44, 73, 127), 80: (44, 61, 96, 165), 100: (52, 64, 107, 191)},
       25: {50: (51, 72, 127, 242), 80: (82, 113, 178, 332), 100: (87, 140, 204, 369), 160: (87, 140, 229, 408)},
       32: {50: (99, 140, 281, 497), 80: (153, 217, 395, 738), 100: (178, 281, 433, 841)}}


def score(cat, count, ratio, eta, basis):
    r = m.rows_for(dict(motor=dict(catalog=cat, count=count), drivetrain=dict(ratio=ratio, efficiency=eta)), basis)
    u = {k: r[k]["u"] for k in ("envelope", "recurring_peak", "tail", "thermal")}
    return max(v if v is not None and v == v else 9999.0 for v in u.values()), u


def reducer(size, ratio, rated_nm, hold_nm, tail_nm):
    tn, ta, tr, tm = CSG[size][ratio]
    return {"repeated_peak": round(rated_nm / tr, 3), "hold_vs_average": round(1.25 * hold_nm / ta, 3), "momentary": round(tail_nm / tm, 3), "hold_vs_rated": round(1.25 * hold_nm / tn, 3)}


def main():
    basis = yaml.safe_load((PKG / "data/load_basis/trunk.yaml").read_text())
    loads = json.loads((PKG / "data/derived/trunk_spine_loads.json").read_text())
    cats = [p for p in sorted((m.REPO / "catalog/actuators").glob("*.md")) if not p.name.startswith("_")]
    out = {}
    for ax in AXES:
        rows = []
        for p in cats:
            cat = p.relative_to(m.REPO).as_posix()
            e = m.entry(cat)
            if e["w0"] is None or e["w_rated"] is None or e["voltage"] != 48: continue
            for n in (1, 2, 3):
                if e["frameless"]:
                    grid, eta = np.arange(10, 160.5, 1.0), 0.70
                else:
                    grid, eta = np.arange(1.05, 12.01, 0.05), 0.95
                    w, u = score(cat, n, 1.0, 1.0, basis[ax])
                    rows.append(dict(id=e["id"], units=n, how="direct", ratio=1.0, eta=1.0, worst=round(w, 3), u=u, motor_kg=round(n * e["mass_g"] / 1e3, 3)))
                best, lo, hi = None, None, None
                for R in grid:
                    w, u = score(cat, n, float(R), eta, basis[ax])
                    if w <= 1.0: lo = lo or round(float(R), 2); hi = round(float(R), 2)
                    if best is None or w < best[0]: best = (w, float(R), u)
                rows.append(dict(id=e["id"], units=n, how="reducer" if e["frameless"] else "stage", ratio=round(best[1], 2), eta=eta, worst=round(best[0], 3), u=best[2],
                                 passing_ratio=[lo, hi] if lo else None, motor_kg=round(n * e["mass_g"] / 1e3, 3)))
        rows.sort(key=lambda r: (r["worst"] > 1, r["motor_kg"], r["worst"]))
        k = {"jnt.spine.fe": "fe", "jnt.spine.lat": "lat", "jnt.spine.twist": "twist"}[ax]
        L = loads[k]; hold = L.get("hold", L["demand"]); tail = L.get("bound_x1", L["demand"])
        red = {f"CSG-{s}-{r}": reducer(s, r, L["rated"], hold, tail) for s in CSG for r in CSG[s]}
        out[ax] = dict(candidates=len({r["id"] for r in rows}), combinations=len(rows), passing=sum(r["worst"] <= 1 for r in rows), rows=rows, reducer=red)
        print("\n", ax, "candidates", out[ax]["candidates"], "passing", out[ax]["passing"])
        for r in [x for x in rows if x["worst"] <= 1][:16]: print("  ok ", r["id"], r["units"], r["how"], r["ratio"], r["worst"], r.get("passing_ratio"), r["motor_kg"])
        for r in sorted([x for x in rows if x["how"] == "direct"], key=lambda r: r["worst"])[:6]: print("  dir", r["id"], r["units"], r["worst"], {a: b for a, b in r["u"].items()})
        for a, b in red.items(): print("  red", a, b, "PASS" if max(b["repeated_peak"], b["hold_vs_average"], b["momentary"]) <= 1 else "")
    (PKG / "data/derived/trunk_spine_screen.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
