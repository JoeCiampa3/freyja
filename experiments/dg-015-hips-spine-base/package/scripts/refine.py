"""refine.py (dg-015): each drive of the spine base alone with the two hip joint rooms, searched finely, and the flexion motor in the thigh.
The "best few and how far each misses" of the goal.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/refine.py
Writes package/data/refined.json and package/figures/best.png.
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


def best_fe(F, r):
    out = {}
    for R, mot, m in itertools.product((40.0, 50.0), ((80.0, 48.0),), ("out", "left", "right", "inline")):
        b = (-np.inf,)
        for be, y0, e in itertools.product(range(0, 360, 5), (-10, -5, 0, 5, 10), (1, -1)):
            parts, info = c.fe_band(c.POSES[POSE][0], be, y0, e, m, R=R, motor=mot)
            mm = c.room(parts, F, r, FLOOR)
            if mm[0] > b[0]:
                b = (mm[0], mm[1], mm[2], be, y0, e, info)
        out[f"arc {R:g} mm, motor {m}"] = {"slack_mm": round(b[0], 1), "binds": [b[1], b[2]], "beta_deg": b[3], "y0_mm": b[4], "motor_end": b[5], **b[6]}
    return out


def best_side(F, r):
    out = {}
    for R, m in itertools.product((35.0, 45.0), ("out", "fore", "aft", "inline")):
        b = (-np.inf,)
        for psi, end, e in itertools.product(range(0, 360, 5), (1, -1), (1, -1)):
            parts, info = c.side_band(c.POSES[POSE][1], psi, end, e, m, R=R)
            mm = c.room(parts, F, r, FLOOR)
            if mm[0] > b[0]:
                b = (mm[0], mm[1], mm[2], psi, end, e, info)
        out[f"arc {R:g} mm, motor {m}"] = {"slack_mm": round(b[0], 1), "binds": [b[1], b[2]], "psi_deg": b[3], "end": b[4], "motor_end": b[5], **b[6]}
    return out


def thigh(T):
    """The flexion motor across the thigh under the joint room: an AKE90-8 with its plate and drum, taken as one cylinder of the plate's
    diameter over the whole stack (an upper bound on its room)."""
    out = {}
    for r in (53.3, 45.0, 35.0):
        for name, (d, L) in {"AKE90-8, plate and a 25 mm drum": (113.5, 74.5), "AKE90-8, plate and a 35.3 mm drum (memo 143's two 3 mm ropes)": (113.5, 84.8),
                             "AKE90-8 with its plate, no drum": (113.5, 49.5)}.items():
            b = (-np.inf,)
            for x, y, z in itertools.product(range(-60, 41, 4), range(-130, -40, 4), range(-300, -120, 4)):
                S = f.Part("m", "thigh", {"type": "cylinder", "diameter": d, "length": L}, (x, y, z), axis=(0, 1, 0)).surface()
                m = min(rf.sample(T, S, rf.TZ).min(), (np.linalg.norm(S - f.HJC, axis=1) - r - f.CLEAR).min())
                if m > b[0]:
                    b = (float(m), x, y, z)
            out[f"{name} | joint room {r}"] = {"slack_mm": round(b[0], 1), "centre": list(b[1:]), "below_the_hip_centre_mm": round(float(f.HJC[2] - b[3]))}
    return out


def draw(doc, w):
    """The picture: the best of each drive alone, the joint rooms, the flexion motor in the thigh."""
    a = max(doc["forward_back_tangent_screw_alone"]["joint room 53.3"].values(), key=lambda v: v["slack_mm"])
    b = max(doc["side_tangent_screw_alone"]["joint room 53.3"].values(), key=lambda v: v["slack_mm"])
    parts = c.fe_band(c.POSES[POSE][0], a["beta_deg"], a["y0_mm"], a["motor_end"], a["motor_where"], R=a["arc_radius_mm"])[0]
    parts += c.side_band(c.POSES[POSE][1], b["psi_deg"], b["end"], b["motor_end"], b["motor_where"], R=b["arc_radius_mm"])[0]
    t = doc["flexion_motor_in_the_thigh"]["AKE90-8, plate and a 25 mm drum | joint room 53.3"]
    cx, cy, cz = t["centre"]
    Y = np.array([0, 1.0, 0])
    P = np.array([cx, cy, cz], float)
    thp = [f.Part("flex.can", "thigh", {"type": "cylinder", "diameter": 107.5, "length": 43.5}, P - 15.5 * Y, axis=(0, 1, 0)),
           f.Part("flex.plate", "thigh", {"type": "cylinder", "diameter": 113.5, "length": 6}, P + 9.25 * Y, axis=(0, 1, 0)),
           f.Part("flex.drum", "thigh", {"type": "cylinder", "diameter": 30, "length": 25}, P + 24.75 * Y, axis=(0, 1, 0)),
           f.Part("flex.wheel", "thigh", {"type": "cylinder", "diameter": 99, "length": 25}, f.HJC + (24.75 + cy - f.HJC[1]) * Y, axis=(0, 1, 0))]
    balls = [f.Part("hip.joint-room", "pelvis", {"type": "capsule", "radius": 53.3, "length": 0.2}, f.HJC, kind="sweep")]
    con = f.Concept("best", parts + balls + thp)
    f.picture(con, w, f.PKG / "figures/best.png",
              "The closest layout found, each drive where it fits best on its own (the two spine drives still cross each other)\n"
              f"red: forward-back drive, {a['slack_mm']:+.1f} mm    blue: side drive, {b['slack_mm']:+.1f} mm    "
              f"green: hip flexion motor in the thigh, {t['slack_mm']:+.1f} mm    grey: room kept at each hip joint",
              {"fe": "#c0392b", "side": "#2874a6", "hip": "#7f8c8d", "flex": "#27ae60"}, zlim=(-330, 150))


def main() -> int:
    w = f.World()
    if "--picture" in sys.argv:
        draw(json.loads((f.PKG / "data/refined.json").read_text(encoding="utf-8")), w)
        return 0
    Fd = rf.cached(w)
    doc = {"schema": "dg-015-refined/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/refine.py", "pose": POSE, "floor": FLOOR,
           "forward_back_tangent_screw_alone": {}, "side_tangent_screw_alone": {}}
    old = json.loads((f.PKG / "data/refined.json").read_text(encoding="utf-8")) if "--keep-thigh" in sys.argv else None
    for r in (53.3, 45.0, 35.0, 25.0, 0.0):
        doc["forward_back_tangent_screw_alone"][f"joint room {r}"] = best_fe(Fd["M"], r)
        if r in (53.3, 45.0, 0.0):
            doc["side_tangent_screw_alone"][f"joint room {r}"] = best_side(Fd["M"], r)
        for k, d in (("fe", doc["forward_back_tangent_screw_alone"]), ("side", doc["side_tangent_screw_alone"])):
            if f"joint room {r}" not in d:
                continue
            top = max(d[f"joint room {r}"].items(), key=lambda kv: kv[1]["slack_mm"])
            print(f"joint room {r:5.1f}  {k:4s} best {top[1]['slack_mm']:+6.1f}  ({top[0]}; binds {top[1]['binds']})")
        beside = max((v for n, v in doc["forward_back_tangent_screw_alone"][f"joint room {r}"].items() if "inline" not in n), key=lambda v: v["slack_mm"])
        print(f"joint room {r:5.1f}  fe, motor beside the screw on a belt (the form whose loads pass): {beside['slack_mm']:+6.1f}  binds {beside['binds']}")
    doc["flexion_motor_in_the_thigh"] = old["flexion_motor_in_the_thigh"] if old else thigh(Fd["T"])
    for k, v in doc["flexion_motor_in_the_thigh"].items():
        print(f"thigh  {k:75s} {v['slack_mm']:+5.1f} at {v['below_the_hip_centre_mm']} mm below the hip centre")
    (f.PKG / "data/refined.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    draw(doc, w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
