"""The file writer of a segment's characterization (docs/briefs/ariadne/upper-arm-characterization-brief.md, T11 and Amendment 4; adr-0045 D2).

`characterize(reader, name)` assembles the file from `geometry()` and `loads()`, both read through the one `Reader`, so the file's `consumes` is exactly
what was resolved (G-F3); `render(doc)` writes it deterministically (sorted keys, LF, no timestamp, no path; G-F2). The banner: `generated_by` names this
tool and the snapshot's hash; `inputs` is the sha256 (12 hex) of the canonical JSON of {address: address hash} over `consumes`, the thread's address
hash (CONVENTIONS section 3), so an edit the file did not read leaves it alone.

`errors(doc)` is the file's validation: segment-characterization/1, then the one rule the schema cannot state (Amendment 4, T10b; G-T7): a fall case's
`direction_family.worst` is the row of largest |moment|, with that row's magnitude. `tie_note` is how a governing selection's ties are stated in the
file (T10b): every member up to TIE_LIST_MAX, otherwise the count, the first and last members, and the angle and instant ranges; the full list stays
in `loads()`'s report.
"""
from __future__ import annotations

import json
from pathlib import Path

from .geometry import geometry
from .loads import TIE, loads
from .reader import CharacterizationError, Reader

SCHEMA = "segment-characterization/1"
SCHEMA_FILE = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "segment-characterization-1.schema.json"
WORST_TOL_NM = 1e-3          # N m: a family row's moment components and its magnitude are each rounded to 1e-4, so their norms agree to under 2e-4
WRIST_STATEMENT = ("The loads pose the elbow only; the wrist is held at 0 degrees, as adr-0008 D2 assumes (the brief poses only the elbow, and its decision 5 "
                   "fixes the shoulder). The straight wrist maximises the elbow hinge torque, because wrist flexion moves the hand along the hinge axis, "
                   "toward the midline, and shortens its lever in the flexion plane; for the other wrench components it is not shown to be the worst "
                   "(memo 74 finding 10).")
TIE_LIST_MAX = 5             # the brief's T10b: a tie list longer than this is stated as its count, its first and last members, and its range


def _range(tags, keep, value):
    vals = [value(t) for t in tags if keep(t)]
    return (min(vals), max(vals), len(vals)) if vals else None


def tie_note(tags: list, unit: str):
    """The ties of a governing selection (loads._offer: within TIE of the chosen value) as the file states them, or None when there are none."""
    if not tags:
        return None
    head = f"tied within {TIE:g} {unit} with"
    if len(tags) <= TIE_LIST_MAX:
        return f"{head} " + "; ".join(tags)
    out = f"{head} {len(tags)} others, from {tags[0]!r} to {tags[-1]!r}"
    st = _range(tags, lambda t: t.startswith("static: "), lambda t: float(t.rsplit(", ", 1)[1].split(" deg")[0]))
    sw = _range(tags, lambda t: ", t " in t and not t.startswith("static: "), lambda t: float(t.rsplit(", t ", 1)[1].split(" s")[0]))
    if st:
        out += f"; static rows at {st[2]} angles, {st[0]:g} to {st[1]:g} deg"
    if sw:
        out += f"; swing instants: {sw[2]}, t {sw[0]:.4f} to {sw[1]:.4f} s"
    return out


def _validator():
    import jsonschema
    return jsonschema.Draft202012Validator(json.loads(SCHEMA_FILE.read_text(encoding="utf-8")))


def errors(doc: dict) -> list:
    """Every way `doc` fails the file's contract: the schema's errors, then the family rule the schema cannot state."""
    out = [f"{'/'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}" for e in _validator().iter_errors(doc)]
    falls = doc.get("load_cases", {}).get("fall", []) if isinstance(doc.get("load_cases"), dict) else []
    for i, c in enumerate(falls if isinstance(falls, list) else []):
        fam = c.get("direction_family") if isinstance(c, dict) else None
        if not isinstance(fam, dict) or not fam.get("rows") or not isinstance(fam.get("worst"), dict):
            continue
        where = f"load_cases/fall/{i}/direction_family/worst"
        try:
            mags = [sum(x * x for x in r["moment_nm"]) ** 0.5 for r in fam["rows"]]
            top = max(mags)
            best = [r["gamma_deg"] for r, m in zip(fam["rows"], mags) if m >= top - WORST_TOL_NM]
            w = fam["worst"]
            if w["gamma_deg"] not in best:
                out.append(f"{where}: gamma {w['gamma_deg']:g} is not the row of largest |moment| (gamma {', '.join(f'{b:g}' for b in best)}: {top:.4f} N m)")
            elif abs(w["moment_magnitude_nm"] - top) > WORST_TOL_NM:
                out.append(f"{where}: magnitude {w['moment_magnitude_nm']} N m is not the row's {top:.4f} N m")
        except (KeyError, TypeError) as e:
            out.append(f"{where}: the family cannot be read ({e!r})")
    return out


def output_path(name: str) -> str:
    return f"data/characterization/{name}.json"


def characterize(rd: Reader, name: str) -> dict:
    """{doc: the segment's characterization (segment-characterization/1), report: geometry's and loads()'s reports, which the file does not carry}."""
    from thread import addr
    g = geometry(rd, name)
    L = loads(rd, name)
    part = g["part"]
    ifs = part["interfaces"]
    gov = L["report"]["governing"]
    for itf, rows in L["interfaces"].items():
        if itf not in ifs:
            raise CharacterizationError(f"the loads name an interface {itf} that the geometry does not")
        out = []
        for w in rows:
            w = dict(w)
            note = tie_note(gov[itf][w["governs"]]["tied_with"], "N" if w["governs"].startswith("force") else "N m")
            if note:
                w["note"] = note
            out.append(w)
        ifs[itf]["wrenches"] = out
    part["frame"]["statement"] = part["frame"]["statement"] + " " + WRIST_STATEMENT
    doc = {"schema": SCHEMA, "segment": g["segment"], "side": "right", **part, "load_cases": L["load_cases"]}
    opens = []
    for c in L["load_cases"]["fall"]:
        for o in c.get("open", []):
            if o not in opens:
                opens.append(o)
    if opens:
        doc["open"] = opens
    consumes = rd.consumes
    doc["consumes"] = consumes
    doc["inputs"] = "sha256:" + addr.hash_value({a: rd.build.address_hash(a) for a in consumes})
    doc["generated_by"] = (f"GENERATED by tools/characterization (fy characterize {name}) from the addresses in consumes "
                           f"(snapshot sha256:{rd.build.store.snapshot_sha}). Do not edit; change the inputs and rebuild.")
    return {"doc": doc, "report": {**g["report"], **L["report"]}}


def render(doc: dict) -> bytes:
    return (json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
