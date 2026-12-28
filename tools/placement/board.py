"""bodyplan/derived/level1.json and bodyplan/PLACEMENT.md (body plans brief 2, section 5): every body plan's placed result, read from the
committed runs. Reads no cache and builds no placement, so a stale board can be caught by a test."""
from __future__ import annotations

import json
from pathlib import Path

from . import gaps, runs

OUT_JSON = "bodyplan/derived/level1.json"
OUT_MD = "bodyplan/PLACEMENT.md"
SCHEMA = "bodyplan-level1/1"
STRICT_MM = 5.0
TRUNK = ("seg.thorax", "seg.abdomen", "seg.pelvis")
SHOWN = {"mounted": 20, "bare": 20, "mixed": 3}
KINDS = {"mounted": ("Body plans whose parts are held", "body plans brief 3, memo 148: every motor with its mounting plate, drum and tool room, within 25 mm of a bone or frame, beside or in line with the limb bones; "
                     "cables, bracket shapes, assembly, heat and strength are not checked"),
         "bare": ("Body plans of bare motors", "body plans brief 2, memo 136: motors without mounts, boards, bones or bearings; every fit is **motors only**; overlap is read on the parts' outsides alone, so a shortfall can be larger than it says where one part sits inside another"),
         "mixed": ("Body plans that join the two", "the bare trunk with every spine motor in the chest shares no choice with the pelvis, so it also pairs with the mounted legs")}


def build_doc(root) -> dict:
    from bodyplan import level0
    from . import rules as rl
    root = Path(root)
    rules = rl.load(root)
    l0 = level0.read(root / level0.OUT_JSON)
    contents, by_plan, missing = [], {}, []
    names = {}
    cs = rl.contents(l0, rules)
    for c in cs:
        inputs = runs.segment_inputs(root, c.segment, rules, c.mounted)
        f = runs._have(root, c, rules, inputs, runs.solve.Settings(), None)
        row = {"segment": c.segment, "run": f.stem, "mounted": c.mounted, "splits": c.splits, "plans": len(c.plans)}
        if not f.is_file():
            row["outcome"] = None
            missing.append(f.stem)
        else:
            d = json.loads(f.read_text(encoding="utf-8"))
            row.update({k: d[k] for k in ("outcome", "slack_mm", "seeds", "converged", "spread", "proofs")})
            row["motors_only"] = [m["tenant"] for m in d["not_placed"]]
            row["strict"] = d["slack_mm"] is None or d["slack_mm"] >= STRICT_MM
            if c.mounted:
                row["alone"] = [[a["part"], a["best_mm"]] for a in d["room_alone"] if a["best_mm"] < 0]
                row["held_most_mm"] = max((h["gap_mm"] for h in d["held"]), default=None)
            row["binding"] = [[b["rule"], b["a"], b["b"]] for b in d["binding"][:4]]
            probes = []
            if d["parts"]:
                for v in runs.variants_of(c, d) + runs.levers_of(c, d):
                    g = runs._have(root, c, rules, inputs, runs.PROBE, v)
                    if g.is_file():
                        e = json.loads(g.read_text(encoding="utf-8"))
                        probes.append({"variant": v, "run": g.stem, "outcome": e["outcome"], "slack_mm": e["slack_mm"]})
            row["probes"] = probes
            if c.gaps:
                g = gaps.path(root, c, rules, f.stem)
                e = json.loads(g.read_text(encoding="utf-8")) if g.is_file() else None
                if e is None:
                    missing.append(g.stem)
                row["gaps"] = {"run": g.stem, **({k: e[k] for k in ("of", "placed", "missing", "span_mm", "tight", "room_left")} if e else {"of": None})}
                row["outcome"] = gaps.outcome(row["outcome"], e)
        for p in c.plans:
            by_plan.setdefault(p, []).append(len(contents))
        contents.append(row)
    plans = []
    for p in l0["plans"]:
        rows = [contents[i] for i in by_plan[p["id"]]]
        own = {r["mounted"] for r in rows if r["segment"] in TRUNK}
        e = {"id": p["id"], "parts": "mounted" if own == {True} else "mixed" if any(r["mounted"] for r in rows) else "bare", "level0_rank": p["rank"], "level0_band": p["band"], "contents": by_plan[p["id"]]}
        if any(r["outcome"] is None for r in rows):
            e.update(outcome=None, slack_mm=None, worst_segment=None, short=[])
        else:
            worst = max(rows, key=lambda r: (runs.OUTCOMES.index(r["outcome"]), -(r["slack_mm"] if r["slack_mm"] is not None else 1e3)))
            e.update(outcome=worst["outcome"], worst_segment=worst["segment"], short=[r["segment"] for r in rows if r["outcome"] != "fits"],
                     slack_mm=min((r["slack_mm"] for r in rows if r["slack_mm"] is not None), default=None))
        plans.append(e)
    plans.sort(key=lambda e: (e["outcome"] is None, runs.OUTCOMES.index(e["outcome"]) if e["outcome"] else 9, -(e["slack_mm"] or 0.0), len(e["short"]), e["level0_rank"]))
    for i, e in enumerate(plans, 1):
        e["rank"] = i
    placed = {"segments": len({r["segment"] for r in contents if r["outcome"]}), "trunk_missing": sum(r["outcome"] is None and r["segment"] in TRUNK for r in contents), "missing": len(missing)}
    counts = {o: sum(e["outcome"] == o for e in plans) for o in runs.OUTCOMES}
    return {"schema": SCHEMA, "generated_by": "fy bodyplan place --board (tools/placement/board.py)", "level0_inputs": l0["inputs"], "counts": {"plans": len(plans), **counts},
            "placed": placed, "contents": contents, "plans": plans, "missing": missing}


