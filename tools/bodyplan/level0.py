"""Level 0 (body plans brief 1, T2): join the fit-outs and splits into body plans and screen each by volume and mass bookkeeping.

A body plan is one fit-out for every segment in scope and one split for every subject in play, where every involved segment that is in
scope has a fit-out listing the chosen split under `supports`. Its id is `bp.` and the first 12 hex of the sha256 of its sorted fit-out and
split ids joined by newlines.

For one body plan, a segment's contents are its allowances, its fit-out's tenants and what each chosen split hosts in it.
- Volume: a primitive grown by its clearance on every face (cylinder D + 2c by L + 2c; box 2c on each edge; capsule radius r + c, the
  straight length unchanged), times count, times inside_fraction; volume_l as written times count (and inside_fraction, default 1). Fill
  is contents over the ledger's inner_volume_l[policy.shell].
- Band: clear at fill <= fill_clear, tight at fill <= fill_tight, else over, compared on the fill rounded as written (0.001 %), so a
  fill exactly on a line is in the lower band. A body plan takes its worst segment's band.
- Single-part screen (necessary only): each primitive tenant with inside_fraction 1, without clearance, sorted extents against the sorted
  inner bounding box (length by the widest left-right by the widest front-back over the section stations, both widths less twice the
  shell thickness). One failure marks the plan blocked.
- Mass: contents (mass x count x inside_fraction) against the ledger's sheet mass. Never changes a band or the rank. The whole-body
  centre-of-mass shift places each scoped segment's mass difference at its body's centre of mass in the model's zero pose (both sides
  of a bilateral segment), every other body at its model mass (equal to the sheet's by check.mjcf.mass_closure).
Rank: clear, tight, over, blocked; inside a band by worst-segment fill, then mean fill, then id.

Zones (body plans brief 1b), only when bodyplan/zones.yaml exists: a segment may declare zones, each with a usable volume read by address from
an analysis output. A zone's contents are the segment's tenants that name it; fill and band as for a segment; tenants that name no zone count
against the segment only (the segment's walls, allowances that form the zones' boundary, are not counted as unzoned), and each zone also reports the fill it would have if every one of them went there (`fill_if_unzoned_pct`, never
banded). A zone marked `banded: false` (filled solid, like padding) is clear up to 100 % and over past it. A body plan takes the worst band
of its segments and their zones; the rank inside a band is unchanged. Without a zones file no key
of level0.json changes (gate G1).

Memo 110 (every segment in scope) adds two views that do not depend on the rank, because a segment that is full in every plan sets every
plan's band and hides the other choices: `segments[seg]` gains the fill range, bands and number of distinct contents over all plans, and
`reach[subject][split]["segments"]` what the split itself adds to each segment it involves (fill is additive, so that is one number
whatever else is chosen) and the fill range there over the plans that use it. The file (bodyplan-level0/2) stores each segment's distinct
contents once under `local[seg]` and each plan as one line that picks them by index (`pick`, in scope order); `expand` gives back the
document `build_doc` made.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from . import load as ld
from . import validate as vd

BANDS = ("clear", "tight", "over", "blocked")
OUT_JSON = "bodyplan/derived/level0.json"
OUT_MD = "bodyplan/STATUS.md"
GENERATED_BY = "fy bodyplan build (tools/bodyplan/level0.py)"
SCHEMA = "bodyplan-level0/2"
PLAN_KEYS = ("id", "rank", "band", "worst_segment", "worst_fill_pct", "mean_fill_pct", "mass_diff_kg", "com_shift_mm")


def r_l(x):
    return round(x + 0.0, 4)


def r_kg(x):
    return round(x + 0.0, 3)


def r_pct(x):
    return round(x + 0.0, 3)


def r_mm(x):
    return round(x + 0.0, 2)


# ---- one tenant ---------------------------------------------------------------------------------------------------------------------

def _radius(p: dict) -> float:
    return p["radius"] if "radius" in p else p["diameter"] / 2


def tenant_volume_l(t: dict, policy: dict) -> float:
    """The volume a tenant counts in its segment, litres: grown by clearance, times count and inside_fraction."""
    n = t.get("count", 1) * t.get("inside_fraction", 1.0)
    if "volume_l" in t:
        return t["volume_l"] * n
    c = t.get("clearance_mm", policy["clearance_mm"])
    p = t["primitive"]
    if p["type"] == "box":
        v = math.prod(2 * h + 2 * c for h in p["half"])
    elif p["type"] == "cylinder":
        r = _radius(p) + c
        v = math.pi * r * r * (p["length"] + 2 * c)
    else:  # capsule: the radius grows by c, the straight length does not
        r = _radius(p) + c
        v = math.pi * r * r * p["length"] + 4 / 3 * math.pi * r ** 3
    return v / 1e6 * n


def extents_mm(p: dict) -> list:
    """A primitive's three full extents without clearance, sorted descending."""
    if p["type"] == "box":
        e = [2 * h for h in p["half"]]
    elif p["type"] == "cylinder":
        e = [2 * _radius(p)] * 2 + [p["length"]]
    else:
        e = [2 * _radius(p)] * 2 + [p["length"] + 2 * _radius(p)]
    return sorted((float(x) for x in e), reverse=True)


