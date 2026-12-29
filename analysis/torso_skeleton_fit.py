"""analysis/torso_skeleton_fit.py (memo 112, Joe's ask of 2026-12-12): the rest of the torso skeleton fitted inside Freyja's body mesh, below the
memo 108 ribcage: the lumbar vertebrae, the intervertebral discs, the sacrum and hip bones, and the femurs, for the CAD workbench.

Source: BodyParts3D v3.0 (20110915), the same adult male as memo 108, CC BY-SA 2.1 Japan (data/skeleton/ATTRIBUTION.md); the raw STL files stay
outside the repo, --source. Method: tools/skeleton/torso.py's docstring. In short, the memo 108 slice warp (wide rule) is rebuilt exactly and left
alone (C7 to L1 and the ribcage do not move); the pelvis is placed by the model's own joints in the mesh posture (both HJCs, record 0047, and the
LJC); L2 to L5 bridge the two; each femur runs from the HJC to the KJC. The skin is used only to check the result.

Checks written: the anchors' residuals; the pelvic landmarks (ASIS, PSIS, symphysis, iliac crest, greater trochanters, sacrum, lumbar spinous
processes) with their signed depth under the skin; the fitted ASIS against the model's (Dumas 2007 x k from the LJC, which record 0047 keeps);
the HJC from the fitted ASIS midpoint against Hara 2016's fit (record 0047); the pelvic depth; the lumbar column's length and how much each
vertebra is squashed; the waist; the bone outside the skin and outside the inner skin; the bone volume in the abdomen and pelvis segments.

Memo 112c (Joe, 2026-12-12): two changes. (1) The pelvis is the NIH 3D female pelvis (Visible Human female, --pelvis-source, outside the
repo) in place of BodyParts3D's male hip bones and sacrum. Its file's orientation is not trusted: tools/skeleton/register.py registers it onto
the male pelvis from all 24 axis-aligned starts; the male's hip centres and L5/S1 disc centre are carried onto it by a local match of the surface
around each (register.transfer) and the hip centres refit on its own sockets (torso.sphere_refine); then the same PelvisMap puts it on the
model's HJCs and LJC. So its orientation comes from its anatomy and its posture (tilt) from the model's joints; the skin checks it. The male
pelvis is still fitted, as before, for the comparison (male_pelvis) and as the lower end of the lumbar blend (L5 sits on the male's L5/S1).
(2) Memo 108's warp now maps T12/L1 to data/skeleton/tjc_audit.json's mean (analysis/ribcage_fit.py), not to the TJC.

Memo 172b: C7 to L1, the ribcage, the shoulders and the humeri are the female bones analysis/skeleton_refit.py placed (run it first). The male's warp now only carries
his discs and L2 to L5 (the scanned woman has six lumbar vertebrae): each thoracic disc moves with the vertebrae it lies between, and the lumbar bridge starts at her L1.

Writes data/skeleton/torso_fit.json (generated, banner keys, no timestamps), data/skeleton/torso_fit.png, and the fitted bones as
cad/workbench/mesh/skeleton/freyja-skeleton-<group>.obj (gitignored), decimated to 2 mm, for Insert Mesh (mm, at the origin) beside the memo 108
ribcage meshes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "analysis")]

import ribcage_fit as rf  # noqa: E402
import skeleton_refit  # noqa: E402
from envelope import cover, ledger  # noqa: E402
from skeleton import fit, geometry as g, girdle, placed, register as rg, torso  # noqa: E402

MESH = "cad/workbench/mesh/freyja-body-v4-workbench.obj"
TUCK_LIMIT_MM = 8.0              # stop if a bone below L1 has to be pushed further than this to stay inside the inner skin (7.2 mm needed at the left hip bone)
PARAMS = "cad/workbench/params.json"
THORAX = "data/envelope/thorax.yaml"
PELVIS = "data/envelope/pelvis.yaml"
ABDOMEN = "data/envelope/abdomen.yaml"
AUDIT = "data/skeleton/tjc_audit.json"
MALE_PELVIS = ("FMA16586", "FMA16587", "FMA16202")
OUT_JSON = "data/skeleton/torso_fit.json"
OUT_PNG = "data/skeleton/torso_fit.png"
OUT_VIEWS = "data/skeleton/torso_fit_views.png"
OUT_MESH = "cad/workbench/mesh/skeleton"
GRID = g.Grid(o=np.array([-130.0, 440.0, -260.0]), h=2.0, shape=(190, 345, 260))
DECIMATE_MM = 2.0
STATIONS = np.arange(1000.0, 1481.0, 10.0)          # memo 108's stations: the warp must be rebuilt identically
EXPORT_GROUPS = ("lumbar", "discs", "pelvis", "femurs")
DUMAS_PELVIS_MM = {"rasis": (87.0, -13.0, 119.0), "mpsis": (-108.0, -13.0, 0.0)}   # Dumas 2007 female pelvis, unscaled (tools/envelope/register.py)
DUMAS_PELVIS_LENGTH_MM = 107.0                     # the normaliser of k (adr-0038, record 0047 D2): k = pelvis_len / 107
HARA_AT_1700 = {"ap_mm": -48.26, "ap_pi_mm": 11.42, "vertical_mm": -80.15, "vertical_pi_mm": 10.66, "depth_mm": 147.5, "depth_sd_mm": 7.0}
DUMAS_DEPTH_MM = 205.6
HAY2015_LUMBAR_MM = {"mean": 179.0, "sd": 13.0, "n": 77, "what": "straight length of the lumbar curve, about T12 to S1, CT, women"}
TOWN2023_MM = {"iliac_crest": [21.3, 24.8], "iliac_crest_sd": [11.2, 12.2], "greater_trochanter": [35.3, 38.4], "greater_trochanter_sd": [14.6, 14.9],
               "what": "horizontal soft tissue over the most lateral point, DXA, 37 women and 37 men aged under 40, left and right"}


def sha12(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def part_ids():
    return sorted(set(fit.PARTS) | set(torso.PARTS))


def inputs_hash(root: Path, source: Path, pelvis_source: Path) -> str:
    h = hashlib.sha256()
    for rel in (MESH, PARAMS, THORAX, PELVIS, ABDOMEN, AUDIT, placed.RESULT, cover.TABLE, cover.REGIONS, "tools/envelope/cover.py", "tools/skeleton/fit.py", "tools/skeleton/geometry.py", "tools/skeleton/torso.py",
                "tools/skeleton/register.py", "analysis/torso_skeleton_fit.py"):
        h.update((root / rel).read_bytes())
    for k in part_ids():
        h.update((source / f"{k}.stl").read_bytes())
    h.update(pelvis_source.read_bytes())
    return h.hexdigest()[:12]


def _part(k):
    return torso.NIH_PARTS.get(k) or torso.PARTS.get(k) or fit.PARTS[k]


def group_of(k):
    return _part(k)[1]


def name_of(k):
    return _part(k)[0]


def mesh_centroid(v, f):
    """Volume centroid of a closed mesh (signed tetrahedra from the origin)."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    vol = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0
    return ((a + b + c) / 4.0 * vol[:, None]).sum(0) / vol.sum()


