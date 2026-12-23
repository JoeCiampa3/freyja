"""Each set's parts list with count, place, mass, volume and price, and the fit checks on the body.

Mass and volume come from the catalogue where it has them and from data/sets.yaml `estimates` where it does not (each row says
which). Prices are single-unit prices as read, turned to US dollars with the approximate rates of design.currency_to_usd. The fit
checks use the model's foot box and the body ledgers' inner volumes (data/envelope/<body>.yaml, t5).

Writes data/results/totals.json. Entry point: python totals.py
"""
from __future__ import annotations

import math

import yaml

import sensorlib as sl

LEDGER = {"seg.head_neck": "head_neck", "seg.forearm": "forearm_R", "seg.pelvis": "pelvis", "seg.thigh": "thigh_R", "seg.shank": "shank_R", "seg.foot": "foot_R", "seg.thorax": "thorax",
          "seg.abdomen": "abdomen", "seg.upper_arm": "upper_arm_R"}
PER_SIDE = {"seg.thigh", "seg.shank", "seg.foot", "seg.upper_arm", "seg.forearm"}


def volume_cm3(e):
    d, shape = e.get("dims_mm"), e.get("shape", "box")
    if not d or any(v is None for v in d):
        return None
    if shape == "ring":
        return math.pi / 4 * (d[0] ** 2 - d[1] ** 2) * d[2] / 1000
    if shape == "cylinder":
        return math.pi / 4 * d[0] ** 2 * d[2] / 1000
    return d[0] * d[1] * d[2] / 1000


def line(cat, est, fx, part, count, place, role, priced_as=None):
    e = cat[part]
    x = est.get(part, {})
    mass, msrc = (e.get("mass_g"), "catalogue") if e.get("mass_g") is not None else (x.get("mass_g"), "estimate")
    vol = volume_cm3(e)
    vsrc = "catalogue dimensions"
    if x.get("volume_cm3") is not None:
        vol, vsrc = x["volume_cm3"], "estimate"
    pe = cat[priced_as] if priced_as else e
    if vol is None and priced_as:
        vol, vsrc = volume_cm3(pe), f"catalogue dimensions of {priced_as}"
    pr = pe.get("price") or {}
    usd, psrc = None, None
    if pr.get("value") is not None:
        usd, psrc = pr["value"] * fx[pr["currency"]], f"{pr['value']} {pr['currency']}, {pr.get('seller')}, read {pr.get('read_date')}"
    elif x.get("price_usd") is not None:
        usd, psrc = x["price_usd"], "estimate"
    return {"part": part, "priced_as": priced_as or part, "count": count, "place": place, "role": role,
            "mass_g_each": mass, "mass_from": msrc, "volume_cm3_each": vol, "volume_from": vsrc,
            "price_usd_each": usd, "price_from": psrc, "stock": pr.get("stock"),
            "to_be_made": bool(x.get("to_be_made")),
            "has_dated_price_and_stock": bool(pr.get("value") is not None and pr.get("stock")) and not x.get("to_be_made")}


def parts(sid, s, S, cat):
    est, fx, groups = S["estimates"], S["design"]["currency_to_usd"], S["joint_groups"]
    rows = []
    by = {}
    for g in ("leg", "spine", "arm", "toe", "locked"):
        choice = s["joint_angle"][g].partition("@")[0]
        if choice in ("none", "motor-only"):
            continue
        for stem in groups[g]:
            sides = 1 if stem.startswith(("lsj", "tj", "cj")) else 2
            if g == "toe":
                sides *= s.get("toe_encoders", 1)
            key = (choice, S["encoder_places"][stem])
            by[key] = by.get(key, 0) + sides
    for (part, place), n in sorted(by.items()):
        rows.append(line(cat, est, fx, part, n, place, "joint angle"))
    rows.append(line(cat, est, fx, s["imu_pelvis"], 1, "seg.pelvis", "pelvis attitude and rate"))
    rows.append(line(cat, est, fx, s["imu_l1"], 1, "seg.abdomen", "L1 attitude and rate (the spine's lumbar bend)"))
    for x in s["imu_extra"]:
        rows.append(line(cat, est, fx, x["part"], x["count"], x["place"], "foot attitude and landing shock"))
    fo = S["foot_options"][s["foot"]]
    if s["foot"] == "load-cells":
        rows.append(line(cat, est, fx, fo["cell"], 2 * fo["cells_per_foot"], "seg.foot", "floor force", fo.get("priced_as")))
        rows.append(line(cat, est, fx, fo["adc"], 2 * s.get("converters_per_foot", 1), "seg.foot", "load-cell converter"))
    elif s["foot"] == "six-axis":
        rows.append(line(cat, est, fx, fo["sensor"], 2 * fo["per_foot"], "seg.foot", "floor force and moment"))
    for rb in s.get("reader_boards", []):
        x = est["encoder-reader-board"]
        rows.append({"part": "encoder-reader-board", "priced_as": "encoder-reader-board", "count": rb["count"], "place": rb["place"],
                     "role": "reads the locked joints' chips", "mass_g_each": x["mass_g"], "mass_from": "estimate",
                     "volume_cm3_each": x["volume_cm3"], "volume_from": "estimate", "price_usd_each": None, "price_from": None,
                     "stock": None, "to_be_made": True, "has_dated_price_and_stock": False})
    return rows


