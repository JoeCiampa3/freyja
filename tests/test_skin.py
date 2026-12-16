"""Body mesh brief 1, Part A: MakeHuman's rig weights (T1), the bone map (T2) and the skin file (T3). Offline."""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WEIGHTS = REPO / "data/makehuman/default_weights.mhw"
MANIFEST = REPO / "data/makehuman/mhm_sources.json"
BASE_VERTICES = 19158  # base.obj's vertex count: the 13,380 body vertices and MakeHuman's helper geometry


# -- T1: the weights


def test_weights_match_their_pin():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rec = man["rig_weights"]
    assert rec["repo_path"] == "makehuman/data/rigs/default_weights.mhw"
    assert rec["committed_as"] == "data/makehuman/default_weights.mhw"
    b = WEIGHTS.read_bytes()
    assert hashlib.sha256(b).hexdigest() == rec["sha256"] and len(b) == rec["bytes"]


def test_weights_parse_and_say_cc0():
    w = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    assert w["license"] == "CC0"
    assert "Data Collection AB" in w["copyright"]
    assert isinstance(w["weights"], dict) and len(w["weights"]) > 20


def test_conventions_call_the_weights_imported():
    import sys
    sys.path.insert(0, str(REPO))
    from tools.ui import repo
    rows = repo.kind_table((REPO / "CONVENTIONS.md").read_text(encoding="utf-8"))
    first = next(r for r in rows if any(repo.glob_match(p, "data/makehuman/default_weights.mhw") for p in r["patterns"]))
    assert first["kind"] == "imported"


def test_every_weight_names_a_base_obj_vertex_and_a_weight_in_0_1():
    w = json.loads(WEIGHTS.read_text(encoding="utf-8"))["weights"]
    for bone, pairs in w.items():
        for v, x in pairs:
            assert isinstance(v, int) and 0 <= v < BASE_VERTICES, (bone, v)
            assert 0.0 < x <= 1.0, (bone, v, x)
