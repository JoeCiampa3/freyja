"""dg-012, helper build: what the four build_*.py generators share. Reads data/, writes nothing. Imports the scorer's own volume rule so that
no number here can differ from score.md."""
import json
import math
import re
from pathlib import Path

import yaml

from score import PKG, SOURCED, has_size, volume_l

REPO = PKG.parents[2]
BILATERAL = {"seg.thigh", "seg.shank", "seg.foot", "seg.upper_arm", "seg.forearm", "seg.hand"}
SHOULDER = "shoulder"  # not a Harmonia segment: the thorax rows whose note says "zone: shoulder"
ORDER = [("seg.thorax", "Chest"), ("seg.abdomen", "Belly"), ("seg.pelvis", "Pelvis"), ("seg.thigh", "Thigh"),
         (SHOULDER, "Shoulder parts"), ("seg.upper_arm", "Upper arm"), ("seg.shank", "Shank"), ("seg.foot", "Foot"),
         ("seg.forearm", "Forearm"), ("seg.hand", "Hand"), ("seg.head_neck", "Head and neck")]
NAME = dict(ORDER)
MARGIN_WORDS = {"cable_strength_at_motor_peak": "rope at motor peak", "envelope": "torque at speed", "recurring_peak": "repeated peak", "tail": "rare peak", "thermal": "heat", "life": "life",
                "speed_over_required_set": "speed over the whole required set"}
# Parts two helpers both counted: (row that keeps the count, row to leave out, why). Volumes and masses are read from the rows.
DOUBLE_COUNTED = []  # none left: the encoder rows were split by joint (notes/fix.md)


def load_rows():
    rows = []
    for f in sorted((PKG / "data/components").glob("*.yaml")):
        for r in yaml.safe_load(f.read_text()) or []:
            r["_file"] = f.name
            rows.append(r)
    return rows


def load_options():
    """[(file name, shortlist, option)] in file order."""
    out = []
    for f in sorted((PKG / "data/shortlists").glob("*.yaml")):
        d = yaml.safe_load(f.read_text()) or {}
        out += [(f.name, d, o) for o in d.get("options") or []]
    return out


def load_score():
    return {o["id"]: o for o in json.loads((PKG / "data/derived/score.json").read_text())["options"]}


def count(r):
    return r.get("count", 1) or 1


def litres(r):
    return (volume_l(r) or 0.0) * count(r)


def kilos(r):
    return (r.get("mass_kg") or 0.0) * count(r)


def is_common(r):
    return not r.get("option_of") and not r.get("case")


def is_sourced(r):
    return bool(has_size(r) and r.get("source_kind") in SOURCED)


def group(r):
    if r["segment"] == "seg.thorax" and re.search(r"zone:? shoulder", str(r.get("note") or "")):
        return SHOULDER
    return r["segment"]


def range_is_total(r):
    """True when a row's range entries give the whole count, not one piece (some helpers wrote totals)."""
    v, n = volume_l(r), count(r)
    return bool(n > 1 and v and any(math.isclose(e.get("volume_l") or 0, v * n, rel_tol=0.02) for e in r.get("range") or []))


def range_totals(r):
    """[(assumes, litres, kg)] for the whole count of the row."""
    k = 1 if range_is_total(r) else count(r)
    return [(e.get("assumes", ""), (e.get("volume_l") or 0.0) * k, (e.get("mass_kg") or 0.0) * k) for e in r.get("range") or []]


def worst_margin(o):
    """(u, row name) over every pass/fail margin the option carries. The five standard rows, the arm's speed row and the
    rope strength row (r1_cable_strength.py) all decide `passes`. Sensitivity entries (worst_at_friction_*) are left out."""
    us = [(e["u"], k) for k, e in (o.get("margins") or {}).items() if isinstance(e, dict) and e.get("u") is not None and not k.startswith("worst_at")]
    return max(us) if us else (None, "")


def room(o):
    """The option's room state in words. `passes` in the shortlists is load only."""
    s = o["fit_state"]
    return {"fits-checked": "fits, checked", "not-placed": "not placed", "does-not-fit": "does not fit"}[s] + (f": {o['fit_miss']}" if s == "does-not-fit" else f": {o['fit_note']}" if o.get("fit_note") else "")


def usable(o):
    """Holds the loads and is not known to miss the room."""
    return bool(o["passes"]) and o["fit_state"] != "does-not-fit"


def stats(rows):
    n = len(rows)
    s = dict(rows=n, settled=0, estimated=0, unknown=0)
    for r in rows:
        s[r["status"]] += 1
    s["sourced"] = sum(is_sourced(r) for r in rows)
    s["share"] = s["sourced"] / n if n else 0.0
    com = [r for r in rows if is_common(r)]
    s["common"] = len(com)
    s["common_l"], s["common_kg"] = sum(map(litres, com)), sum(map(kilos, com))
    s["common_unsized"] = sum(not has_size(r) for r in com)
    return s


def num(x, d=3):
    return f"{x:.{d}f}".rstrip("0").rstrip(".") if x else "0"
