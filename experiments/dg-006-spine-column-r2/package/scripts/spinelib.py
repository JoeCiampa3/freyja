"""Shared first-order mechanics for dg-006-spine-column-r2 (copied from dg-005-spine-column's spinelib.py; paths repointed to this
package, and LEVELS chooses the regenerated levels.json when it exists). Standard library and numpy only.

Units: N, mm, N mm inside functions unless a name ends in _nm (N m), _deg, _kn or _mpa. Angles in radians unless _deg.
Level frame: origin at the disc centre, ap positive anterior, ml positive right (package/data/levels.json).

Every constant comes from package/data/targets.json (sourced or tagged [design] there) or package/data/levels.json (measured from the fitted
meshes by levels.py). Nothing here is tuned toward a result.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
DATA = PKG / "data"
INPUTS = PKG.parent / "inputs"
# The one switch between round 1's geometry and this round's regenerated geometry: this package's levels.json when it exists, otherwise
# round 1's committed file. Scripts record LEVELS in their outputs.
LEVELS_R2 = DATA / "levels.json"
LEVELS_R1 = PKG.parents[1] / "dg-005-spine-column" / "package" / "data" / "levels.json"
LEVELS = LEVELS_R2 if LEVELS_R2.exists() else LEVELS_R1

ORDER = ["T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
JUNCTION = ["T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1"]
G = 9.81


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


_TARGETS = {}


def targets():
    """targets.json, read once per process (callers must not mutate it)."""
    if "t" not in _TARGETS:
        _TARGETS["t"] = load_json(DATA / "targets.json")
    return _TARGETS["t"]


def levels(first="T9/10"):
    """Per-level geometry from levels.json, from the first moving level down to L5/S1, as flat dicts."""
    raw = {lv["level"]: lv for lv in load_json(LEVELS)["levels"]}
    tg = targets()
    out = []
    for name in ORDER[ORDER.index(first):]:
        lv = raw[name]
        d, loc = lv["disc"], lv["local"]
        canal = loc["canal"].get("lower") or {}
        fac = [loc["facets"][s]["patch_centroid_local"] for s in ("left", "right")]
        tr = loc["transverse"]
        tr_ml = [abs(tr[k][s]["ml_mm"]) for k in ("upper", "lower") if tr.get(k) for s in ("left", "right")]
        fe = tg["ranges"]["fe_total"][name]
        share = tg["flexion_share_of_fe"]["lumbar"].get(name, tg["flexion_share_of_fe"]["junction"])
        ar = tg["ranges"]["ar_each_way"][name]
        out.append({
            "level": name, "zone": "junction" if name in JUNCTION else "lumbar",
            "depth": d["depth_mm"], "width": d["width_mm"], "half_ant": d["half_depth_ant_mm"], "half_post": d["half_depth_post_mm"],
            "t_mean": d["thickness_mm"]["mean"], "t_ant": d["thickness_mm"]["anterior"], "t_post": d["thickness_mm"]["posterior"],
            "area": d["footprint_area_mm2"], "rim_ap": loc["anterior_rim_ap_mm"],
            "canal_centre_ap": canal.get("centre_ap_mm"), "canal_inscribed": canal.get("inscribed_diameter_mm"),
            "lamina_back_ap": canal.get("lamina_back_ap_mm"),
            "spinous_gap": loc["spinous"]["signed_gap_mm"], "spinous_ap": loc["spinous"]["gap_mid_local"][0],
            "spinous_tip_ap": ((loc["spinous"].get("tip_local_mesh") or {}).get("lower") or (loc["spinous"].get("tip_local_mesh") or {}).get("upper") or [None])[0],
            "facet_ap": sum(f[0] for f in fac) / 2, "facet_ml": sum(abs(f[2]) for f in fac) / 2,
            "transverse_ml": min(tr_ml) if tr_ml else None,
            "pitch_below": lv.get("pitch_below_mm"), "height": tg["heights_mm"][name],
            "fe_total_deg": fe, "flex_deg": fe * share, "ext_deg": fe * (1 - share), "fe_half_deg": fe / 2,
            "lb_deg": tg["ranges"]["lb_each_way"][name],
            "ar_deg": ar if not isinstance(ar, list) else ar[0], "ar_high_deg": ar if not isinstance(ar, list) else ar[1],
        })
    return out


# ----------------------------------------------------------------------------------------------------------------- loads along the column

def static_cases():
    return load_json(INPUTS / "spine_articulation.json")["static"]["cases"]


def moment_at(height_mm, m_lsj, m_tj, extra_mass_kg=0.0):
    """Moment at a column height from the model's two joints (lumbosacral and thoracolumbar).

    The model's trunk is rigid between its joints, so in a static hold the moment along it changes only where mass hangs. Between the two
    joints the only mass is the abdomen segment; above the thoracolumbar joint everything (thorax, head, arms, payload) is carried by the
    block, so it is taken as above every moving level [design]. One unknown per case, q = g sin(lean) with its sign and any dynamic part,
    is solved from the two known moments:
        m_lsj - m_tj = q (m_above_lsj L - m_abd (L - c))          L = joint spacing, c = abdomen centre of mass above the lower joint
        m(s) = m_lsj - q (m_above_lsj s - m_abd max(s - c, 0))    0 <= s <= L
        m(s) = m_tj  - q m_above_tj (s - L)                       s > L
    Returns N m. extra_mass_kg is the payload in the hands for the case (it is above the thoracolumbar joint).
    """
    ld = targets()["loads"]
    h = targets()["heights_mm"]
    L, c = ld["tj_above_lsj_m"], ld["abdomen_com_above_lsj_m"]
    m_abd = ld["model_masses_kg"]["abdomen"]
    m_tot = ld["mass_above_lsj_kg"] + extra_mass_kg
    m_up = m_tot - m_abd
    q = (m_lsj - m_tj) / (m_tot * L - m_abd * (L - c))
    s = (height_mm - h["ljc"]) / 1000.0
    if s <= L:
        return m_lsj - q * (m_tot * s - m_abd * max(s - c, 0.0))
    return m_tj - q * m_up * (s - L)


def payload_of(arms):
    p = targets()["loads"]["payload_kg_per_hand"]
    return {"hang": 0.0, "reach": 2 * p, "side": p}[arms]


def fe_profile(case, lvls):
    """Flexing moment (N m, positive bends the trunk forward) at each level for one static case."""
    t = case["torque_nm"]
    return [-moment_at(lv["height"], t["lsj_fe"], t["tj_fe"], payload_of(case["arms"])) for lv in lvls]


def lat_profile(case, lvls):
    t = case["torque_nm"]
    return [abs(moment_at(lv["height"], t["lsj_lat"], t["tj_lat"], payload_of(case["arms"]))) for lv in lvls]


def single_axis_fe_cases():
    return [c for c in static_cases() if c["lat_deg"] == 0 and c["ax_deg"] == 0]


def scale_to_move(profile, lsj_static_nm, lsj_move_nm):
    """Scale a static profile to the governing move's peak at the lumbosacral joint [design: same shape as the hold]."""
    return [m * lsj_move_nm / lsj_static_nm for m in profile]


