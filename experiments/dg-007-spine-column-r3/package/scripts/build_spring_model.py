"""dg-007 spring-effect model page (ticket part A, "The final product": package/spring-model.html and its script).

Entry point: python package/scripts/build_spring_model.py [--no-check]
  writes package/spring-model.html (one self-contained file: data, solver and drawing inlined; no network, no external files) and
  package/data/spring_model_check.json (the JavaScript solver validated against springlib in Python). Deterministic: sorted keys,
  rounded floats in the JSON, no timestamps, no absolute paths.

What the page computes. The solver in the page (SOLVER_JS below) is a line-for-line port of springlib.SpringColumn on round 2's
column.Column (projected Newton on the potential energy, the preload breakaway as an active set, the drive shaft position found by
scipy's brentq algorithm, ported step for step). Nothing springlib models is left out: friction and the spring units' axial stiffness
are not in springlib's statics either (springlib docstring S1 and S4; column.py 12); the page says so. The axial law of the lead column
is linear (asserted below). Data the page needs is computed here with springlib and round 2's modules and inlined:
  - per axis the column's tendon levers, drive coefficients, cable stiffnesses, path curvature, stops (V1 ranges), axial compliance and
    the standing moment profile (column.build on the lead family, springlib.fd_with); the ring's joint stiffness (springlib.ring_kj);
  - record 0049's holds (springlib.hold_cases: spinelib.fe_profile / lat_profile) and memo 123's signed walking bounds
    (springlib.signed_bounds, spinelib.moment_at profile), as moment profiles per level (N mm);
  - spring sets as presets (study verdict in spring_set.json: fallback, no complete stock set fits): the stock springs that fit
    (spring_fit3.json part2.best_buildable.set, the default), no springs (stops only), the not-buildable balanced couple
    (spring_fit3.json part2.hypothetical_couple_1200.set), springs sized by formula (springlib.size_set, T_full slider), and round 2's
    ring (reference). All but the ring run on the lead column as detailed (detail.json levers and J6 preload); the ring keeps round 2's.
    Units are springlib generic units at their real sites (front-sited units have negative forward/back levers);
  - a commanded pose a set cannot reach (stops or spring travel end the column first: column.x_for_total finds no bracket) is shown
    at the furthest total the set reaches, and the page and the check say so (reach_solve / xForTotalSafe);
  - the sizing rule for the T_full master slider (springlib.target_stiffness / size_set, per unit of T_full);
  - human shares: rom.json shares.moving_column (in-vivo) and the V1 target ranges' own shares (round 2 design), with source tags;
  - drawing: round 2 levels.json disc centres and level frames, and per-bone outlines projected from the hash-checked meshes in
    G/inputs/meshes (schematic blocks from levels.json when the meshes are absent; the page says which).
Validation (written before the comparison was run): at least 12 cases solved by springlib (fresh analysis per case) and by the page's
solver under node (`node` on PATH; else the check is not run and the JSON says so); gate: max |angle difference| <= 0.05 deg over every
level and case, and |redistribution difference| <= 0.05 deg in every case.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import springlib as S  # noqa: E402

C, LC, sl = S.C, S.LC, S.sl
PKG = S.PKG
GOAL = S.GOAL
REPO = S.REPO
MESH = GOAL / "inputs" / "meshes"
RAD = math.pi / 180.0
GATE_ANGLE_DEG = 0.05      # [design] the brief's gate
GATE_REDIS_DEG = 0.05      # [design] the brief's gate


def rel(p):
    try:
        return Path(p).resolve().relative_to(REPO).as_posix()
    except ValueError:
        return Path(p).name


def sha12(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def r6(v):
    """Round the numbers that go into the page and into both solvers (both use the same rounded values)."""
    if v is None:
        return None
    if isinstance(v, (list, tuple, np.ndarray)):
        return [r6(x) for x in v]
    if isinstance(v, dict):
        return {k: r6(x) for k, x in v.items()}
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, str):
        return v
    f = float(v)
    if not math.isfinite(f):
        return None
    return float(f"{f:.10g}")


def rnd(o, n=4):
    return C.rnd(o, n)


# ================================================================================================================ column data

def axis_data(ring, levers_back=None):
    """Per axis the column.build arrays of the lead (preload-independent parts); kj = ring or zero; levers_back None = round 2's levers,
    else the given back levers (front = 0.57 x back, springlib.fd_with)."""
    sh = S.load_shares()
    lvls = S.levels_with_ranges(sh)
    fd, rho = S.fd_with(levers_back, S.ring_kj() if ring else None, lvls)
    _, _, _, pre0, _ = S.lead()
    out = {}
    for ax in ("fe", "lat"):
        col = C.build(lvls, fd, ax, pre0, rho)
        assert col.axial.linear, "the page's solver assumes a linear axial law"
        out[ax] = {"names": col.names, "lev": col.lev.tolist(), "xc": col.xc.tolist(), "k": col.k.tolist(),
                   "c_pos": col.c_pos.tolist(), "c_neg": col.c_neg.tolist(), "kj_pos": col.kj_pos.tolist(), "kj_neg": col.kj_neg.tolist(),
                   "lo": col.lo.tolist(), "hi": col.hi.tolist(), "C": col.axial.C, "m_st": col.m_st.tolist()}
    return r6(out)


PRE_ORDER = {"fe": ["back", "front", "side", "side"], "lat": ["side", "side", "back", "front"]}


# ================================================================================================================ spring sets and page state

# The page's state per level is a list of spring units in springlib's generic form (springlib.units_from_set `units`): signed fe lever
# (mm; + = behind the pivot, stretches in forward bend; - = in front of it), signed side lever (+ = stretches in bend to the right), rates
# (k when the unit stretches, kn when it shortens), preload, optional knee (progressive second rate) and travel. A unit with mirror True
# stands for a left/right pair: the same unit at +lat and -lat. Expansion order is the same in Python (state_to_set) and in the page
# (setFromState), so both solvers see the same units in the same order.

def _ukey(u):
    return (round(float(u.get("fe_lever_mm", 0.0)), 6), round(float(u.get("k_n_mm", 0.0)), 6), round(float(u.get("k_neg_n_mm", 0.0)), 6),
            round(float(u.get("preload_n", 0.0)), 6), u.get("travel_pos_mm"), u.get("travel_neg_mm"), u.get("knee_pos_mm"), u.get("knee_neg_mm"))


def _pstate(u, mirror):
    k = float(u.get("k_n_mm", 0.0))
    tag = str(u.get("tag", "unit"))
    if mirror:
        for w in (" right", " left"):
            tag = tag.replace(w, "")
        tag += " (pair)"
    return {"tag": tag, "fe": float(u.get("fe_lever_mm", 0.0)), "lat": abs(float(u.get("lat_lever_mm", 0.0))) if mirror else float(u.get("lat_lever_mm", 0.0)),
            "mirror": bool(mirror), "k": k, "kn": float(u.get("k_neg_n_mm", k)), "F0": float(u.get("preload_n", 0.0)),
            "dkp": u.get("knee_pos_mm"), "k2p": u.get("k2_pos_n_mm"), "dkn": u.get("knee_neg_mm"), "k2n": u.get("k2_neg_n_mm"),
            "trp": u.get("travel_pos_mm"), "trn": u.get("travel_neg_mm")}


def generic_units(level_entry):
    """springlib level entry (spinous / transverse / units) -> generic unit list, in springlib.units_from_set's order."""
    out = []
    sp = level_entry.get("spinous")
    if sp and (sp.get("k_n_mm", 0) > 0 or sp.get("preload_n", 0) > 0 or sp.get("k_neg_n_mm", 0) > 0):
        out.append(dict({k: v for k, v in sp.items() if k not in ("r_mm", "ml_mm")}, tag="spinous", fe_lever_mm=sp["r_mm"],
                        lat_lever_mm=float(sp.get("ml_mm") or 0.0)))
    tr = level_entry.get("transverse")
    if tr and (tr.get("k_n_mm", 0) > 0 or tr.get("preload_n", 0) > 0):
        for s, nm in ((1.0, "left"), (-1.0, "right")):
            out.append(dict({k: v for k, v in tr.items() if k not in ("r_mm", "ap_mm")}, tag=f"transverse {nm}",
                            fe_lever_mm=float(tr.get("ap_mm", 0.0)), lat_lever_mm=s * tr["r_mm"]))
    out += [dict(u) for u in level_entry.get("units") or []]
    return out


def level_state(level_entry):
    """Generic units -> page units, a mirrored left/right pair (same unit at +lat then -lat) collapsed into one entry."""
    us = generic_units(level_entry)
    out, i = [], 0
    while i < len(us):
        u = us[i]
        v = us[i + 1] if i + 1 < len(us) else None
        if (v is not None and abs(float(u.get("lat_lever_mm", 0.0))) > 0 and _ukey(u) == _ukey(v)
                and abs(float(u["lat_lever_mm"]) + float(v.get("lat_lever_mm", 0.0))) < 1e-9 and float(u["lat_lever_mm"]) > 0):
            out.append(_pstate(u, True))
            i += 2
        else:
            out.append(_pstate(u, False))
            i += 1
    return out


def set_to_state(spring_set, ring, pre, levers, t_full=None, label="", note=""):
    """springlib spring set -> the page's per-level state (generic units). levers = key of DATA.lever_sets."""
    names = [x["level"] for x in LC.lvls_()]
    lv = {nm: {"units": level_state((spring_set.get("levels") or {}).get(nm) or {})} for nm in names}
    return r6({"label": label, "note": note, "ring": bool(ring), "pre": dict(pre), "levers": levers, "levels": lv, "scale": 1.0,
               "t_full": t_full})


def state_to_set(st, lever_sets):
    """The page's state -> springlib spring set. Parallel to the page's setFromState()."""
    out = {"ring": bool(st["ring"]), "levels": {}, "cable_preload_n": dict(st["pre"])}
    lb = lever_sets[st["levers"]]["levers_back_mm"]
    if lb is not None:
        out["levers_back_mm"] = list(lb)
    sc = float(st.get("scale", 1.0))
    for name, e in st["levels"].items():
        us = []
        for u in e["units"]:
            for s in ((1.0, -1.0) if u["mirror"] else (1.0,)):
                g = {"tag": u["tag"], "fe_lever_mm": u["fe"], "lat_lever_mm": s * u["lat"], "k_n_mm": u["k"] * sc, "k_neg_n_mm": u["kn"] * sc,
                     "preload_n": u["F0"], "travel_pos_mm": u["trp"], "travel_neg_mm": u["trn"]}
                if u.get("dkp") is not None:
                    g.update({"knee_pos_mm": u["dkp"], "k2_pos_n_mm": u["k2p"] * sc})
                if u.get("dkn") is not None:
                    g.update({"knee_neg_mm": u["dkn"], "k2_neg_n_mm": u["k2n"] * sc})
                us.append(g)
        out["levels"][name] = {"units": us}
    return out


PRESET_ORDER = ["stock", "off", "couple", "formula", "ring"]
PRESET_LABELS = {
    "ring": "Round 2 ring (reference, was never buildable: the ring does not fit)",
    "off": "Buildable today: no springs (stops only)",
    "stock": "Buildable today: the stock springs that fit",
    "couple": "Not buildable: balanced front and back units at every level (what a custom unit could give)",
    "formula": "Springs sized by formula (pick T_full)",
}
DEFAULT_PRESET = "stock"
T_FULL_DEFAULT = 1200.0       # [design] spring_set.json t_full_n (the sizing tension of the stock set and of the hypothetical couple)


def lead_as_detailed():
    """The lead column as detailed (package/data/detail.json): moved pivots (pivot_fit chosen ap shift and r_p), the new back levers
    (front = 0.57 x back) and the J6 preload."""
    det = json.loads((PKG / "data" / "detail.json").read_text(encoding="utf-8"))
    names = [x["level"] for x in LC.lvls_()]
    pf = {r["level"]: r["chosen"] for r in det["pivot_fit"]["levels"]}
    return {"levers_back_mm": [float(x) for x in det["levers"]["layout"]["back"]],
            "preload": {k: float(v) for k, v in det["headline"]["new_rule_j6"]["preload"].items()},
            "pivot_shift_mm": [float(pf[nm]["ap_mm"]) for nm in names], "r_p_mm": [float(pf[nm]["r_p_mm"]) for nm in names]}


def lever_sets():
    _, _, _, pre0, _ = S.lead()
    lad = lead_as_detailed()
    return {"round2": {"levers_back_mm": None, "what": "round 2's tendon levers and preload (memo 121's column)", "preload": dict(pre0)},
            "detail": {"levers_back_mm": lad["levers_back_mm"], "preload": lad["preload"], "pivot_shift_mm": lad["pivot_shift_mm"],
                       "what": "the lead column as detailed: detail.json's moved pivots, new back levers (front = 0.57 x back), J6 preload"}}


def formula_set(t_full, lad):
    """A1 sizing (springlib.size_set, dual-rate spinous unit + single-rate side pair, no preload) on the lead as detailed: its levers and
    its pivot shift (every posterior lever grows by the shift), in-vivo shares (rom.json), V1 ranges as stops."""
    return S.size_set(t_full, None, mode="dual", preload_n=0.0, levers_back=lad["levers_back_mm"], pivot_shift_mm=lad["pivot_shift_mm"],
                      cable_preload=lad["preload"])


def presets():
    ss = json.loads((PKG / "data" / "spring_set.json").read_text(encoding="utf-8"))
    f3 = json.loads((PKG / "data" / "spring_fit3.json").read_text(encoding="utf-8"))
    _, _, _, pre0, _ = S.lead()
    lad = lead_as_detailed()
    pre = lad["preload"]
    best = f3["part2"]["best_buildable"]["set"]
    hyp = f3["part2"]["hypothetical_couple_1200"]["set"]
    for s in (best, hyp):
        assert max(abs(a - b) for a, b in zip(s["levers_back_mm"], lad["levers_back_mm"])) < 0.01, "spring_fit3 sets use detail.json's levers"
    out = {
        "ring": set_to_state(S.reference_set(), True, pre0, "round2", None, PRESET_LABELS["ring"],
                             "Round 2's lead with its ring (round 2 levers and preload), memo 121's 5.4 deg / 16 mm. The ring does not fit "
                             "(round 2 C39): shown for comparison only."),
        "off": set_to_state({"levels": {}}, False, pre, "detail", None, PRESET_LABELS["off"],
                            "The lead column as detailed with nothing between the levels but the stops: with no stiffness the drive's bend "
                            "goes to whichever levels the cable path favours, so 8 of 9 levels sit on a stop."),
        "stock": set_to_state(best, False, pre, "detail", T_FULL_DEFAULT, PRESET_LABELS["stock"],
                              "spring_set.json levels with status 'fits': stock disc-spring cartridges at T9/10 to L1/2 in front of the "
                              "pivot (front outriggers) and side pairs at T9/10 to L4/5; nothing at L2/3 to L5/S1 forward/back and "
                              "nothing at L5/S1 side (no stock part fits there)."),
        "couple": set_to_state(hyp, False, pre, "detail", T_FULL_DEFAULT, PRESET_LABELS["couple"],
                               "NOT BUILDABLE: the required (not stock) rates on a front pair and a canal unit at every level, sized so "
                               "their axial forces cancel, plus side pairs. No stock part fits the canal at any level. What a custom "
                               "unit could give."),
        "formula": set_to_state(formula_set(T_FULL_DEFAULT, lad), False, pre, "detail", T_FULL_DEFAULT, PRESET_LABELS["formula"],
                                "A spring behind each pivot and a side pair per level, rates sized by formula so each level reaches its "
                                "in-vivo share at the common tendon tension T_full. Positions are the bone's, not checked for room."),
    }
    info = {"order": PRESET_ORDER, "labels": PRESET_LABELS, "default": DEFAULT_PRESET,
            "sources": {"ring": "springlib.reference_set (round 2 lead + ring)",
                        "off": "spring_set.json buildable_today.springs_off (no units; detail.json levers, J6 preload)",
                        "stock": "spring_fit3.json part2.best_buildable.set (= spring_set.json levels with status 'fits')",
                        "couple": "spring_fit3.json part2.hypothetical_couple_1200.set (= spring_set.json hypothetical.couple_required_rates_1200)",
                        "formula": "springlib.size_set(T_full, dual, no preload) on detail.json's levers and pivot shift"},
            "verdict": ss.get("verdict"), "expected": expected_presets(ss)}
    return out, info


def expected_presets(ss):
    """What spring_set.json reports for each preset in hang lean 60, round 2 basis (the page must reproduce it)."""
    def h(d):
        return {"redistribution_deg": d["hang_lean_60"]["redistribution_deg"], "chest_shift_mm": d["hang_lean_60"]["chest_shift_mm"]}
    return {"ring": dict(h(ss["results"]["reference_ring"]["round2_basis"]), key="spring_set.json results.reference_ring.round2_basis.hang_lean_60"),
            "off": dict(h(ss["buildable_today"]["springs_off"]["round2_basis"]), key="spring_set.json buildable_today.springs_off.round2_basis.hang_lean_60"),
            "stock": dict(h(ss["fallback"]["best_buildable"]), key="spring_set.json fallback.best_buildable.hang_lean_60"),
            "couple": dict(h(ss["hypothetical"]["couple_required_rates_1200"]["round2_basis"]),
                           key="spring_set.json hypothetical.couple_required_rates_1200.round2_basis.hang_lean_60")}


def sizing(lsets):
    """Per lever set: the A1 targets per unit of T_full (springlib.target_stiffness, in-vivo shares)."""
    sh = S.load_shares()
    fd, _, rho, _, _ = S.lead()
    out = {}
    for key, ls in lsets.items():
        lev = None if ls["levers_back_mm"] is None else (list(ls["levers_back_mm"]), [rho * x for x in ls["levers_back_mm"]], list(fd["side"]))
        Kf, Kb, Ks = S.target_stiffness(1.0, sh, lev)
        out[key] = {"Kf": Kf.tolist(), "Kb": Kb.tolist(), "Ks": Ks.tolist()}
    return r6(out)


