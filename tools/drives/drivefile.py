"""
The drive file (`drives/<joint id>.yaml`, `drive/1`, schema `docs/schemas/drive-1.schema.json`; adr-0035 D7(a), D3, D8).

A drive file is valid when its schema passes, every address resolves, every element's type is admitted and its parameters are the ones the type reads
in the units it reads them (adr-0035 D8). A parameter is `{value, unit, source}` (`source_needed: true` beside a source that says why) or
`{address, unit}` where the value already lives (CONVENTIONS section 3); nothing an address holds is typed. A friction coefficient is
`{nominal: <parameter>, bound: <parameter>}`: the map is generated at each (adr-0035 D6(b)).

Addresses resolve through `tools/thread`'s build, so an address into the thread's own generated outputs resolves against a fresh build.
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from . import elements
from . import ballscrew, cable, gimbal  # noqa: F401  (register their types)

SCHEMA_PATH = "docs/schemas/drive-1.schema.json"
SCHEMA = "drive/1"


def param_errors(name: str, p) -> list:
    """The parameter-form rule of adr-0035 D3 for one parameter (not a friction range)."""
    if not isinstance(p, dict):
        return [f"{name}: a parameter is a mapping, got {type(p).__name__}"]
    has_v, has_a = "value" in p, "address" in p
    out = []
    if has_v == has_a:
        out.append(f"{name}: exactly one of value and address")
    if "unit" not in p:
        out.append(f"{name}: no unit")
    if has_v and not p.get("source"):
        out.append(f"{name}: a typed value needs its source")
    return out


def schema_errors(doc) -> list:
    import jsonschema
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / SCHEMA_PATH).read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema)
    return [f"{'/'.join(str(x) for x in e.absolute_path) or '/'}: {e.message}" for e in sorted(v.iter_errors(doc), key=lambda e: list(e.absolute_path))]


class Drive:
    """A loaded drive file: `errors` (empty when valid), the element specs, and the parameters resolved to numbers (`params(spec)`)."""

    def __init__(self, doc: dict, rel: str, root, build=None):
        self.doc, self.rel, self.root = doc, rel, Path(root)
        self._build = build
        self.read: dict = {}                     # address -> value, every address this drive resolved
        self.errors = schema_errors(doc)
        if self.errors:
            return
        for spec in self.specs():
            self.errors += self._spec_errors(spec)

    @property
    def build(self):
        if self._build is None:
            from thread import build as tb
            self._build = tb.build_root(self.root)
        return self._build

    def resolve(self, address: str):
        ok, value = self.build.resolve(address)
        if not ok:
            raise elements.DriveError(f"{address}: {self.build.why_unresolved(address)}")
        self.read[address] = value
        return value

    def specs(self) -> list:
        """The coupling, then every actuator's chain in order."""
        return [self.doc["coupling"]] + [e for a in self.doc["actuators"] for e in a["chain"]]

    def _spec_errors(self, spec) -> list:
        t = spec.get("type")
        if t not in elements.REGISTRY:
            return [f"{spec['id']}: type {t!r} is not admitted"]
        cls = elements.REGISTRY[t]
        out = []
        for k in cls.required:
            if k not in spec.get("params", {}):
                out.append(f"{spec['id']}: missing parameter {k}")
        for k, p in spec.get("params", {}).items():
            where = f"{spec['id']}/{k}"
            if k not in cls.required + cls.optional:
                out.append(f"{where}: not a parameter of {t}")
                continue
            forms = [(f"{where}/{b}", p.get(b)) for b in ("nominal", "bound")] if k in cls.friction else [(where, p)]
            if k in cls.friction and not (isinstance(p, dict) and set(p) == {"nominal", "bound"}):
                out.append(f"{where}: a friction coefficient is {{nominal, bound}}")
                continue
            for w, q in forms:
                errs = param_errors(w, q)
                out += errs
                if errs:
                    continue
                want = cls.units.get(k)
                if want is not None and q["unit"] != want:
                    out.append(f"{w}: unit {q['unit']!r}, {t} reads {want!r}")
                if "address" in q:
                    try:
                        self.resolve(q["address"])
                    except elements.DriveError as e:
                        out.append(f"{w}: {e}")
        return out

    def value(self, p):
        return self.resolve(p["address"]) if "address" in p else p["value"]

    def params(self, spec) -> dict:
        """Numbers (or lists of numbers) by parameter name; a friction coefficient as {'nominal': x, 'bound': y}."""
        cls = elements.REGISTRY[spec["type"]]
        out = {}
        for k, p in spec.get("params", {}).items():
            out[k] = {b: self.value(p[b]) for b in ("nominal", "bound")} if k in cls.friction else self.value(p)
        return out

    def element(self, spec, side: str = "right") -> elements.Element:
        return elements.make(spec, self.params(spec), side)


def load(path, root=None, build=None) -> Drive:
    path = Path(path)
    root = Path(root) if root else path.resolve().parents[1]
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    try:
        rel = path.resolve().relative_to(Path(root).resolve()).as_posix()
    except ValueError:
        rel = path.name
    return Drive(doc, rel, root, build)
