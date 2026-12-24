"""Memo 156, places: how deep must the ribs be dented to put shoulder motors outside them and still keep the side-fall travel?

Two ways to carry a motor:
  ride   it hangs on the shoulder block and moves with the joint in a fall, so the cables between motor and joint never change length;
  fixed  it is bolted to the chest beside the fall path (memo 152's place), clear of adr-0025 D8(b)'s swept room.
The search is over the motors' centres and axes together. It holds every other limit (skin less the 5 mm shell, spine, the arm's hard core in every
required pose, the joint ball, the other motors, the midline, and Harmonia's no-hardware zones: the breasts, which are the chest's fall stroke by
memo 109c, and the skin over the ribs), keeps the straight line from each motor to the joint 3 mm clear of the arm and the skin, and minimises the dent: the deepest any swept part goes into today's ribcage wall
plus the 2 mm gap. `ride` sweeps the motors and the ball together over the side travel T along the collarbone and over the 15.3 deg rotations of
the forward and backward falls. The dent is local: only what the swept parts touch.

Fields and motor allowances (3 mm on the radius, 3 mm each end) are memo 152's. A random start plus a local search: each dent is an upper bound.
Usage: python places.py [case ...]   Writes data/places/<case>.json.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.optimize import minimize
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "tools"), str(ROOT / "experiments/dg-016-shoulder-rework/package/scripts")]
import layout as lay  # noqa: E402
import scorecard as sc  # noqa: E402
from closures import MEMBER_R  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402
from scorecard import Fields, sp  # noqa: E402

SIZES = {"S": (69.0, 25.0), "B": (87.0, 32.0), "G": (79.0, 67.0), "T": (69.0, 52.0)}   # catalog: AKE60-8, AKE80-8, AK60-39; T is two AKE60-8 back to back, 2 mm apart
SETS = {"B": ["B"], "S": ["S"], "SS": ["S", "S"], "BB": ["B", "B"], "SSB": ["S", "S", "B"], "SSG": ["S", "S", "G"], "SSSS": ["S"] * 4, "T": ["T"]}
ROT = math.radians(lay.FALL_ROT_DEG)
NO_HARDWARE = ("b", "c")                     # bodyplan/placement.yaml#/no_hardware: breast, rib_cover (region letters of data/skeleton/cage_wall.json)
LINE_AT = np.linspace(0.0, 1.0, 40)[:, None]
N_RANDOM, N_KEEP, N_POLISH = 60000, 150, 10


def rot_about(axis, th):
    a = axis / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


class Room:
    def __init__(self):
        self.s = s = Shoulder()
        self.G = G = Grid(s)
        self.F = F = Fields(s, G)
        self.P = G.P
        # memo 152's geom.py reads the spine 43 mm too far forward: it adds the model-to-segment offset to a registry authored in the model frame
        # (tools/envelope/registry.py, frame_offset_mm). Corrected here, on the same lattice.
        v = np.full(len(G.P), 1e3)
        for f, clr in s.spine:
            v = np.minimum(v, f(G.P) - clr)
        G.f["spine"] = F.spine = v.reshape(G.shape).astype(np.float32)
        own = (-G.P[:, 1] - lay.MIDLINE_GAP / 2).reshape(G.shape)
        _, reg = s.cage.at(G.P + s.off_T)
        ban = (np.isin(reg, NO_HARDWARE) & (F.wall.ravel() > 0) & (F.skin_T.ravel() > -s.t)).reshape(G.shape)
        edt = ndimage.distance_transform_edt
        zones = np.where(ban, -edt(ban), edt(~ban)) * G.H
        self.hard0 = np.minimum.reduce([F.skin_T, F.sweep, F.out_ball, F.spine, own, zones]).astype(np.float32)     # at rest, everything but the ribs
        self.line = np.minimum(np.maximum(F.skin_T, G.f["ball"]), F.sweep).astype(np.float32)      # what a cable's straight line must stay clear of
        self.wall0 = (F.wall - s.rib_gap).astype(np.float32)

    def moves(self, T):
        s = self.s
        out = [(np.eye(3), -a * s.uc) for a in np.arange(0.0, T + 1e-9, 5.0)]
        e1, e2 = s.frame(s.uc)
        for az in np.arange(0, 360, 45):
            R = rot_about(math.cos(math.radians(az)) * e1 + math.sin(math.radians(az)) * e2, ROT)
            out.append((R, s.pivot - R @ s.pivot))
        return out

    def swept(self, field, T):
        """field's least value at a point while the point rides with the shoulder block (2 mm lattice)."""
        out = field.copy()
        for R, t in self.moves(T)[1:]:
            q = ((self.P @ R.T + t - self.G.o) / self.G.H).T.reshape(3, *self.G.shape)
            out = np.minimum(out, self.G._nd.map_coordinates(field, q, order=1, mode="nearest").astype(np.float32))
        return out


def cyl_pts(s, od, L, step):
    return s.cylinder_points(np.zeros(3), np.array([0, 0, 1.0]), od / 2 + sc.MOUNT_R, L + sc.MOUNT_END, step=step)


