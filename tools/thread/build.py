"""
The thread build: validate the records against the model and the snapshot, derive everything about each record, compute the work statuses,
and render the generated outputs in memory. `Build` never writes; `write_outputs` and `write_stamp` are the only writers.

Order matters. Validation first (errors stop generation); then the *core* documents, which hold everything derived except the work
statuses; then the work statuses, which resolve their addresses against the core documents (so an address into a generated output sees the
core build, never the file on disk and never a work status); then the final documents, which add the work statuses, and the outputs.

Names (`EXPECTED_SEGMENTS`, `BILATERAL` and the column lists) come from pre_processor by import, never as a copied list.
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from . import addr, edges, evidence, refs, render
from . import store as st
from .store import Issue, error, warning

MASS_EPS_KG = 1e-9  # a sum of decimal masses carries float round-off of this order; a claim above the target by less is not an over-claim
MASS_DIGITS = 6  # kg figures in the derived files are rounded to a milligram per million, so the files do not carry float noise
VALUE_BYTES = 2048  # a stamp keeps a value itself when its canonical JSON is at most this long (brief: Stamp)
COMMON = ("schema", "id", "kind", "status", "purpose", "notes", "superseded_by")
POLARITY_PATH = "checks/joint_polarity.yaml"  # each hinge's clinical sign: a probe point, the world axis it must move along and the sign (check.mjcf.joint_signs)
AXIS_UNIT_TOL = 1e-12  # an axis attribute whose norm differs from 1 by more is normalised and its residual reported (the brief's T10a)
PROBE_MIN_M = 1e-3  # the polarity file's rule: the probe must move by at least 1 mm along its axis, or the row says nothing (as tools/envelope/foreign)

REFS = {
    "part": (("housed_in", False, ("segment",)), ("acts_across", False, ("joint",)), ("reacts_into", False, ("segment",)),
             ("harness", True, ("harness_run",))),
    "interface": (("between", True, ("part", "segment")), ("carries_cut_of", False, ("joint",))),
    "harness_run": (("path", True, ("segment",)),),
    "load_case": (("zone_in", False, ("segment",)), ("contact_in", False, ("segment",))),
    "work_item": (("of", False, edges.KINDS),),
}

_pp = None


def pre_processor():
    """pre_processor, imported by path from the library's own repo (it imports numpy and nothing that reads the sheet)."""
    global _pp
    if _pp is None:
        scripts = str(Path(__file__).resolve().parents[2] / "sim" / "scripts")
        if scripts not in sys.path:
            sys.path.insert(0, scripts)
        import pre_processor as pp
        _pp = pp
    return _pp


def segment_columns():
    pp = pre_processor()
    return list(pp.BSIP_COLUMNS) + list(pp.POS_COLUMNS)


def segment_name(id: str) -> str:
    return id.split(".", 1)[1]


def is_bilateral_segment(id: str) -> bool:
    return segment_name(id) in pre_processor().BILATERAL


def _claim(pid: str, p: dict, counted: list, kg_at_address=None) -> dict:
    """A part's mass claim, with its arithmetic. `mass.kg` is the mass of one unit and `sides` gives one unit per side; `counted` is the
    sides whose units this budget counts. A mass given as `{address, source}` claims `kg_at_address`, the value the address resolved to, or
    nothing (0 kg, said in the arithmetic) when it did not resolve."""
    n = max(len(counted), 1)
    where = f"{pid} {' and '.join(counted)}" if counted else pid
    address = p["mass"].get("address")
    if address is None:
        kg = round(p["mass"]["kg"], MASS_DIGITS)
        return {"part": pid, "kg": kg, "sides": counted, "total_kg": round(kg * n, MASS_DIGITS), "arithmetic": f"{n} x {kg} kg, {where}"}
    if kg_at_address is None:
        return {"part": pid, "kg": 0.0, "sides": counted, "total_kg": 0.0, "address": address, "arithmetic": f"unresolved, claims 0 kg: {address}, {where}"}
    kg = round(kg_at_address, MASS_DIGITS)
    return {"part": pid, "kg": kg, "sides": counted, "total_kg": round(kg * n, MASS_DIGITS), "address": address,
            "arithmetic": f"{n} x {kg} kg, {where} (mass from {address})"}


def expand(base: str, names) -> tuple:
    """(bound names, missing names) for a binding: the name itself when the model has it, else both sides (all of which must exist)."""
    if base in names:
        return [base], []
    both = [f"{base}_left", f"{base}_right"]
    present = [n for n in both if n in names]
    return (present, [n for n in both if n not in names]) if present else ([], [base])


def keys_of(items):
    return [(i["id"] if isinstance(i, dict) else i) for i in items]


def _rotate(axis, angle, v):
    """Rodrigues: v rotated by `angle` (rad) about the unit vector `axis` (plain floats; this package imports no numpy)."""
    c, s = math.cos(angle), math.sin(angle)
    kx, ky, kz = axis
    cross = (ky * v[2] - kz * v[1], kz * v[0] - kx * v[2], kx * v[1] - ky * v[0])
    dot = kx * v[0] + ky * v[1] + kz * v[2]
    return [v[i] * c + cross[i] * s + axis[i] * dot * (1.0 - c) for i in range(3)]


