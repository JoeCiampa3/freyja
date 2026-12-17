"""The body skin (body mesh brief 1): the MakeHuman v3 body skinned to the model for the sim pane.

MakeHuman's rig weights (data/makehuman/default_weights.mhw) are summed per model body through the bone map (data/makehuman/skin_map.yaml).
The mesh is baked from its posture into the model's zero pose by one rest map per body, built from the joint centres that
cad/workbench/params.json holds in both postures. The result, sim/models/freyja_skin.json (`body-skin/1`), is what the sim pane skins on
MuJoCo's body poses. Display only: nothing here enters the model or a result. Imports no mujoco.

The spine split (spine-model brief 1, T2; the section at the end) binds the same weights, in the mesh's own posture, to the fitted vertebrae
T1 .. L5 and the pelvis for the spine model: data/skeleton/spine_skin.json (`spine-skin/1`), written by `fy skeleton spine-model`.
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


# ---- the rest bake (T3) --------------------------------------------------------------------------------------------------------------------

def to_model_m(points_wb_mm) -> np.ndarray:
    """Workbench frame (ISB axes, mm) -> the model's world axes (x anterior, y left, z up), m: the turn tools/cad/workbench.to_isb undoes,
    through envelope.registry, the one copy of it. The origin is not moved."""
    from . import registry
    return registry.isb_to_segment(points_wb_mm) / 1000.0


def _turn(a_mesh, a_zp) -> np.ndarray:
    """The rotation taking the unit axis a_mesh onto a_zp that keeps anterior as adr-0042 D4 does (arms.rotation_to_frame): both axes are taken
    to straight down with the mesh's +x kept anterior, and the two turns are composed. An axis that points up (the trunk's) is reversed first,
    for both, so the shortest arc never passes through its singular half turn."""
    from .arms import rotation_to_frame
    a_mesh, a_zp = np.asarray(a_mesh, float), np.asarray(a_zp, float)
    if a_zp[2] > 0:
        a_mesh, a_zp = -a_mesh, -a_zp
    return rotation_to_frame(a_zp).T @ rotation_to_frame(a_mesh)


class RestMap:
    """mesh's posture -> zero pose for one body: v -> P_zp + S(R (v - P_mesh)), S stretching by k along the unit zero-pose axis."""

    def __init__(self, p_mesh, p_zp, R, k=1.0, axis=(0.0, 0.0, 1.0)):
        self.p_mesh, self.p_zp, self.R, self.k = np.asarray(p_mesh, float), np.asarray(p_zp, float), np.asarray(R, float), float(k)
        self.axis = np.asarray(axis, float) / np.linalg.norm(axis)

    def apply(self, V) -> np.ndarray:
        W = (np.atleast_2d(V) - self.p_mesh) @ self.R.T
        W = W + (self.k - 1.0) * np.outer(W @ self.axis, self.axis)
        return W + self.p_zp


def _segment(p_m, d_m, p_z, d_z) -> RestMap:
    am, az = d_m - p_m, d_z - p_z
    return RestMap(p_m, p_z, _turn(am / np.linalg.norm(am), az / np.linalg.norm(az)), np.linalg.norm(az) / np.linalg.norm(am), az)


def _kabsch(A, B):
    """(R, centroid A, centroid B, the largest residual): the rigid fit of the rows of A onto those of B."""
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1.0, 1.0, d]) @ U.T
    return R, ca, cb, float(np.linalg.norm((A - ca) @ R.T + cb - B, axis=1).max())