def solid_pts(s, od, L, step):
    """Points through the whole volume, so that a motor lying exactly inside another still reads as an overlap."""
    R, H = od / 2 + sc.MOUNT_R, L + sc.MOUNT_END
    return np.vstack([cyl_pts(s, od, L, step)] + [s.cylinder_points(np.zeros(3), np.array([0, 0, 1.0]), R * f, H * f, step=step) for f in (0.7, 0.35, 0.05)])


def basis(w):
    """Rotations taking z to each w."""
    w = np.atleast_2d(w)
    a = np.cross(w, np.array([0.3, 0.5, 0.81]))
    a /= np.linalg.norm(a, axis=1)[:, None]
    return np.stack([a, np.cross(w, a), w], axis=2)


def pair_gap(c1, w1, r1, L1, pts2):
    return float(lay.cyl_sd(pts2, c1, w1, r1, L1).min())


def line_clear(room, C):
    """The least clearance of the straight line from each centre in C to the joint, less memo 152's 3 mm."""
    C = np.atleast_2d(C)
    X = C[:, None, :] + LINE_AT[None] * (room.s.sjc - C)[:, None, :]
    return room.G.sample(room.line, X.reshape(-1, 3)).reshape(len(C), -1).min(1) - lay.PATH_CLEAR


def solve(room, hard, wall, units, seed=0):
    s, G = room.s, room.G
    rng = np.random.default_rng(seed)
    pools = {}
    for u in set(units):
        loc = cyl_pts(s, *SIZES[u], step=11.0)
        rough = np.where((hard > min(SIZES[u]) / 2).ravel())[0]
        rough = rough[np.linalg.norm(G.P[rough] - s.sjc, axis=1) < 170.0]
        if not len(rough):
            return None
        C = G.P[rng.choice(rough, N_RANDOM)]
        W = rng.normal(size=(N_RANDOM, 3))
        W /= np.linalg.norm(W, axis=1)[:, None]
        B = basis(W)
        h, d = np.empty(N_RANDOM), np.empty(N_RANDOM)
        for i in range(0, N_RANDOM, 4000):
            X = (np.einsum("nij,mj->nmi", B[i:i + 4000], loc) + C[i:i + 4000, None, :]).reshape(-1, 3)
            h[i:i + 4000] = G.sample(hard, X).reshape(-1, len(loc)).min(1)
            d[i:i + 4000] = G.sample(wall, X).reshape(-1, len(loc)).min(1)
        h = np.minimum(h, line_clear(room, C))
        order = np.argsort(np.maximum(-d, 0) + 4 * np.maximum(-h, 0))[:6000]
        pool = []                                                         # the best, kept at least 8 mm apart so that the whole room is represented
        for k in order:
            if all(np.linalg.norm(C[k] - p[0]) > 8.0 for p in pool):
                pool.append((C[k], W[k], float(np.maximum(-d[k], 0) + 4 * max(-h[k], 0))))
            if len(pool) >= N_KEEP:
                break
        pools[u] = pool
    starts = [([], 0.0)]
    for u in units:                                                       # beam over the motors, pair overlaps priced
        nxt = []
        cp = solid_pts(s, *SIZES[u], step=11.0)
        for st, _ in starts:
            for c, w, j in pools[u]:
                X = cp @ basis(w)[0].T + c
                ov = sum(max(0.0, -pair_gap(c2, w2, SIZES[u2][0] / 2 + 3, SIZES[u2][1] + 6, X)) for (c2, w2, _), u2 in zip(st, units))
                nxt.append((st + [(c, w, j)], max([j] + [x[2] for x in st]) + 3 * ov))
        nxt.sort(key=lambda x: x[1])
        pick = []                                                         # keep the starts different from one another
        for x in nxt:
            if all(max(np.linalg.norm(a[0] - b[0]) for a, b in zip(x[0], y[0])) > 6.0 for y in pick):
                pick.append(x)
            if len(pick) >= (N_POLISH if len(pick[0][0]) == len(units) else 20):
                break
        starts = pick
    solid = [solid_pts(s, *SIZES[u], step=6.0) for u in units]
    fine = [cyl_pts(s, *SIZES[u], step=4.0) for u in units]

    def parts(x, st):
        out = []
        for i, (c, w, _) in enumerate(st):
            B = basis(w)[0]
            v = w + x[5 * i + 3] / 57.3 * B[:, 0] + x[5 * i + 4] / 57.3 * B[:, 1]
            out.append((c + x[5 * i:5 * i + 3], v / np.linalg.norm(v)))
        return out

    def score(ps):
        X = [f @ basis(w)[0].T + c for f, (c, w) in zip(fine, ps)]
        hs = min([float(G.sample(hard, q).min()) for q in X] + [float(line_clear(room, c)[0]) for c, _ in ps])
        ds = [max(0.0, -float(G.sample(wall, q).min())) for q in X]
        gap = 1e3
        V = [f @ basis(w)[0].T + c for f, (c, w) in zip(solid, ps)]
        for i in range(len(ps)):
            for j in range(i):
                gap = min(gap, pair_gap(ps[j][0], ps[j][1], SIZES[units[j]][0] / 2 + 3, SIZES[units[j]][1] + 6, V[i]))
        return max(ds), hs, gap, ds

    best, missed = None, []
    for st, _ in starts:
        def cost(x, st=st):
            d, h, g, ds = score(parts(x, st))
            return d + 0.05 * sum(ds) + 8 * max(0.0, 0.05 - h) + 8 * max(0.0, 0.05 - g)
        x = np.zeros(5 * len(st))
        for size in (8.0, 4.0, 2.0, 1.0):
            sim = np.vstack([x] + [x + size * np.eye(len(x))[i] for i in range(len(x))])
            x = minimize(cost, x, method="Nelder-Mead", options={"initial_simplex": sim, "maxiter": 250 * len(st), "xatol": 0.05, "fatol": 0.02, "adaptive": True}).x
        ps = parts(x, st)
        d, h, g, ds = score(ps)
        if h > -0.1 and g > -0.1 and (best is None or d < best["dent_mm"]):
            best = {"dent_mm": d, "limits_margin_mm": h, "gap_between_motors_mm": g if len(ps) > 1 else None, "dent_per_motor_mm": ds, "motors": [{"unit": u, "centre": c.tolist(), "axis": w.tolist()} for u, (c, w) in zip(units, ps)]}
        missed.append((round(d, 1), round(h, 2), round(g, 2)))
    if best is None:
        print("no start met every limit; (dent, limits margin, gap):", sorted(missed, key=lambda m: -min(m[1:]))[:3])
    return best


