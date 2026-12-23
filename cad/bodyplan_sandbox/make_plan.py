"""plan.json for Joe's hand-fitting document in Fusion: the body skin, the fitted bones, joint centres, rooms to keep clear, and Harmonia's parts.

    python cad/bodyplan_sandbox/make_plan.py [--ref origin/claude/project-thread-3vdfsb]

Sizes are read from Harmonia's own files (bodyplan/, memo 148) at --ref, never typed here. Workbench frame: mm, x forward, y up, z to Freyja's right.
A part's own frame has its origin at the part's centre; a cylinder's axis is its z.
"""
import argparse
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REF = "origin/claude/project-thread-3vdfsb"

# (group, kind, split or fit-out, tenant, label, copies in the body, shape name for a part known only by its volume)
PARTS = [
    ("Chest", "motor", "sp.shoulder.chest-mounted", "pitch-motor", "Shoulder pitch motor AK10-9", 2, None),
    ("Chest", "motor", "sp.shoulder.chest-mounted", "roll-motor", "Shoulder roll motor AK60-39", 2, None),
    ("Chest", "motor", "sp.cervicothoracic.ak45-mounted", "neck-motor", "Neck motor AK45-36", 3, None),
    ("Chest", "motor", "sp.spine.belly-4to1", "twist-motor", "Spine twist motor AK60-39", 1, None),
    ("Chest", "battery", "sp.battery.six-packs-4-2", "small-pack", "Battery pack 7 cells in a row", 4, "row"),
    ("Chest", "computer", "sp.compute.carrier-chest", "computer", "Computer Jetson T5000 on carrier", 1, None),
    ("Chest", "computer", "sp.compute.carrier-chest", "computer-cooling", "Computer heat sink and fan", 1, "brick"),
    ("Belly", "electronics", "fo.abdomen.two-rims-a", "switchgear", "Switch box", 1, "brick"),
    ("Belly", "electronics", "fo.abdomen.two-rims-a", "dcdc", "Converter 48 V to 24 V", 1, None),
    ("Belly", "electronics", "fo.abdomen.two-rims-a", "brake-resistor", "Brake resistor", 1, None),
    ("Belly", "motor", "sp.spine.belly-4to1", "spine-fe-motor", "Spine forward-back motor AKE90-8", 1, None),
    ("Belly", "board", "sp.spine.belly-4to1", "spine-fe-board", "Spine forward-back driver board", 1, None),
    ("Belly", "battery", "sp.battery.six-packs-4-2", "small-pack", "Belly battery pack 7 cells in a row", 2, "row"),
    ("Pelvis", "motor", "sp.hip.ake90-mounted", "hip1-motor", "Hip motor 1 AKE90-8", 2, None),
    ("Pelvis", "board", "sp.hip.ake90-mounted", "hip1-board", "Hip motor 1 driver board", 2, None),
    ("Pelvis", "motor", "sp.spine.belly-4to1", "spine-side-motor", "Spine side-bend motor AKH70-48", 1, None),
    ("Thigh", "motor", "sp.hip.ake90-mounted", "hip2-motor", "Hip motor 2 AKE90-8", 2, None),
    ("Thigh", "motor", "sp.hip.ake90-mounted", "rotation-motor", "Hip rotation motor AKE90-8", 2, None),
    ("Thigh", "board", "sp.hip.ake90-mounted", "hip-boards", "Hip driver board", 4, None),
    ("Thigh", "motor", "sp.knee.ri85-mounted", "knee-drive", "Knee motor RI85-PH housed", 2, None),
    ("Thigh", "drive", "seg.thigh", "knee-drive-screw", "Knee ball screw", 2, "shape"),
    ("Thigh", "board", "sp.knee.ri85-mounted", "knee-board", "Knee driver board", 2, None),
    ("Shank", "motor", "sp.ankle.ro60-mounted-3", "ankle-drive", "Ankle motor 3 x RO60 housed", 2, None),
    ("Shank", "drive", "seg.shank", "ankle-drive-screw", "Ankle ball screw", 2, "long tube"),
    ("Upper arm", "motor", "sp.shoulder.chest-mounted", "yaw-motor", "Shoulder yaw motor RI30 geared", 2, None),
    ("Upper arm", "board", "sp.shoulder.chest-mounted", "yaw-board", "Shoulder yaw driver board", 2, None),
    ("Upper arm", "motor", "sp.elbow.ri30-screw-mounted", "elbow-motor", "Elbow motor RI30 housed", 2, None),
    ("Upper arm", "drive", "seg.upper_arm", "elbow-screw", "Elbow ball screw", 2, "shape"),
    ("Upper arm", "board", "sp.elbow.ri30-screw-mounted", "elbow-board", "Elbow driver board", 2, None),
    ("Other choices", "motor", "sp.ankle.ro60-mounted-4", "ankle-drive", "Ankle motor 4 x RO60 housed", 2, None),
    ("Other choices", "motor", "sp.elbow.k044050-screw-mounted", "elbow-motor", "Elbow motor K044050 housed", 2, None),
    ("Other choices", "board", "sp.elbow.k044050-screw-mounted", "elbow-board", "Elbow driver board SOLO PICO", 2, None),
    ("Other choices", "battery", "sp.battery.six-packs-4-2", "small-pack", "Battery pack 7 cells 4 on 3", 6, "4 on 3"),
    ("Other choices", "electronics", "fo.abdomen.two-rims-a", "switchgear", "Switch box long", 1, "long"),
    ("Other choices", "computer", "sp.compute.carrier-chest", "computer-cooling", "Computer heat sink flat", 1, "slab"),
    ("Other choices", "drive", "seg.shank", "ankle-drive-screw", "Ankle ball screw tube and rod", 2, "tube and rod"),
]
SHAFTS = [("Pelvis", "spine-fe-set", None, "Spine forward-back shaft, 176 mm pulley 4 to 1", 27.5),
          ("Pelvis", "spine-side-set", None, "Spine side-bend shaft, 135 mm pulley 3 to 1", -34.0),
          ("Other choices", "spine-fe-set", "sp.spine.belly-5p65to1", "Spine forward-back shaft, 249 mm pulley 5.65 to 1", 27.5)]
