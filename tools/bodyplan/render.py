"""The board, bodyplan/STATUS.md, and `fy bodyplan show` (body plans brief 1, T3). Both render level0.json's document and read nothing
else. Joe reads the board, not the JSON: plain words, in the brief's order (one summary line; the ranked table; the leading plan's segment
tables; what decides the ranking; open ports and problems)."""
from __future__ import annotations

import json
from pathlib import Path

from . import level0 as l0

READ_ME = ("How to read this: each segment of the body has one or more fit-outs (what its own frame and padding are), and each shared "
           "system or joint has one or more splits (which segment hosts which of its parts). A body plan picks one of each that agree. "
           "Level 0 adds up the volume every plan puts in each segment against the room inside the shell, and its mass against the sheet. "
           "It is bookkeeping, not placement: a plan that passes here can still fail when its parts are placed. Nothing on this page "
           "decides anything; every fit-out and split stays proposed until Joe accepts or retires it.")


def seg_short(seg: str) -> str:
    return seg.split(".", 1)[1]


def short(any_id: str) -> str:
    """The last dotted part: sp.spine-modules.all-thorax -> all-thorax, fo.thorax.frame-a -> frame-a."""
    return any_id.rsplit(".", 1)[1]


def _pct(x: float) -> str:
    return f"{x * 100:g}"


def _varying(doc: dict):
    """The segments and subjects whose choice differs between body plans, and the fixed choices as (label, short) pairs."""
    plans = doc["plans"]
    vary_seg = [s for s in doc["scope"] if len({p["fitouts"][s] for p in plans}) > 1]
    vary_sub = [s for s in doc["subjects_in_play"] if len({p["splits"][s] for p in plans}) > 1]
    fixed = []
    if plans:
        fixed += [(seg_short(s), short(plans[0]["fitouts"][s])) for s in doc["scope"] if s not in vary_seg]
        fixed += [(seg_short(s), short(plans[0]["splits"][s])) for s in doc["subjects_in_play"] if s not in vary_sub]
    return vary_seg, vary_sub, fixed


def _plan_row(p: dict, vary_seg, vary_sub, zones: bool = False) -> str:
    cells = [str(p["rank"]), f"`{p['id']}`", *[short(p["fitouts"][s]) for s in vary_seg], *[short(p["splits"][s]) for s in vary_sub],
             seg_short(p["worst_segment"]), f"{p['worst_fill_pct']:.3f} %"]
    if zones:
        w = p.get("worst_zone")
        cells.append(f"{seg_short(w['segment'])} {w['zone']} {w['fill_pct']:.3f} %" if w else "")
    cells.append(p["band"])
    return "| " + " | ".join(cells) + " |"


def _tenant_name(r: dict) -> str:
    name = r["name"]
    if r["count"] > 1:
        name += f" x{r['count']}"
    if r["inside_fraction"] < 1:
        name += f", {r['inside_fraction'] * 100:g} % inside"
    return name