def main() -> None:
    cat, S = sl.catalogue(), sl.sets()
    mujoco, m, d = sl.load_model()
    mujoco.mj_forward(m, d)
    ankle_z = float(d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "ankle_pdflex_right")][2])
    body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "foot_right")
    g = next(i for i in range(m.ngeom) if m.geom_bodyid[i] == body)
    foot_w = 2 * float(m.geom_size[g][1]) * 1000
    inner = {seg: yaml.safe_load((sl.REPO / "data" / "envelope" / f"{name}.yaml").read_text(encoding="utf-8"))["inner_volume_l"]["t5"]
             for seg, name in LEDGER.items()}
    out = {"sets": {}, "foot": {"ankle_axis_above_floor_mm": ankle_z * 1000, "sole_width_mm": foot_w},
           "inner_volume_l_t5": inner}
    plates = S["estimates"]["cell-plates"]
    cell = cat["foot.te-fx29-100lbf"]
    six = cat[S["foot_options"]["six-axis"]["sensor"]]
    out["fit"] = {
        "load_cells": {"stack_height_mm": cell["dims_mm"][2] + plates["height_mm"],
                       "share_of_ankle_height": (cell["dims_mm"][2] + plates["height_mm"]) / (ankle_z * 1000),
                       "cell_diameter_mm": cell["dims_mm"][0], "share_of_sole_width_two_abreast": 2 * cell["dims_mm"][0] / foot_w,
                       "note": "cell height 4.95 mm (e-card; an RS page says 5.45) plus two 3 mm plates, an estimate"},
        "six_axis": {"height_mm": six["dims_mm"][2], "share_of_ankle_height": six["dims_mm"][2] / (ankle_z * 1000),
                     "diameter_mm": six["dims_mm"][0], "share_of_sole_width": six["dims_mm"][0] / foot_w,
                     "note": "it must sit between the ankle's two axes and the sole, with the ankle joint in the same height"},
    }
    toe_body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "toe_right")
    tg = next(i for i in range(m.ngeom) if m.geom_bodyid[i] == toe_body)
    toe_h = 2 * float(m.geom_size[tg][2]) * 1000
    out["foot"]["toe_box_height_mm"] = toe_h
    w = S["wiring"]
    out["wiring"] = {"conductors_crossing_each_joint": {
        j: c.get("bus", 0) * w["bus_conductors"] + c.get("imu", 0) * w["imu_conductors"] for j, c in w["crossings"].items()},
        "what": "[design] plan of data/sets.yaml `wiring`: sensors report to a board in their own segment, boards share the limb's bus"}
    for sid, s in S["sets"].items():
        rows = parts(sid, s, S, cat)
        toe_part = s["joint_angle"]["toe"].partition("@")[0]
        toe_fit = None
        if toe_part not in ("none", "motor-only"):
            dia = cat[toe_part]["dims_mm"][0]
            toe_fit = {"part": toe_part, "largest_dimension_mm": dia, "toe_box_height_mm": toe_h, "fits": bool(dia <= toe_h)}
        n_items = sum(r["count"] for r in rows)
        mass = sum((r["mass_g_each"] or 0) * r["count"] for r in rows)
        if s["foot"] == "load-cells":
            mass += 2 * plates["mass_g"]
        vol = sum((r["volume_cm3_each"] or 0) * r["count"] for r in rows)
        usd = sum((r["price_usd_each"] or 0) * r["count"] for r in rows)
        per_seg = {}
        for r in rows:
            p = per_seg.setdefault(r["place"], {"count": 0, "mass_g": 0.0, "volume_cm3": 0.0})
            p["count"] += r["count"]
            p["mass_g"] += (r["mass_g_each"] or 0) * r["count"]
            p["volume_cm3"] += (r["volume_cm3_each"] or 0) * r["count"]
        for seg, p in per_seg.items():
            bodies = 2 if seg in PER_SIDE else 1
            p["share_of_inner_volume"] = p["volume_cm3"] / 1000 / (inner[seg] * bodies)
        out["sets"][sid] = {
            "lines": rows, "items": n_items, "mass_g": mass, "volume_cm3": vol, "price_usd": usd,
            "mass_from_catalogue_share": sum(r["count"] for r in rows if r["mass_from"] == "catalogue") / n_items,
            "price_lines_without_a_price": [r["part"] for r in rows if r["price_usd_each"] is None],
            "price_lines_estimated": [r["part"] for r in rows if r["price_from"] == "estimate"],
            "availability_share": sum(1 for r in rows if r["has_dated_price_and_stock"]) / len(rows),
            "out_of_stock_lines": [r["part"] for r in rows if r["stock"] and ("backorder" in str(r["stock"]).lower() or str(r["stock"]).strip().startswith("0"))],
            "per_segment": per_seg, "toe_encoder_fit": toe_fit,
            "motor_side_encoders_and_current_sensing": "inside the 23 drives; counted with the drives (rm.v1-joint-controllers), not here"}
    sl.write("totals.json", out, "totals.py")


if __name__ == "__main__":
    main()