# ================================================================================================================ loads

def loads():
    sh = S.load_shares()
    an, _ = S.build_analysis({"levels": {}}, sh)
    holds = [{"label": h["case"], "axis": h["axis"], "frac": h["frac"], "M": h["M"].tolist()} for h in S.hold_cases(an)]
    walk = []
    for mode, b in sorted(S.signed_bounds().items()):
        for ax, nm in (("fe", ("forward", "back")), ("lat", ("right", "left"))):
            for side, word in (("plus", nm[0]), ("minus", nm[1])):
                M = S._profile(an, b[ax][f"{side}_lsj_nm"], b[ax][f"{side}_tj_nm"])
                walk.append({"label": f"walking p95 signed, {mode}, bends {word} ({b[ax][f'{side}_lsj_nm']:.1f} N m at the base)",
                             "axis": ax, "frac": 0.0, "M": M.tolist(), "mode": mode, "sign": side})
    shp = {}
    for ax, lab in (("fe", "hang lean 60"), ("lat", "hang side 36.3 at 1 of range")):
        M = np.array(next(h["M"] for h in holds if h["label"] == lab))
        shp[ax] = {"from": lab, "shape": (M / M[-1]).tolist()}
    return r6({"holds": holds, "walking": walk, "extra_shape": shp})


# ================================================================================================================ human shares and tags

def human():
    inv = S.load_shares()
    r2 = S.load_shares(basis="round2")
    names = inv["levels"]
    rng = inv["ranges_deg"]
    v1 = {a: [x / sum(rng[a]) for x in rng[a]] for a in ("flex", "ext", "lb")}
    rom = json.loads((PKG / "data" / "rom.json").read_text(encoding="utf-8"))
    iv = rom["in_vivo"]
    tags = {}
    for a, key, tot in (("flex", "flex_deg", "fe_total_deg"), ("ext", "ext_deg", "fe_total_deg"), ("lb", "lb_each_way_deg", None)):
        row = []
        for nm in names:
            e = iv[key][nm]
            t = e.get("tag", "unsourced")
            src = e.get("source", "")
            if t == "primary" and ("compilation" in (e.get("conditions") or "") or "representative" in src):
                t = "compilation"
            under = None
            if tot:
                et = iv[tot][nm]
                ut = et.get("tag", "unsourced")
                if ut == "primary" and ("compilation" in (et.get("conditions") or "") or "representative" in et.get("source", "")):
                    ut = "compilation"
                under = {"tag": ut, "source": et.get("source", "")}
            row.append({"tag": t, "source": src, "total": under})
        tags[a] = row
    jv = [rng["flex"][i] + rng["ext"][i] for i in range(4)]
    ji = [float(iv["fe_total_deg"][nm]["value"]) for nm in names[:4]]
    why = (f"Why the two differ: V1's junction ranges ({names[0]} to {names[3]}: {min(jv):.1f} to {max(jv):.1f} deg forward plus back) are well "
           f"below White and Panjabi's representative values ({min(ji):.0f} to {max(ji):.0f} deg; a compilation, mostly in vitro, split "
           f"forward/back by an unsourced rule), so the literature shares put more of the bend at the junction and less low down.")
    return {"why": why, "names": names, "invivo": r6(inv["shares"]), "v1": r6(v1), "round2_basis_equals_v1": bool(np.allclose(
        [r2["shares"][a] for a in ("flex", "ext", "lb")], [v1[a] for a in ("flex", "ext", "lb")])),
        "ranges_deg": r6(rng), "tags": tags, "shares_source": inv["source"], "ranges_source": inv.get("ranges_source")}


# ================================================================================================================ drawing geometry

BONES = [  # (object, file, k = first level whose rotation moves it; 0 = the rigid block, 9 = fixed)
    *[(f"{w}_thoracic_vertebra", "freyja-ribcage-spine.obj", 0) for w in
      ("first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth")],
    ("manubrium", "freyja-ribcage-sternum.obj", 0), ("body_of_sternum", "freyja-ribcage-sternum.obj", 0),
    ("xiphoid_process", "freyja-ribcage-sternum.obj", 0),
    ("tenth_thoracic_vertebra", "freyja-ribcage-spine.obj", 1), ("eleventh_thoracic_vertebra", "freyja-ribcage-spine.obj", 2),
    ("twelfth_thoracic_vertebra", "freyja-ribcage-spine.obj", 3), ("first_lumbar_vertebra", "freyja-ribcage-spine.obj", 4),
    ("second_lumbar_vertebra", "freyja-skeleton-lumbar.obj", 5), ("third_lumbar_vertebra", "freyja-skeleton-lumbar.obj", 6),
    ("fourth_lumbar_vertebra", "freyja-skeleton-lumbar.obj", 7), ("fifth_lumbar_vertebra", "freyja-skeleton-lumbar.obj", 8),
    ("sacrum_(NIH_3D_female)", "freyja-skeleton-pelvis.obj", 9), ("coccyx_(NIH_3D_female)", "freyja-skeleton-pelvis.obj", 9),
]
STERNUM = ("manubrium", "body_of_sternum", "xiphoid_process")


def rdp(P, eps):
    if len(P) < 3:
        return P
    a, b = P[0], P[-1]
    ab = b - a
    L = np.hypot(*ab)
    d = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / L if L > 0 else np.hypot(*(P - a).T)
    i = int(np.argmax(d))
    if d[i] > eps:
        return np.vstack([rdp(P[:i + 1], eps)[:-1], rdp(P[i:], eps)])
    return np.vstack([a, b])


def outline(P2, h=0.8, eps=0.45):
    """Outer silhouette of 2-D points: occupancy grid (h mm), closed and filled, contour at 0.5, simplified (eps mm)."""
    import contourpy
    from scipy import ndimage
    lo = P2.min(axis=0) - 4 * h
    ij = np.floor((P2 - lo) / h).astype(int)
    shp = ij.max(axis=0) + 5
    g = np.zeros(shp, bool)
    g[ij[:, 0], ij[:, 1]] = True
    g = ndimage.binary_closing(g, iterations=2)
    g = ndimage.binary_fill_holes(g)
    gen = contourpy.contour_generator(z=g.astype(float).T)
    lines = gen.lines(0.5)
    best = max(lines, key=len)
    P = best * h + lo + h / 2
    if np.allclose(P[0], P[-1]):
        P = P[:-1]
    Q = rdp(np.vstack([P, P[:1]]), eps)[:-1]
    return Q


def mesh_shapes():
    if not MESH.exists() or not all((MESH / f).exists() for f in {b[1] for b in BONES}):
        return None
    import meshlib
    cache, out, files = {}, [], {}
    st = []
    for name, fn, k in BONES:
        if fn not in cache:
            cache[fn] = meshlib.read_obj(MESH / fn)
            files[fn] = sha12(MESH / fn)
        V, F = cache[fn][name]
        P = meshlib.sample_tris(V, F, 1.2)
        if name in STERNUM:
            st.append(P)
        sag = outline(P[:, [0, 1]])
        cor = outline(P[:, [2, 1]])
        out.append({"name": name.split("_(")[0].replace("_", " "), "k": k, "sag": np.round(sag, 1).tolist(),
                    "cor": np.round(cor, 1).tolist(), "sternum": name in STERNUM})
    stp = np.vstack(st).mean(axis=0)
    return {"shapes": out, "chest": {"sag": np.round(stp[[0, 1]], 1).tolist(), "cor": np.round(stp[[2, 1]], 1).tolist(),
                                     "what": "centroid of the sternum mesh (manubrium, body, xiphoid)"},
            "mesh_files": {f"G/inputs/meshes/{k}": v for k, v in sorted(files.items())}, "kind": "mesh outlines"}


def schematic_shapes(frames):
    """Fallback without meshes: body blocks between disc planes from levels.json (no posterior elements)."""
    out = []
    names = [f["level"] for f in frames]
    for k in range(1, len(frames)):
        a, b = frames[k - 1], frames[k]
        quad = []
        for f, s in ((a, -1), (b, 1)):
            c = np.array(f["c"])
            for ap in ((-14.0, 16.0) if s < 0 else (16.0, -14.0)):
                quad.append((c + ap * np.array(f["ap"]) + s * 3.0 * np.array(f["n"])).tolist())
        q = np.array(quad)
        out.append({"name": names[k - 1] + " to " + names[k], "k": k, "sag": np.round(q[:, [0, 1]], 1).tolist(),
                    "cor": np.round(np.array([[c[2] + s * 18, c[1]] for c, s in zip(q, (-1, 1, 1, -1))]), 1).tolist(), "sternum": False})
    top = np.array(frames[0]["c"])
    blk = [top + [-30, 3, 0], top + [30, 3, 0], top + [30, 220, 0], top + [-30, 220, 0]]
    out.insert(0, {"name": "rigid block (schematic)", "k": 0, "sag": np.round(np.array(blk)[:, [0, 1]], 1).tolist(),
                   "cor": np.round(np.array([[top[2] + s, p[1]] for p, s in zip(blk, (-60, 60, 60, -60))]), 1).tolist(), "sternum": False})
    chest = top + np.array([120.0, 120.0, 0.0])
    return {"shapes": out, "chest": {"sag": chest[[0, 1]].tolist(), "cor": chest[[2, 1]].tolist(), "what": "schematic chest point (no mesh)"},
            "mesh_files": {}, "kind": "schematic blocks (meshes absent)"}


def drawing():
    lj = sl.load_json(sl.LEVELS)
    names = [x["level"] for x in LC.lvls_()]
    raw = {x["level"]: x for x in lj["levels"]}
    ch = {r["level"]: r for r in lj["column"]["chord_path"]["levels"]}
    frames = []
    for nm in names:
        r, c = raw[nm], ch[nm]
        sp = r["local"]["spinous"]["gap_mid_local"]
        frames.append({"level": nm, "c": c["disc_centre_mm"], "ap": c["ap"], "n": c["n"], "ml": c["ml"],
                       "gap_mid_local": sp, "half_ant": r["disc"]["half_depth_ant_mm"], "half_post": r["disc"]["half_depth_post_mm"]})
    shapes = mesh_shapes() or schematic_shapes(frames)
    fd, _, rho, _, _ = S.lead()
    lb = lead_as_detailed()["levers_back_mm"]
    tl = {"round2": {"back": list(fd["back"]), "front": list(fd["front"]), "side": list(fd["side"])},
          "detail": {"back": list(lb), "front": [rho * x for x in lb], "side": list(fd["side"])}}
    return {"frames": r6(frames), "geometry": shapes, "tendon_levers": r6(tl),
            "pitch_mm": lj["column"]["pitch_mm"]}


# ================================================================================================================ embedded page parts

