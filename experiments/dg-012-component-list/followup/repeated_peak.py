"""AKH70-48: an estimate (not a rating) of the torque it can repeat on the spine bends, and both bends redone under each assumption.
Run from anywhere: python experiments/dg-012-component-list/followup/repeated_peak.py   -> repeated_peak.json
Asked by Joe 2026-12-23. Not refereed. [A] marks an assumption of mine."""
import json, math
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
PKG = HERE.parent / "package"
T_CONT, T_PK, N_R, N_0, GEAR, KM = 74.0, 222.0, 28.0, 35.0, 48.0, 0.31      # catalog/actuators/cubemars-akh70-48-v1-kv41.md
ETA_G, ETA_S = 0.90, 0.95                                                   # [A] gearbox efficiency; cable stage as in the package
RPM = 2 * math.pi / 60
YEARS, TRUST = 10, 1000.0                                                   # life asked [A]; hours CubeMars ran an AKE90-8 at rated torque

# rated and unfactored shaft torques: memo 137 interface.json modules.A1; memo 147 option moved_in_large_pair gives only the last cell
I = json.loads((PKG / "vendor/dg-008-spine-drive/data/interface.json").read_text())["modules"]["A1"]
K = dict(expected_x1="x1_move_nominal", worst_x1="x1_move_bound", expected_x15="x1_5_move_nominal", worst_x15="x1_5_move_bound")
NEED = {"fe": {k: I["fe"]["torque_nm"][v] for k, v in K.items()}, "side": {k: I["side"]["torque_nm"][v] for k, v in K.items()}}
NEED["fe_moved"] = {k: v * 294.2 / 252.8 for k, v in NEED["fe"].items()}    # only worst_x15 is memo 147's; the rest scaled with it
HOLD = {"fe": 125.2, "side": 66.9}


def trials(ax):
    z = np.load(PKG / f"data/trials/trunk_spine_{ax}_moves.npz")
    return [(t[~np.isnan(t)], w[~np.isnan(t)]) for t, w in zip(z["torque"], z["speed"])]


def loss(t_out):
    return (np.abs(t_out) / (GEAR * ETA_G) / KM) ** 2


# ---------------------------------------------------------------- heat: two bodies, winding and the rest of the unit
def heat():
    p_r, out = float(loss(T_CONT)), {}
    out["loss_w"] = {str(t): round(float(loss(t)), 1) for t in (74, 110, 125.2, 142.9, 166.8, 222)}
    fe = trials("fe")[0][0] / trials("fe")[0][0].max() * NEED["fe"]["expected_x1"]
    out["back_to_back_bends_rms_nm"] = round(float(np.sqrt((fe ** 2).mean())), 1)
    out["longest_share_of_time_bending"] = round(float((T_CONT / out["back_to_back_bends_rms_nm"]) ** 2), 2)
    rows = {}
    for tag, cw, share in (("low", 20.0, 0.6), ("mid", 40.0, 0.4), ("high", 80.0, 0.25)):       # [A] winding J/K; share of the rated rise between winding and case
        rise = 75.0; r1, r2, ch = share * rise / p_r, (1 - share) * rise / p_r, 1.396 * 600                 # [A] the rated point is a 75 K winding rise
        res = {}
        for start in ("cold", "warm"):
            tc0 = 0.0 if start == "cold" else 0.5 * p_r * r2; tw0 = tc0 + (0 if start == "cold" else 0.5 * p_r * r1)     # warm = settled at half the rated loss
            for t in (110, 125.2, 142.9, 166.8, 222):
                tw, tc, s, p = tw0, tc0, 0.0, float(loss(t))
                while tw < rise and s < 3600:
                    q = (tw - tc) / r1; tw += (p - q) * 0.05 / cw; tc += (q - tc / r2) * 0.05 / ch; s += 0.05
                res[f"{start}_{t}"] = round(s)
        rows[tag] = res
    out["seconds_to_the_rated_winding_temperature"] = rows
    return out


