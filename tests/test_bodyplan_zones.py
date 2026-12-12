"""Zones inside a segment (body plans brief 1b, memo 109): bodyplan/zones.yaml declares a segment's zones, each with its usable volume read
by address from an analysis output; a tenant may name a zone; level 0 reports each zone's fill beside the segment's and bands the plan by
the worst of them. On the synthetic fixture (tests/bodyplan_fixture.py), with a made-up zone source.

The fixture's alpha zones, by hand: core 4 l (/fits/a/core_t2_l with frame_mm 2), rim 5 l.
- fo.alpha.a + sp.box.alpha: box 4 l in core, rod 0.19635 l in rim, the knuckle units 2 x 0.5 l unzoned, the frame 1 l the wall.
  core 4 / 4 = 100 % (over; 125 % if the unzoned 1 l went there), rim 0.19635 / 5 = 3.927 % (23.927 %); the segment 61.963 % (clear) -> the
  plan is over.
"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0, load, render, validate  # noqa: E402

SOURCE = {"fits": {"a": {"core_t2_l": 4.0, "core_t3_l": 3.5, "rim_l": 5.0}, "b": {"core_t2_l": 0.0, "rim_l": 5.0}}}
ZONES = {"schema": "zones/1", "segments": {"seg.alpha": {
    "file": "data/zone_source.json", "params": {"rule": "a", "frame_mm": 2}, "walls": ["frame"],
    "zones": [{"id": "core", "name": "Core", "usable": "/fits/{rule}/core_t{frame_mm}_l"},
              {"id": "rim", "name": "Rim", "usable": "/fits/{rule}/rim_l"}]}}}


def with_zones(root, zones=ZONES, box_zone="core", rod_zone="rim"):
    (root / "data").mkdir(exist_ok=True)
    (root / "data" / "zone_source.json").write_text(json.dumps(SOURCE), encoding="utf-8")
    fx.write_yaml(root / "bodyplan" / "zones.yaml", zones)
    sp = json.loads(json.dumps(fx.SPLITS))
    if box_zone:
        sp["sys.box"]["splits"][0]["hosts"]["seg.alpha"][0]["zone"] = box_zone
    if rod_zone:
        sp["sys.rod"]["splits"][0]["hosts"]["seg.alpha"][0]["zone"] = rod_zone
    for subject, data in sp.items():
        fx.write_yaml(root / "bodyplan" / "splits" / f"{subject}.yaml", data)
    return root


@pytest.fixture
def root(tmp_path):
    return fx.make(tmp_path)


def problems(root):
    return [str(p) for p in validate.validate(load.load(root))]


def doc_of(root):
    return level0.build_doc(load.load(root), None)


def plan_by(doc, alpha, box):
    return next(p for p in doc["plans"] if p["fitouts"]["seg.alpha"] == alpha and p["splits"]["sys.box"] == box)


# ---- G1: nothing changes without zones

def test_g1_no_zones_file_adds_no_key_anywhere(root):
    doc = doc_of(root)
    text = level0.dumps(doc)
    assert '"zone' not in text and "unzoned" not in text
    assert "zone" not in render.status_md(doc).lower()


def test_g1_the_inputs_hash_ignores_an_absent_zones_file(root):
    h = level0.inputs_hash(load.load(root))
    with_zones(root)
    (root / "bodyplan" / "zones.yaml").unlink()
    for subject, data in fx.SPLITS.items():
        fx.write_yaml(root / "bodyplan" / "splits" / f"{subject}.yaml", data)
    assert level0.inputs_hash(load.load(root)) == h


# ---- validation (G3 and the zones file)

def test_the_zoned_fixture_is_valid(root):
    assert problems(with_zones(root)) == []


def test_g3_a_tenant_naming_an_undeclared_zone_fails(root):
    with_zones(root, box_zone="attic")
    assert problems(root) == ["bodyplan/splits/sys.box.yaml: splits/0/hosts/seg.alpha/0/zone: seg.alpha has no zone 'attic' "
                              "(bodyplan/zones.yaml declares core, rim)"]


def test_g3_a_zone_in_a_segment_without_zones_fails(root):
    with_zones(root)
    sp = json.loads(json.dumps(fx.SPLITS))
    sp["sys.box"]["splits"][1]["hosts"]["seg.beta"][0]["zone"] = "core"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", sp["sys.box"])
    assert problems(root) == ["bodyplan/splits/sys.box.yaml: splits/1/hosts/seg.beta/0/zone: seg.beta declares no zones in bodyplan/zones.yaml"]


def test_g3_also_without_a_zones_file(root):
    sp = json.loads(json.dumps(fx.SPLITS))
    sp["sys.box"]["splits"][0]["hosts"]["seg.alpha"][0]["zone"] = "core"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", sp["sys.box"])
    assert problems(root) == ["bodyplan/splits/sys.box.yaml: splits/0/hosts/seg.alpha/0/zone: seg.alpha declares no zones in bodyplan/zones.yaml"]


def test_zones_on_allowances_and_fitout_tenants_are_checked(root):
    with_zones(root)
    al = json.loads(json.dumps(fx.ALLOWANCES))
    al["segments"]["seg.alpha"][0]["zone"] = "nowhere"
    fx.write_yaml(root / "bodyplan" / "allowances.yaml", al)
    fo = json.loads(json.dumps(fx.FITOUTS["fo.alpha.b"]))
    fo["tenants"][0]["zone"] = "rim"
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.b.yaml", fo)
    assert problems(root) == ["bodyplan/allowances.yaml: segments/seg.alpha/0/zone: seg.alpha has no zone 'nowhere' "
                              "(bodyplan/zones.yaml declares core, rim)"]


@pytest.mark.parametrize("edit, want", [
    (lambda z: z["segments"]["seg.alpha"].update(file="data/missing.json"),
     "bodyplan/zones.yaml: segments/seg.alpha/file: data/missing.json does not exist"),
    (lambda z: z["segments"]["seg.alpha"]["zones"][1].update(usable="/fits/{rule}/attic_l"),
     "bodyplan/zones.yaml: segments/seg.alpha/zones/1/usable: /fits/a/attic_l is not in data/zone_source.json"),
    (lambda z: z["segments"]["seg.alpha"]["zones"][1].update(usable="/fits/{side}/rim_l"),
     "bodyplan/zones.yaml: segments/seg.alpha/zones/1/usable: names {side}, which params does not set"),
    (lambda z: z["segments"]["seg.alpha"]["params"].update(rule="b"),
     "bodyplan/zones.yaml: segments/seg.alpha/zones/0/usable: /fits/b/core_t2_l is 0.0, not a positive number"),
    (lambda z: z["segments"]["seg.alpha"].update(walls=["frame", "plate"]),
     "bodyplan/zones.yaml: segments/seg.alpha/walls/1: plate is not an allowance of seg.alpha in bodyplan/allowances.yaml"),
    (lambda z: z["segments"]["seg.alpha"]["zones"][1].update(id="core"),
     "bodyplan/zones.yaml: segments/seg.alpha/zones/1/id: zone id 'core' is used twice"),
    (lambda z: z["segments"].update({"seg.nowhere": z["segments"]["seg.alpha"]}),
     "bodyplan/zones.yaml: segments/seg.nowhere: seg.nowhere is not a segment record in thread/records/"),
])
def test_the_zones_file_is_checked(root, edit, want):
    z = json.loads(json.dumps(ZONES))
    edit(z)
    with_zones(root, zones=z)
    assert want in problems(root)


def test_a_zones_file_that_fails_its_schema_names_the_key(root):
    z = json.loads(json.dumps(ZONES))
    del z["segments"]["seg.alpha"]["zones"][0]["usable"]
    with_zones(root, zones=z)
    assert any(p.startswith("bodyplan/zones.yaml: segments/seg.alpha/zones/0:") and "usable" in p for p in problems(root))


# ---- level 0

def test_zone_fills_and_the_plan_band_by_hand(root):
    doc = doc_of(with_zones(root))
    assert doc["zones"]["seg.alpha"]["zones"]["core"] == {"name": "Core", "at": "/fits/a/core_t2_l", "usable_l": 4.0}
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    s = p["segments"]["seg.alpha"]
    assert s["band"] == "clear" and s["fill_pct"] == 61.963
    assert s["zones"]["core"] == {"volume_l": 4.0, "usable_l": 4.0, "fill_pct": 100.0, "band": "over", "fill_if_unzoned_pct": 125.0}
    assert s["zones"]["rim"]["fill_pct"] == 3.927 and s["zones"]["rim"]["band"] == "clear"
    assert s["zones"]["rim"]["fill_if_unzoned_pct"] == 23.927
    assert s["unzoned_l"] == 1.0
    assert p["band"] == "over"
    assert p["worst_zone"] == {"segment": "seg.alpha", "zone": "core", "fill_pct": 100.0}


def test_a_plan_without_the_zoned_tenant_stays_clear(root):
    doc = doc_of(with_zones(root))
    p = plan_by(doc, "fo.alpha.a", "sp.box.beta")
    assert p["segments"]["seg.alpha"]["zones"]["core"]["fill_pct"] == 0.0
    assert p["band"] == "clear"
    assert "zones" not in p["segments"]["seg.beta"]


def test_the_tenant_rows_carry_their_zone(root):
    doc = doc_of(with_zones(root))
    rows = doc["subjects"]["sys.box"]["splits"]["sp.box.alpha"]["hosts"]["seg.alpha"]
    assert rows[0]["zone"] == "core"
    assert "zone" not in doc["allowances"]["seg.alpha"][0]


def test_the_params_choose_the_address(root):
    z = json.loads(json.dumps(ZONES))
    z["segments"]["seg.alpha"]["params"]["frame_mm"] = 3
    doc = doc_of(with_zones(root, zones=z))
    assert doc["zones"]["seg.alpha"]["zones"]["core"]["usable_l"] == 3.5


def test_the_inputs_hash_moves_with_the_zones_file_and_the_value_it_reads(root):
    with_zones(root)
    h0 = level0.inputs_hash(load.load(root))
    src = dict(SOURCE, fits={"a": dict(SOURCE["fits"]["a"], rim_l=5.5), "b": SOURCE["fits"]["b"]})
    (root / "data" / "zone_source.json").write_text(json.dumps(src), encoding="utf-8")
    h1 = level0.inputs_hash(load.load(root))
    src["unread"] = 1
    (root / "data" / "zone_source.json").write_text(json.dumps(src), encoding="utf-8")
    assert h0 != h1 == level0.inputs_hash(load.load(root))


def test_the_board_shows_the_zones(root):
    doc = doc_of(with_zones(root))
    md = render.status_md(doc)
    assert "| Zone | Usable (l) | Tenants (l) | Fill | Band | If every unzoned tenant went here |" in md
    assert "| core | 4 | 0.0000 | 0.000 % | clear | 25.000 % |" in md          # the leader puts the box in beta
    assert "alpha core 100.000 % | over |" in md
    assert "Worst zone" in md


# ---- memo 109b: what a zone may hold, and zones that are filled solid rather than packed

def test_a_zone_says_what_it_may_hold(root):
    z = json.loads(json.dumps(ZONES))
    z["segments"]["seg.alpha"]["zones"][1]["use"] = "padding only"
    doc = doc_of(with_zones(root, zones=z))
    assert doc["zones"]["seg.alpha"]["zones"]["rim"]["use"] == "padding only"
    assert "use" not in doc["zones"]["seg.alpha"]["zones"]["core"]
    assert "padding only" in render.status_md(doc)


def test_an_unbanded_zone_is_clear_up_to_full_and_over_only_past_it(root):
    z = json.loads(json.dumps(ZONES))
    z["segments"]["seg.alpha"]["zones"][0]["banded"] = False          # core: the box fills it to 100 %
    doc = doc_of(with_zones(root, zones=z))
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    core = p["segments"]["seg.alpha"]["zones"]["core"]
    assert core["fill_pct"] == 100.0 and core["band"] == "clear" and core["banded"] is False
    assert p["band"] == "clear"
    z["segments"]["seg.alpha"]["params"]["frame_mm"] = 3             # 3.5 l: the 4 l box no longer fits at all
    doc = doc_of(with_zones(root, zones=z))
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    assert p["segments"]["seg.alpha"]["zones"]["core"]["band"] == "over" and p["band"] == "over"


def test_a_banded_zone_row_carries_no_banded_key(root):
    doc = doc_of(with_zones(root))
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    assert "banded" not in p["segments"]["seg.alpha"]["zones"]["core"]