SOLVER_JS = r'''// ===== column solver: a line-for-line port of springlib.SpringColumn on column.Column (dg-006) =====
const INF = Infinity;
function zeros(n) { return new Array(n).fill(0); }
function sum(a) { let s = 0; for (const v of a) s += v; return s; }
function sgnz(v) { return v > 0 ? 1 : (v < 0 ? -1 : 0); }

// scipy.optimize.brentq (scipy/optimize/Zeros/brentq.c), same steps
function brentq(f, xa, xb, xtol, rtol, iter) {
  let xpre = xa, xcur = xb, xblk = 0, fblk = 0, spre = 0, scur = 0;
  let fpre = f(xpre), fcur = f(xcur);
  if (fpre === 0) return xpre;
  if (fcur === 0) return xcur;
  if ((fpre < 0) === (fcur < 0)) throw new Error("brentq: no sign change");
  for (let i = 0; i < iter; i++) {
    if (fpre !== 0 && fcur !== 0 && ((fpre < 0) !== (fcur < 0))) { xblk = xpre; fblk = fpre; spre = scur = xcur - xpre; }
    if (Math.abs(fblk) < Math.abs(fcur)) { xpre = xcur; xcur = xblk; xblk = xpre; fpre = fcur; fcur = fblk; fblk = fpre; }
    const delta = (xtol + rtol * Math.abs(xcur)) / 2;
    const sbis = (xblk - xcur) / 2;
    if (fcur === 0 || Math.abs(sbis) < delta) return xcur;
    if (Math.abs(spre) > delta && Math.abs(fcur) < Math.abs(fpre)) {
      let stry;
      if (xpre === xblk) { stry = -fcur * (xcur - xpre) / (fcur - fpre); }
      else {
        const dpre = (fpre - fcur) / (xpre - xcur), dblk = (fblk - fcur) / (xblk - xcur);
        stry = -fcur * (fblk * dblk - fpre * dpre) / (dblk * dpre * (fblk - fpre));
      }
      if (2 * Math.abs(stry) < Math.min(Math.abs(spre), 3 * Math.abs(sbis) - delta)) { spre = scur; scur = stry; }
      else { spre = sbis; scur = sbis; }
    } else { spre = sbis; scur = sbis; }
    xpre = xcur; fpre = fcur;
    if (Math.abs(scur) > delta) xcur += scur; else xcur += (sbis > 0 ? delta : -delta);
    fcur = f(xcur);
  }
  return xcur;
}

// Cholesky (LAPACK potrf semantics: fails on a non-positive pivot); returns L or null
function cholesky(A) {
  const n = A.length, L = A.map(() => zeros(n));
  for (let j = 0; j < n; j++) {
    let d = A[j][j];
    for (let k = 0; k < j; k++) d -= L[j][k] * L[j][k];
    if (!(d > 0)) return null;
    L[j][j] = Math.sqrt(d);
    for (let i = j + 1; i < n; i++) {
      let s = A[i][j];
      for (let k = 0; k < j; k++) s -= L[i][k] * L[j][k];
      L[i][j] = s / L[j][j];
    }
  }
  return L;
}
function cholSolve(L, b) {
  const n = b.length, y = zeros(n), x = zeros(n);
  for (let i = 0; i < n; i++) { let s = b[i]; for (let k = 0; k < i; k++) s -= L[i][k] * y[k]; y[i] = s / L[i][i]; }
  for (let i = n - 1; i >= 0; i--) { let s = y[i]; for (let k = i + 1; k < n; k++) s -= L[k][i] * x[k]; x[i] = s / L[i][i]; }
  return x;
}

// springlib.Units
class Units {
  constructor(n, rows) {
    let U = 0; for (const r of rows) U = Math.max(U, r.length);
    this.n = n; this.U = U;
    const mk = (v) => Array.from({ length: n }, () => new Array(U).fill(v));
    this.lev = mk(0); this.k_pos = mk(0); this.k_neg = mk(0); this.F0 = mk(0);
    this.dk_pos = mk(INF); this.dk_neg = mk(INF); this.k2_pos = mk(0); this.k2_neg = mk(0);
    this.two_way = mk(true); this.tr_pos = mk(INF); this.tr_neg = mk(INF); this.tag = mk(null);
    rows.forEach((r, i) => r.forEach((u, j) => {
      this.lev[i][j] = u.lev; this.k_pos[i][j] = u.k_pos;
      this.k_neg[i][j] = (u.k_neg !== undefined ? u.k_neg : u.k_pos);
      this.F0[i][j] = u.F0 || 0;
      if (u.dk_pos !== undefined && u.dk_pos !== null) { this.dk_pos[i][j] = u.dk_pos; this.k2_pos[i][j] = u.k2_pos; }
      if (u.dk_neg !== undefined && u.dk_neg !== null) { this.dk_neg[i][j] = u.dk_neg; this.k2_neg[i][j] = u.k2_neg; }
      this.k2_pos[i][j] = isFinite(this.dk_pos[i][j]) ? this.k2_pos[i][j] : this.k_pos[i][j];
      this.k2_neg[i][j] = isFinite(this.dk_neg[i][j]) ? this.k2_neg[i][j] : this.k_neg[i][j];
      this.two_way[i][j] = (u.two_way === undefined ? true : u.two_way);
      this.tr_pos[i][j] = (u.tr_pos === undefined || u.tr_pos === null) ? INF : u.tr_pos;
      this.tr_neg[i][j] = (u.tr_neg === undefined || u.tr_neg === null) ? INF : u.tr_neg;
      this.tag[i][j] = u.tag || null;
    }));
  }
  // one unit: force (tension +), tangent, energy
  force1(i, j, d, dsign) {
    const a = Math.abs(d);
    const sg = d > 0 ? 1 : (d < 0 ? -1 : dsign);
    const pos = sg > 0;
    const k1 = pos ? this.k_pos[i][j] : this.k_neg[i][j];
    const k2 = pos ? this.k2_pos[i][j] : this.k2_neg[i][j];
    const dk = pos ? this.dk_pos[i][j] : this.dk_neg[i][j];
    const lo = Math.min(a, dk);
    let hi = Math.max(a - dk, 0); if (!isFinite(hi)) hi = 0;
    const F0 = this.F0[i][j];
    const mag = F0 + k1 * lo + k2 * hi;
    const tan = a < dk ? k1 : k2;
    const en = F0 * a + 0.5 * k1 * lo * lo + k1 * (isFinite(dk) ? dk : 0) * hi + 0.5 * k2 * hi * hi;
    const act = this.two_way[i][j] || pos;
    return act ? [sg * mag, tan, en] : [0, 0, 0];
  }
  breakaway() {
    const Pp = zeros(this.n), Pm = zeros(this.n);
    for (let i = 0; i < this.n; i++) for (let j = 0; j < this.U; j++) {
      const al = Math.abs(this.lev[i][j]), sp = sgnz(this.lev[i][j]);
      if (this.two_way[i][j] || sp > 0) Pp[i] += this.F0[i][j] * al;
      if (this.two_way[i][j] || sp < 0) Pm[i] += this.F0[i][j] * al;
    }
    return [Pp, Pm];
  }
  travelLimits() {
    const hi = new Array(this.n).fill(INF), lo = new Array(this.n).fill(-INF);
    for (let i = 0; i < this.n; i++) {
      let mu = INF, md = INF;
      for (let j = 0; j < this.U; j++) {
        const L = this.lev[i][j], al = Math.abs(L);
        let up = L > 0 ? this.tr_pos[i][j] / al : (L < 0 ? this.tr_neg[i][j] / al : INF);
        let dn = L > 0 ? this.tr_neg[i][j] / al : (L < 0 ? this.tr_pos[i][j] / al : INF);
        if (!(this.two_way[i][j] || L > 0)) up = INF;
        if (Number.isNaN(up)) up = INF;
        if (Number.isNaN(dn)) dn = INF;
        mu = Math.min(mu, up); md = Math.min(md, dn);
      }
      if (this.U) { hi[i] = mu; lo[i] = -md; }
    }
    return [hi, lo];
  }
}

// springlib.units_from_set / _unit
function unitOf(p, lev, tag) {
  const k = +(p.k_n_mm || 0);
  const u = { lev: +lev, k_pos: k, k_neg: (p.k_neg_n_mm !== undefined && p.k_neg_n_mm !== null) ? +p.k_neg_n_mm : k, F0: +(p.preload_n || 0),
    two_way: p.two_way === undefined ? true : !!p.two_way, tr_pos: p.travel_pos_mm, tr_neg: p.travel_neg_mm, tag: tag };
  if (p.knee_pos_mm !== undefined && p.knee_pos_mm !== null) { u.dk_pos = +p.knee_pos_mm; u.k2_pos = +p.k2_pos_n_mm; }
  if (p.knee_neg_mm !== undefined && p.knee_neg_mm !== null) { u.dk_neg = +p.knee_neg_mm; u.k2_neg = +p.k2_neg_n_mm; }
  return u;
}
function unitsFromSet(set, names) {
  const n = names.length, rows = { fe: names.map(() => []), lat: names.map(() => []) };
  names.forEach((name, i) => {
    const ent = (set.levels || {})[name] || {};
    const sp = ent.spinous;
    if (sp && ((sp.k_n_mm || 0) > 0 || (sp.preload_n || 0) > 0 || (sp.k_neg_n_mm || 0) > 0)) {
      rows.fe[i].push(unitOf(sp, sp.r_mm, "spinous"));
      if (sp.ml_mm) rows.lat[i].push(unitOf(sp, sp.ml_mm, "spinous"));
    }
    const tr = ent.transverse;
    if (tr && ((tr.k_n_mm || 0) > 0 || (tr.preload_n || 0) > 0)) {
      for (const [s, nm] of [[1, "left"], [-1, "right"]]) {
        rows.fe[i].push(unitOf(tr, tr.ap_mm || 0, "transverse " + nm));
        rows.lat[i].push(unitOf(tr, s * tr.r_mm, "transverse " + nm));
      }
    }
    for (const gu of (ent.units || [])) {          // generic units: signed fe and side levers
      if (gu.fe_lever_mm) rows.fe[i].push(unitOf(gu, gu.fe_lever_mm, gu.tag || "unit"));
      if (gu.lat_lever_mm) rows.lat[i].push(unitOf(gu, gu.lat_lever_mm, gu.tag || "unit"));
    }
  });
  return { fe: new Units(n, rows.fe), lat: new Units(n, rows.lat) };
}

// column.Column (linear axial law) wrapped as springlib.SpringColumn
class SpringColumn {
  // d: {names, lev (G x n), xc, k, T0, c_pos, c_neg, kj_pos, kj_neg, lo, hi, C, m_st, locked (bool n)}
  constructor(d, units) {
    this.names = d.names.slice(); this.lev = d.lev.map(r => r.slice());
    this.G = this.lev.length; this.n = this.lev[0].length;
    this.xc = d.xc.slice(); this.k = d.k.slice(); this.T0 = d.T0.slice();
    this.c_pos = d.c_pos.slice(); this.c_neg = d.c_neg.slice();
    this.kj_pos = d.kj_pos.slice(); this.kj_neg = d.kj_neg.slice();
    this.lo = d.lo.slice(); this.hi = d.hi.slice();
    this.N_ref = sum(this.T0); this.C = d.C; this.m_st = d.m_st.slice();
    this.locked_mask = d.locked ? d.locked.slice() : new Array(this.n).fill(false);
    // wrap
    this.u = units;
    [this.P_plus, this.P_minus] = units.breakaway();
    this.has_pre = this.P_plus.map((p, i) => (p + this.P_minus[i]) > 0);
    this.anyPre = this.has_pre.some(v => v);
    const [thi, tlo] = units.travelLimits();
    this.range_hi = this.hi.slice(); this.range_lo = this.lo.slice();
    this.travel_limited = { hi: thi.map((t, i) => t < this.hi[i] - 1e-12), lo: tlo.map((t, i) => t > this.lo[i] + 1e-12) };
    this.hi = this.hi.map((h, i) => Math.min(h, thi[i]));
    this.lo = this.lo.map((l, i) => Math.max(l, tlo[i]));
    this.real_lo = this.lo.slice(); this.real_hi = this.hi.slice();
    this.side = new Array(this.n).fill(1);
    const u = units;
    let fast = u.U === 0;
    if (!fast) {
      fast = true;
      for (let i = 0; i < this.n; i++) for (let j = 0; j < u.U; j++)
        if (u.F0[i][j] !== 0 || !u.two_way[i][j] || isFinite(u.dk_pos[i][j]) || isFinite(u.dk_neg[i][j])) fast = false;
    }
    this.fast = fast;
    if (fast && u.U) {
      for (let i = 0; i < this.n; i++) {
        let sp = 0, sn = 0;
        for (let j = 0; j < u.U; j++) {
          const L = u.lev[i][j], l2 = L * L;
          sp += l2 * (L > 0 ? u.k_pos[i][j] : u.k_neg[i][j]);
          sn += l2 * (L > 0 ? u.k_neg[i][j] : u.k_pos[i][j]);
        }
        this.kj_pos[i] += sp; this.kj_neg[i] += sn;
      }
    }
    this.th0 = this.reference();
    this.q0 = this._q(this.th0);
  }
  _c(th) { return th.map((t, i) => t >= 0 ? this.c_pos[i] : this.c_neg[i]); }
  _kj(th) { return th.map((t, i) => t >= 0 ? this.kj_pos[i] : this.kj_neg[i]); }
  _q(th) { const c = this._c(th); return th.map((t, i) => 0.5 * c[i] * t * t); }
  lockVector() { return this.locked_mask.map((m, i) => m ? this.th0[i] : NaN); }

  // springlib.SpringColumn.law -> [m, k, e, F]
  law(th, side) {
    const kj = this._kj(th);
    if (this.fast) return [th.map((t, i) => kj[i] * t), kj, th.map((t, i) => 0.5 * kj[i] * t * t), null];
    side = side || this.side;
    const n = this.n, U = this.u.U, m = zeros(n), k = zeros(n), e = zeros(n), F = [];
    for (let i = 0; i < n; i++) {
      const Fi = new Array(U).fill(0);
      for (let j = 0; j < U; j++) {
        const L = this.u.lev[i][j];
        const [f, tn, en] = this.u.force1(i, j, L * th[i], sgnz(L) * side[i]);
        Fi[j] = f; m[i] += L * f; k[i] += L * L * tn; e[i] += en;
      }
      m[i] += kj[i] * th[i]; k[i] += kj[i]; e[i] += 0.5 * kj[i] * th[i] * th[i];
      F.push(Fi);
    }
    return [m, k, e, F];
  }

  reference() {
    const n = this.n, net = zeros(n);
    for (let i = 0; i < n; i++) {
      let s = 0, sc = Math.abs(this.m_st[i]) + 1.0;
      for (let g = 0; g < this.G; g++) { s += this.T0[g] * this.lev[g][i]; sc += Math.abs(this.T0[g]) * Math.abs(this.lev[g][i]); }
      net[i] = this.m_st[i] - s;
      if (Math.abs(net[i]) <= 1e-9 * sc) net[i] = 0;   // springlib.SpringColumn.reference: float noise is zero
    }
    const th = zeros(n), side = new Array(n).fill(1), N = sum(this.T0);
    for (let i = 0; i < n; i++) {
      if (-this.P_minus[i] <= net[i] && net[i] <= this.P_plus[i]) { side[i] = net[i] >= 0 ? 1 : -1; continue; }
      const s = net[i] > 0 ? 1 : -1;
      side[i] = s;
      const f = (t) => {
        const v = zeros(n); v[i] = t;
        const sd = new Array(n).fill(s);
        const [m] = this.law(v, sd);
        const c = t >= 0 ? this.c_pos[i] : this.c_neg[i];
        return m[i] + N * c * t - net[i];
      };
      const end = s > 0 ? this.hi[i] : this.lo[i];
      if (f(end) * s <= 0) th[i] = end;
      else th[i] = s > 0 ? brentq(f, 0.0, end, 1e-14, 1e-12, 100) : brentq(f, end, 0.0, 1e-14, 1e-12, 100);
    }
    this.side = side;
    return th.map((t, i) => Math.min(Math.max(t, this.lo[i]), this.hi[i]));
  }

  stretch(th, D, x) {
    const q = this._q(th), dq = sum(q) - sum(this.q0), out = zeros(this.G);
    for (let g = 0; g < this.G; g++) {
      let s = 0; for (let i = 0; i < this.n; i++) s += this.lev[g][i] * (th[i] - this.th0[i]);
      out[g] = this.T0[g] / this.k[g] + s + dq - D + this.xc[g] * x;
    }
    return out;
  }
  energy(z, M, x) {
    const n = this.n, th = z.slice(0, n), D = z[n];
    const s = this.stretch(th, D, x);
    const [, , e] = this.law(th);
    let E = 0;
    for (let i = 0; i < n; i++) E += e[i] - M[i] * th[i];
    E += this.N_ref * D + D * D / (2 * this.C);
    for (let g = 0; g < this.G; g++) { const sp = Math.max(s[g], 0); E += 0.5 * this.k[g] * sp * sp; }
    return E;
  }
  gradHess(z, M, x) {
    const n = this.n, G = this.G, th = z.slice(0, n), D = z[n];
    const s = this.stretch(th, D, x);
    const taut = s.map(v => v > 0), T = s.map((v, g) => this.k[g] * Math.max(v, 0));
    const c = this._c(th);
    const v = this.lev.map(r => r.map((L, i) => L + c[i] * th[i]));
    const [m, kk] = this.law(th);
    const g = zeros(n + 1);
    for (let i = 0; i < n; i++) { let tv = 0; for (let a = 0; a < G; a++) tv += T[a] * v[a][i]; g[i] = m[i] - M[i] + tv; }
    const N = this.N_ref + D / this.C;
    g[n] = N - sum(T);
    const H = Array.from({ length: n + 1 }, () => zeros(n + 1));
    const kt = this.k.map((kg, a) => taut[a] ? kg : 0), Ts = sum(T);
    for (let i = 0; i < n; i++) {
      for (let j = 0; j < n; j++) { let s2 = 0; for (let a = 0; a < G; a++) s2 += v[a][i] * kt[a] * v[a][j]; H[i][j] = s2; }
      H[i][i] += kk[i] + Ts * c[i];
      let s3 = 0; for (let a = 0; a < G; a++) s3 += kt[a] * v[a][i];
      H[i][n] = H[n][i] = -s3;
    }
    H[n][n] = 1 / this.C + sum(kt);
    return [g, H, T, N];
  }
  momentScale(z, M, T) {
    const n = this.n, th = z.slice(0, n), c = this._c(th), [m] = this.law(th), s = zeros(n + 1);
    for (let i = 0; i < n; i++) {
      let tv = 0; for (let a = 0; a < this.G; a++) tv += T[a] * (Math.abs(this.lev[a][i]) + Math.abs(c[i] * th[i]));
      s[i] = Math.abs(M[i]) + tv + Math.abs(m[i]) + this.P_plus[i] + this.P_minus[i] + 1.0;
    }
    s[n] = Math.max(sum(T), this.N_ref, 1.0);
    return s;
  }

  // column.Column.solve (projected Newton)
  baseSolve(M, x, z0, tol, maxit) {
    const n = this.n, lk = this.lockVector(), isLk = lk.map(v => !Number.isNaN(v));
    let z = z0 === null ? this.th0.concat([0]) : z0.slice();
    for (let i = 0; i < n; i++) { z[i] = Math.min(Math.max(z[i], this.lo[i]), this.hi[i]); if (isLk[i]) z[i] = lk[i]; }
    const lo = this.lo.map((l, i) => isLk[i] ? lk[i] : l).concat([-INF]);
    const hi = this.hi.map((h, i) => isLk[i] ? lk[i] : h).concat([INF]);
    const lkFull = isLk.concat([false]);
    let E = this.energy(z, M, x);
    for (let it = 0; it < maxit; it++) {
      const [g, H, T] = this.gradHess(z, M, x);
      const eps = 1e-12;
      const free = z.map((zi, i) => !(((zi <= lo[i] + eps) && (g[i] > 0)) || ((zi >= hi[i] - eps) && (g[i] < 0)) || lkFull[i]));
      const scale = this.momentScale(z, M, T);
      const idx = []; for (let i = 0; i <= n; i++) if (free[i]) idx.push(i);
      if (idx.every(i => Math.abs(g[i]) <= tol * scale[i])) break;
      const Hf = idx.map(i => idx.map(j => H[i][j])), gf = idx.map(i => -g[i]);
      let L = cholesky(Hf);
      if (L === null) {
        let mx = 1.0; for (let a = 0; a < idx.length; a++) mx = Math.max(mx, Math.abs(Hf[a][a]));
        let mu = 1e-8 * mx;
        while (true) {
          L = cholesky(Hf.map((r, a) => r.map((v, b) => a === b ? v + mu : v)));
          if (L !== null) break;
          mu *= 10;
        }
      }
      const p = cholSolve(L, gf);
      const step = zeros(n + 1); idx.forEach((i, a) => { step[i] = p[a]; });
      let t = 1.0, accepted = false, zn = null, En = 0;
      for (let ls = 0; ls < 60; ls++) {
        zn = z.map((zi, i) => Math.min(Math.max(zi + t * step[i], lo[i]), hi[i]));
        En = this.energy(zn, M, x);
        let gd = 0; for (let i = 0; i <= n; i++) gd += g[i] * (zn[i] - z[i]);
        if (En <= E + 1e-4 * gd || En <= E - 1e-14 * Math.abs(E)) { accepted = true; break; }
        t *= 0.5;
      }
      if (!accepted) { zn = z.map((zi, i) => Math.min(Math.max(zi + step[i], lo[i]), hi[i])); En = this.energy(zn, M, x); }
      let dmax = 0; for (let i = 0; i <= n; i++) dmax = Math.max(dmax, Math.abs(zn[i] - z[i]));
      if (dmax < 1e-15) { z = zn; break; }
      z = zn; E = En;
    }
    return this.result(z, M, x, lk);
  }
  baseResult(z, M, x, lk) {
    const n = this.n, [g, , T, N] = this.gradHess(z, M, x), th = z.slice(0, n);
    const isLk = lk.map(v => !Number.isNaN(v));
    const on = th.map((t, i) => ((t <= this.lo[i] + 1e-12) || (t >= this.hi[i] - 1e-12)) && !isLk[i]);
    const scale = this.momentScale(z, M, T);
    let res = 0;
    for (let i = 0; i < n; i++) {
      const stop = -g[i];
      let r = (on[i] || isLk[i]) ? 0 : Math.abs(g[i]) / scale[i];
      const bad = on[i] && (((th[i] >= this.hi[i] - 1e-12) && (stop < -1e-6 * scale[i])) || ((th[i] <= this.lo[i] + 1e-12) && (stop > 1e-6 * scale[i])));
      if (bad) r = Math.abs(stop) / scale[i];
      res = Math.max(res, r);
    }
    const stop = th.map((t, i) => on[i] ? -g[i] : 0);
    res = Math.max(res, Math.abs(g[n]) / scale[n]);
    return { th: th.slice(), D: z[n], T: T.slice(), N: N, stop: stop, x: x, z: z.slice(), residual: res, sum: sum(th),
      lock: th.map((t, i) => isLk[i] ? -g[i] : 0), locked: isLk };
  }
  // springlib.SpringColumn.result
  result(z, M, x, lk) {
    const r = this.baseResult(z, M, x, lk), n = this.n;
    if (!this.anyPre) { r.held = new Array(n).fill(false); r.held_moment = zeros(n); return r; }
    const th = z.slice(0, n), [g, , T] = this.gradHess(z, M, x), [m0] = this.law(th);
    const applied = th.map((t, i) => -(g[i] - m0[i]));
    const isLk = lk.map(v => !Number.isNaN(v));
    const on = th.map((t, i) => ((t <= this.lo[i] + 1e-12) || (t >= this.hi[i] - 1e-12)) && !isLk[i]);
    const held = th.map((t, i) => this.has_pre[i] && (Math.abs(t) < 1e-15) && !isLk[i] && !on[i]);
    const scale = this.momentScale(z, M, T);
    let res = 0;
    for (let i = 0; i < n; i++) {
      let ri = 0;
      if (held[i]) ri = Math.max(Math.max(applied[i] - this.P_plus[i], -this.P_minus[i] - applied[i]), 0) / scale[i];
      const freeI = !held[i] && !on[i] && !isLk[i];
      if (freeI) ri = Math.abs(g[i]) / scale[i];
      const bad = on[i] && (((th[i] >= this.hi[i] - 1e-12) && (-g[i] < -1e-6 * scale[i])) || ((th[i] <= this.lo[i] + 1e-12) && (-g[i] > 1e-6 * scale[i])));
      if (bad) ri = Math.abs(g[i]) / scale[i];
      res = Math.max(res, ri);
    }
    r.residual = Math.max(res, Math.abs(g[n]) / scale[n]);
    r.held = held;
    r.held_moment = held.map((h, i) => h ? applied[i] : 0);
    r.stop = r.stop.map((s, i) => held[i] ? 0 : s);
    return r;
  }
  // springlib.SpringColumn.solve (preload breakaway as an active set)
  solve(M, x, z0) {
    const tol = 1e-10, maxit = 200, n = this.n;
    if (!this.anyPre) {
      this.lo = this.real_lo.slice(); this.hi = this.real_hi.slice();
      return this.annotate(this.baseSolve(M, x, z0 === undefined ? null : z0, tol, maxit));
    }
    let z = (z0 === undefined || z0 === null) ? this.th0.concat([0]) : z0.slice();
    let th = z.slice(0, n);
    this.side = th.map((t, i) => t > 0 ? 1 : (t < 0 ? -1 : this.side[i]));
    let r = null;
    for (let loop = 0; loop < 60; loop++) {
      this.lo = this.real_lo.map((l, i) => (this.has_pre[i] && this.side[i] > 0) ? Math.max(l, 0) : l);
      this.hi = this.real_hi.map((h, i) => (this.has_pre[i] && this.side[i] < 0) ? Math.min(h, 0) : h);
      r = this.baseSolve(M, x, z, tol, maxit);
      z = r.z; th = z.slice(0, n);
      const [g] = this.gradHess(z, M, x), [m0] = this.law(th);
      const applied = th.map((t, i) => -(g[i] - m0[i]));
      let best = -1, bv = -INF;
      for (let i = 0; i < n; i++) {
        const at0 = this.has_pre[i] && Math.abs(th[i]) < 1e-15 && !r.locked[i];
        let v = null;
        if (at0 && this.side[i] > 0 && applied[i] < -this.P_minus[i] * (1 + 1e-12) - 1e-9) v = -applied[i] - this.P_minus[i];
        if (at0 && this.side[i] < 0 && applied[i] > this.P_plus[i] * (1 + 1e-12) + 1e-9) v = applied[i] - this.P_plus[i];
        if (v !== null && v > bv) { bv = v; best = i; }
      }
      if (best < 0) break;
      this.side[best] = -this.side[best];
    }
    this.lo = this.real_lo.slice(); this.hi = this.real_hi.slice();
    return this.annotate(this.result(z, M, x, this.lockVector()));
  }
  unitForces(th) {
    const F = [];
    for (let i = 0; i < this.n; i++) {
      const Fi = [];
      for (let j = 0; j < this.u.U; j++) { const L = this.u.lev[i][j]; Fi.push(this.u.force1(i, j, L * th[i], sgnz(L) * this.side[i])[0]); }
      F.push(Fi);
    }
    return F;
  }
  annotate(r) {
    const F = this.unitForces(r.th), n = this.n;
    if (r.held.some(v => v)) {
      for (let i = 0; i < n; i++) if (r.held[i]) {
        const P = this.P_plus[i] + this.P_minus[i];
        const frac = P > 0 ? r.held_moment[i] / (0.5 * P) : 0;
        for (let j = 0; j < this.u.U; j++) F[i][j] = frac * this.u.F0[i][j] * sgnz(this.u.lev[i][j]);
      }
    }
    r.unit_force = F;
    r.spring_axial = F.map(row => sum(row));
    r.N_pivot = r.spring_axial.map(s => r.N + s);
    return r;
  }
  // column.Column.x_for_total
  xForTotal(M, target, z0) {
    const cache = { z: z0 === undefined ? null : z0, r: null };
    const f = (x) => { const r = this.solve(M, x, cache.z); cache.z = r.z; cache.r = r; return r.sum - target; };
    let a = -20.0, b = 20.0, fa = f(a), fb = f(b);
    while (fa > 0) { a *= 2; fa = f(a); if (a < -1e5) throw new Error("no lower bracket"); }
    while (fb < 0) { b *= 2; fb = f(b); if (b > 1e5) throw new Error("no upper bracket"); }
    const x = brentq(f, a, b, 1e-10, 1e-12, 200);
    return this.solve(M, x, cache.z);
  }
  // build_spring_model.reach_solve: when the commanded total is past what the column can reach (stops or spring travel end it first),
  // solve at the bracket limit, then hold the column REACH_BACKOFF inside the furthest total it reaches
  xForTotalSafe(M, target) {
    try { return { r: this.xForTotal(M, target), reachable: true, reach: null }; }
    catch (e) {
      const msg = String(e && e.message);
      if (msg.indexOf("bracket") < 0) throw e;
      const up = msg.indexOf("upper") >= 0;
      const lim = this.solve(M, up ? X_LIMIT : -X_LIMIT, null);
      const reach = lim.sum;
      return { r: this.xForTotal(M, up ? reach - REACH_BACKOFF : reach + REACH_BACKOFF), reachable: false, reach: reach };
    }
  }
}
const X_LIMIT = 20.0 * Math.pow(2, 13), REACH_BACKOFF = 1e-4;

// springlib.top_position / shape_metrics (pts: standing disc centres in the view plane, top level first)
function topPosition(th, pts) {
  let p = pts[0].slice();
  for (let k = 1; k < th.length; k++) {
    const c = Math.cos(th[k]), s = Math.sin(th[k]), v0 = p[0] - pts[k][0], v1 = p[1] - pts[k][1];
    p = [pts[k][0] + v0 * c + v1 * s, pts[k][1] - v0 * s + v1 * c];
  }
  return p;
}
function shapeMetrics(thRad, share, pts, names) {
  const R = 180 / Math.PI, th = thRad.map(t => t * R), tot = sum(th);
  const ideal = share.map(s => s * tot), err = th.map((t, i) => t - ideal[i]);
  const a = topPosition(th.map(t => t / R), pts), b = topPosition(ideal.map(t => t / R), pts);
  const d = [a[0] - b[0], a[1] - b[1]];
  let redis = 0; for (const e of err) if (e > 0) redis += e;
  let wi = 0; err.forEach((e, i) => { if (Math.abs(e) > Math.abs(err[wi])) wi = i; });
  let kink = 0; for (let i = 0; i + 1 < err.length; i++) kink = Math.max(kink, Math.abs(err[i + 1] - err[i]));
  return { total_deg: tot, angles_deg: th, share_deg: ideal, error_deg: err, redistribution_deg: redis, kink_deg: kink,
    chest_shift_mm: Math.hypot(d[0], d[1]), chest_shift_vec_mm: d, worst_level: names[wi], worst_level_error_deg: err[wi] };
}
if (typeof module !== "undefined") module.exports = { SpringColumn, Units, unitsFromSet, shapeMetrics, topPosition, brentq };

// ===== the page's state -> springlib spring set -> columns (parallel to build_spring_model.state_to_set and springlib.build_analysis)
function setFromState(st) {
  const out = { ring: !!st.ring, levels: {} }, sc = +(st.scale === undefined ? 1 : st.scale);
  for (const name of Object.keys(st.levels)) {
    const us = [];
    for (const u of st.levels[name].units) {
      for (const s of (u.mirror ? [1, -1] : [1])) {
        const g = { tag: u.tag, fe_lever_mm: u.fe, lat_lever_mm: s * u.lat, k_n_mm: u.k * sc, k_neg_n_mm: u.kn * sc, preload_n: u.F0,
          travel_pos_mm: u.trp, travel_neg_mm: u.trn };
        if (u.dkp !== undefined && u.dkp !== null) { g.knee_pos_mm = u.dkp; g.k2_pos_n_mm = u.k2p * sc; }
        if (u.dkn !== undefined && u.dkn !== null) { g.knee_neg_mm = u.dkn; g.k2_neg_n_mm = u.k2n * sc; }
        us.push(g);
      }
    }
    out.levels[name] = { units: us };
  }
  return out;
}
const PRE_ORDER = { fe: ["back", "front", "side", "side"], lat: ["side", "side", "back", "front"] };
function buildColumns(DATA, st, locked) {
  const set = setFromState(st), names = DATA.names, units = unitsFromSet(set, names), out = {};
  for (const ax of ["fe", "lat"]) {
    const b = DATA.axes[st.levers][ax], ring = DATA.ring_kj[ax];
    const d = { names: b.names, lev: b.lev, xc: b.xc, k: b.k, T0: PRE_ORDER[ax].map(g => +st.pre[g]), c_pos: b.c_pos, c_neg: b.c_neg,
      kj_pos: st.ring ? ring.kj_pos : b.kj_pos, kj_neg: st.ring ? ring.kj_neg : b.kj_neg, lo: b.lo, hi: b.hi, C: b.C, m_st: b.m_st,
      locked: locked || null };
    out[ax] = new SpringColumn(d, units[ax]);
  }
  return out;
}
// springlib.total_for: frac of the axis range (rad)
function totalFor(DATA, axis, frac) {
  const r = DATA.human.ranges_deg, s = (a) => sum(r[a]) * Math.PI / 180;
  let tot = axis === "lat" ? frac * s("lb") : (frac >= 0 ? frac * s("flex") : frac * s("ext"));
  if (Math.abs(frac) >= 1) tot -= (frac >= 0 ? 1 : -1) * 1e-7;
  return tot;
}
if (typeof module !== "undefined") Object.assign(module.exports, { setFromState, buildColumns, totalFor });
'''


