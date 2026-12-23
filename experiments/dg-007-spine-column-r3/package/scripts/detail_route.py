"""dg-007 detail, jobs 4 and 5 and the tube-mouth bushes of job 3: cable routing through the moved levers, the sheaf passage, bush sizing.

Imported by detail.py.

RULES (written before the runs)
 R1 Tendons: back pair and front pair 9 mm either side of the mid-line (round 1 [design]), side tendons on the bend axis (ap = pivot) at the
    side lever. At each level the lever is the cable's distance from the moved pivot in the disc mid-plane. The two mouths sit on the
    endplate planes (disc centre +/- t/2) on a line through that point: first written along the disc normal ('normal', reported), then
    (R1b, the design) along the bisector of the two tube directions, after the first run showed the disc planes of the fitted lumbar spine
    are tilted up to 13 deg to the line joining the disc centres, so the 'normal' placement zig-zags the cable. A tube runs straight through its vertebra from the mouth at the level above to the
    mouth at the level below. The block (T9) tubes run from the T8/9 plane at the T9/10 levers [design: the anchors sit in the block];
    below S1 the tendons run on along the L5/S1 normal [design].
 R2 Kinematics: the upper vertebra turns about the level's pivot (moved ap, and lowered at L5/S1 when job 1 chose a drop) by the level's
    angle; the lower vertebra is fixed (exact for the relative geometry of one level). Poses: rest, full forward, full back, full side,
    forward + side, back + side (round 2's ranges, spinelib).
 R3 Kink at a mouth = angle between the tube axis and the free cable. Flare for a minimum cable bend radius Rc = 25 d / 2 (targets.json
    cable.steel_7x19.min_bend_dia_per_d, fetch-summary): length Rc sin(kink), depth Rc (1 - cos kink). Wrap = sum of kinks along the
    column for one tendon in one pose; capstan loss 1 - exp(-mu wrap), mu 0.05 and 0.2 (round 2 tube_mouth_mu, fetch-summary).
 R4 Bush: bought or milled flanged bush at every tube mouth, bore 6 mm for the 6 mm PTFE liner (round 2 [design]). Print bearing =
    mouth force / (bush OD x bush length), mouth force = T 2 sin(kink / 2) per cable; sustained: preload per cable at the rest kink against
    PETG 2.56 MPa long-term (round 2 C17's [design] criterion); peak: largest group tension per cable at the worst kink over the range
    against 13.3 MPa (short-term / 1.5). OD options 8 and 10 mm [design]; length = the larger of the bearing need and 4 mm, rounded up to
    0.5 mm [design]; the flare is cut into the bush mouth and runs on into the print (its length per mouth is reported against the room,
    half the tube in that vertebra); flange OD = OD + 4 mm, 1 mm thick [design] to locate it.
 R5 Sheaf: the sheaf centreline through the joint is solved as a linear programme per level and pose: minimise the largest second
    difference of the lateral offset (a bound on curvature) subject to staying inside each bore along its own axis (dome and plate bore
    along the dome bore axis from the sphere face to the plate; cup and plate bore along the cup bore axis; the tubes along their chords),
    circles approximated by inscribed 12-gons, ends tangent to the chords at half the chord length each side [design: neighbouring levels
    bend at the same time, each gets half the tube]. The smallest radius reported is the LP's bound (<= the true smallest radius). Pass:
    radius >= 8 x sheaf diameter at every level and pose ([design], round 2's sheaf.py rule; round 2 did not source it).
"""
from __future__ import annotations

import math

import numpy as np
from scipy.optimize import linprog

import detail_geom as DG
import leadcheck as L
import spinelib as sl

TG = sl.targets()
R2 = TG["r2"]
CORE = R2["leadcheck"]["core"]
PIV = R2["leadcheck"]["pivot_custom"]

ML_PAIR = 9.0
CABLE_D = R2["cables"]["back"]["d_mm"]
RC = TG["cable"]["steel_7x19"]["min_bend_dia_per_d"] * CABLE_D / 2
MU_T = R2["leadcheck"]["friction"]["tube_mouth_mu"]
PETG_LT = sl.petg_allowable_mpa()
PETG_ST = sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]
LINER_OD = CORE["mouth_bearing_mm"][0]
BUSH_OD = [8.0, 10.0]
FLANGE_EXTRA = 4.0
FLANGE_T = 1.0
BUSH_MIN_LEN = 4.0       # [design] round 2's 4 mm mouth length as the floor; the flare is cut in the bush mouth and runs on into the print
TUBE_WALL = 1.5          # [design] print round a tendon tube or bush (three perimeters)
SEAT_GAP = 1.0           # [design] print between a tendon tube and the seat, the centre tube or another tube
CENTRE_WALL_FLAG = CORE["wall_flag_mm"]
BOSS_MAX = R2["front_boss_max_mm"]
SHEAF_RULE = 8.0
K_POLY = 12


