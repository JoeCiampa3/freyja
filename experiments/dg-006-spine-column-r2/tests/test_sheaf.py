"""Tests for dg-006's wiring sheaf (package/scripts/sheaf.py).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_sheaf.py -q -p no:cacheprovider
"""
from __future__ import annotations

import filecmp
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import sheaf  # noqa: E402
import twist as tw  # noqa: E402


def test_centre_route_length_is_unchanged_by_rotations_about_points_on_it():
    geo = tw.Geo()
    tg = tw.load(tw.DATA / "targets.json")
    rg = tw.ranges(tg)
    L0 = tw.path_length(geo, tw.pose(geo, {}), "centre")
    for ang in (tw.full_pose(rg, tw.MOVING, fwd=1.0), tw.full_pose(rg, tw.MOVING, fwd=-1.0, side=1.0, twist=1.0)):
        assert abs(tw.path_length(geo, tw.pose(geo, ang), "centre") - L0) < 1e-9


def test_canal_route_change_is_offset_times_angle_for_one_level():
    geo = tw.Geo()
    name = "L3/4"
    k = tw.MOVING.index(name)
    th = math.radians(0.5)
    pts = tw.route_points(geo, "canal")
    # guide points either side of the level: mid-vertebra above (index k) and below (index k + 1)
    above = next(p for p, i in pts if i == k and i > 0) if k > 0 else pts[0][0]
    below = next(p for p, i in pts if i == k + 1)
    c = geo.c[name]
    u = (below - above) / np.linalg.norm(below - above)
    d = (c - above) - u * ((c - above) @ u)                    # from the chord to the pivot
    offset = float(d @ geo.AP[name])                           # + when the chord passes behind the pivot
    dl = tw.path_length(geo, tw.pose(geo, {name: (th, 0.0, 0.0)}), "canal") - tw.path_length(geo, tw.pose(geo, {}), "canal")
    assert offset > 0
    assert math.isclose(dl, offset * th, rel_tol=0.02)


def test_flare_geometry():
    length, depth = sheaf.flare(96.0, math.radians(5.0))
    assert math.isclose(length, 96.0 * math.sin(math.radians(5.0))) and math.isclose(depth, 96.0 * (1 - math.cos(math.radians(5.0))))


def test_passages_name_the_tightest():
    p = sheaf.passages(tw.Geo())
    assert p["families"]["B"]["centre_route_mm"] == 12.0
    assert p["families"]["K"]["centre_route_mm"] == 0.0
    assert p["canal_route_mm"] == min(v for v in {**p["canal_projected_by_vertebra_mm"], "s": p["sacral_canal_mm"]}.values())


def test_reproducible_bytes(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    for d in (a, b):
        subprocess.run([sys.executable, str(SCRIPTS / "sheaf.py"), "--out", str(d)], check=True, capture_output=True)
    for name in ("sheaf.json", "sheaf_tables.md"):
        assert filecmp.cmp(a / name, b / name, shallow=False)
