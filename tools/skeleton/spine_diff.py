"""The pose table (spine-model brief 1, T4): the human and the machine posed alike, and how far the skin differs.

`fy skeleton spine-diff` writes `data/skeleton/spine_diff.json` (`spine-diff/4`). Per pose: both variants' per-level angles (or the human's
refusal), the machine's reach, and the gates' numbers:
  G6  skin displacement machine against human, max and p95 per region (back, waist sides, front); the chest-top difference (T1's body
      centre); the sideways step in the spinous row at T8/9 (change of the T8 tip's offset from the T9 tip along T9's ml axis). Beside it,
      the machine against the machine with ideal sharing (round 3's moving_column shares over the same nine pivots at the machine's own
      totals: the 2D page's overlay), which isolates the no-springs redistribution from the rigid block.
  G7  overlap of neighbouring vertebrae and of the 6905 housing marker with the bones, mm3 by 0.5 mm voxels (report only).
Every machine number comes once per spring set (spine_machine.SETS, round 3's presets; memo 130, Joe's decision 2): the pose's own keys are
the default set, 'off' (stops only, the brief's machine); `springs` holds 'stock', 'couple' and 'ring', each with the same keys
(`spine-diff/2`; the human is computed once per pose).
Shape (`spine-diff/3`, memo 130c, Joe's question of 2026-12-18; spine_shape.py holds the measures and their rules): every set, and `ideal`
(the machine with ideal sharing at the default set's totals, which every set reaches alike: the rigid T1-T8 block's cost alone), carries
`surface` (nearest point on the other's trunk surface, both ways), `matched_chest` (the whole machine moved by the least-squares rigid fit
of its thorax skin onto the human's, then the vertex metric and the surface distance again, and the transform by name) and `silhouette`
(the trunk's outline from the side and from behind, the largest gap along the back and along the flanks). memo 130's and 130b's keys
and numbers are unchanged.
Hips (`spine-diff/4`, memo 130d, Joe's ask of 2026-12-18; spine_hips.py holds the rules): `hips`, the pelvis turned about the hip axis with
the thighs fixed, for six forward and back poses under three settings (off, the human rhythm, the machine matching the chest); every key
above is unchanged.
Regions [design, fixed before results]: the measured set is the vertices whose largest memo-127 body weight is the abdomen's or the thorax's;
back = behind the coronal surface through the level centres (machine pivot centres at T9/10 .. L5/S1, disc centres above; x interpolated
in height), front = the rest; waist sides = the measured vertices between the L5/S1 and T12/L1 centres' heights within 45 deg of the
side line (45 to 135 deg from straight ahead), taken out of back and front. The skin is linear blend skinning of the workbench body mesh
with `spine_skin.json`'s weights: display and measurement only.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

from . import spine_machine as smc
from . import spine_model as sm
from . import spine_hips as hps
from . import spine_shape as shp

OUT = "data/skeleton/spine_diff.json"
SCHEMA = "spine-diff/4"
SKIN = "data/skeleton/spine_skin.json"
BODY = "cad/workbench/mesh/freyja-body-v4-workbench.obj"
SKIN_MAP = "data/makehuman/skin_map.yaml"
WEIGHTS = "data/makehuman/default_weights.mhw"
MODEL_XML = "sim/models/freyja.xml"
VOXEL_MM = 0.5
DISPLAY_MM = 3.0           # the brief's display threshold on the back, not a gate
WAIST_SECTOR = (45.0, 135.0)


# ------------------------------------------------------------------------------------------------------------------------- poses

def poses(model: dict, root=sm.REPO) -> list:
    """The brief's pose table: [{name, total {fe, lb, ar}, loads {axis: M} or None, source}]."""
    out = [{"name": "upright", "total": {}, "source": "zero total"}]
    out += [{"name": f"forward {a:g}", "total": {"fe": a}} for a in (20.0, 40.0, 60.0)]
    out += [{"name": "extension 15", "total": {"fe": -15.0}}]
    for a in (15.0, 30.0):
        out += [{"name": f"side {a:g} right", "total": {"lb": a}}, {"name": f"side {a:g} left", "total": {"lb": -a}}]
    for a in (10.0, 20.0, model["machine"]["twist"]["range_each_way_deg"]):
        out += [{"name": f"twist {a:g} left", "total": {"ar": a}}, {"name": f"twist {a:g} right", "total": {"ar": -a}}]
    holds = {h["label"]: h for h in smc.hold_cases(root)}
    flex = model["machine"]["stop_sums_deg"]["flex"]
    for lab in ("hang lean 30", "hang lean 60", "side lean 45", "reach lean 30"):
        h = holds[lab]
        out.append({"name": lab, "total": {"fe": h["frac"] * flex}, "loads": {"fe": h["M"]},
                    "source": f"round 3 hold (springlib.hold_cases): {h['frac']:.4f} of the V1 forward range, its own moment profile"})
    rom = json.loads((Path(root) / sm.ROM).read_text(encoding="utf-8"))
    reg = rom["walking"]["in_vivo"]["regions"]
    w = {ax: reg["lower_thoracic"][ax]["each_way_if_symmetric_deg"] + reg["lumbar"][ax]["each_way_if_symmetric_deg"] for ax in ("fe", "lb", "ar")}
    out.append({"name": "walking peak", "total": {"fe": w["fe"], "lb": w["lb"], "ar": w["ar"]},
                "source": "rom.json walking.in_vivo (Crosbie 1997): lower thoracic + lumbar each way if symmetric, all three at once [design]"})
    for p in out:
        p.setdefault("loads", None)
        p.setdefault("source", "the brief's pose table")
    return out