def rot(axis, ang):
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def pose_rot(lev, fwd=0.0, side=0.0):
    """Rotation of the upper vertebra: fwd rad (+ forward), side rad (+ to the right)."""
    g = DG.level_geo()[lev]
    _, ap, ml = g["frame"]
    return rot(ap, side) @ rot(ml, -fwd)


def poses(lv):
    f, e, s = sl.rad(lv["flex_deg"]), sl.rad(lv["ext_deg"]), sl.rad(lv["lb_deg"])
    return {"rest": (0.0, 0.0), "forward": (f, 0.0), "back": (-e, 0.0), "side": (0.0, s), "forward_side": (f, s), "back_side": (-e, s)}


def pivots(fit_rows):
    """Global pivot points per moving level (moved ap; lowered at L5/S1 by the drop)."""
    out = []
    for r in fit_rows:
        g = DG.level_geo()[r["level"]]
        c = r["chosen"]
        out.append(DG.to_global(r["level"], c["ap_mm"], 0.0, -c.get("pivot_drop_mm", 0.0)))
    return np.array(out)


def tendon_positions(lay, shifts, side):
    """Per level: {tendon: [ap, ml]} in the level frame."""
    out = []
    for i, d in enumerate(shifts):
        b, f, s = lay["back"][i], lay["front"][i], side[i]
        out.append({"back_L": [d - b, -ML_PAIR], "back_R": [d - b, ML_PAIR], "front_L": [d + f, -ML_PAIR], "front_R": [d + f, ML_PAIR],
                    "side_L": [d, -s], "side_R": [d, s]})
    return out


GROUP = {"back_L": "back", "back_R": "back", "front_L": "front", "front_R": "front", "side_L": "side", "side_R": "side"}


def mouth(lev, apml, upper):
    g = DG.level_geo()[lev]
    return DG.to_global(lev, apml[0], apml[1], (g["t"] / 2) if upper else -(g["t"] / 2))


def mouths_bisected(pos, setback=None, iters=6):
    """R1b [design]: at each level the two mouths sit on the endplate planes, on a line through the lever point in the disc mid-plane
    whose direction bisects the two tube directions at rest (so the cable turns half the level's angle at each mouth and the lever, the
    distance from the pivot at the mid-plane, is unchanged). Fixed point over the tube directions (6 rounds)."""
    names = DG.MOVING
    lg = DG.level_geo()
    out = {}
    for tn in pos[0]:
        M = [DG.to_global(lev, pos[i][tn][0], pos[i][tn][1]) for i, lev in enumerate(names)]
        top = DG.to_global("T8/9", pos[0][tn][0], pos[0][tn][1], -lg["T8/9"]["t"] / 2)
        m = [lg[lev]["n"].copy() for lev in names]
        for _ in range(iters):
            sb = [(setback or {}).get((lev, tn), 0.0) for lev in names]
            A = [M[i] + ((lg[lev]["t"] / 2) / float(m[i] @ lg[lev]["n"]) + sb[i]) * m[i] for i, lev in enumerate(names)]
            B = [M[i] - ((lg[lev]["t"] / 2) / float(m[i] @ lg[lev]["n"]) + sb[i]) * m[i] for i, lev in enumerate(names)]
            for i in range(len(names)):
                up = top if i == 0 else B[i - 1]
                du = (up - A[i]) / np.linalg.norm(up - A[i])                  # pointing up the upper tube
                dl = (B[i + 1] - B[i]) / np.linalg.norm(B[i + 1] - B[i]) if i + 1 < len(names) else -lg[names[i]]["n"]
                v = du - dl
                m[i] = v / np.linalg.norm(v)
        out[tn] = {"A": A, "B": B, "top": top}
    return out


def routing(lay, shifts, side, fit_rows, tensions, placement="bisected"):
    """R1c [design]: where two facing mouths come closer than GAP_MIN over the range, both mouths are set back into their bosses by half the
    shortfall (rounded up to 0.5 mm), and the routing is solved again; the boss faces there are relieved by the same amount."""
    first = _routing(lay, shifts, side, fit_rows, tensions, placement, None)
    if placement != "bisected":
        return first
    sb = {}
    for r in first["rows"]:
        for tn, t in r["tendons"].items():
            if t["least_gap_mm"] < GAP_MIN:
                sb[(r["level"], tn)] = math.ceil(2 * (GAP_MIN - t["least_gap_mm"]) / 2) / 2
    out = _routing(lay, shifts, side, fit_rows, tensions, placement, sb)
    out["setback_mm"] = [{"level": k[0], "tendon": k[1], "setback_each_mouth_mm": v} for k, v in sorted(sb.items())]
    out["gap_min_mm"] = GAP_MIN
    out["before_setback"] = {k: first[k] for k in ("largest_kink_deg", "least_gap_mm", "worst_capstan")}
    return out