def plan_sections(doc: dict, p: dict, level: str = "###") -> list:
    """One table per scoped segment for body plan `p`, then its fill, mass and the centre-of-mass shift."""
    out = []
    for seg in doc["scope"]:
        s = p["segments"][seg]
        zoned = "zones" in s
        out += [f"{level} {seg_short(seg)}", "", f"Fit-out `{p['fitouts'][seg]}`.", ""]
        out += (["| Tenant | From | Zone | Volume (l) | Mass (kg) | Confidence | Source |", "|---|---|---|---|---|---|---|"] if zoned else
                ["| Tenant | From | Volume (l) | Mass (kg) | Confidence | Source |", "|---|---|---|---|---|---|"])
        for r in l0.contents(doc, p["fitouts"], p["splits"], seg):
            src = (r["source"] or "").replace("|", "/")
            zone = f" {r.get('zone') or 'none'} |" if zoned else ""
            out.append(f"| {_tenant_name(r)} | {r['from']} |{zone} {r['volume_l']:.4f} | {r['mass_kg']:.3f} | {r['confidence']} | {src} |")
        out += ["", f"Fill {s['fill_pct']:.3f} % of {s['usable_l']} l ({s['band']}); mass {s['mass_kg']:.3f} kg against the sheet's "
                    f"{s['sheet_mass_kg']:.3f} kg ({s['mass_diff_kg']:+.3f} kg); estimates are {s['estimate_share_pct']:.1f} % of the volume"
                    + (f"; heat {s['heat_w']:g} W." if s["heat_w"] else "."), ""]
        if zoned:
            zd = doc["zones"][seg]
            out += [f"Zones of {seg_short(seg)} (bodyplan/zones.yaml, read from `{zd['file']}` with "
                    + ", ".join(f"{k} {v}" for k, v in sorted(zd["params"].items())) + "):", "",
                    "| Zone | Usable (l) | Tenants (l) | Fill | Band | If every unzoned tenant went here |", "|---|---|---|---|---|---|"]
            for zid, z in s["zones"].items():
                band_txt = z["band"] + (" (filled solid: clear to 100 %)" if z.get("banded") is False else "")
                out.append(f"| {zid} | {z['usable_l']:g} | {z['volume_l']:.4f} | {z['fill_pct']:.3f} % | {band_txt} | "
                           f"{z['fill_if_unzoned_pct']:.3f} % |")
            uses = [(zid, zd["zones"][zid]["use"]) for zid in s["zones"] if "use" in zd["zones"][zid]]
            if uses:
                out += [""] + [f"- {zid}: {u}" for zid, u in uses]
            walls = f" The wall ({', '.join(zd['walls'])}) is left out of every zone's room and of the unzoned tenants." if zd["walls"] else ""
            out += ["", f"Tenants with no zone: {s['unzoned_l']:.4f} l; they count against the segment only. The last column is not banded."
                    + walls, ""]
    if p["blocked"]:
        out += ["Blocked by the single-part screen: " + "; ".join(
            f"{b['tenant']} ({b['from']}, {' x '.join(f'{e:g}' for e in b['extents_mm'])} mm) does not fit {seg_short(b['segment'])}'s "
            f"{' x '.join(f'{e:g}' for e in b['box_mm'])} mm box" for b in p["blocked"]) + ".", ""]
    c = p["com_shift_mm"]
    if c is None:
        out += ["No centre-of-mass shift: the model was not read.", ""]
    else:
        out += [f"If each segment weighed what its tenants add up to ({p['mass_diff_kg']:+.3f} kg against the sheet together), the "
                f"whole-body centre of mass would move {com_words(c)} (model zero pose). Most of that is tenant lists still thinner than "
                "the sheet's masses; compare it between plans, not against zero. Mass never changes a band or the rank.", ""]
    return out


def com_words(c: dict) -> str:
    """{dx, dz} in plain directions: '1.48 mm forward and 7.54 mm down'."""
    def one(v, pos, neg):
        return f"{abs(v):.2f} mm {pos if v >= 0 else neg}"
    return f"{one(c['dx'], 'forward', 'back')} and {one(c['dz'], 'up', 'down')}"


def ports_caveat(doc: dict) -> str:
    segs = sorted({seg_short(o["segment"]) for o in doc["open_ports"]})
    return (f"Not counted: whatever the splits put in {', '.join(segs)}, which have no fit-out yet (the open ports, last section). A split "
            "that moves hardware out of the scope therefore looks roomier here than it is.")


def seg_label(doc: dict, seg: str) -> str:
    """A segment as the cost tables name it: a bilateral segment's numbers are one side's."""
    return seg_short(seg) + (" (each side)" if doc["segments"].get(seg, {}).get("bilateral") else "")


