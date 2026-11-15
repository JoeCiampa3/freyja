"""Gate G-P4: pictures of the best candidate of each family: sagittal (x-z), coronal (y-z) and transverse (x-y) silhouettes of its parts inside the pelvis and thigh
outlines, at neutral and at the binding pose (the pose of the binding pair when the binding term is swept, else neutral).

    python experiments/hip-packing/scripts/gp4.py [--families A B C]

Reads results/gp2_<family>.json (rank 1). Writes results/gp4/<family>_best.png. Frame: the pelvis model frame (origin at the lumbosacral joint, x anterior, y left, z up);
the thigh outline moves with the pose. Outlines are the skin (signed distance >= 0) projected; parts are their surface samples at 3 mm, coloured by role.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXP), str(EXP.parents[1])]

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from hippack import families, scoring  # noqa: E402

ROLE_COLOURS = {"actuator": "#c0392b", "housing": "#2471a3", "shaft": "#7d3c98", "drum": "#d68910", "capstan": "#b9770e", "idler": "#af601a", "cable": "#17202a",
                "member": "#229954", "test": "#555555", "spine": "#888888"}
VIEWS = (("sagittal (x-z)", 0, 2), ("coronal (y-z)", 1, 2), ("transverse (x-y)", 0, 1))
BOX = {0: (-160.0, 260.0), 1: (-260.0, 120.0), 2: (-420.0, 40.0)}
BIN = 2.0


def body_points(ctx):
    env = ctx.env
    out = {}
    for name, seg, fo in (("pelvis", env.pelvis, env.fo_pelvis), ("thigh", env.thigh, env.fo_thigh)):
        idx = np.argwhere((seg.sd >= 0) & seg.region)
        P = seg.o + seg.h * (idx + 0.5) - fo                    # model frame of that body
        out[name] = P[::2]
    return out


def outline(ax, P, i, j, colour):
    xe = np.arange(BOX[i][0], BOX[i][1] + BIN, BIN)
    ye = np.arange(BOX[j][0], BOX[j][1] + BIN, BIN)
    H, _, _ = np.histogram2d(P[:, i], P[:, j], bins=[xe, ye])
    from scipy import ndimage
    m = ndimage.binary_fill_holes(ndimage.binary_closing(H > 0, iterations=3))      # rotated voxel centres alias on the 2 mm bins; close the gaps before contouring
    ax.contour((xe[:-1] + xe[1:]) / 2, (ye[:-1] + ye[1:]) / 2, m.T.astype(float), levels=[0.5], colors=colour, linewidths=0.8)


def draw(fam, d, ctx, out):
    kin = ctx.kin
    c = families.build(fam, d["x"], kin)
    chain = kin.chain(c.axes)
    b = d["binding"].get(d["binding_term"]) if d["binding_term"] else None
    s_bind = b.get("sweep_index") if b and b.get("sweep_index") is not None and d["binding_term"] in ("self", "reserved") else None
    neutral = int(np.flatnonzero(np.all(kin.angles_deg == 0, axis=1))[0])
    poses = [("neutral", neutral)] + ([(f"binding pose {np.round(kin.angles_deg[s_bind], 1).tolist()} deg (fe, aa, ier)", s_bind)] if s_bind is not None else [])
    bodies = body_points(ctx)
    fig, axes = plt.subplots(len(poses), 3, figsize=(16, 5.6 * len(poses)), squeeze=False)
    for r, (label, s) in enumerate(poses):
        th = kin.hjc + bodies["thigh"] @ chain.R[3][s].T
        for col, (vname, i, j) in enumerate(VIEWS):
            ax = axes[r][col]
            outline(ax, bodies["pelvis"], i, j, "#7f8c8d")
            outline(ax, th, i, j, "#a04000")
            for p in c.parts:
                X = scoring.samples(p, 3.0)
                X = kin.hjc + (X - kin.hjc) @ chain.R[p.level][s].T
                ax.scatter(X[:, i], X[:, j], s=0.3, c=ROLE_COLOURS.get(p.role, "k"), alpha=0.35, linewidths=0)
            ax.plot(kin.hjc[i], kin.hjc[j], "k+", ms=10)
            ax.set_xlim(*BOX[i]), ax.set_ylim(*BOX[j]), ax.set_aspect("equal")
            ax.set_xlabel("xyz"[i] + " mm"), ax.set_ylabel("xyz"[j] + " mm")
            ax.set_title(f"{vname}, {label}", fontsize=9)
    handles = [plt.Line2D([], [], marker="o", ls="", color=v, label=k) for k, v in ROLE_COLOURS.items() if any(p.role == k for p in c.parts)]
    handles += [plt.Line2D([], [], color="#7f8c8d", label="pelvis skin"), plt.Line2D([], [], color="#a04000", label="thigh skin")]
    fig.legend(handles=handles, loc="lower center", ncol=len(handles), fontsize=8)
    fig.suptitle(f"Family {fam}, rank 1: score {d['score']:.2f} mm, binding {d['binding_term'] or 'none (feasible)'}; pelvis model frame, + = HJC", fontsize=11)
    fig.tight_layout(rect=(0, 0.04, 1, 0.97))
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["A", "B", "C"])
    a = ap.parse_args(argv)
    ctx = scoring.Context.load()
    for fam in a.families:
        d = json.loads((EXP / "results" / f"gp2_{fam}.json").read_text(encoding="utf-8"))["ranked"][0]
        out = EXP / "results" / "gp4" / f"{fam}_best.png"
        draw(fam, d, ctx, out)
        print("wrote", out.relative_to(EXP))
    return 0


if __name__ == "__main__":
    sys.exit(main())