# ------------------------------------------------------------------------------------------------------------------------- skin

def _skin_module(root):
    """tools/envelope/skin.py (the skin build and its linear blend skinning, spine_lbs)."""
    p = str(Path(root) / "tools")
    if p not in sys.path:
        sys.path.insert(0, p)
    from envelope import skin as sk
    return sk


def transforms(bones: list, X: dict) -> list:
    """The bone transforms in the skin file's bone order."""
    return [X[n] for n in bones]


def _around(model: dict, rest: np.ndarray) -> tuple:
    """(x of the coronal surface through the level centres at each vertex's height, the vertex's angle from straight ahead about the level
    centre line at its height, deg)."""
    lv = model["levels"]
    cen = np.array([L["machine"]["pivot_mm"] if L["machine"]["kind"] == "pivot" else L["centre_mm"] for L in lv])
    order = np.argsort(cen[:, 1])
    y, x, z = cen[order, 1], cen[order, 0], cen[order, 2]
    xp = np.interp(rest[:, 1], y, x)
    zp = np.interp(rest[:, 1], y, z)
    return xp, np.degrees(np.abs(np.arctan2(rest[:, 2] - zp, rest[:, 0] - xp)))


def regions(model: dict, rest: np.ndarray, measured: np.ndarray) -> dict:
    """{back, waist, front}: boolean masks over the rest vertices (the rule in the module docstring)."""
    lv = model["levels"]
    xp, ang = _around(model, rest)
    by = {L["name"]: L["centre_mm"][1] for L in lv}
    band = (rest[:, 1] >= by["L5/S1"]) & (rest[:, 1] <= by["T12/L1"])
    waist = measured & band & (ang >= WAIST_SECTOR[0]) & (ang <= WAIST_SECTOR[1])
    back = measured & (rest[:, 0] < xp) & ~waist
    front = measured & (rest[:, 0] >= xp) & ~waist
    return {"back": back, "waist": waist, "front": front}


def flank(model: dict, rest: np.ndarray, measured: np.ndarray) -> np.ndarray:
    """The flank sector (memo 130c): measured vertices in the waist's sector, 45 to 135 deg from straight ahead, at any height (the
    silhouette from behind measures it below the armpit, spine_shape.Trunk)."""
    _, ang = _around(model, rest)
    return measured & (ang >= WAIST_SECTOR[0]) & (ang <= WAIST_SECTOR[1])


def displacement(A: np.ndarray, B: np.ndarray, masks: dict) -> dict:
    """{region: {max_mm, p95_mm, vertices}} of |A - B| per vertex."""
    d = np.linalg.norm(A - B, axis=1)
    out = {}
    for k, m in masks.items():
        out[k] = {"max_mm": float(d[m].max()) if m.any() else 0.0, "p95_mm": float(np.percentile(d[m], 95)) if m.any() else 0.0,
                  "vertices": int(m.sum())}
    return out


def spinous_step(model: dict, X: dict, level: str = sm.TWIST_LEVEL) -> float:
    """Change from rest of the upper vertebra's spinous tip offset from the lower's, along the lower's posed ml axis (mm; + = right)."""
    up, lo = sm.upper_lower(level)
    tips = {v["name"]: np.array(v["spinous_tip_mm"]) for v in model["vertebrae"]}
    ml = np.array(next(L for L in model["levels"] if L["name"] == level)["frame"]["ml"])
    rest = (tips[up] - tips[lo]) @ ml
    now = (sm.apply(X[up], tips[up][None])[0] - sm.apply(X[lo], tips[lo][None])[0]) @ (X[lo][:3, :3] @ ml)
    return float(now - rest)


def chest_top(model: dict, X: dict) -> np.ndarray:
    c = np.array(model["vertebrae"][0]["body_centre_mm"])
    return sm.apply(X["T1"], c[None])[0]


