"""refine.py (dg-015): each tangent-screw drive of the spine base alone with the two hip joint rooms, searched finely (5 degree steps) at
today's shaft place and at the best place near the best of data/shaftmap.json (run shaftmap.py first), and the flexion motor in the
thigh. The "best few and how far each misses" of the goal. About 15 minutes on 3 processes.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/refine.py
Writes package/data/refined.json. Options: --extend computes only the joint room sizes the file does not hold yet.
"""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402
import cases as c  # noqa: E402

POSE = "high (memo 137, bearings 60 apart)"
FLOOR = "perineum"


MAP_BEST = {"fe": (-50.0, 0.0, -80.0), "side": (-10.0, 0.0, -40.0)}     # replaced in main() by the best places of data/shaftmap.json
FE_R, SIDE_R = (40.0, 50.0), (30.0, 35.0, 45.0)
FE_Y0 = {"separate": (-17, -12, -7, -2, 3), "shared": (-10, -5, 0, 5, 10)}


def best_fe(F, r, shaft=None, step=5):
    shaft = c.POSES[POSE][0] if shaft is None else shaft
    out = {}
    for arc, R, m in itertools.product(("separate", "shared"), FE_R, ("out", "left", "right", "inline")):
        b = c.best_band("fe", shaft, F, r, FLOOR, (R,), (m,), step=step, y0s=FE_Y0[arc][:: 2 if step > 5 else 1], arc=arc)
        if b[2] is not None:
            out[f"arc {R:g} mm, motor {m}, shaft set {'compact' if arc == 'shared' else 'with its own arc'}"] = {"slack_mm": round(b[0], 1), "binds": list(b[1]), **b[2]}
    return out


def best_side(F, r, shaft=None, step=5):
    shaft = c.POSES[POSE][1] if shaft is None else shaft
    out = {}
    for R, m in itertools.product(SIDE_R, ("out", "fore", "aft", "inline")):
        b = c.best_band("side", shaft, F, r, FLOOR, (R,), (m,), step=step)
        if b[2] is not None:
            out[f"arc {R:g} mm, motor {m}"] = {"slack_mm": round(b[0], 1), "binds": list(b[1]), **b[2]}
    return out


def _near(args):
    """One shaft place near the map's best, the whole search at 10 degree steps: (slack of the best belt form, of the best in-line form)."""
    kind, x, z = args
    F = rf.cached()["M"]
    res = (best_fe if kind == "fe" else best_side)(F, 53.3, shaft=(x, 0.0, z), step=10)
    belt = max((v["slack_mm"] for k, v in res.items() if "inline" not in k), default=-99.0)
    inl = max((v["slack_mm"] for k, v in res.items() if "inline" in k), default=-99.0)
    return kind, x, z, belt, inl


def _one(args):
    kind, where, r, shaft = args
    F = rf.cached()["M"]
    return kind, where, r, (best_fe if kind == "fe" else best_side)(F, r, shaft=shaft)


def thigh(T, have=None):
    """The flexion motor across the thigh under the joint room: an AKE90-8 with its plate and drum, taken as one cylinder of the plate's
    diameter over the whole stack (an upper bound on its room)."""
    out = dict(have or {})
    for r in (62.0, 56.0, 53.3, 45.0, 35.0):
        for name, (d, L) in {"AKE90-8, plate and a 25 mm drum": (113.5, 74.5), "AKE90-8, plate and a 35.3 mm drum (memo 143's two 3 mm ropes)": (113.5, 84.8),
                             "AKE90-8 with its plate, no drum": (113.5, 49.5)}.items():
            if f"{name} | joint room {r}" in out:
                continue
            b = (-np.inf,)
            S0 = f.Part("m", "thigh", {"type": "cylinder", "diameter": d, "length": L}, (0, 0, 0), axis=(0, 1, 0)).surface()

            def margin(x, y, z):
                S = S0 + np.array([x, y, z], float)
                return float(min(rf.sample(T, S, rf.TZ).min(), (np.linalg.norm(S - f.HJC, axis=1) - r - f.CLEAR).min()))

            for x, y, z in itertools.product(range(-60, 41, 4), range(-130, -40, 4), range(-300, -120, 4)):
                m = margin(x, y, z)
                if m > b[0]:
                    b = (m, x, y, z)
            for h in (1.0, 0.25):                                           # then a fine search round the best point (the 4 mm step hid about 1 mm)
                x0, y0, z0 = b[1:]
                for dx, dy, dz in itertools.product(np.arange(-4, 4.01, 1) * h, repeat=3):
                    m = margin(x0 + dx, y0 + dy, z0 + dz)
                    if m > b[0]:
                        b = (m, x0 + dx, y0 + dy, z0 + dz)
            out[f"{name} | joint room {r}"] = {"slack_mm": round(b[0], 2), "centre": [round(float(v), 2) for v in b[1:]], "below_the_hip_centre_mm": round(float(f.HJC[2] - b[3]))}
    return out


