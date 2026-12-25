"""dg-013: the candidate layouts joined from search.json, and every layout scored whole. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/layouts.py       -> package/data/layouts.json   (about 2 min)

Candidates (written before the scoring run)
  r3          round 3's layout as specified: printed bosses 5.5 mm radius, levers of detail.json, ratio 0.57 (A0)
  r3_slim     round 3's levers, the boss slimmed to a bare 8 mm metal tube (A1): what slimming alone buys
  print_in    printed bosses moved in by the search (A3): the cost of meeting 10 mm without changing the boss
  ears4       4 mm cable, bushes in plate ears, bare lined cable between (A8), the three top levels' back mouths without a bush (A7)
  ears3       3.18 mm (1/8 in) 7x19 cable in ears (A2 + A8)
  ears2x2     two 2.38 mm (3/32 in) cables per position in ears (A2): levers from the search; the doubled mouths are NOT modelled in the
              reach (two side-by-side bores widen each ear by one bush across the tube, not along the reach direction)

Join rule (written before the run): per level the front pair spacing is the one of SPACINGS giving the longer front lever; then for
each ratio rho on RHO_GRID, back_i = min(back_max_i, front_max_i / rho) and front_i = rho x back_i; a ratio is admissible when S1 and S3
pass at every level on the exact measure; among the admissible ratios the one with the largest least-over-levels forward stiffness kept
is taken (ties to the ratio nearer 0.57). Side levers come straight from the search.

Zigzag cap (added after the first mouths.py run, said plainly: the least-move search left L4/5's back lever 6 to 7 mm longer than both
neighbours, which slants the tubes of L4 and L5 and raised the back kinks there from 13.8 to 23.3 deg, 9 flares failing against round
3's 5): after the join no level's back lever may exceed the mean of its two neighbours (the one neighbour at an end level) by more than
ZIGZAG_MM = 1.0 [design]; applied top to bottom until nothing changes. The uncapped join is kept as `<name>_raw`, and mouths.py reports
the flare count at caps of 0, 1, 2 and 3 mm so the choice of 1.0 can be judged.

Stiffness kept (S4), per level and axis, against round 3: forward-back (EA / EA_r3) x back^2 (1 + rho^2) / (back_r3^2 (1 + 0.57^2));
side (EA / EA_r3) x side^2 / side_r3^2. EA scales with the cable's metallic area, d^2 for one construction (7x19), times the count.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import colsolve as cs  # noqa: E402

RHO_GRID = [round(0.40 + 0.01 * k, 2) for k in range(26)]       # 0.40 .. 0.65
RHO_R3 = 0.57
# One cable's breaking load, N, and its source. 4 mm: round 3 (materials.json cable, fetch-summary). 1/8 and 3/32 in: Loos & Co. bare
# stainless 7x19 Mil-Spec page, 1760 and 920 lb, as transcribed on Joe's PC 2026-12-16 (inputs/drive/cable.md C3; `maker-extract`).
CABLES = {
    "4.0": {"d": 4.0, "mbl_n": 8340.0, "per_position": 1, "tag": "fetch-summary (round 3 materials.json)", "bend_radius_mm": 50.0},
    "3.18": {"d": 3.18, "mbl_n": 7829.0, "per_position": 1, "tag": "maker-extract (Loos SF12579, 1760 lb)", "bend_radius_mm": 39.75},
    "2.38x2": {"d": 2.38, "mbl_n": 4092.0, "per_position": 2, "tag": "maker-extract (Loos SF09479, 920 lb)", "bend_radius_mm": 29.75},
}
CAND = {
    "r3": {"kind": "print55", "cable": "4.0", "levers": "r3"},
    "r3_slim": {"kind": "tube40", "cable": "4.0", "levers": "r3"},
    "print_in": {"kind": "print55", "cable": "4.0", "levers": "search"},
    "ears4": {"kind": "ear40u", "cable": "4.0", "levers": "search"},
    "ears3": {"kind": "ear35", "cable": "3.18", "levers": "search"},
    "ears2x2": {"kind": "ear30", "cable": "2.38x2", "levers": "search"},
}
SKIN_BAR = cl.SHELL
ZIGZAG_MM = 1.0


def zigzag_cap(back, cap=ZIGZAG_MM):
    b = list(back)
    for _ in range(50):
        changed = False
        for i in range(len(b)):
            nb = [b[j] for j in (i - 1, i + 1) if 0 <= j < len(b)]
            lim = sum(nb) / len(nb) + cap
            if b[i] > lim + 1e-9:
                b[i] = lim
                changed = True
        if not changed:
            break
    return b


def search_rows():
    d = json.loads((cl.DATA / "search.json").read_text(encoding="utf-8"))
    out = {}
    for r in d["rows"]:
        out[(r["kind"], r["group"], r["allowance_mm"], r["pair_half_spacing_mm"])] = r
    return out


def ea_ratio(cable):
    c = CABLES[cable]
    return c["per_position"] * (c["d"] / 4.0) ** 2


def base_levers():
    b = cl.levers(cl.r3_layout())
    return ([b[l]["back"] for l in cl.MOVING], [b[l]["front"] for l in cl.MOVING], [b[l]["side"] for l in cl.MOVING])


def stiffness_kept(cable, back, rho, side):
    b0, _, s0 = base_levers()
    ea = ea_ratio(cable)
    fe = [ea * (b * b * (1 + rho * rho)) / (x * x * (1 + RHO_R3 ** 2)) for b, x in zip(back, b0)]
    lat = [ea * (s * s) / (x * x) for s, x in zip(side, s0)]
    return fe, lat


def joined(kind, allowance, rows, cap=ZIGZAG_MM):
    """All admissible ratios for a kind at an allowance: [(rho, back, front, side, front_ml, min kept)]."""
    back = rows[(kind, "back", allowance, 9.0)]["lever_mm"]
    side = rows[(kind, "side", allowance, None)]["lever_mm"]
    fr = {ml: rows[(kind, "front", allowance, ml)]["lever_mm"] for ml in (9.0, 6.0) if (kind, "front", allowance, ml) in rows}
    fmax, fml = [], []
    for i in range(9):
        ml = max(fr, key=lambda m: fr[m][i])
        fmax.append(fr[ml][i])
        fml.append(ml)
    out = []
    for rho in RHO_GRID:
        b = [min(bi, fi / rho) for bi, fi in zip(back, fmax)]
        if cap is not None:
            b = zigzag_cap(b, cap)
        f = [rho * x for x in b]
        out.append({"rho": rho, "back": b, "front": f, "side": side, "front_ml": fml, "back_max": back, "front_max": fmax})
    return out


def geometry_score(layout, kind):
    R = cl.reach(layout, kind, exact=True)
    size = cl.vertebra_size()
    per = {}
    for v in cl.VERTS:
        row = {}
        for g in ("front", "side", "back"):
            x = max(R[(v, t)]["reach"] for t in cl.TENDONS if cl.GROUP[t] == g)
            ref = size[v]["depth"] if g != "side" else size[v]["width"]
            row[g] = {"reach_mm": x, "share_of_body": x / ref}
        per[v] = row
    cg = cl.canal_gap(layout)
    canal = {}
    for lev in cl.MOVING:
        g = [val for k, val in cg.items() if k[0] == lev]
        canal[lev] = min(g) if g else None
    worst = max(per[v][g]["reach_mm"] for v in cl.VERTS for g in per[v])
    cmin = min(v for v in canal.values() if v is not None)
    return {"reach": per, "worst_reach_mm": worst, "canal_gap_mm": canal, "least_canal_gap_mm": cmin,
            "S1_pass": bool(worst <= cl.ALLOWANCE + 1e-9), "S3_pass": bool(cmin >= cl.CANAL_WALL - 1e-9),
            "S1_fail_vertebrae": [v for v in cl.VERTS if max(per[v][g]["reach_mm"] for g in per[v]) > cl.ALLOWANCE + 1e-9],
            "S3_fail_levels": [k for k, v in canal.items() if v is not None and v < cl.CANAL_WALL - 1e-9]}


def skin_score(layout, kind):
    S = cl.skin(layout, kind)
    pn = list(cl.poses())
    per = {}
    for v in cl.VERTS:
        per[v] = {g: {p: min(S[(v, t)][p] for t in cl.TENDONS if cl.GROUP[t] == g) for p in pn} for g in ("back", "side", "front")}
    least = min(per[v][g][p] for v in per for g in per[v] for p in pn)
    where = min(((per[v][g][p], v, g, p) for v in per for g in per[v] for p in pn))
    upright = {v: min(per[v][g]["upright"] for g in per[v]) for v in per}
    anypose = {v: min(per[v][g][p] for g in per[v] for p in pn) for v in per}
    return {"least_gap_mm": least, "least_at": {"vertebra": where[1], "group": where[2], "pose": where[3]}, "upright_least_by_vertebra_mm": upright,
            "any_pose_least_by_vertebra_mm": anypose, "back_by_vertebra_and_pose_mm": {v: per[v]["back"] for v in per},
            "S2_pass": bool(least >= SKIN_BAR), "bar_mm": SKIN_BAR}


def load_score(cable, back, rho, side):
    c = CABLES[cable]
    o, an, pre = cs.solve(back, rho, side, mbl_n=c["mbl_n"], counts={"back": 2 * c["per_position"], "front": 2 * c["per_position"],
                                                                      "left": c["per_position"], "right": c["per_position"]})
    return {"preload_n": o["preload_n"], "peak_tension_n": o["peak_tension_n"], "cable_factor": o["cable_factor"], "cable_factor_min": o["cable_factor_min"],
            "standing_squeeze_n": o["squeeze"]["standing_largest_n"], "peak_pivot_load_n": o["squeeze"]["peak_largest_n"], "lowest_pivot_load_n": o["squeeze"]["lowest_n"],
            "S5_pass": bool(o["cable_factor_min"] >= cs.BAR), "bar": cs.BAR,
            "nod": {k: o["nod"][k] for k in ("pass", "gov_largest_deg", "walk_p95_unsealed_deg", "walk_p95_sealed_deg") if k in o["nod"]}}


def score(name, kind, cable, back, rho, side, front_ml=9.0, with_skin=True):
    L = cl.make_layout(kind, back, [rho * b for b in back], side, front_ml=front_ml)
    fe, lat = stiffness_kept(cable, back, rho, side)
    out = {"name": name, "kind": kind, "kind_what": cl.KINDS[kind]["what"], "cable": cable, "cable_data": CABLES[cable], "rho": rho,
           "levers_mm": {"back": back, "front": [rho * b for b in back], "side": side, "front_pair_half_spacing": front_ml},
           "geometry": geometry_score(L, kind), "stiffness_kept": {"forward_back": fe, "side": lat, "least_forward_back": min(fe), "least_side": min(lat)},
           "loads": load_score(cable, back, rho, side)}
    if with_skin:
        out["skin"] = skin_score(L, kind)
    return out


def best_join(name, kind, cable, allowance, rows, cap=ZIGZAG_MM):
    cands = joined(kind, allowance, rows, cap)
    adm = []
    table = []
    for c in cands:
        L = cl.make_layout(kind, c["back"], c["front"], c["side"], front_ml=c["front_ml"])
        g = geometry_score(L, kind)
        fe, lat = stiffness_kept(cable, c["back"], c["rho"], c["side"])
        ok = bool(g["worst_reach_mm"] <= allowance + 1e-9 and g["S3_pass"])
        table.append({"rho": c["rho"], "worst_reach_mm": g["worst_reach_mm"], "least_canal_gap_mm": g["least_canal_gap_mm"], "admissible": ok,
                      "least_forward_back_kept": min(fe)})
        if ok:
            adm.append((min(fe), -abs(c["rho"] - RHO_R3), c))
    if not adm:
        return None, table
    adm.sort(key=lambda x: (round(x[0], 6), x[1]))
    return adm[-1][2], table


def run():
    cl.check_meshes()
    rows = search_rows()
    b0, f0, s0 = base_levers()
    out = {"schema": "dg-013-layouts/1", "generated_by": "package/scripts/layouts.py", "levels": cl.MOVING, "vertebrae": cl.VERTS,
           "cables": CABLES, "candidates": {}, "ratio_tables": {}, "by_allowance": {}}
    for name, c in CAND.items():
        if c["levers"] == "r3":
            out["candidates"][name] = score(name, c["kind"], c["cable"], b0, RHO_R3, s0)
            continue
        j, table = best_join(name, c["kind"], c["cable"], 10.0, rows)
        out["ratio_tables"][name] = table
        if j is None:
            # no admissible ratio: report the search levers at 0.57 so the failure is on the page
            back = rows[(c["kind"], "back", 10.0, 9.0)]["lever_mm"]
            side = rows[(c["kind"], "side", 10.0, None)]["lever_mm"]
            fr = rows[(c["kind"], "front", 10.0, 9.0)]["lever_mm"]
            b = [min(bi, fi / RHO_R3) for bi, fi in zip(back, fr)]
            rec = score(name, c["kind"], c["cable"], b, RHO_R3, side)
            rec["no_admissible_ratio"] = True
            out["candidates"][name] = rec
        else:
            out["candidates"][name] = score(name, c["kind"], c["cable"], j["back"], j["rho"], j["side"], j["front_ml"])
            out["candidates"][name]["limits_mm"] = {"back_max": j["back_max"], "front_max": j["front_max"]}
            if name in ("ears4", "ears3"):
                out["zigzag_caps"] = out.get("zigzag_caps", {})
                out["zigzag_caps"][name] = {}
                for cap in (None, 0.0, 1.0, 2.0, 3.0):
                    jj, _ = best_join(name, c["kind"], c["cable"], 10.0, rows, cap)
                    if jj is None:
                        continue
                    fe, lat = stiffness_kept(c["cable"], jj["back"], jj["rho"], jj["side"])
                    out["zigzag_caps"][name]["none" if cap is None else f"{cap:g}"] = {"rho": jj["rho"], "back": jj["back"], "front": jj["front"], "side": jj["side"],
                                                                                    "front_ml": jj["front_ml"], "forward_back_kept": fe, "least_forward_back_kept": min(fe)}
        k = out["candidates"][name]
        print(name, "rho", k["rho"], "reach", round(k["geometry"]["worst_reach_mm"], 2), "canal", round(k["geometry"]["least_canal_gap_mm"], 2),
              "kept fe", [round(x, 2) for x in k["stiffness_kept"]["forward_back"]], "side", [round(x, 2) for x in k["stiffness_kept"]["side"]],
              "cable", round(k["loads"]["cable_factor_min"], 2), "skin", round(k["skin"]["least_gap_mm"], 1), flush=True)
    # the Disproven output for the printed boss, and what a larger allowance buys the ear layouts
    for name in ("print_in", "ears4"):
        c = CAND[name]
        out["by_allowance"][name] = {}
        for A in (10.0, 12.0, 14.0):
            j, _ = best_join(name, c["kind"], c["cable"], A, rows)
            if j is None:
                out["by_allowance"][name][f"{A:g}"] = None
                continue
            fe, lat = stiffness_kept(c["cable"], j["back"], j["rho"], j["side"])
            out["by_allowance"][name][f"{A:g}"] = {"rho": j["rho"], "back": j["back"], "side": j["side"], "forward_back_kept": fe, "side_kept": lat}
    cl.dump(cl.DATA / "layouts.json", out)


if __name__ == "__main__":
    run()
