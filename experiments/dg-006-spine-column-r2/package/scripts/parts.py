"""dg-006 ticket D7: mass, part count and distinct-part count per joint family, from data-driven parts lists.

Entry point: python parts.py [--out DIR]  ->  DIR/parts.json and DIR/parts_tables.md (default package/data; deterministic: sorted keys,
rounded floats, no timestamps).

Inputs, read at run time (never written): package/data/column.json (design variant per family: disc sizes, cable counts that pass the
factor on break, preload), package/data/levels.json (vertebra bone volumes and body heights) and targets.json through spinelib.

RULES
 1. Each family is a list of rows: name, count (per level x levels, per vertebra x vertebrae, or per column), kinds (distinct designs in the
    row), unit mass (sourced, or a formula on [design] dimensions and the densities below), made or bought, process, indicative unit price
    where package/sources/hardware.md gives one (else null).
 2. Totals: mass, part count, distinct kinds, priced bought cost per currency (no conversion: rates are not sourced), the number of bought
    rows with no price, custom-part count by process. Twist mechanisms and the K family's outside wiring conduit are add-ons, not in the
    family totals.
 3. Cable counts per group: targets.json r2.cables, raised to column.json's passing_option (single-axis sizing of the design mode) where a
    group fails the factor on break. Cable length: column.json constants.tendon_length_mm (column plus drive run).
 4. Printed vertebrae (the lower vertebra of each moving level but the last, T10..L5 at first level T9/10): levels.json bone volume at the
    PETG density and 100 % infill [design, round 1], less the centre bore (sheaf hole x body height) for D and B, less the pivot's
    envelope for B (one per vertebra [design]). K keeps the solid volume (round 1).
 5. Round 1's K2b (claim C25): 175 parts, 29 kinds, 0.85 kg, which included the twist shaft (3 parts, 2 kinds), a spring loop and a 150 g
    allowance for springs, tubes, straps, pads and the shaft [design]. The comparison is given both against the family total and against
    the family plus the Cardan shaft add-on.
 6. Core variants (third pass, from leadcheck.json `carried`, only if that file exists): D_keyed_core and B_custom_core. The squeeze runs
    plate -> aluminium tube -> plate: one tube per printed vertebra (masses from leadcheck's core_tubes), two milled 6061 end plates per
    level (core_plates plate_mass_g). The printed vertebra's bore is the tube's outside diameter. D_keyed_core: the end plates ARE the
    keyed disc rings (no separate printed or aluminium rings; the keys are milled into the plate), screws and inserts kept to locate the
    plate on the print [design]. B_custom_core: an aluminium dome milled on the upper plate and a POM cup on the lower (one design per
    level each), the cast urethane ring, no catalogue pivot, washers, stud or retaining ring. Dome: spherical cap of radius r_p up to the
    rim radius, less the 14 mm bore; cup: a disc of radius r_rim + lip, thickness cup_t + cap height, less the cap and the bore
    (leadcheck job 5 geometry). Cable counts: targets.json r2.cables (the carried columns' cable factors are in leadcheck.json).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA = PKG / "data"
sys.path.insert(0, str(HERE))
import spinelib as sl  # noqa: E402  (read-only: levels(), targets())

# ================================================================================================================ constants
C = {
    "rho_pu_g_cm3": {"value": 1.2, "src": "round 1 (dg-005 candidates/claims: urethane 1.2 g/cm3) [carried]"},
    "rho_steel_g_cm3": {"value": 7.8, "src": "[design] dispatch (steel and 17-4 PH)"},
    "rho_al_g_cm3": {"value": 2.7, "src": "[design] dispatch"},
    "rho_petg_g_cm3": {"value": 1.25, "src": "round 1 targets print.density_g_cm3 (levels.py mass_if_solid_g at 1.25)"},
    "rho_ptfe_g_cm3": {"value": 2.2, "src": "[design] PTFE liner density, unsourced (recalled)"},
    "infill": {"value": 1.0, "src": "[design] 100 % infill as round 1"},
    "cable_kg_per_m_4mm": {"value": 0.061, "src": "materials.md W1 (4 mm 7x19 galvanized, 0.061 kg/m); stainless assumed the same; other diameters scale with d^2"},
    "sheaf_hole_mm": {"value": 14.0, "src": "fallback: targets.json r2.sheaf_hole_mm [design] (12 mm sheaf plus liner)"},
    "ring_thickness_mm": {"value": 2.0, "src": "[design] dispatch: end ring 2 mm (printed or milled aluminium)"},
    "ring_screws_per_ring": {"value": 4, "src": "[design] dispatch: 4 M3 screws into heat-set inserts per ring"},
    "m3_screw_g": {"value": 0.6, "src": "[design] M3 x 10 steel socket head, unsourced"},
    "m3_insert_g": {"value": 0.4, "src": "[design] M3 brass heat-set insert, unsourced"},
    "centre_liner": {"value": {"id_mm": 14.0, "od_mm": 16.0, "extra_mm": 4.0}, "src": "[design] PTFE tube around the sheaf through each disc cartridge, disc thickness + 4 mm"},
    "tube_liner": {"value": {"id_mm": 4.5, "od_mm": 6.0}, "src": "[design] PTFE liner for a 4 mm cable; length = the vertebra's bone height (pitch less disc space)"},
    "adjuster_g": {"value": 8.0, "src": "[design] M6 threaded swage stud for 4 mm cable, unsourced"},
    "locknut_g": {"value": 2.0, "src": "[design] M6 nyloc nut, unsourced"},
    "strap_g": {"value": 1.5, "src": "[design] strap with crimp, unsourced (round 1 allowance)"},
    "stop_screw_g": {"value": 2.0, "src": "[design] M4 x 16 screw, unsourced"},
    "stop_pad_g": {"value": 0.5, "src": "[design] cast urethane pad"},
    "facet_pad_g": {"value": 0.3, "src": "[design] cast urethane pad"},
    "facet_pads": {"value": 36, "src": "[design] dispatch: only at twist-limited faces, 36 as round 1"},
    "pivot_default": {"value": {"name": "INA GE12-AW", "mass_g": 72.0, "D_mm": 35.0, "T_mm": 13.0, "price": None},
                      "src": "hardware.md 1b S21 (d 12, D 35, T 13, 72 g; price not given)"},
    "pivot_washer": {"value": {"od_mm": 35.0, "id_mm": 12.5, "t_mm": 2.0}, "src": "[design] hardened washer each side, matching the pivot's D"},
    "pivot_stud": {"value": {"od_mm": 12.0, "id_mm": 10.0, "length_mm": 23.0}, "src": "[design] hollow stud through the 12 mm bore: pivot T 13 + 2 washers + 6 mm"},
    "retaining_ring_g": {"value": 0.5, "src": "[design] DIN 471 12 mm ring, unsourced (hardware.md 4 lists 15 to 20 mm only)"},
    "pu_ring_area_fraction": {"value": 0.5, "src": "[design] urethane ring around the pivot: half the level footprint, disc-space thick"},
    "crown": {"value": {"insert_mm": 18.0, "insert_t_mm": 6.0, "flange_mm": 24.0, "flange_t_mm": 2.0},
              "src": "round 1 INSERT 18 mm, 6 mm thick [design]; FLANGE 24 mm (dispatch), flange 2 mm thick [design]; same for crown and plate"},
    "grease_cover_g": {"value": 2.0, "src": "[design] loose rubber boot per level, unsourced"},
    "take_up": {"value": [["idler pulley", 12.0], ["spring", 6.0], ["axle screw", 3.0], ["bracket (printed)", 8.0]],
                "src": "[design] one sprung take-up idler set (column.json K mismatch.sprung_take_up), masses unsourced"},
    "conduit": {"value": {"d_mm": 16.0, "length_mm": 300.0, "kg_per_m": 0.03}, "src": "[design] dispatch (16 mm conduit, about 300 mm); 30 g/m unsourced"},
    "ruland_us10": {"value": {"od_mm": 15.7, "l_mm": 57.2, "fill": 0.5, "price": {"value": 161.99, "currency": "USD"}},
                    "src": "hardware.md 2 S32/S33 (OD 15.7, L 57.2; USD 161.99 Zoro); fill 0.5 [design]"},
    "twist_shaft": {"value": {"d_mm": 8.0, "l_mm": 150.0}, "src": "[design] telescoping shaft with slider, steel"},
    "axk2542": {"value": {"price": {"value": 4.31, "currency": "GBP"}, "id_mm": 25.0, "od_mm": 42.0, "t_mm": 2.0, "fill": 0.5},
                "src": "hardware.md 3 S43 (25 x 42, race width 2 mm, GBP 4.31); fill 0.5 [design]"},
    "as2542": {"value": {"t_mm": 1.0}, "src": "hardware.md 3 (washer thickness recalled, unsourced: 1 mm); price unsourced"},
    "twist_retainer": {"value": {"od_mm": 50.0, "id_mm": 25.0, "t_mm": 4.0}, "src": "[design] milled aluminium retainer"},
    "flex_shaft_g": {"value": 40.0, "src": "[design] flexible shaft, unsourced"},
    "skf61806": {"value": {"id_mm": 30.0, "od_mm": 42.0, "b_mm": 7.0, "fill": 0.6, "price": {"value": 28.16, "currency": "GBP"}},
                 "src": "hardware.md 3 S42 (30 x 42 x 7, GBP 28.16); fill 0.6 [design]. Not the base-yaw bearing: kept for the record only"},
    "mcmaster2010n12": {"value": {"id_mm": 20.0, "od_mm": 70.0, "b_mm": 12.0, "fill": 0.6, "price": None},
                        "src": "hardware.md 3 S45 (McMaster high-load face-mount crossed-roller 2010N12, 20 x 70 x 12, 1700 / 1850 lbf, 8.2 kN; "
                               "price not shown, unsourced; moment rating unsourced); fill 0.6 [design]. The bearing twist.py's base_yaw loads "
                               "(142.7 N m bend, 65.6 N m side, 288 N axial) are stated against"},
    "rho_pom_g_cm3": {"value": 1.41, "src": "POM density, recalled, unsourced"},
    "round1_k2b": {"value": {"parts": 175, "kinds": 29, "mass_kg": 0.85, "twist_shaft_parts": 3, "twist_shaft_kinds": 2, "allowance_g": 150.0},
                   "src": "dg-005 claims.md C25; candidates.py parts/distinct/mass"},
}


def cv(k):
    return C[k]["value"]


def rnd(o, n=4):
    if isinstance(o, float):
        if o == 0:
            return 0.0
        return float(f"{o:.{n}g}") if abs(o) < 1e4 else round(o, 1)
    if isinstance(o, dict):
        return {str(k): rnd(v, n) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [rnd(v, n) for v in o]
    return o


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def vol_cyl(d, h):
    return math.pi / 4 * d * d * h


def vol_ann(od, idd, h):
    return math.pi / 4 * (od * od - idd * idd) * h


def g_of(vol_mm3, rho):
    return vol_mm3 * rho / 1000.0


# ================================================================================================================ inputs

def family_of(name, v):
    return v.get("family") or name.split()[0]


def pick_primary(variants):
    out = {}
    names = sorted(variants)
    rules = {"D": ["keyed", "D matched, free-slip", "D matched", "D"], "B": ["B matched", "B"], "K": ["K"]}
    for f, prefs in rules.items():
        cands = [n for n in names if family_of(n, variants[n]) == f and variants[n].get("feasible", True) and "design" in variants[n]]
        for p in prefs:
            hit = [n for n in cands if p in n]
            if hit:
                out[f] = hit[0]
                break
    return out


def cable_plan(v):
    """Cables per group: targets.json r2.cables, raised to column.json's passing_option where a group fails (single-axis sizing)."""
    spec = sl.targets()["r2"]["cables"]
    plan = {g: {"count": int(spec[g]["count"]), "d_mm": float(spec[g]["d_mm"]), "src": "targets.json r2.cables"} for g in ("back", "front", "side")}
    try:
        cab = v["sizing"][v["design"]["from"]]["cables"]
    except (KeyError, TypeError):
        return plan
    for g, key in (("back", "back"), ("front", "front"), ("side", "left")):
        po = (cab.get(key) or {}).get("passing_option")
        if po:
            plan[g] = {"count": int(po["count"]), "d_mm": float(po["d_mm"]), "src": f"column.json sizing passing_option ({key})"}
    return plan


