"""Pictures of placed contents in the body (body plans brief 2, Finish): the parts as solids, the skin as glass, the ribcage wall as rings and the
spine column in grey, from three sides. Reads run files, the envelope cache and the cage wall; numpy and matplotlib only.

    python tools/placement/draw.py --out FILE.png --title "..." pl.<id> [pl.<id> ...] [--gaps gp.<id> ...]        (one run per segment, trunk or a single limb)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

from placement import bodies as bd  # noqa: E402

# one colour per kind of part, the same in every picture
COLOURS = {"battery-pack": "#1baf7a", "compute": "#2a78d6", "devkit": "#2a78d6", "cooling": "#86b6ef", "power-distribution": "#eda100", "neck-unit": "#4a3aa7", "spine-actuator": "#e34948",
           "pitch-unit": "#eb6834", "roll-unit": "#eb6834", "yaw-unit": "#f0a27f", "hip-unit-1": "#eb6834", "hip-unit-2": "#eb6834", "rotation-unit": "#f0a27f", "cable-stages": "#e87ba4",
           "knee-motor": "#4a3aa7", "ankle-motor": "#4a3aa7", "elbow-drive": "#4a3aa7",
           # memo 148's mounted parts
           "small-pack": "#1baf7a", "computer": "#2a78d6", "computer-cooling": "#86b6ef", "switchgear": "#eda100", "dcdc": "#eda100", "brake-resistor": "#eda100", "dcdc-board": "#eda100", "neck-motor": "#4a3aa7",
           "spine-fe-motor": "#e34948", "spine-side-motor": "#e34948", "twist-motor": "#e34948", "spine-fe-set": "#e87ba4", "spine-side-set": "#e87ba4", "spine-side-top": "#e87ba4",
           "spine-fe-board": "#d9c36a", "pitch-motor": "#eb6834", "roll-motor": "#eb6834", "yaw-motor": "#eb6834", "hip1-motor": "#eb6834", "hip2-motor": "#eb6834", "rotation-motor": "#f0a27f",
           "rotation-stage": "#e87ba4", "leg-turn-in-bone": "#f0a27f", "hip1-board": "#d9c36a", "hip-boards": "#d9c36a", "knee-board": "#d9c36a", "ankle-boards": "#d9c36a", "yaw-board": "#d9c36a", "elbow-board": "#d9c36a",
           "knee-drive": "#4a3aa7", "ankle-drive": "#4a3aa7", "elbow-motor": "#4a3aa7",
           # memo 171's small pieces: the split switch box, the brake resistor
           "string-switch": "#00a3a3", "stop-board": "#00a3a3", "limb-fuse": "#00a3a3", "bus-capacitor": "#00a3a3", "service-plug": "#00a3a3",
           "brake-plate": "#7a4b00", "brake-switch": "#7a4b00", "brake-resistor-small": "#7a4b00"}
FIXED, SPINE = "#b9b7ae", "#8b8980"
VIEWS = (("from the front", (1.0, 0.0, 0.0)), ("from the front left, above", (0.72, 0.55, 0.42)), ("from the left side", (0.0, 1.0, 0.0)), ("from behind", (-1.0, 0.0, 0.0)))


def _rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0


def with_gaps(doc: dict, gaps: list) -> dict:
    """The run with the small parts of its gap run standing in it."""
    small = [p for g in gaps if g["run"] == doc["id"] for p in g["parts"]]
    return {**doc, "parts": doc["parts"] + [{**p, "shapes": [{**p["shape"], "at_mm": [0, 0, 0]}], "mirrored": False} for p in small]}


def solids(docs, spaces, offsets) -> list:
    """[(shapes, R, t, colour, label)] of every part, fixed room and spine cylinder, in the picture's frame."""
    from scipy.spatial.transform import Rotation
    out = []
    for d, sp, off in zip(docs, spaces, offsets):
        for p in d["parts"]:
            sh = [({k: v for k, v in s.items() if k not in ("along_mm", "at_mm")}, np.array(s["at_mm"] if "at_mm" in s else [0, 0, s["along_mm"]], float)) for s in p["shapes"]]
            R, t = Rotation.from_euler("xyz", p["rpy_deg"], degrees=True).as_matrix(), np.array(p["centre_mm"], float)
            sides = [(R, t)] + ([(bd.MIRROR[:, None] * R * bd.MIRROR, bd.MIRROR * t)] if p["mirrored"] else [])
            out += [(sh, r, c + off, COLOURS.get(p["tenant"], "#898781"), p["part"]) for r, c in sides]
        for f in d["fixed"]:
            R = Rotation.from_euler("xyz", f["rpy_deg"], degrees=True).as_matrix()
            out.append(([(f["shape"], np.zeros(3))], R, np.array(f["centre_mm"], float) + off, FIXED, f["part"]))
        for name in sorted({p["region"] for p in d["parts"]} & set(sp.regions)):     # the bone the parts stand beside
            out += [([(piece, np.zeros(3))], Rotation.from_euler("xyz", pose[3:], degrees=True).as_matrix(), np.array(pose[:3], float) + off, SPINE, "bone")
                    for _, _, piece, pose in sp.pieces(name)]
        for _, comp, pose in sp.spine_items:
            R = Rotation.from_euler("xyz", pose[3:], degrees=True).as_matrix()
            out.append(([(comp.primitive, np.zeros(3))], R, np.array(pose[:3]) + off, SPINE, "spine column"))
    return out


