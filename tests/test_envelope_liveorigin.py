"""
Pipeline guards brief 1, T1 (memo 91 finding 2): the three generators that rerun the envelope registration live check the caches and the hip
report they read against it.

`shoulder_room`, `shoulder_fall_arc` and `fall_room` rebuild the registration from `params/snapshot.csv` and read caches (and
`data/envelope/hip_registration.json`) built earlier. Comparing a cache's inputs hash with its ledger's passed while both were old, and
`fall_room` moved every station by 4.63 mm with nothing failing. The guard compares each cache's `origin_xyz`, and the hip report's
`origins_conformed_mm`, with the origin the live registration gives that segment (`envelope.liveorigin`). The mutation tests shift a cache
origin by the 4.63 mm the hip move was, laterally, and expect `StopAndAsk` from each generator. Those three need the envelope cache
(gitignored) and skip, saying so, without it.

    python -m pytest tests/test_envelope_liveorigin.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

from envelope import bodies, field, liveorigin, masses, trial  # noqa: E402
from envelope.sheet import StopAndAsk  # noqa: E402

CACHE = ROOT / "data" / "envelope" / "cache"
HIP = ROOT / "data" / "envelope" / "hip_registration.json"
SHIFT_MM = 4.63          # the hip move: adr-0039's HJC lateral 92.43 -> 87.8 mm
needs_cache = pytest.mark.skipif(not (CACHE / "thorax.npz").exists(), reason="no envelope cache in this clone (data/envelope/cache/ is gitignored)")


def load_generator(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def live():
    inp = trial.load_inputs(ROOT, ROOT / "data/makehuman/freyja-body-v3.obj")
    reg = trial.make_registration(inp, trial.find_features(inp), "chords")
    tm = bodies.trunk_map(inp, reg, masses.load_dumas_table1(ROOT))
    return liveorigin.live_origins(inp, reg, tm)


# ---- the helper ---------------------------------------------------------------------------------------------------


def test_the_live_registration_gives_an_origin_for_every_registration_dependent_segment(live):
    assert set(live) == {"pelvis", "abdomen", "thorax", "head_neck", "thigh_R", "shank_R", "foot_R", "upper_arm_R"}
    assert live["upper_arm_R"] == (0.0, 0.0, 0.0)
    assert live["thigh_R"][:2] == live["shank_R"][:2] == live["foot_R"][:2]      # the legs share the target x and y
    assert live["pelvis"][:2] == live["thorax"][:2]                               # the trunk bodies share the shear


def test_the_committed_hip_report_agrees_with_the_live_registration(live):
    """On main: a guard that fires here is a finding (the brief)."""
    o = json.loads(HIP.read_text(encoding="utf-8"))["origins_conformed_mm"]
    liveorigin.check("hip report", {"pelvis": o["pelvis"], "thigh_R": o["thigh"]}, live)


@needs_cache
def test_every_cache_on_disk_agrees_with_the_live_registration(live):
    """On main: a guard that fires here is a finding. The largest difference is printed on failure."""
    seen = 0
    for name in live:
        p = CACHE / f"{name}.npz"
        if p.exists():
            liveorigin.check(f"cache {name}", {name: field.Segment.load(p).meta["origin_xyz"]}, live)
            seen += 1
    assert seen >= 4


def test_a_difference_over_the_limit_stops_and_names_the_segment_both_vectors_and_the_difference(live):
    shifted = np.array(live["thorax"]) + [0.0, SHIFT_MM, 0.0]
    with pytest.raises(StopAndAsk) as e:
        liveorigin.check("test", {"thorax": shifted.tolist()}, live)
    msg = str(e.value)
    assert "thorax" in msg and "4.63" in msg and str(round(live["thorax"][1], 6)) in msg and str(round(float(shifted[1]), 6)) in msg and "1e-06" in msg


@pytest.mark.parametrize("axis", [0, 1, 2])
def test_the_limit_is_per_coordinate_and_1e_6_mm(live, axis):
    base = np.array(live["pelvis"])
    inside, outside = base.copy(), base.copy()
    inside[axis] += 0.9e-6
    outside[axis] += 1.1e-6
    liveorigin.check("test", {"pelvis": inside.tolist()}, live)
    with pytest.raises(StopAndAsk, match="pelvis"):
        liveorigin.check("test", {"pelvis": outside.tolist()}, live)


def test_rebuild_noise_is_far_below_the_limit(live):
    noisy = (np.array(live["thorax"]) + 1.1e-13).tolist()                       # memo 91 T1: fields within 1.1e-13 mm after the rebuild
    liveorigin.check("test", {"thorax": noisy}, live)


def test_an_unknown_segment_is_an_error_and_not_a_pass(live):
    with pytest.raises(StopAndAsk, match="no live origin"):
        liveorigin.check("test", {"nowhere": [0, 0, 0]}, live)


# ---- mutation tests: each generator stops on a cache or report built on another registration -------------------------------


def _shifted_load(monkeypatch, module, only):
    """`field.Segment.load` returning the real cache with its `origin_xyz` moved 4.63 mm laterally, for the cache file named `only`."""
    original = field.Segment.load

    def load(path, *a, **k):
        seg = original(path, *a, **k)
        if Path(path).stem == only:
            o = list(seg.meta["origin_xyz"])
            o[1] += SHIFT_MM
            seg.meta = {**seg.meta, "origin_xyz": o}
        return seg
    monkeypatch.setattr(module.field.Segment, "load", staticmethod(load))


@needs_cache
def test_mutation_shoulder_room_stops_on_a_thorax_cache_shifted_4_63_mm(monkeypatch):
    sr = load_generator("shoulder_room")
    _shifted_load(monkeypatch, sr, "thorax")
    with pytest.raises(StopAndAsk, match=r"shoulder_room: the thorax origin .*4\.63"):
        sr.build(ROOT)


@needs_cache
def test_mutation_shoulder_room_stops_on_an_arm_cache_whose_origin_moved(monkeypatch):
    sr = load_generator("shoulder_room")
    _shifted_load(monkeypatch, sr, "upper_arm_R")
    with pytest.raises(StopAndAsk, match=r"shoulder_room: the upper_arm_R origin .*4\.63"):
        sr.build(ROOT)


@needs_cache
def test_mutation_shoulder_fall_arc_stops_on_a_thorax_cache_shifted_4_63_mm(monkeypatch):
    fa = load_generator("shoulder_fall_arc")
    _shifted_load(monkeypatch, fa, "thorax")
    with pytest.raises(StopAndAsk, match=r"shoulder_room: the thorax origin .*4\.63"):
        fa.build(ROOT)


def test_mutation_fall_room_stops_on_a_hip_report_whose_pelvis_origin_is_shifted_4_63_mm(monkeypatch):
    fr = load_generator("fall_room")
    original = fr.INPUTS_DECL.get

    def get(root, address):
        value = original(root, address)
        if address.endswith("#/origins_conformed_mm"):
            value = {**value, "pelvis": [value["pelvis"][0], value["pelvis"][1] + SHIFT_MM, value["pelvis"][2]]}
        return value
    monkeypatch.setattr(fr.INPUTS_DECL, "get", get)
    with pytest.raises(StopAndAsk, match=r"fall_room: the pelvis origin .*4\.63"):
        fr.build(ROOT)


def test_mutation_fall_room_stops_on_a_hip_report_whose_thigh_origin_is_shifted_4_63_mm(monkeypatch):
    fr = load_generator("fall_room")
    original = fr.INPUTS_DECL.get

    def get(root, address):
        value = original(root, address)
        if address.endswith("#/origins_conformed_mm"):
            value = {**value, "thigh": [value["thigh"][0], value["thigh"][1] + SHIFT_MM, value["thigh"][2]]}
        return value
    monkeypatch.setattr(fr.INPUTS_DECL, "get", get)
    with pytest.raises(StopAndAsk, match=r"fall_room: the thigh_R origin .*4\.63"):
        fr.build(ROOT)
