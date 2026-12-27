"""Memo 164, hollow joint: what two (or four) roll ropes do when they run up the middle of the pitch shaft and turn with it. Writes data/cables.json.

Two rope strands sit `d` apart, parallel to the pitch axis, held at each end by a guide, one end turning with pitch: +-116.5 deg from the middle of its
range. Exact chord geometry, then checked by brute force (the shortest string between the turned ends, wrapped on nothing). The rope must also get
from the middle out to the roll wheel: `depth` is that stack along the pitch axis."""
import json
import math

import numpy as np
from scipy.optimize import brentq

from frame import HERE, Axes
from load import load

D = load(); s = D["room"].s; ax = Axes(s); G = D["room"].G; F = D["room"].F
q1 = np.degrees(D["q"][0]); q1 = np.where(q1 < -120, q1 + 360, q1); LO, HI = float(q1.min()), float(q1.max())   # the range runs through 180
SPAN = HI - LO
R_B = s.R_B
ROPES = {1.5: (2.30, "Kanirope Dyneema Pro SK78, 230 daN"), 2.0: (4.02, "Kanirope 410 daN"), 2.5: (8.2, "Marlow D12 DM20, spliced (repo)")}
STRAIN_AT_BREAK = 0.035                                 # Dyneema fibre, typical [assumed]; braid is softer, so the pull change below is an upper bound


def strands(d, L, rope, half):
    t = np.radians(np.linspace(-half, half, 401))
    lateral = 2 * (d / 2) * np.abs(np.sin(t / 2))
    dl = np.hypot(L, lateral) - L
    gap = d * np.cos(t / 2) - rope                       # at half length the two strands come nearest: both move toward the middle
    return {"longer_mm": round(float(dl.max()), 2), "leaves_guide_at_deg": round(float(np.degrees(np.arctan2(lateral, L)).max()), 1), "least_gap_between_ropes_mm": round(float(gap.min()), 2)}


def strands_by_points(d, L, half, n=400):
    """Second way: put both strands down as point lists and measure them."""
    out_len, out_gap = 0.0, 1e9
    for t in np.radians(np.linspace(-half, half, 41)):
        z = np.linspace(0, 1, n)[:, None]
        A = [np.array([k * d / 2, 0, 0]) for k in (1, -1)]
        B = [np.array([k * d / 2 * math.cos(t), k * d / 2 * math.sin(t), L]) for k in (1, -1)]
        P = [a + z * (b - a) for a, b in zip(A, B)]
        out_len = max(out_len, float(np.linalg.norm(np.diff(P[0], axis=0), axis=1).sum()) - L)
        out_gap = min(out_gap, float(np.sqrt(((P[0][:, None] - P[1][None]) ** 2).sum(2)).min()))
    return round(out_len, 2), round(out_gap, 2)


def turn_depth(r, rho, d, rope):
    """Least distance below the joint's centre at which both strands are parallel and d apart, when each goes round one idler (radius rho) onto the
    roll wheel (radius r). The idler must clear the wheel."""
    best = None
    for phi in np.radians(np.arange(15, 91, 1.0)):
        a = d / 2 + rho * (1 - math.cos(phi))
        h = (r - a * math.cos(phi)) / math.sin(phi) + rho * math.sin(phi)
        if math.hypot(d / 2 + rho, h) < r + rho + rope or h - rho * math.sin(phi) < 0:
            continue
        if best is None or h < best[0]:
            best = (h, math.degrees(phi))
    return best


def main():
    half = SPAN / 2
    out = {"pitch_range_deg": [round(LO, 1), round(HI, 1)], "span_deg": round(SPAN, 1), "each_way_deg": round(half, 1), "joint_ball_radius_mm": R_B, "strands": [], "stack": []}
    for rope in ROPES:
        for d in (4.0, 8.0):
            if d <= rope:
                continue
            for L in (15.0, 25.0, 45.0, 90.0):
                r = strands(d, L, rope, half)
                l2, g2 = strands_by_points(d, L, half)
                k = ROPES[rope][0] * 1e3 / STRAIN_AT_BREAK
                out["strands"].append({"rope_mm": rope, "apart_mm": d, "free_length_mm": L, **r, "check_longer_mm": l2, "check_gap_mm": round(g2 - rope, 2), "pull_change_N_if_300mm_rope_and_no_spring": round(k * r["longer_mm"] / 300)})
    for rope, r, L in ((1.5, 23.0, None), (1.5, 15.0, None), (2.5, 23.0, None)):
        rho, d = 5 * rope, 2 * rope + 1.0
        turn = turn_depth(r, rho, d, rope)
        lat = d * math.sin(math.radians(half / 2))
        for lean in (10.0, 20.0):
            free = lat / math.tan(math.radians(lean))
            out["stack"].append({"rope_mm": rope, "roll_wheel_radius_mm": r, "ratio": round(r / rho, 2), "idler_radius_mm": rho, "turn_onto_wheel_mm": round(turn[0], 1), "rope_lean_limit_deg": lean, "twist_length_mm": round(free, 1),
                                 "turn_to_the_chest_mm": rho + rope, "needed_mm": round(turn[0] + free + rho + rope, 1), "have_mm": round(R_B, 1)})
    # going straight on past the ball instead: which arm directions does a rope tunnel along the lower end of the pitch axis cost?
    D0 = D["D"]; ang = np.degrees(np.arccos(np.clip(D0 @ -s.u1, -1, 1)))
    f = lambda th, r: R_B * math.tan(th) - 22.0 - r
    out["tunnel"] = {"hanging_arm_from_the_lower_end_deg": round(float(np.degrees(np.arccos(np.array([0, 0, -1.0]) @ -s.u1))), 1), "rows": []}
    for r in (4.0, 6.0, 10.0):
        th = math.degrees(brentq(lambda x: f(x, r), 0.1, 1.5))
        out["tunnel"]["rows"].append({"tunnel_radius_mm": r, "arm_must_stay_deg_from_axis": round(th, 1), "share_of_required_directions_lost": round(float((ang < th).mean()), 3)})
    # two crossed wheels in one ball: roll about the centre, the pitch wheel just past its rim. 1 mm rim on each, 1 mm between them. Nothing else counted
    out["two_wheels"] = []
    for name, rope, rp, rr, w in (("both 3:1, 1.5 mm rope", 1.5, 23.0, 23.0, 10.0), ("pitch 3:1, roll 2:1, 1.5 mm rope", 1.5, 23.0, 15.0, 10.0), ("pitch 3:1, roll 2.2:1, 1 mm rope", 1.0, 15.0, 11.0, 8.0)):
        out["two_wheels"].append({"case": name, "pitch_wheel_radius_mm": rp, "roll_wheel_radius_mm": rr, "joint_needed_across_mm": round(2 * math.hypot(rr + 2 + w, rp + 1), 1), "joint_today_across_mm": round(2 * R_B, 1)})
    (HERE / "data/cables.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "strands"}, indent=0))
    for r in out["strands"]:
        print(r)


main()