CELL = {"type": "cylinder", "diameter": 21.55, "length": 70.15}            # P50B, sys.battery.yaml's source text; checked below
RGB = {"motor": [60, 110, 190], "drive": [40, 160, 160], "board": [70, 160, 80], "electronics": [225, 130, 40], "battery": [235, 200, 50],
       "computer": [140, 90, 180], "keep": [215, 60, 60], "bone": [232, 226, 206], "skin": [222, 178, 152], "spine": [120, 200, 235], "tube": [150, 150, 155], "joint": [20, 20, 20]}


class Harmonia:
    def __init__(self, ref):
        self.ref = ref
        names = subprocess.run(["git", "ls-tree", "-r", "--name-only", ref, "bodyplan/splits", "bodyplan/fitouts"], cwd=ROOT, capture_output=True, check=True, text=True).stdout.split()
        self.sets = {}
        for n in names:
            d = yaml.safe_load(self.text(n))
            if "fitouts" in n:
                self.sets[d["id"]] = d["tenants"]
            else:
                for s in d["splits"]:
                    self.sets[s["id"]] = [t for v in s["hosts"].values() for t in (v if isinstance(v, list) else v.get("tenants", []))]
        self.rules = yaml.safe_load(self.text("bodyplan/placement.yaml"))

    def text(self, path):
        return subprocess.run(["git", "show", f"{self.ref}:{path}"], cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")

    def shape(self, where, tenant, shape):
        """(primitive, known or estimate, source)"""
        if where.startswith("seg."):
            r = self.rules["segments"][where][tenant]
            p = r["shape"] if shape == "shape" else next(s for s in r["shapes"] if s["name"] == shape)
            return p, "estimate", "bodyplan/placement.yaml " + tenant
        t = next(t for t in self.sets[where] if t["id"] == tenant)
        if shape:
            return next(s for s in self.rules["shapes"][tenant] if s["name"] == shape), "volume only", t["source"]
        return t["primitive"], t["confidence"], t["source"]


def clean(p):
    return {"type": "box", "size": [round(2 * h, 2) for h in p["half"]]} if p["type"] == "box" else {"type": "cylinder", "diameter": p["diameter"], "length": p["length"]}


def mm(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def size_text(s):
    return " x ".join(mm(v) for v in s["size"]) if s["type"] == "box" else f"dia {mm(s['diameter'])} x {mm(s['length'])}"


def shaft(h, tenant, split, offset):
    """The shaft, sector, two bearings and swept half pulley as Harmonia has them, about the shaft (z). Its half disc is stepped boxes: drawn as the disc."""
    r = h.rules["segments"]["seg.pelvis"][tenant]
    r = r["by_split"][split] if split else r
    pc = r["options"][0]["pieces"]
    cyl = [p for p in pc if p["type"] == "cylinder"]
    # signed distance along the shaft: the pieces' centres lie on it
    c = np.array([p["at"] for p in cyl], float)
    ax = np.array([0, 1.0, 0]) if tenant == "spine-fe-set" else np.array([0.934, 0, -0.357])
    ax = ax / np.linalg.norm(ax)
    assert np.allclose(np.cross(c, ax), 0, atol=0.2), "the shaft's pieces are not on its axis"
    out = [{"type": "cylinder", "diameter": p["diameter"], "length": p["length"], "z": round(float(q @ ax), 2)} for p, q in zip(cyl, c)]
    box = [p for p in pc if p["type"] == "box"]
    dist = sorted(math.hypot(*(lambda v: (v @ ax, np.linalg.norm(v - (v @ ax) * ax)))(np.array(p["at"], float))[1:]) for p in box)
    pitch, radius = dist[1] - dist[0], round(dist[-1] + (dist[1] - dist[0]) / 2, 1)
    assert abs(abs(float(np.array(box[0]["at"], float) @ ax)) - abs(offset)) < 0.3 and pitch > 0
    out.append({"type": "half disc", "radius": radius, "length": 2 * box[0]["half"][0], "z": offset})
    return out


def layout(groups, z0, step, y_top, width=1250.0, gap=25.0):
    """Shelves beside the body, seen from the front: [(part, copy, centre)]. Everything stands with its axis pointing forward."""
    out, y = {}, y_top
    for parts in groups:
        z, tall = 0.0, 0.0
        for p in parts:
            w, t = p["_box"]
            for i in range(p["count"]):
                if z + w > width:
                    z, y, tall = 0.0, y - tall - gap, 0.0
                out.setdefault(p["name"], []).append([0.0, round(y - t / 2, 1), round(z0 + step * (z + w / 2), 1)])
                z, tall = z + w + gap, max(tall, t)
        y -= tall + 2.2 * gap
    return out, y


def params():
    d = json.loads((ROOT / "cad/workbench/params.json").read_text(encoding="utf-8"))
    return {r["name"]: r["value"] for r in d["parameters"]}


def joints(v):
    names = {"ljc": "Spine base L5-S1", "tjc": "Waist joint", "cjc": "Neck base", "hjc": "Hip", "kjc": "Knee", "ajc": "Ankle", "sjc": "Shoulder", "ejc": "Elbow", "wjc": "Wrist"}
    out = {}
    for k, n in names.items():
        p = [round(v[f"{k}_{a}"], 3) for a in "xyz"]
        if abs(p[2]) < 1:
            out[n] = p
        else:
            out[n + " right"], out[n + " left"] = p, [p[0], p[1], -p[2]]
    return out


def keep_rooms(h, j):
    """Harmonia's fixed rooms, moved from the segment frames (x forward, y left, z up) by the nearest joint, so within a few mm of its place in the skin."""
    seg = h.rules["segments"]
    sj = {"at": seg["seg.thorax"]["pitch-unit"]["by_split"]["sp.shoulder.pitch-roll-thorax"]["point"], "wb": j["Shoulder right"]}
    hj = {"at": seg["seg.pelvis"]["hip1-motor"]["point"], "wb": j["Hip right"]}

    def put(p, a):
        q = [p["at"][0] - a["at"][0], p["at"][1], p["at"][2] - a["at"][2]]
        d = p.get("axis")
        o = {"type": p["type"], "at": [round(a["wb"][0] + q[0], 2), round(a["wb"][1] + q[2], 2), round(-q[1], 2)], "axis": [d[0], d[2], -d[1]] if d else None}
        o.update({k: p[k] for k in ("radius", "diameter", "length") if k in p})
        if p["type"] == "box":
            o["size"] = [2 * p["half"][0], 2 * p["half"][2], 2 * p["half"][1]]
        return o
    t, p, th = seg["seg.thorax"], seg["seg.pelvis"], seg["seg.thigh"]
    rows = [("Fall stroke at the shoulder", "keep", t["fall-sweep"]["pieces"], sj), ("Fall padding at the back", "keep", t["back-fall-zone"]["pieces"], sj),
            ("Fall padding at the hips and seat", "keep", p["fall-zones"]["pieces"], hj), ("Hip wheel room, pelvis side 106.6 mm ball", "keep", p["hip-balls"]["pieces"], hj),
            ("Collarbone tube", "tube", t["clavicle"]["pieces"], sj), ("Plate under L5-S1", "tube", p["s1-plate"]["pieces"], hj)]
    out = [{"name": n, "kind": k, "pieces": [put(q, a) for q in pcs]} for n, k, pcs, a in rows]
    ball = th["hip-ball"]["pieces"][0]
    out.insert(4, {"name": "Hip wheel room, thigh side 130 mm ball", "kind": "keep", "pieces": [{"type": "capsule", "radius": ball["radius"], "length": 0.0, "at": j[f"Hip {s}"], "axis": None} for s in ("right", "left")]})
    axis = seg["seg.thorax"]["pitch-unit"]["by_split"]["sp.shoulder.pitch-roll-thorax"]["line"]
    return out, [axis[0], axis[2], -axis[1]]


def spine(h):
    col = json.loads((ROOT / "data/skeleton/spine_column.json").read_text(encoding="utf-8"))
    rule = h.rules["column"]
    full = [{"name": e["level"], "type": "cylinder", "diameter": e["diameter_mm"], "length": e["y_mm"][1] - e["y_mm"][0],
             "at": [e["centre_xz_mm"][0], sum(e["y_mm"]) / 2, e["centre_xz_mm"][1]], "axis": [0, 1, 0]} for e in col["levels"]]
    slim = []
    for e in col["levels"]:
        if e["level"] in rule["levels"]:
            c, tip, y = np.array(e["body_centre_mm"]), np.array(e["spinous_tip"]["mm"]), sum(e["y_mm"]) / 2
            c[1] = y
            n = tip - c
            slim.append({"name": e["level"] + " tube", "type": "cylinder", "diameter": rule["tube_mm"][e["level"]], "length": e["y_mm"][1] - e["y_mm"][0], "at": c.tolist(), "axis": [0, 1, 0]})
            slim.append({"name": e["level"] + " fin", "type": "box", "size": [rule["fin_high_mm"], rule["fin_mm"], float(np.linalg.norm(n))], "at": (c + n / 2).tolist(), "axis": n.tolist()})
    return full, slim, col["allowance_mm"]


def tubes(h, j):
    dia = {"Femur": ("fo.thigh.femur-a", "Hip", "Knee"), "Tibia": ("fo.shank.tibia-a", "Knee", "Ankle"), "Humerus": ("fo.upper_arm.humerus-a", "Shoulder", "Elbow"), "Forearm": ("fo.forearm.radius-a", "Elbow", "Wrist")}
    out = []
    for n, (fit, a, b) in dia.items():
        src = next(t for t in h.sets[fit] if t["id"] == "bone")["source"]
        d = float(src.split(" mm across")[0].split()[-1])
        rows = []
        for s in ("right", "left"):
            p, q = np.array(j[f"{a} {s}"]), np.array(j[f"{b} {s}"])
            rows.append({"name": s, "type": "cylinder", "diameter": d, "length": float(np.linalg.norm(q - p)), "at": ((p + q) / 2).tolist(), "axis": (q - p).tolist()})
        out.append({"name": f"{n} tube, dia {mm(d)} estimate", "kind": "tube", "pieces": rows})
    return out


def build(ref):
    h, v = Harmonia(ref), params()
    j = joints(v)
    parts = []
    for group, kind, where, tenant, label, count, shape in PARTS:
        s, conf, src = h.shape(where, tenant, shape)
        s = clean(s)
        tag = {"known": "", "estimate": " ~est", "volume only": " ~est shape"}[conf]
        parts.append({"group": group, "kind": kind, "name": f"{label}, {size_text(s)}{tag}", "count": count, "solids": [s], "confidence": conf, "source": src, "tenant": tenant})
    # the ankle's boards are given as one block a leg: one board each, as the hips have them
    b = clean(h.shape("sp.hip.ake90-mounted", "hip1-board", None)[0])
    parts.append({"group": "Shank", "kind": "board", "name": f"Ankle driver board, {size_text(b)} ~est", "count": 6, "solids": [b], "confidence": "estimate", "source": "three a leg, the hip board's size", "tenant": "ankle-boards"})
    small = {"type": "box", "size": [70, 50, 25]}
    assert "SMALL_CONVERTER = {\"type\": \"box\", \"half\": [35, 25, 12.5]}" in h.text("tools/placement/runs.py")
    parts.append({"group": "Other choices", "kind": "electronics", "name": f"Small converter 48 V to 24 V, {size_text(small)} ~est", "count": 1, "solids": [small], "confidence": "estimate", "source": "memo 148, tools/placement/runs.py SMALL_CONVERTER", "tenant": "dcdc"})
    text = next(t for t in h.sets["sp.battery.six-packs-4-2"] if t["id"] == "small-pack")["source"]
    assert "39 P50B cells (21.55 x 70.15 mm" in text
    parts.append({"group": "Loose cells", "kind": "battery", "name": f"Battery cell P50B, {size_text(CELL)}", "count": 39, "solids": [CELL], "confidence": "known", "source": text, "tenant": "small-pack"})
    for group, tenant, split, label, off in SHAFTS:
        s = shaft(h, tenant, split, off)
        parts.append({"group": group, "kind": "drive", "name": label + " ~est", "count": 1, "solids": s, "confidence": "estimate", "source": "memos 137 and 143; bodyplan/placement.yaml " + tenant, "tenant": tenant})
    sector = h.rules["segments"]["seg.thorax"]["twist-sector"]["pieces"][0]
    parts.append({"group": "Chest", "kind": "drive", "name": f"Spine twist sector, {size_text(sector)} ~est", "count": 1, "solids": [clean(sector)], "confidence": "estimate", "source": "memo 137; bodyplan/placement.yaml twist-sector", "tenant": "twist-sector"})
    stage = h.rules["segments"]["seg.thigh"]["rotation-stage"]["options"][0]["pieces"]
    parts.append({"group": "Thigh", "kind": "drive", "name": "Hip rotation wheel dia 90 x 32 and bearings dia 55 x 34 ~est", "count": 2, "solids": [{**clean(q), "z": q["at"][2]} for q in stage], "confidence": "estimate",
                  "source": "memo 143; bodyplan/placement.yaml rotation-stage", "tenant": "rotation-stage"})
    assert [(q["diameter"], q["length"]) for q in stage] == [(90, 32), (55, 34)]
    names = [p["name"] for p in parts]
    assert len(set(names)) == len(names), "two parts share a name"
    for p in parts:
        s = p["solids"][0]
        if len(p["solids"]) > 1:
            r = max(q.get("radius", q.get("diameter", 0) / 2) for q in p["solids"])
            p["_box"] = [2 * r, 2 * r]
        elif s["type"] == "box":
            d = sorted(s["size"])
            p["_box"] = [d[2], d[1]]
        elif s["length"] > 2 * s["diameter"]:
            p["_box"] = [s["length"], s["diameter"]]
        else:
            p["_box"] = [s["diameter"], s["diameter"]]
    order = ["Chest", "Belly", "Pelvis", "Thigh", "Shank", "Upper arm"]
    left, y1 = layout([[p for p in parts if p["group"] == g] for g in order], -750.0, -1.0, 1750.0)
    right, y2 = layout([[p for p in parts if p["group"] == g] for g in ("Other choices", "Loose cells")], 750.0, 1.0, 1750.0)
    for p in parts:
        p["at"] = {**left, **right}[p["name"]]
        s = p["solids"][0]
        w, t = p.pop("_box")
        # local x, y, z -> workbench: a cylinder's z forward (a long one along z), a box's longest side across, its shortest forward
        if s["type"] == "box" and len(p["solids"]) == 1:
            o = sorted(range(3), key=lambda i: s["size"][i])                 # shortest, middle, longest
            R = np.zeros((3, 3))
            R[0, o[0]], R[1, o[1]], R[2, o[2]] = 1, 1, 1
            if np.linalg.det(R) < 0:
                R[0] *= -1
        elif len(p["solids"]) == 1 and s["length"] > 2 * s["diameter"]:
            R = np.eye(3)
        else:
            R = np.array([[0, 0, 1.0], [1, 0, 0], [0, 1, 0]])
        p["R"] = R.astype(float).tolist()
    keep, pitch_axis = keep_rooms(h, j)
    full, slim, allow = spine(h)
    sha = subprocess.run(["git", "rev-parse", "--short=12", ref], cwd=ROOT, capture_output=True, check=True, text=True).stdout.strip()
    return {"schema": "bodyplan-sandbox/1", "generated_by": "cad/bodyplan_sandbox/make_plan.py; do not edit, rerun", "harmonia_commit": sha,
            "frame": "CAD workbench, mm: x forward, y up, z to Freyja's right, the body mesh's posture", "rgb": RGB, "parts": parts, "joints": j,
            "axes": [{"name": f"Shoulder pitch axis {s}", "at": j[f"Shoulder {s}"], "axis": [pitch_axis[0], pitch_axis[1], pitch_axis[2] * k]} for s, k in (("right", 1), ("left", -1))]
            + [{"name": f"Hip {n} axis {s}", "at": j[f"Hip {s}"], "axis": a} for s in ("right", "left") for n, a in (("forward-back", [0, 0, 1]), ("sideways", [1, 0, 0]), ("rotation", [0, 1, 0]))],
            "keep": keep, "tubes": tubes(h, j), "spine_room": {"allowance_mm": allow, "full": full, "slim": slim}, "shelf_bottom_mm": [round(y1, 1), round(y2, 1)]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default=REF)
    d = build(ap.parse_args().ref)
    (HERE / "plan.json").write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(d["parts"]), "kinds,", sum(p["count"] for p in d["parts"]), "pieces, shelves end at", d["shelf_bottom_mm"])
    for p in d["parts"]:
        print(f"  {p['group']:13} {p['count']:2} {p['name']}")