def memo108_warp(src, skin_bp, fr_skin, prm, t12_y):
    """fit.SliceWarp (wide) exactly as analysis/ribcage_fit.py builds it, so C7 to L1 and the cage land where that fit put them (T12/L1 at
    t12_y, the audit's mean, memo 112c)."""
    d = fit.disc_centres(src)
    fem = fit.head_centre(src["FMA24474"][0])[0]
    hmap = fit.HeightMap(bp=[float(fem[1]), float(d["t12_l1"][1]), float(d["c7_t1"][1])], fr=[prm["hjc_y"], float(t12_y), prm["cjc_y"]])
    cage_src = np.vstack([v for k, (v, _) in src.items() if k in fit.PARTS and fit.PARTS[k][1] in fit.FRAME])
    st = fit.stations(fr_skin, skin_bp, cage_src, hmap, STATIONS)
    czb = float(np.median([fit.body_centre(src[k][0])[2] for k in fit.SPINE_ORDER]))
    return fit.SliceWarp(st, hmap, czb, lateral="wide"), hmap


def body_masks(fr_skin, axilla, lateral):
    """(inside skin, torso, the torso inside the inner skin) on GRID, the torso as memo 108 takes it: below the axilla the section's part on the midline (the
    arms and, below the crotch, the legs fall away), above it the shoulder planes."""
    from scipy import ndimage
    ins = g.voxel_inside(*fr_skin, GRID.o, GRID.h, GRID.shape)
    yc, zc = GRID.centres(1), GRID.centres(2)
    torso_m = np.zeros_like(ins)
    mid = int(np.argmin(np.abs(zc)))
    for j, y in enumerate(yc):
        sl = ins[:, j, :]
        if y < axilla:
            lab, _ = ndimage.label(sl)
            keep = np.unique(lab[:, mid])
            torso_m[:, j, :] = np.isin(lab, keep[keep > 0])
        else:
            torso_m[:, j, :] = sl & (np.abs(zc)[None, :] <= lateral)
    return ins, torso_m, rf.inner_skin(fr_skin, ins, torso_m, GRID)


def band(lo, hi):
    yc = GRID.centres(1)
    return ((yc >= lo) & (yc < hi))[None, :, None]


def model_pelvis(prm):
    """The model's pelvis in the mesh posture: the zero-pose pelvis frame (origin the LJC) turned so that its LJC-to-HJC vector meets the
    mesh-posture one. Returns the rotation angle (deg, positive counter-clockwise seen from the right) and the Dumas x k landmarks."""
    k = prm["pelvis_len"] / DUMAS_PELVIS_LENGTH_MM
    zero = np.array([prm["hip_off_x"], prm["hip_off_y"]])
    ljc = np.array([prm["ljc_x"], prm["ljc_y"], prm["ljc_z"]])
    mesh = np.array([prm["hjc_x"], prm["hjc_y"]]) - ljc[:2]
    phi = np.arctan2(zero[0] * mesh[1] - zero[1] * mesh[0], zero @ mesh)
    R = np.array([[np.cos(phi), -np.sin(phi)], [np.sin(phi), np.cos(phi)]])
    out = {}
    for name, (x, y, z) in DUMAS_PELVIS_MM.items():
        for side, s in (("r", 1), ("l", -1)) if z else (("", 1),):
            xy = ljc[:2] + R @ (k * np.array([x, y]))
            out[f"{name}_{side}".rstrip("_")] = np.r_[xy, s * k * z]
    return float(np.degrees(phi)), k, out, float(np.linalg.norm(mesh) - np.linalg.norm(zero))


def pelvic_frame(asis_r, asis_l, psis_r, psis_l):
    """The conventional gait model pelvis frame of Hara and Dumas: origin the ASIS midpoint, x from the PSIS midpoint to the ASIS midpoint
    (made perpendicular to the ASIS line), z along the ASIS line to the right, y = z x x (up)."""
    am, pm = (asis_r + asis_l) / 2, (psis_r + psis_l) / 2
    z = (asis_r - asis_l) / np.linalg.norm(asis_r - asis_l)
    x = am - pm
    x = x - (x @ z) * z
    x /= np.linalg.norm(x)
    return am, np.vstack([x, np.cross(z, x), z]), float(np.linalg.norm(am - pm))


