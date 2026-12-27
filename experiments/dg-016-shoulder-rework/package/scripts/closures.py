"""dg-016 round 3: the checks review 2 asked for, each a small run on the package's own fields and load screen.

  baseline_pitch      the AK10-9 through its conduits with the ratio free, as every open-cable row is screened (not only at the drive file's drum)
  outside_the_ribs    the AKE80-8 and AKE60-8 outside the ribs, first with the joint at rest, then with Joe's "curve the fall zone round the motor": is there a place outside the ribs that is also outside the fall reservation
                      of adr-0025 D8(b), so the joint keeps its whole stroke? Ribs as today and moved in; lines of sight to the joint
  collarbone_screw    the screw unit's length over the roll pulley radius (12.5 mm, the rope's bend rule, to 22 mm)
  upper_arm           the screw ledger against the coaxial room, not the whole joint-to-elbow distance
  efficiency          every small-motor row at whole-path efficiencies 0.95 to 0.70

Writes package/data/closures.json.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import layout as lay  # noqa: E402
import scorecard as sc  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402
from scorecard import ROOT, Fields, r3, sp  # noqa: E402

OUT = HERE.parent / "data" / "closures.json"
BIG, SMALL = "cubemars-ake80-8-kv30", "cubemars-ake60-8-kv80"
ETAS = (0.95, 0.90, 0.85, 0.80, 0.75, 0.70)
PULLEYS = (12.5, 15.0, 17.0, 19.0, 22.0)
MEMBER_R = 26.72 / 2                      # memo 143's member radius, as scorecard.py card A4
RELIEFS = (0.0, 15.0, 30.0, 45.0)


def slim(b):
    return {k: b.get(k) for k in ("pass", "worst_u", "worst_row", "N", "voltage_v", "reason") if b.get(k) is not None}


def free_ratio_baseline(ctx):
    d = json.loads((ROOT / "data/drives/jnt.shoulder.json").read_text())["summary"]["pitch_bowden"]
    e = sc.entry_of(ctx, "cubemars-ak10-9-v3-kv60")
    r_cap = 28.936
    n_hi = r_cap / sc.sp_bend_radius()
    n_lo = r_cap / (e["od_mm"] / 2)
    out = {"ratio_range": [r3(n_lo, 2), r3(n_hi, 2)], "drive_file_ratio": r3(d["ratio_range"][0], 3)}
    for tag in ("nominal", "bound"):
        eta = d["eta_range"][tag][0]
        out[tag] = {"efficiency": r3(eta, 3), "at_the_drive_files_ratio": slim(sc.screen(ctx, 1, e, d["ratio_range"][0], d["ratio_range"][0], eta)),
                    "ratio_free": slim(sc.screen(ctx, 1, e, n_lo, n_hi, eta))}
    return out


def efficiency_rows(ctx):
    d = json.loads((ROOT / "data/shoulder/demand.json").read_text())
    static = {k: float(v) for k, v in d["D4"]["1"]["static_Nm"].items()}
    small = sc.entry_of(ctx, SMALL)
    n_lo = sc.cable_stage_ratio_range(small, sc.R_ROLL_MAX)[0]
    bend = sc.sp_bend_radius()
    n_roll = sc.R_ROLL_MAX / bend * (small["od_mm"] / 2 / bend)
    n_pitch = sc.R_PITCH_MAX / bend * lay.STEP_RATIO
    roll = {f"{x:.2f}": slim(sc.screen(ctx, 2, small, n_lo, n_roll, x)) for x in ETAS}
    pitch = {}
    for pay, kg, wu in (("design", 1.0, 180.0), ("nominal", 0.5, 221.8), ("none", 0.0, 221.8)):
        row = {}
        for x in ETAS:
            hulls = ctx.hulls(1, {"loaded": (180.0, pay), "unloaded": (wu, "none")})
            b = sp.scan(small, hulls, static[pay], sp.ratio_grid(n_lo, n_pitch, ctx.step), x, 1.0, ctx.factors, ctx.gearless(small))
            row[f"{x:.2f}"] = {"pass": bool(b["pass"]), "worst_u": r3(b["worst_u"]), "N": r3(b["N"], 2)}
        pitch[f"{kg:g} kg, unloaded {wu:g} deg/s"] = row
    return {"roll_at_todays_demand": roll, "roll_ratio_max": r3(n_roll, 2), "pitch_two_stages": pitch}


def screw(ctx, s, G, F, spans):
    tw = sc.twist_path(spans[0])
    eta = sc.ETA_SCREW * sc.ETA_IDLER ** 3 * (1 - tw["guide_friction_loss_max"])
    s_lat = s.L_clav - s.R_B
    room = s_lat - sc.STROKE_MEMBER_MM - sc.S_PIVOT_KEEP
    out = {"allowed_length_mm": r3(room, 1), "efficiency": r3(eta, 3), "by_pulley_radius": {}}
    for brake in (False, True):
        tag = "hold_on_a_brake" if brake else "motor_holds"
        for r_roll in PULLEYS:
            ok = []
            for eid in sc.SCREW_MOTORS:
                e = sc.entry_of(ctx, eid)
                for lead in sc.LEADS_MM:
                    u = sc.screw_unit(e, r_roll, lead, spans)
                    b = sc.screen(ctx, 2, e, u["N"], u["N"], eta, hold_on_brake=brake)
                    if b["pass"]:
                        ok.append((u["length_mm"], u["tube_od_mm"], eid, lead, b["worst_u"]))
            if not ok:
                out["by_pulley_radius"].setdefault(f"{r_roll:g}", {})[tag] = None
                continue
            rows = {}
            for name, (L, tube, eid, lead, uu) in (("shortest", min(ok)), ("slimmest", min(ok, key=lambda x: (x[1], x[0])))):
                pts = s.cylinder_points(s.pivot + (s_lat - L / 2) * s.uc, s.uc, tube / 2, L, step=3.0)
                rows[name] = {"motor": eid, "lead_mm": lead, "length_mm": L, "tube_od_mm": tube, "worst_u": uu, "over_length_mm": r3(L - room, 1),
                              "arm_sweep_margin_mm": r3(G.sample(F.sweep, pts).min(), 1), "spine_margin_mm": r3(G.sample(G.f["spine"], pts).min(), 1),
                              "nut_force_peak_N_factored": r3(ctx.hulls(2)["loaded"].t_max * ctx.factors["envelope"] / (r_roll / 1000.0), 0)}
            out["by_pulley_radius"].setdefault(f"{r_roll:g}", {})[tag] = rows
    return out


def upper_arm(ctx, spans):
    a5 = json.loads((HERE.parent / "data" / "scorecard.json").read_text())["A5"]
    led, dia = a5["ledger_mm"], a5["by_arm_diameter"]
    coax = dia["+0 mm"]["coaxial_length_mm_for_44mm_parts"]
    ri50 = sc.entry_of(ctx, "cubemars-ri50-kv100")
    out = {"coaxial_room_mm": r3(coax, 1), "by_roll_pulley": {}}
    for r_roll in (12.5, 22.0):
        L = sc.screw_unit(ri50, r_roll, 2.0, spans)["length_mm"]
        no_elbow = L + led["yaw_unit_with_brake_memo86"] + led["yaw_bearing_memo143"]
        tot = [no_elbow + x for x in led["elbow_drive_estimate_2026_12_15"]]
        out["by_roll_pulley"][f"{r_roll:g} mm"] = {"roll_unit_mm": L, "roll_yaw_bearing_mm": r3(no_elbow, 1), "over_the_coaxial_room_without_the_elbow_mm": r3(no_elbow - coax, 1),
                                                   "with_the_elbow_mm": [r3(x, 1) for x in tot], "over_the_coaxial_room_with_the_elbow_mm": [r3(x - coax, 1) for x in tot]}
    return out


def outside(ctx, s, G, F, axes):
    """Room outside the ribs for one motor, first with the joint ball at rest only, then also clear of the whole fall reservation."""
    ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, MEMBER_R, math.radians(lay.FALL_ROT_DEG), sc.STROKE_MEMBER_MM)
    res = ko.sdf(G.P).reshape(G.shape).astype(np.float32)
    out = {}
    for eid in (BIG, SMALL):
        e = sc.entry_of(ctx, eid)
        rows = {}
        for rel in RELIEFS:
            room = F.chest_fixed_outside_ribs(relief=rel)
            row = {}
            for name, field in (("ball_at_rest", room), ("clear_of_the_fall_reservation", np.minimum(room, res))):
                m = {k: sc.best_cylinder(s, G, field, w, e["od_mm"], e["length_mm"], reach=170.0) for k, w in axes.items()}
                k = max(m, key=lambda x: m[x][0])
                c = m[k][1]
                if c is None:
                    row[name] = {"margin_mm": None}
                    continue
                t, h = lay.ball_travel(s, G, rel, {"motor": (c, axes[k], e["od_mm"] / 2, e["length_mm"])})
                row[name] = {"margin_mm": r3(m[k][0], 1), "axis": k, "axis_vector": np.round(axes[k], 4).tolist(), "centre_mm": np.round(c, 1).tolist(), "from_sjc_mm": r3(np.linalg.norm(c - s.sjc), 1),
                             "fall_travel_mm": t, "stops_on": h}
            if row["clear_of_the_fall_reservation"].get("centre_mm"):
                c = np.array(row["clear_of_the_fall_reservation"]["centre_mm"])
                pole = s.sjc - s.R_B * s.u1                                       # the ball's pole that faces the chest (layout.json#/joint)
                row["clear_of_the_fall_reservation"]["lines_of_sight"] = {
                    name: {k: sp_[k] for k in ("length_mm", "least_clear_mm", "clear", "share_inside_ribs")}
                    for name, sp_ in (("to_the_joint_centre", lay.span(s, G, F, c, s.sjc, {})), ("to_the_pole", lay.span(s, G, F, c, pole, {})))}
            rows[f"{rel:g}"] = row
        out[eid] = rows
    return out


def outside_at_the_mesh_shoulder(ctx, s, G, axes):
    """The place beside the fall path again with the joint centre moved to the body mesh's own shoulder (layout.py SCULPT_SHIFT)."""
    s2 = copy.copy(s)
    s2.sjc = s.sjc + np.array(lay.SCULPT_SHIFT)
    s2.L_clav = float(np.linalg.norm(s2.sjc - s.pivot))
    s2.uc = (s2.sjc - s.pivot) / s2.L_clav
    F2 = Fields(s2, G)
    ko = sp.KeepOut(s2.pivot, s2.sjc, s2.R_B, MEMBER_R, math.radians(lay.FALL_ROT_DEG), sc.STROKE_MEMBER_MM)
    res = ko.sdf(G.P).reshape(G.shape).astype(np.float32)
    e = sc.entry_of(ctx, SMALL)
    out = {}
    for rel in (0.0, 15.0, 30.0):
        field = np.minimum(F2.chest_fixed_outside_ribs(relief=rel), res)
        m = {k: sc.best_cylinder(s2, G, field, w, e["od_mm"], e["length_mm"], reach=170.0) for k, w in axes.items()}
        k = max(m, key=lambda x: m[x][0])
        out[f"{rel:g}"] = {"margin_mm": r3(m[k][0], 1), "axis": k, "centre_mm": None if m[k][1] is None else np.round(m[k][1], 1).tolist()}
    return out


