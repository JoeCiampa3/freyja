"""Check the fatigue lines (G1) against the fatigue points read from the sources. Writes data/results/fatigue.json.

share(N) = 1 - slope * log10(N). r = (share the specimen was cycled at) / share(N at failure or at stop).
A failure with r < 1 is on the unsafe side of the line. A survivor with r >= 1 confirms the line at that N; a survivor
with r < 1 says nothing. Entry point: python score_fatigue.py
"""
from __future__ import annotations

import math
import re

import cfrplib as c

CASES = c.load_cases()
FT = CASES["fatigue"]


def share(n, with_compression, forged=False):
    s = 1.0 - (FT["slope_with_compression"] if (with_compression or forged) else FT["slope_tension_only"]) * math.log10(n)
    return min(s, FT["forged_cap"]) if forged else s


def parse(cond):
    r_ratio = float(re.search(r"R = (-?[\d.]+)", cond).group(1))
    m = re.search(r"cycles (?:about |>)?([\d]+)", cond)
    n = float(m.group(1))
    if "runout" in cond or "not failed" in cond:
        outcome = "survivor"
    elif "outcome not" in cond:
        outcome = "unclear"
    else:
        outcome = "failure"
    return r_ratio, n, outcome


def main():
    entries = c.load_entries()
    rows = []
    for key, e in sorted(entries.items()):
        if key.startswith(FT["points"]["laminate_open_hole"]):
            r_ratio, n, outcome = parse(e["condition"])
            s = c.val(key)
            line = share(n, with_compression=(r_ratio < 0 or r_ratio > 1))
            rows.append({"id": key, "R": r_ratio, "cycles": n, "outcome": outcome, "share": s, "line": line, "r": s / line})
    needed = {}
    for row in rows:
        if row["outcome"] in ("failure", "unclear"):
            cls = "tension only" if 0 <= row["R"] <= 1 else ("reversed" if row["R"] < 0 else "compression only")
            needed[cls] = max(needed.get(cls, 0.0), (1.0 - row["share"]) / math.log10(row["cycles"]))
    fails = [r for r in rows if r["outcome"] in ("failure", "unclear")]
    surv = [r for r in rows if r["outcome"] == "survivor"]
    # survivors on another material: stress amplitude over the residual strength printed beside it (no static value was read)
    other = []
    for key, e in sorted(entries.items()):
        if key.startswith(FT["points"]["survivors_other_material"]):
            r_ratio, n, _ = parse(e["condition"])
            res = float(re.search(r"cycles ([\d.]+) and", e["note"]).group(1))
            s = float(e["value"]) / res
            line = share(n, True)
            other.append({"id": key, "R": r_ratio, "cycles": n, "share_of_residual": s, "line": line, "r": s / line})
    forged_n = c.val(FT["points"]["forged_survivor_cycles"])
    forged_s = c.val(FT["points"]["forged_survivor_share"])
    lives = {k: {"cycles": v, "tension_only": share(v, False), "with_compression": share(v, True), "forged": share(v, False, True),
                 "tension_only_after_factor": share(v, False) / FT["factor"],
                 "with_compression_after_factor": share(v, True) / FT["factor"],
                 "forged_after_factor": share(v, False, True) / FT["factor"]} for k, v in FT["lives"].items()}
    # G2: one share for every life. r = share the specimen failed at / the cap; above 2 is "more than twice too conservative".
    cap = FT["g2_cap"]
    g2_r = [r["share"] / cap for r in fails]
    g2 = {"cap": cap, "failures": {"n": len(g2_r), "min_r": min(g2_r), "max_r": max(g2_r), "above_2": sum(1 for x in g2_r if x > 2.0),
                                   "below_1": sum(1 for x in g2_r if x < 1.0)},
          "g1_over_g2_at_lives": {k: {"tension_only": share(v, False) / cap, "with_compression": share(v, True) / cap}
                                  for k, v in FT["lives"].items()}}
    g1_r = [r["r"] for r in fails]
    out = {"lines": {k: FT[k] for k in ("slope_tension_only", "slope_with_compression", "forged_cap", "factor")},
           "g2": g2, "g1_failures_above_2": sum(1 for x in g1_r if x > 2.0),
           "failure_classes": {cls: sum(1 for r in rows if r["outcome"] == cls) for cls in ("failure", "unclear", "survivor")},
           "points": rows, "slope_needed": needed,
           "failures": {"n": len(fails), "min_r": min(r["r"] for r in fails), "max_r": max(r["r"] for r in fails)},
           "survivors": {"n": len(surv), "confirming": sum(1 for r in surv if r["r"] >= 1.0)},
           "other_material_survivors": other,
           "fibre_function_slope": c.val(FT["points"]["fibre_function_slope"]),
           "forged": {"survivor_share": forged_s, "survivor_cycles": forged_n, "line": share(forged_n, False, True),
                      "r": forged_s / share(forged_n, False, True),
                      "vinyl_ester_share_at_1e6": c.val(FT["points"]["forged_vinyl_ester_share"])},
           "largest_cycles_in_any_point": max([r["cycles"] for r in rows] + [forged_n]),
           "lives": lives}
    c.write_result("fatigue.json", out)
    print("slope needed:", {k: round(v, 3) for k, v in needed.items()})
    print("failures", out["failures"], "survivors", out["survivors"])
    print("G2", g2)
    print("other material survivors r:", [round(o["r"], 2) for o in other])
    print("forged", out["forged"])
    for k, v in lives.items():
        print(k, {a: round(b, 3) for a, b in v.items()})


if __name__ == "__main__":
    main()
