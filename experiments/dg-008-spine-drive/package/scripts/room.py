"""dg-008: room for the spine drive shafts on the real outline (pelvis, abdomen, twist joint). One entry point:

    python experiments/dg-008-spine-drive/package/scripts/room.py

Writes package/data/room.json and package/figures/room_{pelvis_side,pelvis_front,twist_top}.png. numpy, scipy, matplotlib only.
With --no-link it leaves the link's input sectors off both bend shafts and writes package/data/room_nolink.json only.

Meshes: package/inputs/meshes (gitignored; 2 mm decimated fits from analysis/torso_skeleton_fit.py and analysis/ribcage_fit.py, see
experiments/dg-006-spine-column-r2/package/data/levels_note.md section 1 for the commands). The script stops unless their sha256 match
the committed records data/skeleton/torso_fit.json and ribcage_fit.json. Skin: cad/workbench/mesh/freyja-body-v3-workbench.obj, which is
data/makehuman/freyja-body-v3.obj in the workbench frame.

Frame: mm, x anterior, y up, z right. The pelvis work uses the S1 frame at the L5/S1 pivot: a forward along the S1 plate, u up its normal,
z right; "drop" d is -u of the shaft centre and "shift" is its a.
Method: candidate solids are analytic (sectors, cylinders); every obstacle is a point cloud (bone 1 to 1.5 mm, skin 2.5 mm, keep-outs 3 mm) and the
clearance is the least signed distance from the cloud to the solid, negative when a point is inside it. The best positions are re-checked
the other way round, solids sampled as clouds against voxel obstacles. The inner envelope is 5 mm inside the skin (adr-0007), so 5 mm is
taken off the skin distance.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
ROOT = PKG.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "experiments/dg-007-spine-column-r3/package/scripts")]
import drivelib as dl  # noqa: E402
import meshlib as ml  # noqa: E402

MESH = PKG / "inputs" / "meshes"
SKIN = ROOT / "cad/workbench/mesh/freyja-body-v3-workbench.obj"
TWIST = ROOT / "experiments/dg-007-spine-column-r3/package/data/twist_choice.json"
SHELL = 5.0
RAD = math.pi / 180

# Design inputs. [ticket] = given in the run's request; [design] = chosen here; else the source is named.
K = {
    "tendon_d": 4.0,
    "plate_below_disc": 8.78 + 5.0,     # S1 face 8.78 mm below the disc mid-plane, plate 5 mm (dg-007 spec sections 3 and 4)
    "pivot_ap": -1.0, "pivot_drop": 1.0,  # dg-007 spec 4.1, L5/S1
    "cup_r": 13.5, "cup_below_pivot": 15.0,  # seat OD 27; 12 mm sphere + 3 mm seat [design]
    "back": 45.40, "front": 25.88, "side": 33.35, "pair_z": 9.0,
    "anchor_deg": 10.0,                 # [design] arc past the last wrap for the tendon terminal
    "rim": 2.0,                         # [design] sector metal stands half a cable outside the pitch radius
    "fb_shaft_d": 25.0, "fb_t": 30.0, "brg_od": 42.0, "brg_w": 9.0,          # [ticket]
    "side_shaft_d": 25.0, "side_span": 30.0, "side_t": 12.0,                  # the same 25 mm shaft and 6905 pair as forward-back (interface.py); span [design]: sector 12 + link disc 12 + 6
    "link_t": 12.0,                     # [design] the link's input sector: four 3.18 mm grooves at 3 mm pitch; modelled as a full disc at the tendon sector's radius, so any link direction is covered
    "hip_can": (107.5, 43.5), "hip_ball_r": 45.0,   # bodyplan/splits/jnt.hip.yaml; the 45 mm joint sphere is dg-001's [design]
}
LINK = "--no-link" not in sys.argv      # default: the link's input sector is on each bend shaft; --no-link writes data/room_nolink.json and no figures
CASES = {"A1": {"Rb": 45.4, "Rf": 25.88, "stroke": (55.4, 18.8), "Rs": 33.35, "side_stroke": 23.9},
         "A2": {"Rb": 87.7, "Rf": 50.0, "stroke": (28.7, 9.7), "Rs": 50.0, "side_stroke": 15.9}}
# dg-001 (branch exp/daedalus-dg-001-hip-arch, package/results/fit_packs.json; cited by record 0010, proposed, not on main). Frame H: origin
# the right hip joint centre, x forward, y left, z up. Zero pose; the carrier and thigh cans move with the leg.
ADR10 = {
    "pelvis_can": {"id": "hip/ake90-8x2+ak80-64/PC/none/turn-27 (record 0010 D4b)", "cans": [
        ([-25.132, 30.2646, 68.2361], [-0.0375, 0.0586, 0.9976], 107.5, 43.5), ([6.3463, -2.6824, -101.3413], [0.3776, -0.2769, 0.8836], 107.5, 43.5)]},
    "both_on_link": {"id": "hip/ake90-8x2+ak80-64/CC/none/turn-25 (record 0010 D4c)", "cans": [
        ([5.4277, -2.0551, -125.1959], [-0.221, 0.2673, 0.9379], 107.5, 43.5), ([12.2052, 2.1467, -73.1394], [-0.2502, 0.274, 0.9286], 107.5, 43.5)]}}


def r1(x, n=1):
    if isinstance(x, dict):
        return {k: r1(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [r1(v, n) for v in x]
    if isinstance(x, (bool, np.bool_, str)) or x is None:
        return bool(x) if isinstance(x, np.bool_) else x
    if isinstance(x, (int, np.integer)):
        return int(x)
    return round(float(x), n) + 0.0


# ---------------------------------------------------------------------------------------------------------------------------------- solids
class Sector:
    """Pie sector (half angle b) of radius R about an axis through c, thickness t. ref is the middle direction; b >= pi is a disc."""

    def __init__(s, c, axis, ref, R, b, t, name=""):
        s.c, s.w = np.asarray(c, float), np.asarray(axis, float) / np.linalg.norm(axis)
        ref = np.asarray(ref, float) - (np.asarray(ref, float) @ s.w) * s.w
        s.e = ref / np.linalg.norm(ref)
        s.f = np.cross(s.w, s.e)
        s.R, s.b, s.h, s.name = float(R), min(float(b), math.pi), t / 2, name

    def sdf(s, P):
        d = np.asarray(P) - s.c
        x, y, h = d @ s.e, np.abs(d @ s.f), np.abs(d @ s.w)
        rad = np.hypot(x, y) - s.R
        if s.b < math.pi - 1e-9:
            sb, cb = math.sin(s.b), math.cos(s.b)
            q = np.clip(y * sb + x * cb, 0, s.R)
            m = np.hypot(y - sb * q, x - cb * q)
            rad = np.maximum(rad, m * np.sign(cb * y - sb * x))
        dh = h - s.h
        return np.where((rad <= 0) & (dh <= 0), np.maximum(rad, dh), np.hypot(np.maximum(rad, 0), np.maximum(dh, 0)))

    def cloud(s, sp=2.0):
        rs = np.linspace(0, s.R, max(2, int(s.R / sp) + 1))
        hs = np.linspace(-s.h, s.h, max(2, int(2 * s.h / sp) + 1))
        P = []
        for r in rs:
            n = max(1, int(2 * s.b * r / sp) + 1)
            th = np.linspace(-s.b, s.b, n)
            ring = r * (np.cos(th)[:, None] * s.e + np.sin(th)[:, None] * s.f)
            P += [s.c + ring + h * s.w for h in hs]
        return np.vstack(P)

    def outline(s, n=60):
        th = np.linspace(-s.b, s.b, n)
        ring = s.c + s.R * (np.cos(th)[:, None] * s.e + np.sin(th)[:, None] * s.f)
        return ring if s.b >= math.pi - 1e-9 else np.vstack([s.c, ring, s.c])


def rod(c, axis, d, length, name=""):
    axis = np.asarray(axis, float)
    ref = np.cross(axis, [0.3, 0.5, 0.81])
    return Sector(c, axis, ref, d / 2, math.pi, length, name)


def least(solids, P):
    return min(float(s.sdf(P).min()) for s in solids)


def sd_all(solids, P):
    return np.min([s.sdf(P) for s in solids], axis=0)


# ---------------------------------------------------------------------------------------------------------------------------------- meshes
def load():
    want = {}
    for f in ("torso_fit.json", "ribcage_fit.json"):
        for g in json.loads((ROOT / "data/skeleton" / f).read_text(encoding="utf-8"))["meshes"].values():
            want[Path(g["file"]).name] = g["sha256_12"]
    shas = {}
    for n in ("skeleton-pelvis", "skeleton-lumbar", "skeleton-discs", "ribcage-spine", "ribcage-ribs", "ribcage-cartilage", "ribcage-sternum"):
        p = MESH / f"freyja-{n}.obj"
        if not p.exists():
            sys.exit(f"mesh absent: package/inputs/meshes/{p.name} (regenerate, see the docstring)")
        shas[p.name] = ml.sha12(p)
        if shas[p.name] != want[p.name]:
            sys.exit(f"{p.name}: sha {shas[p.name]} is not the committed record's {want[p.name]}")
    m = {}
    for n in shas:
        m.update(ml.read_obj(MESH / n))
    skin = ml.merge(list(ml.read_obj(SKIN).values()))
    shas[SKIN.name] = ml.sha12(SKIN)
    shas["data/makehuman/freyja-body-v3.obj"] = ml.sha12(ROOT / "data/makehuman/freyja-body-v3.obj")
    return m, skin, shas


def pts(mesh, sp, box=None):
    V, F = mesh
    if box is not None:
        lo, hi = np.array(box[0]) - 10, np.array(box[1]) + 10
        T = V[F]
        keep = ((T.max(1) > lo) & (T.min(1) < hi)).all(1)
        F = F[keep]
        if not len(F):
            return np.empty((0, 3))
        used, inv = np.unique(F, return_inverse=True)
        V, F = V[used], inv.reshape(F.shape)
    P = ml.sample_tris(V, F, sp)
    key = np.unique(np.round(P / (sp / 2)).astype(np.int32), axis=0, return_index=True)[1]
    P = P[np.sort(key)]
    return P if box is None else P[((P > lo + 10) & (P < hi - 10)).all(1)]


class Vox:
    def __init__(s, lo, hi, h):
        s.o, s.h = np.array(lo, float), h
        s.shape = tuple(int(round((b - a) / h)) for a, b in zip(lo, hi))

    def fill(s, mesh):
        return ml.voxelize(*mesh, s.o, s.shape, s.h)

    def centres(s, occ):
        return s.o + (np.argwhere(occ) + 0.5) * s.h

    def at(s, F, P, out=0):
        i = np.floor((P - s.o) / s.h).astype(int)
        ok = ((i >= 0) & (i < s.shape)).all(1)
        r = np.full(len(P), out, dtype=float)
        r[ok] = F[tuple(i[ok].T)]
        return r


# ------------------------------------------------------------------------------------------------------------------------------ the S1 frame
class S1:
    def __init__(s, lv):
        L = next(q for q in lv if q["level"] == "L5/S1")
        f = L["frame"]
        s.n = np.array([f["n"][0], f["n"][1], 0.0])     # sagittal-plane frame: the 0.5 deg of side tilt in the fit is dropped
        s.n /= np.linalg.norm(s.n)
        s.a = np.array([s.n[1], -s.n[0], 0.0])
        s.z = np.array([0.0, 0.0, 1.0])
        disc = np.array([L["disc"]["centre_mm"][0], L["disc"]["centre_mm"][1], 0.0])
        s.pivot = disc + K["pivot_ap"] * s.a - K["pivot_drop"] * s.n
        s.u_plate = -(K["plate_below_disc"] - K["pivot_drop"])

    def g(s, a, u, z=0.0):
        return s.pivot + a * s.a + u * s.n + z * s.z


def tangent(p, c, R, side):
    """Line from exit point p (a, u) to the circle (c, R), leaving the circle's centre on the front (side=-1, back tendon) or back (side=+1)."""
    p, c = np.asarray(p, float), np.asarray(c, float)
    v = c - p
    L = np.linalg.norm(v)
    if L <= R:
        return None
    best = None
    for sg in (-1, 1):
        t_ang = math.atan2(v[1], v[0]) + sg * math.asin(R / L)
        t = np.array([math.cos(t_ang), math.sin(t_ang)])
        T = p + t * math.sqrt(L * L - R * R)
        cross = t[0] * v[1] - t[1] * v[0]        # > 0: the centre is on the left of the cable's direction
        if cross * side < 0:                     # going down, left is front
            best = (t, T)
    t, T = best
    turn = math.degrees(math.acos(np.clip(-t[1], -1, 1)))
    return {"turn_deg": turn, "T": T, "dir": (T - c) / R, "t": t}


