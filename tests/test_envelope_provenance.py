"""The `inputs` banner key of the envelope's report files (CONVENTIONS section 4; Heimdall audits 1 to 5, memo 135): tools/envelope/provenance.py
and the committed column_result.json, trunk_offsets.json and hip_registration.json. Offline, no cache needed."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import makehuman_attribution as A  # noqa: E402
import makehuman_v2 as V2  # noqa: E402
from envelope import column, gates, offsets, provenance  # noqa: E402

ENV = ROOT / "data" / "envelope"
BUILT = "data/envelope/cache/{}.npz"
TARGETS = "data/makehuman/cache/targets/"      # gitignored; every target is pinned by sha256 in the manifest
PINS = json.loads((ROOT / "data/makehuman/mhm_sources.json").read_text(encoding="utf-8"))["files"]


def _v2_targets() -> set:
    """The target files the v1 and v2 sliders give a weight, from the manifest's names alone (no target file is needed)."""
    used = set()
    for mhm in (A.read_mhm(V2.V1_MHM), A.read_mhm_text(V2.v2_mhm_text(V2.V1_MHM.read_text()))):
        state = {**A.MACRO_DEFAULTS, **mhm}
        used |= set(A.target_weights(sorted(PINS), state, A.macro_values(state)))
    return {TARGETS + t for t in used}


REPORTS = {
    "column_result.json": {*provenance.REGISTRATION, provenance.MESH, column.SPINE},
    "trunk_offsets.json": {*offsets.READS, *(BUILT.format(n) for n in offsets.BODY_ORDER)},
    "hip_registration.json": {*provenance.REGISTRATION, provenance.MESH, *(BUILT.format(n) for n in ("thigh_R", "pelvis"))},
    "leg_R_trial.json": {*gates.READS, provenance.MESH, gates.BASE_OBJ},
    "v2_prediction.json": {*V2.READS, *_v2_targets()}}


def test_the_keys_name_each_file_and_each_built_body_and_never_an_absolute_path(tmp_path):
    (tmp_path / "r" / "a").mkdir(parents=True)
    (tmp_path / "r" / "a" / "x.csv").write_bytes(b"x")
    (tmp_path / "own.obj").write_bytes(b"o")
    k = provenance.keys(tmp_path / "r", ["a/x.csv", tmp_path / "own.obj"], {"pelvis": SimpleNamespace(meta={"inputs_sha256_12": "0" * 12})})
    assert set(k["input_files"]) == {"a/x.csv", "own.obj", BUILT.format("pelvis")} and k["inputs"] == provenance.digest(k["input_files"])
    (tmp_path / "r" / "a" / "x.csv").write_bytes(b"y")
    assert provenance.keys(tmp_path / "r", ["a/x.csv"])["inputs"] != provenance.digest({"a/x.csv": k["input_files"]["a/x.csv"]})


@pytest.mark.parametrize("name", sorted(REPORTS))
def test_a_committed_report_names_its_inputs_and_they_are_the_trees(name):
    """As tests/test_envelope_product_hashes.py holds the other envelope products: a changed input makes the report stale until it is rerun."""
    d = json.loads((ENV / name).read_text(encoding="utf-8"))
    assert d["generated_by"] and d["inputs"] == provenance.digest(d["input_files"]) and set(d["input_files"]) == REPORTS[name]
    for f, h in d["input_files"].items():
        if f.startswith("data/envelope/cache/"):
            led = yaml.safe_load((ENV / f"{Path(f).stem}.yaml").read_text(encoding="utf-8"))
            assert h == f"built from inputs {led['inputs_sha256_12']}", f
        elif f.startswith(TARGETS):
            assert h == PINS[f[len(TARGETS):]]["sha256"][:12], f
        else:
            assert h == provenance._sha12(ROOT / f), f


def test_the_column_result_quotes_the_spine_column_it_was_built_from():
    """It had not: committed with 3836b301d981 beside a spine column of 5598ec087255, the reserved cylinders the same (memo 135)."""
    d = json.loads((ENV / "column_result.json").read_text(encoding="utf-8"))
    assert d["spine_column"] == json.loads((ROOT / column.SPINE).read_text(encoding="utf-8"))["inputs"]
