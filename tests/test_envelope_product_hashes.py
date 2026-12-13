"""
Pipeline guards brief 1, T6 (memo 91 finding 8): every tracked envelope product that records an inputs hash records the current one.

After `fy envelope build` the ledgers carry new `inputs_sha256_12` values, and nine products that embed them (the worked-example `.out`
files and the free ledgers) stayed stale with nothing failing. This test walks every tracked file under `data/envelope/` (the examples under
`data/envelope/examples/thigh_foreign/` included), finds each inputs hash it records, and compares it with what the tracked inputs give now.
It reads tracked files only, so it runs in a fresh clone with no caches, and it takes about a second.

What each family is compared with:
- a ledger (`<segment>.yaml`) and its sections table (`<segment>_sections.csv`): the ledger's own `inputs_sha256_12` field, which every
  other product is held to;
- a worked-example output (`.out`, "segment <name> (inputs X)"): that segment's ledger;
- a free ledger (`free/<segment>.yaml`; `corridor/free/<segment>.yaml` until memo 116): its own hash is `occupancy.inputs_hash` of the segment's ledger
  hash, the registry it was run with (and the mesh and pose files that registry names), the required margin and the union, recomputed here
  from the tracked ledger and registry;
- the gates products (`trunk_bodies.json`, `arm_bodies.json`: `fy envelope gates`' hash over the mesh, the snapshot and the ANSUR ratios;
  `trunk_registration.json`: the trunk run's): recomputed from the tracked mesh, snapshot, ratios, ruler and Dumas table;
- `trunk_joints.json` (`fy envelope trunk-joints`, record 0040): recomputed from the mesh, the Dumas table, the snapshot, its Monte Carlo
  settings and the model's lengths, as `tools/envelope/trunk_joints.py::run` hashes them;
- `sculpt_stance_statics.json` (`analysis/sculpt_stance_statics.py`): the sha256 of the model's bytes and `trunk_joints.json`'s bytes.
A file that records a hash this test has no rule for fails it, so a new product cannot sit outside the guard.

Only the gates products' hash is platform-dependent: `trial.inputs_hash` hashes the Ruler measures (`inp.ruler`) at full float precision,
and their last bits differ between Windows and Linux (on Linux it gives 1a6e49ffd768 where the Windows build recorded 5082ffd500dc, with the
same mesh, snapshot and ratios). The envelope is built on Windows (CLAUDE.md rule 8), so that family is compared only there; elsewhere it is
listed as checked and not compared. Every other family, `trunk_registration.json` included (its hash holds no full-precision float), gives
the same hash on both.

    python -m pytest tests/test_envelope_product_hashes.py
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import frames, masses, occupancy, registry, ruler, trial, trunk  # noqa: E402

SCOPE = "data/envelope/"
MESH = "data/makehuman/freyja-body-v3.obj"               # the mesh `fy envelope build` and `gates` default to
# What the recomputation reads besides data/envelope/: the snapshot, the ANSUR ratios, the mesh, the ruler's vertex lists.
INPUT_FILES = ("params/snapshot.csv", "data/ansur2/ratios.json", MESH, ruler.PATH, "sim/models/freyja.xml")
MODEL = "sim/models/freyja.xml"
TRUNK_JOINTS = f"{SCOPE}trunk_joints.json"
SCULPT_STATICS = f"{SCOPE}sculpt_stance_statics.json"
# The gates products' hash holds full-precision Ruler floats whose last bits differ across platforms (module docstring): compare it on Windows only.
GATES_COMPARED_HERE = sys.platform == "win32"

# Exempt by name, each with its reason (memo 91 finding 8). Neither records a ledger or cache hash.
EXEMPT = {
    "data/envelope/v2_check.json": "the historical v2 check (analysis/makehuman_v2_check.py): its numbers come from the sheet, were not regenerated in memo 91, "
                                   "and it records mesh file hashes only (base, v1, v2 OBJ), no ledger or cache hash",
    "sim/benchmarks/walk_reference.json": "pinned to the snapshot and model it was written on; `check.sim.walk_reference` (advisory) reproduces it while they are "
                                          "unchanged and reports for information once they change (CONVENTIONS section 6); refreshed only by `fy gait --write-baseline`",
}

BANNER = re.compile(r"inputs sha256:([0-9a-f]{12})")
FIELD = re.compile(r"^inputs_sha256_12: ([0-9a-f]{12})\s*$", re.M)
OUT = re.compile(r"^segment (\S+) \(inputs ([0-9a-f]{12})\)", re.M)


def tracked(root=REPO):
    out = subprocess.run(["git", "ls-files", "-z", "--", SCOPE.rstrip("/")], cwd=root, capture_output=True, check=True).stdout.decode("utf-8")
    return sorted(n for n in out.split("\0") if n and not n.endswith((".png", ".obj", ".stl")))


def text(root, rel):
    return (Path(root) / rel).read_text(encoding="utf-8")


def recorded(root, rel):
    """The inputs hash a committed product records (its `inputs sha256:` banner), read rather than pinned: it moves with every sheet change."""
    return re.search(r"inputs sha256:([0-9a-f]{12})", (Path(root) / rel).read_text(encoding="utf-8")).group(1)


def ledger_hashes(root, files):
    """{segment: inputs_sha256_12} of every ledger: a top-level `data/envelope/<segment>.yaml` that records one."""
    found = {}
    for rel in files:
        p = Path(rel)
        if p.parent.as_posix() + "/" == SCOPE and p.suffix == ".yaml":
            m = FIELD.search(text(root, rel))
            if m:
                found[p.stem] = m.group(1)
    return found


def gates_hash(root):
    """`fy envelope gates`' inputs hash (gates.py): the mesh, the snapshot, the ANSUR ratios and the trunk's SJC."""
    inp = trial.load_inputs(Path(root), Path(root) / MESH)
    return trial.inputs_hash(inp, {"knee": "chords", "voxel": trial.VOXEL_MM, "trunk": True, "hip": "section", "hip_ap_mm": 21.0, "sjc_mm": [round(v, 6) for v in inp.sheet.sjc_mm]})   # adr-0048 D1


def trunk_registration_hash(root):
    root = Path(root)
    inp = trial.load_inputs(root, root / MESH)
    return trunk._inputs_hash(inp, masses.load_dumas_table1(root), {"n": trunk.MC_N, "seed": trunk.MC_SEED})


def trunk_joints_hash(root):
    """The hash `tools/envelope/trunk_joints.py::run` writes: the mesh (rounded to 1e-4 mm), Dumas Table 1, the whole snapshot, and the Monte Carlo
    count and seed (read from the product, which records them) with the model's trunk lengths. Imported here, not at the top: the module arrives
    with `trunk_joints.json` (PR 84)."""
    import hashlib
    import json
    from envelope import offsets, register, trunk_joints
    root = Path(root)
    inp = trial.load_inputs(root, root / MESH)
    snap = register.sheet.read_snapshot(root / "params/snapshot.csv")
    mc = json.loads(text(root, TRUNK_JOINTS))["monte_carlo"]
    h = hashlib.sha256()
    h.update(np.round(inp.V, 4).tobytes())
    h.update(json.dumps(masses.load_dumas_table1(root), sort_keys=True).encode())
    h.update(json.dumps({k: snap[k] for k in sorted(snap)}, sort_keys=True, default=str).encode())
    h.update(json.dumps({"n": mc["n"], "seed": mc["seed"], "L": trunk_joints.model_lengths(offsets.load_model(root / MODEL)), "hip_ap_mm": 21.0}, sort_keys=True).encode())   # adr-0048 D1
    return h.hexdigest()[:12]


def sculpt_statics_hash(root):
    """The hash `analysis/sculpt_stance_statics.py` writes: the model's bytes and `trunk_joints.json`'s bytes."""
    import hashlib
    root = Path(root)
    return hashlib.sha256((root / MODEL).read_bytes() + (root / TRUNK_JOINTS).read_bytes()).hexdigest()[:12]


def free_hash(root, rel, led):
    """The hash `fy envelope free` writes, from the tracked ledger and registry (one segment, no union)."""
    root = Path(root)
    doc = yaml.safe_load(text(root, rel))
    seg = doc["segment"]
    if doc.get("union"):
        raise AssertionError(f"{rel}: a union free ledger needs the bodies' origins, which only the cache holds; give it a rule here")
    base = (root / rel).parent.parent
    reg = registry.find(base / "components" if (base / "components").is_dir() else base, seg)
    ledger = yaml.safe_load(text(root, f"{SCOPE}{seg}.yaml"))
    hjc_x = frames.hjc_x_in_pelvis_mm(root / "params/snapshot.csv")
    reg.frame_offset_mm = frames.model_to_segment_mm(seg, hjc_x, ledger["length_mm"]) if frames.is_trunk(seg) else (0.0, 0.0, 0.0)
    return occupancy.inputs_hash({seg: led[seg]}, [(reg, np.zeros(3))], doc["required_skin_margin_mm"], doc.get("union", []))


def check(root, files, gates_compared=GATES_COMPARED_HERE):
    """(checked, problems): checked is [(file, family, recorded hash)] for every hash a file records; problems are messages naming the file and both hashes.
    With `gates_compared` false (off Windows) the gates products are listed as checked and not compared (module docstring)."""
    root = Path(root)
    led = ledger_hashes(root, files)
    checked, problems = [], []

    def expect(rel, family, recorded, current, what):
        checked.append((rel, family, recorded))
        if current is not None and recorded != current:
            problems.append(f"{rel}: records inputs {recorded}, but {what} is {current}")

    gates = trunk_reg = None
    for rel in files:
        if rel in EXEMPT or not rel.endswith((".yaml", ".csv", ".json", ".out")):
            continue
        body = text(root, rel)
        p = Path(rel)
        banners, fields, outs = BANNER.findall(body), FIELD.findall(body), OUT.findall(body)
        if not (banners or fields or outs):
            continue
        top = p.parent.as_posix() + "/" == SCOPE
        stem = p.stem[:-len("_sections")] if p.stem.endswith("_sections") else p.stem
        if top and p.suffix in (".yaml", ".csv") and stem in led:
            for b in banners + fields:
                expect(rel, "ledger", b, led[stem], f"the ledger data/envelope/{stem}.yaml's inputs_sha256_12")
        elif p.suffix == ".out":
            for seg, h in outs:
                expect(rel, "worked-example output", h, led.get(seg, "(no such ledger)"), f"ledger data/envelope/{seg}.yaml's inputs_sha256_12")
        elif p.suffix == ".yaml" and p.parent.name == "free":
            cur = free_hash(root, rel, led)
            for h in banners + fields:
                expect(rel, "free ledger", h, cur, "the hash recomputed from the ledger, the registry and the arguments")
        elif rel in (f"{SCOPE}trunk_bodies.json", f"{SCOPE}arm_bodies.json"):
            gates = gates or (gates_hash(root) if gates_compared else None)
            for h in banners:
                expect(rel, "gates product", h, gates, "the hash recomputed from the mesh, the snapshot and the ANSUR ratios")
        elif rel == f"{SCOPE}trunk_registration.json":
            trunk_reg = trunk_reg or trunk_registration_hash(root)
            for h in banners:
                expect(rel, "trunk registration", h, trunk_reg, "the hash recomputed from the mesh, the snapshot, the ANSUR ratios and Dumas Table 1")
        elif rel == TRUNK_JOINTS:
            cur = trunk_joints_hash(root)
            for h in banners:
                expect(rel, "trunk joints", h, cur, "the hash recomputed from the mesh, Dumas Table 1, the snapshot, the Monte Carlo settings and the model's lengths")
        elif rel == SCULPT_STATICS:
            cur = sculpt_statics_hash(root)
            for h in banners:
                expect(rel, "sculpt stance statics", h, cur, f"the sha256 of {MODEL} and {TRUNK_JOINTS} as they are now")
        elif rel.startswith(f"{SCOPE}components/cad/"):
            continue  # `fy cad pull`'s companion: the hash is of the CAD sidecars (tests/test_envelope_cad_registry.py, tests/test_cad_*), not of a ledger or cache
        else:
            problems.append(f"{rel}: records an inputs hash ({', '.join(banners + fields + [h for _, h in outs])}) and this test has no rule for it: add one, or exempt it by name with its reason")
    return checked, problems


# ---- the tracked tree ---------------------------------------------------------------------------------------------


def test_every_tracked_envelope_product_records_the_current_inputs_hash():
    files = tracked()
    checked, problems = check(REPO, files)
    assert not problems, "\n".join(problems)
    families = {f for _, f, _ in checked}
    want = {"ledger", "worked-example output", "free ledger", "gates product", "trunk registration"}
    want |= {"trunk joints"} if TRUNK_JOINTS in files else set()
    want |= {"sculpt stance statics"} if SCULPT_STATICS in files else set()
    assert families == want, families
    assert len({rel for rel, _, _ in checked}) >= 32  # 32 files at memo 92


def test_off_windows_the_gates_products_are_listed_and_not_compared():
    """The one platform-dependent family (module docstring): turned off, a wrong gates hash is not a problem, and the products are still listed."""
    root = REPO
    files = [f"{SCOPE}trunk_bodies.json", f"{SCOPE}arm_bodies.json"]
    checked, problems = check(root, files, gates_compared=False)
    assert problems == [] and {rel for rel, f, _ in checked if f == "gates product"} == set(files)


def test_the_ledgers_the_products_are_held_to_are_the_ones_the_caches_were_built_from_when_a_cache_is_present():
    """Not part of the guard (a fresh clone has no cache): where a cache exists, its meta hash is its ledger's, as the generators assume."""
    from envelope import field
    led = ledger_hashes(REPO, tracked())
    seen = 0
    for seg, h in led.items():
        npz = REPO / "data" / "envelope" / "cache" / f"{seg}.npz"
        if npz.exists():
            assert field.Segment.load(npz).meta.get("inputs_sha256_12") == h, seg
            seen += 1
    if not seen:
        pytest.skip("no envelope cache in this clone")