def g6(model: dict, Xa: dict, Xb: dict, Va: np.ndarray, Vb: np.ndarray, masks: dict) -> dict:
    """The G6 numbers of pose a against pose b: skin displacement per region, the chest-top difference (T1's body centre) and the change in
    the T8/9 spinous step (a's minus b's)."""
    ca, cb = chest_top(model, Xa), chest_top(model, Xb)
    return {"skin": displacement(Va, Vb, masks), "chest_top_mm": float(np.linalg.norm(ca - cb)), "chest_top_vector_mm": ca - cb,
            "spinous_step_t8_t9_mm": spinous_step(model, Xa) - spinous_step(model, Xb)}


# ------------------------------------------------------------------------------------------------------------------------- voxels (G7)

class Solids:
    """Each vertebra T1 .. L5 and the pelvis voxelised once at rest (0.5 mm, meshlib.voxelize's majority ray parity, read-only import)."""

    def __init__(self, root=sm.REPO):
        _, _, _, ml = sm.r3_import(root)
        root = Path(root)
        spine = ml.read_obj(root / "cad/workbench/mesh/ribcage/freyja-ribcage-spine.obj")
        spine.update(ml.read_obj(root / "cad/workbench/mesh/skeleton/freyja-skeleton-lumbar.obj"))
        pel = ml.read_obj(root / "cad/workbench/mesh/skeleton/freyja-skeleton-pelvis.obj")
        meshes = {}
        for v in sm.VERTEBRAE:
            n = int(v[1:])
            key = f"{ORD[n - 1]}_{'thoracic' if v[0] == 'T' else 'lumbar'}_vertebra"
            meshes[v] = spine[key]
        meshes[sm.BASE] = pel[SACRUM]                    # the L5-pelvis overlap is at the sacrum; the hip bones are not voxelised
        self.grid, self.centres = {}, {}
        for k, (V, F) in meshes.items():
            i0 = np.floor(V.min(0) / VOXEL_MM).astype(int) - 2
            i1 = np.ceil(V.max(0) / VOXEL_MM).astype(int) + 2
            occ = ml.voxelize(V, F, i0 * VOXEL_MM, tuple(i1 - i0), VOXEL_MM)
            self.grid[k] = (i0, occ)
            self.centres[k] = (np.argwhere(occ) + i0 + 0.5) * VOXEL_MM

    def inside(self, bone: str, P: np.ndarray) -> np.ndarray:
        i0, occ = self.grid[bone]
        idx = np.floor(P / VOXEL_MM).astype(int) - i0
        ok = np.all((idx >= 0) & (idx < np.array(occ.shape)), axis=1)
        out = np.zeros(len(P), bool)
        j = idx[ok]
        out[ok] = occ[j[:, 0], j[:, 1], j[:, 2]]
        return out

    def neighbour_overlap(self, X: dict) -> dict:
        """{'U-L': mm3}: the upper bone's voxel centres taken into the lower's rest frame and counted inside the lower."""
        out = {}
        for level in sm.LEVELS:
            up, lo = sm.upper_lower(level)
            rel = np.linalg.inv(X[lo]) @ X[up]
            out[f"{up}-{lo}"] = float(self.inside(lo, sm.apply(rel, self.centres[up])).sum() * VOXEL_MM ** 3)
        return out

    def marker_overlap(self, X: dict, marker: dict) -> dict:
        """{bone: mm3} of each bone's posed voxels inside the posed housing marker (upper parts ride T8, the shaft T9), nonzero only."""
        out = {}
        for bone, C in self.centres.items():
            P = sm.apply(X[bone], C)
            hit = np.zeros(len(P), bool)
            for p in marker["parts"]:
                Xp = X[marker["upper"]] if p["piece"] == "upper" else X[marker["lower"]]
                O = sm.apply(Xp, np.array(marker["O"])[None])[0]
                u = Xp[:3, :3] @ np.array(marker["u"])
                d = P - O
                s = d @ u
                r = np.linalg.norm(d - np.outer(s, u), axis=1)
                hit |= (s >= p["s0"]) & (s <= p["s1"]) & (r >= p["r_in"]) & (r <= p["r_out"])
            v = float(hit.sum() * VOXEL_MM ** 3)
            if v:
                out[bone] = v
        return out


SACRUM = "sacrum_(NIH_3D_female)"
ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]


# ------------------------------------------------------------------------------------------------------------------------- the housing (G7b)

MESH_DIRS = ["cad/workbench/mesh/ribcage", "cad/workbench/mesh/skeleton", "cad/workbench/mesh"]
OPTION_6805 = "B1-6805x2-s45"
OPTION_6905 = "B1-6905x2-s45"
G7B_RIBS = [f"{s}{k}" for k in (9, 10, 11, 12) for s in ("L", "R")]


ROUND_3_BODY = "freyja-body-v3-workbench.obj"         # the name twist_fit asks for