GAP_MIN = 3.0            # [design] least free cable between facing mouths over the range


def _routing(lay, shifts, side, fit_rows, tensions, placement, setback):
    """Kinks, gaps, flares, wraps per level and tendon. placement 'bisected' (R1b, the design) or 'normal' (mouths on the disc normal
    through the lever point, R1 as first written)."""
    lvls = L.lvls_()
    pos = tendon_positions(lay, shifts, side)
    piv = pivots(fit_rows)
    lg = DG.level_geo()
    names = DG.MOVING
    mb = mouths_bisected(pos, setback) if placement == "bisected" else None
    rows = []
    wraps = {}
    for i, lev in enumerate(names):
        P = piv[i]
        rec = {"level": lev, "tendons": {}}
        for tn, apml in pos[i].items():
            if mb:
                A, B = mb[tn]["A"][i], mb[tn]["B"][i]
                A_up = mb[tn]["top"] if i == 0 else mb[tn]["B"][i - 1]
                B_dn = mb[tn]["A"][i + 1] if i + 1 < len(names) else None
            else:
                A, B = mouth(lev, apml, True), mouth(lev, apml, False)
                A_up = mouth("T8/9", apml, False) if i == 0 else mouth(names[i - 1], pos[i - 1][tn], False)
                B_dn = mouth(names[i + 1], pos[i + 1][tn], True) if i + 1 < len(names) else None
            dir_u = (A - A_up) / np.linalg.norm(A - A_up)                 # travel direction in the upper tube (downwards)
            dir_l = (B_dn - B) / np.linalg.norm(B_dn - B) if B_dn is not None else -lg[lev]["n"]
            per = {}
            for pname, (fa, sa) in poses(lvls[i]).items():
                R = pose_rot(lev, fa, sa)
                A2 = P + R @ (A - P)
                du2 = R @ dir_u
                seg = B - A2
                gap = float(np.linalg.norm(seg))
                sd = seg / gap
                ka = math.acos(max(-1.0, min(1.0, float(du2 @ sd))))
                kb = math.acos(max(-1.0, min(1.0, float(sd @ dir_l))))
                tau = math.acos(max(-1.0, min(1.0, float(du2 @ dir_l))))
                per[pname] = {"gap_mm": gap, "kink_upper_deg": math.degrees(ka), "kink_lower_deg": math.degrees(kb), "turn_deg": math.degrees(tau)}
            ku = max(p["kink_upper_deg"] for p in per.values())
            kl = max(p["kink_lower_deg"] for p in per.values())
            km = max(ku, kl)
            room_u = float(np.linalg.norm(A - A_up)) / 2
            room_l = float(np.linalg.norm(B_dn - B)) / 2 if B_dn is not None else None
            fl_u = RC * math.sin(math.radians(ku))
            fl_l = RC * math.sin(math.radians(kl))
            rec["tendons"][tn] = {"ap_ml_mm": apml, "poses": per, "largest_kink_deg": km, "flare_upper_mm": fl_u, "flare_lower_mm": fl_l,
                                  "flare_room_upper_mm": room_u, "flare_room_lower_mm": room_l,
                                  "flare_fits": fl_u <= room_u and (room_l is None or fl_l <= room_l),
                                  "least_gap_mm": min(p["gap_mm"] for p in per.values()),
                                  "flare_length_mm": RC * math.sin(math.radians(km)), "flare_depth_mm": RC * (1 - math.cos(math.radians(km)))}
            for pname, p in per.items():
                wraps.setdefault((tn, pname), [0.0, 0.0])
                wraps[(tn, pname)][0] += math.radians(p["kink_upper_deg"] + p["kink_lower_deg"])
                wraps[(tn, pname)][1] += math.radians(p["turn_deg"])
        rows.append(rec)
    wrap_tab = {}
    for (tn, pname), (w, wt) in sorted(wraps.items()):
        wrap_tab.setdefault(tn, {})[pname] = {"wrap_deg": math.degrees(w), "least_wrap_deg": math.degrees(wt),
                                              "capstan_loss_low": 1 - math.exp(-MU_T[0] * w), "capstan_loss_high": 1 - math.exp(-MU_T[1] * w)}
    worst = max(((tn, p, v["capstan_loss_high"], v["wrap_deg"]) for tn, d in wrap_tab.items() for p, v in d.items()), key=lambda x: x[2])
    flag = [(r["level"], tn, t["least_gap_mm"]) for r in rows for tn, t in r["tendons"].items() if t["least_gap_mm"] < GAP_FLAG]
    return {"placement": placement, "rows": rows, "wrap": wrap_tab, "rc_mm": RC, "mu": MU_T,
            "largest_kink_deg": max(t["largest_kink_deg"] for r in rows for t in r["tendons"].values()),
            "largest_flare_length_mm": max(t["flare_length_mm"] for r in rows for t in r["tendons"].values()),
            "largest_flare_depth_mm": max(t["flare_depth_mm"] for r in rows for t in r["tendons"].values()),
            "least_gap_mm": min(t["least_gap_mm"] for r in rows for t in r["tendons"].values()),
            "gaps_under_flag": [{"level": a, "tendon": b, "gap_mm": c} for a, b, c in flag], "gap_flag_mm": GAP_FLAG,
            "flares_not_fitting": [{"level": r["level"], "tendon": tn, "kink_deg": t["largest_kink_deg"], "flare_upper_mm": t["flare_upper_mm"],
                                    "room_upper_mm": t["flare_room_upper_mm"], "flare_lower_mm": t["flare_lower_mm"], "room_lower_mm": t["flare_room_lower_mm"]}
                                   for r in rows for tn, t in r["tendons"].items() if not t["flare_fits"]],
            "worst_capstan": {"tendon": worst[0], "pose": worst[1], "loss_high_mu": worst[2], "wrap_deg": worst[3]},
            "_pos": pos, "_piv": piv, "_mb": mb}


