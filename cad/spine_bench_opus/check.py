"""Interference over the range of motion, offline, on the parts occ.py built. L4 turns about the pivot centre as one rigid group.

    python check.py OUT_DIR [plan_v2.json]      # after occ.py on the same plan; writes check.json (check_v2.json) beside this file

A plan that lists its straps has them checked too: each strap is drawn straight between its seats in every pose. Version 1's plan does not, and that hid a fault.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1])
PLAN = sys.argv[2] if len(sys.argv) > 2 else "plan.json"
P = json.loads((HERE / PLAN).read_text())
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
    if P.get("straps"):          # version 2's threads, named screw by screw
        own = (("M5 tower", "L4 frame"), ("M5 riser", "L5 frame"), ("M5 lever", "tower"), ("M6 foot", "base"), ("M3 through L4", "L4 frame"), ("M3 through L5", "L5 frame"),
               ("M5 block", "back block"), ("M3 block", "back block"), ("M4 fin", "stop fin"), ("M4 tail", "L4 tail"), ("M5 upright", "lever tower"), ("M5 pedestal", "|riser"), ("M5 pedestal", "riser|"), ("M3 facet", "facet"), ("M5 arm", "lever arm"))
        return any(k in s and t in s for k, t in own)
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


def swung(part, r):
    """A strap's rope or its stud, swung to the straight line between its seats when L4 has turned by r."""
    k = next(v for n, v in P["straps"].items() if part.startswith(n))
    u, lo = np.array(k["upper"]), np.array(k["lower"])
    a, b = lo - u, lo - r @ u
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), a @ b
    x = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    q = np.eye(3) + x + x @ x / (1 + c)
    return M[part].transform(np.hstack([q, (r @ u - q @ u).reshape(3, 1)]))


def pose_hits(q):
    r = rot(*q)
    up = {k: moved(M[k], r) for k in UP}
    lo = {k: M[k] for k in LO}
    h = hits(up, lo)
    for n in SWING:
        s = n.rsplit(" ", 1)[0] if n.endswith("rope") else n.replace(" stud and nut", "")
        mine = {k: v for k, v in {**up, **lo}.items() if not k.startswith(s)}
        h += hits({n: swung(n, r)}, mine)
    return h



def main():
    M.update({p["name"]: man(p["name"]) for p in P["parts"]})
    bad = [n for n, m in M.items() if m.is_empty()]
    print("empty", bad)
    res = {"neutral": hits(M, M)}
    print("neutral", *res["neutral"], sep="\n  ")
    global UP, LO, SWING
    SWING = [p["name"] for p in P["parts"] if P.get("straps") and "strap" in p["name"] and any(p["name"].endswith(k) for k in FLEX)]
    up = {p["name"]: M[p["name"]] for p in P["parts"] if p["moves_with_l4"] and not any(p["name"].endswith(k) for k in FLEX) and not p.get("tie") and not p.get("bridge")}
    lo = {p["name"]: M[p["name"]] for p in P["parts"] if not p["moves_with_l4"] and not p.get("bridge")}
    f, b, s = R["forward"], R["back"], R["side"]
    poses = [(x, y, 0) for x in (-b, 0, f / 3, 2 * f / 3, f) for y in (-s, 0, s)]
    poses += [(x, 0, t) for x in (-b, 0, f / 2, f) for t in (-0.12, 0.12)]
    UP, LO = list(up), list(lo)
    with ProcessPoolExecutor(4) as ex:                 # forked, so the parts are shared
        found = list(ex.map(pose_hits, poses))
    for q, h in zip(poses, found):
        res[str([round(v, 2) for v in q])] = h
        print([round(v, 2) for v in q], h)
    gaps = {}
    for tag, q in (("neutral", (0, 0, 0)), ("forward", (f, 0, 0)), ("forward + side", (f, s, 0)), ("side right", (0, s, 0)), ("side left", (0, -s, 0)), ("back", (-b, 0, 0)), ("back + side", (-b, s, 0))):
        for i in ("facet pad right L4|facet face right L5", "facet pad left L4|facet face left L5", "spinous pad L4|spinous pad L5", "spinous pad L4|L5 vertebra",
                  "L4 blade|L5 vertebra", "L4 blade|bush back_R L5 mouth", "L4 blade|bush back_L L5 mouth", "dome plate|cup plate", "L4 vertebra|L5 vertebra", "L4 blade|L5 arch plate",
                  "L4 tail|L5 back block", "L4 tail|L5 spinous tip", "L4 spinous tip|L5 back block", "L4 spinous tip|L5 spinous tip", "dome plate|L5 back block", "L4 stop fin|L5 back block", "L4 stop fin|L5 vertebra", "L4 vertebra|L5 back block", "bush front_R L4 mouth|bush front_R L5 mouth", "L4 frame plate|L5 vertebra"):
            a, c = i.split("|")
            if a not in M or c not in M:
                continue
            gaps.setdefault(i, {})[tag] = round(moved(M[a], rot(*q)).min_gap(M[c], 20), 3)
    res["gaps_mm"] = gaps
    for k, v in gaps.items():
        print(k, v)
    (HERE / PLAN.replace("plan", "check")).write_text(json.dumps(res, indent=1) + "\n", newline="\n")


if __name__ == "__main__":
    main()
