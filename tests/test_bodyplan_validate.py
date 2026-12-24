"""tools/bodyplan validation (body plans brief 1, T1): the authored schemas, the loader, the segment-to-ledger function and
`fy bodyplan validate`, one test per rule, on the synthetic fixture under tmp_path (tests/bodyplan_fixture.py). Each broken fixture must
fail with a problem that names the file and the key (G1)."""
import copy
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import cli, load, validate  # noqa: E402


@pytest.fixture
def root(tmp_path):
    return fx.make(tmp_path)


def problems(root):
    return validate.validate(load.load(root))


def one(root, file_part, key_part):
    """The problems naming this file and key; asserts there is at least one."""
    got = problems(root)
    hits = [p for p in got if file_part in p.file and key_part in p.key]
    assert hits, f"no problem names {file_part} / {key_part}; got {[str(p) for p in got]}"
    return hits


def test_the_fixture_is_valid(root):
    assert [str(p) for p in problems(root)] == []


def test_cli_validate_exits_0_on_the_fixture_and_1_on_a_broken_one(root, capsys):
    assert cli.main(["validate", "--root", str(root)]) == 0
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    fo["status"] = "maybe"
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    assert cli.main(["validate", "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "bodyplan/fitouts/fo.alpha.a.yaml" in out and "status" in out


# ---- rule 1: schemas, ids, records

def test_a_schema_failure_names_the_file_and_the_key(root):
    data = copy.deepcopy(fx.SPLITS["sys.box"])
    data["splits"][0]["hosts"]["seg.alpha"][0]["confidence"] = "guess"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    one(root, "bodyplan/splits/sys.box.yaml", "splits/0/hosts/seg.alpha/0/confidence")


def test_a_tenant_with_both_primitive_and_volume_fails(root):
    data = copy.deepcopy(fx.ALLOWANCES)
    data["segments"]["seg.alpha"][0]["primitive"] = {"type": "box", "half": [1, 1, 1]}
    fx.write_yaml(root / "bodyplan" / "allowances.yaml", data)
    one(root, "bodyplan/allowances.yaml", "segments/seg.alpha/0")


def test_a_tenant_with_neither_primitive_nor_volume_fails(root):
    data = copy.deepcopy(fx.ALLOWANCES)
    del data["segments"]["seg.alpha"][0]["volume_l"]
    fx.write_yaml(root / "bodyplan" / "allowances.yaml", data)
    one(root, "bodyplan/allowances.yaml", "segments/seg.alpha/0")


def test_a_bad_policy_fails(root):
    fx.write_yaml(root / "bodyplan" / "policy.yaml", dict(fx.POLICY, fill_tight=0.7))
    one(root, "bodyplan/policy.yaml", "fill_tight")
    fx.write_yaml(root / "bodyplan" / "policy.yaml", dict(fx.POLICY, shell="five"))
    one(root, "bodyplan/policy.yaml", "shell")


def test_a_fitout_id_must_match_its_filename(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    (root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml").unlink()
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.other.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.other.yaml", "id")


def test_a_fitout_id_must_name_its_segment(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["segment"] = "seg.alpha"
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.beta.a.yaml", "id")


def test_a_split_set_subject_must_match_its_filename(root):
    data = copy.deepcopy(fx.SPLITS["sys.rod"])
    data["subject"] = "sys.stick"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", data)
    one(root, "bodyplan/splits/sys.rod.yaml", "subject")


def test_a_split_id_must_name_its_subject(root):
    data = copy.deepcopy(fx.SPLITS["sys.rod"])
    data["splits"][0]["id"] = "sp.stick.alpha"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", data)
    one(root, "bodyplan/splits/sys.rod.yaml", "splits/0/id")


def test_split_ids_are_unique_across_files(root):
    data = copy.deepcopy(fx.SPLITS["sys.box"])
    data["splits"].append(copy.deepcopy(data["splits"][0]))
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    one(root, "bodyplan/splits/sys.box.yaml", "splits/2/id")


def test_tenant_ids_are_unique_within_their_list(root):
    data = copy.deepcopy(fx.ALLOWANCES)
    data["segments"]["seg.alpha"].append(copy.deepcopy(data["segments"]["seg.alpha"][0]))
    fx.write_yaml(root / "bodyplan" / "allowances.yaml", data)
    one(root, "bodyplan/allowances.yaml", "segments/seg.alpha/1/id")


def test_a_fitout_segment_must_be_a_segment_record(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["segment"] = "seg.delta"
    fo["id"] = "fo.delta.a"
    (root / "bodyplan" / "fitouts" / "fo.beta.a.yaml").unlink()
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.delta.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.delta.a.yaml", "segment")


def test_a_joint_subject_must_be_a_joint_record(root):
    data = copy.deepcopy(fx.SPLITS["jnt.knuckle"])
    data["subject"] = "jnt.elbowish"
    for s in data["splits"]:
        s["id"] = s["id"].replace("knuckle", "elbowish")
    (root / "bodyplan" / "splits" / "jnt.knuckle.yaml").unlink()
    fx.write_yaml(root / "bodyplan" / "splits" / "jnt.elbowish.yaml", data)
    one(root, "bodyplan/splits/jnt.elbowish.yaml", "subject")


def test_drives_keys_must_be_the_records_hinges(root):
    data = copy.deepcopy(fx.SPLITS["jnt.knuckle"])
    data["splits"][0]["drives"] = {"knuckle_ie": "distal"}
    fx.write_yaml(root / "bodyplan" / "splits" / "jnt.knuckle.yaml", data)
    one(root, "bodyplan/splits/jnt.knuckle.yaml", "splits/0/drives/knuckle_ie")


def test_drives_values_are_checked(root):
    data = copy.deepcopy(fx.SPLITS["jnt.knuckle"])
    data["splits"][0]["drives"] = {"knuckle_fe": "sideways"}
    fx.write_yaml(root / "bodyplan" / "splits" / "jnt.knuckle.yaml", data)
    one(root, "bodyplan/splits/jnt.knuckle.yaml", "splits/0/drives/knuckle_fe")


def test_drives_on_a_system_subject_fail(root):
    data = copy.deepcopy(fx.SPLITS["sys.rod"])
    data["splits"][0]["drives"] = {"knuckle_fe": "distal"}
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", data)
    one(root, "bodyplan/splits/sys.rod.yaml", "splits/0/drives")


def test_a_retired_split_needs_a_reason(root):
    data = copy.deepcopy(fx.SPLITS["sys.rod"])
    data["splits"][0]["status"] = "retired"
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", data)
    one(root, "bodyplan/splits/sys.rod.yaml", "splits/0")


# ---- rule 2: every segment resolves to a ledger through one function

def test_the_segment_to_ledger_function(root):
    recs = load.load(root).records
    assert load.ledger_stem(recs["seg.alpha"]) == "alpha"
    assert load.ledger_stem(recs["seg.gamma"]) == "gamma_R"


def test_the_function_maps_the_real_repos_segments():
    recs = {p.stem: load._read_yaml(p) for p in (ROOT / "thread" / "records").glob("seg.*.yaml")}
    assert load.ledger_stem(recs["seg.thigh"]) == "thigh_R"
    assert load.ledger_stem(recs["seg.thorax"]) == "thorax"
    assert load.ledger_stem(recs["seg.head_neck"]) == "head_neck"
    for rid, rec in sorted(recs.items()):
        assert (ROOT / "data" / "envelope" / f"{load.ledger_stem(rec)}.yaml").is_file(), rid


def test_a_hosted_segment_with_no_ledger_fails(root):
    (root / "data" / "envelope" / "gamma_R.yaml").unlink()
    one(root, "bodyplan/splits/jnt.knuckle.yaml", "splits/0/hosts/seg.gamma")


def test_an_allowance_segment_with_no_ledger_fails(root):
    (root / "data" / "envelope" / "beta.yaml").unlink()
    one(root, "bodyplan/allowances.yaml", "segments/seg.beta")


def test_a_fitout_segment_with_no_ledger_fails(root):
    (root / "data" / "envelope" / "beta.yaml").unlink()
    one(root, "bodyplan/fitouts/fo.beta.a.yaml", "segment")


def test_a_ledger_without_the_policy_shell_fails(root):
    fx.write_yaml(root / "bodyplan" / "policy.yaml", dict(fx.POLICY, shell="t10"))
    one(root, "data/envelope/alpha.yaml", "inner_volume_l/t10")


# ---- rule 3: supports names every subject in play that involves the segment

def test_a_missing_subject_under_supports_fails(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    del fo["supports"]["sys.rod"]
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.a.yaml", "supports/sys.rod")


def test_an_empty_supports_list_is_allowed(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    fo["supports"]["sys.box"] = []
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    assert [str(p) for p in problems(root)] == []


def test_a_subject_that_does_not_involve_the_segment_need_not_be_listed(root):
    assert "jnt.knuckle" not in fx.FITOUTS["fo.beta.a"]["supports"]
    assert [str(p) for p in problems(root)] == []


# ---- rule 4: every split under supports exists, belongs to the subject and involves the segment

def test_an_unknown_split_under_supports_fails(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    fo["supports"]["sys.box"] = ["sp.box.gamma"]
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.a.yaml", "supports/sys.box/0")


def test_a_split_of_another_subject_under_supports_fails(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    fo["supports"]["sys.box"] = ["sp.rod.alpha"]
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.a.yaml", "supports/sys.box/0")


def test_a_split_that_does_not_involve_the_segment_fails(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    fo["supports"]["sys.box"] = ["sp.box.alpha", "sp.box.beta"]
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.a.yaml", "supports/sys.box/1")


def test_an_unknown_subject_under_supports_fails(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["supports"]["sys.ghost"] = []
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.beta.a.yaml", "supports/sys.ghost")


def test_a_file_that_does_not_parse_is_a_problem_not_a_crash(root):
    (root / "bodyplan" / "fitouts" / "fo.beta.a.yaml").write_text("id: [unclosed\n", encoding="utf-8")
    one(root, "bodyplan/fitouts/fo.beta.a.yaml", "")


def test_the_real_schemas_are_valid_json_schemas():
    import json
    import jsonschema
    for name in ("bodyplan-policy-1", "allowances-1", "split-set-1", "fitout-1"):
        schema = json.loads((ROOT / "docs" / "schemas" / f"{name}.schema.json").read_text(encoding="utf-8"))
        jsonschema.Draft202012Validator.check_schema(schema)


# ---- malformed inputs are problems, never crashes (the referee's review)

def test_hosts_that_are_not_a_mapping_are_a_problem(root):
    data = copy.deepcopy(fx.SPLITS["sys.box"])
    data["splits"][0]["hosts"] = ["seg.alpha"]
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    one(root, "bodyplan/splits/sys.box.yaml", "splits/0/hosts")


@pytest.mark.parametrize("value", [0.0, "ten"])
def test_a_usable_volume_that_is_not_a_positive_number_is_a_problem(root, value):
    fx.write_ledger(root, "alpha", "alpha", 10.0, 5.0, 200.0, 100.0, 60.0)
    led = load._read_yaml(root / "data" / "envelope" / "alpha.yaml")
    led["inner_volume_l"]["t5"] = value
    fx.write_yaml(root / "data" / "envelope" / "alpha.yaml", led)
    one(root, "data/envelope/alpha.yaml", "inner_volume_l/t5")


def test_a_section_table_with_no_rows_is_a_problem(root):
    (root / "data" / "envelope" / "beta_sections.csv").write_text("s_mm,hw_ant_mm,hw_post_mm,hw_left_mm,hw_right_mm\n", encoding="utf-8")
    one(root, "data/envelope/beta.yaml", "sections_csv")


def test_a_ledger_that_is_not_a_mapping_is_a_problem(root):
    (root / "data" / "envelope" / "beta.yaml").write_text("- 1\n- 2\n", encoding="utf-8")
    one(root, "data/envelope/beta.yaml", "sections_csv")


def test_a_date_in_a_record_does_not_break_the_inputs_hash(root):
    from bodyplan import level0
    rec = dict(fx.RECORDS["seg.alpha"], reviewed=__import__("datetime").date(2026, 12, 10))
    fx.write_yaml(root / "thread" / "records" / "seg.alpha.yaml", rec)
    assert len(level0.inputs_hash(load.load(root))) == 12


def test_a_fit_out_may_restate_only_its_own_segments_allowances(tmp_path):
    """Body plans brief 3: the allowance is not counted twice, and a wrong id is an error."""
    from bodyplan import level0
    root = fx.make(tmp_path)
    ids = lambda: {t["id"] for t in level0.contents(level0.build_doc(load.load(root), None), {"seg.alpha": "fo.alpha.a"}, {}, "seg.alpha")}
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    before = ids()
    fo.update(restates=["frame"], tenants=fo["tenants"] + [{"id": "own-frame", "name": "Its own frame", "volume_l": 0.7, "mass_kg": 0.6, "confidence": "estimate", "source": "fixture"}])
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    assert validate.validate(load.load(root)) == []
    assert ids() == before - {"frame"} | {"own-frame"} and "frame" in before
    fo["restates"] = ["skin"]
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", fo)
    one(root, "bodyplan/fitouts/fo.alpha.a.yaml", "restates/0")
