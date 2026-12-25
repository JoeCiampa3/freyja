"""dg-007 part C and E: first bill of materials for the lead column, tolerances against the shop (gate G1), and the test plan.

Entry point: python experiments/dg-007-spine-column-r3/package/scripts/bom.py
Writes package/data/bom.json, package/data/tolerances.json, package/bom.md and package/test-plan.md. Deterministic; no timestamps.

Inputs (all read, never edited):
  package/data/detail.json            lead column detail: parts, seat ODs, height stack, bushes, pads, tolerances
  package/data/materials.json         shop capability (key "shop"), cup verdict, pads, cable, friction and wear
  package/data/spring_set.json        if present (schema dg-007-spring-set/1): final spring units per level
  package/data/spring_room.json       fallback: join at T_full 1200 N, chosen unit per level and axis
  package/data/spring_catalogue.json  spring rows (part numbers, prices, dimensions)
  package/data/springs.json           recommended set (model numbers for the test plan; sensitivity)
  package/data/twist_choice.json      if present (schema dg-007-twist-choice/1): the twist joint
  package/data/twist_design.json      fallback: `recommended`; geometry, loads, drive, stop, lower-column lock
  package/data/bearing_catalogue.json bearing rows
  dg-006 package/data/levels.json     bone volumes (printed vertebra mass)
  dg-006 package/data/parts.json      round 2 totals and carried constants

Rules, all fixed before the first run:
  R1 A part is "custom" when Joe makes its geometry (printed, milled, cut and faced from sheet). Bought stock that Joe only cuts
     to length is "bought" (as round 2 counted the centre tube), but if Joe machines a toleranced feature on it the part is in the
     tolerance table and in G1 all the same.
  R2 Mass = volume x density for every part with a geometry in the inputs (tag `computed`); otherwise a [design] or carried unit mass
     (tag `estimated`). Densities: aluminium and steel from twist_design constants (unsourced there), PETG 1.25 and PTFE 2.2 from
     round 2's parts.json (carried), others recalled (unsourced).
  R3 Tolerance verdict, per critical feature, computed: need (half band, mm) against the shop band a design may assume today
     (materials.json shop.capability_assumed_now, adr-0024 D2) -> "holds"; else against adr-0022's threshold for the same class
     (shop.qualification_thresholds_adr0022) -> "holds after <test>"; else "cannot hold" and the remedy. A remedy is in house
     (select-fit, ream, interpolate a printed bore, face a pad) or not (buy). Flatness bands are scaled with the feature length
     over 100 mm, floor 0.01 mm (the T0 vise-floor check) [design]. Coaxial one-setup band today 0.04 mm = twice adr-0022 T3's
     0.02 (adr-0022 D1: thresholds are half the bands) [derived].
  R4 G1 passes when every custom part, and every bought part Joe machines, has a route on Joe's equipment: each of its rows holds
     now, holds after a named qualification, or has an in-house remedy that holds. A row whose only remedy is a design change or an
     outside supplier fails G1 for that part unless the part is moved to the bought list.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
G = HERE.parents[2]
REPO = HERE.parents[4]
DATA = PKG / "data"
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2 = r2path.R2_DATA


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def rnd(x, sig=4):
    if isinstance(x, bool) or x is None:
        return x
    if isinstance(x, float):
        if x == 0 or not math.isfinite(x):
            return 0.0 if x == 0 else x
        return round(x, sig - 1 - int(math.floor(math.log10(abs(x)))))
    if isinstance(x, dict):
        return {k: rnd(v, sig) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, sig) for v in x]
    return x


def cyl(d, h):
    return math.pi / 4.0 * d * d * h


def ann(do, di, h):
    return math.pi / 4.0 * (do * do - di * di) * h


def cap(r, h):
    h = min(h, 2 * r)
    return math.pi * h * h * (3 * r - h) / 3.0


# ------------------------------------------------------------------------------------------------------------ constants
RHO = {  # g/cm3
    "6061-T6": (2.7, "twist_design.constants.materials['6061-T6'].density (unsourced there)"),
    "steel": (7.85, "twist_design.constants.materials['steel C45 (normalised)'].density (unsourced there)"),
    "PETG": (1.25, "dg-006 parts.json constants.rho_petg_g_cm3 (carried, round 1 print density)"),
    "PTFE": (2.2, "dg-006 parts.json constants.rho_ptfe_g_cm3 (unsourced)"),
    "POM-C": (1.41, "dg-006 parts.json constants.rho_pom_g_cm3 (unsourced)"),
    "PET-P (Ertalyte TX)": (1.44, "unsourced (recalled)"),
    "PEEK (Ketron HPV)": (1.45, "unsourced (recalled)"),
    "UHMW-PE": (0.94, "unsourced (recalled)"),
    "sintered bronze": (6.8, "unsourced (recalled)"),
    "spring steel": (7.85, "as steel"),
}

C = {
    "plate_bore_mm": (14.0, "detail.json sheaf.chosen.10: 14 mm joint bore (8 and 10 mm sheaves pass)"),
    "cup_wall_mm": (3.0, "detail.json tolerances[0].mechanism: the 3 mm cup"),
    "rim_height_mm": (3.0, "[design] rim height on the cup plate, for mass only"),
    "tendon_length_mm": (343.4, "dg-006 parts.json B_custom_core tendon rows (carried)"),
    "cable_kg_per_m": (0.061, "dg-006 parts.json constants.cable_kg_per_m_4mm (materials.md W1, carried)"),
    "cable_d_mm": (4.0, "dg-006 parts.json B_custom_core cables (targets.json r2.cables)"),
    "liner_od_id_mm": ((6.0, 4.5), "dg-006 parts.json constants.tube_liner [design]"),
    "liners_per_vertebra": (6, "detail.json parts.rows['PTFE liner 6 mm OD'].per_level"),
    "bushes_per_vertebra": (12, "detail.json parts.rows['mouth bush'].per_level"),
    "pads_per_level": (4, "detail.json parts.rows['stop pad backing'].per_level"),
    "backing_t_mm": (2.0, "[design] stop pad backing thickness, for mass only"),
    "strap_g": (1.5, "dg-006 parts.json B_custom_core strap rows [design, unsourced]"),
    "adjuster_g": (8.0, "dg-006 parts.json constants.adjuster_g [design, unsourced]"),
    "locknut_g": (2.0, "dg-006 parts.json constants.locknut_g [design, unsourced]"),
    "swage_stop_g": (3.0, "[design] swaged stop at the lower anchor, unsourced"),
    "die_fill": (0.45, "[design] fraction of the die spring annulus that is wire, unsourced"),
    "cart_wall_mm": (1.5, "spring_room.json design_constants.tube_wall_mm [design]"),
    "cart_washer_mm": (3.0, "spring_room.json design_constants.washer_mm [design]"),
    "cart_cap_mm": (2.0, "spring_room.json design_constants.cap_mm [design]"),
    "eye_cm3": (0.4, "[design] milled flat eye 12 x 10 x 4 mm less a 5 mm hole, unsourced"),
    "rod_d_mm": (5.0, "[design] 5 mm shoulder bolt as the through rod: the 5 mm H7 reamer is on hand (adr-0024 D5b)"),
    "disc_preload_frac": (0.2, "spring_room.json design_constants.disc_preload_frac [design]"),
    "die_preload_mm": (1.0, "spring_room.json design_constants.die_preload_mm [design]"),
    "preload_tol_frac": (0.25, "[design] spring preload held within +/-25 % of its nominal, chosen before computing"),
    "fastener_g": ({"M3 socket screw": 0.6, "M3 heat-set insert": 0.4, "M4 socket screw": 1.2, "M4 heat-set insert": 0.7,
                    "3 mm hardened dowel": 0.4, "5 mm hardened dowel (dome key pin)": 1.5, "5 mm shoulder bolt (ISO 7379)": 4.0,
                    "internal retaining ring (DIN 472)": 0.3}, "[design] unit masses, unsourced (M3 values carried from dg-006)"),
    "plate_screws": (3, "[design] M3 screws per end plate into heat-set inserts"),
    "plate_dowels": (2, "adr-0024 D5(a): two dowels per interface, 3 mm H7 reamed (D5b)"),
    "uhmw_allow_mpa": (10.5, "materials.json pads.rows[UHMW-PE].allow_stress_dyn_mpa (fetch-summary + derived)"),
    "lift_wear_res_mm": (0.00254, "materials.json shop.metrology_on_hand: 0.0001 in dial indicator"),
    "rig_lever_mm": (250.0, "dg-006 rig-plan.md lever arm [design], carried"),
    "walk_hz": (1.0, "materials.json pivot_cup_sliding.f_hz [design]"),
    "retension_loss_frac": (0.10, "dg-006 rig-plan.md preload-loss bar 10 % [design], carried"),
    "anaerobic_clearance_mm": ((0.01, 0.04), "[design] placeholder diametral clearance for a retained bearing seat until the compound is chosen (adr-0024 D3a: source needed)"),
    "rig_reach_tool_mm": (10.0, "materials.json shop.machines.tooling: 10 mm insert mill, the largest tool on hand"),
}
CV = {k: v[0] for k, v in C.items()}


def tagged(d):
    return {k: {"value": v[0], "source": v[1]} for k, v in d.items()}


# ------------------------------------------------------------------------------------------------------------ inputs
def read_inputs():
    I = {}
    I["detail"] = load(DATA / "detail.json")
    I["mat"] = load(DATA / "materials.json")
    I["room"] = load(DATA / "spring_room.json")
    I["cat"] = load(DATA / "spring_catalogue.json")
    I["springs"] = load(DATA / "springs.json")
    I["twist"] = load(DATA / "twist_design.json")
    I["bcat"] = load(DATA / "bearing_catalogue.json")
    I["r2levels"] = load(R2 / "levels.json")
    I["r2parts"] = load(R2 / "parts.json")
    p = DATA / "spring_set.json"
    I["spring_set"] = load(p) if p.exists() else None
    p = DATA / "twist_choice.json"
    I["twist_choice"] = load(p) if p.exists() else None
    return I


def cat_by_part(cat):
    out = {}
    for r in cat["rows"]:
        out.setdefault(r.get("part_no"), r)
        out.setdefault(r.get("id"), r)
    return out


def parse_stack(stack, unit):
    """'9s x 1p' -> 9; '2 x 6s x 2p' -> 24; None -> 1 (die) or 2 (opposed die pair)."""
    if not stack:
        return 2 if unit == "opposed_pair" else 1
    s = stack.replace(" ", "")
    mult = 1
    if s.count("x") == 2:
        a, s = s.split("x", 1)
        mult = int(a)
    ser, par = s.split("x")
    return mult * int(ser.rstrip("s")) * int(par.rstrip("p"))


def _first(d, *keys, default=None):
    for k in keys:
        if isinstance(d, dict) and d.get(k) is not None:
            return d[k]
    return default


def springs_from_set(ss, catmap):
    """Tolerant reader for spring_set.json (dg-007-spring-set/1). Returns (units, note) or (None, reason)."""
    raw = []
    lv = ss.get("levels") if isinstance(ss, dict) else None
    if isinstance(ss.get("units"), list):
        raw = [(u.get("level"), u) for u in ss["units"]]
    elif isinstance(lv, dict):
        for name, ent in lv.items():
            items = ent if isinstance(ent, list) else (ent.get("units") if isinstance(ent, dict) and isinstance(ent.get("units"), list)
                                                     else [dict(v, axis=k) for k, v in ent.items() if isinstance(v, dict)] if isinstance(ent, dict) else [])
            raw += [(name, u) for u in items]
    elif isinstance(lv, list):
        for ent in lv:
            items = ent.get("units") if isinstance(ent.get("units"), list) else [ent]
            raw += [(ent.get("level"), u) for u in items]
    units = []
    for level, u in raw:
        if not isinstance(u, dict):
            continue
        spring = u.get("spring") if isinstance(u.get("spring"), dict) else {}
        part = _first(u, "part_no", "spring_part_no", default=spring.get("part_no"))
        unit = _first(u, "unit", "unit_type", "kind", default="centring_cartridge")
        site = _first(u, "site", default="")
        n_units = _first(u, "n_units", "count", "units", default=2 if "pair" in str(site) else 1)
        stack = _first(u, "stack", default=spring.get("stack"))
        spu = _first(u, "springs_per_unit", "n_springs", default=None)
        if spu is None:
            try:
                spu = parse_stack(stack, unit)
            except Exception:
                spu = 1
        crow = catmap.get(part) or catmap.get(_first(u, "id", "catalogue_id", default=spring.get("id")))
        units.append({"level": level or u.get("level"), "axis": _first(u, "axis", "role", default=site), "site": site, "unit": unit,
                      "part_no": part, "supplier": _first(u, "supplier", default=(crow or {}).get("supplier")), "stack": stack,
                      "n_units": int(n_units), "springs_per_unit": int(spu), "od": _first(u, "od", "od_mm", "unit_od_mm"),
                      "len": _first(u, "len", "len_mm", "length_mm", "unit_len_mm"), "rate": _first(u, "rate", "rate_n_mm"),
                      "breakaway_frac": _first(u, "breakaway_frac"), "cat": crow, "open": part is None,
                      "source": "spring_set.json"})
    if not units:
        return None, "spring_set.json present but no unit could be read: fell back to spring_room.json"
    return units, "spring_set.json (dg-007-spring-set/1)"


def springs_fallback(room, catmap, t_full=1200):
    units = []
    for r in room["join"]:
        if r["t_full_n"] != t_full:
            continue
        ch = r.get("chosen")
        if ch:
            crow = catmap.get(ch["part_no"]) or catmap.get(ch.get("id"))
            units.append({"level": r["level"], "axis": r["axis"], "site": ch["site"], "unit": ch["unit"], "part_no": ch["part_no"],
                          "supplier": (crow or {}).get("supplier"), "stack": ch.get("stack"), "n_units": 2 if "pair" in ch["site"] else 1,
                          "springs_per_unit": parse_stack(ch.get("stack"), ch["unit"]), "od": ch["od"], "len": ch["len"],
                          "rate": ch["rate"], "breakaway_frac": ch.get("breakaway_frac"), "cat": crow, "open": False,
                          "source": f"spring_room.json join[t_full_n={t_full}, level={r['level']}, axis={r['axis']}].chosen"})
        else:
            units.append({"level": r["level"], "axis": r["axis"], "site": None, "unit": None, "part_no": None, "supplier": None,
                          "stack": None, "n_units": 2, "springs_per_unit": 0, "od": None, "len": None, "rate": None,
                          "breakaway_frac": None, "cat": None, "open": True, "shortfall_mm": r.get("shortfall_mm"),
                          "source": f"spring_room.json join[t_full_n={t_full}, level={r['level']}, axis={r['axis']}]: fit false"})
    return units


def twist_spec(I):
    """Level and option: twist_choice.json, else twist_design.json `recommended` (if set), else twist_fit.json ranking[0], else the
    first level's primary option. Geometry from twist_design.json levels/loads_detail; drive, stop, anti-twist and the buildable
    scheme from per_level[level] when twist_design.json has it (newer layout), else its top-level `drive` / `lower_column_lock`."""
    td = I["twist"]
    tc = I["twist_choice"]
    rec = td.get("recommended") or {}
    level, opt = rec.get("level"), rec.get("option")
    src = "twist_design.json recommended (twist_choice.json absent)"
    if not level:
        fitp = DATA / "twist_fit.json"
        rk = load(fitp).get("ranking") if fitp.exists() else None
        if rk:
            level, opt = rk[0]["level"], rk[0]["option"]
            src = "twist_fit.json ranking[0] (twist_choice.json absent; twist_design.json recommended is null)"
        else:
            level = sorted(td["levels"])[0]
            opt = td["levels"][level].get("primary_option")
            src = f"twist_design.json levels.{level}.primary_option (no choice file)"
    over = {}
    if isinstance(tc, dict):
        r = tc.get("recommended") if isinstance(tc.get("recommended"), dict) else tc
        level = _first(r, "level", "joint_level", default=level)
        opt = _first(r, "option", "option_id", "id", default=opt)
        over = tc
        src = "twist_choice.json (dg-007-twist-choice/1)"
    lv = td["levels"].get(level)
    o = next((x for x in lv["options"] if x["id"] == opt), None) if lv else None
    if o is None or o.get("kind") != "two_bearing_shaft":
        lv = td["levels"][level] if level in td["levels"] else td["levels"][sorted(td["levels"])[0]]
        o = next(x for x in lv["options"] if x.get("kind") == "two_bearing_shaft")
        src += f"; option {opt} at {level} is not a two-bearing shaft in twist_design.json: first two-bearing option used"
    det = td["loads_detail"][level]["options"][o["id"]]
    bearings = [dict(b) for b in o["bearings"]]
    if isinstance(over.get("bearings"), list) and over["bearings"]:
        for i, b in enumerate(over["bearings"][: len(bearings)]):
            if isinstance(b, dict):
                bearings[i].update({k: b[k] for k in ("designation", "id_mm", "od_mm", "width_mm", "centre_above_joint_mm") if k in b})
            elif isinstance(b, str):
                bearings[i]["designation"] = b
    shaft = {"od_mm": o["shaft_od_mm"], "bore_mm": o["shaft_bore_mm"], "from_mm": o["shaft_from_mm"], "to_mm": o["shaft_to_mm"]}
    if isinstance(over.get("shaft"), dict):
        s_ = over["shaft"]
        shaft["od_mm"] = _first(s_, "od_mm", "od", default=shaft["od_mm"])
        shaft["bore_mm"] = _first(s_, "bore_mm", "bore", default=shaft["bore_mm"])
        if _first(s_, "length_mm", "length") is not None:
            shaft["to_mm"] = shaft["from_mm"] + float(_first(s_, "length_mm", "length"))
    sleeve_od = o["sleeve_od_mm"]
    for k in ("housing", "sleeve"):
        if isinstance(over.get(k), dict):
            sleeve_od = _first(over[k], "od_mm", "sleeve_od_mm", "od", default=sleeve_od)
    pl = (td.get("per_level") or {}).get(level) or {}
    bld = pl.get("buildable") or {}
    steel = None
    if isinstance(bld.get("shaft"), dict) and isinstance(bld["shaft"].get("check_steel"), dict):
        steel = bld["shaft"]["check_steel"]
    else:
        k = next((k for k in det["shaft"] if k.startswith("steel") and k.endswith(f"bore {int(shaft['bore_mm'])}")), None)
        steel = det["shaft"][k] if k else None
    al_key = next((k for k in det["shaft"] if k.startswith("6061") and k.endswith(f"bore {int(shaft['bore_mm'])}")), None)
    al = det["shaft"][al_key] if al_key else None
    if steel is None:                                              # compute the steel shaft's mass from its geometry
        steel = {"mass_g": g_of(ann(shaft["od_mm"], shaft["bore_mm"], shaft["to_mm"] - shaft["from_mm"]), "steel"),
                 "misalignment_arcmin": al["misalignment_arcmin"] if al else None}
    drive = dict(pl.get("drive") or td.get("drive") or {})
    torque = _first(drive, "design_twist_torque_nm", "factored_torque_nm")
    lock_src = pl.get("anti_twist_below") or td.get("lower_column_lock") or td.get("lower_column_lock_first_pass") or {}
    anti = {"recommended": lock_src.get("recommended") if "levels" in lock_src else lock_src.get("recommendation"),
            "rule": lock_src.get("rule"), "totals": lock_src.get("totals"),
            "dome_key": lock_src.get("dome_key") or (td.get("lower_column_lock_first_pass") or {}).get("dome_key"),
            "slop_each_way_deg": ((lock_src.get("facets_running_fit") or {}).get("column_slop_each_way_deg")
                                  or (lock_src.get("totals") or {}).get("a_play_each_way_deg")),
            "key": "twist_design.json per_level.<level>.anti_twist_below" if pl.get("anti_twist_below") else "twist_design.json lower_column_lock"}
    if over.get("anti_twist") is not None or over.get("anti_twist_parts") is not None:
        anti["recommended"] = _first(over, "anti_twist", "anti_twist_parts")
        anti["key"] = "twist_choice.json anti_twist"
    return {"source": src, "level": level, "option": o["id"], "bearings": bearings, "shaft": shaft, "sleeve_od_mm": sleeve_od,
            "s0": det["sizing_row"]["s0"], "spacing_mm": det["sizing_row"]["spacing_mm"], "friction_nm": det["friction_torque_nm"],
            "misalign_steel_arcmin": steel.get("misalignment_arcmin"), "misalign_6061_arcmin": al["misalignment_arcmin"] if al else None,
            "misalign_limit_arcmin": td["constants"]["dgbb_misalignment_arcmin"],
            "shaft_mass_steel_g": steel["mass_g"], "shaft_mass_6061_g": al["mass_g"] if al else None,
            "drive": drive, "torque_nm": torque, "stop_deg": drive.get("stop_deg") or lv.get("stop_deg"),
            "stop_force_n": drive.get("stop_force_n"), "stop_radius_mm": drive.get("stop_radius_mm"),
            "anti": anti, "range": td["range"], "buildable": bld,
            "drive_text": _first(over, "drive_interface", default=drive.get("interface") or drive.get("reaction_path")),
            "consequence": td.get("t9_10_consequence") if level == "T9/10" else None}


# ------------------------------------------------------------------------------------------------------------ BOM rows
ROWS = []


def add(group, item, count, mob, material, process, mass_unit_g, mass_basis, mass_src, kinds=1, supplier=None, part_no=None,
        spec=None, price=None, src="", machined=False, route=None, waits=None, note=""):
    if count <= 0:
        return
    ROWS.append({"group": group, "item": item, "count": int(count), "kinds": int(kinds), "make_or_buy": mob, "material": material,
                 "process": process, "supplier": supplier or ("-" if mob == "custom" else "specification only"),
                 "part_no": part_no or ("-" if mob == "custom" else "specification only"), "spec": spec or "",
                 "price": price or ("-" if mob == "custom" else "not priced"), "unit_mass_g": mass_unit_g,
                 "mass_g": mass_unit_g * count, "mass_basis": mass_basis, "mass_source": mass_src, "source": src,
                 "machined_by_joe": bool(machined or mob == "custom"), "route": route, "waits_on": waits or [], "note": note})


def g_of(mm3, mat):
    return mm3 / 1000.0 * RHO[mat][0]


def build_bom(I, springs, tw):
    det = I["detail"]
    lvl_rows = det["pivot_fit"]["levels"]
    levels = [r.get("level") for r in det["routing"]["rows"]] if False else None
    names = ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
    assert len(lvl_rows) == len(names)
    piv = [(n, r["chosen"]) for n, r in zip(names, lvl_rows)]
    lost = []
    if tw["level"] == "T9/10":                                     # the joint takes the T9/10 plane: that pivot loses its bend
        lost = ["T9/10"]
        piv = [p for p in piv if p[0] not in lost]
    npiv = len(piv)
    verts = {v["vertebra"]: v for v in I["r2levels"]["vertebrae"]}
    hs = {r["vertebra"]: r for r in det["height_stack"]["rows"]}
    t_pl = det["plate_choice"]["thickness_mm"]
    bore = CV["plate_bore_mm"]
    seat = {n: c["seat_od_mm"] for n, c in piv}
    # cup material: first of POM-C, Ertalyte TX, bearing PEEK whose worst long-term allowable covers the largest standing pressure
    pmax = det["pivot_pressure_new"]["largest_standing_mpa"]
    verdict = {r["material"]: r for r in I["mat"]["pivot_cup_verdict"]}
    cands = [("POM-C", "pom_c"), ("PET-P (Ertalyte TX)", "pet_p_tx"), ("PEEK (Ketron HPV)", "peek_bearing")]
    cup_choice = []
    for name, prefix in cands:
        rows = [v for k, v in verdict.items() if k.split(" ")[0] == prefix]
        allow = min(r["long_term_allow_mpa"] for r in rows) if rows else None
        cup_choice.append({"material": name, "long_term_allow_mpa_worst": allow, "covers": bool(allow and allow >= pmax)})
    cup_mat = next(c["material"] for c in cup_choice if c["covers"])
    cup = {"largest_standing_mpa": pmax, "key": "detail.json pivot_pressure_new.largest_standing_mpa", "candidates": cup_choice,
           "chosen": cup_mat, "rule": "[design] first of POM-C, Ertalyte TX, bearing PEEK whose worst long-term allowable "
                                      "(materials.json pivot_cup_verdict) is at least the largest standing pivot pressure"}

    # --- pivot sub-assembly
    gP = "1 pivots (per level)"
    m_dome = []
    m_cup = []
    m_cplate = []
    for n, c in piv:
        r_p, h = c["r_p_mm"], c["dome_height_mm"]
        v_dome = cap(r_p, h) - cyl(bore, h) + ann(c["seat_od_mm"], bore, t_pl)
        m_dome.append(g_of(v_dome, "6061-T6"))
        R = r_p + CV["cup_wall_mm"]
        v_cup = 2.0 / 3.0 * math.pi * (R ** 3 - r_p ** 3) - cyl(bore, CV["cup_wall_mm"])
        m_cup.append(g_of(v_cup, cup_mat))
        rim = c["rim_mm"]
        v_cp = ann(c["seat_od_mm"], bore, t_pl) + ann(c["seat_od_mm"], c["seat_od_mm"] - 2 * rim, CV["rim_height_mm"])
        m_cplate.append(g_of(v_cp, "6061-T6"))
    mean = lambda xs: sum(xs) / len(xs)
    add(gP, f"dome with its end plate ({t_pl:g} mm 6061-T6 plate, sphere r_p 11.5 to 12 mm, {bore:g} mm bore)", npiv, "custom", "6061-T6",
        "milled on the DMC2 (3D contour, 4 mm ball; plate faced both sides)", mean(m_dome), "computed",
        "spherical cap r_p x dome_height_mm less the bore, plus a seat-OD plate (detail.json pivot_fit.levels[].chosen, plate_choice)",
        kinds=npiv, src="detail.json parts.rows[dome with its plate]", route="DMC2", note="one design per level (r_p and seat OD differ)")
    atext_ = json.dumps(tw["anti"]["recommended"]).lower() if tw["anti"]["recommended"] is not None else ""
    slot = ", with the dome-key slot" if ("dome" in atext_ or "key" in atext_) else ""
    add(gP, f"cup, {CV['cup_wall_mm']:g} mm wall{slot}", npiv, "custom", cup_mat, "milled on the DMC2 (4 mm ball mill)",
        mean(m_cup), "computed", "hemispherical shell r_p to r_p + 3 mm less the bore (upper bound on the shell)", kinds=npiv,
        src="detail.json parts.rows[cup]; material by bom.json cup_material", route="DMC2",
        note=f"material chosen in code: {cup_mat} (largest standing pressure {pmax:g} MPa)")
    add(gP, f"cup plate with rim ({t_pl:g} mm 6061-T6; S1 anchor plate at L5/S1)", npiv, "custom", "6061-T6",
        "milled on the DMC2 (pocket interpolated)", mean(m_cplate), "computed", "seat-OD plate less the bore plus the rim ring",
        kinds=npiv, src="detail.json parts.rows[cup plate with rim]", route="DMC2")
    anti = tw["anti"]
    atext = json.dumps(anti["recommended"]).lower() if anti["recommended"] is not None else ""
    if "dome" in atext or "key" in atext:
        dk = anti.get("dome_key") or {}
        add(gP, "dome key pin, 5 mm hardened dowel x 10 mm (anti-twist of the column below)", npiv, "bought", "hardened steel",
            "bought finished", CV["fastener_g"]["5 mm hardened dowel (dome key pin)"], "estimated", C["fastener_g"][1],
            spec=f"ISO 8734 dowel 5 m6 x 10, any maker; needs >= {dk.get('pin_d_needed_mm', 0):.2f} mm; 5 mm matches the reamer on hand",
            src=anti["key"])
    elif "facet" in atext:
        tot = anti.get("totals") or {}
        side = math.ceil(float(tot.get("a_worst_uhmw_side_mm") or 10.0))
        add(gP, f"facet stop face backing, 6061, {side} x {side} x 2 mm (anti-twist of the column below), pair per level", 2 * npiv, "custom", "6061-T6",
            "milled on the DMC2", g_of(side * side * 2, "6061-T6"), "computed",
            f"plate side = the worst UHMW face needed ({tot.get('a_worst_uhmw_side_mm', 0):.1f} mm, twist_design.json anti_twist_below.totals) rounded up, x 2 mm [design]",
            kinds=1, src=anti["key"], route="DMC2")
        add(gP, f"facet stop pad, UHMW-PE {side} x {side} x 2 mm, replaceable (anti-twist of the column below), pair per level", 2 * npiv, "custom",
            "UHMW-PE sheet", "cut from bought sheet, faced on the DMC2", g_of(side * side * 2, "UHMW-PE"), "computed",
            f"square of the worst needed face (facet force / UHMW 2 % strain allowable) x 2 mm [design]; play {anti.get('slop_each_way_deg') or 0:.2f} deg each way over the column",
            kinds=1, src=anti["key"], route="DMC2 (facing)")
    anti_open = not atext or atext in ("null", "none", '""')
    # --- vertebrae and core
    gV = "2 vertebrae and core"
    vnames = ["T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]
    m_v = []
    m_tube = []
    tube_len = []
    for k, vn in enumerate(vnames):
        vt = verts[vn]
        above = names[k]           # level whose cup sits in this vertebra's top
        below = names[k + 1]       # level whose dome plate sits at its bottom
        so_a = dict(piv).get(above, {"seat_od_mm": 27.0})["seat_od_mm"] if above in dict(piv) else 0.0
        so_b = dict(piv)[below]["seat_od_mm"]
        vol = vt["bone_volume_mm3"] - cyl(16.0, vt["body_height_mm"]) - cyl(so_a, hs[vn]["cup_recess_mm"]) - cyl(so_b, t_pl)
        m_v.append(g_of(vol, "PETG"))
        L = hs[vn][f"tube_left_at_{int(t_pl)}mm_plates"]
        tube_len.append(L)
        m_tube.append(g_of(ann(16.0, 13.0, max(L, 0.0)), "6061-T6"))
    add(gV, "printed vertebra T10..L5 (100 % infill)", len(vnames), "custom", "PETG", "printed (FDM, Neptune 4 Plus)", mean(m_v),
        "computed", "dg-006 levels.json bone_volume_mm3 less the 16 mm bore, the cup recess and the plate seat, at 1.25 g/cm3; "
        "spring and tendon bosses not in the mesh volume (understates)", kinds=len(vnames), src="detail.json parts.rows[printed vertebra]",
        route="printer", waits=["rm.v1-printing-qualified (adr-0021 D5b)"])
    spools = det["plate_choice"].get("one_piece_spool_vertebrae") or []
    keep = [i for i, vn in enumerate(vnames) if vn not in spools]
    add(gV, "centre tube 16 x 13 mm, cut to length and faced", len(keep), "bought", "6061-T6 drawn tube", "bought stock cut to length (faced on the DMC2)",
        mean([m_tube[i] for i in keep]), "computed", f"annulus x detail.json height_stack.rows[].tube_left_at_{int(t_pl)}mm_plates", kinds=1,
        spec="6061-T6 round tube 16 OD x 1.5 wall, any stock supplier",
        src="detail.json parts.rows[centre tube]", machined=True, route="DMC2 (facing)",
        note=f"lengths {min(tube_len[i] for i in keep):.1f} to {max(tube_len[i] for i in keep):.1f} mm")
    if spools:
        sp_i = [i for i, vn in enumerate(vnames) if vn in spools]
        add(gV, f"spool tube section at {' and '.join(spools)} (milled in one piece with that vertebra's dome and cup plates)", len(sp_i), "custom",
            "6061-T6", "milled on the DMC2 from bar, with the plates", mean([m_tube[i] for i in sp_i]), "computed",
            f"16 x 13 annulus over the {', '.join(f'{tube_len[i]:.1f}' for i in sp_i)} mm left between {t_pl:g} mm plates (under the "
            f"{det['height_stack']['spool_flag_mm']:g} mm spool flag); the plates are counted in the dome and cup plate rows",
            kinds=len(sp_i), src="detail.json plate_choice.one_piece_spool_vertebrae", route="DMC2",
            note=det["plate_choice"]["recommendation"])
    lo, li = CV["liner_od_id_mm"]
    m_lin = mean([g_of(ann(lo, li, verts[v]["body_height_mm"]), "PTFE") for v in vnames])
    add(gV, "tendon tube liner, PTFE 6 x 4.5 mm", CV["liners_per_vertebra"] * len(vnames), "bought", "PTFE tube", "bought stock cut to length",
        m_lin, "computed", "annulus x vertebra body height", spec="PTFE tube 6 OD x 4.5 ID (bore 4.5 for a 4 mm cable), any supplier",
        src="detail.json parts.rows[PTFE liner]")
    bz = det["bushes"]["design"]["od8"]
    m_bush = g_of(ann(bz["od_mm"], bz["bore_mm"], bz["length_mm"]) + ann(bz["flange_od_mm"], bz["bore_mm"], bz["flange_t_mm"]), "sintered bronze")
    add(gV, "tendon mouth bush, flanged 6 x 8 x 5, flange 12 x 1", CV["bushes_per_vertebra"] * len(vnames), "bought", "sintered bronze (or iglidur)",
        "bought finished", m_bush, "computed", "bush geometry detail.json bushes.design.od8 at sintered-bronze density (unsourced)",
        spec="flanged plain bush d 6 x D 8 x L 5, flange 12 x 1 (ISO 2795 / iglidur GFM-0608-05 class); bore 6.00 to 6.05 mm on the liner (detail.json tolerances)",
        src="detail.json bushes.design.od8; parts.rows[mouth bush] 'bought (no lathe, adr-0021 D3(b))'",
        note=f"in iglidur (about 1.46 g/cm3, unsourced) the {CV['bushes_per_vertebra'] * len(vnames)} bushes weigh "
             f"{m_bush * 1.46 / RHO['sintered bronze'][0] * CV['bushes_per_vertebra'] * len(vnames):.0f} g instead of {m_bush * CV['bushes_per_vertebra'] * len(vnames):.0f} g")

    # --- stops
    gS = "3 stops"
    stops_order = ["flexion strap anchor", "side strap anchor", "spinous stop"]
    mults = {"flexion strap anchor": 1, "side strap anchor": 2, "spinous stop": 1}     # detail.json parts: two side anchors per level
    rows_by = {r["stop"]: r for r in det["pads"]["rows"]}
    pad_kg = 0.0
    back_kg = 0.0
    nper = 0
    for s in stops_order:
        r = rows_by[s]
        u = next(p for p in r["pads"] if p["material"].startswith("UHMW"))
        d = u["d_mm"]
        t = u.get("thickness_mm") or 2.0
        pad_kg += mults[s] * g_of(cyl(d, t), "UHMW-PE")
        back_kg += mults[s] * g_of(cyl(d, CV["backing_t_mm"]), "6061-T6")
        nper += mults[s]
    assert nper == CV["pads_per_level"]
    add(gS, "stop pad backing (strap anchor, spinous stop, two side anchors)", nper * npiv, "custom", "6061-T6", "milled on the DMC2",
        back_kg / nper, "computed", "disc of the UHMW pad diameter x 2 mm (detail.json pads.rows[].pads[UHMW].d_mm)", kinds=3,
        src="detail.json parts.rows[stop pad backing]", route="DMC2")
    add(gS, "stop pad, UHMW-PE, replaceable", nper * npiv, "custom", "UHMW-PE sheet", "cut from bought sheet, faced to thickness on the DMC2",
        pad_kg / nper, "computed", "disc d x thickness from detail.json pads.rows[].pads[UHMW]", kinds=3, src="detail.json parts.rows[stop pad]",
        route="DMC2 (facing)")
    add(gS, "flexion strap (cable or webbing with crimps)", npiv, "custom", "bought strap or cable", "bought stock cut to length, crimped by hand",
        CV["strap_g"], "estimated", C["strap_g"][1], src="dg-006 parts.json B_custom_core flexion strap; detail.json pads 'flexion strap anchor'",
        route="hand assembly (crimp, proof-load)")
    add(gS, "side strap (cable or webbing with crimps)", 2 * npiv, "custom", "bought strap or cable", "bought stock cut to length, crimped by hand",
        CV["strap_g"], "estimated", C["strap_g"][1], src="dg-006 parts.json B_custom_core side strap; detail.json pads 'side strap anchor'",
        route="hand assembly (crimp, proof-load)")

    # --- tendons
    gT = "4 tendons"
    cmass = CV["cable_kg_per_m"] * CV["tendon_length_mm"]
    mbl = I["mat"]["cable"]["steel_7x19"]["mbl_kn"]["4.0"]
    add(gT, "tendon, 4 mm 7x19 AISI 316 wire rope (back 2, front 2, side 2)", 6, "bought", "AISI 316 7x19", "bought stock cut to length",
        cmass, "computed", "0.061 kg/m x 343.4 mm (round 2 tendon length, carried)",
        spec=f"4 mm 7x19 AISI 316, MBL {mbl:g} kN (materials.json cable.steel_7x19.mbl_kn['4.0'], fetch-summary)", src="detail.json gates.G5.cables")
    add(gT, "tension adjuster, M6 threaded swage stud for 4 mm cable", 6, "bought", "stainless", "bought finished", CV["adjuster_g"],
        "estimated", C["adjuster_g"][1], spec="M6 swage stud for 4 mm wire rope, stainless", src="dg-006 parts_tables.md B_custom_core")
    add(gT, "adjuster locknut M6", 6, "bought", "stainless", "bought finished", CV["locknut_g"], "estimated", C["locknut_g"][1],
        spec="M6 nyloc, A2", src="dg-006 parts_tables.md B_custom_core")
    add(gT, "lower termination, swaged stop or eye for 4 mm cable", 6, "bought", "stainless", "bought finished", CV["swage_stop_g"],
        "estimated", C["swage_stop_g"][1], spec="swaged ball or eye terminal for 4 mm 7x19 (swaging costs about 10 % of MBL: materials.json cable.swage_reduction)",
        src="[design] one per tendon end at the S1 anchor")

    # --- springs
    gK = "5 spring units"
    open_units = []
    spring_kinds = {}
    for u in springs:
        if u["open"]:
            open_units.append(u)
            continue
        crow = u["cat"] or {}
        stype = crow.get("type", "die" if u["unit"] in ("centring_cartridge", "opposed_pair") else "disc")
        nspr = u["n_units"] * u["springs_per_unit"]
        if stype == "disc":
            m1 = g_of(ann(crow["od_mm"], crow["id_mm"], crow["t_mm"]), "spring steel")
            mb = "computed"
            msrc = "annulus De x Di x t (spring_catalogue.json)"
            spec = f"disc spring {crow['od_mm']:g} x {crow['id_mm']:g} x {crow.get('t_mm')} ({crow.get('standard')}), stack {u['stack']}"
        else:
            m1 = g_of(ann(crow["od_mm"], crow["id_mm"], crow["free_len_mm"]), "spring steel") * CV["die_fill"]
            mb = "estimated"
            msrc = "annulus hole x rod x free length x 0.45 fill [design]"
            spec = f"ISO 10243 die spring {crow['od_mm']:g} x {crow['id_mm']:g} x {crow['free_len_mm']:g}, {crow.get('load_class')} ({crow.get('colour')})"
        p = crow.get("price")
        price = (f"{p['value']} per piece, currency not stated ({crow.get('supplier')}, fetch-summary)" if isinstance(p, dict) and p.get("value") is not None
                 else "not priced")
        key = u["part_no"]
        spring_kinds.setdefault(key, 0)
        spring_kinds[key] += nspr
        add(gK, f"{u['level']} {u['axis']}: spring for {u['unit'].replace('_', ' ')} ({u['site']})", nspr, "bought", "spring steel",
            "bought finished", m1, mb, msrc, kinds=1, supplier=crow.get("supplier"), part_no=key, spec=spec, price=price,
            src=u["source"] + f"; catalogue tag {crow.get('tag')}",
            note=f"{u['n_units']} unit(s) x {u['springs_per_unit']} spring(s); unit {u.get('od')} x {u.get('len')} mm")
        # custom cartridge parts per unit
        od, ln = float(u["od"]), float(u["len"])
        wall, wsh, capt = CV["cart_wall_mm"], CV["cart_washer_mm"], CV["cart_cap_mm"]
        idt = od - 2 * wall
        v_tube = ann(od, idt, max(ln - 2 * capt, 1.0))
        v_wash = 2 * ann(idt - 0.2, CV["rod_d_mm"], wsh)
        v_cap = 2 * ann(idt, CV["rod_d_mm"], capt)
        v_eye = 2 * CV["eye_cm3"] * 1000.0
        v_centre = ann(idt, CV["rod_d_mm"], wsh) if u["unit"] in ("opposed_pair", "opposed_disc_stacks") else 0.0
        nparts = 2 + 2 + 2 + 1 + (1 if v_centre else 0)       # caps, washers, eyes, tube, centre plate
        m_unit = g_of(v_tube + v_wash + v_cap + v_eye + v_centre, "6061-T6")
        add(gK, f"{u['level']} {u['axis']}: cartridge body parts (tube, 2 washers, 2 caps, 2 eyes" + (", centre plate)" if v_centre else ")"),
            u["n_units"] * nparts, "custom", "6061-T6", "milled on the DMC2 (tube from bought 6061 tube stock, ring grooves by slot cutter)",
            m_unit / nparts, "computed", "unit OD x length from the join, tube wall 1.5, washers 3, caps 2 mm (spring_room.json design_constants) + 2 eyes 0.4 cm3 [design]",
            kinds=nparts - 1, src=u["source"] + "; spring_room.json units[" + u["unit"] + "]", route="DMC2",
            note=f"{u['n_units']} unit(s) x {nparts} parts; unit OD {od:g} mm")
    # --- twist joint
    gW = "6 twist joint"
    b = tw["bearings"]
    bmap = {r["designation"]: r for r in I["bcat"]["deep_groove"]}
    des = b[0]["designation"]
    brow = bmap.get(des, {})
    add(gW, f"deep-groove ball bearing {des} ({b[0]['id_mm']} x {b[0]['od_mm']} x {b[0]['width_mm']})", len(b), "bought", "bearing steel",
        "bought finished", brow.get("mass_g") or 20.0, "estimated" if not brow.get("mass_g") else "computed",
        "bearing_catalogue.json mass_g (NSK page, fetch-summary)", spec=f"deep-groove ball bearing {des}, {b[0]['id_mm']} x {b[0]['od_mm']} x {b[0]['width_mm']}, "
        f"2RS or ZZ, normal clearance, any maker (NSK row C0 {brow.get('C0_r_kn')} kN, fetch-summary); Misumi stocks the size (unsourced)",
        src=tw["source"])
    sh = tw["shaft"]
    sh_len = sh["to_mm"] - sh["from_mm"]
    add(gW, f"hollow shaft {sh['od_mm']:g} h6 x {sh['bore_mm']:g} bore x {sh_len:g} mm, two flats or a keyway at each end", 1, "bought",
        "steel, ground (C45 class)", "bought finished (configurable, ends to drawing by the supplier)", tw["shaft_mass_steel_g"], "computed",
        "twist_design.json per_level.<level>.buildable.shaft.check_steel.mass_g (or loads_detail steel row)",
        spec=f"precision ground hollow shaft {sh['od_mm']:g} h6, bore >= {sh['bore_mm']:g}, length {sh_len:g}, flats or keyways for the two hubs; "
             f"configurable hollow shafts are sold this way (unsourced: no maker page read)", src=tw["source"],
        note=f"no lathe: the bearing seats need a ground OD; 6061 alternative {tw['shaft_mass_6061_g']:.0f} g if a ground aluminium tube is found")
    lo_c = b[0]["centre_above_joint_mm"] - b[0]["width_mm"] / 2.0
    hi_c = b[-1]["centre_above_joint_mm"] + b[-1]["width_mm"] / 2.0
    slen = hi_c - lo_c + 2 * 3.0
    D = b[0]["od_mm"]
    so = tw["sleeve_od_mm"]
    bld = tw["buildable"]
    bsrc = f"twist_design.json per_level.{tw['level']}.buildable" if bld else "[design] (twist_design.json has no buildable scheme)"
    add(gW, f"bearing sleeve (housing insert in the block), OD {so:g}, two {D:g} mm seats, stop faces", 1, "custom", "6061-T6",
        "milled on the DMC2 (seats interpolated)", g_of(ann(so, D, slen), "6061-T6"), "computed",
        f"annulus {so:g} / {D:g} x {slen:.1f} mm (bearings plus 3 mm lips) [design]", src=bsrc, route="DMC2")
    add(gW, "lower clamp and flange (shaft foot to the lower piece), split clamp on the shaft flats", 1, "custom", "6061-T6", "milled on the DMC2",
        g_of(ann(so, sh["od_mm"], 8.0), "6061-T6"), "computed", f"disc {so:g} x 8 mm less the shaft [design]", src=bsrc, route="DMC2")
    add(gW, "stop collar with lug, clamped on the shaft top", 1, "custom", "6061-T6", "milled on the DMC2",
        g_of(ann(36.0, sh["od_mm"], 8.0) + 20 * 10 * 8, "6061-T6"), "computed", "collar 36 x 8 mm less the shaft plus a 20 x 10 x 8 lug [design]",
        src=f"twist_design.json per_level.{tw['level']}.drive.stop" if bld else "[design]", route="DMC2")
    add(gW, "drive hub (interface to Harmonia's gear, pulley or lever), on the shaft-top flats, bolt circle", 1, "custom", "6061-T6", "milled on the DMC2",
        g_of(ann(40.0, sh["od_mm"], 12.0), "6061-T6"), "computed", "disc 40 x 12 mm less the shaft [design]", src="twist_design.json drive (interface)",
        route="DMC2", note=f"design torque {tw['torque_nm']:.1f} N m (twist_design.json drive)")
    if bld.get("axial"):
        add(gW, "screwed bearing cover (clamps the lower outer ring)", 1, "custom", "6061-T6", "milled on the DMC2", g_of(ann(so, D - 4, 3.0), "6061-T6"),
            "computed", "annulus sleeve OD / (D - 4) x 3 mm [design]", src=bsrc + ".axial", route="DMC2")
        add(gW, f"shaft retaining ring DIN 471, {sh['od_mm']:g} mm", 2, "bought", "spring steel", "bought finished", 1.0, "estimated",
            "[design] unit mass, unsourced", spec=f"DIN 471 {sh['od_mm']:g} x 1.2; grooves in the shaft cut by the shaft supplier", src=bsrc + ".axial")
        add(gW, f"wave spring for the floating upper outer ring, {D:g} mm", 1, "bought", "spring steel", "bought finished", 1.0, "estimated",
            "[design] unit mass, unsourced", spec=f"wave spring for a {D:g} mm bearing outer ring, {bld['axial'].get('preload_n')} N preload", src=bsrc + ".axial")
    else:
        add(gW, "inner-ring spacer tube between the bearings (sets axial play)", 1, "custom", "6061-T6 tube", "bought tube cut and faced on the DMC2",
            g_of(ann(sh["od_mm"] + 4, sh["od_mm"], tw["spacing_mm"] - b[0]["width_mm"]), "6061-T6"), "computed",
            "annulus 29 / 25 x (spacing - bearing width) [design]", src="[design] bearings clamped between the two hubs (adr-0024 D3c)",
            route="DMC2 (facing)")
        add(gW, "bearing clamp ring (outer rings), screwed", 2, "custom", "6061-T6", "milled on the DMC2", g_of(ann(so, D - 4, 3.0), "6061-T6"),
            "computed", "annulus sleeve OD / (D - 4) x 3 mm [design]", src="adr-0024 D3(c)", route="DMC2")
    stopF = tw["stop_force_n"]
    pad_d = math.sqrt(4 * stopF / CV["uhmw_allow_mpa"] / math.pi)
    add(gW, f"twist stop pad, UHMW-PE d {pad_d:.1f} x 2 mm, on the sleeve's stop faces (each way)", 2, "custom", "UHMW-PE sheet",
        "cut from bought sheet, faced on the DMC2", g_of(cyl(pad_d, 2.0), "UHMW-PE"), "computed",
        f"pad area = stop force {stopF:.0f} N / UHMW allowable {CV['uhmw_allow_mpa']} MPa", src="twist_design.json drive.stop_force_n",
        route="DMC2 (facing)")
    # --- fasteners
    gF = "7 fasteners (class)"
    fg = CV["fastener_g"]
    n_cart = sum(u["n_units"] for u in springs if not u["open"])
    nplates = 2 * npiv
    fast = {
        "M3 socket screw": nplates * CV["plate_screws"] + nper * npiv + 2 * 4,
        "M3 heat-set insert": nplates * CV["plate_screws"] + nper * npiv,
        "3 mm hardened dowel": nplates * CV["plate_dowels"],
        "5 mm shoulder bolt (ISO 7379)": 2 * n_cart,
        "M4 heat-set insert": 2 * n_cart + 4 + 4,
        "internal retaining ring (DIN 472)": 2 * n_cart,
        "M4 socket screw": 4 + 4 + 2 + 2,
    }
    for k in sorted(fast):
        add(gF, k, fast[k], "bought", "steel or brass", "bought finished", fg[k], "estimated", C["fastener_g"][1],
            spec={"M3 socket screw": "ISO 4762 M3 x 8 to 10, A2 or 12.9 (adr-0024 D6)",
                  "M3 heat-set insert": "brass heat-set insert M3 for thermoplastics",
                  "3 mm hardened dowel": "ISO 8734 3 m6 x 8 (adr-0024 D5)",
                  "5 mm shoulder bolt (ISO 7379)": "ISO 7379 shoulder 5 x 10 to 16, thread M4 (spring-unit pins)",
                  "M4 heat-set insert": "brass heat-set or pressed insert M4 (spring bosses, sleeve and flange)",
                  "internal retaining ring (DIN 472)": "DIN 472 ring for the cartridge bore (size per unit)",
                  "M4 socket screw": "ISO 4762 M4 (sleeve to block, flange to lower piece, hub clamps)"}[k],
            src="[design] counts: plates 3 screws + 2 dowels each, pads 1 screw, spring units 2 pins + 2 inserts + 2 rings, twist 16 M4 / 8 M3")
    meta = {"pivot_levels": [n for n, _ in piv], "n_pivot_levels": npiv, "levels_without_pivot": lost, "cup_material": cup,
            "open_spring_level_axes": [{"level": u["level"], "axis": u["axis"], "units_needed": u["n_units"],
                                        "shortfall_mm": u.get("shortfall_mm"), "source": u["source"]} for u in open_units],
            "anti_twist_below": {"chosen": anti["recommended"], "open": anti_open, "key": anti["key"], "rule": anti.get("rule"),
                                 "totals": anti.get("totals")},
            "vertebra_mass_g": dict(zip(vnames, [rnd(x) for x in m_v])), "tube_len_mm": dict(zip(vnames, [rnd(x) for x in tube_len]))}
    return meta


# ------------------------------------------------------------------------------------------------------------ tolerances
def capability(I):
    sh = I["mat"]["shop"]
    now = sh["capability_assumed_now"]
    q = sh["qualification_thresholds_adr0022"]
    cl = {
        "position_one_setup": (now["position_one_setup_mm"]["value"], q["position_mm_over_75"]["value"], "adr-0022 T1 axes (D5)"),
        "position_between_setups": (now["position_between_setups_mm"]["value"], q["coaxial_across_flip_mm"]["value"], "adr-0022 T3 coaxiality across a flip (D7)"),
        "bore_dia": (now["interpolated_bore_dia_mm"]["value"], q["bore_dia_mm"]["value"], "adr-0022 T3 bores (D7)"),
        "bore_roundness": (now["bore_roundness_mm"]["value"], q["bore_roundness_mm"]["value"], "adr-0022 T3 bores (D7)"),
        "flatness_per_100": (now["flatness_mm_per_100"]["value"], q["flatness_mm_per_100"]["value"], "adr-0022 T2 flatness (D6)"),
        "wall_thickness": (2 * q["wall_thickness_mm"]["value"], q["wall_thickness_mm"]["value"], "adr-0022 T4 cut test (D8)"),
        "sphere_form": (now["position_one_setup_mm"]["value"], q["position_mm_over_75"]["value"], "adr-0022 T1 axes (D5)"),
        "coaxial_one_setup": (2 * q["coaxial_one_setup_mm"]["value"], q["coaxial_one_setup_mm"]["value"], "adr-0022 T3 bores (D7)"),
        "coaxial_across_flip": (None, q["coaxial_across_flip_mm"]["value"], "adr-0022 T3 coaxiality across a flip (D7)"),
        "reamed_h7_3_5": (0.0, 0.0, "adr-0022 T3 reamed 3 and 5 H7 (D7)"),
        "print_dimension": (None, 0.2, "rm.v1-printing-qualified (adr-0021 D5b)"),
        "bought_sheet_thickness": (None, None, "sheet thickness tolerance as bought: unsourced"),
        "turned_od": (None, None, "no lathe (adr-0021 D3b); no grinding (shop.not_available)"),
        "undercut_needs_tool": (None, None, "tool not on the list (materials.json shop.machines.tooling)"),
    }
    src = {"now": "materials.json shop.capability_assumed_now (adr-0024 D2)", "after": "materials.json shop.qualification_thresholds_adr0022",
           "derived": "wall_thickness now = 2 x the T4 wall threshold and coaxial_one_setup now = 2 x the T3 threshold (adr-0022 D1: thresholds are half the bands) [derived]; "
                      "sphere_form = position in one setup (shop-capability.md: form error comes from the machine's position)"}
    return cl, src


def verdict(cls, need, cl, length_mm=None):
    now, after, step = cl[cls]
    if cls == "flatness_per_100" and length_mm:
        now = max(now * length_mm / 100.0, 0.01)
        after = max(after * length_mm / 100.0, 0.01)
    if cls == "reamed_h7_3_5":
        return "holds", now, after, step
    if now is not None and need >= now - 1e-12:
        return "holds", now, after, step
    if after is not None and need >= after - 1e-12:
        return "holds after", now, after, step
    return "cannot hold", now, after, step


def tolerance_rows(I, meta, springs, tw):
    det = I["detail"]
    T = {t["part"]: t for t in det["tolerances"]}
    cl, clsrc = capability(I)
    rows = []

    def row(part, feature, need_text, need_half, cls, why, length_mm=None, remedy=None, remedy_in_house=None, remedy_need=None,
            remedy_cls=None, waits_extra=None, machined_part=True, src=""):
        v, now, after, step = verdict(cls, need_half, cl, length_mm)
        r = {"part": part, "feature": feature, "need": need_text, "need_half_band_mm": need_half, "class": cls,
             "shop_now_mm": now, "after_qualification_mm": after, "qualification": step, "verdict_as_drawn": v, "why": why,
             "remedy": None, "remedy_in_house": None, "verdict": None, "waits_on": [], "source": src}
        if v == "holds":
            r["verdict"] = "holds"
        elif v == "holds after":
            r["verdict"] = f"holds after {step}"
            r["waits_on"].append(step)
        else:
            r["remedy"] = remedy
            r["remedy_in_house"] = bool(remedy_in_house)
            if remedy_in_house and remedy_cls:
                v2, n2, a2, s2 = verdict(remedy_cls, remedy_need, cl)
                r["remedy_class"] = remedy_cls
                r["remedy_need_half_band_mm"] = remedy_need
                if v2 == "holds":
                    r["verdict"] = "holds with the remedy"
                elif v2 == "holds after":
                    r["verdict"] = f"holds with the remedy after {s2}"
                    r["waits_on"].append(s2)
                else:
                    r["verdict"] = "cannot hold: remedy also fails"
                    r["remedy_in_house"] = False
            elif remedy_in_house:
                r["verdict"] = "holds with the remedy"
            else:
                r["verdict"] = "cannot hold in house: " + (remedy or "no remedy")
        if waits_extra:
            r["waits_on"] += waits_extra
        r["waits_on"] = sorted(set(r["waits_on"]))
        r["g1_ok"] = not r["verdict"].startswith("cannot")
        rows.append(r)

    dome = T["dome (6061, milled with its plate)"]
    cupt = T["cup (POM, milled)"]
    drmax = dome["numbers"]["dr_max_mm"]
    seat_mean = sum(c["seat_od_mm"] for c in [l["chosen"] for l in det["pivot_fit"]["levels"]]) / 9.0
    row("dome with its end plate", "sphere radius as drawn", dome["tolerance"], 0.015, "sphere_form",
        "detail.json tolerances[dome]: band 0.03 mm", remedy="cut the cup to the measured dome (select-fit pair, row below); the per-part band is then not needed",
        remedy_in_house=True, remedy_need=drmax / 4.0, remedy_cls="sphere_form",
        src="detail.json tolerances[0]")
    row("dome and cup, as a pair", "radial mismatch dr = cup radius - dome radius", f"0 <= dr <= {drmax:.3f} mm",
        drmax / 2.0, "sphere_form", f"detail.json tolerances[0].numbers.dr_max_mm = {drmax:.4f}; target dr at mid-band {drmax/2:.3f}. "
        "Capability = the sum of two parts' sphere errors (twice the one-part band). Measuring: the dome across its equator with the micrometer "
        f"(0.00005 in = 0.0013 mm, under a tenth of the band, {drmax/10:.3f} mm, adr-0024 D8); the shop cannot gauge the cup's radius, so check its contact "
        "by bluing against the measured dome", remedy=None,
        src="detail.json tolerances[0], [1]")
    # the pair row: capability of a pair is twice one part's: re-verdict by hand-coded class doubling
    pr = rows[-1]
    now2, after2 = 2 * cl["sphere_form"][0], 2 * cl["sphere_form"][1]
    pr["shop_now_mm"], pr["after_qualification_mm"] = now2, after2
    if pr["need_half_band_mm"] >= now2:
        pr["verdict_as_drawn"] = pr["verdict"] = "holds"
        pr["waits_on"] = []
    elif pr["need_half_band_mm"] >= after2:
        pr["verdict_as_drawn"] = "holds after"
        pr["verdict"] = f"holds after {cl['sphere_form'][2]} (cup cut to the measured dome)"
        pr["waits_on"] = [cl["sphere_form"][2]]
    else:
        pr["verdict_as_drawn"] = "cannot hold"
        pr["verdict"] = "cannot hold in house: lap the pair (no lapping kit listed) or let the plastic bed in"
        pr["g1_ok"] = False
    row("cup", "sphere radius as drawn", cupt["tolerance"], 0.025, "sphere_form", "detail.json tolerances[cup]: band 0.05 mm",
        remedy="cut to the measured dome (pair row)", remedy_in_house=True, remedy_need=drmax / 4.0, remedy_cls="sphere_form",
        src="detail.json tolerances[1]")
    run_fit = I["twist"]["constants"].get("facet_running_fit_mm", 0.1)
    if any(r["item"].startswith("dome key pin") for r in ROWS):
      row("cup", "dome-key slot width (pin 5 mm)", f"running clearance {run_fit} mm, +/-{run_fit/2:g} mm",
        run_fit / 2.0, "position_one_setup", "[design] the same 0.1 mm running fit as the facets (twist_design.json constants.facet_running_fit_mm)",
        src="twist_design.json lower_column_lock.dome_key")
    seat = T["cup seat in the lower plate, 1.0 to 1.5 mm rim"]
    row("cup plate with rim", "cup pocket diameter", seat["tolerance"].split(";")[0], 0.015, "bore_dia",
        "detail.json tolerances[cup seat]: +0.02/+0.05 is a 0.03 band; no radial preload on the plastic", src="detail.json tolerances[2]")
    row("cup plate with rim", "cup pocket depth (pivot height)", "+/-0.02 mm", 0.02, "position_one_setup",
        "detail.json tolerances[cup seat] (status: guess); depth moves the pivot height, a second-order path term (same row)",
        remedy="design change: widen to +/-0.05 mm (detail.json calls +/-0.02 a guess and says depth moves only the second-order path term); "
               "or measure the pocket and face the cup's back to suit, which still needs +/-0.02 on one part", remedy_in_house=False,
        src="detail.json tolerances[2]")
    ep = T["end plates (6061 or 7075, milled)"]
    for part in ("dome with its end plate", "cup plate with rim"):
        row(part, "plate thickness", "+/-0.05 mm", 0.05, "wall_thickness", "detail.json tolerances[end plates]: stress goes as 1/t^2",
            src="detail.json tolerances[5]")
        row(part, "plate flatness", f"0.02 mm over about {seat_mean:.0f} mm", 0.02, "flatness_per_100",
            "detail.json tolerances[end plates]; band scaled with length over 100 mm, floor 0.01 mm [design]", length_mm=seat_mean,
            src="detail.json tolerances[5]")
        row(part, "dowel holes 3 mm (plate to vertebra)", "3 H7 reamed", 0.0, "reamed_h7_3_5", "adr-0024 D5: two dowels per interface", src="adr-0024 D5")
    ct = T["centre tube (6061 16 x 13, bought, cut, faced)"]
    row("centre tube 16 x 13 (bought stock, faced)", "length", "+/-0.1 mm", 0.1, "position_between_setups",
        "detail.json tolerances[centre tube]: 614 N of preload per 0.1 mm, taken out by the adjusters", src="detail.json tolerances[4]")
    row("centre tube 16 x 13 (bought stock, faced)", "end faces parallel", "0.02 mm over 16 mm", 0.02, "flatness_per_100",
        "detail.json tolerances[centre tube]", length_mm=16.0, src="detail.json tolerances[4]")
    lv = T["tendon tube positions (print bores and bushes)"]
    ew = lv["numbers"]["e_worst_mm"]
    row("printed vertebra", "tendon tube position (lever from the pivot)", f"+/-{ew:.3f} mm all one way (detail.json e_worst_mm)", ew,
        "print_dimension", "detail.json tolerances[tendon tube positions].numbers; a lever error adds a pair mismatch e (1 + 0.57) x angle against a 0.4 mm budget",
        remedy="locate the bushes from milled holes in the metal plate (one-setup position +/-0.05 mm)", remedy_in_house=True, remedy_need=ew,
        remedy_cls="position_one_setup", waits_extra=["rm.v1-printing-qualified (adr-0021 D5b)"], src="detail.json tolerances[3]")
    bu = T["mouth bushes (bought flanged, 6 mm bore)"]
    row("printed vertebra", "bush bore in the print (press, no glue)", "0.1 to 0.2 mm under the bush OD: +/-0.05 mm", 0.05, "print_dimension",
        "detail.json tolerances[mouth bushes] (status: guess)", remedy="print the bore undersize and interpolate it to size on the DMC2 (bore +/-0.03 mm)",
        remedy_in_house=True, remedy_need=0.05, remedy_cls="bore_dia",
        waits_extra=["rm.v1-press-fits (adr-0024 D3b, D8: press fits wait)", "rm.v1-printing-qualified (adr-0021 D5b)"], src="detail.json tolerances[6]")
    row("printed vertebra", "dowel holes 3 mm for the end plates", "3 H7", 0.0, "reamed_h7_3_5", "print undersize, ream with the 3 mm reamer on hand (adr-0024 D5)",
        waits_extra=["rm.v1-printing-qualified (adr-0021 D5b)"], src="adr-0024 D5")
    pads = T["stop pads and backings"]
    row("stop pad, UHMW-PE", "pad thickness", "+/-0.05 mm", 0.05, "bought_sheet_thickness", "detail.json tolerances[stop pads]; sheet thickness tolerance as bought is unsourced, so the sheet alone is taken as not holding it",
        remedy="face each pad to thickness on the DMC2 (Z in one setup)", remedy_in_house=True, remedy_need=0.05, remedy_cls="position_one_setup",
        src="detail.json tolerances[7]")
    row("stop pad backing", "pocket depth", "+/-0.05 mm", 0.05, "position_one_setup", "detail.json tolerances[stop pads]", src="detail.json tolerances[7]")
    # spring cartridges
    seen = set()
    for u in springs:
        if u["open"]:
            continue
        crow = u["cat"] or {}
        if crow.get("type") == "disc" and u["stack"]:
            # preload deflection of one stack = fraction x life deflection per disc x discs in series
            nser = int(u["stack"].replace(" ", "").split("x")[-2].rstrip("s"))
            pre = CV["disc_preload_frac"] * crow["life_defl_mm"] * nser
        else:
            pre = CV["die_preload_mm"]
        name = f"cartridge for {u['level']} {u['axis']}, {u['part_no']}" + (f" ({u['stack']})" if u["stack"] else "")
        need = CV["preload_tol_frac"] * pre
        row(name, "internal length (sets the spring preload)", f"preload {pre:.3f} mm +/-25 %: +/-{need:.3f} mm", need, "position_between_setups",
            "[design] preload within +/-25 %; disc preload 20 % of the life deflection (spring_room.json design_constants.disc_preload_frac), die 1.0 mm (die_preload_mm)",
            remedy="shim at assembly: measure the stack height under the bench press and add bought shim washers (0.05 mm steps)",
            remedy_in_house=True, remedy_need=0.025, remedy_cls="position_one_setup", src=u["source"])
        rows[-1]["unit_key"] = f"{u['level']} {u['axis']}"
    row("spring cartridge washers", "washer OD in the tube bore (guide fit)", "clearance 0.1 to 0.2 mm on the measured tube bore: +/-0.05 mm", 0.05, "bore_dia",
        "[design] sliding guide, no binding over the stroke; tube bore of drawn stock is unsourced, so washers are cut to the measured bore", src="spring_room.json units")
    row("spring cartridge tube", "internal retaining-ring grooves (an undercut)", "DIN 472 groove width and depth", 0.05, "undercut_needs_tool",
        "adr-0024 D7(d): no undercuts except what a slot, keyseat or chamfer cutter reaches; no slot cutter is on the tooling list",
        remedy="buy a slot (keyseat) cutter sized for the groove and interpolate it inside the tube (adr-0024 D7d); or replace the rings by a screwed end flange",
        remedy_in_house=True, waits_extra=["tooling to buy: a slot (keyseat) cutter"], src="spring_room.json units.centring_cartridge.parts")
    row("spring cartridge washers and eyes", "rod and pin holes 5 mm", "5 H7 reamed", 0.0, "reamed_h7_3_5", "5 mm shoulder bolt as rod and pins (adr-0024 D5b reamer on hand)",
        src="spring_room.json units.centring_cartridge.process")
    # twist joint
    b = tw["bearings"]
    D = b[0]["od_mm"]
    hr = (tw["buildable"] or {}).get("housing_remedy") or {}
    if hr.get("bore_mm"):
        blo, bhi = hr["bore_mm"]
        lo_cl, hi_cl = blo - D, bhi - D
        bsrc = f"twist_design.json per_level.{tw['level']}.buildable.housing_remedy.bore_mm"
    else:
        lo_cl, hi_cl = CV["anaerobic_clearance_mm"]
        bsrc = "bom.json constants.anaerobic_clearance_mm [design placeholder]"
    hb = (hi_cl - lo_cl) / 2.0
    row("bearing sleeve", f"bearing seats {D:g} mm (clearance + low-strength anaerobic retainer, adr-0024 D3a, f)",
        f"{D:g} +{lo_cl:.3f}/+{hi_cl:.3f} mm: +/-{hb:.3f} mm", hb, "bore_dia",
        "adr-0024 D3(a): clearance fit plus retainer; interference (the maker's N7 or M7 for a rotating outer ring) waits for rm.v1-press-fits "
        "and is under the mill's band; the retainer's own clearance range is unsourced until the compound is chosen", src=bsrc)
    it6 = 0.016
    row("bearing sleeve", "seat roundness", f"<= {it6} mm (IT6 at 30 to 50 mm, unsourced recall)", it6, "bore_roundness",
        "[design] roundness within IT6 for a ball bearing housing (recalled, unsourced)", src="unsourced")
    sp = tw["spacing_mm"]
    mis_left = tw["misalign_limit_arcmin"] - (tw["misalign_steel_arcmin"] or 0.0)
    off_allow = sp * math.tan(math.radians(mis_left / 60.0))
    depth_needed = b[-1]["centre_above_joint_mm"] + b[-1]["width_mm"] / 2.0 - (b[0]["centre_above_joint_mm"] - b[0]["width_mm"] / 2.0) + 3.0
    one_side = depth_needed <= 4 * CV["rig_reach_tool_mm"]
    cls_coax = "coaxial_one_setup" if one_side else "coaxial_across_flip"
    row("bearing sleeve", "two seats coaxial", f"offset <= {off_allow:.4f} mm over {sp:g} mm (misalignment left {mis_left:.2f} arcmin)", off_allow, cls_coax,
        f"misalignment limit {tw['misalign_limit_arcmin']} arcmin less the shaft's own {tw['misalign_steel_arcmin']} arcmin (twist_design.json, steel shaft); "
        f"the seats are {depth_needed:.1f} mm apart end to end, against a {4*CV['rig_reach_tool_mm']:.0f} mm pocket reach for the 10 mm tool (adr-0024 D7c): "
        + ("one setup" if one_side else "cut from both ends (flip)"), src="twist_design.json loads_detail options shaft")
    rows[-1]["one_setup_reachable"] = one_side
    rows[-1]["depth_needed_mm"] = depth_needed
    row("hollow shaft (bought)", "bearing seats on the shaft OD", f"{tw['shaft']['od_mm']:g} h6 (ground)", 0.0065, "turned_od",
        "needs a turned and ground OD", remedy="buy a precision ground hollow shaft, flats/keyways by the supplier; retained with low-strength anaerobic compound (adr-0024 D3a)",
        remedy_in_house=False, src="adr-0021 D2a, D3b")
    rows[-1]["bought_instead"] = True
    rows[-1]["g1_ok"] = True
    rows[-1]["verdict"] = "not made in house: bought (adr-0021 D2a); see the purchase spec"
    row("lower clamp, stop collar and drive hub", "D-bore or clamp bore on the shaft flats", "25 +0.01/+0.06 mm, flat +/-0.03 mm", 0.025, "bore_dia",
        "[design] slip fit on h6 with the flats taking the torque", src="twist_design.json drive.interface")
    row("lower clamp, stop collar and drive hub", "bolt circle for the drive or the lower piece", "+/-0.05 mm", 0.05, "position_one_setup",
        "[design] two dowels and screws, adr-0024 D5", src="adr-0024 D5")
    if not (tw["buildable"] or {}).get("axial"):
      row("inner-ring spacer", "length against the sleeve's shoulder spacing (axial play)", "+/-0.025 mm", 0.025, "position_between_setups",
        "[design] axial play under 0.05 mm", remedy="face the spacer to the measured shoulder spacing (select-fit, Z in one setup)",
        remedy_in_house=True, remedy_need=0.025, remedy_cls="position_one_setup", src="adr-0024 D3c")
    return rows, {"classes": {k: {"now_mm": v[0], "after_mm": v[1], "step": v[2]} for k, v in cl.items()}, "sources": clsrc}


def g1_by_part(bom, tol):
    parts = {}
    for r in bom:
        if not r["machined_by_joe"]:
            continue
        parts[r["item"]] = {"group": r["group"], "process": r["process"], "route": r["route"], "waits_on": list(r["waits_on"])}
    # attach tolerance rows by a part-name key
    def match(tpart, item):
        t = tpart.lower()
        i = item.lower()
        if t.startswith("dome and cup"):
            return i.startswith("dome") or i.startswith("cup,")
        if t == "cup":
            return i.startswith("cup,")
        if t.startswith("cup plate"):
            return i.startswith("cup plate")
        if t.startswith("dome"):
            return i.startswith("dome")
        if t.startswith("centre tube"):
            return i.startswith("centre tube")
        if t.startswith("printed vertebra"):
            return i.startswith("printed vertebra")
        if t.startswith("stop pad backing"):
            return i.startswith("stop pad backing")
        if t.startswith("stop pad, uhmw"):
            return i.startswith("stop pad, uhmw") or i.startswith("twist stop pad") or i.startswith("facet stop pad")
        if t.startswith("bearing sleeve"):
            return i.startswith("bearing sleeve")
        if t.startswith("lower clamp, stop collar and drive hub"):
            return i.startswith("lower clamp") or i.startswith("stop collar") or i.startswith("drive hub")
        if t.startswith("inner-ring spacer"):
            return i.startswith("inner-ring spacer")
        return False
    out = []
    for item, p in sorted(parts.items()):
        rows = [r for r in tol if match(r["part"], item)]
        if "cartridge body" in item:
            pn = item.split(": ")[0]
            rows = [r for r in tol if r["part"].startswith("spring cartridge") or
                    (r["part"].startswith("cartridge for") and r.get("unit_key") == pn)]
        waits = sorted(set(p["waits_on"] + [w for r in rows for w in r["waits_on"]]))
        fails = [r["feature"] for r in rows if not r["g1_ok"]]
        if p["route"] and p["route"].startswith("DMC2") and not any("adr-0022" in w for w in waits):
            waits.append("rm.v1-dmc2-qualified (adr-0022 T0-T4) before a functional part")
        out.append({"part": item, "group": p["group"], "route": p["route"], "process": p["process"], "tolerance_rows": len(rows),
                    "waits_on": sorted(set(waits)), "failing_features": fails, "g1": "pass" if not fails and p["route"] else "FAIL"})
    return out


# ------------------------------------------------------------------------------------------------------------ totals
def totals(bom, I):
    parts = sum(r["count"] for r in bom)
    kinds = sum(r["kinds"] for r in bom)
    custom = [r for r in bom if r["make_or_buy"] == "custom"]
    bought = [r for r in bom if r["make_or_buy"] == "bought"]

    def proc_key(p):
        p = p.lower()
        if p.startswith("bought stock cut to length"):
            return "bought stock cut to length"
        if p.startswith("printed"):
            return "printed"
        if "milled on the dmc2" in p or "faced on the dmc2" in p or "faced to thickness on the dmc2" in p or p.startswith("bought tube cut and faced"):
            return "milled on the DMC2"
        if "cut to length" in p:
            return "bought stock cut to length"
        return "bought finished"
    by_proc = {}
    for r in custom:
        k = proc_key(r["process"])
        by_proc[k] = by_proc.get(k, 0) + r["count"]
    bproc = {}
    for r in bought:
        k = proc_key(r["process"])
        bproc[k] = bproc.get(k, 0) + r["count"]
    mass = sum(r["mass_g"] for r in bom)
    by_group = {}
    for r in bom:
        g = by_group.setdefault(r["group"], {"parts": 0, "kinds": 0, "mass_g": 0.0})
        g["parts"] += r["count"]
        g["kinds"] += r["kinds"]
        g["mass_g"] += r["mass_g"]
    core_groups = [g for g in by_group if g[0] in "1234"]
    core = {"parts": sum(by_group[g]["parts"] for g in core_groups), "kinds": sum(by_group[g]["kinds"] for g in core_groups),
            "mass_g": sum(by_group[g]["mass_g"] for g in core_groups)}
    core_fast = core.copy()
    priced = [r for r in bom if isinstance(r["price"], str) and "per piece" in r["price"]]
    priced_sum = sum(float(r["price"].split(" ")[0]) * r["count"] for r in priced)
    r2 = I["r2parts"]["families"]["B_custom_core"]["totals"]
    r1 = I["r2parts"]["round1_k2b"]
    est_mass = sum(r["mass_g"] for r in bom if r["mass_basis"] == "estimated")
    t = {"parts": parts, "kinds": kinds, "custom_parts": sum(r["count"] for r in custom), "custom_by_process": by_proc,
         "bought_parts": sum(r["count"] for r in bought), "bought_by_process": bproc, "mass_kg": mass / 1000.0,
         "mass_estimated_share": est_mass / mass if mass else 0.0, "by_group": by_group,
         "core_like_round2": {"groups": core_groups, **core, "mass_kg": core["mass_g"] / 1000.0,
                              "note": "pivots, vertebrae and core, stops, tendons: round 2's B_custom_core scope (no springs, twist joint or fasteners; round 2 had a cast ring and counted M3 screws only in other families)"},
         "bought_rows": len(bought), "bought_rows_priced": len(priced), "bought_rows_not_priced": len(bought) - len(priced),
         "priced_sum_currency_not_stated": priced_sum,
         "price_note": "only the HPC Europe die springs carry a listed price (currency not stated in the fetched catalogue, fetch-summary); everything else is not priced",
         "round2_b_custom_core": {"mass_kg": r2["mass_g"] / 1000.0, "parts": r2["parts"], "kinds": r2["kinds"], "source": "dg-006 parts.json families.B_custom_core.totals"},
         "round1_k2b": {"mass_kg": r1["mass_kg"], "parts": r1["parts"], "kinds": r1["kinds"], "source": "dg-006 parts.json round1_k2b (includes the twist shaft and a 150 g allowance)"}}
    t["vs_round2"] = {"parts": parts - r2["parts"], "kinds": kinds - r2["kinds"], "mass_kg": mass / 1000.0 - r2["mass_g"] / 1000.0}
    t["vs_round1"] = {"parts": parts - r1["parts"], "kinds": kinds - r1["kinds"], "mass_kg": mass / 1000.0 - r1["mass_kg"]}
    t["core_vs_round2"] = {"parts": core["parts"] - r2["parts"], "kinds": core["kinds"] - r2["kinds"], "mass_kg": core["mass_g"] / 1000.0 - r2["mass_g"] / 1000.0}
    return t


# ------------------------------------------------------------------------------------------------------------ test plan numbers
def test_plan(I, meta, springs, tw, tol, g1parts):
    det = I["detail"]
    sp = I["springs"]["recommended"]
    summ = sp["detail"]["squeeze"]
    mat = I["mat"]
    cupm = meta["cup_material"]["chosen"]
    mkey = {"PET-P (Ertalyte TX)": "pet_p_tx", "POM-C": "pom_c", "PEEK (Ketron HPV)": "peek_bearing"}[cupm]
    mu = mat["materials"][mkey]["props"]["mu_dynamic_steel"]["value"]
    names = ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
    N_stand = det["headline"]["new_rule_j6"]["standing_squeeze_n"]
    N_peak_lvl = summ["peak_N_pivot_n"]
    r_p = 12.0
    fr = [m * N_stand * r_p / 1000.0 for m in mu]
    wear_row = next(r for r in mat["pivot_cup_sliding"]["rows"] if r["material"] == mkey)
    w6 = wear_row["wear_um_per_1e6_cycles_at_9_6mpa"]
    res_um = CV["lift_wear_res_mm"] * 1000.0
    n_cyc = 10 ** math.ceil(math.log10(4 * res_um / w6 * 1e6))
    hours = n_cyc / CV["walk_hz"] / 3600.0
    per01 = [t for t in det["tolerances"] if t["part"].startswith("centre tube")][0]["numbers"]["preload_per_0_1_mm_n"]
    npiv = meta["n_pivot_levels"]
    allow_total_mm = CV["retension_loss_frac"] * N_stand / per01 * 0.1
    per_cup_um = allow_total_mm / npiv * 1000.0
    retension_cycles = per_cup_um / w6 * 1e6
    verd = next(r for r in mat["pivot_cup_verdict"] if r["material"].startswith(mkey))
    # stage 1 level: the level with the largest standing pressure (detail.pivot_pressure_new)
    ppn = det["pivot_pressure_new"]
    rows = ppn.get("rows") or ppn.get("levels") or []
    # spring unit for stage 1: first chosen unit at the stage-1 level or the first chosen
    chosen = [u for u in springs if not u["open"]]
    sens = I["springs"]["sensitivity"]["by_level"]
    d10 = max(abs(sens[l][k]["d_redistribution_deg"]) for l in sens for k in ("0.9", "1.1"))
    s10 = max(abs(sens[l][k]["d_share"]) for l in sens for k in ("0.9", "1.1"))
    ref = sp["detail"]["holds"] if isinstance(sp["detail"]["holds"], list) else None
    ref_hold = sp["summary"]["ref_hold"]
    err = dict(zip(names, ref_hold["error_deg"]))
    ws = dict(zip(names, sp["detail"]["walking_unsealed"]["level_swing_deg"]))
    pk = dict(zip(names, summ["pressure_peak_mpa"]))
    fe_fit = I["room"]["summary_by_t_full"]["1200"]["levels_fe_fit"]
    lb_fit = I["room"]["summary_by_t_full"]["1200"]["levels_lb_fit"]
    triples = []
    for i in range(len(names) - 2):
        tr = names[i:i + 3]
        triples.append({"levels": tr, "sum_abs_error_ref_hold_deg": sum(abs(err[l]) for l in tr),
                        "largest_peak_pressure_mpa": max(pk[l] for l in tr), "sum_walking_swing_unsealed_deg": sum(ws[l] for l in tr),
                        "stock_units_fit_of_6": sum(l in fe_fit for l in tr) + sum(l in lb_fit for l in tr),
                        "walking_free": all(l in ("L3/4", "L4/5", "L5/S1") for l in tr)})
    best_err = max(triples, key=lambda t: t["sum_abs_error_ref_hold_deg"])
    best_fit = max(triples, key=lambda t: (t["stock_units_fit_of_6"], t["sum_abs_error_ref_hold_deg"]))
    stage1_unit = next((u for u in chosen if u["level"] in best_err["levels"]), chosen[0] if chosen else None)
    dmc2_steps = sorted({w for p in g1parts for w in p["waits_on"] if "adr-0022" in w})
    tp = {
        "squeeze_standing_n": N_stand, "squeeze_standing_key": "detail.json headline.new_rule_j6.standing_squeeze_n",
        "peak_squeeze_by_level_n": dict(zip(names, N_peak_lvl)), "peak_key": "springs.json recommended.detail.squeeze.peak_N_pivot_n",
        "pressure_standing_largest_mpa": det["pivot_pressure_new"]["largest_standing_mpa"], "pressure_standing_key": "detail.json pivot_pressure_new.largest_standing_mpa",
        "pressure_peak_by_level_mpa": pk, "pressure_peak_key": "springs.json recommended.detail.squeeze.pressure_peak_mpa",
        "cup_material": cupm, "mu_range": mu, "mu_key": f"materials.json materials.{mkey}.props.mu_dynamic_steel (fetch-summary, on steel)",
        "friction_torque_expected_nm": fr, "friction_rule": "[design] T = mu x standing squeeze x r_p 12 mm (no spherical-seat factor: unsourced)",
        "wear_um_per_1e6": w6, "wear_key": f"materials.json pivot_cup_sliding.rows[{mkey}].wear_um_per_1e6_cycles_at_9_6mpa",
        "wear_cycles": n_cyc, "wear_hours_at_1hz": hours, "wear_cycles_rule": "[design] the power of ten that makes the expected wear at least 4 x the indicator's 0.0001 in",
        "creep_long_term_allow_mpa": verd["long_term_allow_mpa"], "creep_ratio_at_9_6": verd["ratio_at_9_6"], "creep_key": f"materials.json pivot_cup_verdict[{verd['material']}]",
        "creep_criterion": mat["criteria"]["long_term"].split(".")[0],
        "preload_per_0_1mm_n": per01, "retension_allow_per_cup_um": per_cup_um, "retension_cycles_at_predicted_wear": retension_cycles,
        "retension_rule": "10 % of the standing squeeze over the column's 614 N per 0.1 mm, shared by the cups",
        "g2_dead_band_model_deg": sp["summary"]["g2_dead_band_deg"], "g2_key": "springs.json recommended.summary.g2_dead_band_deg",
        "dead_band_pass_deg": I["springs"]["constants"]["g2_jump_floor_deg"]["value"], "dead_band_pass_key": "springs.json constants.g2_jump_floor_deg",
        "indicator_angle_res_deg": math.degrees(CV["lift_wear_res_mm"] / CV["rig_lever_mm"]),
        "rate_band_frac": 0.10, "rate_band_effect": {"max_abs_d_redistribution_deg": d10, "max_abs_d_share": s10,
                                                      "key": "springs.json sensitivity.by_level.<level>['0.9','1.1']"},
        "stage1_unit": {k: stage1_unit[k] for k in ("level", "axis", "unit", "part_no", "stack", "rate", "breakaway_frac", "source")} if stage1_unit else None,
        "first_slack_fe_nm": sp["summary"]["g2_first_slack_fe_nm"], "slack_stiffness_nm_per_deg": sp["summary"]["g2_least_stiffness_while_slack_nm_per_deg"],
        "taut_stiffness_nm_per_deg": sp["summary"]["g2_least_taut_stiffness_nm_per_deg"],
        "triples": triples, "triple_by_error": best_err["levels"], "triple_by_stock_fit": best_fit["levels"],
        "triple_rule": "[design] the rig goes where the model's sharing error is largest (sum |error| in the reference hold, springs.json recommended.summary.ref_hold.error_deg), "
                       "provided its spring units exist; else the triple with the most stock units",
        "ref_hold_case": "hang lean 60 (springs.json recommended.summary.ref_hold)", "ref_hold_error_deg": err,
        "walking_swing_unsealed_deg": ws, "capstan_worst_pct": 100.0 * det["routing"]["worst_capstan"]["loss_high_mu"],
        "capstan_worst_at": f"{det['routing']['worst_capstan']['tendon']} {det['routing']['worst_capstan']['pose']}",
        "twist": {"level": tw["level"], "option": tw["option"], "s0": tw["s0"], "friction_nm": tw["friction_nm"], "range_each_way_deg": tw["range"]["design_range_each_way_deg"],
                  "stop_deg": tw["stop_deg"], "stop_force_n": tw["stop_force_n"], "stop_radius_mm": tw["stop_radius_mm"], "drive_torque_nm": tw["torque_nm"],
                  "drive_torque_unfactored_nm": tw["drive"].get("unfactored_torque_nm"), "drive_factor": tw["drive"].get("factor_applied"),
                  "misalign_limit_arcmin": tw["misalign_limit_arcmin"], "misalign_shaft_arcmin": tw["misalign_steel_arcmin"],
                  "lock_slop_each_way_deg": tw["anti"]["slop_each_way_deg"], "lock_key": tw["anti"]["key"], "source": tw["source"]},
        "dmc2_steps_needed": dmc2_steps,
    }
    return tp


# ------------------------------------------------------------------------------------------------------------ markdown
def f(x, nd=2):
    if x is None:
        return "-"
    if isinstance(x, (int,)) and not isinstance(x, bool):
        return str(x)
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    return str(x)


def bom_md(out):
    t = out["totals"]
    m = out["meta"]
    g1 = out["g1"]
    tol = out["tolerances"]
    L = []
    L.append("# Spine column, round 3: first bill of materials and tolerances (part C, gate G1)")
    L.append("")
    L.append("Generated by `package/scripts/bom.py` from `package/data/bom.json` and `package/data/tolerances.json`; do not edit by hand. "
             "Keys in brackets. Spring units from " + out["inputs"]["springs"] + "; twist joint from " + out["inputs"]["twist"] + ".")
    L.append("")
    L.append("## For Joe: eight points")
    L.append("")
    cbp = t["custom_by_process"]
    L.append(f"1. **Size.** {t['parts']} parts of {t['kinds']} kinds, {t['mass_kg']:.3f} kg [totals.parts, kinds, mass_kg]. The like-for-like core "
             f"(pivots, vertebrae, stops, tendons: round 2's scope) is {t['core_like_round2']['parts']} parts, {t['core_like_round2']['kinds']} kinds, "
             f"{t['core_like_round2']['mass_kg']:.3f} kg against round 2's {t['round2_b_custom_core']['parts']} / {t['round2_b_custom_core']['kinds']} / "
             f"{t['round2_b_custom_core']['mass_kg']:.3f} kg and round 1's {t['round1_k2b']['parts']} / {t['round1_k2b']['kinds']} / {t['round1_k2b']['mass_kg']:.2f} kg "
             f"[totals.core_like_round2, round2_b_custom_core, round1_k2b]. {100*t['mass_estimated_share']:.0f} % of the mass is estimated, not computed [totals.mass_estimated_share].")
    L.append(f"2. **What you make.** {t['custom_parts']} parts: " + ", ".join(f"{v} {k}" for k, v in sorted(cbp.items())) +
             f" [totals.custom_by_process]. Pivots are {m['n_pivot_levels']} levels ({', '.join(m['pivot_levels'][:1])} to {m['pivot_levels'][-1]}) [meta.pivot_levels]" +
             (f"; {', '.join(m['levels_without_pivot'])} has no pivot because the twist joint takes that plane" if m["levels_without_pivot"] else "") + ".")
    L.append(f"3. **What you buy.** {t['bought_parts']} parts in {t['bought_rows']} lines [totals.bought_parts, bought_rows]: springs (HPC Europe die springs by part number, "
             f"SPIROL disc springs by order code), {out['twist']['n_bearings']} stock {out['bom_twist_bearing']} deep-groove bearings, a ground hollow shaft, cable, liners, bushes and fasteners. "
             f"No maker site could be read directly from here: every bought line is a fetch-summary or a specification to order by.")
    L.append(f"4. **Not priced.** {t['bought_rows_not_priced']} of {t['bought_rows']} bought lines [totals.bought_rows_not_priced]. Only the HPC die springs carry a listed price "
             f"(sum {t['priced_sum_currency_not_stated']:.2f}, currency not stated in the catalogue as fetched) [totals.priced_sum_currency_not_stated].")
    risk = [r for r in tol if r["verdict"].startswith("holds after") or r["verdict"].startswith("holds with the remedy after") or r["verdict"].startswith("cannot")]
    pair = next(r for r in tol if r["part"].startswith("dome and cup"))
    coax = next(r for r in tol if r["feature"] == "two seats coaxial")
    seatb = next(r for r in tol if r["part"] == "bearing sleeve" and r["feature"].startswith("bearing seats"))
    L.append(f"5. **The real tolerance risks.** (a) The dome and cup must match within 0 to {2*pair['need_half_band_mm']:.3f} mm of radius; the mill holds "
             f"+/-{pair['shop_now_mm']:.2f} mm on the pair today and +/-{pair['after_qualification_mm']:.3f} mm after T1: {pair['verdict']}. "
             f"(b) The bearing seats in the twist sleeve: +/-{seatb['need_half_band_mm']:.3f} mm against +/-{seatb['shop_now_mm']:.2f} today: {seatb['verdict']}. "
             f"(c) The two seats coaxial within {coax['need_half_band_mm']:.3f} mm: {coax['verdict']}.")
    fails = [p for p in g1 if p["g1"] == "FAIL"]
    L.append(f"6. **G1 is {out['gates']['G1']['result'].upper()}** [gates.G1]: {out['gates']['G1']['parts_pass']} of {out['gates']['G1']['parts_checked']} made parts have a route; "
             + ("failing: " + "; ".join(f"{p['part']} ({', '.join(p['failing_features'])})" for p in fails) if fails else "none fails") +
             f". With the design-change remedies accepted it would be {out['gates']['G1']['result_if_design_change_remedies_accepted']} "
             f"[gates.G1.result_if_design_change_remedies_accepted]; that is Daedalus's ruling, not taken here. "
             f"{out['gates']['G1']['cup_pocket_depth']['note']} [gates.G1.cup_pocket_depth].")
    steps = out["gates"]["G1"]["qualifications_needed"]
    L.append("7. **Qualify first.** " + "; ".join(steps) + " [gates.G1.qualifications_needed].")
    L.append(f"8. **Nothing is turned.** The only round feature that needs a lathe, the shaft's bearing seats, is bought ground; the cartridge rod is a bought shoulder bolt; "
             f"bushes are bought; every other round feature is interpolated or reamed 3 or 5 mm. Open: {len(m['open_spring_level_axes'])} level-axes have no stock spring unit "
             f"and are not in the totals [meta.open_spring_level_axes]; the cup is {m['cup_material']['chosen']} because POM-C's worst long-term allowable "
             f"{m['cup_material']['candidates'][0]['long_term_allow_mpa_worst']} MPa is under the largest standing pressure {m['cup_material']['largest_standing_mpa']} MPa [meta.cup_material].")
    L.append("")
    L.append("## Totals")
    L.append("")
    L.append("| scope | parts | kinds | mass kg |")
    L.append("|---|---|---|---|")
    for g, v in sorted(t["by_group"].items()):
        L.append(f"| {g} | {v['parts']} | {v['kinds']} | {v['mass_g']/1000:.3f} |")
    L.append(f"| **all** | **{t['parts']}** | **{t['kinds']}** | **{t['mass_kg']:.3f}** |")
    L.append(f"| core like round 2 (groups 1 to 4) | {t['core_like_round2']['parts']} | {t['core_like_round2']['kinds']} | {t['core_like_round2']['mass_kg']:.3f} |")
    L.append(f"| round 2 B_custom_core | {t['round2_b_custom_core']['parts']} | {t['round2_b_custom_core']['kinds']} | {t['round2_b_custom_core']['mass_kg']:.3f} |")
    L.append(f"| round 1 K2b (with its twist shaft and a 150 g allowance) | {t['round1_k2b']['parts']} | {t['round1_k2b']['kinds']} | {t['round1_k2b']['mass_kg']:.3f} |")
    L.append("")
    L.append(f"Custom by process [totals.custom_by_process]: " + ", ".join(f"{k} {v}" for k, v in sorted(cbp.items())) +
             f". Bought by process [totals.bought_by_process]: " + ", ".join(f"{k} {v}" for k, v in sorted(t["bought_by_process"].items())) + ".")
    L.append("")
    if m["open_spring_level_axes"]:
        L.append("Spring level-axes with no stock unit (not in the totals) [meta.open_spring_level_axes]: " +
                 ", ".join(f"{o['level']} {o['axis']}" + (f" (short {o['shortfall_mm']:.1f} mm)" if o.get("shortfall_mm") else "") for o in m["open_spring_level_axes"]) + ".")
        L.append("")
    L.append("## Bill of materials, by sub-assembly [bom]")
    L.append("")
    L.append("| item | count | kinds | bought / custom | material | process | supplier | part number / spec | price | unit g | mass g | mass basis | source |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    cur = None
    for r in out["bom"]:
        if r["group"] != cur:
            cur = r["group"]
            L.append(f"| **{cur}** | | | | | | | | | | | | |")
        pn = r["part_no"] if r["part_no"] not in ("-", "specification only") else ("-" if r["make_or_buy"] == "custom" else "specification only: " + r["spec"])
        if r["part_no"] not in ("-", "specification only") and r["spec"]:
            pn = f"{r['part_no']} ({r['spec']})"
        L.append(f"| {r['item']} | {r['count']} | {r['kinds']} | {r['make_or_buy']} | {r['material']} | {r['process']} | {r['supplier']} | {pn} | "
                 f"{r['price']} | {r['unit_mass_g']:.2f} | {r['mass_g']:.1f} | {r['mass_basis']} | {r['source']} |")
    L.append("")
    L.append("Mass basis: `computed` = volume x density from the geometry named in bom.json `mass_source`; `estimated` = a [design] or carried unit mass. "
             "Densities and their tags are in bom.json `constants.densities`.")
    L.append("")
    L.append("## Tolerances against the shop (G1) [tolerances.json rows]")
    L.append("")
    L.append("Shop today = adr-0024 D2 bands (materials.json shop.capability_assumed_now); after = adr-0022's thresholds (shop.qualification_thresholds_adr0022). "
             "Verdict computed by `bom.py` (rule R3 in its docstring).")
    L.append("")
    L.append("| part | feature | needs | half band mm | shop today | after qualification | verdict | remedy | waits on |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in tol:
        L.append(f"| {r['part']} | {r['feature']} | {r['need']} | {f(r['need_half_band_mm'], 4)} | {f(r['shop_now_mm'], 4) if r['shop_now_mm'] is not None else 'not allowed / not possible'} | "
                 f"{f(r['after_qualification_mm'], 4) if r['after_qualification_mm'] is not None else '-'} | {r['verdict']} | {r['remedy'] or '-'} | {'; '.join(r['waits_on']) or '-'} |")
    L.append("")
    L.append("## Route and G1 per made part [g1]")
    L.append("")
    L.append("| part | route | tolerance rows | waits on | G1 |")
    L.append("|---|---|---|---|---|")
    for p in g1:
        L.append(f"| {p['part']} | {p['process']} | {p['tolerance_rows']} | {'; '.join(p['waits_on']) or '-'} | {p['g1']}" +
                 (f" ({', '.join(p['failing_features'])})" if p["failing_features"] else "") + " |")
    L.append("")
    L.append(f"G1 criterion: {out['gates']['G1']['criterion']}. Result: **{out['gates']['G1']['result']}** [gates.G1.result].")
    L.append("")
    L.append("## Findings")
    L.append("")
    for x in out["findings"]:
        L.append(f"- {x}")
    L.append("")
    return "\n".join(L)


def test_plan_md(out):
    tp = out["test_plan"]
    t = tp["twist"]
    b = out["bom"]
    u = tp["stage1_unit"]
    L = []
    A = L.append
    A("# First physical tests: plan, not build (part E)")
    A("")
    A("Generated by `package/scripts/bom.py` from `package/data/bom.json` key `test_plan`; numbers carry the key they come from. No dates. "
      "A rig is not a functional part (adr-0021 D1), so rig parts may be cut before the DMC2 is qualified, but every number from a rig part made "
      "before adr-0022 T0 to T4 pass is provisional and the confirming runs are repeated on qualified parts.")
    A("")
    A("## Stage 0: what must exist first")
    A("")
    A("- The vertebra design from the Hephaestus 3D model: at least the two or three vertebrae the rig uses, with the cup plate, dome plate, bush and spring bosses placed.")
    A("- DMC2 qualification steps (adr-0022), by name, in the order the parts need them: " + "; ".join(tp["dmc2_steps_needed"]) + " [test_plan.dmc2_steps_needed]. T0 (setup) runs at the start of each of these sessions.")
    A(f"- Cup material bought: {tp['cup_material']} [meta.cup_material.chosen], one bar enough for 3 cups plus spares.")
    A(f"- Spring units chosen ({out['inputs']['springs']}). Stage 1 uses {u['level']} {u['axis']}: {u['unit']} with {u['part_no']}" + (f" {u['stack']}" if u.get('stack') else "") +
      f", rate {u['rate']} N/mm, breakaway {u['breakaway_frac']} of full force [test_plan.stage1_unit]." if u else "- No stock spring unit is chosen: Stage 1 runs without one.")
    A("- Instruments on hand: calipers, 0.0001 in dial indicator and magnetic base, 1-2-3 blocks, micrometers, pin set (materials.json shop.metrology_on_hand). "
      "To buy: a 5 kN load cell with readout (squeeze), an in-line tension scale about 300 kg (tendon), weights and a hanger, a granite plate and height stand "
      "(adr-0022 D9, also needed for the mill). None priced.")
    A("")
    A("## Stage 1: one joint, proof of concept")
    A("")
    A(f"One dome in one cup between two printed vertebra stubs, squeezed by a centre tie (threaded rod and a disc-spring stack through the {out['constants']['plate_bore_mm']['value']:g} mm bore), "
      f"one spring unit across the joint, a 250 mm lever (dg-006 rig plan) on the upper stub. Squeeze {tp['squeeze_standing_n']:.0f} N standing "
      f"[test_plan.squeeze_standing_n = {tp['squeeze_standing_key']}].")
    A("")
    A("| measure | how, how long | expected (key) | pass |")
    A("|---|---|---|---|")
    A(f"| friction torque and breakaway | moment-angle loop on the lever, weights in steps, both directions; 1 h | {tp['friction_torque_expected_nm'][0]:.1f} to {tp['friction_torque_expected_nm'][1]:.1f} N m "
      f"for mu {tp['mu_range'][0]} to {tp['mu_range'][1]} [test_plan.friction_torque_expected_nm; {tp['mu_key']}] | mu at or under {tp['mu_range'][1]}, the top of the maker range |")
    A(f"| creep of the cup at standing squeeze | tie at {tp['squeeze_standing_n']:.0f} N, stub height on the indicator and tie force at 1, 24 and 168 h; 7 days | "
      f"long-term allowable {tp['creep_long_term_allow_mpa']} MPa, ratio {tp['creep_ratio_at_9_6']} at 9.6 MPa [{tp['creep_key']}] | power-law fit of the 1 to 168 h strain "
      f"stays under 1 % at 10^4 h (materials.json criteria.long_term); tie force loss under 10 % at 7 days |")
    A(f"| wear after N cycles | crank 3 deg each way at 1 Hz under the standing squeeze; {tp['wear_cycles']:.0e} cycles = {tp['wear_hours_at_1hz']:.0f} h [test_plan.wear_cycles, wear_hours_at_1hz] | "
      f"{tp['wear_um_per_1e6']} um per 10^6 cycles [{tp['wear_key']}] | measured rate at or under the prediction; it sets the re-tension interval below |")
    A(f"| noise | phone at 0.3 m during the wear run and the reversals | no prediction | no stick-slip squeak or tick at reversal above background |")
    A(f"| spring unit rate and breakaway | unit alone between the stubs, force against stroke on the load cell; 30 min | rate {u['rate'] if u else '-'} N/mm, breakaway {u['breakaway_frac'] if u else '-'} [test_plan.stage1_unit] | "
      f"rate within +/-{100*tp['rate_band_frac']:.0f} %: in the model +/-10 % on one level moves the worst redistribution by at most {tp['rate_band_effect']['max_abs_d_redistribution_deg']:.2f} deg "
      f"and the share by {tp['rate_band_effect']['max_abs_d_share']:.3f} [{tp['rate_band_effect']['key']}] |")
    A(f"| lost motion at reversal | load 0, +M, -M, +M in 10 steps a side; indicator at 250 mm reads {tp['indicator_angle_res_deg']:.4f} deg [test_plan.indicator_angle_res_deg]; 1 h | "
      f"dead band {tp['g2_dead_band_model_deg']} deg [{tp['g2_key']}] | under {tp['dead_band_pass_deg']} deg [{tp['dead_band_pass_key']}] |")
    A("")
    A(f"Re-tension interval if wear is as predicted: 10 % of the squeeze is {tp['retension_allow_per_cup_um']:.1f} um of wear per cup over {out['meta']['n_pivot_levels']} cups "
      f"({tp['preload_per_0_1mm_n']:.0f} N per 0.1 mm), reached after {tp['retension_cycles_at_predicted_wear']:.2e} cycles [test_plan.retension_cycles_at_predicted_wear]. "
      "That is a finding for service: if the measured rate matches, the column is re-tensioned on that interval.")
    A("")
    A("Parts (from the BOM): 1 dome with plate, 1 cup, 1 cup plate, 2 printed stubs, 1 centre tube, 1 spring unit with its springs and cartridge parts, "
      "2 shoulder bolts, plate screws, inserts and dowels. Fixtures (non-functional, printed or cut): bench plate, tie, lever and hanger, crank.")
    A("")
    A(f"A pass lets Joe decide: the pivot family and cup material stand, and the friction, creep and spring numbers replace the fetch-summary ones in the model. "
      f"A fail sends back: friction over {tp['mu_range'][1]} to the cup material (bearing PEEK next, meta.cup_material) or a greased or lined cup; creep over 1 % to a larger seat or "
      f"PEEK; a dead band to the pivot and anchor design (G2); a spring rate off by more than 10 % to the spring selection. Must exist first: the two stubs' design, "
      "the DMC2 steps for the dome and cup (T1 for the sphere pair, T3 for the pocket), the cup bar, one spring unit.")
    A("")
    A("## Stage 2: three levels")
    A("")
    A("Which three [test_plan.triples]:")
    A("")
    A("| levels | sum abs error, reference hold deg | largest peak pressure MPa | walking swing unsealed, sum deg | stock spring units of 6 | walking free |")
    A("|---|---|---|---|---|---|")
    for tr in tp["triples"]:
        A(f"| {', '.join(tr['levels'])} | {tr['sum_abs_error_ref_hold_deg']:.2f} | {tr['largest_peak_pressure_mpa']:.2f} | {tr['sum_walking_swing_unsealed_deg']:.2f} | {tr['stock_units_fit_of_6']} | {'yes' if tr['walking_free'] else 'no'} |")
    A("")
    A(f"Argument: the model's sharing error is largest at {', '.join(tp['triple_by_error'])} [test_plan.triple_by_error], and those are the walking-free levels with the highest peak pressures, "
      f"so that is where the rig settles what one joint cannot. But the stock join leaves their forward/back springs open; the triple with the most stock units is "
      f"{', '.join(tp['triple_by_stock_fit'])} [test_plan.triple_by_stock_fit]. Recommendation [design, rule in test_plan.triple_rule]: build {', '.join(tp['triple_by_error'])} once their "
      f"forward/back units are designed; {', '.join(tp['triple_by_stock_fit'])} is the rig that can be built first if Joe wants one sooner.")
    A("")
    A("What it settles that one joint cannot, with the pass numbers:")
    A("")
    A(f"- Sharing between levels against the solver: hang the reference hold ({tp['ref_hold_case']}) and read each level's angle; model errors " +
      ", ".join(f"{l} {tp['ref_hold_error_deg'][l]:+.2f}" for l in tp["triple_by_error"]) + " deg [test_plan.ref_hold_error_deg]. Pass: each level within the model's angle +/-25 % of its share (ticket Promising band).")
    A(f"- The tendon pair taut through reversal: first slack at {tp['first_slack_fe_nm']['minus']} N m (forward/back, springs.json recommended.summary.g2_first_slack_fe_nm); "
      f"stiffness while slack {tp['slack_stiffness_nm_per_deg']:.1f} against {tp['taut_stiffness_nm_per_deg']:.1f} N m/deg taut. Pass: no dead band over {tp['dead_band_pass_deg']} deg, slack onset within 20 % of the model [design].")
    A("- Stops: each level reaches its pad at the V1 stop angle within 0.3 deg (spec check 7, detail.json tolerances[stop pads]).")
    A(f"- Cable routing losses: tension in and out over a full bend; model worst capstan loss {tp['capstan_worst_pct']:.1f} % at mu 0.2 ({tp['capstan_worst_at']}) [detail.json routing.worst_capstan]. Pass: measured loss at or under it.")
    A("")
    A("Parts: 3 domes, 3 cups, 3 cup plates, 4 printed vertebrae (or 3 and the S1 stub), 3 centre tubes, the spring units for those levels, 6 short tendons with adjusters, bushes and liners for 3 levels, 12 pads and backings. "
      "Must exist first: Stage 1 passed; the three vertebrae designed; the lumbar forward/back spring units designed (none is stock, meta.open_spring_level_axes); T3 qualified for the cup pockets. "
      "A pass lets Joe commit to nine levels; a fail on sharing sends the spring rates back to springs.py, on slack to the preload rule, on routing to the mouth flares (detail.json routing.flares_not_fitting).")
    A("")
    A("## Stage 3: the twist joint on the bench")
    A("")
    A(f"Shaft, two {out['bom_twist_bearing']} bearings, sleeve, hubs and stop at {t['level']} ({t['option']}) [test_plan.twist; {t['source']}].")
    A("")
    A(f"- Bearing seat fits: seats measured with telescoping gauge and micrometer before assembly against the tolerance rows (bom.md); the retainer cures; pass: every seat inside its band.")
    A(f"- Play: radial and axial at the upper hub under +/-50 N [design]; pass: no measurable tilt beyond the misalignment budget {t['misalign_limit_arcmin']} arcmin less the shaft's {t['misalign_shaft_arcmin']} arcmin.")
    A(f"- Friction torque: model {t['friction_nm']:.3f} N m [test_plan.twist.friction_nm]; pass at or under 3 times that [design] (seals and grease add drag the model does not count).")
    A(f"- The stop: drive to {t['stop_deg']} deg each way and load the stop to {t['stop_force_n']:.0f} N at {t['stop_radius_mm']:g} mm [twist_design.json drive]; pass: no pad set over 0.1 deg after 100 hits [design]. "
      f"Range each way {t['range_each_way_deg']} deg.")
    A(f"- Drive interface: hold {t['drive_torque_nm']:.1f} N m on the drive hub flats for 1 min (factored: {t['drive_torque_unfactored_nm']:.1f} N m unfactored "
      f"about the joint axis x{t['drive_factor']:g}; the ticket's 1.5 is on bends only, the package applies it to twist [design]) "
      f"[test_plan.twist.drive_torque_nm, from twist_design.json drive]; pass: no slip or fretting mark.")
    if out["meta"]["anti_twist_below"]["open"]:
        A(f"- Lower-column lock: not chosen yet ({t['lock_key']}.recommended is null); once chosen, twist the column below at the drive torque and read the slop"
          + (f" against the facets' model play {t['lock_slop_each_way_deg']:.2f} deg each way" if t['lock_slop_each_way_deg'] is not None else "") + ".")
    else:
        A(f"- Lower-column lock: twist the column below at the drive torque; model slop {t['lock_slop_each_way_deg']} deg each way [{t['lock_key']}]; pass at or under it.")
    A("")
    sw = sorted({w for p in out["g1"] if p["part"].startswith("bearing sleeve") for w in p["waits_on"]})
    A(f"Must exist first: the block split designed (Hephaestus), the shaft bought, the sleeve's qualification steps ({'; '.join(sw)}) [g1]. A pass lets Joe release the block design; a fail on fits goes back to the seat bands, on friction to the bearing seals, on the stop to the pad size.")
    A("")
    return "\n".join(L)


# ------------------------------------------------------------------------------------------------------------ main
def build():
    I = read_inputs()
    catmap = cat_by_part(I["cat"])
    sprs = None
    snote = None
    if I["spring_set"] is not None:
        sprs, snote = springs_from_set(I["spring_set"], catmap)
    if sprs is None:
        sprs = springs_fallback(I["room"], catmap)
        snote = (snote + "; " if snote else "") + "fallback spring_room.json join at T_full 1200 N (spring_set.json absent)" if I["spring_set"] is None else snote
    tw = twist_spec(I)
    ROWS.clear()
    meta = build_bom(I, sprs, tw)
    bom = [dict(r) for r in ROWS]
    tol, capinfo = tolerance_rows(I, meta, sprs, tw)
    g1 = g1_by_part(bom, tol)
    tot = totals(bom, I)
    quals = sorted({w for p in g1 for w in p["waits_on"]})
    g1_res = "pass" if all(p["g1"] == "pass" for p in g1) else "FAIL"
    gates = {"G1": {"criterion": "every custom part, and every bought part Joe machines, has a route on Joe's equipment (adr-0021) and each critical feature holds now, "
                                 "after a named adr-0022 step, or with an in-house remedy (bom.py R3, R4)",
                    "result": g1_res, "parts_checked": len(g1), "parts_pass": sum(p["g1"] == "pass" for p in g1),
                    "failing": [{"part": p["part"], "features": p["failing_features"]} for p in g1 if p["g1"] == "FAIL"],
                    "rows_waiting_on_qualification": sum(1 for r in tol if r["waits_on"]), "rows": len(tol),
                    "qualifications_needed": quals,
                    "result_if_design_change_remedies_accepted": "pass" if all(
                        r["g1_ok"] or (r["remedy"] or "").startswith("design change") for r in tol) else "FAIL",
                    "design_change_remedies": [f"{r['part']}: {r['feature']}: {r['remedy']}" for r in tol
                                               if not r["g1_ok"] and (r["remedy"] or "").startswith("design change")]}}
    # review 1 (C55): the only failing feature rests on a band detail.json calls a guess; both readings computed
    cl_, _ = capability(I)
    pd_feat = "cup pocket depth (pivot height)"
    seat_t = next(t for t in I["detail"]["tolerances"] if t["part"].startswith("cup seat in the lower plate"))
    pd = {"feature": pd_feat, "class": "position_one_setup", "band_status_in_detail_json": seat_t["status"],
          "shop_now_mm": cl_["position_one_setup"][0], "after_qualification_mm": cl_["position_one_setup"][1],
          "qualification": cl_["position_one_setup"][2]}
    for lab, half in (("0.02", 0.02), ("0.05", 0.05)):
        v_ = verdict("position_one_setup", half, cl_)[0]
        others = all(p["g1"] == "pass" or p["failing_features"] == [pd_feat] for p in g1)
        pd[f"verdict_at_pm_{lab}"] = v_
        pd[f"g1_result_at_pm_{lab}"] = "pass" if (v_ != "cannot hold" and others) else "FAIL"
    pd["note"] = (f"G1 fails on a guessed tolerance: the +/-0.02 mm pocket depth band is '{seat_t['status']}' in detail.json "
                  f"(tolerances[cup seat]); at +/-0.02 G1 is {pd['g1_result_at_pm_0.02']}, at +/-0.05 it is {pd['g1_result_at_pm_0.05']} "
                  f"(one setup holds +/-{pd['after_qualification_mm']:g} mm after {pd['qualification']}, +/-{pd['shop_now_mm']:g} now)")
    gates["G1"]["cup_pocket_depth"] = pd
    findings = []
    lv = [t for t in I["detail"]["tolerances"] if t["part"].startswith("tendon tube")][0]
    if "0.05 mm, tighter" in lv["status"]:
        findings.append(f"detail.json contradicts itself on the tendon tube positions: its status says they need about +/-0.05 mm, but its own numbers allow "
                        f"+/-{lv['numbers']['e_worst_mm']:.3f} mm all one way and give {lv['numbers']['mismatch_at_print_0_2_worst_mm']:.3f} mm worst mismatch at a +/-0.2 mm print "
                        f"against the {lv['numbers']['budget_mm']} mm budget. This BOM uses the numbers (+/-{lv['numbers']['e_worst_mm']:.3f}).")
    pcz = I["detail"]["plate_choice"]
    if pcz.get("one_piece_spool_vertebrae"):
        findings.append(f"End plates: {pcz['recommendation']}. The BOM carries {pcz['thickness_mm']:g} mm plates and a spool row for "
                        f"{' and '.join(pcz['one_piece_spool_vertebrae'])} (detail.json plate_choice).")
    if meta["levels_without_pivot"]:
        findings.append(f"The twist joint at {tw['level']} takes the T9/10 plane, so the column has {meta['n_pivot_levels']} bend pivots, not 9 "
                        f"(twist_design.json t9_10_consequence); the BOM counts {meta['n_pivot_levels']}.")
    findings.append(f"Cup material chosen in code is {meta['cup_material']['chosen']}: the largest standing pivot pressure {meta['cup_material']['largest_standing_mpa']:.2f} MPa "
                    f"(detail.json pivot_pressure_new) is over POM-C's worst long-term allowable {meta['cup_material']['candidates'][0]['long_term_allow_mpa_worst']} MPa.")
    if meta["open_spring_level_axes"]:
        findings.append(f"{len(meta['open_spring_level_axes'])} spring level-axes have no stock unit at T_full 1200 N and are left out of the totals.")
    if meta["anti_twist_below"]["open"]:
        tot_ = meta["anti_twist_below"]["totals"] or {}
        findings.append(f"Anti-twist of the column below is not chosen ({meta['anti_twist_below']['key']}.recommended is null): no part for it is in the BOM. "
                        f"In twist_design.json every option fails somewhere: facets with metal pads all pass = {tot_.get('a_metal_all_pass')}, "
                        f"dome key all pass = {tot_.get('b_all_pass')} (worst POM slot pressure {tot_.get('b_worst_pom_slot_mpa') or 0:.0f} MPa).")
    cx = next((r for r in tol if r["feature"] == "two seats coaxial"), None)
    if cx is not None and not cx.get("one_setup_reachable"):
        cr = (tw["buildable"] or {}).get("custom_parts_routes") or {}
        said = next((v for k, v in cr.items() if k.startswith("sleeve")), None)
        if said and "one setup" in said:
            findings.append(f"twist_design.json says the sleeve's two bearing bores are cut in one setup; with the largest tool on hand (10 mm, pocket depth <= 4 x D = "
                            f"{4 * CV['rig_reach_tool_mm']:.0f} mm, adr-0024 D7c) the far seat at {cx['depth_needed_mm']:.1f} mm is out of reach, so the seats are cut "
                            f"from both ends and their coaxiality waits on adr-0022 T3's flip test (it holds there: need {cx['need_half_band_mm']:.3f} mm against 0.05).")
    findings.append("The cup pocket depth band (+/-0.02 mm, a guess in detail.json) cannot be held in one setup even after T1 (+/-0.025 mm); it fails G1 as drawn. Widening it to +/-0.05 mm "
                    "is a design change for Daedalus to rule on, not done here.")
    tp = test_plan(I, meta, sprs, tw, tol, g1)
    out = {"schema": "dg-007-bom/1", "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/bom.py",
           "inputs": {"springs": snote, "twist": tw["source"], "detail": "package/data/detail.json", "materials": "package/data/materials.json",
                      "round2": "experiments/dg-006-spine-column-r2/package/data/parts.json, levels.json"},
           "constants": {**tagged(C), "densities": {k: {"g_cm3": v[0], "source": v[1]} for k, v in RHO.items()}},
           "rules": __doc__.split("Rules, all fixed before the first run:")[1].strip(),
           "meta": meta, "twist": {k: tw[k] for k in ("level", "option", "source", "bearings", "shaft", "sleeve_od_mm", "s0", "spacing_mm", "friction_nm",
                                                      "misalign_steel_arcmin", "misalign_limit_arcmin", "drive_text", "torque_nm", "stop_deg", "stop_force_n", "stop_radius_mm")}
           | {"n_bearings": len(tw["bearings"])},
           "bom_twist_bearing": tw["bearings"][0]["designation"],
           "bom": bom, "totals": tot, "g1": g1, "gates": gates, "tolerances": tol, "capability": capinfo, "test_plan": tp, "findings": findings}
    return rnd(out)


def write(out):
    def dump(p, obj):
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(obj, fh, indent=1, sort_keys=True, ensure_ascii=False)
            fh.write("\n")
    dump(DATA / "bom.json", out)
    dump(DATA / "tolerances.json", {"schema": "dg-007-tolerances/1", "generated_by": out["generated_by"], "capability": out["capability"],
                                     "rows": out["tolerances"], "g1": out["g1"], "gate": out["gates"]["G1"]})
    with open(PKG / "bom.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(bom_md(out))
    with open(PKG / "test-plan.md", "w", encoding="utf-8", newline="\n") as fh:
        fh.write(test_plan_md(out))


if __name__ == "__main__":
    o = build()
    write(o)
    t = o["totals"]
    print(f"parts {t['parts']} kinds {t['kinds']} mass {t['mass_kg']} kg; custom {t['custom_by_process']}; G1 {o['gates']['G1']['result']}")
