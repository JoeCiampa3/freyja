"""The flexion pocket: which part of the upper thigh's inner envelope (skin depth >= t) the hip sweep carries into a reserved spine module's clearance. Any thigh-borne part
placed there violates the reserved-space term, whatever the family. Writes <out>/pocket.json (deterministic).

    python experiments/hip-packing/scripts/pocket.py [--step 4]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXP), str(EXP.parents[1])]

import numpy as np  # noqa: E402

from hippack import scoring  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", type=float, default=4.0)
    a = ap.parse_args(argv)
    ctx = scoring.Context.load(spine=True)          # this measures the reservation itself (off in the search since Joe's ruling, memo 2)
    th, h = ctx.env.thigh, ctx.kin.hjc
    s = a.step
    xs, ys, zs = np.arange(-110, 110, s) + s / 2, np.arange(-90, 90, s) + s / 2, np.arange(-200, 0, s) + s / 2
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    sd, gap = ctx.env.skin(P, "thigh")
    keep = (sd >= scoring.T_SHELL_MM) & (gap <= 0) & th.in_region(P)
    P = P[keep]
    R3 = ctx.kin.chain(ctx.kin.model_axes).R[3]
    worst = np.full(len(P), np.inf)
    wpose = np.zeros(len(P), int)
    fs = [(sp, sp.sdf_local()) for sp in ctx.spine]
    for i0 in range(0, len(R3), 16):
        Rs = R3[i0:i0 + 16]
        W = h + P @ np.swapaxes(Rs, 1, 2)                     # (k, n, 3) pelvis frame
        m = np.full(W.shape[:2], np.inf)
        for sp, f in fs:
            m = np.minimum(m, f(((W.reshape(-1, 3) - sp.t) @ sp.R)).reshape(W.shape[:2]) - sp.clearance_mm)
        k = m.argmin(axis=0)
        v = m[k, np.arange(len(P))]
        better = v < worst
        worst[better], wpose[better] = v[better], i0 + k[better]
    hit = worst < 0
    vox = s ** 3 / 1e6
    out = {"step_mm": s, "shell_mm": scoring.T_SHELL_MM, "sweep_poses": int(len(R3)), "bands": []}
    for lo, hi in ((0, 50), (50, 100), (100, 150), (150, 200)):
        sel = (-P[:, 2] >= lo) & (-P[:, 2] < hi)
        n, k = int(sel.sum()), int((sel & hit).sum())
        ang = ctx.kin.angles_deg[wpose[sel & hit]] if k else np.zeros((0, 3))
        out["bands"].append({"depth_mm": [lo, hi], "inner_volume_l": round(n * vox, 4), "swept_into_spine_l": round(k * vox, 4),
                             "fraction": round(k / n, 4) if n else None,
                             "flexion_at_worst_deg_median": float(np.median(ang[:, 0])) if k else None})
    # where the clear part of the top 100 mm is: lateral or medial of the HJC
    top = (-P[:, 2] < 100)
    clear = top & ~hit
    out["top100_clear_y_mm"] = {"lateral_of_minus40": round(int((clear & (P[:, 1] < -40)).sum()) * vox, 4), "medial_of_plus40": round(int((clear & (P[:, 1] > 40)).sum()) * vox, 4),
                                "between": round(int((clear & (np.abs(P[:, 1]) <= 40)).sum()) * vox, 4)}
    (EXP / "results").mkdir(exist_ok=True)
    (EXP / "results" / "pocket.json").write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
