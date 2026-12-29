"""The shoulder rerun brief (docs/briefs/ariadne/shoulder-rerun-brief.md): Group A (T0, the price field T2, the yaw screen's gates G-A1 to G-A6), Group B (G-B1 to G-B3) and T7."""
import importlib.util
import json
import math
import shutil
import sys
from pathlib import Path

import jsonschema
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


def committed():
    return json.loads((ROOT / yc.OUT).read_text(encoding="utf-8"))


# ---- T0 -----------------------------------------------------------------------------------------------------------------------------------------

def _packaging_yaw():
    return yaml.safe_load((ROOT / "data/shoulder/inputs/packaging.yaml").read_text(encoding="utf-8"))["yaw"]


def test_t0_the_yaw_entries_cite_memo_81_and_adr_0025s_amendments_of_2026_12_02_and_keep_their_values():
    yaw = _packaging_yaw()
    assert yaw["section"]["value"] == [45, 75] and yaw["dip"]["value"] == [85, 95]     # no value moves: shoulder_packaging.py reads section[0] (at_section_top)
    for k in ("section", "dip"):
        text = " ".join(str(s) for s in yaw[k]["source"]) + " " + str(yaw[k].get("note", ""))
        assert "memo 81" in text and "Amendments of 2026-12-02" in text, k
    sec = " ".join(str(s) for s in yaw["section"]["source"])
    assert "24.0 to 25.5" in sec and "free-centre" in sec                              # the 32 to 35 mm is the radius about the section's own centre
    dip = " ".join(str(s) for s in yaw["dip"]["source"])
    assert "unlabelled hole" in dip and "neither" in dip                               # the dip is closed: neither fold nor cut artefact
    assert "adr-0025 D4(f)" in sec and "adr-0025 D4(f)" in dip                         # the original citation stays beside the correction


# ---- price_usd (T2; G-A5's schema half) -------------------------------------------------------------------------------------------------------------

SCHEMA = json.loads((ROOT / "docs" / "schemas" / "reducer-spec-1.schema.json").read_text(encoding="utf-8"))
PRICE_SCHEMA = {"$defs": SCHEMA["$defs"], "$ref": "#/$defs/price"}                     # the one definition serves reducer rows and actuator front matter


def _fm(p):
    return yaml.safe_load(p.read_text(encoding="utf-8").split("---", 2)[1])


def test_ga5_every_price_usd_validates_against_its_schema():
    n = 0
    for p in sorted((ROOT / "catalog" / "reducers").glob("*.yaml")):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        jsonschema.validate(doc, SCHEMA)                                               # the whole entry, price_usd per row included
        for row in doc["ratings"]:
            if "price_usd" in row:
                jsonschema.validate(row["price_usd"], PRICE_SCHEMA)
                n += 1
    for p in sorted((ROOT / "catalog" / "actuators").glob("*.md")):
        if p.name.startswith("_"):
            continue
        fm = _fm(p)
        if "price_usd" in fm:
            jsonschema.validate(fm["price_usd"], PRICE_SCHEMA)
            n += 1
    assert n >= 30, "the entries the yaw screen uses carry a price_usd, or a null with source_needed"


def test_ga5_the_priced_entries_carry_their_page_and_the_date_read():
    ri30, ri20 = _fm(ROOT / "catalog/actuators/cubemars-ri30-kv260.md")["price_usd"], _fm(ROOT / "catalog/actuators/cubemars-ri20-kv600.md")["price_usd"]
    assert (ri30["value"], ri30["currency"], ri30["read"]) == (51.9, "USD", "2026-12-03") and ri30["source"].startswith("https://www.cubemars.com/product/ri30")
    assert (ri20["value"], ri20["currency"], ri20["read"]) == (42.9, "USD", "2026-12-03")
    gp32 = yaml.safe_load((ROOT / "catalog/reducers/maxon-gp-32-hp.yaml").read_text(encoding="utf-8"))["ratings"]
    by = {r["ratio"]["value"]: r["price_usd"] for r in gp32}
    assert by[79]["value"] == 357.21 and by[51]["value"] == 357.35 and by[79]["source"].endswith("/326666") and by[14]["value"] is None and by[14]["source_needed"]


def test_ga5_a_price_without_its_page_and_date_or_a_null_without_the_flag_fails_the_schema():
    good = {"value": 51.9, "currency": "USD", "source": "https://www.cubemars.com/product/ri30-kv260-frameless-torque-motor.html", "read": "2026-12-03"}
    jsonschema.validate(good, PRICE_SCHEMA)
    jsonschema.validate({"value": None, "source_needed": True}, PRICE_SCHEMA)
    for bad in ({k: v for k, v in good.items() if k != "read"}, {k: v for k, v in good.items() if k != "source"}, {**good, "currency": "EUR"},
                {"value": None}, {**good, "value": -1}, {**good, "read": "yesterday"}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, PRICE_SCHEMA)


# ---- fixtures -------------------------------------------------------------------------------------------------------------------------------------

def _copy(tmp_path):
    for rel in yc.INPUTS_DECL.sources() + list(yc.TEXT_FILES):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def _edit_inputs(root, fn):
    p = root / yc.INPUTS
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    fn(doc)
    p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _front_edit(root, stem, fn):
    p = root / "catalog" / "actuators" / f"{stem}.md"
    head, fm, body = p.read_text(encoding="utf-8").split("---", 2)
    doc = yaml.safe_load(fm)
    fn(doc)
    p.write_text("---\n" + yaml.safe_dump(doc, sort_keys=False, allow_unicode=True) + "---" + body, encoding="utf-8")


def _motor(category, T_cont=0.2, T_peak=0.6, **kw):
    return {"id": f"syn-{category}", "name": "X syn", "category": category, "od_mm": 30.0, "length_mm": 40.0, "T_cont_nm": T_cont, "T_peak_nm": T_peak,
            "speed_limit_rpm": 100000.0, "mass_g": 50.0, "rotor_gcm2": 1.0, "stack_mm": None, "T_stall_nm": None, "voltage_v": 48.0, "price_usd": None, **kw}


def _reducer(**kw):
    return {"id": "syn-red", "row": 0, "ratio": 30, "N": 30.0, "eta": 0.8, "eta_source": "cited", "rated_nm": 100.0, "rep_nm": None, "max_in_rpm": None,
            "avg_in_rpm": 90000.0, "inertia_gcm2": 1.0, "backdrive_nm": None, "mass_g": 100.0, "length_mm": 40.0, "envelope_mm": 30.0, "price_usd": None, **kw}