def catalogue_pivot(v):
    """A best-fitting catalogue pivot named in column.json, if the column worker adds one; else the default."""
    for k in ("catalogue_pivot", "pivot_part", "best_pivot", "pivot_choice"):
        p = v.get(k) or (v.get("design") or {}).get(k)
        if isinstance(p, dict) and p.get("name"):
            d = dict(cv("pivot_default"))
            d.update({kk: p[kk] for kk in ("name", "mass_g", "D_mm", "T_mm", "price") if kk in p})
            return d, f"column.json {k}"
        if isinstance(p, str):
            d = dict(cv("pivot_default"))
            d["name"] = p
            return d, f"column.json {k} (name only; mass and envelope from the default)"
    return dict(cv("pivot_default")), "default (column.json names no catalogue pivot)"


# ================================================================================================================ rows

def row(name, count, kinds, unit_g, made, process, price=None, note="", src=""):
    return {"name": name, "count": int(count), "kinds": int(kinds), "unit_mass_g": float(unit_g), "mass_g": float(unit_g) * int(count),
            "made_or_bought": made, "process": process, "unit_price": price, "note": note, "src": src}


def common_rows(lvls, verts, col, v, bore, pocket_mm3, pocket_note):
    n = len(lvls)
    nv = n - 1
    rows = []
    rho = cv("rho_petg_g_cm3") * cv("infill")
    vmass = []
    pk = pocket_mm3 if isinstance(pocket_mm3, list) else [float(pocket_mm3)] * n
    for k, lv in enumerate(lvls[1:], start=1):                       # the upper vertebra of every level below the first (round 1's rule)
        vt = verts[lv["level"].split("/")[0]]                        # lower vertebra of level k-1 and upper of level k: half of each pocket
        vol = vt["bone_volume_mm3"] - (vol_cyl(bore, vt["body_height_mm"]) if bore else 0.0) - 0.5 * (pk[k - 1] + pk[k])
        vmass.append(g_of(vol, rho))
    rows.append(row("printed vertebrae " + "..".join([lvls[1]["level"].split("/")[0], lvls[-1]["level"].split("/")[0]]), nv, nv, sum(vmass) / nv, "made", "printed",
                    note=f"mean of {nv}; " + ("solid" if not bore else f"less a {bore:g} mm bore over the body height") + (f"; {pocket_note}" if pocket_note else ""),
                    src="levels.json bone_volume_mm3, body_height_mm"))
    plan = cable_plan(v)
    L = col["constants"]["tendon_length_mm"] / 1000.0
    for g, lab in (("back", "back"), ("front", "front"), ("side", "side (left + right)")):
        p = plan[g]
        cnt = p["count"] * (2 if g == "side" else 1)
        kgm = cv("cable_kg_per_m_4mm") * (p["d_mm"] / 4.0) ** 2
        rows.append(row(f"tendon {lab}, {p['d_mm']:g} mm 7x19", cnt, 0, kgm * L * 1000, "bought", "bought (cut to length)",
                        note=f"{L * 1000:.1f} mm each; {p['src']}", src="materials.md W1 mass per metre"))
    ncab = sum(plan[g]["count"] * (2 if g == "side" else 1) for g in plan)
    dset = sorted({plan[g]["d_mm"] for g in plan})
    rows[-1]["kinds"] = len(dset)                                     # one cable stock per diameter
    rows.append(row("threaded tension adjuster (swage stud)", ncab, 1, cv("adjuster_g"), "bought", "bought", src=C["adjuster_g"]["src"]))
    rows.append(row("adjuster locknut", ncab, 1, cv("locknut_g"), "bought", "bought", src=C["locknut_g"]["src"]))
    tl = cv("tube_liner")
    tube_g = []
    for i, lv in enumerate(lvls[:-1]):
        h = (lv["pitch_below"] or lvls[i - 1]["pitch_below"]) - lv["t_mean"]
        tube_g.append(g_of(vol_ann(tl["od_mm"], tl["id_mm"], h), cv("rho_ptfe_g_cm3")))
    rows.append(row("cable tube liner (PTFE)", ncab * nv, 1, sum(tube_g) / nv, "bought", "bought (cut to length)", note=f"{ncab} per vertebra", src=C["tube_liner"]["src"]))
    rows.append(row("flexion strap", n, 1, cv("strap_g"), "made", "assembled", src=C["strap_g"]["src"]))
    rows.append(row("side strap", 2 * n, 1, cv("strap_g"), "made", "assembled", src=C["strap_g"]["src"]))
    rows.append(row("spinous stop screw", n, 1, cv("stop_screw_g"), "bought", "bought", src=C["stop_screw_g"]["src"]))
    rows.append(row("spinous stop pad (cast urethane)", n, 1, cv("stop_pad_g"), "made", "cast", src=C["stop_pad_g"]["src"]))
    rows.append(row("facet pad (cast urethane)", cv("facet_pads"), 1, cv("facet_pad_g"), "made", "cast", src=C["facet_pads"]["src"]))
    return rows, plan


