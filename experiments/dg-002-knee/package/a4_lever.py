"""dg-002-knee A4: a screw in the thigh on a crank at the back of the shank. Writes out/a4_lever.json.

Run: python experiments/dg-002-knee/package/a4_lever.py     (needs the envelope cache for the crank's sweep check)

Geometry is adr-0035's `ballscrew_lever` (tools/drives/ballscrew.py), in the sagittal plane with the knee axis at the origin, x anterior and
y distal, so that flexion turns a shank-fixed point by +theta: the crank tip is at a u(theta + theta0); the screw swings about a trunnion at
P = (px, -h) up the thigh; s = |tip - P|; ds/dtheta = a |P| sin(theta + theta0 - gamma) / s; J = (2 pi / L) ds/dtheta.
With theta0 between 90 and 180 degrees the tip is behind and below the axis at full extension and passes behind the axis as the knee flexes, so
the screw pushes to extend and the front of the knee (the fall contact fan of a3_knee_fit.py) holds no part of the drive.

A geometry is admissible when (all stated before any result was read):
    no dead centre: J keeps its sign over -6..147 degrees (the joint's range -1.6..141.9 with 5 degrees each side, rounded out);
    the crank's lug stays inside t = 5 mm at every flexion: kneegeom.radial_room over a 16 mm wide band >= a + LUG_MM;
    the housed motor, centred on the trunnion and turned with the screw, keeps 5 mm in the thigh at 0, 70 and 142 degrees of flexion
    (kneegeom.housing's [est.] allowances, the oracle on thigh_R, best lateral position);
    walking: every closable adr-0009 D4 row passes on basis D at both sizing speeds;
    stairs [design]: 1.5 x STAIRS_NM <= T_rep J eta everywhere in 40..90 degrees of flexion (source and scaling in sources.md);
    sit-to-stand [design]: 1.5 x STS_NM <= T_rep J eta everywhere in 85..100 degrees.
Among the admissible ones the reference geometry is the one with the lowest worst row on basis A. The screw is one cited 16 mm ball screw
per lead (sources.md); its inertia is added at the port; its efficiency is [est.] with a sensitivity.
"""
from __future__ import annotations

import itertools
import json
import math

import numpy as np

import kneegeom as g
import kneelib as k

OUT = k.HERE / "out"
MOTORS = ["cubemars-ri85-ph-kv85-welded", "cubemars-ri100-kv105", "cubemars-ro80-kv105-lite", "cubemars-ro100-kv55-lite", "cubemars-ri115-ph-kv40-welded"]
SCREWS = {4.0: {"Ca_N": 8900.0, "C0a_N": 11400.0}, 5.0: {"Ca_N": 10100.0, "C0a_N": 12000.0}}   # Steinmeyer 1416, 16 mm, 3 circuits (sources.md)
SCREW_D_MM, SCREW_LEN_MM, STEEL = 16.0, 200.0, 7850.0
ETA_SCREW, ETA_SENS = 0.90, 0.85     # [est.]
LUG_MM, BAND_MM = 8.0, 16.0          # [est.] the crank pin's lug radius and width
MASS = 64.935
STAIRS_NM = 1.58 * MASS              # stair descent: mean + 1.645 SD of the higher of the two cited values (1.17 +- 0.25 N m/kg), sources.md
STS_NM = 1.00 * MASS                 # sit-to-stand, [design] 1.0 N m/kg per knee inside the cited 0.51..1.97 range, sources.md
LIFE_STRIDES = 5e7                   # adr-0019: thighs, shanks and feet, once per stride
ARMS = (24.0, 26.0, 28.0, 30.0, 32.0, 34.0, 36.0)
THETA0 = (95.0, 100.0, 105.0, 110.0, 115.0, 120.0, 125.0, 130.0)
HEIGHTS = (160.0, 200.0, 240.0)
PXS = (-10.0, 0.0, 10.0, 20.0)
YCS = (-6.0, -3.0, 0.0, 3.0, 6.0)
J_SCREW = math.pi / 32.0 * STEEL * (SCREW_D_MM / 1000.0) ** 4 * (SCREW_LEN_MM / 1000.0)


