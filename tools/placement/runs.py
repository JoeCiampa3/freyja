"""Placement runs (body plans brief 2, section 5): the space of a segment, one run, its key and its file."""
from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from bodyplan import level0
from bodyplan import load as bload
from envelope import field, frames, registry

from . import bodies as bd
from . import rules as rl
from . import solve, space, verify

REPO = Path(__file__).resolve().parents[2]
RUN_DIR = "bodyplan/placements"
SCHEMA = "placement-run/1"
SEEDS = (0, 1)
CONVERGED_MM = 1.0
STARTS_PER_BODY = 16
BARE_SOLVER = "1"              # memo 136's runs keep its question and its measure: a bare content uses none of the rules added since, and overlap is read on the parts' outsides
VERIFIED = 3                  # refined starts of each seed the oracle is asked about
PROVED_STARTS = 8
ALONE_MM = 5.0                # a part this far short with nothing else in the segment settles the outcome as a proof does (it is a search's answer, not a proof)


def stem(root, segment: str) -> str:
    """The envelope ledger's stem of a segment: its right side where it has two."""
    inp = bload.load(root)
    return bload.ledger_stem(inp.records[segment])


def _sha(text) -> str:
    return hashlib.sha256(text if isinstance(text, bytes) else text.encode()).hexdigest()


def segment_inputs(root, segment: str, rules: dict, mounted: bool = True) -> dict:
    """What a run of a segment reads beside its tenants and rules, as hashes and numbers; every one is in the run's key. `mounted`: rules.Content."""
    root = Path(root)
    name = stem(root, segment)
    led = bload.load(root).ledger(name)
    ledger = _ledger(root, name)
    out = {"envelope": ledger["inputs_sha256_12"], "ledger": name}
    pol = bload.load(root).policy.data
    out["shell_mm"] = bload.shell_mm(pol["shell"])
    reserved = root / "data/envelope/reserved" / f"{name}.yaml"
    if reserved.is_file():
        out["spine"] = _sha(reserved.read_bytes().replace(b"\r\n", b"\n"))[:12]
    if segment == rules["cage"]["segment"]:
        out["cage"] = _sha((root / rules["cage"]["file"]).read_bytes().replace(b"\r\n", b"\n"))[:12]
        out["rib_depth_mm"] = rules["cage"]["rib_depth_mm"]
        out["no_hardware"] = rules["cage"]["no_hardware"]
        out["shoulder_plane_mm"] = ledger["shoulder_plane_lateral_mm"]
    if not mounted:
        return out
    if (rules.get("regions") or {}).get(segment):
        out["regions"] = rules["regions"][segment]
    if (rules.get("bones") or {}).get("segment") == segment:
        out["bones"] = _sha((root / rules["bones"]["file"]).read_bytes().replace(b"\r\n", b"\n"))[:12]
    if (rules.get("column") or {}).get("segment") == segment:
        out["column"] = {"rule": rules["column"], "file": _sha((root / rules["column"]["file"]).read_bytes().replace(b"\r\n", b"\n"))[:12]}
    return out


def _ledger(root, name) -> dict:
    import yaml
    return yaml.safe_load((Path(root) / "data/envelope" / f"{name}.yaml").read_text(encoding="utf-8"))


def key(content, rules: dict, inputs: dict, settings, variant: dict | None) -> str:
    """pl.<12 hex>: the content, its rules, what the run reads, the search's settings and the solver's version."""
    doc = {"segment": content.segment, "tenants": [{k: v for k, v in t.items() if k != "name"} for t in content.placed], "inputs": inputs,
           "keep_out": (rules.get("keep_out") or {}).get(content.segment), "settings": settings.as_dict(), "seeds": list(SEEDS), "solver": solve.VERSION if content.mounted else BARE_SOLVER, "variant": variant}
    if content.mounted:
        doc["alone_mm"] = ALONE_MM
    return "pl." + _sha(json.dumps(doc, sort_keys=True, separators=(",", ":")))[:12]


