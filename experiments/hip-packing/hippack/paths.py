"""Where things are. The envelope cache is gitignored, so a worktree reads it from the main checkout (found through `git rev-parse --git-common-dir`) unless
HIPPACK_CACHE_DIR names another; no absolute path is ever written into a tracked file."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]          # experiments/hip-packing
REPO = EXP.parents[1]                              # this worktree's root
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

MODEL = REPO / "sim" / "models" / "freyja.xml"
RESERVED = REPO / "data" / "envelope" / "reserved" / "pelvis.yaml"
CATALOG = EXP / "catalog.yaml"


def main_checkout() -> Path:
    out = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=REPO, capture_output=True, text=True, check=True).stdout.strip()
    p = Path(out)
    if not p.is_absolute():
        p = (REPO / p).resolve()
    return p.parent


def cache_dir() -> Path:
    env = os.environ.get("HIPPACK_CACHE_DIR")
    cands = [Path(env)] if env else [REPO / "data" / "envelope" / "cache", main_checkout() / "data" / "envelope" / "cache"]
    for d in cands:
        if (d / "pelvis.npz").exists() and (d / "thigh_R.npz").exists():
            return d
    raise FileNotFoundError("no built envelope cache with pelvis.npz and thigh_R.npz (run `fy envelope build` in the main checkout, or set HIPPACK_CACHE_DIR)")