def test_the_exempt_files_exist_and_are_named_with_a_reason():
    for rel, reason in EXEMPT.items():
        assert (REPO / rel).is_file() and len(reason) > 40, rel


# ---- mutation tests: break the input the guard protects, on a copy of the tracked files --------------------------------


@pytest.fixture()
def copy(tmp_path):
    files = tracked()
    for rel in [*files, *INPUT_FILES, masses.DUMAS_TABLE1_PATH, masses.PATH]:
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, dest)
    # registries name pose and mesh files beside them: copy every tracked file the registries sit with
    return tmp_path, files


def edit(root, rel, old, new, count=None):
    p = Path(root) / rel
    s = p.read_text(encoding="utf-8")
    assert old in s, (rel, old)
    p.write_text(s.replace(old, new) if count is None else s.replace(old, new, count), encoding="utf-8", newline="\n")


def test_the_copy_is_clean_before_any_mutation(copy):
    root, files = copy
    assert check(root, files)[1] == []


def test_mutation_a_rebuilt_ledger_leaves_its_outputs_and_free_ledgers_stale(copy):
    """The memo 91 case: `fy envelope build` writes new ledger hashes and the products that embed them are not regenerated."""
    root, files = copy
    old = ledger_hashes(root, files)["thigh_R"]
    for rel in (f"{SCOPE}thigh_R.yaml", f"{SCOPE}thigh_R_sections.csv"):
        edit(root, rel, old, "000000000000")
    _, problems = check(root, files)
    outs = [p for p in problems if ".out: records inputs" in p]
    assert len(outs) == 5 and all(old in p and "000000000000" in p and "thigh_R.yaml" in p for p in outs), problems
    frees = [p for p in problems if "/free/thigh_R.yaml: records inputs" in p]
    assert len(frees) == 4 and all("recomputed from the ledger, the registry and the arguments" in p for p in frees), problems  # banner and field of two free ledgers
    assert not [p for p in problems if p.startswith(f"{SCOPE}thigh_R")], problems  # the rewritten ledger and its table agree with each other


