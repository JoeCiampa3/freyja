"""Helpers of the arm-independence tests (brief 11 Part B), split over three files so that their leg builds run in parallel (memo 114):
tests/test_envelope_arm_independence.py (the arms displaced), tests/test_envelope_arm_independence_scaled.py (scaled) and
tests/test_envelope_arm_independence_mutation.py (the mutation). Each leg build is about a minute on Joe's PC; one file ran all five in turn."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import decompose, features, frames, oracle, trial  # noqa: E402,F401  (features: the mutation patches its BodyRaster)
from testkit import attest  # noqa: E402

EX = REPO / "data" / "envelope" / "examples"


def leg_outputs(inp) -> dict:
    feats = trial.find_features(inp)
    reg = trial.make_registration(inp, feats, "chords")
    out = {}
    for name in trial.SEGMENTS:
        res = trial.build_segment(inp, feats, reg, name, trial.VOXEL_MM)
        out[f"{name}_volume"] = res.seg.volume()
        if name == "thigh":
            res.seg.meta = {"segment": "thigh_R", "origin_xyz": [float(x) for x in res.origin_xyz]}
            off = frames.segment_offset_mm("thigh_R", res.seg.meta)
            shapes = oracle.read_shapes(EX / "rod_shapes.yaml")
            for pose in ("feasible", "infeasible"):
                out[f"rod_{pose}"] = oracle.clearance(res.seg, shapes, oracle.read_poses(EX / f"rod_{pose}_poses.csv"), 0.0, frame_offset_mm=off)["margin_mm"]
    out["ankle_centroid"] = feats["raster"].right_section(reg.mesh_nodes["ajc"], 0.0)[1]
    return out


def load():
    """The body and its arm vertices."""
    inp = trial.load_inputs(REPO, REPO / "data/makehuman/freyja-body-v3.obj")
    return inp, decompose.arm_vertices(inp.V, inp.F, trial.find_features(inp)["crotch_apex_mm"])


def _same(a, b) -> bool:
    a, b = np.asarray(a, float), np.asarray(b, float)
    return a.shape == b.shape and bool(np.all(np.abs(a - b) <= np.maximum(attest.NOISE_ABS, attest.NOISE_REL * np.maximum(np.abs(a), np.abs(b)))))


def moved(inp, V):
    return SimpleNamespace(**{**vars(inp), "V": V})


def displaced(V, arm):
    W = V.copy()
    W[arm] += [0.7, 1.3, 0.0]
    W[arm & (V[:, 1] < 0)] += [0.0, -6.6, 0.0]         # the right arm outward past a whole voxel, the left one inward: both bounding faces move
    return W


def scaled(V, arm):
    W = V.copy()
    pivot = np.array([0.0, 0.0, V[arm, 2].max()])
    W[arm] = pivot + (V[arm] - pivot) * [1.0, 1.013, 1.0]
    return W
