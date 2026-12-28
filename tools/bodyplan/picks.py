"""Working picks (memo 158): the provisional choices in bodyplan/picks.yaml, the body plans that carry them, and the page bodyplan/PICKS.md.

A pick sorts plans and removes none: it is in no run's key and no input of level 0 or level 1, so undoing one costs nothing and stales nothing.
Its rule asks what a segment holds, not which split was chosen, so a split written later is sorted by itself.

A working assumption is a number the next study may use in place of the recorded one, such as how fast a bow is. No body plan carries one, so it
sorts nothing: it is listed with its reasons, and no load, record or run reads it."""
from __future__ import annotations

import json
from fnmatch import fnmatchcase
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from . import level0

FILE = "bodyplan/picks.yaml"
OUT_MD = "bodyplan/PICKS.md"
LEVEL1 = "bodyplan/derived/level1.json"
SHOWN = 10


def _read(root) -> tuple:
    """(the document, the problem of reading it)."""
    path = Path(root) / FILE
    if not path.is_file():
        return {"schema": "picks/1", "picks": []}, None
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8")), None
    except yaml.YAMLError as e:
        return None, f"does not parse as YAML: {str(e).splitlines()[0]}"


def _schema() -> dict:
    return json.loads((Path(__file__).resolve().parents[2] / "docs/schemas/picks-1.schema.json").read_text(encoding="utf-8"))


def _held(doc: dict) -> dict:
    """segment -> one set of tenant ids per plan, in the plans' order."""
    return {seg: [{r["id"] for r in level0.contents(doc, p["fitouts"], p["splits"], seg)} for p in doc["plans"]] for seg in doc["scope"]}


