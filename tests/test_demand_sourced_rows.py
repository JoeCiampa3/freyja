"""The arm speed source brief, Group B, T4 and G-B1: the sourced rows in data/shoulder/inputs/demand.yaml#/speed/family and data/shoulder/demand.json.

- The two sourced values typed into the family equal their closed forms from data/shoulder/sources/valevicius2019.yaml by address, to 1e-9 (R1 = row 132,
  R2 = row 132 + 2 x row 133; adr-0025 Amendments, 2026-12-02, second entry), and the [design] rows 180 to 720 stay in the family.
- G-B1: every row of demand.json at a speed the family held before T4 (180, 360, 540, 720) is byte-identical to the script's functions run on that old
  family alone, matched by key (a trial by family, start, speed, elbow and payload; a kinematics row by family, start and speed): the D1 speed rows,
  the D3 trials, kinematics, rms and samples, and the D4 rows keyed by speed. List positions and the `kin` index are not rows: they shift when a speed
  is inserted in the family's order. The pooled rms (`rms_Nm/all`, `D4/<j>/rms_swing_pooled_Nm`) pools every speed by definition and is not a row.
- The new rows exist and equal the script's closed form at their speed: D1 is linear in the speed; a stroke's duration is 1.875 x amplitude / speed;
  and each new trial's peaks equal a fresh Stroke at its speed."""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

if "shoulder_demand" in sys.modules:
    sd = sys.modules["shoulder_demand"]
else:
    SPEC = importlib.util.spec_from_file_location("shoulder_demand", ROOT / "analysis" / "shoulder_demand.py")
    sd = importlib.util.module_from_spec(SPEC)
    sys.modules["shoulder_demand"] = sd
    SPEC.loader.exec_module(sd)

from thread import inputs as ti  # noqa: E402

OLD = [180.0, 360.0, 540.0, 720.0]
NEW = [221.8, 331.8]
EXTRACT = "data/shoulder/sources/valevicius2019.yaml"


