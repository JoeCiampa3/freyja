"""The model's body masses and centres of mass in its zero pose, for level 0's centre-of-mass shift (body plans brief 1). The only
module of tools/bodyplan that touches mujoco, and only inside `read_model`, through the checks' own loader (checks/checklib.Context:
qpos0, forward kinematics done)."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

MODEL = "sim/models/freyja.xml"
SNAPSHOT = "params/snapshot.csv"


def read_model(root):
    """{"bodies": {name: {"mass_kg", "pos_mm": [x, y, z]}}, "hash": sha256 12 of the model file} or None when the model, the snapshot
    or mujoco is missing. Positions are each body's centre of mass (xipos) in the world frame at qpos0, mm (x forward, y left, z up)."""
    root = Path(root)
    xml, snap = root / MODEL, root / SNAPSHOT
    if not xml.is_file() or not snap.is_file():
        return None
    checks = str(Path(__file__).resolve().parents[2] / "checks")
    if checks not in sys.path:
        sys.path.insert(0, checks)
    try:
        import checklib
        ctx = checklib.Context.from_files(xml_path=xml, snapshot_path=snap)
    except ImportError:
        return None
    m, d = ctx.model, ctx.data
    bodies = {}
    for i in range(1, m.nbody):
        bodies[m.body(i).name] = {"mass_kg": float(m.body_mass[i]), "pos_mm": [float(v) * 1000 for v in d.xipos[i]]}
    return {"bodies": bodies, "hash": model_hash(root)}


def model_hash(root):
    """sha256 (12 hex) of the model file with LF line endings, or None when it is missing. No mujoco."""
    xml = Path(root) / MODEL
    if not xml.is_file():
        return None
    return hashlib.sha256(xml.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