GAP_FLAG = 2.0           # [design] free cable between facing mouths under 2 mm: the bushes' faces (or bosses) of neighbours nearly touch


def bushes(rt, tensions):
    """R4 at every mouth: the needed bush length per OD; the column's design bush is the worst mouth's."""
    pre, pk = tensions["preload"], tensions["peak"]
    cnt = {"back": R2["cables"]["back"]["count"], "front": R2["cables"]["front"]["count"], "side": 1}
    rows = []
    for r in rt["rows"]:
        for tn, t in r["tendons"].items():
            g = GROUP[tn]
            t_st = pre[g] / cnt[g]
            t_pk = (max(pk["left"], pk["right"]) if g == "side" else pk[g]) / cnt[g]
            k_rest = max(t["poses"]["rest"]["kink_upper_deg"], t["poses"]["rest"]["kink_lower_deg"])
            k_max = t["largest_kink_deg"]
            f_st = t_st * 2 * math.sin(math.radians(k_rest) / 2)
            f_pk = t_pk * 2 * math.sin(math.radians(k_max) / 2)
            rec = {"level": r["level"], "tendon": tn, "kink_rest_deg": k_rest, "kink_max_deg": k_max, "force_standing_n": f_st, "force_peak_n": f_pk}
            for od in BUSH_OD:
                need = max(f_st / (od * PETG_LT), f_pk / (od * PETG_ST))
                rec[f"length_need_bearing_od{od:g}_mm"] = need
            rows.append(rec)
    design = {}
    for od in BUSH_OD:
        need = max(x[f"length_need_bearing_od{od:g}_mm"] for x in rows)
        L_ = math.ceil(2 * max(need, BUSH_MIN_LEN)) / 2
        wst = max(rows, key=lambda x: x["force_standing_n"])
        wpk = max(rows, key=lambda x: x["force_peak_n"])
        design[f"od{od:g}"] = {"od_mm": od, "bore_mm": LINER_OD, "length_mm": L_, "flange_od_mm": od + FLANGE_EXTRA, "flange_t_mm": FLANGE_T,
                               "length_for_bearing_mm": need, "largest_flare_length_mm": rt["largest_flare_length_mm"],
                               "print_bearing_standing_mpa": wst["force_standing_n"] / (od * L_), "print_bearing_peak_mpa": wpk["force_peak_n"] / (od * L_),
                               "liner_on_bush_peak_mpa": wpk["force_peak_n"] / (LINER_OD * L_),
                               "passes": wst["force_standing_n"] / (od * L_) <= PETG_LT and wpk["force_peak_n"] / (od * L_) <= PETG_ST,
                               "worst_standing_at": f"{wst['level']} {wst['tendon']}", "worst_peak_at": f"{wpk['level']} {wpk['tendon']}"}
    # the round 2 formula on the new levers (curvature + taper), for comparison with C17's 3.32 MPa
    return {"rows": rows, "design": design, "criteria_mpa": {"long_term": PETG_LT, "short_term_over_1_5": PETG_ST},
            "unbushed_24mm2_standing_mpa": max(x["force_standing_n"] for x in rows) / (LINER_OD * CORE["mouth_bearing_mm"][1]),
            "unbushed_24mm2_peak_mpa": max(x["force_peak_n"] for x in rows) / (LINER_OD * CORE["mouth_bearing_mm"][1])}


