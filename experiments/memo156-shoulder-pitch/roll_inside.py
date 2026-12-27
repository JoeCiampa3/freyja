"""Memo 156, roll: with the two pitch motors in their dent, is there a place inside the ribs for one 87 mm roll motor with a straight line to the joint?

Limits: 2 mm inside today's ribcage wall, the spine where it really is, her own half of the chest, adr-0025 D8(b)'s fall room, 3 mm between motors, and
a line to the joint that stays 3 mm clear of the arm, the skin and the pitch motors. The cable crosses the ribs through one window.
Reads data/places/<case>.json (argument, default fixed-SS-60-2). Writes data/roll_inside.json: the places by distance to the joint.
"""
import json
import math
import sys

import numpy as np
from scipy.optimize import minimize

from places import HERE, LINE_AT, MEMBER_R, ROT, Room, SIZES, basis, cyl_pts, lay, sc, sp

N = 60000


def main(case="fixed-SS-60-2"):
    room = Room()
    s, G = room.s, room.G
    mot = json.loads((HERE / f"data/places/{case}.json").read_text())["best"]["motors"]
    cyls = [(np.array(m["centre"]), np.array(m["axis"]), SIZES[m["unit"]][0] / 2 + 3, SIZES[m["unit"]][1] + 6) for m in mot]
    own = (-G.P[:, 1] - lay.MIDLINE_GAP / 2).reshape(G.shape)
    ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, MEMBER_R, ROT, 60.0).sdf(G.P).reshape(G.shape)
    gaps = [lay.cyl_sd(G.P, *c).reshape(G.shape) for c in cyls]
    fld = np.minimum.reduce([-room.F.wall - s.rib_gap, room.F.spine, room.F.skin_T, own, ko] + gaps).astype(np.float32)
    line = np.minimum.reduce([room.line] + [g + 3.0 for g in gaps]).astype(np.float32)          # the bare motor, not its mount

    def lines(C):
        X = np.atleast_2d(C)[:, None, :] + LINE_AT[None] * (s.sjc - np.atleast_2d(C))[:, None, :]
        return G.sample(line, X.reshape(-1, 3)).reshape(-1, len(LINE_AT)).min(1) - lay.PATH_CLEAR
    rng = np.random.default_rng(0)
    cand = G.P[(fld.ravel() > 16) & (np.linalg.norm(G.P - s.sjc, axis=1) < 220)]
    C, W = cand[rng.choice(len(cand), N)], rng.normal(size=(N, 3))
    W /= np.linalg.norm(W, axis=1)[:, None]
    loc, fine, B = cyl_pts(s, *SIZES["B"], step=11.0), cyl_pts(s, *SIZES["B"], step=4.0), basis(W)
    m = np.concatenate([G.sample(fld, (np.einsum("nij,mj->nmi", B[i:i + 4000], loc) + C[i:i + 4000, None]).reshape(-1, 3)).reshape(-1, len(loc)).min(1) for i in range(0, N, 4000)])
    m = np.minimum(m, lines(C))
    out = []
    for k in np.argsort(-m)[:400:16]:
        c, w = C[k], W[k]
        b = basis(w)[0]

        def place(x):
            v = w + x[3] / 57.3 * b[:, 0] + x[4] / 57.3 * b[:, 1]
            return c + x[:3], v / np.linalg.norm(v)

        def cost(x):
            p, v = place(x)
            return -min(float(G.sample(fld, fine @ basis(v)[0].T + p).min()), float(lines(p)[0]))
        x = np.zeros(5)
        for size in (8.0, 2.0):
            x = minimize(cost, x, method="Nelder-Mead", options={"initial_simplex": np.vstack([x] + [x + size * np.eye(5)[i] for i in range(5)]), "maxiter": 250}).x
        p, v = place(x)
        out.append({"margin_mm": round(-cost(x), 1), "from_joint_mm": round(float(np.linalg.norm(p - s.sjc)), 1), "centre": p.round(1).tolist(), "axis": v.round(4).tolist(), "line_clear_mm": round(float(lines(p)[0]) + lay.PATH_CLEAR, 1)})
    out.sort(key=lambda r: -r["margin_mm"])
    # what the roll pair sees from the arm's pose: the pitch twist only (memo 152's twist_path); and the turn the pair needs onto the pitch axis
    turn = math.degrees(math.acos(abs(float(s.uc @ s.u1))))
    (HERE / "data/roll_inside.json").write_text(json.dumps({"pitch_case": case, "collarbone_to_pitch_axis_deg": round(turn, 1), "places": out}, indent=1) + "\n")
    for r in out[:6]:
        print(r)


if __name__ == "__main__":
    main(*sys.argv[1:])
