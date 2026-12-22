"""dg-013 shared engine: one geometry and one set of measures for every script and helper. No entry point.

Units mm, N, deg. Frame: workbench, x anterior, y up, z right. Level-local [ap, ml] from the disc centre (round 2).

What it holds
  layout      {level: {tendon: {"ap", "ml", "r"}}} for the nine moving levels; r is the boss radius (everything round the cable that
              counts as boss: bush + print, or metal). Round 3's layout is read from the vendored detail.json (routing.rows[].ap_ml_mm).
  segments    per vertebra T9 .. S and tendon, the straight tube from its top mouth to its bottom mouth. Mouths are on the mean endplate
              planes on the disc normal through the lever point (round 3 placed them on a bisector; the two differ by under 0.5 mm in
              plan: (t/2) tan(half the level's rest angle)).
  reach       S1: largest 3D distance from the bone surface (T8 .. sacrum, KD tree at 0.75 mm, round 3's bone_tree) over the boss
              surface along the whole tube; points inside any bone (0.5 mm voxel occupancy) count 0.
  skin        S2: nearest distance from the boss surface to the skin, the skin posed by the committed spine skin weights
              (data/skeleton/spine_skin.json, linear blend, tools/envelope/skin.py) with every pivot on its V1 stop.
  canal       S3: round 3's section rasters (detail_geom.level_sections), distance from the tube centre to the canal void less r_metal.

Vendored round 3 (package/r3) is imported, never experiments/dg-007-*. Meshes: package/inputs/meshes (gitignored, hash-checked).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
GOAL = PKG.parent
REPO = GOAL.parents[1]
R3 = PKG / "r3" / "package"
R3_SCRIPTS = R3 / "scripts"
R3_DATA = R3 / "data"
MESH = PKG / "inputs" / "meshes"
CACHE = PKG / "inputs" / "cache"
DATA = PKG / "data"
FIG = PKG / "figures"

MESH_SHA12 = {"freyja-skeleton-discs.obj": "5c7ab4dc7df0", "freyja-skeleton-lumbar.obj": "4bdb437b0b77",
              "freyja-skeleton-pelvis.obj": "b5572660f204", "freyja-ribcage-spine.obj": "f9aa755e34b4"}   # data/skeleton/torso_fit.json, ribcage_fit.json

for p in (str(R3_SCRIPTS), str(REPO / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import detail_geom as DG  # noqa: E402  (vendored round 3)
import meshlib as ml  # noqa: E402

DG.MESH_DIR = MESH
DG.LV.DEFAULT_MESH_DIR = str(MESH)
LV = DG.LV

MOVING = DG.MOVING
VERTS = DG.VERTS                      # T9 .. L5, S
GROUP = {"back_L": "back", "back_R": "back", "front_L": "front", "front_R": "front", "side_L": "side", "side_R": "side"}
TENDONS = list(GROUP)

ALLOWANCE = 10.0                      # memo 115's route allowance round the bone (ticket)
SHELL = 5.0                           # adr-0007 shell thickness: the inner envelope is the skin less 5 mm
CANAL_WALL = 1.0                      # round 3: print between a bush and the canal
R_BOSS_R3 = 5.5                       # round 3: 8 mm bush / 2 + 1.5 mm print
R_BUSH_R3 = 4.0
S_TAIL = 15.0                         # [design] length of tube modelled below the S1 face (anchor plate and terminal)
STATION = 1.5                         # [design] spacing of stations along a tube
NCIRC = 24

# Boss kinds: r_end = radius of everything round the cable within `ear` mm of a mouth; r_mid = radius between the two ear zones (the
# same as r_end when the boss runs the whole tube); r_metal = radius of the metal (bush or sleeve) that must clear the canal.
# cable_d and liner are what the radii are built from; every radius is [design] with the build-up named.
KINDS = {
    "print55": {"r_end": 5.5, "r_mid": 5.5, "ear": 1e9, "r_metal": 4.0, "cable_d": 4.0,
                "what": "round 3: 8 mm flanged bush in a printed boss with 1.5 mm print outside it, the boss the full height of the vertebra"},
    "tube40": {"r_end": 4.0, "r_mid": 4.0, "ear": 1e9, "r_metal": 4.0, "cable_d": 4.0,
               "what": "an 8 x 6 mm metal tube carries the 6 x 4.5 PTFE liner the full height; no print outside it"},
    "ear40": {"r_end": 4.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 4.0, "cable_d": 4.0,
              "what": "4 mm cable; 8 mm bush with no print outside it in a 6 mm ear at each end plate; between the ears only the 6 mm liner on the cable"},
    "ear40u": {"r_end": 4.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 4.0, "cable_d": 4.0,
               "r_metal_by_level": {"T9/10": 3.0, "T10/11": 3.0, "T11/12": 3.0},
               "what": "ear40, but at T9/10, T10/11 and T11/12 the back mouths have no bush: the 6 mm liner sits in a radiused bore of the ear (these levels turn at most 2.3 deg forward, so the kink is small)"},
    "ear35": {"r_end": 3.5, "r_mid": 2.5, "ear": 6.0, "r_metal": 3.5, "cable_d": 3.18,
              "what": "3.18 mm (1/8 in) cable; 7 mm bush in a 6 mm ear at each end plate; between the ears a 5 mm liner on the cable"},
    "ear30": {"r_end": 3.0, "r_mid": 2.0, "ear": 6.0, "r_metal": 3.0, "cable_d": 2.38,
              "what": "2.38 mm (3/32 in) cable, two per position side by side; 6 mm bush in a 6 mm ear; between the ears a 4 mm liner"},
    # Round 2 of the review (review-1: ear40 drew an 8 mm bush in an ear of 4.0 mm radius, that is with no wall). Kinds with a real wall:
    "bush55": {"r_end": 5.5, "r_mid": 3.0, "ear": 6.0, "r_metal": 4.0, "cable_d": 4.0,
               "what": "8 mm plain (flangeless) bush in a plate ear with 1.5 mm of aluminium round it [design]; between the ears the 6 mm liner on the cable"},
    "bush50": {"r_end": 5.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 4.0, "cable_d": 4.0,
               "what": "8 mm plain (flangeless) bush in a plate ear with 1.0 mm of aluminium round it [design]; between the ears the 6 mm liner on the cable"},
    "liner40": {"r_end": 4.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 3.0, "cable_d": 4.0,
                "what": "no bush: the 6 mm PTFE liner in a radiused 6 mm bore of the plate ear, 1.0 mm of aluminium round it [design]; liner pressure not checked"},
    # After review 2: the same three with the ear left round on the canal side (the canal wall is measured from the ear's outer face, not
    # from the bush). The three above assume the ear is trimmed flat towards the canal so that only the bush's own 1.0 mm rule applies.
    "bush55r": {"r_end": 5.5, "r_mid": 3.0, "ear": 6.0, "r_metal": 5.5, "cable_d": 4.0, "what": "bush55 with a round ear: canal measured from the ear's outer face"},
    "bush50r": {"r_end": 5.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 5.0, "cable_d": 4.0, "what": "bush50 with a round ear: canal measured from the ear's outer face"},
    "liner40r": {"r_end": 4.0, "r_mid": 3.0, "ear": 6.0, "r_metal": 4.0, "cable_d": 4.0, "what": "liner40 with a round ear: canal measured from the ear's outer face"},
}

_C: dict = {}


def check_meshes():
    bad = []
    for n, h in MESH_SHA12.items():
        p = MESH / n
        if not p.exists():
            bad.append(f"{n}: absent")
        elif hashlib.sha256(p.read_bytes()).hexdigest()[:12] != h:
            bad.append(f"{n}: sha differs from the committed fit record {h}")
    if bad:
        raise SystemExit("meshes: " + "; ".join(bad) + " (see RESUME.md)")


def load(name):
    return json.loads((R3_DATA / name).read_text(encoding="utf-8"))


def detail():
    if "det" not in _C:
        _C["det"] = load("detail.json")
    return _C["det"]


# ------------------------------------------------------------------------------------------------ layouts

def r3_layout(kind="print55"):
    out = {"kind": kind}
    for row in detail()["routing"]["rows"]:
        out[row["level"]] = {tn: {"ap": float(t["ap_ml_mm"][0]), "ml": float(t["ap_ml_mm"][1])} for tn, t in row["tendons"].items()}
    return out


def make_layout(kind, back, front, side, back_ml=9.0, front_ml=9.0):
    """Layout from per-level levers (lists of 9, from the pivot centre): back and front tubes at +/- ml, side tubes on the pivot's ap."""
    pv = pivots_ap()
    bm = back_ml if isinstance(back_ml, (list, tuple)) else [back_ml] * 9
    fm = front_ml if isinstance(front_ml, (list, tuple)) else [front_ml] * 9
    out = {"kind": kind}
    for i, lev in enumerate(MOVING):
        d = pv[lev][0]
        out[lev] = {"back_L": {"ap": d - back[i], "ml": -bm[i]}, "back_R": {"ap": d - back[i], "ml": bm[i]},
                    "front_L": {"ap": d + front[i], "ml": -fm[i]}, "front_R": {"ap": d + front[i], "ml": fm[i]},
                    "side_L": {"ap": d, "ml": -side[i]}, "side_R": {"ap": d, "ml": side[i]}}
    return out