def hinge_entry(model, hinge: str, polarity):
    """A hinge's `hinge_axes` entry and the reasons it is incomplete: its axis in its body's frame, normalised, and its clinical factor (+1 when a
    positive hinge angle is the polarity file's positive, -1 when it is the opposite), measured with the file's probe as tools/envelope/foreign
    measures it: the probe, a point in the body's frame, turned by the file's angle about the hinge's anchor, must move along the file's world axis.
    That reads the body frame as the world frame, which holds when neither the body nor any ancestor is rotated (no orientation attribute, no <default>)."""
    raw = model.axes[hinge]
    norm = math.sqrt(sum(x * x for x in raw))
    notes = []
    if norm == 0.0:
        return {"axis": None, "clinical_factor": None}, [("hinge-axis-norm", f"the model's axis of {hinge} is zero")]
    axis = [x / norm + 0.0 for x in raw]
    if abs(norm - 1.0) > AXIS_UNIT_TOL:
        notes.append(("hinge-axis-norm", f"the model's axis of {hinge} is {raw}, not unit: normalised, residual {abs(norm - 1.0):g}"))
    row = (polarity or {}).get("joints", {}).get(hinge) if isinstance(polarity, dict) else None
    factor = None
    if polarity is None:
        notes.append(("hinge-polarity", f"{hinge}: {POLARITY_PATH} is missing or unreadable, so its clinical factor is not measured"))
    elif row is None:
        notes.append(("hinge-polarity", f"{hinge}: {POLARITY_PATH} has no row for it, so its clinical factor is not measured"))
    else:
        body, chain = model.hinges[hinge], []
        while body is not None:
            chain.append(body)
            body = model.bodies.get(body)
        if model.defaults or any(b in model.rotated for b in chain):
            notes.append(("hinge-polarity", f"{hinge}: its body or an ancestor is rotated, or the model has <default> classes, so the probe cannot be read in "
                                            f"the world frame here; its clinical factor is not measured"))
        else:
            j, p = model.anchors[hinge], [float(x) for x in row["probe"]]
            moved = [a + b for a, b in zip(_rotate(axis, float(polarity["angle_rad"]), [p[i] - j[i] for i in range(3)]), j)]
            d = moved["xyz".index(row["axis"])] - p["xyz".index(row["axis"])]
            if abs(d) < PROBE_MIN_M:
                notes.append(("hinge-polarity", f"{hinge}: the polarity probe moves {d * 1000:.2f} mm along {row['axis']}, under the file's 1 mm; "
                                                f"its clinical factor is not measured"))
            else:
                factor = int(row["sign"]) * (1 if d > 0 else -1)
    return {"axis": axis, "clinical_factor": factor}, notes


