"""Small parts in the room the placed parts leave (memo 171). Joe, 2026-12-27: a high fill needs as many parts as possible in the small spaces
that motors cannot help leaving between them.

A tenant with the role `gap` is no part of the placement search: the big parts are placed first, as if it were not there, and then stand still.
Each small part then takes the nearest free place to the ones already in. So a small part can never move a big one, and a content's placement run
is the same with or without it.

A small part keeps every rule a placed part keeps: the shell, the spine, the ribs, the end planes, the neighbour's sweep, the tool room in front of
a motor, its clearance to the parts (the larger of the two), and it is held (its nearest point within the region's `reach_mm` of a holder). With
`beside` it stands against one of that tenant's parts instead of a holder, one small part to each. With `skin_mm` it lies just under the skin.

Where the big parts themselves overlap or stick out, the room between them is more than a real layout would have. So each run is asked twice: as
it is, and with every big part `TIGHT_MM` fatter all round.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from . import bodies as bd
from . import rules as rl
from . import runs, solve
from .space import _trilinear

VERSION = "1"                 # part of every gap run's key: raised by hand when a rule or the search here changes
SCHEMA = "gap-run/1"
RUN_DIR = "bodyplan/gaps"
TIGHT_MM = 8.0                # memo 170's harder test
STEP_MM = 5.0                 # sample spacing of the search
FINE_MM = 1.5                 # and of the check
AIM_MM = 0.2                  # the search goes on until a place clears by this, so that the finer check agrees
TOL_MM = 0.3
BLOCK, DRAWS, POLISH, MOVES = 4000, 5000, 24, 32
FAR = 1e3


def matrix(rpy_deg) -> np.ndarray:
    return Rotation.from_euler("xyz", rpy_deg, degrees=True).as_matrix()


def key(content, rules: dict, run_id: str) -> str:
    """gp.<12 hex>: the placement it stands in and the small parts with their rules."""
    regions = {n for t in content.gaps for n in t["rule"]["regions"]}
    specs = {n: s for n, s in rl.region_specs(rules, content.segment).items() if n in regions}
    doc = {"run": run_id, "parts": [{k: v for k, v in t.items() if k != "name"} for t in content.gaps], "regions": specs, "tight_mm": TIGHT_MM, "version": VERSION}
    return "gp." + hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


def outcome(big: str | None, gap: dict | None) -> str | None:
    """A content fits only when its small parts are in too. A shortfall of small parts is a search's answer, never a proof."""
    return "no fit found" if big == "fits" and gap and gap["missing"] else big


def state(content, rules: dict, space, doc: dict) -> tuple:
    """(Problem, its state X) of a placement run: every part back where its file has it, with the fixed rooms and the tool room of each motor."""
    problem, _ = rl.build(content, rules, space, doc["variant"])
    by = {p["part"]: p for p in doc["parts"]}
    X = []
    for b, choices in zip(problem.movers, problem.choices):
        p = by[b.name]
        want = [{k: v for k, v in s.items() if k != "at_mm"} for s in p["shapes"]]
        c = next(i for i, ch in enumerate(choices) if ch.region == p["region"] and (ch.names or {}) == p["shape_names"] and [s for s, _ in ch.shapes] == want)
        X.append((matrix(p["rpy_deg"]), np.array(p["centre_mm"], float), c))
    return problem, X


class Room:
    """What is free round a placement, as one distance grid a region: positive where a point may be, and by how much."""

    def __init__(self, problem, X, clearance: float, regions, extra: float = 0.0):
        self.sp, self.c, self.regions = problem.space, clearance, regions
        self.big = [(b, R, t, problem.shapes(X, e)) for e in problem.bodies(X) for b, R, t in [e[:3]]]
        self.extra = extra
        P = self.sp.P
        parts = self.to_big(P)
        self.f = {}
        for r in regions:
            own = np.minimum(self.sp.soft(r, clearance), self.sp.hard(r)).ravel()[self.sp.idx]
            self.f[r] = np.minimum(own, parts)
        self.g = {r: self.sp._grid(f, -50.0) for r, f in self.f.items()}

    def ask(self, b) -> float:
        return 0.0 if b.air else max(b.clearance, self.c) + (0.0 if b.room else self.extra)

    def to_big(self, Q) -> np.ndarray:
        out = np.full(len(Q), FAR)
        for b, R, t, sh in self.big:
            if sh:
                near = np.flatnonzero(np.linalg.norm(Q - t, axis=1) < max(float(np.linalg.norm(o)) + bd.reach_mm(s) for s, o in sh) + 60.0)
                out[near] = np.minimum(out[near], solve._union(sh, (Q[near] - t) @ R)[0] - self.ask(b))
        return out

    def static(self, r, Q) -> np.ndarray:
        (a, _), (b, _) = self.sp.margin(r, self.c, Q)
        return np.minimum(a, b)

    def take(self, shape, R, t) -> None:
        """A small part is in: the next ones keep their clearance from it."""
        d = bd.sdf(shape, (self.sp.P - t) @ R)[0] - self.c
        for r in self.regions:
            self.f[r] = np.minimum(self.f[r], d)
            self.g[r] = self.sp._grid(self.f[r], -50.0)


