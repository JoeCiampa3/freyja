"""Memo 166b: signed depth of the sculpt's skin with the arm lowered, on a 5 mm grid round the front of the armpit, in the fits' frame from the joint. Scratch cache for slim.py."""
import os

import numpy as np
from scipy.spatial import cKDTree

import posed as p
from joint import IN
from render_out import OUT

FILE = OUT / (f"fold-in{IN:g}.npz" if IN else "fold.npz")          # counted from the joint, wherever it is
if __name__ == "__main__":
    B = p.bodymod.load({}, shoulders=False); F = p.geom.triangles(B.F); full = (((B.V - p.C) * 1000) @ p.LEAN.T)[F]
    ax = [np.arange(-45, 116, 5.0), np.arange(-45, 101, 5.0), np.arange(-100, 66, 5.0)]; X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    t = full[np.linalg.norm(full.mean(1), axis=1) < 190]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; t = t[~p.inside(t.mean(1) + n, full)]; k = 10
    d = cKDTree(np.vstack([t[:, 0] + i / k * (t[:, 1] - t[:, 0]) + j / k * (t[:, 2] - t[:, 0]) for i in range(k + 1) for j in range(k + 1 - i)])).query(X)[0]
    out = np.where(p.inside(X, full), -d, d).reshape([len(a) for a in ax]); np.savez(FILE, out=out, x=ax[0], y=ax[1], z=ax[2]); print(out.shape, out.min(), out.max(), flush=True); os._exit(0)
