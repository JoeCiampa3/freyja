"""tools/skeleton/torso.py: the lumbar spine, sacrum, pelvis and femurs fitted below the memo 108 ribcage (memo 112). Synthetic geometry only;
the BodyParts3D files stay outside the repo."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import torso  # noqa: E402
from test_skeleton import icosphere  # noqa: E402


def test_the_pelvis_map_puts_both_hip_centres_and_the_lumbosacral_joint_on_their_targets():
    src = {"hjc_r": np.array([92.9, 820.1, 81.4]), "hjc_l": np.array([92.9, 820.0, -80.1]), "ljc": np.array([81.1, 918.7, -0.3])}
    dst = {"hjc_r": np.array([20.631, 874.229, 87.8]), "hjc_l": np.array([20.631, 874.229, -87.8]), "ljc": np.array([-1.395, 979.002, 0.0])}
    m = torso.PelvisMap.from_anchors(src, dst)
    out = m(np.vstack([src["hjc_r"], src["hjc_l"], src["ljc"]]))
    # the hip centres' midpoint lands exactly, and the LJC in the sagittal plane; the LJC's side offset is the source's own asymmetry
    assert ((out[0] + out[1]) / 2).tolist() == pytest.approx([20.631, 874.229, 0.0], abs=1e-9)
    assert out[2][:2].tolist() == pytest.approx(dst["ljc"][:2].tolist(), abs=1e-9) and abs(out[2][2]) < 1.1
    assert abs(out[0, 2] - out[1, 2]) == pytest.approx(175.6, abs=1e-9)


def test_the_pelvis_map_is_a_sagittal_similarity_with_its_own_lateral_scale():
    src = {"hjc_r": np.array([0.0, 0.0, 80.0]), "hjc_l": np.array([0.0, 0.0, -80.0]), "ljc": np.array([0.0, 100.0, 0.0])}
    dst = {"hjc_r": np.array([0.0, 0.0, 88.0]), "hjc_l": np.array([0.0, 0.0, -88.0]), "ljc": np.array([-50.0, 50 * 3 ** 0.5, 0.0])}
    m = torso.PelvisMap.from_anchors(src, dst)
    assert m.scale_sagittal == pytest.approx(1.0)
    assert m.scale_lateral == pytest.approx(1.1)
    assert m.tilt_deg == pytest.approx(30.0)          # the LJC swings back: positive is the top of the pelvis rotating backward
    a, b = m(np.array([[10.0, 0.0, 0.0], [0.0, 10.0, 0.0]]))
    assert np.linalg.norm(a) == pytest.approx(10.0) and np.linalg.norm(b) == pytest.approx(10.0)
    assert float(a @ b) == pytest.approx(0.0, abs=1e-9)


def test_the_lumbar_blend_follows_the_upper_map_above_and_the_lower_map_below():
    up = lambda v: np.asarray(v, float) + [0.0, 10.0, 0.0]
    lo = lambda v: np.asarray(v, float) + [5.0, -20.0, 0.0]
    b = torso.Blend(up, lo, y_top=1050.0, y_bottom=920.0)
    v = np.array([[0.0, 1060.0, 0.0], [0.0, 1050.0, 0.0], [0.0, 985.0, 0.0], [0.0, 920.0, 0.0], [0.0, 900.0, 0.0]])
    out = b(v)
    assert out[0].tolist() == [0.0, 1070.0, 0.0] and out[1].tolist() == [0.0, 1060.0, 0.0]
    assert out[2].tolist() == pytest.approx([2.5, 980.0, 0.0])
    assert out[3].tolist() == [5.0, 900.0, 0.0] and out[4].tolist() == [5.0, 880.0, 0.0]


def test_the_lumbar_blend_with_a_column_spreads_the_height_change_evenly():
    """Upper map stretches heights by 2, lower map by 1: plain mixing bunches the change near the top; with the column given, the column's
    heights run linearly from the upper map's top to the lower map's bottom, and a point beside the column keeps its offset from it."""
    up = lambda v: np.asarray(v, float) * [1.0, 2.0, 1.0] - [0.0, 1000.0, 0.0]
    lo = lambda v: np.asarray(v, float)
    b = torso.Blend(up, lo, y_top=1100.0, y_bottom=900.0, column=(10.0, 30.0))
    ys = np.linspace(900.0, 1100.0, 11)
    col = np.c_[np.interp(ys, [900.0, 1100.0], [30.0, 10.0]), ys, np.zeros(11)]
    out = b(col)[:, 1]
    assert np.diff(out) == pytest.approx(np.full(10, (1200.0 - 900.0) / 10))
    side = col + [0.0, 0.0, 25.0]
    assert np.allclose(b(side) - b(col), [0.0, 0.0, 25.0])


def test_the_femur_map_puts_the_head_on_the_hip_centre_and_the_knee_on_the_knee_centre():
    head, knee = np.array([90.0, 820.0, 80.0]), np.array([100.0, 400.0, 100.0])
    hjc, kjc = np.array([20.0, 874.0, 88.0]), np.array([50.0, 473.0, 138.0])
    m = torso.FemurMap(head, knee, hjc, kjc)
    out = m(np.vstack([head, knee, (head + knee) / 2]))
    assert out[0].tolist() == pytest.approx(hjc.tolist()) and out[1].tolist() == pytest.approx(kjc.tolist())
    assert out[2].tolist() == pytest.approx(((hjc + kjc) / 2).tolist())
    assert m.scale == pytest.approx(np.linalg.norm(kjc - hjc) / np.linalg.norm(knee - head))


def test_the_rotation_between_two_directions_is_proper_and_exact():
    for a, b in (([0, -1, 0], [0.1, -1, 0.2]), ([0, 1, 0], [0, -1, 0]), ([1, 0, 0], [1, 0, 0])):
        R = torso.rotation_between(np.array(a, float), np.array(b, float))
        assert np.linalg.det(R) == pytest.approx(1.0) and np.allclose(R @ R.T, np.eye(3))
        assert np.allclose(R @ (np.array(a) / np.linalg.norm(a)), np.array(b) / np.linalg.norm(b))


def test_the_pelvic_landmarks_on_a_synthetic_hip_bone():
    """A right hip bone made of three clouds: an ilium (up and to the side), a pubic ramus (front, low, to the midline) and an ischium (low,
    back). ASIS: the most anterior point above the head; PSIS: the most posterior point above it; symphysis: the most anterior point within
    15 mm of the midline; crest: the highest point."""
    rng = np.random.default_rng(1)
    ilium = np.c_[rng.uniform(10, 150, 4000), rng.uniform(860, 960, 4000), rng.uniform(60, 130, 4000)]
    pubis = np.c_[rng.uniform(100, 130, 2000), rng.uniform(760, 800, 2000), rng.uniform(2, 70, 2000)]
    ischium = np.c_[rng.uniform(40, 80, 2000), rng.uniform(740, 780, 2000), rng.uniform(50, 80, 2000)]
    v = np.vstack([ilium, pubis, ischium])
    lm = torso.hip_bone_landmarks(v, head_y=820.0)
    assert lm["asis"][0] == pytest.approx(150.0, abs=0.5) and lm["asis"][1] > 860
    assert lm["psis"][0] == pytest.approx(10.0, abs=0.5)
    assert lm["symphysis"][0] == pytest.approx(130.0, abs=0.5) and abs(lm["symphysis"][2]) < 15
    assert lm["crest_top"][1] == pytest.approx(960.0, abs=0.5)
    assert lm["crest_lateral"][2] == pytest.approx(130.0, abs=0.5)


def test_the_signed_skin_distance_is_negative_outside_and_positive_inside():
    v, f = _box(100.0)
    d = torso.skin_depth(v, f, np.array([[0.0, 0.0, 0.0], [0.0, 0.0, 90.0], [0.0, 0.0, 110.0]]))
    assert d.tolist() == pytest.approx([100.0, 10.0, -10.0], abs=1.0)


def test_body_heights_of_a_squashed_vertebra():
    v = np.c_[np.zeros(10), np.linspace(0, 30, 10), np.zeros(10)]
    w = v * [1, 0.75, 1]
    assert torso.height_ratio(v, w) == pytest.approx(0.75)


def _box(a, n=40):
    """A closed cube of half-side a, as triangles, finely enough sampled for a nearest-point distance."""
    g = np.linspace(-a, a, n)
    V, F = [], []
    for ax in range(3):
        for s in (-a, a):
            base = len(V)
            for i in g:
                for j in g:
                    p = [0.0, 0.0, 0.0]
                    p[ax], p[(ax + 1) % 3], p[(ax + 2) % 3] = s, i, j
                    V.append(p)
            for i in range(n - 1):
                for j in range(n - 1):
                    q = base + i * n + j
                    t = [(q, q + 1, q + n), (q + 1, q + n + 1, q + n)]
                    F += [x if s > 0 else (x[0], x[2], x[1]) for x in t]
    return np.array(V, float), np.array(F)


# ---------------------------------------------------------------- the committed result (data/skeleton/torso_fit.json)
import json  # noqa: E402

FIT = ROOT / "data/skeleton/torso_fit.json"


def test_the_parts_table_adds_four_lumbar_vertebrae_and_eighteen_discs_and_regroups_the_pelvis():
    groups = [g for _, g in torso.PARTS.values()]
    assert groups.count("lumbar") == 4 and groups.count("discs") == 18
    assert groups.count("pelvis") == 3 and groups.count("femurs") == 2
    assert torso.L5_S1_DISC in torso.PARTS and torso.PARTS[torso.L5_S1_DISC][0].startswith("L5/S1")


def test_the_fit_lands_on_the_models_joints_and_leaves_the_ribcage_alone():
    d = json.loads(FIT.read_text())
    assert d["schema"] == "torso-fit/1" and d["generated_by"] == "analysis/torso_skeleton_fit.py"
    res = d["pelvis_map"]["residual_mm"]
    assert max(abs(x) for x in res["hjc_r"] + res["hjc_l"]) < 0.05                   # both hips exactly on the HJCs (record 0047)
    assert max(abs(x) for x in res["ljc_by_pelvis"][:2] + res["ljc_by_disc"][:2]) < 0.05   # L5/S1 on the LJC in side view
    assert abs(res["ljc_by_pelvis"][2]) < 1.5                                        # the source's own side asymmetry
    assert d["memo108_warp"]["rule"] == "wide"
    ratios = d["lumbar"]["body_height_ratio"]
    assert all(0.5 < r < 1.2 for r in ratios.values()) and d["lumbar"]["min_vertical_stretch"] > 0.5   # squashed, not folded


def test_the_fit_reports_every_landmark_with_its_skin_depth_and_the_model_comparison():
    d = json.loads(FIT.read_text())
    for side in "rl":
        for n in ("asis", "psis", "symphysis", "crest_top", "crest_lateral", "greater_trochanter"):
            assert set(d["landmarks"][f"{n}_{side}"]) == {"mm", "skin_depth_mm"}
    assert {f"spinous_L{i}" for i in range(1, 6)} <= set(d["landmarks"])
    m = d["against_model"]
    assert m["k"] == pytest.approx(1.051120, abs=1e-6) and abs(m["ljc_hjc_length_mismatch_mm"]) < 0.01     # 1.052736 before record 0048 D3 (memo 113b)
    assert set(d["meshes"]) == {"lumbar", "discs", "pelvis", "femurs"}
    assert all(e["file"].startswith("cad/workbench/mesh/skeleton/") for e in d["meshes"].values())


def test_the_pelvis_is_the_nih_female_pelvis_registered_from_any_orientation_and_placed_on_the_joints():
    """Memo 112c (Joe, 2026-12-12): the NIH 3D female pelvis replaces BodyParts3D's male one. Its file's orientation is not trusted: it is
    registered onto BodyParts3D's pelvis, its hip centres and L5/S1 found on its own surface, then placed on the model's joints like the male."""
    d = json.loads(FIT.read_text())
    ps = d["pelvis_source"]
    assert ps["name"].startswith("NIH 3D") and ps["pieces"] == ["hip_r", "hip_l", "sacrum", "coccyx"]
    reg = ps["registration"]
    assert 0.9 < reg["scale"] < 1.1 and reg["rms_mm"] < 8.0 and reg["starts"] == 24
    assert reg["runner_up_rms_mm"] > 1.3 * reg["rms_mm"]                         # the orientation is not a near tie
    for k in ("hjc_r", "hjc_l", "ljc"):
        assert set(ps["anchors_own_surface_mm"][k]) >= {"mm", "transfer_minus_refined_mm"}
    assert max(abs(x) for x in ps["squared_hip_axis_deg"].values()) < 5.0
    assert 20.0 < ps["acetabulum_radius_mm"]["r"] < 30.0 and 20.0 < ps["acetabulum_radius_mm"]["l"] < 30.0
    res = d["pelvis_map"]["residual_mm"]
    assert max(abs(x) for x in res["hjc_r"] + res["hjc_l"]) < 0.05 and max(abs(x) for x in res["ljc_by_pelvis"][:2]) < 0.05
    assert "male_pelvis" in d and set(d["male_pelvis"]) >= {"pelvis_map", "outside_skin_ml"}


def test_the_fitted_meshes_are_not_tracked():
    text = (ROOT / ".gitignore").read_text()
    assert "\ncad/workbench/mesh/skeleton/\n" in text


# ---------------------------------------------------------------- memo 112b: where T12/L1 sits, three ways
def test_t12_l1_from_the_tenth_rib_adds_the_sources_rib_to_disc_offset_scaled():
    assert torso.t12_l1_from_rib10(1101.75, 57.9, 0.97) == pytest.approx(1101.75 + 57.9 * 0.97)


def test_t12_l1_from_proportion_keeps_the_sources_split_of_ljc_to_cjc():
    # source LJC 918.6, T12/L1 1083.3, C7/T1 1385.0; Freyja LJC 979.0, CJC 1432.5
    y = torso.t12_l1_from_proportion(979.0, 1432.5, 918.6, 1083.3, 1385.0)
    assert (y - 979.0) / (1432.5 - 979.0) == pytest.approx((1083.3 - 918.6) / (1385.0 - 918.6))


def test_t12_l1_from_a_lumbar_length_takes_its_vertical_share():
    # a 179 mm column leaning 20 degrees from vertical rises 179 cos 20
    assert torso.t12_l1_from_lumbar_length(979.0, 179.0, 20.0) == pytest.approx(979.0 + 179.0 * np.cos(np.radians(20.0)))


AUDIT = ROOT / "data/skeleton/tjc_audit.json"


def test_the_ribcage_fit_is_anchored_at_the_audits_mean_t12_l1_and_the_audit_reproduces_it():
    """Memo 112c (Joe chose re-anchoring, 2026-12-12): memo 108's fit maps the source's T12/L1 to the audit's mean, not to the TJC."""
    a, r = json.loads(AUDIT.read_text()), json.loads((ROOT / "data/skeleton/ribcage_fit.json").read_text())
    assert r["height_map"]["freyja_mm"][1] == pytest.approx(a["mean_t12_l1_height_mm"], abs=1e-6)
    assert r["height_map"]["landmarks"][1].startswith("T12/L1 disc / data/skeleton/tjc_audit.json")
    mean = a["refits"]["mean of the three"]
    wide = r["fits"]["wide"]["volumes"]["thorax"]
    for k in ("cage_enclosure_l", "frame_t0_l", "cavity_t0_l", "frame_t3_l", "cavity_t3_l"):
        assert mean["thorax"][k] == wide[k]
    assert a["refits"]["memo 108 (T12/L1 at the TJC)"]["t12_l1_height_set_mm"] == pytest.approx(a["model_tjc_mm"][1], abs=0.05)
    t = json.loads(FIT.read_text())
    assert t["memo108_warp"]["height_map_bodyparts3d_mm"] == r["height_map"]["bodyparts3d_mm"]
    assert t["memo108_warp"]["t12_l1_freyja_mm"] == pytest.approx(a["mean_t12_l1_height_mm"], abs=1e-6)