def _near(room, rule: dict, r: str, free: list):
    """[(grid, the most its nearest point may read)] of what a small part must be close to."""
    sp, out = room.sp, []
    if "beside" in rule:
        v = np.full(len(sp.P), FAR)
        for _, R, t, sh in free:
            v = np.minimum(v, solve._union(sh, (sp.P - t) @ R)[0])
        out.append((sp._grid(v, FAR), float(rule["within_mm"]) + room.extra))             # a fatter part is reached from further off
    elif "reach_mm" in (spec := sp.regions.get(r) or {}):
        out.append((sp.hold(r), float(spec["reach_mm"])))
    if "skin_mm" in rule:
        out.append((sp.skin, float(rule["skin_mm"])))
    return out


def find(room, shape: dict, rule: dict, free: list, hub, rng):
    """(margin, region, R, t) of a free place for one small part, about the nearest to `hub`, or None. Cells are asked in shells of growing distance."""
    sp, half = room.sp, np.array(shape["half"], float)
    S = np.vstack([bd.samples(shape, STEP_MM), bd.core(shape, STEP_MM)])
    long = float(np.linalg.norm(half))
    for r in rule["regions"]:
        near = _near(room, rule, r, free)
        ok = room.f[r] >= half.min() - 1.0
        for g, top in near:
            ok &= g.ravel()[sp.idx] <= top + long
        C = sp.P[ok]
        if not len(C):
            continue
        C = C[np.argsort(((C - hub) ** 2).sum(1), kind="stable")]

        def score(Rs, ts):
            W = (np.einsum("nij,kj->nki", Rs, S) + ts[:, None]).reshape(-1, 3)
            m = _trilinear(room.g[r], sp.o, sp.h, W)[0].reshape(len(Rs), -1).min(1)
            for g, top in near:
                m = np.minimum(m, top - _trilinear(g, sp.o, sp.h, W)[0].reshape(len(Rs), -1).min(1))
            return m

        lo, size = 0, BLOCK
        while lo < len(C):
            block, lo, size = C[lo:lo + size], lo + size, size * 2
            ts = block[rng.integers(len(block), size=DRAWS)] + rng.uniform(-sp.h / 2, sp.h / 2, (DRAWS, 3))
            Rs = Rotation.random(DRAWS, rng=rng).as_matrix()
            m = score(Rs, ts)
            for k in np.argsort(-m, kind="stable")[:POLISH]:
                R, t, best, step = Rs[k], ts[k], m[k], 6.0
                while step > 0.3 and best < AIM_MM:
                    move = np.vstack([np.zeros((1, 6)), rng.normal(size=(MOVES, 6)) * ([step] * 3 + [step / long] * 3)])
                    RR, tt = Rotation.from_rotvec(move[:, 3:]).as_matrix() @ R, t + move[:, :3]
                    v = score(RR, tt)
                    j = int(v.argmax())
                    if v[j] > best + 0.02:
                        R, t, best = RR[j], tt[j], v[j]
                    else:
                        step *= 0.6
                if best >= AIM_MM:
                    R, t = matrix(np.round(Rotation.from_matrix(R).as_euler("xyz", degrees=True), 3)), np.round(t, 2)      # as the file will have it
                    if (margin := check(room, shape, r, R, t)) >= -TOL_MM:
                        return margin, r, R, t
    return None


def check(room, shape: dict, r: str, R, t) -> float:
    """The margin at fine samples, against the placed parts and the small ones already in as shapes and not as a grid."""
    Q = np.vstack([bd.samples(shape, FINE_MM), bd.core(shape, FINE_MM)]) @ R.T + t
    m = min(float(room.static(r, Q).min()), float(room.to_big(Q).min()))
    for s, Rs, ts in room.__dict__.setdefault("small", []):
        m = min(m, float(bd.sdf(s, (Q - ts) @ Rs)[0].min()) - room.c)
    return m