def d_rows(lvls, v, ring_mat):
    n = len(lvls)
    dc = v.get("disc_checks") or []
    rows = []
    disc_g = [q["area_mm2"] * q["t_mm"] * cv("rho_pu_g_cm3") / 1000.0 for q in dc]
    rows.append(row("cast urethane disc", n, n, sum(disc_g) / n, "made", "cast",
                    note="per level: " + ", ".join(f"{q['level']} {q['hardness']} {q['t_mm']:g} mm" for q in dc), src="column.json disc_checks area_mm2 x t_mm"))
    rho = cv("rho_petg_g_cm3") if ring_mat == "printed" else cv("rho_al_g_cm3")
    ring_g = [q["area_mm2"] * cv("ring_thickness_mm") * rho / 1000.0 for q in dc]
    rows.append(row(f"disc end ring ({'printed PETG' if ring_mat == 'printed' else 'milled 2 mm aluminium'}) with cast-in keys", 2 * n, n, sum(ring_g) / n,
                    "made", "printed" if ring_mat == "printed" else "milled aluminium", note="one design per level, used top and bottom [design]",
                    src="disc outline x ring thickness"))
    ns = 2 * n * cv("ring_screws_per_ring")
    rows.append(row("M3 ring screw", ns, 1, cv("m3_screw_g"), "bought", "bought", src=C["m3_screw_g"]["src"]))
    rows.append(row("M3 heat-set insert", ns, 1, cv("m3_insert_g"), "bought", "bought", src=C["m3_insert_g"]["src"]))
    cl = cv("centre_liner")
    lin = [g_of(vol_ann(cl["od_mm"], cl["id_mm"], q["t_mm"] + cl["extra_mm"]), cv("rho_ptfe_g_cm3")) for q in dc]
    rows.append(row("centre liner tube for the sheaf (PTFE)", n, 1, sum(lin) / n, "bought", "bought (cut to length)", src=C["centre_liner"]["src"]))
    return rows