class _MeshDir:
    """Stands in for twist_fit.MESH (round 3's gitignored inputs/meshes, absent here): `/ name` and `glob` resolve into the workbench's mesh
    folders. Round 3 read the body and bones of its day; here the same names give today's (memo 172b: the body it calls v3 is BODY)."""

    def __init__(self, root):
        self.root = Path(root)
        self.dirs = [self.root / d for d in MESH_DIRS]

    def __truediv__(self, name):
        if name == ROUND_3_BODY:
            return self.root / BODY
        for d in self.dirs:
            if (d / name).exists():
                return d / name
        return self.dirs[0] / name

    def exists(self):
        return True

    def glob(self, pattern):
        return sorted(p for d in self.dirs for p in d.glob(pattern))


def option_6905(o6805: dict) -> dict:
    """The recommended 6805 pair with each bearing a 6905 (25 x 42 x 9) at the same centres (45 mm apart): sleeve OD + 5 mm (the bearing's OD
    grows 5 mm, the wall stays), shaft unchanged."""
    o = json.loads(json.dumps(o6805))
    o["id"] = OPTION_6905
    for b in o["bearings"]:
        b.update({"designation": "6905", "od_mm": 42, "width_mm": 9})
    o["sleeve_od_mm"] = o6805["sleeve_od_mm"] + 5.0
    return o


def housing_fit(root=sm.REPO) -> dict:
    """G7b: the 6805 and 6905 housings at T8/9 on twist_fit's own measures (read-only import): canal intrusion per part, the least clearance
    of each part to ribs 9 to 12, to the T8 and T9 spinous processes (their bone behind the lamina's back face) and to the skin. The parts
    are coaxial with the twist axis, so every bone clearance is the same at any twist angle; the skin is measured on the rest mesh here and
    on the skinned mesh per pose."""
    import sys
    S, B, L2, ml = sm.r3_import(root)
    sys.path.insert(0, str(Path(root) / sm.R3_SCRIPTS))
    import twist_fit as TF
    TF.MESH = _MeshDir(root)
    geo = TF.Geo()
    lev = sm.TWIST_LEVEL
    des = json.loads((Path(root) / sm.R3 / "data/twist_design.json").read_text(encoding="utf-8"))["levels"][lev]
    rec = json.loads((Path(root) / sm.TWIST).read_text(encoding="utf-8"))["recommended"]
    L = dict(des, axis_point_mm=rec["axis_point_mm"], axis_dir=rec["axis_dir"])
    ax = TF.axis_of(geo, lev, L)
    o5 = next(o for o in des["options"] if o["id"] == OPTION_6805)
    opts = {OPTION_6805: o5, OPTION_6905: option_6905(o5)}
    allp = [p for o in opts.values() for p in TF.parts_of(o)]
    prof = TF.outline_profiles(geo, ax, min(p["s0"] for p in allp) - 1, max(p["s1"] for p in allp) + 1)
    lam = {k: geo.lv[lev]["local"]["canal"][k]["lamina_back_ap_mm"] for k in ("upper", "lower")}
    out = {"axis_point_mm": [float(c) for c in ax.O], "axis_dir": [float(c) for c in ax.u], "options": {}}
    for oid, o in opts.items():
        parts = TF.parts_of(o)
        rib, per_part = TF.rib_clearance(geo, ax, parts, per_part=True)
        row = {"parts": parts, "canal_intrusion_mm": {}, "ribs_9_12_mm": {}, "spinous_mm": {}, "skin_rest_mm": None}
        for p in parts:
            row["canal_intrusion_mm"][p["name"]] = TF.departure(prof, p).get("canal_intrusion_mm")
        for k in G7B_RIBS:
            s, r = ax.sr(geo.rs[k])
            row["ribs_9_12_mm"][k] = float(min(ml.cyl_sdist(s, r, p["s0"], p["s1"], 0.0, p["r_out"]).min() for p in parts))
        for v, piece in ((sm.upper_lower(lev)[0], "upper"), (sm.upper_lower(lev)[1], "lower")):
            P = geo.vs[v]
            spin = P[geo.local(lev, P)[:, 0] < lam[piece]]
            s, r = ax.sr(spin)
            row["spinous_mm"][v] = float(min(ml.cyl_sdist(s, r, p["s0"], p["s1"], 0.0, p["r_out"]).min() for p in parts))
        sk = TF.skin_check(geo, ax, parts)
        row["skin_rest_mm"] = {"min_to_skin_mm": sk["min_to_skin_mm"], "min_to_back_skin_mm": sk["min_to_back_skin_mm"]}
        out["options"][oid] = row
    return out


def marker_of(fit: dict, option: str = OPTION_6905) -> dict:
    """The housing marker for G7's overlap and the page: the option's parts on the twist axis, upper parts on T8, the shaft on T9."""
    up, lo = sm.upper_lower(sm.TWIST_LEVEL)
    return {"option": option, "O": fit["axis_point_mm"], "u": fit["axis_dir"], "upper": up, "lower": lo,
            "parts": [{k: p[k] for k in ("name", "role", "piece", "s0", "s1", "r_in", "r_out")} for p in fit["options"][option]["parts"]]}