# the rows: T_m_pk = 6 / (30 x 0.8) = 0.25, the hold 3 / 24 = 0.125 and the swing RMS 1 N m (1.25 x 1 / 24 = 0.052) at the motor
ROW = {"T_out_pk_Nm": 6.0, "T_out_cont_Nm": 3.0, "static_Nm": 2.4, "omega_out_rad_s": 1.0, "basis": True, "rms_swing_Nm": 1.0, "rms_trial_max_Nm": 1.5}
BOX = {"D_mm": 30.0, "L_mm": 100.0, "s_mm": [80.0, 180.0], "below_sjc_mm": [44.0, 144.0]}
I_ARM = {"design": {"max_kgm2": 0.1}}
RULES = {"gearless": frozenset({"frameless_inrunner", "frameless_outrunner"}), "repeated_peak": "T_mom", "thermal_swing": True}


def _screen(motors, rules=RULES, row=ROW, box=BOX, fit=None):
    return yc.screen(None, motors, [_reducer()], [box], fit or {"allowance": 8.0}, {"basis_loaded": row}, I_ARM, [], None, rules)


# ---- G-A1: the adr-0046 rule ---------------------------------------------------------------------------------------------------------------------

def test_ga1_a_gearless_motor_failing_only_its_tcont_based_peak_row_passes_with_t_rep_t_mom_and_a_geared_one_with_the_same_numbers_does_not():
    gearless, geared = _motor("frameless_inrunner", T_cont=0.2), _motor("geared_actuator", T_cont=0.2)
    # the peak at the motor, 0.25 N m, is 1.25 x T_cont = 0.2 and 0.42 x T_mom = 0.6; every other row is far inside
    cg, cr = _screen([gearless, geared])
    cg, cr = (cg, cr) if cg["motor"] == gearless["id"] else (cr, cg)
    assert cg["pass"] and cg["rows"]["basis_loaded"]["u"]["motor_peak"] == pytest.approx(0.25 / 0.6, abs=1e-4)
    assert not cr["pass"] and cr["basis_worst_row"] == "motor_peak" and cr["rows"]["basis_loaded"]["u"]["motor_peak"] == pytest.approx(0.25 / 0.2, abs=1e-4)
    for k in cg["rows"]["basis_loaded"]["u"]:                                          # nothing else differs between the two
        if k != "motor_peak":
            assert cg["rows"]["basis_loaded"]["u"][k] == cr["rows"]["basis_loaded"]["u"][k], k
    legacy = _screen([gearless], yc.LEGACY_RULES)[0]                                   # without the rule the gearless motor fails as the geared one does
    assert not legacy["pass"] and legacy["rows"]["basis_loaded"]["u"]["motor_peak"] == pytest.approx(0.25 / 0.2, abs=1e-4)


def test_ga1_a_mutation_of_the_rule_moves_exactly_the_gearless_rows():
    motors = [_motor("frameless_inrunner"), _motor("geared_actuator")]
    base = {c["motor"]: c for c in _screen(motors)}
    for mutated in ({**RULES, "repeated_peak": "T_cont"}, {**RULES, "gearless": frozenset()}):
        new = {c["motor"]: c for c in _screen(motors, mutated)}
        assert new["syn-geared_actuator"] == base["syn-geared_actuator"]
        g0, g1 = base["syn-frameless_inrunner"]["rows"]["basis_loaded"]["u"], new["syn-frameless_inrunner"]["rows"]["basis_loaded"]["u"]
        assert {k for k in g0 if g0[k] != g1[k]} == {"motor_peak"}


