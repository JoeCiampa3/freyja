"""dg-016 P2: one card for the baseline and every layout (proposal.md's rows S1 to S7). Writes package/data/scorecard.json and prints a summary.

Everything is computed from repo data: the room fields of geom.py, the baseline's own load screen (analysis/shoulder_packaging.py: Context, scan),
the catalog, data/shoulder/*.json and data/drives/jnt.shoulder.json. Design values chosen here are constants at the top, each tagged; none was
tuned toward a result (each was fixed before the first run and the run's numbers are reported whatever they were).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "tools"))

import shoulder_packaging as sp  # noqa: E402
from geom import Grid, Shoulder  # noqa: E402
from p1_numbers import required_dirs  # noqa: E402

OUT = HERE.parent / "data" / "scorecard.json"

# ---- design values of this card (each [design] unless a source is named) ----
MOUNT_R = 3.0            # mm added to a motor's radius for its mount and tool room
MOUNT_END = 6.0          # mm added to a motor's length (3 mm each end)
R_ARM_COLUMN = 22.0      # mm: the upper arm's hard column about the humeral axis (adr-0025 amendment 2026-12-02: the coaxial box is about 44 mm across)
ROPE_MM = 2.5            # the smallest Marlow D12 DM20 in data/shoulder/inputs/packaging.yaml#/cable
R_PITCH_MAX = 24.0       # mm: pitch pulley radius inside memo 70's 27.4 mm disc budget about u1 (3.4 mm left for the rim and guard)
R_ROLL_MAX = 22.0        # mm: roll pulley radius inside the 28.94 mm joint ball (7 mm left for the yoke)
ETA_IDLER = 0.98         # per ball-bearing idler wrap [assumed, unsourced: no measured figure found, published_shoulders.md question C]
ETA_SCREW = 0.90         # ball screw [assumed, unsourced; memo 143 used the same]
ETA_LOW = 0.70           # the whole open path's efficiency in the sensitivity row
TWIST_D = 8.0            # mm between the two roll strands inside the pitch hub
TWIST_L = 45.0           # mm of free strand between the chest-side guide and the arm-side idlers along u1
NUT_MM, SCREW_END_MM, HOUSING_END_MM, HOUSING_WALL_MM, STROKE_SPARE_MM = 20.0, 12.0, 10.0, 2.0, 6.0   # screw unit allowances
STROKE_MEMBER_MM = 60.0  # adr-0025 D7(c), D8: 57 mm along the force is 60 mm along the member
S_PIVOT_KEEP = 10.0      # mm of the member kept clear at the sternal pivot
FALL_V = 3.7             # m/s: adr-0037's free-fall calibration S1 (hip), used for the rider's own inertia only
FALL_STOP_MM = 5.0       # the shell thickness, taken as the distance in which the joint stops against the floor

PITCH_UNITS = ["cubemars-ake80-8-kv30", "cubemars-ak80-9-v3-kv100", "cubemars-ak70-10-kv100", "cubemars-ak60-39-v3-kv80", "cubemars-ak60-6-v3-kv80", "cubemars-ak10-9-v3-kv60"]
ROLL_UNITS = ["cubemars-ake80-8-kv30", "cubemars-ak60-39-v3-kv80", "cubemars-ak80-9-v3-kv100", "cubemars-ake60-8-kv80", "cubemars-ake90-8-kv35"]
SCREW_MOTORS = ["cubemars-ri50-kv100", "cubemars-ri60-kv120", "cubemars-ro50-kv108-lite", "cubemars-ro60-kv115-lite", "cubemars-ri70-kv95"]
LEADS_MM = [1.0, 2.0, 2.5, 4.0, 5.0]


def r3(x, n=3):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def fit_mm(x):
    """A fit margin for the record; a search that found no candidate centre at all (the lattice's outside value) reads None."""
    return None if x is None or x < -200 else round(float(x), 1)


class Fields:
    """The lattice fields a part is tested against. All are margins in mm, >= 0 allowed."""

    def __init__(self, s: Shoulder, G: Grid):
        self.s, self.G = s, G
        v = G.P - s.sjc
        r = np.linalg.norm(v, axis=1)
        D = required_dirs()
        chord, _ = cKDTree(D).query(v / np.maximum(r, 1e-9)[:, None])
        alpha = 2 * np.arcsin(np.clip(chord / 2, 0, 1))
        # the arm's hard column: a flat-ended cylinder of radius R_ARM_COLUMN about the humeral axis, starting at the joint ball's surface, taken at
        # the required direction nearest the point (the first run used a round-ended column, which reached 22 mm into the ball: corrected)
        t_ax, rho = r * np.cos(alpha), r * np.sin(alpha)
        ax_gap, rad_gap = np.maximum(s.R_B - t_ax, 0.0), rho - R_ARM_COLUMN
        gap = np.where(t_ax >= s.R_B, rad_gap, np.where(rad_gap <= 0, ax_gap, np.hypot(ax_gap, rad_gap)))
        self.sweep = gap.reshape(G.shape).astype(np.float32)                           # clear of the arm's column in every required pose
        self.out_ball = (r - s.R_B).reshape(G.shape).astype(np.float32)               # outside the joint ball
        self.skin_T = G.f["thorax"]
        self.wall = G.f["wall"]                                                     # positive outside the ribcage
        self.spine = G.f["spine"]

    def chest_fixed_outside_ribs(self, relief=0.0, core_r=None, cage=True):
        """Room for a chest-fixed part outside the ribs: under the thorax skin, off the wall (moved in by `relief`), clear of the spine, the arm's
        sweep, and the joint ball (or only a core of radius core_r about the SJC)."""
        e = np.minimum(self.skin_T, self.spine)
        if cage:
            e = np.minimum(e, self.wall - self.s.rib_gap + relief)
        e = np.minimum(e, self.sweep)
        ob = self.out_ball if core_r is None else self.out_ball + (self.s.R_B - core_r)
        return np.minimum(e, ob)

    def inside_ribs(self):
        return np.minimum(np.minimum(-self.wall - self.s.rib_gap, self.spine), self.skin_T)


def best_cylinder(s, G, F, axis, od, length, reach=120.0, floor=-40.0, keep=None):
    """The centre (on the 2 mm lattice, within `reach` of the SJC) at which a cylinder with the mount allowance has the largest least margin in
    field F. Coarse pass on the 4 mm sub-lattice, then every 2 mm neighbour of the best 24 coarse centres."""
    def score(C, step):
        local = s.cylinder_points(np.zeros(3), axis, od / 2 + MOUNT_R, length + MOUNT_END, step=step)
        out = np.empty(len(C))
        for i0 in range(0, len(C), 400):
            c = C[i0:i0 + 400]
            out[i0:i0 + 400] = G.sample(F, (c[:, None, :] + local[None, :, :]).reshape(-1, 3)).reshape(len(c), -1).min(axis=1)
        return out
    sub = np.zeros(G.shape, bool)
    sub[::2, ::2, ::2] = True
    ok = sub.ravel() & (F.ravel() > floor + od / 2) & (np.linalg.norm(G.P - s.sjc, axis=1) < reach)
    cand = G.P[ok]
    if keep is not None:
        cand = cand[keep(cand)]
    if not len(cand):
        return (-1e9, None)
    m = score(cand, 5.0)
    top = cand[np.argsort(m)[-24:]]
    d = np.array([[i, j, k] for i in (-2.0, 0.0, 2.0) for j in (-2.0, 0.0, 2.0) for k in (-2.0, 0.0, 2.0)])
    fine = np.unique((top[:, None, :] + d[None, :, :]).reshape(-1, 3).round(3), axis=0)
    mf = score(fine, 3.0)
    j = int(np.argmax(mf))
    return (float(mf[j]), fine[j].copy())


def ball_points(R, n_th=19, n_ph=36):
    th, ph = np.meshgrid(np.linspace(0, np.pi, n_th), np.linspace(0, 2 * np.pi, n_ph, endpoint=False), indexing="ij")
    return np.column_stack([(np.sin(th) * np.cos(ph)).ravel(), (np.sin(th) * np.sin(ph)).ravel(), np.cos(th).ravel()]) * R


def travel_along(s, G, pts, direction, limit=80.0, step=0.5):
    """How far the points can move along `direction` before any comes within the rib gap of the ribcage wall or meets the spine column."""
    Fw = np.minimum(G.f["wall"] - s.rib_gap, G.f["spine"])
    for a in np.arange(0.0, limit + 1e-9, step):
        if G.sample(Fw, pts + a * direction).min() < 0:
            return float(a)
    return None


# ---- loads -------------------------------------------------------------------------------------------------------------------------

def screen(ctx, axis, e, n_lo, n_hi, eta, hold_on_brake=False):
    """The baseline's screen for one catalog entry at ratios in [n_lo, n_hi]. With hold_on_brake the static hold leaves the motor's rows
    (memo 84's S-H, adr-0046 Consequences): the hold is then screened with a zero static term."""
    if n_hi < n_lo:
        return {"pass": False, "reason": f"no ratio: needs N in [{n_lo:.2f}, ...] but geometry allows at most {n_hi:.2f}"}
    Ns = sp.ratio_grid(n_lo, n_hi, ctx.step) if n_hi > n_lo else np.array([n_lo])
    static = 0.0 if hold_on_brake else ctx.dem.static[axis]
    b = sp.scan(e, ctx.hulls(axis), static, Ns, eta, 1.0, ctx.factors, ctx.gearless(e))
    if b is None:
        return {"pass": False, "reason": "no complete rating"}
    return {"pass": b["pass"], "N": r3(b["N"]), "worst_u": r3(b["worst_u"]), "worst_row": b["worst_row"], "u": {k: r3(v) for k, v in b["u"].items()},
            "voltage_v": b["voltage_v"], "N_pass": [r3(x) for x in b["N_pass"]] if b["N_pass"] else None}


def entry_of(ctx, eid):
    return next(e for e in ctx.entries if e["id"] == eid)


def cable_stage_ratio_range(e, R_joint_max):
    """Ratio range of one open cable stage: the joint pulley between the rope's bend bound and R_joint_max, the drum between the bend bound and the
    unit's own radius."""
    r_min = sp_bend_radius()
    return r_min / (e["od_mm"] / 2.0), R_joint_max / r_min


def sp_bend_radius():
    return 10 * ROPE_MM / 2.0           # packaging.yaml#/cable/bend_ratio = 10 (Marlow rope care advice), r >= 10 d / 2


# ---- the roll path through the pitch bore --------------------------------------------------------------------------------------------

def twist_path(q1_span_deg, free_length=None):
    """Two strands d apart, parallel to u1 over a free length L, one end turning with pitch. Zero twist at mid range."""
    L = TWIST_L if free_length is None else float(free_length)
    half = math.radians(q1_span_deg / 2)
    th = np.linspace(-half, half, 201)
    lateral = TWIST_D * np.abs(np.sin(th / 2))                     # each strand's end moves on a circle of radius d/2: chord d sin(th/2)
    length = np.sqrt(L ** 2 + lateral ** 2)
    dL = length - L
    fleet = np.degrees(np.arctan2(lateral, L))
    gap = TWIST_D * np.cos(th / 2) - ROPE_MM                        # clear distance between the strands at mid length
    mu = 0.15                                                       # fairlead friction [assumed], for the loss at the two guides
    loss = 1 - np.exp(-mu * 2 * np.radians(fleet))
    return {"strand_gap_mm": TWIST_D, "free_length_mm": L, "twist_each_way_deg": r3(math.degrees(half), 2),
            "common_length_change_mm_max": r3(dL.max(), 3), "differential_length_change_mm": 0.0,
            "fleet_angle_deg_max": r3(fleet.max(), 2), "strand_clear_gap_mm_min": r3(gap.min(), 2),
            "guide_friction_loss_max": r3(loss.max(), 4), "guide_mu_assumed": mu,
            "roll_error_from_pitch_deg": 0.0,
            "note": "both strands lengthen by the same amount, so pitch does not move roll; the loop needs a take-up of the common change"}


# ---- layouts -------------------------------------------------------------------------------------------------------------------------

def card_A1(ctx, s, G, F, spans):
    d = json.loads((ROOT / "data/drives/jnt.shoulder.json").read_text())
    pk = json.loads((ROOT / "data/shoulder/packaging.json").read_text())
    ball = s.sjc + ball_points(s.R_B)
    trav = travel_along(s, G, ball, -s.uc)
    units = {"pitch": entry_of(ctx, "cubemars-ak10-9-v3-kv60"), "roll_memo86": entry_of(ctx, "cubemars-ake90-8-kv35"), "roll_memo143": entry_of(ctx, "cubemars-ak60-39-v3-kv80")}
    vol = {k: r3(math.pi * (e["od_mm"] / 2) ** 2 * e["length_mm"] / 1e6, 3) for k, e in units.items()}
    s3 = {}
    for name, axis, eid, key in (("pitch AK10-9", 1, "cubemars-ak10-9-v3-kv60", "pitch_bowden"), ("roll AKE90-8", 2, "cubemars-ake90-8-kv35", "roll_bowden"),
                                 ("roll AK60-39", 2, "cubemars-ak60-39-v3-kv80", "roll_bowden")):
        N = d["summary"][key]["ratio_range"][0]
        for tag in ("nominal", "bound"):
            eta = d["summary"][key]["eta_range"][tag][0]
            s3[f"{name}, conduit {tag}"] = screen(ctx, axis, entry_of(ctx, eid), N, N, eta)
    e_p = units["pitch"]                                      # the ratio free, as every open-cable row is screened (review 2, C5)
    s3["pitch AK10-9, conduit bound, ratio free"] = screen(ctx, 1, e_p, s.R_B / (e_p["od_mm"] / 2), s.R_B / sp_bend_radius(), d["summary"]["pitch_bowden"]["eta_range"]["bound"][0])
    return {"title": "A1 baseline: chest motors by Bowden (adr-0025, memo 86, memo 143)",
            "S1_path": {"pass": False, "elements": ["actuator drum", "Bowden conduit chest to shoulder", "joint capstan"],
                        "efficiency": {k: d["summary"][k]["eta_range"] for k in ("pitch_bowden", "roll_bowden")},
                        "why": "pitch is one pull cable although its torque reverses (memo 94 decision 3, open); the drive file books the whole joint ball radius for each of the two joint capstans; roll's loop needs 283.4 N of preload against the 280 N set (drive map check preload_loop)"},
            "S2_poses": {"pass": True, "least_angle_deg": ctx.dem.least_angle, "q1_span_deg": spans[0], "q2_span_deg": spans[1]},
            "S3_loads": {"pass": all(v["pass"] for k, v in s3.items() if k != "pitch AK10-9, conduit bound"), "rows": s3},
            "S4_fall": {"pass": None, "ball_travel_to_ribs_mm": trav, "reserved_along_the_force_mm": 57.0, "reserved_along_the_member_mm": STROKE_MEMBER_MM,
                        "why": "the joint ball alone meets the ribcage wall of memo 109b before the reserved stroke: a finding against adr-0025 D7, the same for every layout"},
            "S5_room": {"pass": False, "litres_inside_ribs_per_side": {"pitch AK10-9": vol["pitch"], "roll AK60-39": vol["roll_memo143"], "roll AKE90-8": vol["roll_memo86"]},
                        "why": "memo 148 (branch claude/project-thread-3vdfsb, not merged): the shoulder pitch motors alone in the chest miss by 8.2 mm; memo 86's pitch fit margin was +0.917 mm before the ribcage and mounts",
                        "memo86_fit_margin_mm": pk.get("fits", {}).get("pitch", {}).get("margin_mm") if isinstance(pk.get("fits"), dict) else None},
            "S6_shape": {"pass": True},
            "S7_make": {"motor_types": 2, "custom_gears": 0, "outsourced": 0, "note": "eight conduits per body (memo 143); a conduit change means opening the chest"}}


def card_A2(ctx, s, G, F, spans):
    """Pitch motor in the pocket, axis parallel to u1, riding the collarbone's end; one closed cable loop to the pitch pulley."""
    rows = {}
    bend = sp_bend_radius()
    room = F.chest_fixed_outside_ribs()
    room_core = F.chest_fixed_outside_ribs(core_r=18.0)
    ball = ball_points(s.R_B)
    for eid in PITCH_UNITS:
        e = entry_of(ctx, eid)
        n_lo, n_hi = cable_stage_ratio_range(e, R_PITCH_MAX)
        load = screen(ctx, 1, e, n_lo, n_hi, ctx.cap_eta)
        load_low = screen(ctx, 1, e, n_lo, n_hi, ETA_LOW)
        m, c = best_cylinder(s, G, room, s.u1, e["od_mm"], e["length_mm"])
        m_core, c_core = best_cylinder(s, G, room_core, s.u1, e["od_mm"], e["length_mm"])
        relief = {}
        for dz in (10.0, 20.0, 30.0):
            relief[f"ribs_in_{int(dz)}mm"] = r3(best_cylinder(s, G, F.chest_fixed_outside_ribs(relief=dz), s.u1, e["od_mm"], e["length_mm"])[0], 1)
        relief["no_ribs_at_all"] = r3(best_cylinder(s, G, F.chest_fixed_outside_ribs(cage=False), s.u1, e["od_mm"], e["length_mm"])[0], 1)
        pod = np.vstack([s.sjc + ball, s.cylinder_points(c, s.u1, e["od_mm"] / 2, e["length_mm"], step=4.0)])
        trav = travel_along(s, G, pod, -s.uc)
        mount_n = e["mass_g"] / 1000.0 * FALL_V ** 2 / (2 * FALL_STOP_MM / 1000.0)
        rows[eid] = {"od_mm": e["od_mm"], "length_mm": e["length_mm"], "mass_g": e["mass_g"], "ratio_range_one_cable_stage": [r3(n_lo, 2), r3(n_hi, 2)],
                     "S3_loads": load, "S3_loads_at_eta_0p70": {"pass": load_low["pass"], "worst_u": load_low.get("worst_u")},
                     "S5_margin_mm_joint_ball_kept": fit_mm(m), "centre_mm": np.round(c, 1).tolist(), "centre_from_sjc_mm": r3(np.linalg.norm(c - s.sjc), 1),
                     "S5_margin_mm_only_18mm_core_kept": fit_mm(m_core), "S5_margin_mm_if": relief,
                     "S4_pod_travel_to_ribs_mm": trav, "S4_mount_force_N_in_a_fall": r3(mount_n, 0)}
    passing = [k for k, v in rows.items() if v["S3_loads"]["pass"]]
    best = max(passing, key=lambda k: -1e9 if rows[k]["S5_margin_mm_joint_ball_kept"] is None else rows[k]["S5_margin_mm_joint_ball_kept"]) if passing else None
    loop = {"elements": ["motor drum (radius >= %.1f mm)" % bend, "closed cable loop, two strands, fixed centres on one bracket", "pitch pulley on u1 (radius <= %.0f mm)" % R_PITCH_MAX],
            "length_change_over_range_mm": 0.0, "guides": 0, "efficiency": ctx.cap_eta, "wrap_on_pitch_pulley_deg": r3(spans[0] + 40.0, 1),
            "note": "both pulleys sit on the same bracket with parallel axes, so the loop's length does not depend on any joint angle; the wrap needed is the q1 span plus 20 deg of anchor at each end, under 360"}
    return {"title": "A2 pitch motor in the shoulder pocket (Joe 1)", "units": rows, "best_passing_unit": best,
            "S1_path": {"pass": True, **loop},
            "S2_poses": {"pass": True, "least_angle_deg": ctx.dem.least_angle, "q1_span_deg": spans[0], "loop_covers_deg": 320.0},
            "S3_loads": {"pass": bool(passing), "passing_units": passing},
            "S4_fall": {"pass": False if best is None else bool((rows[best]["S4_pod_travel_to_ribs_mm"] or 0) >= 45.0),
                        "best_unit_travel_mm": None if best is None else rows[best]["S4_pod_travel_to_ribs_mm"], "baseline_ball_travel_mm": 45.0},
            "S5_room": {"pass": False if best is None else bool(rows[best]["S5_margin_mm_joint_ball_kept"] >= 0), "best_margin_mm": None if best is None else rows[best]["S5_margin_mm_joint_ball_kept"]},
            "S6_shape": {"pass": True, "note": "the skin less 5 mm is one of the limits in S5; nothing is placed outside it"},
            "S7_make": {"motor_types": 1, "custom_gears": 0, "outsourced": 0, "note": "two pulleys and one bracket to mill; cable change from the armpit side"}}


def screw_unit(e, r_roll, lead, spans):
    stroke = r_roll * math.radians(spans[1])
    length = e["length_mm"] + HOUSING_END_MM + stroke + STROKE_SPARE_MM + NUT_MM + SCREW_END_MM
    return {"stroke_mm": r3(stroke, 1), "length_mm": r3(length, 1), "tube_od_mm": r3(e["od_mm"] + 2 * HOUSING_WALL_MM, 1), "N": 2 * math.pi * r_roll / lead}


def card_A3(ctx, s, G, F, spans):
    """Roll: a screw in the collarbone's moving half; the nut pulls a cable pair through the pitch hub."""
    tw = twist_path(spans[0])
    idlers = 3                                               # per strand: one onto u1, one onto the roll pulley, and the return strand's turn at the screw's end
    eta = ETA_SCREW * ETA_IDLER ** idlers * (1 - tw["guide_friction_loss_max"])
    s_lat = s.L_clav - s.R_B                                 # the member's station at the joint ball's inner face
    room_len = s_lat - STROKE_MEMBER_MM - S_PIVOT_KEEP                   # the longest rider that still leaves the reserved stroke before the sternal pivot
    rows, best = {}, None
    for eid in SCREW_MOTORS:
        e = entry_of(ctx, eid)
        for lead in LEADS_MM:
            u = screw_unit(e, R_ROLL_MAX, lead, spans)
            for brake in (False, True):
                r = screen(ctx, 2, e, u["N"], u["N"], eta, hold_on_brake=brake)
                key = f"{eid} lead {lead:g} mm" + (" hold on a brake" if brake else "")
                peak_n = ctx.hulls(2)["loaded"].t_max * ctx.factors["envelope"] / (R_ROLL_MAX / 1000.0)
                rows[key] = {"S3": r, **{k: v for k, v in u.items() if k != "N"}, "ratio": r3(u["N"], 2), "nut_force_peak_N_factored": r3(peak_n, 0),
                             "nut_force_hold_N": r3(ctx.dem.static[2] / (R_ROLL_MAX / 1000.0), 0), "fits_length": bool(u["length_mm"] <= room_len),
                             "over_length_mm": r3(u["length_mm"] - room_len, 1), "brake": brake}
                if r["pass"] and (best is None or (rows[key]["tube_od_mm"], rows[key]["length_mm"]) < (rows[best]["tube_od_mm"], rows[best]["length_mm"])) and not brake:
                    best = key
    best_brake = None
    for k, v in rows.items():
        if v["brake"] and v["S3"]["pass"] and (best_brake is None or (v["tube_od_mm"], v["length_mm"]) < (rows[best_brake]["tube_od_mm"], rows[best_brake]["length_mm"])):
            best_brake = k
    # room and fall of the rider tube, coaxial with the collarbone line
    fit = {}
    for key in (best, best_brake):
        if key is None:
            continue
        v = rows[key]
        rt, L = v["tube_od_mm"] / 2, v["length_mm"]
        centre = s.pivot + (s_lat - L / 2) * s.uc
        pts = s.cylinder_points(centre, s.uc, rt, L, step=3.0)
        wall = G.sample(G.f["wall"], pts)
        skin = G.sample(np.maximum(G.f["thorax"], G.f["ball"]), pts)       # the tube's outer end lies in the joint ball, which is room (bound S)
        spine = G.sample(G.f["spine"], pts)
        out = wall > 0
        sweep = G.sample(F.sweep, pts)
        medial_end = s_lat - L
        travel_tube = medial_end - S_PIVOT_KEEP
        ball_trav = travel_along(s, G, s.sjc + ball_points(s.R_B), -s.uc)
        A = math.pi * rt ** 2
        inside_len = float((G.sample(G.f["wall"], s.pivot + np.linspace(medial_end, s_lat, 200)[:, None] * s.uc) < 0).mean() * L)
        fit[key] = {"tube_od_mm": v["tube_od_mm"], "length_mm": L, "medial_end_station_mm": r3(medial_end, 1),
                    "S5_spine_margin_mm": r3(spine.min(), 1),
                    "S5_arm_sweep_margin_mm": r3(sweep.min(), 1), "length_inside_ribs_mm": r3(inside_len, 1), "litres_inside_ribs_at_rest": r3(A * inside_len / 1e6, 3),
                    "litres_sleeve_inside_ribs_for_stroke": r3(A * min(57.0, max(travel_tube, 0)) / 1e6, 3), "window_in_ribs_mm": r3(v["tube_od_mm"] + 4, 0),
                    "S4_tube_travel_to_pivot_mm": r3(travel_tube, 1), "S4_ball_travel_to_ribs_mm": ball_trav,
                    "S4_travel_mm": r3(min(travel_tube, ball_trav if ball_trav is not None else 1e9), 1)}
    lead_fit = fit.get(best) or fit.get(best_brake)
    return {"title": "A3 roll screw in the collarbone's moving half, cable pair through the pitch hub (Joe 2)",
            "S1_path": {"pass": True, "elements": ["frameless motor on the screw", "ball screw and nut (stroke %.1f mm at a %.0f mm roll pulley)" % (R_ROLL_MAX * math.radians(spans[1]), R_ROLL_MAX),
                                                   "two strands along the member", "idler turning %.1f deg onto u1" % math.degrees(math.acos(abs(float(s.uc @ s.u1)))),
                                                   "pair through the hollow pitch hub (twist only)", "idler pair on the pitch stage turning 90 deg", "roll pulley at the joint",
                                                   "return strand: 180 deg idler at the screw's far end"],
                        "twist": tw, "idlers_per_strand": idlers, "efficiency": r3(eta, 3),
                        "efficiency_note": "screw %.2f x idlers %.2f^%d x guides at full twist; the screw and idler figures are assumed, so S3 is also run at %.2f" % (ETA_SCREW, ETA_IDLER, idlers, ETA_LOW)},
            "S2_poses": {"pass": True, "least_angle_deg": ctx.dem.least_angle, "q2_span_deg": spans[1], "screw_stroke_mm": r3(R_ROLL_MAX * math.radians(spans[1]), 1),
                         "twist_each_way_deg": tw["twist_each_way_deg"]},
            "S3_loads": {"pass": best is not None, "smallest_passing_motor_holds": best, "smallest_passing_hold_on_brake": best_brake,
                         "rows_passing": {k: {"worst_u": v["S3"]["worst_u"], "worst_row": v["S3"]["worst_row"], "tube_od_mm": v["tube_od_mm"], "length_mm": v["length_mm"],
                                              "over_length_mm": v["over_length_mm"]} for k, v in rows.items() if v["S3"]["pass"]},
                         "n_rows": len(rows), "longest_rider_that_keeps_the_60_mm_member_stroke_mm": r3(room_len, 1)},
            "S4_fall": {"pass": None if lead_fit is None else bool(lead_fit["S4_travel_mm"] >= 45.0), "by_unit": fit},
            "S5_room": {"pass": None if lead_fit is None else bool(lead_fit["S5_arm_sweep_margin_mm"] >= 0 and lead_fit["S5_spine_margin_mm"] >= 0), "by_unit": fit},
            "S6_shape": {"pass": True},
            "S7_make": {"motor_types": 1, "custom_gears": 0, "outsourced": 0,
                        "note": "frameless motor needs a housing Joe bores to the maker's fit; one bought screw and nut; six idlers per side; the tube slides in a sleeve, so the cable is reached by pulling the member"},
            "all_rows": rows}


def card_A4(ctx, s, G, F, spans):
    """Both motors chest-fixed inside the ribs near the collarbone's medial half; open cables along the member. Fall stroke untouched."""
    inside = F.inside_ribs()
    ko = sp.KeepOut(s.pivot, s.sjc, s.R_B, 26.72 / 2, math.radians(15.3), 60.0)          # adr-0025 D8(b)'s swept reservation, memo 143's member radius
    kf = ko.sdf(G.P).reshape(G.shape).astype(np.float32)
    room = np.minimum(inside, kf)
    out, placed = {}, []
    choices = {"pitch": ("cubemars-ake80-8-kv30", 1, R_PITCH_MAX), "roll": ("cubemars-ake80-8-kv30", 2, R_ROLL_MAX)}
    for name, (eid, axis, Rj) in choices.items():
        e = entry_of(ctx, eid)
        n_lo, n_hi = cable_stage_ratio_range(e, Rj)
        eta = ctx.cap_eta * ETA_IDLER ** (2 if name == "pitch" else 3)
        load = screen(ctx, axis, e, n_lo, n_hi, eta)
        Fr = room.copy()
        for c0, ax0, od0, L0 in placed:                                             # keep clear of the unit already placed (its bounding sphere)
            Fr = np.minimum(Fr, (np.linalg.norm(G.P - c0, axis=1) - math.hypot(od0 / 2 + MOUNT_R, L0 / 2 + MOUNT_END / 2)).reshape(G.shape))
        bestm = (-1e9, None, None)
        for an, ax in (("u1", s.u1), ("collarbone", s.uc), ("x", [1, 0, 0]), ("y", [0, 1, 0]), ("z", [0, 0, 1])):
            m, c = best_cylinder(s, G, Fr, np.asarray(ax, float), e["od_mm"], e["length_mm"], reach=170.0)
            if m > bestm[0]:
                bestm = (m, c, an)
        ax = {"u1": s.u1, "collarbone": s.uc, "x": np.array([1.0, 0, 0]), "y": np.array([0, 1.0, 0]), "z": np.array([0, 0, 1.0])}[bestm[2]]
        placed.append((bestm[1], ax, e["od_mm"], e["length_mm"]))
        out[name] = {"unit": eid, "S3_loads": load, "S5_margin_mm": r3(bestm[0], 1), "axis": bestm[2], "centre_mm": np.round(bestm[1], 1).tolist(),
                     "centre_from_sjc_mm": r3(np.linalg.norm(bestm[1] - s.sjc), 1), "litres_inside_ribs": r3(math.pi * (e["od_mm"] / 2) ** 2 * e["length_mm"] / 1e6, 3),
                     "ratio_range": [r3(n_lo, 2), r3(n_hi, 2)], "efficiency": r3(eta, 3)}
    return {"title": "A4 both motors chest-fixed inside the ribs by the collarbone, open cables along the member (Daedalus)", "units": out,
            "S1_path": {"pass": False, "why": "the two units' places are found by a local fit only; the idler positions between each drum and the joint follow from a place that the rest of the chest has not agreed, so the path is drawn, not worked out",
                        "twist": twist_path(spans[0])},
            "S2_poses": {"pass": True, "least_angle_deg": ctx.dem.least_angle},
            "S3_loads": {"pass": all(v["S3_loads"]["pass"] for v in out.values())},
            "S4_fall": {"pass": True, "note": "nothing rides with the joint; the cables go slack as the member strokes; travel is the baseline's"},
            "S5_room": {"pass": all(v["S5_margin_mm"] >= 0 for v in out.values()), "litres_inside_ribs_per_side": r3(sum(v["litres_inside_ribs"] for v in out.values()), 3),
                        "note": "margins are against the ribs, the spine column and the fall reservation only; no other chest tenant is placed (whole-body placement is on hold)"},
            "S6_shape": {"pass": True},
            "S7_make": {"motor_types": 1, "custom_gears": 0, "outsourced": 0}}


def card_A5(ctx, s, spans):
    """Roll as a linear actuator in the upper arm: the length ledger, in series and centred (Joe, 2026-12-15)."""
    y = json.loads((ROOT / "data/shoulder/yaw_room.json").read_text())
    boxes = {float(b["D_mm"]): b["overall"]["length_mm"] for b in y["a2"]["baseline"]}
    Ds = sorted(boxes)

    def box_len(D):
        k = min(Ds, key=lambda d: abs(d - D))
        return boxes[k] if abs(k - D) <= 1.0 else None
    e = entry_of(ctx, "cubemars-ri50-kv100")
    roll = screw_unit(e, R_ROLL_MAX, 2.0, spans)
    yaw_len, bearing, elbow_lo, elbow_hi = 94.0, 10.0, 100.0, 130.0
    need_lo = roll["length_mm"] + bearing + yaw_len + elbow_lo
    need_hi = roll["length_mm"] + bearing + yaw_len + elbow_hi
    rows = {}
    for grow in (0.0, 10.0, 20.0):
        # an arm wider by `grow` on the diameter gives a box of diameter D the length today's D - grow box has (the elbow keep-out taken as unchanged)
        rows[f"+{int(grow)} mm"] = {"coaxial_length_mm_for_44mm_parts": box_len(44.0 - grow), "coaxial_length_mm_for_58mm_roll_tube": box_len(roll["tube_od_mm"] - grow),
                                    "largest_box_diameter_listed_mm": max(Ds) + grow}
    return {"title": "A5 roll as a linear actuator in the upper arm (Joe 3): ledger only",
            "ledger_mm": {"roll_screw_unit": roll["length_mm"], "roll_tube_od": roll["tube_od_mm"], "yaw_unit_with_brake_memo86": yaw_len, "yaw_bearing_memo143": bearing,
                          "elbow_drive_estimate_2026_12_15": [elbow_lo, elbow_hi], "in_series_total": [r3(need_lo, 1), r3(need_hi, 1)],
                          "upper_arm_length_sheet": 255.0, "sjc_to_elbow_envelope": y["values"]["length_mm"]},
            "by_arm_diameter": rows,
            "what_blocked_it": "length first, and diameter too (the 58 mm roll tube has no coaxial room in today's arm): the coaxial room is about 100 mm long (from 44 mm below the joint to the elbow's flexion keep-out), against %.0f to %.0f mm in series (the elbow figure is an estimate); without the elbow the roll, bearing and yaw units are still %.0f mm" % (need_lo, need_hi, roll["length_mm"] + bearing + yaw_len),
            "what_changed": "nothing that helps: open cables shrink the roll motor to a 54 mm frameless unit, but its screw unit is %.0f mm long and %.0f mm across, wider than the 44 mm box" % (roll["length_mm"], roll["tube_od_mm"]),
            "S5_room": {"pass": False}, "S1_path": {"pass": True, "note": "nut to a pulley on the pitch stage: one cable pair, no axis crossed"}}


def main():
    import sys
    import time
    t0 = time.time()

    def tick(what):
        print(f"[{time.time() - t0:6.0f} s] {what}", file=sys.stderr, flush=True)
    ctx = sp.Context(ROOT)
    s = Shoulder()
    G = Grid(s)
    tick("grid")
    F = Fields(s, G)
    tick("fields")
    ax = json.loads((ROOT / "data/shoulder/axis_search.json").read_text())["basins"][1]["spans"]
    spans = (ax["q1_span_deg"], ax["q2_span_deg"])
    out = {"constants": {k: v for k, v in globals().items() if k.isupper() and isinstance(v, (int, float, list))},
           "rope_bend_radius_mm": sp_bend_radius(), "spans_deg": {"q1": spans[0], "q2": spans[1]}}
    for k, fn in (("A1", card_A1), ("A2", card_A2), ("A3", card_A3), ("A4", card_A4)):
        out[k] = fn(ctx, s, G, F, spans)
        tick(k)
    out["A5"] = card_A5(ctx, s, spans)
    OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=float) + "\n")
    for k in ("A1", "A2", "A3", "A4", "A5"):
        c = out[k]
        print(k, c["title"])
        for row in ("S1_path", "S2_poses", "S3_loads", "S4_fall", "S5_room", "S6_shape"):
            if row in c:
                print("   ", row, c[row].get("pass"))


if __name__ == "__main__":
    main()
