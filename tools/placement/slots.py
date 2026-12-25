"""The slot map (memo 158, after memo 151's): where each motor of bodyplan/slots.yaml has room when it is the only movable part in a segment, and
which way its shaft can point there.

A motor is its can with a mounting plate on one end (6 mm thick, 3 mm wider all round, memo 148), or in line with a bone its can in a casing. Its
centre is tried on a grid and its shaft along 13 directions, under the rules a placement keeps (rules.py, space.py): the skin's shell, the spine,
the ribs, the region's own planes and bone, a holder within reach, and the rooms every live body plan keeps free, such as the ball at each hip.
The drum, the cables, the tool room, the other parts and any motion a region's planes do not carry are not asked, so a place here is a place
to start from, and only a miss says something about a body plan: a motor with no room alone has none among others."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from envelope import occupancy

from . import bodies as bd
from . import rules as rl
from . import runs

FILE = "bodyplan/slots.yaml"
OUT_JSON = "bodyplan/derived/slots.json"
OUT_MD = "bodyplan/SLOTS.md"
SCHEMA = "bodyplan-slots/1"
VERSION = "1"
STEP_MM = 6.0                 # the grid of centres (memo 151's)
SURFACE_MM = 8.0              # between two samples of the motor's outside
FINE = (3.0, 1.5, 0.75)       # the best centre is moved by these in turn
TILTS, LEAN = (6.0, 3.0, 1.5), 12.0      # and its shaft leaned by these, degrees, to at most LEAN from the direction asked: a limb is not quite upright
PLATE_MM, RIM_MM = 6.0, 3.0   # memo 148's mounting plate: its thickness, and how much wider than the can it is all round
CLEAR_MM = 5.0
NEXT = "with the belly"       # the region name of a segment read with the one above it
PASSES = (8, 24, 80, 0)      # samples read in each pass (0: the rest), a centre dropped as soon as it misses
BARS = (0.0, -4.0, -10.0, -18.0)         # the margins a scan asks for in turn
UNSURE_MM = 1.5             # too close to call: the grid's cells are 4 mm, and level 1's runs, which turn a motor freely, beat the map by at most 1.2 mm (memo 158)
WORST_MM = -30.0             # a miss worse than this is not measured: "no place"
_S = np.sqrt(0.5)
DIRECTIONS = {"across": (0, 1, 0), "fore-aft": (1, 0, 0), "upright": (0, 0, 1),
              "level, 45° left": (_S, _S, 0), "level, 45° right": (_S, -_S, 0), "tipped 45° forward": (_S, 0, _S), "tipped 45° back": (-_S, 0, _S),
              "leaning 45° left": (0, _S, _S), "leaning 45° right": (0, -_S, _S),
              **{f"slanted {a} and {b}": tuple(np.array(v) / np.sqrt(3)) for a, b, v in (("forward", "left", (1, 1, 1)), ("forward", "right", (1, -1, 1)), ("back", "left", (-1, 1, 1)), ("back", "right", (-1, -1, 1)))}}
MAIN = ("across", "fore-aft", "upright")


def load(root) -> dict:
    import yaml
    from jsonschema import Draft202012Validator
    root = Path(root)
    d = yaml.safe_load((root / FILE).read_text(encoding="utf-8"))
    schema = json.loads((Path(__file__).resolve().parents[2] / "docs/schemas/slots-1.schema.json").read_text(encoding="utf-8"))
    for e in Draft202012Validator(schema).iter_errors(d):
        raise SystemExit(f"{FILE}: {'/'.join(str(x) for x in e.absolute_path)}: {e.message}")
    return d


def always(contents: list, segment: str) -> set:
    """The tenants with a fixed place or a reserved room that every live content of a segment has."""
    sets = [{t["id"] for t in c.tenants if t["rule"]["role"] in ("reserve", "fixed")} for c in contents if c.segment == segment]
    return set.intersection(*sets) if sets else set()


def fixed(contents: list, rules: dict, space, segment: str) -> list:
    """Those rooms as bodies, with the segment's keep-outs."""
    c = next(c for c in contents if c.segment == segment)
    keep = always(contents, segment) | {k["name"] for k in (rules.get("keep_out") or {}).get(segment) or []}
    return [b for b in rl.build(c, rules, space)[0].statics if b.tenant in keep]


