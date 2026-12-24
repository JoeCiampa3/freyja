"""dg-016 P2: two layouts worked out with one motor type (AKE80-8) on open cables. Writes package/data/layout.json.

Part "pocket" (Joe's idea 1, and roll beside it): the best place outside the ribs for the pitch motor and then the roll motor, with today's
ribcage wall and with the wall moved in by 15 and 30 mm, and the fall travel the joint ball has left with the motors there.

Part "inside" (the lead layout): the places nearest the joint inside the ribs, outside the fall reservation of adr-0025 D8(b), and each cable
path from the drum to the joint: spans, turns, where it crosses the ribcage wall, what it clears, its efficiency and the load screen at it.

Part "joint": what the paths need inside the 28.94 mm joint ball (pulley radii, the roll pair's entry on the pitch axis, the twist).

Design values are scorecard.py's constants; the ones added here are tagged. None was tuned toward a result.
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import scorecard as sc  # noqa: E402
from scorecard import ROOT, Fields, r3, sp  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402
from p1_numbers import required_dirs  # noqa: E402

OUT = HERE.parent / "data" / "layout.json"
UNIT = "cubemars-ake80-8-kv30"
ROLL_ALT = "cubemars-ak60-39-v3-kv80"
RELIEFS = (0.0, 15.0, 30.0)          # mm the ribcage wall is moved in, everywhere (a local relief is at most this good)
PLANE_TOL = 3.0                      # mm the pitch motor's mid-plane may sit off the pitch pulley's plane [design]
PATH_CLEAR = 3.0                     # mm a cable's free span keeps from the skin shell, the arm's sweep and the other motor [design]
STEP_RATIO = 2.0                     # a stepped idler of 25 over 12.5 mm radius by the roll motor [design]
STEP_ETA = 0.95                      # a stepped idler is one more capstan stage (packaging.yaml's capstan efficiency)
POLE_IDLER_R = sc.ROPE_MM * 5        # the idler that turns the roll pair onto the pitch axis, at the rope's bend bound
BALL_RING = {"pitch_ring_radius_mm": 22.0, "roll_pulley_radius_mm": 17.0}   # a to-scale check, not a design: pitch as a ring round the ball's
#                                      equator (28.94 less 3.4 rim less 3.5 wall), the roll pulley inside it (22 less 3 wall less 2 clear)
SCULPT_SHIFT = (-41.8, 0.0, -9.2)   # memo 127 finding 1: the body mesh shoulder against the model shoulder joint centre
MIDLINE_GAP = 2.0                    # mm between a part and its left-side twin at the midline [design]
FALL_TRAVEL_NOW = 45.0               # mm: the joint ball's travel along the member to the ribs today (p1_numbers.json#/lateral_stroke)
FALL_ROT_DEG = 15.3                  # adr-0025 D7: the rotation the hand-and-arm fall reserves about the sternal pivot
FORCE_PER_MEMBER = 0.95              # adr-0025 D7(c): 57 mm along the force is 60 mm along the member at a = 0.95
T0 = time.time()


def tick(what):
    print(f"[{time.time() - T0:6.0f} s] {what}", file=sys.stderr, flush=True)


def axes_set(s, n=12):
    out = {"u1": s.u1, "collarbone": s.uc}
    g = (1 + 5 ** 0.5) / 2
    for i in range(n):
        z = 1 - (i + 0.5) / n
        r = math.sqrt(1 - z * z)
        th = 2 * math.pi * i / g
        out[f"h{i}"] = np.array([r * math.cos(th), r * math.sin(th), z])
    return out


def cyl_sd(P, c, w, R, L):
    """Signed distance to a cylinder, positive outside."""
    q = np.atleast_2d(np.asarray(P, float)) - c
    ax = q @ w
    rad = np.linalg.norm(q - ax[:, None] * w, axis=1)
    dx, dr = np.abs(ax) - L / 2, rad - R
    return np.sqrt(np.maximum(dx, 0) ** 2 + np.maximum(dr, 0) ** 2) + np.minimum(np.maximum(dx, dr), 0)


def breakdown(s, G, fields, c, w, od, L):
    pts = s.cylinder_points(c, w, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END, step=3.0)
    return {k: r3(G.sample(v, pts).min(), 1) for k, v in fields.items()}


def nearest_fit(s, G, field, axes, od, L, target, reach, keep=None):
    """Of the centres on the 4 mm sub-lattice where the cylinder with its mount allowance has no negative margin, the one nearest `target`."""
    sub = np.zeros(G.shape, bool)
    sub[::2, ::2, ::2] = True
    ok = sub.ravel() & (field.ravel() > min(od, L) / 2) & (np.linalg.norm(G.P - s.sjc, axis=1) < reach)
    cand = G.P[ok]
    if keep is not None and len(cand):
        cand = cand[keep(cand)]
    best = None
    for k, w in axes.items():
        if not len(cand):
            break
        local = s.cylinder_points(np.zeros(3), w, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END, step=4.0)
        m = np.empty(len(cand))
        for i0 in range(0, len(cand), 400):
            c = cand[i0:i0 + 400]
            m[i0:i0 + 400] = G.sample(field, (c[:, None, :] + local[None, :, :]).reshape(-1, 3)).reshape(len(c), -1).min(axis=1)
        f = m >= 0
        if f.any():
            dd = np.linalg.norm(cand[f] - target, axis=1)
            j = int(np.argmin(dd))
            if best is None or dd[j] < best[0]:
                best = (float(dd[j]), cand[f][j].copy(), k, float(m[f][j]))
    return best


def fits_by_axis(s, G, field, axes, od, L, target, reach, keep=None):
    """For each trial axis, the fitting centre nearest `target`: a list of (distance, centre, axis key, margin)."""
    out = []
    for k, w in axes.items():
        b = nearest_fit(s, G, field, {k: w}, od, L, target, reach, keep)
        if b is not None:
            out.append(b)
    return out


def ball_travel(s, G, relief, cyls, limit=80.0, step=0.5, direction=None):
    pts = s.sjc + sc.ball_points(s.R_B)
    Fw = np.minimum(G.f["wall"] - s.rib_gap + relief, G.f["spine"])
    d = -s.uc if direction is None else direction
    for a in np.arange(0.0, limit + 1e-9, step):
        P = pts + a * d
        hit = "ribcage wall" if G.sample(Fw, P).min() < 0 else None
        for name, (c, w, R, L) in cyls.items():
            if cyl_sd(P, c, w, R, L).min() < 0:
                hit = name
        if hit:
            return float(a), hit
    return None, None


def span(s, G, F, A, B, others):
    """A straight cable span from A to B: its least clearance to the skin shell (outside the joint ball), the arm's sweep and other parts, and
    where it crosses the ribcage wall."""
    t = np.linspace(0, 1, 80)
    P = A + t[:, None] * (B - A)
    skin = np.maximum(G.sample(F.skin_T, P), G.sample(G.f["ball"], P))
    m = {"skin_shell": float(skin.min()), "arm_sweep": float(G.sample(F.sweep, P).min())}
    for name, cyl in others.items():
        m[name] = float(cyl_sd(P, *cyl).min())
    w = G.sample(F.wall, P)
    cross = np.where(np.diff(np.sign(w)) != 0)[0]
    return {"length_mm": r3(np.linalg.norm(B - A), 1), "least_clear_mm": {k: r3(v, 1) for k, v in m.items()}, "clear": bool(min(m.values()) >= PATH_CLEAR),
            "crosses_ribcage_wall_at_mm": [np.round(P[i], 1).tolist() for i in cross], "share_inside_ribs": r3(float((w < 0).mean()), 2)}


def tangent_spans(c_m, r_m, c_j, r_j, w):
    """The two outer tangent lines between a drum (centre c_m, radius r_m) and a pulley (c_j, r_j) that share the axis direction w and a plane."""
    d = c_j - c_m
    d = d - (d @ w) * w
    D = np.linalg.norm(d)
    e = d / D
    n = np.cross(w, e)
    b = math.asin(np.clip((r_m - r_j) / D, -1, 1))
    out = []
    for sgn in (1.0, -1.0):
        nn = sgn * math.cos(b) * n + math.sin(b) * e
        out.append((c_m + r_m * nn, c_m + d + r_j * nn))
    return out, D


def main():
    ctx = sp.Context(ROOT)
    s = Shoulder()
    G = Grid(s)
    F = Fields(s, G)
    tick("fields")
    spans = json.loads((ROOT / "data/shoulder/axis_search.json").read_text())["basins"][1]["spans"]
    q1, q2 = spans["q1_span_deg"], spans["q2_span_deg"]
    e = sc.entry_of(ctx, UNIT)
    e_alt = sc.entry_of(ctx, ROLL_ALT)
    od, L = e["od_mm"], e["length_mm"]
    bend = sc.sp_bend_radius()
    axes = axes_set(s)
    out = {"unit": UNIT, "unit_od_mm": od, "unit_length_mm": L, "unit_mass_g": e["mass_g"], "litres_each": r3(math.pi * (od / 2) ** 2 * L / 1e6, 3),
           "constants": {"RELIEFS": RELIEFS, "PLANE_TOL": PLANE_TOL, "PATH_CLEAR": PATH_CLEAR, "STEP_RATIO": STEP_RATIO, "STEP_ETA": STEP_ETA,
                         "POLE_IDLER_R": POLE_IDLER_R, "BALL_RING": BALL_RING}}

    # ---- the joint end: what is free on the pitch axis, and the twist ---------------------------------------------------------------
    D = required_dirs()
    ang = {k: float(np.degrees(np.arccos(np.clip(D @ v, -1, 1)).min())) for k, v in (("plus_u1", s.u1), ("minus_u1", -s.u1))}
    swept = {k: [r3(s.R_B / math.cos(math.radians(a)), 1), r3(sc.R_ARM_COLUMN / math.sin(math.radians(a)), 1)] for k, a in ang.items()}
    side = -1.0 if (-s.u1)[1] > s.u1[1] else 1.0                     # the pole that faces the chest (the right shoulder's medial side is +y)
    pole = s.sjc + side * s.R_B * s.u1
    a_, b_ = s.frame(s.u1)
    idl = {}
    ring = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for az in np.arange(0, 360, 15):
        n = math.cos(math.radians(az)) * a_ + math.sin(math.radians(az)) * b_
        c = pole + side * (sc.ROPE_MM + 2.0) * s.u1 + POLE_IDLER_R * n
        o = np.cross(s.u1, n)                                          # the idler's axis
        P = np.vstack([c + (POLE_IDLER_R + 2.0) * (np.cos(ring)[:, None] * s.u1 + np.sin(ring)[:, None] * n) + h * o for h in (-4.0, 4.0)])
        idl[int(az)] = (float(G.sample(F.sweep, P).min()), float(G.sample(F.skin_T, P).min()), c)
    az_best = max(idl, key=lambda k: min(idl[k][0], idl[k][1]))
    free_len = s.R_B - 6.0                                             # from the pole to an eye 6 mm short of the joint centre [design]
    tw = sc.twist_path(q1, free_len)
    out["joint"] = {"least_angle_of_the_pitch_axis_to_a_required_arm_direction_deg": {k: r3(v, 2) for k, v in ang.items()},
                    "pitch_axis_swept_by_the_arm_column_between_mm": swept,
                    "pole_that_faces_the_chest": "minus_u1" if side < 0 else "plus_u1", "pole_mm": np.round(pole, 1).tolist(),
                    "pole_idler": {"radius_mm": POLE_IDLER_R, "best_azimuth_deg": az_best, "arm_sweep_margin_mm": r3(idl[az_best][0], 1), "skin_margin_mm": r3(idl[az_best][1], 1),
                                   "azimuths_clear_of_3mm": int(sum(1 for v in idl.values() if min(v[0], v[1]) >= PATH_CLEAR)), "of": len(idl)},
                    "twist_inside_the_ball": tw, "twist_at_45mm_for_comparison": sc.twist_path(q1, 45.0),
                    "ball_interior": {**BALL_RING, "note": "to-scale check only: the baseline's drive file books the whole 28.94 mm for each of its two joint capstans; no layout, the baseline included, has the two pulleys drawn together inside the ball"}}
    idler_c = idl[az_best][2]
    cone = math.degrees(math.atan(sc.R_ARM_COLUMN / s.R_B))
    gg = (1 + 5 ** 0.5) / 2
    ii = np.arange(4000)
    zz = 1 - (ii + 0.5) / 2000.0
    S2 = np.column_stack([np.sqrt(1 - zz * zz) * np.cos(2 * np.pi * ii / gg), np.sqrt(1 - zz * zz) * np.sin(2 * np.pi * ii / gg), zz])
    ch, _ = cKDTree(D).query(S2)
    a_near = np.degrees(2 * np.arcsin(np.clip(ch / 2, 0, 1)))
    out["joint"]["ball_surface"] = {"cone_half_angle_the_arm_column_covers_deg": r3(cone, 1), "share_of_the_surface_never_covered": r3(float((a_near > cone).mean()), 3),
                                    "angle_from_the_collarbone_line_to_the_nearest_required_direction_deg": r3(float(np.degrees(np.arccos(np.clip(D @ (-s.uc), -1, 1)).min())), 1)}

    # ---- loads at each path's efficiency ---------------------------------------------------------------------------------------------
    n_p = sc.cable_stage_ratio_range(e, sc.R_PITCH_MAX)
    n_r = sc.cable_stage_ratio_range(e, sc.R_ROLL_MAX)
    eta_roll = ctx.cap_eta * sc.ETA_IDLER ** 2 * (1 - tw["guide_friction_loss_max"])      # drum, pole idler, eye (as one idler), roll pulley
    n2 = (n_r[0], n_r[1] * STEP_RATIO)
    nb_p = (n_p[0], BALL_RING["pitch_ring_radius_mm"] / bend)
    nb_r = (n_r[0], BALL_RING["roll_pulley_radius_mm"] / bend * STEP_RATIO)
    loads = {"pitch_loop_no_idler": {"efficiency": ctx.cap_eta, "ratio_range": [r3(n_p[0], 2), r3(n_p[1], 2)], **sc.screen(ctx, 1, e, *n_p, ctx.cap_eta)},
             "pitch_loop_two_idlers": {"efficiency": r3(ctx.cap_eta * sc.ETA_IDLER ** 2, 3), **sc.screen(ctx, 1, e, *n_p, ctx.cap_eta * sc.ETA_IDLER ** 2)},
             "pitch_at_eta_0p70": sc.screen(ctx, 1, e, *n_p, sc.ETA_LOW),
             "pitch_ring_22mm": sc.screen(ctx, 1, e, *nb_p, ctx.cap_eta),
             "roll_one_stage": {"efficiency": r3(eta_roll, 3), "ratio_range": [r3(n_r[0], 2), r3(n_r[1], 2)], **sc.screen(ctx, 2, e, *n_r, eta_roll)},
             "roll_one_stage_at_eta_0p95": sc.screen(ctx, 2, e, *n_r, ctx.cap_eta),
             "roll_stepped_idler": {"efficiency": r3(eta_roll * STEP_ETA, 3), "ratio_range": [r3(n2[0], 2), r3(n2[1], 2)], **sc.screen(ctx, 2, e, *n2, eta_roll * STEP_ETA)},
             "roll_stepped_idler_at_eta_0p70": sc.screen(ctx, 2, e, *n2, sc.ETA_LOW),
             "roll_stepped_idler_pulley_17mm": {"ratio_range": [r3(nb_r[0], 2), r3(nb_r[1], 2)], **sc.screen(ctx, 2, e, *nb_r, eta_roll * STEP_ETA)},
             "roll_one_stage_" + ROLL_ALT: sc.screen(ctx, 2, e_alt, *sc.cable_stage_ratio_range(e_alt, sc.R_ROLL_MAX), eta_roll)}
    out["loads"] = loads
    small = sc.entry_of(ctx, "cubemars-ake60-8-kv80")
    lev = {"pitch_one_stage": sc.screen(ctx, 1, small, *sc.cable_stage_ratio_range(small, sc.R_PITCH_MAX), ctx.cap_eta),
           "roll_stepped_idler": sc.screen(ctx, 2, small, sc.cable_stage_ratio_range(small, sc.R_ROLL_MAX)[0], sc.R_ROLL_MAX / bend * STEP_RATIO, eta_roll * STEP_ETA),
           "roll_stepped_idler_as_large_as_the_motor": sc.screen(ctx, 2, small, sc.cable_stage_ratio_range(small, sc.R_ROLL_MAX)[0], sc.R_ROLL_MAX / bend * (small["od_mm"] / 2 / bend), eta_roll * STEP_ETA)}
    out["lever_arm_specs_reported_apart"] = {"unit": small["id"], "od_mm": small["od_mm"], "length_mm": small["length_mm"], "mass_g": small["mass_g"],
                                             "rows": {k: {"pass": v.get("pass"), "worst_u": v.get("worst_u"), "worst_row": v.get("worst_row"), "N": v.get("N"), "reason": v.get("reason")} for k, v in lev.items()},
                                             "note": "a torque row at u means the demand would have to fall to 1/u of today's for this unit to pass; a speed row does not scale that way"}
    Np = loads["pitch_loop_no_idler"].get("N") or 1.3
    r_ring = BALL_RING["pitch_ring_radius_mm"]
    r_drum = r_ring / Np
    out["pitch_ratio"] = Np
    out["pitch_drum_radius_mm"] = r3(r_drum, 1)
    tick("joint and loads")
    in_plane = lambda C: np.abs((C - s.sjc) @ s.u1) <= PLANE_TOL        # noqa: E731

    # ---- part "pocket": outside the ribs ---------------------------------------------------------------------------------------------
    pocket = {}
    near = np.linalg.norm(G.P - s.sjc, axis=1).reshape(G.shape) < 120.0
    for relief in RELIEFS:
        room = F.chest_fixed_outside_ribs(relief=relief)
        fl = {"skin_shell": F.skin_T, "ribcage_wall": F.wall - s.rib_gap + relief, "spine": F.spine, "arm_sweep": F.sweep, "joint_ball": F.out_ball}
        m_co, c_co = sc.best_cylinder(s, G, room, s.u1, od, L, keep=in_plane)
        m_free = {k: sc.best_cylinder(s, G, room, w, od, L) for k, w in axes.items()}
        kb = max(m_free, key=lambda k: m_free[k][0])
        c_pp, w_pp = m_free[kb][1], axes[kb]
        cyl_p = (c_pp, w_pp, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END)
        rroom = np.minimum(room, cyl_sd(G.P, *cyl_p).reshape(G.shape).astype(np.float32))
        m_r = {k: sc.best_cylinder(s, G, rroom, w, od, L) for k, w in axes.items()}
        kr = max(m_r, key=lambda k: m_r[k][0])
        c_rr, w_rr = m_r[kr][1], axes[kr]
        bare = {"pitch motor": (c_pp, w_pp, od / 2, L), "roll motor": (c_rr, w_rr, od / 2, L)}
        t0, _ = ball_travel(s, G, relief, {})
        t1, h1 = ball_travel(s, G, relief, {"pitch motor": bare["pitch motor"]})
        t2, h2 = ball_travel(s, G, relief, bare)
        e1c, e2c = s.frame(s.uc)
        bent = []
        for dev in (10.0, 20.0, 30.0):
            for az in np.arange(0, 360, 30):
                dd = -math.cos(math.radians(dev)) * s.uc + math.sin(math.radians(dev)) * (math.cos(math.radians(az)) * e1c + math.sin(math.radians(az)) * e2c)
                tb = ball_travel(s, G, relief, bare, direction=dd)[0]
                bent.append(80.0 if tb is None else tb)                # None: no contact within the 80 mm tested
        Fw = np.minimum(G.f["wall"] - s.rib_gap + relief, G.f["spine"])
        ride = {}
        for name, parts in (("pitch motor riding with the joint", ("pitch motor",)), ("both motors riding with the joint", ("pitch motor", "roll motor"))):
            pod = np.vstack([s.sjc + sc.ball_points(s.R_B)] + [s.cylinder_points(bare[k][0], bare[k][1], od / 2, L, step=4.0) for k in parts])
            ride[name] = next((float(a) for a in np.arange(0.0, 80.01, 0.5) if G.sample(Fw, pod - a * s.uc).min() < 0), None)
        notch = float(((F.wall > -relief) & (F.wall < 0) & (F.skin_T > 0) & near).sum() * G.H ** 3 / 1e6) if relief else 0.0
        cap = lambda x: None if not x else r3(1.25 * 540.0 / (0.6 * FORCE_PER_MEMBER * x / 1000.0) / 1000.0, 0)      # noqa: E731
        pocket[f"{relief:g}"] = {
            "pitch_parallel_to_u1_in_the_ring_plane_mm": r3(m_co, 1) if m_co > -100 else "no place",
            "pitch_parallel_to_u1_any_station_mm": r3(m_free["u1"][0], 1),
            "pitch_any_axis": {"margin_mm": r3(m_free[kb][0], 1), "axis": kb, "axis_vector": np.round(w_pp, 4).tolist(), "centre_mm": np.round(c_pp, 1).tolist(),
                               "centre_from_sjc_mm": r3(np.linalg.norm(c_pp - s.sjc), 1), "limits_mm": breakdown(s, G, fl, c_pp, w_pp, od, L)},
            "roll_after_pitch": {"margin_mm": r3(m_r[kr][0], 1), "axis": kr, "centre_mm": np.round(c_rr, 1).tolist(), "axis_vector": np.round(w_rr, 4).tolist(),
                                 "centre_from_sjc_mm": r3(np.linalg.norm(c_rr - s.sjc), 1),
                                 "limits_mm": breakdown(s, G, dict(fl, pitch_motor=cyl_sd(G.P, *cyl_p).reshape(G.shape).astype(np.float32)), c_rr, w_rr, od, L)},
            "litres_of_chest_between_the_two_walls_within_120mm": r3(notch, 3),
            "fall": {"ball_alone_mm": t0, "chest_fixed_pitch_motor_mm": t1, "stops_on": h1, "chest_fixed_both_mm": t2, "both_stops_on": h2, "chest_fixed_both_best_of_36_directions_within_30deg_mm": r3(max(bent), 1),
                     "cap_kN_for_540J_chest_fixed_both": cap(t2), **{k.replace(" ", "_") + "_mm": v for k, v in ride.items()},
                     "cap_kN_for_540J_both_riding": cap(ride["both motors riding with the joint"])}}
        tick(f"pocket, relief {relief:g}")
    # the lever, apart: the 69 mm unit that would pass if the arm's demand fell (out["lever_arm_specs_reported_apart"]), in the pocket with today's ribs
    room0 = F.chest_fixed_outside_ribs()
    m_s = {k: sc.best_cylinder(s, G, room0, w, small["od_mm"], small["length_mm"]) for k, w in axes.items()}
    ks = max(m_s, key=lambda k: m_s[k][0])
    t_s, h_s = ball_travel(s, G, 0.0, {"motor": (m_s[ks][1], axes[ks], small["od_mm"] / 2, small["length_mm"])})
    out["lever_arm_specs_reported_apart"]["pocket_fit_today_mm"] = r3(m_s[ks][0], 1)
    out["lever_arm_specs_reported_apart"]["fall_travel_left_mm"] = t_s
    tick("lever unit in the pocket")
    # the 42 mm question (memo 127 finding 1): the same pocket search with the joint centre where the body mesh's own shoulder is
    import copy
    s2 = copy.copy(s)
    s2.sjc = s.sjc + np.array(SCULPT_SHIFT)
    s2.uc = (s2.sjc - s.pivot) / np.linalg.norm(s2.sjc - s.pivot)
    s2.L_clav = float(np.linalg.norm(s2.sjc - s.pivot))
    F2 = Fields(s2, G)
    room2 = F2.chest_fixed_outside_ribs()
    m2 = {k: sc.best_cylinder(s2, G, room2, w, od, L) for k, w in axes.items()}
    k2 = max(m2, key=lambda k: m2[k][0])
    fl2 = {"skin_shell": F2.skin_T, "ribcage_wall": F2.wall - s.rib_gap, "spine": F2.spine, "arm_sweep": F2.sweep, "joint_ball": F2.out_ball}
    pts2 = s2.sjc + sc.ball_points(s.R_B)
    Fw0 = np.minimum(G.f["wall"] - s.rib_gap, G.f["spine"])
    t_b2 = next((float(a) for a in np.arange(0.0, 80.01, 0.5) if G.sample(Fw0, pts2 - a * s2.uc).min() < 0), None)
    out["joint_centre_at_the_body_mesh_shoulder"] = {
        "shift_mm": list(SCULPT_SHIFT), "source": "memo 127 finding 1 (project memory body-mesh-findings.md): the sculpt's joint centre is 41.8 mm behind and 9.2 mm below the model's",
        "pitch_any_axis": {"margin_mm": r3(m2[k2][0], 1), "axis": k2, "centre_mm": np.round(m2[k2][1], 1).tolist(), "limits_mm": breakdown(s2, G, fl2, m2[k2][1], axes[k2], od, L)},
        "ball_travel_to_ribs_mm": t_b2,
        "note": "same ball radius, same required directions, same skin and ribs; only the joint centre moved. The arm's own skin is not moved with it."}
    tick("shifted joint centre")
    out["pocket"] = pocket
    out["fall_rule"] = {"source": "decisions/0037 D2 and D3: s_res = 1.25 E / (eta F_cap), eta 0.6, E 540 J; adr-0025 D7(c): 57 mm along the force is 60 mm along the member",
                        "stroke_along_the_force_mm_at_20kN": 57, "stroke_along_the_force_mm_at_40kN": 29, "stroke_along_the_member_mm_reserved": 60,
                        "travel_along_the_member_today_mm": FALL_TRAVEL_NOW, "the_same_along_the_force_mm": r3(FORCE_PER_MEMBER * FALL_TRAVEL_NOW, 2),
                        "cap_kN_that_it_supports": r3(1.25 * 540.0 / (0.6 * FORCE_PER_MEMBER * FALL_TRAVEL_NOW / 1000.0) / 1000.0, 1)}

    # ---- part "inside": the lead layout, on a two-sided body --------------------------------------------------------------------------
    ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, 26.72 / 2, math.radians(15.3), 60.0)           # adr-0025 D8(b)'s swept reservation, memo 143's member radius
    kf = ko.sdf(G.P).reshape(G.shape).astype(np.float32)
    own = (-G.P[:, 1] - MIDLINE_GAP / 2).reshape(G.shape).astype(np.float32)             # each side keeps to its own half: the left twin is the mirror in y
    inside = np.minimum(np.minimum(F.inside_ribs(), kf), own)
    fl_in = {"ribcage_wall": -F.wall - s.rib_gap, "spine": F.spine, "skin_shell": F.skin_T, "fall_reservation": kf, "midline": own}
    lead = {}
    pp = nearest_fit(s, G, inside, {"u1": s.u1}, od, L, s.sjc, 200.0, keep=in_plane)
    cands = sorted(fits_by_axis(s, G, inside, axes, od, L, s.sjc, 200.0), key=lambda x: x[0])
    tick("inside: pitch candidates")
    pairs = []
    for dist_p, c_try, k_try, m_try in cands:
        cyl_try = (c_try, axes[k_try], od / 2 + sc.MOUNT_R, L + sc.MOUNT_END)
        pr_try = nearest_fit(s, G, np.minimum(inside, cyl_sd(G.P, *cyl_try).reshape(G.shape).astype(np.float32)), axes, od, L, s.sjc, 200.0)
        if pr_try is not None:
            pairs.append((dist_p + pr_try[0], (dist_p, c_try, k_try, m_try), pr_try))
    tick("inside: pairs")
    lead["pitch_parallel_to_u1_in_the_ring_plane"] = None if pp is None else {"centre_mm": np.round(pp[1], 1).tolist(), "from_sjc_mm": r3(pp[0], 1), "margin_mm": r3(pp[3], 1)}
    lead["single_motor_places_tried"] = [{"axis": k, "from_sjc_mm": r3(dd, 1), "margin_mm": r3(m, 1)} for dd, _, k, m in cands]
    lead["pairs_found"] = len(pairs)
    lead["against_the_baseline"] = None
    if pairs:
        _, (dist_p, c_p, k_p, m_p), pr = min(pairs, key=lambda x: x[0])
        w_p, c_r, w_r = axes[k_p], pr[1], axes[pr[2]]
        cyl_p = (c_p, w_p, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END)
        cyl_r = (c_r, w_r, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END)
        sd_p = cyl_sd(G.P, *cyl_p).reshape(G.shape).astype(np.float32)
        mirror = lambda c, w: (c * np.array([1.0, -1.0, 1.0]), w * np.array([1.0, -1.0, 1.0]))     # noqa: E731
        twin = {}
        for name, (c, w) in (("pitch", (c_p, w_p)), ("roll", (c_r, w_r))):
            cm, wm = mirror(c, w)
            pts = s.cylinder_points(c, w, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END, step=3.0)
            twin[name] = r3(float(cyl_sd(pts, cm, wm, od / 2 + sc.MOUNT_R, L + sc.MOUNT_END).min()), 1)
        lead["pitch"] = {"centre_mm": np.round(c_p, 1).tolist(), "from_sjc_mm": r3(dist_p, 1), "axis": k_p, "axis_vector": np.round(w_p, 4).tolist(), "margin_mm": r3(m_p, 1),
                         "limits_mm": breakdown(s, G, fl_in, c_p, w_p, od, L), "loop": "two idlers per strand (the motor is not parallel to the pitch axis)"}
        lead["roll"] = {"centre_mm": np.round(c_r, 1).tolist(), "from_sjc_mm": r3(pr[0], 1), "axis": pr[2], "axis_vector": np.round(w_r, 4).tolist(), "margin_mm": r3(pr[3], 1),
                        "limits_mm": breakdown(s, G, dict(fl_in, pitch_motor=sd_p), c_r, w_r, od, L)}
        lead["clearance_to_the_left_side_twin_with_mounts_mm"] = twin
        # corridors, not cable paths: one straight line from each motor's centre to where its cable must arrive. No drum, idler or tangent is placed.
        ends = {"pitch": (c_p, s.sjc, {"roll motor": cyl_r}), "roll": (c_r, pole, {"pitch motor": cyl_p})}
        cor = {}
        nrm = np.cross(s.uc, [0.0, 0.0, 1.0])
        nrm /= np.linalg.norm(nrm)
        up2 = np.cross(nrm, s.uc)
        for name, (A, B, others) in ends.items():
            c0 = span(s, G, F, A, B, others)
            L0 = float(np.linalg.norm(B - A))
            dl_ax = float(np.linalg.norm(B - FALL_TRAVEL_NOW * s.uc - A)) - L0
            dl_rot = []
            for az in np.arange(0, 360, 15):
                kax = math.cos(math.radians(az)) * nrm + math.sin(math.radians(az)) * up2          # a rotation axis through the sternal pivot, square to the member
                v = B - s.pivot
                th = math.radians(FALL_ROT_DEG)
                vr = v * math.cos(th) + np.cross(kax, v) * math.sin(th) + kax * float(kax @ v) * (1 - math.cos(th))
                dl_rot.append(float(np.linalg.norm(s.pivot + vr - A)) - L0)
            cor[name] = {"from": "motor centre", "to": "joint centre" if name == "pitch" else "the ball's pole that faces the chest", **c0,
                         "end_to_end_change_in_the_axial_fall_mm": r3(dl_ax, 1), "end_to_end_change_in_the_rotation_falls_mm": [r3(min(dl_rot), 1), r3(max(dl_rot), 1)]}
        lead["corridors"] = cor
        lead["paths_worked_out"] = False
        lead["paths_note"] = ("a corridor is a line of sight, not a path: the drums, the idlers (two per strand for pitch, the stepped idler for roll), the passage through the ribs and "
                              "the turn inside the ball are not placed; in the rotation falls a closed cable would have to lengthen, so it needs a release or a route through the pivot")
        t2, h2 = ball_travel(s, G, 0.0, {"pitch motor": (c_p, w_p, od / 2, L), "roll motor": (c_r, w_r, od / 2, L)})
        lead["fall"] = {"ball_travel_mm": t2, "stops_on": h2, "baseline_mm": FALL_TRAVEL_NOW}
        lead["layout"] = {"pitch_centre_mm": np.round(c_p, 1).tolist(), "pitch_axis": np.round(w_p, 4).tolist(), "roll_centre_mm": np.round(c_r, 1).tolist(),
                          "roll_axis": np.round(w_r, 4).tolist(), "pole_mm": np.round(pole, 1).tolist()}
    else:
        dist_p, c_p, k_p, m_p = cands[0]
        cyl_p = (c_p, axes[k_p], od / 2 + sc.MOUNT_R, L + sc.MOUNT_END)
        ir = np.minimum(inside, cyl_sd(G.P, *cyl_p).reshape(G.shape).astype(np.float32))
        mr = {k: sc.best_cylinder(s, G, ir, w, od, L, reach=200.0) for k, w in axes.items()}
        kr = max(mr, key=lambda k: mr[k][0])
        lead["pitch"] = {"centre_mm": np.round(c_p, 1).tolist(), "from_sjc_mm": r3(dist_p, 1), "axis": k_p, "margin_mm": r3(m_p, 1)}
        lead["roll_best_margin_mm_with_the_nearest_pitch_place"] = r3(mr[kr][0], 1)
    base = sc.entry_of(ctx, "cubemars-ak10-9-v3-kv60"), sc.entry_of(ctx, "cubemars-ak60-39-v3-kv80"), sc.entry_of(ctx, "cubemars-ake90-8-kv35")
    vol = lambda x: math.pi * (x["od_mm"] / 2) ** 2 * x["length_mm"] / 1e6     # noqa: E731
    lead["against_the_baseline"] = {"litres_per_side": r3(2 * vol(e), 3), "baseline_litres_per_side": [r3(vol(base[0]) + vol(base[1]), 3), r3(vol(base[0]) + vol(base[2]), 3)],
                                    "mass_g_per_side": 2 * e["mass_g"], "baseline_mass_g_per_side": [base[0]["mass_g"] + base[1]["mass_g"], base[0]["mass_g"] + base[2]["mass_g"]],
                                    "motor_types": 1, "baseline_motor_types": 2, "note": "motors only, pitch and roll only; pulleys, idlers and mounts are not in either figure"}
    # the fall's rotation mode (adr-0025 D7, D8(b)): the joint ball turned about the sternal pivot, 24 directions
    ball0 = s.sjc + sc.ball_points(s.R_B)
    Fw0 = np.minimum(G.f["wall"] - s.rib_gap, G.f["spine"])
    nrm = np.cross(s.uc, [0.0, 0.0, 1.0])
    nrm /= np.linalg.norm(nrm)
    up2 = np.cross(nrm, s.uc)
    reach_deg = []
    for az in np.arange(0, 360, 15):
        kax = math.cos(math.radians(az)) * nrm + math.sin(math.radians(az)) * up2
        hit = None
        for th in np.radians(np.arange(0.0, 20.01, 0.1)):
            v = ball0 - s.pivot
            vr = v * math.cos(th) + np.cross(kax, v) * math.sin(th) + np.outer(v @ kax, kax) * (1 - math.cos(th))
            if G.sample(Fw0, s.pivot + vr).min() < 0:
                hit = float(np.degrees(th))
                break
        reach_deg.append(hit)
    got = [x for x in reach_deg if x is not None and x < FALL_ROT_DEG]
    out["fall_rotation"] = {"reserved_deg": FALL_ROT_DEG, "directions": len(reach_deg), "directions_that_meet_the_ribs_before_it": len(got), "smallest_angle_deg": r3(min(got), 1) if got else None,
                            "note": "the joint ball alone, today's ribs; the baseline has the same limit"}
    tick("fall rotation")
    # the +10 and +20 mm upper arm, if the arm's hard column grows with the skin: the rows that depend on the arm's sweep
    wider = {}
    r_now = sc.R_ARM_COLUMN
    for grow in (0.0, 10.0, 20.0):
        sc.R_ARM_COLUMN = r_now + grow / 2
        Fg = F if grow == 0 else Fields(s, G)
        roomg = Fg.chest_fixed_outside_ribs()
        mg = {k: sc.best_cylinder(s, G, roomg, w, od, L) for k, w in axes.items()}
        idg = []
        for az in np.arange(0, 360, 15):
            n = math.cos(math.radians(az)) * a_ + math.sin(math.radians(az)) * b_
            c = pole + side * (sc.ROPE_MM + 2.0) * s.u1 + POLE_IDLER_R * n
            o = np.cross(s.u1, n)
            P = np.vstack([c + (POLE_IDLER_R + 2.0) * (np.cos(ring)[:, None] * s.u1 + np.sin(ring)[:, None] * n) + h * o for h in (-4.0, 4.0)])
            idg.append(min(float(G.sample(Fg.sweep, P).min()), float(G.sample(Fg.skin_T, P).min())))
        tube = s.cylinder_points(s.pivot + (s.L_clav - s.R_B - 124.2 / 2) * s.uc, s.uc, 29.0, 124.2, step=3.0)
        rowg = {"arm_column_radius_mm": sc.R_ARM_COLUMN, "pocket_fit_any_axis_mm": r3(max(v[0] for v in mg.values()), 1), "pole_idler_best_mm": r3(max(idg), 1),
                "collarbone_screw_tube_to_the_sweep_mm": r3(float(G.sample(Fg.sweep, tube).min()), 1)}
        if pairs:
            for name, (A, B, _) in ends.items():
                tt = np.linspace(0, 1, 80)[:, None]
                rowg[f"{name}_corridor_to_the_sweep_mm"] = r3(float(G.sample(Fg.sweep, A + tt * (B - A)).min()), 1)
        wider[f"+{grow:g} mm"] = rowg
        tick(f"arm column +{grow:g}")
    sc.R_ARM_COLUMN = r_now
    out["wider_upper_arm"] = {"rows": wider, "assumption": "[design] the arm's hard column grows by half the added diameter; if only the skin grows, the +0 row holds"}
    out["inside"] = lead
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    tick("done")
    for k, row in pocket.items():
        print("pocket, ribs in", k, "| pitch in plane", row["pitch_parallel_to_u1_in_the_ring_plane_mm"], "u1", row["pitch_parallel_to_u1_any_station_mm"], "any axis", row["pitch_any_axis"]["margin_mm"], "| roll", row["roll_after_pitch"]["margin_mm"], "| fall", row["fall"])
    print("inside: pairs", lead["pairs_found"], "pitch", lead.get("pitch"), "roll", lead.get("roll"), "twin", lead.get("clearance_to_the_left_side_twin_with_mounts_mm"))
    print("corridors", json.dumps(lead.get("corridors"), default=float))
    print("fall rotation", out["fall_rotation"], "wider arm", json.dumps(out["wider_upper_arm"]["rows"]))
    print("lever", json.dumps(out["lever_arm_specs_reported_apart"]["rows"], default=float))
    print("joint", json.dumps(out["joint"], default=float)[:900])
    print({k: (v.get("pass"), v.get("worst_u"), v.get("N")) for k, v in loads.items()})


def _perp(w, v):
    """Unit vector along v's part perpendicular to w (the side of the drum a span leaves from)."""
    p = v - (v @ w) * w
    n = np.linalg.norm(p)
    return p / n if n > 1e-9 else np.zeros(3)


if __name__ == "__main__":
    main()
