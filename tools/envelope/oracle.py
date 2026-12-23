"""The clearance oracle: do rigid shapes, posed in a segment frame, fit inside the segment's skin, and where do they bind.

Shapes are sampled surfaces (capsule, cylinder, box; local frame centred, axis along z). Margin is the minimum signed distance to the skin
over the sampled surface, positive when inside; it is not a distance to a cut plane. The slab ends are reported apart as `slab_overrun_mm`.
"""
from __future__ import annotations

import csv
import json
from collections import OrderedDict
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml
from scipy.spatial.transform import Rotation

from . import field

SAMPLE_MM = 1.0        # surface sampling of the shapes: a margin is conservative to about this much on curved surfaces
POSE_COLUMNS = ("tx", "ty", "tz", "rx", "ry", "rz")   # translation mm; rotation deg, extrinsic x-y-z about the segment axes (omitted: 0)


def _ring(r, z, n=None):
    n = n or max(8, int(np.ceil(2 * np.pi * r / SAMPLE_MM)))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return np.column_stack([r * np.cos(a), r * np.sin(a), np.full(n, z)])


def _disc(r, z):
    pts = [[0.0, 0.0, z]]
    for rr in np.arange(SAMPLE_MM, r + 1e-9, SAMPLE_MM):
        pts.extend(_ring(rr, z))
    pts.extend(_ring(r, z))
    return np.array(pts)


SHAPE_CACHE_SIZE = 4096  # shapes kept by sample_shape (memo 114): a capsule of radius 30 mm and length 60 mm is about 0.2 MB of samples


def sample_shape(shape: dict) -> np.ndarray:
    """Surface points (n, 3) of one shape in its own frame, with its optional `offset` [x, y, z] and `rpy_deg` applied.

    The builds ask for the same shapes thousands of times (memo 114: 10,933 calls and 170 shapes in one shoulder room build), so the samples of
    the last SHAPE_CACHE_SIZE shapes are kept, keyed by the shape's JSON (a float's repr round-trips exactly, so two keys are equal only for
    equal numbers), and every call gets its own copy. A shape whose values JSON cannot spell (an ndarray) is sampled afresh."""
    try:
        key = json.dumps(shape, sort_keys=True, allow_nan=True)
    except (TypeError, ValueError):
        return _sample_shape(shape)
    return _sample_cached(key, shape).copy()


class _ShapeCache:
    """A least-recently-used map from a shape's key to its samples; cache_info() as functools'."""

    def __init__(self, size):
        self.size, self.data, self.hits, self.misses = size, OrderedDict(), 0, 0

    def __call__(self, key, shape):
        got = self.data.get(key)
        if got is not None:
            self.hits += 1
            self.data.move_to_end(key)
            return got
        self.misses += 1
        got = _sample_shape(shape)
        got.flags.writeable = False
        self.data[key] = got
        if len(self.data) > self.size:
            self.data.popitem(last=False)
        return got

    def cache_info(self):
        return SimpleNamespace(hits=self.hits, misses=self.misses, maxsize=self.size, currsize=len(self.data))


_sample_cached = _ShapeCache(SHAPE_CACHE_SIZE)


