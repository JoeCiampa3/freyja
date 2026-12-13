"""
Address-level inputs hashes for the generated files that the thread does not build (the `analysis/` scripts' tracked JSON; upper-arm
characterization brief, Amendment 3, T7g). A script declares the addresses it reads and the files it reads whole by design (a ledger, a
registry, a mesh, the model, the snapshot where the registration reads it); its `inputs` hash is then the sha256 of the canonical JSON of

    {"addresses": {address: hash_value(value)}, "files": {path: sha256 of the bytes, CRLF as LF}, "texts": {label: hash_value(text)}}

as 12 hex. An address resolves as the thread resolves it (CONVENTIONS section 3): `snapshot` is `params/snapshot.csv` as {placeholder: value
string}; a record id is `thread/records/<id>.yaml`; a JSON or YAML file loses its banner keys (`generated_by`, `inputs`) before the pointer
is applied; a CSV file is `thread.store.csv_doc`'s mapping of cell strings. `texts` carries what a script reads from prose by its own
pattern (adr-0037's table rows in `analysis/fall_room.py`): the matched text, so a sentence added elsewhere in the file moves nothing.

`Inputs.get` is the only way a script reads an address: a read outside the declared set raises, so a full run proves the declaration
covers every value the script itself resolves.
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
from pathlib import Path

import yaml

from . import addr
from . import store as st


class UndeclaredRead(Exception):
    """A script read an address that its declaration does not cover."""


def _doc(root: Path, source: str):
    if source == "snapshot":
        text = (root / st.SNAPSHOT_PATH).read_text(encoding="utf-8")
        return {r["placeholder"]: r["value"] for r in csv.DictReader(io.StringIO(text, newline=""))}
    rel = source
    if "/" not in source and not source.endswith((".json", ".yaml", ".yml", ".csv", ".md")):
        rel = f"{st.RECORDS_DIR}/{source}.yaml"
    p = root / rel
    if not p.is_file():
        raise FileNotFoundError(f"{rel}: no such file")
    text = p.read_text(encoding="utf-8")
    key = str(p.resolve())
    kept = _PARSED.get(key)
    if kept is not None and kept[0] == text:
        return kept[1]
    doc = _parse(text, rel)
    _PARSED[key] = (text, doc)
    return doc


# A build resolves the same few files thousands of times (memo 114: data/shoulder/inputs/packaging.yaml 12,707 times in one packaging screen).
# The parse is kept per file while its text is the same: the text is still read and compared on every call, so an edit is seen at once and the
# tracer sees every read; `resolve` hands out a copy of the value, so no caller can change what is kept. The snapshot is parsed each time.
_PARSED = {}


def _parse(text: str, rel: str):
    if rel.endswith(".json"):
        return addr.strip_banner(json.loads(text))
    if rel.endswith((".yaml", ".yml")):
        return addr.strip_banner(st.normalise(yaml.load(text, Loader=st._YAML_LOADER)))
    if rel.endswith(".csv"):
        return st.csv_doc(text, rel)
    raise ValueError(f"{rel}: not an address source (JSON, YAML, CSV or the snapshot)")


def resolve(root, address: str):
    """The value at an address; KeyError naming the address when the pointer does not resolve."""
    source, pointer = addr.parse(address)
    ok, value = addr.pointer_get(_doc(Path(root), source), pointer)
    if not ok:
        raise KeyError(f"{address} does not resolve")
    return copy.deepcopy(value)


def file_sha(root, rel: str) -> str:
    return hashlib.sha256((Path(root) / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def covers(declared: str, read: str) -> bool:
    """`read` lies at or below `declared`: same source, and the declared pointer a prefix of the read one on whole segments."""
    sd, pd = addr.parse(declared)
    sr_, pr = addr.parse(read)
    td, tr = addr._tokens(pd), addr._tokens(pr)
    return sd == sr_ and tr[:len(td)] == td


class Inputs:
    """One script's declaration: `addresses` it resolves, `files` it reads whole by design."""

    def __init__(self, addresses, files=()):
        self.addresses = sorted(set(addresses))
        self.files = sorted(set(files))
        for a in self.addresses:
            addr.parse(a)

    def __or__(self, other: "Inputs") -> "Inputs":
        return Inputs(self.addresses + other.addresses, self.files + other.files)

    def get(self, root, address: str):
        if not any(covers(d, address) for d in self.addresses):
            raise UndeclaredRead(f"{address} is not among the declared inputs")
        return resolve(root, address)

    def whole(self, root, rel: str):
        """A file the declaration reads whole, parsed (JSON or YAML); UndeclaredRead when it is not declared whole."""
        if rel not in self.files:
            raise UndeclaredRead(f"{rel} is not among the files declared whole")
        text = (Path(root) / rel).read_text(encoding="utf-8")
        return json.loads(text) if rel.endswith(".json") else yaml.safe_load(text)

    def digest(self, root, texts: dict | None = None) -> dict:
        return {"addresses": {a: addr.hash_value(resolve(root, a)) for a in self.addresses},
                "files": {f: file_sha(root, f) for f in self.files},
                "texts": {k: addr.hash_value(v) for k, v in sorted((texts or {}).items())}}

    def hash(self, root, texts: dict | None = None) -> str:
        return hashlib.sha256(addr.canonical(self.digest(root, texts)).encode("utf-8")).hexdigest()[:12]

    def sources(self) -> list:
        """Every repo file the declaration reads (the snapshot as its path)."""
        out = set(self.files)
        for a in self.addresses:
            s, _ = addr.parse(a)
            out.add(st.SNAPSHOT_PATH if s == "snapshot" else s if ("/" in s or s.endswith((".json", ".yaml", ".yml", ".csv"))) else f"{st.RECORDS_DIR}/{s}.yaml")
        return sorted(out)