def fb_module(f, case, shift, drop, span, split=False):
    """Forward-back shaft module centred at (shift, -drop): two swept sectors, shaft, two bearings. span = length between bearings."""
    c = CASES[case]
    C2 = np.array([shift, -drop])
    ctr = f.g(shift, -drop)
    out, info = [], {}
    up = sum(c["stroke"])
    dn = up + K["anchor_deg"]
    for nm, a0, R, side in (("back", -K["back"], c["Rb"], -1), ("front", K["front"], c["Rf"], 1)):
        t = tangent((a0, f.u_plate), C2, R, side)
        if t is None:
            return None, None
        # contact direction; "up" rotates it against the cable direction t, "down" along it. Swept body: +up above, -dn below.
        mid = (dn - up) / 2 * RAD
        e = t["dir"] * math.cos(mid) + t["t"] * math.sin(mid)
        out.append(Sector(ctr, f.z, e[0] * f.a + e[1] * f.n, R + K["rim"], (up + dn) / 2 * RAD, K["fb_t"], f"{nm} sector"))
        info[nm] = t
    out.append(rod(ctr, f.z, K["fb_shaft_d"], span + 2 * K["brg_w"], "shaft"))
    for sg in (-1, 1):
        out.append(rod(ctr + sg * (span + K["brg_w"]) / 2 * f.z, f.z, K["brg_od"], K["brg_w"], "bearing"))
    if LINK:
        # between the bearings beside the tendon sectors where the spacing allows, else outboard of one bearing (overhung)
        inboard = span / 2 >= K["fb_t"] / 2 + K["link_t"]
        zc = K["fb_t"] / 2 + K["link_t"] / 2 if inboard else span / 2 + K["brg_w"] + K["link_t"] / 2
        out.append(rod(ctr + zc * f.z, f.z, 2 * (c["Rb"] + K["rim"]), K["link_t"], "link input sector"))
        info["link_sector"] = "inboard" if inboard else "overhung"
    return out, info


def side_module(f, case, shift, drop):
    c = CASES[case]
    ctr = f.g(shift, -drop)
    up = 2 * c["side_stroke"]
    dn = up + K["anchor_deg"]
    out, turns = [], []
    for sg in (-1, 1):
        t = tangent((sg * K["side"], f.u_plate), (0.0, -drop), c["Rs"], 1 if sg > 0 else -1)
        if t is None:
            return None, None
        mid = (dn - up) / 2 * RAD
        e = t["dir"] * math.cos(mid) + t["t"] * math.sin(mid)
        out.append(Sector(ctr, f.a, e[0] * f.z + e[1] * f.n, c["Rs"] + K["rim"], (up + dn) / 2 * RAD, K["side_t"], "side sector"))
        # cable direction in 3D: from the plate exit at a = 0 to the tangent point at a = shift
        T = np.array([shift, t["T"][1], t["T"][0]])
        v = T - np.array([0.0, f.u_plate, sg * K["side"]])
        turns.append(math.degrees(math.acos(np.clip(-v[1] / np.linalg.norm(v), -1, 1))))
        out[-1].T = T
    # tendon sector at a = shift (the tendons' plane); the link disc beside it; a bearing at each end
    lo, hi = -(K["side_t"] / 2 + 3.0), -(K["side_t"] / 2 + 3.0) + K["side_span"]
    out.append(rod(ctr + (lo + hi) / 2 * f.a, f.a, K["side_shaft_d"], K["side_span"] + 2 * K["brg_w"], "side shaft"))
    for e in (lo - K["brg_w"] / 2, hi + K["brg_w"] / 2):
        out.append(rod(ctr + e * f.a, f.a, K["brg_od"], K["brg_w"], "side bearing"))
    if LINK:
        out.append(rod(ctr + (K["side_t"] / 2 + K["link_t"] / 2) * f.a, f.a, 2 * (c["Rs"] + K["rim"]), K["link_t"], "side link input sector"))
    return out, {"turn_deg": max(turns), "T": [o.T for o in out[:2]]}