def band(fill_pct: float, policy: dict) -> str:
    if fill_pct <= r_pct(policy["fill_clear"] * 100):
        return "clear"
    if fill_pct <= r_pct(policy["fill_tight"] * 100):
        return "tight"
    return "over"


def tenant_row(t: dict, origin: str, policy: dict) -> dict:
    """The normalised tenant as level0.json lists it."""
    n = t.get("count", 1) * t.get("inside_fraction", 1.0)
    return {"id": t["id"], "name": t["name"], "from": origin, "count": t.get("count", 1), "inside_fraction": t.get("inside_fraction", 1.0),
            "shape": t.get("primitive") or {"volume_l": t["volume_l"]},
            "clearance_mm": None if "volume_l" in t else t.get("clearance_mm", policy["clearance_mm"]),
            "volume_l": r_l(tenant_volume_l(t, policy)), "mass_each_kg": t["mass_kg"], "mass_kg": r_kg(t["mass_kg"] * n),
            "heat_w": None if t.get("heat_w") is None else r_l(t["heat_w"] * t.get("count", 1)),
            "confidence": t["confidence"], "source": t.get("source"), **({"zone": t["zone"]} if "zone" in t else {})}


def allowance_mass(t: dict, led: ld.Ledger, shell: str) -> dict:
    """An allowance with its mass: one written with `wall_kg_per_l` weighs the ledger's wall, skin volume less inner volume at the policy
    shell, at that density, so a rebuilt ledger moves it and no copy of a ledger volume is typed (memo 146). Others pass unchanged."""
    if "wall_kg_per_l" not in t:
        return t
    outer, inner = led.skin_volume_l, led.inner_volume_l[shell]
    return {**t, "mass_kg": r_kg((outer - inner) * t["wall_kg_per_l"]),
            "source": f"{t['source'] + '; ' if t.get('source') else ''}({outer} - {inner}) l at {t['wall_kg_per_l']} kg/l"}


# ---- the join -----------------------------------------------------------------------------------------------------------------------

def _join(segs: list, fitouts: dict, subjects: dict, scope: set, count_only: bool = False):
    """Yield (fit-out choice, split choice) for every body plan. `fitouts` is seg -> [fit-out dicts], `subjects` subject -> [live splits].
    Depth-first over the scoped segments; a branch dies as soon as some subject has no split that every chosen fit-out it involves can
    host. At a leaf every subject's admissible splits are known, and the body plans are their product. With count_only it yields each
    leaf's product size instead, so counting past max_plans never enumerates. An empty scope has no body plan."""
    def admissible(subject, chosen):
        out = []
        for sp in subjects[subject]:
            ok = True
            for seg in sp.get("hosts") or {}:
                if seg in scope and seg in chosen and sp["id"] not in chosen[seg]["supports"].get(subject, []):
                    ok = False
                    break
            if ok:
                out.append(sp)
        return out

    def walk(i, chosen):
        if any(not admissible(s, chosen) for s in subjects):
            return
        if i == len(segs):
            lists = [(s, admissible(s, chosen)) for s in sorted(subjects)]
            yield (dict(chosen), lists)
            return
        for fo in fitouts[segs[i]]:
            chosen[segs[i]] = fo
            yield from walk(i + 1, chosen)
            del chosen[segs[i]]

    if not segs:
        return
    for chosen, lists in walk(0, {}):
        if count_only:
            yield math.prod(len(sps) for _, sps in lists)
        else:
            yield from _product(chosen, lists)