def _sample_shape(shape: dict) -> np.ndarray:
    """sample_shape without the cache."""
    kind = shape.get("type")
    if kind in ("cylinder", "capsule"):
        r = float(shape["radius"]) if "radius" in shape else float(shape["diameter"]) / 2
        half = float(shape["length"]) / 2
        zs = np.linspace(-half, half, max(2, int(np.ceil(2 * half / SAMPLE_MM)) + 1))
        parts = [np.vstack([_ring(r, z) for z in zs])]
        if kind == "cylinder":
            parts += [_disc(r, -half), _disc(r, half)]
        else:
            for sign in (-1, 1):
                for ang in np.linspace(0, np.pi / 2, max(2, int(np.ceil(np.pi / 2 * r / SAMPLE_MM)) + 1))[1:]:
                    rr, dz = r * np.cos(ang), r * np.sin(ang)
                    parts.append(_ring(rr, sign * (half + dz)) if rr > 1e-9 else np.array([[0.0, 0.0, sign * (half + dz)]]))
        pts = np.vstack(parts)
    elif kind == "box":
        hx, hy, hz = (float(x) for x in shape["half"])
        gx, gy, gz = (np.linspace(-h, h, max(2, int(np.ceil(2 * h / SAMPLE_MM)) + 1)) for h in (hx, hy, hz))
        faces = []
        for sgn in (-1, 1):
            X, Y = np.meshgrid(gx, gy, indexing="ij"); faces.append(np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, sgn * hz)]))
            X, Z = np.meshgrid(gx, gz, indexing="ij"); faces.append(np.column_stack([X.ravel(), np.full(X.size, sgn * hy), Z.ravel()]))
            Y, Z = np.meshgrid(gy, gz, indexing="ij"); faces.append(np.column_stack([np.full(Y.size, sgn * hx), Y.ravel(), Z.ravel()]))
        pts = np.vstack(faces)
    else:
        raise ValueError(f"unknown shape type {kind!r} (capsule, cylinder, box)")
    if "rpy_deg" in shape:
        pts = pts @ Rotation.from_euler("xyz", shape["rpy_deg"], degrees=True).as_matrix().T
    if "offset" in shape:
        pts = pts + np.asarray(shape["offset"], float)
    return pts


def read_shapes(path) -> list:
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    shapes = doc["shapes"] if isinstance(doc, dict) else doc
    for i, s in enumerate(shapes):
        s.setdefault("name", f"shape{i}")
    return shapes


def read_poses(path) -> np.ndarray:
    """(n, 6) array of tx, ty, tz, rx, ry, rz from a CSV with a header; tx, ty, tz are required, the rotations default to 0."""
    with open(path, newline="", encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(line for line in fh if not line.startswith("#"))]
    if not rows or not all(c in rows[0] for c in POSE_COLUMNS[:3]):
        raise ValueError(f"{path}: poses need the columns tx, ty, tz (and optionally rx, ry, rz); got {list(rows[0]) if rows else 'no rows'}")
    return np.array([[float(r.get(c, 0) or 0) for c in POSE_COLUMNS] for r in rows])


def pose_points(pts, pose) -> np.ndarray:
    R = Rotation.from_euler("xyz", pose[3:], degrees=True).as_matrix()
    return pts @ R.T + pose[:3]


def to_segment_frame(poses, frame_offset_mm=None) -> np.ndarray:
    """(n, 6) poses given in a model body frame -> the segment's own frame: the translation moves by `frame_offset_mm` (model-to-segment, see `frames`), the rotations stay (the frames are parallel)."""
    poses = np.atleast_2d(np.asarray(poses, float))
    if poses.shape[1] == 3:
        poses = np.hstack([poses, np.zeros((len(poses), 3))])
    if frame_offset_mm is None:
        return poses
    return poses + np.r_[np.asarray(frame_offset_mm, float), 0.0, 0.0, 0.0]