class ShoulderRamp:
    """The thorax's map plus a lateral ramp (Joe, 2026-12-16, memo 127): v -> base(v) + s(v) delta_side, where s is the vertex's distance from
    the midline in the mesh's posture over its side's SJC's, clamped to [0, 1], and delta_side is what takes the base map's image of the sculpt
    SJC onto the model's. Zero on the midline (TJC and CJC stay exact), full at each SJC (G-A4 holds there too). The size of delta is the
    sculpt-against-model shoulder mismatch, reported in the skin file for Joe's audit of the sheet and the model."""

    def __init__(self, base: RestMap, sjc_y: dict, delta: dict):
        self.base, self.sjc_y, self.delta = base, sjc_y, delta       # sjc_y: {"right": y < 0, "left": y > 0}, m; delta: {"right", "left"}, m
        self.R = base.R

    def apply(self, V) -> np.ndarray:
        V = np.atleast_2d(V)
        out = self.base.apply(V)
        y = V[:, 1]
        for side, sign in (("right", -1.0), ("left", 1.0)):
            s = np.clip(sign * y / abs(self.sjc_y[side]), 0.0, 1.0)
            out = out + s[:, None] * self.delta[side]
        return out


def rest_maps(points: dict, shoulder_ramp: bool = True) -> dict:
    """{model body: RestMap} in the model's world frame (m), T3's rules: the segments by their proximal and distal joints, stretched to the zero
    pose's length; the pelvis by the rigid fit of LJC and both HJCs; head_and_neck by the thorax's turn about CJC, the hand by the forearm's
    about WJC, neither stretched; the foot and the toe by the translation taking AJC home, so the sole stays where the sculpt stands it. The
    thorax carries the shoulder ramp (`ShoulderRamp`) unless `shoulder_ramp` is False."""
    P = {n: {k: to_model_m(v)[0] for k, v in d.items()} for n, d in points.items()}
    maps = {}
    R, ca, cb, _ = _kabsch(np.array([P["ljc"]["mesh"], P["hjc"]["mesh"], P["hjc"]["mesh_l"]]), np.array([P["ljc"]["zp"], P["hjc"]["zp"], P["hjc"]["zp_l"]]))
    maps["pelvis"] = RestMap(ca, cb, R)
    maps["abdomen"] = _segment(P["ljc"]["mesh"], P["tjc"]["mesh"], P["ljc"]["zp"], P["tjc"]["zp"])
    maps["thorax"] = _segment(P["tjc"]["mesh"], P["cjc"]["mesh"], P["tjc"]["zp"], P["cjc"]["zp"])
    if shoulder_ramp:
        sjc = {"right": (P["sjc"]["mesh"], P["sjc"]["zp"]), "left": (P["sjc"]["mesh_l"], P["sjc"]["zp_l"])}
        delta = {s: z - maps["thorax"].apply(m)[0] for s, (m, z) in sjc.items()}
        maps["thorax"] = ShoulderRamp(maps["thorax"], {s: m[1] for s, (m, _) in sjc.items()}, delta)
    maps["head_and_neck"] = RestMap(P["cjc"]["mesh"], P["cjc"]["zp"], maps["thorax"].R)
    for side, m, z in (("_right", "mesh", "zp"), ("_left", "mesh_l", "zp_l")):
        j = {n: (P[n][m], P[n][z]) for n in ("hjc", "kjc", "ajc", "sjc", "ejc", "wjc")}
        maps["thigh" + side] = _segment(j["hjc"][0], j["kjc"][0], j["hjc"][1], j["kjc"][1])
        maps["shank" + side] = _segment(j["kjc"][0], j["ajc"][0], j["kjc"][1], j["ajc"][1])
        maps["foot" + side] = RestMap(j["ajc"][0], j["ajc"][1], np.eye(3))
        maps["toe" + side] = RestMap(j["ajc"][0], j["ajc"][1], np.eye(3))
        maps["upper_arm" + side] = _segment(j["sjc"][0], j["ejc"][0], j["sjc"][1], j["ejc"][1])
        maps["forearm" + side] = _segment(j["ejc"][0], j["wjc"][0], j["ejc"][1], j["wjc"][1])
        maps["hand" + side] = RestMap(j["wjc"][0], j["wjc"][1], maps["forearm" + side].R)
    return maps


