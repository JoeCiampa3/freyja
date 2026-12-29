"""
The characterization file (docs/briefs/ariadne/upper-arm-characterization-brief.md, Group F: T11 and gates G-F1 to G-F5, as amended by Amendment 4;
G-T3's second half). `fy characterize upper_arm` writes data/characterization/upper_arm.json from geometry() and loads() through one Reader, and
thread/records/work.upper-arm-characterization.yaml consumes exactly the addresses it resolves.

G-F4 as the brief writes it (`fy thread impact --edit ...` lists the work item) cannot hold: `--edit` refuses every source but records and the snapshot,
and an unstamped work item never changes status in a what-if (memo 76; Joe's ruling 2026-11-29). So it is shown two ways here: `fy thread impact
<address>` lists the work item for each row (and not for the thigh's mass), and a build with an in-memory stamp and the edit turns it from current
to stale (the CSV and inputs edits through an in-memory override of that file, since the what-if edits only records and the snapshot).

    python -m pytest tests/test_characterization_file.py
"""
import copy
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"), str(REPO / "sim" / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from characterization import cli, writer  # noqa: E402
from characterization.reader import Reader  # noqa: E402
from thread import addr, build  # noqa: E402
from thread import cli as thread_cli  # noqa: E402
from thread import store as st  # noqa: E402

WORK = "work.upper-arm-characterization"
FILE = REPO / "data" / "characterization" / "upper_arm.json"
HINGE = "thread/derived/jnt.elbow.json#/hinge_axes/elbow_right"
LATERAL = "lc.fall-shoulder-lateral"
# G-F4's rows: the snapshot, one CSV cell of the upper arm's sections, a case's energy, one T5 input, and (Amendment 4) the elbow's hinge axis.
G_F4 = ["snapshot#/forearm_right_mass", "data/envelope/upper_arm_R_sections.csv#/40.0/hw_lat_mm", "lc.fall-hand-arm#/source/energy_j",
        "data/characterization/inputs/upper_arm.yaml#/shell/value", HINGE]
NOT_CONSUMED = "snapshot#/thigh_right_mass"


@pytest.fixture(scope="module")
def made():
    rd = Reader(REPO)
    out = writer.characterize(rd, "upper_arm")
    out["consumes"] = rd.consumes
    return out


@pytest.fixture(scope="module")
def real():
    return build.build_root(REPO)


# ---- G-F1, G-F2 ----------------------------------------------------------------------------------------------------------------------------

def test_gf1_the_file_validates_against_the_schema_and_the_writers_rules(made):
    assert writer.errors(made["doc"]) == []


def test_gf1_the_committed_file_validates():
    assert writer.errors(json.loads(FILE.read_text(encoding="utf-8"))) == []


def test_gf2_two_builds_are_byte_identical(made):
    again = writer.characterize(Reader(REPO), "upper_arm")["doc"]
    assert writer.render(again) == writer.render(made["doc"])


def test_gf2_the_committed_file_equals_a_fresh_build(made):
    assert FILE.read_bytes() == writer.render(made["doc"]), "data/characterization/upper_arm.json is stale: run `python tools/fy characterize upper_arm`"


def test_the_file_has_no_timestamp_and_no_absolute_path(made):
    text = writer.render(made["doc"]).decode("utf-8")
    assert "C:" not in text and "\\\\" not in text and "/Users/" not in text
    assert made["doc"]["inputs"].startswith("sha256:") and len(made["doc"]["inputs"]) == len("sha256:") + 12


def test_the_inputs_banner_is_the_address_hashes_of_consumes(made, real):
    assert made["doc"]["inputs"] == "sha256:" + addr.hash_value({a: real.address_hash(a) for a in made["doc"]["consumes"]})


# ---- G-F3 ----------------------------------------------------------------------------------------------------------------------------------

def test_gf3_the_work_item_consumes_exactly_what_the_generator_resolves(made, real):
    rec = real.recs[WORK]
    assert rec["status"] == "proposed" and rec["of"] == "seg.upper_arm" and rec["mode"] == "assisted" and rec["output"] == "data/characterization/upper_arm.json"
    assert sorted(rec["consumes"]) == made["consumes"] == made["doc"]["consumes"]
    assert HINGE in rec["consumes"]
    assert not [a for a in rec["consumes"] if a.startswith(("sim/models/", "catalog/"))]


