"""dg-012 scorer (proposal.md). Reads data/components/*.yaml and data/shortlists/*.yaml, writes score.md and data/derived/score.json.
Run: python experiments/dg-012-component-list/package/scripts/score.py"""
import json, math, sys
from pathlib import Path
import yaml

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
KINDS = {"repo", "maker", "fetch-summary", "derived", "estimate", "none"}
SOURCED = {"repo", "maker", "fetch-summary", "derived"}
STATUS = {"settled", "estimated", "unknown"}
OBTAIN = {"buy-single", "in-house", "moq", "custom-outsourced", "unknown", "n/a"}
OBTAIN_OK = {"buy-single", "in-house", "n/a"}
EXACT = ["seg.thorax", "seg.abdomen", "seg.pelvis", "seg.thigh", "seg.upper_arm"]
GATE = ["seg.thorax", "seg.abdomen", "seg.pelvis", "seg.thigh"]
FIT = {"fits-checked", "not-placed", "does-not-fit"}   # `passes` is LOAD only; room is this field
FIVE = ["motor", "drivetrain", "driver", "mount", "bearings"]
ROWS5 = ["envelope", "recurring_peak", "tail", "thermal", "life"]


def volume_l(row):
    s = row.get("shape") or {}
    t = s.get("type")
    try:
        if t == "cylinder":
            return math.pi * (s["diameter"] / 2) ** 2 * s["length"] / 1e6
        if t == "box":
            x, y, z = s["size"]
            return x * y * z / 1e6
        if t == "tube":  # the room it takes is the outer cylinder
            return math.pi * (s["od"] / 2) ** 2 * s["length"] / 1e6
        if t == "ring":
            return math.pi * (s["od"] / 2) ** 2 * s["width"] / 1e6
    except (KeyError, TypeError):
        return None
    return row.get("volume_l")


def has_size(row):
    return volume_l(row) is not None or row.get("volume_l") is not None


def derived_ok(ref, problems, where):
    """'data/derived/file.json#a/b' must resolve to a number."""
    if not ref or "#" not in str(ref):
        problems.append(f"{where}: derived ref missing or has no #key: {ref!r}")
        return None
    f, key = str(ref).split("#", 1)
    p = PKG / f
    if not p.is_file():
        problems.append(f"{where}: derived file not found: {f}")
        return None
    d = json.loads(p.read_text())
    try:
        for k in key.split("/"):
            d = d[k] if not isinstance(d, list) else d[int(k)]
    except (KeyError, IndexError, ValueError, TypeError):
        problems.append(f"{where}: key {key} not in {f}")
        return None
    return d