class Build:
    def __init__(self, store: st.Store):
        self.store = store
        self.root = store.root
        self.issues: list = list(store.issues)
        self.known: set = set(store.records)  # every loaded id, schema-valid or not (so one bad record does not cascade)
        self.recs: dict = {}  # schema-valid records
        self.core: dict = {}
        self.docs: dict = {}
        self.work: dict = {}
        self.outputs: dict = {}
        self.sources: dict = {}  # output path -> set of addresses its content was built from
        self.input_hashes: dict = {}  # output path -> 12 hex
        self.graph_core = None
        self.sourcing: dict = {}  # load case id -> {sourcing, evidence: graded entries}
        self.requirements: dict = {}  # req id -> requirement that passed every check (memo 120)
        self._evidence_src: dict = {}  # load case id -> addresses its grading read
        self._row_cells: dict = {}  # the address standing for a cited literature row -> its cells
        self._literature: dict = {}  # file -> its qualifying rows, or None when it cannot be read
        self._file_cache: dict = {}
        self._file_errors: dict = {}  # a CSV source that does not parse -> why, naming the file and the key
        self._snapshot_doc = None
        self._stamp_docs = {st_path: doc for work, lst in store.stamps.items() for name, doc in lst
                            for st_path in [f"{st.STAMPS_DIR}/{work}/{name}.json"]}
        self._run()

    # ---- issues ---------------------------------------------------------------------------

    @property
    def errors(self) -> list:
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self) -> list:
        return [i for i in self.issues if i.level == "warning"]

    def _err(self, code, message, ids=()):
        self.issues.append(error(code, message, ids))

    def _warn(self, code, message, ids=()):
        self.issues.append(warning(code, message, ids))

    # ---- addresses ------------------------------------------------------------------------

    def resolve(self, address: str):
        """(True, value) or (False, None). See CONVENTIONS section 3 for the sources."""
        try:
            source, pointer = addr.parse(address)
        except ValueError:
            return False, None
        s = self.store
        if source == "snapshot":
            if self._snapshot_doc is None:
                self._snapshot_doc = {k: v for k, (v, _) in s.snapshot.items()}
            return addr.pointer_get(self._snapshot_doc, pointer)
        if source in s.records:
            return addr.pointer_get(s.records[source], pointer)
        if source.startswith("req.") and "/" not in source:
            source = f"requirements/{source}.yaml"
        elif "/" not in source and edges.kind_of(source) and not source.endswith((".json", ".yaml", ".yml", ".md")):
            return False, None  # a record id that does not exist
        doc = self._file_doc(source)
        if doc is None:
            return False, None
        return addr.pointer_get(addr.strip_banner(doc), pointer)

    @staticmethod
    def _repo_relative(rel: str) -> bool:
        return not (rel.startswith("/") or "\\" in rel or ":" in rel or ".." in rel.split("/"))

    def _file_doc(self, rel: str):
        if not self._repo_relative(rel):
            return None
        if rel.startswith("thread/derived/") and rel.endswith(".json"):
            return self.core.get(rel[len("thread/derived/"):-len(".json")])
        if rel == "thread/graph.json":
            return self.graph_core
        if rel in self._file_cache:
            return self._file_cache[rel]
        p = self.root / rel
        doc = None
        if p.is_file():
            try:
                if rel.endswith(".json"):
                    doc = json.loads(p.read_text(encoding="utf-8"))
                elif rel.endswith((".yaml", ".yml")):
                    doc = st.normalise(yaml.load(p.read_text(encoding="utf-8"), Loader=st._YAML_LOADER))
                elif rel.endswith(".csv"):
                    doc = st.csv_doc(p.read_text(encoding="utf-8"), rel)
            except ValueError as e:
                doc = None
                if rel.endswith(".csv"):
                    self._file_errors[rel] = str(e)
            except (yaml.YAMLError, UnicodeDecodeError):
                doc = None
        self._file_cache[rel] = doc
        return doc

    def why_unresolved(self, address: str):
        """None when the address resolves; otherwise why not, naming the file and the key for a CSV source (CONVENTIONS section 3)."""
        if self.resolve(address)[0]:
            return None
        try:
            source, pointer = addr.parse(address)
        except ValueError as e:
            return str(e)
        if not source.endswith(".csv"):
            return f"{address} does not resolve"
        if source in self._file_errors:
            return self._file_errors[source]
        doc = self._file_cache.get(source)
        if doc is None:
            return f"{source}: no such tracked CSV file"
        toks = addr._tokens(pointer)
        if toks[0] not in doc:
            return f"{source}: no row with first-column key {toks[0]!r}"
        if len(toks) > 1 and toks[1] not in doc[toks[0]]:
            return f"{source}: no column {toks[1]!r} (row {toks[0]!r})"
        return f"{source}: {address} points below a cell"

    def _reasons(self, addresses) -> str:
        return ", ".join(self.why_unresolved(a) if a.split("#", 1)[0].endswith(".csv") else a for a in addresses)

    def address_hash(self, address: str):
        ok, value = self.resolve(address)
        return addr.hash_value(value) if ok else None

    def _source_hash(self, a: str) -> str:
        """The hash of a source for the `inputs` banner: addresses, plus the model, decision files, stamps and cited literature rows, which are not JSON addresses."""
        source, _ = addr.parse(a)
        if a in self._row_cells:
            return addr.hash_value(self._row_cells[a])
        if source == st.MODEL_PATH:
            return self.store.model.sha
        if source.startswith(st.DECISIONS_DIR + "/"):
            return addr.hash_value(next((d for d in self.store.decisions if d["path"] == source), None))
        if source.startswith(st.STAMPS_DIR + "/"):
            return addr.hash_value(self._stamp_docs.get(source))
        if source.startswith("refs/"):
            return addr.hash_value(self.references.get(source[len("refs/"):]))
        return self.address_hash(a) or "unresolved"

    # ---- the run --------------------------------------------------------------------------

    def _run(self):
        s = self.store
        if s.model is None or not s.snapshot_sha:
            return
        self._validate_schemas()
        self._check_references()
        self._grade_evidence()
        self._check_requirements()
        self._bind()
        self._check_stamps()
        self._check_csv_sources()
        self._static_warnings()
        if self.errors:
            return
        self._derive_core()
        self._work_statuses()
        self._unsourced_warnings()
        self._finalize()

    def _validate_schemas(self):
        v = st.validator("thread-record-2.schema.json")
        for id in sorted(self.store.records):
            msg = st.schema_message(v, self.store.records[id])
            if self.store.records[id].get("schema") == "thread-record/1":
                self._err("schema", f"{self.store.files[id]}: thread-record/1 no longer loads; migrate the record to thread-record/2", (id,))
            elif msg is not None:
                self._err("schema", f"{self.store.files[id]}: {msg}", (id,))
            else:
                self.recs[id] = self.store.records[id]

    def _kind(self, id):
        return edges.kind_of(id)

    def _check_references(self):
        for id, r in sorted(self.recs.items()):
            for field, many, kinds in REFS.get(r["kind"], ()):
                targets = r.get(field, [])
                if not many:
                    targets = [targets] if field in r else []
                for t in targets:
                    if t not in self.known:
                        self._err("ref-unresolved", f"{id}: {field} names {t}, which is not a record", (id,))
                    elif self._kind(t) not in kinds:
                        self._err("ref-kind", f"{id}: {field} names {t}, a {self._kind(t)} (expected {' or '.join(kinds)})", (id,))
            if "superseded_by" in r:
                t = r["superseded_by"]
                if t not in self.known:
                    self._err("superseded-by", f"{id}: superseded_by names {t}, which is not a record", (id,))
                elif self._kind(t) != r["kind"]:
                    self._err("ref-kind", f"{id}: superseded_by names {t}, a {self._kind(t)} (expected {r['kind']})", (id,))
                elif t in self.recs and self.recs[t]["status"] == "superseded":
                    self._err("superseded-by", f"{id}: superseded_by names {t}, which is itself superseded", (id,))

    # ---- requirements ---------------------------------------------------------------------

    def _check_requirements(self):
        """requirement/1 records (CONVENTIONS section 8; memo 120): the schema; `segment` a segment record and each `load_cases` entry a
        load-case record; every source a decision clause that exists; the `address` resolving. An address into the thread's own derived
        outputs is not supported yet: they are built after this check."""
        s = self.store
        v = st.validator("requirement-1.schema.json")
        for id in sorted(s.requirements):
            r, rel = s.requirements[id], s.requirement_files[id]
            msg = st.schema_message(v, r)
            if msg is not None:
                self._err("requirement-schema", f"{rel}: {msg}", (id,))
                continue
            bad = []
            for field, kind, targets in (("segment", "segment", [r["segment"]]), ("load_cases", "load_case", r.get("load_cases", []))):
                for t in targets:
                    if t not in self.known or self._kind(t) != kind:
                        bad.append(f"{field} names {t}, which is not a {kind.replace('_', ' ')} record")
            for m in bad:
                self._err("requirement-ref", f"{rel}: {m}", (id,))
            for c in r["source"]:
                if "address" in c:
                    if not self.resolve(c["address"])[0]:
                        self._err("requirement-source", f"{rel}: source {self.why_unresolved(c['address'])}", (id,))
                        bad.append(c)
                    continue
                d = next((x for x in s.decisions if x["id"] == c["record"]), None)
                label = evidence.clause_label(c["clause"])
                if d is None:
                    self._err("requirement-source", f"{rel}: source cites {c['record']}, which is not a decision in {st.DECISIONS_DIR}/", (id,))
                    bad.append(c)
                elif not evidence.has_clause(s.decision_bodies[d["id"]], label):
                    self._err("requirement-source", f"{rel}: source cites {c['record']} {c['clause']}, but {d['path']} carries no {label} label", (id,))
                    bad.append(c)
            if "address" in r and not self.resolve(r["address"])[0]:
                self._err("requirement-address", f"{rel}: address {self.why_unresolved(r['address'])}", (id,))
                bad.append(r["address"])
            if not bad:
                self.requirements[id] = r

    # ---- evidence -------------------------------------------------------------------------

    def _grade_evidence(self):
        """Every load case's `sourcing`, and each entry's `resolved`, `admissible` and `reason`, from the cited sources (CONVENTIONS section 3).
        An entry that does not resolve is an error, so a generated output only ever shows resolved entries."""
        for id, r in sorted(self.recs.items()):
            if r["kind"] != "load_case":
                continue
            src = set()
            graded = []
            for e in r.get("evidence", []):
                grade = {"decision": self._grade_decision, "literature": self._grade_row, "test": self._grade_test}[e["kind"]]
                graded.append({**e, **grade(id, e, src)})
            sourcing = "not_required" if not r["independent_source_required"] else "sourced" if any(e["admissible"] for e in graded) else "unsourced"
            self.sourcing[id] = {"sourcing": sourcing, "evidence": graded}
            self._evidence_src[id] = src

    def _unresolved(self, code, id, message) -> dict:
        self._err(code, f"{id}: {message}", (id,))
        return {"resolved": False, "admissible": False, "reason": message}

    def _grade_decision(self, id, e, src) -> dict:
        label = evidence.clause_label(e["clause"])
        d = next((x for x in self.store.decisions if x["id"] == e["record"]), None)
        if d is None:
            return self._unresolved("evidence-unresolved", id, f"evidence cites {e['record']}, which is not a decision in {st.DECISIONS_DIR}/")
        if not evidence.has_clause(self.store.decision_bodies[d["id"]], label):
            return self._unresolved("evidence-clause", id, f"evidence cites {e['record']} {e['clause']}, but {d['path']} carries no {label} label")
        src.add(f"{d['path']}#")
        ok = d["status"] == "accepted"
        return {"resolved": True, "admissible": ok, "reason": f"{e['record']} is {d['status']}" + ("" if ok else ", not accepted")}

    def _rows_of(self, rel: str):
        if rel not in self._literature:
            p = self.root / rel
            rows = None
            if self._repo_relative(rel) and rel.endswith(".md") and p.is_file():
                try:
                    rows = evidence.qualifying_rows(p.read_text(encoding="utf-8"))
                except UnicodeDecodeError:
                    pass
            self._literature[rel] = rows
        return self._literature[rel]

    def _grade_row(self, id, e, src) -> dict:
        rows = self._rows_of(e["file"])
        if rows is None:
            return self._unresolved("evidence-unresolved", id, f"evidence cites {e['file']}, which is not a repo-relative .md file that exists")
        found = [r for r in rows if r["id"] == e["row"]]
        if not found:
            return self._unresolved("evidence-unresolved", id, f"evidence cites row {e['row']}, which is in no qualifying table of {e['file']}")
        if len(found) > 1:
            return self._unresolved("evidence-ambiguous", id, f"evidence cites row {e['row']}, which is the first cell of {len(found)} rows of {e['file']}")
        row = found[0]
        key = re.sub(r"\s", "_", f"{e['file']}#/{e['row']}")  # an address in form, so impact finds it; it stands for the row, which has no JSON pointer
        self._row_cells[key] = row["cells"]
        src.add(key)
        word = (row["status"].split() or ["(empty)"])[0]
        return {"resolved": True, "admissible": row["status"].startswith(evidence.VERIFIED), "reason": f"row {e['row']} of {e['file']}: Status {word}"}

    def _grade_test(self, id, e, src) -> dict:
        doc = self._file_doc(e["path"]) if e["path"].endswith((".json", ".yaml", ".yml")) else None
        if doc is None:
            return self._unresolved("evidence-unresolved", id, f"evidence cites {e['path']}, which is not a repo-relative JSON or YAML file that exists and parses")
        src.add(f"{e['path']}#")
        ok = any(st.schema_message(st.validator(n), doc) is None for n in evidence.ADMITTED_TEST_SCHEMAS)
        return {"resolved": True, "admissible": ok, "reason": f"{e['path']} validates against an admitted test-record schema" if ok
                else f"{e['path']} is on no admitted test-record schema (none is admitted yet)" if not evidence.ADMITTED_TEST_SCHEMAS
                else f"{e['path']} validates against no admitted test-record schema"}

    def unsourced_of(self, work: str) -> list:
        """The unsourced load cases a work item consumes directly: an address into the record or into its derived file."""
        return sorted(t for t in self._consumed_targets.get(work, ()) if self.sourcing.get(t, {}).get("sourcing") == "unsourced")

    def unsourced_reason(self, case: str) -> str:
        """Why a case is unsourced: its attached entries with the reason each is not admissible, or that it has none."""
        entries = self.sourcing[case]["evidence"]
        return "; ".join(e["reason"] for e in entries) if entries else "no evidence"

    def _unsourced_warnings(self):
        for id, r in sorted(self.recs.items()):
            if r["kind"] != "work_item" or r["status"] == "superseded":
                continue
            cases = self.unsourced_of(id)
            if cases:
                stamp = self.work[id]["stamp"]
                self._warn("unsourced-consumption", f"{id} ({r['status']}{f', baseline stamp {stamp}' if stamp else ', no stamp'}) consumes unsourced {', '.join(cases)}", (id, *cases))

    # ---- binding --------------------------------------------------------------------------

    def _expand(self, base: str, names: dict):
        return expand(base, names)

    def _bind(self):
        s, pp = self.store, pre_processor()
        model = s.model
        self.seg_bodies, self.jnt_hinges, self.seg_names, self.jnt_children = {}, {}, {}, {}
        body_owner, hinge_owner, key_owner = defaultdict(list), defaultdict(list), defaultdict(list)
        cols = segment_columns()
        for id, r in sorted(self.recs.items()):
            if r["kind"] == "segment":
                name = segment_name(id)
                if name not in pp.EXPECTED_SEGMENTS:
                    self._err("binding-missing", f"{id}: {name!r} is not one of pre_processor's segments", (id,))
                bound, missing = self._expand(r["body"], model.bodies)
                for extra in r.get("also_bodies", []):  # further bodies the segment owns (the foot's toe)
                    more, gone = self._expand(extra, model.bodies)
                    bound, missing = bound + more, missing + gone
                if missing:
                    self._err("binding-missing", f"{id}: the model has no body {', '.join(missing)}", (id,))
                self.seg_bodies[id] = bound
                for b in bound:
                    body_owner[b].append(id)
                sides = ["right", "left"] if name in pp.BILATERAL else [None]
                names = [name if sd is None else f"{name}_{sd}" for sd in sides]
                self.seg_names[id] = names
                for n in names:
                    for c in cols:
                        if f"{n}_{c}" in s.snapshot:
                            key_owner[f"{n}_{c}"].append(id)
                if ("sides" in r) != (name in pp.BILATERAL):
                    self._err("sides", f"{id}: sides {'given' if 'sides' in r else 'missing'}, but pre_processor.BILATERAL "
                                       f"{'does not list' if name not in pp.BILATERAL else 'lists'} {name}", (id,))
            elif r["kind"] == "joint":
                bound = []
                for h in r["hinges"]:
                    got, missing = self._expand(h, model.hinges)
                    if missing:
                        self._err("binding-missing", f"{id}: the model has no hinge {', '.join(missing)}", (id,))
                    bound += got
                self.jnt_hinges[id] = bound
                for h in bound:
                    hinge_owner[h].append(id)
                for k in r["rom_keys"]:
                    key_owner[k].append(id)
        for table, what in ((body_owner, "body"), (hinge_owner, "hinge")):
            for name, ids in sorted(table.items()):
                if len(ids) > 1:
                    self._err("binding-duplicate", f"the model {what} {name} is bound by {', '.join(sorted(ids))}", tuple(sorted(ids)))
        for key, ids in sorted(key_owner.items()):
            if len(set(ids)) > 1:
                self._err("key-duplicate", f"the snapshot key {key} is bound by {', '.join(sorted(set(ids)))}", tuple(sorted(set(ids))))
        self.body_claimed, self.hinge_claimed = set(body_owner), set(hinge_owner)
        self.body_owner = {b: ids[0] for b, ids in body_owner.items() if len(ids) == 1}  # a doubly bound body has no owner, so nothing cascades from it
        self.hinge_owner = {h: ids[0] for h, ids in hinge_owner.items() if len(ids) == 1}
        # sides of joints and parts, which need the segment bindings
        for id, r in sorted(self.recs.items()):
            if r["kind"] == "joint":
                children = sorted({self.body_owner[model.hinges[h]] for h in self.jnt_hinges[id] if model.hinges[h] in self.body_owner})
                self.jnt_children[id] = children
                if children:
                    bilateral = any(is_bilateral_segment(c) for c in children)
                    if ("sides" in r) != bilateral:
                        self._err("sides", f"{id}: sides {'given' if 'sides' in r else 'missing'}, but its child segment "
                                           f"{', '.join(children)} is {'' if bilateral else 'not '}bilateral in pre_processor.BILATERAL", (id,))
            elif r["kind"] == "part":
                if "acts_across" in r and r["acts_across"] in self.jnt_hinges and self.jnt_children.get(r["acts_across"]):
                    j = r["acts_across"]
                    ends = set(self.jnt_children[j]) | set(self._parents_of(j))
                    if r["reacts_into"] not in ends and not self._ambiguous_ends(j):
                        self._err("reaction-path", f"{id}: reacts_into {r['reacts_into']} is neither the parent nor the child segment of {j} "
                                                   f"({', '.join(sorted(ends))})", (id,))
                seg = r["housed_in"]
                if seg in self.recs and self.recs[seg]["kind"] == "segment" and is_bilateral_segment(seg) and "sides" not in r:
                    self._err("sides", f"{id}: housed in the bilateral segment {seg}, so it needs sides [left, right]", (id,))

    def _parents_of(self, jnt: str) -> list:
        model = self.store.model
        return sorted({self.body_owner[model.bodies[model.hinges[h]]] for h in self.jnt_hinges[jnt]
                       if model.bodies.get(model.hinges[h]) in self.body_owner})

    def _ambiguous_ends(self, jnt: str) -> bool:
        """True when an end of the joint is a body that two records bind (already an error), so the end cannot be named."""
        model = self.store.model
        bodies = {model.hinges[h] for h in self.jnt_hinges[jnt]} | {model.bodies.get(model.hinges[h]) for h in self.jnt_hinges[jnt]}
        return any(b in self.body_claimed and b not in self.body_owner for b in bodies)

    def _check_stamps(self):
        for work in sorted(self.store.stamp_dirs):
            if work not in self.recs or self.recs[work]["kind"] != "work_item":
                self._err("stamp-unknown-work", f"thread/stamps/{work}/ holds stamps, but {work} is not a work item", (work,))

    def _check_csv_sources(self):
        """A CSV that a record or a stamp addresses and that does not parse is a build error naming the record or stamp, the address, the file and
        the key (CONVENTIONS section 3; Joe's answer 5 to memo 62). A missing row or column is not: it does not resolve, with its reason."""
        def strings(x):
            if isinstance(x, dict):
                for v in x.values():
                    yield from strings(v)
            elif isinstance(x, list):
                for v in x:
                    yield from strings(v)
            elif isinstance(x, str):
                yield x

        holders = [(id, f"{id}", r) for id, r in sorted(self.recs.items())]
        holders += [(work, f"{st.STAMPS_DIR}/{work}/{name}.json", [c.get("address") for c in doc.get("consumes", [])])
                    for work, lst in sorted(self.store.stamps.items()) for name, doc in lst]
        for owner, where, doc in holders:
            for a in sorted(set(strings(doc))):
                try:
                    source, _ = addr.parse(a)
                except ValueError:
                    continue
                if not source.endswith(".csv"):
                    continue
                self._file_doc(source)
                if source in self._file_errors:
                    self._err("csv-unparsable", f"{where}: {a} addresses a CSV that does not parse: {self._file_errors[source]}", (owner,))

    def _static_warnings(self):
        model = self.store.model
        for b in model.bodies:
            if b not in getattr(self, "body_claimed", ()):
                self._warn("unbound-body", f"the model body {b} has no segment record", (b,))
        for h in model.hinges:
            if h not in getattr(self, "hinge_claimed", ()):
                self._warn("unbound-hinge", f"the model hinge {h} has no joint record", (h,))
        for id, r in sorted(self.recs.items()):
            if r["status"] != "active":
                continue
            for field, many, kinds in REFS.get(r["kind"], ()):
                targets = r.get(field, [])
                if not many:
                    targets = [targets] if field in r else []
                for t in targets:
                    if t in self.recs and self.recs[t]["status"] != "active":
                        self._warn("active-refs-inactive", f"{id} is active but {field} names {t}, which is {self.recs[t]['status']}", (id, t))

    # ---- derivation -----------------------------------------------------------------------

    def _derive_core(self):
        s, recs = self.store, self.recs
        src = defaultdict(set)  # record id -> addresses its derived document was built from
        inv = defaultdict(lambda: defaultdict(set))  # relation name -> target id -> {source ids}

        def link(rel, target, owner, field):
            """target's derived document lists owner under `rel`; it depends on that one field of the owner, not on the whole record, so an
            unrelated edit to the owner leaves the target's bytes (banner hash included) alone."""
            inv[rel][target].add(owner)
            src[target].add(f"{owner}#/{field}")

        consumed_targets = defaultdict(set)
        for id, r in sorted(recs.items()):
            src[id].add(f"{id}#")
            k = r["kind"]
            if k == "part":
                link("houses", r["housed_in"], id, "housed_in")
                if "reacts_into" in r:
                    link("reacted_by", r["reacts_into"], id, "reacts_into")
                if "acts_across" in r:
                    link("acted_on_by", r["acts_across"], id, "acts_across")
                for h in r.get("harness", []):
                    link("used_by", h, id, "harness")
            elif k == "interface":
                for t in r["between"]:
                    link("interfaces", t, id, "between")
                if "carries_cut_of" in r:
                    link("interfaces", r["carries_cut_of"], id, "carries_cut_of")
            elif k == "harness_run":
                for t in r["path"]:
                    link("crossed_by", t, id, "path")
            elif k == "load_case":
                src[id] |= self._evidence_src[id]
                if "zone_in" in r:
                    link("fall_cases", r["zone_in"], id, "zone_in")
                    contact = r.get("contact_in", r["zone_in"])  # adr-0045 D5(b): the contact, else the zone
                    link("fall_contacts", contact, id, "zone_in")
                    src[contact].add(f"{id}#/contact_in")  # the relation reads both fields, so setting either restamps its target
            elif k == "work_item":
                for a in r["consumes"]:
                    t = self._record_of_address(a)
                    if t is not None and t in recs:
                        link("consumed_by", t, id, "consumes")
                        consumed_targets[id].add(t)
        decisions = defaultdict(list)
        for d in s.decisions:
            for t in d["links"]:
                if t in recs:
                    decisions[t].append({"id": d["id"], "status": d["status"]})
                    src[t].add(f"{d['path']}#")
        # joints: parent and child segments from the model's body tree
        model = s.model
        joints_parent, joints_child = defaultdict(set), defaultdict(set)
        jnt_parent_segs = {}
        for id, bound in self.jnt_hinges.items():
            parents = set()
            src[id].add(f"{st.MODEL_PATH}#")
            for h in bound:
                body = model.hinges[h]
                pb = model.bodies.get(body)
                if pb in self.body_owner:
                    parents.add(self.body_owner[pb])
            jnt_parent_segs[id] = sorted(parents)
            for c in self.jnt_children[id]:
                joints_child[c].add(id)
                src[c].add(f"{id}#/hinges")
                src[id].add(f"{c}#/body")
            for p in parents:
                joints_parent[p].add(id)
                src[p].add(f"{id}#/hinges")
                src[id].add(f"{p}#/body")
        budgets = self._mass_budgets(src)
        for id, r in sorted(recs.items()):
            doc = {k: r[k] for k in COMMON if k in r and k != "schema"}
            doc.update({k: v for k, v in r.items() if k not in COMMON})
            k = r["kind"]
            lst = lambda rel: sorted(inv[rel][id])  # noqa: E731
            if k == "segment":
                doc["bound_bodies"] = sorted(self.seg_bodies[id])
                src[id].add(f"{st.MODEL_PATH}#")
                doc["values"] = {}
                for key in sorted(f"{self.seg_names[id][0]}_{c}" for c in segment_columns()):
                    if key in s.snapshot:
                        doc["values"][key] = {"value": s.snapshot[key][0], "sheet_source": s.snapshot[key][1]}
                        src[id].add(f"snapshot#/{key}")
                doc.update(houses=lst("houses"), reacted_by=lst("reacted_by"), crossed_by=lst("crossed_by"),
                           joints_as_parent=sorted(joints_parent[id]), joints_as_child=sorted(joints_child[id]), interfaces=lst("interfaces"),
                           fall_cases=lst("fall_cases"), fall_contacts=lst("fall_contacts"), budgets={"mass": budgets["segments"][id]})
            elif k == "joint":
                doc["bound_hinges"] = sorted(self.jnt_hinges[id])
                doc["hinge_axes"] = self._hinge_axes(id, src)
                doc["parent_segments"] = jnt_parent_segs[id]
                doc["child_segments"] = self.jnt_children[id]
                doc["rom"] = {key: {"value": s.snapshot[key][0], "sheet_source": s.snapshot[key][1]} for key in sorted(r["rom_keys"]) if key in s.snapshot}
                doc["rom_missing"] = sorted(key for key in r["rom_keys"] if key not in s.snapshot)
                for key in r["rom_keys"]:
                    src[id].add(f"snapshot#/{key}")
                doc.update(acted_on_by=lst("acted_on_by"), interfaces=lst("interfaces"))
            elif k == "part":
                doc["interfaces"] = lst("interfaces")
            elif k == "harness_run":
                doc["used_by"] = lst("used_by")
            elif k == "load_case":
                doc.update(self.sourcing[id])
            doc["consumed_by"] = lst("consumed_by")
            doc["decisions"] = sorted(decisions[id], key=lambda d: d["id"])
            self.core[id] = doc
        self._src = src
        self._consumed_targets = consumed_targets
        self.budgets = budgets
        self.graph_core = self._graph(None)

    def _hinge_axes(self, jnt: str, src) -> dict:
        """`hinge_axes` of a joint's derived document (Amendment 4, T10a; CONVENTIONS section 3): for each bound hinge, its axis from the model and
        its clinical factor from the polarity file (`hinge_entry`). The document then depends on the model (already a source) and on the file's rows."""
        polarity = self._file_doc(POLARITY_PATH)
        src[jnt].add(f"{POLARITY_PATH}#/angle_rad")
        out = {}
        for h in sorted(self.jnt_hinges[jnt]):
            src[jnt].add(f"{POLARITY_PATH}#/joints/{h}")
            out[h], notes = hinge_entry(self.store.model, h, polarity)
            for code, message in notes:
                self._warn(code, f"{jnt}: {message}", (jnt,))
        return out

    def _record_of_address(self, a: str):
        """The record an address belongs to: the record itself, or the record whose derived file it points into."""
        try:
            source, _ = addr.parse(a)
        except ValueError:
            return None
        if source.startswith("thread/derived/") and source.endswith(".json"):
            return source[len("thread/derived/"):-len(".json")]
        return source if "/" not in source and edges.kind_of(source) else None

    def _unit_mass(self, pid, p):
        """The mass of one unit of a part given by address, or None when the address does not resolve to a non-negative number (a warning, once per part)."""
        address = p["mass"].get("address")
        if address is None:
            return None
        if pid not in self._mass_warned:
            ok, value = self.resolve(address)
            good = ok and isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0
            self._mass_values[pid] = float(value) if good else None
            self._mass_warned.add(pid)
            if not good:
                self._warn("address-unresolved", f"{pid}: the mass address {address} does not resolve to a number of kg", (pid,))
        return self._mass_values[pid]

    def _mass_budgets(self, src) -> dict:
        s, recs = self.store, self.recs
        self._mass_warned, self._mass_values = set(), {}
        segs = {}
        for id, r in sorted(recs.items()):
            if r["kind"] != "segment":
                continue
            bil = is_bilateral_segment(id)
            key = f"{self.seg_names[id][0]}_mass"
            target = float(s.snapshot[key][0]) if key in s.snapshot else None
            if target is not None:
                src[id].add(f"snapshot#/{key}")
            claims = []
            for pid, p in sorted(recs.items()):
                if p["kind"] == "part" and p["housed_in"] == id and p["status"] in ("active", "proposed"):
                    counted = (["right"] if bil else list(p["sides"])) if "sides" in p else []
                    claims.append(_claim(pid, p, counted, self._unit_mass(pid, p)))
                    src[id].update(f"{pid}#/{f}" for f in ("housed_in", "status", "mass", "sides"))
                    if "address" in p["mass"]:
                        src[id].add(p["mass"]["address"])
            claimed = round(sum(c["total_kg"] for c in claims), MASS_DIGITS)
            over = target is not None and claimed - target > MASS_EPS_KG
            segs[id] = {"target_kg": target, "claimed_kg": claimed, "remaining_kg": None if target is None else round(target - claimed, MASS_DIGITS),
                        "over": bool(over), "claims": claims}
            if over:
                self._warn("budget-over", f"{id} claims {claimed} kg against a target of {target} kg", (id,))
        body_claims = [_claim(pid, p, list(p["sides"]) if "sides" in p else [], self._unit_mass(pid, p)) for pid, p in sorted(recs.items())
                       if p["kind"] == "part" and p["status"] in ("active", "proposed")]
        total = round(sum(c["total_kg"] for c in body_claims), MASS_DIGITS)
        target = float(s.snapshot["target_mass"][0]) if "target_mass" in s.snapshot else None
        body = {"target_kg": target, "claimed_kg": total, "over": bool(target is not None and total - target > MASS_EPS_KG), "claims": body_claims}
        if body["over"]:
            self._warn("budget-over", f"the parts claim {total} kg against a body target of {target} kg", ("body",))
        return {"segments": segs, "body": body}

    # ---- work -----------------------------------------------------------------------------

    def _work_statuses(self):
        s = self.store
        self.work_sources = {}
        for id, r in sorted(self.recs.items()):
            if r["kind"] != "work_item":
                continue
            stamps = s.stamps.get(id, [])
            consumes = list(r["consumes"])
            unresolved = [a for a in consumes if not self.resolve(a)[0]]
            moved, baseline_name, pinned = [], None, False
            status = "unstamped"
            wsrc = {f"{id}#"} | set(consumes)
            if stamps:
                baseline_name, base = stamps[-1]
                pinned = base["pinned"]
                wsrc |= {f"{st.STAMPS_DIR}/{id}/{baseline_name}.json#"} | {c["address"] for c in base["consumes"]}
                broken = False
                for c in base["consumes"]:
                    ok, value = self.resolve(c["address"])
                    if not ok:
                        broken = True
                        unresolved.append(c["address"])
                        moved.append({"address": c["address"], "stamped": c["value"], "stamped_hash": c["hash"], "current": None, "current_hash": None})
                    elif addr.hash_value(value) != c["hash"]:
                        moved.append({"address": c["address"], "stamped": c["value"], "stamped_hash": c["hash"],
                                      "current": value if len(addr.canonical(value)) <= VALUE_BYTES else None, "current_hash": addr.hash_value(value)})
                status = "unknown" if broken else ("current" if not moved else ("drifted" if pinned else "stale"))
                if {c["address"] for c in base["consumes"]} != set(consumes):
                    self._warn("consumes-changed", f"{id}: the consumes list differs from the baseline stamp {baseline_name}", (id,))
            unresolved = sorted(set(unresolved))
            if unresolved:
                self._warn("address-unresolved", f"{id}: {self._reasons(unresolved)} does not resolve", (id,))
            self.work[id] = {"status": status, "stamp": baseline_name, "pinned": pinned, "moved": moved}
            self.work_sources[id] = wsrc

    # ---- outputs --------------------------------------------------------------------------

    def _finalize(self):
        recs = self.recs
        involved = defaultdict(dict)  # record id -> {work id: set(roles)}
        for wid, r in recs.items():
            if r["kind"] != "work_item":
                continue
            involved[r["of"]].setdefault(wid, set()).add("owns")
            for t in self._consumed_targets.get(wid, ()):
                involved[t].setdefault(wid, set()).add("consumes")
        self.graph_final = self._graph(self.work)
        self.references = refs.scan(self.root, recs)
        for id, doc in self.core.items():
            final = dict(doc)
            if recs[id]["kind"] == "work_item":
                final["work"] = dict(self.work[id])
                self._src[id] |= self.work_sources[id]
            else:
                final["work"] = []
            for wid, roles in sorted(involved.get(id, {}).items()):
                if recs[id]["kind"] != "work_item":
                    final["work"].append({"id": wid, "status": self.work[wid]["status"], "role": sorted(roles)})
                self._src[id] |= self.work_sources[wid]
            self.docs[id] = final
        paths = {}
        for id in sorted(self.docs):
            paths[f"thread/derived/{id}.json"] = self._src[id]
            paths[f"thread/dossiers/{id}.md"] = self._src[id] | {f"refs/{id}#"}  # the references are the dossier's alone, not the derived file's
        everything = set().union(*paths.values()) if paths else set()
        paths["thread/graph.json"] = everything
        paths["thread/STATUS.md"] = everything | {f"{i}#" for i in self.requirements}
        self.sources = paths
        for path, srcs in paths.items():
            self.input_hashes[path] = addr.hash_value(sorted([a, self._source_hash(a)] for a in srcs))
        ctx = render.Context(self)
        for id in sorted(self.docs):
            self.outputs[f"thread/derived/{id}.json"] = render.json_bytes(self.docs[id], ctx.banner(f"thread/derived/{id}.json"))
            self.outputs[f"thread/dossiers/{id}.md"] = ctx.dossier(id)
        self.outputs["thread/graph.json"] = render.json_bytes(self.graph_final, ctx.banner("thread/graph.json"))
        self.outputs["thread/STATUS.md"] = ctx.status()

    def _graph(self, work_statuses) -> dict:
        recs = self.recs
        nodes = [{"id": i, "kind": r["kind"], "status": r["status"]} for i, r in sorted(recs.items())]
        es = set()
        for id, r in recs.items():
            for field, many, _ in REFS.get(r["kind"], ()):
                if field in r and field != "of":
                    for t in (r[field] if many else [r[field]]):
                        es.add((field, id, t))
            if "superseded_by" in r:
                es.add(("superseded_by", id, r["superseded_by"]))
            if r["kind"] == "work_item":
                es.add(("of", id, r["of"]))
                for t in self._consumed_targets.get(id, ()):
                    es.add(("consumes", id, t))
        for id, doc in self.core.items():
            for name, t in edges.BY_NAME.items():
                if t.origin == "derived" and name in doc:
                    for to in doc[name]:
                        es.add((name, id, to))
        g = {"schema": "thread-graph/1", "nodes": nodes,
             "edges": [{"type": a, "from": b, "to": c} for a, b, c in sorted(es)],
             "edge_types": [t.to_dict() for t in edges.EDGE_TYPES],
             "budgets": {"mass": {"body": self.budgets["body"], "segments": {i: {k: v for k, v in b.items() if k in ("target_kg", "claimed_kg", "over")}
                                                                                for i, b in self.budgets["segments"].items()}}}}
        if work_statuses is not None:
            g["work_statuses"] = {i: w["status"] for i, w in sorted(work_statuses.items())}
        return g


