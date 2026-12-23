"""shaftmap.py (dg-015): if a bend shaft could sit somewhere else, would its drive fit? One drive at a time, alone with the two hip joint
rooms, the shaft point moved over a grid in the midline plane. The lever is the shaft's place, which memo 137 chose (draft record 0057,
proposed) and no accepted record fixes; the cable positions at the column are not moved. Whether the tendons can be led to a moved shaft
is NOT checked here: this map only says where a drive would have room. The tangent screws are searched with the motor on a belt beside
the screw and with the motor in line, on arcs of 40 and 50 mm (forward-back) and 35 and 45 mm (side), the screw box outside its arc or
beside it, at 20 degree steps; scripts/refine.py searches finely round the best places found here.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/shaftmap.py
Writes package/data/shaftmap.json and package/figures/shaftmap.png.
"""
from __future__ import annotations

import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402
import cases as c  # noqa: E402

XS, ZS = list(range(-70, 41, 10)), list(range(-100, -19, 10))
R_BALL, FLOOR = 53.3, "perineum"
_F = None


def _field():
    global _F
    if _F is None:
        _F = rf.cached()["M"]
    return _F


def one(args):
    kind, x, z = args
    F = _field()
    best = -np.inf
    if kind == "fe cable stage 4:1":
        for th, y0 in itertools.product(range(0, 360, 20), (-6, 6)):
            best = max(best, c.room(c.fe_set((x, 0, z), 4.0, th, y0)[0], F, R_BALL, FLOOR)[0])
    elif kind.startswith("fe tangent screw"):
        ms = ("inline",) if "in line" in kind else ("out", "left", "right")
        arc = "shared" if "compact" in kind else "separate"
        best = c.best_band("fe", (x, 0, z), F, R_BALL, FLOOR, (40.0, 50.0), ms, step=20, y0s=(-15, -9, -3) if arc == "separate" else (-6, 0, 6), arc=arc)[0]
    elif kind == "side cable stage 3:1":
        for psi, end in itertools.product(range(0, 360, 20), (1, -1)):
            best = max(best, c.room(c.side_set((x, 0, z), psi, end)[0], F, R_BALL, FLOOR)[0])
    elif kind.startswith("side tangent screw"):
        ms = ("inline",) if "in line" in kind else ("out", "fore", "aft")
        best = c.best_band("side", (x, 0, z), F, R_BALL, FLOOR, (35.0, 45.0), ms, step=20)[0]
    return kind, x, z, round(float(best), 1)


def main() -> int:
    kinds = ["fe cable stage 4:1", "fe tangent screw, motor on a belt", "fe tangent screw, motor in line",
             "fe tangent screw, compact shaft set, motor on a belt", "fe tangent screw, compact shaft set, motor in line",
             "side cable stage 3:1", "side tangent screw, motor on a belt", "side tangent screw, motor in line"]
    jobs = [(k, x, z) for k in kinds for x in XS for z in ZS]
    with Pool(3) as pool:
        res = pool.map(one, jobs, chunksize=4)
    doc = {"schema": "dg-015-shaftmap/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/shaftmap.py",
           "joint_room_mm": R_BALL, "floor": FLOOR, "x_mm": XS, "z_mm": ZS, "slack_mm": {}, "best": {},
           "today": {"fe": list(c.POSES["high (memo 137, bearings 60 apart)"][0]), "side": list(c.POSES["high (memo 137, bearings 60 apart)"][1])}}
    for k in kinds:
        g = np.full((len(XS), len(ZS)), np.nan)
        for kk, x, z, v in res:
            if kk == k:
                g[XS.index(x), ZS.index(z)] = v
        doc["slack_mm"][k] = g.tolist()
        i, j = np.unravel_index(np.nanargmax(g), g.shape)
        doc["best"][k] = {"slack_mm": float(g[i, j]), "shaft_at": [XS[i], 0, ZS[j]], "places_that_fit": int((g >= 0).sum())}
        print(f"{k:24s} best {g[i, j]:+6.1f} at shaft ({XS[i]}, 0, {ZS[j]}); places that fit {int((g >= 0).sum())} of {g.size}")
    (f.PKG / "data/shaftmap.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(2, 4, figsize=(20, 9.5), dpi=100)
    axs = axs.ravel()
    for ax, k in zip(axs, kinds):
        g = np.array(doc["slack_mm"][k])
        im = ax.imshow(g.T, origin="lower", extent=[XS[0] - 5, XS[-1] + 5, ZS[0] - 5, ZS[-1] + 5], cmap="RdBu", vmin=-30, vmax=30, aspect="equal")
        for i, x in enumerate(XS):
            for j, z in enumerate(ZS):
                ax.text(x, z, f"{g[i, j]:+.0f}", ha="center", va="center", fontsize=6)
        t = doc["today"]["fe" if k.startswith("fe") else "side"]
        ax.plot([t[0]], [t[2]], "k*", ms=11)
        ax.set_title(f"{k}\nslack in mm by where the shaft sits (star: today)", fontsize=8)
        ax.set_xlabel("mm forward of the hip line")
        ax.set_ylabel("mm above the top of the pelvis")
    fig.colorbar(im, ax=axs, shrink=0.8, label="mm (blue fits)")
    fig.savefig(f.PKG / "figures/shaftmap.png", bbox_inches="tight")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