def pelvis_residual_mm(points: dict) -> float:
    P = {n: {k: to_model_m(v)[0] for k, v in d.items()} for n, d in points.items()}
    return 1000.0 * _kabsch(np.array([P["ljc"]["mesh"], P["hjc"]["mesh"], P["hjc"]["mesh_l"]]), np.array([P["ljc"]["zp"], P["hjc"]["zp"], P["hjc"]["zp_l"]]))[3]


def body_origins(path=MODEL) -> list:
    """[(body, world position at q = 0 in m)] in MuJoCo's body order. The model's bodies carry no rotation (CONVENTIONS section 3), so a body's
    world pose at q = 0 is the sum of its chain's `pos` and the identity; a body that carries an orientation is refused."""
    out = []

    def walk(el, origin):
        for b in el.findall("body"):
            if any(b.get(a) is not None for a in ("quat", "euler", "axisangle", "xyaxes", "zaxis")):
                raise SkinError(f"{path}: body {b.get('name')!r} carries an orientation; the skin's binds assume unrotated bodies")
            o = origin + np.array([float(x) for x in (b.get("pos") or "0 0 0").split()])
            out.append((b.get("name"), o))
            walk(b, o)

    walk(ET.parse(path).getroot().find("worldbody"), np.zeros(3))
    return out


# ---- the skin file (T3) --------------------------------------------------------------------------------------------------------------------

SCHEMA = "body-skin/1"
OUT = REPO / "sim/models/freyja_skin.json"
INFLUENCES = 4                                                     # decision 4: at most four per vertex
ROUND_M = 6                                                        # rest positions to 1e-6 m (0.001 mm)
ROUND_W = 6                                                        # weights to 1e-6
RAW_SUM_BAND = 1e-3                                                # the brief's band for a weight sum before normalisation (memo 127: the file misses it)
RAW_SUM_EPS = 1e-9                                                 # the file's weights have 3 decimals, so many sums land exactly on 1 +- 1e-3; this keeps
                                                                   # the count from depending on the order of addition


def _rel(p) -> str:
    return Path(p).resolve().relative_to(REPO).as_posix()


def _sha12(p) -> str:
    import hashlib
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def body_weights(weights: dict, b2b: dict, bodies: list):
    """(W, helper entries dropped): W[v, b] is the sum of the weights of body b's bones on body vertex v."""
    col = {b: i for i, b in enumerate(bodies)}
    W, dropped = np.zeros((BODY_VERTICES, len(bodies))), 0
    for bone, pairs in weights.items():
        a = np.array(pairs, float)
        body = a[a[:, 0] < BODY_VERTICES]
        dropped += len(a) - len(body)
        if len(body) and bone in b2b:
            np.add.at(W[:, col[b2b[bone]]], body[:, 0].astype(int), body[:, 1])
    return W, dropped


def cap_influences(W: np.ndarray, k: int = INFLUENCES):
    """(index (n, k), weight (n, k), report): each vertex's k largest body weights (ties to the lower body index), renormalised, rounded to
    ROUND_W with the remainder on the largest, so that a vertex's weights sum to 1 to that rounding; unused slots carry index 0 weight 0."""
    order = np.lexsort((np.broadcast_to(np.arange(W.shape[1]), W.shape), -W), axis=1)[:, :k]
    top = np.take_along_axis(W, order, 1)
    total = W.sum(1)
    kept = top.sum(1)
    w = top / kept[:, None]
    w = np.round(w, ROUND_W)
    w[:, 0] = np.round(1.0 - w[:, 1:].sum(1), ROUND_W)
    idx = np.where(w > 0, order, 0)
    w = np.where(w > 0, w, 0.0)
    rest = W.copy()
    np.put_along_axis(rest, order, 0.0, 1)
    rep = {"vertices_capped": int(((W > 0).sum(1) > k).sum()), "largest_weight_dropped": round(float((rest.max(1) / total).max()), 6),
           "raw_sum_min": round(float(total.min()), 6), "raw_sum_max": round(float(total.max()), 6),
           "raw_sum_outside_1e-3": int((np.abs(total - 1.0) > RAW_SUM_BAND + RAW_SUM_EPS).sum())}
    return idx, w, rep