def _product(chosen, lists, acc=None):
    acc = acc or {}
    if not lists:
        yield chosen, dict(acc)
        return
    (s, sps), rest = lists[0], lists[1:]
    for sp in sps:
        acc[s] = sp
        yield from _product(chosen, rest, acc)
    acc.pop(s, None)


def plan_id(fitout_ids, split_ids) -> str:
    return "bp." + hashlib.sha256("\n".join(sorted([*fitout_ids, *split_ids])).encode()).hexdigest()[:12]


# ---- the document -------------------------------------------------------------------------------------------------------------------

def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)  # a YAML date in a record hashes as text


def segments_used(inp: ld.Inputs) -> list:
    """The scope and every segment a split names: the segments whose records and ledgers the build reads."""
    return sorted(set(vd.scope_of(inp)) | {s for src in inp.split_sets.values() for sp in vd.splits_in(src) for s in vd.hosts_of(sp)})


def inputs_hash(inp: ld.Inputs) -> str:
    """sha256 (12 hex) of what the build reads: every authored bodyplan file's text, the records it names, the ledger values it uses and
    the model file's hash. Ledger values, not ledger bytes, so a rebuilt ledger with the same numbers does not stale the board. Needs no
    mujoco, so the app can tell a stale board without building."""
    from . import com
    segs = segments_used(inp)
    h = {"policy": inp.policy.text if inp.policy else None, "allowances": inp.allowances.text if inp.allowances else None,
         "splits": {k: s.text for k, s in inp.split_sets.items()}, "fitouts": {k: s.text for k, s in inp.fitouts.items()},
         "records": {k: inp.records.get(k) for k in sorted(set(segs) | {k for k in inp.split_sets if k.startswith("jnt.")})},
         "ledgers": {}, "model": com.model_hash(inp.root)}
    if inp.zones is not None:
        h["zones"] = {"text": inp.zones.text, "values": zone_volumes(inp)}
    for seg in segs:
        rec = inp.records.get(seg)
        if isinstance(rec, dict) and "id" in rec:
            led = inp.ledger(ld.ledger_stem(rec))
            if led:
                h["ledgers"][led.stem] = [led.inner_volume_l, led.sheet_mass_kg, led.length_mm, led.widths, led.skin_volume_l]
    return hashlib.sha256(_canon(h).encode()).hexdigest()[:12]


def zone_volumes(inp: ld.Inputs) -> dict:
    """seg -> zone id -> (address, value or None) for a zones file that parsed; {} otherwise."""
    d = inp.zones.data if inp.zones is not None else None
    if not isinstance(d, dict) or not isinstance(d.get("segments"), dict):
        return {}
    out = {}
    for seg, e in sorted(d["segments"].items()):
        try:
            out[seg] = {}
            for z in e["zones"]:
                addr, err = vd.zone_address(e, z)
                out[seg][z["id"]] = (addr, None if err else ld.zone_value(inp.root, e["file"], addr)[0])
        except (KeyError, TypeError, AttributeError):
            out[seg] = None
    return out


def _segment_info(inp: ld.Inputs, seg: str, policy: dict) -> dict:
    rec = inp.records[seg]
    led = inp.ledger(ld.ledger_stem(rec))
    shell = ld.shell_mm(policy["shell"])
    box = [float(led.length_mm), max(w[0] for w in led.widths) - 2 * shell, max(w[1] for w in led.widths) - 2 * shell]
    return {"ledger": led.path, "usable_l": led.inner_volume_l[policy["shell"]], "sheet_mass_kg": led.sheet_mass_kg,
            "box_mm": [r_mm(x) for x in box], "bilateral": bool(rec.get("sides")), "model_bodies": ld.model_bodies(rec)}