def slim_column(root, spine, rule: dict) -> None:
    """The rigid upper spine as a tube through the vertebral bodies and a thin fin back to each spinous tip (brief 3, section 2): the named levels'
    cylinders are replaced, in the registry's own frame. The file's frame is the CAD workbench's; a level's cylinder says where that lies."""
    from .bodies import euler_deg, rotation_to
    levels = {e["level"]: e for e in json.loads((Path(root) / rule["file"]).read_text(encoding="utf-8"))["levels"]}
    out = []
    edges = {c.name: [c.pose[2] + s * c.primitive["length"] / 2 - y for s, y in zip((-1, 1), levels[c.name.split("_")[-1].upper()]["y_mm"])] for c in spine.components}
    mid = float(np.median([np.mean(v) for v in edges.values()]))
    for c in spine.components:
        e = levels[c.name.split("_")[-1].upper()]
        if e["level"] not in rule["levels"]:
            out.append(c)
            continue
        here = np.array([c.pose[0] - e["centre_xz_mm"][0], c.pose[1] + e["centre_xz_mm"][1], min(edges[c.name], key=lambda z: abs(z - mid))])   # a level the segment's end cuts keeps its other edge
        to = lambda p: np.array([p[0], -p[2], p[1]]) + here
        body, tip = to(e["body_centre_mm"]), to(e["spinous_tip"]["mm"])
        body[2] = c.pose[2]
        n, d = tip - body, float(np.linalg.norm(tip - body))
        R = rotation_to(n)                                              # the fin's long side runs to the tip, its thin side across the body
        out.append(replace(c, primitive={"type": "cylinder", "diameter": rule["tube_mm"][e["level"]], "length": c.primitive["length"]}, pose=(*body, 0.0, 0.0, 0.0)))
        out.append(replace(c, name=c.name + "_fin", primitive={"type": "box", "half": [rule["fin_high_mm"] / 2, rule["fin_mm"] / 2, d / 2]}, pose=(*(body + n / 2), *euler_deg(R))))
    spine.components = out


def load_space(root, segment: str, rules: dict, variant: dict | None = None, mounted: bool = True) -> space.Space:
    """A segment's fields. A variant may take `spine_less_mm` off every radius of the spine column (a lever's question, never the board's answer), put
    the upper spine back "as it was" or switch a rule off."""
    root, variant = Path(root), variant or {}
    spine_less_mm = variant.get("spine_less_mm", 0.0)
    name = stem(root, segment)
    ledger = _ledger(root, name)
    seg = field.Segment.load(root / "data/envelope/cache" / f"{name}.npz")
    if seg.meta.get("inputs_sha256_12") != ledger["inputs_sha256_12"]:
        raise SystemExit(f"data/envelope/cache/{name}.npz was built from other inputs than data/envelope/{name}.yaml: run `fy envelope cache pull`")
    spine = cage = plane = None
    reserved = root / "data/envelope/reserved" / f"{name}.yaml"
    if reserved.is_file():
        spine = registry.load(reserved)
        spine.frame_offset_mm = frames.segment_offset_mm(name, seg.meta)
        if (rules.get("column") or {}).get("segment") == segment and "column" not in variant and mounted:
            slim_column(root, spine, rules["column"])
        for comp in [c for c in spine.components if "_fin" not in c.name] if spine_less_mm else ():
            comp.primitive = {**comp.primitive, "diameter": comp.primitive["diameter"] - 2 * spine_less_mm}
    c = rules["cage"]
    if segment == c["segment"]:
        cage, plane = space.Cage.load(root / c["file"]), ledger["shoulder_plane_lateral_mm"]
    bones = None
    if (rules.get("bones") or {}).get("segment") == segment:
        bones = np.array(json.loads((root / rules["bones"]["file"]).read_text(encoding="utf-8"))["points_mm"], float)
    return space.Space(seg, bload.shell_mm(bload.load(root).policy.data["shell"]), spine, cage, c["rib_depth_mm"], plane, tuple(c["no_hardware"]),
                       regions=rl.region_specs(rules, segment, variant), bone_points=bones)


def solo(problem, st) -> None:
    """Each choice of each body alone among the fixed things: its slack is a ceiling (as good as a short search) on what a content can reach with it.
    A choice that cannot clear the rules even alone is dropped from the draw when the body has a better one."""
    seen = problem.space.__dict__.setdefault("solo", {})       # the same part, room and fixed things in another content: the same answer
    around = repr([(b.name, b.t.tolist()) for b in problem.statics])
    few = solve.Settings(starts=16, refine=2, push=st.push, throws=0, more=0, lps=st.lps)
    for i, b in enumerate(problem.movers):
        for ch in problem.choices[i]:
            k = json.dumps([b.tenant, repr(ch.shapes), repr((ch.air, ch.grip, ch.reach_mm)), ch.region, b.clearance, repr((b.free, b.point, b.within, b.z_range, b.cone, b.slab_cone, b.line, b.slide, b.side)), around])
            if k not in seen:
                p = solve.Problem(problem.space, [b], [[ch]], problem.statics, problem.core)
                seen[k] = p.search(0, few)[0][1]
            ch.solo_mm = seen[k]