def _triangles(polys) -> list:
    out = []
    for f in polys:
        out += [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)]   # a quad 0-1-2 and 0-2-3; a triangle as it is
    return out


def _num(x, nd) -> float:
    return round(float(x), nd) + 0.0                                # + 0.0 turns a negated zero into 0


def build(root=REPO) -> dict:
    """The skin document (`body-skin/1`) from the five inputs; deterministic, no timestamps."""
    root = Path(root)
    paths = {"mesh": root / _rel(MESH), "params": root / _rel(PARAMS), "weights": root / _rel(WEIGHTS), "map": root / _rel(MAP), "model": root / _rel(MODEL)}
    skin_map = load_map(paths["map"])
    weights = json.loads(paths["weights"].read_text(encoding="utf-8"))["weights"]
    origins = body_origins(paths["model"])
    bodies = [n for n, _ in origins]
    probs = map_problems(skin_map, weights, bodies)
    if probs:
        raise SkinError("the bone map fails G-A1: " + "; ".join(probs))
    W, dropped = body_weights(weights, bone_bodies(skin_map), bodies)
    idx, w, rep = cap_influences(W)
    points = joint_points(paths["params"])
    maps = rest_maps(points)
    V_wb, polys = meshio.read_obj(paths["mesh"])
    if len(V_wb) != BODY_VERTICES:
        raise SkinError(f"{paths['mesh']}: {len(V_wb)} vertices, not {BODY_VERTICES}")
    V = to_model_m(V_wb)
    mapped = np.stack([maps[b].apply(V) for b in bodies], axis=1)  # (n, bodies, 3)
    rest = (np.take_along_axis(mapped, idx[:, :, None], 1) * w[:, :, None]).sum(1)
    rep.update({"helper_weight_entries_dropped": dropped, "pelvis_fit_residual_mm": round(pelvis_residual_mm(points), 6),
                "rest_lowest_z_mm": round(float(rest[:, 2].min()) * 1000.0, 3),
                "shoulder_ramp_mm": {s: [_num(c * 1000.0, 3) for c in d] for s, d in maps["thorax"].delta.items()}})
    import hashlib
    files = {_rel(MESH): paths["mesh"], _rel(PARAMS): paths["params"], _rel(WEIGHTS): paths["weights"], _rel(MAP): paths["map"], _rel(MODEL): paths["model"]}
    input_files = {k: _sha12(p) for k, p in sorted(files.items())}
    inputs = hashlib.sha256("".join(f"{k} {v}\n" for k, v in input_files.items()).encode()).hexdigest()[:12]
    return {
        "schema": SCHEMA, "generated_by": "tools/envelope/skin.py (fy envelope skin)", "inputs": f"sha256:{inputs}", "input_files": input_files,
        "model_sha256": hashlib.sha256(paths["model"].read_bytes()).hexdigest(),
        "frame": "the model's world frame at q = 0 (m; x anterior, y left, z up)",
        "bodies": [{"name": n, "bind_m": [_num(c, 9) for c in o]} for n, o in origins],
        "vertices": BODY_VERTICES,
        "rest_m": [_num(c, ROUND_M) for c in rest.ravel()],
        "triangles": [int(i) for t in _triangles(polys) for i in t],
        "skin_index": [int(i) for i in idx.ravel()],
        "skin_weight": [_num(x, ROUND_W) for x in w.ravel()],
        "report": rep,
    }


def dumps(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, separators=(",", ":")) + "\n"


def stale_inputs(doc: dict, root=REPO) -> list:
    """The inputs whose bytes no longer hash as the document recorded them, by path."""
    return sorted(k for k, v in doc["input_files"].items() if not (Path(root) / k).exists() or _sha12(Path(root) / k) != v)