def pivots_ap():
    """{level: (ap shift, drop)} of the moved pivots (detail.json pivot_fit)."""
    return {r["level"]: (r["chosen"]["ap_mm"], r["chosen"].get("pivot_drop_mm", 0.0)) for r in detail()["pivot_fit"]["levels"]}


def levers(layout):
    """Per level: back, front, side lever from the pivot (mm) and the pair half-spacing."""
    pv = pivots_ap()
    out = {}
    for lev in MOVING:
        d = pv[lev][0]
        t = layout[lev]
        out[lev] = {"back": d - t["back_R"]["ap"], "front": t["front_R"]["ap"] - d, "side": abs(t["side_R"]["ml"]),
                    "back_ml": abs(t["back_R"]["ml"]), "front_ml": abs(t["front_R"]["ml"]), "side_ap_off": t["side_R"]["ap"] - d}
    return out


def geo():
    return DG.level_geo()


def segments(layout, only=None):
    """{(vertebra, tendon): (top point, bottom point)} in the global frame. only: iterable of (vertebra, tendon) to limit the work."""
    g = geo()
    out = {}
    for k, v in enumerate(VERTS):
        for tn in TENDONS:
            if only is not None and (v, tn) not in only:
                continue
            if k == 0:
                t0 = layout[MOVING[0]][tn]
                top = DG.to_global("T8/9", t0["ap"], t0["ml"], -g["T8/9"]["t"] / 2)
            else:
                t0 = layout[MOVING[k - 1]][tn]
                top = DG.to_global(MOVING[k - 1], t0["ap"], t0["ml"], -g[MOVING[k - 1]]["t"] / 2)
            if k < len(MOVING):
                t1 = layout[MOVING[k]][tn]
                bot = DG.to_global(MOVING[k], t1["ap"], t1["ml"], g[MOVING[k]]["t"] / 2)
            else:
                bot = top - S_TAIL * g[MOVING[-1]]["n"]
            out[(v, tn)] = (top, bot)
    return out