def b_rows(lvls, v, pivot):
    n = len(lvls)
    rows = []
    rows.append(row(f"bored spherical pivot {pivot['name']}", n, 1, pivot["mass_g"], "bought", "bought", price=pivot.get("price"), src=C["pivot_default"]["src"]))
    w = cv("pivot_washer")
    rows.append(row("hardened washer (each side of the pivot)", 2 * n, 1, g_of(vol_ann(w["od_mm"], w["id_mm"], w["t_mm"]), cv("rho_steel_g_cm3")), "bought", "bought",
                    src=C["pivot_washer"]["src"]))
    s = cv("pivot_stud")
    rows.append(row("hollow stud / tube", n, 1, g_of(vol_ann(s["od_mm"], s["id_mm"], s["length_mm"]), cv("rho_steel_g_cm3")), "bought", "bought (cut tube)",
                    note=f"bore {s['id_mm']:g} mm: the sheaf passage through the pivot shrinks below the 12 mm reference", src=C["pivot_stud"]["src"]))
    rows.append(row("retaining ring DIN 471", n, 1, cv("retaining_ring_g"), "bought", "bought", src=C["retaining_ring_g"]["src"]))
    rg = [cv("pu_ring_area_fraction") * lv["area"] * lv["t_mean"] * cv("rho_pu_g_cm3") / 1000.0 for lv in lvls]
    rows.append(row("cast urethane ring", n, n, sum(rg) / n, "made", "cast", src=C["pu_ring_area_fraction"]["src"]))
    return rows