def test_mutation_a_sections_table_from_another_build_is_named(copy):
    root, files = copy
    old = ledger_hashes(root, files)["thorax"]
    edit(root, f"{SCOPE}thorax_sections.csv", old, "ffffffffffff", count=1)
    _, problems = check(root, files)
    assert problems == [f"{SCOPE}thorax_sections.csv: records inputs ffffffffffff, but the ledger data/envelope/thorax.yaml's inputs_sha256_12 is {old}"]


def test_mutation_a_registry_edit_or_a_changed_margin_makes_a_free_ledger_stale(copy):
    root, files = copy
    rec = recorded(root, f"{SCOPE}free/thigh_R.yaml")  # was corridor/free/thorax.yaml, retired with the corridor (memo 116)
    edit(root, f"{SCOPE}free/thigh_R.yaml", "required_skin_margin_mm: 0.0", "required_skin_margin_mm: 1.0")
    _, problems = check(root, files)
    assert len(problems) == 2 and all(p.startswith(f"{SCOPE}free/thigh_R.yaml: records inputs {rec}, but") for p in problems), problems


def test_mutation_a_changed_snapshot_makes_the_gates_products_stale(copy):
    """A sheet change moves the snapshot; the mesh and ledgers are untouched, but the gates products' hash covers the snapshot."""
    root, files = copy
    before = gates_hash(root)
    rec = recorded(root, f"{SCOPE}trunk_bodies.json")
    snap = (Path(root) / "params/snapshot.csv").read_text(encoding="utf-8")
    m = re.search(r"^thigh_right_pos_y,(-?[0-9.e-]+),", snap, re.M)
    edit(root, "params/snapshot.csv", m.group(0), f"thigh_right_pos_y,{float(m.group(1)) - 0.0046:.6g},")
    assert gates_hash(root) != before  # on every platform: the hash moves with the snapshot
    _, problems = check(root, files, gates_compared=True)
    names = {p.split(":")[0] for p in problems}
    # the trunk registration reads heights and the Dumas table, not the lateral offset; trunk_joints.json (when present) hashes the whole snapshot
    assert names == {f"{SCOPE}trunk_bodies.json", f"{SCOPE}arm_bodies.json"} | ({TRUNK_JOINTS} if TRUNK_JOINTS in files else set()), problems
    gates = [p for p in problems if not p.startswith(TRUNK_JOINTS)]
    assert all("recomputed from the mesh, the snapshot and the ANSUR ratios" in p and f"records inputs {rec}" in p for p in gates), problems