PAGE_CSS = r''':root { --bg: #fbfbfa; --surface: #ffffff; --ink: #191919; --ink2: #555555; --line: #d9d9d6; --robot: #257de0; --robot-fill: #dbe8f8;
  --human: #f47230; --spring: #00a07f; --back: #6a4ce2; --front: #c2477a; --bad: #c62828; --warn: #a65e00; --band: #e9e9e6; --fixed: #c9c6c0; }
* { box-sizing: border-box; }
html { font-size: 17px; }
body { margin: 0; background: var(--bg); color: var(--ink); font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; line-height: 1.4; }
header { padding: 14px 22px 4px; }
h1 { font-size: 1.5rem; margin: 0 0 4px; }
h2 { font-size: 1.1rem; margin: 0 0 8px; }
h3 { font-size: 1rem; margin: 10px 0 6px; }
.sub { margin: 0; color: var(--ink2); max-width: 70em; }
.layout { display: grid; grid-template-columns: minmax(300px, 360px) minmax(0, 1.35fr) minmax(0, 1fr); gap: 18px; padding: 12px 22px; align-items: start; }
@media (max-width: 1180px) { .layout { grid-template-columns: minmax(320px, 360px) 1fr; } #right { grid-column: 1 / -1; } }
aside { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; max-height: calc(100vh - 40px); overflow-y: auto; position: sticky; top: 10px; }
main, #right { min-width: 0; }
.group { border-top: 1px solid var(--line); padding: 8px 0 6px; }
.group:first-child { border-top: none; }
.group > h2 { font-size: 1rem; margin: 2px 0 6px; }
.row { display: grid; grid-template-columns: 1fr 86px; gap: 2px 8px; align-items: center; margin: 4px 0 8px; }
.row label { grid-column: 1 / -1; font-size: .92rem; color: var(--ink); }
.row label .u { color: var(--ink2); }
.row input[type=range] { width: 100%; accent-color: var(--robot); }
.row input[type=number] { width: 86px; font: inherit; font-size: .92rem; padding: 2px 4px; border: 1px solid var(--line); border-radius: 4px; }
.row.dis { opacity: .45; }
button { font: inherit; font-size: .92rem; padding: 5px 10px; border: 1px solid #b9b9b4; border-radius: 6px; background: #f3f3f1; color: var(--ink); cursor: pointer; }
button:hover { background: #e9e9e6; }
button.on { background: var(--ink); color: #fff; border-color: var(--ink); }
.btns { display: flex; flex-wrap: wrap; gap: 6px; }
.btns.presets button { text-align: left; width: 100%; }
select { font: inherit; font-size: .92rem; padding: 3px; max-width: 100%; }
details { border: 1px solid var(--line); border-radius: 6px; margin: 6px 0; padding: 4px 8px; }
details summary { cursor: pointer; font-weight: 600; font-size: .95rem; }
details .sub2 { font-size: .85rem; color: var(--ink2); margin: 4px 0; }
.chk { display: inline-flex; gap: 6px; align-items: center; font-size: .92rem; margin-right: 10px; }
.chk.big { font-size: 1rem; font-weight: 600; }
.toolbar { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; }
.seg { display: inline-flex; }
.seg button { border-radius: 0; }
.seg button:first-child { border-radius: 6px 0 0 6px; }
.seg button:last-child { border-radius: 0 6px 6px 0; border-left: none; }
.sel { font-size: .92rem; display: inline-flex; gap: 6px; align-items: center; }
.why { color: var(--ink2); font-size: .9rem; margin: 6px 0 4px; }
.viewwrap { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; }
#col { width: 100%; display: block; }
.legend { display: flex; flex-wrap: wrap; gap: 4px 16px; font-size: .9rem; margin: 6px 2px; color: var(--ink); }
.legend span.k { display: inline-block; width: 22px; height: 0; border-top: 3px solid; vertical-align: middle; margin-right: 5px; }
.legend span.box { display: inline-block; width: 14px; height: 14px; vertical-align: -2px; margin-right: 5px; border: 1.5px solid; border-radius: 3px; }
#summary { margin-top: 8px; }
table { border-collapse: collapse; width: 100%; font-size: .9rem; background: var(--surface); }
th, td { border-bottom: 1px solid var(--line); padding: 4px 6px; text-align: right; vertical-align: top; }
th { color: var(--ink2); font-weight: 600; }
td:first-child, th:first-child { text-align: left; }
td.note { text-align: left; font-size: .84rem; min-width: 9em; }
.bad { color: var(--bad); font-weight: 600; }
.warn { color: var(--warn); font-weight: 600; }
.ok { color: #1b6e2a; }
.tile { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
.tile > div { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 8px 10px; }
.tile .big { font-size: 1.6rem; font-weight: 700; }
.tile .lab { font-size: .85rem; color: var(--ink2); }
.howto { background: #f4f7fb; border: 1px solid #cfdcec; border-radius: 8px; padding: 10px 14px; margin-bottom: 12px; }
.howto ul { margin: 0; padding-left: 1.1em; }
.howto li { margin: 2px 0; font-size: .94rem; }
#bars svg { width: 100%; display: block; background: var(--surface); border: 1px solid var(--line); border-radius: 8px; margin-bottom: 10px; }
.foot { color: var(--ink2); }
.small { font-size: .84rem; }
#readouts h3 { margin-top: 14px; }
#readouts { overflow-x: auto; }
#readouts table { min-width: 0; }
#readouts td.note { white-space: normal; }
footer { padding: 10px 22px 30px; color: var(--ink2); font-size: .84rem; border-top: 1px solid var(--line); margin-top: 10px; }
footer code { font-size: .8rem; }
.err { color: var(--bad); font-weight: 600; padding: 6px; }
'''