def ds_dtheta(theta, a, theta0, px, h):
    """m per rad; a, px, h in mm, angles in rad and deg as named. The element's formula."""
    a, P = a / 1000.0, np.array([px, -h]) / 1000.0
    t0, gam, d = math.radians(theta0), math.atan2(P[1], P[0]), float(np.hypot(*P))
    b = np.asarray(theta, float) + t0
    s = np.hypot(a * np.cos(b) - P[0], a * np.sin(b) - P[1])
    return a * d * np.sin(b - gam) / s


def screw_len(theta, a, theta0, px, h):
    b = np.asarray(theta, float) + math.radians(theta0)
    return np.hypot(a * np.cos(b) - px, a * np.sin(b) + h)


def lug_margin(a, theta0) -> float:
    """min over flexion of (room at the tip's direction) - (a + lug), mm."""
    worst = np.inf
    for flex in np.arange(0.0, 141.0, 10.0):
        room = g.radial_room(flex + theta0, flex, -BAND_MM / 2, BAND_MM / 2, step=0.5)
        worst = min(worst, room - (a + LUG_MM))
    return float(worst)


def motor_fit(m, a, theta0, px, h) -> dict:
    """The housed motor on the trunnion, its axis along the screw, at three flexions: the best lateral centre's worst oracle margin."""
    od, length = g.housing(m)
    kz = float(g.kjc()[2])
    best = None
    for yc in YCS:
        poses = []
        for flex in (0.0, 70.0, 142.0):
            b = math.radians(flex + theta0)
            dx, dz = a * math.cos(b) - px, -(a * math.sin(b)) - h      # from the trunnion to the tip, thigh frame (z up)
            poses.append([px, yc, kz + h, 0.0, math.degrees(math.atan2(dx, dz)), 0.0])
        mg = float(g.thigh_cyl_margins(od, length, poses).min())
        if best is None or mg > best["margin_mm"]:
            best = {"margin_mm": mg, "yc_mm": yc}
    best["housing_mm"] = [od, length]
    best["top_station_mm"] = float(-(kz + h) - length / 2.0)
    return best


def life(tr_by_speed, basis, a, theta0, px, h, lead, speed="1.4") -> dict:
    tr = tr_by_speed[speed]
    ds = ds_dtheta(tr["q"], a, theta0, px, h)
    F = tr["tau_a" if basis == "A" else "tau_d"] / ds                 # nut force, N (ideal, as the element reports it)
    w = 2.0 * math.pi / (lead / 1000.0) * ds * tr["qd"]             # screw speed, rad/s
    Fm = k.cubic_mean(F, w, tr["T"])
    revs = float((np.abs(w) * (tr["T"] / 100.0)[:, None]).sum(axis=1).mean() / (2.0 * math.pi))
    need = LIFE_STRIDES * revs
    Ca = SCREWS[lead]["Ca_N"]
    return {"cubic_mean_force_n": Fm, "revs_per_stride": revs, "required_revs": need, "u_life": Fm * (need / 1e6) ** (1.0 / 3.0) / Ca,
            "peak_force_p95_n": float(np.percentile(np.abs(F).max(axis=1), 95)), "peak_force_max_n": float(np.abs(F).max())}