def seg(p, q, sp=1.5):
    n = max(2, int(np.linalg.norm(q - p) / sp) + 1)
    return p + np.linspace(0, 1, n)[:, None] * (q - p)


def main():
    col, _, _ = dl.column()
    lv = json.loads((PKG / "inputs/r2/package/data/levels.json").read_text(encoding="utf-8"))["levels"]
    lv = [next(q for q in lv if q["level"] == c["level"]) for c in col]
    f = S1(lv)
    M, skin, shas = load()
    pf = json.loads((ROOT / "data/skeleton/torso_fit.json").read_text(encoding="utf-8"))["pelvis_map"]["anchors_freyja_mm"]
    hjc = {"R": np.array(pf["hjc_r"]), "L": np.array(pf["hjc_l"])}
    out = {"schema": "dg-008-room/1", "generated_by": "experiments/dg-008-spine-drive/package/scripts/room.py", "frame": "mm, x anterior, y up, z right; a forward and u up in the S1 plate's frame at the L5/S1 pivot",
           "inputs_sha12": dict(sorted(shas.items())), "constants": {k: list(v) if isinstance(v, tuple) else v for k, v in K.items()}, "cases": {k: dict(v, stroke=list(v["stroke"])) for k, v in CASES.items()},
           "accuracy": "meshes decimated to 2 mm: every clearance is about +/-1 mm; volumes on 1 mm voxels",
           "s1_frame": {"pivot_mm": r1(f.pivot), "down_normal": r1(-f.n, 3), "forward": r1(f.a, 3), "plate_underside_below_pivot_mm": r1(-f.u_plate, 2)}, "hip_joint_centres_mm": {k: r1(v) for k, v in hjc.items()}}

    # ------------------------------------------------------------------------------------------------------------------- pelvis obstacles
    box = ([-140, 770, -200], [160, 1060, 200])
    sac = M["sacrum_(NIH_3D_female)"]
    hipb = ml.merge([M["left_hip_bone_(NIH_3D_female)"], M["right_hip_bone_(NIH_3D_female)"]])
    l5 = pts(M["fifth_lumbar_vertebra"], 1.5)
    c5 = col[-1]
    l5_all = [l5]
    for ang, ax in ((-c5["flex"], f.z), (c5["ext"], f.z), (c5["lb"], f.a), (-c5["lb"], f.a)):   # + about z tips the spine back
        l5_all.append(ml.rotate(l5, f.pivot, ax, ang))
    pl = [f.g(a, u, z) for a in np.arange(-52, 32.1, 2) for u in (f.u_plate, f.u_plate + 5) for z in np.arange(-40, 40.1, 2)]
    th = np.linspace(0, 2 * math.pi, 48)
    pl += [f.g(r * math.cos(t), -K["cup_below_pivot"], r * math.sin(t)) for r in (0, 5, 10, K["cup_r"]) for t in th]
    obs = {"skin (5 mm inner envelope)": pts(skin, 2.5, box), "hip bones": pts(hipb, 1.5, box),
           "S1 plate and cup": np.array(pl), "L5, its full range": np.vstack(l5_all)}
    off = {"skin (5 mm inner envelope)": SHELL}

    def toG(side, v, vec=False):
        w = np.array([v[0], v[2], -v[1] if side == "R" else v[1]], float)     # frame H (x fwd, y left, z up); left is the mirror image
        return w if vec else hjc[side] + w
    balls = np.vstack([hjc[s] + K["hip_ball_r"] * np.array([[math.sin(t) * math.cos(p), math.cos(t), math.sin(t) * math.sin(p)] for t in np.linspace(0, math.pi, 40) for p in np.linspace(0, 2 * math.pi, 80)]) for s in "LR"])
    hipsol = {"stand-in: listed can on each hip centre, axis along z": [rod(hjc[s], [0, 0, 1], *K["hip_can"], name=f"hip can {s}") for s in "LR"]}
    for k, v in ADR10.items():
        hipsol[f"record 0010 (proposed), {k}"] = [rod(toG(s, c), toG(s, a, True), d, ln, f"{k} {s}") for s in "LR" for c, a, d, ln in v["cans"]]
    hips = {"none": np.empty((0, 3))}
    for k, sol in hipsol.items():
        hips[k] = np.vstack([s.cloud(3.0) for s in sol] + [balls])
    HN = list(hips)
    out["hip_keepouts"] = {"note": "Harmonia (bodyplan/splits/jnt.hip.yaml) lists sizes only and decisions/ on this branch has no record 0010, so no hip actuator position is adopted. Positions found: dg-001's placements on the branch exp/daedalus-dg-001-hip-arch, cited by proposed record 0010. "
                                   "They were packed before record 0048 moved the hip line 21 mm forward in the sculpt, so they are carried here relative to the hip centre and their own skin margin has changed. The 45 mm joint ball is in every keep-out but 'none'.",
                           "positions": {k: [{"part": s.name, "centre_mm": r1(s.c), "axis": r1(s.w, 3), "d_l_mm": [2 * s.R, 2 * s.h]} for s in v] for k, v in hipsol.items()},
                           "can_to_inner_envelope_mm": {k: r1(min(float(s.sdf(obs["skin (5 mm inner envelope)"]).min()) for s in v if s.c[1] > hjc["R"][1] - 5) - SHELL) if any(s.c[1] > hjc["R"][1] - 5 for s in v) else None for k, v in hipsol.items()}}

    vx = Vox([-120, 820, -90], [80, 1000, 90], 1.0)
    sacV = vx.centres(vx.fill(sac))
    coxV = vx.centres(vx.fill(M["coccyx_(NIH_3D_female)"]))
    out["sacrum_ml"], out["coccyx_ml"] = r1(len(sacV) / 1000), r1(len(coxV) / 1000)
    out["bone_rule"] = "must stay: hip bones, L5 over its own range, the S1 plate. Replaceable, reported as a volume: sacrum and coccyx (both are parts of the pelvis frame; the coccyx carries nothing here)"

    def score(sol, hipkeys=HN):
        cl = {k: least(sol, P) - off.get(k, 0) for k, P in obs.items()}
        worst = min(cl, key=cl.get)
        h = {k: least(sol, hips[k]) if len(hips[k]) else None for k in hipkeys}
        return {"clear": cl, "least": cl[worst], "hits": worst, "hip": h, "sacrum_ml": float((sd_all(sol, sacV) <= 0).sum()) / 1000,
                "coccyx_ml": float((sd_all(sol, coxV) <= 0).sum()) / 1000}

    def row(s):
        return {"least_mm_without_hip": r1(s["least"]), "nearest": s["hits"], "by_obstacle_mm": r1(s["clear"]), "hip_mm": r1(s["hip"]), "sacrum_replaced_ml": r1(s["sacrum_ml"]), "coccyx_replaced_ml": r1(s["coccyx_ml"])}

    def side_tendon_pts(shift, T):
        return np.vstack([seg(np.array([0, f.u_plate, sg * K["side"]]), t) for sg, t in zip((-1, 1), T)]) @ np.vstack([f.a, f.n, f.z]) + f.pivot

    straight_side = np.vstack([seg(f.g(0, f.u_plate, sg * K["side"]), f.g(0, -130, sg * K["side"])) for sg in (-1, 1)])

    # ------------------------------------------------------------------------------------------- 2a. straight below the pivot, the drop scan
    out["drop_scan"] = {}
    fb_score = {}
    for case in CASES:
        for span in (90, 60, 30):
            rows = []
            for d in range(15, 125, 5):
                sol, inf = fb_module(f, case, 0.0, d, span)
                if sol is None:
                    rows.append({"drop_mm": d, "possible": False, "why": "the tendon's exit from the plate is inside the sector"})
                    continue
                s = score(sol)
                fb_score.setdefault((case, span), {})[0.0, d] = s
                rows.append(dict(row(s), drop_mm=d, possible=True, turn_back_deg=r1(inf["back"]["turn_deg"]), turn_front_deg=r1(inf["front"]["turn_deg"]),
                                 straight_side_tendons_mm=r1(least(sol, straight_side) - K["tendon_d"] / 2)))
            out["drop_scan"][f"{case} span {span}"] = rows
    print("drop scan done")

    # ------------------------------------------------------------------------------------ 2b. the whole sagittal plane (front of, behind the sacrum)
    grid = {}
    zones = {"below S1 (shift -20 to +20)": lambda a: abs(a) <= 20, "in front of the sacrum (shift over +20)": lambda a: a > 20, "behind (shift under -20)": lambda a: a < -20}
    out["plane_scan"] = {"rule": "5 mm steps; for each zone and hip keep-out the position with the most clearance, and the least drop that clears by 2 mm (twice the mesh error)"}
    for case in CASES:
        for span in (90, 30):
            G = []
            for a in range(-80, 105, 5):
                for d in range(15, 175, 5):
                    sol, inf = fb_module(f, case, a, d, span)
                    if sol is None:
                        continue
                    lim = min(least(sol, obs["S1 plate and cup"]), least(sol, obs["skin (5 mm inner envelope)"]) - SHELL)
                    if lim < -15:
                        continue
                    G.append((a, d, score(sol), inf))
                    fb_score[case, span][a, d] = G[-1][2]
            grid[case, span] = G
            res = {}
            for hk in HN:
                for zn, zf in zones.items():
                    Q = [(min(s["least"], s["hip"][hk] if s["hip"][hk] is not None else 1e9), a, d, s, i) for a, d, s, i in G if zf(a)]
                    if not Q:
                        res.setdefault(hk, {})[zn] = None
                        continue

                    def pack(q):
                        hipc = q[3]["hip"][hk]
                        return {"shift_mm": q[1], "drop_mm": q[2], "least_mm": r1(q[0]), "hits": "hip keep-out" if hipc is not None and hipc < q[3]["least"] else q[3]["hits"], "sacrum_replaced_ml": r1(q[3]["sacrum_ml"]),
                                "idler_turn_back_deg": r1(q[4]["back"]["turn_deg"]), "idler_turn_front_deg": r1(q[4]["front"]["turn_deg"])}
                    fit = [q for q in Q if q[0] >= 2]
                    res.setdefault(hk, {})[zn] = {"most_clearance": pack(max(Q, key=lambda q: q[0])), "positions_clear_by_2mm": len(fit),
                                                  "least_turn_clear_by_2mm": pack(min(fit, key=lambda q: (max(q[4]["back"]["turn_deg"], q[4]["front"]["turn_deg"]), q[2]))) if fit else None,
                                                  "least_sacrum_clear_by_2mm": pack(min(fit, key=lambda q: (q[3]["sacrum_ml"], q[2]))) if fit else None}
            out["plane_scan"][f"{case} span {span}"] = res
    print("plane scan done")

    # ------------------------------------------------------------------------------------------------ 2c. both shafts together
    out["pair_scan"] = {"rule": "forward-back module straight below the pivot (no idler) or anywhere in the plane, side module scanned over shift -60 to +100 in 10 mm steps and drop 20 to 170 in 5 mm steps; clearances include module to module and every tendon (4 mm) to the other module. "
                                "'best' has the most clearance; 'gentlest' is the pair whose largest tendon turn is least, among those that clear by 2 mm."}

    side_all = {}
    for case in CASES:
        L = []
        for a in range(-60, 105, 10):
            for d in range(20, 175, 5):
                sol, inf = side_module(f, case, a, d)
                if sol is None or least(sol, obs["S1 plate and cup"]) < 0 or least(sol, obs["skin (5 mm inner envelope)"]) < SHELL:
                    continue
                s = score(sol)
                if s["least"] >= 0:
                    cl = np.vstack([q.cloud(5.0) for q in sol])
                    L.append((a, d, sol, inf, s, cl, side_tendon_pts(a, inf["T"])[::3]))
        side_all[case] = L

    def pairs(case, span, fbs, hk):
        def with_hip(s):
            return min(s["least"], s["hip"][hk] if s["hip"][hk] is not None else 1e9)
        sides = sorted([(with_hip(q[4]),) + q for q in side_all[case] if with_hip(q[4]) >= 0], key=lambda q: (-q[0], q[1], q[2]))
        best, comp = None, None
        for fa, fd in fbs:
            fb, finf = fb_module(f, case, fa, fd, span)
            if fb is None:
                continue
            fs = fb_score[case, span].get((fa, fd))
            if fs is None:
                continue
            fm = with_hip(fs)
            if fm < 0:
                continue
            tn = np.vstack([seg(f.g(a0, f.u_plate, sg * K["pair_z"]), f.g(*finf[n]["T"], sg * K["pair_z"]), 4.0) for n, a0 in (("back", -K["back"]), ("front", K["front"])) for sg in (-1, 1)])
            for m, a, d, sol, inf, s, cl, st in sides:
                m2 = min(m, fm)
                if best and m2 <= best["m"] and (m2 < 2 or (comp is not None and max(finf["back"]["turn_deg"], finf["front"]["turn_deg"], inf["turn_deg"]) >= comp["turn"] - 0.01)):
                    continue
                p2 = least(sol, tn) - 2
                p1 = least(fb, st) - 2 if p2 > (best["m"] if best else -1e9) or p2 >= 2 else p2
                p0 = least(fb, cl) if min(p1, p2) > (best["m"] if best else -1e9) or min(p1, p2) >= 2 else min(p1, p2)
                t = min(m, fm, p0, p1, p2)
                rec = {"m": t, "turn": max(finf["back"]["turn_deg"], finf["front"]["turn_deg"], inf["turn_deg"]), "depth": max(fd, d), "fb": [fa, fd], "side": [a, d], "module_to_module": p0, "side_tendons_to_fb_module": p1, "fb_tendons_to_side_module": p2, "fb_least": fm, "side_least": m, "side_hits": s["hits"],
                       "fb_hits": fs["hits"], "turn_side_deg": inf["turn_deg"], "turn_back_deg": finf["back"]["turn_deg"], "turn_front_deg": finf["front"]["turn_deg"]}
                if best is None or t > best["m"]:
                    best = rec
                if t >= 2 and (comp is None or (rec["turn"], -rec["m"]) < (comp["turn"] - 0.01, -comp["m"])):
                    comp = rec
        for q in (best, comp):
            if q and "sacrum_ml" not in q:
                v = np.minimum(sd_all(fb_module(f, case, *q["fb"], span)[0], sacV), sd_all(side_module(f, case, *q["side"])[0], sacV))
                q["sacrum_ml"] = float((v <= 0).sum()) / 1000
        return best, comp, len(sides)

    chosen = {}
    for case in CASES:
        for span in (90, 60, 30):
            for hk in HN:
                fbs = [(0.0, d) for d in range(15, 125, 5)]
                tag = "straight below"
                b, cp, ns = pairs(case, span, fbs, hk)
                rec = {"straight_below": {"best": b, "gentlest": cp}, "side_positions_that_fit_alone": ns}
                if (b is None or b["m"] < 2) and span != 60:
                    G = [(min(s["least"], s["hip"][hk] if s["hip"][hk] is not None else 1e9), a, d) for a, d, s, _ in grid[case, span]]
                    G = sorted([g for g in G if g[0] >= 2], key=lambda g: (-g[0], g[1], g[2]))[:40]
                    b2, c2, _ = pairs(case, span, [(a, d) for _, a, d in G], hk)
                    rec["anywhere"] = {"best": b2, "gentlest": c2, "note": "forward-back module at the 40 roomiest positions of plane_scan"}
                    tag, cp = "anywhere", c2 or b2
                chosen[case, span, hk] = (tag, cp or b)
                out["pair_scan"][f"{case} span {span} | hip: {hk}"] = r1(rec)
    print("pairs done")

    best_drop = max((r for r in out["drop_scan"]["A1 span 30"] if r["possible"]), key=lambda r: r["least_mm_without_hip"])["drop_mm"]
    key = [k for k in HN if "pelvis_can" in k][0]
    mod, _ = fb_module(f, "A1", 0.0, best_drop, 30)
    sh = []
    for dx in range(0, 65, 5):
        cs = [rod(s.c + np.array([dx, 0, 0]), s.w, 2 * s.R, 2 * s.h) for s in hipsol[key] if s.c[1] > 900]
        sh.append({"moved_forward_mm": dx, "to_A1_module_mm": r1(least(mod, np.vstack([q.cloud(3.0) for q in cs]))), "to_inner_envelope_mm": r1(least(cs, obs["skin (5 mm inner envelope)"]) - SHELL),
                   "to_joint_ball_mm": r1(min(least(cs, balls), 1e9))})
    out["pelvis_can_moved_forward"] = {"module": f"A1 straight below at drop {best_drop}, bearings beside the sector", "what": "record 0010's pelvis cans slid forward, neutral pose only; not checked over the hip's range", "rows": sh}

    # ------------------------------------------------------------------ forward check of the chosen A1: solids sampled, tested against voxels
    ref = chosen["A1", 30, "none"][1] or chosen["A1", 90, "none"][1]
    vb = Vox([-140, 780, -190], [160, 1060, 190], 1.5)
    sk_in = vb.fill(ml.crop(*skin, lambda c: (c[:, 1] > 700) & (c[:, 1] < 1150)))
    sk_d = distance_transform_edt(sk_in) * vb.h
    hb = vb.fill(hipb)
    if ref:
        fb, fi = fb_module(f, "A1", *ref["fb"], 30)
        sm, si = side_module(f, "A1", *ref["side"])
        P = np.vstack([s.cloud(2.0) for s in fb + sm])
        out["forward_check_A1"] = {"what": "A1 with bearings beside the sector, the 'gentlest' pair, sampled at 2 mm against 1.5 mm voxels", "fb": r1(ref["fb"]), "side": r1(ref["side"]), "points": len(P), "outside_inner_envelope": int((vb.at(sk_d, P) < SHELL).sum()),
                                   "least_depth_under_skin_mm": r1(vb.at(sk_d, P).min()), "in_hip_bone_deeper_than_1_5mm": int(((vb.at(hb, P) > 0) & (cKDTree(obs["hip bones"]).query(P)[0] > 1.5)).sum())}

    # --------------------------------------------------------------------------------------------------------- 3. motor zones and routes
    h = 4.0
    vr = Vox([-140, 780, -192], [172, 1444, 192], h)
    skr = vr.fill(ml.crop(*skin, lambda c: (c[:, 1] > 700) & (c[:, 1] < 1500) & (np.abs(c[:, 2]) < 230)))
    depth = distance_transform_edt(skr) * h
    names = [n for n in M if any(w in n for w in ("vertebra", "rib", "cartilage", "hip_bone", "sacrum", "coccyx", "disc", "sternum", "manubrium", "xiphoid"))]
    bone = np.zeros(vr.shape, bool)
    for n in names:
        if M[n][0][:, 1].max() > 780 and M[n][0][:, 1].min() < 1444:
            P = pts(M[n], 2.0)
            i = np.floor((P - vr.o) / h).astype(int)
            i = i[((i >= 0) & (i < vr.shape)).all(1)]
            bone[tuple(i.T)] = True
            if "vertebra" in n or "sacrum" in n or "hip_bone" in n:
                bone |= vr.fill(M[n])
    g = np.stack(np.meshgrid(*[vr.o[k] + (np.arange(vr.shape[k]) + 0.5) * h for k in range(3)], indexing="ij"), -1).reshape(-1, 3)
    # the ribcage as a closed wall only where it is bone: a route may leave between ribs, so chest routes are kept inside by the target
    from scipy.sparse.csgraph import connected_components  # noqa: F401  (kept local: only this part uses the graph)
    offs = [o for o in np.ndindex(3, 3, 3) if (np.array(o) - 1).tolist() > [0, 0, 0]]

    def route(free, src, tgts):
        ids = -np.ones(vr.shape, int)
        ids[free] = np.arange(free.sum())
        I, J, W = [], [], []
        for o in offs:
            o = np.array(o) - 1
            a = tuple(slice(max(0, -k), n - max(0, k)) for k, n in zip(o, vr.shape))
            b = tuple(slice(max(0, k), n - max(0, -k)) for k, n in zip(o, vr.shape))
            ok = free[a] & free[b]
            I.append(ids[a][ok]); J.append(ids[b][ok]); W.append(np.full(ok.sum(), h * np.linalg.norm(o)))
        n = int(free.sum())
        C = coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), (n, n)).tocsr()
        gp = g[free.ravel()]
        T = cKDTree(gp)
        ds, i0 = T.query(src)
        D = dijkstra(C, directed=False, indices=i0)
        res = []
        for t in tgts:
            dt, k = T.query(t)
            v = D[k]
            res.append({"straight_mm": float(np.linalg.norm(np.asarray(t) - src)), "routed_mm": float(v + ds + dt) if np.isfinite(v) else None})
        return res

    if ref:
        ctr = f.g(ref["fb"][0], -ref["fb"][1])
        modsol = fb + sm
        zone = {"pelvis cavity": lambda P: (P[:, 1] > 850) & (P[:, 1] < 975), "abdomen, in front of the column": lambda P: (P[:, 1] > 990) & (P[:, 1] < 1150) & (P[:, 0] > 40), "chest, inside the ribs": lambda P: (P[:, 1] > 1180) & (P[:, 1] < 1400) & (np.abs(P[:, 2]) < 90)}
        out["motor_zones"] = {"from": "centre of the forward-back shaft, A1 gentlest pair, bearings beside the sector", "from_mm": r1(ctr), "routing": "shortest path on a 4 mm grid, 26 neighbours (up to about 8 % long), 8 mm inside the inner envelope, 6 mm off bone; the sacrum is open to the route because the module replaces its core; "
                              "the zone point is the centre of the largest free ball", "hip": {}}
        for hk in HN:
            hsd = np.full(len(g), 1e9)
            if hk != "none":
                hsd = np.minimum(sd_all(hipsol[hk], g), np.min([np.linalg.norm(g - hjc[s], axis=1) - K["hip_ball_r"] for s in "LR"], axis=0))
            hsd = hsd.reshape(vr.shape)
            msd = sd_all(modsol, g).reshape(vr.shape)
            bd = distance_transform_edt(~bone) * h
            room = np.minimum.reduce([depth - SHELL, bd, hsd, msd])
            sacb = binary_dilation(vr.fill(sac), iterations=2)
            obst = bone & ~sacb
            free = (depth > SHELL + 8) & (distance_transform_edt(~obst) * h > 6) & (hsd > 6)
            tg, rec = [], {}
            for zn, zf in zone.items():
                q = np.where(zf(g), room.ravel(), -1)
                k = int(np.argmax(q))
                rec[zn] = {"point_mm": r1(g[k]), "largest_free_ball_d_mm": r1(2 * q[k])}
                tg.append(g[k])
            rr = route(free, ctr, tg)
            for (zn, v), q in zip(rec.items(), rr):
                v.update(r1(q))
            rec["each hip joint centre (straight only)"] = r1([float(np.linalg.norm(hjc[s] - ctr)) for s in "LR"])
            out["motor_zones"]["hip"][hk] = rec
    print("routes done")

    # --------------------------------------------------------------------------------------------- 3b. a route up the front of a bending column
    piv, aps = [], []
    for i, l in enumerate(lv):
        a = np.array([l["frame"]["ap"][0], l["frame"]["ap"][1], 0.0]); a /= np.linalg.norm(a)
        n = np.array([-a[1], a[0], 0.0])
        sh = json.loads((ROOT / "experiments/dg-007-spine-column-r3/package/data/detail.json").read_text(encoding="utf-8"))["pivot_fit"]["ap_shift_mm"][i]
        c = np.array([l["disc"]["centre_mm"][0], l["disc"]["centre_mm"][1], 0.0]) + sh * a - (K["pivot_drop"] if l["level"] == "L5/S1" else 0) * n
        piv.append(c); aps.append(a)
    piv, aps = np.array(piv)[::-1], np.array(aps)[::-1]        # bottom up: L5/S1 first
    cr = col[::-1]
    nb = len(piv)

    def path_len(delta, frac_fe, frac_lb, top, zoff=0.0):
        """One guide per vertebra, delta in front of the line of pivots at mid height; S1's guide 15 mm under its pivot, the last 13 mm above its pivot."""
        up = lambda a: np.array([-a[1], a[0], 0.0])
        gs = [piv[0] - 15 * up(aps[0]) + delta * aps[0]]
        for i in range(top + 1):
            if i < top:
                m = (aps[i] + aps[i + 1]) / 2
                gs.append((piv[i] + piv[i + 1]) / 2 + delta * m / np.linalg.norm(m))
            else:
                gs.append(piv[i] + 13 * up(aps[i]) + delta * aps[i])
        gs = np.array(gs) + np.array([0, 0, zoff])
        for i in range(top + 1):                                 # bend levels top down in the neutral frame: everything above level i turns about it
            j = top - i
            fe = frac_fe * (cr[j]["flex"] if frac_fe > 0 else cr[j]["ext"])
            R = ml.rot_matrix(np.array([0, 0, 1.0]), -fe) @ ml.rot_matrix(aps[j], frac_lb * cr[j]["lb"])
            gs[j + 1:] = (gs[j + 1:] - piv[j]) @ R.T + piv[j]
        return float(np.linalg.norm(np.diff(gs, axis=0), axis=1).sum()), float(np.linalg.norm(gs[-1] - gs[0]))

    B = {}
    for delta in (60, 40, 20, 0):
        e = {}
        for tn, top in (("motor held by T9 or the chest (9 levels)", nb - 1), ("motor held by T12 (L5/S1 to T12/L1)", 5), ("motor held by L3 (L5/S1 to L3/4)", 2)):
            L0, S0 = path_len(delta, 0, 0, top)
            q = {"neutral_mm": L0}
            for nm, a, b in (("full forward", 1, 0), ("full back", -1, 0), ("full side", 0, 1)):
                L, S = path_len(delta, a, b, top)
                q[nm + ", guided at every vertebra"] = L - L0
                q[nm + ", guided at the two ends only"] = S - S0
            lev = cr[: top + 1]
            q["first order: offset x angle, forward / back"] = [-delta * sum(c["flex"] for c in lev), delta * sum(c["ext"] for c in lev)]
            e[tn] = q
        B[f"{delta} mm in front"] = e
    out["route_length_change"] = dict(r1(B), note="a motor on the pelvis side of L5/S1 (pelvis, or an abdomen frame carried by the pelvis) crosses no moving level: 0 mm. The change is per strand; both strands of a loop change together, so it is slack or tension, not drive motion, unless the route sits on the pivots.")
    e0 = [path_len(dv, s, 0, nb - 1)[0] - path_len(dv, 0, 0, nb - 1)[0] for dv, s in ((40, 1), (40, -1))]
    print("bend change 40 mm", r1(e0))

    # ------------------------------------------------------------------------------------------------------------------ 4. the twist joint
    tw = json.loads(TWIST.read_text(encoding="utf-8"))["recommended"]
    O, u = np.array(tw["axis_point_mm"]), np.array(tw["axis_dir"])
    u = u / np.linalg.norm(u)
    fwd = np.array([1.0, 0, 0]) - u[0] * u
    fwd /= np.linalg.norm(fwd)
    right = np.array([0, 0, 1.0]) - u[2] * u - (np.array([0, 0, 1.0]) @ fwd) * fwd
    right /= np.linalg.norm(right)
    tb = ([-160, 1120, -170], [160, 1420, 170])
    ORD = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth", "eleventh", "twelfth"]
    T = {}
    for i, o in enumerate(ORD):
        for s in ("left", "right"):
            T[f"{s} rib {i + 1}"] = pts(M[f"{s}_{o}_rib"], 1.0, tb)
        T[f"T{i + 1}"] = pts(M[f"{o}_thoracic_vertebra"], 1.0, tb)
    T["rib cartilage and sternum"] = np.vstack([pts(M[n], 1.5, tb) for n in M if "cartilage" in n or "sternum" in n or "xiphoid" in n])
    T["skin (5 mm inner envelope)"] = pts(skin, 1.5, tb)
    cjc = M["C7-T1_intervertebral_disc"][0].mean(0) * np.array([1, 1, 0])
    pk = json.loads((ROOT / "data/shoulder/packaging.json").read_text(encoding="utf-8"))["chest"]["roll"]
    rc = next(q for q in pk["candidates"] if q["id"] == pk["placed"])
    bst = rc["placement"][pk["placed_with_reservations"]]["best"]
    cans = [rod(cjc + np.array([bst["centre_mm"][0], bst["centre_mm"][2], -sg * bst["centre_mm"][1]]), [bst["axis"][0], bst["axis"][2], -sg * bst["axis"][1]], rc["od_mm"], rc["length_mm"], "chest shoulder roll unit") for sg in (1, -1)]
    T["chest shoulder roll units (indicative)"] = np.vstack([q.cloud(3.0) for q in cans])
    lower_own = {"T9", "T10", "T11", "T12"} | {f"{s} rib {i}" for s in ("left", "right") for i in (11, 12)}
    places = {"lower piece, T9 side": {"s": [-11.0, -1.0], "own": lower_own, "why": "10 mm thick, just under the joint plane and the sleeve (which starts at +0.5 mm)"},
              "shaft top": {"s": [58.0, 66.0], "own": set(), "why": "8 mm thick, above the upper bearing and the sleeve (which ends at 57.5 mm)"}}
    tv = Vox([-60, 1200, -70], [120, 1360, 70], 1.0)
    vocc = {k: tv.centres(tv.fill(M[f"{ORD[int(k[1:]) - 1]}_thoracic_vertebra"])) for k in ("T5", "T6", "T7", "T8", "T9")}
    focc = {f"{s} rib {i}": tv.centres(tv.fill(M[f"{s}_{ORD[i - 1]}_rib"])) for s in ("left", "right") for i in range(5, 11)}
    TW = {}
    for pn, p in places.items():
        for dn, dv in (("front", fwd), ("left", -right), ("right", right)):
            for R in (30, 40, 50, 60):
                c = O + sum(p["s"]) / 2 * u
                half = 2 * tw["stop_deg"] + 5.0
                sol = [Sector(c, u, dv, R + K["rim"], half * RAD, p["s"][1] - p["s"][0])]
                cl = {}
                for k, P in T.items():
                    if k in p["own"] or not len(P):
                        continue
                    cl[k] = float(sol[0].sdf(P).min()) - (SHELL if k.startswith("skin") else 0)
                bones = {k: v for k, v in cl.items() if k.startswith("T")}
                ribs = {k: v for k, v in cl.items() if " rib " in k}
                kr = min(ribs, key=ribs.get)
                TW[f"{pn} | {dn} | R {R}"] = {
                    "ribs_mm": r1(ribs[kr]), "nearest_rib": kr, "skin_mm": r1(cl["skin (5 mm inner envelope)"]), "cartilage_mm": r1(cl["rib cartilage and sternum"]), "upper_vertebrae_mm": r1(min(bones.values())),
                    "rib_bone_cut_ml": r1(sum(float((sol[0].sdf(v) < 1).sum()) for k, v in focc.items()) / 1000, 2),
                    "upper_vertebra_cut_ml": r1(sum(float((sol[0].sdf(v) < 1).sum()) for k, v in vocc.items() if k not in p["own"]) / 1000, 2),
                    "chest_roll_units_indicative_mm": r1(cl["chest shoulder roll units (indicative)"]),
                    "clear_of_ribs_cartilage_skin": min(ribs[kr], cl["rib cartilage and sternum"], cl["skin (5 mm inner envelope)"]) > 0}
    out["twist"] = {"axis_point_mm": r1(O, 2), "axis_dir": r1(u, 3), "places": {k: {"s_mm": v["s"], "why": v["why"]} for k, v in places.items()},
                    "body": "sector covers +/-32.9 deg plus 5 deg each side for the terminal; swept over +/-32.9 deg, so +/-70.8 deg about its middle direction; metal 2 mm outside the pitch radius", "rows": TW,
                    "notes": ["ribs 9 and 10 ride with the chest, ribs 11 and 12 with the lower piece (dg-007 C38); rib heads are taken uncut, so dg-007's head cuts are not credited", "rib_bone_cut and upper_vertebra_cut are the bone within 1 mm of the swept sector",
                              "Harmonia lists the thorax tenants as volumes with no positions. The one placement found is memo 75/86's chest shoulder roll unit (AKE90-8, data/shoulder/packaging.json, candidate only); it is placed here from the C7/T1 disc centre with the thorax frame taken upright, good to about 15 mm, both sides.",
                              "the sleeve positions are dg-007's (two 6805); the 6905 pair Joe accepted is 2 mm wider each, so the shaft-top place moves up about 4 mm. The lower-piece place is below the sleeve and does not depend on the bearing"]}
    print("twist done")

    out["link_input_sectors_modelled"] = LINK
    if not LINK:
        dl.dump(PKG / "data" / "room_nolink.json", out)
        return
    figures(f, out, M, skin, chosen, hipsol, hjc, HN, piv, dict(O=O, u=u, fwd=fwd, right=right, places=places, stop=tw["stop_deg"], cans=cans))
    dl.dump(PKG / "data" / "room.json", out)