def test_ga1_the_inputs_files_rule_moves_exactly_the_gearless_motor_peak_rows_of_the_real_screen(tmp_path):
    root = _copy(tmp_path)
    a = yc.build(root)
    _edit_inputs(root, lambda d: d["gearless"]["repeated_peak"].__setitem__("value", "T_cont"))
    b = yc.build(root)
    assert a["inputs"] != b["inputs"] and len(a["concepts"]) == len(b["concepts"])
    key = lambda c: (c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"])  # noqa: E731
    kb = {key(c): c for c in b["concepts"]}
    gearless = set(a["adr_0046"]["gearless_motors"])
    moved = 0
    for c in a["concepts"]:
        d = kb[key(c)]
        for n, r in c["rows"].items():
            diff = {k for k in r["u"] if r["u"][k] != d["rows"][n]["u"][k]}
            assert diff <= {"motor_peak"}, (key(c), n, diff)
            assert (not diff) or c["motor"] in gearless
            moved += bool(diff)
        assert c["gearless"] and d["gearless"] is True
    assert moved > 0
    assert all(m["category"].startswith("frameless") for m in a["candidates"]["motors"])     # every motor of this screen is a frameless kit (the list is in the memo)


def test_ga1_which_entries_are_gearless_is_read_from_the_category_alone():
    c = committed()
    cats = {m["id"]: m["category"] for m in c["candidates"]["motors"]}
    assert set(c["adr_0046"]["gearless_categories"]) == {"frameless_inrunner", "frameless_outrunner"}
    assert set(c["adr_0046"]["gearless_motors"]) == {i for i, k in cats.items() if k in ("frameless_inrunner", "frameless_outrunner")}
    assert not c["adr_0046"]["geared_motors"]
    for con in c["concepts"]:
        assert con["gearless"] is True and con["thermal_status"] == "provisional (adr-0046 D3)"


# ---- G-A2: the thermal row -----------------------------------------------------------------------------------------------------------------------

def test_ga2_the_pooled_rms_of_a_two_trial_case_equals_its_closed_form_and_the_map_comes_before_the_rms():
    s = np.linspace(0.0, 1.0, 11)
    a, b, T1, T2 = 3.0, 1.0, 0.8, 1.7                                                # two constant-torque trials: the trapezoid is exact
    taus = [np.full(11, a), np.full(11, b)]
    N, eta = 30.0, 0.8
    closed = math.sqrt((T1 * a * a + T2 * b * b) / (T1 + T2))
    assert abs(yc.case_rms(taus, [T1, T2], s)["pooled"] - closed) <= 1e-9
    mapped = yc.mapped_case_rms(taus, [T1, T2], s, N, eta)
    assert abs(mapped["pooled"] - closed / (N * eta)) <= 1e-9
    assert mapped["trial"] == pytest.approx([a / (N * eta), b / (N * eta)], abs=1e-12)    # the largest single-trial RMS is the information value
    # a ramp, whose trapezoid is not exact, still equals the closed form of the weights the function states (the largest single trial is not the pooled value)
    ramp = np.linspace(0.0, 2.0, 11)
    r = yc.case_rms([ramp, taus[1]], [T1, T2], s)
    w = np.full(11, 0.1)
    w[[0, -1]] = 0.05
    assert abs(r["trial"][0] - math.sqrt(float(w @ ramp ** 2))) <= 1e-12 and r["pooled"] < max(r["trial"]) + 1e-12


def test_ga2_the_thermal_row_is_the_pooled_rms_through_the_map_times_the_factor_over_tcont():
    m = _motor("frameless_inrunner", T_cont=0.2)
    c = _screen([m])[0]
    u = c["rows"]["basis_loaded"]["u"]
    expect = 1.25 * (1.0 / (30.0 * 0.8)) / 0.2
    assert u["motor_thermal"] == pytest.approx(expect, abs=1e-4)
    assert c["rows"]["basis_loaded"]["info"]["motor_thermal_trial_max_u"] == pytest.approx(1.25 * (1.5 / 24.0) / 0.2, abs=1e-4)
    assert u["motor_cont"] == pytest.approx(0.125 / 0.2, abs=1e-4)                  # the static hold is its own case
    sh = c["S_H"]["rows"]["basis_loaded"]["u"]
    assert "motor_cont" not in sh and sh["motor_thermal"] == u["motor_thermal"]      # under S-H the hold leaves the motor's rows, the swing does not
    hot = _screen([m], row={**ROW, "rms_swing_Nm": 6.0})[0]                           # a swing that binds the thermal row, the hold and the peak inside
    assert hot["basis_worst_row"] == "motor_thermal" and not hot["pass"]
    assert _screen([m], {**RULES, "thermal_swing": False})[0]["rows"]["basis_loaded"]["u"].keys().isdisjoint({"motor_thermal"})


def test_ga2_the_committed_rows_equal_a_recomputation_from_the_kept_samples_and_agree_with_the_full_resolution_rms():
    d = committed()["demand"]["rows"]
    for name, r in d.items():
        got = yc.row_rms(ROOT, r["omega_deg_s"], r["payload"])
        assert r["rms_swing_Nm"] == pytest.approx(got["pooled_Nm"], abs=1e-6) and r["rms_trial_max_Nm"] == pytest.approx(got["trial_max_Nm"], abs=1e-6)
        assert r["rms_trial_max_Nm"] >= r["rms_swing_Nm"] - 1e-9 and r["rms_n_trials"] > 0
        # the kept samples are every 4th sample of the full series: the pooled RMS agrees with demand.json's own to within the sampling
        assert r["rms_swing_Nm"] == pytest.approx(r["rms_full_resolution_Nm"], rel=2e-3), name


# ---- G-A3: the fit rule --------------------------------------------------------------------------------------------------------------------------

def test_ga3_a_box_admits_a_pair_whose_summed_length_plus_allowance_equals_the_box_and_refuses_one_a_tenth_of_a_millimetre_longer():
    m = _motor("frameless_inrunner", length_mm=40.0)
    assert len(yc.screen(None, [m], [_reducer(length_mm=52.0)], [BOX], {"allowance": 8.0}, {"basis_loaded": ROW}, I_ARM, [], None, RULES)) == 1
    assert yc.screen(None, [m], [_reducer(length_mm=52.1)], [BOX], {"allowance": 8.0}, {"basis_loaded": ROW}, I_ARM, [], None, RULES) == []
    c = yc.screen(None, [m], [_reducer(length_mm=52.0)], [BOX], {"allowance": 8.0}, {"basis_loaded": ROW}, I_ARM, [], None, RULES)[0]
    assert c["length_mm"] == 100.0 and c["unused_length_mm"] == 0.0 and c["parts_length_mm"] == 92.0 and c["allowance_mm"] == 8.0    # the allowance is in its length
    assert yc.screen(None, [_motor("frameless_inrunner", od_mm=30.1)], [_reducer(length_mm=40.0)], [BOX], {"allowance": 8.0}, {"basis_loaded": ROW}, I_ARM, [], None, RULES) == []
    assert yc.screen(None, [m], [_reducer(length_mm=40.0, envelope_mm=30.1)], [BOX], {"allowance": 8.0}, {"basis_loaded": ROW}, I_ARM, [], None, RULES) == []


def test_ga3_the_allowance_is_the_inputs_files_and_the_fraction_rule_stays_as_an_information_block(tmp_path):
    d = committed()
    assert d["fit"]["allowance_mm"] == yaml.safe_load((ROOT / yc.INPUTS).read_text(encoding="utf-8"))["fit"]["allowance"]["value"] == 8
    assert all(c["allowance_mm"] == 8.0 and c["length_mm"] == pytest.approx(c["parts_length_mm"] + 8.0) for c in d["concepts"])
    fr = d["fraction_rule"]                                                            # memo 84's screen as it was: its closest K032100 + GP 32 HP 79:1 in the Ø32 box
    assert len(fr["concepts"]) == 351 and not fr["passing"]                     # memo 172b (the thicker, longer arm); 195 before memo 96c: the baseline boxes are about 3 mm longer on the k 1.054395 arm; 237 there, 228 at k 1.052736 (memo 106); 204 at k 1.051120 (memo 113b)
    k = next(c for c in fr["concepts"] if c["box_D_mm"] == 32.0 and c["motor"] == "parker-k032100-7y" and c["reducer"] == "maxon-gp-32-hp" and c["ratio"] == 79
             and c["fraction"] == 0.5)
    assert (k["worst_u"], k["worst_row"], k["at"], k["length_mm"]) == (1.1389, "motor_peak", "basis_loaded", 102.6)   # 1.2517 on reducer_speed at basis_unloaded while that row was 331.8 (before memo 161)
    root = _copy(tmp_path)
    a = yc.build(root)
    _edit_inputs(root, lambda doc: doc["fit"]["allowance"].__setitem__("value", 12))
    b = yc.build(root)
    assert a["inputs"] != b["inputs"] and len(b["concepts"]) < len(a["concepts"]) and all(c["allowance_mm"] == 12.0 for c in b["concepts"])
    assert a["fraction_rule"] == b["fraction_rule"]                                    # the retired rule does not read the allowance


# ---- G-A4: the RI30 pair --------------------------------------------------------------------------------------------------------------------------

def _front(stem):
    return yaml.safe_load((ROOT / "catalog" / "actuators" / f"{stem}.md").read_text(encoding="utf-8").split("---", 2)[1])


def test_ga4_the_pairs_values_are_twice_the_entrys_and_its_length_the_stated_sum():
    fm = _front("cubemars-ri30-kv260")
    r = fm["ratings"][0]
    pairs = [m for m in committed()["candidates"]["motors"] if m.get("count") == 2]
    assert sorted(m["id"] for m in pairs) == ["pair2:cubemars-ri30-kv260", "pair2:cubemars-ri30-kv260@48V"]
    for m in pairs:
        assert m["T_cont_nm"] == 2 * r["rated_torque_nm"] and m["T_peak_nm"] == 2 * r["peak_torque_nm"] and m["mass_g"] == 2 * fm["physical"]["mass_g"]
        assert m["rotor_gcm2"] == 2 * fm["motor"]["rotor_inertia_gcm2"] and m["od_mm"] == fm["physical"]["outer_diameter_mm"]
        assert m["length_mm"] == 2 * fm["physical"]["length_mm"] + 2 and m["gap_mm"] == 2 and m["derived_from"] in ("cubemars-ri30-kv260", "cubemars-ri30-kv260@48V")
        assert m["category"] == "frameless_inrunner" and m["stack_mm"] is None
    p24 = next(m for m in pairs if "@" not in m["id"])
    p48 = next(m for m in pairs if "@" in m["id"])
    assert p24["speed_limit_rpm"] == r["no_load_speed_rpm"] and p48["speed_limit_rpm"] == pytest.approx(2 * r["no_load_speed_rpm"])
    assert p48["source_needed"].startswith("source_needed: CubeMars has not stated 48 V operation") and p24["source_needed"] is None
    m = yc.make_pair({**_motor("frameless_inrunner"), "length_mm": 14.0, "price_usd": 50.0}, 2, 2.0)            # the function, on a synthetic entry
    assert (m["T_cont_nm"], m["T_peak_nm"], m["mass_g"], m["rotor_gcm2"], m["length_mm"], m["price_usd"]) == (0.4, 1.2, 100.0, 2.0, 30.0, 50.0)


def test_ga4_a_mutation_of_the_entry_moves_the_pairs_rows_and_the_singles_and_nothing_else(tmp_path):
    root = _copy(tmp_path)
    key = lambda c: (c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"])  # noqa: E731
    a = {key(c): c for c in yc.build(root)["concepts"]}
    h0 = yc.inputs_hash(root)
    _front_edit(root, "cubemars-ri30-kv260", lambda d: d["ratings"][0].__setitem__("rated_torque_nm", 0.152))
    assert yc.inputs_hash(root) != h0
    b = {key(c): c for c in yc.build(root)["concepts"]}
    assert set(a) == set(b)
    moved = {k for k in a if a[k]["rows"] != b[k]["rows"]}
    assert moved and all(k[1].split("@")[0] in ("cubemars-ri30-kv260", "pair2:cubemars-ri30-kv260") for k in moved)
    assert {k[1] for k in moved} == {"cubemars-ri30-kv260", "cubemars-ri30-kv260@48V", "pair2:cubemars-ri30-kv260", "pair2:cubemars-ri30-kv260@48V"} & {k[1] for k in a}
    for k in moved:                                                                    # the pair's motor_cont is the single's at twice the torque and twice the rating: unchanged ratio
        if k[1].startswith("pair2:") and "@" not in k[1]:
            single = b[(k[0], "cubemars-ri30-kv260", k[2], k[3])]
            for n in ("basis_loaded", "basis_unloaded"):
                assert b[k]["rows"][n]["u"]["motor_cont"] == pytest.approx(single["rows"][n]["u"]["motor_cont"] / 2.0, abs=2e-4)


def test_ga4_the_ri30_is_screened_at_24_and_48_v_and_the_48_v_rows_carry_the_source_needed_tag():
    d = committed()
    ms = {m["id"]: m for m in d["candidates"]["motors"]}
    fm = _front("cubemars-ri30-kv260")
    kv, r = fm["motor"]["kv_rpm_per_v"], fm["ratings"][0]
    assert ms["cubemars-ri30-kv260"]["voltage_v"] == 24 and ms["cubemars-ri30-kv260"]["speed_limit_rpm"] == r["no_load_speed_rpm"] == kv * 24
    m48 = ms["cubemars-ri30-kv260@48V"]
    assert m48["voltage_v"] == 48 and m48["speed_limit_rpm"] == kv * 48 and m48["T_cont_nm"] == r["rated_torque_nm"] and m48["T_peak_nm"] == r["peak_torque_nm"]
    assert m48["source_needed"] == "source_needed: CubeMars has not stated 48 V operation"
    by = {}
    for c in d["concepts"]:
        if c["motor"].startswith("cubemars-ri30-kv260"):
            by[(c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"])] = c
    assert by
    for (D, mid, red, row), c in by.items():
        assert (c["motor_source_needed"] is not None) == mid.endswith("@48V")
        if mid.endswith("@48V"):
            c24 = by[(D, "cubemars-ri30-kv260", red, row)]
            for n, rr in c["rows"].items():
                assert rr["u"]["motor_speed"] == pytest.approx(c24["rows"][n]["u"]["motor_speed"] / 2.0, abs=2e-4)      # the speed limit doubles
                for k in rr["u"]:
                    if k != "motor_speed":
                        assert rr["u"][k] == c24["rows"][n]["u"][k], k                                                  # nothing else moves with the voltage


# ---- G-A5: a concept's price ---------------------------------------------------------------------------------------------------------------------

def test_ga5_a_concepts_total_equals_the_sum_of_its_parts_and_a_pair_counts_its_kit_twice():
    for c in committed()["concepts"] + committed()["S_D45"]["concepts"]:
        p = c["price"]
        assert p["total_usd"] == pytest.approx(sum(x["price_usd"] for x in p["parts"].values() if x["price_usd"] is not None), abs=0.01)
        assert p["missing"] == [k for k, x in p["parts"].items() if x["price_usd"] is None] and p["complete"] == (not p["missing"])
        if c["motor"].startswith("pair2:") and p["parts"]["motor"]["price_usd"] is not None:
            assert p["parts"]["motor"]["count"] == 2 and p["parts"]["motor"]["price_usd"] == pytest.approx(2 * p["parts"]["motor"]["unit_price_usd"], abs=0.01)
    ri30 = _fm(ROOT / "catalog" / "actuators" / "cubemars-ri30-kv260.md")["price_usd"]
    pair = next(c for c in committed()["concepts"] if c["motor"] == "pair2:cubemars-ri30-kv260")
    assert pair["price"]["parts"]["motor"]["price_usd"] == pytest.approx(2 * ri30["value"], abs=0.01)
    syn = yc.concept_price({**_motor("frameless_inrunner"), "price_usd": 50.0, "count": 2}, _reducer(price_usd=300.0))
    assert syn["total_usd"] == 400.0 and syn["complete"] and syn["missing"] == []
    none = yc.concept_price(_motor("frameless_inrunner"), _reducer(price_usd=300.0))
    assert none["total_usd"] == 300.0 and not none["complete"] and none["missing"] == ["motor"]


def test_ga5_the_screen_reads_the_catalogs_price_and_a_mutation_moves_it(tmp_path):
    root = _copy(tmp_path)
    a = yc.build(root)
    h0 = yc.inputs_hash(root)
    _front_edit(root, "cubemars-ri30-kv260", lambda d: d["price_usd"].__setitem__("value", 100.0))
    assert yc.inputs_hash(root) != h0
    b = yc.build(root)
    ka = {(c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"]): c for c in a["concepts"]}
    for c in b["concepts"]:
        old = ka[(c["box"]["D_mm"], c["motor"], c["reducer"], c["reducer_row"])]
        if c["motor"].split("@")[0].replace("pair2:", "") == "cubemars-ri30-kv260":
            assert c["price"]["parts"]["motor"]["unit_price_usd"] == 100.0
        else:
            assert c["price"] == old["price"]


# ---- G-A6: hashing and determinism ----------------------------------------------------------------------------------------------------------------

def test_ga6_the_committed_file_is_attested_or_a_fresh_build():
    testkit.rebuild_or_attest(ROOT / yc.OUT, lambda: yc.render(yc.build(ROOT)))  # test economy brief 1, T12
    assert committed()["inputs"] == f"sha256:{yc.inputs_hash(ROOT)}" and committed()["schema"] == "yaw-concepts/4"


@testkit.all_only()
def test_ga6_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise():
    a = yc.render(yc.build(ROOT))
    assert a == yc.render(yc.build(ROOT))
    diffs = testkit.differences_from_committed(ROOT / yc.OUT, a)  # the committed file may come from the other OS: float noise (memo 116)
    assert not diffs, diffs[:5]
    assert committed()["inputs"] == f"sha256:{yc.inputs_hash(ROOT)}" and committed()["schema"] == "yaw-concepts/4"


def test_ga6_the_new_addresses_are_read_an_unread_edit_leaves_the_hash_and_a_read_edit_moves_it(tmp_path):
    root = _copy(tmp_path)
    h0 = yc.inputs_hash(root)
    _edit_inputs(root, lambda d: d["fit"]["allowance"].__setitem__("note", "an unread note"))
    _edit_inputs(root, lambda d: d["gearless"]["categories"].__setitem__("source", ["another source"]))
    assert yc.inputs_hash(root) == h0
    for edit in (lambda d: d["fit"]["allowance"].__setitem__("value", 9), lambda d: d["gearless"]["thermal_swing"].__setitem__("value", "off"),
                 lambda d: d["voltage_variants"]["value"].__setitem__("cubemars-ri30-kv260", [24]), lambda d: d["pair"]["gap"].__setitem__("value", 3),
                 lambda d: d["pair"]["count"].__setitem__("value", 3)):
        _edit_inputs(root, edit)
        assert yc.inputs_hash(root) != h0
        shutil.copyfile(ROOT / yc.INPUTS, root / yc.INPUTS)
        assert yc.inputs_hash(root) == h0
    dem = root / yc.DEMAND                                                              # a kept sample of a trial the screen reads moves the hash
    doc = json.loads(dem.read_text(encoding="utf-8"))
    doc["samples"]["torque"][0][2][3] += 1.0
    dem.write_text(json.dumps(doc), encoding="utf-8")
    assert yc.inputs_hash(root) != h0


# ==== Group B: pitch and roll packaging at the sourced basis (T4 to T6, G-B1 to G-B3) ======================================================================

sp = _load("shoulder_packaging")


def committed_packaging():
    return json.loads((ROOT / sp.OUT).read_text(encoding="utf-8"))


# memo 84's scratch table (its "Pitch and roll at the sourced row"): (table key, entry ids) -> (worst u at 180 / 540, worst u at 180 / 331.8), printed to 4
# decimals. Its rule is adr-0009 D6's T_rep = T_cont everywhere (before adr-0046), so the frameless rows are compared on a build with that rule.
BOW_P, BOW_R = "1|bowden|r_cap=27.00|mu=0.10|bend=148.46", "2|bowden|r_cap=27.00|mu=0.10|bend=58.46"   # memo 172b; 28.94, 151.61 / 61.61 at k 1.051120; r_cap=29.33, bend 151.62 / 61.62 at the old k (memo 96); 28.55, 151.54 / 61.54 at k 1.054395;
#                                                                                                       28.94, 151.57 / 61.57 at k 1.052736 (memo 104b; memo 106); k 1.051120 (memo 113b)
# memo 84's scratch table, recomputed on the k of adr-0040 D6 (memo 96); memo 84 printed, in order: 1.1798/0.7135, 1.0161/0.6145, 0.8920/0.5442,
# 0.7199/0.4388, 1.0586/0.6200 (v2 and v3 alike), 0.5184/0.3138, 0.9081/0.5419. Recomputed on k 1.051120 (abdomen tilt 3.4, record 0048 D3, memo 113b);
# at k 1.054395: 1.1879/0.7172, 1.0231/0.6177, 0.8932/0.5442, 0.7195/0.4403, 1.0699/0.6215 (v2), 1.0629/0.6215 (v3), 0.5205/0.3151, 0.9366/0.5579;
# at k 1.052736 (memo 104b; memo 106): 1.1846/0.7157, 1.0202/0.6164, 0.8920/0.5442, 0.7201/0.4405, 1.0614/0.6210, 0.5195/0.3144, 0.9227/0.5501;
# at k 1.051120 (memo 113b): 1.1813/0.7142, 1.0174/0.6151, 0.8920/0.5442, 0.7182/0.4401, 1.0586/0.6197, 0.5195/0.3144, 0.9203/0.5490. The table below is on
# the 270 mm upper arm with the bones' shoulder (memo 172b): the longer arm asks 2 to 7 % more, the roll AK10-9 11 to 14 % more
MEMO84 = [
    ("1|direct", ("cubemars-ak10-9-v2-kv60", "cubemars-ak10-9-v3-kv60", "cubemars-aka10-9-kv60"), 1.2578, 0.7441),
    ("1|stage", ("cubemars-ri115-ph-kv40-connector", "cubemars-ri115-ph-kv40-welded"), 1.0833, 0.6409),
    ("1|stage", ("cubemars-ak10-9-v2-kv60",), 0.9195, 0.5555),
    (BOW_P, ("cubemars-ake90-8-kv35",), 0.7401, 0.4475),
    (BOW_P, ("cubemars-ak10-9-v2-kv60",), 1.1207, 0.6307),
    (BOW_P, ("cubemars-ak10-9-v3-kv60",), 1.1207, 0.6307),
    (BOW_R, ("cubemars-ake90-8-kv35",), 0.5332, 0.3201),
    (BOW_R, ("cubemars-ak10-9-v2-kv60", "cubemars-ak10-9-v3-kv60"), 1.0471, 0.6112),
]


def _pk_row(tables, key, e_id):
    return next(r for r in tables[key] if r["id"] == e_id)


def test_gb1_the_basis_rows_are_180_with_1_kg_and_221p8_unloaded_with_the_old_rows_as_information():
    out = committed_packaging()
    assert out["speed_rows"] == {"loaded": [180.0, "design"], "unloaded": [221.8, "none"]}
    assert sorted(tuple(p) for p in out["information_rows"]["pairs"]) == [(360.0, 540.0), (360.0, 720.0)]
    doc = yaml.safe_load((ROOT / sp.INPUTS).read_text(encoding="utf-8"))["speed_rows"]
    for k in ("loaded", "unloaded"):
        assert any("adr-0025 Amendments" in str(s) for s in doc[k]["source"]), k


@pytest.fixture(scope="module")
def legacy_root(tmp_path_factory):
    """A copy of the packaging screen's declared files with the inputs file's adr-0046 rule set back to adr-0009 D6's (memo 84's rule)."""
    root = _pk_copy(tmp_path_factory.mktemp("legacy"))
    _legacy(root)
    return root


def test_gb1_the_committed_screen_at_221p8_asks_no_more_than_memo_84s_331p8_column(legacy_root):
    """The committed file's 180 / 221.8 rows (adr-0025 Amendments, 2026-12-26), entry by entry: the slower empty arm never raises a utilisation; a
    frameless row on memo 84's rule (G-B2 checks that the rule moves nothing else)."""
    tables = committed_packaging()["screen"]
    rules = sp.rules_of(ROOT)
    legacy = sp.build_screen(legacy_root)["tables"]
    for key, ids, _, before in MEMO84:
        for e_id in ids:
            row = _pk_row(tables, key, e_id)
            got = _pk_row(legacy, key, e_id)["worst_u"] if sp.is_gearless(row, rules) else row["worst_u"]
            assert got <= before + 5e-5, (key, e_id, got, before)


@pytest.mark.parametrize("speed, column", [(540.0, 2), (331.8, 3)])
def test_gb1_memo_84s_scratch_table_reproduces_at_both_of_its_empty_arm_speeds(legacy_root, speed, column):
    ctx = sp.Context(legacy_root)                           # memo 84's rule; the geared rows do not read it (G-B2)
    geo = sp.bowden_fixed(legacy_root, ctx.dem)             # the exact capstan radius and bends: the table keys print them to 2 decimals
    rows = {"loaded": (180.0, "design"), "unloaded": (speed, "none")}
    for entry in MEMO84:
        key, ids, want = entry[0], entry[1], entry[column]
        parts = key.split("|")
        a, opt = int(parts[0]), parts[1]
        kw = {} if opt != "bowden" else {"r_cap": geo["r_cap_max_mm"], "mu": float(parts[3].split("=")[1]), "bend": geo["bend_fixed_deg"][a]}
        table = sp.screen_table(ctx, a, opt, rows=rows, **kw)
        for e_id in ids:
            assert round(_pk_row({key: table}, key, e_id)["worst_u"], 4) == want, (key, e_id)


# ---- G-B2: adr-0046 moves only frameless rows -------------------------------------------------------------------------------------------------------------

SYN_RATING = {"voltage_v": 48, "rated_torque_nm": 1.0, "rated_speed_rpm": 3000.0, "peak_torque_nm": 3.0, "no_load_speed_rpm": 4000.0}
SYN_FACTORS = {"envelope": 1.25, "recurring_peak": 1.25, "tail": 1.0, "thermal": 1.25}
GEARLESS = {"repeated_peak": "T_mom", "thermal_swing": True}


def _syn_hull():
    """Two trials of three samples on s = 0, 0.5, 1: the first motoring then braking, the second motoring; peaks 1.2 and 0.9 N m, slow."""
    tau = np.array([[1.2, 0.6, -0.3], [0.9, 0.3, 0.0]])
    qd = np.array([[1.0, 2.0, 1.0], [0.5, 1.0, 0.0]])
    return sp.Hull(tau, qd, [0.0, 0.5, 1.0], [2.0, 1.0]), tau, qd


def test_gb2_a_gearless_element_failing_only_its_tcont_based_peak_rows_passes_with_t_mom_and_a_geared_one_does_not():
    h, _, _ = _syn_hull()
    geared = sp.screen_one(SYN_RATING, {"c": h}, 0.0, 1.0, 1.0, 1.0, SYN_FACTORS)
    gearless = sp.screen_one(SYN_RATING, {"c": h}, 0.0, 1.0, 1.0, 1.0, SYN_FACTORS, GEARLESS)
    assert not geared["pass"] and geared["worst_row"] in ("recurring_peak", "envelope") and geared["worst_u"] > 1.0
    assert gearless["pass"], gearless
    assert gearless["u"]["recurring_peak"] == pytest.approx(geared["u"]["recurring_peak"] / 3.0, rel=1e-12)        # T_rep: T_cont 1 -> T_mom 3
    for k in ("thermal", "tail", "speed"):                                                                          # nothing else moves
        assert gearless["u"][k] == geared["u"][k], k
    assert "thermal_swing" in gearless["u"] and "thermal_swing" not in geared["u"]
    restored = sp.screen_one(SYN_RATING, {"c": h}, 0.0, 1.0, 1.0, 1.0, SYN_FACTORS, {"repeated_peak": "T_cont", "thermal_swing": False})
    assert restored["u"] == geared["u"]                                                                             # the rule set to T_cont is adr-0009 D6's


def test_gb2_the_pooled_rms_equals_its_closed_form_with_the_map_applied_sample_by_sample_before_the_rms():
    h, tau, qd = _syn_hull()
    N, eta, loss = 7.0, 0.8, 1.3
    mapped = [sp.to_actuator(tau[k], qd[k], N, eta, loss)[0] for k in range(2)]        # motoring / (N eta / loss), braking x eta / (N loss)
    w = np.array([0.25, 0.5, 0.25])                                                    # trapezoid weights on s = 0, 0.5, 1
    ms = [float(w @ (m ** 2)) for m in mapped]
    closed = math.sqrt((2.0 * ms[0] + 1.0 * ms[1]) / 3.0)
    assert h.pooled_rms(loss / eta, eta / loss) / N == pytest.approx(closed, abs=1e-9)
    assert h.trial_max_rms(loss / eta, eta / loss) / N == pytest.approx(max(math.sqrt(x) for x in ms), abs=1e-9)
    u = sp.screen_rows(SYN_RATING, {"c": h}, 0.0, [N], eta, loss, SYN_FACTORS, GEARLESS)
    assert float(u["thermal_swing"][0]) == pytest.approx(1.25 * closed / 1.0, abs=1e-9)


def _pk_copy(tmp_path):
    for rel in sp.INPUTS_DECL.sources() + sp.catalog_files(ROOT):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def _legacy(root):
    _edit_inputs(root, lambda d: (d["gearless"]["repeated_peak"].__setitem__("value", "T_cont"), d["gearless"]["thermal_swing"].__setitem__("value", "off")))


def _all_tables(s):
    out = {f"basis|{k}": v for k, v in s["tables"].items()}
    for name, blk in s["information_rows"]["screens"].items():
        out.update({f"{name}|{k}": v for k, v in blk["screen"].items()})
    return out


def test_gb2_the_inputs_files_rule_moves_exactly_the_frameless_rows_of_the_real_screen(tmp_path):
    root = _pk_copy(tmp_path)
    base = _all_tables(sp.build_screen(root))
    _legacy(root)
    old = _all_tables(sp.build_screen(root))
    rules = sp.rules_of(ROOT)
    gearless = {fm["id"] for fm in (sp.front_matter(ROOT, rel) for rel in sp.catalog_files(ROOT)) if sp.is_gearless(fm, rules)}   # the compacted
    n_gearless = 0                                                                                                  # information rows carry no category
    for key, rows in base.items():
        by = {r["id"]: r for r in old[key]}
        assert {r["id"] for r in rows} == set(by), key
        for r in rows:
            if not r.get("screened"):
                assert r == by[r["id"]]
                continue
            if r["id"] in gearless:
                assert r["u"] != by[r["id"]]["u"], (key, r["id"])                     # every frameless row moves (its thermal_swing row at least)
                n_gearless += 1
            else:
                assert r == by[r["id"]], (key, r["id"])                               # every other row is byte for byte as before
    assert n_gearless > 0


def test_gb2_the_gearless_categories_are_the_frameless_kits_and_nothing_geared():
    rules = sp.rules_of(ROOT)
    assert rules["gearless"] == {"frameless_inrunner", "frameless_outrunner"} and rules["repeated_peak"] == "T_mom" and rules["thermal_swing"]
    for rel in sp.catalog_files(ROOT):
        fm = sp.front_matter(ROOT, rel)
        assert sp.is_gearless(fm, rules) == bool(fm.get("frameless")), rel                # every gearless entry is a frameless kit, and every kit is gearless
        if sp.is_gearless(fm, rules):
            assert fm["mechanical"]["reduction_ratio"] in (1, 1.0, None), rel


def test_gb2_every_frameless_row_carries_its_provisional_thermal_row_and_the_single_trial_information():
    out = committed_packaging()
    n = 0
    for key, rows in out["screen"].items():
        for r in rows:
            if r.get("adr_0046"):
                n += 1
                assert r["thermal_status"] == "provisional (adr-0046 D3)" and "thermal_swing" in r["u"]
                assert set(r["thermal_info"]) == {"loaded", "unloaded"}
                for c in r["thermal_info"].values():
                    assert c["trial_max_rms_Nm"] >= c["pooled_rms_Nm"] > 0.0
            else:
                assert "thermal_swing" not in r.get("u", {}) and "thermal_info" not in r
    assert n > 0


# ---- G-B3: hashing and determinism (G6 of the packaging tests is the byte-identical rebuild; it needs the envelope cache) ------------------------------------

def test_gb3_the_new_addresses_are_read_an_unread_edit_leaves_the_hash_and_a_read_edit_moves_it(tmp_path):
    root = _pk_copy(tmp_path)
    h0 = sp.inputs_hash(root)
    assert h0 == sp.inputs_hash(ROOT)
    _edit_inputs(root, lambda d: d["fit"]["allowance"].__setitem__("value", 9))           # the yaw screen's own entry: unread here
    _edit_inputs(root, lambda d: d["gearless"]["categories"].__setitem__("source", ["another source"]))
    assert sp.inputs_hash(root) == h0
    for edit in (lambda d: d["gearless"]["repeated_peak"].__setitem__("value", "T_cont"), lambda d: d["gearless"]["thermal_swing"].__setitem__("value", "off"),
                 lambda d: d["gearless"]["categories"]["value"].append("quasi_direct_drive")):
        shutil.copyfile(ROOT / yc.INPUTS, root / yc.INPUTS)
        _edit_inputs(root, edit)
        assert sp.inputs_hash(root) != h0
    shutil.copyfile(ROOT / yc.INPUTS, root / yc.INPUTS)
    p = root / sp.INPUTS
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    doc["speed_rows"]["information"]["value"] = [[360, 540]]
    p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert sp.inputs_hash(root) != h0
    shutil.copyfile(ROOT / sp.INPUTS, p)
    dem = root / sp.DEMAND
    d = json.loads(dem.read_text(encoding="utf-8"))
    d["D3"]["kinematics"][0]["T_s"] *= 2.0                                                # a trial's duration weights the pooled RMS
    dem.write_text(json.dumps(d), encoding="utf-8")
    assert sp.inputs_hash(root) != h0


# ---- T6: price for the entries in each option's top three -------------------------------------------------------------------------------------------------

def _top_three_ids(tables):
    """The entries at or below each table's third-lowest worst u (ties kept): the brief's 'each option's top three'."""
    ids = set()
    for rows in tables.values():
        us = sorted(r["worst_u"] for r in rows if r.get("screened") and r.get("worst_u") is not None)
        ids |= {r["id"] for r in rows if r.get("screened") and r.get("worst_u") is not None and r["worst_u"] <= us[2]}
    return ids


def test_t6_every_entry_in_an_options_top_three_has_a_cited_price_and_every_row_carries_its_entrys():
    out = committed_packaging()
    fm = {f["id"]: f for f in (_fm(ROOT / rel) for rel in sp.catalog_files(ROOT))}
    top = _top_three_ids(out["screen"])
    assert top
    for e_id in sorted(top):
        p = fm[e_id].get("price_usd")
        assert p and p["value"] and p["currency"] == "USD" and p["source"].startswith("https://") and p["read"] == "2026-12-03", e_id
        jsonschema.validate(p, PRICE_SCHEMA)
    for rows in out["screen"].values():
        for r in rows:
            if r.get("screened"):
                assert r["price_usd"] == (fm[r["id"]].get("price_usd") or {}).get("value"), r["id"]
    for ax in ("pitch", "roll", "yaw"):
        for c in out["chest"][ax]["candidates"]:
            assert c["price_usd"] == (fm[c["id"]].get("price_usd") or {}).get("value"), c["id"]


def test_t6_a_price_edit_moves_the_hash_and_only_that_entrys_price(tmp_path):
    root = _pk_copy(tmp_path)
    h0 = sp.inputs_hash(root)
    stem = "cubemars-ake90-8-kv35"
    _front_edit(root, stem, lambda d: d["price_usd"].__setitem__("note", "an edited note"))
    h1 = sp.inputs_hash(root)
    assert h1 != h0                                                                        # the whole cited price is read, as yaw_concepts.py reads it
    _front_edit(root, stem, lambda d: d["price_usd"].__setitem__("value", 1.0))
    assert sp.inputs_hash(root) not in (h0, h1)
    e = sp.entry(root, f"catalog/actuators/{stem}.md")
    assert e["price_usd"] == 1.0 and e["mass_g"] == sp.entry(ROOT, f"catalog/actuators/{stem}.md")["mass_g"]




# ==== T7: the yaw brake (Amendment 1) ===================================================================================================================

SYN_BRAKE = {"id": "syn-brake", "name": "X brake", "type": "spring_applied", "hold_nm": 0.2, "voltage_v": 24.0, "power_w": 5.0, "od_mm": 30.0,
             "length_mm": 20.0, "mass_g": 80.0, "inertia_gcm2": 4.0, "max_speed_rpm": 6000.0, "price_usd": 120.0, "suspect_fields": []}


def _sh_concept():
    c = _screen([_motor("frameless_inrunner", T_cont=1.0, T_peak=3.0)])[0]
    assert c["S_H"]["basis"]["pass"]
    return c


def test_t7_the_hold_is_the_thermal_factor_times_the_static_hold_over_n_with_no_efficiency_credit():
    c = _sh_concept()                                                                   # N 30, eta 0.8; T_out_cont 3 N m (1.25 x 2.4)
    p = yc.brake_pairing(c, SYN_BRAKE, {"basis_loaded": ROW}, ["basis_loaded"], [], I_ARM)
    assert p["hold_at_motor_Nm"] == pytest.approx(3.0 / 30.0, abs=1e-12)                # not 3 / (30 x 0.8)
    assert p["u_hold"] == pytest.approx(0.1 / 0.2, abs=1e-4)
    weak = yc.brake_pairing(c, {**SYN_BRAKE, "hold_nm": 0.099}, {"basis_loaded": ROW}, ["basis_loaded"], [], I_ARM)
    assert weak["u_hold"] > 1.0 and not weak["fits"]


def test_t7_a_brake_fits_at_the_unused_length_and_the_box_diameter_and_not_a_tenth_of_a_millimetre_over():
    c = _sh_concept()                                                                   # box L 100: 40 + 40 + 8 leaves 12 mm
    assert c["unused_length_mm"] == pytest.approx(12.0)
    rows, names = {"basis_loaded": ROW}, ["basis_loaded"]
    at = yc.brake_pairing(c, {**SYN_BRAKE, "length_mm": 12.0, "od_mm": 30.0}, rows, names, [], I_ARM)
    assert at["fits"] and at["unused_length_mm"] == pytest.approx(0.0) and at["length_mm"] == pytest.approx(100.0)
    assert not yc.brake_pairing(c, {**SYN_BRAKE, "length_mm": 12.1}, rows, names, [], I_ARM)["fits"]
    assert not yc.brake_pairing(c, {**SYN_BRAKE, "length_mm": 12.0, "od_mm": 30.1}, rows, names, [], I_ARM)["fits"]
    fast = yc.brake_pairing(c, {**SYN_BRAKE, "length_mm": 12.0, "max_speed_rpm": 1.0}, rows, names, [], I_ARM)
    assert fast["fits"] and not fast["speed_ok"] and not fast["fits_and_speed_ok"]   # the speed is reported beside the brief's two checks


def test_t7_mass_price_and_reflected_inertia_add_the_brakes():
    c = _sh_concept()
    p = yc.brake_pairing(c, SYN_BRAKE, {"basis_loaded": ROW}, ["basis_loaded"], [], I_ARM)
    assert p["mass_g"] == pytest.approx(c["mass_g"] + 80.0)
    assert p["price"]["parts"]["brake"]["price_usd"] == 120.0 and p["price"]["missing"] == ["motor", "reducer"]   # the synthetic parts have no price
    assert p["price"]["total_usd"] == pytest.approx(c["price"]["total_usd"] + 120.0)
    assert p["reflected_inertia_kgm2"] == pytest.approx(c["reflected_inertia_kgm2"] + 30.0 ** 2 * 4.0e-7, abs=1e-6)
    none = yc.brake_pairing(c, {**SYN_BRAKE, "price_usd": None, "mass_g": None}, {"basis_loaded": ROW}, ["basis_loaded"], [], I_ARM)
    assert none["price"]["missing"] == ["motor", "reducer", "brake"] and none["mass_g"] is None and none["mass_note"]


def test_t7_the_committed_block_pairs_every_s_h_concept_with_every_brake_and_its_numbers_are_the_parts():
    out = committed()
    blk = out["brake"]
    cat = {b["id"]: b for b in blk["catalog"]}
    assert sorted(cat) == sorted(p.stem for p in (ROOT / "catalog" / "brakes").glob("*.yaml"))
    sh = [yc.concept_key(c) for c in out["concepts"] if c["S_H"]["basis"]["pass"]]
    assert [{k: c[k] for k in sh[0]} for c in blk["concepts"]] == sh and sh
    elbow = yc.get(ROOT, f"{yc.ELBOW_ROOM}#/rows")
    for c in blk["concepts"]:
        assert [p["brake"] for p in c["brakes"]] == list(cat)
        for p in c["brakes"]:
            b = cat[p["brake"]]
            assert p["length_mm"] == pytest.approx(c["length_mm"] + b["length_mm"], abs=0.01)
            assert p["unused_length_mm"] == pytest.approx(c["unused_length_mm"] - b["length_mm"], abs=0.01)
            assert p["fits"] == (p["u_hold"] <= 1.0 and b["od_mm"] <= c["box_D_mm"] and b["length_mm"] <= c["unused_length_mm"] + 1e-9)
            assert p["elbow_left"] == yc.elbow_left(elbow, p["lower_end_below_sjc_mm"])
            if b["mass_g"] is not None:
                assert p["mass_g"] == pytest.approx(c["mass_g"] + b["mass_g"], abs=0.1)
        assert c["brakes_that_fit"] == [p["brake"] for p in c["brakes"] if p["fits"]]
    assert blk["none_fits"] == [{k: c[k] for k in ("box_D_mm", "motor", "reducer", "ratio")} for c in blk["concepts"] if not c["brakes_that_fit"]]


def test_t7_a_read_brake_value_moves_the_hash_and_the_block_and_an_unread_note_does_not(tmp_path):
    root = _copy(tmp_path)
    h0 = yc.inputs_hash(root)
    stem = sorted(p.stem for p in (ROOT / "catalog" / "brakes").glob("*.yaml"))[0]
    p = root / "catalog" / "brakes" / f"{stem}.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    doc["notes"].append("an unread note")
    doc["holding_torque_nm"]["note"] = "an unread note"
    p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert yc.inputs_hash(root) == h0
    doc["holding_torque_nm"]["value"] = 0.01
    p.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    assert yc.inputs_hash(root) != h0
    blk = yc.build(root)["brake"]
    assert all(stem not in c["brakes_that_fit"] for c in blk["concepts"])               # 0.01 N m holds nothing here
    shutil.copyfile(ROOT / "catalog" / "brakes" / f"{stem}.yaml", p)
    assert yc.inputs_hash(root) == h0
    for edit in (lambda d: d["brake"]["hold"].__setitem__("value", "other"), lambda d: d["brake"]["fit"].__setitem__("value", "other")):
        _edit_inputs(root, edit)
        assert yc.inputs_hash(root) != h0
        shutil.copyfile(ROOT / yc.INPUTS, root / yc.INPUTS)


def test_t7_the_ri30_has_one_winding_in_the_catalog():
    """The brief's second half of T7: CubeMars lists no RI30 winding but KV260 (the RI30 page and the RI series pages, read 2026-12-03; memo 86).
    If an entry is added, this test fails and the 24 V screen of the new winding is due."""
    stems = sorted(p.stem for p in (ROOT / "catalog" / "actuators").glob("cubemars-ri30*.md"))
    assert stems == ["cubemars-ri30-kv260"]
