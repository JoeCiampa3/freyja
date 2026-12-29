"""Reading the body plan inputs (body plans brief 1, T1). Nothing here judges them; `validate` does.

Every authored file is read as text once, parsed with yaml.safe_load, and kept with its repo-relative path so that each problem can name
it. A file that does not parse is kept with `data = None` and its parse error.
"""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
SCHEMA_DIR = REPO / "docs" / "schemas"
BODYPLAN = "bodyplan"
SCHEMAS = {"policy": "bodyplan-policy-1", "allowances": "allowances-1", "split-set": "split-set-1", "fitout": "fitout-1", "zones": "zones-1"}


@dataclass
class Source:
    """One authored file: its repo-relative path, its text, the parsed data (None when it does not parse) and the parse error."""
    path: str
    text: str
    data: object = None
    error: str | None = None


@dataclass
class Ledger:
    """What level 0 reads from one envelope ledger and its section table."""
    stem: str
    path: str
    inner_volume_l: dict
    sheet_mass_kg: float | None
    length_mm: float | None
    sections_csv: str | None
    widths: list = field(default_factory=list)      # per station: (hw_left + hw_right, hw_ant + hw_post), mm
    cover_widths: list = field(default_factory=list)                              # the same inside the cover by region, where the ledger has it
    error: str | None = None
    skin_volume_l: float | None = None              # the outer skin's volume: the wall's outside (memo 146)


@dataclass
class Inputs:
    root: Path
    policy: Source | None
    allowances: Source | None
    split_sets: dict            # subject (the filename stem) -> Source
    fitouts: dict               # fit-out id (the filename stem) -> Source
    records: dict               # record id -> parsed record, for every thread/records/seg.* and jnt.* file
    ledgers: dict = field(default_factory=dict)    # ledger stem -> Ledger, filled on demand by ledger()
    zones: Source | None = None                    # bodyplan/zones.yaml (body plans brief 1b), None when the file does not exist

    def ledger(self, stem: str) -> Ledger | None:
        if stem not in self.ledgers:
            self.ledgers[stem] = read_ledger(self.root, stem)
        return self.ledgers[stem]


def _read_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _source(root: Path, path: Path) -> Source:
    rel = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    try:
        return Source(rel, text, yaml.safe_load(text))
    except yaml.YAMLError as e:
        return Source(rel, text, None, f"does not parse as YAML: {str(e).splitlines()[0]}")


def _yaml_files(d: Path) -> list:
    return sorted(d.glob("*.yaml"), key=lambda p: p.name) if d.is_dir() else []


def load(root) -> Inputs:
    root = Path(root)
    bp = root / BODYPLAN
    pol, alw, zon = bp / "policy.yaml", bp / "allowances.yaml", bp / "zones.yaml"
    records = {}
    for p in _yaml_files(root / "thread" / "records"):
        if p.stem.startswith(("seg.", "jnt.")):
            try:
                records[p.stem] = _read_yaml(p)
            except yaml.YAMLError:
                records[p.stem] = None
    return Inputs(root=root,
                  policy=_source(root, pol) if pol.is_file() else None,
                  allowances=_source(root, alw) if alw.is_file() else None,
                  split_sets={p.stem: _source(root, p) for p in _yaml_files(bp / "splits")},
                  fitouts={p.stem: _source(root, p) for p in _yaml_files(bp / "fitouts")},
                  records=records,
                  zones=_source(root, zon) if zon.is_file() else None)


def zone_value(root: Path, file: str, address: str):
    """(value, error) of a slash address into a JSON file (keys only, no escapes): ('/fits/wide/volumes/thorax/cavity_t3_l')."""
    path = Path(root) / file
    if not path.is_file():
        return None, f"{file} does not exist"
    try:
        node = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        return None, f"{file} does not parse as JSON ({e})"
    for k in address.strip("/").split("/"):
        if not isinstance(node, dict) or k not in node:
            return None, f"{address} is not in {file}"
        node = node[k]
    return node, None


