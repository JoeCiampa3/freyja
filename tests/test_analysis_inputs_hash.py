"""Address-level inputs hashes of the four `analysis/` scripts that read authored inputs, thread records or decision text by address
(upper-arm characterization brief, Amendment 3, T7g; memo 73 findings 1 and 2), and T7h's check that every `analysis/` output is current.

G-H1: for each script, an edit to an unread part of each file it reads by address (a comment, a `note` or `notes` field, another entry)
leaves its inputs hash where it was, and an edit to a value it reads moves it. A file read whole by design moves it on any edit. The tests
copy only the declared files into a temporary root, so they also show the hash reads nothing else. G-H3: the fall arc's backward family
reads lc.fall-hand-arm-backward's energy; the rebuild half needs data/envelope/cache/ (gitignored) and skips without it, saying so."""
import copy
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

from thread import addr  # noqa: E402
from thread import build as tb  # noqa: E402
from thread import inputs as ti  # noqa: E402


def _load(name):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, ROOT / "analysis" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


SCRIPTS = ("shoulder_room", "shoulder_fall_arc", "elbow_flexion_clearance", "fall_room", "yaw_room", "yaw_elbow_room", "yaw_concepts")   # yaw_*: the yaw concept brief's G-A4 and G-B4
OUTPUTS = {"shoulder_room": "data/shoulder/room.json", "shoulder_fall_arc": "data/shoulder/fall_arc.json",
           "elbow_flexion_clearance": "data/characterization/upper_arm_flexion_clearance.json", "fall_room": "data/falls/room.json",
           "shoulder_axis_search": "data/shoulder/axis_search.json", "shoulder_demand": "data/shoulder/demand.json",
           "shoulder_packaging": "data/shoulder/packaging.json", "yaw_room": "data/shoulder/yaw_room.json",
           "yaw_elbow_room": "data/shoulder/yaw_elbow_room.json", "yaw_concepts": "data/shoulder/yaw_concepts.json"}
CACHE = ROOT / "data" / "envelope" / "cache" / "thorax.npz"
BACKWARD = "thread/records/lc.fall-hand-arm-backward.yaml#/source/energy_j"


def mod(name):
    return _load(name)


def copy_root(tmp_path, m) -> Path:
    for rel in m.INPUTS_DECL.sources() + list(getattr(m, "TEXT_FILES", ())):
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, dst)
    return tmp_path


def h(m, root):
    return m.inputs_hash(root)


def address_sources(m) -> dict:
    out = {}
    for a in m.INPUTS_DECL.addresses:
        s, _ = addr.parse(a)
        out.setdefault(s, []).append(a)
    return out


def rel_of(source):
    return "params/snapshot.csv" if source == "snapshot" else source


# ---- the declaration -------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", SCRIPTS)
def test_every_declared_address_resolves_as_the_thread_resolves_it(name):
    m = mod(name)
    b = tb.build_root(ROOT)
    assert m.INPUTS_DECL.addresses, "no address declared"
    for a in m.INPUTS_DECL.addresses:
        ok, v = b.resolve(a)
        assert ok, a
        assert addr.hash_value(ti.resolve(ROOT, a)) == addr.hash_value(v) == b.address_hash(a), a


@pytest.mark.parametrize("name", SCRIPTS)
def test_every_repo_path_the_script_names_is_declared_or_is_its_output_or_cache(name):
    m = mod(name)
    text = (ROOT / "analysis" / f"{name}.py").read_text(encoding="utf-8")
    named = set(re.findall(r"\"((?:data|thread|decisions|params|sim|checks)/[^\"{}#]+\.(?:json|yaml|csv|obj|md|xml))", text))
    allowed = set(m.INPUTS_DECL.sources()) | set(getattr(m, "TEXT_FILES", ())) | {OUTPUTS[name]}
    allowed |= set(getattr(m, "NOT_READ", ()))
    stray = sorted(p for p in named if p not in allowed and not p.startswith("data/envelope/cache/") and "/map/" not in p)
    assert not stray, f"{name} names files that its declaration does not: {stray}"