def glance_section(doc: dict) -> list:
    """Memo 110: each segment's fill over every body plan, so that a segment full in every plan does not hide the other choices."""
    out = ["## Segments at a glance", ""]
    if not doc["plans"]:
        return out + ["Nothing built.", ""]
    lead = doc["plans"][0]
    out += [f"How full each segment gets over all {len(doc['plans'])} body plans, whatever else is chosen. A bilateral segment is scored "
            "for one side; the thorax and pelvis carry both sides' parts. Tenants, estimate share and mass are the leading plan's.", "",
            "| Segment | Usable (l) | Fill, least to most | Bands seen | Distinct contents | Tenants | Estimates | Mass against the sheet (kg) |",
            "|---|---|---|---|---|---|---|---|"]
    always = []
    for seg in doc["scope"]:
        g, s = doc["segments"][seg], lead["segments"][seg]
        out.append(f"| {seg_label(doc, seg)} | {g['usable_l']:.4f} | {g['fill_min_pct']:.3f} to {g['fill_max_pct']:.3f} % | "
                   f"{', '.join(g['bands'])} | {g['configs']} | {s['tenants']} | {s['estimate_share_pct']:.1f} % | "
                   f"{s['mass_kg']:.3f} against {s['sheet_mass_kg']:g} ({s['mass_diff_kg']:+.3f}) |")
        if g["bands"] in (["over"], ["blocked"]):
            always += [f"{seg_short(seg)} is {g['bands'][0]} in every body plan, so every body plan is at least {g['bands'][0]}; the cost "
                       "tables below still show what each choice does elsewhere.", ""]
    return out + [""] + always


def costs_section(doc: dict) -> list:
    """Memo 110: what each split puts in each segment it involves, and the fill there over the plans that use it."""
    out = ["## What each choice costs", ""]
    if not doc["reach"]:
        return out + ["Nothing built.", ""]
    out += ["For each joint or shared system, what each of its splits puts in each segment it involves. Fill adds up, so what a split "
            "adds is the same whatever else is chosen; the fill there is the range over the body plans that use the split.", ""]
    for subject, rows in doc["reach"].items():
        out += [f"### {seg_short(subject)}", "",
                "| Split | Segment | Adds (l) | Adds (points of fill) | Fill there, least to most | Adds (kg) | Best body plan using it |",
                "|---|---|---|---|---|---|---|"]
        for sid, r in rows.items():
            best = (f"rank {r['best_rank']}, {r['best_band']}, worst {seg_short(r['best_worst_segment'])} {r['best_worst_fill_pct']:.3f} %"
                    if r["plans"] else "no plan")
            for seg, c in r["segments"].items():
                rng = f"{c['fill_min_pct']:.3f} to {c['fill_max_pct']:.3f} %" if c["fill_min_pct"] is not None else "no plan"
                out.append(f"| `{sid.split('.', 1)[1]}` | {seg_label(doc, seg)} | {c['adds_l']:.4f} | {c['adds_pct']:+.3f} | {rng} | "
                           f"{c['adds_kg']:.3f} | {best} |")
        out.append("")
    return out


