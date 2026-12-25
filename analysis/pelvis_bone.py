"""analysis/pelvis_bone.py (body plans brief 3, memo 148): the fitted pelvis (hip bones, sacrum, coccyx; memo 112c) as a cloud of surface points in the
pelvis's oracle frame, for the placement tool: a mount has to come near a bone, and the tool may not read the skeleton's meshes.

The points are the triangles' surface sampled about every 1 mm and thinned to one per STEP_MM cube (the one nearest the cube's mean), carried by the live
trunk map as analysis/cage_wall.py carries the ribcage. Points more than BELOW_MM under the hip line are left out: the segment ends there.

Reads the gitignored mesh analysis/torso_skeleton_fit.py writes. Writes data/skeleton/pelvis_bone.json (generated, banner keys, no timestamps).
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

from skeleton import geometry as g  # noqa: E402

MESH = "cad/workbench/mesh/skeleton/freyja-skeleton-pelvis.obj"
OUT_JSON = "data/skeleton/pelvis_bone.json"
STEP_MM = 4.0
HIP_Z_MM = -97.754       # the pelvis's lower end, its hip line (data/envelope/pelvis.yaml)
BELOW_MM = 15.0


def surface(V, F, step=1.0) -> np.ndarray:
    """Points on the triangles, no further than `step` apart along each edge direction."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    n = np.maximum(1, np.ceil(np.maximum(np.linalg.norm(B - A, axis=1), np.linalg.norm(C - A, axis=1)) / step).astype(int))
    out = [V]
    for k in np.unique(n):
        m = n == k
        for i in range(k + 1):
            for j in range(k + 1 - i):
                out.append(A[m] + (B - A)[m] * i / k + (C - A)[m] * j / k)
    return np.vstack(out)


def thin(P, step) -> np.ndarray:
    """One point per cube of `step`: the one nearest the cube's mean, in the cubes' order."""
    key = np.floor(P / step).astype(int)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    n = np.bincount(inv)
    mean = np.stack([np.bincount(inv, P[:, i]) / n for i in range(3)], axis=1)
    d = np.linalg.norm(P - mean[inv], axis=1)
    order = np.lexsort((np.arange(len(P)), d, inv))
    return P[order[np.r_[True, np.diff(inv[order]) > 0]]]


def run(root: Path) -> dict:
    from envelope import bodies as bd, liveorigin, masses, trial
    from envelope.column import workbench_to_mesh
    sha = hashlib.sha256((root / MESH).read_bytes()).hexdigest()[:12]
    want = json.loads((root / "data/skeleton/torso_fit.json").read_text(encoding="utf-8"))["meshes"]["pelvis"]["sha256_12"]
    if sha != want:
        raise SystemExit(f"{MESH} is {sha}, and data/skeleton/torso_fit.json names {want}")
    V, F = g.read_obj(root / MESH)
    inp = trial.load_inputs(root, root / "data/makehuman/freyja-body-v3.obj")
    reg = trial.make_registration(inp, trial.find_features(inp), "chords")
    tm = bd.trunk_map(inp, reg, masses.load_dumas_table1(root))
    o = np.asarray(liveorigin.live_origins(inp, reg, tm)["pelvis"], float)
    P = tm.apply(workbench_to_mesh(surface(V, F))) - o
    P = thin(P[P[:, 2] >= HIP_Z_MM - BELOW_MM], STEP_MM)
    P = P[np.lexsort((P[:, 1], P[:, 0], P[:, 2]))]
    return {"schema": "pelvis-bone/1", "generated_by": "analysis/pelvis_bone.py", "inputs": f"sha256:{sha}", "frame": "pelvis oracle frame, mm: x anterior, y left, z up, origin at the LJC plane",
            "licence": "data/skeleton/ATTRIBUTION.md", "step_mm": STEP_MM, "points_mm": [[round(float(x), 1) + 0.0 for x in p] for p in P]}


def dumps(res: dict) -> str:
    head = json.dumps({k: v for k, v in res.items() if k != "points_mm"}, indent=1, sort_keys=True)[:-2]
    pts = [json.dumps(p) for p in res["points_mm"]]
    lines = [", ".join(pts[i:i + 10]) for i in range(0, len(pts), 10)]
    return head + ',\n "points_mm": [\n' + ",\n".join("  " + x for x in lines) + "\n ]\n}\n"


def main(argv=None) -> int:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args(argv)
    res = run(ROOT)
    (ROOT / OUT_JSON).write_text(dumps(res), encoding="utf-8", newline="\n")
    print(f"wrote {OUT_JSON}: {len(res['points_mm'])} points")
    return 0


if __name__ == "__main__":
    sys.exit(main())