def test_gf3_the_recording_resolver_sees_every_read():
    """A resolver that records every address asked of the build, under Reader: what it saw is the file's consumes (no read bypasses Reader)."""
    b = build.build_root(REPO)
    seen = []
    orig = b.resolve

    def recording(a):
        seen.append(a)
        return orig(a)
    b.resolve = recording
    rd = Reader(REPO, build=b)
    doc = writer.characterize(rd, "upper_arm")["doc"]
    # every address the generator asked for resolved, so every one asked is consumed (the banner's address hashes ask the same set again)
    assert set(seen) == set(doc["consumes"]) == set(rd.consumes)


def test_no_read_of_the_model_remains_outside_reader():
    for p in sorted((REPO / "tools" / "characterization").glob("*.py")):
        text = p.read_text(encoding="utf-8")
        assert "freyja.xml" not in text and "ElementTree" not in text, p.name


# ---- the file's content (Amendment 4) ----------------------------------------------------------------------------------------------------

def _case(doc, case):
    return next(c for c in doc["load_cases"]["fall"] if c["case"] == case)


def test_the_lateral_case_carries_its_direction_family_with_gamma_0_governing_and_the_worst_named(made):
    fam = _case(made["doc"], LATERAL)["direction_family"]
    gov = [r for r in fam["rows"] if r["governs"]]
    assert len(gov) == 1 and gov[0]["gamma_deg"] == 0.0
    assert [r["gamma_deg"] for r in fam["rows"]] == [-15.0, 0.0, 15.0, 30.0, 45.0]
    assert fam["worst"]["gamma_deg"] == 45.0 and abs(fam["worst"]["moment_magnitude_nm"] - 805.68) < 0.05     # memo 172b: the contact 39.98 mm from the joint (34.21); memo 74: 643 N m at 45 degrees; 674.16 on the ledger rebuilt at k 1.054395 (memo 96c: the contact row is 2 mm below the joint station, was 4)
    #   635.76 at k 1.052736 (memo 104b: the joint station 38 -> 36, the contact row 4 mm below it again); 678.82 with the top authored at 38 (memo 106: the contact row 2 mm
    #   below the joint again, its skin depth 34.00 against 33.78 at memo 104, +0.65%, the moment +0.69%); 683.28 at k 1.051120 (memo 113b: the contact's skin depth
    #   34.21, so |M| = 34.21 x 21213.2 - 2 x 21213.2 N mm)
    assert "proximal structure" in fam["worst"]["note"] and "rating" in fam["worst"]["note"]
    for i, r in enumerate(fam["rows"]):
        assert r["source"] == f"data/shoulder/inputs/fall_arc.yaml#/directions/lateral/gamma/value/{i}" and r["source"] in made["consumes"]
    assert gov[0]["moment_nm"] == _case(made["doc"], LATERAL)["wrenches"]["shoulder"]["moment_nm"]


def test_the_wrench_notes_memo_74_put_in_the_report(made):
    lat = _case(made["doc"], LATERAL)["wrenches"]
    assert "proximal structure and the gimbal bypass" in lat["shoulder"]["note"] and "adr-0025 D6(e)" in lat["shoulder"]["note"]
    assert lat["elbow"]["force_n"] == [0.0, 0.0, 0.0] and "proximal of the elbow" in lat["elbow"]["note"]
    for case in ("lc.fall-hand-arm", "lc.fall-hand-arm-backward"):
        c = _case(made["doc"], case)
        assert "idealised" in c["wrenches"]["shoulder"] and "adr-0008 D6(h)" in c["wrenches"]["shoulder"]["idealised"]
        assert any("D6(h)" in o["quantity"] for o in c["open"])


def test_the_file_states_that_the_wrist_is_held_at_0(made):
    s = made["doc"]["frame"]["statement"]
    assert "wrist is held at 0" in s and "memo 74 finding 10" in s


def test_the_files_tie_notes_are_short(made):
    for itf in made["doc"]["interfaces"].values():
        for w in itf["wrenches"]:
            assert len(w.get("note", "")) < 400
    fz = next(w for w in made["doc"]["interfaces"]["elbow"]["wrenches"] if w["governs"] == "force_z")
    assert "others, from" in fz["note"]                                                  # memo 74 finding 12: 163 ties, now a count


def test_the_file_carries_no_actuator_and_nothing_under_catalog(made):
    text = writer.render(made["doc"]).decode("utf-8")
    assert "catalog/" not in text and "actuator" not in made["doc"]


# ---- G-F4, G-T3 ----------------------------------------------------------------------------------------------------------------------------

def _impact(address):
    lines = []
    assert thread_cli.main(["impact", address, "--root", str(REPO)], say=lines.append) == 0
    work_line = next(ln for ln in lines if ln.strip().startswith("work items"))
    return work_line