def test_an_undeclared_read_raises():
    d = ti.Inputs(["data/characterization/inputs/upper_arm.yaml#/shell/value"], ["data/envelope/upper_arm_R.yaml"])
    assert d.get(ROOT, "data/characterization/inputs/upper_arm.yaml#/shell/value") == 5
    with pytest.raises(ti.UndeclaredRead):
        d.get(ROOT, "data/characterization/inputs/upper_arm.yaml#/shell")
    with pytest.raises(ti.UndeclaredRead):
        d.whole(ROOT, "data/envelope/forearm_R.yaml")
    assert ti.covers("x.yaml#/a", "x.yaml#/a/b") and not ti.covers("x.yaml#/a/b", "x.yaml#/a") and not ti.covers("x.yaml#/ab", "x.yaml#/a")


# ---- G-H1 ------------------------------------------------------------------------------------------------------------------------------------

def _rewrite(path: Path, fn):
    rel = path.as_posix()
    text = path.read_text(encoding="utf-8")
    if rel.endswith(".json"):
        doc = json.loads(text)
        fn(doc)
        path.write_text(json.dumps(doc, indent=1, sort_keys=True), encoding="utf-8")
    elif rel.endswith((".yaml", ".yml")):
        doc = yaml.safe_load(text)
        fn(doc)
        path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    else:
        raise AssertionError(rel)


def _sibling_note(doc, pointer):
    """The `note`, `notes` or `source` beside a read value, or above it, that no declared address covers."""
    toks = addr._tokens(pointer)
    for depth in range(len(toks) - 1, -1, -1):
        ok, parent = addr.pointer_get(doc, "".join("/" + t.replace("~", "~0").replace("/", "~1") for t in toks[:depth]))
        if ok and isinstance(parent, dict):
            for k in ("note", "notes"):
                if k in parent and k != toks[depth]:
                    return parent, k
    return None


@pytest.mark.parametrize("name", SCRIPTS)
def test_gh1_unread_edits_leave_the_hash_and_read_edits_move_it(tmp_path, name):
    m = mod(name)
    root = copy_root(tmp_path, m)
    h0 = h(m, root)
    assert h0 == h(m, ROOT), "the copied root does not hash as the repo: the hash reads a file it does not declare"
    srcs = address_sources(m)
    for source, addrs in sorted(srcs.items()):
        rel = rel_of(source)
        p = root / rel
        before = p.read_bytes()
        # a comment
        if rel.endswith((".yaml", ".yml", ".csv")):
            p.write_bytes(before + b"\n# an unread comment (G-H1)\n")
            assert h(m, root) == h0, f"{name}: a comment in {rel} moved the hash"
            p.write_bytes(before)
        # another entry
        if rel.endswith(".csv"):
            lines = before.decode("utf-8").splitlines(keepends=True)
            read_keys = {addr._tokens(addr.parse(a)[1])[0] for a in addrs}
            read_cells = {tuple(addr._tokens(addr.parse(a)[1])[:2]) for a in addrs}
            hdr = next(ln for ln in lines if ln.strip() and not ln.startswith("#")).rstrip("\n").split(",")
            data = [i for i, ln in enumerate(lines) if ln.strip() and not ln.startswith("#")][1:]   # the header is the first such line
            unread_rows = [i for i in data if lines[i].split(",")[0] not in read_keys]
            if unread_rows:                     # a row no address reads: its last cell
                k, c = max(unread_rows), len(hdr) - 1
            else:                               # every row is read (yaw_room's G-A1): a column of a read row that no address reads
                k, c = next((i, c) for i in reversed(data) for c in range(len(hdr) - 1, 0, -1) if (lines[i].split(",")[0], hdr[c]) not in read_cells)
            cells = lines[k].rstrip("\n").split(",")
            cells[c] = cells[c] + "1"
            lines[k] = ",".join(cells) + "\n"
            p.write_text("".join(lines), encoding="utf-8")
            assert h(m, root) == h0, f"{name}: editing row {cells[0]}, column {hdr[c]} of {rel} moved the hash"
            p.write_bytes(before)
        elif rel.endswith((".json", ".yaml", ".yml")):
            _rewrite(p, lambda d: d.__setitem__("zz_unread_entry_gh1", {"value": 1, "note": "G-H1"}))
            assert h(m, root) == h0, f"{name}: another entry in {rel} moved the hash"
            p.write_bytes(before)
            for a in addrs:
                doc = yaml.safe_load(before.decode("utf-8")) if not rel.endswith(".json") else json.loads(before)
                found = _sibling_note(doc, addr.parse(a)[1])
                if found is None:
                    continue
                if any(ti.covers(d, f"{source}#{_ptr_of(doc, found)}") for d in m.INPUTS_DECL.addresses):
                    continue

                def edit(d, a=a):
                    par, k = _sibling_note(d, addr.parse(a)[1])
                    par[k] = str(par[k]) + " (edited, G-H1)"
                _rewrite(p, edit)
                assert h(m, root) == h0, f"{name}: the note beside {a} moved the hash"
                p.write_bytes(before)
        # each read value
        for a in addrs:
            ptr = addr.parse(a)[1]
            if rel.endswith(".csv"):
                toks = addr._tokens(ptr)
                row, col = (toks[0], "value") if source == "snapshot" else toks[:2]     # the snapshot's address is its placeholder (CONVENTIONS section 3)
                lines = before.decode("utf-8").splitlines(keepends=True)
                hdr = next(ln for ln in lines if ln.strip() and not ln.startswith("#")).rstrip("\n").split(",")
                i = next(i for i, ln in enumerate(lines) if ln.split(",")[0] == row)
                cells = lines[i].rstrip("\n").split(",")
                cells[hdr.index(col)] += "9"
                lines[i] = ",".join(cells) + "\n"
                p.write_text("".join(lines), encoding="utf-8")
            else:
                def bump(d, ptr=ptr):
                    ok, v = addr.pointer_get(d, ptr)
                    assert ok, a
                    addr.pointer_set(d, ptr, _changed(v))
                _rewrite(p, bump)
            assert h(m, root) != h0, f"{name}: editing the read value {a} did not move the hash"
            p.write_bytes(before)
    for rel in m.INPUTS_DECL.files:
        p = root / rel
        before = p.read_bytes()
        p.write_bytes(before + b"\n")
        assert h(m, root) != h0, f"{name}: {rel} is read whole and an edit did not move the hash"
        p.write_bytes(before)
    assert h(m, root) == h0


