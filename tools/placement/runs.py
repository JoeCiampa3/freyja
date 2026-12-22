"""Placement runs (body plans brief 2, section 5): the space of a segment, one run, its key and its file."""
from __future__ import annotations

import hashlib
import json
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
VERIFIED = 3                  # refined starts of each seed the oracle is asked about
PROVED_STARTS = 8


def stem(root, segment: str) -> str:
    """The envelope ledger's stem of a segment: its right side where it has two."""
    inp = bload.load(root)
    return bload.ledger_stem(inp.records[segment])


def _sha(text) -> str:
    return hashlib.sha256(text if isinstance(text, bytes) else text.encode()).hexdigest()


def segment_inputs(root, segment: str, rules: dict) -> dict:
    """What a run of a segment reads beside its tenants and rules, as hashes and numbers; every one is in the run's key."""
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
    return out


def _ledger(root, name) -> dict:
    import yaml
    return yaml.safe_load((Path(root) / "data/envelope" / f"{name}.yaml").read_text(encoding="utf-8"))


def key(content, rules: dict, inputs: dict, settings, variant: dict | None) -> str:
    """pl.<12 hex>: the content, its rules, what the run reads, the search's settings and the solver's version."""
    doc = {"segment": content.segment, "tenants": [{k: v for k, v in t.items() if k != "name"} for t in content.tenants], "inputs": inputs,
           "keep_out": (rules.get("keep_out") or {}).get(content.segment), "settings": settings.as_dict(), "seeds": list(SEEDS), "solver": solve.VERSION, "variant": variant}
    return "pl." + _sha(json.dumps(doc, sort_keys=True, separators=(",", ":")))[:12]


def load_space(root, segment: str, rules: dict, spine_less_mm: float = 0.0) -> space.Space:
    """A segment's fields; `spine_less_mm` takes that much off every radius of the spine column (a lever's question, never the board's answer)."""
    root = Path(root)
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
        for comp in spine.components if spine_less_mm else ():
            comp.primitive = {**comp.primitive, "diameter": comp.primitive["diameter"] - 2 * spine_less_mm}
    c = rules["cage"]
    if segment == c["segment"]:
        cage, plane = space.Cage.load(root / c["file"]), ledger["shoulder_plane_lateral_mm"]
    return space.Space(seg, bload.shell_mm(bload.load(root).policy.data["shell"]), spine, cage, c["rib_depth_mm"], plane, tuple(c["no_hardware"]))


def solo(problem, st) -> None:
    """Each choice of each body alone among the fixed things: its slack is a ceiling (as good as a short search) on what a content can reach with it.
    A choice that cannot clear the rules even alone is dropped from the draw when the body has a better one."""
    seen = problem.space.__dict__.setdefault("solo", {})       # the same part, room and fixed things in another content: the same answer
    around = repr([(b.name, b.t.tolist()) for b in problem.statics])
    few = solve.Settings(starts=16, refine=2, push=st.push, throws=0, more=0, lps=st.lps)
    for i, b in enumerate(problem.movers):
        for ch in problem.choices[i]:
            k = json.dumps([b.tenant, repr(ch.shapes), ch.region, b.clearance, repr((b.free, b.point, b.within, b.z_range, b.cone, b.slab_cone, b.line, b.slide, b.side)), around])
            if k not in seen:
                p = solve.Problem(problem.space, [b], [[ch]], problem.statics)
                seen[k] = p.search(0, few)[0][1]
            ch.solo_mm = seen[k]


def _r(x, n=2):
    return round(float(x) + 0.0, n)


def _row(r):
    return {**r, "margin_mm": _r(r["margin_mm"])}