@pytest.mark.parametrize("address", sorted(G_F4))
def test_gf4_fy_thread_impact_lists_the_work_item(address):
    assert WORK in _impact(address)


def test_gf4_the_thighs_mass_does_not_list_it():
    assert WORK not in _impact(NOT_CONSUMED)


class _Edited(build.Build):
    """A build in which one tracked file's document is replaced in memory (the what-if edits only records and the snapshot)."""
    override: dict = {}

    def _file_doc(self, rel):
        if rel in self.override:
            return self.override[rel]
        return super()._file_doc(rel)


def _stamped(store, b):
    """The store with an in-memory baseline stamp of the work item at the current hashes (nothing written)."""
    s = store.edited()
    cons = [{"address": a, "hash": b.address_hash(a), "value": None} for a in b.recs[WORK]["consumes"]]
    s.stamps[WORK] = [("20991231-0000", {"schema": "thread-stamp/1", "work": WORK, "stamp": "20991231-0000", "consumes": cons, "note": "test", "pinned": False, "by": "test"})]
    return s


def _status_after(edit):
    s = st.load(REPO)
    s0 = _stamped(s, build.Build(s))
    assert build.Build(s0).work[WORK]["status"] == "current"
    e = s0.edited()
    _Edited.override = {}
    edit(e)
    return _Edited(e).work[WORK]


def _file_override(rel, mutate):
    def go(e):
        b = build.Build(e)
        doc = copy.deepcopy(b._file_doc(rel))
        mutate(doc)
        _Edited.override = {rel: doc}
    return go


EDITS = {
    "snapshot#/forearm_right_mass": lambda e: st.apply_edit(e, "snapshot#/forearm_right_mass", 0.9),
    "lc.fall-hand-arm#/source/energy_j": lambda e: st.apply_edit(e, "lc.fall-hand-arm#/source/energy_j", 431),
    "data/envelope/upper_arm_R_sections.csv#/40.0/hw_lat_mm": _file_override("data/envelope/upper_arm_R_sections.csv", lambda d: d["40.0"].update(hw_lat_mm="35.00")),
    "data/characterization/inputs/upper_arm.yaml#/shell/value": _file_override("data/characterization/inputs/upper_arm.yaml", lambda d: d["shell"].update(value=6)),
    HINGE: lambda e: setattr(e, "model", st.Model.parse((REPO / st.MODEL_PATH).read_text(encoding="utf-8").replace(
        'name="elbow_right" type="hinge" axis="0 -1 0"', 'name="elbow_right" type="hinge" axis="0 1 0"').encode("utf-8"))),
}


@pytest.mark.parametrize("address", sorted(EDITS))
def test_gf4_an_edit_at_each_row_turns_a_stamped_work_item_stale(address):
    w = _status_after(EDITS[address])
    assert w["status"] == "stale" and w["moved"]
    assert all(addr.overlaps(m["address"], address) for m in w["moved"]), [m["address"] for m in w["moved"]]


def test_gf4_an_edit_of_the_thighs_mass_leaves_it_current():
    assert _status_after(lambda e: st.apply_edit(e, NOT_CONSUMED, 8.0))["status"] == "current"


def test_gt3_a_flipped_elbow_axis_lists_the_work_item_in_its_impact():
    """G-T3's second half (T11): with the model's elbow axis flipped, the address's hash moves and the work item that consumes it goes stale."""
    w = _status_after(EDITS[HINGE])
    assert w["status"] == "stale" and w["moved"][0]["address"] == HINGE


# ---- the CLI and the thread ----------------------------------------------------------------------------------------------------------------

def test_the_dry_run_prints_a_summary_with_the_loads_and_writes_nothing(tmp_path):
    lines = []
    before = FILE.read_bytes()
    assert cli.main(["upper_arm", "--dry-run"], default_root=REPO, say=lines.append) == 0
    text = "\n".join(lines)
    assert "governing" in text and LATERAL in text and "gamma" in text and "consumes" in text
    assert FILE.read_bytes() == before


def test_gf5_the_thread_builds_with_no_errors_and_no_warnings(real):
    assert real.errors == [] and real.warnings == []
    # Stamped by Joe in daa628a. Whether its stamp is current today is the rework queue's to report, not this test's (memo 111): it goes
    # stale on every sheet propagation that moves an upper-arm address, until Joe restamps. Here: stamped, and stale only with addresses moved.
    w = real.work[WORK]
    assert w["status"] == "current" or (w["status"] == "stale" and w["moved"])