def dent_litres(room, T, motors, ride):
    """Litres of today's inside-the-ribs room the local dent takes: every lattice point inside the wall that a swept part (with mounts, 2 mm gap) reaches."""
    s, G = room.s, room.G
    near = np.where((room.wall0 < 0).ravel() & (np.linalg.norm(G.P - s.sjc, axis=1) < 230))[0]
    X = G.P[near]
    hit_b, hit_m = np.zeros(len(X), bool), np.zeros(len(X), bool)
    for R, t in room.moves(T):
        Y = (X - t) @ R                                                   # the lattice seen from the moved block
        hit_b |= np.linalg.norm(Y - s.sjc, axis=1) < s.R_B + s.rib_gap
        for m in motors if ride else []:
            od, L = SIZES[m["unit"]]
            hit_m |= lay.cyl_sd(Y, np.array(m["centre"]), np.array(m["axis"]), od / 2 + 3, L + 6) < s.rib_gap
    for m in [] if ride else motors:
        od, L = SIZES[m["unit"]]
        hit_m |= lay.cyl_sd(X, np.array(m["centre"]), np.array(m["axis"]), od / 2 + 3, L + 6) < s.rib_gap
    v = G.H ** 3 / 1e6
    return {"ball_alone_l": float(hit_b.sum() * v), "with_motors_l": float((hit_b | hit_m).sum() * v)}


def main(cases):
    t0 = time.time()
    room = Room()
    s, G = room.s, room.G
    (HERE / "data/places").mkdir(parents=True, exist_ok=True)
    for case in cases:
        mode, key, T, *seed = case.split("-")                             # an optional fourth field is the random seed
        T = float(T)
        wall = room.swept(room.wall0, T) if mode == "ride" else room.wall0
        hard = room.hard0
        if mode == "ride":
            hard = np.minimum(hard, room.swept(room.F.spine.astype(np.float32), T))
        else:
            ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, MEMBER_R, ROT, T)
            hard = np.minimum(hard, ko.sdf(G.P).reshape(G.shape).astype(np.float32))
        ball = s.sjc + sc.ball_points(s.R_B)
        ball_dent = max(0.0, -min(float(G.sample(room.wall0, ball @ R.T + t).min()) for R, t in room.moves(T)))
        best = solve(room, hard, wall, SETS[key], int(seed[0]) if seed else 0)
        row = {"case": case, "mode": mode, "set": key, "travel_mm": T, "ball_alone_dent_mm": ball_dent, "best": best, "seconds": round(time.time() - t0)}
        if best:
            row["litres"] = dent_litres(room, T, best["motors"], mode == "ride")
            for m in best["motors"]:
                c = np.array(m["centre"])
                m["from_joint_mm"] = float(np.linalg.norm(c - s.sjc))
                m["angle_to_pitch_axis_deg"] = float(np.degrees(np.arccos(min(1, abs(np.array(m["axis"]) @ s.u1)))))
        (HERE / f"data/places/{case}.json").write_text(json.dumps(row, indent=1) + "\n")
        print(case, "ball %.1f" % ball_dent, None if not best else (round(best["dent_mm"], 1), [round(x, 1) for x in best["dent_per_motor_mm"]], round(best["limits_margin_mm"], 2), {k: round(v, 3) for k, v in row["litres"].items()},
              [(m["unit"], [round(x) for x in m["centre"]], round(m["from_joint_mm"]), round(m["angle_to_pitch_axis_deg"])) for m in best["motors"]]), row["seconds"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