def build_doc(inp: ld.Inputs, model) -> dict:
    """The whole level0.json document. `model` is {"bodies": {name: {"mass_kg", "pos_mm"}}, "hash"} or None (no centre-of-mass shift)."""
    problems = vd.validate(inp)
    scope = vd.scope_of(inp)
    play = vd.subjects_in_play(inp, scope)
    doc = {"schema": SCHEMA, "generated_by": GENERATED_BY, "scope": scope, "subjects_in_play": play, "problems": [str(p) for p in problems],
           "plans": [], "stopped": None, "notes": [], "open_ports": [], "segments": {}, "allowances": {}, "fitouts": {}, "subjects": {},
           "reach": {}, "counts": {"plans": 0, **{b: 0 for b in BANDS}}, "policy": None}
    if not scope and not problems:
        doc["notes"].append("no segment has a fit-out that is not retired, so there is no scope and no body plan")
    if model is None:
        doc["notes"].append("no model was read (sim/models/freyja.xml or mujoco missing): no centre-of-mass shift")
    doc["inputs"] = inputs_hash(inp)
    if problems:
        return doc
    policy = {k: v for k, v in inp.policy.data.items() if k != "schema"}
    doc["policy"] = policy
    for seg in scope:
        doc["segments"][seg] = _segment_info(inp, seg, policy)
    if inp.zones is not None:
        vols = zone_volumes(inp)
        doc["zones"] = {seg: {"file": e["file"], "params": e["params"], "source": e.get("source"), "walls": e.get("walls") or [],
                              "zones": {z["id"]: {"name": z["name"], "at": vols[seg][z["id"]][0], "usable_l": vols[seg][z["id"]][1],
                                                  **({"use": z["use"]} if "use" in z else {}),
                                                  **({"banded": False} if z.get("banded") is False else {})}
                                        for z in e["zones"]}}
                        for seg, e in sorted(inp.zones.data["segments"].items()) if seg in scope}
    allow = inp.allowances.data["segments"]
    doc["allowances"] = {seg: [tenant_row(allowance_mass(t, inp.ledger(ld.ledger_stem(inp.records[seg])), policy["shell"]), "allowance", policy)
                               for t in allow.get(seg, [])] for seg in scope}
    fitouts = {seg: [] for seg in scope}
    for fid, src in sorted(inp.fitouts.items()):
        d = src.data
        doc["fitouts"][fid] = {"segment": d["segment"], "status": d["status"], "summary": d["summary"], "source": d.get("source"),
                               "answers": d.get("answers"), "retired_because": d.get("retired_because"), "supports": d["supports"],
                               "tenants": [tenant_row(t, fid, policy) for t in d["tenants"]], "file": src.path,
                               **({"restates": d["restates"]} if d.get("restates") else {})}
        if vd.live(d):
            fitouts[d["segment"]].append(d)
    subjects = {}
    for subject, src in sorted(inp.split_sets.items()):
        d = src.data
        doc["subjects"][subject] = {"summary": d["summary"], "file": src.path, "in_play": subject in play, "splits": {
            sp["id"]: {"status": sp["status"], "summary": sp["summary"], "source": sp.get("source"), "answers": sp.get("answers"),
                       "retired_because": sp.get("retired_because"), "drives": sp.get("drives"), "involves": vd.involved(sp),
                       "hosts": {seg: [tenant_row(t, sp["id"], policy) for t in ts] for seg, ts in sorted(sp["hosts"].items())}}
            for sp in d["splits"]}}
        if subject in play:
            subjects[subject] = [sp for sp in d["splits"] if vd.live(sp)]
            for sp in subjects[subject]:
                for seg in vd.involved(sp):
                    if seg not in scope:
                        doc["open_ports"].append({"subject": subject, "split": sp["id"], "segment": seg})
    doc["open_ports"].sort(key=lambda p: (p["subject"], p["split"], p["segment"]))

    # ---- count first, so that a stop evaluates nothing
    n = sum(_join(scope, fitouts, subjects, set(scope), count_only=True))
    if n > policy["max_plans"]:
        doc["stopped"] = {"count": n, "max_plans": policy["max_plans"]}
        doc["counts"]["plans"] = doc["stopped"]["count"]
        return doc

    plans = []
    for fos, sps in _join(scope, fitouts, subjects, set(scope)):
        plans.append(_score(doc, policy, {s: fo["id"] for s, fo in fos.items()}, {s: sp["id"] for s, sp in sps.items()}, model))
    plans.sort(key=lambda p: (BANDS.index(p["band"]), p["worst_fill_pct"], p["mean_fill_pct"], p["id"]))
    for i, p in enumerate(plans, 1):
        p["rank"] = i
    doc["plans"] = plans
    doc["counts"] = {"plans": len(plans), **{b: sum(p["band"] == b for p in plans) for b in BANDS}}
    for subject in sorted(subjects):
        doc["reach"][subject] = {}
        for sp in subjects[subject]:
            using = [p for p in plans if p["splits"][subject] == sp["id"]]
            best = using[0] if using else None
            doc["reach"][subject][sp["id"]] = {"plans": len(using), "best_rank": best and best["rank"], "best_band": best and best["band"],
                                               "best_worst_fill_pct": best and best["worst_fill_pct"],
                                               "best_worst_segment": best and best["worst_segment"],
                                               "segments": _split_costs(doc, policy, subject, sp["id"], using)}
    for seg in scope:
        fills = [p["segments"][seg]["fill_pct"] for p in plans]
        doc["segments"][seg].update({"configs": len({_canon(_local_key(doc, p, seg)) for p in plans}),
                                     "fill_min_pct": min(fills) if fills else None, "fill_max_pct": max(fills) if fills else None,
                                     "bands": sorted({p["segments"][seg]["band"] for p in plans}, key=BANDS.index)})
    return doc