def status_md(doc: dict) -> str:
    c = doc["counts"]
    out = [f"<!-- GENERATED by fy bodyplan build from bodyplan/, the thread records, the envelope ledgers and the model "
           f"(inputs sha256:{doc['inputs']}). Do not edit; change the inputs and rebuild. -->", "", "# Body plans (Harmonia), level 0", ""]
    pol = doc["policy"]
    if pol:
        live_fo = sum(1 for f in doc["fitouts"].values() if f["status"] != "retired")
        live_sp = sum(1 for s in doc["subjects_in_play"] for sp in doc["subjects"][s]["splits"].values() if sp["status"] != "retired")
        out.append(f"{len(doc['scope'])} segments in scope ({', '.join(seg_short(s) for s in doc['scope'])}). {live_fo} fit-outs, {live_sp} "
                   f"splits in {len(doc['subjects_in_play'])} subjects, {c['plans']} body plans: "
                   + ", ".join(f"{c[b]} {b}" for b in l0.BANDS)
                   + f". Policy: clear up to {_pct(pol['fill_clear'])} %, tight up to {_pct(pol['fill_tight'])} %, shell {pol['shell']}, "
                   f"clearance {pol['clearance_mm']:g} mm, at most {pol['max_plans']} body plans.")
    else:
        out.append("No body plans were built: the inputs have problems (the last section lists them).")
    out += ["", f"_{READ_ME}_", ""]
    out += glance_section(doc) + costs_section(doc)
    # ---- 2. ranked
    out += ["## Ranked body plans", ""]
    if doc["problems"]:
        out += [f"No body plans were built: the inputs have {len(doc['problems'])} problem{'s' if len(doc['problems']) > 1 else ''} "
                "(the last section lists them).", ""]
    elif doc["stopped"]:
        out += [f"Stopped: {doc['stopped']['count']} body plans is more than max_plans {doc['stopped']['max_plans']}; none was evaluated. "
                "Retire fit-outs or splits, or raise max_plans in bodyplan/policy.yaml (Joe's).", ""]
    elif not doc["plans"]:
        out += ["No body plan: some subject has no split that every fit-out it involves can host.", ""]
    else:
        vary_seg, vary_sub, fixed = _varying(doc)
        zones = any("worst_zone" in p for p in doc["plans"])
        head = ["Rank", "Body plan", *[seg_short(s) for s in vary_seg], *[seg_short(s) for s in vary_sub], "Worst segment", "Fill",
                *(["Worst zone"] if zones else []), "Band"]
        live = [p for p in doc["plans"] if p["band"] in ("clear", "tight")]
        parked = [p for p in doc["plans"] if p["band"] not in ("clear", "tight")]
        if fixed:
            out += ["Every body plan uses: " + ", ".join(f"{a} {b}" for a, b in fixed) + ".", ""]
        if doc["open_ports"]:
            out += [ports_caveat(doc), ""]
        if live:
            out += ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + [_plan_row(p, vary_seg, vary_sub, zones) for p in live] + [""]
        else:
            out += ["No body plan is clear or tight.", ""]
        if parked:
            least = sorted(parked, key=lambda p: (p["worst_fill_pct"], p["mean_fill_pct"], p["id"]))[:5]
            out += [f"{len(parked)} body plan{'s are' if len(parked) > 1 else ' is'} parked (over {_pct(pol['fill_tight'])} % or blocked); "
                    f"the {len(least)} least full, next to try:", "",
                    "| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + [_plan_row(p, vary_seg, vary_sub, zones) for p in least] + [""]
    # ---- 3. leader
    out += ["## The leading body plan", ""]
    if doc["plans"]:
        p = doc["plans"][0]
        out += [f"`{p['id']}`, {p['band']}: " + ", ".join(f"{seg_short(s)} {short(v)}" for s, v in p["splits"].items()) + ".", ""]
        out += plan_sections(doc, p)
    else:
        out += ["None.", ""]
    # ---- 4. reach
    out += ["## What decides the ranking", "", "For each subject, the best body plan each of its splits reaches (its worst segment's fill).", ""]
    if doc["reach"]:
        out += ["| Subject | Split | Body plans | Best rank | Best worst fill | Band |", "|---|---|---|---|---|---|"]
        for subject, rows in doc["reach"].items():
            for sid, r in rows.items():
                if r["plans"]:
                    out.append(f"| {seg_short(subject)} | {short(sid)} | {r['plans']} | {r['best_rank']} | "
                               f"{r['best_worst_fill_pct']:.3f} % ({seg_short(r['best_worst_segment'])}) | {r['best_band']} |")
                else:
                    out.append(f"| {seg_short(subject)} | {short(sid)} | 0 | | | no plan |")
        out.append("")
    else:
        out += ["Nothing ranked.", ""]
    # ---- 5. ports and problems
    out += ["## Open ports and problems", ""]
    if doc["open_ports"]:
        out += ["Splits that also involve a segment outside the scope (it has no fit-out yet, so nothing there is counted):", ""]
        out += [f"- {seg_short(o['subject'])} {short(o['split'])} involves {seg_short(o['segment'])}" for o in doc["open_ports"]] + [""]
    else:
        out += ["No open ports.", ""]
    if doc["problems"]:
        out += [f"Validation problems ({len(doc['problems'])}):", ""] + [f"- {p}" for p in doc["problems"]] + [""]
    else:
        out += ["No validation problems.", ""]
    for n in doc["notes"]:
        out += [f"Note: {n}.", ""]
    return "\n".join(out).rstrip("\n") + "\n"


# ---- show ---------------------------------------------------------------------------------------------------------------------------

def find(doc: dict, query: str):
    """(kind, id) for an exact id or a unique case-insensitive part of one; (None, [matches]) otherwise."""
    ids = {p["id"]: "plan" for p in doc["plans"]}
    ids.update({f: "fitout" for f in doc["fitouts"]})
    ids.update({sp: "split" for s in doc["subjects"].values() for sp in s["splits"]})
    if query in ids:
        return ids[query], query
    hits = sorted(i for i in ids if query.lower() in i.lower())
    return (ids[hits[0]], hits[0]) if len(hits) == 1 else (None, hits)


def show(doc: dict, query: str):
    """(exit code, text, json document)."""
    kind, hit = find(doc, query)
    if kind is None:
        msg = f"{query!r} matches {len(hit)} ids" + (": " + ", ".join(hit[:12]) if hit else "")
        return 1, msg, {"error": msg}
    if kind == "plan":
        p = next(p for p in doc["plans"] if p["id"] == hit)
        text = [f"# {hit}", "", f"Rank {p['rank']} of {len(doc['plans'])}, {p['band']}, worst segment {seg_short(p['worst_segment'])} at "
                f"{p['worst_fill_pct']:.3f} %.", ""] + plan_sections(doc, p)
        return 0, "\n".join(text), {"kind": "plan", "id": hit, "plan": p}
    if kind == "fitout":
        d = doc["fitouts"][hit]
        using = [p for p in doc["plans"] if p["fitouts"].get(d["segment"]) == hit]
        text = [f"# {hit}", "", f"Fit-out of {d['segment']}, {d['status']}: {d['summary']}", f"Source: {d['source']}", f"File: {d['file']}", ""]
        text += ["Supports: " + "; ".join(f"{s}: {', '.join(v) or 'none'}" for s, v in sorted(d["supports"].items())), ""]
        text += ["Own tenants:" if d["tenants"] else "No tenants of its own beyond the segment's allowances."]
        text += [f"- {_tenant_name(r)}: {r['volume_l']:.4f} l, {r['mass_kg']:.3f} kg, {r['confidence']}" for r in d["tenants"]]
        definition = d
    else:
        subject = next(s for s, v in doc["subjects"].items() if hit in v["splits"])
        d = doc["subjects"][subject]["splits"][hit]
        using = [p for p in doc["plans"] if p["splits"].get(subject) == hit]
        text = [f"# {hit}", "", f"Split of {subject}, {d['status']}: {d['summary']}", f"Source: {d['source']}", ""]
        for seg, rows in d["hosts"].items():
            text += [f"In {seg}:" if rows else f"In {seg}: hosts nothing listed yet."]
            text += [f"- {_tenant_name(r)}: {r['volume_l']:.4f} l, {r['mass_kg']:.3f} kg, {r['confidence']}" for r in rows]
        definition = dict(d, subject=subject)
    text += ["", f"Used by {len(using)} body plan{'s' if len(using) != 1 else ''}" + (":" if using else ".")]
    text += [f"- rank {p['rank']} `{p['id']}`, {p['band']}, worst {seg_short(p['worst_segment'])} {p['worst_fill_pct']:.3f} %" for p in using]
    return 0, "\n".join(text), {"kind": kind, "id": hit, "definition": definition, "plans": [p["id"] for p in using]}


def show_cli(root, query: str, as_json: bool) -> int:
    from . import load as ld
    path = Path(root) / l0.OUT_JSON
    if not path.is_file():
        print(f"fy bodyplan show: {l0.OUT_JSON} does not exist; run fy bodyplan build")
        return 1
    doc = l0.read(path)
    code, text, d = show(doc, query)
    stale = l0.inputs_hash(ld.load(root)) != doc.get("inputs")
    d["stale"] = stale
    print(json.dumps(d, indent=1, sort_keys=True) if as_json else
          (f"(stale: an input changed since {l0.OUT_JSON} was built; run fy bodyplan build)\n\n" if stale else "") + text)
    return code