PAGE_JS = r'''// ===== page: controls, drawing, bars, read-outs =====
(function () {
"use strict";
const R2D = 180 / Math.PI, NAMES = DATA.names, N = NAMES.length;
const HR = DATA.human.ranges_deg;
const SUM = { flex: sum(HR.flex), ext: sum(HR.ext), lb: sum(HR.lb) };
const LOADS = [{ label: "none", axis: null }].concat(DATA.loads.holds.map(h => Object.assign({ kind: "hold" }, h)),
  DATA.loads.walking.map(w => Object.assign({ kind: "walk" }, w)));
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const f1 = (v) => (Math.abs(v) < 0.05 ? 0 : v).toFixed(1), f2 = (v) => v.toFixed(2), f0 = (v) => Math.round(v).toString();
const SV = (v) => (Math.abs(v) < 0.05 ? "0.0" : (v >= 0 ? "+" : "\u2212") + Math.abs(v).toFixed(1));
let st = null, out = null, raf = 0;

function clone(o) { return JSON.parse(JSON.stringify(o)); }
function fromPreset(key, keepView) {
  const p = clone(DATA.presets[key]);
  const old = st;
  st = { preset: key, ring: p.ring, pre: p.pre, levels: p.levels, levers: p.levers, scale: 1.0, tfull: p.t_full || 1200,
    view: keepView && old ? old.view : "side", overlay: keepView && old ? old.overlay : true, basis: keepView && old ? old.basis : "invivo",
    poseFe: keepView && old ? old.poseFe : 25, poseLat: keepView && old ? old.poseLat : 0, x0: keepView && old ? old.x0 : false,
    load: keepView && old ? old.load : 0, extraFe: keepView && old ? old.extraFe : 0, extraLat: keepView && old ? old.extraLat : 0,
    free: keepView && old ? old.free : DATA.walk_free_default.slice() };
}

// ---------------------------------------------------------------- controls
const sliders = [];
function slider(parent, o) {
  const row = document.createElement("div"); row.className = "row";
  const id = "s" + sliders.length;
  row.innerHTML = '<label for="' + id + '">' + o.label + (o.unit ? ' <span class="u">(' + o.unit + ')</span>' : "") + '</label>' +
    '<input type="range" id="' + id + '" min="' + o.min + '" max="' + o.max + '" step="' + o.step + '">' +
    '<input type="number" aria-label="' + o.label + '" min="' + o.min + '" max="' + o.max + '" step="' + o.step + '">';
  if (o.title) row.title = o.title;
  parent.appendChild(row);
  const [rg, nb] = row.querySelectorAll("input");
  const s = { o, row, rg, nb, sync() { const v = o.get(); rg.value = v; nb.value = +(+v).toFixed(o.dp === undefined ? 1 : o.dp);
    const d = o.disabled ? o.disabled() : false; rg.disabled = nb.disabled = d; row.classList.toggle("dis", d); } };
  rg.addEventListener("input", () => { o.set(+rg.value); nb.value = +(+rg.value).toFixed(o.dp === undefined ? 1 : o.dp); schedule(); });
  nb.addEventListener("change", () => { let v = +nb.value; if (!isFinite(v)) v = o.get(); v = Math.min(Math.max(v, o.min), o.max); o.set(v); s.sync(); schedule(); });
  sliders.push(s);
  return s;
}
function group(parent, title, open) {
  const g = document.createElement("div"); g.className = "group";
  g.innerHTML = "<h2>" + title + "</h2>"; parent.appendChild(g); return g;
}
function buildControls() {
  const c = $("controls"); c.innerHTML = ""; sliders.length = 0;
  // presets
  let g = group(c, "Start from");
  const b = document.createElement("div"); b.className = "btns presets";
  for (const k of DATA.preset_info.order) {
    const bt = document.createElement("button"); bt.type = "button"; bt.textContent = DATA.preset_info.labels[k]; bt.dataset.preset = k;
    bt.addEventListener("click", () => { fromPreset(k, true); buildControls(); schedule(); });
    if (st.preset === k) bt.classList.add("on");
    b.appendChild(bt);
  }
  const rs = document.createElement("button"); rs.type = "button"; rs.textContent = "reset everything";
  rs.addEventListener("click", () => { fromPreset(DATA.preset_info.default, false); buildControls(); schedule(); });
  b.appendChild(rs); g.appendChild(b);
  const pn = document.createElement("p"); pn.className = "sub2 small"; pn.style.margin = "6px 0 0";
  pn.textContent = (DATA.presets[st.preset] || {}).note || ""; g.appendChild(pn);
  const vd = document.createElement("p"); vd.className = "sub2 small"; vd.style.margin = "4px 0 0";
  vd.textContent = "Study verdict (spring_set.json): " + DATA.preset_info.verdict + ". No complete set of stock springs fits; the buildable column is the stock set or no springs.";
  g.appendChild(vd);
  // pose
  g = group(c, "Pose (what the drive holds)");
  slider(g, { label: "Total forward (+) / back (−) bend, T9/10 to S1", unit: "deg", min: -SUM.ext, max: SUM.flex, step: 0.1,
    get: () => st.poseFe, set: (v) => { st.poseFe = v; }, disabled: () => st.x0 });
  slider(g, { label: "Total side bend, right (+) / left (−)", unit: "deg", min: -SUM.lb, max: SUM.lb, step: 0.1,
    get: () => st.poseLat, set: (v) => { st.poseLat = v; }, disabled: () => st.x0 });
  const x0 = document.createElement("label"); x0.className = "chk";
  x0.innerHTML = '<input type="checkbox" id="x0"> hold the drive shaft at its standing position instead (as in walking)';
  g.appendChild(x0);
  x0.querySelector("input").checked = st.x0;
  x0.querySelector("input").addEventListener("change", (e) => { st.x0 = e.target.checked; sliders.forEach(s => s.sync()); schedule(); });
  // load
  g = group(c, "Load");
  const sel = document.createElement("select"); sel.id = "load"; sel.setAttribute("aria-label", "Load case");
  let html = '<option value="0">no load (column alone)</option><optgroup label="Record 0049 holds (lean angle, arms, payload)">';
  LOADS.forEach((L, i) => { if (L.kind === "hold") html += '<option value="' + i + '">' + esc(L.label) + "</option>"; });
  html += '</optgroup><optgroup label="Walking, memo 123 signed p95 (upper levels locked)">';
  LOADS.forEach((L, i) => { if (L.kind === "walk") html += '<option value="' + i + '">' + esc(L.label) + "</option>"; });
  sel.innerHTML = html + "</optgroup>"; sel.value = String(st.load);
  sel.addEventListener("change", () => { pickLoad(+sel.value); buildControls(); schedule(); });
  const wrap = document.createElement("div"); wrap.className = "row"; wrap.innerHTML = '<label for="load">Hold or walking case (sets the pose too)</label>';
  wrap.appendChild(sel); sel.style.gridColumn = "1 / -1"; g.appendChild(wrap);
  const wb = document.createElement("button"); wb.type = "button"; wb.textContent = "walking load (largest signed p95, forward)";
  wb.addEventListener("click", () => {
    let bi = 0, bv = -1; LOADS.forEach((L, i) => { if (L.kind === "walk" && L.axis === "fe" && Math.abs(L.M[N - 1]) > bv) { bv = Math.abs(L.M[N - 1]); bi = i; } });
    pickLoad(bi); buildControls(); schedule(); });
  g.appendChild(wb);
  slider(g, { label: "Extra forward-bending moment at the base", unit: "N m", min: -150, max: 150, step: 1, dp: 0,
    title: "Added on top of the case above, spread along the column like '" + DATA.loads.extra_shape.fe.from + "'",
    get: () => st.extraFe, set: (v) => { st.extraFe = v; } });
  slider(g, { label: "Extra side moment at the base", unit: "N m", min: -80, max: 80, step: 1, dp: 0,
    title: "Spread like '" + DATA.loads.extra_shape.lat.from + "'", get: () => st.extraLat, set: (v) => { st.extraLat = v; } });
  // springs master
  g = group(c, "Springs, all levels");
  const ring = document.createElement("label"); ring.className = "chk";
  ring.innerHTML = '<input type="checkbox"> round 2 ring in place (the reference joint, adds to any springs)';
  ring.querySelector("input").checked = st.ring;
  ring.querySelector("input").addEventListener("change", (e) => { st.ring = e.target.checked; schedule(); });
  g.appendChild(ring);
  slider(g, { label: "Scale every spring rate", unit: "x", min: 0, max: 3, step: 0.01, dp: 2, get: () => st.scale, set: (v) => { st.scale = v; } });
  slider(g, { label: "Common full-range tension T_full (re-sizes every rate from the share targets; formula preset only)", unit: "N", min: 0, max: 3000, step: 10, dp: 0,
    title: "Rates are sized so each level reaches its share of the bend at this tendon tension (springlib.size_set, A1 rule, current levers).",
    get: () => st.tfull, set: (v) => { st.tfull = v; resize(v); }, disabled: () => st.preset !== "formula" });
  // cables
  g = group(c, "Cable preloads");
  for (const [k, lab] of [["back", "Back pair"], ["front", "Front pair"], ["side", "Each side cable"]])
    slider(g, { label: lab, unit: "N", min: 0, max: 2500, step: 10, dp: 0, get: () => st.pre[k], set: (v) => { st.pre[k] = v; } });
  // per level
  g = group(c, "Springs, one level at a time");
  const p = document.createElement("p"); p.className = "sub2 small"; p.style.margin = "0 0 4px";
  p.textContent = "Each unit sits where the study put it: lever forward/back is + behind the pivot (stretches when bending forward), − in front of it; side lever is the distance from the centre line (a pair: one each side). Travel is fixed by the part.";
  g.appendChild(p);
  NAMES.forEach((nm) => {
    const L = st.levels[nm];
    const d = document.createElement("details"); d.innerHTML = "<summary>" + nm + (L.units.length ? " (" + L.units.length + (L.units.length > 1 ? " units)" : " unit)") : " (no spring)") + "</summary>"; g.appendChild(d);
    if (!L.units.length) { const t = document.createElement("div"); t.className = "sub2"; t.textContent = "No spring unit at this level in this preset."; d.appendChild(t); }
    L.units.forEach((u) => {
      const h = document.createElement("div"); h.className = "sub2"; h.textContent = unitName(u); d.appendChild(h);
      slider(d, { label: "rate when stretched" + (u.mirror ? " (each)" : ""), unit: "N/mm", min: 0, max: 2000, step: 1, dp: 1, get: () => u.k, set: (v) => { u.k = v; } });
      slider(d, { label: "rate when squashed" + (u.mirror ? " (each)" : ""), unit: "N/mm", min: 0, max: 2000, step: 1, dp: 1, get: () => u.kn, set: (v) => { u.kn = v; } });
      slider(d, { label: "preload" + (u.mirror ? " (each)" : ""), unit: "N", min: 0, max: 400, step: 1, dp: 0, get: () => u.F0, set: (v) => { u.F0 = v; } });
      slider(d, { label: "lever forward/back (+ behind the pivot, − in front)", unit: "mm", min: -80, max: 80, step: 0.25, dp: 2, get: () => u.fe, set: (v) => { u.fe = v; } });
      slider(d, { label: u.mirror ? "side lever (each side)" : "side lever (+ = stretches in bend to the right)", unit: "mm", min: u.mirror ? 0 : -70, max: 70, step: 0.25, dp: 2, get: () => u.lat, set: (v) => { u.lat = v; } });
      const t = document.createElement("div"); t.className = "sub2";
      t.textContent = "Travel: " + trTxt(u.trp) + " mm stretch / " + trTxt(u.trn) + " mm squash" + (u.dkp !== null && u.dkp !== undefined ? "; progressive (knee) rate" : "") + ".";
      d.appendChild(t);
    });
  });
  // walking lock
  g = group(c, "Free in walking (the rest are locked when a walking case is chosen)");
  const fw = document.createElement("div"); fw.className = "btns";
  NAMES.forEach((nm) => {
    const l = document.createElement("label"); l.className = "chk";
    l.innerHTML = '<input type="checkbox"> ' + nm; const cb = l.querySelector("input"); cb.checked = st.free.indexOf(nm) >= 0;
    cb.addEventListener("change", () => { st.free = NAMES.filter((n2, i) => fw.querySelectorAll("input")[i].checked); schedule(); });
    fw.appendChild(l);
  });
  g.appendChild(fw);
  sliders.forEach(s => s.sync());
}
function trTxt(v) { return (v === null || v === undefined) ? "none" : (+v).toFixed(1); }
function pickLoad(i) {
  st.load = i; const L = LOADS[i];
  if (!L || !L.axis) return;
  if (L.kind === "walk") { st.x0 = true; return; }
  st.x0 = false;
  if (L.axis === "fe") st.poseFe = L.frac >= 0 ? L.frac * SUM.flex : L.frac * SUM.ext;
  else st.poseLat = L.frac * SUM.lb;
  st.view = L.axis === "fe" ? "side" : "back";
}
function unitName(u) {
  const where = u.fe > 0 ? f1(u.fe) + " mm behind the pivot" : (u.fe < 0 ? f1(-u.fe) + " mm in front of the pivot" : "on the pivot's side line");
  const side = u.mirror ? ", one each side at " + f1(u.lat) + " mm" : (u.lat ? ", " + f1(Math.abs(u.lat)) + " mm off the centre line" : "");
  return u.tag + ": " + where + side;
}
// springlib.size_set (A1, dual-rate spinous unit, single-rate side pair) at T_full with the current levers (formula preset)
function resize(t) {
  if (st.preset !== "formula") return;
  const z = DATA.sizing[st.levers];
  NAMES.forEach((nm, i) => {
    const us = st.levels[nm].units, sp = us.find(u => u.tag === "spinous"), tr = us.find(u => u.tag.indexOf("transverse") === 0);
    let ct = 0;
    if (tr) { const kt = Math.max(t * z.Ks[i], 0) / (2 * tr.lat * tr.lat); tr.k = kt; tr.kn = kt; ct = 2 * kt * tr.fe * tr.fe; }
    if (sp) { sp.k = Math.max(t * z.Kf[i] - ct, 0) / (sp.fe * sp.fe); sp.kn = Math.max(t * z.Kb[i] - ct, 0) / (sp.fe * sp.fe); }
  });
  st.scale = 1.0;
  sliders.forEach(s => s.sync());
}

// ---------------------------------------------------------------- solve
function schedule() { if (!raf) raf = requestAnimationFrame(() => { raf = 0; update(); }); }
function loadVec(axis) {
  const M = new Array(N).fill(0), L = LOADS[st.load];
  if (L && L.axis === axis) {
    const s = (axis === "lat" && L.kind === "hold" && st.poseLat < 0) ? -1 : 1;
    L.M.forEach((m, i) => { M[i] += s * m; });
  }
  const ex = axis === "fe" ? st.extraFe : st.extraLat, shp = DATA.loads.extra_shape[axis].shape;
  if (ex) shp.forEach((v, i) => { M[i] += 1000 * ex * v; });
  return M;
}
function shareVec(axis, sign) {
  const h = DATA.human[st.basis];
  return axis === "lat" ? h.lb : (sign >= 0 ? h.flex : h.ext);
}
function solveAll() {
  const L = LOADS[st.load];
  const walking = L && L.kind === "walk";
  const locked = walking ? NAMES.map(nm => st.free.indexOf(nm) < 0) : null;
  const cols = buildColumns(DATA, st, locked), res = {};
  for (const ax of ["fe", "lat"]) {
    const col = cols[ax], M = loadVec(ax);
    let r, frac = 0, reach = null, asked = null;
    if (st.x0) r = col.solve(M, 0.0, null);
    else {
      const deg = ax === "fe" ? st.poseFe : st.poseLat;
      frac = ax === "lat" ? deg / SUM.lb : (deg >= 0 ? deg / SUM.flex : deg / SUM.ext);
      asked = totalFor(DATA, ax, frac);
      const q = col.xForTotalSafe(M, asked);
      r = q.r; if (!q.reachable) reach = q.reach;
    }
    const sign = st.x0 ? r.sum : frac;
    const share = shareVec(ax, sign);
    const pts = ax === "fe" ? DATA.chord.sag : DATA.chord.cor;
    const m = shapeMetrics(r.th, share, pts, NAMES);
    const human = share.map(s => s * r.sum);
    res[ax] = { col, r, M, m, human, share, locked, sign, reach, asked };
  }
  return res;
}
function update() {
  sliders.forEach(s => s.sync());
  $("v-side").classList.toggle("on", st.view === "side"); $("v-back").classList.toggle("on", st.view === "back");
  $("overlay").checked = st.overlay; $("basis").value = st.basis;
  try { out = solveAll(); }
  catch (e) { $("summary").innerHTML = '<p class="err">The solver found no answer for these settings (' + esc(e.message) + '). Move a slider back.</p>'; return; }
  drawColumn(); drawBars(); drawSummary(); drawReadouts();
  const warn = [];
  for (const ax of ["fe", "lat"]) {
    const o = out[ax];
    if (o.reach !== null) warn.push("This set cannot reach the " + (ax === "fe" ? "forward/back" : "side") + " bend you asked for (" + SV(o.asked * R2D) +
      " deg): the stops and the springs' travel end it at " + SV(o.reach * R2D) + " deg. The column is shown at that limit.");
  }
  $("reach").innerHTML = warn.map(w => '<p class="err">' + esc(w) + "</p>").join("");
}

// ---------------------------------------------------------------- drawing
const F = DATA.draw.frames, GEO = DATA.draw.geometry;
function mats(th, pts) {           // A[k] maps standing points of a body above level k (k = 9: fixed)
  const A = new Array(N + 1);
  A[N] = [1, 0, 0, 1, 0, 0];
  for (let k = N - 1; k >= 0; k--) {
    const c = Math.cos(th[k]), s = Math.sin(th[k]), p = pts[k];
    // R_k: x' = p0 + (x-p0) c + (y-p1) s ; y' = p1 - (x-p0) s + (y-p1) c ; then A[k+1]
    const R = [c, s, -s, c, p[0] - p[0] * c - p[1] * s, p[1] + p[0] * s - p[1] * c];
    const B = A[k + 1];
    A[k] = [B[0] * R[0] + B[1] * R[2], B[0] * R[1] + B[1] * R[3], B[2] * R[0] + B[3] * R[2], B[2] * R[1] + B[3] * R[3],
      B[0] * R[4] + B[1] * R[5] + B[4], B[2] * R[4] + B[3] * R[5] + B[5]];
  }
  return A;
}
function ap(A, p) { return [A[0] * p[0] + A[1] * p[1] + A[4], A[2] * p[0] + A[3] * p[1] + A[5]]; }
function P2(c, view) { return view === "side" ? [c[0], c[1]] : [c[2], c[1]]; }
function vb(view) {                 // fixed frame per view: standing plus both range ends
  const key = "_vb_" + view; if (DATA[key]) return DATA[key];
  const pts = view === "side" ? DATA.chord.sag : DATA.chord.cor;
  const b = [1e9, 1e9, -1e9, -1e9];
  const ends = view === "side" ? [new Array(N).fill(0), HR.flex.map(v => v / R2D), HR.ext.map(v => -v / R2D)]
    : [new Array(N).fill(0), HR.lb.map(v => v / R2D), HR.lb.map(v => -v / R2D)];
  for (const th of ends) {
    const A = mats(th, pts);
    for (const s of GEO.shapes) for (const p of (view === "side" ? s.sag : s.cor)) {
      const q = ap(A[s.k], p); b[0] = Math.min(b[0], q[0]); b[1] = Math.min(b[1], q[1]); b[2] = Math.max(b[2], q[0]); b[3] = Math.max(b[3], q[1]);
    }
  }
  const pad = 14, padL = view === "side" ? 60 : 40;
  DATA[key] = [b[0] - padL, -b[3] - pad, b[2] - b[0] + padL + pad, b[3] - b[1] + 2 * pad];
  return DATA[key];
}
function pathOf(A, poly) { let d = ""; poly.forEach((p, i) => { const q = ap(A, p); d += (i ? "L" : "M") + q[0].toFixed(1) + " " + (-q[1]).toFixed(1); }); return d + "Z"; }
function zig(a, b, w, turns) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, nx = -uy, ny = ux;
  let d = "M" + a[0].toFixed(1) + " " + (-a[1]).toFixed(1);
  const m = turns * 2, lead = 0.15;
  for (let i = 0; i <= m; i++) {
    const t = lead + (1 - 2 * lead) * i / m, s = (i === 0 || i === m) ? 0 : (i % 2 ? w : -w);
    d += "L" + (a[0] + dx * t + nx * s).toFixed(1) + " " + (-(a[1] + dy * t + ny * s)).toFixed(1);
  }
  return d + "L" + b[0].toFixed(1) + " " + (-b[1]).toFixed(1);
}
function unitActive(u, F0) { return (u.k || 0) > 0 || (u.kn || 0) > 0 || (F0 || 0) > 0; }
function drawColumn() {
  const view = st.view, ax = view === "side" ? "fe" : "lat", o = out[ax], svg = $("col");
  const box = vb(view), w = svg.clientWidth || 500, ppm = Math.min(w / box[2], 0.8 * (window.innerHeight || 900) / box[3]);
  svg.setAttribute("viewBox", box.join(" ")); svg.style.height = (box[3] * ppm) + "px";
  const fs = 15 / ppm, sw = 1.3 / ppm, pts = view === "side" ? DATA.chord.sag : DATA.chord.cor;
  const A = mats(o.r.th, pts), Ah = mats(o.human.map(v => v), pts);
  const col = o.col, th = o.r.th;
  let s = "";
  // hatch for the fixed sacrum
  s += '<defs><pattern id="hatch" width="' + (6 / ppm) + '" height="' + (6 / ppm) + '" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">' +
    '<line x1="0" y1="0" x2="0" y2="' + (6 / ppm) + '" stroke="#9b978f" stroke-width="' + sw + '"/></pattern></defs>';
  // bones
  for (const sh of GEO.shapes) {
    const poly = view === "side" ? sh.sag : sh.cor;
    if (view === "back" && sh.sternum) continue;
    const fill = sh.k === N ? "url(#hatch)" : (sh.k === 0 ? "#e8eef7" : "var(--robot-fill)");
    const stroke = sh.k === N ? "#8a867e" : "var(--robot)";
    s += '<path d="' + pathOf(A[sh.k], poly) + '" fill="' + fill + '" stroke="' + stroke + '" stroke-width="' + sw + '" stroke-linejoin="round"><title>' + esc(sh.name) + (sh.k === 0 ? " (rigid block T1 to T9)" : sh.k === N ? " (fixed)" : "") + "</title></path>";
  }
  // tendons
  const TL = DATA.draw.tendon_levers[st.levers];
  const tendon = (lev, color, T, label, sideSign) => {
    let d = "";
    for (let i = 0; i < N; i++) {
      const f = F[i]; let p;
      if (view === "side") p = [f.c[0] + lev[i] * f.ap[0], f.c[1] + lev[i] * f.ap[1]];
      else p = [f.c[2] + sideSign * lev[i], f.c[1]];
      const a = ap(A[i], p), b = ap(A[i + 1], p);
      d += (i ? "L" : "M") + a[0].toFixed(1) + " " + (-a[1]).toFixed(1) + "L" + b[0].toFixed(1) + " " + (-b[1]).toFixed(1);
    }
    const slack = T <= 0;
    return '<path d="' + d + '" fill="none" stroke="' + color + '" stroke-width="' + (2.2 / ppm) + '"' + (slack ? ' stroke-dasharray="' + (5 / ppm) + " " + (4 / ppm) + '"' : "") +
      '><title>' + label + ": " + f0(T) + " N" + (slack ? " (slack)" : "") + "</title></path>";
  };
  const T = o.r.T, names = col.names, Tg = (g) => T[names.indexOf(g)];
  if (view === "side") {
    s += tendon(TL.back.map(v => -v), "var(--back)", Tg("back"), "back cable pair", 1);
    s += tendon(TL.front, "var(--front)", Tg("front"), "front cable pair", 1);
  } else {
    s += tendon(TL.side, "var(--back)", Tg("right"), "right side cable", 1);
    s += tendon(TL.side, "var(--back)", Tg("left"), "left side cable", -1);
  }
  // springs
  const U = col.u, uf = o.r.unit_force;
  for (let i = 0; i < N; i++) {
    const f = F[i], L = st.levels[NAMES[i]], half = 7;
    const travelStop = (col.travel_limited.hi[i] && th[i] >= col.hi[i] - 1e-9) || (col.travel_limited.lo[i] && th[i] <= col.lo[i] + 1e-9);
    const color = travelStop ? "var(--bad)" : "var(--spring)";
    const draw = (c2, nrm, tip) => {
      const up = [c2[0] + half * nrm[0], c2[1] + half * nrm[1]], dn = [c2[0] - half * nrm[0], c2[1] - half * nrm[1]];
      s += '<path d="' + zig(ap(A[i], up), ap(A[i + 1], dn), 2.4, 4) + '" fill="none" stroke="' + color + '" stroke-width="' + (2.2 / ppm) + '" stroke-linejoin="round"><title>' + esc(tip) + "</title></path>";
    };
    const marker = (c2, tip) => { const q = ap(A[i + 1], c2); s += '<circle cx="' + q[0].toFixed(1) + '" cy="' + (-q[1]).toFixed(1) + '" r="' + (4 / ppm) + '" fill="#fff" stroke="' + color + '" stroke-width="' + (2 / ppm) + '"><title>' + esc(tip) + "</title></circle>"; };
    const tags = U.tag[i] ? U.tag[i] : [];
    const fFor = (tag) => { const j = tags.indexOf(tag); return j >= 0 ? uf[i][j] : null; };
    // units at their real sites: forward/back lever + = behind the pivot, - = in front; side lever + = on the left (stretches in a bend to the right)
    for (const u of L.units) {
      if (!unitActive(u, u.F0)) continue;
      const gn = u.fe > 0 ? f.gap_mid_local[1] : 0;        // behind the pivot: at the spinous gap's height; elsewhere at the disc
      const Fv = fFor(u.tag), ft = Fv !== null && Fv !== undefined ? ", force " + f0(Fv) + " N" : "";
      if (view === "side") {
        const c2 = [f.c[0] - u.fe * f.ap[0] + gn * f.n[0], f.c[1] - u.fe * f.ap[1] + gn * f.n[1]];
        if (Math.abs(u.fe) > 0.5) draw(c2, [f.n[0], f.n[1]], NAMES[i] + " " + unitName(u) + ft);
        else marker(c2, NAMES[i] + " " + unitName(u) + " (seen end-on)");
      } else {
        for (const sg of (u.mirror ? [1, -1] : [1])) {
          const lat = sg * u.lat, c2 = [f.c[2] - lat, f.c[1] + gn * f.n[1]];
          if (Math.abs(lat) > 0.5) draw(c2, [0, 1], NAMES[i] + " " + unitName(u) + (u.mirror ? (lat > 0 ? ", left one" : ", right one") : "") + ft);
          else marker(c2, NAMES[i] + " " + unitName(u) + " (seen from behind)");
        }
      }
    }
  }
  // pivots and labels
  for (let i = 0; i < N; i++) {
    const c2 = P2(F[i].c, view), q = ap(A[i + 1], c2);
    const on = Math.abs(o.r.stop[i]) > 1e-9, held = o.r.held && o.r.held[i], lk = o.locked && o.locked[i];
    s += '<circle cx="' + q[0].toFixed(1) + '" cy="' + (-q[1]).toFixed(1) + '" r="' + ((on ? 5 : 3.6) / ppm) + '" fill="' + (on ? "var(--bad)" : (held || lk ? "#fff" : "var(--ink)")) +
      '" stroke="' + (on ? "var(--bad)" : "var(--ink)") + '" stroke-width="' + (1.6 / ppm) + '"><title>' + NAMES[i] + " pivot: " + SV(th[i] * R2D) + " deg" + (on ? ", on its stop" : "") + (held ? ", held by spring preload" : "") + (lk ? ", locked (walking)" : "") + "</title></circle>";
    const lx = box[0] + 4 / ppm, ly = -q[1];
    s += '<text x="' + lx.toFixed(1) + '" y="' + ly.toFixed(1) + '" font-size="' + fs.toFixed(2) + '" dominant-baseline="middle" fill="' + (on ? "var(--bad)" : "var(--ink)") + '"' + (on ? ' font-weight="700"' : "") + ">" + NAMES[i] + (on ? " stop" : "") + "</text>";
    s += '<line x1="' + (lx + 70 / ppm).toFixed(1) + '" y1="' + ly.toFixed(1) + '" x2="' + (q[0] - 6 / ppm).toFixed(1) + '" y2="' + ly.toFixed(1) + '" stroke="#bbb" stroke-width="' + (0.8 / ppm) + '" stroke-dasharray="' + (2 / ppm) + " " + (3 / ppm) + '"/>';
  }
  // human ghost
  const chest = P2([GEO.chest.sag[0], GEO.chest.sag[1], GEO.chest.cor[0]], view);
  const cR = ap(A[0], chest), cH = ap(Ah[0], chest);
  if (st.overlay) {
    for (const sh of GEO.shapes) {
      if (sh.k === N || (view === "back" && sh.sternum)) continue;
      s += '<path d="' + pathOf(Ah[sh.k], view === "side" ? sh.sag : sh.cor) + '" fill="none" stroke="var(--human)" stroke-width="' + (1.8 / ppm) + '" stroke-dasharray="' + (5 / ppm) + " " + (3 / ppm) + '" opacity="0.95"/>';
    }
    s += '<circle cx="' + cH[0].toFixed(1) + '" cy="' + (-cH[1]).toFixed(1) + '" r="' + (6 / ppm) + '" fill="none" stroke="var(--human)" stroke-width="' + (2.4 / ppm) + '"><title>human chest point</title></circle>';
    const dmm = Math.hypot(cR[0] - cH[0], cR[1] - cH[1]);
    s += '<line x1="' + cH[0].toFixed(1) + '" y1="' + (-cH[1]).toFixed(1) + '" x2="' + cR[0].toFixed(1) + '" y2="' + (-cR[1]).toFixed(1) + '" stroke="var(--ink)" stroke-width="' + (1.4 / ppm) + '"/>';
    s += '<text x="' + (box[0] + 6 / ppm).toFixed(1) + '" y="' + (box[1] + 60 / ppm).toFixed(1) + '" text-anchor="start" font-size="' + fs.toFixed(2) + '" fill="var(--human)" font-weight="600">chest ' + f0(dmm) + " mm from the human's</text>";
  }
  s += '<g><circle cx="' + cR[0].toFixed(1) + '" cy="' + (-cR[1]).toFixed(1) + '" r="' + (6 / ppm) + '" fill="var(--robot)" stroke="#fff" stroke-width="' + (1.5 / ppm) + '"/>' +
    '<text x="' + (cR[0] + 10 / ppm).toFixed(1) + '" y="' + (-cR[1] + 5 / ppm).toFixed(1) + '" font-size="' + fs.toFixed(2) + '" fill="var(--ink)">chest</text><title>' + esc(GEO.chest.what) + "</title></g>";
  // annotations
  const tot = o.r.sum * R2D;
  s += '<text x="' + (box[0] + 6 / ppm).toFixed(1) + '" y="' + (box[1] + 20 / ppm).toFixed(1) + '" text-anchor="start" font-size="' + fs.toFixed(2) + '" fill="var(--ink)">' +
    (view === "side" ? "seen from the right; front is to the right" : "seen from behind; robot's right is to the right") + "</text>";
  s += '<text x="' + (box[0] + 6 / ppm).toFixed(1) + '" y="' + (box[1] + 40 / ppm).toFixed(1) + '" text-anchor="start" font-size="' + fs.toFixed(2) + '" fill="var(--ink)" font-weight="600">' +
    (view === "side" ? "total bend " : "total side bend ") + SV(tot) + " deg</text>";
  // scale bar 50 mm
  const sx = box[0] + box[2] - 60, sy = box[1] + box[3] - 10;
  s += '<line x1="' + sx + '" y1="' + sy + '" x2="' + (sx + 50) + '" y2="' + sy + '" stroke="var(--ink)" stroke-width="' + (2 / ppm) + '"/><text x="' + (sx + 25) + '" y="' + (sy - 6 / ppm) + '" text-anchor="middle" font-size="' + (fs * 0.85).toFixed(2) + '" fill="var(--ink2)">50 mm</text>';
  svg.innerHTML = s;
  // legend
  let lg = '<span><span class="box" style="border-color:var(--robot);background:var(--robot-fill)"></span>robot column (moving levels)</span>' +
    '<span><span class="box" style="border-color:var(--robot);background:#e8eef7"></span>rigid block T1 to T9</span>' +
    '<span><span class="k" style="border-color:var(--spring)"></span>spring unit</span>' +
    (view === "side" ? '<span><span class="k" style="border-color:var(--back)"></span>back cables</span><span><span class="k" style="border-color:var(--front)"></span>front cables</span>'
      : '<span><span class="k" style="border-color:var(--back)"></span>side cables</span>') +
    '<span><span class="k" style="border-color:var(--ink);border-top-style:dashed"></span>dashed cable = slack</span>' +
    '<span><span class="box" style="border-color:var(--bad);background:var(--bad);border-radius:50%"></span>level on its stop</span>';
  if (st.overlay) lg += '<span><span class="k" style="border-color:var(--human);border-top-style:dashed"></span>human, same total bend (' + (st.basis === "invivo" ? "literature shares" : "round 2 design shares") + ")</span>";
  $("legend").innerHTML = lg + '<span class="foot small">Drawing: ' + esc(GEO.kind) + ", to scale.</span>";
}

// ---------------------------------------------------------------- bars
function drawBars() {
  let html = "";
  const order = st.view === "side" ? ["fe", "lat"] : ["lat", "fe"];
  for (const ax of order) html += barChart(ax);
  $("bars").innerHTML = html;
  // source-tag footnote
  const t = DATA.human.tags;
  const cnt = (rows, key) => { const c = {}; rows.forEach(r => { const k = key(r); c[k] = (c[k] || 0) + 1; }); return Object.entries(c).map(([k, v]) => v + " " + k).join(", "); };
  $("tags").innerHTML = "Human shares, source tags (hover a thin orange bar for the source). In-vivo basis: forward " + cnt(t.flex, r => r.tag) +
    " (the forward / back split; the totals it splits: " + cnt(t.flex, r => r.total ? r.total.tag : "?") + "); back the same; side bend " + cnt(t.lb, r => r.tag) +
    ". Round 2 design shares: the V1 target ranges' own proportions (tags in rom.json v1_target).";
}
function barChart(ax) {
  const o = out[ax], col = o.col, W = Math.max(380, ($("bars").clientWidth || 480) - 2);
  const rowH = 40, top = 54, left = 74, right = 132, H = top + N * rowH + 40;
  const dom = ax === "fe" ? [-6, 14] : [-6, 6];
  const X = (v) => left + (Math.min(Math.max(v, dom[0]), dom[1]) - dom[0]) / (dom[1] - dom[0]) * (W - left - right);
  let s = '<svg viewBox="0 0 ' + W + " " + H + '" style="height:' + H + 'px" role="img" aria-label="' + (ax === "fe" ? "forward and back" : "side") + ' bend per level">';
  s += '<text x="12" y="22" font-size="17" font-weight="700" fill="var(--ink)">' + (ax === "fe" ? "Forward / back bend per level (deg)" : "Side bend per level (deg)") + "</text>";
  s += '<text x="' + X(dom[0]) + '" y="44" font-size="14" fill="var(--ink2)">' + (ax === "fe" ? "← back" : "← left") + "</text>";
  s += '<text x="' + X(dom[1]) + '" y="44" text-anchor="end" font-size="14" fill="var(--ink2)">' + (ax === "fe" ? "forward →" : "right →") + "</text>";
  for (let v = dom[0]; v <= dom[1]; v += 2) {
    s += '<line x1="' + X(v) + '" y1="' + (top - 4) + '" x2="' + X(v) + '" y2="' + (top + N * rowH) + '" stroke="' + (v === 0 ? "#888" : "#eee") + '" stroke-width="' + (v === 0 ? 1.5 : 1) + '"/>';
    s += '<text x="' + X(v) + '" y="' + (top + N * rowH + 18) + '" text-anchor="middle" font-size="13" fill="var(--ink2)">' + v + "</text>";
  }
  const hl = st.overlay;
  for (let i = 0; i < N; i++) {
    const y = top + i * rowH, th = o.r.th[i] * R2D, on = Math.abs(o.r.stop[i]) > 1e-9;
    const lo = col.range_lo[i] * R2D, hi = col.range_hi[i] * R2D, elo = col.real_lo[i] * R2D, ehi = col.real_hi[i] * R2D;
    s += '<text x="8" y="' + (y + 20) + '" font-size="15" fill="' + (on ? "var(--bad)" : "var(--ink)") + '"' + (on ? ' font-weight="700"' : "") + ">" + NAMES[i] + "</text>";
    s += '<rect x="' + X(lo) + '" y="' + (y + 5) + '" width="' + (X(hi) - X(lo)) + '" height="' + (rowH - 10) + '" fill="var(--band)" rx="3"><title>' + NAMES[i] + " allowed range " + SV(lo) + " to " + SV(hi) + " deg (V1 target)</title></rect>";
    for (const [e, r0] of [[ehi, hi], [elo, lo]]) if (Math.abs(e - r0) > 1e-6)
      s += '<line x1="' + X(e) + '" y1="' + (y + 3) + '" x2="' + X(e) + '" y2="' + (y + rowH - 3) + '" stroke="var(--warn)" stroke-width="2.5"><title>spring travel ends the range here: ' + SV(e) + " deg</title></line>";
    const by = hl ? y + 8 : y + 12, bh = hl ? 12 : 16;
    const x0 = X(0), x1 = X(th);
    s += '<rect x="' + Math.min(x0, x1) + '" y="' + by + '" width="' + Math.max(Math.abs(x1 - x0), 1.5) + '" height="' + bh + '" rx="3" fill="var(--robot)"' +
      (on ? ' stroke="var(--bad)" stroke-width="3"' : "") + "><title>" + NAMES[i] + " robot " + SV(th) + " deg" + (on ? " (on its stop)" : "") + "</title></rect>";
    if (hl) {
      const hv = o.human[i] * R2D, h1 = X(hv), tg = ax === "fe" ? DATA.human.tags[o.sign >= 0 ? "flex" : "ext"][i] : DATA.human.tags.lb[i];
      const tip = st.basis === "invivo" ? ("human (literature share " + (o.share[i] * 100).toFixed(1) + " % of the total), tag " + tg.tag + (tg.total ? "; total: " + tg.total.tag : "") + "; " + tg.source + (tg.total ? "; total from " + tg.total.source : ""))
        : ("human (round 2 design share " + (o.share[i] * 100).toFixed(1) + " %, from the V1 target ranges)");
      s += '<rect x="' + Math.min(x0, h1) + '" y="' + (y + 23) + '" width="' + Math.max(Math.abs(h1 - x0), 1.5) + '" height="8" rx="2" fill="var(--human)"><title>' + esc(NAMES[i] + " " + SV(hv) + " deg; " + tip) + "</title></rect>";
    }
    const lab = SV(th) + (hl ? "  (" + SV(o.human[i] * R2D) + ")" : "");
    s += '<text x="' + (W - 6) + '" y="' + (y + 20) + '" text-anchor="end" font-size="14" fill="' + (on ? "var(--bad)" : "var(--ink)") + '">' + lab + (on ? " stop" : "") + "</text>";
  }
  s += "</svg>";
  const key = '<div class="legend" style="margin-top:-6px;margin-bottom:10px"><span><span class="box" style="border-color:var(--robot);background:var(--robot)"></span>robot</span>' +
    (hl ? '<span><span class="box" style="border-color:var(--human);background:var(--human)"></span>human, same total (in brackets on the right)</span>' : "") +
    '<span><span class="box" style="border-color:var(--band);background:var(--band)"></span>allowed range</span><span><span class="k" style="border-color:var(--warn)"></span>spring travel ends it</span>' +
    '<span><span class="box" style="border-color:var(--bad)"></span>on its stop</span></div>';
  return s + key;
}

// ---------------------------------------------------------------- summary and read-outs
function drawSummary() {
  const ref = DATA.reference, ax = st.view === "side" ? "fe" : "lat", m = out[ax].m;
  const tile = (big, lab, bad) => '<div><div class="big' + (bad ? " bad" : "") + '">' + big + '</div><div class="lab">' + lab + "</div></div>";
  let h = "<h2>" + (ax === "fe" ? "Forward / back" : "Side bend") + ": robot against the human (" + (st.basis === "invivo" ? "literature shares" : "round 2 design shares") + "), same total</h2>";
  const rb = st.basis === "invivo" ? " (on round 2 design shares; pick that basis to compare like for like)" : "";
  h += '<div class="tile">' + tile(f1(m.redistribution_deg) + " deg", "bend in the wrong place (redistribution)<br>memo 121: 5.4 deg" + rb, m.redistribution_deg >= ref.redistribution_deg) +
    tile(f0(m.chest_shift_mm) + " mm", "chest shift<br>memo 121: 16 mm" + rb, m.chest_shift_mm >= ref.chest_shift_mm) +
    tile(SV(m.worst_level_error_deg) + " deg", "largest level error, at " + m.worst_level, false) + "</div>";
  const o2 = out[ax === "fe" ? "lat" : "fe"].m;
  h += '<p class="foot small">Memo 121 reference: round 2 ring, hang lean 60, round 2 design shares (5.4 deg / 16 mm). ' +
    (ax === "fe" ? "Side bend now: " : "Forward / back now: ") + f1(o2.redistribution_deg) + " deg / " + f0(o2.chest_shift_mm) + " mm. " +
    "Drive shaft travel: forward/back " + f1(out.fe.r.x) + " mm, side " + f1(out.lat.r.x) + " mm.</p>";
  $("summary").innerHTML = h;
}
function drawReadouts() {
  const ax = st.view === "side" ? "fe" : "lat", o = out[ax], col = o.col, r = o.r, P = DATA.pivot, cab = DATA.cable;
  let h = "<h3>Cable tensions</h3><table><tr><th>cable</th><th>forward/back solve (N)</th><th>factor on break</th><th>side solve (N)</th><th>factor on break</th></tr>";
  const fac = (g, T) => { const mbl = cab.mbl_n[g === "left" || g === "right" ? "side" : g]; return T > 0 ? mbl / (T * cab.factor) : Infinity; };
  for (const g of ["back", "front", "left", "right"]) {
    const Tf = out.fe.r.T[out.fe.col.names.indexOf(g)], Tl = out.lat.r.T[out.lat.col.names.indexOf(g)];
    const ff = fac(g, Tf), fl = fac(g, Tl);
    const cell = (v) => v === Infinity ? "slack" : '<span class="' + (v < cab.min ? "bad" : "") + '">' + v.toFixed(1) + (v < cab.min ? " G5 cables" : "") + "</span>";
    h += "<tr><td>" + g + "</td><td>" + f0(Tf) + "</td><td>" + cell(ff) + "</td><td>" + f0(Tl) + "</td><td>" + cell(fl) + "</td></tr>";
  }
  h += '</table><p class="foot small">Factor = breaking load / (tension x ' + cab.factor + " combined-axis factor); gate " + cab.min + " (G5). " + esc(cab.source) + ".</p>";
  h += "<h3>Per level (" + (ax === "fe" ? "forward / back" : "side bend") + ")</h3><table><tr><th>level</th><th>angle (deg)</th><th>spring force (N)</th><th>travel left (mm)</th><th>pivot squeeze (N)</th><th>pressure (MPa)</th><th>notes</th></tr>";
  const U = col.u;
  for (let i = 0; i < N; i++) {
    const notes = [], th = r.th[i];
    if (Math.abs(r.stop[i]) > 1e-9) notes.push('<span class="warn">on its stop (shape, not a gate)</span>');
    if (r.held && r.held[i]) notes.push("held still by spring preload");
    if (o.locked && o.locked[i]) notes.push("locked for walking");
    let left = Infinity;
    const forces = [];
    for (let j = 0; j < U.U; j++) {
      const L = U.lev[i][j]; if (L === 0) continue;
      const d = L * th, tr = d >= 0 ? U.tr_pos[i][j] : U.tr_neg[i][j];
      left = Math.min(left, tr - Math.abs(d));
      const tg = esc(U.tag[i][j] || "unit"), fv = f0(r.unit_force[i][j]), last = forces[forces.length - 1];
      if (last && last.tag === tg && last.fv === fv && tg.indexOf("(pair)") >= 0) last.each = true;
      else if (last && last.tag === tg && tg.indexOf("(pair)") >= 0) last.fv += " / " + fv;
      else forces.push({ tag: tg, fv: fv, each: false });
    }
    for (let q = 0; q < forces.length; q++) forces[q] = forces[q].tag + " " + forces[q].fv + (forces[q].each ? " each" : "");
    if (left !== Infinity && left <= 1e-6) notes.push('<span class="bad">spring at end of travel (G5 spring)</span>');
    const Np = r.N_pivot[i], pu = Np / P.area_upright_mm2[i], pt = Np / P.area_full_tilt_mm2[i];
    if (Np <= 0) notes.push('<span class="bad">pivot lifts off (G5 pivot)</span>');
    if (pu > P.long_term_mpa) notes.push('<span class="warn">over ' + P.long_term_mpa.toFixed(1) + " MPa long-term, if held (G5 pivot)</span>");
    if (pt > P.short_term_mpa) notes.push('<span class="bad">over ' + P.short_term_mpa.toFixed(1) + " MPa short-term (G5 pivot)</span>");
    h += "<tr><td>" + NAMES[i] + "</td><td>" + SV(th * R2D) + "</td><td class=\"note\">" + (forces.length ? forces.join(", ") : "none") +
      "</td><td>" + (left === Infinity ? "–" : f1(left)) + "</td><td>" + f0(Np) + "</td><td>" + f1(pu) + "</td><td class=\"note\">" + notes.join("; ") + "</td></tr>";
  }
  h += '</table><p class="foot small">Pressure = squeeze / contact area of the dome on ' + esc(P.area_source) + '. Limits: ' + esc(P.source) +
    '. Spring force: + = the unit is stretched and pulls the two vertebrae together (adds to the pivot squeeze); − = squashed (takes from it). Squeeze = the sum of cable tensions plus the spring forces at that level (upper body weight left out, as in the study).</p>';
  $("readouts").innerHTML = h;
}

// ---------------------------------------------------------------- footer, wiring
function footer() {
  const c = DATA.check, src = Object.entries(DATA.sources).map(([k, v]) => "<code>" + esc(k) + "</code> (sha256 " + v + ")").join(", ");
  $("footer").innerHTML = "<p><b>Model.</b> The solver here is a line-for-line JavaScript port of the study's Python column solver (springlib.SpringColumn on round 2's column.Column): " +
    "tendons preloaded against each other, levels in series on fixed pivots with stops at the V1 target ranges, spring units with preload (breakaway), the drive found so the column holds the commanded total. " +
    "Not modelled, here or in the study's solver: friction in the cable tubes and the pivot, the springs' own squash in line with the pivot, dynamics, combined axes (each axis is solved on its own). " +
    "Check against the Python solver (" + esc(c.runner || "") + ", " + (c.n || 0) + " cases): largest angle difference " + (c.max_angle === undefined || c.max_angle === null ? "not run" : c.max_angle.toExponential(1) + " deg") +
    ", largest redistribution difference " + (c.max_redis === undefined || c.max_redis === null ? "not run" : c.max_redis.toExponential(1) + " deg") + "; gate 0.05 deg: " + (c.pass === true ? "pass" : c.pass === false ? "FAIL" : "not run") +
    " (package/data/spring_model_check.json).</p><p><b>Presets.</b> " + DATA.preset_info.order.map(k => esc(DATA.preset_info.labels[k]) + ": " + esc(DATA.preset_info.sources[k])).join("; ") +
    ". Levers: " + Object.values(DATA.lever_sets).map(v => esc(v.what)).join("; ") + ". Human shares: " + esc(DATA.human.shares_source) + "; stops: " + esc(DATA.human.ranges_source || "") + ".</p><p><b>Built from</b> " + src +
    "; page written by package/scripts/build_spring_model.py.</p>";
}
function wire() {
  $("v-side").addEventListener("click", () => { st.view = "side"; schedule(); });
  $("v-back").addEventListener("click", () => { st.view = "back"; schedule(); });
  $("overlay").addEventListener("change", (e) => { st.overlay = e.target.checked; schedule(); });
  $("basis").addEventListener("change", (e) => { st.basis = e.target.value; schedule(); });
  $("basis-why").textContent = DATA.human.why;
  let rt = 0; window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(schedule, 120); });
}
fromPreset(DATA.preset_info.default, false);
buildControls(); wire(); footer(); update();
window.__springModel = { get state() { return st; }, get out() { return out; }, schedule, pickLoad, buildControls, fromPreset };
})();
'''