def fill(problem, X, tenants: list, extra: float, seed: int = 0) -> tuple:
    """([part rows], [{tenant, count} without a place]). The parts that must stand beside another go first, then the thickest, each as near as it can to the
    middle of those already in; the first to the segment's upper end, where the wires come in."""
    rng = np.random.default_rng([171, seed])
    c = max(t["clearance_mm"] or 0.0 for t in tenants)
    room = Room(problem, X, c, list(dict.fromkeys(r for t in tenants for r in t["rule"]["regions"])), extra)
    order = sorted(tenants, key=lambda t: ("beside" not in t["rule"], -min(t["shape"]["half"]), t["id"]))
    top = np.array([0.0, 0.0, problem.space.seg.z_top])
    out, missing, middle = [], [], []
    for t in order:
        shape, rule = rl._geom(t["shape"]), t["rule"]
        free = [e for e in room.big if e[0].tenant == rule.get("beside") and not e[0].air]
        got = 0
        for n in range(t["count"]):
            if "beside" in rule and not free:
                break
            hub = np.mean(middle, axis=0) if middle else np.mean([e[2] for e in free], axis=0) if free else top
            z = find(room, shape, rule, free, hub, rng)
            if z is None:
                break
            margin, r, R, at = z
            row = {"part": t["id"] + (f" {n + 1}" if t["count"] > 1 else ""), "tenant": t["id"], "shape": shape, "region": r, "centre_mm": [runs._r(v) for v in at],
                   "rpy_deg": [runs._r(v, 3) for v in bd.euler_deg(R)], "margin_mm": runs._r(margin)}
            if free:
                Q = bd.samples(shape, FINE_MM) @ R.T + at
                i = min(range(len(free)), key=lambda i: float(solve._union(free[i][3], (Q - free[i][2]) @ free[i][1])[0].min()))
                row["against"] = free.pop(i)[0].name
            out.append(row)
            room.take(shape, R, at)
            room.__dict__.setdefault("small", []).append((shape, R, at))
            got += 1
            if "skin_mm" not in rule:
                middle.append(at)
        if got < t["count"]:
            missing.append({"tenant": t["id"], "count": t["count"] - got})
    return out, missing


def run(content, rules: dict, space, doc: dict) -> dict | None:
    """The gap run of a content whose big parts stand as in `doc`, or None where it has no small parts."""
    if not content.gaps:
        return None
    problem, X = state(content, rules, space, doc)
    n = sum(t["count"] for t in content.gaps)
    parts, missing = fill(problem, X, content.gaps, 0.0)
    if missing:                                                          # another order of luck, before a part is called homeless
        parts, missing = max(((parts, missing), fill(problem, X, content.gaps, 0.0, 1)), key=lambda e: len(e[0]))
    tight, short = fill(problem, X, content.gaps, TIGHT_MM)
    at = np.array([p["centre_mm"] for p in parts]).reshape(-1, 3)
    c = max(t["clearance_mm"] or 0.0 for t in content.gaps)
    grown = sum(np.prod([2 * (h + c) for h in p["shape"]["half"]]) for p in parts) / 1e6
    left = {z: {**e, "left_l": runs._r(e["left_l"] - grown, 3)} for z, e in doc["spread"].items() if z in ("segment", "inside-cage")}
    return {"schema": SCHEMA, "generated_by": "fy bodyplan place (tools/placement/gaps.py)", "id": key(content, rules, doc["id"]), "version": VERSION, "run": doc["id"], "segment": content.segment,
            "run_slack_mm": doc["slack_mm"], "of": n, "placed": len(parts), "parts": parts, "missing": missing,
            "span_mm": runs._r(max((float(np.linalg.norm(a - b)) for a in at for b in at), default=0.0), 1),
            "tight": {"fatter_mm": TIGHT_MM, "placed": len(tight), "missing": short},
            "room_left": {z: {**e, "ok": e["left_l"] >= e["need_l"]} for z, e in left.items()}}


def dump(doc: dict) -> str:
    return runs.dump(doc)


def path(root, content, rules: dict, run_id: str) -> Path:
    return Path(root) / RUN_DIR / f"{key(content, rules, run_id)}.json"


def _one(job) -> str:
    k, run_id = job
    W = runs._W
    c = W["contents"][k]
    doc = run(c, W["rules"], runs._space(c, {}), json.loads((Path(W["root"]) / runs.RUN_DIR / f"{run_id}.json").read_text(encoding="utf-8")))
    path(W["root"], c, W["rules"], run_id).write_text(dump(doc), encoding="utf-8", newline="\n")
    return f"{doc['id']} {doc['segment']} in {run_id}: {doc['placed']} of {doc['of']}, {doc['tight']['placed']} with the big parts {TIGHT_MM:g} mm fatter"


def place(root, contents: list, rules: dict, keep, segment: str | None = None) -> None:
    """Every small part's place in every placed content that has no gap run yet."""
    import parallel
    root = Path(root)
    (root / RUN_DIR).mkdir(parents=True, exist_ok=True)
    for seg in dict.fromkeys(c.segment for c in contents if c.gaps):
        if segment and seg != segment:
            continue
        jobs = {}
        for i, c in enumerate(contents):
            if i in keep and c.segment == seg and c.gaps:
                f = runs._have(root, c, rules, runs.segment_inputs(root, seg, rules, c.mounted), solve.Settings(), None)
                if f.is_file() and not (g := path(root, c, rules, f.stem)).is_file():
                    jobs[g.stem] = (i, f.stem)
        print(f"{seg}: small parts to place in {len(jobs)} layouts", flush=True)
        for line in parallel.ordered_map(_one, list(jobs.values()), runs._init, (str(root), seg)):
            print(line, flush=True)
