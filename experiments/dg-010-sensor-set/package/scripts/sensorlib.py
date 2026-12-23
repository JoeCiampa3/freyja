"""Shared helpers of the dg-010-sensor-set package: paths, the catalogue, the sets, the model, the output writer.

Every script of the package imports this and nothing else of the package. No script reads outside the repository.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import yaml

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
DATA = PKG / "data"
RESULTS = DATA / "results"
CONTROLLER = PKG / "inputs" / "controller"
MODEL = REPO / "sim" / "models" / "freyja.xml"
SIDES = ("right", "left")
G = 9.81


def catalogue() -> dict:
    """Every entry of data/sensors/*.yaml by id."""
    out = {}
    for f in sorted((DATA / "sensors").glob("*.yaml")):
        for e in yaml.safe_load(f.read_text(encoding="utf-8"))["entries"]:
            out[e["id"]] = e
    return out


def fig(entry: dict, name: str):
    """A figure's value, or None."""
    f = (entry.get("figures") or {}).get(name)
    return None if f is None else f.get("value")


def sets() -> dict:
    return yaml.safe_load((DATA / "sets.yaml").read_text(encoding="utf-8"))


def controller_yaml(name: str) -> dict:
    return yaml.safe_load((CONTROLLER / name).read_text(encoding="utf-8"))


def load_model():
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(MODEL))
    return mujoco, m, mujoco.MjData(m)


def hinges(mujoco, m) -> dict:
    """name -> (qpos address, dof address) of every hinge."""
    out = {}
    for j in range(m.njnt):
        if m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE:
            out[mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, j)] = (int(m.jnt_qposadr[j]), int(m.jnt_dofadr[j]))
    return out


def joint_group(name: str, groups: dict) -> str:
    stem = name
    for s in SIDES:
        if name.endswith("_" + s):
            stem = name[: -len(s) - 1]
    for g, members in groups.items():
        if stem in members:
            return g
    raise KeyError(name)


def rnd(x, n=6):
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, float):
        if math.isnan(x) or math.isinf(x):
            return None
        return round(x, n)
    if hasattr(x, "tolist"):
        return rnd(x.tolist(), n)
    return x


def write(name: str, payload: dict, script: str) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    out = {"generated_by": f"experiments/dg-010-sensor-set/package/scripts/{script}", **rnd(payload)}
    p = RESULTS / name
    p.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return p


def read(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))