# ------------------------------------------------------------------------------------------------------------------------------ elastomer

def ellipse_perimeter(a, b):
    h = ((a - b) / (a + b)) ** 2
    return math.pi * (a + b) * (1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))


def solid_pad(a, b, t, e0, k_shape=None, tilt_coeff=None):
    """Compression and tilt stiffness of a solid elliptical pad, semi-depth a (ap), semi-width b (ml), thickness t.

    Ec = E0 (1 + 2 k S^2), Eb = E0 (1 + c S^2), S = loaded area / bulge area (bonded-face formulas: an upper bound for an unbonded pad,
    whose faces slip; the lower bound is E0). Returns N/mm and N mm/rad.
    """
    el = targets()["elastomer"]
    k_shape = el["k_shape"] if k_shape is None else k_shape
    tilt_coeff = el["tilt_coeff"] if tilt_coeff is None else tilt_coeff
    area = math.pi * a * b
    s = area / (ellipse_perimeter(a, b) * t)
    ec = e0 * (1 + 2 * k_shape * s * s)
    eb = e0 * (1 + tilt_coeff * s * s)
    i_fe = math.pi * a ** 3 * b / 4
    i_lb = math.pi * a * b ** 3 / 4
    return {"area": area, "shape_factor": s, "ec": ec, "eb": eb, "k_axial": ec * area / t,
            "k_fe": eb * i_fe / t, "k_lb": eb * i_lb / t, "k_fe_winkler": ec * i_fe / t,
            "j_torsion": math.pi * a ** 3 * b ** 3 / (a * a + b * b)}


