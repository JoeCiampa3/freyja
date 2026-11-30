"""The file writer of a segment's characterization (docs/briefs/ariadne/upper-arm-characterization-brief.md, T11 and Amendment 4; adr-0045 D2).

`errors(doc)` is the file's validation: segment-characterization/1, then the one rule the schema cannot state (Amendment 4, T10b; G-T7): a fall case's
`direction_family.worst` is the row of largest |moment|, with that row's magnitude. `tie_note` is how a governing selection's ties are stated in the
file (T10b): every member up to TIE_LIST_MAX, otherwise the count, the first and last members, and the angle and instant ranges; the full list stays
in `loads()`'s report.
"""
from __future__ import annotations

import json
from pathlib import Path

from .loads import TIE

SCHEMA = "segment-characterization/1"
SCHEMA_FILE = Path(__file__).resolve().parents[2] / "docs" / "schemas" / "segment-characterization-1.schema.json"
WORST_TOL_NM = 1e-3          # N m: a family row's moment components and its magnitude are each rounded to 1e-4, so their norms agree to under 2e-4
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