# ------------------------------------------------------------------------------------------------ clearances in the sections

def clearances(rt, fit_rows, bush_od, centre_tube_od):
    """Per level and endplate section: each tube where its line (bisected mouths) cuts the section plane; boss = bush + TUBE_WALL.
    Boss protrusion is measured in 3D from the bone surface of T8..sacrum (memo 115 grows the bone by 10 mm in 3D) at both endplate
    sections and at the vertebra's mid-height; the in-slice figure (distance outside the bone of that slice only) is kept beside it. The
    3D measure replaced the in-slice one after the first run: the slice ignores bone just above or below it (pedicles, laminae), which the
    allowance counts. Gaps to the seat, other tubes and the canal stay in the slice."""
    secs = DG.level_sections()
    pos = rt["_pos"]
    piv = rt["_piv"]
    out = []
    worst = {"protrusion_mm": 0.0, "gap_mm": 1e9, "canal_gap_mm": 1e9}
    sec_pts = {}
    for i, r in enumerate(fit_rows):
        lev = r["level"]
        c = r["chosen"]
        for side in ("upper", "lower"):
            s = secs[lev][side]
            seat_r = (c["r_p_mm"] + c["rim_mm"]) if side == "lower" else (math.sqrt(max(c["r_p_mm"] ** 2 - (DG.level_geo()[lev]["t"] / 2) ** 2, 0)) + 1.0)
            circ = [("seat", [c["ap_mm"], 0.0], seat_r)] + [(tn, xy, bush_od / 2) for tn, xy in pos[i].items()]
            tubes = []
            g = DG.level_geo()[lev]
            xy_here = {}
            for tn, xy in pos[i].items():
                mb = rt.get("_mb")
                if mb:      # the tube line (bisected mouths) cut by the section plane
                    if side == "upper":
                        p0 = mb[tn]["top"] if i == 0 else mb[tn]["B"][i - 1]
                        p1 = mb[tn]["A"][i]
                    else:
                        p0 = mb[tn]["B"][i]
                        p1 = mb[tn]["A"][i + 1] if i + 1 < len(fit_rows) else mb[tn]["B"][i] - g["n"]
                    u = p1 - p0
                    lam = float((s["origin"] - p0) @ g["n"]) / float(u @ g["n"])
                    q = p0 + lam * u - g["c"]
                    xy = [float(q @ g["frame"][1]), float(q @ g["frame"][2])]
                xy_here[tn] = xy
            circ = [("seat", [c["ap_mm"], 0.0], seat_r)] + [(tn, xy, bush_od / 2) for tn, xy in xy_here.items()]
            for tn, xy in xy_here.items():
                prot_slice = DG.disk_max(s["d_out"], xy[0], xy[1], bush_od / 2 + TUBE_WALL)
                X = s["origin"] + xy[0] * g["frame"][1] + xy[1] * g["frame"][2]
                sec_pts.setdefault((i, side), {})[tn] = X
                prot = DG.grown_protrusion(X, g["frame"], bush_od / 2 + TUBE_WALL, DG.vert_label(lev, side))
                dc = DG.val(s["d_canal"], xy[0], xy[1]) if s["d_canal"] is not None else None
                gaps = [math.dist(xy, o[1]) - bush_od / 2 - o[2] for o in circ if o[0] != tn]
                rec = {"tendon": tn, "boss_protrusion_mm": prot, "boss_protrusion_in_slice_mm": prot_slice,
                       "canal_gap_mm": None if dc is None else dc - bush_od / 2, "least_gap_to_seat_or_tube_mm": min(gaps)}
                tubes.append(rec)
                worst["protrusion_mm"] = max(worst["protrusion_mm"], prot)
                worst["protrusion_in_slice_mm"] = max(worst.get("protrusion_in_slice_mm", 0.0), prot_slice)
                worst["gap_mm"] = min(worst["gap_mm"], min(gaps))
                if dc is not None:
                    worst["canal_gap_mm"] = min(worst["canal_gap_mm"], dc - bush_od / 2)
            out.append({"level": lev, "section": side, "vertebra": DG.vert_label(lev, side), "tubes": tubes})
    mids = []
    for i in range(len(fit_rows) - 1):
        sec, origin, fr, tc = DG.mid_section(i, piv)
        wall = DG.val(sec["d_body"], tc[0], tc[1]) - centre_tube_od / 2
        dcan = DG.val(sec["d_canal"], tc[0], tc[1]) - centre_tube_od / 2 if sec["d_canal"] is not None else None
        vn = DG.vert_label(fit_rows[i]["level"], "lower")
        mid_prot = {}
        for tn, Xa in sec_pts.get((i, "lower"), {}).items():
            Xb = sec_pts.get((i + 1, "upper"), {}).get(tn)
            if Xb is not None:
                mid_prot[tn] = DG.grown_protrusion((Xa + Xb) / 2, fr, bush_od / 2 + TUBE_WALL, vn)
        worst["protrusion_mid_mm"] = max([worst.get("protrusion_mid_mm", 0.0)] + list(mid_prot.values()))
        mids.append({"vertebra": vn, "centre_tube_at_ap_ml_mm": tc, "centre_tube_wall_mm": wall,
                     "centre_tube_to_canal_mm": dcan, "boss_protrusion_mid_height_mm": mid_prot})
    return {"endplate_sections": out, "mid_sections": mids, "worst": worst,
            "least_centre_tube_wall_mm": min(m["centre_tube_wall_mm"] for m in mids), "centre_wall_flag_mm": CENTRE_WALL_FLAG,
            "boss_max_mm": BOSS_MAX, "gap_min_mm": SEAT_GAP, "tube_wall_mm": TUBE_WALL}


