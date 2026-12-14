"""
The thread's inputs read from a root directory: records, stamps, decision front matter, the snapshot and the model. Loading is plain parsing;
every judgement about the contents is build.py's. A Store can be edited in memory (`edited`), which is how the what-if works: nothing is
ever written back.

The model is read with xml.etree from sim/models/freyja.xml; this package must not import mujoco, so that it runs anywhere the roadmap does.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import jsonschema
import yaml

from . import addr

RECORDS_DIR = "thread/records"
STAMPS_DIR = "thread/stamps"
DECISIONS_DIR = "decisions"
REQUIREMENTS_DIR = "requirements"  # requirement/1 records, one file per id (CONVENTIONS section 8; memo 120)
SNAPSHOT_PATH = "params/snapshot.csv"
MODEL_PATH = "sim/models/freyja.xml"
SCHEMA_DIR = Path(__file__).resolve().parents[2] / "docs" / "schemas"  # the schemas ship with the library, not with a fixture root

_YAML_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)  # the C loader is several times faster; same results

DECISION_README = "README.md"  # the one Markdown file under decisions/ that is not a decision
DECISION_FILE = re.compile(r"([0-9]{4})-.*\.md")
DECISION_STATUS = re.compile(r"proposed|accepted|superseded-by: adr-[0-9]{4}")
FRONT_MATTER_OPEN = re.compile(r"---[ \t]*\n")
FRONT_MATTER = re.compile(r"---[ \t]*\n(.*?)^---[ \t]*$(.*)", re.DOTALL | re.MULTILINE)  # whole lines only: a table's |---| is not a delimiter
UNQUOTED_SUPERSEDED = re.compile(r"^status:[ \t]*superseded-by:", re.MULTILINE)


@dataclass(frozen=True)
class Issue:
    level: str  # error | warning
    code: str
    message: str
    ids: tuple = ()

    def to_dict(self) -> dict:
        return {"level": self.level, "code": self.code, "message": self.message, "ids": list(self.ids)}


def error(code, message, ids=()):
    return Issue("error", code, message, tuple(ids))


def warning(code, message, ids=()):
    return Issue("warning", code, message, tuple(ids))


_validators: dict = {}


def validator(name: str):
    if name not in _validators:
        schema = json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))
        _validators[name] = jsonschema.Draft202012Validator(schema)
    return _validators[name]


def schema_message(v, doc) -> str | None:
    """None when the document is valid, otherwise the best-matching schema error as one line."""
    err = jsonschema.exceptions.best_match(v.iter_errors(doc))
    if err is None:
        return None
    where = "/".join(str(p) for p in err.absolute_path)
    return f"{where + ': ' if where else ''}{err.message}"[:300]


def normalise(doc):
    """YAML timestamps and other non-JSON scalars become strings, so every document is plain JSON."""
    return json.loads(json.dumps(doc, default=str))


def csv_doc(text: str, rel: str) -> dict:
    """A tracked CSV as an address source (CONVENTIONS section 3): {first-column cell: {header: cell}}, every cell the string as written
    (no number parse, so a hash is the text's). Lines starting with `#` and empty lines are skipped; the first other line is the header.
    ValueError naming the file, and the key where there is one, when the file has no header, the header names a column twice, a row's
    width differs from the header's, or two rows share a first-column key."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    rows = list(csv.reader(lines))
    if not rows:
        raise ValueError(f"{rel}: no header row")
    header = rows[0]
    dup = sorted({h for h in header if header.count(h) > 1})
    if dup:
        raise ValueError(f"{rel}: the header names column {dup[0]!r} twice")
    doc = {}
    for r in rows[1:]:
        key = r[0]
        if len(r) != len(header):
            raise ValueError(f"{rel}: row {key!r} has {len(r)} cells against {len(header)} columns")
        if key in doc:
            raise ValueError(f"{rel}: duplicate first-column key {key!r}")
        doc[key] = dict(zip(header, r))
    return doc


ORIENTATION_ATTRS = ("quat", "euler", "axisangle", "xyaxes", "zaxis")  # MJCF's ways of rotating a body relative to its parent


def _vec(text: str, what: str) -> list:
    v = [float(x) for x in text.split()]
    if len(v) != 3:
        raise ET.ParseError(f"{what} has {len(v)} components, not 3")
    return v


def _floats(text: str, n: int):
    try:
        v = tuple(float(x) for x in text.split())
    except ValueError:
        return None
    return v if len(v) == n else None


@dataclass
class Model:
    bodies: dict  # body name -> parent body name (None under the world)
    hinges: dict  # hinge name -> body name
    sha: str
    axes: dict = field(default_factory=dict)  # hinge name -> its axis attribute in its body's frame, as written (MuJoCo's 0 0 1 when absent)
    anchors: dict = field(default_factory=dict)  # hinge name -> its pos attribute in its body's frame, m (0 0 0 when absent)
    rotated: set = field(default_factory=set)  # bodies that carry an orientation attribute (their frame is not their parent's at q = 0)
    defaults: bool = False  # the model has a <default> element, which could set a joint's axis or a body's orientation unseen here
    # Thread viewer brief 1, T17 (additive; read by tools/ui for the body poses and by nothing in the build):
    pos: dict = field(default_factory=dict)  # body name -> its pos attribute in its parent's frame, m, as written (0 0 0 when absent)
    quat: dict = field(default_factory=dict)  # body name -> its quat attribute (w x y z) as written (1 0 0 0 when absent or another form)
    orientation_forms: dict = field(default_factory=dict)  # body name -> the orientation attribute it carries; any but quat is not converted

    @classmethod
    def parse(cls, data: bytes) -> "Model":
        root = ET.fromstring(data)
        bodies, hinges, axes, anchors, rotated = {}, {}, {}, {}, set()
        pos, quat, forms = {}, {}, {}

        def walk(el, parent):
            for c in el:
                if c.tag == "body":
                    name = c.get("name")
                    bodies[name] = parent
                    pos[name] = _floats(c.get("pos", "0 0 0"), 3)  # None when malformed: these fields never change what the build accepts
                    quat[name] = _floats(c.get("quat", "1 0 0 0"), 4)
                    if any(c.get(a) is not None for a in ORIENTATION_ATTRS):
                        rotated.add(name)
                        forms[name] = next(a for a in ORIENTATION_ATTRS if c.get(a) is not None)
                    for j in c.findall("joint"):
                        if j.get("name") and j.get("type", "hinge") == "hinge":
                            hinges[j.get("name")] = name
                            axes[j.get("name")] = _vec(j.get("axis", "0 0 1"), f"the axis of {j.get('name')}")
                            anchors[j.get("name")] = _vec(j.get("pos", "0 0 0"), f"the pos of {j.get('name')}")
                    walk(c, name)

        world = root.find("worldbody")
        if world is not None:
            walk(world, None)
        return cls(bodies, hinges, hashlib.sha256(data).hexdigest()[:12], axes, anchors, rotated, root.find(".//default") is not None, pos, quat, forms)


@dataclass
class Store:
    root: Path
    records: dict = field(default_factory=dict)  # id -> authored record (plain JSON)
    files: dict = field(default_factory=dict)  # id -> repo-relative path
    issues: list = field(default_factory=list)
    snapshot: dict = field(default_factory=dict)  # key -> (value string as written, sheet_source)
    snapshot_sha: str = ""
    model: Model | None = None
    stamps: dict = field(default_factory=dict)  # work id -> [(stamp name, document)] sorted by name; documents that fail their schema are not here
    stamp_dirs: set = field(default_factory=set)
    decisions: list = field(default_factory=list)  # [{id, status, links, path}]
    decision_bodies: dict = field(default_factory=dict)  # decision id -> the text after its front matter (evidence checks clause labels in it)
    requirements: dict = field(default_factory=dict)  # req id -> authored requirement (plain JSON), as read; build.py checks it
    requirement_files: dict = field(default_factory=dict)  # req id -> repo-relative path

    def edited(self) -> "Store":
        """A deep copy for the in-memory what-if."""
        return copy.deepcopy(self)


def load(root) -> Store:
    root = Path(root)
    s = Store(root=root)
    _load_records(s)
    _load_snapshot(s)
    _load_model(s)
    _load_stamps(s)
    _load_decisions(s)
    _load_requirements(s)
    return s


def _load_records(s: Store):
    base = s.root / RECORDS_DIR
    if not base.is_dir():
        return
    paths = sorted((p for p in base.rglob("*.yaml") if p.is_file()), key=lambda p: (len(p.relative_to(base).parts), p.relative_to(base).as_posix()))
    for p in paths:
        rel = p.relative_to(s.root).as_posix()
        stem = p.stem
        try:
            doc = yaml.load(p.read_text(encoding="utf-8"), Loader=_YAML_LOADER)
        except (yaml.YAMLError, UnicodeDecodeError) as e:
            s.issues.append(error("schema", f"{rel}: not readable YAML: {str(e).splitlines()[0]}", (stem,)))
            continue
        if not isinstance(doc, dict):
            s.issues.append(error("schema", f"{rel}: a record is a YAML mapping", (stem,)))
            continue
        doc = normalise(doc)
        id = doc.get("id") if isinstance(doc.get("id"), str) else stem
        if id != stem:
            s.issues.append(error("filename-id", f"{rel}: the id {id!r} differs from the filename stem {stem!r}", (id,)))
        if id in s.records:
            s.issues.append(error("duplicate-id", f"{rel}: the id {id!r} is already used by {s.files[id]}", (id,)))
            continue
        s.records[id] = doc
        s.files[id] = rel


def _load_snapshot(s: Store):
    p = s.root / SNAPSHOT_PATH
    if not p.is_file():
        s.issues.append(error("input-missing", f"{SNAPSHOT_PATH} is missing (run `fy build`)", ()))
        return
    data = p.read_bytes()
    s.snapshot_sha = hashlib.sha256(data).hexdigest()[:12]
    for row in csv.DictReader(io.StringIO(data.decode("utf-8"), newline="")):
        s.snapshot[row["placeholder"]] = (row["value"], row["sheet_source"])


def _load_model(s: Store):
    p = s.root / MODEL_PATH
    if not p.is_file():
        s.issues.append(error("input-missing", f"{MODEL_PATH} is missing (run `fy build`)", ()))
        return
    try:
        s.model = Model.parse(p.read_bytes())
    except ET.ParseError as e:
        s.issues.append(error("input-missing", f"{MODEL_PATH} is not valid XML: {e}", ()))


def _load_stamps(s: Store):
    base = s.root / STAMPS_DIR
    if not base.is_dir():
        return
    v = validator("thread-stamp-1.schema.json")
    for d in sorted(x for x in base.iterdir() if x.is_dir()):
        work = d.name
        s.stamp_dirs.add(work)
        for p in sorted(d.glob("*.json")):
            rel = p.relative_to(s.root).as_posix()
            try:
                doc = json.loads(p.read_text(encoding="utf-8"))
            except (ValueError, UnicodeDecodeError) as e:
                s.issues.append(error("stamp-schema", f"{rel}: not readable JSON: {e}", (work,)))
                continue
            msg = schema_message(v, doc)
            if msg is None and doc["work"] != work:
                msg = f"work {doc['work']!r} differs from the directory {work!r}"
            if msg is None and doc["stamp"] != p.stem:
                msg = f"stamp {doc['stamp']!r} differs from the filename stem {p.stem!r}"
            if msg is not None:
                s.issues.append(error("stamp-schema", f"{rel}: {msg}", (work,)))
                continue
            s.stamps.setdefault(work, []).append((p.stem, doc))


def _load_decisions(s: Store):
    base = s.root / DECISIONS_DIR
    if not base.is_dir():
        return
    paths = {}  # decision id -> the file that holds it, kept even when that file then fails on its status
    for p in sorted(base.glob("*.md")):
        if p.name == DECISION_README:
            continue
        rel = p.relative_to(s.root).as_posix()
        name = DECISION_FILE.fullmatch(p.name)
        if name is None:
            s.issues.append(error("decision-front-matter", f"{rel}: the filename is not NNNN-<slug>.md", (p.stem,)))
            continue
        try:
            front, body = _read_decision(p)
            _check_decision(front, name.group(1), paths, rel)
        except ValueError as e:
            s.issues.append(error("decision-front-matter", f"{rel}: {e}", (p.stem,)))
            continue
        links = front.get("links") or []
        s.decisions.append({"id": front["id"], "status": front["status"], "links": [str(x) for x in links] if isinstance(links, list) else [], "path": rel})
        s.decision_bodies[front["id"]] = body


def _load_requirements(s: Store):
    """Every requirements/*.yaml as a plain-JSON mapping. A file that does not parse, is not a mapping, or whose id is not its filename
    stem is a `requirement-schema` error and is not loaded; the schema and every other rule are build.py's."""
    base = s.root / REQUIREMENTS_DIR
    if not base.is_dir():
        return
    for p in sorted(base.glob("*.yaml")):
        rel = p.relative_to(s.root).as_posix()
        try:
            doc = yaml.load(p.read_text(encoding="utf-8"), Loader=_YAML_LOADER)
        except (yaml.YAMLError, UnicodeDecodeError) as e:
            s.issues.append(error("requirement-schema", f"{rel}: not readable YAML: {str(e).splitlines()[0]}", (p.stem,)))
            continue
        if not isinstance(doc, dict):
            s.issues.append(error("requirement-schema", f"{rel}: a requirement is a YAML mapping", (p.stem,)))
            continue
        doc = normalise(doc)
        if doc.get("id") != p.stem:
            s.issues.append(error("requirement-schema", f"{rel}: the id {doc.get('id')!r} differs from the filename stem {p.stem!r}", (p.stem,)))
            continue
        s.requirements[p.stem] = doc
        s.requirement_files[p.stem] = rel


def _read_decision(p: Path) -> tuple:
    """(front matter mapping, body) of a decision file; ValueError with the reason when the file has none that can be read."""
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError as e:
        raise ValueError(f"not readable UTF-8: {e}") from None
    if FRONT_MATTER_OPEN.match(text) is None:
        raise ValueError("no front matter: the first line is not ---")
    m = FRONT_MATTER.match(text)
    if m is None:
        raise ValueError("unclosed front matter: no closing --- line")
    try:
        front = yaml.load(m.group(1), Loader=_YAML_LOADER)
    except (yaml.YAMLError, ValueError) as e:  # an impossible date raises ValueError from the loader, not a YAMLError
        hint = '; quote the status: status: "superseded-by: adr-NNNN"' if UNQUOTED_SUPERSEDED.search(m.group(1)) else ""
        raise ValueError(f"front matter is not readable YAML: {str(e).splitlines()[0]}{hint}") from None
    if not isinstance(front, dict):
        raise ValueError("front matter is not a mapping")
    return front, m.group(2)


def _check_decision(front: dict, number: str, paths: dict, rel: str):
    """The rules of CONVENTIONS section 8 on one front matter; ValueError with the first reason."""
    id = front.get("id")
    if not isinstance(id, str):
        raise ValueError("front matter has no string id")
    if id != f"adr-{number}":
        raise ValueError(f"the id {id!r} differs from adr-{number}, which the filename gives")
    if id in paths:
        raise ValueError(f"the id {id!r} is already used by {paths[id]}")
    paths[id] = rel
    status = front.get("status")
    if not isinstance(status, str) or DECISION_STATUS.fullmatch(status) is None:
        raise ValueError(f"the status {status!r} is not proposed, accepted or superseded-by: adr-NNNN")


def apply_edit(s: Store, address: str, value) -> None:
    """Edit a record or a snapshot value in place (on an `edited()` copy). ValueError when the source cannot be edited."""
    source, pointer = addr.parse(address)
    if source == "snapshot":
        toks = addr._tokens(pointer)
        if len(toks) != 1:
            raise ValueError("a snapshot edit names one key: snapshot#/<placeholder>=<value>")
        key = toks[0]
        if key not in s.snapshot:
            raise ValueError(f"the snapshot has no key {key!r}")
        s.snapshot[key] = (str(value), s.snapshot[key][1])
        s.snapshot_sha = addr.hash_value(s.snapshot)  # not the hash of a rebuilt file, but it moves with every edit, which is what banners need
        return
    if source in s.records:
        doc = s.records[source]
        if pointer == "":
            if not isinstance(value, dict):
                raise ValueError("an edit of a whole record needs a mapping")
            s.records[source] = normalise(value)
        else:
            addr.pointer_set(doc, pointer, normalise(value))
        return
    raise ValueError(f"cannot edit {address!r}: only thread records and snapshot values are editable (generated outputs are derived)")
