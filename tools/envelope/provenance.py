"""The `inputs` banner key of the envelope's report files (CONVENTIONS section 4): the data files a report was computed from, each with the
first 12 hex of its sha256, and the hash of that list. A built body's cache is named by the inputs hash its ledger carries and not by its
bytes, which differ between platforms (CONVENTIONS section 2, `data/envelope/`)."""
from __future__ import annotations

import hashlib
from pathlib import Path


def _sha12(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def _label(root, f) -> str:
    p = (root / f).resolve()
    return p.relative_to(root).as_posix() if p.is_relative_to(root) else p.name  # no absolute path in a tracked file


def digest(input_files: dict) -> str:
    return "sha256:" + hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(input_files.items())).encode("utf-8")).hexdigest()[:12]


def keys(root, files, bodies=None) -> dict:
    """{"inputs", "input_files"} for a report that read `files` (repo-relative, or a path given on the command line) and the built bodies
    `bodies` ({name: field.Segment})."""
    root = Path(root).resolve()
    used = {_label(root, f): _sha12(root / f) for f in files}
    for n, seg in (bodies or {}).items():
        used[f"data/envelope/cache/{n}.npz"] = f"built from inputs {seg.meta['inputs_sha256_12']}"
    return {"inputs": digest(used), "input_files": dict(sorted(used.items()))}


# What trial.load_inputs and bodies.trunk_map read, beside the mesh.
REGISTRATION = ("data/ansur2/ratios.json", "data/envelope/dumas2015_table1_female.json", "data/makehuman/ruler_measures.json", "params/snapshot.csv")
MESH = "data/makehuman/freyja-body-v3.obj"