def _split_costs(doc: dict, policy: dict, subject: str, split_id: str, using: list) -> dict:
    """What one split puts in each scoped segment it involves (volume as level 0 counts it, points of that segment's usable volume, mass),
    and that segment's fill range over the body plans that use the split."""
    sp = doc["subjects"][subject]["splits"][split_id]
    out = {}
    for seg in sp["involves"]:
        if seg not in doc["scope"]:
            continue
        rows = sp["hosts"].get(seg, [])
        vol = sum(_raw_volume(r, policy) for r in rows)
        fills = [p["segments"][seg]["fill_pct"] for p in using]
        out[seg] = {"adds_l": r_l(vol), "adds_pct": r_pct(vol / doc["segments"][seg]["usable_l"] * 100),
                    "adds_kg": r_kg(sum(r["mass_each_kg"] * r["count"] * r["inside_fraction"] for r in rows)),
                    "fill_min_pct": min(fills) if fills else None, "fill_max_pct": max(fills) if fills else None}
    return out


def contents(doc: dict, fitouts: dict, splits: dict, seg: str) -> list:
    """The tenant rows of one segment in one body plan: allowances (less those its fit-out restates), then the fit-out's, then each chosen split's (by subject)."""
    fo = doc["fitouts"][fitouts[seg]]
    rows = [r for r in doc["allowances"].get(seg, []) if r["id"] not in fo.get("restates", ())]
    rows += fo["tenants"]
    for subject in sorted(splits):
        rows += doc["subjects"][subject]["splits"][splits[subject]]["hosts"].get(seg, [])
    return rows


def _raw_volume(row: dict, policy: dict) -> float:
    """The unrounded volume of a tenant row (the sums use these, then round once)."""
    t = {"count": row["count"], "inside_fraction": row["inside_fraction"]}
    if "volume_l" in row["shape"] and "type" not in row["shape"]:
        t["volume_l"] = row["shape"]["volume_l"]
    else:
        t["primitive"], t["clearance_mm"] = row["shape"], row["clearance_mm"]
    return tenant_volume_l(t, policy)