def test_mutation_a_changed_dumas_table_makes_the_trunk_registration_stale(copy):
    import json
    root, files = copy
    rec = recorded(root, f"{SCOPE}trunk_registration.json")
    path = Path(root) / masses.DUMAS_TABLE1_PATH
    table = json.loads(path.read_text(encoding="utf-8"))
    table["reference_length_mm"]["thorax"] += 1.0
    path.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
    _, problems = check(root, files)
    reg = [p for p in problems if not p.startswith(TRUNK_JOINTS)]   # trunk_joints.json (when present) hashes the Dumas table too
    assert len(reg) == 1 and reg[0].startswith(f"{SCOPE}trunk_registration.json: records inputs {rec}, but the hash recomputed from the mesh, the snapshot, "), problems
    assert len(problems) == 1 + (TRUNK_JOINTS in files), problems


def test_mutation_a_changed_dumas_table_makes_trunk_joints_stale_naming_both_hashes(copy):
    import json
    root, files = copy
    if TRUNK_JOINTS not in files:
        pytest.skip("no trunk_joints.json in this tree (it arrives with PR 84)")
    recorded = BANNER.search(text(root, TRUNK_JOINTS)).group(1)
    path = Path(root) / masses.DUMAS_TABLE1_PATH
    table = json.loads(path.read_text(encoding="utf-8"))
    table["reference_length_mm"]["thorax"] += 1.0
    path.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8", newline="\n")
    _, problems = check(root, files)
    tj = [p for p in problems if p.startswith(TRUNK_JOINTS)]
    assert len(tj) == 1 and f"records inputs {recorded}, but the hash recomputed from the mesh, Dumas Table 1" in tj[0], problems
    assert not [p for p in problems if p.startswith(SCULPT_STATICS)], problems  # the statics hash the product's bytes, which did not change


def test_mutation_a_rewritten_trunk_joints_file_makes_the_sculpt_statics_stale(copy):
    root, files = copy
    if SCULPT_STATICS not in files:
        pytest.skip("no sculpt_stance_statics.json in this tree (it arrives with PR 84)")
    recorded = BANNER.search(text(root, SCULPT_STATICS)).group(1)
    p = Path(root) / TRUNK_JOINTS
    p.write_bytes(p.read_bytes() + b"\n")
    _, problems = check(root, files)
    assert len(problems) == 1 and problems[0].startswith(f"{SCULPT_STATICS}: records inputs {recorded}, but the sha256 of {MODEL} and {TRUNK_JOINTS}"), problems


def test_a_product_with_a_hash_and_no_rule_fails_and_an_exempt_file_is_skipped(copy):
    root, files = copy
    new = f"{SCOPE}new_product.json"
    (Path(root) / new).write_text('{"inputs": "x (inputs sha256:123456789abc)"}\n', encoding="utf-8")
    _, problems = check(root, [*files, new])
    assert len(problems) == 1 and problems[0].startswith(f"{new}: records an inputs hash (123456789abc) and this test has no rule for it")
    check(root, [*files, *EXEMPT])  # the exempt names are skipped even when they are listed