def run(root=REPO, check=False, out=print) -> int:
    """`fy envelope skin [--check]`: write sim/models/freyja_skin.json, or with --check exit 1 naming the inputs that moved since it was built."""
    root = Path(root)
    target = root / _rel(OUT)
    if check:
        if not target.exists():
            out(f"fy envelope skin: {_rel(OUT)} is missing; run `fy envelope skin`")
            return 1
        moved = stale_inputs(json.loads(target.read_text(encoding="utf-8")), root)
        out(f"fy envelope skin: {_rel(OUT)} is stale: {', '.join(moved)} moved" if moved else f"fy envelope skin: {_rel(OUT)} is current")
        return 1 if moved else 0
    text = dumps(build(root))
    old = target.read_text(encoding="utf-8") if target.exists() else None
    if old != text:
        target.write_text(text, encoding="utf-8", newline="\n")
    doc = json.loads(text)
    r = doc["report"]
    out(f"skin: {doc['vertices']} vertices, {len(doc['triangles']) // 3} triangles, {len(doc['bodies'])} bodies; {r['vertices_capped']} vertices capped at "
        f"{INFLUENCES} influences (largest weight dropped {r['largest_weight_dropped']}); {_rel(OUT)} {'unchanged' if old == text else 'written'}")
    return 0


# ---- the spine split (spine-model brief 1, T2) ---------------------------------------------------------------------------------------------
#
# One weight set for the spine model's two variants (human and machine): the body mesh bound to the fitted vertebrae T1 .. L5 and the fixed
# pelvis, in the workbench frame and the sculpt posture (the fit's own), so there is no rest bake. Rules [design, fixed before any result]:
#   1. MakeHuman bones by the model body skin_map.yaml gives them: pelvis.L/R and the leg bodies ride the pelvis; head_and_neck and the arm
#      bodies ride T1; the spine bones (spine01 .. spine05) and breast are split along the spine; clavicle and shoulder01 ride T1.
#   2. The split along the spine: knots at the fitted vertebral body centres' heights (y) T1 .. L5 and the pelvis knot at the L5/S1 disc
#      centre's height; a vertex's spine weight goes to the two knots either side of its height, linearly; above T1 all T1, below the pelvis
#      knot all pelvis.
#   3. The ribcage: a vertex whose nearest fitted bone vertex is a rib, a costal cartilage or the sternum is on the ribcage. Its thorax-body
#      weights (spine01 .. 03, breast, clavicle, shoulder01) go to that rib's thoracic vertebra (rib k -> Tk; cartilage k -> rib k; sternum
#      -> the rib of the cartilage nearest the vertex); its other weights follow rules 1 and 2.
#   4. Then MakeHuman's raw sums are renormalised and capped at four influences (cap_influences, the body skin's own rule).

SPINE_SCHEMA = "spine-skin/1"
SPINE_OUT = REPO / "data/skeleton/spine_skin.json"
SPINE_MODEL = REPO / "data/skeleton/spine_model.json"
BONE_MESHES = [REPO / "cad/workbench/mesh/ribcage" / f"freyja-ribcage-{n}.obj" for n in ("spine", "ribs", "cartilage", "sternum", "girdle")] + \
              [REPO / "cad/workbench/mesh/skeleton" / f"freyja-skeleton-{n}.obj" for n in ("lumbar", "pelvis", "femurs")]
ORDINALS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
T1_BODIES = ("head_and_neck", "upper_arm", "forearm", "hand")
PELVIS_BODIES = ("pelvis", "thigh", "shank", "foot", "toe")
SPLIT_BONES = ("spine01", "spine02", "spine03", "spine04", "spine05", "breast")
CAGE_BONES = ("spine01", "spine02", "spine03", "breast", "clavicle", "shoulder01")


def _stem(bone: str) -> str:
    return bone[:-2] if bone.endswith((".L", ".R")) else bone


