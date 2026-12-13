"""analysis/yaw_elbow_room.py (yaw concept brief, Amendment 1, B-E1): the off-axis room a yaw concept leaves the elbow drive below its box.

G-B5: a synthetic tube with an off-axis box keep-out and a coaxial plug reproduces its analytic off-axis cylinder (diameter, offset, length)
within one voxel at two start stations, and its free volume; the harness is placed where it costs the cylinder nothing when there is room.
The committed file's values equal their addresses, and two builds equal it (needs data/envelope/cache/, gitignored)."""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))


def _load(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


yr = _load("yaw_room")
ye = _load("yaw_elbow_room")

from envelope import field  # noqa: E402
from thread import inputs as ti  # noqa: E402

OUT = ROOT / ye.OUT
CACHE = ROOT / "data" / "envelope" / "cache"
HAS_CACHE = (CACHE / "upper_arm_R.npz").exists() and (CACHE / "forearm_R.npz").exists()
VOXEL = 2.0

R0, T, Z_TOP, LENGTH, ZONE, R_B = 40.0, 5.0, 30.0, 250.0, 25.0, 20.0
PLUG_R = 10.0                         # a coaxial plug (keep-out) over the whole slab
BOX_X, BOX_S = -30.0, (180.0, 200.0)  # an off-axis box keep-out: x >= -30 mm over stations 180 to 200 (only a thin cap of the section is left)


def tube():
    h = VOXEL
    o = np.array([-50.0, -50.0, Z_TOP - LENGTH - 20.0])
    n = (50, 50, int(round((LENGTH + 40.0) / h)))
    c = [o[i] + h * (np.arange(n[i]) + 0.5) for i in range(3)]
    X, Y, Z = np.meshgrid(*c, indexing="ij")
    rho = np.hypot(X, Y)
    seg = field.Segment(o=o, h=h, sd=R0 - rho, region=(Z <= Z_TOP) & (Z >= Z_TOP - LENGTH), length=LENGTH, z_top=Z_TOP, zweight=np.ones(n[2]))
    keep = (rho <= PLUG_R) | ((X >= BOX_X) & (Z <= Z_TOP - BOX_S[0]) & (Z >= Z_TOP - BOX_S[1]))
    return yr.Room(seg, t=T, R_B=R_B, zone_h=ZONE, m3=keep, harness_d=6.0)


def test_gb5_the_off_axis_cylinder_equals_the_analytic_one_at_two_start_stations():
    room = tube()
    end = LENGTH - ZONE
    res = ye.off_axis(room, end, [100.0, 160.0], [20.0], step=1.0)
    r = 10.0
    lo, hi = PLUG_R + r, R0 - T - r                  # the centres a 20 mm cylinder may take: an annulus of radii 20 to 25 mm
    a = res[100.0]["cylinders"][0]
    assert a["D_mm"] == 20.0
    assert a["length_mm"] == pytest.approx(BOX_S[0] - 100.0, abs=VOXEL)            # from s0 down to the box
    assert a["s_mm"][0] == pytest.approx(100.0, abs=VOXEL)
    b = res[160.0]["cylinders"][0]
    assert b["length_mm"] == pytest.approx(end - BOX_S[1], abs=VOXEL)              # below the box: 25 mm beats the 20 mm above it
    assert b["s_mm"][0] == pytest.approx(BOX_S[1], abs=VOXEL)
    for c in (a, b):
        off = math.hypot(*c["centre_mm"])
        assert lo - VOXEL <= off <= hi + VOXEL, off
        assert c["harness"]["fits"] is True


def test_gb5_a_cylinder_too_wide_for_the_annulus_has_no_length():
    room = tube()
    res = ye.off_axis(room, LENGTH - ZONE, [100.0], [30.0], step=1.0)    # 30 mm needs an annulus wider than 35 - 10 = 25 mm
    assert res[100.0]["cylinders"][0]["length_mm"] == 0.0


def test_gb5_the_free_volume_equals_the_analytic_one():
    room = tube()
    end = LENGTH - ZONE
    res = ye.off_axis(room, end, [100.0], [20.0], step=1.0)
    rr, d = R0 - T, -BOX_X
    cap = rr * rr * math.acos(d / rr) - d * math.sqrt(rr * rr - d * d)          # the circular segment beyond x = -30
    annulus = math.pi * (rr * rr - PLUG_R * PLUG_R)
    v = annulus * (end - 100.0 - (BOX_S[1] - BOX_S[0])) + cap * (BOX_S[1] - BOX_S[0])
    assert res[100.0]["free_volume_l"] == pytest.approx(v / 1e6, rel=0.05)


def test_the_committed_files_addresses():
    c = json.loads(OUT.read_text(encoding="utf-8"))
    assert c["generated_by"] == "analysis/yaw_elbow_room.py" and c["inputs"] == f"sha256:{ye.inputs_hash(ROOT)}"
    jst = ti.resolve(ROOT, f"{yr.ARM_LEDGER}#/stations/joint_station_mm")
    rows = c["rows"]
    assert [r["s0_below_sjc_mm"] for r in rows] == [100.0, 110.0, 120.0, 130.0, 140.0, 150.0, 160.0]
    for r in rows:
        assert r["s0_station_mm"] == pytest.approx(r["s0_below_sjc_mm"] + jst)
        assert [cy["D_mm"] for cy in r["cylinders"]] == [float(d) for d in range(16, 46, 2)]
    assert c["end_below_sjc_mm"] == pytest.approx(ti.resolve(ROOT, "data/shoulder/yaw_room.json#/ends/elbow_zone_upper_face_s_mm") - jst, abs=5e-4)   # printed to 0.001 mm


@pytest.mark.slow
@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): the rebuild needs the upper-arm and forearm caches")
def test_the_committed_file_is_attested_or_a_fresh_build():
    testkit.rebuild_or_attest(OUT, lambda: ye.render(ye.build(ROOT)))  # test economy brief 1, T12


@testkit.all_only()
@pytest.mark.slow
@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): the rebuild needs the upper-arm and forearm caches")
def test_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise():
    a = ye.render(ye.build(ROOT))
    assert a == ye.render(ye.build(ROOT))
    diffs = testkit.differences_from_committed(OUT, a)  # the committed file may come from the other OS: float noise (memo 116)
    assert not diffs, diffs[:5]