def thigh_parts(doc):
    """The flexion motor, its plate and drum in the thigh and the rope wheel at the hip, as drawn parts."""
    cx, cy, cz = doc["flexion_motor_in_the_thigh"]["AKE90-8, plate and a 25 mm drum | joint room 53.3"]["centre"]
    Y = np.array([0, 1.0, 0])
    P = np.array([cx, cy, cz], float)
    return [f.Part("flex.can", "thigh", {"type": "cylinder", "diameter": 107.5, "length": 43.5}, P - 15.5 * Y, axis=(0, 1, 0)),
            f.Part("flex.plate", "thigh", {"type": "cylinder", "diameter": 113.5, "length": 6}, P + 9.25 * Y, axis=(0, 1, 0)),
            f.Part("flex.drum", "thigh", {"type": "cylinder", "diameter": 30, "length": 25}, P + 24.75 * Y, axis=(0, 1, 0)),
            f.Part("flex.wheel", "thigh", {"type": "cylinder", "diameter": 99, "length": 25}, f.HJC + (24.75 + cy - f.HJC[1]) * Y, axis=(0, 1, 0))]


def draw(doc, w, parts, slack, out):
    """The picture: both spine drives of data/pairs.json, the joint rooms and the flexion motor in the thigh."""
    t = doc["flexion_motor_in_the_thigh"]["AKE90-8, plate and a 25 mm drum | joint room 53.3"]["slack_mm"]
    balls = [f.Part("hip.joint-room", "pelvis", {"type": "capsule", "radius": 53.3, "length": 0.2}, f.HJC, kind="sweep")]
    con = f.Concept("best", parts + balls + thigh_parts(doc))
    f.picture(con, w, out,
              f"The closest full layout found. Together the two spine drives miss by {-slack:.1f} mm. Hip turn and side swing are not drawn.\n"
              f"red: spine forward-back    blue: spine side bend    green: hip flexion motor and wheel ({t:+.1f} mm)    grey: room at each hip joint",
              {"fe": "#c0392b", "side": "#2874a6", "hip": "#7f8c8d", "flex": "#27ae60"}, zlim=(-330, 150))


def _show(label, res):
    for form, pick in (("motor on a belt", lambda n: "inline" not in n), ("motor in line", lambda n: "inline" in n)):
        vs = {n: v for n, v in res.items() if pick(n)}
        if vs:
            n, v = max(vs.items(), key=lambda kv: kv[1]["slack_mm"])
            print(f"{label:44s} {form:16s} {v['slack_mm']:+6.1f}  ({n}, screw {v['screw_at']}; binds {v['binds']})", flush=True)
        for tag in ("compact", "its own arc"):
            ws = {n: v for n, v in vs.items() if tag in n}
            if ws:
                n, v = max(ws.items(), key=lambda kv: kv[1]["slack_mm"])
                print(f"{'':44s} {form:16s} {v['slack_mm']:+6.1f}  best with the shaft set {tag} ({n})", flush=True)