def test_the_audits_estimates_are_independent_of_the_tjc_and_their_mean_is_refit():
    a = json.loads(AUDIT.read_text())
    est = a["estimates_t12_l1_height_mm"]
    assert set(est) == {"rib10", "proportion", "lumbar"}
    assert a["mean_t12_l1_height_mm"] == pytest.approx(sum(est.values()) / 3, abs=0.1)
    assert a["refits"]["mean of the three"]["t12_l1_height_set_mm"] == pytest.approx(a["mean_t12_l1_height_mm"], abs=0.1)


# ---------------------------------------------------------------- memo 112c: the NIH 3D female pelvis
def test_the_socket_sphere_refits_on_the_points_near_its_surface_and_ignores_the_rest():
    rng = np.random.default_rng(2)
    u = rng.normal(size=(3000, 3))
    u = u[u[:, 0] < 0.2] / np.linalg.norm(u[u[:, 0] < 0.2], axis=1)[:, None]        # a cup, not a whole sphere
    c, r = np.array([95.0, 820.0, 80.0]), 24.0
    P = np.vstack([c + r * u + rng.normal(0, 0.3, u.shape), c + rng.uniform(-60, 60, (800, 3))])     # plus bone around it
    c2, r2 = torso.sphere_refine(P, c + [4.0, -3.0, 2.0], 27.0)
    assert np.linalg.norm(c2 - c) < 0.5 and r2 == pytest.approx(r, abs=0.5)


