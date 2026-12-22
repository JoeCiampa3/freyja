"""dg-013: the moment each vertebra must pass internally (problem 6; A9). Entry point:

    python experiments/dg-013-spine-construction/package/scripts/loadpath.py      -> package/data/loadpath.json  (about 30 s; run after layouts.py)

The CAD log compared the plate-tube-plate stack's opening moment (about 23 N m unclamped, about 50 N m with four M3) with the column's
design moments (121 to 214 N m, record 0049). Those moments are the load on a LEVEL. A level carries its moment with the cables (which are
not fixed to the vertebra) and, when it is on its stop, with the stop. What a VERTEBRA must pass from one of its faces to the other, or
from its printed processes to its metal core, is only what enters it unbalanced. Free body of vertebra V between level a (above) and level
b (below), per hold of round 3's solver (springlib.eval_holds on the layout's levers, no springs):

  friction   the pivot friction moment passing through V: mu x N x r_f, N the larger of the two pivot loads, r_f = r_p x f_zone
             (28.16 mm, the column's largest at r_p 12: l45_predictions.json friction.expected_note; mu 0.22, adr-0056 A1's bar)
  stops      |M_stop(a) - M_stop(b)|: the stop moments of the two levels act on V in opposite senses (the upper body hangs on V
             through level a's stop; V hangs on the lower body through level b's); only the difference goes from V's processes into its core
  tendons    |sum over the twelve mouths of (r - c) x F|, F = T (u_out - u_in) the force a cable at tension T puts on a mouth where it
             turns from u_in to u_out (rest geometry, bisected mouths of round 3's routing; T = the hold's group tension / count), c the
             mid-point of V's two pivots
  total      the plain sum of the three (their senses can differ, so this is an upper bound), and x FACTOR (1.5, adr-0009 D4's factor
             that record 0049 applies to the recurring peak)

Capacities beside it [each tagged]:
  stack_unclamped   lowest pivot load in that hold x LEDGE_R (7 mm, CAD log finding 5: the tube bears on a 1 mm ledge of a 16 mm counterbore)
  stack_4xM3        50 N m (CAD log finding 5, [design, CAD thread]; not recomputed)
  tube_bending      the 16 x 13 mm 6061 tube alone: (160 MPa allowable - N / A) x Z
  posts             POSTS posts at POST_R from the core axis, two in tension: 2 x POST_PRELOAD x 2 POST_R [design, this goal]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import colsolve as cs  # noqa: E402
import detail_route as RT  # noqa: E402

MU = 0.22
R_F = 28.16
FACTOR = 1.5
LEDGE_R = 7.0
M3X4_NM = 50.0
TUBE_OD, TUBE_ID, AL_ALLOW = 16.0, 13.0, 160.0
POST_R = 13.0             # [design] a post 13 mm from the core axis: just outside the 27 mm seat and its 2 mm collar (15.5 mm) is not inside the T9..L1 bodies, so posts there sit in the ears; 13 mm is the lumbar case
POST_PRELOAD = 2000.0     # [design] N per M4 post: about 50 % of an A2-70 M4's proof load (450 MPa x 8.78 mm2 = 3950 N)
NAMES = ["r3", "ears4"]


def mouth_geometry(c):
    det = cl.detail()
    fit_rows = det["pivot_fit"]["levels"]
    lev = c["levers_mm"]
    L = cl.make_layout(c["kind"], lev["back"], lev["front"], lev["side"], front_ml=lev["front_pair_half_spacing"])
    pos = [{tn: [L[lv][tn]["ap"], L[lv][tn]["ml"]] for tn in cl.TENDONS} for lv in cl.MOVING]
    mb = RT.mouths_bisected(pos)
    piv = RT.pivots(fit_rows)
    return mb, piv


def tendon_moment(mb, piv, k, T):
    """Net moment (N mm) about the mid-point of the pivots above and below vertebra k (1 .. 8) from the mouth forces; T {tendon: N}."""
    c = (piv[k - 1] + piv[k]) / 2
    M = np.zeros(3)
    Fnet = np.zeros(3)
    for tn in cl.TENDONS:
        A, B = mb[tn]["A"], mb[tn]["B"]
        unit = lambda v: v / np.linalg.norm(v)
        sd_up = unit(B[k - 1] - A[k - 1])             # across the gap above
        tube = unit(A[k] - B[k - 1])                  # down V's own run
        sd_dn = unit(B[k] - A[k])                     # across the gap below
        f_top = T[tn] * (tube - sd_up)
        f_bot = T[tn] * (sd_dn - tube)
        M += np.cross(B[k - 1] - c, f_top) + np.cross(A[k] - c, f_bot)
        Fnet += f_top + f_bot
    return float(np.linalg.norm(M)), float(np.linalg.norm(Fnet))


def one(c):
    lev = c["levers_mm"]
    o, an, pre = cs.solve(lev["back"], c["rho"], lev["side"], full=False)
    mb, piv = mouth_geometry(c)
    per = c["cable_data"]["per_position"]
    area = math.pi * (TUBE_OD ** 2 - TUBE_ID ** 2) / 4
    Z = math.pi * (TUBE_OD ** 4 - TUBE_ID ** 4) / (32 * TUBE_OD)
    rows = []
    for k in range(1, 9):
        best = None
        for h in o["holds"]:
            s = np.asarray(h["stop_nm"], float)
            N = np.asarray(h["N_pivot_n"], float)
            t = h["tension_n"]
            T = {"back_L": t["back"] / 2, "back_R": t["back"] / 2, "front_L": t["front"] / 2, "front_R": t["front"] / 2, "side_L": t["left"], "side_R": t["right"]}
            T = {a: b / per for a, b in T.items()}
            mt, fn = tendon_moment(mb, piv, k, T)
            mt = mt * per / 1000.0
            fr = MU * max(N[k - 1], N[k]) * R_F / 1000.0
            st = abs(s[k - 1] - s[k])
            tot = fr + st + mt
            rec = {"hold": h["case"], "friction_nm": fr, "stops_nm": st, "tendons_nm": mt, "total_nm": tot, "total_factored_nm": FACTOR * tot,
                   "stop_moment_above_nm": float(s[k - 1]), "stop_moment_below_nm": float(s[k]), "pivot_load_n": float(max(N[k - 1], N[k])),
                   "pivot_load_low_n": float(min(N[k - 1], N[k])), "mouth_net_force_n": fn * per,
                   "stack_unclamped_nm": float(min(N[k - 1], N[k])) * LEDGE_R / 1000.0,
                   "tube_bending_nm": max(0.0, AL_ALLOW - max(N[k - 1], N[k]) / area) * Z / 1000.0}
            if best is None or rec["total_nm"] > best["total_nm"]:
                best = rec
        best["vertebra"] = cl.VERTS[k]
        rows.append(best)
    largest_stop = max(abs(x) for h in o["holds"] for x in h["stop_nm"])
    worst = max(rows, key=lambda r: r["total_nm"])
    return {"rows": rows, "worst_total_nm": worst["total_nm"], "worst_total_factored_nm": worst["total_factored_nm"], "worst_at": worst["vertebra"],
            "largest_level_stop_moment_nm": largest_stop,
            "capacity_nm": {"stack_unclamped_at_worst": worst["stack_unclamped_nm"], "stack_4xM3": M3X4_NM, "tube_bending_at_worst": worst["tube_bending_nm"],
                            "posts": 2 * POST_PRELOAD * 2 * POST_R / 1000.0},
            "level_design_moments_nm": [121.0, 142.7, 214.0],
            "constants": {"mu": MU, "r_f_mm": R_F, "factor": FACTOR, "ledge_r_mm": LEDGE_R, "post_r_mm": POST_R, "post_preload_n": POST_PRELOAD,
                          "tube_section_mm": [TUBE_OD, TUBE_ID], "al_allow_mpa": AL_ALLOW}}


def run():
    cl.check_meshes()
    lay = json.loads((cl.DATA / "layouts.json").read_text(encoding="utf-8"))
    fin = cl.DATA / "final.json"
    cands = {n: lay["candidates"][n] for n in NAMES}
    if fin.exists():
        cands["final"] = json.loads(fin.read_text(encoding="utf-8"))["layout"]
    out = {"schema": "dg-013-loadpath/1", "generated_by": "package/scripts/loadpath.py", "candidates": {}}
    for n, c in cands.items():
        out["candidates"][n] = o = one(c)
        print(n, "worst", o["worst_at"], round(o["worst_total_nm"], 1), "factored", round(o["worst_total_factored_nm"], 1), "cap", {k: round(v, 1) for k, v in o["capacity_nm"].items()},
              "largest level stop moment", round(o["largest_level_stop_moment_nm"], 1))
        for r in o["rows"]:
            print("   ", r["vertebra"], r["hold"], "fr", round(r["friction_nm"], 1), "stops", round(r["stops_nm"], 1), "tendons", round(r["tendons_nm"], 1), "total", round(r["total_nm"], 1))
    cl.dump(cl.DATA / "loadpath.json", out)


if __name__ == "__main__":
    run()