def main() -> int:
    from multiprocessing import Pool
    w = f.World()
    Fd = rf.cached(w)
    doc = {"schema": "dg-015-refined/2", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/refine.py", "pose": POSE, "floor": FLOOR,
           "forward_back_tangent_screw_alone": {}, "side_tangent_screw_alone": {}}
    old = json.loads((f.PKG / "data/refined.json").read_text(encoding="utf-8")) if ("--keep-thigh" in sys.argv or "--extend" in sys.argv) else None
    extend = "--extend" in sys.argv          # keep what data/refined.json already holds and compute only the missing joint room sizes
    sm = json.loads((f.PKG / "data/shaftmap.json").read_text(encoding="utf-8"))
    near = []
    for kind, key in (("fe", "fe tangent screw"), ("side", "side tangent screw")):
        tops = {tuple(sm["best"][k]["shaft_at"]) for k in sm["best"] if k.startswith(key)}
        pts = {(x0 + dx, z0 + dz) for (x0, _, z0) in tops for dx in (-4, 0, 4) for dz in (-4, 0, 4)}
        near += [(kind, float(x), float(z)) for x, z in sorted(pts)]
    if extend:
        nr = [(q["drive"], q["x"], q["z"], q["belt_slack_mm"], q["inline_slack_mm"]) for q in old["shaft_places_tried_near_the_maps_best"]]
    else:
        with Pool(3) as pool:
            nr = pool.map(_near, near, chunksize=2)
    place = {}
    for kind in ("fe", "side"):
        rows = [q for q in nr if q[0] == kind]
        bb = max(rows, key=lambda q: q[3])
        bi = max(rows, key=lambda q: q[4])
        place[kind] = {"motor on a belt": [bb[1], 0.0, bb[2]], "motor in line": [bi[1], 0.0, bi[2]]}
        print(f"{kind}: best shaft place near the map's best, 10 degree steps: belt {bb[3]:+.1f} at ({bb[1]:g}, {bb[2]:g}); in line {bi[4]:+.1f} at ({bi[1]:g}, {bi[2]:g})", flush=True)
    doc["shaft_places_tried_near_the_maps_best"] = [{"drive": q[0], "x": q[1], "z": q[2], "belt_slack_mm": q[3], "inline_slack_mm": q[4]} for q in nr]
    fe_best, side_best = place["fe"]["motor on a belt"], place["side"]["motor on a belt"]
    jobs = [("fe", "today", r, None) for r in (53.3, 45.0, 0.0)] + [("side", "today", r, None) for r in (53.3, 0.0)]
    ROOMS = (62.0, 56.0, 53.3, 50.0, 45.0, 35.0, 0.0)       # 56 and 62: the hip thread's first sizes for the joint's own bearings (unrefereed)
    jobs += [("fe", "best", r, tuple(fe_best)) for r in ROOMS] + [("side", "best", r, tuple(side_best)) for r in ROOMS]
    if place["fe"]["motor in line"] != fe_best:
        jobs += [("fe", "best-inline", r, tuple(place["fe"]["motor in line"])) for r in (62.0, 56.0, 53.3, 45.0)]
    if place["side"]["motor in line"] != side_best:
        jobs += [("side", "best-inline", r, tuple(place["side"]["motor in line"])) for r in (62.0, 56.0, 53.3, 45.0)]
    doc["at_the_best_shaft_place"] = {"forward_back_shaft": fe_best, "side_shaft": side_best, "forward_back": {}, "side": {}}
    doc["at_the_best_shaft_place_for_the_in_line_motor"] = {"forward_back_shaft": place["fe"]["motor in line"], "side_shaft": place["side"]["motor in line"],
                                                             "forward_back": {}, "side": {}}

    def target(kind, where):
        return {"today": doc["forward_back_tangent_screw_alone" if kind == "fe" else "side_tangent_screw_alone"],
                "best": doc["at_the_best_shaft_place"]["forward_back" if kind == "fe" else "side"],
                "best-inline": doc["at_the_best_shaft_place_for_the_in_line_motor"]["forward_back" if kind == "fe" else "side"]}[where]

    if extend:
        for k in ("forward_back_tangent_screw_alone", "side_tangent_screw_alone"):
            doc[k] = old[k]
        for k in ("at_the_best_shaft_place", "at_the_best_shaft_place_for_the_in_line_motor"):
            doc[k]["forward_back"], doc[k]["side"] = old[k]["forward_back"], old[k]["side"]
        jobs = [j for j in jobs if f"joint room {j[2]}" not in target(j[0], j[1])]
    with Pool(3) as pool:
        out = pool.map(_one, jobs, chunksize=1)
    for kind, where, r, res in out:
        target(kind, where)[f"joint room {r}"] = res
        _show(f"{kind:4s} shaft {where:11s} joint room {r:5.1f}", res)
    doc["flexion_motor_in_the_thigh"] = thigh(Fd["T"], old["flexion_motor_in_the_thigh"] if old else None)
    for k, v in doc["flexion_motor_in_the_thigh"].items():
        print(f"thigh  {k:75s} {v['slack_mm']:+5.2f} at {v['below_the_hip_centre_mm']} mm below the hip centre")
    (f.PKG / "data/refined.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