def boss_points(top, bot, kind, station=STATION, ncirc=NCIRC):
    """(points (n, 3), station fraction (n,)) on the boss surface: circles round the tube at stations, radius r_end within `ear` mm of a
    mouth and r_mid between."""
    K = KINDS[kind] if isinstance(kind, str) else kind
    u = bot - top
    L = float(np.linalg.norm(u))
    u = u / L
    a = np.cross(u, [0.0, 0.0, 1.0])
    if np.linalg.norm(a) < 1e-6:
        a = np.cross(u, [1.0, 0.0, 0.0])
    a /= np.linalg.norm(a)
    b = np.cross(u, a)
    n = max(2, int(math.ceil(L / station)) + 1)
    s = np.linspace(0.0, 1.0, n)
    th = np.linspace(0, 2 * math.pi, ncirc, endpoint=False)
    dist_end = np.minimum(s, 1 - s) * L
    rr = np.where(dist_end <= K["ear"], K["r_end"], K["r_mid"])
    ring = (np.cos(th)[:, None] * a + np.sin(th)[:, None] * b)
    P = (top[None, None, :] + s[:, None, None] * (L * u)[None, None, :] + rr[:, None, None] * ring[None, :, :]).reshape(-1, 3)
    F = np.repeat(s, ncirc)
    return P, F