# ---------------------------------------------------------------- gears: anchored to 1000 h at rated torque, and catalogue practice
def gears():
    out = {"practice": {"neugart_max_over_nominal": 1.6, "harmonic_repeated_over_rated": [round(a / b, 2) for a, b in ((107, 52), (204, 87), (433, 178))],
                        "harmonic_repeated_over_momentary": [round(a / b, 2) for a, b in ((107, 191), (204, 369), (433, 841))]}}
    out["practice"]["on_this_unit_nm"] = {"1.6 x 74": round(1.6 * T_CONT), "half of 222": round(0.5 * T_PK)}
    revs_test = TRUST * 60 * N_R
    t, w = trials("fe")[0]; shape = np.abs(t) / t.max(); dphi = np.abs(w) * 0.01
    out["test_output_revs"] = round(revs_test)
    out["output_revs_a_bend_direct"] = round(float(dphi.sum() / 2 / math.pi), 3)
    life = {}
    for per_day in (20, 200):
        for p in (3.0, 6.2, 8.7):       # bearing cubic; tooth bending, through- and case-hardened (ISO 6336-3 life-factor slopes, from memory)
            dam = float((shape ** p * dphi).sum() / 2 / math.pi)        # output revs at peak torque that do the damage of one bend
            life[f"{per_day}_a_day_p{p}"] = round(T_CONT * (revs_test / (per_day * 365 * YEARS * dam)) ** (1 / p))
    out["repeatable_peak_nm_10_years"] = life
    hi = float(dphi[np.abs(t) / t.max() * NEED["fe"]["expected_x1"] > T_CONT].sum() / 2 / math.pi)
    out["days_to_30000_output_revs_above_rated"] = {str(n): round(30000 / (n * hi)) for n in (20, 200)}
    return out


# ---------------------------------------------------------------- the two bends
def u_env(ax, peak, cap, ratio, units, volts=48.0, slow=1.0):
    """Worst load over capability along the moves. `peak` = the shaft torque the governing return peaks at (factor already in). slow = brisk move time multiplier."""
    tr = trials(ax); top = max(t.max() for t, _ in tr); eta = 1.0 if ratio == 1 else ETA_S; worst = 0.0
    n0, nr = N_0 * volts / 48, N_R * volts / 48
    for i, (t, w) in enumerate(tr):
        n = np.abs(w) / RPM * ratio / (slow if i == len(tr) - 1 else 1.0)
        m = np.where(t * w > 0, t / top * peak / (ratio * eta * units), t / top * peak * eta / (ratio * units))
        bound = np.where(t * w > 0, np.minimum(cap, T_CONT * (n0 - n) / (n0 - nr)), np.where(n < n0, cap, 0))
        if (bound <= 0).any(): return float("inf")
        worst = max(worst, float((np.abs(m) / bound).max()))
    return worst


def bends(cap):
    out = {}
    for ax, need in NEED.items():
        f = {"fe": "fe", "fe_moved": "fe", "side": "lat"}[ax]
        out[ax] = {k: dict(need_nm=round(v, 1), direct_1=round(v / cap, 2), direct_2=round(v / 2 / cap, 2)) for k, v in need.items()}
        for slow in (1.0, 2.0):
            for units in (1, 2):
                for V in (48.0, 43.2):
                    ok = [r / 20 for r in range(20, 121) if u_env(f, need["worst_x15"], cap, r / 20, units, V, slow) <= 1]
                    out[ax][f"ratios_{units}unit_{V}V_brisk_x{slow:g}"] = [min(ok), max(ok)] if ok else None
    return out


if __name__ == "__main__":
    d = dict(note="estimate, not a rating; not refereed", need=NEED, hold=HOLD, heat=heat(), gears=gears(), bends_at_74=bends(74.0), bends_at_110=bends(110.0))
    (HERE / "repeated_peak.json").write_text(json.dumps(d, indent=1) + "\n")
    print(json.dumps(d, indent=1))