def short(ids) -> str:
    return ", ".join(i.replace("sp.", "", 1) for i in ids) or "nothing chosen"


def mm(x) -> str:
    return "" if x is None else f"{x:+.1f}"


def _bind(b) -> str:
    rule, a, o = b
    return f"{a} against {o}" if o else f"{a} against the {rule}"


def say(v: dict) -> str:
    lever = []
    if "swap" in v:
        s = v["swap"][1]
        size = [2 * h for h in s["half"]] if s["type"] == "box" else [s["diameter"], s["length"]]
        lever += [f"{v['swap'][0]} {' x '.join(f'{x:g}' for x in size)} mm"]
    lever += [f"{v['halves']} as two half " + ("packs" if "battery" in v["halves"] else "boxes")] if "halves" in v else []
    lever += [f"spine column {v['spine_less_mm']:g} mm slimmer all round"] if "spine_less_mm" in v else []
    if lever:
        return "lever: " + ", ".join(lever)
    if "without" in v:
        return f"without {v['without']}" if isinstance(v["without"], str) else "outside the body: " + ", ".join(v["without"])
    if "rule_off" in v:
        return {"held": "parts need not be held", "bend": "the belly need not bend", "built-in": "packs and computer keep 5 mm from the ribs"}[v["rule_off"]]
    if "column" in v:
        return "the upper spine as it was"
    if "shape" in v:
        return f"{v['shape'][0]} only as \"{v['shape'][1]}\""
    return f"{v['scale'][0]} at {round(100 * v['scale'][1])} % of its volume"