# --------------------------------------------------------------------------------------------------------------------------------- figures
def figures(f, out, M, skin, chosen, hipsol, hjc, HN, piv, tw):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    INK, BONE, L5C, SKC, FB, SD, HIP, TEN = "#222222", "#8a7f6d", "#b7ab96", "#555555", "#1f6fb4", "#c8501e", "#7a4fa3", "#0d8a5f"
    meta = {"Software": None}

    def lines(ax, mesh, o, n, i, j, color, lw=1.0, off=None, label=None, ls="-"):
        S = ml.slice_mesh(mesh[0], mesh[1], np.asarray(o, float), np.asarray(n, float))
        if len(S):
            ax.add_collection(LineCollection([np.c_[(s - tw0) @ i, (s - tw0) @ j] for s in S], colors=color, linewidths=lw, linestyles=ls))
        if label and len(S):
            ax.plot([], [], color=color, lw=lw, ls=ls, label=label)
        return S
    X, Y, Z = np.eye(3)
    tw0 = np.zeros(3)

    def inner(ax, S, i, j, sign_pts, color):
        """The skin section moved 5 mm in, drawn as a contour of the distance to it."""
        A = np.vstack([seg(np.array([a @ i, a @ j]), np.array([b @ i, b @ j]), 1.0) for a, b in S])
        x = np.arange(A[:, 0].min(), A[:, 0].max(), 1.0); y = np.arange(max(A[:, 1].min(), sign_pts[0]), min(A[:, 1].max(), sign_pts[1]), 1.0)
        gx, gy = np.meshgrid(x, y)
        inside = np.zeros(gx.shape, bool)                       # ray parity along each row
        for a, b in S:
            (x0, y0), (x1, y1) = (a @ i, a @ j), (b @ i, b @ j)
            if y0 == y1:
                continue
            hit = (y >= min(y0, y1)) & (y < max(y0, y1))
            xc = x0 + (y - y0) / (y1 - y0) * (x1 - x0)
            inside ^= hit[:, None] & (x[None, :] > xc[:, None])
        d = cKDTree(A).query(np.c_[gx.ravel(), gy.ravel()])[0].reshape(gx.shape)
        d = np.where(inside, d, -d)
        ax.contour(gx, gy, d, levels=[SHELL], colors=color, linewidths=0.8, linestyles="--")
        ax.plot([], [], color=color, lw=0.8, ls="--", label="Inner envelope, 5 mm inside the skin")

    def solid2(ax, s, i, j, color, label=None, alpha=0.25):
        P = s.cloud(3.0)
        from scipy.spatial import ConvexHull
        q = s.outline() if abs(abs(s.w @ np.cross(i, j)) - 1) < 1e-3 else P[ConvexHull(np.c_[P @ i, P @ j]).vertices]
        ax.fill((q - tw0) @ i, (q - tw0) @ j, facecolor=color, edgecolor=color, alpha=alpha, lw=0)
        ax.plot(np.r_[(q - tw0) @ i, (q[0] - tw0) @ i], np.r_[(q - tw0) @ j, (q[0] - tw0) @ j], color=color, lw=1.4, label=label)

    def get(case):
        for span in (30, 90):
            t = chosen[case, span, "none"][1]
            if t and t["m"] >= 0:
                return t, span
        return None, 30

    def panel_title(case, t, span):
        if not t:
            q = (out["plane_scan"][f"{case} span 30"]["none"]["in front of the sacrum (shift over +20)"] or {}).get("least_turn_clear_by_2mm")
            return f"{case}: no place found for both shafts\nforward-back shaft alone, {q['drop_mm']} mm below and {q['shift_mm']} forward, clears by {q['least_mm']} mm" if q else f"{case}: no position clears"
        return f"{case}: forward-back shaft {t['fb'][1]:.0f} mm below the pivot, {abs(t['fb'][0]):.0f} mm {'forward' if t['fb'][0] >= 0 else 'back'}; side shaft {t['side'][1]:.0f} below, {abs(t['side'][0]):.0f} {'forward' if t['side'][0] >= 0 else 'back'}\nleast clearance {t['m']:.1f} mm, no hip actuators counted"

    def fb_alone(case):
        q = (out["plane_scan"][f"{case} span 30"]["none"]["in front of the sacrum (shift over +20)"] or {}).get("least_turn_clear_by_2mm")
        return {"fb": [q["shift_mm"], q["drop_mm"]], "side": None} if q else None

    sac, l5 = M["sacrum_(NIH_3D_female)"], M["fifth_lumbar_vertebra"]
    # side view
    fig, axs = plt.subplots(1, 2, figsize=(14, 8.6), dpi=100, sharey=True)
    for ax, case in zip(axs, CASES):
        S = lines(ax, skin, [0, 0, 0.3], Z, X, Y, SKC, 1.6, label="Skin")
        inner(ax, S, X, Y, (790, 1070), SKC)
        lines(ax, sac, [0, 0, 0.3], Z, X, Y, BONE, 1.6, label="Sacrum")
        lines(ax, M["coccyx_(NIH_3D_female)"], [0, 0, -4.0], Z, X, Y, BONE, 1.0)
        lines(ax, l5, [0, 0, 0.3], Z, X, Y, L5C, 1.6, label="L5")
        lines(ax, M["fourth_lumbar_vertebra"], [0, 0, 0.3], Z, X, Y, L5C, 1.0)
        pl = np.array([f.g(-52, f.u_plate), f.g(32, f.u_plate), f.g(32, f.u_plate + 5), f.g(-52, f.u_plate + 5)])
        ax.fill(pl[:, 0], pl[:, 1], color=INK, label="S1 anchor plate")
        ax.plot(*f.pivot[:2], "o", color=INK, ms=5); ax.annotate("L5/S1 pivot", f.pivot[:2], xytext=(f.pivot[0] + 28, f.pivot[1] + 22), arrowprops=dict(arrowstyle="-", color=INK, lw=0.7), fontsize=10)
        ax.plot(*hjc["R"][:2], "+", color=HIP, ms=13, mew=2, label="Hip joint centre (projected)")
        for k, s in enumerate(q for q in hipsol[HN[2]] if q.name.endswith("R") and q.c[1] > 900):
            P = s.cloud(4.0)
            from scipy.spatial import ConvexHull
            q = P[ConvexHull(P[:, :2]).vertices]
            ax.fill(q[:, 0], q[:, 1], facecolor="none", edgecolor=HIP, lw=1.4, ls=":", label="Pelvis hip actuator, record 0010 (proposed)")
        t, span = get(case)
        d = t or fb_alone(case)
        if d:
            sol, inf = fb_module(f, case, *d["fb"], span)
            for n, s in enumerate(sol[:2]):
                solid2(ax, s, X, Y, FB, "Forward-back sectors, swept" if n == 0 else None)
            solid2(ax, sol[2], X, Y, FB, None, 0.5)
            sm = side_module(f, case, *d["side"])[0] if d["side"] else None
            for n, s in enumerate([sm[0], sm[2]] if sm else []):
                solid2(ax, s, X, Y, SD, "Side sectors (20 to 35 mm off the mid-line) and shaft" if n == 0 else None)
            for nm, a0 in (("back", -K["back"]), ("front", K["front"])):
                p, q = f.g(a0, 60 if nm == "back" else 45), f.g(a0, f.u_plate)
                T = f.g(*inf[nm]["T"])
                ax.plot([p[0], q[0], T[0]], [p[1], q[1], T[1]], color=TEN, lw=2, label="Back and front tendons" if nm == "back" else None)
        ax.set_title(panel_title(case, t, span), fontsize=11)
        ax.set_xlim(-125, 150); ax.set_ylim(800, 1050); ax.set_aspect("equal"); ax.grid(alpha=0.2); ax.set_xlabel("x, forward (mm)")
    axs[0].set_ylabel("y, height (mm)")
    hd, lb = axs[0].get_legend_handles_labels()
    fig.legend(hd, lb, loc="lower center", ncol=4, fontsize=10, frameon=False)
    fig.suptitle("Pelvis from the right, section at the mid-line", fontsize=14)
    fig.tight_layout(rect=(0, 0.09, 1, 0.98))
    fig.savefig(PKG / "figures/room_pelvis_side.png", metadata=meta); plt.close(fig)

    # front view: section through the A1 shaft
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.6), dpi=100, sharey=True)
    for ax, case in zip(axs, CASES):
        t, span = get(case)
        d = t or fb_alone(case)
        ctr = f.g(d["fb"][0], -d["fb"][1]) if d else f.g(0, -60)
        S = lines(ax, skin, ctr, X, Z, Y, SKC, 1.6, label="Skin")
        inner(ax, S, Z, Y, (790, 1070), SKC)
        lines(ax, sac, ctr, X, Z, Y, BONE, 1.6, label="Sacrum")
        for nm in ("left", "right"):
            lines(ax, M[f"{nm}_hip_bone_(NIH_3D_female)"], ctr, X, Z, Y, L5C, 1.6, label="Hip bones" if nm == "left" else None)
        for s in "LR":
            ax.plot(hjc[s][2], hjc[s][1], "+", color=HIP, ms=13, mew=2, label="Hip joint centre (projected)" if s == "L" else None)
        for n, s in enumerate(q for q in hipsol[HN[2]] if q.c[1] > 900):
            P = s.cloud(4.0)
            from scipy.spatial import ConvexHull
            q = P[ConvexHull(P[:, [2, 1]]).vertices]
            ax.fill(q[:, 2], q[:, 1], facecolor="none", edgecolor=HIP, lw=1.4, ls=":", label="Pelvis hip actuators, record 0010 (proposed)" if n == 0 else None)
        for n, s in enumerate(hipsol[HN[1]]):
            q = np.array([[s.c[2] + a * s.h, s.c[1] + b * s.R] for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            ax.fill(q[:, 0], q[:, 1], facecolor="none", edgecolor=HIP, lw=1.0, ls="--", label="Stand-in: listed actuator on the hip centre" if n == 0 else None)
        if d:
            sol, _ = fb_module(f, case, *d["fb"], span)
            for n, s in enumerate(sol):
                solid2(ax, s, Z, Y, FB, "Forward-back sectors, shaft, bearings" if n == 0 else None)
            sm, si = side_module(f, case, *d["side"]) if d["side"] else ([], {"T": []})
            for n, s in enumerate(sm):
                solid2(ax, s, Z, Y, SD, "Side sectors and shaft, swept" if n == 0 else None)
            for sg, T in zip((-1, 1), si["T"]):
                p, q, e = f.g(0, 45, sg * K["side"]), f.g(0, f.u_plate, sg * K["side"]), f.g(T[0], T[1], T[2])
                ax.plot([p[2], q[2], e[2]], [p[1], q[1], e[1]], color=TEN, lw=2, label="Side tendons" if sg < 0 else None)
        ax.set_title(f"{case}: section at x = {ctr[0]:.0f} mm, bearings {span} mm apart", fontsize=11)
        ax.set_xlim(-200, 200); ax.set_ylim(790, 1050); ax.set_aspect("equal"); ax.grid(alpha=0.2); ax.set_xlabel("z, robot's left (-) to right (+) (mm)")
    axs[0].set_ylabel("y, height (mm)")
    hd, lb = axs[0].get_legend_handles_labels()
    fig.legend(hd, lb, loc="lower center", ncol=4, fontsize=10, frameon=False)
    fig.suptitle("Pelvis from behind, section through the forward-back shaft (other parts projected)", fontsize=14)
    fig.tight_layout(rect=(0, 0.13, 1, 0.98))
    fig.savefig(PKG / "figures/room_pelvis_front.png", metadata=meta); plt.close(fig)

    # twist joint
    fig, axs = plt.subplots(1, 2, figsize=(14, 7.6), dpi=100)
    for ax, (pn, p) in zip(axs, tw["places"].items()):
        c = tw["O"] + sum(p["s"]) / 2 * tw["u"]
        tw0 = c
        i, j = tw["right"], tw["fwd"]
        lines(ax, skin, c, tw["u"], i, j, SKC, 1.6, label="Skin")
        done = set()
        for n, m in M.items():
            col, lab = (BONE, "Ribs") if n.endswith("_rib") else (L5C, "Vertebra") if "thoracic_vertebra" in n else (TEN, "Rib cartilage, sternum") if ("cartilage" in n or "sternum" in n or "xiphoid" in n) else (None, None)
            if col and m[0][:, 1].max() > c[1] - 80 and m[0][:, 1].min() < c[1] + 80:
                if len(lines(ax, m, c, tw["u"], i, j, col, 1.4, label=None if lab in done else lab)):
                    done.add(lab)
        half = (2 * tw["stop"] + 5) * RAD
        for R, a in ((60, 0.10), (50, 0.12), (40, 0.15), (30, 0.2)):
            s = Sector(c, tw["u"], tw["fwd"], R + K["rim"], half, 8)
            q = s.outline() - c
            ax.fill(q @ i, q @ j, color=FB, alpha=a, lw=0); ax.plot(np.r_[q @ i], np.r_[q @ j], color=FB, lw=1.2, label="Drive sector facing front, swept (R 30 to 60)" if R == 60 else None)
            ax.text(0, R + 3, str(R), ha="center", va="bottom", fontsize=9, color=FB)
        th = np.linspace(0, 2 * math.pi, 80)
        ax.plot(12.5 * np.cos(th), 12.5 * np.sin(th), color=INK, lw=1.4, label="25 mm shaft")
        ax.set_title(f"Sector on the {pn} ({p['s'][0]:.0f} to {p['s'][1]:.0f} mm above the joint)", fontsize=11)
        ax.set_xlim(-160, 160); ax.set_ylim(-110, 170); ax.set_aspect("equal"); ax.grid(alpha=0.2); ax.set_xlabel("left (-) to right (+) of the twist axis (mm)")
    axs[0].set_ylabel("forward of the twist axis (mm)")
    hd, lb = axs[0].get_legend_handles_labels()
    fig.legend(hd, lb, loc="lower center", ncol=6, fontsize=10, frameon=False)
    fig.suptitle("Twist joint T8/9, section square to the twist axis at the sector's height", fontsize=14)
    fig.tight_layout(rect=(0, 0.07, 1, 0.98))
    fig.savefig(PKG / "figures/room_twist_top.png", metadata=meta); plt.close(fig)


if __name__ == "__main__":
    main()
