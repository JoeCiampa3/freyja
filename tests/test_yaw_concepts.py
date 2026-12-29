"""analysis/yaw_concepts.py (yaw concept brief, Group B with Amendment 1; the shoulder rerun brief, Group A: its own gates are in tests/test_shoulder_rerun.py).

G-B1 the transmission arithmetic equals the closed form to 1e-9, power conserved less losses; G-B2 every candidate value equals its catalog entry, and a
mutation of one entry moves its row; G-B3 no stack-length extrapolation; G-B4 address hashing (tests/test_analysis_inputs_hash.py's G-H1 runs on this
script; here, the catalog texts) and determinism. Also: the demand rows equal their addresses, the 180 deg/s row is no interpolation, and the
arm's inertia about axis 3 equals a hand computation."""
import importlib.util
import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only
import yaml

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


yc = _load("yaw_concepts")

from thread import inputs as ti  # noqa: E402

OUT = ROOT / yc.OUT


def committed():
    return json.loads(OUT.read_text(encoding="utf-8"))


# ---- G-B1 ---------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(5))
def test_gb1_the_transmission_equals_the_closed_form_and_conserves_power_less_losses(seed):
    rng = np.random.default_rng(seed)
    for _ in range(50):
        T, w, N, eta = rng.uniform(0.1, 20), rng.uniform(0.1, 30), rng.uniform(5, 120), rng.uniform(0.5, 0.95)
        Tm, wm = yc.transmit(T, w, N, eta)
        assert abs(Tm - T / (N * eta)) <= 1e-9 and abs(wm - N * w) <= 1e-9
        assert abs(Tm * wm * eta - T * w) <= 1e-9 * max(1.0, T * w)       # the motor's power, less the reducer's loss, is the output's


def test_gb1_the_committed_rows_follow_the_closed_form():
    c = committed()
    rows = c["demand"]["rows"]
    for con in c["concepts"][:200]:
        for n, r in con["rows"].items():
            Tm, wm = yc.transmit(rows[n]["T_out_pk_Nm"], rows[n]["omega_out_rad_s"], con["N"], con["eta"])
            assert r["T_m_pk_Nm"] == pytest.approx(Tm, abs=1e-5) and r["omega_m_rpm"] == pytest.approx(wm * 30 / math.pi, abs=0.1)


# ---- demand ------------------------------------------------------------------------------------------------------------------------------------

ROWS = {"basis_loaded": (180, "design"), "basis_unloaded": (221.8, "none"), "info_unloaded_540": (540, "none"), "info_loaded_360": (360, "design"),
        "info_unloaded_331p8": (331.8, "none")}


def test_the_demand_rows_equal_their_addresses_and_each_row_is_a_maximum_over_its_own_trials():
    d = committed()["demand"]
    trials = ti.resolve(ROOT, f"{yc.DEMAND}#/D3/trials")
    static = ti.resolve(ROOT, f"{yc.DEMAND}#/D4/3/static_Nm/design")
    speeds = ti.resolve(ROOT, f"{yc.DEMAND}#/D4/3/D1_peak_speed_rad_s")
    assert sorted(d["rows"]) == sorted(ROWS) == sorted(yc.ROW_NAMES)      # the file's keys are sorted (sort_keys), not in ROW_NAMES's order
    for name, (w, p) in ROWS.items():
        r = d["rows"][name]
        assert (r["omega_deg_s"], r["payload"]) == (w, p)
        sw = max(abs(t["peaks"]["3"]["tau_Nm"]) for t in trials if t["omega_pk_deg_s"] == w and t["payload"] == p)
        assert r["swing_peak_Nm"] == sw and r["static_Nm"] == static and r["omega_out_rad_s"] == speeds[f"{w:g}"]
        assert r["T_out_pk_Nm"] == pytest.approx(1.25 * sw) and r["T_out_cont_Nm"] == pytest.approx(1.25 * static)
    assert d["rows"]["info_loaded_360"]["swing_peak_Nm"] == ti.resolve(ROOT, f"{yc.DEMAND}#/D4/3/swing_peak_1kg_Nm/360")
    assert d["basis"] == ["basis_loaded", "basis_unloaded"] and d["information_bases"] == {"memo82_180_540": ["basis_loaded", "info_unloaded_540"]}
    assert sorted(n for n, r in d["rows"].items() if r["basis"]) == sorted(d["basis"])