def evaluate(m, a, theta0, px, h, lead, trs, eta=ETA_SCREW, full=False):
    jac = lambda q: 2.0 * math.pi / (lead / 1000.0) * ds_dtheta(q, a, theta0, px, h)
    out = {}
    for basis in ("A", "D"):
        r = k.worst_over_speeds(m, basis, jac, eta, j_extra=J_SCREW)
        out[basis] = {x: r[x] for x in ("envelope", "recurring_peak", "tail", "thermal", "worst_row", "worst_u")}
        if full:
            out[basis]["life"] = life(trs, basis, a, theta0, px, h, lead)
            out[basis]["dissipation_w"] = {sp: d["dissipation_w"] for sp, d in r["detail"].items()}
            out[basis]["omega_max_over_noload"] = max(d["omega_max"] / d["omega_noload"] for d in r["detail"].values())
    th = np.radians(np.arange(0.0, 142.0, 1.0))
    N = np.abs(jac(th))
    cap = k.rep_torque(m) * N * eta        # joint torque at T_rep, N m, before the row's factor
    out["N"] = {"at_0": float(N[0]), "max": float(N.max()), "at_max_deg": float(np.degrees(th[N.argmax()])), "at_90": float(N[90]), "at_120": float(N[120]),
                "at_140": float(N[140]), "min_walk_0_78": float(N[:79].min())}
    out["stairs_u"] = float(k.FACTOR["recurring_peak"] * STAIRS_NM / cap[40:91].min())
    out["sts_u"] = float(k.FACTOR["recurring_peak"] * STS_NM / cap[85:101].min())
    out["capability_nm_at_T_rep"] = {str(d): float(cap[d]) for d in (0, 20, 40, 60, 90, 120, 140)}
    out["continuous_nm"] = {str(d): float(m["T_cont"] * N[d] * eta) for d in (0, 30, 60, 90, 120, 140)}
    out["stroke_mm"] = float(abs(screw_len(th[-1], a, theta0, px, h) - screw_len(th[0], a, theta0, px, h)))
    return out


