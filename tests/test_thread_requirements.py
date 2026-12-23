"""
Requirement records (`requirements/<id>.yaml`, `requirement/1`; CONVENTIONS section 8; adr-0019 D5; memo 120): loaded and checked by the
thread build, listed in thread/STATUS.md, and read by the pre-commit guard. The repo's own records are checked at the end.

    python -m pytest tests/test_thread_requirements.py
"""
from pathlib import Path

import yaml
from thread_help import REPO, codes, make_root, write_record

from thread import build, readset

DECISION = "---\nid: adr-0901\nstatus: accepted\ndate: 2026-01-01\nlinks: []\n---\n## Decision\n\n**D1 One.** Text.\n"


def root_with(tmp_path):
    root = make_root(tmp_path / "r")
    (root / "decisions" / "0901-x.md").write_text(DECISION, encoding="utf-8")
    (root / "requirements").mkdir()
    (root / "requirements" / "README.md").write_text("Not a requirement.\n", encoding="utf-8")
    return root


def req(root, id="req.thigh.mass_max", stem=None, **changes):
    doc = {"schema": "requirement/1", "id": id, "segment": "seg.thigh", "kind": "mass", "statement": "The thigh weighs no more than its target.",
           "bound": "max", "address": "snapshot#/thigh_right_mass", "unit": "kg", "source": [{"record": "adr-0901", "clause": "D1"}],
           "rationale": "A test.", "verified_by": [], "status": "proposed"}
    for k, v in changes.items():
        if v is None:
            doc.pop(k, None)
        else:
            doc[k] = v
    p = Path(root) / "requirements" / f"{stem or id}.yaml"
    p.write_text(yaml.safe_dump(doc, sort_keys=True), encoding="utf-8", newline="\n")
    return p


def req_codes(root):
    return [c for c in codes(build.build_root(root).errors) if c.startswith("requirement")]


def test_a_valid_requirement_builds_clean_and_is_listed(tmp_path):
    root = root_with(tmp_path)
    req(root)
    b = build.build_root(root)
    assert b.errors == [], [(i.code, i.message) for i in b.errors]
    assert list(b.requirements) == ["req.thigh.mass_max"]
    status = b.outputs["thread/STATUS.md"].decode()
    assert "## Requirements" in status
    assert "req.thigh.mass_max" in status.split("## Requirements", 1)[1]


def test_no_requirements_directory_is_no_error(tmp_path):
    root = make_root(tmp_path / "r")
    b = build.build_root(root)
    assert b.errors == []
    assert b.requirements == {}


def test_a_typed_value_is_allowed(tmp_path):
    root = root_with(tmp_path)
    req(root, address=None, value=1.0, kind="stiffness", unit="mm", advisory=True)
    assert req_codes(root) == []


def test_value_and_address_together_fail(tmp_path):
    root = root_with(tmp_path)
    req(root, value=1.0)
    assert req_codes(root) == ["requirement-schema"]


def test_neither_value_nor_address_fails(tmp_path):
    root = root_with(tmp_path)
    req(root, address=None)
    assert req_codes(root) == ["requirement-schema"]


def test_an_address_that_does_not_resolve_fails(tmp_path):
    root = root_with(tmp_path)
    req(root, address="snapshot#/no_such_key")
    assert req_codes(root) == ["requirement-address"]


def test_the_filename_must_match_the_id(tmp_path):
    root = root_with(tmp_path)
    req(root, stem="req.thigh.other")
    assert req_codes(root) == ["requirement-schema"]


def test_the_segment_must_be_a_segment_record(tmp_path):
    root = root_with(tmp_path)
    req(root, segment="seg.nowhere")
    assert req_codes(root) == ["requirement-ref"]
    req(root, segment="seg.thigh", load_cases=["jnt.hip"])
    assert req_codes(root) == ["requirement-schema"]  # the schema wants lc. ids


def test_a_load_case_must_be_a_record(tmp_path):
    root = root_with(tmp_path)
    req(root, load_cases=["lc.missing"])
    assert req_codes(root) == ["requirement-ref"]
    write_record(root, id="lc.here", kind="load_case", source={"scenario": "stand_static"}, independent_source_required=False)
    req(root, load_cases=["lc.here"])
    assert req_codes(root) == []


def test_a_source_must_cite_a_decision_clause_that_exists(tmp_path):
    root = root_with(tmp_path)
    req(root, source=[{"record": "adr-0999", "clause": "D1"}])
    assert req_codes(root) == ["requirement-source"]
    req(root, source=[{"record": "adr-0901", "clause": "D7(a)"}])
    assert req_codes(root) == ["requirement-source"]
    req(root, source=[{"address": "snapshot#/no_such_key"}])
    assert req_codes(root) == ["requirement-source"]
    req(root, source=[{"address": "snapshot#/thigh_right_mass", "note": "the sheet's target"}])
    assert req_codes(root) == []


def test_the_status_listing_moves_when_a_requirement_does(tmp_path):
    root = root_with(tmp_path)
    req(root)
    before = build.build_root(root).input_hashes["thread/STATUS.md"]
    req(root, statement="Changed.")
    assert build.build_root(root).input_hashes["thread/STATUS.md"] != before


def test_the_guard_reads_the_requirements_directory():
    assert "requirements" in readset.FIXED_DIRS


# ---- the repo's own records ----------------------------------------------------------------

UPPER_ARM_KINDS = {"rom", "room", "mass", "interface", "strength", "fatigue", "stiffness"}


def test_the_repo_requirements_build_clean():
    b = build.build_root(REPO)
    assert [i for i in b.errors if i.code.startswith("requirement")] == []
    ua = {i: r for i, r in b.requirements.items() if r["segment"] == "seg.upper_arm"}
    assert {r["kind"] for r in ua.values()} == UPPER_ARM_KINDS
    assert len(ua) == 13
    assert all(r["status"] == "active" for r in ua.values())  # Joe made them active on 2026-12-15 (CLAUDE.md rule 2)


def test_no_upper_arm_requirement_types_a_value_the_characterization_holds():
    """Every load, room, range and interface value is an address into the characterization file; only decision-prose values are typed,
    and a typed one cites a decision clause for its value (the torque ceiling's 4, adr-0053 D1; memo 120b)."""
    b = build.build_root(REPO)
    for i, r in b.requirements.items():
        if r["segment"] == "seg.upper_arm" and r["kind"] in ("rom", "room", "interface", "strength", "fatigue"):
            if "value" in r:
                assert any("record" in c for c in r["source"]) and not isinstance(r["value"], list), i
            else:
                assert r["address"].startswith("data/characterization/upper_arm.json#"), i


def test_the_torque_ceiling_is_four_times_peak_demand():
    r = build.build_root(REPO).requirements["req.upper_arm.actuator_torque_ceiling"]
    assert r["value"] == 4.0 and r["kind"] == "strength" and {"record": "adr-0053", "clause": "D1"} in r["source"]