def test_the_arms_inertia_about_axis_3_equals_a_hand_computation():
    """The forearm, hand and payload at elbow 90 swing about the humerus axis on their distances from it; the upper arm about its own long axis."""
    sd = yc.sd
    seg = {s: {k: float(ti.resolve(ROOT, f"snapshot#/{s}_{k}")) for k in sd.SEG_KEYS} for s in yc.SEGMENTS}
    arm = sd.Arm(seg)
    a3 = -arm.E / np.linalg.norm(arm.E)
    J = sum(I + m * (c @ c * np.eye(3) - np.outer(c, c)) for m, c, I in arm.points(90.0, 1.0))
    assert committed()["arm_inertia_axis3"]["design"]["max_kgm2"] >= float(a3 @ J @ a3) - 1e-6


# ---- G-B2 ---------------------------------------------------------------------------------------------------------------------------------------

def _front(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8").split("---", 2)[1])


def test_gb2_every_candidate_value_equals_its_catalog_entry():
    c = committed()["candidates"]
    for m in c["motors"]:
        if m.get("count", 1) != 1:                                                     # the RI30 pair is built from one entry (tests/test_shoulder_rerun.py, G-A4)
            continue
        fm = _front(m["file"])
        assert m["id"].split("@")[0] == fm["id"] and m["od_mm"] == fm["physical"]["outer_diameter_mm"] and m["length_mm"] == fm["physical"]["length_mm"]
        assert m["mass_g"] == fm["physical"]["mass_g"] and m["rotor_gcm2"] == fm["motor"]["rotor_inertia_gcm2"]
        below = [r for r in fm["ratings"] if r["voltage_v"] <= m["voltage_v"]]          # a screened voltage the entry does not publish takes the rating below it
        r = max(below, key=lambda r: r["voltage_v"])
        assert m["T_cont_nm"] == r["rated_torque_nm"]
    for g in c["reducers"]:
        doc = yaml.safe_load((ROOT / g["file"]).read_text(encoding="utf-8"))
        row = doc["ratings"][g["row"]]
        assert g["N"] == row["absolute_ratio"]["value"] and g["rated_nm"] == row["rated_torque_nm"]["value"]
        assert g["rep_nm"] == row["repeated_peak_torque_nm"]["value"] and g["length_mm"] == row["length_mm"]["value"]
        assert g["mass_g"] == row["mass_g"]["value"] and g["envelope_mm"] == doc["envelope_diameter_mm"]["value"]


def _copy(tmp_path):
    for rel in yc.INPUTS_DECL.sources() + list(yc.TEXT_FILES):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def test_gb2_a_mutated_entry_moves_its_row_and_the_hash(tmp_path):
    root = _copy(tmp_path)
    h0 = yc.inputs_hash(root)
    base = {(c["motor"], c["reducer"], c["reducer_row"], c["box"]["D_mm"]): c for c in yc.build(root)["concepts"]}
    p = root / "catalog" / "reducers" / "maxon-gp-42-c.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    doc["ratings"][0]["rated_torque_nm"]["value"] = 2 * doc["ratings"][0]["rated_torque_nm"]["value"]     # the 3.5:1 row (41.0 mm: it fits at 42 and 44 mm)
    p.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    assert yc.inputs_hash(root) != h0
    moved = {(c["motor"], c["reducer"], c["reducer_row"], c["box"]["D_mm"]): c for c in yc.build(root)["concepts"]}
    changed = {k for k in base if base[k]["rows"] != moved[k]["rows"]}
    assert changed and all(k[1] == "maxon-gp-42-c" and k[2] == 0 for k in changed)


def test_gb4_an_unread_catalog_edit_leaves_the_hash(tmp_path):
    root = _copy(tmp_path)
    h0 = yc.inputs_hash(root)
    p = root / "catalog" / "reducers" / "maxon-gp-42-c.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    doc["notes"].append("an unread note (G-B4)")
    p.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    m = root / "catalog" / "actuators" / "parker-k032200-7y.md"
    m.write_text(m.read_text(encoding="utf-8") + "\nAn unread line in the body (G-B4).\n", encoding="utf-8")
    assert yc.inputs_hash(root) == h0


# ---- G-B3 ---------------------------------------------------------------------------------------------------------------------------------------

def test_gb3_a_motor_with_one_stack_in_a_longer_box_is_screened_at_that_stack_only():
    m = {"id": "one-stack", "name": "X one", "od_mm": 30.0, "length_mm": 20.0, "T_cont_nm": 0.1, "T_peak_nm": 0.3, "speed_limit_rpm": 10000.0,
         "mass_g": 50.0, "rotor_gcm2": 1.0, "stack_mm": 10.0, "T_stall_nm": None, "voltage_v": 48.0, "category": "frameless_inrunner", "price_usd": None}
    g = {"id": "r", "row": 0, "ratio": 30, "N": 30.0, "eta": 0.8, "eta_source": "cited", "rated_nm": 10.0, "rep_nm": None, "max_in_rpm": None,
         "avg_in_rpm": 9000.0, "inertia_gcm2": 1.0, "backdrive_nm": None, "mass_g": 100.0, "length_mm": 20.0, "envelope_mm": 30.0}
    row = {"T_out_pk_Nm": 6.0, "T_out_cont_Nm": 3.0, "omega_out_rad_s": 5.0, "basis": True}
    box = {"D_mm": 30.0, "L_mm": 200.0, "s_mm": [80.0, 280.0], "below_sjc_mm": [44.0, 244.0]}
    out = yc.screen(None, [m], [g], [box], {"allowance": 8.0}, {"basis_loaded": row}, {"design": {"max_kgm2": 0.1}}, [])
    assert out, "the motor fits the long box"
    for c in out:
        assert c["length_mm"] == 48.0                                                  # its own 20 mm + the reducer's 20 + the 8 mm allowance, not the 200 mm the box allows
        assert c["rows"]["basis_loaded"]["u"]["motor_peak"] == pytest.approx(6.0 / (30 * 0.8) / 0.1, abs=1e-4)
    assert yc.stack_lines([m]) == [], "one published stack: no line"


def test_gb3_the_stack_lines_use_vendor_points_only_and_are_not_screened():
    lines = committed()["stack_lines"]
    for ln in lines:
        assert len(ln["points"]) >= 2 and "vendor points" in ln["label"]


# ---- the arm speed source brief, Group B ---------------------------------------------------------------------------------------------------------
# Its G-B2 to G-B5 (named asb-G-B<n> here, beside the yaw concept brief's own G-B1 to G-B5 above).

def _set_basis(root, names):
    p = root / yc.INPUTS
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    doc["basis"]["value"] = list(names)
    p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")


VERDICT_KEYS = {"pass", "basis_worst_u", "basis_worst_row", "basis_worst_at"}        # a concept's verdict at the basis
S_H_BASIS = "basis"                                                                # S_H's verdict at the basis


def _strip(c):
    out = {k: v for k, v in c.items() if k not in VERDICT_KEYS}
    out["S_H"] = {k: v for k, v in c["S_H"].items() if k != S_H_BASIS}
    return out


def test_asb_gb2_the_basis_is_the_inputs_files_and_moves_the_verdicts_and_nothing_else(tmp_path):
    """Setting the inputs file's basis to memo 82's rows (180 / 540) moves each concept's basis verdict to its information verdict there, and leaves
    every row's utilisation, the information verdicts and the demand rows' numbers as they were."""
    root = _copy(tmp_path)
    a = yc.build(root)
    _set_basis(root, ["basis_loaded", "info_unloaded_540"])
    b = yc.build(root)
    assert a["inputs"] != b["inputs"]
    assert {n: {k: v for k, v in r.items() if k != "basis"} for n, r in a["demand"]["rows"].items()} == \
           {n: {k: v for k, v in r.items() if k != "basis"} for n, r in b["demand"]["rows"].items()}
    assert sorted(n for n, r in b["demand"]["rows"].items() if r["basis"]) == ["basis_loaded", "info_unloaded_540"]
    moved = 0      # over both blocks: every S-D45 concept binds at the loaded row, which the edit does not touch, so that block alone moves none
    for block, n_min in ((lambda d: d["concepts"], 1), (lambda d: d["S_D45"]["concepts"], 0)):    # S-D45 was empty on the k 1.054395 arm (memo 96c); 3 at k 1.051120 (memo 113c)
        ca, cb = block(a), block(b)
        assert len(ca) == len(cb) >= n_min
        key = lambda c: (c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"])  # noqa: E731
        ka, kb = {key(c): c for c in ca}, {key(c): c for c in cb}
        assert set(ka) == set(kb)
        for k, x in ka.items():
            y = kb[k]
            assert _strip(x) == _strip(y), k                                           # nothing else moves
            info = x["information"]["memo82_180_540"]
            assert (y["pass"], y["basis_worst_u"], y["basis_worst_row"], y["basis_worst_at"]) == (info["pass"], info["worst_u"], info["worst_row"], info["at"])
            assert y["S_H"]["basis"] == x["S_H"]["information"]["memo82_180_540"]
            moved += (x["basis_worst_u"], x["basis_worst_at"]) != (y["basis_worst_u"], y["basis_worst_at"])
    assert moved > 0, "the basis edit moved no verdict"
    for k in ("boxes", "candidates", "stack_lines", "arm_inertia_axis3", "information", "elbow_demand"):
        assert a[k] == b[k], k


def test_asb_gb3_the_d45_box_is_yaw_rooms_function_on_the_profile_and_reproduces_group_as_boxes():
    import yaw_room as yr
    d = committed()
    room = json.loads((ROOT / yc.YAW_ROOM).read_text(encoding="utf-8"))
    stage, s1 = room["ends"]["stage_lower_face_s_mm"], room["ends"]["elbow_zone_upper_face_s_mm"]
    prof = {s: r for s, r in zip(room["profile"]["s_mm"], room["profile"]["r_box_mm"]) if s >= stage - 1e-9}
    s = sorted(prof)
    assert s[0] == stage and s[-1] == s1
    pz = (room["values"]["pinch_station_mm"], room["values"]["pinch_half_width_mm"])
    mine = yr.boxes(s, [prof[x] for x in s], [45.0], pz)[0]
    got = d["S_D45"]["box"]
    for z in ("overall", "above", "through", "below"):
        assert got[z]["s_mm"] == mine[z]["s_mm"] and got[z]["length_mm"] == mine[z]["length_mm"], z
    # memo 96c: on the arm rebuilt at k 1.054395 r_box is 22.1 mm from 120 to 185 mm (22.5 before), under the 22.5 mm a 45 mm box needs; was [80.33, 178.0], 97.67
    # memo 106 (top authored at 38, k 1.052736): [81.94, 130.0], 48.06 (was [81.55, 119.0], 37.45)
    # memo 113c (Joe's ruling on memo 113b's decision 3), k 1.051120: [81.94, 172.0], 90.06. A knife-edge: r_box from 131 to 172 mm is 22.51 to
    # 22.53 mm against the 22.5 mm a 45 mm box needs, a 0.01 to 0.03 mm margin that flips with k (memo 96c went the other way, 22.5 -> 22.1)
    # memo 172b (the arm 5 mm thicker and 270 mm long): [80.0, 190.0], 110.0
    assert got["overall"]["s_mm"] == [80.0, 190.0] and got["overall"]["length_mm"] == 110.0
    for b in room["a2"]["baseline"]:                                       # the reconstruction is Group A's: every committed baseline box
        r = yc.d45_box(ROOT, b["D_mm"])
        for z in ("overall", "above", "through", "below"):
            # the profile prints r_box to 0.01 mm: a station printed at exactly D / 2 may fall either side of it, one station (memo 172b: D 60 at 161 mm)
            edge = b["D_mm"] / 2 in room["profile"]["r_box_mm"]
            assert np.allclose(r[z]["s_mm"] or 0.0, b[z]["s_mm"] or 0.0, rtol=0, atol=1.0 if edge else 0.0), (b["D_mm"], z)
            assert r[z]["length_mm"] == pytest.approx(b[z]["length_mm"], abs=1.0 if edge else 0.0), (b["D_mm"], z)
    sd45 = d["S_D45"]
    # memo 96c to memo 106: empty (no K044 stack and reducer fit the box's 37.45 / 48.06 mm). Memo 113c: the 90.06 mm box holds three concepts, the
    # K044050 on the GP 42 C at each of its rows, 87.4 mm long; none passes the basis (worst u 6.10 to 10.46, motor_cont)
    # memo 172b: the 110 mm box holds 33, and the K044050 on the GP 32 HP passes the basis at two of its rows (worst u 0.95)
    assert len(sd45["concepts"]) == 33 and {c["motor"] for c in sd45["concepts"]} == {"parker-k044050-7y", "parker-k044100-7y"}
    assert [(c["motor"], c["reducer"]) for c in sd45["concepts"] if c["pass"]] == [("parker-k044050-7y", "maxon-gp-32-hp")] * 2
    assert set(sd45["motors"]) == {"parker-k044050-7y", "parker-k044100-7y", "parker-k044200-7y"}


def test_asb_gb3_k044s_values_equal_its_entry_and_a_mutation_moves_its_rows(tmp_path):
    c = committed()
    for m in c["candidates"]["motors"]:
        if m["id"].startswith("parker-k044"):
            fm = _front(m["file"])
            assert (m["od_mm"], m["length_mm"], m["mass_g"], m["T_cont_nm"], m["rotor_gcm2"]) == (
                fm["physical"]["outer_diameter_mm"], fm["physical"]["length_mm"], fm["physical"]["mass_g"], fm["ratings"][0]["rated_torque_nm"],
                fm["motor"]["rotor_inertia_gcm2"])
            assert m["od_mm"] == 44.48 and m["speed_limit_rpm"] == pytest.approx(min(10000.0, 48000.0 / (math.sqrt(2) * fm["motor"]["ke_v_per_krpm"])))
    root = _copy(tmp_path)
    h0 = yc.inputs_hash(root)
    a = yc.build(root)
    p = root / "catalog" / "actuators" / "parker-k044050-7y.md"
    p.write_text(p.read_text(encoding="utf-8").replace("  rated_torque_nm: 0.18\n", "  rated_torque_nm: 0.36\n", 1), encoding="utf-8")
    assert yc.inputs_hash(root) != h0
    b = yc.build(root)
    key = lambda c: (c["motor"], c["reducer"], c["reducer_row"])  # noqa: E731
    ra, rb = {key(x): x["rows"] for x in a["S_D45"]["concepts"]}, {key(x): x["rows"] for x in b["S_D45"]["concepts"]}
    changed = {k for k in ra if ra[k] != rb[k]}
    # memo 96c to memo 106: S-D45 was empty, so the edit moved the hash only. Memo 113c (k 1.051120, the 90.06 mm box): the three K044050 concepts'
    # rows move with its rated torque
    # memo 172b: the 110 mm box also holds the K044100, whose rows stay
    assert sorted(ra) == sorted(rb) and changed and changed == {k for k in ra if k[0] == "parker-k044050-7y"}
    assert [x["rows"] for x in a["concepts"]] == [x["rows"] for x in b["concepts"]], "the K044 fits no basis box: the basis screen does not move"


def test_asb_gb4_s_h_on_a_synthetic_concept():
    """A reducer that fails its rated torque on the hold and passes its repeated peak: it fails the basis and passes S-H. A motor that fails only its
    continuous row passes S-H; one that fails its peak row fails both."""
    m = {"id": "m", "name": "X m", "od_mm": 30.0, "length_mm": 40.0, "T_cont_nm": 1.0, "T_peak_nm": 2.0, "speed_limit_rpm": 10000.0,
         "mass_g": 50.0, "rotor_gcm2": 1.0, "stack_mm": 10.0, "T_stall_nm": None, "voltage_v": 48.0, "category": "frameless_inrunner", "price_usd": None}
    g = {"id": "r", "row": 0, "ratio": 30, "N": 30.0, "eta": 0.8, "eta_source": "cited", "rated_nm": 4.0, "rep_nm": 8.0, "max_in_rpm": None,
         "avg_in_rpm": 9000.0, "inertia_gcm2": 1.0, "backdrive_nm": None, "mass_g": 100.0, "length_mm": 40.0, "envelope_mm": 30.0}
    row = {"T_out_pk_Nm": 6.0, "T_out_cont_Nm": 5.0, "omega_out_rad_s": 5.0, "basis": True}
    box = {"D_mm": 30.0, "L_mm": 100.0, "s_mm": [80.0, 180.0], "below_sjc_mm": [44.0, 144.0]}
    (c,) = yc.screen(None, [m], [g], [box], {"allowance": 0.0}, {"basis_loaded": row}, {"design": {"max_kgm2": 0.1}}, [])
    assert not c["pass"] and c["basis_worst_row"] == "reducer_cont" and c["basis_worst_u"] == pytest.approx(5.0 / 4.0)
    sh = c["S_H"]["basis"]
    assert sh["pass"] and "motor_cont" not in c["S_H"]["rows"]["basis_loaded"]["u"] and "reducer_cont" not in c["S_H"]["rows"]["basis_loaded"]["u"]
    assert c["S_H"]["rows"]["basis_loaded"]["u"]["reducer_hold"] == pytest.approx(5.0 / 8.0, abs=1e-4)
    assert c["unused_length_mm"] == 20.0
    weak = {**m, "T_cont_nm": 5.0 / (30 * 0.8) * 0.9}                                  # fails motor_cont (u 1.11) and motor_peak (u 1.33)
    (c2,) = yc.screen(None, [weak], [{**g, "rated_nm": 10.0}], [box], {"allowance": 0.0}, {"basis_loaded": row}, {"design": {"max_kgm2": 0.1}}, [])
    assert not c2["pass"] and not c2["S_H"]["basis"]["pass"] and c2["S_H"]["basis"]["worst_row"] == "motor_peak"
    only_cont = {**row, "T_out_pk_Nm": 4.0}                                            # the peak below the hold: only motor_cont fails
    (c3,) = yc.screen(None, [weak], [{**g, "rated_nm": 10.0}], [box], {"allowance": 0.0}, {"basis_loaded": only_cont}, {"design": {"max_kgm2": 0.1}}, [])
    assert not c3["pass"] and c3["basis_worst_row"] == "motor_cont" and c3["S_H"]["basis"]["pass"]


# ---- G-B4 ---------------------------------------------------------------------------------------------------------------------------------------

def test_gb4_the_committed_file_is_attested_or_a_fresh_build():
    testkit.rebuild_or_attest(OUT, lambda: yc.render(yc.build(ROOT)))  # test economy brief 1, T12
    assert committed()["inputs"] == f"sha256:{yc.inputs_hash(ROOT)}"


@testkit.all_only()
def test_gb4_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise():
    a = yc.render(yc.build(ROOT))
    assert a == yc.render(yc.build(ROOT))
    diffs = testkit.differences_from_committed(OUT, a)  # the committed file may come from the other OS: float noise (memo 116)
    assert not diffs, diffs[:5]
    assert committed()["inputs"] == f"sha256:{yc.inputs_hash(ROOT)}"
