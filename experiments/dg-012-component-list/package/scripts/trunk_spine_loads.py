"""Spine drive load basis at each shaft (memo 137's shafts, record 0049's cases). Writes data/trials/trunk_spine_*.npz,
data/load_basis/trunk.yaml and data/derived/trunk_spine_loads.json.
Run from the repo root: python experiments/dg-012-component-list/package/scripts/trunk_spine_loads.py

Factors. Memo 137's "rated" torque = its load case x 1.5 (vendor/dg-008-spine-drive/data/constants.json#load_factor, taken from adr-0009 D4's balance envelope) solved at
the worst-case pivot friction (mu 0.22). margins.py multiplies by the same 1.5. So the demand written here is rated / 1.5: the envelope and
peak rows then see exactly memo 137's rated number and the factor enters once. The unfactored load at worst-case friction (a little
higher, because the preload's friction does not scale with the load) enters the tail row only, as a rare case, factor 1.0.

Trajectories (mine, a reconstruction; memo 137 gives peaks only). Record 0049's moves are minimum-jerk; the static moment is interpolated
between the record's holds, the inertia part is proportional to the angular acceleration and set so that the move's peak equals the
record's. Shaft torque: raising = hold + friction, lowering = hold - friction, friction from memo 137's own solution as a line in the
moment. Then one scale so that the governing return peaks at rated / 1.5.
"""
import json, math
from pathlib import Path
import numpy as np
import yaml

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
V = PKG / "vendor/dg-008-spine-drive/data"
LOADS, IFACE = json.loads((V / "loads.json").read_text()), json.loads((V / "interface.json").read_text())
ART = json.loads((REPO / "sim/benchmarks/spine_articulation.json").read_text())
A1 = IFACE["modules"]["A1"]
assert json.loads((V / "constants.json").read_text())["load_factor"]["value"] == 1.5      # the 1.5 divided out below is memo 137's own factor
DT = 0.01


def minjerk(T):
    s = np.arange(0, T + DT / 2, DT) / T
    return 10 * s**3 - 15 * s**4 + 6 * s**5, (30 * s**2 - 60 * s**3 + 30 * s**4) / T, (60 * s - 180 * s**2 + 120 * s**3) / T**2


def friction_line(axis, r_mm, arms=None):
    """Shaft hold torque -> shaft friction torque (N m) at the nominal mu, a straight line through memo 137's solved rows."""
    x, y = [], []
    for r in LOADS["rows"]:
        d = r["side"] if axis == "side" else r["fe"]
        if r["twisted"] or r["kind"] == "walk" or (axis == "fe" and r["fe_axis"] != "fe_flexing"): continue
        h, m = d["x1"]["hold"]["F_n"] * r_mm / 1e3, d["x1"]["move_nominal"]["F_n"] * r_mm / 1e3
        if h > 0.25 * (66.9 if axis == "side" else 125): x.append(h); y.append(m - h)
    k = np.polyfit(x, y, 1)
    return k, float(np.max(np.abs(np.polyval(k, x) - y)))


def holds(arms, axis):
    if axis == "fe":
        p = sorted((c["theta_deg"], -c["torque_nm"]["lsj_fe"]) for c in ART["static"]["cases"] if c["arms"] == arms and c["lat_deg"] == 0 and c["ax_deg"] == 0 and c["theta_deg"] >= 0)
        return np.array(p).T
    p = sorted((c["lat_deg"], abs(c["torque_nm"]["lsj_lat"])) for c in ART["static"]["cases"] if c["arms"] == arms and c["theta_deg"] == 0 and c["ax_deg"] == 0 and c["lat_deg"] >= 0)
    return np.array(p).T


def move(axis, arms, T, peak, full_deg, w_shaft_peak, lever_scale, fric):
    """Out and back. Returns torque (positive = drive lifts), speed at the shaft (positive = lifting)."""
    ang, mom = holds(arms, axis)
    s, sd, sdd = minjerk(T)
    if axis == "fe":
        stat = np.interp(s * full_deg, ang, mom)
    else:   # only 0 and 36.3 deg are in the record: gravity moment goes with the sine between them
        stat = mom[0] + (mom[-1] - mom[0]) * np.sin(np.radians(s * full_deg)) / math.sin(math.radians(full_deg))
    if peak is None:
        k = 0.0
    else:       # leaning out, the end of the move decelerates: the drive carries static - k * acc
        lo, hi = 0.0, 100.0
        for _ in range(60):
            k = (lo + hi) / 2
            if np.max(stat - k * sdd) < peak: lo = k
            else: hi = k
    m_out, w = (stat - k * sdd) * lever_scale, sd / sd.max() * w_shaft_peak
    f = np.maximum(np.polyval(fric, np.maximum(m_out, 0)), 0)
    lower_t, lower_w = m_out - f, -w
    raise_t, raise_w = (m_out + f)[::-1], w[::-1]     # the return is the mirror in time
    return np.concatenate([lower_t, raise_t]), np.concatenate([lower_w, raise_w]), k