PAGE_HTML = r'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Freyja spine column: spring-effect model</title>
<style>
/*__CSS__*/
</style>
</head>
<body>
<header>
  <h1>Spine column: what the springs do</h1>
  <p class="sub">The 9 moving levels T9/10 to L5/S1 of the lead column (fixed pivots, cable drive) and the spring units that could share the bend
    between them. The study found no complete set of stock springs that fits: the page opens on the stock springs that do fit.
    Pick a starting set, move the sliders; the drawing, the angle bars and the read-outs update. Everything is computed in this page.</p>
</header>
<div class="layout">
  <aside id="controls" aria-label="Controls"></aside>
  <main>
    <div class="toolbar">
      <div class="seg" role="group" aria-label="View">
        <button id="v-side" class="on" type="button">Side view (forward / back bend)</button>
        <button id="v-back" type="button">Back view (side bend)</button>
      </div>
      <label class="chk big"><input type="checkbox" id="overlay"> Show the human spine on top</label>
      <label class="sel">Human basis
        <select id="basis">
          <option value="invivo">literature shares (rom.json: in vivo where it exists; junction forward/back from a mostly in-vitro compilation)</option>
          <option value="v1">round 2 design shares (the V1 target ranges)</option>
        </select>
      </label>
    </div>
    <p class="why" id="basis-why"></p>
    <div id="reach"></div>
    <div class="viewwrap"><svg id="col" role="img" aria-label="Column drawing"></svg></div>
    <div class="legend" id="legend"></div>
    <div id="summary"></div>
    <div id="readouts"></div>
  </main>
  <section id="right">
    <div class="howto">
      <h2>How to read this</h2>
      <ul>
        <li>The blue column is the robot; the drive holds the total bend you set (top left), the springs decide how it is shared.</li>
        <li>Each bar on the right is one level's angle; the grey band is that level's allowed range. A red frame means the level sits on its stop.</li>
        <li>Tick "Show the human spine" to draw, in orange, how a human shares the same total bend: in the drawing and as thin bars.</li>
        <li>Where blue and orange differ, the robot puts too much or too little bend at that level; the three numbers under the drawing add it up.</li>
        <li>Pick a load (lean, arms, payload, walking) to see the column bend under it; red notes in the tables name the gate a reading breaks.</li>
        <li>Friction and the springs' own squash are not modelled (as in the study's solver); angles match the study's Python solver to the figure under the footer.</li>
      </ul>
    </div>
    <div id="bars"></div>
    <div id="tags" class="foot small"></div>
  </section>