def build(store: st.Store) -> Build:
    return Build(store)


def build_root(root) -> Build:
    return Build(st.load(root))


def unsourced_warnings_of(root, work: str) -> list:
    """The `unsourced-consumption` warning text for one work item, from a fresh build, so it names a stamp just written."""
    return [f"warning {i.code}: {i.message}" for i in build_root(root).warnings if i.code == "unsourced-consumption" and i.ids[0] == work]


def write_outputs(root, b: Build) -> list:
    """Write the generated outputs under root; only files whose bytes changed. Removes generated files for ids that no longer exist.
    Returns the repo-relative paths written or removed. Nothing is written when the build has errors."""
    root = Path(root)
    if b.errors:
        raise ValueError("the thread has errors; nothing was written")
    done = []
    for rel, data in sorted(b.outputs.items()):
        p = root / rel
        if p.is_file() and p.read_bytes() == data:
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        done.append(rel)
    for sub in ("derived", "dossiers"):
        d = root / "thread" / sub
        if d.is_dir():
            for p in sorted(d.iterdir()):
                rel = p.relative_to(root).as_posix()
                if p.is_file() and rel not in b.outputs:
                    p.unlink()
                    done.append(rel)
    return done


def write_stamp(root, b: Build, work: str, *, stamp: str | None = None, note: str = "", pinned: bool = False, by: str) -> Path:
    """Write thread/stamps/<work>/<stamp>.json for the work item's current `consumes`. ValueError (nothing written) when the thread has errors,
    the work item is unknown, it is active and consumes an unsourced load case, an address does not resolve, or the stamp already exists (a
    stamp is never edited). Every stamping path ends here, so this is where the sourcing rule lives."""
    if b.errors:
        raise ValueError("the thread has errors: " + "; ".join(f"{i.code} {i.message}" for i in b.errors[:3]))
    r = b.recs.get(work)
    if r is None or r["kind"] != "work_item":
        raise ValueError(f"{work} is not a work item")
    cases = b.unsourced_of(work) if r["status"] == "active" else []
    if cases:
        raise ValueError(f"{work} is active and consumes unsourced load cases: " + "; ".join(f"{c} ({b.unsourced_reason(c)})" for c in cases))
    rows, bad = [], []
    for a in r["consumes"]:
        ok, value = b.resolve(a)
        if not ok:
            bad.append(a)
            continue
        rows.append({"address": a, "hash": addr.hash_value(value), "value": value if len(addr.canonical(value)) <= VALUE_BYTES else None})
    if bad:
        raise ValueError(f"{work}: these addresses do not resolve: {b._reasons(bad)}")
    stamp = stamp or datetime.now().strftime("%Y%m%d-%H%M")
    p = Path(root) / st.STAMPS_DIR / work / f"{stamp}.json"
    if p.exists():
        raise ValueError(f"{p.relative_to(root).as_posix()} already exists; a stamp is never edited")
    doc = {"schema": "thread-stamp/1", "work": work, "stamp": stamp, "consumes": rows, "note": note, "pinned": bool(pinned), "by": by}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return p