def skin_grid(spaces, offsets, h=4.0):
    """The bodies' skin distance on one grid in the picture's frame, each segment over its own slab: (origin, h, sd)."""
    lo = np.min([sp.o + o for sp, o in zip(spaces, offsets)], axis=0)
    hi = np.max([sp.o + sp.h * np.array(sp.shape) + o for sp, o in zip(spaces, offsets)], axis=0)
    ax = [np.arange(a, b, h) for a, b in zip(lo, hi)]
    out = np.full([len(a) for a in ax], -60.0, np.float32)
    for sp, o in zip(spaces, offsets):
        z1, z0 = sp.seg.z_top + o[2], sp.seg.z_top - sp.seg.length + o[2]
        k = np.flatnonzero((ax[2] <= z1) & (ax[2] >= z0))
        G = np.stack(np.meshgrid(ax[0], ax[1], ax[2][k], indexing="ij"), axis=-1).reshape(-1, 3)
        v = sp.seg.signed_distance(G - o)
        if sp.plane_y is not None:
            v = np.minimum(v, sp.plane_y - np.abs(G[:, 1] - o[1]))
        out[:, :, k] = v.reshape(len(ax[0]), len(ax[1]), len(k))
    return lo, h, out


def _trace(f, P, d, reach, steps=90, eps=0.4):
    """Sphere tracing: distance along d to the first surface of f, inf where none within reach."""
    s = np.zeros(len(P))
    live = np.arange(len(P))
    hit = np.full(len(P), np.inf)
    for _ in range(steps):
        v = f(P[live] + s[live, None] * d)
        done = v < eps
        hit[live[done]] = s[live[done]]
        s[live] += np.maximum(v, eps)
        live = live[~done & (s[live] < reach)]
        if not len(live):
            break
    return hit


def view(items, skin, towards, px=1.0):
    """(image RGBA, right axis, up axis, extent) of the scene seen from the direction `towards`."""
    from scipy import ndimage
    n = np.array(towards) / np.linalg.norm(towards)
    right = np.cross([0, 0, 1.0], n)
    right /= np.linalg.norm(right)
    up = np.cross(n, right)
    lo, h, G = skin
    size = h * np.array(G.shape)
    C = lo + size / 2
    corners = np.array([[a, b, c] for a in (0, 1) for b in (0, 1) for c in (0, 1)]) * size + lo
    u0, u1 = (corners @ right).min(), (corners @ right).max()
    v0, v1 = (corners @ up).min(), (corners @ up).max()
    U, V = np.meshgrid(np.arange(u0, u1, px), np.arange(v1, v0, -px))
    far = float(np.linalg.norm(size))
    P = U.reshape(-1, 1) * right + V.reshape(-1, 1) * up + (float(C @ n) + far / 2) * n
    d = -n
    sk = lambda Q: -ndimage.map_coordinates(G, ((Q - lo) / h).T, order=1, mode="constant", cval=-20.0)
    hs = _trace(lambda Q: np.maximum(sk(Q), 0) * 0.8, P, d, far)
    img = np.ones((len(P), 3))
    depth = np.full(len(P), np.inf)
    light = n * 0.75 + up * 0.55 - right * 0.35
    light /= np.linalg.norm(light)
    for sh, R, t, colour, _ in items:
        r = max(float(np.linalg.norm(o)) + bd.reach_mm(s) for s, o in sh)
        rel = P - t
        near = np.flatnonzero(((rel - (rel @ d)[:, None] * d) ** 2).sum(1) < r * r)
        if not len(near):
            continue
        f = lambda Q: np.min([bd.sdf(s, (Q - t) @ R - o)[0] for s, o in sh], axis=0)
        a0 = -(rel[near] @ d) - r - 1
        hp = _trace(f, P[near] + a0[:, None] * d, d, 2 * r + 2, eps=0.15) + a0
        ok = hp < depth[near]
        k = near[ok]
        Q = P[k] + hp[ok][:, None] * d
        g = np.stack([f(Q + e) - f(Q - e) for e in 0.5 * np.eye(3)], axis=1)
        g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
        shade = 0.45 + 0.55 * np.clip(g @ light, 0, 1)
        edge = np.clip((g @ n) * 4, 0.55, 1)
        img[k] = _rgb(colour) * (shade * edge)[:, None]
        depth[k] = hp[ok]
    k = np.flatnonzero(np.isfinite(hs))                      # the skin as glass: strong at its rim, faint face on
    Q = P[k] + hs[k][:, None] * d
    g = np.stack([sk(Q + e) - sk(Q - e) for e in 4.0 * np.eye(3)], axis=1)
    g /= np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]
    a = 0.10 + 0.55 * (1 - np.clip(np.abs(g @ n), 0, 1)) ** 2
    a = np.where(hs[k] < depth[k], a, 0.0)
    img[k] = img[k] * (1 - a[:, None]) + np.array([0.55, 0.60, 0.68]) * a[:, None]
    return img.reshape(*U.shape, 3), right, up, (u0, u1, v0, v1)


