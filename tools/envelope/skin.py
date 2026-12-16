"""The body skin (body mesh brief 1): the MakeHuman v3 body skinned to the model for the sim pane.

MakeHuman's rig weights (data/makehuman/default_weights.mhw) are summed per model body through the bone map (data/makehuman/skin_map.yaml).
The mesh is baked from its posture into the model's zero pose by one rest map per body, built from the joint centres that
cad/workbench/params.json holds in both postures. The result, sim/models/freyja_skin.json (`body-skin/1`), is what the sim pane skins on
MuJoCo's body poses. Display only: nothing here enters the model or a result. Imports no mujoco.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import yaml

from . import meshio

REPO = Path(__file__).resolve().parents[2]
MAP = REPO / "data/makehuman/skin_map.yaml"
WEIGHTS = REPO / "data/makehuman/default_weights.mhw"
MESH = REPO / "cad/workbench/mesh/freyja-body-v3-workbench.obj"   # the v3 mesh in the workbench frame and the mesh's posture (mm)
PARAMS = REPO / "cad/workbench/params.json"
MODEL = REPO / "sim/models/freyja.xml"

MAP_SCHEMA = "skin-map/1"
BODY_VERTICES = meshio.BODY_VERTICES
SIDES = {".L": "_left", ".R": "_right"}                            # MakeHuman's .R bones lie on the body's right (+z in the workbench frame)
TRUNK = ("pelvis", "abdomen", "thorax")                            # the spine rule's bodies, bottom to top


class SkinError(ValueError):
    pass


# ---- the bone map (T2) ---------------------------------------------------------------------------------------------------------------------

def load_map(path=MAP) -> dict:
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if doc.get("schema") != MAP_SCHEMA:
        raise SkinError(f"{path}: schema is {doc.get('schema')!r}, not {MAP_SCHEMA}")
    return doc


def _entries(skin_map: dict) -> list:
    """[(bone, body)] in file order, with repeats: a midline body's bones as written, a bilateral body's stems once per side."""
    out = []
    for body, bones in (skin_map.get("midline") or {}).items():
        out += [(b, body) for b in bones]
    for body, stems in (skin_map.get("bilateral") or {}).items():
        out += [(f"{s}{suffix}", f"{body}{side}") for s in stems for suffix, side in SIDES.items()]
    return out


def bone_bodies(skin_map: dict) -> dict:
    """{bone: model body}. SkinError when a bone is listed twice."""
    out = {}
    for bone, body in _entries(skin_map):
        if bone in out:
            raise SkinError(f"{bone} is listed twice ({out[bone]} and {body})")
        out[bone] = body
    return out


def map_problems(skin_map: dict, weights: dict, bodies) -> list:
    """Every way the map fails G-A1, as sentences: a bone listed twice, a bone the weights file does not have, a body the model does not have,
    a bone with a weight on a body vertex that no body takes, a model body that takes no bone."""
    probs, seen = [], {}
    for bone, body in _entries(skin_map):
        if bone in seen:
            probs.append(f"{bone} is listed twice ({seen[bone]} and {body})")
            continue
        seen[bone] = body
        if bone not in weights:
            probs.append(f"{bone} ({body}) is not a bone of the weights file")
        if body not in bodies:
            probs.append(f"{body} (for {bone}) is not a body of the model")
    for bone, pairs in sorted(weights.items()):
        if bone not in seen and any(v < BODY_VERTICES for v, _ in pairs):
            probs.append(f"{bone} weights body vertices and no body takes it")
    taken = set(seen.values())
    probs += [f"{b} takes no bone" for b in bodies if b not in taken]
    return probs


def model_bodies(path=MODEL) -> list:
    """The model's body names in XML order, which is MuJoCo's body order after the world body."""
    return [b.get("name") for b in ET.parse(path).getroot().find("worldbody").iter("body")]


def workbench_mesh(path=MESH) -> np.ndarray:
    V, _ = meshio.read_obj(path)
    if len(V) != BODY_VERTICES:
        raise SkinError(f"{path}: {len(V)} vertices, not {BODY_VERTICES}")
    return V


def joint_points(path=PARAMS) -> dict:
    """{point: {"mesh": [x, y, z], "zp": [x, y, z]}} in the workbench frame (mm, x anterior, y up, z right) for the nine joint centres params.json
    holds in both postures; a bilateral point also carries "mesh_l" (the right mirrored about the mesh's midline, z -> -z) and "zp_l"."""
    p = {q["name"]: q["value"] for q in json.loads(Path(path).read_text(encoding="utf-8"))["parameters"]}

    def pt(n):
        return np.array([p[f"{n}_x"], p[f"{n}_y"], p[f"{n}_z"]], float)

    out = {}
    for n in ("ljc", "tjc", "cjc", "hjc", "kjc", "ajc", "sjc", "ejc", "wjc"):
        out[n] = {"mesh": pt(n), "zp": pt(f"zp_{n}")}
        if f"zp_{n}_l_x" in p:
            out[n]["mesh_l"] = pt(n) * np.array([1.0, 1.0, -1.0])
            out[n]["zp_l"] = pt(f"zp_{n}_l")
    return out


def spine_placement(weights: dict, V_wb: np.ndarray, points: dict) -> dict:
    """T2's spine rule: {spine bone: {"centroid_mm", "body"}}, the body that holds the bone's weighted centroid on the workbench mesh in the
    mesh's posture (below LJC pelvis, LJC to TJC abdomen, above TJC thorax; heights are y)."""
    ljc, tjc = points["ljc"]["mesh"][1], points["tjc"]["mesh"][1]
    out = {}
    for bone in sorted(b for b in weights if b.startswith("spine")):
        pairs = np.array([q for q in weights[bone] if q[0] < BODY_VERTICES], float)
        idx, w = pairs[:, 0].astype(int), pairs[:, 1]
        y = float((V_wb[idx, 1] * w).sum() / w.sum())
        out[bone] = {"centroid_mm": round(y, 3), "body": TRUNK[0] if y < ljc else TRUNK[1] if y < tjc else TRUNK[2]}
    return out