def run(root, content, rules: dict, sp=None, settings=None, variant=None, seeds=SEEDS) -> dict:
    """One content placed: the document of its run file."""
    st = settings or solve.Settings()
    inputs = segment_inputs(root, content.segment, rules)
    sp = sp or load_space(root, content.segment, rules)
    problem, notes = rl.build(content, rules, sp, variant)
    doc = {"schema": SCHEMA, "generated_by": "fy bodyplan place (tools/placement/runs.py)", "id": key(content, rules, inputs, st, variant), "segment": content.segment,
           "inputs": inputs, "solver": solve.VERSION, "settings": st.as_dict(), "variant": variant, "not_placed": notes["not_placed"], "estimates": sorted(set(notes["estimates"])),
           "tenants": [{"id": t["id"], "count": t["count"], "role": t["rule"]["role"]} for t in content.tenants]}
    if not problem.movers:
        doc.update({"outcome": "fits", "slack_mm": None, "seeds": [], "converged": True, "parts": [], "fixed": [], "margins": [], "binding": [], "proofs": [], "room_alone": [],
                    "spread": verify.spread(problem, [], notes["spread"])})
        doc["outcome"] = "fits" if all(z["ok"] for z in doc["spread"].values()) else "no fit found"
        return doc
    proofs = verify.proofs(problem)
    # a proof settles the outcome, so a short search is enough to say by how much it misses; few bodies need few starts
    n = min(st.starts, STARTS_PER_BODY * len(problem.movers), PROVED_STARTS if proofs else st.starts)
    st = solve.Settings(**{**st.__dict__, "starts": n})
    doc["starts_used"] = n
    solo(problem, st)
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
        dropped = [c.solo_mm for ch, kept in zip(every, problem.choices) for c in ch if c not in kept]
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
                      "shapes": [{**s_, "along_mm": _r(o[2])} for s_, o in ch.shapes], "centre_mm": [_r(v) for v in t], "axis": [_r(v, 4) for v in R[:, 2]],
                      "rpy_deg": [_r(v, 3) for v in bd.euler_deg(R)], "clearance_mm": b.clearance})
    fixed = [{"part": b.name, "shape": b.shapes[0][0], "centre_mm": [_r(v) for v in b.t], "rpy_deg": [_r(v, 3) for v in bd.euler_deg(b.R)]} for b in problem.statics]
    outcome = "fits" if s >= 0 and ok else "impossible" if proofs else "no fit found"
    doc.update({"outcome": outcome, "slack_mm": _r(s), "sampled_slack_mm": _r(sampled), "seeds": seeds_mm, "converged": abs(seeds_mm[0] - seeds_mm[-1]) <= CONVERGED_MM,
                "parts": parts, "fixed": fixed, "margins": [_row(r) for r in rows if r["margin_mm"] < max(s, 0) + 10], "binding": [_row(r) for r in verify.binding(rows)],
                "proofs": proofs, "room_alone": alone, "spread": left})
    return doc


def dump(doc: dict) -> str:
    return json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


def all_contents(root, rules):
    return rl.contents(level0.read(Path(root) / level0.OUT_JSON), rules)


# ---- the command -------------------------------------------------------------------------------------------------------------------------

PROBE = solve.Settings(starts=16, refine=4, elite=4)       # the variants: one part left out, one proposed shape alone, a guessed volume a fifth smaller
SCALE = 0.8
_W = {}


def variants_of(content, doc: dict) -> list:
    """The variants a leading content is asked: each proposed shape alone and each guess 20 % smaller or left out, and where it does not fit, each part left out."""
    out = []
    for t in content.tenants:
        r = t["rule"]
        names = [s["name"] for s in (t.get("shapes") or r.get("shapes") or [])]
        if len(names) > 1:
            out += [{"shape": [t["id"], n]} for n in names]
        if t.get("shapes"):
            out += [{"scale": [t["id"], SCALE]}, {"without": t["id"]}]
    if doc["outcome"] != "fits":
        out += [{"without": t["id"]} for t in content.tenants if t["rule"]["role"] in ("near", "float", "axis", "reserve", "fixed") and not t.get("shapes")]
    return out


SMALL_SPINE_MOTOR = {"type": "cylinder", "diameter": 90, "length": 60.5}      # catalog/actuators/cubemars-akh70-16-v1-kv41.md, Joe's idea of 2026-12-13
ROUTE_LESS_MM = 5.0                                                          # docs/levers.md: a 5 mm route allowance round the vertebrae in place of 10