def skin_to_marker(marker: dict, X: dict, V: np.ndarray) -> float:
    """Least signed distance (mm) from the posed housing marker's outer cylinders to the posed skin vertices (negative = through the skin)."""
    best = math.inf
    for p in marker["parts"]:
        Xp = X[marker["upper"]] if p["piece"] == "upper" else X[marker["lower"]]
        O = sm.apply(Xp, np.array(marker["O"])[None])[0]
        u = Xp[:3, :3] @ np.array(marker["u"])
        d = V - O
        s = d @ u
        r = np.linalg.norm(d - np.outer(s, u), axis=1)
        # distance to a solid cylinder r <= r_out, s0 <= s <= s1
        dr, ds = r - p["r_out"], np.maximum(p["s0"] - s, s - p["s1"])
        out = np.where((dr <= 0) & (ds <= 0), np.maximum(dr, ds), np.hypot(np.maximum(dr, 0), np.maximum(ds, 0)))
        best = min(best, float(out.min()))
    return best


# ------------------------------------------------------------------------------------------------------------------------- the table

def ideal_angles(model: dict, mach: dict) -> dict:
    """The machine with round 3's ideal sharing: each pivot axis's reached total spread by moving_column shares; twist as the machine's."""
    out = {L: {"fe": 0.0, "lb": 0.0, "ar": mach[L]["ar"]} for L in mach}
    lv = {L["name"]: L for L in model["levels"]}
    for ax in ("fe", "lb"):
        tot = sum(mach[L][ax] for L in sm.PIVOTS)
        for L in sm.PIVOTS:
            sh = lv[L]["machine"]["moving_column_shares"]
            out[L][ax] = tot * (sh["lb"] if ax == "lb" else (sh["flex"] if tot >= 0 else sh["ext"]))
    return out


def _r(x, nd=4):
    if isinstance(x, dict):
        return {k: _r(v, nd) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_r(v, nd) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), nd) + 0.0
    if isinstance(x, np.ndarray):
        return _r(x.tolist(), nd)
    return x


class Scene:
    """Everything a pose needs once: the model, the skin's rest vertices and weights, the regions, the solids, the housing marker."""

    def __init__(self, root=sm.REPO, solids=True, fit=None):
        root = Path(root)
        sk = self.sk = _skin_module(root)
        self.root = root
        self.model = sm.load(root)
        sd = json.loads((root / SKIN).read_text(encoding="utf-8"))
        self.bones = sd["bones"]
        k = sd["influences"]
        self.index = np.array(sd["skin_index"], int).reshape(-1, k)
        self.weight = np.array(sd["skin_weight"], float).reshape(-1, k)
        self.rest = sk.workbench_mesh(root / BODY)
        weights = json.loads((root / WEIGHTS).read_text(encoding="utf-8"))["weights"]
        bodies = sk.model_bodies(root / MODEL_XML)
        W, _ = sk.body_weights(weights, sk.bone_bodies(sk.load_map(root / SKIN_MAP)), bodies)
        self.W, self.bodies = W, bodies                 # the raw body weights, for the hip's skin split (spine_hips)
        dom = np.array(bodies)[np.argmax(W, 1)]
        self.measured = np.isin(dom, ("abdomen", "thorax"))
        self.masks = regions(self.model, self.rest, self.measured)
        _, quads = sk.meshio.read_obj(root / BODY)
        self.trunk = shp.Trunk(quads, self.measured, dom == "thorax", self.masks, flank(self.model, self.rest, self.measured),
                               dom == "head_and_neck", np.char.startswith(dom.astype(str), "upper_arm"), self.rest)
        self.solids = Solids(root) if solids else None
        self.fit = fit
        self.marker = marker_of(fit) if fit else None

    def skin_of(self, X: dict) -> np.ndarray:
        return self.sk.spine_lbs(self.rest, self.index, self.weight, transforms(self.bones, X))


