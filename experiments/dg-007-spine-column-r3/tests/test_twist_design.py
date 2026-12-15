"""Fast checks of package/scripts/twist_design.py against its committed output twist_design.json (offline, under 60 s)."""
import itertools
import json
import math
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
OUT = G / "package" / "data" / "twist_design.json"
MESHES = G / "inputs" / "meshes" / "freyja-ribcage-spine.obj"


@pytest.fixture(scope="module")
def out():
    return json.loads(OUT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def td():
    import twist_design
    return twist_design


def test_contract_shape(out):
    assert out["schema"] == "dg-007-twist-design/1"
    assert out["status"] == "final"
    for n in ("T7/8", "T8/9", "T9/10"):
        lv = out["levels"][n]
        for k in ("joint_plane_point_mm", "axis_point_mm", "axis_dir", "axis_uncertainty_mm", "axis_uncertainty_deg", "range_each_way_deg", "loads", "options"):
            assert k in lv
        assert 2 <= len(lv["options"]) <= 6
        assert abs(math.hypot(*lv["axis_dir"]) - 1) < 1e-3


@pytest.mark.skipif(not MESHES.exists(), reason="inputs/meshes absent")
def test_axis_recomputes(out, td):
    geo = td.Geo()
    ax, unc_mm, unc_deg = td.axis_block(geo)
    assert abs(unc_mm - out["axis_uncertainty_mm"]) < 0.01
    assert abs(unc_deg - out["axis_uncertainty_deg"]) < 0.01
    for n in ("T7/8", "T8/9", "T9/10"):
        for a, b in zip(ax[n]["axis_point"], out["levels"][n]["axis_point_mm"]):
            assert abs(a - b) < 0.01
        # the arc centre lies inside the vertebral body: within 10 mm of the disc centre
        assert math.hypot(*ax[n]["fit"]["circle_centre_ap_ml_mm"]) < 10.0


def test_cross_check_tj_statics(td):
    geo = td.Geo()
    if not MESHES.exists():
        pytest.skip("inputs/meshes absent")
    ax, _, _ = td.axis_block(geo)
    lm = td.LoadModel(geo, ax)
    worst = 0.0
    for meta, art, q, qd, qdd in itertools.islice(lm.cases(), 0, 216, 7):
        st = lm.state(art, q, qd, qdd)
        F, M, R = lm.wrench(st, lm.levels["tj"]["P"], -1e9, whole_thorax=True)
        ml = R.T @ M
        mine = {"tj_fe": ml[1], "tj_lat": ml[0], "tj_ax": ml[2]}
        worst = max(worst, max(abs(mine[k] - meta["file_tj"][k]) for k in mine))
    assert worst <= 0.05


def test_recorded_gates(out):
    cc = out["cross_check_tj"]
    assert cc["static_pass"] is (cc["static_max_abs_diff_nm"] <= 0.05)
    s0_req = out["constants"]["s0_required"]
    for n, lv in out["levels"].items():
        for o in lv["options"]:
            if o["passes"]:
                assert o["s0_static"] >= s0_req
        # factored loads are 1.5 x the unfactored magnitudes
        u, f = lv["loads_unfactored"], lv["loads"]
        assert abs(f["bend_resultant_nm"] - 1.5 * abs(u["bend_resultant_nm"])) < 0.01
    rec = out["recommended"]
    assert rec["level"] in out["levels"]
    ids = {o["id"]: o for o in out["levels"][rec["level"]]["options"]}
    assert ids[rec["option"]]["passes"] is True


def test_likeness_counts_every_joint(out):
    rom = json.loads((G / "package" / "data" / "rom.json").read_text(encoding="utf-8"))
    iv = {k: v["value"] for k, v in rom["in_vivo"]["ar_each_way_deg"].items()}
    for n in ("T7/8", "T8/9", "T9/10"):
        lk = out["loads_detail"][n]["likeness_locked"]
        assert lk["n_joints"] == 17
        err = [lk["per_level_deg"][k] - iv[k] for k in iv]
        assert abs(math.sqrt(sum(e * e for e in err) / 17) - lk["rms_error_deg"]) < 1e-3
        assert abs(sum(abs(e) for e in err) - lk["sum_abs_error_deg"]) < 1e-3


def test_jog_is_tip_radius_times_sine(out):
    for n, lv in out["levels"].items():
        lg = out["logistics"][n]
        r = lg["tip_radius_upper_mm"]
        for a in (10, 20, 30):
            assert abs(lg["jog_mm"][str(a)] - r * math.sin(math.radians(a))) < 0.01