def main():
    ctx = sp.Context(ROOT)
    s = Shoulder()
    G = Grid(s)
    F = Fields(s, G)
    axes = lay.axes_set(s)
    sj = json.loads((ROOT / "data/shoulder/axis_search.json").read_text())["basins"][1]["spans"]
    spans = (sj["q1_span_deg"], sj["q2_span_deg"])
    gap = lay.ball_travel(s, G, 0.0, {})[0]
    small, big = sc.entry_of(ctx, SMALL), sc.entry_of(ctx, BIG)
    out = {"baseline_pitch": free_ratio_baseline(ctx), "efficiency": efficiency_rows(ctx), "collarbone_screw": screw(ctx, s, G, F, spans),
           "upper_arm": upper_arm(ctx, spans), "outside_the_ribs": outside(ctx, s, G, F, axes),
           "beside_the_fall_at_the_mesh_shoulder": outside_at_the_mesh_shoulder(ctx, s, G, axes),
           "crush_room_with_a_motor_in_line": {"note": "along the member: the reserved stroke plus the motor's own thickness (bare, laid flat) against the room from the joint ball to the ribs",
                                               "room_today_mm": gap, "stroke_reserved_mm": sc.STROKE_MEMBER_MM,
                                               "needed_mm": {SMALL: sc.STROKE_MEMBER_MM + small["length_mm"], BIG: sc.STROKE_MEMBER_MM + big["length_mm"]}}}
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
