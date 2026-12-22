"""dg-013: the per-level tables behind the report. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/extras.py      -> package/data/extras.json   (after final.py; about 1 min)

1. levers: per level, round 3's and the lead layout's back, front and side lever (pivot to cable, mm), each as a share of the vertebra's
   body depth (back, front) or half width (side). Answers "is the cable at the same distance from the axis at every vertebra".
2. volume: boss volume standing further than 10 mm from bone (Harmonia's cost), and boss volume outside bone at all, in litres, for
   round 3's printed bosses and the lead layout. Monte Carlo inside each boss cylinder (N_MC points per boss, fixed seed), 3D field.
3. skin: for each vertebra, the bone's own least distance to the back skin (upright) beside the nearest boss's, round 3 and lead.
   Shows how much of the skin gap the bone already uses.
4. drive: what the lead layout changes for memo 137's pelvis shafts if their sector radii stay equal to the L5/S1 levers (memo 137's
   rule): cable travel over the full range (sum of lever x stop angle), the sector radius over cable diameter, and the cable pull for
   the same shaft torque (scales as 1 / lever). A scaling of memo 137's numbers, not a rerun of its solver.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402

N_MC = 4000
SEED = 13


def lead():
    fin = json.loads((cl.DATA / "final.json").read_text(encoding="utf-8"))["layout"]
    lv = fin["levers_mm"]
    return cl.make_layout(fin["kind"], lv["back"], lv["front"], lv["side"], front_ml=lv["front_pair_half_spacing"]), fin["kind"]


def cyl_points(top, bot, r, n, rng):
    u = bot - top
    L = float(np.linalg.norm(u))
    u /= L
    a = np.cross(u, [0.0, 0.0, 1.0])
    a /= np.linalg.norm(a)
    b = np.cross(u, a)
    s, th, rr = rng.random(n), rng.random(n) * 2 * math.pi, r * np.sqrt(rng.random(n))
    return top + s[:, None] * L * u + (rr * np.cos(th))[:, None] * a + (rr * np.sin(th))[:, None] * b, math.pi * r * r * L


def volume(layout, kind):
    rng = np.random.default_rng(SEED)
    K = cl.KINDS[kind]
    over = out = tot = 0.0
    for (v, tn), (top, bot) in cl.segments(layout).items():
        L = float(np.linalg.norm(bot - top))
        u = (bot - top) / L
        e = min(K["ear"], L / 2)
        parts = [(top, top + e * u, K["r_end"]), (bot - e * u, bot, K["r_end"])]
        if L > 2 * e:
            parts.append((top + e * u, bot - e * u, K["r_mid"]))
        for a, b, r in parts:
            P, vol = cyl_points(a, b, r, N_MC, rng)
            d = cl.outside_distance(P)
            over += vol * float((d > cl.ALLOWANCE).mean())
            out += vol * float((d > 0.25).mean())
            tot += vol
    return {"boss_volume_l": tot / 1e6, "outside_bone_l": out / 1e6, "beyond_10mm_l": over / 1e6}


def skin_refs(layouts):
    X, tree, S, N = cl.posed("upright")
    back = S[:, 0] < np.median(S[:, 0])
    from scipy.spatial import cKDTree
    tb = cKDTree(S[back])
    out = {}
    for v in cl.VERTS:
        vv, _ = cl.DG.meshes()[cl.LV.VERTEBRA_OBJECTS[v]]
        vv = np.asarray(vv, float)
        if v == "S":
            vv = vv[vv[:, 1] > cl.geo()[cl.MOVING[-1]]["c"][1] - 60.0]
        d, _ = tb.query(vv)
        out[v] = {"bone_to_back_skin_mm": float(d.min())}
    for name, (lay, kind) in layouts.items():
        sk = cl.skin(lay, kind, ["upright"])
        for v in cl.VERTS:
            out[v][f"{name}_boss_to_skin_mm"] = min(sk[(v, tn)]["upright"] for tn in ("back_L", "back_R"))
    return out


def drive(l_r3, l_lead, cable_d=4.0):
    st = cl.stop_angles()
    def travel(L):
        fl = sum(L[lev]["back"] * math.radians(st[lev]["flex"]) for lev in cl.MOVING)
        ex = sum(L[lev]["back"] * math.radians(st[lev]["ext"]) for lev in cl.MOVING)
        ffl = sum(L[lev]["front"] * math.radians(st[lev]["flex"]) for lev in cl.MOVING)
        sd = sum(L[lev]["side"] * math.radians(st[lev]["lb"]) for lev in cl.MOVING)
        return {"back_flex_mm": fl, "back_ext_mm": ex, "front_flex_mm": ffl, "side_each_way_mm": sd}
    out = {"travel": {"round3": travel(l_r3), "lead": travel(l_lead)}, "memo137_travel_back_flex_mm": 43.94}
    b = "L5/S1"
    out["sector_at_l5s1"] = {g: {"round3_radius_mm": l_r3[b][g], "lead_radius_mm": l_lead[b][g],
                                "round3_radius_over_d": l_r3[b][g] / cable_d, "lead_radius_over_d": l_lead[b][g] / cable_d,
                                "pull_for_same_torque_ratio": l_r3[b][g] / l_lead[b][g]} for g in ("back", "front", "side")}
    return out


def run():
    cl.check_meshes()
    r3 = cl.r3_layout("print55")
    ld, kind = lead()
    L3, LL = cl.levers(r3), cl.levers(ld)
    size = cl.vertebra_size()
    lev_rows = []
    for i, lev in enumerate(cl.MOVING):
        v = cl.VERTS[i]
        dep, wid = size[v]["depth"], size[v]["width"]
        row = {"level": lev, "body_depth_mm": dep, "body_width_mm": wid}
        for g, ref in (("back", dep), ("front", dep), ("side", wid / 2)):
            row[g] = {"round3_mm": L3[lev][g], "lead_mm": LL[lev][g], "round3_share": L3[lev][g] / ref, "lead_share": LL[lev][g] / ref}
        lev_rows.append(row)
    out = {"schema": "dg-013-extras/1", "generated_by": "package/scripts/extras.py", "levers": lev_rows,
           "volume": {"round3_print55": volume(r3, "print55"), "lead": volume(ld, kind), "n_mc_per_piece": N_MC, "seed": SEED},
           "skin": skin_refs({"round3": (r3, "print55"), "lead": (ld, kind)}),
           "drive": drive(L3, LL)}
    cl.dump(cl.DATA / "extras.json", out)
    for r in lev_rows:
        print(r["level"], "depth", round(r["body_depth_mm"], 1), "back", round(r["back"]["round3_mm"], 1), round(r["back"]["lead_mm"], 1),
              "front", round(r["front"]["round3_mm"], 1), round(r["front"]["lead_mm"], 1), "side", round(r["side"]["round3_mm"], 1), round(r["side"]["lead_mm"], 1),
              "shares r3", round(r["back"]["round3_share"], 2), round(r["front"]["round3_share"], 2), round(r["side"]["round3_share"], 2))
    print(out["volume"])
    print({k: {a: round(b, 1) for a, b in v.items()} for k, v in out["skin"].items()})
    print(json.dumps(out["drive"], default=float)[:900])


if __name__ == "__main__":
    run()
