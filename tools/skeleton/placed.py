"""The bones `analysis/skeleton_refit.py` placed in the body, at full resolution, for the analyses downstream (memo 172b).

The file is gitignored and rebuilt by that script; it carries the inputs hash of the run that wrote it, and `load` refuses one that data/skeleton/skeleton_refit.json does not name."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

RESULT = "data/skeleton/skeleton_refit.json"
FILE = "cad/workbench/mesh/skeleton/freyja-refit-parts.npz"


def save(root, inputs: str, parts: dict) -> None:
    """parts: {part id: (vertices, faces)}, workbench frame, mm."""
    d = {"inputs": np.array(inputs)}
    for k, (v, f) in parts.items():
        d[f"{k}/v"], d[f"{k}/f"] = np.asarray(v, float), np.asarray(f)
    np.savez_compressed(Path(root) / FILE, **d)


def load(root) -> dict:
    """{part id: (vertices, faces)}; SystemExit when the file is missing or from another run than the committed result."""
    p, want = Path(root) / FILE, json.loads((Path(root) / RESULT).read_text(encoding="utf-8"))["inputs"]
    if not p.exists():
        raise SystemExit(f"{FILE} is missing: run analysis/skeleton_refit.py --source DIR")
    with np.load(p) as z:
        if str(z["inputs"]) != want:
            raise SystemExit(f"{FILE} is from {z['inputs']}, {RESULT} from {want}: rerun analysis/skeleton_refit.py")
        return {k[:-2]: (z[k], z[k[:-2] + "/f"]) for k in z.files if k.endswith("/v")}