def figure(path, fr_skin, fitted, shell, heights):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xc, yc, zc = GRID.centres(0), GRID.centres(1), GRID.centres(2)
    col = {"ribs": "k", "cartilage": "0.45", "sternum": "tab:red", "spine": "tab:blue", "lumbar": "tab:cyan", "discs": "tab:olive",
           "pelvis": "tab:purple", "femurs": "tab:brown"}
    fig, ax = plt.subplots(2, 4, figsize=(18, 10))
    V = fr_skin[0]
    for a, (i, lab, cut) in zip(ax[0, :2], ((0, "sagittal, x forward (skin within 10 mm of the midline)", (2, 0.0, 10)),
                                            (2, "coronal, z right (skin within 25 mm of x = 20)", (0, 20.0, 25)))):
        sk = V[np.abs(V[:, cut[0]] - cut[1]) < cut[2]]
        a.plot(sk[:, i], sk[:, 1], ".", ms=1.5, c="0.7")
        for k, (v, _) in fitted.items():
            gr = group_of(k)
            if gr in col:
                a.plot(v[::12, i], v[::12, 1], ",", c=col[gr])
        a.set_aspect("equal")
        a.set_ylim(440, 1480)
        a.set_title(lab, fontsize=9)
    for a, h in zip(list(ax[0, 2:]) + list(ax[1, :]), heights):
        j = int(np.argmin(np.abs(yc - h)))
        a.contourf(zc, xc, shell[:, j, :].astype(float), levels=[0.5, 1.5], colors=["#dfe8f5"])
        for L in g.section_loops(*fr_skin, h):
            a.plot(np.r_[L[:, 1], L[0, 1]], np.r_[L[:, 0], L[0, 0]], c="0.5", lw=0.8)
        for k, (v, _) in fitted.items():
            gr = group_of(k)
            if gr in col:
                m = np.abs(v[:, 1] - h) < 1.5
                a.plot(v[m, 2], v[m, 0], ",", c=col[gr])
        a.set_aspect("equal")
        a.set_xlim(-230, 230)
        a.set_ylim(-130, 190)
        a.set_title(f"y = {h:.0f} mm: skin (grey), inner skin (blue)", fontsize=8)
    for gr, c in col.items():
        ax[1, 3].plot([], [], c=c, lw=3, label=gr)
    ax[1, 3].legend(loc="center", fontsize=9)
    ax[1, 3].axis("off")
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)