def inputs(root, segment: str, rules: dict, contents: list, spec: dict) -> str:
    """12 hex of what a segment's map is made from; needs no envelope cache."""
    c = next(c for c in contents if c.segment == segment)
    keep = always(contents, segment)
    d = {"version": VERSION, "reads": runs.segment_inputs(root, segment, rules), "fixed": [{k: v for k, v in t.items() if k != "name"} for t in c.tenants if t["id"] in keep],
         "keep_out": (rules.get("keep_out") or {}).get(segment), "rooms": spec["rooms"][segment], "joined": [spec["joined"], runs.segment_inputs(root, spec["joined"]["above"], rules)] if NEXT in spec["rooms"][segment] else None, "motors": [[m["name"], m["diameter"], m["length"]] for m in spec["motors"]]}
    return hashlib.sha256(json.dumps(d, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:12]


def unit(motor: dict, casing: float | None) -> tuple:
    """(shapes, grip) of a motor about its can's centre, its shaft along z. In line with a bone it has no plate, and its centre is what must be near the
    bone's line, as in rules.py."""
    d, n = float(motor["diameter"]), float(motor["length"])
    if casing is not None:
        return [({"type": "cylinder", "diameter": d + 2 * casing, "length": n + 2 * casing}, np.zeros(3))], []
    plate = ({"type": "cylinder", "diameter": d + 2 * RIM_MM, "length": PLATE_MM}, np.array([0.0, 0.0, (n + PLATE_MM) / 2]))
    return [({"type": "cylinder", "diameter": d, "length": n}, np.zeros(3)), plate], [plate]


def filling(shape: dict, step: float) -> np.ndarray:
    """Points all through a cylinder about `step` apart, so nothing thinner than a motor can hide inside one."""
    r, half = bd.radius(shape), float(shape["length"]) / 2
    zs = np.linspace(-half, half, max(2, int(np.ceil(2 * half / step)) + 1))[1:-1]
    out = [[0.0, 0.0]]
    for rr in np.arange(step, r - step / 4, step):
        a = np.arange(n := max(6, int(np.ceil(2 * np.pi * rr / step)))) * 2 * np.pi / n
        out += np.column_stack([rr * np.cos(a), rr * np.sin(a)]).tolist()
    return np.array([[x, y, z] for z in zs for x, y in out]).reshape(-1, 3)


class Room:
    """One region of a segment as two grids: `soft`, the margin the answer is read from, and `hard`, planes that must hold whatever the margin."""

    def __init__(self, space, region: str, statics: list):
        self.space, self.region = space, region
        spec = space.regions.get(region) or {}
        self.casing, self.reach = spec.get("casing_mm"), spec.get("reach_mm")
        self.hard = space.hard(region)
        self.open = space.soft(region, CLEAR_MM)                                       # without the rooms kept free
        v = np.full(len(space.P), 1e3)
        for b in statics:
            v = np.minimum(v, b.sdf((space.P - b.t) @ b.R)[0] - max(CLEAR_MM, b.clearance))
        self.soft = np.ascontiguousarray(np.minimum(self.open, space._grid(v, 1e3)), np.float32) if statics else self.open
        self.hold = space.hold(region) if self.reach is not None else None

    def ask(self, unit_, R, C, grid, bar=-np.inf) -> np.ndarray:
        """The margin of a motor turned by R at each centre of C: -inf where a plane is crossed or it is below `bar`. A holder out of reach
        counts by how far out of reach it is, as in a placement: a miss is what every rule would have to give at once."""
        shapes, grip = unit_
        S = np.vstack([f(s, SURFACE_MM) + o for s, o in shapes for f in (bd.samples, filling)]) @ R.T
        S = S[np.argsort(-np.linalg.norm(S, axis=1), kind="stable")]                   # the corners first: they find most misses
        cut, passes = 0, []
        for n in PASSES:                                                               # each pass a spread of what is left, few points first
            k = max(1, (len(S) - cut) // n) if n else 1
            take = np.arange(cut, len(S), k)
            passes.append(S[take])
            S, cut = np.vstack([S[:cut], S[take], np.delete(S[cut:], take - cut, axis=0)]), cut + len(take)
        out = np.full(len(C), -np.inf)
        live = np.arange(len(C))
        if self.hold is not None:
            G = np.vstack([bd.samples(s, SURFACE_MM) + o for s, o in grip]) @ R.T if grip else np.zeros((1, 3))
            far = self.reach - min(max(bar, WORST_MM), 0.0)       # further from a holder than this is below the bar
            live = live[self._at(self.hold, np.zeros((1, 3)), C)[:, 0] <= far + np.linalg.norm(G, axis=1).max()]
        m = np.full(len(live), np.inf)
        for n, Q in enumerate(passes):
            if n == 2 and self.hold is not None and len(live):                         # after two cheap passes: the grip has many points
                near = self._at(self.hold, G[::4], C[live]).min(axis=1) <= far + SURFACE_MM * 2
                live, m = live[near], m[near]
                out_of = self.reach - (self._at(self.hold, G, C[live]).min(axis=1) if len(live) else np.zeros(0))
                m = np.minimum(m, np.where(out_of < 0, out_of, np.inf))
                live, m = live[out_of >= self.reach - far], m[out_of >= self.reach - far]
            if not len(live) or not len(Q):
                continue
            m = np.minimum(m, self._at(grid, Q, C[live]).min(axis=1))
            keep = (m >= bar) & (self._at(self.hard, Q, C[live]).min(axis=1) >= 0)
            live, m = live[keep], m[keep]
        out[live] = m
        return out

    def _at(self, grid, pts, C) -> np.ndarray:
        """The grid's value at every point of `pts` carried to every centre of C."""
        g = ((C[:, None, :] + pts[None]).reshape(-1, 3) - self.space.o) / self.space.h - 0.5
        v = ndimage.map_coordinates(grid, g.T, order=1, mode="nearest", prefilter=False)
        out = np.flatnonzero(((g < 0) | (g > np.array(grid.shape) - 1)).any(axis=1))              # past the grid: its edge less the way there
        if len(out):
            v[out] -= np.linalg.norm(g[out] - np.clip(g[out], 0, np.array(grid.shape) - 1), axis=1) * self.space.h
        return v.reshape(len(C), len(pts))


class Joined:
    """Two stacked segments read as one room (memo 151 read the pelvis and belly so): the line between them is no wall. It stands in for a Space, in the
    lower one's frame: the skin is the two skins' union, both spines are kept clear of, the lower one's floor and the upper one's planes and top hold, and a
    part is held by the lower one's bones or, above them, by its rim."""

    def __init__(self, low, low_region: str, high, high_region: str):
        from .space import _trilinear
        self.o, self.h = low.o, low.h
        off = np.asarray(high.seg.meta["origin_xyz"], float) - np.asarray(low.seg.meta["origin_xyz"], float)
        top = high.seg.z_top + off[2]
        self.shape = (*low.shape[:2], int(np.ceil((top - low.o[2]) / low.h)) + 4)
        P = np.stack(np.meshgrid(*[self.o[i] + self.h * (np.arange(n) + 0.5) for i, n in enumerate(self.shape)], indexing="ij"), axis=-1).reshape(-1, 3)
        self.regions = {NEXT: {"reach_mm": low.regions[low_region]["reach_mm"]}}
        read = lambda sp, grid, d: _trilinear(grid, sp.o, sp.h, P - d)[0]
        nil = np.zeros(3)
        soft = np.maximum(read(low, low.skin, nil), read(high, high.skin, off))
        for sp, d in ((low, nil), (high, off)):
            for _, comp, pose in sp.spine_items:                    # from its shapes: a grid says nothing of a column past its own end
                soft = np.minimum(soft, occupancy.shape_sdf(comp.primitive, pose)(P - d) - comp.clearance_mm)
        rim, z = low.seg.z_top, P[:, 2]
        planes = [d - (P - off) @ [nx, ny, nz] for nx, ny, nz, d in high.regions[high_region].get("planes") or []]
        hard = np.minimum(z - (low.seg.z_top - low.seg.length), top - z)
        for v in planes:
            hard = np.where(z > rim, np.minimum(hard, v), hard)
        hold = read(low, low.hold(low_region), nil)
        grid = lambda v: np.ascontiguousarray(v.reshape(self.shape), np.float32)
        self._soft, self._hard, self._held = grid(soft), grid(hard), grid(np.where(z > rim, np.minimum(hold, z - rim), hold))
        self.idx = np.flatnonzero(soft > -15.0)
        self.P = P[self.idx]

    def _grid(self, values, outside):
        g = np.full(self.shape, outside, np.float32)
        g.ravel()[self.idx] = values
        return g

    def soft(self, region, clearance):
        return self._soft

    def hard(self, region):
        return self._hard

    def hold(self, region):
        return self._held


def scan(room: Room, motor: dict, axis, grid, floor=WORST_MM) -> dict:
    """{places, best_mm, best_at, best_axis, box_mm} of a motor with its shaft along `axis`, its plate at either end; nothing under `floor` is
    looked for."""
    sp = room.space
    u = unit(motor, room.casing)
    turns = [bd.rotation_to(np.array(axis, float) * s) for s in ((1, -1) if room.casing is None else (1,))]

    def ask(C, bar=-np.inf, lean=np.eye(3)):
        return np.max([room.ask(u, lean @ R, C, grid, bar) for R in turns], axis=0) if len(C) else np.zeros(0)

    lo, hi = sp.P.min(axis=0), sp.P.max(axis=0)
    ax = [np.arange(np.ceil(a / STEP_MM), np.floor(b / STEP_MM) + 1) * STEP_MM for a, b in zip(lo, hi)]
    C = np.stack(np.meshgrid(*ax, indexing="ij"), axis=-1).reshape(-1, 3)
    # a distance falls by at most 1 mm a mm, so a centre's own value less the motor's inner radius bounds its margin from above
    top = room._at(grid, np.zeros((1, 3)), C)[:, 0] - bd.ball_mm(u[0][0][0])
    C, top = C[top >= floor], top[top >= floor]
    if not len(C):
        return {"places": 0, "best_mm": None, "best_at": None}
    for bar in (b for b in BARS if b > floor) if floor < 0 else ():       # a high bar drops most centres early; lower it only if none clears it
        m = ask(C[top >= bar], bar)
        if np.isfinite(m).any():
            break
    else:
        bar = floor
        m = ask(C[top >= bar], bar)
    C = C[top >= bar]
    ok = m >= 0
    out = {"places": int(ok.sum())}
    if ok.any():
        out["box_mm"] = [[float(C[ok][:, k].min()), float(C[ok][:, k].max())] for k in range(3)]
    if not np.isfinite(m).any():
        return {**out, "best_mm": None, "best_at": None}
    best, at = float(m.max()), C[int(np.argmax(m))]
    step = np.stack(np.meshgrid(*[[-1, 0, 1]] * 3, indexing="ij"), axis=-1).reshape(-1, 3)

    def settle(at, best, lean, sizes):
        for s in sizes:
            for _ in range(8):
                Q = at + s * step
                v = ask(Q, best, lean)
                if v.max() <= best + 1e-6:
                    break
                best, at = float(v.max()), Q[int(np.argmax(v))]
        return best, at

    lean, axis = np.eye(3), np.array(axis, float)
    best, at = settle(at, best, lean, FINE)
    sides = np.linalg.svd(axis[None])[2][1:]                                           # the two ways to lean it
    for deg in TILTS:
        for _ in range(4):
            tries = [(*settle(at, best, L, FINE[1:]), L) for u_ in (*sides, *-sides) if axis @ (L := bd.rotation(u_ * np.radians(deg)) @ lean) @ axis >= np.cos(np.radians(LEAN))]
            top = max(tries, key=lambda x: x[0], default=None)
            if top is None or top[0] <= best + 0.05:
                break
            best, at, lean = top
    out["best_axis"] = [round(float(x), 3) + 0.0 for x in lean @ axis]
    return {**out, "best_mm": round(best, 1) + 0.0, "best_at": [round(float(x), 1) + 0.0 for x in at]}


# ---- the document ------------------------------------------------------------------------------------------------------------------------

_W = {}


def _init(root):
    rules = rl.load(root)
    _W.update(root=root, rules=rules, contents=runs.all_contents(root, rules), spec=load(root), rooms={})


def _one(job):
    segment, region, k = job
    if (segment, region) not in _W["rooms"]:
        sp = runs.load_space(_W["root"], segment, _W["rules"])
        kept = fixed(_W["contents"], _W["rules"], sp, segment)
        if region == NEXT:
            j = _W["spec"]["joined"]
            sp = Joined(sp, j["region"], runs.load_space(_W["root"], j["above"], _W["rules"]), j["above_region"])
        _W["rooms"] = {(segment, region): Room(sp, region, kept)}
    room, motor = _W["rooms"][segment, region], _W["spec"]["motors"][k]
    by = {n: scan(room, motor, a, room.soft) for n, a in DIRECTIONS.items()}
    top = max((r["best_mm"] for r in by.values() if r["best_mm"] is not None), default=None)
    row = {"segment": segment, "region": region, "motor": motor["name"], "best_mm": top, "directions": by}
    if room.soft is not room.open:                                       # what the rooms kept free cost
        for a in DIRECTIONS.values():                                    # only what beats the best so far
            free = scan(room, motor, a, room.open, WORST_MM if top is None else top)["best_mm"]
            top = top if free is None else free if top is None else max(top, free)
        row["best_without_kept_rooms_mm"] = top
    return row


def build_doc(root, segment=None, say=print) -> dict:
    import parallel
    root = Path(root)
    spec = load(root)
    rules = rl.load(root)
    contents = runs.all_contents(root, rules)
    old = json.loads((root / OUT_JSON).read_text(encoding="utf-8")) if (root / OUT_JSON).is_file() else {"inputs": {}, "rows": []}
    want = {s: inputs(root, s, rules, contents, spec) for s in spec["rooms"]}
    todo = [s for s in want if (segment is None or s == segment) and old["inputs"].get(s) != want[s]]
    jobs = [(s, r, k) for s in todo for r in spec["rooms"][s] for k in range(len(spec["motors"]))]
    say(f"fy bodyplan slots: {len(jobs)} to scan")
    new = parallel.ordered_map(_one, jobs, _init, (str(root),)) if jobs else []
    got = {(r["segment"], r["region"], r["motor"]): r for r in [*(r for r in old["rows"] if r["segment"] not in todo), *new]}
    rows = [got[k] for s, rs in spec["rooms"].items() for r in rs for m in spec["motors"] if (k := (s, r, m["name"])) in got]
    return {"schema": SCHEMA, "generated_by": "fy bodyplan slots (tools/placement/slots.py)", "inputs": {s: want[s] if s in todo else old["inputs"][s] for s in want if s in todo or s in old["inputs"]},
            "step_mm": STEP_MM, "directions": {n: [round(float(x), 4) for x in a] for n, a in DIRECTIONS.items()}, "motors": spec["motors"],
            "kept_free": {s: sorted(always(contents, s) | {k["name"] for k in (rules.get("keep_out") or {}).get(s) or []}) for s in spec["rooms"]}, "rows": rows}


def ways(row: dict) -> tuple:
    """(the main directions that fit, how many slanted ones do)."""
    fit = [n for n, r in row["directions"].items() if r["places"] or r["best_mm"] is not None and r["best_mm"] >= 0]
    return [n for n in MAIN if n in fit], sum(n not in MAIN for n in fit)


def _seg(s) -> str:
    return s.replace("seg.", "").replace("_", " ")


def _cell(row: dict) -> str:
    if row["best_mm"] is None:
        return "no place"
    if row["best_mm"] < 0:
        return f"{row['best_mm']:+.1f}"
    main, slant = ways(row)
    return f"**{row['best_mm']:+.1f}** " + (", ".join(main) if main else "slanted only") + (f" +{slant}" if main and slant else "")


def render(doc: dict) -> str:
    out = ["<!-- Generated by fy bodyplan slots (tools/placement/slots.py) from bodyplan/slots.yaml and the placement rules. Do not edit. -->", "# Slot map: where each motor has room, and which way it can point", "",
           "Each motor is tried **alone** in each segment, as its can with a mounting plate, or in line with the bone in a 4 mm casing. The number is its spare room in mm at the best place found; below zero it does not fit there however it is turned. "
           f"After a fit come the ways its shaft can point: **across** the body, **fore-aft**, **upright**, and how many of ten slanted directions also work. A shaft may lean up to {LEAN:g}° from the way named.", "",
           f"A miss is firm, and a deep one can be worse than its number. A fit is only a place to start: the drum, cables, tool room, the other parts and the hip's motion are not counted. The distances are read from a 4 mm grid, so treat anything within about {UNSURE_MM:g} mm of zero as undecided. **No place** means more than {-WORST_MM:g} mm short. A miss counts every rule alike, as the placement runs do: a motor 8 mm short may overlap by 8 mm, or sit 8 mm too far from what it bolts to.", ""]
    for s in dict.fromkeys(r["segment"] for r in doc["rows"]):
        rows = [r for r in doc["rows"] if r["segment"] == s]
        regions = list(dict.fromkeys(r["region"] for r in rows))
        kept = doc["kept_free"].get(s) or []
        free = any("best_without_kept_rooms_mm" in r for r in rows)
        out += [f"## {_seg(s).capitalize()}", ""] + ([f"Rooms kept free: {', '.join(kept)}.", ""] if kept else [])
        out += ["| Motor | Can, mm | " + " | ".join(regions) + (" | If the kept rooms were not there |" if free else " |"), "|---|---|" + "---|" * (len(regions) + free)]
        for m in doc["motors"]:
            mine = {r["region"]: r for r in rows if r["motor"] == m["name"]}
            if mine:
                best = max((r["best_without_kept_rooms_mm"] for r in mine.values() if r.get("best_without_kept_rooms_mm") is not None), default=None)
                out.append(f"| {m['name']} | {m['diameter']:g} x {m['length']:g} | " + " | ".join(_cell(mine[g]) for g in regions) + (f" | {'no place' if best is None else f'{best:+.1f}'} |" if free else " |"))
        out.append("")
    out += ["The motors and what each is for are in `bodyplan/slots.yaml`; every direction's places, with where they are, in `bodyplan/derived/slots.json`."]
    return "\n".join(out) + "\n"


GLYPH = {"across": "↔", "fore-aft": "⊙", "upright": "↕"}


def picture(doc: dict, path) -> None:
    """The map on one page: a motor a row, a room a column, coloured by the spare room, with the ways the shaft can point."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    cols = list(dict.fromkeys((r["segment"], r["region"]) for r in doc["rows"]))
    got = {(r["segment"], r["region"], r["motor"]): r for r in doc["rows"]}
    fig, ax = plt.subplots(figsize=(1.15 * len(cols) + 2.6, 0.52 * len(doc["motors"]) + 2.3), dpi=170)
    for i, m in enumerate(doc["motors"]):
        ax.text(-0.08, i + 0.36, m["name"], ha="right", va="center", fontsize=9, color="#1a1a19")
        ax.text(-0.08, i + 0.7, f"{m['diameter']:g} x {m['length']:g} mm", ha="right", va="center", fontsize=6.5, color="#6b6a64")
        for j, c in enumerate(cols):
            r = got.get((*c, m["name"]))
            if r is None:
                continue
            x = r["best_mm"]
            miss = x is None or x < -UNSURE_MM
            tone = "#f6d9cf" if miss else "#e6e5e0" if x < UNSURE_MM else plt.get_cmap("Blues")(0.16 + 0.34 * min(x, 30) / 30)
            ax.add_patch(plt.Rectangle((j + 0.02, i + 0.04), 0.96, 0.92, color=tone, lw=0))
            ax.text(j + 0.5, i + (0.5 if x is None or x < 0 else 0.34), "none" if x is None else f"{x:+.0f}" if abs(x) >= 10 else f"{x:+.1f}", ha="center", va="center", fontsize=9, color="#1a1a19")
            if x is not None and x >= 0:
                main, slant = ways(r)
                ax.text(j + 0.5, i + 0.74, " ".join([GLYPH[w] for w in main] + (["∕"] if slant else [])), ha="center", va="center", fontsize=9, color="#1a1a19")
    for j, (seg, region) in enumerate(cols):
        ax.text(j + 0.5, -0.12, region.replace("in line with the bone", "in line\nwith bone").replace("beside the bone", "beside\nbone").replace("with the belly", "with the\nbelly").replace("near a bone", "alone").replace("on the ", "on the\n").replace("-cage", "\nribs"),
                ha="center", va="bottom", fontsize=7.5, color="#1a1a19")
    k = 0
    for seg in dict.fromkeys(c[0] for c in cols):
        n = sum(c[0] == seg for c in cols)
        ax.plot([k + 0.04, k + n - 0.04], [-1.02, -1.02], color="#6b6a64", lw=0.8)
        ax.text(k + n / 2, -1.1, _seg(seg), ha="center", va="bottom", fontsize=9.5, fontweight="bold", color="#1a1a19")
        k += n
    ax.text(0, len(doc["motors"]) + 0.25, "Spare room in mm at the best place, each motor alone. Blue fits, grey is too close to call, pink misses.\n"
            f"None: more than {-WORST_MM:g} mm short.\n"
            "Ways the shaft can point, seen from the front:  ↔ across   ⊙ fore-aft   ↕ upright   ∕ slanted", fontsize=7.5, va="top", color="#1a1a19")
    ax.set_xlim(-2.0, len(cols))
    ax.set_ylim(len(doc["motors"]) + 1.3, -1.7)
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def build_cli(root, segment=None, image=None) -> int:
    root = Path(root)
    doc = build_doc(root, segment)
    (root / OUT_JSON).write_text(json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (root / OUT_MD).write_text(render(doc), encoding="utf-8", newline="\n")
    if image:
        picture(doc, image)
    print(f"wrote {OUT_JSON} and {OUT_MD}: {len(doc['rows'])} rows")
    return 0