def ring_pad(a, b, w, t, e0):
    """Same for an elliptical ring of mean semi-axes a, b and radial width w."""
    el = targets()["elastomer"]
    ao, bo, ai, bi = a + w / 2, b + w / 2, a - w / 2, b - w / 2
    area = math.pi * (ao * bo - ai * bi)
    s = area / ((ellipse_perimeter(ao, bo) + ellipse_perimeter(ai, bi)) * t)
    ec = e0 * (1 + 2 * el["k_shape"] * s * s)
    eb = e0 * (1 + el["tilt_coeff"] * s * s)
    i_fe = math.pi / 4 * (ao ** 3 * bo - ai ** 3 * bi)
    i_lb = math.pi / 4 * (ao * bo ** 3 - ai * bi ** 3)
    return {"area": area, "shape_factor": s, "ec": ec, "eb": eb, "k_axial": ec * area / t, "k_fe": eb * i_fe / t, "k_lb": eb * i_lb / t}


def kern_solid(a, confined=False):
    """Largest eccentricity of the squeeze that leaves no tension in a solid elliptical pad: a/4 (linear pressure) or a/6 (parabolic
    pressure of a thin confined pad). Both are textbook middle-third results, derived in claims.md."""
    return a / 6 if confined else a / 4


# ---------------------------------------------------------------------------------------------------------------------------------- cable

def cable_ea(kind, d_mm):
    c = targets()["cable"]
    if kind == "vectran_12strand":
        return c[kind]["ea_kn_3mm"] * 1000 * (d_mm / 3.0) ** 2
    return c[kind]["e_rope_gpa"] * 1000 * math.pi * d_mm ** 2 / 4


def cable_mbl(kind, d_mm):
    c = targets()["cable"]
    table = c[kind]["mbl_kn"]
    key = f"{d_mm:.1f}"
    if key in table:
        return table[key] * 1000
    if kind == "steel_7x19" and abs(d_mm - 4.0) < 1e-9:
        src = targets()["r2"].get("sourced", {}).get("cable_mbl_4mm_7x19_kn")
        if src:                                           # second pass: the sourced 4 mm stainless row (the same 8.34 kN)
            return src[src["use"]] * 1000
        return c["mbl_4mm_7x19_kn"] * 1000
    ref = max(float(k) for k in table)
    return table[f"{ref:.1f}"] * 1000 * (d_mm / ref) ** 2


def capstan_loss(mu, total_angle_rad):
    """Fraction of tension lost over a total wrap angle (Euler-Eytelwein)."""
    return 1 - math.exp(-mu * total_angle_rad)


def twist_kink(radius, twist_rad, gap):
    """Kink at one tube exit when a level twists: the cable is shoved sideways by radius x twist across the free gap."""
    return math.atan2(radius * twist_rad, gap)


def flare(radius_of_curvature, angle_rad):
    """Length along the tube and depth of a trumpet that carries the cable through an angle at a given radius."""
    return radius_of_curvature * math.sin(angle_rad), radius_of_curvature * (1 - math.cos(angle_rad))