def render(doc: dict) -> str:
    c = doc["counts"]
    out = ["<!-- Generated by fy bodyplan place --board (tools/placement/board.py). Do not edit. -->", "# Harmonia level 1: do the parts physically fit?", "",
           f"{c['plans']} body plans: **{c['fits']} fit, {c['no fit found']} have no fit found within the search budget, {c['impossible']} are proved impossible.**", "",
           "The slack is one number in mm: how much every rule (5 mm to the skin shell, 5 mm between parts, 5 mm to the spine, the ribcage) could be tightened at once. "
           "Below zero it is how far the best placement found is short. *No fit found* is not a proof. Motion, cables, assembly, heat and loads are not checked.", ""]
    if doc["missing"]:
        out += [f"**{len(doc['missing'])} contents have no run:** {', '.join(doc['missing'])}", ""]
    for kind, (title, words) in KINDS.items():
        rows = [e for e in doc["plans"] if e["parts"] == kind]
        if not rows:
            continue
        n = {o: sum(e["outcome"] == o for e in rows) for o in runs.OUTCOMES}
        out += [f"## {title}", "", f"{len(rows)} body plans, {n['fits']} fit, {n['no fit found']} no fit found, {n['impossible']} proved impossible ({words}).", "",
                "| Rank | Body plan | Result | Slack, mm | Worst segment | Segments that do not fit | Level 0 rank |", "|---|---|---|---|---|---|---|"]
        for e in rows[:SHOWN[kind]]:
            out.append(f"| {e['rank']} | {e['id']} | {e['outcome'] or 'not run'} | {mm(e['slack_mm'])} | {(e['worst_segment'] or '').replace('seg.', '')} | "
                       f"{', '.join(s.replace('seg.', '') for s in e['short'])} | {e['level0_rank']} |")
        out.append("")
    out += ["## Each segment's distinct contents", ""]
    for seg in dict.fromkeys(r["segment"] for r in doc["contents"]):
        rows = sorted((r for r in doc["contents"] if r["segment"] == seg), key=lambda r: (r["outcome"] is None, runs.OUTCOMES.index(r["outcome"]) if r["outcome"] else 9, -(r.get("slack_mm") or 0)))
        out += [f"### {seg}", "", "| Chosen splits | Parts | Result | Slack, mm | Two searches, mm | What binds | Not placed | Run |", "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            kind = "mounted" if r["mounted"] else "bare"
            if r["outcome"] is None:
                out.append(f"| {short(r['splits'])} | {kind} | not run | | | | | {r['run']} |")
                continue
            seeds = " and ".join(mm(s) for s in r["seeds"]) + ("" if r["converged"] else " (not converged)")
            full = [f"gap room short in {z}: {e['left_l']} l left for {e['need_l']} l" for z, e in r["spread"].items() if not e["ok"]]
            out.append(f"| {short(r['splits'])} | {kind} | {r['outcome']} | {mm(r['slack_mm'])} | {seeds} | {'; '.join([_bind(b) for b in r['binding'][:2]] + full)} | {', '.join(r['motors_only'])} | {r['run']} |")
        out.append("")
        small = [r for r in rows if (r.get("gaps") or {}).get("of")]
        if small:
            lost = lambda ms: ", ".join(f"{m['count']} {m['tenant']}" for m in ms) or "none"
            out += [f"Small parts in the gaps those layouts leave (memo 171). They never move a big part. Where a layout is short its big parts overlap, so its gaps read too large: the harder test makes every big part {gaps.TIGHT_MM:g} mm fatter all round.", "",
                    "| Chosen splits | In a gap | Without a place | In a gap, harder test | Without a place, harder test | Furthest two apart, mm | Room left for cables and padding | Placement | Gap run |", "|---|---|---|---|---|---|---|---|---|"]
            for r in small:
                g = r["gaps"]
                left = "enough" if all(z["ok"] for z in g["room_left"].values()) else "short: " + ", ".join(f"{z['left_l']} l for {z['need_l']} l in {n}" for n, z in g["room_left"].items() if not z["ok"])
                out.append(f"| {short(r['splits'])} | {g['placed']} of {g['of']} | {lost(g['missing'])} | {g['tight']['placed']} of {g['of']} | {lost(g['tight']['missing'])} | {g['span_mm']:g} | {left} | {r['run']} | {g['run']} |")
            out.append("")
        if any(r.get("mounted") and r["outcome"] and r.get("alone") for r in rows):
            out += ["Parts that miss even with nothing else in the segment, the best place found for each, mm:", ""]
            seen = {}
            for r in rows:
                for part, v in r.get("alone") or []:
                    seen.setdefault((part, v), []).append(r["run"])
            out += [f"- {part}: {mm(v)} ({len(k)} of {sum(bool(r.get('mounted')) for r in rows)} mounted contents)" for (part, v), k in sorted(seen.items(), key=lambda e: e[0][1])] + [""]
        for r in rows:
            for p in r.get("proofs") or []:
                line = f"- Proved ({short(r['splits'])}): {p}."
                if line not in out:
                    out.append(line)
        for r in rows:
            if r.get("probes"):
                out += ["", f"What moves the answer for {short(r['splits'])} ({mm(r['slack_mm'])} mm):", "", "| Change | Result | Slack, mm | Gain, mm |", "|---|---|---|---|"]
                for q in sorted(r["probes"], key=lambda q: -(q["slack_mm"] if q["slack_mm"] is not None else 1e3)):
                    gain = None if q["slack_mm"] is None else q["slack_mm"] - r["slack_mm"]
                    out.append(f"| {say(q['variant'])} | {q['outcome']} | {mm(q['slack_mm'])} | {mm(gain)} |")
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def dump(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def build_cli(root) -> int:
    root = Path(root)
    doc = build_doc(root)
    (root / OUT_JSON).write_text(dump(doc), encoding="utf-8", newline="\n")
    (root / OUT_MD).write_text(render(doc), encoding="utf-8", newline="\n")
    print(f"wrote {OUT_JSON} and {OUT_MD}: {doc['counts']}, {len(doc['missing'])} contents without a run")
    return 1 if doc["missing"] else 0