def _ptr_of(doc, found):
    par, k = found

    def walk(node, path):
        if node is par:
            return path + "/" + k
        if isinstance(node, dict):
            for kk, v in node.items():
                r = walk(v, path + "/" + str(kk).replace("~", "~0").replace("/", "~1"))
                if r:
                    return r
        if isinstance(node, list):
            for i, v in enumerate(node):
                r = walk(v, path + f"/{i}")
                if r:
                    return r
        return None
    return walk(doc, "")


def _changed(v):
    if isinstance(v, bool):
        return not v
    if isinstance(v, (int, float)):
        return v + 1
    if isinstance(v, str):
        return v + "x"
    if isinstance(v, list):
        return v + [v[-1] if v else 0]
    if isinstance(v, dict):
        d = copy.deepcopy(v)
        d["zz_changed"] = 1
        return d
    raise AssertionError(type(v))


def test_gh1_fall_room_reads_only_its_rows_of_adr_0037(tmp_path):
    """fall_room reads adr-0037 by pattern (D3's stroke rows, D7's element and claim rows, the 2026-10-31 hand-and-arm strokes): a Revisions
    entry added elsewhere leaves the hash (the e986629 case, memo 73 finding 1), and a stroke row's number moves it."""
    fr = mod("fall_room")
    root = copy_root(tmp_path, fr)
    h0 = h(fr, root)
    p = root / "decisions/0037-fall-design-basis.md"
    text = p.read_text(encoding="utf-8")
    p.write_text(text + "\n- 2099-01-01: an unread Revisions entry (G-H1).\n", encoding="utf-8")
    assert h(fr, root) == h0
    m = re.search(r"^\| hip \|.*?\| (\d+) / (\d+) / (\d+) mm \|", text, re.M)
    p.write_text(text[:m.start(1)] + str(int(m.group(1)) + 1) + text[m.end(1):], encoding="utf-8")
    assert h(fr, root) != h0