# ------------------------------------------------------------------------------------------------ bone field (S1)

VOX = 0.5


def bone():
    """{'tree': KD tree of bone surface samples (T8 .. sacrum), 'occ': {label: (origin, shape, occupancy)}}."""
    if "bone" in _C:
        return _C["bone"]
    check_meshes()
    tree = DG.bone_tree()
    occ = {}
    CACHE.mkdir(parents=True, exist_ok=True)
    for lab in ["T8"] + VERTS:
        f = CACHE / f"occ_{lab}_{VOX:g}.npz"
        if f.exists():
            z = np.load(f)
            occ[lab] = (z["origin"], tuple(int(x) for x in z["shape"]), z["occ"])
            continue
        v, fa = DG.meshes()[LV.VERTEBRA_OBJECTS[lab]]
        v = np.asarray(v, float)
        fa = np.asarray(fa, int)
        lo, hi = v.min(0) - 2 * VOX, v.max(0) + 2 * VOX
        shape = tuple(int(x) for x in np.ceil((hi - lo) / VOX).astype(int))
        o = ml.voxelize(v, fa, lo, shape, VOX)
        np.savez_compressed(f, origin=lo, shape=np.array(shape), occ=o)
        occ[lab] = (lo, shape, o)
    _C["bone"] = {"tree": tree, "occ": occ}
    return _C["bone"]


def inside_bone(P):
    P = np.asarray(P, float)
    out = np.zeros(len(P), bool)
    for lab, (o, shape, occ) in bone()["occ"].items():
        ijk = np.floor((P - o) / VOX).astype(int)
        ok = np.all((ijk >= 0) & (ijk < np.array(shape)), axis=1)
        if ok.any():
            q = ijk[ok]
            out[ok] |= occ[q[:, 0], q[:, 1], q[:, 2]]
    return out


def outside_distance_exact(P):
    """Distance from the bone surface for points outside every bone; 0 inside. KD tree: exact to the 0.75 mm surface sampling."""
    P = np.asarray(P, float)
    d, _ = bone()["tree"].query(P)
    return np.where(inside_bone(P), 0.0, d)


def field():
    """Distance-outside-bone field on a 0.5 mm grid over the column (Euclidean distance transform of the union occupancy), cached.
    Used by the search for speed; outside_distance() reads it by trilinear interpolation (error about 0.3 mm against the KD tree,
    checked in baseline.py). Final scores use outside_distance_exact()."""
    if "field" in _C:
        return _C["field"]
    from scipy import ndimage
    f = CACHE / f"field_{VOX:g}.npz"
    if f.exists():
        z = np.load(f)
        _C["field"] = (z["origin"], z["d"])
        return _C["field"]
    occ = bone()["occ"]
    lo = np.min([o for o, _, _ in occ.values()], axis=0) - 30.0
    hi = np.max([o + np.array(sh) * VOX for o, sh, _ in occ.values()], axis=0) + 30.0
    # the pelvis mesh is wide; the column's tubes stay within 80 mm of the mid-line and above the sacrum's top 60 mm
    lo[2], hi[2] = max(lo[2], -80.0), min(hi[2], 80.0)
    g = geo()
    lo[1] = max(lo[1], float(g[MOVING[-1]]["c"][1]) - 70.0)
    shape = np.ceil((hi - lo) / VOX).astype(int)
    U = np.zeros(shape, bool)
    for o, sh, a in occ.values():
        i0 = np.round((o - lo) / VOX).astype(int)
        s0 = np.maximum(-i0, 0)
        e0 = np.minimum(np.array(sh), shape - i0)
        if np.any(e0 <= s0):
            continue
        U[i0[0] + s0[0]:i0[0] + e0[0], i0[1] + s0[1]:i0[1] + e0[1], i0[2] + s0[2]:i0[2] + e0[2]] |= a[s0[0]:e0[0], s0[1]:e0[1], s0[2]:e0[2]]
    d = (ndimage.distance_transform_edt(~U) * VOX).astype(np.float32)
    np.savez_compressed(f, origin=lo, d=d)
    _C["field"] = (lo, d)
    return _C["field"]


