"""dg-016, a line apart from the main result (Joe, 2026-12-23): smaller pitch motors, and what each would cost in arm speed or payload.

Arm specs stay frozen in the main result. This script only reports. For every catalog unit smaller in volume than the AKE80-8 it runs the
baseline's own screen (analysis/shoulder_packaging.py) on the pitch axis at each row data/shoulder/demand.json holds:
  payload held and moved at 180 deg/s: 1.0 kg (design), 0.5 kg (nominal), none;
  unloaded speed: 331.8 (today's floor), 221.8, 180 deg/s.
The static hold follows the payload (demand.json#/D4/1/static_Nm). Two cable paths: one open stage (ratio up to 24 mm over the rope's 12.5 mm
bend radius, efficiency 0.95), and two stages with a stepped idler (ratio up to twice that, efficiency 0.95 x 0.95).

Range is not in the table: on a cable loop the pitch range is wrap on a pulley, so a smaller range frees no motor size.

Writes package/data/smaller_pitch.json.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import scorecard as sc  # noqa: E402
from scorecard import ROOT, r3, sp  # noqa: E402

OUT = HERE.parent / "data" / "smaller_pitch.json"
REF = "cubemars-ake80-8-kv30"
PAYLOADS = (("design", 1.0), ("nominal", 0.5), ("none", 0.0))
UNLOADED = (331.8, 221.8, 180.0)
LOADED = 180.0
STEP_RATIO = 2.0         # as layout.py: a stepped idler of 25 over 12.5 mm
PATHS = {"one stage": (1.0, 0.95), "two stages": (STEP_RATIO, 0.95 * 0.95)}


def vol(e):
    return math.pi * (e["od_mm"] / 2) ** 2 * e["length_mm"] / 1e6


def main():
    ctx = sp.Context(ROOT)
    d = json.loads((ROOT / "data/shoulder/demand.json").read_text())
    static = {k: float(v) for k, v in d["D4"]["1"]["static_Nm"].items()}
    ref = sc.entry_of(ctx, REF)
    units = [e for e in ctx.entries if e.get("od_mm") and e.get("length_mm") and vol(e) < vol(ref) and sp.rated(e)]
    rows = {}
    for e in sorted(units, key=vol) + [ref]:
        n_lo, n_hi = sc.cable_stage_ratio_range(e, sc.R_PITCH_MAX)
        cells, passes = {}, []
        for pname, (mult, eta) in PATHS.items():
            for pay, kg in PAYLOADS:
                for wu in UNLOADED:
                    hulls = ctx.hulls(1, {"loaded": (LOADED, pay), "unloaded": (wu, "none")})
                    Ns = sp.ratio_grid(n_lo, n_hi * mult, ctx.step)
                    b = sp.scan(e, hulls, static[pay], Ns, eta, 1.0, ctx.factors, ctx.gearless(e))
                    if b is None:
                        continue
                    key = f"{pname} | payload {kg:g} kg | unloaded {wu:g} deg/s"
                    cells[key] = {"pass": bool(b["pass"]), "worst_u": r3(b["worst_u"]), "worst_row": b["worst_row"], "N": r3(b["N"], 2)}
                    if b["pass"]:
                        passes.append((kg, wu, pname))
        if not cells:
            continue
        best = max(passes, key=lambda x: (x[0], x[1], x[2] == "one stage")) if passes else None
        rows[e["id"]] = {"od_mm": e["od_mm"], "length_mm": e["length_mm"], "mass_g": e.get("mass_g"), "litres": r3(vol(e), 3),
                         "passes_today": bool(any(k == 1.0 and w == 331.8 for k, w, _ in passes)),
                         "most_it_carries": None if best is None else {"payload_kg": best[0], "unloaded_deg_s": best[1], "path": best[2]},
                         "cells": cells}
    out = {"reference": REF, "loaded_speed_deg_s": LOADED, "static_hold_Nm_by_payload": static, "paths": {k: {"ratio_multiple": v[0], "efficiency": v[1]} for k, v in PATHS.items()},
           "note": "frameless units (RI, RO, Parker K) are screened bare: a housing, bearings and an encoder would add to their size, and they have no gear, so a pass here needs the cable ratio alone",
           "units": rows}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    for k, v in rows.items():
        print(f"{k:38s} {v['od_mm']:6.1f} x {v['length_mm']:5.1f}  {v['litres']:.3f} l  today {v['passes_today']!s:5s}  most {v['most_it_carries']}")


if __name__ == "__main__":
    main()