def save(name, trials, scale=1.0):
    n = max(len(t) for t, _ in trials)
    T, W = np.full((len(trials), n), np.nan), np.full((len(trials), n), np.nan)
    for i, (t, w) in enumerate(trials): T[i, :len(t)], W[i, :len(w)] = t * scale, w
    np.savez_compressed(PKG / f"data/trials/{name}.npz", torque=T, speed=W, dt=DT)
    return f"data/trials/{name}.npz"


def main():
    out, basis = {}, {}
    # ---------------------------------------------------------------- forward-back
    q = A1["fe"]["torque_nm"]; r = A1["fe"]["sector_radius_back_mm"]
    kf, res = friction_line("fe", r)
    ws = A1["fe"]["shaft_speed_rad_s"]
    calm = move("fe", "reach", 2.0, 142.693, 90.0, ws / 2, 1.0, kf)
    brisk = move("fe", "hang", 1.0, 128.325, 90.0, ws, 1.0, kf)
    d = q["x1_5_move_bound"] / 1.5
    sc = d / calm[0].max()
    f1 = save("trunk_spine_fe_moves", [calm[:2], brisk[:2]], sc)
    f2 = save("trunk_spine_fe_bound", [calm[:2], brisk[:2]], q["x1_move_bound"] / calm[0].max())
    out["fe"] = dict(demand=round(d, 2), rated=round(q["x1_5_move_bound"], 1), bound_x1=round(q["x1_move_bound"], 1), scale=round(sc, 4), friction_fit_residual_nm=round(res, 2),
                     brisk_peak=round(float(brisk[0].max() * sc), 1), torque_at_peak_speed=round(float(brisk[0][np.argmax(brisk[1])] * sc), 1),
                     peak_power_w=round(float(max((calm[0] * calm[1]).max(), (brisk[0] * brisk[1]).max()) * sc), 1))
    hold = max(x["fe"]["x1"]["hold"]["F_n"] for x in LOADS["rows"] if x["kind"] == "hold" and x["sizing"]) * r / 1e3
    out["fe"]["hold"] = round(hold, 1)
    S = "vendor/dg-008-spine-drive/data/{loads,interface}.json (memo 137, unreviewed), cases of record 0049; scripts/trunk_spine_loads.py"
    basis["jnt.spine.fe"] = {"class": "balance", "cases": [
        {"name": "bend-moves", "recurrence": "recurring", "continuous": True, "trials": f1, "source": S + ": payload bend 2 s and brisk bend 1 s, out and back; peak = 252.8 / 1.5"},
        {"name": "payload-bend-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(hold, 1), "speed": 0.0, "note": "leaning 90 deg, 1 kg in each hand, no friction credit"}], "rms_torque": round(hold, 1), "source": S + "; record 0049 D2: a hold is a continuous case, so its RMS is its value"},
        {"name": "back-bend", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(A1["fe"]["torque_back_bend_nm"]["x1_5_move_bound"] / 1.5, 1), "speed": round(1.309 / 2.287 * ws, 2), "note": "peak torque and peak speed put together: conservative"}], "rms_torque": None, "source": S},
        {"name": "walk-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(A1["fe"]["walk_hold_torque_nm"]["p95"], 1), "speed": 0.0, "note": "p95 stride peak at 1.4 m/s, spine locked"}], "rms_torque": None, "source": S + ". RMS not in the repo; it cannot exceed the peak, which is below the payload hold"},
        {"name": "worst-friction", "recurrence": "rare", "continuous": False, "trials": f2, "source": S + ": unfactored, mu 0.22 (178.5 N m); tail row only"}]}
    # ---------------------------------------------------------------- side
    q = A1["side"]["torque_nm"]; r = 33.35
    ks, res = friction_line("side", r)
    hold = max(x["side"]["x1"]["hold"]["F_n"] for x in LOADS["rows"] if x["kind"] == "hold" and x["sizing"]) * r / 1e3
    ws = A1["side"]["shaft_speed_rad_s"]
    lever = hold / 65.7                                                     # shaft hold torque per L5/S1 side moment (governing level's share)
    calm = move("side", "side", 2.0, None, 36.3, ws / 2, lever, ks)
    calm2 = move("side", "reach", 2.0, 62.822, 36.3, ws / 2, lever, ks)
    brisk = move("side", "hang", 1.0, 60.075, 36.3, ws, lever, ks)
    d = q["x1_5_move_bound"] / 1.5
    sc = d / calm[0].max()
    f1 = save("trunk_spine_lat_moves", [calm[:2], calm2[:2], brisk[:2]], sc)
    f2 = save("trunk_spine_lat_bound", [calm[:2], calm2[:2], brisk[:2]], q["x1_move_bound"] / calm[0].max())
    out["lat"] = dict(demand=round(d, 2), rated=round(q["x1_5_move_bound"], 1), bound_x1=round(q["x1_move_bound"], 1), scale=round(sc, 4), friction_fit_residual_nm=round(res, 2), hold=round(hold, 1),
                      brisk_peak=round(float(brisk[0].max() * sc), 1), torque_at_peak_speed=round(float(brisk[0][np.argmax(brisk[1])] * sc), 1), peak_power_w=round(float((brisk[0] * brisk[1]).max() * sc), 1))
    basis["jnt.spine.lat"] = {"class": "balance", "cases": [
        {"name": "side-moves", "recurrence": "recurring", "continuous": True, "trials": f1, "source": S + ": arm-out return, payload bend 2 s, brisk bend 1 s; peak = 178.8 / 1.5"},
        {"name": "arm-out-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(hold, 1), "speed": 0.0, "note": "36.3 deg, one arm out with 1 kg"}], "rms_torque": round(hold, 1), "source": S},
        {"name": "walk-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(A1["side"]["walk_hold_torque_nm"]["p95"], 1), "speed": 0.0, "note": "p95 stride peak at 1.4 m/s"}], "rms_torque": None, "source": S + ". RMS not in the repo; below the hold"},
        {"name": "worst-friction", "recurrence": "rare", "continuous": False, "trials": f2, "source": S + ": unfactored, mu 0.22 (135.9 N m); tail row only"}]}
    # ---------------------------------------------------------------- twist: single points are enough, put together conservatively
    t = IFACE["twist"]; d = t["rated_nm"] / 1.5
    out["twist"] = dict(demand=round(d, 2), rated=round(t["rated_nm"], 1), sizing_x1=round(t["torque_nm"]["sizing_x1"], 1), speed=round(t["speed_rad_s"], 2))
    basis["jnt.spine.twist"] = {"class": "balance", "cases": [
        {"name": "corner-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(d, 2), "speed": 0.0, "note": "memo 137 rates the shaft on this combined corner; record 0049 calls corners a check, its own sizing number is 25.5"}], "rms_torque": round(d, 2), "source": S},
        {"name": "moves", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(t["torque_nm"]["sizing_x1"], 2), "speed": round(t["speed_rad_s"], 3), "note": "largest move torque and largest speed put together: they never coincide (9.2 N m at peak speed)"}], "rms_torque": None, "source": S},
        {"name": "walk-hold", "recurrence": "recurring", "continuous": True, "rows": [{"torque": round(t["torque_nm"]["walk_bound_p95"], 2), "speed": 0.0, "note": "memo 137 C8, an estimate with two terms left out"}], "rms_torque": None, "source": S}]}
    (PKG / "data/load_basis").mkdir(exist_ok=True, parents=True)
    (PKG / "data/load_basis/trunk.yaml").write_text("# Written by scripts/trunk_spine_loads.py; do not edit. Torque in N m and speed in rad/s at memo 137's drive shafts. Unfactored: margins.py applies adr-0009 D4.\n"
        "# depends_unreviewed: memo 137. All three shafts carry the lumbosacral joint's class, balance (adr-0009 D4).\n" + yaml.safe_dump(basis, sort_keys=False, width=200))
    (PKG / "data/derived").mkdir(exist_ok=True, parents=True)
    (PKG / "data/derived/trunk_spine_loads.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