def problems(root, level=None) -> list:
    """What is wrong with the picks file, in words; [] when it is sound. A tenant no plan has anywhere is a problem: its rule would say nothing."""
    data, err = _read(root)
    if err:
        return [f"{FILE}: {err}"]
    out = [f"{FILE}: {'/'.join(str(x) for x in e.absolute_path)}: {e.message}" for e in Draft202012Validator(_schema()).iter_errors(data)]
    if out:
        return out
    ids = [p["id"] for p in [*data["picks"], *data.get("assumptions", [])]]
    out += [f"{FILE}: {i} is there twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if not data["picks"]:
        return out
    path = Path(root) / level0.OUT_JSON
    if level is None and not path.is_file():
        return out + [f"{FILE}: {level0.OUT_JSON} does not exist; run fy bodyplan build"]
    doc = level or level0.read(path)
    every = {t for sets in _held(doc).values() for s in sets for t in s}
    for p in data["picks"]:
        r = p["rule"]
        if r["segment"] not in doc["scope"]:
            out.append(f"{FILE}: {p['id']}: {r['segment']} is not a segment of the body plans")
        out += [f"{FILE}: {p['id']}: no body plan has a tenant {t} anywhere" for t in r["tenants"] if doc["plans"] and not any(fnmatchcase(x, t) for x in every)]
    return out


def matches(rule: dict, tenants: set) -> bool:
    return any(fnmatchcase(t, pat) for t in tenants for pat in rule["tenants"]) == rule["present"]


def _placed(root, match: set) -> dict | None:
    """What level 1 says of the matching plans and of the others: the best of each, and each segment's best."""
    path = Path(root) / LEVEL1
    if not path.is_file():
        return None
    d = json.loads(path.read_text(encoding="utf-8"))
    rows = [p for p in d["plans"] if p["outcome"]]
    segs = {}
    for name, keep in (("picks", match), ("rest", {p["id"] for p in rows} - match)):
        for p in rows:
            if p["id"] in keep:
                for i in p["contents"]:
                    c = d["contents"][i]
                    if c.get("slack_mm") is not None:
                        segs.setdefault(c["segment"], {}).setdefault(name, []).append(c["slack_mm"])
    return {"plans": [{k: p[k] for k in ("id", "rank", "outcome", "slack_mm", "worst_segment", "short")} for p in rows if p["id"] in match],
            "best": {k: rows[0][k] for k in ("id", "slack_mm", "worst_segment")} if rows else None,
            "segments": {s: {k: max(v) for k, v in e.items()} for s, e in segs.items()}}


def _alone(root, ids: list) -> dict:
    """segment -> its best slack over the plans that carry one pick and over those that do not, where the two differ."""
    placed = _placed(root, set(ids))
    return {s: e for s, e in (placed["segments"] if placed else {}).items() if {"picks", "rest"} <= set(e) and e["picks"] != e["rest"]}


def view(root, level=None) -> dict:
    """The picks and the plans that carry them: {picks: [each with `ids`, the plans that match it alone, `plans`, how many, and
    `alone`, what it does to each segment by itself], on, match: [plan ids] or None on a problem,
    total, assumptions, studying, placed, problems}. `level`: the expanded level 0 document when the caller holds it."""
    root = Path(root)
    data, _ = _read(root)
    path = root / level0.OUT_JSON
    doc = level or (level0.read(path) if path.is_file() else {"plans": [], "scope": []})
    probs = problems(root, level)
    if probs:
        return {"picks": [], "on": 0, "match": None, "total": len(doc["plans"]), "assumptions": [], "studying": [], "placed": None, "problems": probs}
    held = _held(doc) if data["picks"] else {}
    out, ok = [], [True] * len(doc["plans"])
    for p in data["picks"]:
        m = [matches(p["rule"], s) for s in held[p["rule"]["segment"]]]
        out.append({**p, "plans": sum(m), "ids": [q["id"] for q, k in zip(doc["plans"], m) if k]})
        out[-1]["alone"] = _alone(root, out[-1]["ids"])
        if p["status"] == "picked":
            ok = [a and b for a, b in zip(ok, m)]
    match = [p["id"] for p, k in zip(doc["plans"], ok) if k]
    return {"picks": out, "on": sum(p["status"] == "picked" for p in out), "match": match, "total": len(doc["plans"]),
            "assumptions": data.get("assumptions", []), "studying": data.get("studying", []),
            "placed": _placed(root, set(match)), "problems": []}


def _mm(x) -> str:
    return "" if x is None else f"{x:+.1f}"


def _seg(s) -> str:
    return (s or "").replace("seg.", "").replace("_", " ")


def render(v: dict) -> str:
    """bodyplan/PICKS.md: the living list."""
    out = ["<!-- Generated by fy bodyplan picks (tools/bodyplan/picks.py) from bodyplan/picks.yaml. Do not edit; change that file. -->", "# Working picks", "",
           "Choices we work with for now. They let a search look only at the body plans that carry them. **No pick is a decision, and none removes a plan.**", ""]
    if v["problems"]:
        return "\n".join(out + ["The picks file has problems:", ""] + [f"- {p}" for p in v["problems"]]) + "\n"
    n, on = len(v["match"]), v["on"]
    head = f"{on} pick{'' if on == 1 else 's'} on. {n} of {v['total']} body plans carr{'ies' if n == 1 else 'y'} {'it' if on == 1 else 'them all'}." if on else f"No pick is on, so all {v['total']} body plans are in play."
    out += [f"**{head}**", ""]
    if on and not n:
        out += ["**No body plan carries all the picks.** Open one of them, or write a split that satisfies them.", ""]
    pl = v["placed"]
    if on and pl and pl["plans"] and pl["best"]:
        b, a = pl["plans"][0], pl["best"]
        out += [f"The best plan with the picks is {b['id']}, {_mm(b['slack_mm'])} mm at the {_seg(b['worst_segment'])}. The best of all plans is {a['id']}, {_mm(a['slack_mm'])} mm at the {_seg(a['worst_segment'])}. "
                "Below zero is how far a plan is short of fitting.", ""]
        rows = [(s, e) for s, e in pl["segments"].items() if "picks" in e and "rest" in e]
        out += ["| Segment | Best with the picks, mm | Best of the other plans, mm |", "|---|---|---|"] + [f"| {_seg(s)} | {_mm(e['picks'])} | {_mm(e['rest'])} |" for s, e in rows] + [""]
    out += ["To undo a pick, set its `status` to `open` in `bodyplan/picks.yaml` and run `python tools/fy bodyplan picks`. To search only the matching plans, run `python tools/fy bodyplan place --picks`. "
            "The app's Harmonia tab has a switch for each pick.", ""]
    for title, status in (("On", "picked"), ("Undone", "open")):
        ps = [p for p in v["picks"] if p["status"] == status]
        out += [f"## {title}", ""] if ps else []
        for p in ps:
            r = p["rule"]
            says = f"{'at least one of' if r['present'] else 'none of'} {', '.join(f'`{t}`' for t in r['tenants'])} in the {_seg(r['segment'])}"
            out += [f"### {p['title']}", "", f"- **Why:** {p['why']}", f"- **Agreed:** {p['agreed']}", "- **What would reopen it:**"] + [f"  - {x}" for x in p["reopen"]]
            if p["alone"]:
                out.append("- **By itself:** " + "; ".join(f"{_seg(s)} {_mm(e['picks'])} mm with it, {_mm(e['rest'])} without" for s, e in p["alone"].items()))
            out += [f"- **Matches:** {p['plans']} of {v['total']} plans ({says})", f"- **From:** {p['source']}", ""]
    if v["assumptions"]:
        out += ["## Working assumptions", "", "Numbers the next study may use in place of the recorded ones. They sort no body plans, and no load, record or run has changed for them. Undo one the same way.", ""]
        for a in v["assumptions"]:
            out += [f"### {a['title']}{'' if a['status'] == 'picked' else ' (undone)'}", "", f"- **Use:** {a['now']}, not {a['was']}", f"- **Why:** {a['why']}", f"- **What it costs:** {a['costs']}", f"- **Agreed:** {a['agreed']}",
                    "- **What would reopen it:**"] + [f"  - {x}" for x in a["reopen"]] + [f"- **From:** {a['source']}", ""]
    if v["studying"]:
        out += ["## Under study, not picks", ""] + [f"- **{s['title']}.** {s['standing']}" for s in v["studying"]] + [""]
    if on and pl and pl["plans"]:
        out += [f"## The best {min(SHOWN, len(pl['plans']))} plans that carry the picks", "", "| Body plan | Slack, mm | Worst segment | Segments that do not fit | Rank among all |", "|---|---|---|---|---|"]
        out += [f"| {p['id']} | {_mm(p['slack_mm'])} | {_seg(p['worst_segment'])} | {', '.join(_seg(s) for s in p['short'])} | {p['rank']} |" for p in pl["plans"][:SHOWN]] + [""]
    return "\n".join(out).rstrip() + "\n"


def build_cli(root, say=print) -> int:
    """`fy bodyplan picks`: write the page and say what the picks leave."""
    v = view(root)
    (Path(root) / OUT_MD).write_text(render(v), encoding="utf-8", newline="\n")
    for p in v["problems"]:
        say(f"  problem: {p}")
    if v["problems"]:
        say(f"fy bodyplan picks: {len(v['problems'])} problem{'' if len(v['problems']) == 1 else 's'}; wrote {OUT_MD}")
        return 1
    say(f"fy bodyplan picks: {v['on']} on, {len(v['match'])} of {v['total']} body plans match; wrote {OUT_MD}")
    return 0
