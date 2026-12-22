"""Shell and skin weighed from the ledger's wall (memo 146, audit 3 rank 1): the allowance names a density, never a copy of a ledger volume.
Synthetic fixture (tests/bodyplan_fixture.py) and the repo's own allowances."""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0, load, validate  # noqa: E402

LEDGER = "data/envelope/beta.yaml"


def set_skin(root, value):
    led = load._read_yaml(root / LEDGER)
    led.pop("skin_volume_l", None)
    if value is not None:
        led["skin_volume_l"] = value
    fx.write_yaml(root / LEDGER, led)


@pytest.fixture
def root(tmp_path):
    fx.make(tmp_path)
    alw = copy.deepcopy(fx.ALLOWANCES)
    skin = alw["segments"]["seg.beta"][0]
    del skin["mass_kg"]
    skin["wall_kg_per_l"] = 1.07
    fx.write_yaml(tmp_path / "bodyplan" / "allowances.yaml", alw)
    set_skin(tmp_path, 2.5)
    return tmp_path


def skin_row(root):
    d = level0.build_doc(load.load(root), None)
    assert d["problems"] == []
    return d["allowances"]["seg.beta"][0], d["inputs"]


def test_the_mass_is_the_wall_times_the_density(root):
    row, _ = skin_row(root)
    assert row["mass_kg"] == row["mass_each_kg"] == 0.535        # (2.5 - 2.0) l at 1.07 kg/l
    assert "(2.5 - 2.0) l at 1.07 kg/l" in row["source"]


def test_a_new_ledger_moves_the_mass_and_stales_the_board(root):
    _, before = skin_row(root)
    set_skin(root, 2.6)
    row, after = skin_row(root)
    assert row["mass_kg"] == 0.642 and before != after


@pytest.mark.parametrize("value", [None, "big", 2.0])
def test_a_missing_or_impossible_skin_volume_is_a_problem(root, value):
    set_skin(root, value)
    assert [(p.file, p.key) for p in validate.validate(load.load(root))] == [(LEDGER, "skin_volume_l")]


def test_mass_and_wall_density_together_fail_and_so_does_neither(root):
    for change in ({"mass_kg": 0.5}, {"wall_kg_per_l": None}):
        alw = load._read_yaml(root / "bodyplan" / "allowances.yaml")
        t = alw["segments"]["seg.beta"][0]
        t.update(change)
        if t["wall_kg_per_l"] is None:
            del t["wall_kg_per_l"]
        fx.write_yaml(root / "bodyplan" / "allowances.yaml", alw)
        assert any("seg.beta/0" in p.key for p in validate.validate(load.load(root))), change
        fx.write_yaml(root / "bodyplan" / "allowances.yaml", {**alw, "segments": {**alw["segments"], "seg.beta": [
            {"id": "skin", "name": "Beta skin", "volume_l": 0.0, "wall_kg_per_l": 1.07, "confidence": "estimate", "source": "fixture"}]}})


def test_the_repos_limb_and_head_skins_are_computed():
    segs = load.load(ROOT).allowances.data["segments"]
    for seg in ("head_neck", "upper_arm", "forearm", "hand", "thigh", "shank", "foot"):
        skin = next(t for t in segs[f"seg.{seg}"] if t["id"] == "shell-skin")
        assert "mass_kg" not in skin and skin["wall_kg_per_l"] == 1.07, seg
