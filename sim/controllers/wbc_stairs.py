"""
wbc_stairs: up and down a flight of stairs, one foot per step, no hand rail (memo 129v). A part of the whole-body controller (wbc.py).

She is told the stairs once, in obs["stairs"]: {"edge_x_m": the first edge, "riser_m": the steps' height, negative going down,
"tread_m": their depth, "steps": how many}. She stands in front of them, square to them. course() then plans the whole way at once and act()
follows it; at the end she stands as before, on the other floor, and the standing law takes over. Stairs she cannot plan she refuses.

The plan.
  1. Footholds: going up the toes stay toe_room_m off the next edge, going down the heel stays heel_room_m off the riser behind it.
  2. Where the floor's force acts, inside what her feet can give at each moment (limits): a rolled foot carries only at its ball, and
     its toes' spring presses on the floor whatever she does.
  3. Her weight follows from that force, a pendulum with the height of the plan (a linear equation over the whole way), with the legs'
     own motion in it (body): a swinging leg shifts the force she needs by 6 to 16 cm, and without it she fell on the way down.
  4. Her hips go as high as both legs reach and, going down, no lower than the ankle she stands on can bend: her heel rises for the rest.
  5. Each foot's course in the air clears every step (swing), with the least acceleration.
Steps 3 to 5 depend on each other and are repeated.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import sparse
from scipy.interpolate import CubicSpline
from scipy.optimize import linprog
from scipy.sparse.linalg import spsolve

SIDES = ("right", "left")
DT = 0.01
HIP_BEHIND_M = 0.04          # where the plan first takes her hips, behind her weight; body() then gives the true place


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x ** 3 * (10.0 - 15.0 * x + 6.0 * x * x)


class Shape:
    """The sizes of her legs and feet, from the robot's model."""

    def __init__(self, r, qpos):
        r.update(qpos, np.zeros(r.nv))
        hip, knee, ankle = (np.mean([r.body_pos(r.body[f"{b}_{s}"]) for s in SIDES], axis=0) for b in ("thigh", "shank", "foot"))
        self.thigh, self.shank = float(np.linalg.norm(hip - knee)), float(np.linalg.norm(knee - ankle))
        c = np.mean([r.sole_frame(s)[0] for s in SIDES], axis=0)
        hx = float(r.sole_half("left")[0])
        self.ankle = float(ankle[2] - c[2])                                       # over the sole
        self.heel, self.ball = float(c[0] - ankle[0] - hx), float(c[0] - ankle[0] + hx)       # ahead of the ankle
        tc = np.mean([r.toe_frame(s)[0] for s in SIDES], axis=0)
        self.tip = float(tc[0] - ankle[0] + r.toe_half("left")[0])
        self.com_over_hip = float(r.com()[2] - hip[2])
        # each part's mass (share of hers) and where it is: thigh and shank along their length, the foot from the ankle, the rest from the hips
        part = lambda name: (float(r.m.body_mass[r.body[name]]), r.d.xipos[r.body[name]].copy())  # noqa: E731
        M, C = 0.0, 0.0
        self.parts = {}
        for b, a0, a1 in (("thigh", hip, knee), ("shank", knee, ankle), ("foot", None, None)):
            two = [part(f"{b}_{s}") for s in SIDES] + ([part(f"toe_{s}") for s in SIDES] if b == "foot" else [])
            m = sum(q[0] for q in two)
            x = sum(q[0] * q[1] for q in two) / m
            M, C = M + m, C + m * x
            along = float((x - a0) @ (a1 - a0) / ((a1 - a0) @ (a1 - a0))) if a0 is not None else (float(x[0] - ankle[0]), float(x[2] - ankle[2]))
            self.parts[b] = 0.5 * m / r.mass, along
        rest = (r.mass * r.com() - C) / (r.mass - M) - hip
        self.rest = 1.0 - M / r.mass, float(rest[0]), float(rest[2])
        self.toe_k = float(r.m.jnt_stiffness[r.m.body_jntadr[r.toe["left"]]]) / (r.mass * r.g)      # of the toe's spring, per N of her weight

        self.most = {j: float(r.act_range[r.actuated.index(f"{j}_left"), 1]) for j in ("knee", "hip_fe")}      # how far they bend

    def bends(self, hip, h, ankles) -> tuple:
        """How far one leg bends with the hips at (hip, h) and its ankle at ankles (N, 2): (knee, thigh's angle ahead of straight down)."""
        dx, dz = hip - ankles[:, 0], h - ankles[:, 1]
        d = np.hypot(dx, dz)
        knee = np.arccos(np.clip((d * d - self.thigh ** 2 - self.shank ** 2) / (2 * self.thigh * self.shank), -1.0, 1.0))
        return knee, np.arctan2(self.shank * np.sin(knee), self.thigh + self.shank * np.cos(knee)) - np.arctan2(dx, dz)

    def ankle_at(self, x, z, pitch):
        """The ankle of a foot that stands at ankle x on a step of height z and has rolled about its ball by pitch (heel up)."""
        c, s = np.cos(pitch), np.sin(pitch)
        return x + self.ball - self.ball * c + self.ankle * s, z + self.ball * s + self.ankle * c