# ------------------------------------------------------------------------------------------------------------------------------ contacts

E_STEEL = 210000.0
NU_STEEL = 0.3


def hertz_sphere_flat(force, radius):
    """Peak pressure (MPa) and approach (mm) of a steel sphere on a steel flat."""
    e_star = E_STEEL / (2 * (1 - NU_STEEL ** 2))
    p0 = (6 * force * e_star ** 2 / (math.pi ** 3 * radius ** 2)) ** (1 / 3)
    approach = (9 * force ** 2 / (16 * radius * e_star ** 2)) ** (1 / 3)
    return p0, approach


def hertz_cylinder_flat(force, radius, length):
    e_star = E_STEEL / (2 * (1 - NU_STEEL ** 2))
    return math.sqrt(force * e_star / (math.pi * length * radius))


def rad(deg):
    return math.radians(deg)


# ------------------------------------------------------------------------------------------------------- second pass: sourced materials

def sourced():
    return targets()["r2"]["sourced"]


def cast_pu(hard):
    """Gallagher row for one hardness (r2.sourced.cast_pu: e0_mpa, static, dyn_032hz, dyn_016hz, compression_set)."""
    return sourced()["cast_pu"][hard]


def petg_creep_compliance(t_s, law="creep_23c"):
    """Romeijn 2022 creep compliance D(t) = D0 + D1 t^m (1/MPa, t in s) of printed PETG (r2.sourced.petg.<law>)."""
    c = sourced()["petg"][law]
    return c["d0_per_mpa"] + c["d1_per_mpa"] * max(t_s, 0.0) ** c["m"]


def petg_creep_part(t_s, law="creep_23c"):
    """The time-dependent part D1 t^m alone (1/MPa): creep strain per MPa added after loading."""
    c = sourced()["petg"][law]
    return c["d1_per_mpa"] * max(t_s, 0.0) ** c["m"]


def petg_allowable_mpa(law="creep_23c"):
    """[design] long-term allowable: the constant stress whose total strain reaches the criterion strain at the criterion time."""
    cr = sourced()["petg"]["allowable_criterion"]
    return cr["strain"] / petg_creep_compliance(cr["hours"] * 3600.0, law)


def petg_short_term_mpa():
    """Short-term compressive strength across the layers used by the G5 gate: the lower of the two sourced values."""
    p = sourced()["petg"]
    return min(p["compressive_yield_z_mpa"], p["compressive_yield_z_second_mpa"])


def body_sections():
    """Per level: the smaller of the two endplate body sections facing the disc (the upper vertebra's lower endplate and the lower
    vertebra's upper endplate; S1 from column.sacrum). Returns {level: {inscribed_mm, centre_offset_mm, area_mm2, from}}."""
    raw = load_json(LEVELS)
    vert = {v["vertebra"]: v for v in raw.get("vertebrae", [])}
    sac = raw.get("column", {}).get("sacrum", {})
    out = {}
    for lv in raw["levels"]:
        up, lo = lv["level"].split("/")
        lo = lo if lo != "S1" else "S1"
        secs = []
        a = (vert.get(up, {}).get("body_section") or {}).get("lower_endplate")
        if a:
            secs.append((f"{up} lower endplate", a))
        b = (sac.get("body_section") or {}).get("upper_endplate") if lo == "S1" else (vert.get(lo, {}).get("body_section") or {}).get("upper_endplate")
        if b:
            secs.append((f"{lo} upper endplate", b))
        if not secs:
            continue
        name, s = min(secs, key=lambda x: x[1]["inscribed_diameter_mm"])
        out[lv["level"]] = {"inscribed_mm": s["inscribed_diameter_mm"],
                            "centre_offset_mm": math.hypot(s["inscribed_centre_ap_mm"], s["inscribed_centre_ml_mm"]),
                            "area_mm2": min(x[1]["area_mm2"] for x in secs), "from": name}
    return out
