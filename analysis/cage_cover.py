"""analysis/cage_cover.py (memo 109, Joe on 2026-12-10: "skin is very thin over the sternum, and in fact over the entire ribcage ... we may be
able to move the ribcage closer to the skin and by doing so free up more usable volume"): how much room inside the ribcage a thinner cover over
the ribs buys, and what the frame's thickness costs, for the wide fit of memo 108.

Cover. The cover is the distance from the skin to the outer face of the cage bone. Memo 108's fit carries the source man's soft tissue (wide fit:
front 5.8 mm at the sternum, sides about 23 mm, back 15 mm, medians). A cover of c mm moves the cage wall outward, row by row, to c mm under the
skin wherever it lies deeper than that, and nowhere else:
- per 2 mm row in the thorax band, along rays every 1 deg from the centroid of the row's cage hull, the hull's radius r_h, the skin's r_s and the
  inner skin's r_i (the cover by region, memo 172b) are read; the new wall is at max(r_h, min(r_s - c, r_i));
- held as fitted: the breasts (BREAST_Y_MM, BREAST_DEG: the breast is a design element and the breast padding sits there), the shoulders above
  the axilla (SHOULDER_DEG: the shoulder joint and girdle sit there, not rib cover), and any ray that meets a girdle bone (clavicle, scapula)
  beyond the wall, which stops GIRDLE_GAP_MM short of it; a ray that meets a thoracic vertebra beyond the wall stops at the bone, so the
  spine is never swallowed into the cage's inside (the gutters beside it, where a human carries the erector spinae, do move);
- the cage's inside grows by the moved cells (inside the inner skin), and the outer band loses exactly the same cells: the thorax does not grow.
The frame (ribs, cartilage and sternum, grown by t mm) moves with the wall; its volume grows with the wall's perimeter, row by row (the spine
does not move). That frame figure is an estimate, stated as such.

Frame thickness t: 0 is bone-sized (a CFRP rib can be that size or smaller), 3 is memo 108's allowance for a printed rib. A cover c with a frame
t puts the frame's outer face c - t mm under the skin, and the table marks it. No wall passes the inner skin, so a cover thinner than a region's own depth gains nothing there.

Reads the gitignored meshes analysis/ribcage_fit.py wrote (cad/workbench/mesh/ribcage/*.obj, wide rule, decimated to 2 mm) and its JSON. The
decimated cage gives a hull within HULL_CHECK_PCT of the JSON's; every volume written here is the JSON's as-fitted value plus a difference
measured on the decimated meshes, so the "fitted" row repeats data/skeleton/ribcage_fit.json exactly.

Writes data/skeleton/cage_cover.json (generated, banner keys, no timestamps) and data/skeleton/cage_cover.png (six sections: the fitted
cage, the 7 mm cover Joe chose and the published profile).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

from skeleton import fit, geometry as g  # noqa: E402

FIT_JSON = "data/skeleton/ribcage_fit.json"
OUT_JSON = "data/skeleton/cage_cover.json"
OUT_PNG = "data/skeleton/cage_cover.png"
FIG_HEIGHTS_MM = (1130.0, 1180.0, 1230.0, 1270.0, 1320.0, 1380.0)
MESH_DIR = "cad/workbench/mesh/ribcage"
RULE = "wide"                       # Joe's choice of 2026-12-10 (memo 108 decision 1); the exported meshes are the wide fit
COVERS_MM = (20.0, 15.0, 12.0, 10.0, 8.0, 7.0, 5.0)    # 7: Joe's choice of 2026-12-11 (memo 109b), with bone-sized ribs as the shell
FRAMES_MM = (0, 2, 3, 4)
STEP_DEG = 1.0
BREAST_Y_MM = (1180.0, 1300.0)      # her skin stands more than 5 mm proud of the sternum line at z 30 to 100 mm from y 1190 to 1290 (memo 109)
BREAST_DEG = (10.0, 80.0)           # from anterior, either side
SHOULDER_DEG = (45.0, 135.0)        # above the axilla, either side
GIRDLE_GAP_MM = 5.0
HULL_CHECK_PCT = 1.0
# The outer band's regions (memo 109b, Joe 2026-12-11), by the same rules as the holds: the breasts, the shoulder above the axilla, the back
# beside and behind the shoulder blades (from the fitted scapula's lowest point up, more than 135 deg from the front), and the rest, the cover
# over the ribs. Angles from the row's cage hull centre (rows without a hull: the shell's centroid).
REGIONS = ("breast", "shoulder", "back", "rib_cover")
BACK_DEG = 135.0
# Published soft tissue over the ribs of normal-BMI women, by region (memo 109 table). Angles from anterior, either side.
PROFILE = {"name": "published, normal-BMI women", "front_mm": 10.0, "side_mm": 10.0, "back_mm": 18.0,
           "front_deg": 45.0, "back_deg": 120.0}


def sha12(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()[:12]


def cover_at(theta_deg, cover):
    """The cover (mm) along a ray: a number, or a profile dict by region."""
    if not isinstance(cover, dict):
        return np.full_like(theta_deg, float(cover), dtype=float)
    a = np.abs(theta_deg)
    return np.where(a <= cover["front_deg"], cover["front_mm"], np.where(a <= cover["back_deg"], cover["side_mm"], cover["back_mm"]))


def region_of(y, theta_deg, axilla, back_y):
    """The outer-band region of each direction (deg from anterior) at height y. Pure: the unit test drives it."""
    a = np.abs(np.asarray(theta_deg, float))
    out = np.full(a.shape, "rib_cover", dtype=object)
    back = (a > BACK_DEG) & (y >= back_y)
    out[back] = "back"
    if y > axilla:
        out[(a >= SHOULDER_DEG[0]) & (a <= SHOULDER_DEG[1])] = "shoulder"
    if BREAST_Y_MM[0] <= y <= BREAST_Y_MM[1]:
        out[(a >= BREAST_DEG[0]) & (a <= BREAST_DEG[1])] = "breast"
    return out


def moved_radius(r_hull, r_skin, theta_deg, y, cover, axilla, r_girdle, r_spine=None, r_inner=None):
    """The new wall radius along each ray (all arrays over the rays of one row). Pure: the unit test drives it with synthetic rows."""
    target = r_skin - cover_at(theta_deg, cover)
    if r_inner is not None:
        target = np.minimum(target, r_inner)
    a = np.abs(theta_deg)
    hold = np.zeros_like(r_hull, dtype=bool)
    if BREAST_Y_MM[0] <= y <= BREAST_Y_MM[1]:
        hold |= (a >= BREAST_DEG[0]) & (a <= BREAST_DEG[1])
    if y > axilla:
        hold |= (a >= SHOULDER_DEG[0]) & (a <= SHOULDER_DEG[1])
    hold |= ~np.isfinite(target) | ~np.isfinite(r_hull)
    target = np.minimum(target, r_girdle - GIRDLE_GAP_MM)
    if r_spine is not None:
        target = np.minimum(target, r_spine)
    out = np.where(hold, r_hull, np.maximum(r_hull, target))
    return np.where(np.isfinite(out), out, r_hull)


def _ray_exit(mask_row, xc, zc, c, th, rmax=320.0, step=1.0):
    """Distance from c along each angle to the first cell outside mask_row (nan if c itself is outside)."""
    r = np.arange(0.0, rmax, step)
    X = c[0] + np.cos(th)[:, None] * r[None, :]
    Z = c[1] + np.sin(th)[:, None] * r[None, :]
    h = xc[1] - xc[0]
    i = np.clip(np.round((X - xc[0]) / h).astype(int), 0, len(xc) - 1)
    k = np.clip(np.round((Z - zc[0]) / h).astype(int), 0, len(zc) - 1)
    inside = mask_row[i, k] & (X >= xc[0] - h / 2) & (X <= xc[-1] + h / 2) & (Z >= zc[0] - h / 2) & (Z <= zc[-1] + h / 2)
    first_out = np.argmax(~inside, axis=1)
    return np.where(inside[:, 0], r[first_out], np.nan)


def _sector_min(points2, c, th, lo):
    """Per ray: the nearest of points2 within +-STEP_DEG of the ray and beyond radius lo (inf where none)."""
    out = np.full(len(th), np.inf)
    if not len(points2):
        return out
    d = points2 - c
    ang, rad = np.arctan2(d[:, 1], d[:, 0]), np.hypot(d[:, 0], d[:, 1])
    for n, t in enumerate(th):
        m = (np.abs(np.angle(np.exp(1j * (ang - t)))) <= np.radians(STEP_DEG)) & (rad > lo[n])
        if m.any():
            out[n] = rad[m].min()
    return out


def _fill_polygon(P, xc, zc):
    from matplotlib.path import Path as MPath
    Xg, Zg = np.meshgrid(xc, zc, indexing="ij")
    return MPath(P).contains_points(np.c_[Xg.ravel(), Zg.ravel()]).reshape(len(xc), len(zc))


def load_meshes(root: Path):
    groups = {}
    for gr in ("ribs", "cartilage", "sternum", "girdle", "spine"):
        v, _ = g.read_obj(root / MESH_DIR / f"freyja-ribcage-{gr}.obj")
        groups[gr] = v
    return groups


def run(root: Path) -> dict:
    import yaml
    from scipy.spatial import ConvexHull
    import ribcage_fit as rf
    fj = json.loads((root / FIT_JSON).read_text(encoding="utf-8"))
    base = fj["fits"][RULE]["volumes"]["thorax"]
    th = yaml.safe_load((root / rf.THORAX).read_text())
    prm = {p["name"]: p["value"] for p in json.loads((root / rf.PARAMS).read_text())["parameters"]}
    nodes = th["mesh_nodes_mm"]
    planes = {"abdomen": (nodes["tjc"] - prm["abdomen_len"], nodes["tjc"]), "thorax": (nodes["tjc"], nodes["cjc"])}
    fr_skin = g.read_obj(root / rf.MESH)
    skin, shell = rf.body_masks(fr_skin, planes, th["axilla_mesh_mm"], th["shoulder_plane_lateral_mm"])
    G = rf.GRID
    T, S = (m & rf.band("thorax", planes) for m in (shell, skin))
    meshes = load_meshes(root)
    cage = np.vstack([meshes[k] for k in fit.CAGE])
    hull = g.section_hull(cage, G, rf.HULL_HALF_MM)
    hull_l = G.litres(hull & T)
    check_pct = 100 * (hull_l - base["cage_enclosure_l"]) / base["cage_enclosure_l"]
    if abs(check_pct) > HULL_CHECK_PCT:
        raise SystemExit(f"decimated cage hull {hull_l:.4f} l is {check_pct:+.2f} % off the JSON's {base['cage_enclosure_l']} l: rerun "
                         f"analysis/ribcage_fit.py so the meshes and the JSON agree")
    xc, yc, zc = G.centres(0), G.centres(1), G.centres(2)
    thetas = np.radians(np.arange(-180.0, 180.0, STEP_DEG))
    deg = np.degrees(thetas)
    lo, hi = planes["thorax"]
    rows = [j for j, y in enumerate(yc) if lo <= y < hi]
    # per row: centre, hull radius, shell radius, girdle radius, hull perimeter
    geo = {}
    for j in rows:
        y = yc[j]
        P = cage[np.abs(cage[:, 1] - y) < rf.HULL_HALF_MM][:, [0, 2]]
        if len(P) < 4 or not hull[:, j, :].any():
            continue
        H = ConvexHull(P)
        poly = P[H.vertices]
        c = poly.mean(axis=0)
        r_h = g.polar(poly, c, thetas)
        r_s, r_i = (_ray_exit(m[:, j, :], xc, zc, c, thetas) for m in (S, T))
        Gp = meshes["girdle"][np.abs(meshes["girdle"][:, 1] - y) < rf.HULL_HALF_MM][:, [0, 2]]
        r_g = _sector_min(Gp, c, thetas, r_h)
        Sp = meshes["spine"][np.abs(meshes["spine"][:, 1] - y) < rf.HULL_HALF_MM][:, [0, 2]]
        r_v = _sector_min(Sp, c, thetas, r_h)
        geo[j] = (y, c, r_h, r_s, r_i, r_g, r_v, H.area)            # in 2D, ConvexHull.area is the perimeter
    cage_frame = {t: sum(base[f"{gr}_t{t}_l"] for gr in fit.CAGE) for t in FRAMES_MM}

    fig_rows = {int(np.argmin([abs(geo[j][0] - h) if j in geo else 1e9 for j in range(len(yc))])): h for h in FIG_HEIGHTS_MM}
    walls = {}

    back_y = float(meshes["girdle"][:, 1].min())
    Xg, Zg = np.meshgrid(xc, zc, indexing="ij")

    def regions(new):
        """Litres of the outer band (T outside the new hull) per region; rib_cover takes the remainder so the sum is the JSON's band."""
        acc = dict.fromkeys(REGIONS, 0.0)
        for j in rows:
            out = T[:, j, :] & ~new[:, j, :]
            if not out.any():
                continue
            c = geo[j][1] if j in geo else np.array([Xg[T[:, j, :]].mean(), Zg[T[:, j, :]].mean()])
            names = region_of(yc[j], np.degrees(np.arctan2(Zg[out] - c[1], Xg[out] - c[0])), th["axilla_mesh_mm"], back_y)
            for r in REGIONS:
                acc[r] += float((names == r).sum()) * G.h ** 3 / 1e6
        return acc

    def evaluate(cover):
        new = hull.copy()
        per_old = per_new = 0.0
        held_rows = 0
        for j, (y, c, r_h, r_s, r_i, r_g, r_v, per) in geo.items():
            r_n = r_h if cover is None else moved_radius(r_h, r_s, deg, y, cover, th["axilla_mesh_mm"], r_g, r_v, r_i)
            if cover is None:
                continue
            if j in fig_rows:
                walls[(j, "profile" if isinstance(cover, dict) else f"{cover:g}")] = r_n
            if np.allclose(r_n, r_h):
                held_rows += 1
            Pn = c + np.c_[np.cos(thetas), np.sin(thetas)] * r_n[:, None]
            new[:, j, :] |= _fill_polygon(Pn, xc, zc)
            per_old += per
            per_new += float(np.sum(np.hypot(*np.diff(np.vstack([Pn, Pn[:1]]), axis=0).T)))
        gain = G.litres(new & T) - hull_l
        ratio = per_new / per_old if per_old else 1.0
        out = {"inside_gain_l": round(gain, 4), "perimeter_ratio": round(ratio, 4), "rows": len(geo), "rows_unmoved": held_rows,
               "volumes": {}}
        reg = regions(new)
        band_l = base["outside_cage_l"] - gain
        reg["rib_cover"] = band_l - sum(v for k, v in reg.items() if k != "rib_cover")
        out["regions_l"] = {k: round(v, 4) for k, v in reg.items()}
        for t in FRAMES_MM:
            dframe = cage_frame[t] * (ratio - 1)
            out["volumes"][f"t{t}"] = {"cage_enclosure_l": round(base["cage_enclosure_l"] + gain, 4),
                                       "outside_cage_l": round(base["outside_cage_l"] - gain, 4),
                                       "frame_l": round(base[f"frame_t{t}_l"] + dframe, 4),
                                       "cavity_l": round(base[f"cavity_t{t}_l"] + gain - dframe, 4)}
        return out

    res = {"schema": "cage-cover/1", "generated_by": "analysis/cage_cover.py",
           "inputs": f"sha256:{sha12((root / FIT_JSON).read_bytes() + Path(__file__).read_bytes())}",
           "ribcage_fit_inputs": fj["inputs"], "rule": RULE, "segment": "thorax",
           "constants": {"inner_skin": "by region", "step_deg": STEP_DEG, "breast_y_mm": list(BREAST_Y_MM), "breast_deg": list(BREAST_DEG),
                         "shoulder_deg": list(SHOULDER_DEG), "axilla_mm": th["axilla_mesh_mm"], "girdle_gap_mm": GIRDLE_GAP_MM},
           "fitted_regions_note": "fitted regions measured on the decimated hull; rib_cover is the remainder against ribcage_fit.json's band",
           "hull_check": {"decimated_l": round(hull_l, 4), "json_l": base["cage_enclosure_l"], "diff_pct": round(check_pct, 3)},
           "profile": PROFILE,
           "cover": {"fitted": {"inside_gain_l": 0.0, "perimeter_ratio": 1.0, "regions_l": evaluate(None)["regions_l"], "volumes": {
               f"t{t}": {"cage_enclosure_l": base["cage_enclosure_l"], "outside_cage_l": base["outside_cage_l"],
                         "frame_l": base[f"frame_t{t}_l"], "cavity_l": base[f"cavity_t{t}_l"]} for t in FRAMES_MM}}}}
    res["constants"].update(back_deg=BACK_DEG, back_y_mm=round(back_y, 2), regions=list(REGIONS))
    for c in COVERS_MM:
        res["cover"][f"{c:g}"] = evaluate(c)
    res["cover"]["profile"] = evaluate(PROFILE)
    figure(root / OUT_PNG, G, T, geo, walls, fig_rows, thetas, cage, meshes)
    for k, v in res["cover"].items():
        if k in ("fitted", "profile"):
            continue
        for t in FRAMES_MM:
            v["volumes"][f"t{t}"]["frame_face_under_skin_mm"] = round(float(k) - t, 1)
    return res