def skin(rt):
    """Skin cover over the back and side tubes at each level's upper mouth (ray from the mouth outward)."""
    out = []
    for i, lev in enumerate(DG.MOVING):
        g = DG.level_geo()[lev]
        _, ap, ml = g["frame"]
        for tn, d in (("back_R", -ap), ("side_R", ml), ("side_L", -ml)):
            p = mouth(lev, rt["_pos"][i][tn], True)
            out.append({"level": lev, "tendon": tn, "skin_cover_mm": DG.skin_cover(p, d)})
    return out


# ------------------------------------------------------------------------------------------------ sheaf

def flare(u, delta, length):
    if length <= 0 or u >= length:
        return 0.0
    return delta * (1 - u / length)


def perp_basis(u):
    u = u / np.linalg.norm(u)
    a = np.array([1.0, 0, 0]) if abs(u[0]) < 0.9 else np.array([0, 1.0, 0])
    p1 = np.cross(u, a)
    p1 /= np.linalg.norm(p1)
    return p1, np.cross(u, p1)


def sheaf_lp(bands, a_up, b_dn, s_top, s_bot, d, h=0.5):
    """bands: [(axis unit, s0, s1, rfun)] with s measured along the axis from the pivot. a_up: upper chord direction (up), b_dn: lower chord
    direction (down). Returns the LP's bound on the smallest bend radius (mm), 0 if no passage."""
    e = a_up - b_dn
    e /= np.linalg.norm(e)
    f1, f2 = perp_basis(e)
    vt, vb = s_top * float(a_up @ e), s_bot * float(b_dn @ e)
    n = int(math.ceil((vt - vb) / h)) + 1
    vs = np.linspace(vb, vt, n)
    hh = vs[1] - vs[0]
    nv = 2 * n + 1
    A, bvec = [], []
    cosk = math.cos(math.pi / K_POLY)
    angs = [2 * math.pi * k / K_POLY for k in range(K_POLY)]
    for idx, v in enumerate(vs):
        for (u, s0, s1, rf) in bands:
            ue = float(u @ e)
            s = v * ue
            if s < s0 - 0.5 * hh or s > s1 + 0.5 * hh:
                continue
            r = rf(min(max(s, s0), s1)) - d / 2
            if r < 0:
                return 0.0
            p1, p2 = perp_basis(u)
            for a in angs:
                nk = math.cos(a) * p1 + math.sin(a) * p2
                row = np.zeros(nv)
                row[idx] = nk @ f1
                row[n + idx] = nk @ f2
                A.append(row)
                bvec.append(r * cosk - v * float(nk @ e))
    for idx in range(1, n - 1):
        for a in angs:
            row = np.zeros(nv)
            c1, c2 = math.cos(a) / hh ** 2, math.sin(a) / hh ** 2
            row[idx - 1] += c1
            row[idx] -= 2 * c1
            row[idx + 1] += c1
            row[n + idx - 1] += c2
            row[n + idx] -= 2 * c2
            row[n + idx + 1] += c2
            row[-1] = -1.0
            A.append(row)
            bvec.append(0.0)
    Aeq, beq = [], []
    for (u, i0, i1) in ((a_up, n - 2, n - 1), (b_dn, 0, 1)):
        ue = float(u @ e)
        slope = [float(u @ f1) / ue, float(u @ f2) / ue]
        for k, off in ((0, 0), (1, n)):
            row = np.zeros(nv)
            row[off + i1] = 1.0 / hh
            row[off + i0] = -1.0 / hh
            Aeq.append(row)
            beq.append(slope[k])
    cvec = np.zeros(nv)
    cvec[-1] = 1.0
    bounds = [(None, None)] * (2 * n) + [(0, None)]
    res = linprog(cvec, A_ub=np.array(A), b_ub=np.array(bvec), A_eq=np.array(Aeq), b_eq=np.array(beq), bounds=bounds, method="highs")
    if res.status != 0:
        return 0.0
    t = res.x[-1]
    return math.inf if t <= 1e-12 else cosk / t


