"""A sketch, not a build: hand-turned rockers under version 2's L5, so the six cables can stay tight while the joint moves (memo 145b, finding 1 and 2).

    python cad/spine_bench_opus/sketch_drive.py OUT_DIR      # writes sketch_<pose>.json plans for occ.py-style building, one a pose

Forward-back: one rocker on a cross shaft, arms 48.8 mm (back pair) and 28.4 mm (front pair). Side: a second rocker, equal arms. Each back and front pair hangs on
a pivoting bar, so side bend tilts the bar instead of setting the two cables against each other.
"""
import json
import math
import sys
from pathlib import Path

import design_v2 as V
from design import Part, add, cyl, cyl_at, dist, frame, prism, unit

X0, YF, YS, AB, AF, AS = -1.0, -97.0, -63.0, 48.8, 28.4, 33.2
BASE = -128.0
KEEP = [p for p in V.PARTS if p["name"].split()[0] not in ("riser", "base", "terminal") and not p["name"].startswith(("M5 riser", "M6", "tie", "load", "disc"))
        and not (p["name"].startswith("rope") and p["name"].endswith("L5"))]
KEEP = [p for p in KEEP if p["group"] != "phase A"]
GOLD, GREEN, GREY = [222, 170, 60], [88, 150, 110], [205, 209, 214]


def sketch(fwd, side):
    V.PARTS.clear()
    f, s = math.radians(fwd), math.radians(side)
    X, Y, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]
    # forward-back rocker: turns with the joint, in the x-y plane
    ex, ey = [math.cos(f), -math.sin(f), 0], [math.sin(f), math.cos(f), 0]
    c = [X0, YF, 0]
    fr = frame(c, ex, Z)
    beam = [(-AB - 7, -7), (-AB - 7, 7), (-14, 13), (14, 13), (AF + 7, 7), (AF + 7, -7), (14, -13), (-14, -13)]
    Part("rocker forward-back", "drive", "6061-T6", False, GREEN, prism(fr, beam, -4, 4, [6, 6, 6, 6, 6, 6, 6, 6]))
    Part("shaft forward-back", "drive", "steel", False, [90, 94, 100], cyl(add(c, Z, -26), add(c, Z, 66), 7.5))
    hd = unit(add(add([0, 0, 0], ex, .55), ey, -.0))
    h0 = add(c, Z, 58)
    Part("handle forward-back", "drive", "6061-T6", False, GREEN, prism(frame(h0, ex, Z), [(-12, -9), (-12, 9), (120, 7), (120, -7)], -4, 4, 6)).add(cyl(add(add(h0, ex, 112), Z, 3), add(add(h0, ex, 112), Z, 34), 7))
    # the pivoting bars: tilt in the y-z plane by the side bend
    tilt = s
    ez, eh = [0, -math.sin(tilt), math.cos(tilt)], [0, math.cos(tilt), math.sin(tilt)]
    for nm, a in (("back", -AB), ("front", AF)):
        pin = add(c, ex, a)
        q = Part(f"pivoting bar {nm}", "drive", "6061-T6", False, GOLD, prism(frame(pin, ez, X), [(-17, -7), (17, -7), (17, 7), (-17, 7)], -9, 9, 3))
        q.cut(prism(frame(pin, ez, X), [(-4.4, -9), (4.4, -9), (4.4, 9), (-4.4, 9)], -7 if a < 0 else -10, 10 if a < 0 else 7, 0))
        Part(f"pin {nm}", "drive", "steel", False, [90, 94, 100], cyl(add(pin, X, -11), add(pin, X, 11), 3))
        for t, k in ((f"{nm}_L", -9), (f"{nm}_R", 9)):
            e = add(pin, ez, k)
            o = V.PATH[t]["o5"]
            d = unit(add(e, o, -1))
            Part(f"cable {t} lower", "drive", "stainless", False, V.ROPE, cyl(add(o, d, -9), add(e, d, 7), 2.0))
            Part(f"nut {t}", "drive", "stainless", False, [90, 94, 100], cyl_at(add(e, d, 7.2), d, 4.2, 0, 7))
    # side rocker, above it: arms along z
    cs = [V.PATH["side_L"]["o5"][0], YS, 0]
    sz, sh = [0, -math.sin(tilt), math.cos(tilt)], [0, math.cos(tilt), math.sin(tilt)]
    Part("rocker side", "drive", "6061-T6", False, [110, 140, 190], prism(frame(cs, sz, X), [(-AS - 8, -6), (-AS - 8, 6), (-12, 11), (12, 11), (AS + 8, 6), (AS + 8, -6), (12, -11), (-12, -11)], -7, 7, 5))
    Part("shaft side", "drive", "steel", False, [90, 94, 100], cyl(add(cs, X, -24), add(cs, X, 62), 6.0))
    hs = add(cs, X, 54)
    Part("handle side", "drive", "6061-T6", False, [110, 140, 190], prism(frame(hs, sz, X), [(-11, -8), (-11, 8), (95, 6), (95, -6)], -4, 4, 6)).add(cyl(add(add(hs, sz, 87), X, 3), add(add(hs, sz, 87), X, 30), 6.5))
    for t, k in (("side_L", -AS), ("side_R", AS)):
        e, o = add(cs, sz, k), V.PATH[t]["o5"]
        d = unit(add(e, o, -1))
        Part(f"cable {t} lower", "drive", "stainless", False, V.ROPE, cyl(add(o, d, -9), add(e, d, 6), 2.0))
        Part(f"nut {t}", "drive", "stainless", False, [90, 94, 100], cyl_at(add(e, d, 6.2), d, 4.2, 0, 7))
    # the riser as a frame: two side cheeks, a front and a back tie, windows for the rockers
    ch = [(-22, V.B1), (18, V.B1), (18, BASE), (-22, BASE)]
    for nm, z0, z1 in (("left", -22, -16), ("right", 16, 22)):
        q = Part(f"cheek {nm}", "drive", "6061-T6", False, GREY, prism(V.SAG, ch, z0, z1, 0))
        q.cut(prism(V.SAG, [(-15, YS - 14), (11, YS - 14), (11, YS + 14), (-15, YS + 14)], z0 - 1, z1 + 1, 5), cyl([X0, YF, z0 - 1], [X0, YF, z1 + 1], 7.7))
    for nm, x0, x1 in (("back", -22, -16), ("front", 12, 18)):
        q = Part(f"tie plate {nm}", "drive", "6061-T6", False, GREY, prism(V.SAG, [(x0, YS - 14), (x1, YS - 14), (x1, YS + 14), (x0, YS + 14)], -15.9, 15.9, 0))
        q.cut(cyl([x0 - 1, YS, 0], [x1 + 1, YS, 0], 6.2))
    Part("base", "drive", "6061-T6", False, V.ALU2, V.plan([(105, -75), (105, 75), (-100, 75), (-100, -75)], BASE - 12, BASE, 12))
    return [p for p in KEEP if not p["name"].startswith("lever arm") and p["name"] != "drop link" and p["name"] != "lever hub" and not p["name"].startswith(("M5 arm", "M5 lever"))] + list(V.PARTS)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for tag, f, s in (("upright", 0, 0), ("forward", 12.7, 0), ("side", 0, 4.3)):
        (out / f"sketch_{tag}.json").write_text(json.dumps({"parts": sketch(f, s), "ranges_deg": V.R, "pose": [f, s]}, default=float))
        print(tag, len(V.PARTS), "sketch parts")
