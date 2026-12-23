"""Version 3's cables: what each pair asks of a balancing arm, how sharply each cable kinks at its mouths, and which way two side cables change that.

    python cad/spine_bench_opus/pair_travel.py

Reads plan_v3.json for the L4/5 mouths. The column figures add the level ranges in round 3's rom.json and hold for any level spacing, because a pair's difference
is its half spacing times the summed bend.
"""
import json
import math

import design as V1
import numpy as np

P = json.loads((V1.HERE / "plan_v3.json").read_text())
R = P["ranges_deg"]
ROM = json.loads((V1.HERE.parents[1] / "experiments/dg-007-spine-column-r3/package/data/rom.json").read_text())["v1_target"]
total = {k: sum(v["value"] for v in ROM[k].values()) for k in ("flex_deg", "ext_deg", "lb_each_way_deg")}


def rot(fwd, side):
    a, b = -math.radians(fwd), math.radians(side)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])


def travel(t, f, s):
    p = P["paths"][t]
    return float(np.linalg.norm(rot(f, s) @ p["m4"] - p["m5"]) - np.linalg.norm(np.subtract(p["m4"], p["m5"])))


def kink(t):
    p, worst = P["paths"][t], 0
    u4, u5 = (np.subtract(p[b], p[a]) / np.linalg.norm(np.subtract(p[b], p[a])) for a, b in (("m4", "o4"), ("m5", "o5")))
    for f in (-R["back"], 0, R["forward"]):
        for s in (-R["side"], 0, R["side"]):
            q = rot(f, s)
            c = q @ p["m4"] - p["m5"]
            c /= np.linalg.norm(c)
            worst = max(worst, *(math.degrees(math.acos(min(1, x))) for x in (c @ (q @ u4), -c @ u5)))
    return round(worst, 1)


if __name__ == "__main__":
    f, b, s = R["forward"], R["back"], R["side"]
    print("column range, deg", {k: round(v, 1) for k, v in total.items()})
    for name, i, j, poses in (("back", "back_L", "back_R", {"side": (0, s)}), ("front", "front_L", "front_R", {"side": (0, s)}),
                              ("side, right", "side_R1", "side_R2", {"forward": (f, 0), "back": (-b, 0), "side": (0, s)})):
        print(name, {k: round((travel(i, *q) - travel(j, *q)) / 2, 2) for k, q in poses.items()}, "mm either way at L4/5")
    print("back / front travel at full forward", round(travel("back_L", f, 0), 2), round(travel("front_L", f, 0), 2), "ratio", round(-travel("front_L", f, 0) / travel("back_L", f, 0), 3))
    print("largest kink, deg", {t: kink(t) for t in P["paths"]})
    for half in (6.5, 13.0):
        print(f"side arm {half} mm either side: tilt over the column", {k: round(math.degrees(math.asin(min(1, 6.5 * math.radians(total[k]) / half))), 0) for k in ("flex_deg", "ext_deg")})
