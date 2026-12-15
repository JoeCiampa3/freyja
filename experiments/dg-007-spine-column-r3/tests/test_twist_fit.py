"""dg-007 twist fit: rerun the core on one level of the design of record and check package/data/twist_fit.json's headline numbers and gates.

Run: .venv/bin/python -m pytest experiments/dg-007-spine-column-r3/tests/test_twist_fit.py -q -p no:cacheprovider
Skips when the regenerated meshes (inputs/meshes, gitignored) or twist_fit.json are absent.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
MESH = G / "inputs" / "meshes"
FIT = G / "package" / "data" / "twist_fit.json"

pytestmark = pytest.mark.skipif(not (MESH / "freyja-ribcage-spine.obj").exists() or not FIT.exists(),
                                reason="regenerated meshes or twist_fit.json absent")


def test_meshlib_cube_voxel_volume_and_cylinder_distance():
    import meshlib as ml
    V = np.array([[x, y, z] for x in (0, 10) for y in (0, 10) for z in (0, 10)], float)
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4],
                  [1, 5, 7], [1, 7, 3]])
    occ = ml.voxelize(V, F, np.array([-1.0, -1.0, -1.0]), (24, 24, 24), 0.5)
    assert abs(occ.sum() * 0.125 - 1000.0) < 1e-6
    d = ml.cyl_sdist(np.array([5.0, 5.0, 20.0]), np.array([12.0, 18.0, 15.0]), 0.0, 10.0, 10.0, 15.0)
    assert np.allclose(d, [-2.0, 3.0, 10.0])


def test_rerun_matches_json():
    import twist_fit as tf
    rec = json.loads(FIT.read_text(encoding="utf-8"))
    design = G / rec["design_file"]
    lev = "T8/9" if "T8/9" in rec["levels"] else next(iter(rec["levels"]))
    res = tf.run(design, levels=[lev], sensitivity=False, figures=False, write=False, quiet=True)
    got, want = res["levels"][lev], rec["levels"][lev]
    for oid, o in want["options"].items():
        g = got["options"][oid]
        for k in ("max_departure_mm", "min_rib_clearance_mm", "visible_max_mm", "min_to_skin_mm"):
            assert abs(g["headline"][k] - o["headline"][k]) < 1e-3, (oid, k)
        for k, v in o["gates"].items():
            if isinstance(v, dict):
                assert g["gates"][k]["pass"] == v["pass"], (oid, k)
        # gates are computed from the numbers beside them
        assert o["gates"]["rib_clearance_1mm"]["pass"] == (o["headline"]["min_rib_clearance_mm"] >= 1.0)
        assert o["gates"]["skin_offset_5mm"]["pass"] == (o["skin"]["min_to_skin_mm"] >= 5.0 and o["skin"]["axis_point_inside_skin"])
        assert o["gates"]["not_visible_behind_spinous_transverse_envelope"]["pass"] == (o["visibility"]["visible_max_mm"] <= 0.5)
    for k in ("cut_from_upper_after_facets_mm3", "facet_interference_upper_mm3"):
        assert abs(got["sweep"][k] - want["sweep"][k]) < 1e-3
    assert got["sweep"]["first_contact_after_facet_removal_deg"] == want["sweep"]["first_contact_after_facet_removal_deg"]
    rng = want["axis"]["range_each_way_deg"]
    assert abs(got["jog"][f"jog_mm_at_{rng:g}deg"] - want["jog"][f"jog_mm_at_{rng:g}deg"]) < 1e-3
    assert sorted(got["ribs_crossing"]) == sorted(want["ribs_crossing"])