# ---- G-H3 ------------------------------------------------------------------------------------------------------------------------------------

def test_gh3_the_backward_family_reads_the_backward_case():
    fa = mod("shoulder_fall_arc")
    assert fa.FAMILY_ENERGY["backward"] == BACKWARD
    assert fa.FAMILY_ENERGY["forward"] == fa.FAMILY_ENERGY["sideways"] == "thread/records/lc.fall-hand-arm.yaml#/source/energy_j"
    assert fa.FAMILY_ENERGY["lateral"] == "thread/records/lc.fall-shoulder-lateral.yaml#/source/energy_j"
    assert BACKWARD in fa.INPUTS_DECL.addresses
    committed = json.loads((ROOT / OUTPUTS["shoulder_fall_arc"]).read_text(encoding="utf-8"))
    assert committed["addresses"]["energy"]["hand_arm_backward"] == BACKWARD
    assert committed["addresses"]["energy_by_family"]["backward"] == "hand_arm_backward"
    assert {f: committed["addresses"]["energy"][k] for f, k in committed["addresses"]["energy_by_family"].items()} == fa.FAMILY_ENERGY


@pytest.mark.skipif(not CACHE.exists(), reason="data/envelope/cache/ is absent (gitignored): G-H3's rebuild half needs the thorax cache")
def test_gh3_editing_the_backward_energy_moves_only_the_backward_family(monkeypatch):
    fa = mod("shoulder_fall_arc")
    only = {"c": [25.0], "i": [0.0], "families": ["forward", "backward", "lateral"]}   # sideways reads forward's energy, as forward does
    base = fa.build(ROOT, only=only)
    real = fa.INPUTS_DECL.get

    def edited(root, address):
        v = real(root, address)
        return 2 * v if address == BACKWARD else v
    monkeypatch.setattr(fa.INPUTS_DECL, "get", edited)
    moved = fa.build(ROOT, only=only)
    rows0 = {(r["family"], r["deg"], r["state"]): r for r in base["rows"]}
    rows1 = {(r["family"], r["deg"], r["state"]): r for r in moved["rows"]}
    assert rows0.keys() == rows1.keys()
    changed = {k[0] for k in rows0 if rows0[k] != rows1[k]}
    assert changed == {"backward"}, changed
    assert moved["energy_j"]["hand_arm_backward"] == 2 * base["energy_j"]["hand_arm_backward"]
    assert {k: v for k, v in moved["energy_j"].items() if k != "hand_arm_backward"} == {k: v for k, v in base["energy_j"].items() if k != "hand_arm_backward"}


# ---- T7h: every analysis/ output current --------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(OUTPUTS))
def test_every_analysis_output_is_current_with_its_inputs(name):
    m = mod(name)
    committed = json.loads((ROOT / OUTPUTS[name]).read_text(encoding="utf-8"))
    assert committed["inputs"] == f"sha256:{m.inputs_hash(ROOT)}", f"{OUTPUTS[name]} is stale: rerun analysis/{name}.py"


# ---- T7h: the cap sentence ---------------------------------------------------------------------------------------------------------------

CAP_SENTENCE = "Its cap is 20 kN, set by adr-0025 D7(b), with its stroke in D7(c)."


@pytest.mark.parametrize("case", ["lc.fall-hand-arm", "lc.fall-shoulder-lateral"])
def test_t7h_the_case_notes_name_the_cap_and_no_longer_say_it_has_none(case):
    """Amendment 3, T7h (memo 73 finding 4): the notes name adr-0025 D7(b)'s cap; the old sentence is gone. The notes are read by no analysis/
    script, so every output stays current (test_every_analysis_output_is_current_with_its_inputs)."""
    rec = yaml.safe_load((ROOT / "thread" / "records" / f"{case}.yaml").read_text(encoding="utf-8"))
    notes = " ".join(rec["notes"].split())
    assert CAP_SENTENCE in notes and "has no cap yet" not in notes
    for name in SCRIPTS:
        m = mod(name)
        assert not any(ti.covers(a, f"thread/records/{case}.yaml#/notes") or ti.covers(a, f"{case}#/notes") for a in m.INPUTS_DECL.addresses), name