def k_rows(lvls, v):
    n = len(lvls)
    cr = cv("crown")
    vol = vol_cyl(cr["insert_mm"], cr["insert_t_mm"]) + vol_cyl(cr["flange_mm"], cr["flange_t_mm"])
    mg = g_of(vol, cv("rho_steel_g_cm3"))
    rows = [row("crown insert (17-4 PH, H900)", n, n, mg, "made", "milled 17-4 + heat treat", note="one crown shape per level (round 1)", src=C["crown"]["src"]),
            row("plate insert with 24 mm flange (17-4 PH, H900)", n, 1, mg, "made", "milled 17-4 + heat treat", src=C["crown"]["src"]),
            row("loose grease cover", n, 1, cv("grease_cover_g"), "bought", "bought", note="one boot stock [design]", src=C["grease_cover_g"]["src"])]
    pre = (v.get("design") or {}).get("preload") or {}
    spring = not (pre.get("front", 0) > 0 and pre.get("back", 0) > 0)
    if spring:
        rows.append(row("spring loop cable", 2, 1, 0.061 * 0.3 * 1000, "bought", "bought", note="no preload in column.json: round 1's loop kept"))
        rows.append(row("spring with screws", 2, 1, 10.0, "bought", "bought", note="[design]"))
    for nm, g in cv("take_up"):                                 # always: no crown layout removes the pair mismatch (column.json K mismatch)
        rows.append(row(f"take-up {nm}", 1, 1, g, "made" if "printed" in nm else "bought", "printed" if "printed" in nm else "bought", src=C["take_up"]["src"]))
    return rows, spring


def cap_vol(r, h):
    return math.pi * h * h * (3 * r - h) / 3.0


def core_rows(lvls, c, kind, piv=None, pv_opts=None):
    """Rule 6: tube, plate and (B) dome and cup rows for a carried column."""
    n = len(lvls)
    rows = []
    tubes = c["core_tubes"]
    od, idd = c["core"]["tube_mm"]
    rows.append(row(f"aluminium centre tube {od:g} x {idd:g} mm 6061", len(tubes), 1, sum(t["tube_mass_g"] for t in tubes) / len(tubes), "bought", "bought (cut to length)",
                    note="one per printed vertebra; lengths per vertebra in leadcheck.json core_tubes", src="leadcheck.json carried core_tubes"))
    pl = c["core_plates"]
    pg = sum(x["plate_mass_g"] for x in pl) / n
    if kind == "D":
        rows.append(row("aluminium end plate = keyed disc ring (3 mm 6061, milled, keys milled in)", 2 * n, n, pg, "made", "milled aluminium",
                        note="one design per level, used top and bottom [design]; replaces the printed or aluminium rings", src="leadcheck.json carried core_plates"))
    else:
        rows.append(row("aluminium end plate (3 mm 6061, milled)", 2 * n, n, pg, "made", "milled aluminium", note="one outline per level [design]",
                        src="leadcheck.json carried core_plates"))
        rp = piv["r_p_mm"]
        bore = piv["bore_mm"]
        dome_g, cup_g = [], []
        for lv in pv_opts["levels"]:
            rr = lv["r_rim_mm"]
            h = rp - math.sqrt(max(rp * rp - rr * rr, 0.0))
            dome = cap_vol(rp, h) - math.pi * (bore / 2) ** 2 * h
            cup = math.pi * (rr + piv["cup_lip_mm"]) ** 2 * (piv["cup_t_mm"] + h) - cap_vol(rp, h) - math.pi * (bore / 2) ** 2 * piv["cup_t_mm"]
            dome_g.append(g_of(dome, cv("rho_al_g_cm3")))
            cup_g.append(g_of(cup, cv("rho_pom_g_cm3")))
        rows.append(row(f"aluminium dome on the upper plate (r_p {rp:g} mm, bored {bore:g})", n, n, sum(dome_g) / n, "made", "milled aluminium",
                        note="milled with its plate or screwed to it [design]; counted as its own part", src="leadcheck.json job5 geometry"))
        rows.append(row(f"POM cup on the lower plate (r_p {rp:g} mm)", n, n, sum(cup_g) / n, "made", "milled POM", src="leadcheck.json job5 geometry; POM density recalled"))
    return rows


