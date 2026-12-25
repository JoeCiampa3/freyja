"""dg-013: engine checks that need no meshes (conlib layout helpers, boss surface points) and consistency of the saved results.

Run: python -m pytest experiments/dg-013-spine-construction/tests/test_engine.py -q -p no:cacheprovider   (offline)
"""
import json
import sys
from pathlib import Path

import numpy as np

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
import conlib as cl  # noqa: E402

DATA = G / "package" / "data"


def test_make_layout_round_trips_levers():
    back, front, side = [30.0 + i for i in range(9)], [15.0 + 0.5 * i for i in range(9)], [20.0 + i for i in range(9)]
    L = cl.levers(cl.make_layout("ear40", back, front, side, front_ml=6.0))
    for i, lev in enumerate(cl.MOVING):
        assert abs(L[lev]["back"] - back[i]) < 1e-9 and abs(L[lev]["front"] - front[i]) < 1e-9 and abs(L[lev]["side"] - side[i]) < 1e-9
        assert L[lev]["front_ml"] == 6.0 and L[lev]["back_ml"] == 9.0


def test_round3_layout_has_round3_ratio():
    L = cl.levers(cl.r3_layout())
    for lev in cl.MOVING:
        assert abs(L[lev]["front"] / L[lev]["back"] - 0.57) < 0.002


def test_boss_points_radii():
    top, bot = np.array([0.0, 30.0, 0.0]), np.array([0.0, 0.0, 0.0])
    for kind in ("print55", "ear40"):
        K = cl.KINDS[kind]
        P, F = cl.boss_points(top, bot, kind)
        r = np.hypot(P[:, 0], P[:, 2])
        assert abs(r[F == 0.0].max() - K["r_end"]) < 1e-9
        mid = np.abs(F - 0.5) < 0.05
        assert abs(r[mid].max() - K["r_mid"]) < 1e-9
        assert P[:, 1].min() >= -1e-9 and P[:, 1].max() <= 30 + 1e-9


def test_final_layout_is_consistent():
    f = json.loads((DATA / "final.json").read_text(encoding="utf-8"))
    lv, rho = f["layout"]["levers_mm"], f["layout"]["rho"]
    assert all(abs(fr - rho * b) < 1e-3 for fr, b in zip(lv["front"], lv["back"]))
    assert f["layout"]["geometry"]["worst_reach_mm"] <= cl.ALLOWANCE
    assert f["layout"]["geometry"]["least_canal_gap_mm"] >= cl.CANAL_WALL
    assert f["layout"]["loads"]["cable_factor_min"] >= f["layout"]["loads"]["bar"]
    assert f["remaining_shortfall_mm"] == 0.0
    # every repair move kept the three bars
    for m in f["repair_log"][1:]:
        assert m["worst_reach_mm"] <= cl.ALLOWANCE and m["least_canal_gap_mm"] >= cl.CANAL_WALL and m["cable_factor_min"] >= 4.0


def test_loadpath_parts_sum():
    lp = json.loads((DATA / "loadpath.json").read_text(encoding="utf-8"))
    for c in lp["candidates"].values():
        for r in c["rows"]:
            assert abs(r["friction_nm"] + r["stops_nm"] + r["tendons_nm"] - r["total_nm"]) < 1e-3
            assert abs(r["total_factored_nm"] - 1.5 * r["total_nm"]) < 1e-3