def sheaf_geometry(fit_rows, plate_t):
    """Per level: pivot, chord directions (rest), half chords, the dome/cup bore z, plate depths."""
    piv = pivots(fit_rows)
    lg = DG.level_geo()
    above = DG.to_global("T8/9", 0.0, 0.0)
    out = []
    for i, r in enumerate(fit_rows):
        lev = r["level"]
        P = piv[i]
        up = above if i == 0 else piv[i - 1]
        a = (up - P) / np.linalg.norm(up - P)
        if i + 1 < len(piv):
            b = (piv[i + 1] - P) / np.linalg.norm(piv[i + 1] - P)
            s_bot = np.linalg.norm(piv[i + 1] - P) / 2
        else:
            b = -lg[lev]["n"]
            s_bot = R2_S1_SPAN / 2
        out.append({"level": lev, "P": P, "a": a, "b": b, "s_top": np.linalg.norm(up - P) / 2, "s_bot": s_bot, "t": lg[lev]["t"],
                    "r_p": r["chosen"]["r_p_mm"]})
    return out


R2_S1_SPAN = sl.load_json(sl.LEVELS)["column"]["sacrum"]["centre_passage"]["bone_span_mm"]


def sheaf_level(geo, lv, d, dt, dj, fl, align, plate_t):
    """Smallest radius per pose at one level for one configuration. fl = (depth, length) of every mouth flare."""
    rp = geo["r_p"]
    zd = math.sqrt(max(rp * rp - (dj / 2) ** 2, 0.0))
    hu = geo["t"] / 2 + plate_t
    hl = zd + PIV["cup_t_mm"] + plate_t
    a0, b0 = geo["a"], geo["b"]
    lev = geo["level"]
    mid_f = (sl.rad(lv["flex_deg"]) - sl.rad(lv["ext_deg"])) / 2
    out = {}
    for pname, (fa, sa) in poses(lv).items():
        R = pose_rot(lev, fa, sa)
        a = R @ a0
        if align == "chord":
            du, dl = a, b0
        else:
            Rm = pose_rot(lev, mid_f, 0.0)
            em = Rm @ a0 - b0
            em /= np.linalg.norm(em)
            du = R @ (Rm.T @ em)
            dl = -em
        dj2, dt2 = dj / 2, dt / 2
        bands = [(du, -zd, hu, lambda s, zd=zd: dj2 + flare(s + zd, *fl)),
                 (a, hu, geo["s_top"], lambda s, hu=hu: min(dt2 + flare(s - hu, *fl), dj2)),
                 (dl, zd, hl, lambda s, zd=zd: dj2 + flare(s - zd, *fl)),
                 (b0, hl, geo["s_bot"], lambda s, hl=hl: min(dt2 + flare(s - hl, *fl), dj2))]
        if geo["s_top"] <= hu:
            bands[1] = (a, hu, hu, lambda s: dt2)
        if geo["s_bot"] <= hl:
            bands[3] = (b0, hl, hl, lambda s: dt2)
        out[pname] = sheaf_lp(bands, a, b0, max(geo["s_top"], hu + 0.5), max(geo["s_bot"], hl + 0.5), d)
    return out


SHEAF_D = [8.0, 10.0, 12.0]
TUBES = [(16.0, 13.0), (18.0, 14.0)]
JOINT_BORES = [14.0, 15.0]
FLARES = [(0.0, 0.0), (0.5, 3.0), (1.0, 5.0)]
ALIGN = ["chord", "midrange"]