def addons():
    out = {}
    u = cv("ruland_us10")
    ujg = g_of(vol_cyl(u["od_mm"], u["l_mm"]), cv("rho_steel_g_cm3")) * u["fill"]
    sh = cv("twist_shaft")
    out["cardan_shaft_set"] = [row("U-joint Ruland US10", 2, 1, ujg, "bought", "bought", price=u["price"], src=C["ruland_us10"]["src"]),
                               row("telescoping shaft with slider", 1, 1, g_of(vol_cyl(sh["d_mm"], sh["l_mm"]), cv("rho_steel_g_cm3")), "bought", "bought", src=C["twist_shaft"]["src"])]
    a = cv("axk2542")
    w = cv("as2542")
    r = cv("twist_retainer")
    out["single_twist_joint_set"] = [
        row("needle thrust cage INA AXK2542", 2, 1, g_of(vol_ann(a["od_mm"], a["id_mm"], a["t_mm"]), cv("rho_steel_g_cm3")) * a["fill"], "bought", "bought", price=a["price"], src=C["axk2542"]["src"]),
        row("thrust washer INA AS2542", 4, 1, g_of(vol_ann(a["od_mm"], a["id_mm"], w["t_mm"]), cv("rho_steel_g_cm3")), "bought", "bought", src=C["as2542"]["src"]),
        row("bearing retainer (milled aluminium)", 2, 1, g_of(vol_ann(r["od_mm"], r["id_mm"], r["t_mm"]), cv("rho_al_g_cm3")), "made", "milled aluminium", src=C["twist_retainer"]["src"])]
    out["flexible_shaft"] = [row("flexible shaft", 1, 1, cv("flex_shaft_g"), "bought", "bought", src=C["flex_shaft_g"]["src"])]
    b = cv("mcmaster2010n12")
    out["base_yaw_bearing"] = [row("McMaster 2010N12 face-mount crossed-roller bearing", 1, 1, g_of(vol_ann(b["od_mm"], b["id_mm"], b["b_mm"]), cv("rho_steel_g_cm3")) * b["fill"],
                                   "bought", "bought", price=b["price"], src=C["mcmaster2010n12"]["src"])]
    c = cv("conduit")
    out["K_wiring_conduit_outside_spine"] = [row(f"{c['d_mm']:g} mm conduit, {c['length_mm']:g} mm", 1, 1, c["kg_per_m"] * c["length_mm"], "bought", "bought (cut to length)",
                                                 note=f"volume moved into the thorax {vol_cyl(c['d_mm'], c['length_mm']) / 1000:.1f} cm3", src=C["conduit"]["src"])]
    return out


def totals(rows):
    t = {"mass_g": sum(r["mass_g"] for r in rows), "parts": sum(r["count"] for r in rows), "kinds": sum(r["kinds"] for r in rows)}
    cost = {}
    nop = 0
    nbought = 0
    for r in rows:
        if r["made_or_bought"] == "bought":
            nbought += 1
            p = r["unit_price"]
            if p:
                cost[p["currency"]] = cost.get(p["currency"], 0.0) + p["value"] * r["count"]
            else:
                nop += 1
    t["bought_cost_by_currency"] = cost
    t["bought_rows"] = nbought
    t["bought_rows_without_price"] = nop
    proc = {}
    for r in rows:
        if r["made_or_bought"] == "made":
            proc[r["process"]] = proc.get(r["process"], 0) + r["count"]
    t["custom_parts_by_process"] = proc
    t["custom_parts"] = sum(proc.values())
    return t


