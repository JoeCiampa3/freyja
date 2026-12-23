"""The hand-fitting document's plan and its skin converter (cad/bodyplan_sandbox). Offline: nothing here talks to Fusion."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "cad" / "bodyplan_sandbox"


@pytest.fixture(scope="module")
def host():
    spec = importlib.util.spec_from_file_location("sandbox_run_fusion", DIR / "run_fusion.py")
    from cad import transport
    before = transport.ADDIN, transport.TIMEOUT_S
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    yield m
    transport.ADDIN, transport.TIMEOUT_S = before


@pytest.fixture(scope="module")
def plan():
    return json.loads((DIR / "plan.json").read_text(encoding="utf-8"))


def test_the_skin_converter_lands_v3_on_the_workbench_mesh(host, tmp_path):
    host.to_workbench(ROOT / "data/makehuman/freyja-body-v3.obj", tmp_path / "skin.obj")
    read = lambda p: [[float(x) for x in ln.split()[1:4]] for ln in p.read_text(encoding="utf-8").splitlines() if ln.startswith("v ")]    # noqa: E731
    a, b = read(tmp_path / "skin.obj"), read(host.SKIN)
    assert len(a) == len(b) == 13380
    assert max(abs(x - y) for p, q in zip(a, b) for x, y in zip(p, q)) < 0.02


def test_the_skin_converter_refuses_a_wrong_unit_and_helper_geometry(host, tmp_path):
    lines = (ROOT / "data/makehuman/freyja-body-v3.obj").read_text(encoding="utf-8").splitlines()
    (tmp_path / "cm.obj").write_text("\n".join("v " + " ".join(str(float(x) * 10) for x in ln.split()[1:4]) for ln in lines if ln.startswith("v ")), encoding="utf-8")
    (tmp_path / "helpers.obj").write_text("\n".join(lines + ["v 0 0 0"]), encoding="utf-8")
    for name, why in (("cm.obj", "decimetres"), ("helpers.obj", "helper geometry")):
        with pytest.raises(SystemExit, match=why):
            host.to_workbench(tmp_path / name, tmp_path / "out.obj")


def test_every_part_has_its_own_name_and_a_shelf_place_for_each_copy(plan):
    names = [p["name"] for p in plan["parts"]]
    assert len(set(names)) == len(names)
    assert all(len(p["at"]) == p["count"] for p in plan["parts"])
    assert all(p["name"].endswith(("~est", "~est shape")) == (p["confidence"] != "known") for p in plan["parts"])


def test_the_parts_stand_clear_of_the_body(plan, host):
    lo, hi, _ = host.bounds(host.SKIN)
    assert all(not lo[2] - 100 < at[2] < hi[2] + 100 for p in plan["parts"] for at in p["at"])


def test_the_joint_centres_are_the_workbenchs(plan):
    v = {r["name"]: r["value"] for r in json.loads((ROOT / "cad/workbench/params.json").read_text(encoding="utf-8"))["parameters"]}
    for name, key in (("Hip right", "hjc"), ("Shoulder right", "sjc"), ("Knee right", "kjc")):
        assert plan["joints"][name] == pytest.approx([v[f"{key}_{a}"] for a in "xyz"], abs=1e-3)