def picture(docs, spaces, title, subtitle, out, views=VIEWS, mark=None, px=1.0):
    """mark: (point in the picture's frame, words) circled in red."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    offsets = [np.array([0.0, 0.0, float(sp.seg.meta.get("origin_xyz", [0, 0, 0])[2])]) for sp in spaces]
    base = offsets[0][2]
    offsets = [o - [0, 0, base] for o in offsets]
    items, skin = solids(docs, spaces, offsets), skin_grid(spaces, offsets)
    shots = [(name, *view(items, skin, v, px)) for name, v in views]
    w = [s[4][1] - s[4][0] for s in shots]
    tall = max(s[4][3] - s[4][2] for s in shots)
    fig, axs = plt.subplots(1, len(shots), figsize=(sum(w) / 62, tall / 62 + 1.7), gridspec_kw={"width_ratios": w}, squeeze=False)
    for ax, (name, img, right, up, ext) in zip(axs[0], shots):
        ax.imshow(np.clip(img, 0, 1), extent=ext, interpolation="bilinear")
        for sp, off in zip(spaces, offsets):
            if sp.cage is not None:
                a = np.radians(np.arange(0, 361, 360 / sp.cage.n))
                for i in range(0, len(sp.cage.z), 16):
                    r = np.r_[sp.cage.r[i], sp.cage.r[i][0]]
                    ring = np.c_[sp.cage.c[i][0] + r * np.cos(a), sp.cage.c[i][1] + r * np.sin(a), np.full(len(a), sp.cage.z[i])] + off
                    ax.plot(ring @ right, ring @ up, color="#52514e", lw=0.5, alpha=0.45)
        if mark is not None:
            ax.plot(mark[0] @ right, mark[0] @ up, "o", ms=26, mfc="none", mec="#d03b3b", mew=2.4)
        ax.set_title(name, fontsize=11, color="#52514e")
        ax.set_xlim(ext[0], ext[1]), ax.set_ylim(ext[2], ext[3])
        ax.axis("off")
    seen = {}
    for _, _, _, colour, label in items:
        seen.setdefault(colour, [])
        base_name = label.split(" + ")[0].rstrip("0123456789 ")
        if base_name not in seen[colour]:
            seen[colour].append(base_name)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in seen], [", ".join(v).replace("-", " ") for v in seen.values()], loc="lower center", ncol=min(5, len(seen)), frameon=False, fontsize=10)
    fig.suptitle(title, fontsize=15, x=0.02, ha="left", fontweight="bold", color="#0b0b0b")
    fig.text(0.02, 1 - 0.62 / fig.get_figheight(), subtitle, fontsize=10.5, color="#52514e", va="top")
    fig.subplots_adjust(left=0.01, right=0.99, top=1 - 1.05 / fig.get_figheight(), bottom=0.6 / fig.get_figheight(), wspace=0.02)
    fig.savefig(out, dpi=130, facecolor="white")
    plt.close(fig)


def main(argv=None) -> int:
    from placement import rules as rl, runs
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--gaps", nargs="+", default=[], help="gap runs of these placement runs, drawn with them")
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--mark", nargs=4, metavar=("SEGMENT", "X", "Y", "Z"), help="circle a point of a segment's frame")
    args = ap.parse_args(argv)
    rules = rl.load(ROOT)
    docs = [json.loads((ROOT / runs.RUN_DIR / f"{r}.json").read_text(encoding="utf-8")) for r in args.runs]
    gap_docs = [json.loads((ROOT / "bodyplan/gaps" / f"{g}.json").read_text(encoding="utf-8")) for g in args.gaps]
    if stray := [g["id"] for g in gap_docs if g["run"] not in args.runs]:
        ap.error(f"{', '.join(stray)}: made in a placement run that is not drawn")
    docs = [with_gaps(d, gap_docs) for d in docs]
    spaces = [runs.load_space(ROOT, d["segment"], rules, mounted=d["solver"] != runs.BARE_SOLVER) for d in docs]
    mark = None
    if args.mark:
        z = lambda sp: float(sp.seg.meta.get("origin_xyz", [0, 0, 0])[2])
        i = [d["segment"] for d in docs].index(args.mark[0])
        mark = (np.array([float(x) for x in args.mark[1:]]) + [0, 0, z(spaces[i]) - z(spaces[0])], "")
    picture(docs, spaces, args.title, args.subtitle, args.out, mark=mark)
    return 0


if __name__ == "__main__":
    sys.exit(main())
