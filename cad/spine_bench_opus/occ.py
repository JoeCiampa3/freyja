"""Builds plan.json with OpenCascade (CadQuery) offline: volumes, validity, STEP, STL. The check of the design before Fusion sees it.

    python occ.py OUT_DIR [plan_v2.json]
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent


def rounded(pts, radii):
    """The polygon as segments: ('l', a, b) or ('a', start, mid, end). The same walk as fusion_build.py's."""
    n = len(pts)
    cor = []
    for i, p in enumerate(pts):
        a, b, r = pts[i - 1], pts[(i + 1) % n], radii[i]
        ua, ub = [a[0] - p[0], a[1] - p[1]], [b[0] - p[0], b[1] - p[1]]
        la, lb = math.hypot(*ua), math.hypot(*ub)
        ua, ub = [u / la for u in ua], [u / lb for u in ub]
        ang = math.acos(max(-1, min(1, ua[0] * ub[0] + ua[1] * ub[1])))
        t = r / math.tan(ang / 2) if r > 0 and ang < math.pi - 1e-6 else 0.0
        t = min(t, 0.48 * la, 0.48 * lb)
        if t < 1e-6:
            cor.append((p, p, p))
            continue
        r = t * math.tan(ang / 2)
        bis = [ua[0] + ub[0], ua[1] + ub[1]]
        m = math.hypot(*bis)
        k = r / math.sin(ang / 2) - r
        cor.append(([p[j] + t * ua[j] for j in (0, 1)], [p[j] + k * bis[j] / m for j in (0, 1)], [p[j] + t * ub[j] for j in (0, 1)]))
    out = []
    for i in range(n):
        s, m, e = cor[i]
        if s is not e:
            out.append(("a", s, m, e))
        nx = cor[(i + 1) % n][0]
        if math.dist(e, nx) > 1e-6:
            out.append(("l", e, nx))
    return out


def solid(s):
    k = s["kind"]
    if k == "cyl":
        a, b = cq.Vector(*s["p0"]), cq.Vector(*s["p1"])
        return cq.Solid.makeCylinder(s["r"], (b - a).Length, a, b - a)
    if k == "ball":
        return cq.Solid.makeSphere(s["r"], cq.Vector(*s["c"]), cq.Vector(0, 1, 0), -90, 90, 360)
    if k == "loft":
        ws = [cq.Wire.assembleEdges([cq.Edge.makeSpline([cq.Vector(x, c["y"], z) for x, z in c["pts"]], periodic=True)]) for c in s["sections"]]
        return cq.Solid.makeLoft(ws)
    f = s["frame"]
    pl = cq.Plane(cq.Vector(*f["o"]), cq.Vector(*f["x"]), cq.Vector(*f["n"]))
    w = lambda p: pl.toWorldCoords((p[0], p[1], s["d"][0]))                                      # noqa: E731
    es = [cq.Edge.makeLine(w(g[1]), w(g[2])) if g[0] == "l" else cq.Edge.makeThreePointArc(w(g[1]), w(g[2]), w(g[3])) for g in rounded(s["pts"], s["r"])]
    return cq.Solid.extrudeLinear(cq.Wire.assembleEdges(es), [], cq.Vector(*f["n"]) * (s["d"][1] - s["d"][0]))


def minus(name, body, tools):
    """Cut one tool at a time, and say so when the kernel leaves a tool uncut (it does that silently)."""
    for t in tools:
        want = body.Volume() - body.intersect(t).Volume()
        got = body.cut(t)
        if abs(got.Volume() - want) > 100:
            print("BAD CUT", name, round(got.Volume() - want, 1), t.BoundingBox().center)
        body = got
    return body


def build(part):
    body = None
    ops = part["ops"]
    i = 0
    while i < len(ops):
        op, s = ops[i]
        run = [solid(s)]
        while op in ("join", "cut") and i + 1 < len(ops) and ops[i + 1][0] == op:
            i += 1
            run.append(solid(ops[i][1]))
        body = run[0] if op == "new" else body.fuse(*run) if op == "join" else minus(part["name"], body, run) if op == "cut" else body.intersect(run[0])
        i += 1
    return body


def main(out, plan_file="plan.json"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    plan = json.loads((HERE / plan_file).read_text())
    rows, asm = [], cq.Assembly(name="opus_l45_bench")
    for p in plan["parts"]:
        b = build(p)
        ns = len(b.Solids())
        rows.append({"name": p["name"], "volume_mm3": round(b.Volume(), 2), "solids": ns, "valid": b.isValid(), "faces": len(b.Faces())})
        if ns != 1 or not b.isValid():
            print("CHECK", rows[-1], [round(x.Volume(), 1) for x in b.Solids()])
        asm.add(b, name=p["name"].replace(" ", "_"), color=cq.Color(*[c / 255 for c in p["colour"]]))
        cq.exporters.export(cq.Workplane(obj=b), str(out / (p["name"].replace(" ", "_") + ".stl")), tolerance=0.03, angularTolerance=0.15)
    asm.export(str(out / "opus_l45_bench.step"))
    (out / "volumes.json").write_text(json.dumps(rows, indent=1) + "\n", newline="\n")
    print(len(rows), "parts built")


if __name__ == "__main__":
    main(*sys.argv[1:3])