def views(path, fr_skin, fitted, cell=3.0):
    """Front, right side and back views: the skin as a pale silhouette, the bones shaded by their normals, drawn far to near."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    col = {"ribs": (0.93, 0.91, 0.84), "cartilage": (0.70, 0.78, 0.86), "sternum": (0.93, 0.91, 0.84), "spine": (0.55, 0.70, 0.90),
           "lumbar": (0.45, 0.80, 0.85), "discs": (0.85, 0.80, 0.35), "pelvis": (0.75, 0.62, 0.88), "femurs": (0.80, 0.65, 0.50),
           "girdle": (0.70, 0.85, 0.65)}
    tris = []
    for k, (v, f) in fitted.items():
        gr = group_of(k)
        if gr in col:
            dv, df = g.decimate(v, f, cell)
            tris.append((dv[df], np.array(col[gr])))
    sv, sf = g.decimate(*fr_skin, 6.0)
    skin = sv[sf]
    fig, ax = plt.subplots(1, 3, figsize=(15, 9.5))
    for a, (name, h, d) in zip(ax, (("front", (2, 1), (1.0, 0.0, 0.0)), ("right side", (0, 1), (0.0, 0.0, 1.0)), ("back", (2, 1), (-1.0, 0.0, 0.0)))):
        d = np.array(d)
        flip = -1.0 if name == "back" else 1.0
        P = skin[:, :, list(h)] * [flip, 1.0]
        a.add_collection(PolyCollection(P, facecolors=(0.88, 0.88, 0.90), edgecolors="none"))
        polys, faces, depth = [], [], []
        light = d + np.array([0.0, 0.6, 0.0])
        light /= np.linalg.norm(light)
        for T, c in tris:
            n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            keep = (n @ d) > 0
            sh = 0.35 + 0.65 * np.clip(n[keep] @ light, 0, 1)
            polys.append(T[keep][:, :, list(h)] * [flip, 1.0])
            faces.append(np.clip(sh[:, None] * c, 0, 1))
            depth.append(T[keep].mean(1) @ d)
        order = np.argsort(np.concatenate(depth))
        a.add_collection(PolyCollection(np.concatenate(polys)[order], facecolors=np.concatenate(faces)[order], edgecolors="none"))
        a.set_xlim(-260, 260) if name != "right side" else a.set_xlim(-200, 220)
        a.set_ylim(430, 1500)
        a.set_aspect("equal")
        a.set_title(f"{name} (mm)", fontsize=10)
    fig.suptitle("Freyja's fitted skeleton inside her skin: ribcage and spine (memo 108, T12/L1 re-anchored 112c), lumbar spine, discs and femurs "
                 "(memo 112), NIH female pelvis (memo 112c)", fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=80)
    plt.close(fig)


def export_meshes(root, fitted, header):
    out = root / OUT_MESH
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for gr in EXPORT_GROUPS:
        items = []
        for k in sorted(fitted):
            if group_of(k) == gr:
                v, f = g.decimate(*fitted[k], DECIMATE_MM)
                items.append((name_of(k).replace(" ", "_").replace("/", "-"), v, f))
        p = out / f"freyja-skeleton-{gr}.obj"
        g.write_obj(p, items, header + [f"group: {gr}; {len(items)} parts; decimated to {DECIMATE_MM} mm"])
        files[gr] = {"file": p.relative_to(root).as_posix(), "parts": len(items), "triangles": int(sum(len(f) for _, _, f in items)),
                     "sha256_12": sha12(p.read_bytes())}
    return files


def r1(a):
    return [round(float(x), 1) for x in np.atleast_1d(a)]


def fit_bones(root: Path, source: Path, pelvis_source: Path) -> SimpleNamespace:
    """Every bone fitted (the part of run() that places them; analysis/spine_column.py reads the vertebrae from it): the namespace of its locals,
    of which `fitted` ({part id: (vertices, faces)}, workbench frame) is the result and the rest the maps and anchors run() reports."""
    src = {}
    for k in part_ids():
        v, f = g.read_stl(source / f"{k}.stl")
        src[k] = (g.bp3d_to_isb(v), f)
    skin_bp = src.pop("FMA7163")
    fr_skin = g.read_obj(root / MESH)
    prm = {p["name"]: p["value"] for p in json.loads((root / PARAMS).read_text())["parameters"]}
    th = yaml.safe_load((root / THORAX).read_text())
    pe, ab = yaml.safe_load((root / PELVIS).read_text()), yaml.safe_load((root / ABDOMEN).read_text())

    warp, hmap = memo108_warp(src, skin_bp, fr_skin, prm, json.loads((root / AUDIT).read_text())["mean_t12_l1_height_mm"])

    # ---- anchors and maps
    heads = {s: fit.head_centre(src[k][0]) for s, k in (("r", "FMA24474"), ("l", "FMA24475"))}
    head = {s: c for s, (c, _) in heads.items()}
    l5s1 = mesh_centroid(*src[torso.L5_S1_DISC])
    l1l2 = mesh_centroid(*src["FMA16033"])
    a_src = {"hjc_r": head["r"], "hjc_l": head["l"], "ljc": l5s1}
    hjc_r = np.array([prm["hjc_x"], prm["hjc_y"], prm["hjc_z"]])
    a_dst = {"hjc_r": hjc_r, "hjc_l": hjc_r * [1, 1, -1], "ljc": np.array([prm["ljc_x"], prm["ljc_y"], prm["ljc_z"]])}
    male_map = torso.PelvisMap.from_anchors(a_src, a_dst)

    # ---- the NIH female pelvis: registered onto the male (any orientation), its anchors on its own surface, then the same joint map
    nv, nf = g.read_stl(pelvis_source)
    male_pts = np.vstack([src[k][0] for k in MALE_PELVIS])
    reg = rg.align(np.vstack([cv for cv, _ in g.components(nv, nf)[:3]]), male_pts)
    pieces = torso.nih_pieces(nv, nf, reg.apply)
    for p, vf in pieces.items():
        src[f"NIH:{p}"] = vf
    nih_anchor, nih_detail, acet_r = {}, {}, {}
    for s, hb in (("r", "FMA16586"), ("l", "FMA16587")):
        hip = pieces[f"hip_{s}"][0]
        moved = rg.transfer(head[s], src[hb][0], hip, torso.LANDMARK_WINDOW_MM)
        c, r = torso.sphere_refine(hip, moved, heads[s][1])
        nih_anchor[f"hjc_{s}"], acet_r[s] = c, round(r, 1)
        nih_detail[f"hjc_{s}"] = {"mm": r1(c), "transfer_minus_refined_mm": r1(moved - c), "male_minus_nih_mm": r1(head[s] - c)}
    ljc_nih = rg.transfer(l5s1, src["FMA16202"][0], pieces["sacrum"][0], torso.LANDMARK_WINDOW_MM)
    nih_anchor["ljc"] = ljc_nih
    nih_detail["ljc"] = {"mm": r1(ljc_nih), "transfer_minus_refined_mm": [0.0, 0.0, 0.0], "male_minus_nih_mm": r1(l5s1 - ljc_nih),
                         "how": "transferred only: the disc is not part of the bone, so there is no own surface to refit on"}
    sq = torso.HipSquare(nih_anchor["hjc_r"], nih_anchor["hjc_l"])          # its hip axis made lateral before the side-view map
    pieces = {p: (sq(v), f) for p, (v, f) in pieces.items()}
    for p, vf in pieces.items():
        src[f"NIH:{p}"] = vf
    nih_anchor = {k: sq(v[None])[0] for k, v in nih_anchor.items()}
    ljc_nih = nih_anchor["ljc"]
    pmap = torso.PelvisMap.from_anchors(nih_anchor, a_dst)
    turn = float(np.degrees(np.arccos(np.clip((np.trace(reg.R) - 1) / 2, -1, 1))))
    pelvis_source_info = {
        "name": "NIH 3D vh_f_pelvis (Visible Human Project female pelvis), as uploaded by Joe 2026-12-12",
        "file_sha256_12": sha12(pelvis_source.read_bytes()), "licence": "not yet confirmed (memo 112c asks Joe)",
        "pieces": torso.NIH_PIECES,
        "volumes_ml": {p: round(g.mesh_volume(*vf) / 1000.0, 1) for p, vf in pieces.items()},
        "registration": {"onto": "BodyParts3D hip bones and sacrum (ISB)", "starts": len(reg.start_rms), "scale": round(reg.scale, 4),
                         "rms_mm": round(reg.rms, 2), "best_start_rms_mm": round(reg.start_rms[0], 2),
                         "runner_up_rms_mm": round(reg.start_rms[1], 2), "turn_from_file_deg": round(turn, 1), "trim": rg.TRIM},
        "squared_hip_axis_deg": {"yaw": round(sq.yaw_deg, 2), "roll": round(sq.roll_deg, 2)},
        "anchors_own_surface_mm": nih_detail, "acetabulum_radius_mm": acet_r,
        "male_femoral_head_radius_mm": {s: round(r, 1) for s, (_, r) in heads.items()},
        "landmark_window_mm": torso.LANDMARK_WINDOW_MM, "sphere_keep_mm": torso.SPHERE_KEEP_MM}
    female = placed.load(root)
    step = {k: fit.body_centre(female[k][0]) - fit.body_centre(warp(src[k][0])) for k in fit.SPINE_ORDER}        # her vertebral body less his, both in Freyja
    disc_step = {d: (step[a] + step[b]) / 2 for d, a, b in zip(torso.PARTS_DISCS, fit.SPINE_ORDER, fit.SPINE_ORDER[1:])}
    l1 = torso.LUMBAR_ORDER[0]                                          # the bridge starts at her L1, as deep front to back as hers: his is a fifth deeper
    his, hers = warp(src[l1][0]), female[l1][0]
    l1_depth = torso.depth_behind(hers) / torso.depth_behind(his)
    blend = torso.Blend(lambda v: fit.body_centre(hers) + (warp(v) - fit.body_centre(his)) * [l1_depth, 1.0, 1.0], male_map, y_top=float(l1l2[1]), y_bottom=float(l5s1[1]), column=(float(l1l2[0]), float(l5s1[0])))
    kjc_r = np.array([prm["kjc_x"], prm["kjc_y"], prm["kjc_z"]])
    fmap = {"r": torso.FemurMap(head["r"], torso.knee_centre(src["FMA24474"][0]), a_dst["hjc_r"], kjc_r),
            "l": torso.FemurMap(head["l"], torso.knee_centre(src["FMA24475"][0]), a_dst["hjc_l"], kjc_r * [1, 1, -1])}

    def place(k, v):
        if k in MALE_PELVIS:
            return male_map(v)
        if k in torso.NIH_PARTS:
            return pmap(v)
        if k == "FMA24474":
            return fmap["r"](v)
        if k == "FMA24475":
            return fmap["l"](v)
        if k in disc_step:
            return warp(v) + disc_step[k]
        if group_of(k) in ("lumbar", "discs"):
            return blend(v)
        return warp(v)                    # only parts female has not: none of the frame's

    fitted = {k: female.get(k) or (place(k, v), f) for k, (v, f) in src.items() if k not in MALE_PELVIS}
    # L2 to L5: the body is shallowest at L2/L3, so L2 keeps the squeeze her L1 has and it eases off evenly to L5, which stays at the pelvis's scale. Then every bone
    # below L1 is pushed inside the inner skin the way skeleton_refit pushes the others (Joe, 2026-12-29: the bones stay inside the inner skin).
    lum = torso.LUMBAR_ORDER[1:]
    deep = {k: torso.depth_behind(fitted[k][0]) for k in lum}
    want = np.linspace(torso.depth_behind(hers) * torso.depth_behind(src[lum[0]][0]) / torso.depth_behind(src[l1][0]), deep[lum[-1]], len(lum))
    lumbar_depth = {k: float(w / deep[k]) for k, w in zip(lum, want)}
    inner = cover.of_mesh(root, *skeleton_refit.body(root))
    tucked = {}
    for k in (*lum, *torso.NIH_PARTS):
        v = fitted[k][0]
        if k in lum:
            c = fit.body_centre(v)
            v = c + (v - c) * [lumbar_depth[k], 1.0, 1.0]
        v, tucked[k] = girdle.tuck(v, inner.margin, limit=TUCK_LIMIT_MM)
        fitted[k] = (v, fitted[k][1])
    male = {k: (place(k, src[k][0]), src[k][1]) for k in MALE_PELVIS}
    for k in fit.PARTS:                   # the ribcage, C7 to L1 and the shoulders are hers, exactly as placed
        if k != "FMA7163" and group_of(k) in fit.FRAME + ("girdle", "arm") and k not in female:
            raise AssertionError(f"{k} has no placed bone")

    def at(k, p):
        return place(k, np.atleast_2d(p))[0]

    return SimpleNamespace(**locals())


def run(root: Path, source: Path, pelvis_source: Path) -> dict:
    b = fit_bones(root, source, pelvis_source)
    src, fitted, male, fr_skin, prm, th, pe, ab = b.src, b.fitted, b.male, b.fr_skin, b.prm, b.th, b.pe, b.ab
    nih_anchor, head, heads, ljc_nih, l5s1, l1l2, a_dst = b.nih_anchor, b.head, b.heads, b.ljc_nih, b.l5s1, b.l1l2, b.a_dst
    male_map, pmap, blend, fmap, at, pelvis_source_info, hmap = b.male_map, b.pmap, b.blend, b.fmap, b.at, b.pelvis_source_info, b.hmap
    skin_bp = b.skin_bp

    anchors = {"hjc_r": at("NIH:hip_r", nih_anchor["hjc_r"]), "hjc_l": at("NIH:hip_l", nih_anchor["hjc_l"]),
               "ljc_by_pelvis": at("NIH:sacrum", ljc_nih), "ljc_by_disc": at(torso.L5_S1_DISC, l5s1),
               "femur_head_r": at("FMA24474", head["r"]), "femur_head_l": at("FMA24475", head["l"])}
    res_anchor = {k: r1(anchors[k] - (a_dst["ljc"] if k.startswith("ljc") else a_dst["hjc_" + k[-1]])) for k in anchors}

    # ---- landmarks (found on the source, carried by the same maps)
    lm_src = {}
    for side in "rl":
        k = f"NIH:hip_{side}"
        for n, p in torso.hip_bone_landmarks(src[k][0], head_y=float(nih_anchor[f"hjc_{side}"][1])).items():
            lm_src[f"{n}_{side}"] = (k, p)
    for side, k in (("r", "FMA24474"), ("l", "FMA24475")):
        lm_src[f"greater_trochanter_{side}"] = (k, torso.greater_trochanter(src[k][0]))
    sv = src["NIH:sacrum"][0]
    lm_src["sacrum_posterior"] = ("NIH:sacrum", sv[np.argmin(sv[:, 0])])
    lm = {n: at(k, p) for n, (k, p) in lm_src.items()}
    for lab, k in zip(torso.LUMBAR_LABELS, torso.LUMBAR_ORDER):
        v = fitted[k][0]
        lm[f"spinous_{lab}"] = v[np.argmin(v[:, 0])]
    depth = torso.skin_depth(*fr_skin, np.vstack(list(lm.values())))
    landmarks = {n: {"mm": r1(p), "skin_depth_mm": round(float(d), 1)} for (n, p), d in zip(lm.items(), depth)}

    # ---- against the model's pelvis (Dumas x k from the LJC) and Hara (record 0047)
    phi, k_pelvis, model_lm, len_err = model_pelvis(prm)
    am, E, depth_fit = pelvic_frame(lm["asis_r"], lm["asis_l"], lm["psis_r"], lm["psis_l"])
    hjc_in = E @ (a_dst["hjc_r"] - am)
    app = (lm["asis_r"] + lm["asis_l"]) / 2 - (lm["symphysis_r"] + lm["symphysis_l"]) / 2
    model = {
        "pelvis_turn_zero_pose_to_mesh_deg": round(phi, 2), "k": round(k_pelvis, 6), "ljc_hjc_length_mismatch_mm": round(len_err, 6),
        "asis_r_model_mm": r1(model_lm["rasis_r"]), "asis_r_fitted_mm": r1(lm["asis_r"]),
        "asis_r_fitted_minus_model_mm": r1(lm["asis_r"] - model_lm["rasis_r"]),
        "mpsis_model_mm": r1(model_lm["mpsis"]), "mpsis_fitted_mm": r1((lm["psis_r"] + lm["psis_l"]) / 2),
        "mpsis_fitted_minus_model_mm": r1((lm["psis_r"] + lm["psis_l"]) / 2 - model_lm["mpsis"]),
        "model_asis_skin_depth_mm": round(float(torso.skin_depth(*fr_skin, model_lm["rasis_r"][None])[0]), 1),
        "pelvic_depth_mm": {"fitted": round(depth_fit, 1), "hara_women": HARA_AT_1700["depth_mm"], "hara_sd": HARA_AT_1700["depth_sd_mm"],
                            "dumas_x_k": round(DUMAS_DEPTH_MM, 1)},
        "hjc_from_fitted_asis_midpoint_mm": {"ap": round(float(hjc_in[0]), 1), "vertical": round(float(hjc_in[1]), 1),
                                             "lateral": round(float(hjc_in[2]), 1), "hara_ap": HARA_AT_1700["ap_mm"],
                                             "hara_ap_pi": HARA_AT_1700["ap_pi_mm"], "hara_vertical": HARA_AT_1700["vertical_mm"],
                                             "hara_vertical_pi": HARA_AT_1700["vertical_pi_mm"]},
        "anterior_pelvic_plane_tilt_deg": round(float(np.degrees(np.arctan2(app[0], app[1]))), 1),
        "inter_asis_mm": round(float(np.linalg.norm(lm["asis_r"] - lm["asis_l"])), 1),
        "inter_asis_model_mm": round(float(2 * model_lm["rasis_r"][2]), 1),
    }

    # ---- the lumbar column
    t12l1_fit = fit.disc_centres(fitted)["t12_l1"]
    chord_fit = float(np.linalg.norm(t12l1_fit - a_dst["ljc"]))
    d_src = fit.disc_centres(src)
    chord_src = float(np.linalg.norm(d_src["t12_l1"] - l5s1))
    lumbar = {
        "t12_l1_fitted_mm": r1(t12l1_fit), "ljc_mm": r1(a_dst["ljc"]),
        "t12_l1_to_ljc_mm": {"fitted": round(chord_fit, 1), "source": round(chord_src, 1),
                             "source_at_pelvis_scale": round(chord_src * male_map.scale_sagittal, 1), "hay2015_women": HAY2015_LUMBAR_MM},
        "body_height_ratio": {lab: round(torso.height_ratio(src[k][0], fitted[k][0]), 3) for lab, k in zip(torso.LUMBAR_LABELS[1:], torso.LUMBAR_ORDER[1:])},        # his, L2 down; L1 is hers
        "depth_behind_body_mm": {lab: round(torso.depth_behind(fitted[k][0]), 1) for lab, k in zip(torso.LUMBAR_LABELS, torso.LUMBAR_ORDER)},
        "depth_scale": {"L1_hers_over_his": round(b.l1_depth, 3), **{lab: round(b.lumbar_depth[k], 3) for lab, k in zip(torso.LUMBAR_LABELS[1:], torso.LUMBAR_ORDER[1:])}},
        "tucked_mm": {name_of(k): round(v, 2) for k, v in b.tucked.items()},
        "blend_mm": {"y_top_source": round(float(l1l2[1]), 1), "y_bottom_source": round(float(l5s1[1]), 1)},
    }
    # the map must not fold: heights along the lumbar column stay in order
    ys = np.linspace(l5s1[1] - 20, l1l2[1] + 20, 200)
    yy = blend(np.c_[np.interp(ys, [l5s1[1], l1l2[1]], [l5s1[0], l1l2[0]]), ys, np.zeros_like(ys)])[:, 1]
    lumbar["min_vertical_stretch"] = round(float(np.min(np.diff(yy) / np.diff(ys))), 3)

    # ---- the waist: Freyja's narrowest torso section against the source's, carried by the fit
    def narrowest(skin, lo, hi):
        hs = np.arange(lo, hi + 0.1, 5.0)
        w = [np.abs(L[:, 1]).max() if (L := g.torso_loop(*skin, h)) is not None else np.inf for h in hs]
        return float(hs[int(np.argmin(w))]), float(np.min(w))
    wf, wfw = narrowest(fr_skin, 1000.0, 1150.0)
    wb, wbw = narrowest(skin_bp, 990.0, 1080.0)
    wb_fit = float(blend(np.array([[float(d_src["t12_l1"][0]), wb, 0.0]]))[0, 1])
    waist = {"freyja_mm": wf, "freyja_halfwidth_mm": round(wfw, 1), "source_mm": wb, "source_halfwidth_mm": round(wbw, 1),
             "source_waist_carried_by_fit_mm": round(wb_fit, 1), "freyja_minus_carried_mm": round(wf - wb_fit, 1),
             "source_waist_level": min(zip(torso.LUMBAR_LABELS, torso.LUMBAR_ORDER), key=lambda t: abs(fit.body_centre(src[t[1]][0])[1] - wb))[0]}

    # ---- volumes: bone outside the skin and the shell; bone inside the abdomen and pelvis segments
    ins, torso_m, shell = body_masks(fr_skin, th["axilla_mesh_mm"], th["shoulder_plane_lateral_mm"])
    planes = {"pelvis": (pe["mesh_nodes_mm"]["hjc"], pe["mesh_nodes_mm"]["hjc"] + pe["length_mm"]),
              "abdomen": (ab["mesh_nodes_mm"]["tjc"] - ab["length_mm"], ab["mesh_nodes_mm"]["tjc"])}
    vox = {}
    for kk, (v, f) in fitted.items():
        gr = group_of(kk)
        if gr in EXPORT_GROUPS + ("spine", "ribs", "cartilage"):
            m = g.voxel_inside(v, f, GRID.o, GRID.h, GRID.shape)
            vox[gr] = m if gr not in vox else (vox[gr] | m)
    vols = {}
    for gr, m in sorted(vox.items()):
        e = {"outside_skin_ml": round(1000 * GRID.litres(m & ~ins), 1), "outside_inner_skin_ml": round(1000 * GRID.litres(m & ins & ~shell & torso_m), 1)}
        for seg, (lo, hi) in planes.items():
            e[f"{seg}_inner_l"] = round(GRID.litres(m & shell & band(lo, hi)), 4)
        vols[gr] = e
    # ---- sensitivity, not used for the fit: the forward tilt of the pelvis about the hip axis at which none of it is outside the skin
    lookup = lambda P: ins[tuple(np.clip(np.floor((P - GRID.o) / GRID.h).astype(int), 0, np.array(GRID.shape) - 1).T)]
    pel = np.vstack([g.decimate(*src[k], DECIMATE_MM)[0] for k in torso.NIH_PARTS])
    sweep = []
    for dt in np.arange(0.0, 15.01, 0.5):
        m = torso.PelvisMap(pmap.c_src, pmap.c_dst, pmap.scale_sagittal, pmap.tilt_deg - dt, pmap.scale_lateral)
        sweep.append((dt, int((~lookup(m(pel))).sum()), m(ljc_nih[None])[0] - a_dst["ljc"]))
    clear = next((t for t in sweep if t[1] == 0), None)
    tilt_sens = {"step_deg": 0.5, "vertices": len(pel), "outside_at_fit": sweep[0][1],
                 "forward_tilt_to_clear_deg": None if clear is None else clear[0],
                 "ljc_moves_mm": None if clear is None else r1(clear[2]),
                 "outside_by_tilt": {f"{t:.1f}": n for t, n, _ in sweep[::2]}}

    segs = {seg: {"inner_l": round(GRID.litres(shell & band(lo, hi)), 4), "ledger_l": (pe if seg == "pelvis" else ab)["inner_volume_l"][ledger.INNER],
                  "planes_mm": [round(lo, 2), round(hi, 2)]} for seg, (lo, hi) in planes.items()}

    # ---- the male pelvis (memo 112), for the comparison; and where L5 meets the female sacrum
    from scipy.spatial import cKDTree
    male_vox = np.zeros(GRID.shape, bool)
    for k in MALE_PELVIS:
        male_vox |= g.voxel_inside(*male[k], GRID.o, GRID.h, GRID.shape)
    male_dec = np.vstack([g.decimate(*src[k], DECIMATE_MM)[0] for k in MALE_PELVIS])
    l5_vox = g.voxel_inside(*fitted["FMA13076"], GRID.o, GRID.h, GRID.shape)
    sac_vox = g.voxel_inside(*fitted["NIH:sacrum"], GRID.o, GRID.h, GRID.shape)
    gap = float(cKDTree(fitted["NIH:sacrum"][0]).query(fitted["FMA13076"][0])[0].min())
    male_lm = {}
    for side, k in (("r", "FMA16586"), ("l", "FMA16587")):
        for n, p in torso.hip_bone_landmarks(src[k][0], head_y=float(head[side][1])).items():
            if n in ("asis", "psis", "crest_lateral"):
                male_lm[f"{n}_{side}"] = male_map(p[None])[0]
    mdepth = torso.skin_depth(*fr_skin, np.vstack(list(male_lm.values())))
    male_report = {
        "pelvis_map": {"scale_sagittal": round(male_map.scale_sagittal, 4), "scale_lateral": round(male_map.scale_lateral, 4),
                       "tilt_deg": round(male_map.tilt_deg, 2)},
        "outside_skin_ml": round(1000 * GRID.litres(male_vox & ~ins), 1),
        "outside_skin_vertices_at_fit": int((~lookup(male_map(male_dec))).sum()), "vertices": len(male_dec),
        "landmark_skin_depth_mm": {n: round(float(d), 1) for n, d in zip(male_lm, mdepth)},
        "volume_ml": round(sum(g.mesh_volume(*src[k]) for k in MALE_PELVIS) / 1000.0, 1)}
    l5_sacrum = {"overlap_ml": round(1000 * GRID.litres(l5_vox & sac_vox), 2), "closest_mm": round(gap, 1),
                 "ljc_by_disc_minus_by_pelvis_mm": r1(anchors["ljc_by_disc"] - anchors["ljc_by_pelvis"])}

    res = {"schema": "torso-fit/1", "generated_by": "analysis/torso_skeleton_fit.py",
           "inputs": f"sha256:{inputs_hash(root, source, pelvis_source)}",
           "source": {"name": "BodyParts3D v3.0 (20110915)", "subject": "one adult Japanese male", "licence": "CC BY-SA 2.1 JP",
                      "attribution": "data/skeleton/ATTRIBUTION.md", "parts_added": len(torso.PARTS)},
           "frame": "CAD workbench, ISB mm: x anterior, y up, z right (cad/workbench/params.json), the mesh posture",
           "pelvis_source": pelvis_source_info, "male_pelvis": male_report, "l5_on_sacrum": l5_sacrum,
           "memo108_warp": {"rule": "wide", "height_map_bodyparts3d_mm": [round(x, 2) for x in hmap.bp], "t12_l1_freyja_mm": float(hmap.fr[1]),
                            "used_for": "the discs and the top of the L2 to L5 bridge; C7 to L1, the ribcage, the shoulders and the humeri are the placed female bones exactly"},
           "pelvis_map": {"scale_sagittal": round(pmap.scale_sagittal, 4), "scale_lateral": round(pmap.scale_lateral, 4),
                          "tilt_deg": round(pmap.tilt_deg, 2), "anchors_source_mm": {k: r1(v) for k, v in nih_anchor.items()},
                          "anchors_freyja_mm": {k: r1(v) for k, v in a_dst.items()}, "residual_mm": res_anchor},
           "femur_map": {s: {"scale": round(m.scale, 4), "turn_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(m.R) - 1) / 2, -1, 1)))), 2)}
                         for s, m in fmap.items()},
           "landmarks": landmarks, "against_model": model, "lumbar": lumbar, "waist": waist,
           "literature": {"town2023_soft_tissue_mm": TOWN2023_MM, "hay2015_lumbar_mm": HAY2015_LUMBAR_MM, "hara2016_at_1700_mm": HARA_AT_1700},
           "bone": vols, "segments": segs, "pelvis_tilt_sensitivity": tilt_sens,
           "constants": {"grid_mm": GRID.h, "inner_skin": cover.TABLE, "decimate_mm": DECIMATE_MM, "above_head_mm": torso.ABOVE_HEAD_MM,
                         "midline_mm": torso.MIDLINE_MM, "dumas_pelvis_length_mm": DUMAS_PELVIS_LENGTH_MM}}
    header = [f"GENERATED by analysis/torso_skeleton_fit.py from BodyParts3D v3.0 and {MESH} (inputs sha256:{res['inputs'][7:]}). Do not edit; rerun.",
              "BodyParts3D, (c) The Database Center for Life Science, licensed under CC Attribution-Share Alike 2.1 Japan; fitted to Freyja (discs, L2 to L5, femurs).",
              "Pelvis (hip bones, sacrum, coccyx): NIH 3D vh_f_pelvis, Visible Human Project female (memo 112c); fitted to Freyja.",
              "CAD workbench frame, mm: x anterior, y up, z right. Insert Mesh with units mm at the origin."]
    res["meshes"] = export_meshes(root, {k: v for k, v in fitted.items() if group_of(k) in EXPORT_GROUPS}, header)
    (root / OUT_PNG).parent.mkdir(parents=True, exist_ok=True)
    bones = {k: v for k, v in fitted.items() if group_of(k) != "skin"}
    figure(root / OUT_PNG, fr_skin, bones, shell, [1050.0, 960.0, 920.0, 880.0, 820.0])
    views(root / OUT_VIEWS, fr_skin, {k: v for k, v in bones.items() if group_of(k) != "arm"})
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True, help="folder of the BodyParts3D v3.0 binary STL files")
    ap.add_argument("--pelvis-source", required=True, help="the NIH 3D female pelvis STL (vh_f_pelvis), ASCII or binary")
    a = ap.parse_args(argv)
    res = run(ROOT, Path(a.source), Path(a.pelvis_source))
    out = ROOT / OUT_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    m = res["against_model"]
    print(f"wrote {OUT_JSON}: pelvis scale {res['pelvis_map']['scale_sagittal']}/{res['pelvis_map']['scale_lateral']}, tilt "
          f"{res['pelvis_map']['tilt_deg']} deg; ASIS fitted-model {m['asis_r_fitted_minus_model_mm']} mm; lumbar chord "
          f"{res['lumbar']['t12_l1_to_ljc_mm']['fitted']} mm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