def compute():
    col = load(DATA / "column.json")
    first = col.get("first_moving_level", "T9/10")
    lvls = sl.levels(first)
    lv_json = load(sl.LEVELS)
    verts = {x["vertebra"]: x for x in lv_json["vertebrae"]}
    try:
        bore = float(sl.targets()["r2"]["sheaf_hole_mm"])
        bore_src = "targets.json r2.sheaf_hole_mm"
    except (KeyError, TypeError, ValueError):
        bore, bore_src = cv("sheaf_hole_mm"), "fallback constant"
    variants = col["variants"]
    prim = pick_primary(variants)
    fams = {}
    for f in ("D", "B", "K"):
        if f not in prim:
            continue
        nm = prim[f]
        v = variants[nm]
        if f == "D":
            for lab, mat in (("D_keyed", "printed"), ("D_keyed_aluminium_rings", "aluminium")):
                rows, plan = common_rows(lvls, verts, col, v, bore, 0.0, "")
                rows += d_rows(lvls, v, mat)
                fams[lab] = {"variant": nm, "cables": plan, "rows": rows, "totals": totals(rows)}
        elif f == "B":
            pv, psrc = catalogue_pivot(v)
            pocket = [vol_cyl(pv["D_mm"], max(pv["T_mm"] - lv["t_mean"], 0.0)) for lv in lvls]
            rows, plan = common_rows(lvls, verts, col, v, bore, pocket,
                                     f"less the pivot pockets ({pv['D_mm']:g} mm wide, pivot height {pv['T_mm']:g} mm less the disc space, half to each vertebra) [design]")
            rows += b_rows(lvls, v, pv)
            fams["B"] = {"variant": nm, "cables": plan, "pivot": pv["name"], "pivot_source": psrc, "rows": rows, "totals": totals(rows)}
        else:
            rows, plan = common_rows(lvls, verts, col, v, 0.0, 0.0, "")
            krows, spring = k_rows(lvls, v)
            rows += krows
            fams["K"] = {"variant": nm, "cables": plan, "spring_loop": spring, "rows": rows, "totals": totals(rows)}
    lc_p = DATA / "leadcheck.json"
    lc = load(lc_p) if lc_p.exists() else {}
    car = lc.get("carried") or {}
    tg_lc = (sl.targets().get("r2") or {}).get("leadcheck") or {}
    for lab, kind in (("D_keyed_core", "D"), ("B_custom_core", "B")):
        c = car.get(lab)
        if not c or "core_tubes" not in c:
            continue
        od = float(c["core"]["tube_mm"][0])
        if kind == "D":
            rows, plan = common_rows(lvls, verts, col, {}, od, 0.0, "bore = the aluminium tube's outside diameter")
            dv = {"disc_checks": c["disc_checks"]}
            rows += [r for r in d_rows(lvls, dv, "aluminium") if "end ring" not in r["name"]]
            rows += core_rows(lvls, c, "D")
            fams[lab] = {"variant": "leadcheck.json carried " + lab, "cables": plan, "rows": rows, "totals": totals(rows)}
        else:
            pc = tg_lc.get("pivot_custom") or {}
            rp = float(c["pivot"]["r_p_mm"])
            piv = {"r_p_mm": rp, "bore_mm": float(pc.get("bore_mm", 14.0)), "cup_t_mm": float(pc.get("cup_t_mm", 3.0)), "cup_lip_mm": float(pc.get("cup_lip_mm", 1.0))}
            opts = lc["job5_custom_pivot"]["options"][f"{rp:g}"]
            rows, plan = common_rows(lvls, verts, col, {}, od, 0.0, "bore = the aluminium tube's outside diameter; dome and cup sit in the disc space and the end-plate recesses")
            rows.append(row("cast urethane ring", len(lvls), len(lvls), sum(cv("pu_ring_area_fraction") * lv["area"] * lv["t_mean"] * cv("rho_pu_g_cm3") / 1000.0 for lv in lvls) / len(lvls),
                            "made", "cast", src=C["pu_ring_area_fraction"]["src"]))
            rows += core_rows(lvls, c, "B", piv, opts)
            fams[lab] = {"variant": "leadcheck.json carried " + lab, "cables": plan, "pivot": f"custom dome and POM cup r_p {rp:g} mm",
                         "pivot_source": "leadcheck.json job5", "rows": rows, "totals": totals(rows)}
    ad = addons()
    ad_tot = {k: totals(r) for k, r in ad.items()}
    r1 = cv("round1_k2b")
    for f, x in fams.items():
        t = x["totals"]
        cs = ad_tot["cardan_shaft_set"]
        x["vs_round1_k2b"] = {"parts": t["parts"] - r1["parts"], "kinds": t["kinds"] - r1["kinds"], "mass_kg": t["mass_g"] / 1000 - r1["mass_kg"],
                              "with_cardan_shaft": {"parts": t["parts"] + cs["parts"] - r1["parts"], "kinds": t["kinds"] + cs["kinds"] - r1["kinds"],
                                                    "mass_kg": (t["mass_g"] + cs["mass_g"]) / 1000 - r1["mass_kg"]}}
    return {"schema": "dg-006-parts/1", "constants": C, "levels": [lv["level"] for lv in lvls], "first_moving_level": first, "sheaf_bore_mm": bore,
            "sheaf_bore_source": bore_src, "families": fams, "addons": {k: {"rows": r, "totals": ad_tot[k]} for k, r in ad.items()},
            "round1_k2b": r1, "primary_variants": prim,
            "notes": ["prices are per currency, never converted (no sourced rate); a row with no sourced price is counted in bought_rows_without_price",
                      "cable rows carry kinds 0 except the last, which carries one kind per cable diameter (one stock cut to length)",
                      "mass of printed parts at 100 % infill [design]; levels.json meshes are not closed (boundary edges), so bone volumes are approximate"]}


