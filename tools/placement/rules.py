"""bodyplan/placement.yaml (placement-rules/1) and the distinct contents of every segment (body plans brief 2, sections 1 to 3).

A content is what one segment holds in a body plan: its allowances, its fit-out's tenants and what the chosen splits host there. Two body plans
whose tenants place alike (same id, shape or volume, count, clearance and zone, structure left out) share one content and one run.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field as dc_field
from pathlib import Path

import numpy as np
import yaml

from bodyplan import level0

from . import bodies as bd
from . import solve

RULES = "bodyplan/placement.yaml"
SCHEMA = "placement-rules/1"
ROLES = ("wall", "spread", "reserve", "fixed", "axis", "near", "attached", "float")
VOLUME_TOL = 0.02
KEYS = ("id", "count", "shape", "clearance_mm", "zone")


class RulesError(ValueError):
    """placement.yaml does not cover a content, or a proposed shape is not its tenant's volume."""


def load(root) -> dict:
    doc = yaml.safe_load((Path(root) / RULES).read_text(encoding="utf-8"))
    if doc.get("schema") != SCHEMA:
        raise RulesError(f"{RULES}: schema must be {SCHEMA}")
    return doc


@dataclass
class Content:
    segment: str
    tenants: list                               # level 0's tenant rows with their rule and, for an estimate, its proposed shapes
    plans: list = dc_field(default_factory=list)      # body plan ids
    splits: list = dc_field(default_factory=list)     # the split ids that put something here, over the plans that share it


def rule_for(rules: dict, segment: str, row: dict) -> dict:
    r = (rules["segments"].get(segment) or {}).get(row["id"])
    if r is None:
        raise RulesError(f"{RULES}: {segment} has no rule for the tenant {row['id']!r} (from {row['from']})")
    r = (r.get("by_split") or {}).get(row["from"], {k: v for k, v in r.items() if k != "by_split"})
    if r.get("role") not in ROLES:
        raise RulesError(f"{RULES}: {segment} {row['id']}: role {r.get('role')!r}, choose from {ROLES}")
    return r


def contents(doc: dict, rules: dict) -> list:
    """The distinct contents of every segment, in scope order, from the expanded level 0 document."""
    out = {}
    for plan in doc["plans"]:
        for seg in doc["scope"]:
            rows = level0.contents(doc, plan["fitouts"], plan["splits"], seg)
            tenants = []
            for row in rows:
                t = {k: row[k] for k in KEYS if k in row}
                t.update(name=row["name"], estimate=row["confidence"] == "estimate", rule=rule_for(rules, seg, row))
                if t["rule"]["role"] in ("wall",):
                    t["shape"] = {}                                       # structure: its volume does not tell two placements apart
                if row["id"] in rules["shapes"] and t["rule"]["role"] in ("near", "float", "axis"):
                    t["shapes"] = rules["shapes"][row["id"]]
                tenants.append(t)
            key = seg + json.dumps([{k: v for k, v in t.items() if k != "name"} for t in tenants], sort_keys=True)
            c = out.setdefault(key, Content(seg, tenants))
            c.plans.append(plan["id"])
            c.splits = sorted({*c.splits, *(r["from"] for r in rows if r["from"].startswith("sp."))})
    order = {s: i for i, s in enumerate(doc["scope"])}
    return sorted(out.values(), key=lambda c: order[c.segment])


# ---- a content's bodies -----------------------------------------------------------------------------------------------------------------

def _vol(p) -> float:
    return bd.volume_mm3(p) / 1e6


def _geom(p: dict) -> dict:
    return {k: p[k] for k in ("type", "half", "radius", "diameter", "length") if k in p}


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _pieces(tenant: str, name: str, pieces, clearance: float) -> list:
    out = []
    for i, p in enumerate(pieces):
        R = bd.rotation_to(p["axis"]) if "axis" in p else np.eye(3)
        out.append(bd.Body(f"{name}" + (f" {i + 1}" if len(pieces) > 1 else ""), tenant, [(_geom(p), np.zeros(3))], clearance, free="none", R=R, R0=R,
                           t=np.asarray(p["at"], float)))
    return out


