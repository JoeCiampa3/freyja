"""dg-016 P1: the back-of-envelope numbers behind the proposal, from repo data only. Prints and writes package/data/p1_numbers.json.

1. demand per gimbal axis at the joint (data/shoulder/demand.json through analysis/shoulder_packaging.Demand);
2. which catalog actuators pass the baseline's own screen (adr-0009 D4 as analysis/shoulder_packaging.py applies it) through an OPEN cable
   stage on pulleys (the packaging inputs' capstan efficiency, no conduit), against the baseline's Bowden chains;
3. the pocket outside the ribs at the shoulder: the largest sphere and the largest motor-shaped cylinders, axis parallel to u1;
4. how far the joint ball can travel along the collarbone before it meets the ribcage wall (the lateral fall stroke of adr-0025 D7);
5. the least angle from candidate first axes to the required set (data/shoulder/axis_search.json);
6. the upper arm's coaxial length ledger (data/shoulder/yaw_room.json, yaw_elbow_room.json).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "tools"))

import shoulder_packaging as sp  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402

OUT = HERE.parent / "data" / "p1_numbers.json"
AX = {1: "pitch", 2: "roll", 3: "yaw"}


def demand_block(ctx):
    out = {}
    for a, name in AX.items():
        h = ctx.hulls(a)
        out[name] = {"static_hold_Nm": round(ctx.dem.static[a], 3),
                     **{f"{c}_peak_Nm": round(h[c].t_max, 3) for c in h}, **{f"{c}_peak_rad_s": round(h[c].w_max, 3) for c in h}}
    return out


def open_stage_screen(ctx, axis, n_lo=0.5, n_hi=6.0):
    """Every catalog entry through an open cable stage of ratio N (grid) at the capstan efficiency, no conduit loss."""
    hulls = ctx.hulls(axis)
    Ns = sp.ratio_grid(n_lo, n_hi, ctx.step)
    rows = []
    for e in ctx.entries:
        if not sp.rated(e) or e["od_mm"] is None or e["length_mm"] is None:
            continue
        b = sp.scan(e, hulls, ctx.dem.static[axis], Ns, ctx.cap_eta, 1.0, ctx.factors, ctx.gearless(e))
        rows.append({"id": e["id"], "od_mm": e["od_mm"], "length_mm": e["length_mm"], "mass_g": e["mass_g"], "category": e["category"],
                     "N": round(b["N"], 3), "worst_u": round(b["worst_u"], 3), "worst_row": b["worst_row"], "pass": b["pass"],
                     "N_pass": [round(x, 3) for x in b["N_pass"]] if b["N_pass"] else None, "price_usd": e["price_usd"]})
    rows.sort(key=lambda r: (not r["pass"], r["od_mm"] ** 2 * r["length_mm"]))
    return rows


def pocket(s: Shoulder, G: Grid):
    """Largest sphere, then motor-shaped cylinders with the axis along u1 or along the collarbone, centre searched on the 2 mm lattice in a box round
    the joint (local to the shoulder, not a chest sweep). Bound S: the thorax or the joint ball, outside the ribs."""
    out = {}
    for bound in ("T", "S"):
        F = G.field(bound)
        k = np.unravel_index(int(np.argmax(F)), F.shape)
        c = np.array([G.axes[i][k[i]] for i in range(3)])
        out[f"sphere_{bound}"] = {"radius_mm": round(float(F[k]), 1), "centre_mm": c.round(1).tolist(), "from_sjc_mm": round(float(np.linalg.norm(c - s.sjc)), 1)}
    F = G.field("S")
    cand = G.P[(F.ravel() > 8.0)]
    cand = cand[np.linalg.norm(cand - s.sjc, axis=1) < 110.0]
    cyl = {}
    for od, L, tag in ((98, 38.5, "AK80-9"), (98, 61.7, "AK10-9"), (79, 67, "AK60-39"), (89, 50.2, "AK70-10"), (76, 43, "AK60-6 class"), (60, 40, "generic 60x40"), (50, 60, "generic 50x60"), (40, 100, "generic 40x100")):
        best = (-1e9, None, None)
        for axis_name, axis in (("u1", s.u1), ("collarbone", s.uc)):
            local = s.cylinder_points(np.zeros(3), axis, od / 2, L, step=4.0)
            for i0 in range(0, len(cand), 400):
                C = cand[i0:i0 + 400]
                m = G.sample(F, (C[:, None, :] + local[None, :, :]).reshape(-1, 3)).reshape(len(C), -1).min(axis=1)
                j = int(np.argmax(m))
                if m[j] > best[0]:
                    best = (float(m[j]), C[j], axis_name)
        cyl[tag] = {"od_mm": od, "length_mm": L, "best_margin_mm": round(best[0], 1), "axis": best[2], "centre_mm": np.round(best[1], 1).tolist(),
                    "centre_from_sjc_mm": round(float(np.linalg.norm(best[1] - s.sjc)), 1)}
    out["cylinders_bound_S"] = cyl
    return out


def stroke(s: Shoulder):
    """The joint ball moved from the SJC toward the sternal pivot: first travel at which it comes within the rib gap of the ribcage wall, and within t
    of the thorax skin, sampled on the ball's surface."""
    th = np.linspace(0, np.pi, 19)
    ph = np.linspace(0, 2 * np.pi, 36, endpoint=False)
    T, Ph = np.meshgrid(th, ph, indexing="ij")
    D = np.column_stack([(np.sin(T) * np.cos(Ph)).ravel(), (np.sin(T) * np.sin(Ph)).ravel(), np.cos(T).ravel()]) * s.R_B
    res = {}
    for name, fn in (("ribcage_wall", lambda P: s.wall(P) - s.rib_gap), ("spine_column", s.spine_sd)):
        hit = None
        for a in np.arange(0, 80.01, 0.5):
            if fn(s.sjc - a * s.uc + D).min() < 0:
                hit = float(a)
                break
        res[name] = hit
    res["needed_mm_adr0025_D7"] = 57.0
    # the wall's bite: volume of the 60 mm ball channel that lies inside the cage wall
    lo, hi = s.sjc.copy(), s.sjc.copy()
    b = s.sjc - 60.0 * s.uc
    box_lo = np.minimum(s.sjc, b) - s.R_B
    box_hi = np.maximum(s.sjc, b) + s.R_B
    g = [np.arange(box_lo[i], box_hi[i], 2.0) for i in range(3)]
    X, Y, Z = np.meshgrid(*g, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    v = P - s.sjc
    tpar = np.clip(-(v @ s.uc), 0, 60.0)
    dist = np.linalg.norm(v + tpar[:, None] * s.uc, axis=1)
    inch = dist <= s.R_B
    inside_cage = s.wall(P[inch]) < 0
    res["channel_volume_l"] = round(float(inch.sum()) * 8 / 1e6, 3)
    res["channel_inside_cage_l"] = round(float(inside_cage.sum()) * 8 / 1e6, 3)
    return res


def required_dirs():
    """The required set R of memo 66 (basis entries), as unit humerus directions, by analysis/shoulder_axis_search.py's own functions."""
    import shoulder_axis_search as sas
    rom, inputs = sas.read_rom(ROOT), sas.read_inputs(ROOT)
    es = sas.entries(rom, inputs)
    return sas.unique_dirs(sas.stack(es, sas.BASIS))


def axis_margins(s: Shoulder):
    dirs = required_dirs()

    def least(u):
        u = np.asarray(u, float) / np.linalg.norm(u)
        c = np.abs(dirs @ u)
        return round(float(np.degrees(np.arccos(np.clip(c.max(), -1, 1)))), 2)
    return {"n_directions": int(len(dirs)), "u1_basin2": least(s.u1), "collarbone_line": least(s.uc), "lateral_y": least([0, 1, 0]),
            "vertical_z": least([0, 0, 1]), "anterior_x": least([1, 0, 0])}


def arm_ledger():
    y = json.loads((ROOT / "data/shoulder/yaw_room.json").read_text())
    ye = json.loads((ROOT / "data/shoulder/yaw_elbow_room.json").read_text())
    return {"yaw_room_keys": sorted(y.keys())[:40], "yaw_elbow_room_keys": sorted(ye.keys())[:40]}


def main():
    ctx = sp.Context(ROOT)
    s = Shoulder()
    out = {"demand_at_joint": demand_block(ctx), "factors": ctx.factors, "capstan_efficiency": ctx.cap_eta, "bowden_mu": ctx.mu}
    for a in (1, 2):
        rows = open_stage_screen(ctx, a)
        out[f"open_stage_{AX[a]}"] = {"n_pass": sum(r["pass"] for r in rows), "passing_smallest_first": [r for r in rows if r["pass"]][:12],
                                      "nearest_failing": sorted([r for r in rows if not r["pass"]], key=lambda r: r["worst_u"])[:4]}
    out["pocket"] = pocket(s, Grid(s))
    out["lateral_stroke"] = stroke(s)
    out["axis_least_angle_deg"] = axis_margins(s)
    out["arm"] = arm_ledger()
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
