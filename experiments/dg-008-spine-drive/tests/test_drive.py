"""drivelib, loads, interface, routes, score: the statics close, the closed forms have the right limits, and the result files are current."""
import json
import math
import sys
from pathlib import Path

import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PKG / "scripts"))
import drivelib as dl  # noqa: E402
import routes  # noqa: E402


def data(name):
    return json.loads((PKG / "data" / f"{name}.json").read_text(encoding="utf-8"))


K = dl.C()
RHO = dl.val(K["rho"])
PRE = dl.val(K["preload_n"])


def test_tensions_give_back_the_differential():
    for F in (500.0, 1500.0, 3675.0, 5569.0):
        tb, tf = dl.tensions(F, "fe_flexing", PRE, RHO)
        assert tb - RHO * tf == pytest.approx(F)
        assert tf >= 0
        tf2, tb2 = dl.tensions(F, "fe_extending", PRE, RHO)
        assert RHO * tf2 - tb2 == pytest.approx(F)
        tl, to = dl.tensions(F, "side", PRE, RHO)
        assert tl - to == pytest.approx(F)
        assert to >= 0


def test_differential_meets_every_level_and_friction_only_adds():
    col = dl.column()[0]
    prof = [10.0 + 15.0 * i for i in range(len(col))]
    hold = dl.differential(prof, col, "fe_flexing", PRE, K, 0.15, moving=False)
    move = dl.differential(prof, col, "fe_flexing", PRE, K, 0.15)
    worse = dl.differential(prof, col, "fe_flexing", PRE, K, 0.22)
    assert hold["F_n"] == pytest.approx(max(m * 1000.0 / c["l_back"] for m, c in zip(prof, col)))
    assert hold["F_n"] < move["F_n"] < worse["F_n"]
    for m, c in zip(prof, col):     # the solved pull moves each level against its moment and its friction
        assert move["F_n"] * c["l_back"] >= m * 1000.0 + 0.15 * move["N_pivot_n"] * dl.friction_arm(c, K) - 1e-6


def test_loop_forms_at_their_limits():
    assert dl.loop_torque(1000.0, 600.0, 0.0, 10.0) == pytest.approx(10000.0)
    assert dl.loop_torque(1000.0, 600.0, 0.3, 10.0) > 10000.0
    assert dl.loop_lost_motion(1000.0, 600.0, 0.0, 500.0, 1e5) == 0.0
    small = dl.loop_lost_motion(1000.0, 600.0, 1e-3, 500.0, 1e5)
    assert small == pytest.approx(1200.0 * 500.0 * 1e-3 / 2 / 1e5, rel=1e-3)   # tsum L s / (2 EA) as s -> 0
    assert math.isinf(routes.lmax(0.03, 0.0, 1e5, 1200.0, 1.0))
    L = routes.lmax(0.03, 0.2, 1e5, 1200.0, 0.5)
    assert dl.loop_lost_motion(1000.0, 600.0, 0.2, L, 1e5) * 0.5 == pytest.approx(0.03)


def test_loads_file_is_what_the_claims_say():
    s = data("loads")["summary"]
    z = s["fe_flexing"]["sizing"]
    assert z["x1"]["hold"]["F_n"] == pytest.approx(3148, abs=1)
    assert z["x1"]["move_nominal"]["F_n"] == pytest.approx(3675, abs=1)
    assert z["x1_5"]["move_bound"]["F_n"] == pytest.approx(5569, abs=1)
    assert s["side"]["sizing"]["x1"]["move_nominal"]["F_n"] == pytest.approx(3263, abs=1)
    assert s["side"]["sizing"]["x1_5"]["move_bound"]["F_n"] == pytest.approx(5361, abs=1)
    assert data("loads")["n_twisted_left_out"] == 152