def build(content: Content, rules: dict, space, variant: dict | None = None) -> tuple:
    """(Problem, notes) of a content in its segment's space. `variant`: {"without": tenant id}, {"shape": [tenant id, shape name]} or
    {"scale": [tenant id, volume factor]}; for the levers, which may be combined, {"swap": [tenant id, primitive]} and {"halves": tenant id} (two packs of half the
    volume, each proposed shape cut across its longest side; {"spine_less_mm": x} is the space's, runs.load_space). notes: {"spread": zone -> litres, "not_placed": [...], "estimates": [...]}."""
    variant = variant or {}
    seg = content.segment
    caged = seg == rules["cage"]["segment"]
    movers, choices, statics = [], [], []
    spread, missing, estimates = {}, [], []
    rows = [t for t in content.tenants if t["id"] != variant.get("without")]
    for t in rows:
        r, shape = t["rule"], t["shape"]
        role = r["role"]
        if r.get("not_placed"):
            missing.append({"tenant": t["id"], "what": r["not_placed"]})
        if role == "spread":
            z = t.get("zone", "segment")
            spread[z] = spread.get(z, 0.0) + shape["volume_l"] * t["count"]
        elif role in ("reserve", "fixed"):
            c = t["clearance_mm"] or 0.0
            v = sum(_vol(p) for p in r["pieces"])
            want = shape.get("volume_l")
            if want and r.get("volume_check", True) and abs(v / (want * t["count"]) - 1) > VOLUME_TOL:
                raise RulesError(f"{RULES}: {seg} {t['id']}: its pieces hold {v:.4f} l and the tenant {want * t['count']} l")
            statics += _pieces(t["id"], t["id"], r["pieces"], c)
        elif role in ("near", "float", "axis"):
            mirror, n = bool(r.get("mirror")), t["count"]
            if mirror and n == 1 and "volume_l" in shape:
                n = 2                                                     # one volume for both sides: half of it on each
            if mirror and n % 2:
                raise RulesError(f"{RULES}: {seg} {t['id']}: mirrored, but its count is {n}")
            n = n // 2 if mirror else n
            c = t["clearance_mm"] or 0.0
            options = [(0, _geom(shape), None)] if "volume_l" not in shape else []
            if not options:
                per = shape["volume_l"] * t["count"] / (n * (2 if mirror else 1))
                for k, s in enumerate(t.get("shapes") or []):
                    if abs(_vol(s) / per - 1) > VOLUME_TOL:
                        raise RulesError(f"{RULES}: {t['id']} shape {s['name']}: {_vol(s):.4f} l, and the tenant's part is {per:.4f} l")
                    options.append((k, _geom(s), s["name"]))
                if not options:
                    raise RulesError(f"{RULES}: {t['id']} has a volume and no proposed shape")
                estimates.append(t["id"])
            if variant.get("swap", [None])[0] == t["id"]:
                options = [(0, _geom(variant["swap"][1]), None)]
            if variant.get("halves") == t["id"]:
                n *= 2
                cut = lambda h: [x / 2 if i == int(np.argmax(h)) else x for i, x in enumerate(h)]
                options = [(k, {**s, "half": cut(s["half"])}, nm) for k, s, nm in options]
            if variant.get("shape", [None])[0] == t["id"]:
                options = [o for o in options if o[2] == variant["shape"][1]]
            if variant.get("scale", [None])[0] == t["id"]:
                f = variant["scale"][1] ** (1 / 3)
                options = [(k, {q: ([x * f for x in v] if q == "half" else v if q == "type" else v * f) for q, v in s.items()}, nm) for k, s, nm in options]
            tail = [u for u in rows if u["rule"]["role"] == "attached" and u["rule"]["to"] == t["id"]]
            zone = t.get("zone")
            if r.get("straddles"):
                regions = ["hull"]
            elif not caged:
                regions = ["any"]
            else:
                regions = ["inside-cage"] if zone == "inside-cage" else ["outside-cage"] if zone else ["inside-cage", "outside-cage"]
            combos = [([(s, np.zeros(3))], {t["id"]: nm} if nm else {}, 0.0) for _, s, nm in options]
            for u in tail:
                ends = u["rule"].get("shapes") or [u["rule"]["shape"]]
                if variant.get("shape", [None])[0] == u["id"]:
                    ends = [e for e in ends if e["name"] == variant["shape"][1]]
                if any("name" in e for e in ends):
                    estimates.append(u["id"])
                for e in ends:
                    v = _vol(e) + e.get("rest_l", 0.0)
                    if "volume_l" in u["shape"] and abs(v / u["shape"]["volume_l"] - 1) > VOLUME_TOL:
                        raise RulesError(f"{RULES}: {u['id']}: its shape holds {v:.4f} l and the tenant {u['shape']['volume_l']} l")
                combos = [(parts + [(_geom(e), np.array([0.0, 0.0, parts[0][0]["length"] / 2 + e["length"] / 2]))], {**nms, **({u["id"]: e["name"]} if "name" in e else {})},
                           rest + e.get("rest_l", 0.0)) for parts, nms, rest in combos for e in ends]
            opts = [solve.Choice(parts, reg, nms) for parts, nms, _ in combos for reg in regions]
            rest = max(c_[2] for c_ in combos)
            if rest:                                                      # what a proposed shape leaves out is room to find, the most any of them leaves
                spread["segment"] = spread.get("segment", 0.0) + rest
            tilt = r.get("tilt")
            for j in range(n):
                b = bd.Body(t["id"] + (f" {j + 1}" if n > 1 else "") + "".join(f" + {u['id']}" for u in tail), t["id"], opts[0].shapes, c, side=-1 if mirror else 0,
                            ignores=frozenset(r.get("ignores") or ()), estimate=t["estimate"])
                if "point" in r:
                    b.point = np.asarray(r["point"], float)
                b.within = r.get("within_mm")
                b.z_range = tuple(r["z_mm"]) if "z_mm" in r else None
                if tilt:
                    rule = (_unit(tilt["axis"]), float(np.radians(tilt["max_deg"])))
                    if tilt.get("across"):
                        b.slab_cone = rule
                    else:
                        b.cone, b.signed = rule, bool(tail)
                if role == "axis":
                    b.free, b.line, b.slide = "slide", _unit(r["line"]), tuple(float(x) for x in r["slide_mm"])
                    b.R0 = b.R = bd.rotation_to(b.line)
                movers.append(b), choices.append(list(opts))
        elif role == "attached" and not any(u["id"] == r["to"] for u in rows):
            continue
    for k in (rules.get("keep_out") or {}).get(seg) or []:
        statics += _pieces(k["name"], k["name"], [k], 0.0)
    return solve.Problem(space, movers, choices, statics), {"spread": spread, "not_placed": missing, "estimates": estimates}