def main() -> None:
    trs = {sp: k.load_trials(sp) for sp in k.SIZING_SPEEDS}
    lug = {(a, t0): lug_margin(a, t0) for a, t0 in itertools.product(ARMS, THETA0)}
    wide = np.radians(np.arange(-6.0, 147.5, 0.5))
    geoms = []
    for a, t0, h, px in itertools.product(ARMS, THETA0, HEIGHTS, PXS):
        d = ds_dtheta(wide, a, t0, px, h)
        if (np.sign(d) != np.sign(d[0])).any() or lug[(a, t0)] < 0.0:
            continue
        geoms.append((a, t0, px, h))
    res = {"schema": "dg-002-knee-a4/1", "eta_screw": ETA_SCREW, "screw_inertia_kgm2": J_SCREW, "stairs_nm": STAIRS_NM, "sts_nm": STS_NM,
           "grid": {"arms_mm": ARMS, "theta0_deg": THETA0, "heights_mm": HEIGHTS, "px_mm": PXS, "leads_mm": sorted(SCREWS)},
           "lug_margin_mm": {f"{a:.0f}/{t0:.0f}": v for (a, t0), v in lug.items()}, "geometries_without_dead_centre_and_inside": len(geoms), "motors": {}}
    res["grid"]["yc_mm"] = YCS
    print(f"{len(geoms)} of {len(ARMS) * len(THETA0) * len(HEIGHTS) * len(PXS)} geometries have no dead centre in range and keep the lug inside t = 5 mm")
    for eid in MOTORS:
        m = k.motor(eid)
        rows, n_adm = [], 0
        fits = {gm: motor_fit(m, *gm) for gm in geoms}
        fitting = [gm for gm in geoms if fits[gm]["margin_mm"] >= g.SHELL_MM]
        for (a, t0, px, h), lead in itertools.product(fitting, sorted(SCREWS)):
            e = evaluate(m, a, t0, px, h, lead, trs)
            adm = e["D"]["worst_u"] <= 1.0 and e["stairs_u"] <= 1.0 and e["sts_u"] <= 1.0
            n_adm += adm
            rows.append((adm, e["A"]["worst_u"], e["D"]["worst_u"], (a, t0, px, h, lead)))
        best_fit = max(fits.values(), key=lambda f: f["margin_mm"])
        if not rows:
            res["motors"][eid] = {"scored": 0, "admissible": 0, "housing_mm": best_fit["housing_mm"], "best_motor_margin_mm": best_fit["margin_mm"]}
            print(f"{eid[9:]:26} housed {best_fit['housing_mm'][0]:.0f} x {best_fit['housing_mm'][1]:.0f} mm: no trunnion position on the grid keeps 5 mm "
                  f"(best margin {best_fit['margin_mm']:.1f} mm)")
            continue
        entry = {"scored": len(rows), "admissible": int(n_adm), "min_u_A_any": min(r[1] for r in rows), "min_u_D_any": min(r[2] for r in rows),
                 "housing_mm": best_fit["housing_mm"], "best_motor_margin_mm": best_fit["margin_mm"]}
        pool = [r for r in rows if r[0]] or rows
        best = min(pool, key=lambda r: r[1] if rows[0][0] or n_adm else r[2])
        a, t0, px, h, lead = best[3]
        entry["reference"] = {"arm_mm": a, "theta0_deg": t0, "pivot_mm": [px, -h], "lead_mm": lead, "admissible": bool(best[0]), "motor_fit": fits[(a, t0, px, h)],
                              **evaluate(m, a, t0, px, h, lead, trs, full=True)}
        entry["reference"]["eta_sensitivity"] = {b: evaluate(m, a, t0, px, h, lead, trs, eta=ETA_SENS)[b]["worst_u"] for b in ("A", "D")}
        entry["reference"]["eta_sensitivity"]["stairs_u"] = evaluate(m, a, t0, px, h, lead, trs, eta=ETA_SENS)["stairs_u"]
        res["motors"][eid] = entry
        r = entry["reference"]
        print(f"{eid[9:]:26} admissible {n_adm:4d}/{len(rows)}  min worst u over the grid A {entry['min_u_A_any']:.2f} D {entry['min_u_D_any']:.2f}")
        print(f"   reference: arm {a:.0f} theta0 {t0:.0f} pivot ({px:.0f}, {-h:.0f}) lead {lead:.0f}  admissible {best[0]}  motor margin "
              f"{r['motor_fit']['margin_mm']:.1f} mm (housing top at station {r['motor_fit']['top_station_mm']:.0f})  stroke {r['stroke_mm']:.0f} mm  "
              f"N at 0/max/90/120/140 deg: {r['N']['at_0']:.1f}/{r['N']['max']:.1f} (at {r['N']['at_max_deg']:.0f})/{r['N']['at_90']:.1f}/{r['N']['at_120']:.1f}/{r['N']['at_140']:.1f}")
        for b in ("A", "D"):
            x = r[b]
            print(f"   {b}: envelope {x['envelope']:.2f} recurring {x['recurring_peak']:.2f} tail {x['tail']:.2f} thermal {x['thermal']:.2f} | life u {x['life']['u_life']:.2f} "
                  f"(Fm {x['life']['cubic_mean_force_n']:.0f} N, {x['life']['revs_per_stride']:.1f} rev/stride) | nut force p95/max {x['life']['peak_force_p95_n']:.0f}/"
                  f"{x['life']['peak_force_max_n']:.0f} N | heat {x['dissipation_w']['1.4']:.0f} W at 1.4, {x['dissipation_w']['1.6']:.0f} W at 1.6 | "
                  f"max speed / no-load {x['omega_max_over_noload']:.2f}")
        print(f"   stairs u {r['stairs_u']:.2f}  sit-to-stand u {r['sts_u']:.2f}  torque at T_rep (N m) " +
              " ".join(f"{d}:{v:.0f}" for d, v in r["capability_nm_at_T_rep"].items()) + "  continuous " +
              " ".join(f"{d}:{v:.0f}" for d, v in r["continuous_nm"].items()) +
              f"  | at eta {ETA_SENS}: A {r['eta_sensitivity']['A']:.2f} D {r['eta_sensitivity']['D']:.2f} stairs {r['eta_sensitivity']['stairs_u']:.2f}")
    OUT.mkdir(exist_ok=True)
    (OUT / "a4_lever.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