def _score(doc: dict, policy: dict, fitouts: dict, splits: dict, model) -> dict:
    segs, blocked, raw_fill, raw_zone = {}, [], {}, {}
    for seg in doc["scope"]:
        info = doc["segments"][seg]
        rows = contents(doc, fitouts, splits, seg)
        vols = [_raw_volume(r, policy) for r in rows]
        vol = sum(vols)
        est = sum(v for v, r in zip(vols, rows) if r["confidence"] == "estimate")
        mass = sum(r["mass_each_kg"] * r["count"] * r["inside_fraction"] for r in rows)
        heat = sum(r["heat_w"] for r in rows if r["heat_w"] is not None)
        raw_fill[seg] = vol / info["usable_l"] * 100
        fill = r_pct(raw_fill[seg])
        segs[seg] = {"volume_l": r_l(vol), "usable_l": info["usable_l"], "fill_pct": fill, "band": band(fill, policy),
                     "mass_kg": r_kg(mass), "sheet_mass_kg": info["sheet_mass_kg"], "mass_diff_kg": r_kg(mass - info["sheet_mass_kg"]),
                     "estimate_share_pct": r_pct(100 * est / vol) if vol > 0 else 0.0, "heat_w": r_l(heat), "tenants": len(rows)}
        if seg in doc.get("zones", {}):
            walls = set(doc["zones"][seg]["walls"])
            unzoned = sum(v for v, r in zip(vols, rows) if "zone" not in r and not (r["from"] == "allowance" and r["id"] in walls))
            segs[seg]["unzoned_l"] = r_l(unzoned)
            segs[seg]["zones"] = {}
            for zid, z in doc["zones"][seg]["zones"].items():
                zv = sum(v for v, r in zip(vols, rows) if r.get("zone") == zid)
                zf = r_pct(zv / z["usable_l"] * 100)
                raw_zone[(seg, zid)] = zv / z["usable_l"] * 100
                segs[seg]["zones"][zid] = {"volume_l": r_l(zv), "usable_l": z["usable_l"], "fill_pct": zf, "band": band(zf, policy),
                                           "fill_if_unzoned_pct": r_pct((zv + unzoned) / z["usable_l"] * 100)}
                if z.get("banded") is False:          # filled solid (padding): clear up to full, over past it
                    segs[seg]["zones"][zid].update(band="clear" if zf <= 100.0 else "over", banded=False)
        box = sorted(info["box_mm"], reverse=True)
        for r in rows:
            if "type" in r["shape"] and r["inside_fraction"] == 1.0:
                ext = extents_mm(r["shape"])
                if any(e > b for e, b in zip(ext, box)):
                    blocked.append({"segment": seg, "tenant": r["id"], "from": r["from"], "extents_mm": [r_mm(e) for e in ext], "box_mm": box})
    worst = max(doc["scope"], key=lambda s: (raw_fill[s], s))
    worst_band = max([segs[s]["band"] for s in segs] + [z["band"] for s in segs for z in segs[s].get("zones", {}).values()],
                     key=BANDS.index)
    total_dm = sum(segs[s]["mass_diff_kg"] * (2 if doc["segments"][s]["bilateral"] else 1) for s in segs)
    out = {"id": plan_id(fitouts.values(), splits.values()), "fitouts": dict(sorted(fitouts.items())), "splits": dict(sorted(splits.items())),
           "band": "blocked" if blocked else worst_band, "blocked": blocked, "worst_segment": worst, "worst_fill_pct": segs[worst]["fill_pct"],
           "mean_fill_pct": r_pct(sum(raw_fill.values()) / len(raw_fill)), "segments": segs, "mass_diff_kg": r_kg(total_dm),
           "com_shift_mm": _com_shift(doc, segs, model)}
    if raw_zone:
        ws, wz = max(raw_zone, key=lambda k: (raw_zone[k], k))
        out["worst_zone"] = {"segment": ws, "zone": wz, "fill_pct": segs[ws]["zones"][wz]["fill_pct"]}
    return out


def _com_shift(doc: dict, segs: dict, model):
    if model is None:
        return None
    bodies = model["bodies"]
    m0 = sum(b["mass_kg"] for b in bodies.values())
    first = [sum(b["mass_kg"] * b["pos_mm"][i] for b in bodies.values()) for i in (0, 2)]
    dm_total, moment = 0.0, [0.0, 0.0]
    for seg, s in segs.items():
        for body in doc["segments"][seg]["model_bodies"]:
            if body not in bodies:
                return None
            dm = s["mass_kg"] - s["sheet_mass_kg"]
            dm_total += dm
            moment = [moment[k] + dm * bodies[body]["pos_mm"][i] for k, i in enumerate((0, 2))]
    old = [f / m0 for f in first]
    new = [(first[k] + moment[k]) / (m0 + dm_total) for k in range(2)]
    return {"dx": r_mm(new[0] - old[0]), "dz": r_mm(new[1] - old[1])}


# ---- writing ------------------------------------------------------------------------------------------------------------------------