def body(shape, com, h, ankles, pitch, lean) -> tuple:
    """The parts of her body along the course: com (N,) her weight's x, h (N,) the hips' height, ankles (N, 2, 2), pitch (N, 2).
    -> (the hips' x, her weight's height, the rate of her angular momentum about it per kg: m2/s2), sagittal, the parts as points."""
    share, tx, tz = shape.rest
    tx, tz = tx * math.cos(lean) + tz * math.sin(lean), tz * math.cos(lean) - tx * math.sin(lean)
    hip = com - 0.03
    for _ in range(12):
        pts = [(share, hip + tx, h + tz)]
        for a in (0, 1):
            dx, dz = hip - ankles[:, a, 0], h - ankles[:, a, 1]
            d = np.hypot(dx, dz)
            d = np.clip(d, 0.2, (shape.thigh + shape.shank) * 0.9999)
            at_ankle = np.arccos(np.clip((d * d + shape.shank ** 2 - shape.thigh ** 2) / (2 * d * shape.shank), -1.0, 1.0))
            tilt = np.arctan2(dx, dz) + at_ankle
            kx, kz = ankles[:, a, 0] + shape.shank * np.sin(tilt), ankles[:, a, 1] + shape.shank * np.cos(tilt)
            (m1, f1), (m2, f2), (m3, (fx, fz)) = shape.parts["thigh"], shape.parts["shank"], shape.parts["foot"]
            c, sn = np.cos(pitch[:, a]), np.sin(pitch[:, a])
            pts += [(m1, hip + f1 * (kx - hip), h + f1 * (kz - h)), (m2, kx + f2 * (ankles[:, a, 0] - kx), kz + f2 * (ankles[:, a, 1] - kz)),
                    (m3, ankles[:, a, 0] + fx * c + fz * sn, ankles[:, a, 1] + fz * c - fx * sn)]
        off = com - sum(m * x for m, x, _ in pts)
        hip = hip + off
        if np.abs(off).max() < 1e-5:
            break
    zc = sum(m * z for m, _, z in pts)
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    dd = lambda q: np.convolve(np.pad(np.gradient(np.gradient(q, DT), DT), 6, mode="edge"), k / k.sum(), mode="valid")  # noqa: E731
    turn = sum(m * ((z - zc) * dd(x) - (x - com) * dd(z)) for m, x, z in pts)
    return hip, zc, turn


def limits(shape, foot, load, share, lift, p) -> tuple:
    """How far back and ahead the floor's force can act at each moment (lo, hi: N): a flat foot anywhere on its sole; one that has rolled
    only at its ball, but for what its toes' spring presses. In double support each foot's part of her weight is limited as in act.
    lift: (g + the hips' acceleration) / g."""
    edge = 0.008
    lo, hi, least = np.zeros((len(foot), 2)), np.zeros((len(foot), 2)), np.zeros((len(foot), 2))
    for a in (0, 1):
        x, up = foot[:, a, 0], np.maximum(foot[:, a, 2], 0.0)
        flat, toes = up < 0.02, shape.toe_k * up / lift                # toes: the lever of the spring's torque, m
        lo[:, a] = np.where(flat, x + shape.heel + edge, x + shape.ball + toes + 0.001)
        hi[:, a] = np.where(flat, x + shape.ball - edge, x + shape.ball + toes + 0.005)
        least[:, a] = np.where(flat, 0.0, toes / (shape.tip - shape.ball))
    both = load.all(axis=1)
    most = np.clip(float(p["load_room"]) * share + 0.02, np.minimum(least, 1.0), 1.0)
    part = np.stack([np.maximum(least[:, 0], 1.0 - most[:, 1]), np.minimum(most[:, 0], 1.0 - np.minimum(least[:, 1], 1.0))], axis=1)     # the right foot's
    ends = [part[:, k] * b[:, 0] + (1.0 - part[:, k]) * b[:, 1] for k in (0, 1) for b in (lo, hi)]
    one = np.where(load[:, 0], 0, 1)
    row = np.arange(len(foot))
    return np.where(both, np.min(ends, axis=0), lo[row, one]), np.where(both, np.max(ends, axis=0), hi[row, one])