def test_interface_follows_from_loads():
    lo, it = data("loads"), data("interface")
    fe = it["modules"]["A1"]["fe"]
    F = lo["summary"]["fe_flexing"]["sizing"]["x1"]["move_nominal"]["F_n"]
    assert fe["torque_nm"]["x1_move_nominal"] == pytest.approx(F * 45.4 / 1000.0, rel=1e-6)
    r = data("routes")["axes"]
    assert r["forward-back"]["torque_rated_nm"] == pytest.approx(lo["summary"]["fe_flexing"]["sizing"]["x1_5"]["move_bound"]["F_n"] * 0.0454, rel=1e-6)
    assert r["forward-back"]["bar_tendon_travel_mm"] == pytest.approx(math.radians(0.05) * 33.55, rel=1e-6)
    assert r["side"]["bar_tendon_travel_mm"] == pytest.approx(math.radians(0.05) * 21.35, rel=1e-6)


def test_score_verdicts():
    sc = data("score")
    assert sc["modules"]["A3"]["killed"] is True
    t = sc["ticket_tests"]
    for axis in ("forward-back", "side"):
        assert t[axis]["reaches_pelvis_and_abdomen_open"] is True
        assert t[axis]["reaches_chest"] is False
        assert t[axis]["open_scorer_fails"]
    assert t["twist"]["reaches_chest"] is True
    need = max(v["routed_mm"] for k, v in data("routes")["motor_zones"].items() if not k.startswith("chest"))
    assert sc["axes"]["forward-back"]["max_distance_open_bound_mm"] > need
    assert sc["axes"]["side"]["max_distance_open_bound_mm"] > need
    assert sc["axes"]["forward-back"]["max_distance_bowden_90_bound_mm"] < need


def test_link_pull_on_the_bearings_and_the_fall_order():
    a = data("interface")["modules"]["A1"]
    b = a["fe"]["bearings_with_link"]
    st, sl = b["layout"]["tendon_share"], b["layout"]["link_share_same_bearing"]
    w, lk = b["tendon_pull_n"], b["link_pull_n"]
    assert b["link_adds_to_tendons"]["worst_bearing_n"] == pytest.approx(max(st * w + sl * lk, (1 - st) * w + (1 - sl) * lk))
    assert b["link_opposes_tendons"]["worst_bearing_n"] == pytest.approx(max(abs(st * w - sl * lk), abs((1 - st) * w - (1 - sl) * lk)))
    assert b["link_square_to_tendons"]["worst_bearing_n"] == pytest.approx(max(math.hypot(st * w, sl * lk), math.hypot((1 - st) * w, (1 - sl) * lk)))
    for z in ("to pelvis cavity", "to abdomen frame"):      # both zones lie on the column's side of the shaft, so the pulls nearly add
        assert b[z]["angle_between_pulls_deg"] < 90.0
        assert b[z]["static_factor_6905"] < 1.5
    assert a["side"]["tendon_break_torque_nm"] == pytest.approx(8340.0 * 33.35 / 1000.0, rel=1e-3)
    s7 = data("score")["modules"]["A1"]["S7_fall"]
    assert s7["side"]["pass"] is False and s7["side"]["weak_point"] == "side tendon breaks"
    assert s7["shaft_at_allowable_nm"] == pytest.approx(a["fe"]["torque_nm"]["x1_5_move_bound"] / a["fe"]["shaft"]["span_60"]["ratio_to_allowable"])


def test_link_preload_keeps_strands_taut_at_worst_case_friction():
    for ax in ("forward-back", "side"):
        for l in data("routes")["axes"][ax]["links"]:
            assert l["preload_n"] >= l["force_recurring_bound_n"] / 2.0
            assert l["cable_factor_at_rated"] <= l["cable_factor"]


def test_tendon_slack_count_and_ticket_verdict():
    sc = data("score")
    sl = sc["S1a_tendon_slack"]["side"]
    assert sl["slack_in_hold"] > 0 and sl["preload_for_no_slack_recurring_n"] > sl["preload_now_n"]
    assert sc["ticket_tests"]["forward-back"]["promising_as_ticket_words_it"] is False
    assert sc["ticket_tests"]["side"]["promising_as_ticket_words_it"] is False