def face_hole_pressure(fit_rows, dj, fl, n_st, n_pk):
    """Pivot pressure with the dome and cup holes at the sphere face widened to dj + 2 x flare depth (round 2's J5 areas)."""
    lvls = L.lvls_()
    bs = sl.body_sections()
    old = PIV["bore_mm"]
    PIV["bore_mm"] = dj + 2 * fl[0]
    try:
        worst = (0.0, 0.0)
        for lv, r in zip(lvls, fit_rows):
            q = L.pivot_level(lv, r["chosen"]["r_p_mm"], n_st, n_pk, bs[lv["level"]], {}, {})
            if not q["zone"]:
                return None
            worst = (max(worst[0], q["pressure_standing_mpa"]), max(worst[1], q["pressure_peak_mpa"]))
    finally:
        PIV["bore_mm"] = old
    return {"standing_mpa": worst[0], "peak_mpa": worst[1]}


HARD_FIRST = ["L1/2", "L2/3", "L5/S1", "L4/5", "L3/4", "T12/L1", "T11/12", "T10/11", "T9/10"]


def sheaf(fit_rows, plate_t, n_st, n_pk, quick=False):
    """Search (R5): every combination of sheaf diameter, tube, joint bore, mouth flare and bore alignment, levels tried hardest first and
    stopped at the first failing level; full per-level, per-pose radii for round 2's geometry (16 x 13 tube, 14 mm bores, no flare, bores on
    the chords) at each sheaf diameter, and for the chosen combination at each diameter. Choice per diameter [design]: among combinations
    that pass every level, the smallest hole at the sphere face (least pivot pressure), then the smaller tube, then chord alignment."""
    lvls = L.lvls_()
    geo = sheaf_geometry(fit_rows, plate_t)
    by = {g["level"]: (g, lv) for g, lv in zip(geo, lvls)}
    pairs = [(TUBES[0], 14.0), (TUBES[0], 15.0), (TUBES[1], 15.0)]
    if quick:
        pairs = pairs[:1]
    combos = []
    for d in SHEAF_D:
        need = SHEAF_RULE * d
        for dt, dj in pairs:
            for fl in (FLARES[:1] if quick else FLARES):
                for al in ALIGN:
                    first_fail, worst = None, math.inf
                    for lev in HARD_FIRST:
                        g, lv = by[lev]
                        r = min(sheaf_level(g, lv, d, dt[1], dj, fl, al, plate_t).values())
                        worst = min(worst, r)
                        if r < need:
                            first_fail = (lev, r)
                            break
                    combos.append({"sheaf_d_mm": d, "tube_mm": list(dt), "joint_bore_mm": dj, "flare_depth_length_mm": list(fl), "bore_alignment": al,
                                   "need_mm": need, "passes_bend": first_fail is None,
                                   "first_failing_level": None if first_fail is None else first_fail[0],
                                   "radius_there_mm": None if first_fail is None else first_fail[1],
                                   "face_hole_mm": dj + 2 * fl[0]})
    holes = sorted({c["face_hole_mm"] for c in combos})
    pr = {h: face_hole_pressure(fit_rows, h, (0.0, 0.0), n_st, n_pk) for h in holes}
    for c in combos:
        c["pivot_pressure"] = pr[c["face_hole_mm"]]
    chosen = {}
    full = {}
    for d in SHEAF_D:
        ok = [c for c in combos if c["sheaf_d_mm"] == d and c["passes_bend"]]
        ok.sort(key=lambda c: (c["face_hole_mm"], c["tube_mm"][0], c["bore_alignment"] != "chord", c["flare_depth_length_mm"][0]))
        chosen[f"{d:g}"] = ok[0] if ok else None
        ref = (TUBES[0], 14.0, (0.0, 0.0), "chord")
        sets = {"r2_geometry": ref}
        if ok:
            c = ok[0]
            sets["chosen"] = (tuple(c["tube_mm"]), c["joint_bore_mm"], tuple(c["flare_depth_length_mm"]), c["bore_alignment"])
        full[f"{d:g}"] = {}
        for lab, (dt, dj, fl, al) in sets.items():
            per = {g["level"]: sheaf_level(g, lv, d, dt[1], dj, fl, al, plate_t) for g, lv in zip(geo, lvls)}
            full[f"{d:g}"][lab] = {"config": {"tube_mm": list(dt), "joint_bore_mm": dj, "flare_depth_length_mm": list(fl), "bore_alignment": al},
                                   "per_level_pose_mm": per, "r_min_by_level_mm": {k: min(v.values()) for k, v in per.items()},
                                   "levels_failing": [k for k, v in per.items() if min(v.values()) < SHEAF_RULE * d]}
    return {"combos": combos, "chosen": chosen, "full": full, "rule_per_d": SHEAF_RULE,
            "geometry": [{"level": g["level"], "half_chord_up_mm": g["s_top"], "half_chord_down_mm": g["s_bot"],
                          "standing_chord_angle_deg": math.degrees(math.acos(max(-1, min(1, float(-g["a"] @ g["b"])))))} for g in geo]}