def machine_block(scene: Scene, pose: dict, springs: str, Xc: dict, Vh: np.ndarray, against: str, human_outlines: dict) -> dict:
    """Every number that depends on the machine, for one spring set, against the human pose Xc (skin Vh, outlines human_outlines)."""
    m = scene.model
    lvn = sm.LEVELS
    mach, info = smc.machine_angles(m, pose["total"], pose.get("loads"), scene.root, springs)
    Xm = sm.pose_machine(m, mach)
    Vm = scene.skin_of(Xm)
    out = {"machine": {"angles_deg": {L: mach[L] for L in lvn}, "reached_total_deg": {a: sum(mach[L][a] for L in lvn) for a in sm.AXES},
                       "reachable": {a: info[a]["reachable"] for a in ("fe", "lb")},
                       "reach_limit_deg": {a: info[a]["reach_deg"] for a in ("fe", "lb")},
                       "on_stop": {a: [L for L in sm.PIVOTS if _on_stop(m, L, a, mach[L][a])] for a in ("fe", "lb")},
                       "chest_top_mm": chest_top(m, Xm), "spinous_step_t8_t9_mm": spinous_step(m, Xm)}}
    out["round3_2d"] = round3_metrics(m, mach, scene.root)
    idl = ideal_angles(m, mach)
    Xi = sm.pose_machine(m, idl)
    out["sharing_only"] = {"what": "machine against the machine with moving_column shares at its own totals (the 2D page's overlay)",
                           "skin": displacement(Vm, scene.skin_of(Xi), scene.masks),
                           "chest_top_mm": float(np.linalg.norm(chest_top(m, Xm) - chest_top(m, Xi)))}
    out["difference"] = dict(g6(m, Xm, Xc, Vm, Vh, scene.masks), against=against)
    out["back_over_display_mm"] = bool(out["difference"]["skin"]["back"]["max_mm"] > DISPLAY_MM)
    out["overlap_mm3"] = {}
    if scene.solids is not None:
        out["overlap_mm3"]["machine"] = scene.solids.neighbour_overlap(Xm)
        if scene.marker:
            out["overlap_mm3"]["housing_marker_machine"] = scene.solids.marker_overlap(Xm, scene.marker)
    out["housing_to_skin_mm"] = skin_to_marker(scene.marker, Xm, Vm) if scene.marker else None
    out.update(scene.trunk.block(Vm, Vh, human_outlines))
    return out


def ideal_block(scene: Scene, mach: dict, Xc: dict, Vh: np.ndarray, against: str, human_outlines: dict) -> dict:
    """The machine with ideal sharing at the given machine's totals against the human: the rigid block's cost alone, on every measure."""
    m = scene.model
    idl = ideal_angles(m, mach)
    Xi = sm.pose_machine(m, idl)
    Vi = scene.skin_of(Xi)
    out = {"what": "the machine with moving_column shares over the nine pivots at the default set's totals (every set reaches the same), "
                   "against the human: the rigid T1-T8 block's cost alone",
           "angles_deg": {L: idl[L] for L in sm.LEVELS}, "difference": dict(g6(m, Xi, Xc, Vi, Vh, scene.masks), against=against)}
    out["back_over_display_mm"] = bool(out["difference"]["skin"]["back"]["max_mm"] > DISPLAY_MM)
    out.update(scene.trunk.block(Vi, Vh, human_outlines))
    return out


def evaluate(scene: Scene, pose: dict) -> dict:
    """One pose: the human once; the machine once per spring set (the pose's own keys are the default set, 'off'; `springs` the rest)."""
    m = scene.model
    row = {"name": pose["name"], "total_deg": {a: float(pose["total"].get(a, 0.0)) for a in sm.AXES}, "source": pose["source"],
           "loads": pose.get("loads")}
    try:
        hum, Xh = sm.pose_human(m, pose["total"])
        row["human"] = {"angles_deg": hum, "chest_top_mm": chest_top(m, Xh), "spinous_step_t8_t9_mm": spinous_step(m, Xh), "refused": None}
        compare, Xc = "human", Xh
    except sm.RangeRefused as e:
        lim = {a: (math.copysign(min(abs(v), _limit(m, a, v)), v) if v else 0.0) for a, v in pose["total"].items()}
        hum, Xc = sm.pose_human(m, lim)
        row["human"] = {"refused": str(e), "angles_deg": None, "compared_at_total_deg": lim, "chest_top_mm": chest_top(m, Xc),
                        "spinous_step_t8_t9_mm": spinous_step(m, Xc)}
        compare = "human at its largest total"
    Vh = scene.skin_of(Xc)
    hout = scene.trunk.outlines(Vh)
    row.update(machine_block(scene, pose, smc.DEFAULT_SET, Xc, Vh, compare, hout))
    if scene.solids is not None:
        row["overlap_mm3"]["human"] = scene.solids.neighbour_overlap(Xc)
    row["springs"] = {k: machine_block(scene, pose, k, Xc, Vh, compare, hout) for k in smc.SETS if k != smc.DEFAULT_SET}
    row["ideal"] = ideal_block(scene, row["machine"]["angles_deg"], Xc, Vh, compare, hout)
    return row


def round3_metrics(m: dict, mach: dict, root) -> dict:
    """Round 3's own 2D shape numbers for the machine's angles (springlib.shape_metrics on round 2's chord points): the redistribution
    against the ideal sharing and the column top's shift, on both of round 3's bases (in vivo, rom.json moving_column; v1, the V1 ranges'
    own shares, memo 124's headline basis). The bridge from this 3D model to memo 124's 14.0 deg / 37.2 mm."""
    S, _, _, _ = sm.r3_import(root)
    sh = S.load_shares()
    rng = sh["ranges_deg"]
    out = {}
    for ax, sax in (("fe", "fe"), ("lb", "lat")):
        th = np.radians([mach[L][ax] for L in sm.PIVOTS])
        tot = float(np.degrees(th.sum()))
        if abs(tot) < 1e-9:
            key = "lb" if ax == "lb" else "flex"
        else:
            key = "lb" if ax == "lb" else ("flex" if tot >= 0 else "ext")
        row = {}
        for basis, share in (("invivo", sh["shares"][key]), ("v1", [x / sum(rng[key]) for x in rng[key]])):
            mm = S.shape_metrics(th, share, sax, sm.PIVOTS)
            row[basis] = {"redistribution_deg": mm["redistribution_deg"], "column_top_shift_mm": mm["chest_shift_mm"]}
        out[ax] = row
    return out