def main():
    problems, rows, by_id = [], [], {}
    for f in sorted((PKG / "data/components").glob("*.yaml")):
        for r in yaml.safe_load(f.read_text()) or []:
            rows.append(r)
            if r.get("id") in by_id:
                problems.append(f"duplicate row id {r.get('id')}")
            by_id[r.get("id")] = r
    for r in rows:
        w = r.get("id", "?")
        if r.get("source_kind") not in KINDS: problems.append(f"{w}: source_kind {r.get('source_kind')!r}")
        if r.get("status") not in STATUS: problems.append(f"{w}: status {r.get('status')!r}")
        if r.get("obtain") not in OBTAIN: problems.append(f"{w}: obtain {r.get('obtain')!r}")
        if r.get("status") == "unknown" and not r.get("blocker"): problems.append(f"{w}: unknown without a blocker")
        if r.get("status") == "settled" and r.get("source_kind") not in SOURCED: problems.append(f"{w}: settled without a sourced size")
        if r.get("source_kind") == "derived":
            src = str(r.get("source", ""))
            ref = src.split("->")[-1].strip() if "->" in src else src
            script = src.split("->")[0].strip() if "->" in src else ""
            if not (PKG / script).is_file(): problems.append(f"{w}: derived script not found: {script!r}")
            derived_ok(ref, problems, w)
        if r.get("source_kind") == "repo":
            path = str(r.get("source", "")).split("#")[0].split(" ")[0].strip()
            if path and not path.startswith(("decisions/", "docs/", "bodyplan/", "catalog/", "data/", "sim/", "experiments/", "thread/", "tools/", "cad/")):
                problems.append(f"{w}: repo source is not a repo path: {path!r}")
            elif path and not ((REPO / path).exists() or (PKG / path).exists()):   # the file must be in this commit (review 2)
                problems.append(f"{w}: repo source file is not in this commit: {path!r}")

    segs = {}
    for r in rows:
        s = segs.setdefault(r.get("segment"), dict(n=0, sized=0, sourced=0, obtain=0, unknown=0, settled=0, estimated=0))
        s["n"] += 1
        sized = has_size(r)
        s["sized"] += sized
        s["sourced"] += bool(sized and r.get("source_kind") in SOURCED)
        s["obtain"] += r.get("obtain") in OBTAIN_OK
        s[r.get("status")] = s.get(r.get("status"), 0) + 1

    opts, joints = [], []
    for f in sorted((PKG / "data/shortlists").glob("*.yaml")):
        d = yaml.safe_load(f.read_text()) or {}
        j = dict(live=0, file=f.name, joint=d.get("joint"), concept=d.get("concept", ""), hosts=d.get("segment_hosts", []), n=0, passing=0, stated_miss=0)
        if len(d.get("options") or []) > 3: problems.append(f"{f.name}: more than three options")
        for o in d.get("options") or []:
            w = f"{f.name}:{o.get('id')}"
            m = o.get("margins") or {}
            script_ok, worst = True, None
            for k in ROWS5:
                if m.get(k) is None:
                    problems.append(f"{w}: margin row {k} missing"); script_ok = False
            for k, e in m.items():   # the five adr-0009 rows and any extra check an option carries (e.g. a required-speed row)
                if e is None: continue
                if e.get("u") is None:
                    if not e.get("why"): problems.append(f"{w}: {k} has no u and no why"); script_ok = False
                    continue
                if not e.get("script") or not (PKG / str(e["script"])).is_file(): script_ok = False
                v = derived_ok(e.get("derived"), problems, f"{w}/{k}")
                if v is None or abs(float(v) - float(e["u"])) > 5e-3:
                    script_ok = False
                    if v is not None: problems.append(f"{w}/{k}: typed u {e['u']} differs from derived {v}")
                worst = e["u"] if worst is None else max(worst, e["u"])
            st = o.get("set") or {}
            whole, vol, mass = True, 0.0, 0.0
            for k in FIVE:
                e = st.get(k)
                if isinstance(e, str) and e.startswith("none needed"): continue
                if not e: whole = False; continue
                for rid in e:
                    r = by_id.get(rid)
                    if r is None: problems.append(f"{w}: set row {rid} not in components"); whole = False; continue
                    v = volume_l(r)
                    if v is None or r.get("mass_kg") is None: whole = False; continue
                    c = r.get("count", 1) or 1
                    vol += v * c; mass += r["mass_kg"] * c
            if o.get("fit_state") not in FIT: problems.append(f"{w}: fit_state {o.get('fit_state')!r} not in {sorted(FIT)}")
            passes = bool(o.get("passes"))
            if passes and worst is not None and worst > 1.0 + 1e-9: problems.append(f"{w}: passes true with u {worst}")
            if not passes and not (o.get("miss") and o.get("lever")): problems.append(f"{w}: fails without miss and lever")
            j["live"] += bool(passes and o.get("fit_state") != "does-not-fit")
            j["n"] += 1; j["passing"] += passes; j["stated_miss"] += (not passes and bool(o.get("miss")))
            opts.append(dict(id=o.get("id"), joint=d.get("joint"), file=f.name, script_ok=script_ok, whole=whole, set_volume_l=round(vol, 4),
                             set_mass_kg=round(mass, 4), worst_u=worst, passes=passes, fit_state=o.get("fit_state"), obtain=o.get("obtain"), miss=o.get("miss", "")))
            if o.get("obtain") not in OBTAIN: problems.append(f"{w}: obtain {o.get('obtain')!r}")
        joints.append(j)

    def share(a, b): return round(a / b, 3) if b else None
    out = dict(
        segments={k: dict(v, S1=share(v["sourced"], v["n"]), S4=share(v["obtain"], v["n"])) for k, v in sorted(segs.items(), key=lambda kv: str(kv[0]))},
        options=opts, joints=joints,
        S1_common=share(sum(1 for r in rows if not r.get("option_of") and has_size(r) and r.get("source_kind") in SOURCED),
                        sum(1 for r in rows if not r.get("option_of"))),
        files_with_live_option=sum(1 for j in joints if j["live"]),
        S1_all=share(sum(v["sourced"] for v in segs.values()), len(rows)),
        S2=share(sum(o["script_ok"] for o in opts), len(opts)),
        S3=share(sum(o["whole"] for o in opts), len(opts)),
        S4_rows=share(sum(v["obtain"] for v in segs.values()), len(rows)),
        S4_options=share(sum(o["obtain"] in OBTAIN_OK for o in opts), len(opts)),
        coverage=share(sum(1 for j in joints if j["passing"] or j["stated_miss"]), len(joints)),
        options_pass_load=sum(o["passes"] for o in opts),
        options_pass_load_and_fit_checked=sum(o["passes"] and o["fit_state"] == "fits-checked" for o in opts),
        options_do_not_fit=sum(o["fit_state"] == "does-not-fit" for o in opts),
        joints_with_pass=sum(1 for j in joints if j["passing"]), joint_files=len(joints),
        promising=all((segs.get(s, {}).get("n", 0) > 0 and segs[s]["sourced"] == segs[s]["n"]) for s in GATE)
                  and all((j["passing"] or j["stated_miss"]) for j in joints if set(j["hosts"]) & set(GATE)),
        problems=problems)
    (PKG / "data/derived").mkdir(parents=True, exist_ok=True)
    (PKG / "data/derived/score.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    L = ["# dg-012 score (generated by scripts/score.py; do not edit)", "",
         f"Rows {len(rows)}; options {len(opts)} in {len(joints)} shortlist files.", "",
         f"- S1 sourced size, all rows: {out['S1_all']}; rows that belong to no option: {out['S1_common']}", f"- S2 margins by script: {out['S2']}", f"- S3 whole set: {out['S3']}",
         f"- S4 obtainable: rows {out['S4_rows']}, options {out['S4_options']}",
         f"- Coverage: {out['coverage']} ({out['joints_with_pass']} of {out['joint_files']} files have an option passing on LOAD; {out['files_with_live_option']} have one that passes load and is not shown not to fit)",
         f"- Options passing on load: {out['options_pass_load']} of {len(opts)}; of those with a checked fit: {out['options_pass_load_and_fit_checked']}; options that do not fit: {out['options_do_not_fit']}",
         f"- Promising gate (chest, belly, pelvis, thigh all sourced; their joints covered): {out['promising']}", "",
         "| Segment | rows | sized | sourced (S1) | settled | estimated | unknown | obtainable (S4) |", "|---|---|---|---|---|---|---|---|"]
    for k, v in out["segments"].items():
        L.append(f"| {k} | {v['n']} | {v['sized']} | {v['sourced']} ({v['S1']}) | {v.get('settled',0)} | {v.get('estimated',0)} | {v.get('unknown',0)} | {v['obtain']} ({v['S4']}) |")
    L += ["", "| Option | joint | worst u | passes load | room | by script | whole set | set l | set kg | obtain |", "|---|---|---|---|---|---|---|---|---|---|"]
    for o in opts:
        L.append(f"| {o['id']} | {o['joint']} | {o['worst_u']} | {o['passes']} | {o['fit_state']} | {o['script_ok']} | {o['whole']} | {o['set_volume_l']} | {o['set_mass_kg']} | {o['obtain']} |")
    L += ["", f"## Problems ({len(problems)})", ""] + [f"- {p}" for p in problems]
    (PKG / "score.md").write_text("\n".join(L) + "\n")
    print(f"rows {len(rows)} options {len(opts)} S1 {out['S1_all']} S2 {out['S2']} S3 {out['S3']} coverage {out['coverage']} promising {out['promising']} problems {len(problems)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