def _r(x, n=2):
    return round(float(x) + 0.0, n)


def _row(r):
    return {**r, "margin_mm": _r(r["margin_mm"])}


def run(root, content, rules: dict, sp=None, settings=None, variant=None, seeds=SEEDS) -> dict:
    """One content placed: the document of its run file."""
    st = settings or solve.Settings()
    inputs = segment_inputs(root, content.segment, rules, content.mounted)
    sp = sp or load_space(root, content.segment, rules, variant, content.mounted)
    problem, notes = rl.build(content, rules, sp, variant)
    doc = {"schema": SCHEMA, "generated_by": "fy bodyplan place (tools/placement/runs.py)", "id": key(content, rules, inputs, st, variant), "segment": content.segment,
           "inputs": inputs, "solver": solve.VERSION if content.mounted else BARE_SOLVER, "settings": st.as_dict(), "variant": variant, "not_placed": notes["not_placed"], "estimates": sorted(set(notes["estimates"])),
           "tenants": [{"id": t["id"], "count": t["count"], "role": t["rule"]["role"]} for t in content.placed]}
    if not problem.movers:
        doc.update({"outcome": "fits", "slack_mm": None, "seeds": [], "converged": True, "parts": [], "fixed": [], "margins": [], "binding": [], "proofs": [], "room_alone": [],
                    "spread": verify.spread(problem, [], notes["spread"])})
        doc["outcome"] = "fits" if all(z["ok"] for z in doc["spread"].values()) else "no fit found"
        return doc
    proofs = verify.proofs(problem)
    # a proof settles the outcome, so a short search is enough to say by how much it misses; few bodies need few starts
    solo(problem, st)
    settled = bool(proofs) or min(max(c.solo_mm for c in ch) for ch in problem.choices) < -ALONE_MM
    n = min(st.starts, STARTS_PER_BODY * len(problem.movers), PROVED_STARTS if settled else st.starts)
    st = solve.Settings(**{**st.__dict__, "starts": n, "more": min(st.more, st.throws) if settled else st.more})
    doc["starts_used"] = n
    alone = [{"part": b.name, "best_mm": _r(max(c.solo_mm for c in ch))} for b, ch in zip(problem.movers, problem.choices)]
    every = [list(c) for c in problem.choices]
    floor = 0.0
    best = None
    while True:
        problem.choices = [[c for c in ch if c.solo_mm >= min(floor, max(x.solo_mm for x in ch))] for ch in every]
        problem._room = {}
        found = []
        for sd in seeds:
            top = []
            for X, s in problem.search(sd, st)[:VERIFIED]:
                rows = verify.margins(problem, X)
                left = verify.spread(problem, X, notes["spread"])
                top.append((all(z["ok"] for z in left.values()), verify.slack(rows), X, rows, left, s))
            top.sort(key=lambda e: (-(e[0] and e[1] >= 0), -e[1]))          # a fit that also leaves the gaps their room comes first
            found.append(top[0])
        found_best = max(range(len(found)), key=lambda k: (found[k][0] and found[k][1] >= 0, found[k][1], -k))
        best = found[found_best]
        dropped = [c.solo_mm for ch, kept in zip(every, problem.choices) for c in ch if not any(c is k for k in kept)]
        if best[1] < 0 and dropped and max(dropped) > best[1] and floor == 0.0:     # a dropped choice might still do better than this: search again with all of them
            floor = best[1]
            continue
        break
    ok, s, X, rows, left, sampled = best
    seeds_mm = [_r(f[1]) for f in found]
    parts = []
    for i, (b, (R, t, c)) in enumerate(zip(problem.movers, X)):
        ch = problem.choices[i][c]
        parts.append({"part": b.name, "tenant": b.tenant, "mirrored": bool(b.side), "region": ch.region, "shape_names": ch.names or {},
                      "shapes": [{**s_, "at_mm": [_r(v) for v in o]} for s_, o in ch.shapes], "centre_mm": [_r(v) for v in t], "axis": [_r(v, 4) for v in R[:, 2]],
                      "rpy_deg": [_r(v, 3) for v in bd.euler_deg(R)], "clearance_mm": b.clearance})
    held = [{"part": problem.movers[h["mover"]].name, "side": "left" if h["mirrored"] else "right" if problem.movers[h["mover"]].side else None, "holder": h["holder"], "gap_mm": _r(h["gap_mm"]),
             "reach_mm": h["reach_mm"]} for h in verify.held(problem, X)]
    fixed = [{"part": b.name, "shape": b.shapes[0][0], "centre_mm": [_r(v) for v in b.t], "rpy_deg": [_r(v, 3) for v in bd.euler_deg(b.R)]} for b in problem.statics]
    outcome = "fits" if s >= 0 and ok else "impossible" if proofs else "no fit found"
    doc.update({"outcome": outcome, "slack_mm": _r(s), "sampled_slack_mm": _r(sampled), "seeds": seeds_mm, "converged": abs(seeds_mm[0] - seeds_mm[-1]) <= CONVERGED_MM,
                "parts": parts, "held": held, "fixed": fixed, "margins": [_row(r) for r in rows if r["margin_mm"] < max(s, 0) + 10], "binding": [_row(r) for r in verify.binding(rows)],
                "proofs": proofs, "room_alone": alone, "spread": left})
    return doc


