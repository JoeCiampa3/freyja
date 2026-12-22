"""Interference over the range of motion, offline, on the parts occ.py built. L4 turns about the pivot centre as one rigid group.

    python check.py OUT_DIR      # after occ.py OUT_DIR; writes check.json beside this file
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
P = json.loads((HERE / "plan.json").read_text())
R = P["ranges_deg"]
VOL = 0.6            # mm3: overlaps under it are the tessellation of faces that touch by design (STL tolerance 0.03 mm)
FLEX = ("rope", "stud and nut")     # ropes and what hangs on them follow the rope, not L4: left out of the moving check


def man(name):
    m = trimesh.load(OUT / (name.replace(" ", "_") + ".stl"))
    for digits in (5, 4, 3, 2):      # weld the tessellation's seams, no more coarsely than it takes
        w = trimesh.Trimesh(m.vertices, m.faces, process=False)
        w.merge_vertices(digits_vertex=digits)
        w.update_faces(w.nondegenerate_faces(height=0) & w.unique_faces())
        if w.is_watertight:
            try:
                return Manifold(Mesh(np.asarray(w.vertices, np.float32), np.asarray(w.faces, np.uint32)))
            except Exception:
                pass
    raise RuntimeError(f"{name}: not watertight")


def rot(fwd, side, tw):
    a, b, c = (math.radians(x) for x in (-fwd, side, tw))
    z = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    x = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    y = np.array([[math.cos(c), 0, math.sin(c)], [0, 1, 0], [-math.sin(c), 0, math.cos(c)]])
    return y @ z @ x      # the order the facet pads enforce: side bend in L4's frame, then forward bend


def moved(m, r):
    return m.transform(np.hstack([r, np.zeros((3, 1))]))


def joined(a, b):
    """Pairs that overlap on purpose: threads in tapped holes, ropes in their swaged fittings, bushes pressed 0.05 mm a side into the print."""
    s = f"{a}|{b}"
    if ("rope" in a or "rope" in b) and any(k in s for k in ("rope", "terminal", "stud", "stop", "adjuster")) and "vertebra" not in s:
        return True
    if "bush" in s and "vertebra" in s:
        return (M[a] ^ M[b]).volume() < 6.0
    return any(k in s and t in s for k, t in (("M5 tower", "upper plate"), ("M5 riser", "lower plate"), ("M5 lever", "tower"), ("M6 foot", "base")))


def hits(a, b):
    out = []
    for na, ma in a.items():
        ba = np.array(ma.bounding_box())
        for nb, mb in b.items():
            if na >= nb and a is b:
                continue
            bb = np.array(mb.bounding_box())
            if (ba[:3] > bb[3:]).any() or (bb[:3] > ba[3:]).any():
                continue
            if a is b and joined(na, nb):
                continue
            v = (ma ^ mb).volume()
            if v > VOL:
                out.append([na, nb, round(v, 2)])
    return out


M = {}


def main():
    M.update({p["name"]: man(p["name"]) for p in P["parts"]})
    bad = [n for n, m in M.items() if m.is_empty()]
    print("empty", bad)
    res = {"neutral": hits(M, M)}
    print("neutral", *res["neutral"], sep="\n  ")
    up = {p["name"]: M[p["name"]] for p in P["parts"] if p["moves_with_l4"] and not any(p["name"].endswith(k) for k in FLEX) and not p.get("tie") and not p.get("bridge")}
    lo = {p["name"]: M[p["name"]] for p in P["parts"] if not p["moves_with_l4"] and not p.get("bridge")}
    f, b, s = R["forward"], R["back"], R["side"]
    poses = [(x, y, 0) for x in (-b, 0, f / 3, 2 * f / 3, f) for y in (-s, 0, s)]
    poses += [(x, 0, t) for x in (-b, 0, f / 2, f) for t in (-0.12, 0.12)]
    for q in poses:
        h = hits({k: moved(m, rot(*q)) for k, m in up.items()}, lo)
        res[str([round(v, 2) for v in q])] = h
        print([round(v, 2) for v in q], h)
    gaps = {}
    for tag, q in (("neutral", (0, 0, 0)), ("forward", (f, 0, 0)), ("side right", (0, s, 0)), ("side left", (0, -s, 0)), ("back", (-b, 0, 0)), ("back + side", (-b, s, 0))):
        for i in ("facet pad right L4|facet face right L5", "facet pad left L4|facet face left L5", "spinous pad L4|spinous pad L5", "spinous pad L4|L5 vertebra",
                  "L4 blade|L5 vertebra", "L4 blade|bush back_R L5 mouth", "L4 blade|bush back_L L5 mouth", "dome plate|cup plate", "L4 vertebra|L5 vertebra", "L4 blade|L5 arch plate"):
            a, c = i.split("|")
            gaps.setdefault(i, {})[tag] = round(moved(M[a], rot(*q)).min_gap(M[c], 20), 3)
    res["gaps_mm"] = gaps
    for k, v in gaps.items():
        print(k, v)
    (HERE / "check.json").write_text(json.dumps(res, indent=1) + "\n", newline="\n")


main()