def clearance(seg: field.Segment, shapes, poses, required_mm: float = 0.0, frame_offset_mm=None) -> dict:
    """Margin of the shapes at every pose. Returns margin_mm (the minimum over poses and shapes), pose_index, shape, station_mm and
    point_mm where it binds, margins_mm per pose, slab_overrun_mm (the largest protrusion beyond the slab planes over all
    poses) and feasible (margin >= required_mm and no slab overrun). The poses are in the frame they are given in; `frame_offset_mm` (volume-extractor brief 7) is the translation from
    that frame, the model body frame, to the segment's own, applied here; `point_mm` is reported back in the given frame, `frame_offset_mm` is in the result."""
    off = np.zeros(3) if frame_offset_mm is None else np.asarray(frame_offset_mm, float)
    poses = to_segment_frame(poses, off)
    samples = [(s.get("name", f"shape{i}"), sample_shape(s)) for i, s in enumerate(shapes)]
    best = None
    margins, overruns = [], []
    z_top, z_bot = seg.z_top, seg.z_top - seg.length
    for pi, pose in enumerate(poses):
        pm = np.inf
        over = 0.0
        for name, pts in samples:
            P = pose_points(pts, pose)
            sd = seg.signed_distance(P)
            j = int(np.argmin(sd))
            over = max(over, float(P[:, 2].max() - z_top), float(z_bot - P[:, 2].min()))
            pm = min(pm, float(sd[j]))
            if best is None or sd[j] < best["margin_mm"]:
                best = {"margin_mm": float(sd[j]), "pose_index": pi, "shape": name, "station_mm": float(z_top - P[j, 2]), "point_mm": [float(x) for x in P[j] - off]}
        margins.append(pm)
        overruns.append(max(over, 0.0))
    best["frame_offset_mm"] = [float(x) for x in off]
    best["margins_mm"] = margins
    best["slab_overrun_mm"] = max(overruns)
    best["slab_overruns_mm"] = overruns
    best["required_mm"] = required_mm
    best["feasible"] = bool(best["margin_mm"] >= required_mm and best["slab_overrun_mm"] <= 1e-9)
    return best


def clearance_union(parts, shapes, poses, required_mm: float = 0.0, frame_offset_mm=None) -> dict:
    """Containment of shapes in the union of adjacent bodies, neutral pose (volume-extractor brief 5, item 3). `parts` is a list of (segment, offset): `offset` is the position of the
    segment's frame origin in the frame the poses are given in (the first part's, so its offset is zero). A sampled point is held when it lies inside the slab of some part; its margin
    is that part's signed distance to the skin (every part measures the same skin, so a point inside two slabs gets the larger of the two, which agree). A point in no slab is a slab
    overrun, by its distance to the nearest slab, and its margin is taken from the nearest part. Interference across the range of motion is not this function's business, it stays in
    the simulation. Returns the keys of `clearance`, `slab_overrun_mm` being the largest distance of a point from every slab. `frame_offset_mm` is the first part's model-to-segment
    translation (see `clearance`)."""
    frame = np.zeros(3) if frame_offset_mm is None else np.asarray(frame_offset_mm, float)
    poses = to_segment_frame(poses, frame)
    samples = [(s.get("name", f"shape{i}"), sample_shape(s)) for i, s in enumerate(shapes)]
    best = None
    margins, overruns = [], []
    for pi, pose in enumerate(poses):
        pm, over = np.inf, 0.0
        for name, pts in samples:
            P = pose_points(pts, pose)
            S, D = [], []
            for seg, off in parts:
                local = P - np.asarray(off, float)
                z_top, z_bot = seg.z_top, seg.z_top - seg.length
                D.append(np.maximum(np.maximum(local[:, 2] - z_top, z_bot - local[:, 2]), 0.0))      # distance of each point from this part's slab
                S.append(seg.signed_distance(local))
            S, D = np.array(S), np.array(D)
            held = D <= 0.0
            sd = np.where(held.any(axis=0), np.where(held, S, -np.inf).max(axis=0), S[D.argmin(axis=0), np.arange(len(P))])     # a point in no slab takes the nearest part's value
            gap = D.min(axis=0)
            j = int(np.argmin(sd))
            over = max(over, float(gap.max()))
            pm = min(pm, float(sd[j]))
            if best is None or sd[j] < best["margin_mm"]:
                best = {"margin_mm": float(sd[j]), "pose_index": pi, "shape": name, "station_mm": float(parts[0][0].z_top - P[j, 2]), "point_mm": [float(x) for x in P[j] - frame]}
        margins.append(pm)
        overruns.append(over)
    best["frame_offset_mm"] = [float(x) for x in frame]
    best["margins_mm"] = margins
    best["slab_overrun_mm"] = max(overruns)
    best["slab_overruns_mm"] = overruns
    best["required_mm"] = required_mm
    best["feasible"] = bool(best["margin_mm"] >= required_mm and best["slab_overrun_mm"] <= 1e-9)
    return best