def dump(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def all_contents(root, rules):
    return rl.contents(level0.read(Path(root) / level0.OUT_JSON), rules)


# ---- the command -------------------------------------------------------------------------------------------------------------------------

PROBE = solve.Settings(starts=16, refine=4, elite=4)       # the variants: one part left out, one proposed shape alone, a guessed volume a fifth smaller
SCALE = 0.8
OFF_BODY = ("small-pack", "computer", "computer-cooling")   # Joe, 2026-12-23: as a last resort for v1 the battery and the computer stand outside the body
_W = {}


def variants_of(content, doc: dict) -> list:
    """The variants a leading content is asked: each proposed shape alone and each guess 20 % smaller or left out, and where it does not fit, each part left
    out. A mounted content is asked brief 3's questions: each part left out, the battery and computer outside, each new rule off."""
    out = []
    for t in content.placed if not content.mounted else ():
        r = t["rule"]
        names = [s["name"] for s in (t.get("shapes") or r.get("shapes") or r.get("options") or [])]
        if len(names) > 1:
            out += [{"shape": [t["id"], n]} for n in names]
        if t.get("shapes"):
            out += [{"scale": [t["id"], SCALE]}, {"without": t["id"]}]
    if doc["outcome"] != "fits":
        out += [{"without": t["id"]} for t in content.placed if t["rule"]["role"] in ("reserve", "fixed", *rl.PLACED, *(("attached",) if content.mounted else ())) and (content.mounted or not t.get("shapes"))]
        away = [t["id"] for t in content.tenants if t["id"] in OFF_BODY]
        out += [{"without": away}] if len(away) > 1 else []
        specs = doc["inputs"].get("regions") or {}
        out += [{"rule_off": n} for n, k in (("held", "hold"), ("bend", "planes"), ("built-in", "wall_mm")) if any(k in s for s in specs.values())]
        out += [{"column": "as it was"}] if "column" in doc["inputs"] else []
    return out


SMALL_SPINE_MOTOR = {"type": "cylinder", "diameter": 90, "length": 60.5}      # catalog/actuators/cubemars-akh70-16-v1-kv41.md, Joe's idea of 2026-12-13
ROUTE_LESS_MM = 5.0                                                          # docs/levers.md: a 5 mm route allowance round the vertebrae in place of 10


SMALL_CONVERTER = {"type": "box", "half": [35, 25, 12.5]}                     # a 200 W, 24 V quarter brick (57.9 x 36.8 x 10.1 mm, Mornsun VCB4824QBO-200WR3 on DigiKey) in a case with its filter and a heat plate, 70 x 50 x 25 mm: my estimate


def levers_of(content, doc: dict) -> list:
    """The levers a content that does not fit is asked, one at a time and all together. Asking pulls none."""
    if doc["outcome"] == "fits":
        return []
    ids = {t["id"] for t in content.tenants}
    one = [{"swap": ["spine-actuator", SMALL_SPINE_MOTOR]}] if "spine-actuator" in ids else []
    one += [{"halves": "battery-pack"}] if "battery-pack" in ids else []
    one += [{"swap": ["dcdc", SMALL_CONVERTER]}, {"halves": "switchgear"}] if {"dcdc", "switchgear"} <= ids else []
    one += [{"spine_less_mm": ROUTE_LESS_MM}] if "spine" in doc["inputs"] and not content.mounted else []
    both = {k: v for e in one for k, v in e.items()}
    return one + ([both] if len(one) > 1 else [])


def _init(root, segment):
    rules = rl.load(root)
    _W.update(root=root, rules=rules, contents=all_contents(root, rules), space={})


def _space(content, room: dict):
    """The space a content is placed in, one of each kind kept: as chosen, and the last one a variant changed."""
    k = json.dumps([content.mounted, room])
    slot = "space" if not room else "other"
    if k not in _W.setdefault(slot, {}):
        _W[slot] = {} if room else _W[slot]
        _W[slot][k] = load_space(_W["root"], content.segment, _W["rules"], room or None, content.mounted)
    return _W[slot][k]


def _one(job):
    k, st, variant = job
    room = {q: v for q, v in (variant or {}).items() if q in ("spine_less_mm", "column", "rule_off")}      # what changes the space itself
    c = _W["contents"][k]
    doc = run(_W["root"], c, _W["rules"], _space(c, room), solve.Settings(**st), variant)
    path = Path(_W["root"]) / RUN_DIR / f"{doc['id']}.json"
    path.write_text(dump(doc), encoding="utf-8", newline="\n")
    return f"{doc['id']} {doc['segment']} {json.dumps(variant) if variant else ''} {doc['outcome']} {doc['slack_mm']}"


def _have(root, content, rules, inputs, st, variant) -> Path:
    return Path(root) / RUN_DIR / f"{key(content, rules, inputs, st, variant)}.json"


def picked(root, contents: list) -> set:
    """The contents, by index, that some body plan with every working pick holds (memo 158). A pick is in no run's key."""
    from bodyplan import picks
    v = picks.view(root)
    if v["match"] is None:
        raise SystemExit("; ".join(v["problems"]))
    match = set(v["match"])
    return {i for i, c in enumerate(contents) if match & set(c.plans)}


def place_cli(root, segment=None, board=False, probe=0, levers=0, only_picks=False) -> int:
    """`fy bodyplan place`: run every content (or, with probe or levers N, the variants of each segment's N best contents and of the best body plan's) that has no run file."""
    import parallel
    root = Path(root)
    rules = rl.load(root)
    if not board:
        cs = all_contents(root, rules)
        (root / RUN_DIR).mkdir(parents=True, exist_ok=True)
        keep = picked(root, cs) if only_picks else set(range(len(cs)))
        lead = set()                                 # the best body plan's own contents are always asked too
        if (probe or levers) and (l1 := root / "bodyplan/derived/level1.json").is_file():
            b = json.loads(l1.read_text(encoding="utf-8"))
            lead = {b["contents"][i]["run"] for i in b["plans"][0]["contents"]}
        for seg in dict.fromkeys(c.segment for c in cs):
            if segment and seg != segment:
                continue
            read = {m: segment_inputs(root, seg, rules, m) for m in (True, False)}
            idx = [i for i, c in enumerate(cs) if c.segment == seg and i in keep]
            full = solve.Settings()
            if probe or levers:
                done = [(i, json.loads(f.read_text(encoding="utf-8"))) for i in idx if (f := _have(root, cs[i], rules, read[cs[i].mounted], full, None)).is_file()]
                done.sort(key=lambda e: order_key(e[1]))
                jobs = [(i, PROBE, v) for n, (i, d) in enumerate(done) if d["parts"] and (n < (probe or levers) or d["id"] in lead) for v in (variants_of if probe else levers_of)(cs[i], d)]
            else:
                jobs = [(i, full, None) for i in idx]
            jobs = {f.stem: (i, dict(st.__dict__), v) for i, st, v in reversed(jobs) if not (f := _have(root, cs[i], rules, read[cs[i].mounted], st, v)).is_file()}
            jobs = sorted(jobs.values(), key=lambda j: j[0])                    # contents that differ only in their gap parts share a run
            print(f"{seg}: {len(jobs)} to run", flush=True)
            for line in parallel.ordered_map(_one, jobs, _init, (str(root), seg)):
                print(line, flush=True)
        if not (probe or levers):
            from . import gaps
            gaps.place(root, cs, rules, keep, segment)
    from bodyplan import picks

    from . import board as bo
    code = bo.build_cli(root)
    return picks.build_cli(root) or code


OUTCOMES = ("fits", "no fit found", "impossible")


def order_key(doc: dict) -> tuple:
    return OUTCOMES.index(doc["outcome"]), -(doc["slack_mm"] if doc["slack_mm"] is not None else 1e3), doc["id"]