def _doc():
    return yaml.safe_load((ROOT / sd.INPUTS).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def out():
    return json.loads((ROOT / sd.OUT).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def ctx():
    return sd.Context.load(ROOT)


def _canon(x):
    return json.dumps(json.loads(json.dumps(x, default=sd._default)), sort_keys=True, separators=(",", ":"))


# ---- the inputs --------------------------------------------------------------------------------------------------------------------------------

def test_the_family_keeps_the_design_rows_and_adds_the_sourced_rows():
    fam = [float(v) for v in _doc()["speed"]["family"]["value"]]
    assert fam == sorted(fam)
    assert set(OLD) <= set(fam) and set(NEW) <= set(fam) and len(fam) == 6


def test_each_sourced_value_equals_its_closed_form_from_the_extract_by_address():
    srcs = [s for s in _doc()["speed"]["family"]["source"] if isinstance(s, dict)]
    by_speed = {float(s["speed_deg_s"]): s for s in srcs}
    assert set(by_speed) == set(NEW)
    for w, s in by_speed.items():
        assert s["record"] == "adr-0025" and "2026-12-02" in s["clause"]
        vals = [float(ti.resolve(ROOT, a)) for a in s["addresses"]]
        assert all(a.startswith(f"{EXTRACT}#/rows/") and a.endswith("/value") for a in s["addresses"])
        if s["rule"] == "mean":
            closed = vals[0]
        elif s["rule"] == "mean + 2 SD":
            closed = vals[0] + 2.0 * vals[1]
        else:
            raise AssertionError(s["rule"])
        assert abs(w - closed) <= 1e-9, (w, closed)
    r132 = ti.resolve(ROOT, f"{EXTRACT}#/rows/132")
    r133 = ti.resolve(ROOT, f"{EXTRACT}#/rows/133")
    assert r132["statistic"] == "mean of peaks" and r133["statistic"] == "SD"
    assert r132["dof"] == r133["dof"] and "flexion" in r132["dof"]


# ---- G-B1: the old rows ------------------------------------------------------------------------------------------------------------------------

def _trial_key(t):
    return (t["family"], t["start_deg"], t["omega_pk_deg_s"], t["elbow_deg"], t["payload"])


def _kin_key(k):
    return (k["family"], k["start_deg"], k["omega_pk_deg_s"])


@pytest.fixture(scope="module")
def old(ctx):
    rs = sd.required_set(ctx)
    d1o, _ = sd.d1(ctx, rs, OLD, [])
    d3o = sd.d3(ctx, OLD)
    return json.loads(json.dumps({"D1": d1o, "D3": d3o}, default=sd._default))


def test_gb1_the_d1_rows_at_the_old_speeds_are_byte_identical(out, old):
    new = {r["row"]: r for r in out["D1"]["joint_speed"]}
    for r in old["D1"]["joint_speed"]:
        assert _canon(new[r["row"]]) == _canon(r), r["row"]


def test_gb1_the_d3_trials_kinematics_rms_and_samples_at_the_old_speeds_are_byte_identical(out, old):
    o3, n3 = old["D3"], out["D3"]
    new_kin = {_kin_key(k): (i, k) for i, k in enumerate(n3["kinematics"])}
    for i, k in enumerate(o3["kinematics"]):
        j, nk = new_kin[_kin_key(k)]
        assert _canon({**k, "id": None}) == _canon({**nk, "id": None})
        assert _canon(o3["samples"]["kinematics"][i]) == _canon(out["samples"]["kinematics"][j])
    new_tr = {_trial_key(t): (i, t) for i, t in enumerate(n3["trials"])}
    assert len(new_tr) == len(n3["trials"])
    for i, t in enumerate(o3["trials"]):
        j, nt = new_tr[_trial_key(t)]
        assert _canon({**t, "kin": None}) == _canon({**nt, "kin": None})
        assert _canon(o3["samples"]["torque"][i]) == _canon(out["samples"]["torque"][j])
        assert _kin_key(o3["kinematics"][t["kin"]]) == _kin_key(n3["kinematics"][nt["kin"]])
    for key, v in o3["rms_Nm"].items():
        if key != "all":
            assert _canon(n3["rms_Nm"][key]) == _canon(v), key
    assert n3["starts_deg"] == o3["starts_deg"] and n3["elbow_deg"] == o3["elbow_deg"]


def test_gb1_the_d4_rows_at_the_old_speeds_are_byte_identical(out, old):
    for j in ("1", "2", "3"):
        row = out["D4"][j]
        for w, r in zip(OLD, old["D1"]["joint_speed"]):
            assert row["D1_peak_speed_rad_s"][f"{w:g}"] == r["per_axis_rad_s"][int(j) - 1]
            v, t = sd.governing(old["D3"]["trials"], j, "qdot_rad_s", lambda x, w=w: x["omega_pk_deg_s"] == w)
            assert _canon(row["D3_swing_peak_speed_rad_s"][f"{w:g}"]) == _canon({"value": v, "trial": t})
        for w in (360.0, 720.0):
            v, t = sd.governing(old["D3"]["trials"], j, "tau_Nm", lambda x, w=w: x["omega_pk_deg_s"] == w and x["payload"] == "design")
            assert row["swing_peak_1kg_Nm"][f"{w:g}"] == v and _canon(row["swing_trial"][f"{w:g}"]) == _canon(t)


# ---- the new rows ------------------------------------------------------------------------------------------------------------------------------

def test_the_new_rows_exist_and_equal_the_closed_form_at_their_speed(out, ctx):
    d1 = {r["omega_pk_deg_s"]: r for r in out["D1"]["joint_speed"]}
    base = d1[180.0]
    for w in NEW:
        r = d1[w]
        assert r["row"] == f"sourced {w:g} deg/s"
        for a, b in zip(r["per_axis_rad_s"], base["per_axis_rad_s"]):
            assert a == pytest.approx(b * w / 180.0, rel=1e-9)
        for j in ("1", "2", "3"):
            assert f"{w:g}" in out["D4"][j]["D1_peak_speed_rad_s"] and f"{w:g}" in out["D4"][j]["D3_swing_peak_speed_rad_s"]
        kins = [k for k in out["D3"]["kinematics"] if k["omega_pk_deg_s"] == w]
        assert len(kins) == len([k for k in out["D3"]["kinematics"] if k["omega_pk_deg_s"] == 180.0]) > 0
        for k in kins:
            assert k["T_s"] == pytest.approx(1.875 * math.radians(90.0) / math.radians(w), rel=1e-9)
        for p in ("design", "none"):
            assert f"{w:g}|{p}" in out["D3"]["rms_Nm"]
    trials = [t for t in out["D3"]["trials"] if t["omega_pk_deg_s"] in NEW]
    assert len(trials) == 2 * len([t for t in out["D3"]["trials"] if t["omega_pk_deg_s"] == 180.0])
    rng = np.random.default_rng(0)
    for i in rng.choice(len(trials), 12, replace=False):
        t = trials[int(i)]
        st = sd.Stroke(ctx, t["family"], t["start_deg"], 90.0, t["omega_pk_deg_s"])
        assert _canon(sd._peaks(st, st.tau(t["elbow_deg"], ctx.payload_kg[t["payload"]]))) == _canon(t["peaks"])