def schema(kind: str) -> dict:
    return json.loads((SCHEMA_DIR / f"{SCHEMAS[kind]}.schema.json").read_text(encoding="utf-8"))


# ---- the one segment-to-ledger function (the brief's rule 2) ---------------------------------------------------------------------------

def ledger_stem(record: dict) -> str:
    """The envelope ledger stem of a segment record: the record id's tail (the pre_processor segment name), with `_R` added for a bilateral
    segment (a record with `sides`), whose right side is the one the envelope builds and level 0 scores. seg.thorax -> thorax,
    seg.thigh -> thigh_R, seg.head_neck -> head_neck (its model body is head_and_neck; the ledgers follow the segment name)."""
    name = record["id"].split(".", 1)[1]
    return f"{name}_R" if record.get("sides") else name


def model_bodies(record: dict) -> list:
    """The model body names of a segment record: one for a midline segment, `<body>_right` and `<body>_left` for a bilateral one."""
    body = record["body"]
    return [f"{body}_right", f"{body}_left"] if record.get("sides") else [body]


def read_ledger(root: Path, stem: str) -> Ledger | None:
    path = root / "data" / "envelope" / f"{stem}.yaml"
    rel = path.relative_to(root).as_posix()
    if not path.is_file():
        return None
    try:
        d = _read_yaml(path) or {}
    except yaml.YAMLError as e:
        return Ledger(stem, rel, {}, None, None, None, error=f"does not parse: {str(e).splitlines()[0]}")
    if not isinstance(d, dict):
        return Ledger(stem, rel, {}, None, None, None, error="is not a mapping")
    ivl = d.get("inner_volume_l")
    led = Ledger(stem, rel, dict(ivl) if isinstance(ivl, dict) else {}, d.get("sheet_mass_kg"), d.get("length_mm"), d.get("sections_csv"),
                 skin_volume_l=d.get("skin_volume_l"))
    if not isinstance(led.sections_csv, str) or not led.sections_csv:
        led.error = "has no sections_csv"
        return led
    sec = path.parent / led.sections_csv
    if not sec.is_file():
        led.error = f"names sections_csv {led.sections_csv}, which does not exist"
        return led
    lines = [ln for ln in sec.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.startswith("#")]
    try:
        for row in csv.DictReader(io.StringIO("\n".join(lines))):
            side = ("hw_left_mm", "hw_right_mm") if "hw_left_mm" in row else ("hw_med_mm", "hw_lat_mm")   # trunk / limb ledgers
            led.widths.append((float(row[side[0]]) + float(row[side[1]]), float(row["hw_ant_mm"]) + float(row["hw_post_mm"])))
            if "hw_ant_cover_mm" in row:
                w = {k: float(row[k.replace("_mm", "_cover_mm")]) for k in (*side, "hw_ant_mm", "hw_post_mm")}
                led.cover_widths.append((w[side[0]] + w[side[1]], w["hw_ant_mm"] + w["hw_post_mm"]))
    except (KeyError, ValueError, TypeError) as e:
        led.error = f"{led.sections_csv} lacks a readable half-width column ({e})"
        led.widths, led.cover_widths = [], []
    return led


def inner_box(led: Ledger, shell: str) -> list:
    """[length, the widest left-right, the widest front-back] inside the policy's shell, mm: the box the single-part screen tests against."""
    widths, less = (led.cover_widths, 0.0) if shell == COVER else (led.widths, 2 * shell_mm(shell))
    if not widths:
        raise ValueError(f"{led.sections_csv} has no widths inside {shell}")
    return [float(led.length_mm), max(w[0] for w in widths) - less, max(w[1] for w in widths) - less]


COVER = "cover"             # the policy's shell key for the depth by region (memo 172)


def shell_mm(shell: str) -> float:
    """The thickness of the policy's shell key: t5 -> 5 mm. The cover by region has no one thickness: 0, since a segment's own cover grid replaces it (field.Segment.under)."""
    return 0.0 if shell == COVER else float(shell[1:])
