"""Fast checks of package/scripts/twist_design.py against its committed output twist_design.json (offline, under 60 s).

Updated in round 3's settling pass: the axis 'uncertainty' (the spread of two geometric methods) is replaced by the literature band (the
vertebral body) and a design grid; the recommendation moved to twist_fit.py (twist_choice.json); drive, anti-twist and buildable parts are
per level.
"""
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
LEVELS = ("T7/8", "T8/9", "T9/10")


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
    for n in LEVELS:
        lv = out["levels"][n]
        for k in ("joint_plane_point_mm", "axis_point_mm", "axis_dir", "axis_band", "axis_grid", "range_each_way_deg", "loads", "options",
                  "primary_option"):
            assert k in lv
        assert "axis_uncertainty_mm" not in lv
        assert 2 <= len(lv["options"]) <= 6
        assert abs(math.hypot(*lv["axis_dir"]) - 1) < 1e-3
        assert lv["axis_grid"][0]["id"] == "arc"


def test_axis_band_and_grid(out):
    for n in LEVELS:
        b = out["levels"][n]["axis_band"]
        assert b["posterior_ap_mm"] < b["anterior_ap_mm"]
        assert abs(b["half_depth_mm"] - (b["anterior_ap_mm"] - b["posterior_ap_mm"]) / 2) < 1e-3
        assert b["arc_centre_in_band"] is True
        g = b["grid_ap_mm"]
        assert all(abs((g[i + 1] - g[i]) - 2.0) < 1e-6 for i in range(len(g) - 1))
        assert g[-1] <= b["grid_end_ap_mm"] + 1e-6
        assert abs(b["grid_end_ap_mm"] - (b["posterior_ap_mm"] + 5 / 6 * (b["anterior_ap_mm"] - b["posterior_ap_mm"]))) < 1e-3


@pytest.mark.skipif(not MESHES.exists(), reason="inputs/meshes absent")
def test_axis_recomputes(out, td):
    geo = td.Geo()
    ax, unc_mm, unc_deg = td.axis_block(geo)
    assert abs(unc_mm - out["axis_method_spread_mm"]) < 0.01
    for n in LEVELS:
        for a, b in zip(ax[n]["axis_point"], out["levels"][n]["axis_point_mm"]):
            assert abs(a - b) < 0.01
        assert [g["id"] for g in ax[n]["grid"]] == [g["id"] for g in out["levels"][n]["axis_grid"]]


@pytest.mark.skipif(not MESHES.exists(), reason="inputs/meshes absent")
def test_cross_check_tj_statics(td):
    geo = td.Geo()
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
        u, f = lv["loads_unfactored"], lv["loads"]
        assert abs(f["bend_resultant_nm"] - 1.5 * abs(u["bend_resultant_nm"])) < 0.01
    assert out["recommended"]["level"] is None          # chosen in twist_fit.py


def test_anti_twist_numbers(out):
    for n in LEVELS:
        at = out["per_level"][n]["anti_twist_below"]
        assert at["first_moving_level"] == out["constants"]["moving_below"][n]
        for k, r in at["levels"].items():
            a = r["a_facets"]
            T = r["design_torque_nm"] * 1000
            assert abs(a["force_per_facet_n"] - T / (2 * a["lever_mm"])) < 0.1
            assert abs(a["play_each_way_deg"] - math.degrees(0.1 / a["lever_mm"])) < 1e-3
            assert a["uhmw_passes"] == (a["square_side_needed_mm"]["uhmw"] <= out["constants"]["facet_face_max_mm"])
            assert r["design_torque_nm"] >= r["twist_factored_nm"] - 1e-9
            b = r["b_dome_key"]
            assert abs(b["pin_force_n"] - T / 12.0) < 0.1
            assert b["passes"] == (b["pin_fits_dome_wall"] and b["pom_slot_passes"])
        t = at["totals"]
        assert abs(t["a_play_each_way_deg"] - sum(r["a_facets"]["play_each_way_deg"] for r in at["levels"].values())) < 1e-3


def test_t9_10_cost_and_sheaf(out):
    t = out["t9_10_consequence"]
    rom = json.loads((G / "package" / "data" / "rom.json").read_text(encoding="utf-8"))
    assert t["fe_total_lost_deg"] == rom["in_vivo"]["fe_total_deg"]["T9/10"]["value"]
    assert t["worst_hold_deg_moved_to_other_levels"] == max(v["t9_10_share_deg"] for v in t["holds"].values())
    for n in LEVELS:
        sh = out["per_level"][n]["drive"]["sheaf"]
        assert abs(sh["twist_deg_per_mm_each_way"] - out["range"]["stop_deg"] / sh["shaft_length_above_clamp_mm"]) < 1e-3
        assert sh["passes_12mm"] == (sh["bore_mm"] >= 15.0)


def test_likeness_counts_every_joint(out):
    rom = json.loads((G / "package" / "data" / "rom.json").read_text(encoding="utf-8"))
    iv = {k: v["value"] for k, v in rom["in_vivo"]["ar_each_way_deg"].items()}
    for n in LEVELS:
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
