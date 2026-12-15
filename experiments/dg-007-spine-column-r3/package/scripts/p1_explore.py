"""P1 back-of-envelope for dg-007 (scripts, not hand estimates). Reads round 2's pinned data; writes package/data/p1_explore.json.
Standard library only. Entry point: python p1_explore.py"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2 = r2path.R2_PKG
import spinelib as sl  # noqa: E402

lead = sl.load_json(R2 / "data" / "leadcheck.json")["carried"]["B_custom_core"]
raw = {l["level"]: l for l in sl.load_json(R2 / "data" / "levels.json")["levels"]}
lv = {l["level"]: l for l in sl.levels()}
out = {"springs": [], "twist_loads": [], "notes": []}
RAD = math.pi / 180
for row in lead["levels"]:
    n = row["level"]; g = lv[n]; ring = row["ring"]
    r_sp = abs(raw[n]["local"]["spinous"]["gap_mid_local"][0])          # spinous spring lever from the disc centre, mm
    r_tr = g["transverse_ml"]
    r_fr = g["rim_ap"]
    kf, kb, ks = (ring[k] / RAD * 1000 for k in ("k_forward_nm_per_deg", "k_back_nm_per_deg", "k_side_nm_per_deg"))  # N mm/rad
    k = max(kf, kb)
    e = {"level": n, "r_spinous_mm": r_sp, "r_transverse_mm": r_tr, "r_front_mm": r_fr,
         "spinous_gap_mm": g["spinous_gap"], "pitch_mm": g["pitch_below"],
         "spinous_rate_n_mm": kf / r_sp ** 2, "spinous_travel_flex_mm": g["flex_deg"] * RAD * r_sp,
         "spinous_travel_ext_mm": g["ext_deg"] * RAD * r_sp, "spinous_force_full_flex_n": kf * g["flex_deg"] * RAD / r_sp,
         "transverse_rate_each_n_mm": ks / (2 * r_tr ** 2), "transverse_travel_mm": g["lb_deg"] * RAD * r_tr,
         "transverse_force_full_n": ks * g["lb_deg"] * RAD / (2 * r_tr),
         "front_rate_n_mm": kf / r_fr ** 2, "front_force_full_flex_n": kf * g["flex_deg"] * RAD / r_fr}
    # continuous posterior leaf, sliding at each spinous: EI = k * pitch; spring steel 206 GPa, GFRP 40 GPa, strip 20 mm wide
    p = (g["pitch_below"] or 30.0)
    for name, E in (("steel", 206000.0), ("gfrp", 40000.0)):
        I = kf * p / E; t = (12 * I / 20.0) ** (1 / 3)
        e[f"leaf_{name}_t_mm"] = t
        e[f"leaf_{name}_strain_full_flex"] = g["flex_deg"] * RAD / p * t / 2
    out["springs"].append({k_: (round(v, 3) if isinstance(v, float) else v) for k_, v in e.items()})
# moments at candidate twist-joint heights, every static case, 1.5 on bends (record 0049)
h = sl.targets()["heights_mm"]
for name in ("T7/8", "T8/9", "T9/10", "T12/L1"):
    fe = lat = ax = 0.0
    for c in sl.static_cases():
        t = c["torque_nm"]; pay = sl.payload_of(c["arms"])
        fe = max(fe, abs(sl.moment_at(h[name], t["lsj_fe"], t["tj_fe"], pay)))
        lat = max(lat, abs(sl.moment_at(h[name], t["lsj_lat"], t["tj_lat"], pay)))
        ax = max(ax, abs(t.get("tj_ax", 0.0)))
    comb = math.hypot(fe, lat)
    row = {"level": name, "fe_nm": fe, "lat_nm": lat, "ax_nm": ax, "bend_x1_5_nm": 1.5 * max(fe, lat), "resultant_x1_5_nm": 1.5 * comb}
    for s in (30.0, 45.0, 60.0, 75.0):
        row[f"radial_n_at_{int(s)}mm"] = 1.5 * comb * 1000 / s
    out["twist_loads"].append({k_: (round(v, 1) if isinstance(v, float) else v) for k_, v in row.items()})
(HERE.parents[1] / "data" / "p1_explore.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
for s in out["springs"]:
    print(s["level"], "r_sp", s["r_spinous_mm"], "gap", s["spinous_gap_mm"], "| sp N/mm", s["spinous_rate_n_mm"], "trav", s["spinous_travel_flex_mm"], s["spinous_travel_ext_mm"], "F", s["spinous_force_full_flex_n"],
          "| tr N/mm", s["transverse_rate_each_n_mm"], "trav", s["transverse_travel_mm"], "F", s["transverse_force_full_n"], "| front N/mm", s["front_rate_n_mm"], "F", s["front_force_full_flex_n"],
          "| leaf steel t", s["leaf_steel_t_mm"], "eps", s["leaf_steel_strain_full_flex"], "gfrp t", s["leaf_gfrp_t_mm"], "eps", s["leaf_gfrp_strain_full_flex"])
for r in out["twist_loads"]:
    print(r)