def _local_key(doc: dict, p: dict, seg: str) -> dict:
    """What decides a segment's contents in one plan: its fit-out and the chosen splits that involve it."""
    return {"fitout": p["fitouts"][seg],
            "splits": {s: v for s, v in sorted(p["splits"].items()) if seg in doc["subjects"][s]["splits"][v]["involves"]}}


def compact(doc: dict) -> dict:
    """The document as level0.json stores it: each scoped segment's distinct contents once under local[seg] (fit-out, the splits that
    involve it, its level 0 numbers and its single-part screen failures), in order of first use by rank, and each plan as PLAN_KEYS plus
    `pick`, one index into local[seg] per scoped segment in scope order."""
    out = {k: v for k, v in doc.items() if k != "plans"}
    local = {seg: [] for seg in doc["scope"]}
    index = {seg: {} for seg in doc["scope"]}
    rows = []
    for p in doc["plans"]:
        pick = []
        for seg in doc["scope"]:
            entry = {**_local_key(doc, p, seg), **p["segments"][seg], "blocked": [b for b in p["blocked"] if b["segment"] == seg]}
            k = _canon(entry)
            if k not in index[seg]:
                index[seg][k] = len(local[seg])
                local[seg].append(entry)
            pick.append(index[seg][k])
        # every plan-level key that is not per segment (PLAN_KEYS, and worst_zone when zones are declared) stays on the row
        rows.append({**{k: v for k, v in p.items() if k not in ("fitouts", "splits", "segments", "blocked")}, "pick": pick})
    out["local"], out["plans"] = local, rows
    return out


def expand(stored: dict) -> dict:
    """The inverse of compact: every plan with its fitouts, splits, segments and blocked list, as build_doc made it."""
    doc = {k: v for k, v in stored.items() if k != "local"}
    local = stored.get("local") or {}
    plans = []
    for row in stored.get("plans", []):
        p = {k: v for k, v in row.items() if k != "pick"}
        p.update({"fitouts": {}, "splits": {}, "segments": {}, "blocked": []})
        for seg, i in zip(stored["scope"], row["pick"]):
            e = local[seg][i]
            p["fitouts"][seg] = e["fitout"]
            p["splits"].update(e["splits"])
            p["segments"][seg] = {k: v for k, v in e.items() if k not in ("fitout", "splits", "blocked")}
            p["blocked"] += e["blocked"]
        p["fitouts"] = dict(sorted(p["fitouts"].items()))
        p["splits"] = dict(sorted(p["splits"].items()))
        plans.append(p)
    doc["plans"] = plans
    return doc


def read(path) -> dict:
    """level0.json, expanded."""
    return expand(json.loads(Path(path).read_text(encoding="utf-8")))


def dumps(doc: dict) -> str:
    """The compact document, sorted keys, one plan per line (so a diff of the file shows which plans moved)."""
    c = compact(doc)
    rows = c.pop("plans")
    c["plans"] = "\x00PLANS\x00"
    text = json.dumps(c, sort_keys=True, indent=1, ensure_ascii=False)
    body = "[\n" + ",\n".join("  " + json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows) + "\n ]" if rows else "[]"
    return text.replace('"\\u0000PLANS\\u0000"', body) + "\n"


def build_cli(root, model="auto", say=print) -> int:
    """`fy bodyplan build`: write level0.json and STATUS.md. Exit 1 on a validation problem or a max_plans stop (the files say which)."""
    from . import render
    root = Path(root)
    if model == "auto":
        from . import com
        model = com.read_model(root)
    inp = ld.load(root)
    doc = build_doc(inp, model)
    out = root / OUT_JSON
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(dumps(doc), encoding="utf-8", newline="\n")
    (root / OUT_MD).write_text(render.status_md(doc), encoding="utf-8", newline="\n")
    c = doc["counts"]
    say(f"fy bodyplan build: {c['plans']} body plans ({', '.join(f'{c[b]} {b}' for b in BANDS)}); wrote {OUT_JSON} and {OUT_MD}")
    for p in doc["problems"]:
        say(f"  problem: {p}")
    if doc["stopped"]:
        say(f"  stopped: {doc['stopped']['count']} body plans is more than max_plans {doc['stopped']['max_plans']}; none evaluated")
    return 1 if doc["problems"] or doc["stopped"] else 0
