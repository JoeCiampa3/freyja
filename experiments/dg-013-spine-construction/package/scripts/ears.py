"""dg-013: can the plate ears of the lead layout be made? Entry point:

    python experiments/dg-013-spine-construction/package/scripts/ears.py        -> package/data/ears.json   (after final.py)

The lead layout puts each cable bush in an ear of the 5 mm aluminium end plate. For each of the 18 plate faces (a level's upper and lower
plate) and each of its six ears, in round 3's endplate section (0.5 mm raster, detail_geom.level_sections):

  allowed = points of the plate's mid-plane (2.5 mm inside the vertebra's face) within ARM_REACH of the bone in 3D (conlib.field, the
            S1 measure; the first run of this script used the distance within the section instead, which overstates it where bone lies
            just above or below the plane, and is kept in the output as `in_section_first_run`), less the canal grown by the canal wall (S3), less the other five cable holes grown by HOLE_KEEP.
  arm     = the widest strip, inside `allowed`, that joins the pivot seat's edge to the ear's hole (bottleneck of the widest path; found
            by thresholding the distance-to-forbidden map and testing connection). Width = twice the threshold, capped at ARM_CAP.
  stress  = in-plane bending of that strip as a cantilever from the seat edge to the hole under the hole's peak cable-mouth force
            (mouths.py; taken square to the arm, the worst direction; in forward bending it is mostly along the arm), 6 F L / (t w^2),
            against round 3's plate limit (6061-T6 yield over 1.5).
  screws  = how many M3 clamp screws fit in the plate: centres inside the body outline by SCREW_EDGE, outside the seat by SCREW_SEAT,
            clear of every cable hole by SCREW_HOLE and of each other by SCREW_PITCH (greedy count on the raster; a count, not a pattern).

All bracketed values are [design] choices of this script, made before its first run.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402

DG = cl.DG
ARM_REACH = 8.0      # [design] the arm's edge may stand this far outside the bone section (under the 10 mm allowance, 2 mm spare)
HOLE_KEEP = 4.0      # [design] metal kept round another cable's hole (bush 8 mm: its radius)
ARM_CAP = 14.0       # [design] widest arm counted
ARM_MIN = 6.0        # [design] narrowest arm accepted as millable and worth having
MODE = "3d"
PLATE_T = 5.0        # round 3 plate
LIMIT_MPA = 184.0    # round 3 detail.json plates limit (yield 276 / 1.5)
SCREW_EDGE, SCREW_SEAT, SCREW_HOLE, SCREW_PITCH = 3.2, 3.2, 6.0, 8.0   # [design] M3: 1.7 hole radius + 1.5 wall; 6 = 4 + 1.7 rounded up


def grid():
    A, M = np.meshgrid(DG.AP, DG.ML, indexing="ij")
    return A, M


def widest(allowed, seat_ring, target_ij):
    """Largest w (mm) such that a strip of width w inside `allowed` joins the seat ring to the target cell; 0 if none."""
    D = ndimage.distance_transform_edt(allowed) * DG.GRID
    lo, hi = 0.0, ARM_CAP / 2
    if D[target_ij] <= 0:
        return 0.0
    for _ in range(12):
        mid = (lo + hi) / 2
        lab, _ = ndimage.label((D >= mid) | seat_ring)
        t = lab[target_ij]
        ok = t != 0 and (lab[seat_ring] == t).any() and D[target_ij] >= mid
        lo, hi = (mid, hi) if ok else (lo, mid)
    return 2 * lo


SOURCE = "final"     # "final": data/final.json (review 1's layout, ear radius 4.0); or a (kind, allowance) pick of data/spacing.json


def source():
    """(layout, {(level, tendon): mouth force row})."""
    import mouths as M
    import layouts as LY
    if SOURCE == "final":
        fin = json.loads((cl.DATA / "final.json").read_text(encoding="utf-8"))
        lv = fin["layout"]["levers_mm"]
        return (cl.make_layout(fin["layout"]["kind"], lv["back"], lv["front"], lv["side"], front_ml=lv["front_pair_half_spacing"]),
                {(f["level"], f["tendon"]): f for f in fin["mouths"]["forces"]})
    kind, A = SOURCE
    r = json.loads((cl.DATA / "spacing.json").read_text(encoding="utf-8"))["kinds"][kind]["by_allowance"][f"{A:g}"]["pick"]
    lv = r["levers_mm"]
    lay = cl.make_layout(kind, lv["back"], lv["front"], lv["side"], front_ml=lv["front_pair_half_spacing"], back_ml=lv["back_pair_half_spacing"])
    ld = LY.load_score("4.0", lv["back"], r["rho"], lv["side"])
    mo = M.one({"kind": kind, "cable_data": LY.CABLES["4.0"], "loads": ld, "levers_mm": lv})
    return lay, {(f["level"], f["tendon"]): f for f in mo["forces"]}


def compute():
    cl.check_meshes()
    lay, force = source()
    seat = {r["level"]: (r["chosen"]["ap_mm"], r["chosen"]["seat_od_mm"] / 2) for r in cl.detail()["pivot_fit"]["levels"]}
    secs = DG.level_sections()
    A, M = grid()
    rows, plates = [], []
    for lev in cl.MOVING:
        d0, rs = seat[lev]
        for side in ("upper", "lower"):
            s = secs[lev][side]
            if s is None:
                continue
            seat_disc = (A - d0) ** 2 + M ** 2 <= rs ** 2
            seat_ring = seat_disc & ~ndimage.binary_erosion(seat_disc)
            sgn = 1.0 if side == "upper" else -1.0
            g = cl.geo()[lev]
            P = (g["c"] + sgn * (g["t"] / 2 + PLATE_T / 2) * g["n"])[None, :] + A.reshape(-1, 1) * g["frame"][1][None, :] + M.reshape(-1, 1) * g["frame"][2][None, :]
            d3 = cl.outside_distance(P).reshape(A.shape)
            base = (d3 <= ARM_REACH) if MODE == "3d" else (s["d_out"] <= ARM_REACH)
            if s["d_canal"] is not None:
                base &= s["d_canal"] > cl.CANAL_WALL
            holes = {tn: (A - t["ap"]) ** 2 + (M - t["ml"]) ** 2 for tn, t in lay[lev].items()}
            vert = DG.vert_label(lev, side)
            for tn, t in lay[lev].items():
                allowed = base.copy()
                for o, r2 in holes.items():
                    if o != tn:
                        allowed &= r2 > HOLE_KEEP ** 2
                tij = DG.ij(t["ap"], t["ml"])
                w = widest(allowed | seat_disc, seat_ring, tij)
                L = max(0.0, math.hypot(t["ap"] - d0, t["ml"]) - rs)
                F = force[(lev, tn)]["peak_n"]
                sig = 6 * F * L / (PLATE_T * w * w) if w > 0 else None
                rows.append({"level": lev, "plate": side, "vertebra": vert, "tendon": tn, "arm_width_mm": w, "arm_length_mm": L, "mouth_force_peak_n": F,
                             "bending_mpa": sig, "fits": bool(w >= ARM_MIN), "strong": bool(sig is not None and sig <= LIMIT_MPA)})
            # screws
            ok = (s["d_body"] >= SCREW_EDGE) & ((A - d0) ** 2 + M ** 2 >= (rs + SCREW_SEAT) ** 2)
            for r2 in holes.values():
                ok &= r2 >= SCREW_HOLE ** 2
            n, pts = 0, []
            cand = np.argwhere(ok)
            # greedy from the cells furthest from the pivot (largest clamping lever first)
            order = np.argsort(-((A[ok] - d0) ** 2 + M[ok] ** 2))
            for k in order:
                p = np.array([A[tuple(cand[k])], M[tuple(cand[k])]])
                if all(np.linalg.norm(p - q) >= SCREW_PITCH for q in pts):
                    pts.append(p)
            n = len(pts)
            lever = float(np.mean([math.hypot(p[0] - d0, p[1]) for p in pts[:4]])) if n >= 1 else None
            plates.append({"level": lev, "plate": side, "vertebra": vert, "m3_positions": n, "mean_radius_of_outer_four_mm": lever,
                           "body_area_mm2": float(s["body"].sum() * DG.GRID ** 2), "seat_od_mm": 2 * rs})
    by = {}
    for g in ("back", "front", "side"):
        rr = [r for r in rows if cl.GROUP[r["tendon"]] == g]
        by[g] = {"least_arm_width_mm": min(r["arm_width_mm"] for r in rr), "longest_arm_mm": max(r["arm_length_mm"] for r in rr),
                 "largest_bending_mpa": max((r["bending_mpa"] or 9e9) for r in rr), "n_not_fitting": sum(not r["fits"] for r in rr),
                 "n_not_strong": sum(not r["strong"] for r in rr), "n": len(rr)}
    out = {"schema": "dg-013-ears/1", "generated_by": "package/scripts/ears.py",
           "design": {"arm_reach_mm": ARM_REACH, "hole_keep_mm": HOLE_KEEP, "arm_cap_mm": ARM_CAP, "arm_min_mm": ARM_MIN, "plate_t_mm": PLATE_T,
                      "limit_mpa": LIMIT_MPA, "screw": [SCREW_EDGE, SCREW_SEAT, SCREW_HOLE, SCREW_PITCH]},
           "by_group": by, "arms": rows, "plates": plates,
           "least_m3_positions": min(p["m3_positions"] for p in plates), "plates_under_4_m3": [f'{p["level"]} {p["plate"]}' for p in plates if p["m3_positions"] < 4]}
    return out


def run():
    global ARM_REACH
    out = compute()
    keep = ARM_REACH
    ARM_REACH = cl.ALLOWANCE          # sensitivity: the arm's edge may use the whole allowance
    o2 = compute()
    ARM_REACH = keep
    out["at_full_allowance_10mm"] = {"by_group": o2["by_group"],
                                     "arms_failing": [{k: r[k] for k in ("level", "plate", "tendon", "arm_width_mm", "arm_length_mm", "bending_mpa", "fits", "strong")}
                                                      for r in o2["arms"] if not (r["fits"] and r["strong"])]}
    out["arms_failing"] = [{k: r[k] for k in ("level", "plate", "tendon", "arm_width_mm", "arm_length_mm", "bending_mpa", "fits", "strong")}
                           for r in out["arms"] if not (r["fits"] and r["strong"])]
    out["in_section_first_run"] = {"back_not_fitting": 20, "side_not_fitting": 2, "note": "distance to bone taken within the section, not in 3D"}
    by, rows, plates = out["by_group"], out["arms"], out["plates"]
    cl.dump(cl.DATA / "ears.json", out)
    for g, v in by.items():
        print(g, {k: (round(x, 1) if isinstance(x, float) else x) for k, x in v.items()})
    print("m3 per plate", [(p["vertebra"], p["plate"][0], p["m3_positions"]) for p in plates])
    bad = [(r["level"], r["plate"][0], r["tendon"], round(r["arm_width_mm"], 1), round(r["bending_mpa"] or -1)) for r in rows if not (r["fits"] and r["strong"])]
    print("arms failing", len(bad), bad[:30])
    print("at 10 mm", [(r["level"], r["plate"][0], r["tendon"], round(r["arm_width_mm"], 1), round(r["bending_mpa"] or -1)) for r in out["at_full_allowance_10mm"]["arms_failing"]])


if __name__ == "__main__":
    run()