# ================================================================================================================ output

def fmt(x, n=1):
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x:.{n}f}"
    return str(x)


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + [""]


def cost_str(c):
    return "; ".join(f"{k} {v:.2f}" for k, v in sorted(c.items())) or "0"


def tables(o):
    L = ["# dg-006 parts and mass tables (ticket D7)", "", "Written by `package/scripts/parts.py` (no hand editing). Rules in the script's docstring; every constant has a source or a [design] tag in parts.json.", "",
         "## Family totals (twist mechanism and K's outside conduit excluded)", ""]
    rows = []
    for f, x in o["families"].items():
        t = x["totals"]
        rows.append([f, x["variant"], fmt(t["mass_g"] / 1000, 3), t["parts"], t["kinds"], t["custom_parts"],
                     ", ".join(f"{k} {v}" for k, v in sorted(t["custom_parts_by_process"].items())), cost_str(t["bought_cost_by_currency"]),
                     f"{t['bought_rows_without_price']} of {t['bought_rows']}"])
    L += table(["Family", "Column variant", "Mass kg", "Parts", "Kinds", "Custom parts", "Custom by process", "Priced bought cost", "Bought rows without a price"], rows)
    r1 = o["round1_k2b"]
    L += [f"Round 1 K2b (C25): {r1['parts']} parts, {r1['kinds']} kinds, {r1['mass_kg']} kg, including the twist shaft ({r1['twist_shaft_parts']} parts, {r1['twist_shaft_kinds']} kinds), "
          f"a spring loop and a {r1['allowance_g']:g} g allowance.", ""]
    rows = []
    for f, x in o["families"].items():
        d = x["vs_round1_k2b"]
        w = d["with_cardan_shaft"]
        rows.append([f, f"{d['parts']:+d}", f"{d['kinds']:+d}", f"{d['mass_kg']:+.3f}", f"{w['parts']:+d}", f"{w['kinds']:+d}", f"{w['mass_kg']:+.3f}"])
    L += table(["Family", "Parts vs R1", "Kinds vs R1", "Mass vs R1 kg", "With Cardan shaft: parts", "kinds", "mass kg"], rows)
    for f, x in o["families"].items():
        L += [f"## {f} ({x['variant']})", "", "Cables per group: " + "; ".join(f"{g} {p['count']} x {p['d_mm']:g} mm ({p['src']})" for g, p in x["cables"].items()) +
              (f". Pivot: {x['pivot']} ({x['pivot_source']})." if "pivot" in x else "") + (f". Spring loop: {'kept' if x.get('spring_loop') else 'none (the tendons supply the squeeze)'}." if f == "K" else ""), ""]
        L += table(["Part", "Count", "Kinds", "Unit g", "Mass g", "Made/bought", "Process", "Unit price", "Note"],
                   [[r["name"], r["count"], r["kinds"], fmt(r["unit_mass_g"], 2), fmt(r["mass_g"], 1), r["made_or_bought"], r["process"],
                     (f"{r['unit_price']['currency']} {r['unit_price']['value']:.2f}" if r["unit_price"] else "-"), r["note"]] for r in x["rows"]])
    L += ["## Add-ons (not in the family totals)", ""]
    rows = []
    for k, a in o["addons"].items():
        t = a["totals"]
        rows.append([k, fmt(t["mass_g"], 1), t["parts"], t["kinds"], cost_str(t["bought_cost_by_currency"]), f"{t['bought_rows_without_price']} of {t['bought_rows']}",
                     "; ".join(r["name"] + (f" ({r['note']})" if r["note"] else "") for r in a["rows"])])
    L += table(["Add-on", "Mass g", "Parts", "Kinds", "Priced bought cost", "Bought rows without a price", "Rows"], rows)
    L += ["## Notes", ""] + [f"- {x}" for x in o["notes"]] + [""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DATA))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    o = rnd(compute())
    (out / "parts.json").write_text(json.dumps(o, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (out / "parts_tables.md").write_text(tables(o) + "\n", encoding="utf-8")
    return o


if __name__ == "__main__":
    main()