def figure(path, G, T, geo, walls, fig_rows, thetas, cage, meshes):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    xc, zc = G.centres(0), G.centres(2)
    fig, ax = plt.subplots(2, 3, figsize=(15, 9))
    for a, (j, h) in zip(ax.ravel(), sorted(fig_rows.items())):
        y, c, r_h = geo[j][0], geo[j][1], geo[j][2]
        a.contourf(zc, xc, T[:, j, :].astype(float), levels=[0.5, 1.5], colors=["#dfe8f5"])
        for gr, col in (("ribs", "k"), ("cartilage", "0.45"), ("sternum", "tab:red"), ("spine", "tab:blue"), ("girdle", "tab:green")):
            P = meshes[gr][np.abs(meshes[gr][:, 1] - y) < 1.5]
            a.plot(P[:, 2], P[:, 0], ",", c=col)
        ring = lambda r: (c[1] + np.sin(thetas) * r, c[0] + np.cos(thetas) * r)
        a.plot(*ring(r_h), c="tab:purple", lw=1.0, label="cage as fitted")
        a.plot(*ring(walls[(j, "7")]), c="tab:orange", lw=1.0, label="7 mm cover (Joe, memo 109b)")
        a.plot(*ring(walls[(j, "profile")]), c="tab:olive", lw=1.0, ls="--", label="published profile")
        a.set_aspect("equal")
        a.set_xlim(-230, 230)
        a.set_ylim(-110, 200)
        a.set_title(f"y = {y:.0f} mm (front up, right to the right); inner skin blue", fontsize=8)
    ax[0, 0].legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    fig.savefig(path, dpi=70)
    plt.close(fig)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.parse_args(argv)
    res = run(ROOT)
    out = ROOT / OUT_JSON
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for k, v in res["cover"].items():
        t3, t0 = v["volumes"]["t3"], v["volumes"]["t0"]
        print(f"cover {k:>8}: inside +{v['inside_gain_l']:.3f} l; cavity t3 {t3['cavity_l']:.3f} l, t0 {t0['cavity_l']:.3f} l; "
              f"outside {t3['outside_cage_l']:.3f} l")
    return 0


if __name__ == "__main__":
    sys.exit(main())