def _limit(m, axis, v):
    key = ("flex" if v > 0 else "ext") if axis == "fe" else axis
    return m["human"]["limits_deg"][key]["largest_total"]


def _on_stop(m, L, axis, a, tol=1e-3):
    st = next(x for x in m["levels"] if x["name"] == L)["machine"]["stops_deg"]
    lim = st["lb"] if axis == "lb" else (st["flex"] if a > 0 else st["ext"])
    return abs(abs(a) - lim) <= tol


def build(root=sm.REPO, fit=None, solids=True) -> dict:
    root = Path(root)
    fit = fit if fit is not None else housing_fit(root)
    scene = Scene(root, solids=solids, fit=fit)
    table = poses(scene.model, root)
    rows = [evaluate(scene, p) for p in table]
    hips = hps.section(scene, table, root)
    rest_X = sm.chain(scene.model, {})
    rest = {"overlap_mm3": scene.solids.neighbour_overlap(rest_X) if scene.solids else None,
            "housing_marker_mm3": scene.solids.marker_overlap(rest_X, scene.marker) if scene.solids else None}
    files = list(scene.model["input_files"]) + [sm.OUT, SKIN, BODY, SKIN_MAP, WEIGHTS, MODEL_XML, sm.TWIST, f"{sm.R3}/data/twist_design.json", f"{sm.R3_SCRIPTS}/twist_fit.py",
             "cad/workbench/mesh/ribcage/freyja-ribcage-spine.obj", "cad/workbench/mesh/ribcage/freyja-ribcage-ribs.obj",
             "cad/workbench/mesh/ribcage/freyja-ribcage-cartilage.obj", "cad/workbench/mesh/skeleton/freyja-skeleton-lumbar.obj",
             "cad/workbench/mesh/skeleton/freyja-skeleton-pelvis.obj", "cad/workbench/mesh/skeleton/freyja-skeleton-discs.obj",
             hps.INPUTS, hps.PARAMS]
    input_files = {k: sm._sha12(root / k) for k in sorted(set(files))}
    inputs = hashlib.sha256("".join(f"{k} {v}\n" for k, v in input_files.items()).encode()).hexdigest()[:12]
    return _r({"schema": SCHEMA, "generated_by": "tools/skeleton/spine_diff.py (fy skeleton spine-diff)", "inputs": f"sha256:{inputs}",
               "input_files": input_files, "display_threshold_back_mm": DISPLAY_MM,
               "regions": {k: int(v.sum()) for k, v in scene.masks.items()},
               "regions_vertices": {k: np.flatnonzero(v).tolist() for k, v in scene.masks.items()}, "rest": rest,
               "measures": shp.MEASURES, "trunk": scene.trunk.counts,
               "housing": {"fit": {k: v for k, v in fit.items()}, "marker": scene.marker}, "spring_sets": spring_sets(root), "poses": rows, "hips": hips})


def spring_sets(root) -> dict:
    """The sets the table carries, in round 3's words (build_spring_model.presets: labels, notes, sources)."""
    pr, info, _ = smc.presets(root)
    return {"order": list(smc.SETS), "default": smc.DEFAULT_SET,
            "where": "the pose's own machine keys are the default set; pose.springs holds the others, each with the same keys",
            "labels": {k: info["labels"][k] for k in smc.SETS}, "notes": {k: pr[k]["note"] for k in smc.SETS},
            "sources": {k: info["sources"][k] for k in smc.SETS}}


def compared_human(m: dict, total: dict) -> dict:
    """The human pose the machine is compared with: the pose itself, or the human at its largest total where the pose is refused."""
    try:
        return sm.pose_human(m, total)[1]
    except sm.RangeRefused:
        lim = {a: (math.copysign(min(abs(v), _limit(m, a, v)), v) if v else 0.0) for a, v in total.items()}
        return sm.pose_human(m, lim)[1]