def course(shape, st, p, g=9.81) -> dict:
    """The whole way in steps of DT. st: {"x": her ankles now, "y": {side: y}, "rest": how far ahead of them her weight is while she stands,
    "edge": the first edge's x, "riser" (negative going down), "tread", "steps"}. In the frame that starts at the floor she stands on, x
    the way she goes. ValueError when there is no way over these stairs."""
    r, t, n = float(st["riser"]), float(st["tread"]), int(st["steps"])
    up = r > 0
    Tds, Tss = float(p["double_s"]), float(p["single_s"])
    phi, psi = math.radians(float(p["heel_up_deg"])), math.radians(float(p["toe_down_deg"]))

    def on(k):
        """The ankle's x of a foot on step k; at the top the whole sole is on the floor, to stand there."""
        x0 = float(st["edge"]) + (k - 1) * t
        if not up:
            return x0 - shape.heel + float(p["heel_room_m"])
        x = x0 + t - shape.tip - float(p["toe_room_m"])
        return x if k < n else max(x, x0 - shape.heel + float(p["heel_room_m"]))

    spot = {s: (float(st["x"]), 0.0) for s in SIDES}
    phases, tt, side = [], float(p["first_s"]), 0
    for k in range(1, n + 2):
        s, o, lv = SIDES[side], SIDES[1 - side], min(k, n)
        phases.append({"ds": tt, "ss": tt + Tds, "end": tt + Tds + Tss, "swing": side, "from": spot[s], "to": (on(lv), lv * r), "stance": spot[o]})
        spot[s] = phases[-1]["to"]
        tt, side = tt + Tds + Tss, 1 - side
    N = int(round((tt + Tds + float(p["last_s"])) / DT)) + 1
    ts = np.arange(N) * DT
    foot, load = np.zeros((N, 2, 3)), np.ones((N, 2), bool)           # x, z of the flat foot's ankle spot, pitch
    foot[:, :, 0] = float(st["x"])
    y = [float(st["y"][s]) for s in SIDES]
    share = np.full((N, 2), 0.5)
    c0, c1 = float(p["cop_first_m"]), float(p["cop_last_m"])
    cop, last = np.zeros((N, 2)), np.array([float(st["x"]) + float(st["rest"]), np.mean(y)])
    cop[:] = last
    for i, f in enumerate(phases):
        a, b = f["swing"], 1 - f["swing"]
        ahead = c1 if up else shape.ball + 0.013 if i < len(phases) - 1 else float(st["rest"])      # at the bottom she stands: no weight on the ball for a step that does not come
        for t0, T, to in ((f["ds"], Tds, f["stance"][0] + c0), (f["ss"], Tss if up else Tss * float(p["roll_from"]), f["stance"][0] + ahead)):
            goal, m = np.array([to, y[b] * float(p["cop_side_share"])]), ts >= t0
            cop[m] = last + (goal - last) * ease((ts[m] - t0) / T)[:, None]
            last = goal
        m = ts >= f["ds"]
        now = share[max(0, int(round(f["ds"] / DT)) - 1)].copy()
        e = ease((ts[m] - f["ds"]) / Tds)[:, None]
        goal = np.zeros(2)
        goal[b] = 1.0
        share[m] = now + (goal - now) * e
        load[(ts >= f["ss"] - 1e-9) & (ts < f["end"] - 1e-9), a] = False
        m = ts >= f["end"] - 1e-9
        foot[m, a, 0], foot[m, a, 1] = f["to"]
        if i > 0:                                                    # the foot about to leave rolls about its ball
            m = (ts >= f["ds"]) & (ts < f["ss"] - 1e-9)
            if up:
                foot[m, a, 2] = phi * ease((ts[m] - f["ds"]) / Tds)
        if psi and i <= n:                                           # it lands on its ball and comes down flat
            m = (ts >= f["end"] - 1e-9) & (ts < f["end"] + Tds)
            foot[m, a, 2] = psi * (1.0 - ease((ts[m] - f["end"]) / (Tds * float(p["flat_by"]))))
    f = phases[-1]
    goal, m = np.array([0.5 * (f["to"][0] + f["stance"][0]) + float(st["rest"]), np.mean(y)]), ts >= f["end"]
    cop[m] = last + (goal - last) * ease((ts[m] - f["end"]) / Tds)[:, None]
    now = share[int(round(f["end"] / DT)) - 1].copy()
    share[m] = now + (0.5 - now) * ease((ts[m] - f["end"]) / Tds)[:, None]
    # going down, the heel of the foot she stands on lifts as soon as the ankle would bend further than ankle_most_deg, until it leaves
    rolls = [] if up else [(f["swing"], int(round((phases[i - 1]["ss"]) / DT)), int(round(f["ss"] / DT))) for i, f in enumerate(phases) if i > 0]
    ankles = lambda: np.stack([np.stack(shape.ankle_at(foot[:, a, 0], foot[:, a, 1], foot[:, a, 2]), axis=1) for a in (0, 1)], axis=1)       # (N, 2, 2)  # noqa: E731
    A, bend_most = ankles(), math.radians(float(p["ankle_most_deg"]))
    # her weight's course, and the highest hips both legs allow
    legs = lambda bend: math.sqrt(shape.thigh ** 2 + shape.shank ** 2 + 2 * shape.thigh * shape.shank * math.cos(math.radians(bend)))  # noqa: E731
    L, h = legs(float(p["knee_least_deg"])), np.full(N, 0.8)
    zcop = (share * foot[:, :, 1]).sum(axis=1)
    D = sparse.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(N - 2, N)) / DT ** 2
    most = float(p["hip_acc_max_mps2"])
    # a leg must also reach its step a little before it lands there
    reach, Ar = load.copy(), None
    for f in phases:
        reach[int(round(f["end"] / DT)) - int(round(float(p["reach_early_s"]) / DT)):int(round(f["end"] / DT)), f["swing"]] = True
    # and the lowest hips the ankle of the foot she stands on allows: flat until roll_from, then with its heel rising
    free = [(a, i0, i1, math.radians(float(p["heel_most_deg"])) * ease((np.arange(i1 - i0) * DT - Tss * float(p["roll_from"])) / float(p["roll_s"]))) for a, i0, i1 in rolls]
    short = 0.0
    aim, k5 = cop[:, 0].copy(), np.exp(-0.5 * (np.arange(-10, 11) / 4.0) ** 2)
    lo = hi = aim
    turns, X, spin, zc, hip = 7 if up else 12, None, np.zeros(N), None, None

    def feet():
        """The feet's whole course (ankle x, z, pitch), the swings included."""
        X = np.concatenate([A, foot[:, :, 2:]], axis=2)
        for f in phases:
            a, i0, i1 = f["swing"], int(round(f["ss"] / DT)) - 1, int(round(f["end"] / DT))
            X[i0:i1 + 1, a], f["acc"], f["lag"] = swing(shape, X[i0, a].copy(), X[i1, a].copy(), i1 - i0, float(st["edge"]), r, t, n, float(p["swing_clear_m"]), float(p["swing_beside_m"]), math.radians(float(p["swing_hang_deg"])))
        return X

    for turn in range(turns):
        lift = np.maximum(1.0 + np.gradient(np.gradient(h, DT), DT) / g, 0.5)
        lo, hi = limits(shape, foot, load, share, lift, p)
        cop[:, 0] = np.clip(np.convolve(np.pad(np.clip(aim, lo, hi), 10, mode="edge"), k5 / k5.sum(), mode="valid"), lo, hi)
        Ar = A.copy()
        for f in phases:
            i1 = int(round(f["end"] / DT))
            Ar[i1 - int(round(float(p["reach_early_s"]) / DT)):i1, f["swing"]] = A[i1, f["swing"]]
        if turn >= turns - 4:
            X = feet()
        z = h + shape.com_over_hip if zc is None else zc
        w2 = (g + np.gradient(np.gradient(z, DT), DT)) / np.maximum(z - zcop, 0.4)
        M = sparse.diags([np.full(N - 1, DT ** -2), -2.0 * DT ** -2 - w2, np.full(N - 1, DT ** -2)], [-1, 0, 1]).tolil()
        b = -w2[:, None] * cop
        b[:, 0] -= spin / np.maximum(z - zcop, 0.4)
        M[0], M[-1] = 0, 0
        M[0, 0], M[-1, -1] = 1.0, 1.0
        b[0], b[-1] = cop[0], cop[-1]
        com = spsolve(M.tocsr(), b)
        hip = com[:, 0] - HIP_BEHIND_M if hip is None else hip
        B = np.full(N, 9.0)
        for a in (0, 1):
            dx = hip - Ar[:, a, 0]
            if (np.abs(dx[reach[:, a]]) >= L).any():
                raise ValueError("no way over these stairs: a leg does not reach")
            B = np.where(reach[:, a], np.minimum(B, Ar[:, a, 1] + np.sqrt(np.maximum(L * L - dx * dx, 0.0))), B)
        E = sparse.csr_matrix(([1.0, -1.0, 1.0, -1.0], ([0, 0, 1, 1], [1, 0, N - 1, N - 2])), shape=(2, N))
        low = np.full(N, -9.0)
        for a, i0, i1, heel in free:
            ax, az = shape.ankle_at(foot[i0:i1, a, 0], foot[i0:i1, a, 1], heel)
            kx, kz = ax + shape.shank * np.sin(bend_most + heel), az + shape.shank * np.cos(bend_most + heel)
            low[i0:i1] = np.maximum(low[i0:i1], kz + np.sqrt(np.maximum(shape.thigh ** 2 - (hip[i0:i1] - kx) ** 2, 0.0)))
        one = sparse.csr_matrix(-np.ones((N, 1)))
        got = linprog(np.r_[-np.ones(N) / N, 100.0], A_ub=sparse.vstack([sparse.hstack([D, sparse.csr_matrix((N - 2, 1))]), sparse.hstack([-D, sparse.csr_matrix((N - 2, 1))]), sparse.hstack([-sparse.identity(N), one])]),
                      b_ub=np.r_[np.full(2 * (N - 2), most), -low], bounds=[(None, v) for v in B] + [(0.0, None)], A_eq=sparse.hstack([E, sparse.csr_matrix((2, 1))]), b_eq=[0.0, 0.0])
        if got.status:
            raise ValueError("no way over these stairs: no course for the hips")
        h, short = got.x[:-1], float(got.x[-1])
        if X is not None:
            hip, zc, spin = body(shape, com[:, 0], h, X[:, :, :2], X[:, :, 2], math.radians(float(p["lean_deg"])))
        if not up and turn < turns - 1:
            for a, i0, i1 in rolls:
                dx, dz = hip[i0:i1] - A[i0:i1, a, 0], h[i0:i1] - A[i0:i1, a, 1]
                d2 = dx * dx + dz * dz
                knee = np.arccos(np.clip((d2 - shape.thigh ** 2 - shape.shank ** 2) / (2 * shape.thigh * shape.shank), -1.0, 1.0))
                shank = np.arctan2(dx, dz) + np.arctan2(shape.thigh * np.sin(knee), shape.shank + shape.thigh * np.cos(knee))
                need = np.maximum.accumulate(np.clip(shank - bend_most, 0.0, math.radians(60.0)))
                w = np.exp(-0.5 * (np.arange(-10, 11) / 4.0) ** 2)
                need = np.convolve(np.pad(need, 10, mode="edge"), w / w.sum(), mode="valid")
                foot[i0:i1, a, 2] += 0.6 * (need - foot[i0:i1, a, 2])
            A = ankles()
    k = np.exp(-0.5 * (np.arange(-12, 13) / 4.0) ** 2)                  # the straight pieces of the course joined smoothly
    h = np.convolve(np.pad(h, 12, mode="edge"), k / k.sum(), mode="valid")
    X = feet()
    for a in (0, 1):                                                 # nothing is asked of a knee or hip that does not bend that far
        knee, thigh = shape.bends(hip, h, X[:, a, :2])
        if knee.max() > shape.most["knee"] or thigh.max() + math.radians(float(p["lean_deg"])) > shape.most["hip_fe"]:
            raise ValueError("no way over these stairs: a knee or hip does not bend that far")
    return {"t": ts, "com": com, "hip": h, "foot": X, "load": load, "share": share, "cop": cop, "y": y, "phases": phases, "short_m": short, "lo": lo, "hi": hi,
            "hip_x": hip, "end": phases[-1]["end"] + Tds}