def levers_of(content, doc: dict) -> list:
    """The levers a content that does not fit is asked, one at a time and all together. Asking pulls none."""
    if doc["outcome"] == "fits":
        return []
    ids = {t["id"] for t in content.tenants}
    one = [{"swap": ["spine-actuator", SMALL_SPINE_MOTOR]}] if "spine-actuator" in ids else []
    one += [{"halves": "battery-pack"}] if "battery-pack" in ids else []
    one += [{"spine_less_mm": ROUTE_LESS_MM}] if "spine" in doc["inputs"] else []
    both = {k: v for e in one for k, v in e.items()}
    return one + ([both] if len(one) > 1 else [])


def _init(root, segment):
    rules = rl.load(root)
    _W.update(root=root, rules=rules, contents=all_contents(root, rules), space=load_space(root, segment, rules))


def _one(job):
    k, st, variant = job
    less = (variant or {}).get("spine_less_mm", 0.0)
    if less and "thin" not in _W:
        _W["thin"] = load_space(_W["root"], _W["contents"][k].segment, _W["rules"], less)
    doc = run(_W["root"], _W["contents"][k], _W["rules"], _W["thin" if less else "space"], solve.Settings(**st), variant)
    path = Path(_W["root"]) / RUN_DIR / f"{doc['id']}.json"
    path.write_text(dump(doc), encoding="utf-8", newline="\n")
    return f"{doc['id']} {doc['segment']} {json.dumps(variant) if variant else ''} {doc['outcome']} {doc['slack_mm']}"


def _have(root, content, rules, inputs, st, variant) -> Path:
    return Path(root) / RUN_DIR / f"{key(content, rules, inputs, st, variant)}.json"


def place_cli(root, segment=None, board=False, probe=0, levers=0) -> int:
    """`fy bodyplan place`: run every content (or, with probe or levers N, the variants of each segment's N best contents and of the best body plan's) that has no run file."""
    import parallel
    root = Path(root)
    rules = rl.load(root)
    if not board:
        cs = all_contents(root, rules)
        (root / RUN_DIR).mkdir(parents=True, exist_ok=True)
        lead = set()                                 # the best body plan's own contents are always asked too
        if (probe or levers) and (l1 := root / "bodyplan/derived/level1.json").is_file():
            b = json.loads(l1.read_text(encoding="utf-8"))
            lead = {b["contents"][i]["run"] for i in b["plans"][0]["contents"]}
        for seg in dict.fromkeys(c.segment for c in cs):
            if segment and seg != segment:
                continue
            inputs = segment_inputs(root, seg, rules)
            idx = [i for i, c in enumerate(cs) if c.segment == seg]
            full = solve.Settings()
            if probe or levers:
                done = [(i, json.loads(f.read_text(encoding="utf-8"))) for i in idx if (f := _have(root, cs[i], rules, inputs, full, None)).is_file()]
                done.sort(key=lambda e: order_key(e[1]))
                jobs = [(i, PROBE, v) for n, (i, d) in enumerate(done) if d["parts"] and (n < (probe or levers) or d["id"] in lead) for v in (variants_of if probe else levers_of)(cs[i], d)]
            else:
                jobs = [(i, full, None) for i in idx]
            jobs = [(i, dict(st.__dict__), v) for i, st, v in jobs if not _have(root, cs[i], rules, inputs, st, v).is_file()]
            print(f"{seg}: {len(jobs)} to run", flush=True)
            for line in parallel.ordered_map(_one, jobs, _init, (str(root), seg)):
                print(line, flush=True)
    from . import board as bo
    return bo.build_cli(root)


OUTCOMES = ("fits", "no fit found", "impossible")


def order_key(doc: dict) -> tuple:
    return OUTCOMES.index(doc["outcome"]), -(doc["slack_mm"] if doc["slack_mm"] is not None else 1e3), doc["id"]