def outside_distance(P):
    from scipy import ndimage
    lo, d = field()
    q = ((np.asarray(P, float) - lo) / VOX - 0.5).T
    return ndimage.map_coordinates(d, q, order=1, mode="nearest")


def reach(layout, kind=None, only=None, exact=False):
    """S1 per (vertebra, tendon): {'reach': worst, 'at': station fraction of the worst, 'top', 'mid', 'bottom': at the three stations}."""
    out = {}
    kind = kind or layout["kind"]
    for key, (top, bot) in segments(layout, only).items():
        P, F = boss_points(top, bot, kind)
        d = outside_distance_exact(P) if exact else outside_distance(P)
        n = len(np.unique(F))
        dm = d.reshape(n, -1).max(axis=1)
        i = int(np.argmax(dm))
        out[key] = {"reach": float(dm.max()), "at": float(i / max(n - 1, 1)), "top": float(dm[0]), "mid": float(dm[n // 2]), "bottom": float(dm[-1])}
    return out


def vertebra_size():
    """{vertebra: {'depth', 'width'}}: body depth and width (mm) of the disc below (T9: T9/10; S: L5/S1), round 2's levels.json."""
    raw = {lv["level"]: lv for lv in DG.raw_levels()["levels"]}
    out = {}
    for k, v in enumerate(VERTS):
        lev = MOVING[min(k, len(MOVING) - 1)]
        d = raw[lev]["disc"]
        out[v] = {"depth": float(d.get("depth_mm", d.get("ap_depth_mm", float("nan")))), "width": float(d.get("width_mm", d.get("ml_width_mm", float("nan"))))}
    return out


# ------------------------------------------------------------------------------------------------ canal (S3)

def canal_gap(layout, r_metal=None, levels=None):
    """{(level, section, tendon): distance from the tube's metal to the canal void, mm} for the back tendons (None where no canal void)."""
    secs = DG.level_sections()
    out = {}
    K = KINDS[layout["kind"]]
    for lev in (levels or MOVING):
        rm = r_metal if r_metal is not None else K.get("r_metal_by_level", {}).get(lev, K["r_metal"])
        for side in ("upper", "lower"):
            s = secs[lev][side]
            if s is None or s["d_canal"] is None:
                continue
            for tn in ("back_L", "back_R"):
                t = layout[lev][tn]
                out[(lev, side, tn)] = DG.val(s["d_canal"], t["ap"], t["ml"]) - rm
    return out


# ------------------------------------------------------------------------------------------------ skin and poses (S2)

SPINE_MODEL = REPO / "data/skeleton/spine_model.json"
SPINE_SKIN = REPO / "data/skeleton/spine_skin.json"
BODY = MESH / "freyja-body-v3-workbench.obj"
SKIN_SAMPLE = 3          # barycentric subdivisions per skin triangle (a triangle edge is about 10 to 20 mm: samples every 3 to 7 mm)


def scene():
    if "scene" in _C:
        return _C["scene"]
    from envelope import skin as sk
    from skeleton import spine_model as sm
    model = json.loads(SPINE_MODEL.read_text(encoding="utf-8"))
    sd = json.loads(SPINE_SKIN.read_text(encoding="utf-8"))
    k = sd["influences"]
    rest = sk.workbench_mesh(BODY)
    _, polys = sk.meshio.read_obj(BODY)
    tris = []
    for p in polys:
        for j in range(1, len(p) - 1):
            tris.append((p[0], p[j], p[j + 1]))
    tris = np.asarray(tris, int)
    # keep the trunk: triangles whose rest centroid lies between the hip joints and the shoulders and within 260 mm of the mid-line
    c = rest[tris].mean(axis=1)
    keep = (c[:, 1] > 850) & (c[:, 1] < 1420) & (np.abs(c[:, 2]) < 260)
    tris = tris[keep]
    m = SKIN_SAMPLE
    bary = np.array([(i / m, j / m, 1 - (i + j) / m) for i in range(m + 1) for j in range(m + 1 - i)])
    _C["scene"] = {"sk": sk, "sm": sm, "model": model, "bones": sd["bones"], "index": np.array(sd["skin_index"], int).reshape(-1, k),
                   "weight": np.array(sd["skin_weight"], float).reshape(-1, k), "rest": rest, "tris": tris, "bary": bary}
    return _C["scene"]


def stop_angles():
    sc = scene()
    return {L["name"]: L["machine"]["stops_deg"] for L in sc["model"]["levels"] if L["machine"]["kind"] == "pivot"}


def poses():
    """{pose name: per-level machine angles}: every pivot on its V1 stop (the limit poses), the twist joint at its range."""
    st = stop_angles()
    tw = scene()["model"]["machine"]["twist"]
    def all_(fe=0.0, lb=0.0):
        return {k: {"fe": (v["flex"] if fe > 0 else -v["ext"]) * abs(fe), "lb": v["lb"] * lb} for k, v in st.items()}
    out = {"upright": {}, "forward": all_(1), "back": all_(-1), "side_R": all_(0, 1), "side_L": all_(0, -1),
           "forward_side_R": all_(1, 1), "forward_side_L": all_(1, -1), "back_side_R": all_(-1, 1), "back_side_L": all_(-1, -1),
           "twist_L": {tw["level"]: {"ar": tw["range_each_way_deg"]}}, "twist_R": {tw["level"]: {"ar": -tw["range_each_way_deg"]}}}
    return out


def posed(pose_name):
    """(bone transforms {name: 4x4}, skin sample points (n, 3), their outward normals) for a pose; cached."""
    key = ("posed", pose_name)
    if key in _C:
        return _C[key]
    sc = scene()
    X = sc["sm"].pose_machine(sc["model"], poses()[pose_name])
    V = sc["sk"].spine_lbs(sc["rest"], sc["index"], sc["weight"], [X[n] for n in sc["bones"]])
    T = V[sc["tris"]]
    P = np.einsum("kc,tcd->tkd", sc["bary"], T).reshape(-1, 3)
    nrm = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    N = np.repeat(nrm, len(sc["bary"]), axis=0)
    _C[key] = (X, cKDTree(P), P, N)
    return _C[key]


BONE_OF = {"T9": "T9", "T10": "T10", "T11": "T11", "T12": "T12", "L1": "L1", "L2": "L2", "L3": "L3", "L4": "L4", "L5": "L5", "S": "pelvis"}


def skin_gap(P_rest, vertebra, pose_name):
    """Signed distance (mm, + inside the body) from points fixed to `vertebra` to the posed skin; the least over the points."""
    X, tree, S, N = posed(pose_name)
    sm = scene()["sm"]
    Q = sm.apply(X[BONE_OF[vertebra]], P_rest)
    d, i = tree.query(Q)
    # the sign is only trusted near the skin: a point over 15 mm from the nearest sample is taken as inside (every boss here starts
    # inside the trunk), because the nearest sample's normal says nothing at that distance
    sign = np.where((np.einsum("ij,ij->i", Q - S[i], N[i]) <= 0) | (d > 15.0), 1.0, -1.0)
    return sign * d


def skin(layout, kind=None, pose_names=None):
    """S2 per (vertebra, tendon): {pose: least gap from the boss surface to the skin, mm}."""
    pn = pose_names or list(poses())
    out = {}
    kind = kind or layout["kind"]
    for key, (top, bot) in segments(layout).items():
        P, _ = boss_points(top, bot, kind, station=3.0, ncirc=12)
        out[key] = {p: float(skin_gap(P, key[0], p).min()) for p in pn}
    return out


# ------------------------------------------------------------------------------------------------ small helpers

def rnd(x, n=3):
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, (float, np.floating)):
        return round(float(x), n) + 0.0
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def dump(path, doc):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(rnd(doc, 4), indent=1, sort_keys=True) + "\n", encoding="utf-8")