def swing(shape, P0, P1, m, edge, riser, tread, steps, clear, beside, hang=0.0) -> tuple:
    """The course (m + 1, 3) of a foot's ankle (x, z, pitch) from P0 to P1 in m steps of DT. At each moment the steps set the lowest
    height that keeps heel, ball and toes `clear` over them, `beside` before and behind each edge (less near both ends, where the foot stands); of all courses above that the
    one with the least vertical acceleration. x starts or ends late by a share chosen for the least acceleration of both.
    -> (course, that acceleration, the share)."""
    s = np.arange(m + 1) / m
    room = clear * np.clip(np.minimum(s, 1.0 - s) / 0.2, 0.0, 1.0) - 0.004
    pitch = P0[2] + (P1[2] - P0[2]) * ease(s) + hang * 64 * (s * (1 - s)) ** 3      # hang: the toes hang down on the way
    toe = pitch * ease((np.minimum(s, 1.0 - s) - 0.03) / 0.27)      # the toes lie flat while the ball stands on the floor
    c, sn = np.cos(pitch), np.sin(pitch)
    points = [(u * c - shape.ankle * sn, -u * sn - shape.ankle * c) for u in np.linspace(shape.heel, shape.ball, 5)]
    points += [(points[-1][0] + w * np.cos(toe), points[-1][1] - w * np.sin(toe)) for w in (0.5 * (shape.tip - shape.ball), shape.tip - shape.ball)]
    level = lambda x: riser * np.clip(np.floor((x - edge) / tread) + 1, 0, steps)  # noqa: E731
    D = sparse.diags([1.0, -2.0, 1.0], [0, 1, 2], shape=(m - 1, m + 1)) / DT ** 2
    best = None
    for lag in np.arange(0.0, 0.56, 0.05):
        for back in (0.0, 0.02, 0.04):                                # drawn back a little while it rises
            e = ease((s - lag) / (0.95 - lag)) if riser > 0 else ease(s / (0.95 - lag))      # over its spot a little before it lands
            x = P0[0] + (P1[0] - P0[0]) * e - back * 64 * (np.clip(s / 0.5, 0, 1) * (1 - np.clip(s / 0.5, 0, 1))) ** 3 * (1 if riser > 0 else 0)
            least = np.full(m + 1, -9.0)
            for px, pz in points:
                edge_room = beside * np.clip(np.minimum(s, 1.0 - s) / 0.1, 0.0, 1.0)
                floor = np.maximum(level(x + px - edge_room), level(x + px + edge_room))
                least = np.maximum(least, floor + room - pz)
            least[[0, -1]] = -9.0
            ax = float(np.abs(np.diff(x, 2)).max() / DT ** 2)
            if best is not None and ax >= best[0]:
                continue
            bounds = [(P0[1], P0[1])] + [(v, None) for v in least[1:-1]] + [(P1[1], P1[1]), (0.0, None)]
            one = np.full((m - 1, 1), -1.0)
            E = np.zeros((2, m + 2))
            E[0, [0, 1]], E[1, [m - 1, m]] = (-1.0, 1.0), (-1.0, 1.0)
            cost = np.zeros(m + 2)
            cost[-1] = 1.0
            got = linprog(cost, A_ub=sparse.bmat([[D, one], [-D, one]]), b_ub=np.zeros(2 * (m - 1)), A_eq=E, b_eq=np.zeros(2), bounds=bounds)
            if got.status == 0 and (best is None or math.hypot(ax, got.x[-1]) < best[0]):
                best = math.hypot(ax, got.x[-1]), np.stack([x, got.x[:-1], pitch], axis=1), float(lag)
    if best is None:
        raise ValueError("no way over these stairs: a foot does not clear them")
    q = best[1]
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.0) ** 2)
    z = np.convolve(np.pad(q[:, 1], 6, mode="edge"), k / k.sum(), mode="valid")
    w = ease(np.minimum(s, 1.0 - s) / 0.1)
    q[:, 1] = w * z + (1 - w) * q[:, 1]
    return q, best[0], best[2]