def test_the_nih_pieces_are_named_by_size_and_side():
    def ball(c, r):
        v, f = icosphere(r, levels=2, centre=c)
        return v, f
    parts = [ball((0, 0, -70), 30.0), ball((0, 0, 70), 31.0), ball((-80, 40, 0), 22.0), ball((-70, -40, 0), 6.0)]
    V = np.vstack([p[0] for p in parts])
    F = np.vstack([p[1] + sum(len(q[0]) for q in parts[:i]) for i, p in enumerate(parts)])
    pieces = torso.nih_pieces(V, F, lambda v: v)
    assert list(pieces) == torso.NIH_PIECES
    assert pieces["hip_r"][0].mean(0)[2] > 0 and pieces["hip_l"][0].mean(0)[2] < 0      # ISB z is right
    assert pieces["sacrum"][0].mean(0)[1] == pytest.approx(40.0, abs=0.5)
    assert set(torso.NIH_PARTS) == {f"NIH:{p}" for p in torso.NIH_PIECES}


def test_squaring_the_hips_turns_the_hip_axis_onto_the_lateral_axis_by_the_smallest_turn():
    """The NIH pelvis comes out of registration with its hip axis 2.7 degrees off lateral (its own asymmetry against the male's); the
    PelvisMap turns only in the side view, so the axis is squared first, about the hip midpoint."""
    r, l = np.array([104.3, 820.0, 84.8]), np.array([108.4, 821.8, -86.5])
    sq = torso.HipSquare(r, l)
    a, b = sq(r[None])[0], sq(l[None])[0]
    assert np.allclose(a[:2], b[:2], atol=1e-9) and a[2] > b[2]
    assert np.allclose((a + b) / 2, (r + l) / 2)
    assert sq.yaw_deg == pytest.approx(np.degrees(np.arctan2(-4.1, 171.3)), abs=0.05)