def outline_sheets(root=sm.REPO, out_dir: Path = None, out=print) -> int:
    """`fy skeleton spine-outlines --out DIR` (memo 130c): outline-side.png and outline-behind.png, the trunk outlines of the human and of the
    machine drawn over each other, one row per pose in spine_shape.FIGURE_POSES, one column per set in FIGURE_SETS. The measured portion
    of each outline is drawn heavy, the rest (the other side of the body, the cuts) light; the largest gap is marked and given in mm. The
    gaps are computed as in the table, so each panel's number equals the file's."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    root, out_dir = Path(root), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    scene = Scene(root, solids=False)
    m = scene.model
    by = {p["name"]: p for p in poses(m, root)}
    panels = {}
    for name in shp.FIGURE_POSES:
        pose = by[name]
        Vh = scene.skin_of(compared_human(m, pose["total"]))
        hout = scene.trunk.outlines(Vh)
        mach = {}
        for k in shp.FIGURE_SETS:
            if k == "ideal":
                ang = ideal_angles(m, mach["off"])
            else:
                ang = mach[k] = smc.machine_angles(m, pose["total"], pose.get("loads"), root, k)[0]
            mout = scene.trunk.outlines(scene.skin_of(sm.pose_machine(m, ang)))
            panels[name, k] = (hout, mout, {v: shp.silhouette_gap(mout[v], hout[v]) for v in shp.VIEWS})
    written = []
    for view, word in (("side", "back"), ("behind", "side")):
        nr, nc = len(shp.FIGURE_POSES), len(shp.FIGURE_SETS)
        fig, axs = plt.subplots(nr, nc, figsize=(3.1 * nc, 3.6 * nr), squeeze=False)
        for i, name in enumerate(shp.FIGURE_POSES):
            curves = [o[view].at() for k in shp.FIGURE_SETS for o in panels[name, k][:2]]
            lo = np.min([c.min(0) for c in curves], 0) - 15
            hi = np.max([c.max(0) for c in curves], 0) + 15
            for j, k in enumerate(shp.FIGURE_SETS):
                hout, mout, gap = panels[name, k]
                ax = axs[i, j]
                for o, ink, z in ((hout[view], shp.HUMAN_INK, 2), (mout[view], shp.MACHINE_INK, 3)):
                    c = o.at()
                    ax.plot(*np.vstack([c, c[:1]]).T, color=ink, lw=0.7, alpha=0.45, zorder=z)
                    q = np.where(o.measured[:, None], o.query, np.nan)
                    ax.plot(q[:, 0], q[:, 1], color=ink, lw=1.8, zorder=z)
                g = gap[view]
                if g["at_mm"] is not None:
                    a = np.array(g["at_mm"])
                    other = (hout if g["on"] == "machine" else mout)[view]
                    b = other.dense[int(other.tree.query(a)[1])]
                    ax.plot([a[0], b[0]], [a[1], b[1]], color=shp.TEXT_INK, lw=1.2, zorder=4)
                    ax.plot(*a, "o", ms=4, mfc="white", mec=shp.TEXT_INK, zorder=5)
                ax.set_title(f"{word} gap {g['gap_mm']:.1f} mm", fontsize=9, color=shp.TEXT_INK)
                ax.set_xlim(lo[0], hi[0])
                ax.set_ylim(lo[1], hi[1])
                ax.set_aspect("equal")
                ax.tick_params(labelsize=6, colors=shp.MUTED_INK)
                for s in ax.spines.values():
                    s.set_color("#d0d0d0")
                if i == 0:
                    ax.annotate(shp.FIGURE_LABELS[k], (0.5, 1.18), xycoords="axes fraction", ha="center", fontsize=10,
                                color=shp.TEXT_INK, weight="bold")
                if j == 0:
                    ax.set_ylabel(name, fontsize=10, color=shp.TEXT_INK)
        what = shp.VIEWS[view]["what"]
        fig.suptitle(f"Trunk outlines seen {'from the side' if view == 'side' else 'from behind'} ({what}, mm)\nHuman orange, machine "
                     f"blue; heavy: the measured {word} outline; black bar: the largest gap", fontsize=10, color=shp.TEXT_INK)
        fig.tight_layout(rect=(0, 0, 1, 0.97))
        p = out_dir / f"outline-{view}.png"
        fig.savefig(p, dpi=80, metadata={"Software": None})
        plt.close(fig)
        written.append(p.name)
    out(f"spine outlines: {len(shp.FIGURE_POSES)} poses x {len(shp.FIGURE_SETS)} sets; wrote {', '.join(written)} in {out_dir}")
    return 0


def dumps(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=1) + "\n"


def run(root=sm.REPO, check=False, out=print) -> int:
    root = Path(root)
    target = root / OUT
    if check:
        return sm.check_file(OUT, "spine-diff", root, out)
    text = dumps(build(root))
    old = target.read_text(encoding="utf-8") if target.exists() else None
    if old != text:
        target.write_text(text, encoding="utf-8", newline="\n")
    doc = json.loads(text)
    over = [r["name"] for r in doc["poses"] if r["back_over_display_mm"]]
    out(f"spine diff: {len(doc['poses'])} poses; back over {DISPLAY_MM:g} mm at {len(over)}: {', '.join(over) or 'none'}; "
        f"{OUT} {'unchanged' if old == text else 'written'}")
    return 0
