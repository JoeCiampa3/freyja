"""Shared mechanics for dg-008-spine-drive. Standard library and numpy only. Every script and helper in this package imports this file,
so one definition of each quantity exists.

Units: N, mm, N mm inside functions unless a name ends in _nm, _deg, _n or says otherwise. Angles in radians unless _deg.
Constants: package/data/constants.json (each with a source or a [design] tag). Geometry and loads: package/inputs (vendored, see
vendor.py). Nothing here is tuned toward a result.

The column (frozen by the ticket): nine pivot levels T9/10 .. L5/S1, six 4 mm tendons (back pair, front pair, one each side), no
springs. Back and front tendons act on levers l_b,i and l_f,i = rho l_b,i about each pivot (rho 0.57); the side tendons on l_s,i.
A tendon carries one tension over the whole column (tube friction is carried as a separate efficiency), so the drive's pull on an
axis is one number, the differential F = T_back_pair - rho T_front_pair (N), and what it must overcome at level i is
(M_i + friction_i) / l_b,i.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
INP = PKG / "inputs"
DATA = PKG / "data"
sys.path.insert(0, str(INP / "r2" / "package" / "scripts"))
import spinelib as sl  # noqa: E402  (round 2's library, vendored byte for byte)

RAD = math.pi / 180.0


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def dump(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def C():
    return load(DATA / "constants.json")


def val(entry):
    """A constants.json entry is {"value": ..., "source": ...}; return the value."""
    return entry["value"]


# --------------------------------------------------------------------------------------------------------------------- column geometry

def column():
    """Per-level rows: ranges (round 2 targets), levers (round 3 as detailed), heights."""
    lv = sl.levels()
    rows = {r["level"]: r for r in load(INP / "r3" / "levers.json")["rows"]}
    lead = load(INP / "r3" / "lead_column.json")["as_detailed"]
    out = []
    for i, l in enumerate(lv):
        r = rows[l["level"]]
        assert abs(r["back_new_mm"] - lead["levers_back_mm"][i]) < 0.006, l["level"]
        out.append({"level": l["level"], "height": l["height"], "flex": l["flex_deg"] * RAD, "ext": l["ext_deg"] * RAD, "lb": l["lb_deg"] * RAD,
                    "l_back": lead["levers_back_mm"][i], "l_front": lead["levers_front_mm"][i], "l_side": r["side_mm"],
                    "r_p": lead["r_p_mm"][l["level"]]})
    return out, lv, lead


def travel(col):
    """Rigid first-order tendon travel over the full range, mm: sum of lever x range. Positive = the back tendons are let out."""
    return {"back_flex": sum(c["l_back"] * c["flex"] for c in col), "back_ext": sum(c["l_back"] * c["ext"] for c in col),
            "front_flex": sum(c["l_front"] * c["flex"] for c in col), "front_ext": sum(c["l_front"] * c["ext"] for c in col),
            "side_each_way": sum(c["l_side"] * c["lb"] for c in col),
            "total_flex_deg": sum(c["flex"] for c in col) / RAD, "total_ext_deg": sum(c["ext"] for c in col) / RAD,
            "total_side_deg": sum(c["lb"] for c in col) / RAD}


# ------------------------------------------------------------------------------------------------------------------------- bend loads

def friction_arm(col_row, k):
    """Pivot friction moment per unit (mu N), mm: adr-0056 (Amendments 2026-12-19) gives r_p f_zone 24.99 mm at L4/5, r_p 12; scaled with r_p [design]."""
    return val(k["pivot_friction_arm_mm_at_rp12"]) * col_row["r_p"] / 12.0


def tensions(F, axis, pre, rho):
    """Pair tensions (totals, N) for a differential F on the bend axis, drive holding, both cables of equal stiffness.

    fe: T_b - rho T_f = F with the front pair unloading by rho per unit the back pair loads (the levers' ratio), until one pair is slack.
    side: T_load - T_other = F, symmetric, until the other side is slack.
    Returns (T_loaded_group, T_other_group) as totals over the group's cables."""
    if axis == "fe_flexing":            # gravity flexes; the back pair holds
        pb, pf = 2 * pre["back"], 2 * pre["front"]
        f0 = pb - rho * pf              # standing differential
        dtb = (F - f0) / (1 + rho * rho)
        tb, tf = pb + dtb, pf - rho * dtb
        if tf < 0:
            tb, tf = F, 0.0
        return tb, tf
    if axis == "fe_extending":          # the load extends; the front pair holds. F here is the positive front-side differential rho T_f - T_b
        pb, pf = 2 * pre["back"], 2 * pre["front"]
        f0 = rho * pf - pb
        dtf = (F - f0) / (rho + 1 / rho)
        tf, tb = pf + dtf, pb - dtf / rho
        if tb < 0:
            tf, tb = F / rho, 0.0
        return tf, tb
    p = pre["side"]
    tl, to = p + F / 2, p - F / 2
    if to < 0:
        tl, to = F, 0.0
    return tl, to


def differential(profile_nm, col, axis, pre, k, mu, moving=True):
    """The differential F (N) that moves every level against the moment profile (N m per level, positive = the loaded group resists),
    with pivot friction mu N a_i opposing the motion (moving) or absent (frictionless hold). N, the squeeze on the pivots, is the sum of
    all six tendon tensions and depends on F, so F is found by fixed-point iteration. Returns F, the governing level, the tensions."""
    rho = val(k["rho"])
    lev = "l_side" if axis == "side" else "l_back"
    F = max(abs(m) * 1000.0 / c[lev] for m, c in zip(profile_nm, col))
    for _ in range(200):
        tl, to = tensions(F, axis, pre, rho)
        other = 2 * pre["side"] if axis != "side" else 2 * pre["back"] + 2 * pre["front"]
        n = tl + to + other
        need = [(abs(m) * 1000.0 + (mu * n * friction_arm(c, k) if moving else 0.0)) / c[lev] for m, c in zip(profile_nm, col)]
        f_new = max(need)
        if abs(f_new - F) < 1e-9:
            break
        F = f_new
    i = int(np.argmax(need))
    tl, to = tensions(F, axis, pre, rho)
    return {"F_n": F, "level": col[i]["level"], "T_loaded_group_n": tl, "T_other_group_n": to, "N_pivot_n": tl + to + other,
            "least_F_any_level_n": min(need)}


def bend_cases(lv):
    """Every record 0049 bend case as per-level moment profiles (N m): the 216 static holds, and the governing moves scaled from the
    hold of the same shape (spinelib.scale_to_move, round 2's rule)."""
    art = load(INP / "sim" / "spine_articulation.json")
    out = []
    for c in art["static"]["cases"]:
        single = (c["lat_deg"] == 0 and c["ax_deg"] == 0) or (c["theta_deg"] == 0 and c["ax_deg"] == 0)
        out.append({"name": f"hold {c['arms']} lean {c['theta_deg']:g} side {c['lat_deg']:g} twist {c['ax_deg']:g}", "kind": "hold", "single_axis": single,
                    "arms": c["arms"], "fe": sl.fe_profile(c, lv), "lat": [m for m in sl.lat_profile(c, lv)],
                    "lsj_fe_nm": -c["torque_nm"]["lsj_fe"], "lsj_lat_nm": abs(c["torque_nm"]["lsj_lat"])})
    return out, art


def move_scale(art, joint):
    """Peak move torque at a joint over the single-axis moves of record 0049 D1(c): returns {'peak': N m, 'row': ...} per sign for fe."""
    rows = art["moves"]["rows"]
    return rows


# ------------------------------------------------------------------------------------------------------------------- cables and links

def ea(kind, d_mm, k):
    """Axial stiffness EA (N) of a link cable."""
    c = k["link_cables"][kind]
    return c["e_rope_gpa"] * 1000.0 * math.pi * d_mm * d_mm / 4.0


def loop_torque(F, P, s, r):
    """Torque at the motor drum of radius r (mm) for a preloaded pair through friction exponent s = mu x total bend, output strand
    difference F (N), preload P (N). memo 94b's closed form: taut loop r (F cosh s + 2 P sinh s); a slack loop is the single strand
    r F e^s. Driving quadrant. N mm."""
    if abs(F) / 2.0 <= P:
        return r * (abs(F) * math.cosh(s) + 2 * P * math.sinh(s))
    return r * abs(F) * math.exp(s)


def loop_lost_motion(F, P, s, length, EA):
    """Input travel (mm) at a reversal with the output held: every strand's friction reverses, so its tension profile goes from
    T_out e^(+s x/L) to T_out e^(-s x/L) and its stretch changes by T_out L / EA x 2 (cosh s - 1) / s. The drum sees the mean of the two
    strands, (T1 + T2) L (cosh s - 1) / (s EA), with T1 + T2 = 2 P for a taut loop and |F| for a slack one. Zero at s = 0."""
    if s <= 0:
        return 0.0
    tsum = 2 * P if abs(F) / 2.0 <= P else abs(F)
    return tsum * length * (math.cosh(s) - 1.0) / (s * EA)


def loop_stiffness(length, EA, s):
    """Stiffness of a taut pair seen at the output as force per travel (N/mm): two strands in parallel, 2 EA / L, softened by the
    friction-free bound (friction only stiffens a held loop)."""
    return 2.0 * EA / length