def read_objects(path) -> dict:
    """{object name: vertices (n, 3)} of a named-object OBJ (the fitted bone meshes)."""
    V, cur, groups = [], None, {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            V.append([float(t) for t in line.split()[1:4]])
            groups.setdefault(cur, []).append(len(V) - 1)
        elif line.startswith("o "):
            cur = line[2:].strip()
    V = np.asarray(V, float)
    return {k: V[i] for k, i in groups.items() if k is not None}


def bone_class(name: str):
    """('rib', k) for a rib, ('cartilage', k) for a costal cartilage, ('sternum', None), else ('other', None)."""
    words = name.split("_")
    if name.endswith("_rib") and words[1] in ORDINALS:
        return "rib", ORDINALS.index(words[1]) + 1
    if name.endswith("_costal_cartilage") and words[1] in ORDINALS:
        return "cartilage", ORDINALS.index(words[1]) + 1
    if name in ("manubrium", "body_of_sternum", "xiphoid_process"):
        return "sternum", None
    return "other", None


def cage_levels(V: np.ndarray, paths=None) -> np.ndarray:
    """Per vertex the thoracic level k (1 .. 12) whose rib it lies over (rule 3), or 0 when its nearest fitted bone vertex is not on the
    ribcage."""
    from scipy.spatial import cKDTree
    pts, cls, num = [], [], []
    for p in (paths or BONE_MESHES):
        for name, P in read_objects(p).items():
            c, k = bone_class(name)
            pts.append(P)
            cls += [c] * len(P)
            num += [k or 0] * len(P)
    P = np.vstack(pts)
    cls, num = np.array(cls), np.array(num)
    _, j = cKDTree(P).query(V)
    out = np.where(np.isin(cls[j], ("rib", "cartilage")), num[j], 0)
    st = cls[j] == "sternum"
    if st.any():
        cart = cls == "cartilage"
        _, jc = cKDTree(P[cart]).query(V[st])
        out[st] = num[cart][jc]
    return out


def curve_split(y: np.ndarray, knots_y: np.ndarray):
    """(i0, i1, w1) for heights y against knots ordered top (index 0) to bottom with heights falling: the weight 1 - w1 goes to knot i0 and
    w1 to knot i1 = i0 + 1; above the top knot all on 0, below the last all on the last."""
    ky = np.asarray(knots_y, float)
    assert np.all(np.diff(ky) < 0), "knots must fall from top to bottom"
    y = np.asarray(y, float)
    i0 = np.clip(np.searchsorted(-ky, -y, side="right") - 1, 0, len(ky) - 2)
    w1 = np.clip((ky[i0] - y) / (ky[i0] - ky[i0 + 1]), 0.0, 1.0)
    return i0, i0 + 1, w1


def spine_bone_weights(weights: dict, b2b: dict, V: np.ndarray, model: dict, cage: np.ndarray):
    """(W (n, bones), bone names): rules 1 to 3 on the raw MakeHuman weights (body vertices only)."""
    names = [v["name"] for v in model["vertebrae"]] + [model["base"]]
    col = {b: i for i, b in enumerate(names)}
    lv = {L["name"]: L for L in model["levels"]}
    knots = np.array([v["body_centre_mm"][1] for v in model["vertebrae"]] + [lv["L5/S1"]["centre_mm"][1]])
    i0, i1, w1 = curve_split(V[:, 1], knots)
    W = np.zeros((len(V), len(names)))
    for bone, pairs in weights.items():
        if bone not in b2b:
            continue
        a = np.array(pairs, float)
        a = a[a[:, 0] < len(V)]
        if not len(a):
            continue
        v, w = a[:, 0].astype(int), a[:, 1]
        stem, body = _stem(bone), b2b[bone]
        on_cage = (cage[v] > 0) & (stem in CAGE_BONES)
        if on_cage.any():
            np.add.at(W, (v[on_cage], cage[v[on_cage]] - 1), w[on_cage])
        v, w = v[~on_cage], w[~on_cage]
        if stem in SPLIT_BONES:
            np.add.at(W, (v, i0[v]), w * (1.0 - w1[v]))
            np.add.at(W, (v, i1[v]), w * w1[v])
        elif stem in ("clavicle", "shoulder01") or body.startswith(T1_BODIES):
            np.add.at(W, (v, col["T1"]), w)
        elif body.startswith(PELVIS_BODIES):
            np.add.at(W, (v, col[model["base"]]), w)
        else:
            raise SkinError(f"spine split: no rule for {bone} ({body})")
    return W, names


def build_spine(root=REPO) -> dict:
    """The spine skin document (`spine-skin/1`): per body vertex up to four (bone, weight) pairs over T1 .. L5 and the pelvis. No vertices."""
    import hashlib
    root = Path(root)
    p = {"mesh": root / _rel(MESH), "weights": root / _rel(WEIGHTS), "map": root / _rel(MAP), "model": root / _rel(SPINE_MODEL)}
    bones = [root / _rel(b) for b in BONE_MESHES]
    weights = json.loads(p["weights"].read_text(encoding="utf-8"))["weights"]
    model = json.loads(p["model"].read_text(encoding="utf-8"))
    V = workbench_mesh(p["mesh"])
    cage = cage_levels(V, bones)
    W, names = spine_bone_weights(weights, bone_bodies(load_map(p["map"])), V, model, cage)
    idx, w, rep = cap_influences(W)
    rep["vertices_on_ribcage"] = int((cage > 0).sum())
    rep["vertices_per_bone_dominant"] = {n: int((np.argmax(W, 1) == i).sum()) for i, n in enumerate(names)}
    files = {_rel(f): f for f in [p["mesh"], p["weights"], p["map"], p["model"]] + bones}
    input_files = {k: _sha12(f) for k, f in sorted(files.items())}
    inputs = hashlib.sha256("".join(f"{k} {v}\n" for k, v in input_files.items()).encode()).hexdigest()[:12]
    return {"schema": SPINE_SCHEMA, "generated_by": "tools/envelope/skin.py (fy skeleton spine-model)", "inputs": f"sha256:{inputs}",
            "input_files": input_files, "frame": "CAD workbench, mm, the sculpt posture (bind pose = rest, no bake)",
            "bones": names, "vertices": len(V), "influences": INFLUENCES,
            "skin_index": [int(i) for i in idx.ravel()], "skin_weight": [_num(x, ROUND_W) for x in w.ravel()], "report": rep}


def spine_lbs(rest: np.ndarray, index: np.ndarray, weight: np.ndarray, X: list) -> np.ndarray:
    """Linear blend skinning in the bind pose's frame: rest (n, 3) mm, index/weight (n, k), X the 4x4 of each bone in the file's order."""
    A = np.stack([np.asarray(x, float)[:3, :3] for x in X])
    t = np.stack([np.asarray(x, float)[:3, 3] for x in X])
    out = np.zeros_like(np.asarray(rest, float))
    for j in range(index.shape[1]):
        b = index[:, j]
        out += weight[:, j, None] * (np.einsum("nij,nj->ni", A[b], rest) + t[b])
    return out


def run_spine(root=REPO, check=False, out=print) -> int:
    """`fy skeleton spine-model` calls this after the spine model: write data/skeleton/spine_skin.json, or with --check name the inputs that
    moved or are absent."""
    root = Path(root)
    rel = _rel(SPINE_OUT)
    target = root / rel
    if check:
        import sys
        sys.path.insert(0, str(root / "tools"))
        from skeleton import spine_model
        return spine_model.check_file(rel, "spine-model", root, out)
    text = dumps(build_spine(root))
    old = target.read_text(encoding="utf-8") if target.exists() else None
    if old != text:
        target.write_text(text, encoding="utf-8", newline="\n")
    r = json.loads(text)["report"]
    out(f"spine skin: {BODY_VERTICES} vertices over {len(json.loads(text)['bones'])} bones, {r['vertices_on_ribcage']} on the ribcage, "
        f"{r['vertices_capped']} capped at {INFLUENCES} influences; {rel} {'unchanged' if old == text else 'written'}")
    return 0