</div>
<footer id="footer"></footer>
<script>
/*__DATA__*/
/*__SOLVER__*/
/*__UI__*/
</script>
</body>
</html>
'''


# ================================================================================================================ validation (JS vs springlib)

def check_cases(DATA):
    """The cases (fixed before the comparison was run). frac = pose as a fraction of the axis range (springlib.total_for); mode 'x0' =
    drive shaft held at x = 0 (walking, as springlib.walking); 'lock' = the walking lock (round 2 sealed levels)."""
    H = {h["label"]: h for h in DATA["loads"]["holds"]}
    W = DATA["loads"]["walking"]
    n = len(DATA["names"])
    z = [0.0] * n

    def wk(mode, ax, sign):
        return next(w for w in W if w["mode"] == mode and w["axis"] == ax and w["sign"] == sign)

    def hold(lab):
        return {"axis": H[lab]["axis"], "frac": H[lab]["frac"], "M": H[lab]["M"], "load": lab}
    worst_fe = max((w for w in W if w["axis"] == "fe"), key=lambda w: abs(w["M"][-1]))
    worst_lat = max((w for w in W if w["axis"] == "lat"), key=lambda w: abs(w["M"][-1]))
    def unl(ax, f, word):
        return {"axis": ax, "frac": f, "M": z, "load": f"unloaded {word}"}
    cs = [
        ("ring", hold("hang lean 60"), {}), ("ring", hold("side lean 60"), {}), ("ring", hold("hang side 36.3 at 0.5 of range"), {}),
        ("off", hold("hang lean 60"), {}), ("off", unl("fe", 0.5, "half forward"), {}), ("off", hold("side lean 60"), {}),
        ("off", {"axis": "fe", "frac": 0.0, "M": worst_fe["M"], "load": worst_fe["label"]}, {"x0": True, "lock": True}),
        ("stock", hold("hang lean 60"), {}), ("stock", hold("side lean 75"), {}), ("stock", hold("reach lean 30"), {}),
        ("stock", hold("governing move 142.7"), {}), ("stock", hold("hang side 36.3 at 1 of range"), {}),
        ("stock", unl("fe", 1.0, "full forward"), {}), ("stock", unl("fe", -1.0, "full back"), {}), ("stock", unl("lat", 1.0, "full side"), {}),
        ("stock", {"axis": "fe", "frac": 0.0, "M": worst_fe["M"], "load": worst_fe["label"]}, {"x0": True, "lock": True}),
        ("stock", {"axis": "lat", "frac": 0.0, "M": worst_lat["M"], "load": worst_lat["label"]}, {"x0": True, "lock": True}),
        ("couple", hold("hang lean 60"), {}), ("couple", hold("side lean 60"), {}), ("couple", unl("fe", -1.0, "full back"), {}),
        ("formula", hold("hang lean 60"), {}), ("formula", hold("hang lean 30"), {"preload": 25.0}),
        ("formula", unl("lat", 1.0, "full side"), {}),
        # the stock set with every unit's travel halved: its units now end the forward bend before the V1 stops (pose not reachable)
        ("stock", unl("fe", 1.0, "full forward, unit travel halved"), {"travel_scale": 0.5}),
        ("stock", hold("hang lean 60"), {"travel_scale": 0.5}),
        ("formula", {"axis": "fe", "frac": 0.0, "M": wk("first_harmonic median", "fe", "minus")["M"],
                     "load": wk("first_harmonic median", "fe", "minus")["label"]}, {"x0": True, "lock": True, "preload": 25.0}),
    ]
    out = []
    for i, (p, c, mod) in enumerate(cs):
        out.append({"id": i, "preset": p, "axis": c["axis"], "frac": c["frac"], "M": c["M"], "load": c["load"],
                    "x0": bool(mod.get("x0")), "lock": bool(mod.get("lock")), "preload": mod.get("preload"),
                    "travel_scale": mod.get("travel_scale")})
    return out


def case_state(DATA, case):
    st = json.loads(json.dumps(DATA["presets"][case["preset"]]))
    if case["preload"] is not None:
        for e in st["levels"].values():
            for u in e["units"]:
                u["F0"] = case["preload"]
    if case.get("travel_scale") is not None:
        for e in st["levels"].values():
            for u in e["units"]:
                for k in ("trp", "trn"):
                    if u[k] is not None:
                        u[k] = u[k] * case["travel_scale"]
    return st


def lock_mask(DATA):
    return [nm not in DATA["walk_free_default"] for nm in DATA["names"]]


X_LIMIT = 20.0 * 2 ** 13      # the last shaft position column.x_for_total tries before "no bracket" (20 mm doubled until past 1e5)
REACH_BACKOFF_RAD = 1e-4      # [design] a pose past the reach is shown 1e-4 rad (0.006 deg) inside the furthest total the set reaches


def reach_solve(col, M, target):
    """column.x_for_total, and when the commanded total cannot be reached (no bracket: stops or spring travel end the column first) the
    furthest the column gets: solve at the bracket limit (X_LIMIT, fresh start), then x_for_total at that total less REACH_BACKOFF_RAD.
    The page does the same steps (xForTotalSafe). Returns (result, reachable, reached total rad or None)."""
    try:
        return col.x_for_total(M, target), True, None
    except RuntimeError as e:
        up = "upper" in str(e)
        lim = col.solve(M, X_LIMIT if up else -X_LIMIT)
        reach = float(lim["sum"])
        r = col.x_for_total(M, reach - REACH_BACKOFF_RAD if up else reach + REACH_BACKOFF_RAD)
        return r, False, reach


def py_case(DATA, case):
    st = case_state(DATA, case)
    sset = state_to_set(st, DATA["lever_sets"])
    sh = S.load_shares()
    an, pre = S.build_analysis(sset, sh)
    if case["lock"]:
        an.locked = np.array(lock_mask(DATA), bool)
    col = an.models(pre)[case["axis"]]
    M = np.array(case["M"], float)
    reach, ok, target = None, True, None
    if case["x0"]:
        r = col.solve(M, 0.0)
    else:
        target = S.total_for(an, case["axis"], case["frac"])
        r, ok, reach = reach_solve(col, M, target)
    row = result_row(DATA, case, r["th"], r["T"], r["N_pivot"], r["x"], r["residual"])
    row["reachable"] = ok
    row["requested_total_deg"] = None if target is None else math.degrees(target)
    row["reached_total_deg"] = math.degrees(float(np.sum(r["th"])))
    row["reach_limit_deg"] = None if reach is None else math.degrees(reach)
    row["_eq"] = (col, M, float(r["x"]), np.array(r["z"], float), col.side.copy())
    return row


def cross_check(p, j):
    """Where the two solvers land on different angles: is the page's answer also an equilibrium of the Python equations (springlib's own
    residual rule at the page's state), and which of the two has the lower energy?"""
    col, M, x, zp, side_p = p["_eq"]
    lk = col.lock_vector()
    Ep = col.energy(zp, M, x)
    col.side = np.array(j["side"], float)
    zj = np.array(j["z"], float)
    rj = col.result(zj, M, x, lk)
    Ej = col.energy(zj, M, x)
    col.side = side_p
    return {"js_state_python_residual": float(rj["residual"]), "energy_python_state_nmm": float(Ep), "energy_js_state_nmm": float(Ej),
            "js_state_is_python_equilibrium": bool(rj["residual"] <= 1e-8)}


def result_row(DATA, case, th, T, Np, x, res):
    th = np.asarray(th, float)
    names = DATA["names"]
    ax = case["axis"]
    sgn = case["frac"] if not case["x0"] else th.sum()
    out = {"th_deg": np.degrees(th).tolist(), "T_n": list(map(float, T)), "N_pivot_n": list(map(float, Np)), "x_mm": float(x), "residual": float(res)}
    for basis in ("invivo", "v1"):
        sh = DATA["human"][basis]
        share = sh["lb"] if ax == "lat" else (sh["flex"] if sgn >= 0 else sh["ext"])
        m = S.shape_metrics(th, share, ax, names)
        out[basis] = {"redistribution_deg": m["redistribution_deg"], "chest_shift_mm": m["chest_shift_mm"]}
    return out


HARNESS = r"""
const fs = require('fs');
const S = require(process.argv[2]);
const DATA = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const cases = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
const out = [];
for (const c of cases) {
  const st = JSON.parse(JSON.stringify(DATA.presets[c.preset]));
  if (c.preload !== null) for (const k of Object.keys(st.levels)) for (const u of st.levels[k].units) u.F0 = c.preload;
  if (c.travel_scale !== null) for (const k of Object.keys(st.levels)) for (const u of st.levels[k].units)
    for (const t of ["trp", "trn"]) if (u[t] !== null && u[t] !== undefined) u[t] = u[t] * c.travel_scale;
  const locked = c.lock ? DATA.names.map(nm => DATA.walk_free_default.indexOf(nm) < 0) : null;
  const cols = S.buildColumns(DATA, st, locked);
  const col = cols[c.axis];
  let r, ok = true, reach = null;
  if (c.x0) r = col.solve(c.M, 0.0, null);
  else { const q = col.xForTotalSafe(c.M, S.totalFor(DATA, c.axis, c.frac)); r = q.r; ok = q.reachable; reach = q.reach; }
  const sgn = c.x0 ? r.sum : c.frac, h = DATA.human.invivo;
  const share = c.axis === 'lat' ? h.lb : (sgn >= 0 ? h.flex : h.ext);
  const m = S.shapeMetrics(r.th, share, c.axis === 'fe' ? DATA.chord.sag : DATA.chord.cor, DATA.names);
  out.push({ th: r.th, T: r.T, N_pivot: r.N_pivot, x: r.x, residual: r.residual, held: r.held ? r.held.filter(v => v).length : 0,
             reachable: ok, reach: reach, z: r.z, side: col.side,
             js_metrics: { redistribution_deg: m.redistribution_deg, chest_shift_mm: m.chest_shift_mm } });
}
process.stdout.write(JSON.stringify(out));
"""


def js_cases(DATA, cases):
    node = shutil.which("node")
    if not node:
        return None, "node not on PATH: the JS check was not run"
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "solver.js").write_text(SOLVER_JS, encoding="utf-8")
        (td / "h.js").write_text(HARNESS, encoding="utf-8")
        (td / "data.json").write_text(json.dumps(DATA), encoding="utf-8")
        (td / "cases.json").write_text(json.dumps(cases), encoding="utf-8")
        p = subprocess.run([node, str(td / "h.js"), str(td / "solver.js"), str(td / "data.json"), str(td / "cases.json")],
                           capture_output=True, text=True, timeout=600)
        if p.returncode != 0:
            raise RuntimeError("node harness failed: " + p.stderr[-2000:])
        raw = json.loads(p.stdout)
    rows = []
    for c, r in zip(cases, raw):
        row = result_row(DATA, c, r["th"], r["T"], r["N_pivot"], r["x"], r["residual"])
        row["js_metrics"] = r["js_metrics"]
        row["held"] = r["held"]
        row["reachable"] = r["reachable"]
        row["reach_limit_deg"] = None if r["reach"] is None else math.degrees(r["reach"])
        row["z"] = r["z"]
        row["side"] = r["side"]
        rows.append(row)
    return rows, "node " + subprocess.run([node, "--version"], capture_output=True, text=True).stdout.strip()


def validate(DATA):
    cases = check_cases(DATA)
    py = [py_case(DATA, c) for c in cases]
    js, how = js_cases(DATA, cases)
    out = {"schema": "dg-007-spring-model-check/1", "runner": how, "cases": [],
           "gate": {"criterion": f"max |angle difference| <= {GATE_ANGLE_DEG} deg over every level and case; |redistribution difference| <= "
                                 f"{GATE_REDIS_DEG} deg in every case (both share bases) [design: the brief's gate]"},
           "simplifications": ["none relative to springlib: the page ports SpringColumn on column.Column (linear axial law, asserted). "
                               "Friction (tube mouths, pivot) and the spring units' axial stiffness are absent in springlib's statics too "
                               "(springlib S1/S4, column.py 12): their effect is not modelled by either; the page says so.",
                               "page data are rounded to 10 significant digits; both solvers here use the same rounded data"]}
    if js is None:
        out["gate"]["pass"] = None
        out["note"] = how
        return out
    worst_a, worst_r, worst_m = 0.0, 0.0, 0.0
    for c, p, j in zip(cases, py, js):
        da = (np.array(j["th_deg"]) - np.array(p["th_deg"])).tolist()
        row = {"id": c["id"], "preset": c["preset"], "load": c["load"], "axis": c["axis"], "pose_fraction": c["frac"],
               "shaft_held_x0": c["x0"], "walking_lock": c["lock"], "preload_override_n": c["preload"], "travel_scale": c["travel_scale"],
               "python_angles_deg": p["th_deg"], "js_angles_deg": j["th_deg"], "angle_diff_deg": da,
               "max_abs_angle_diff_deg": float(np.max(np.abs(da))),
               "python_residual": p["residual"], "js_residual": j["residual"],
               "x_mm": {"python": p["x_mm"], "js": j["x_mm"]},
               "tension_n": {"python": p["T_n"], "js": j["T_n"]},
               "max_abs_N_pivot_diff_n": float(np.max(np.abs(np.array(j["N_pivot_n"]) - np.array(p["N_pivot_n"]))))}
        for b in ("invivo", "v1"):
            row[f"redistribution_deg_{b}"] = {"python": p[b]["redistribution_deg"], "js": j[b]["redistribution_deg"],
                                              "diff": j[b]["redistribution_deg"] - p[b]["redistribution_deg"]}
            row[f"chest_shift_mm_{b}"] = {"python": p[b]["chest_shift_mm"], "js": j[b]["chest_shift_mm"],
                                          "diff": j[b]["chest_shift_mm"] - p[b]["chest_shift_mm"]}
            worst_r = max(worst_r, abs(row[f"redistribution_deg_{b}"]["diff"]))
        row["pose"] = ("shaft held at standing (walking)" if c["x0"] else
                       ("reached" if p["reachable"] else "pose not reachable: the set reaches at most "
                        f"{p['reach_limit_deg']:.2f} deg of the {p['requested_total_deg']:.2f} deg asked (stops or spring travel); solved "
                        f"{REACH_BACKOFF_RAD:g} rad inside that"))
        row["reachable"] = {"python": p["reachable"], "js": j["reachable"]}
        row["requested_total_deg"] = p["requested_total_deg"]
        row["reach_limit_deg"] = {"python": p["reach_limit_deg"], "js": j["reach_limit_deg"]}
        row["reached_total_deg"] = p["reached_total_deg"]
        if p["reachable"] != j["reachable"]:
            worst_a = max(worst_a, 999.0)            # a disagreement on reachability fails the gate
        if row["max_abs_angle_diff_deg"] > GATE_ANGLE_DEG:
            row["cross_check"] = cross_check(p, j)
        row["levels_held_by_preload_js"] = j["held"]
        row["metric_port_diff"] = {"redistribution_deg": j["js_metrics"]["redistribution_deg"] - j["invivo"]["redistribution_deg"],
                                   "chest_shift_mm": j["js_metrics"]["chest_shift_mm"] - j["invivo"]["chest_shift_mm"]}
        worst_m = max(worst_m, abs(row["metric_port_diff"]["redistribution_deg"]))
        worst_a = max(worst_a, row["max_abs_angle_diff_deg"])
        out["cases"].append(row)
    out["n_cases"] = len(cases)
    out["max_abs_angle_diff_deg"] = worst_a
    out["max_abs_redistribution_diff_deg"] = worst_r
    out["max_abs_metric_port_redistribution_diff_deg"] = worst_m
    out["max_abs_N_pivot_diff_n"] = max(r["max_abs_N_pivot_diff_n"] for r in out["cases"])
    out["gate"]["pass"] = bool(worst_a <= GATE_ANGLE_DEG and worst_r <= GATE_REDIS_DEG and worst_m <= GATE_REDIS_DEG)
    out["gate"]["metric_port"] = "the page's own shapeMetrics (JS) against springlib.shape_metrics on the same angles, in-vivo basis: same 0.05 deg bar"
    ref = next(r for r in out["cases"] if r["preset"] == "ring" and r["load"] == "hang lean 60")
    out["reference_reproduced"] = {"ring_hang_lean_60_redistribution_v1_basis_deg": ref["redistribution_deg_v1"]["js"],
                                   "ring_hang_lean_60_chest_shift_v1_basis_mm": ref["chest_shift_mm_v1"]["js"],
                                   "memo_121": "5.4 deg / 16 mm (springs.json reference: 5.4298 / 16.2144 on round 2's range shares)"}
    # every preset against what spring_set.json reports for it (hang lean 60, round 2 basis = the page's 'round 2 design shares')
    rep, worst_rep = {}, 0.0
    for key, exp in DATA["preset_info"]["expected"].items():
        row = next(r for r in out["cases"] if r["preset"] == key and r["load"] == "hang lean 60")
        d_r = row["redistribution_deg_v1"]["js"] - exp["redistribution_deg"]
        d_c = row["chest_shift_mm_v1"]["js"] - exp["chest_shift_mm"]
        worst_rep = max(worst_rep, abs(d_r))
        rep[key] = {"label": DATA["preset_info"]["labels"][key], "page_js": {"redistribution_deg": row["redistribution_deg_v1"]["js"],
                                                                             "chest_shift_mm": row["chest_shift_mm_v1"]["js"]},
                    "spring_set_json": {"redistribution_deg": exp["redistribution_deg"], "chest_shift_mm": exp["chest_shift_mm"], "key": exp["key"]},
                    "diff": {"redistribution_deg": d_r, "chest_shift_mm": d_c}}
    out["presets_reproduced"] = {"criterion": "|page redistribution - spring_set.json| <= 0.05 deg in hang lean 60, round 2 basis, every "
                                              "preset spring_set.json reports (spring_set.json rounds to 4 significant digits) [design]",
                                 "rows": rep, "max_abs_redistribution_diff_deg": worst_rep, "pass": bool(worst_rep <= GATE_REDIS_DEG)}
    out["unreachable_cases"] = [{"id": r["id"], "preset": r["preset"], "load": r["load"], "pose": r["pose"]}
                                for r in out["cases"] if not r["reachable"]["python"]]
    return out


# ================================================================================================================ page

def page_data():
    names = [x["level"] for x in LC.lvls_()]
    pr, prinfo = presets()
    ringd = axis_data(True)
    lsets = lever_sets()
    mats = PKG / "data" / "materials.json"
    rows = [r for r in json.loads(mats.read_text(encoding="utf-8")).get("pivot_cup_verdict", []) if r["material"].startswith("pom_c")]
    lt = min(r["long_term_allow_mpa"] for r in rows)
    stl = min(r["short_term_allow_mpa"] for r in rows)
    lim_src = ("package/data/materials.json pivot_cup_verdict, the lower POM-C row (" + ", ".join(sorted(r['material'] for r in rows)) +
               "; tags " + ", ".join(sorted({r.get('tag', '?') for r in rows})) + ")")
    det = json.loads((PKG / "data" / "detail.json").read_text(encoding="utf-8"))
    pp = det["pivot_pressure_new"]
    nst, npk = pp["squeeze_n"]
    areas = [(nst / pp["levels"][nm]["standing_mpa"], npk / pp["levels"][nm]["peak_mpa"]) for nm in names]
    area_src = ("the moved pivots of detail.json (pivot_fit chosen r_p and seat): areas = pivot_pressure_new squeeze_n / its standing and "
                "peak MPa per level")
    cab = C.R2["cables"]
    dr = drawing()
    files = ["package/data/spring_fit3.json", "package/data/rom.json", "package/data/materials.json", "package/data/spring_set.json",
             "package/data/detail.json"]
    src = {f: sha12(PKG.parent / f) for f in files if (PKG.parent / f).exists()}
    for p in (sl.LEVELS, sl.DATA / "leadcheck.json", sl.DATA / "targets.json", sl.DATA / "reversal.json",
              REPO / "sim" / "benchmarks" / "spine_articulation.json", REPO / "sim" / "benchmarks" / "spine_gait_signed.json"):
        if p.exists():
            src[rel(p)] = sha12(p)
    src.update(dr["geometry"]["mesh_files"])
    hum = human()
    return {
        "names": names, "axes": {k: axis_data(False, v["levers_back_mm"]) for k, v in lsets.items()},
        "lever_sets": r6(lsets),
        "ring_kj": {ax: {"kj_pos": ringd[ax]["kj_pos"], "kj_neg": ringd[ax]["kj_neg"]} for ax in ("fe", "lat")},
        "presets": pr, "preset_info": prinfo, "sizing": sizing(lsets), "loads": loads(), "human": hum,
        "walk_free_default": list(LC.LC["walking_lock"]["free"]),
        "pivot": r6({"area_upright_mm2": [a for a, _ in areas], "area_full_tilt_mm2": [b for _, b in areas], "long_term_mpa": lt,
                     "short_term_mpa": stl, "source": lim_src, "area_source": area_src}),
        "cable": r6({"mbl_n": {g: C.group_mbl(cab[g]) for g in ("back", "front", "side")}, "factor": S.cval("combined_axis_factor"),
                     "min": S.cval("cable_factor_min"), "source": "round 2 targets.json r2.cables (4 mm 7x19: two back, two front, one each side; breaking load computed, unsourced 4 mm row)"}),
        "chord": r6({"sag": [f["c"][:2] for f in dr["frames"]], "cor": [[f["c"][2], f["c"][1]] for f in dr["frames"]]}),
        "draw": dr, "reference": {"redistribution_deg": S.cval("reference_redistribution_deg"), "chest_shift_mm": S.cval("reference_chest_shift_mm")},
        "sources": src,
    }


def build_html(DATA, check):
    summ = {"runner": check.get("runner"), "n": check.get("n_cases"), "max_angle": check.get("max_abs_angle_diff_deg"),
            "max_redis": check.get("max_abs_redistribution_diff_deg"), "pass": check["gate"].get("pass")}
    DATA = dict(DATA)
    DATA["check"] = summ
    js_data = json.dumps(DATA, separators=(",", ":"), sort_keys=True)
    return (PAGE_HTML.replace("/*__CSS__*/", PAGE_CSS).replace("/*__SOLVER__*/", SOLVER_JS)
            .replace("/*__UI__*/", PAGE_JS).replace("/*__DATA__*/", "const DATA = " + js_data + ";"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-check", action="store_true", help="skip the JS-vs-Python validation (writes no check file)")
    a = ap.parse_args()
    DATA = page_data()
    if a.no_check:
        check = {"gate": {"pass": None}, "runner": "not run (--no-check)"}
    else:
        check = validate(DATA)
        (PKG / "data" / "spring_model_check.json").write_text(json.dumps(rnd(check, 6), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    html = build_html(DATA, check)
    (PKG / "spring-model.html").write_text(html, encoding="utf-8", newline="\n")
    print(json.dumps({"page_kb": round(len(html.encode("utf-8")) / 1024, 1), "check_pass": check["gate"].get("pass"),
                      "max_abs_angle_diff_deg": check.get("max_abs_angle_diff_deg"),
                      "max_abs_redistribution_diff_deg": check.get("max_abs_redistribution_diff_deg"),
                      "presets_reproduced_pass": check.get("presets_reproduced", {}).get("pass"),
                      "unreachable_cases": len(check.get("unreachable_cases", [])),
                      "default_preset": DATA["preset_info"]["default"], "drawing": DATA["draw"]["geometry"]["kind"]}, indent=1))


if __name__ == "__main__":
    main()