class Stairs:
    """Going up or down the stairs she is told of; turn() gives None while she does not."""

    def __init__(self, ctrl, qp_class, rotvec):
        self.c, self.rotvec = ctrl, rotvec
        r, p = ctrl.robot, ctrl.p
        block = dict(p["stairs"])
        self.ways = {w: {**{k: v for k, v in block.items() if k not in ("up", "down")}, **block[w]} for w in ("up", "down")}
        self.qp = qp_class(r.nv, 8, 2, r.act_dofs, ctrl.tau_max, mu=p["friction_mu"], fz_min=p["fz_min_n"], fz_max=p["fz_max_n"],
                           force_scale=r.mass * r.g / 8, reg_qdd=p["reg_qdd"], reg_f=p["reg_force"], osqp_settings=dict(p.get("osqp", {})),
                           passive_dofs=r.passive_dofs, n_extra=ctrl.arm_limits.n_rows if ctrl.arm_limits is not None else 0, dual=ctrl.qp.dual)
        # the legs give no more than in the fast walk
        most = p.get("walk_torque_max_fast_nm") or {}
        self.tau_max = self.qp.tau_max = np.array([min(full, float(most.get(n.rsplit("_", 1)[0], full))) for n, full in zip(r.actuated, ctrl.tau_max)])
        self.trunk = np.array([not n.startswith(("hip_", "knee_", "ankle_", "toe_")) for n in r.hinge_names]) & ~np.isin(r.hinge_dofs, r.passive_dofs)
        self.t0, self.path, self.refused, self.told, self.last = None, None, None, None, {}
        self.failures, self.gave = 0, {}                                # steps without an answer; what gave way, how often

    def plan(self, qpos, told):
        c, r = self.c, self.c.robot
        p = self.p = self.ways["up" if float(told["riser_m"]) > 0 else "down"]
        shape = Shape(r, qpos)
        feet, com = {s: r.body_pos(r.foot[s]) for s in SIDES}, r.com()
        self.floor = float(np.mean([r.sole_frame(s)[0][2] for s in SIDES]))
        self.hip0 = float(np.mean([r.body_pos(r.body[f"thigh_{s}"])[2] for s in SIDES])) - self.floor
        x = float(np.mean([feet[s][0] for s in SIDES]))
        T = course(shape, {"x": x, "y": {s: float(feet[s][1]) for s in SIDES}, "rest": float(com[0]) - x, "edge": float(told["edge_x_m"]),
                           "riser": float(told["riser_m"]), "tread": float(told["tread_m"]), "steps": int(told["steps"])}, p, r.g)
        self.rise = float(told["riser_m"]) * int(told["steps"])
        self.lean = math.radians(float(p["lean_deg"]))
        fine = np.arange(int(round(T["t"][-1] * c.rate_hz)) + 1) / c.rate_hz
        P = self.path = {**T, "t": fine}
        for k in ("com", "hip", "foot"):
            f = CubicSpline(T["t"], T[k], axis=0)
            P[k], P["v_" + k], P["a_" + k] = f(fine), f(fine, 1), f(fine, 2)
        at = np.minimum(np.floor(fine / DT + 1e-6).astype(int), len(T["t"]) - 1)
        P["load"], P["share"] = T["load"][at], np.stack([np.interp(fine, T["t"], T["share"][:, a]) for a in (0, 1)], axis=1)
        self.q_ref = c.ref["q"] + c.ref["stance"]["dq"]
        self.down, self.late, self.heel = [True, True], [0, 0], [True, True]
        self.off, self.off_step, self.soon = np.zeros(2), 0.0, [False, False]      # off: how much higher each foot's step is than she was told; off_step: per step

    def turn(self, obs):
        """This control step's torques while she is on the stairs; None while she is not: the standing law's turn."""
        c, t, told = self.c, float(obs["t"]), obs.get("stairs")
        if self.t0 is None and told and told != self.told and c.ref is not None and c.stepper.state == "stand" and not c.stepper.walking():
            self.told = dict(told)
            try:
                self.plan(obs["qpos"], told)
                self.t0, self.refused = t, None
            except ValueError as e:
                self.refused = str(e)
        if self.t0 is not None and t - self.t0 > self.path["t"][-1]:
            self.stand(t, obs)
        if not told and self.t0 is None:
            self.told = None
        return self.act(t, obs) if self.t0 is not None else None

    def stand(self, t, obs):
        """At the end: the standing law's references, moved to where her feet are now."""
        c, old = self.c, self.c.ref
        c.robot.update(obs["qpos"], np.zeros(c.robot.nv))
        c._references()
        c.ref.update({k: old[k] for k in ("q", "R", "stance", "legs")})
        lift = c.ref["floor_z"] - old["floor_z"]
        c.ref["com"][2], c.ref["hip_z"] = old["com"][2] + lift, old["hip_z"] + lift
        c.t0, self.t0 = t - 1e3, None

    def pace(self, i, com, v) -> float:
        """How fast the course goes on. On the ball of one foot she cannot steer for half a second, and an error of a few mm grows to 15 to
        25 mm. With both feet down she can: there the course waits for a weight that lags behind and hurries after one that is ahead."""
        T, me, u = self.path, self.p, i / self.c.rate_hz
        if not float(me["pace_s"]) or not any(f["ds"] <= u < f["ss"] for f in T["phases"][1:]):
            return 1.0
        lag = float(T["com"][i, 0] - com[0] + (T["v_com"][i, 0] - v[0]) / math.sqrt(self.c.robot.g / 0.8))
        return float(np.clip(1.0 - lag / (max(float(T["v_com"][i, 0]), 0.1) * float(me["pace_s"])), float(me["pace_least"]), float(me["pace_most"])))

    def feel(self, u, a, load_n, sole_z):
        """A sole that lies flat on its step and carries her weight tells how high the step really is; the steps still to come are taken to
        be off by as much more each."""
        T, me = self.path, self.p
        k = [n for n, f in enumerate(T["phases"], 1) if f["swing"] == a and f["end"] <= u + 0.02]
        if not k or not float(me["feel_s"]):
            return
        f, level = T["phases"][k[-1] - 1], min(k[-1], len(T["phases"]) - 1)
        w = min(max(load_n / (0.3 * self.c.robot.mass * self.c.robot.g), 0.0), 1.0) / (self.c.rate_hz * float(me["feel_s"]))
        self.off[a] += min(w, 1.0) * (sole_z - self.floor - f["to"][1] - self.off[a])
        if k[-1] == max(n for n, q in enumerate(T["phases"], 1) if q["end"] <= u + 0.02):
            self.off_step = self.off[a] / level

    def off_next(self, u, a) -> tuple:
        """A foot in the air: (how much higher than told its reference is now, and the step it goes to)."""
        T = self.path
        n, f = next(((n, f) for n, f in enumerate(T["phases"], 1) if f["swing"] == a and f["ss"] - 0.02 <= u < f["end"]), (0, None))
        if f is None:                                                 # it is due and has not touched
            n = max([n for n, q in enumerate(T["phases"], 1) if q["swing"] == a and q["end"] <= u + 0.02], default=0)
            e = 1.0
        else:
            e = float(ease((u - f["ss"]) / (f["end"] - f["ss"])))
        last = len(T["phases"]) - 1
        to = self.off[1 - a] + self.off_step * (min(n, last) - min(n - 1, last)) if n else 0.0
        return (1.0 - e) * self.off[a] + e * to, to

    def lands(self, i, a) -> bool:
        """Whether foot a is the one that takes over her weight at row i of the course. It lands on its ball, and until its heel is down it
        takes only heel_first_share of her weight. With the weight on the ball first, the ball sank in, the heel stayed 1 to 4 mm up for the
        whole step, the floor pushed her back at the ball with 150 N, and she tipped over backwards: 6 of 24 imperfect bodies."""
        share = self.path["share"]
        return bool(share[min(i + 5, len(share) - 1), a] > share[i, a])

    def act(self, t, obs):
        c, r, p, me, T = self.c, self.c.robot, self.c.p, self.p, self.path
        r.update(*c._state_ahead(obs["qpos"], obs["qvel"]))
        qd = r.qvel
        com, Jcom = r.com(), r.jac_com()
        u, last = t - self.t0, len(T["t"]) - 1
        i = min(int(round(u * c.rate_hz)), last)
        moving = 1.0 if i < last else 0.0
        rate = self.pace(i, com, Jcom[:2] @ qd)                         # how fast the course goes on; her weight's own speed stays as planned
        self.t0 += (1.0 - rate) / c.rate_hz
        run = moving * rate
        blend = float(ease(u / float(me["first_s"])) * (1.0 - ease((u - T["end"]) / (float(me["last_s"]) - 0.2))))      # from standing and back to it
        stand = self.hip0 + (self.rise if u > T["phases"][-1]["ss"] else 0.0)
        load, fz = T["load"][i].copy(), [float(np.asarray(obs["foot_force"][s])[2]) for s in SIDES]
        aim, early = [self.off_next(u, a_) for a_ in (0, 1)], float(me["early_s"])
        for a_ in (0, 1):                                            # a foot that touches its step a little before it is due carries from then on
            if early and not load[a_] and T["load"][min(i + int(early * c.rate_hz), last)][a_] and (self.soon[a_] or fz[a_] > float(me["touch_n"])):
                self.soon[a_] = load[a_] = self.down[a_] = True
            elif T["load"][i][a_] or not T["load"][min(i + int(early * c.rate_hz), last)][a_]:
                self.soon[a_] = False
        for a_ in (0, 1):                                            # a foot that is due carries only once it has touched its step
            if not load[a_]:
                self.down[a_], self.late[a_] = False, 0
            elif not self.down[a_]:
                f_ = [q for q in T["phases"] if q["swing"] == a_ and q["end"] <= u + 0.02]
                c_, R_ = r.sole_frame(SIDES[a_])
                over = float((c_ + R_[:, 0] * r.sole_half(SIDES[a_])[0])[2]) - self.floor - (f_[-1]["to"][1] if f_ else 0.0) - aim[a_][1]
                self.down[a_] = i == 0 or (fz[a_] > float(me["touch_n"]) and over < float(me["touch_over_m"])) or fz[a_] > 0.3 * r.mass * r.g
                self.late[a_] += 1
                load[a_] = self.down[a_]
        tasks, hold = [], np.zeros(r.nv)
        # trunk and arms
        own = self.trunk
        S = np.zeros((int(own.sum()), r.nv))
        S[np.arange(len(S)), r.hinge_dofs[own]] = 1.0
        a = float(me["joint_kp"]) * (self.q_ref - r.qpos[r.hinge_qadr]) - float(me["joint_kd"]) * qd[r.hinge_dofs]
        tasks.append((S, a[own], float(me["w_joints"])))
        # the pelvis: upright but for the lean
        _, jr = r.jac_point(r.root, r.body_pos(r.root))
        l = blend * self.lean
        Rp = np.array([[math.cos(l), 0, math.sin(l)], [0, 1, 0], [-math.sin(l), 0, math.cos(l)]])
        tasks.append((jr, float(p["pelvis_kp"]) * self.rotvec(Rp @ r.body_rot(r.root).T) - float(p["pelvis_kd"]) * (jr @ qd), float(me["w_pelvis"])))
        # the hips' height
        mid = np.mean([r.body_pos(r.body[f"thigh_{s}"]) for s in SIDES], axis=0)
        Jh, _ = r.jac_point(r.root, mid)
        jd, _ = r.jacdot_point(r.root, mid)
        k = float(me["hip_omega_per_s"])
        off = float(np.sum(T["share"][i] * self.off))                # her hips follow the step her weight is on
        z = stand + blend * (T["hip"][i] - stand) + off
        tasks.append((Jh[2:], np.array([run * run * blend * T["a_hip"][i] + k * k * (self.floor + z - mid[2]) + 2 * k * (run * blend * T["v_hip"][i] - Jh[2] @ qd) - (jd @ qd)[2]]), float(me["w_hip"])))
        # her weight
        k = float(me["com_omega_per_s"])
        a = moving * T["a_com"][i] + k * k * (T["com"][i] - com[:2]) + 2 * k * (moving * T["v_com"][i] - Jcom[:2] @ qd)
        tasks.append((Jcom[:2], a, float(me["w_com"])))
        # the feet: x, z, pitch of each along its course, the rest held
        Jc, sup, foot_eq, most = np.zeros((24, r.nv)), np.zeros(8, bool), [], np.full(2, np.inf)
        W = r.mass * r.g
        toes = np.zeros(len(r.passive_dofs))                           # held straight, but for those of a foot that rolls over them
        for a_, s in enumerate(SIDES):
            x, zf, ph = T["foot"][i, a_]
            centre, R = r.sole_frame(s)
            hx, hy = r.sole_half(s)[:2]
            Rd = np.array([[math.cos(ph), 0, math.sin(ph)], [0, 1, 0], [-math.sin(ph), 0, math.cos(ph)]])
            ankle = r.body_pos(r.foot[s])
            # flat only once the heel is really down: a push planned for a heel still 4 mm up threw the foot about
            up_heel = 2 * hx * float(-R[2, 0]) if load[a_] else 0.0
            self.heel[a_] = abs(ph) < 0.02 and (self.heel[a_] or up_heel < float(me["heel_down_m"]))
            flat, inset = self.heel[a_], 0.004
            if load[a_] and flat:
                self.feel(u, a_, fz[a_], float(centre[2]))
            corner = lambda sx, sy, d: centre + R[:, 0] * sx * (hx - d) + R[:, 1] * sy * (hy - inset)  # noqa: E731
            if flat:
                pts = [(r.foot[s], corner(sx, sy, inset)) for sx in (1, -1) for sy in (-1, 1)]
            else:                                                     # rolled: the front edge, and the toes with what their spring presses
                tc, TR = r.toe_frame(s)
                tl = r.toe_half(s)[0] - inset
                pts = [(r.foot[s], corner(1, sy, 0.0)) for sy in (-1, 1)] + [(r.toe[s], tc + TR[:, 0] * tl + TR[:, 1] * sy * (hy - inset)) for sy in (-1, 1)]
            for q, (body, pt) in enumerate(pts):
                Jc[3 * (4 * a_ + q):3 * (4 * a_ + q) + 3] = r.jac_point(body, pt)[0]
            dof = int(r.hinge_dofs[r.hinge_names.index(f"toe_{s}")])
            n_toe = list(r.passive_dofs).index(dof)
            toes[n_toe] = -float(p["foot_kd_per_s"]) * float(qd[dof])
            if load[a_] and not flat:                                  # their spring presses them on the floor, where they stay flat
                toes[n_toe] = np.nan
                Jt, dt = r.jac_point(r.toe[s], tc)[1][1:2], (r.jacdot_point(r.toe[s], tc)[1] @ qd)[1]
                tilt = math.atan2(-TR[2, 0], TR[2, 2])
                tasks.append((Jt, np.array([-float(me["roll_kp"]) * tilt - float(me["roll_kd"]) * float(Jt[0] @ qd) - dt]), float(me["w_swing"])))
            tip = not load[a_] and not flat and fz[a_] > 3.0 and float(r.qpos[r.hinge_qadr[r.hinge_names.index(f"toe_{s}")]]) > 0.02
            if tip:                                                     # leaving or landing, only the bent toes' tips press on the floor
                toes[n_toe] = np.nan
                sup[4 * a_ + 2:4 * a_ + 4] = True
                Jt = Jc[3 * (4 * a_ + 2) + 2] * 0.5 + Jc[3 * (4 * a_ + 3) + 2] * 0.5
                mid_tip = 0.5 * (pts[2][1] + pts[3][1])
                tasks.append((Jt[None], np.array([-float(me["roll_kd"]) * float(Jt @ qd) - (r.jacdot_point(r.toe[s], mid_tip)[0] @ qd)[2]]), float(me["w_swing"])))
            v, acc = T["v_foot"][i, a_] * run, T["a_foot"][i, a_] * run * run
            if load[a_]:
                sup[4 * a_:4 * a_ + 4] = True
                pivot = centre + R[:, 0] * hx
                J6, dr = np.vstack(r.jac_point(r.foot[s], pivot)), np.vstack(r.jacdot_point(r.foot[s], pivot)) @ qd
                lin = -float(p["foot_kd_per_s"]) * (J6[:3] @ qd)
                sh = T["share"][i, a_] if load.all() else 1.0
                coming = T["share"][min(i + 5, len(T["t"]) - 1), a_] > sh     # the foot that takes over may do so sooner, to catch her
                room = float(me["take_room"]) if coming else 0.0
                most[a_] = max(12.0, W * (float(me["load_room"]) * sh + room) + 12.0) if sh < 0.98 else np.inf
                if not flat:                                           # the toes' spring presses on the floor whatever the leg does
                    most[a_] = max(most[a_], 1.2 * abs(float(r.h[dof])) / (2 * tl) + 12.0)
            else:
                J6, dr = np.vstack(r.jac_point(r.foot[s], ankle)), np.vstack(r.jacdot_point(r.foot[s], ankle)) @ qd
                want = np.array([x, T["y"][a_], self.floor + zf + aim[a_][0] - float(me["seek_mps"]) * self.late[a_] / c.rate_hz])
                lin = np.array([acc[0], 0, acc[1]]) + float(me["swing_kp"]) * (want - ankle) + float(me["swing_kd"]) * (np.array([v[0], 0, v[1]]) - J6[:3] @ qd)
            kp, kd = (float(me["roll_kp"]), float(me["roll_kd"]))
            if load[a_] and abs(ph) < 1e-6:
                acc, v = acc * 0, v * 0
            ang = np.array([0, acc[2], 0]) + kp * self.rotvec(Rd @ R.T) + kd * (np.array([0, v[2], 0]) - J6[3:] @ qd)
            b = np.concatenate([lin, ang]) - dr
            if not load[a_]:                                          # a light foot: its ankle holds the angle itself, against a push of the toes
                j = int(r.hinge_dofs[r.hinge_names.index(f"ankle_pdflex_{s}")])
                hold[j] = float(me["ankle_hold_nm_per_rad"]) * (math.atan2(-R[2, 0], R[2, 2]) - ph) + float(me["ankle_hold_nms_per_rad"]) * (float(J6[4] @ qd) - v[2])
                hold[j] = float(np.clip(hold[j], -30.0, 30.0))
            if load[a_] and not flat and self.lands(i, a_):             # its ankle puts the heel down; the plan's own torque left it 1 to 4 mm up
                j = int(r.hinge_dofs[r.hinge_names.index(f"ankle_pdflex_{s}")])
                push = float(me["heel_push_nm"]) * float(np.clip(1.0 - ph / 0.05, 0.0, 1.0))
                hold[j] = push + float(np.clip(float(me["heel_down_nm_per_rad"]) * (math.atan2(-R[2, 0], R[2, 2]) - ph) + float(me["ankle_hold_nms_per_rad"]) * (float(J6[4] @ qd) - v[2]), -10.0, 10.0))
            if load[a_]:
                foot_eq.append((J6, b))
            else:
                foot_eq.append(None)
                tasks.append((J6, b, float(me["w_swing"])))
        # a knee that is quite straight cannot lower her: it keeps knee_keep_deg
        dn, up = c._range_bounds(None)
        H = float(p["joint_limit_horizon_s"])
        for s in SIDES:
            j = r.hinge_names.index(f"knee_{s}")
            n = list(r.act_dofs).index(int(r.hinge_dofs[j]))
            dn[n] = max(dn[n], min(2.0 * (math.radians(float(me["knee_keep_deg"])) - r.qpos[r.hinge_qadr[j]] - qd[r.hinge_dofs[j]] * H) / (H * H), float(p["joint_limit_acc_max"])))
            up[n] = max(up[n], dn[n])
        for a_ in (0, 1):                                              # first the heel, then the weight: see lands
            if load.all() and not self.heel[a_] and self.lands(i, a_):
                most[a_], most[1 - a_] = min(most[a_], float(me["heel_first_share"]) * W + 12.0), np.inf
        arms = c.arm_limits.rows(c.hand_kg) if c.arm_limits is not None else None
        solve = lambda bounds, most: self.qp.solve(  # noqa: E731
            r.M, r.h, Jc, tasks, foot_eq, sup, qdd_bounds=bounds, passive_acc=toes, foot_max_load=most, fz_min_scale=np.zeros(8),
            reg_t=np.full(8, float(me["friction_reg"])), extra=arms)
        res = solve((dn, up), most)
        if not res["ok"]:                                             # no answer with everything asked: the ankles' stop gives way first, then the feet's shares, then every joint's range
            far = np.full(len(dn), np.inf)
            free = up.copy()
            for s in SIDES:
                free[r.actuated.index(f"ankle_pdflex_{s}")] = np.inf
            for what, args in (("ankle", ((dn, free), most)), ("feet", ((dn, up), np.full(2, np.inf))), ("range", ((-far, far), most)), ("both", ((-far, far), np.full(2, np.inf)))):
                res = solve(*args)
                self.gave[what] = self.gave.get(what, 0) + 1
                if res["ok"]:
                    break
        c.planned = [*c.planned, np.array(res["qdd"], dtype=float)][-c.n_ahead:] if c.n_ahead else []
        self.failures += not res["ok"]
        self.last = {"i": i, "res": res, "com": com, "load": load, "hip": mid[2] - self.floor, "want_hip": z}
        return np.clip((res["tau"] + hold)[r.act_dofs], -self.tau_max, self.tau_max)
