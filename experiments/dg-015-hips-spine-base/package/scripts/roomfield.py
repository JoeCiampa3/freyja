"""roomfield.py (dg-015): the free room of the pelvis, belly and thigh as one field, and the slots a motor of a given size has in it.

The field M(P), mm, on a 4 mm grid in frame E (fitlib.py): how far a point of a pelvis-fixed part at P is inside every rule that does not
depend on another part of the concept:
    skin     5 mm inside the skin at EVERY sampled hip pose: the union of the pelvis and belly grids as they stand and the thigh grid turned
             with the thigh (so a pelvis part may not sit where only the thigh's skin covers it at some pose);
    column   5 mm from the reserved lumbar column at the upright pose and at its eight bent poses;
    planes   under the chest's lower face at the full bends (the belly's planes), for points above the pelvis's top;
    reserve  outside the two fall rooms a side.
A part fits at a pose when M is 0 or more at every sample of its surface and its middle. The hip joint's own room (a ball at each hip
centre) is applied by the caller, because its radius is a variable of the goal.

The thigh's field T(P): 5 mm inside the thigh's own skin and outside the knee fall room, in the thigh's frame placed at the hip centre.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/roomfield.py
Writes package/data/slots.json and package/figures/slots-*.png.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402

PKG = f.PKG
H = 4.0
GX, GY, GZ = np.arange(-136.0, 121.0, H), np.arange(-172.0, 173.0, H), np.arange(-180.0, 161.0, H)
TZ = np.arange(-420.0, 61.0, H)          # the thigh's field runs down to the knee


def _fall(P):
    d = np.full(len(P), np.inf)
    for fz in f.FALL:
        for s in (1, -1):
            q = np.abs(P - np.array(fz["at"]) * [1, s, 1]) - np.array(fz["half"])
            d = np.minimum(d, np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(axis=1), 0))
    return d


def build(w: f.World, poses=None) -> dict:
    poses = poses or f.hip_poses()
    X, Y, Z = np.meshgrid(GX, GY, GZ, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    trunk = w.trunk_sd(P)
    skin = trunk.copy()
    need = trunk < f.SHELL                                           # only these lean on the thigh's skin
    Q = np.where(P[need][:, 1:2] > 0, P[need] * f.MIRROR, P[need])
    worst = np.full(need.sum(), np.inf)
    for q in poses:
        worst = np.minimum(worst, np.maximum(trunk[need], w.thigh_sd(Q, f.hip_R(*q))))
    skin[need] = worst
    m = skin - f.SHELL
    col = np.full(len(P), np.inf)
    up = P[:, 2] > -30.0
    for pname, items in w.column():
        for level, a, b, r in items:
            ax = (b - a) / np.linalg.norm(b - a)
            Rc = f.pb.rotation_to(ax)
            d = f.pb.sdf({"type": "cylinder", "diameter": 2 * r, "length": float(np.linalg.norm(b - a))}, (P[up] - (a + b) / 2) @ Rc)[0]
            col[up] = np.minimum(col[up], d)
    m = np.minimum(m, col - f.CLEAR)
    A = P - w.off["abdomen"]
    for nx, ny, nz, dd in f.BELLY_PLANES:
        pl = dd - A @ np.array([nx, ny, nz])
        m = np.where(P[:, 2] > 0.0, np.minimum(m, pl), m)
    m = np.minimum(m, _fall(P))
    M = m.reshape(X.shape)
    Xt, Yt, Zt = np.meshgrid(GX, GY, TZ, indexing="ij")
    Pt = np.column_stack([Xt.ravel(), Yt.ravel(), Zt.ravel()])
    t = w.thigh_sd(Pt) - f.SHELL
    kq = np.abs(Pt - (f.HJC + np.array(f.KNEE_FALL["at"]))) - np.array(f.KNEE_FALL["half"])
    t = np.minimum(t, np.linalg.norm(np.maximum(kq, 0), axis=1) + np.minimum(kq.max(axis=1), 0))
    return {"M": M, "T": t.reshape(Xt.shape), "trunk_only": (trunk - f.SHELL).reshape(X.shape), "column": col.reshape(X.shape)}


def cached(w: f.World | None = None) -> dict:
    """The fields, built once a machine (a scratch file outside the repo: it is derived, 3 MB, and rebuilt in about a minute)."""
    import os
    import tempfile
    p = Path(os.environ.get("DG15_FIELD", Path(tempfile.gettempdir()) / "dg15-roomfield.npz"))
    if p.exists():
        return dict(np.load(p))
    out = build(w or f.World())
    np.savez_compressed(p, **out)
    return out


def sample(F, P, zgrid=GZ):
    """The field at points P (trilinear; outside the grid: far outside)."""
    idx = np.stack([(P[:, 0] - GX[0]) / H, (P[:, 1] - GY[0]) / H, (P[:, 2] - zgrid[0]) / H])
    return map_coordinates(F, idx, order=1, mode="constant", cval=-99.0)


def ball(P, r):
    """Distance outside the two hip joint rooms of radius r, less the clearance."""
    q = P.copy()
    q[:, 1] = -np.abs(q[:, 1])
    return np.linalg.norm(q - f.HJC, axis=1) - r - f.CLEAR


# ---- slots: where a cylinder of a given size fits, and which way its axis points
SIZES = {   # name: (diameter, length, source)
    "AKE90-8 can, bare": (107.5, 43.5, "bodyplan/placement.yaml hip2-motor"),
    "AKE90-8 with its plate": (113.5, 49.5, "memo 148: a 6 mm plate 3 mm wider all round"),
    "AKE90-8 with plate and a 25 mm drum": (113.5, 74.5, "plate, and a 30 x 25 drum taken at the can's diameter (an upper bound on the stack's room)"),
    "RI85 housed": (91.0, 56.0, "dg-002 (proposed record 0003): RI85-PH in its housing"),
    "RO60 lite housed": (80.0, 30.0, "[estimate] the 70.5 x 15 kit of catalog/actuators/cubemars-ro60-kv115-lite.md with a housing, bearing and encoder"),
    "two RO60 lite stacked, housed": (80.0, 48.0, "[estimate] two kits on one shaft, as proposed record 0016 stacks them"),
}
AXES = {"across the body": (0, 1, 0), "fore and aft": (1, 0, 0), "upright": (0, 0, 1)}


FLOOR = float(f.HJC[2])        # the hip plane: Harmonia's lower end of the pelvis (bodyplan/placement.yaml), below it the thighs move
CLEAR_ = 5.0                   # mm between two parts (Harmonia's clearance rule, as fitlib.CLEAR)
PERINEUM = 30.0                # mm either side of the midline: the strip under the pelvis the thighs do not sweep [design]


def floor(P, mode):
    """How far points are above the pelvis's floor. mode "plane": the hip plane everywhere; "perineum": open within PERINEUM of the
    midline; "none": no floor."""
    if mode == "none":
        return np.full(len(P), np.inf)
    d = P[:, 2] - FLOOR
    if mode == "perineum":
        d = np.where(np.abs(P[:, 1]) <= PERINEUM, np.inf, d)
    return d


def slot_scan(F, r_ball=53.3, step=6.0, zgrid=GZ, thigh=False, floor_mode="plane") -> dict:
    out = {}
    xs = np.arange(-120, 111, step)
    ys = np.arange(-150, 1, step) if not thigh else np.arange(-160, -20, step)
    zs = np.arange(-150, 141, step) if not thigh else np.arange(-400, 1, step)
    C = np.array([[x, y, z] for x in xs for y in ys for z in zs])
    for name, (d, L, src) in SIZES.items():
        for aname, ax in AXES.items():
            part = f.Part("s", "pelvis", {"type": "cylinder", "diameter": d, "length": L}, (0, 0, 0), axis=ax)
            S = part.surface()
            pre = sample(F, C, zgrid) >= 0                                  # the centre itself must be free
            if not thigh:
                pre &= ball(C, r_ball) >= 0
            Cs = C[pre]
            best = np.full(len(Cs), np.inf)
            for i in range(0, len(S), 64):
                pts = (Cs[:, None, :] + S[None, i:i + 64, :]).reshape(-1, 3)
                v = sample(F, pts, zgrid)
                if not thigh:
                    v = np.minimum(np.minimum(v, ball(pts, r_ball)), floor(pts, floor_mode))
                best = np.minimum(best, v.reshape(len(Cs), -1).min(axis=1))
            ok = best >= 0
            k = int(np.argmax(best)) if len(best) else -1
            rec = {"centres_that_fit": int(ok.sum()), "litres_of_centres": round(float(ok.sum()) * step ** 3 / 1e6, 3),
                   "best_margin_mm": round(float(best[k]), 1) if k >= 0 else None,
                   "best_at": [round(float(v), 0) for v in Cs[k]] if k >= 0 else None, "size_mm": [d, L], "source": src}
            if ok.any():
                rec["box_mm"] = [[round(float(Cs[ok][:, j].min())), round(float(Cs[ok][:, j].max()))] for j in range(3)]
            rec["two_at_once"] = _two(Cs[ok], np.array(ax, float), d, L)
            rec["_centres"] = Cs[ok]
            out[f"{name} | axis {aname}"] = rec
    return out


def _two(Cs, ax, d, L):
    """Whether two of this cylinder fit at once on the same axis direction: some pair of the centres that fit is clear of each other by
    the clearance (apart along the axis by the length, or across it by the diameter). The count is of centres that have such a partner."""
    if len(Cs) < 2:
        return {"possible": False, "centres_with_a_partner": 0}
    Cs = Cs[:: max(1, len(Cs) // 1500)]
    D = Cs[:, None, :] - Cs[None, :, :]
    al = np.abs(D @ ax)
    ra = np.linalg.norm(D - (D @ ax)[..., None] * ax, axis=2)
    ok = (al >= L + CLEAR_) | (ra >= d + CLEAR_)
    return {"possible": bool(ok.any()), "centres_with_a_partner": int(ok.any(axis=1).sum()), "of_centres_tried": int(len(Cs))}


def picture(slots, w, out, title, pick):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(len(pick), 2, figsize=(11, 4.6 * len(pick)), dpi=100, squeeze=False)
    g = np.arange(-170, 171, 3.0)
    z = np.arange(-330, 150, 3.0)
    Yg, Zg, Xg = np.meshgrid(g, z, np.arange(-150, 131, 8.0), indexing="ij")
    front = (w.skin(np.column_stack([Xg.ravel(), Yg.ravel(), Zg.ravel()])) > 0).reshape(Xg.shape).any(axis=2)
    Xs, Zs, Ys = np.meshgrid(g, z, np.arange(-170, 1, 8.0), indexing="ij")
    side = (w.skin(np.column_stack([Xs.ravel(), Ys.ravel(), Zs.ravel()])) > 0).reshape(Xs.shape).any(axis=2)
    cols = {"across the body": "#1f77b4", "fore and aft": "#d62728", "upright": "#2ca02c"}
    for row, name in enumerate(pick):
        for k, (sil, hx, vname) in enumerate(((front, -g, "from the front"), (side, g, "from the right side"))):
            ax = axs[row][k]
            ax.contourf(hx, z, sil.T.astype(float), levels=[0.5, 1.5], colors=["#f3e9e2"])
            ax.contour(hx, z, sil.T.astype(float), levels=[0.5], colors=["#8a6f5e"], linewidths=1.0)
            for aname, c in cols.items():
                rec = slots.get(f"{name} | axis {aname}")
                if rec is None or not len(rec["_centres"]):
                    continue
                Cc = rec["_centres"]
                hh = -Cc[:, 1] if k == 0 else Cc[:, 0]
                ax.scatter(hh, Cc[:, 2], s=7, color=c, alpha=0.35, label=f"axis {aname}: {rec['centres_that_fit']} places", linewidths=0)
                if k == 0:
                    ax.scatter(-hh, Cc[:, 2], s=7, color=c, alpha=0.35, linewidths=0)
            for s in ((1, -1) if k == 0 else (1,)):
                hj = f.HJC * [1, s, 1]
                ax.plot([-hj[1] if k == 0 else hj[0]], [hj[2]], "k+", ms=9)
            ax.set_aspect("equal")
            ax.set_xlim(-175, 175)
            ax.set_ylim(-330, 150)
            ax.set_title(f"{name}: where its centre can be, {vname}", fontsize=9)
            if k == 0:
                ax.legend(fontsize=7, loc="lower center")
    fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)


def main() -> int:
    w = f.World()
    F = cached(w)
    doc = {"schema": "dg-015-slots/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/roomfield.py",
           "grid_mm": H, "scan_step_mm": 6.0, "rules_mm": {"shell": f.SHELL, "clearance": f.CLEAR}, "pelvis_and_belly": {}, "thigh": {}}
    keep = {}
    for r, fm in ((53.3, "perineum"), (45.0, "perineum"), (35.0, "perineum"), (25.0, "perineum"), (0.0, "perineum"), (53.3, "plane"), (45.0, "plane"), (35.0, "plane"), (0.0, "plane"), (53.3, "none")):
        s = slot_scan(F["M"], r_ball=r, floor_mode=fm)
        keep[(r, fm)] = s
        doc["pelvis_and_belly"][f"joint room radius {r}, floor {fm}"] = {k: {a: b for a, b in v.items() if not a.startswith("_")} for k, v in s.items()}
    st = slot_scan(F["T"], zgrid=TZ, thigh=True)
    doc["thigh"] = {k: {a: b for a, b in v.items() if not a.startswith("_")} for k, v in st.items()}
    (PKG / "data/slots.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for (r, fm), s in keep.items():
        print(f"--- pelvis and belly, joint room radius {r}, floor {fm}")
        for k, v in s.items():
            print(f"  {k:62s} places {v['centres_that_fit']:5d}  best {v['best_margin_mm']} at {v['best_at']}  box {v.get('box_mm')}")
    print("--- thigh")
    for k, v in st.items():
        print(f"  {k:62s} places {v['centres_that_fit']:5d}  best {v['best_margin_mm']} at {v['best_at']}  box {v.get('box_mm')}")
    pick = ["AKE90-8 with its plate", "RI85 housed", "RO60 lite housed"]
    picture(keep[(53.3, "perineum")], w, PKG / "figures/slots-pelvis-53.png", "Places a motor fits in the pelvis and belly, by the way its axis points (53.3 mm kept free round each hip joint)", pick)
    picture(keep[(0.0, "perineum")], w, PKG / "figures/slots-pelvis-0.png", "The same with nothing kept free round the hip joints: what the joint rooms cost", pick)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
