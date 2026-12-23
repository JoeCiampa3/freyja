"""dg-006 wiring sheaf (ticket D4, scorer w1 to w4): passage, length change, flare, connector room and conflict with the twist options,
for joint families D_keyed, B and K, with the 12 mm reference sheaf [design] in a 14 mm bore.

Entry point: python sheaf.py [--out DIR]  ->  package/data/sheaf.json and package/data/sheaf_tables.md (deterministic).

Inputs (read only): package/data/levels.json (centre_passage, canal_projected, body heights, chord path), package/data/targets.json (ranges),
package/data/column.json (D's squash change, via the core_sleeve rows, if present), and twist.py's build() for the twist options.
Kinematics are twist.py's: rigid vertebrae rotating about their disc centres, S1 held, full ranges from targets.json.

Routes (guide points attached to the vertebrae, the cable straight between them):
- centre: mid-vertebra points and the disc centres. D and B pivot at the disc centre, so a rotation leaves every segment's length
  unchanged (the sheaf bends at the pivot): the change must be zero to rounding; D's squash change is added from column.json.
- canal: the canal points (twist.py, levels.json chord path) with mid-vertebra guides, ending at the sacral canal centre.
- anterior conduit (w4): disc centre + (anterior rim + boss allowance + conduit radius) along each level's ap.
- core variants (third pass, leadcheck): the squeeze runs through an aluminium tube in each printed vertebra (targets.json
  r2.leadcheck.core.tubes_mm, the first entry, 16 x 13 [design]); the sheaf passes the tube's 13 mm bore, the end plates bored to the
  tube's bore [design] (D_keyed_core) or the 14 mm dome and cup bore (B_custom_core). The print's wall to the canal is then
  (centre_passage clear diameter - tube OD) / 2, flagged under core.wall_flag_mm (T12 and L1 are the tightest).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import twist as tw

DATA = tw.DATA

S = {
    "sheaf_d_mm": 12.0,                          # [design] ticket D4 reference diameter
    "bore_d_mm": 14.0,                           # [design] targets r2.sheaf_hole_mm (sheaf + liner)
    "min_bend_per_d": 8.0,                       # [design] sheaf minimum bend radius 8 x d
    "wall_mm": 5.0,                              # [design] levels.json centre_passage wall
    "b_pivot_bore_mm": 12.0,                     # INA GE12-AW bore (hardware.md S21); the only axial pivot sourced with a 12 mm bore
    "b_pivot_width_mm": 13.0,                    # GE12-AW T (hardware.md S21)
    "k_centre_steel": "crown insert 18 mm at the disc centre (round 1 K2b): no centre passage",
    "connector_d_mm": 10.0,                      # [design] inline connector envelope (no sourced connector sizes: hardware.md section 6)
    "connector_l_mm": 25.0,                      # [design]
    "conduit_d_mm": 16.0,                        # [design] 12 mm sheaf + 2 mm wall
    "front_boss_allowance_mm": 10.0,             # memo 115's 10 mm allowance outside the bone (targets r2.front_boss_max_mm)
    "loop_r_per_d": 8.0,                         # [design] service loop radius 8 x d
    "allowance_l": {"thorax": 0.926, "abdomen": 0.620},   # docs/levers.md, memo 115 (spine column route allowance, 10 mm)
    "canal_shaft_od_mm": {"cardan": 15.7, "middle_shaft": 8.0, "flex_shaft_casing": 13.5},   # twist.py C: US10 OD, middle shaft, FDS9 + casing
}
VERTS = ["T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]


def poses(rg, twist_on=True):
    L = tw.MOVING
    out = [("forward", tw.full_pose(rg, L, fwd=1.0)), ("back", tw.full_pose(rg, L, fwd=-1.0)), ("side", tw.full_pose(rg, L, side=1.0)),
           ("forward + side", tw.full_pose(rg, L, fwd=1.0, side=1.0)), ("back + side", tw.full_pose(rg, L, fwd=-1.0, side=1.0))]
    if twist_on:
        out += [("twist", tw.full_pose(rg, L, twist=1.0)), ("forward + side + twist", tw.full_pose(rg, L, fwd=1.0, side=1.0, twist=1.0))]
    return out


def length_changes(geo, rg, kind, ap_offset=0.0):
    V0 = tw.pose(geo, {})
    L0 = tw.path_length(geo, V0, kind, ap_offset)
    ch = {label: tw.path_length(geo, tw.pose(geo, ang), kind, ap_offset) - L0 for label, ang in poses(rg)}
    return {"length_neutral_mm": L0, "change_mm": ch, "range_mm": max(ch.values()) - min(min(ch.values()), 0.0)}


def flare(R, angle):
    return R * math.sin(angle), R * (1 - math.cos(angle))


def per_level_bend(geo, rg):
    R = S["min_bend_per_d"] * S["sheaf_d_mm"]
    rows = []
    for i, n_ in enumerate(tw.MOVING):
        r = rg[n_]
        comb = math.hypot(max(r["flex"], r["ext"]), r["side"])
        th = tw.rad(comb)
        t = geo.disc_t(n_)
        fl_len, fl_depth = flare(R, th / 2)          # each side of the pivot takes half the level's angle
        mouth = S["bore_d_mm"] + 2 * fl_depth
        up = VERTS[i]                                       # MOVING[i] lies between VERTS[i] and VERTS[i + 1] (S1 below L5/S1)
        lo = VERTS[i + 1] if i + 1 < len(VERTS) else None
        caps = [geo.vert[v]["centre_passage"]["max_diameter_mm"] for v in (up, lo) if v and v in geo.vert]
        halves = [geo.vert[v]["body_height_mm"] / 2 for v in (up, lo) if v and v in geo.vert]
        rows.append({"level": n_, "combined_angle_deg": comb, "disc_space_mm": t, "radius_if_bent_over_disc_mm": t / th if th else None,
                     "flare_length_each_side_mm": fl_len, "flare_depth_mm": fl_depth, "mouth_diameter_mm": mouth,
                     "passage_max_mm_up_down": caps, "flare_fits_passage": all(mouth <= c for c in caps),
                     "half_body_height_mm": halves, "flare_fits_length": all(fl_len <= h for h in halves)})
    return rows


def passages(geo):
    centre = {v: geo.vert[v]["centre_passage"]["max_diameter_mm"] for v in VERTS}
    centre["block T8"] = geo.vert["T8"]["centre_passage"]["max_diameter_mm"]
    canal_proj = {v: (geo.vert[v].get("canal_projected") or {}).get("inscribed_diameter_mm") for v in VERTS}
    canal_lvl = {n_: min(geo.raw[n_]["canal_level"]["upper"]["section"]["inscribed_diameter_mm"],
                         geo.raw[n_]["canal_level"]["lower"]["section"]["inscribed_diameter_mm"]) for n_ in tw.MOVING}
    sac = geo.sacrum.get("canal", {}).get("inscribed_diameter_mm")
    fams = {}
    for fam, joint in (("D_keyed", S["bore_d_mm"]), ("B", S["b_pivot_bore_mm"]), ("K", 0.0)):
        vals = {**{v: centre[v] for v in VERTS}, **{f"joint {n_}": joint for n_ in tw.MOVING}}
        low = min(vals.values())
        ties = sorted(k for k, x in vals.items() if x == low)
        tight = ties[0] if len(ties) == 1 else ("every joint" if all(k.startswith("joint") for k in ties) and len(ties) == len(tw.MOVING) else ", ".join(ties))
        vals[tight] = low
        fams[fam] = {"centre_route_mm": vals[tight], "centre_tightest": tight,
                     "centre_route_fits_12mm": vals[tight] >= S["sheaf_d_mm"],
                     "centre_route_fits_14mm_bore": vals[tight] >= S["bore_d_mm"],
                     "radial_clearance_at_tightest_mm": (vals[tight] - S["sheaf_d_mm"]) / 2}
    lc = ((tw.load(DATA / "targets.json").get("r2") or {}).get("leadcheck") or {})
    core = lc.get("core")
    if core:
        od, idd = (float(x) for x in core["tubes_mm"][0])
        flag = float(core["wall_flag_mm"])
        piv_bore = float((lc.get("pivot_custom") or {}).get("bore_mm", 14.0))
        walls = {v: (geo.vert[v]["centre_passage"]["clear_diameter_mm"] - od) / 2 for v in VERTS[1:]}
        for fam, joint in (("D_keyed_core", idd), ("B_custom_core", piv_bore)):
            vals = {**{f"tube {v}": idd for v in VERTS[1:]}, **{f"joint {n_}": joint for n_ in tw.MOVING}}
            low = min(vals.values())
            fams[fam] = {"centre_route_mm": low, "centre_tightest": "every tube bore" if low == idd else "every joint",
                         "centre_route_fits_12mm": low >= S["sheaf_d_mm"], "centre_route_fits_14mm_bore": low >= S["bore_d_mm"],
                         "radial_clearance_at_tightest_mm": (low - S["sheaf_d_mm"]) / 2, "tube_mm": [od, idd],
                         "print_wall_to_canal_mm": walls, "walls_under_flag": [v for v in VERTS[1:] if walls[v] < flag],
                         "wall_T12_mm": walls["T12"], "wall_L1_mm": walls["L1"], "wall_flag_mm": flag,
                         "note": "no liner fits inside a 13 mm bore with a 12 mm sheaf (0.5 mm radial): the tube bore is the liner; deburr and chamfer the tube mouths"}
    cv = {**canal_proj, "sacrum": sac}
    ct = min(cv, key=lambda k: (cv[k], k))
    return {"centre_by_vertebra_mm": centre, "canal_projected_by_vertebra_mm": canal_proj, "canal_by_level_section_mm": canal_lvl,
            "sacral_canal_mm": sac, "canal_route_mm": cv[ct], "canal_tightest": ct, "canal_fits_12mm": cv[ct] >= S["sheaf_d_mm"],
            "families": fams}


def s1_exit(geo):
    cp = geo.sacrum.get("centre_passage", {})
    n = np.array(geo.sacrum.get("normal", [0.449, 0.894, 0.0]))
    tilt_from_vertical = math.degrees(math.acos(abs(n[1]) / np.linalg.norm(n)))
    R = S["min_bend_per_d"] * S["sheaf_d_mm"]
    return {"bone_span_on_disc_normal_mm": cp.get("bone_span_mm"), "straight_bore_max_mm": cp.get("max_diameter_mm"),
            "exit": "straight on along the L5/S1 disc normal: the line leaves S1's front face after its bone span, so the sheaf exits "
                    "forward into the pelvis with no bend inside the bone",
            "disc_normal_from_vertical_deg": tilt_from_vertical,
            "turn_to_horizontal_forward_deg": 90 - tilt_from_vertical, "turn_to_vertical_down_deg": tilt_from_vertical,
            "min_bend_radius_mm": R,
            "arc_to_horizontal_mm": R * math.radians(90 - tilt_from_vertical),
            "arc_to_vertical_mm": R * math.radians(tilt_from_vertical),
            "bend_inside_16mm_of_bone_radius_mm": {"to horizontal": 16.0 / math.sin(math.radians(90 - tilt_from_vertical))}}


def connector_room(geo, bend_rows):
    out = []
    fl = {r["level"]: r["flare_length_each_side_mm"] for r in bend_rows}
    for i, v in enumerate(VERTS):
        above = tw.MOVING[i - 1] if i > 0 else None         # T9's upper end is inside the block (no moving level above it)
        below = tw.MOVING[i]
        h = geo.vert[v]["body_height_mm"]
        free = h - (fl[above] if above else 0.0) - fl[below]
        d = geo.vert[v]["centre_passage"]["max_diameter_mm"]
        cproj = (geo.vert[v].get("canal_projected") or {}).get("inscribed_diameter_mm")
        out.append({"vertebra": v, "body_height_mm": h, "straight_length_between_flares_mm": free, "centre_passage_mm": d,
                    "centre_fits_connector": free >= S["connector_l_mm"] and d >= S["connector_d_mm"],
                    "body_height_fits_connector_ignoring_flares": h >= S["connector_l_mm"],
                    "canal_projected_mm": cproj, "canal_fits_connector": h >= S["connector_l_mm"] and cproj >= S["connector_d_mm"]})
    return out


def conflicts(twd):
    out = {}
    opts = twd["options"]
    canal_users = {"cardan_junction": "cardan", "cardan_junction_t12l1": "cardan", "torque_shaft_full": "cardan chain or flexible shaft"}
    for k, o in opts.items():
        per = o["likeness"]["per_level_deg"]
        uses_canal = k in canal_users
        row = {"twist_mechanism_in_canal": uses_canal, "sheaf_twist_per_level_deg": per,
               "largest_sheaf_twist_at_one_level_deg": max(per.values()) if per else 0.0}
        if o.get("likeness", {}).get("base_joint_deg"):
            row["sheaf_twist_at_base_joint_deg"] = o["likeness"]["base_joint_deg"]
        row["D_keyed"] = "centre route free" if not k.startswith("single_joint") else "centre route passes the thrust stack's 25 mm bore"
        row["B"] = "centre route free (12 mm pivot bore, zero clearance)"
        row["K"] = ("canal shared with the twist shaft: no room (shaft or joint OD 8 to 15.7 mm in a 10.7 to 12.8 mm projected canal)"
                    if uses_canal else "canal only: tightest projected canal below the sheaf (see w1)")
        out[k] = row
    return out


def conduit(geo, rg):
    off = {n_: geo.raw[n_]["local"]["anterior_rim_ap_mm"] + S["front_boss_allowance_mm"] + S["conduit_d_mm"] / 2 for n_ in tw.ORDER}
    lc = length_changes(geo, rg, "offset", off)
    V0 = tw.pose(geo, {})
    pts = [tw.apply(V0, i, p) for p, i in tw.route_points(geo, "offset", off)]
    seg = [float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:])]
    # guide points: T9 mid, T10 mid, T11, T12, L1, ... ; thorax down to halfway between T12 and L1 mids
    thorax = sum(seg[:3]) + seg[3] / 2
    total = sum(seg)
    area = math.pi * (S["conduit_d_mm"] / 2) ** 2
    R = S["loop_r_per_d"] * S["sheaf_d_mm"]
    D = S["conduit_d_mm"]
    dl = lc["range_mm"]
    loop = (2 * R + D) * (R + D / 2 + dl / 2) * D
    bobbin = math.pi * (R + D / 2) ** 2 * D
    vol = {"conduit_thorax_cm3": area * thorax / 1000, "conduit_abdomen_cm3": area * (total - thorax) / 1000,
           "conduit_total_cm3": area * total / 1000, "service_loop_cm3": loop / 1000, "sprung_bobbin_cm3": bobbin / 1000}
    frac = {"conduit_thorax_of_thorax_allowance": vol["conduit_thorax_cm3"] / (S["allowance_l"]["thorax"] * 1000),
            "conduit_abdomen_of_abdomen_allowance": vol["conduit_abdomen_cm3"] / (S["allowance_l"]["abdomen"] * 1000),
            "loop_of_thorax_allowance": vol["service_loop_cm3"] / (S["allowance_l"]["thorax"] * 1000),
            "loop_of_abdomen_allowance": vol["service_loop_cm3"] / (S["allowance_l"]["abdomen"] * 1000)}
    return {"ap_offset_mm": off, "length_mm": total, "thorax_length_mm": thorax, "length_change": lc, "volumes": vol, "fractions": frac,
            "note": "conduit ahead of the front tendon bosses; the slack it must store is its own length change over the full range; "
                    "the loop is a planar U of bend radius 8 d whose legs absorb half the change each [design]; the bobbin is a spool of that radius"}


def d_squash(col):
    v = (col.get("variants") or {}).get("D matched, free-slip faces, least squash") or {}
    rows = v.get("core_sleeve") or []
    pre = ((v.get("design") or {}).get("preload") or {}).get("front")
    row = next((r for r in rows if r.get("front") == pre), rows[0] if rows else None)
    if not row:
        return None
    return {k: row.get(k) for k in sorted(row) if "squash" in k or k in ("front", "side")}


def build():
    tg = tw.load(DATA / "targets.json")
    geo = tw.Geo()
    rg = tw.ranges(tg)
    col = tw.load(DATA / "column.json") if (DATA / "column.json").exists() else {}
    twd = tw.build()
    bend = per_level_bend(geo, rg)
    out = {"schema": "dg-006-sheaf/1", "generated_by": "experiments/dg-006-spine-column-r2/package/scripts/sheaf.py", "constants": S,
           "w1": passages(geo), "s1_exit": s1_exit(geo),
           "w2": {"centre": length_changes(geo, rg, "centre"), "canal": length_changes(geo, rg, "canal"),
                  "d_squash_change_mm": d_squash(col), "per_level_bend": bend},
           "connector_room": connector_room(geo, bend), "w3": conflicts(twd), "w4": conduit(geo, rg)}
    return tw.rnd(out)


def f1(x, n=1):
    return tw.f1(x, n)


def tables(d):
    L = ["# dg-006 wiring sheaf: tables", "",
         "Written by `package/scripts/sheaf.py` (no hand editing). Sheaf 12 mm [design], bore 14 mm, minimum bend radius 8 d = 96 mm [design], "
         "passages keep a 5 mm wall [design]. mm unless stated.", ""]
    w1 = d["w1"]
    L.append("## w1: passage from the pelvis end into the block")
    L.append("")
    rows = [[v, f1(w1["centre_by_vertebra_mm"][v]), f1(w1["canal_projected_by_vertebra_mm"][v])] for v in VERTS]
    rows.append(["block T8", f1(w1["centre_by_vertebra_mm"]["block T8"]), "-"])
    rows.append(["sacrum", "no straight bore", f1(w1["sacral_canal_mm"])])
    L += tw.table(["Vertebra", "Centre passage (5 mm wall)", "Canal, projected inscribed"], rows)
    rows = [[f, f1(x["centre_route_mm"]), x["centre_tightest"], "yes" if x["centre_route_fits_12mm"] else "no", "yes" if x["centre_route_fits_14mm_bore"] else "no",
             f1(x["radial_clearance_at_tightest_mm"], 2)] for f, x in w1["families"].items()]
    L += tw.table(["Family", "Centre route", "Tightest", "Passes 12 mm", "Passes 14 mm bore", "Radial clearance for the sheaf"], rows)
    cores = {f: x for f, x in w1["families"].items() if "tube_mm" in x}
    if cores:
        x0 = next(iter(cores.values()))
        L.append(f"Core variants: tube {f1(x0['tube_mm'][0], 0)} x {f1(x0['tube_mm'][1], 0)} mm; print wall to the canal (mm): " +
                 ", ".join(f"{v} {f1(w, 2)}" for v, w in x0["print_wall_to_canal_mm"].items()) +
                 f"; under {f1(x0['wall_flag_mm'], 0)} mm: {', '.join(x0['walls_under_flag']) or 'none'}. {x0['note']}.")
        L.append("")
    L.append(f"Canal route: {f1(w1['canal_route_mm'])} mm at {w1['canal_tightest']} (passes 12 mm: {w1['canal_fits_12mm']}). "
             f"Level canals (section, smaller of upper and lower): " + ", ".join(f"{k} {f1(v)}" for k, v in w1["canal_by_level_section_mm"].items()) + ".")
    s1 = d["s1_exit"]
    L.append("")
    L.append(f"S1: {s1['bone_span_on_disc_normal_mm']} mm of bone on the disc normal, no straight bore (max {s1['straight_bore_max_mm']}). {s1['exit']}. "
             f"The disc normal is {f1(s1['disc_normal_from_vertical_deg'])} deg from vertical; at R {f1(s1['min_bend_radius_mm'], 0)} the turn to horizontal-forward "
             f"takes a {f1(s1['arc_to_horizontal_mm'])} mm arc, the turn to straight down {f1(s1['arc_to_vertical_mm'])} mm, both outside the bone; turning to "
             f"horizontal inside the 16 mm of bone would need R {f1(s1['bend_inside_16mm_of_bone_radius_mm']['to horizontal'])}.")
    L.append("")
    L.append("## w2: length change over the full range (T9 block to the sacrum)")
    L.append("")
    w2 = d["w2"]
    labels = list(w2["canal"]["change_mm"].keys())
    rows = [[r_, f1(w2[r_]["length_neutral_mm"])] + [f1(w2[r_]["change_mm"][k], 3) for k in labels] for r_ in ("centre", "canal")]
    rows.append(["anterior conduit (K)", f1(d["w4"]["length_change"]["length_neutral_mm"])] + [f1(d["w4"]["length_change"]["change_mm"][k], 3) for k in labels])
    L += tw.table(["Route", "Length"] + labels, rows)
    L.append(f"D's squash change at the design preload (column.json core_sleeve): {json.dumps(w2['d_squash_change_mm'], sort_keys=True)}.")
    L.append("")
    L.append("### Bend each level imposes on the sheaf, and the bore flare (R 96 mm, half the angle each side of the pivot)")
    L.append("")
    rows = [[r_["level"], f1(r_["combined_angle_deg"]), f1(r_["disc_space_mm"]), f1(r_["radius_if_bent_over_disc_mm"]), f1(r_["flare_length_each_side_mm"]),
             f1(r_["flare_depth_mm"], 2), f1(r_["mouth_diameter_mm"], 2), " / ".join(f1(c) for c in r_["passage_max_mm_up_down"]),
             "yes" if r_["flare_fits_passage"] else "no", " / ".join(f1(h) for h in r_["half_body_height_mm"]), "yes" if r_["flare_fits_length"] else "no"]
            for r_ in w2["per_level_bend"]]
    L += tw.table(["Level", "Combined angle", "Disc space", "R if bent over the disc", "Flare length each side", "Flare depth", "Mouth d", "Passage above / below",
                   "Fits", "Half body heights", "Flare length fits"], rows)
    L.append("## Connector room inside each vertebra (10 x 25 mm [design])")
    L.append("")
    rows = [[c["vertebra"], f1(c["body_height_mm"]), f1(c["straight_length_between_flares_mm"]), f1(c["centre_passage_mm"]),
             "yes" if c["centre_fits_connector"] else "no", "yes" if c["body_height_fits_connector_ignoring_flares"] else "no", f1(c["canal_projected_mm"]),
             "yes" if c["canal_fits_connector"] else "no"] for c in d["connector_room"]]
    L += tw.table(["Vertebra", "Body height", "Straight between flares", "Centre passage", "Centre fits", "Height fits (no flares)", "Canal", "Canal fits"], rows)
    L.append("## w3: conflict with the twist options")
    L.append("")
    rows = [[k, "yes" if r_["twist_mechanism_in_canal"] else "no", f1(r_["largest_sheaf_twist_at_one_level_deg"]),
             f1(r_.get("sheaf_twist_at_base_joint_deg")), r_["D_keyed"], r_["K"]] for k, r_ in d["w3"].items()]
    L += tw.table(["Twist option", "Mechanism in the canal", "Largest sheaf twist at one level", "At the base joint", "D_keyed / B", "K"], rows)
    w4 = d["w4"]
    v, fr = w4["volumes"], w4["fractions"]
    L.append("## w4: volume moved out of the spine (K, or any family whose passage fails)")
    L.append("")
    L.append(f"Anterior conduit 16 mm: length {f1(w4['length_mm'])} mm ({f1(w4['thorax_length_mm'])} in the thorax), {f1(v['conduit_total_cm3'])} cm3 "
             f"({f1(v['conduit_thorax_cm3'])} thorax = {f1(100 * fr['conduit_thorax_of_thorax_allowance'], 1)} % of 0.926 l; {f1(v['conduit_abdomen_cm3'])} abdomen = "
             f"{f1(100 * fr['conduit_abdomen_of_abdomen_allowance'], 1)} % of 0.620 l). Its length change range {f1(w4['length_change']['range_mm'], 1)} mm needs a service "
             f"loop of {f1(v['service_loop_cm3'])} cm3 ({f1(100 * fr['loop_of_thorax_allowance'], 0)} % of the thorax allowance, {f1(100 * fr['loop_of_abdomen_allowance'], 0)} % "
             f"of the abdomen's) or a sprung bobbin of {f1(v['sprung_bobbin_cm3'])} cm3.")
    return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DATA))
    a = ap.parse_args()
    d = build()
    outd = Path(a.out)
    (outd / "sheaf.json").write_text(json.dumps(d, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    (outd / "sheaf_tables.md").write_text(tables(d), encoding="utf-8", newline="\n")
    print("wrote", outd / "sheaf.json")


if __name__ == "__main__":
    main()
