"""dg-002-knee A4/A6: where a knee motor fits in the thigh, and whether the reference screw drive's link stays inside. Writes out/a4_thigh_fit.json.

Run: python experiments/dg-002-knee/package/a4_thigh_fit.py     (after a4_lever.py; needs the envelope cache)

1. Placement table. Each body (a housed frameless kit by kneegeom.housing's [est.] allowances, or an integrated unit as the catalog gives it) is
   a cylinder checked by the oracle on thigh_R, in two orientations: `inline` (its axis along the thigh, the orientation a coaxial screw needs)
   and `across` (its axis along the knee axis, a pancake lying in the sagittal plane). For each station of its centre from 100 to 380 mm below
   the hip joint centre the best margin over x and y is kept. Reported: the stations that keep 5 mm, and the same with the top 120 mm of the
   thigh left free (the stated hip assumption: one AKH70-class module there).
2. The reference drive's link (the RI85-PH geometry of out/a4_lever.json): a 32 mm tube around the 16 mm screw's nut (28 mm nut body, sources.md,
   plus a 2 mm wall [est.]) from the motor housing to 30 mm short of the crank pin, then a 16 mm rod end to the pin, at five flexions, measured
   with kneegeom.knee_sd (the stated flexed-knee rule).
"""
from __future__ import annotations

import json
import math

import numpy as np

import kneegeom as g
import kneelib as k

OUT = k.HERE / "out"
BODIES = ["cubemars-ri85-ph-kv85-welded", "cubemars-ri100-kv105", "cubemars-ro80-kv105-lite", "cubemars-ro100-kv55-lite", "cubemars-ri115-ph-kv40-welded",
          "cubemars-ake90-8-kv35", "cubemars-ak10-9-v3-kv60", "cubemars-akh70-16-v1-kv41", "cubemars-akh70-48-v1-kv41"]
STATIONS = np.arange(100.0, 381.0, 10.0)
XS, YS = np.arange(-30.0, 41.0, 5.0), np.arange(-10.0, 11.0, 5.0)
HIP_RESERVE_MM = 120.0
REF = "cubemars-ri85-ph-kv85-welded"
TUBE_D, ROD_D, ROD_LEN = 32.0, 16.0, 30.0


def placement(od: float, length: float, across: bool) -> dict:
    half_z = od / 2.0 if across else length / 2.0
    per = {}
    for s in STATIONS:
        poses = [[x, y, -s, 90.0 if across else 0.0, 0.0, 0.0] for x in XS for y in YS]
        m = g.thigh_cyl_margins(od, length, poses)
        i = int(np.argmax(m))
        per[float(s)] = {"margin_mm": float(m[i]), "x_mm": poses[i][0], "y_mm": poses[i][1]}
    ok = [s for s, v in per.items() if v["margin_mm"] >= g.SHELL_MM]
    ok_hip = [s for s in ok if s - half_z >= HIP_RESERVE_MM]
    best = max(per, key=lambda s: per[s]["margin_mm"])
    return {"stations_ok": [min(ok), max(ok)] if ok else None, "stations_ok_below_hip_reserve": [min(ok_hip), max(ok_hip)] if ok_hip else None,
            "best_station_mm": best, "best_margin_mm": per[best]["margin_mm"], "margin_by_station": {f"{s:.0f}": v["margin_mm"] for s, v in per.items()}}


def link_check(ref: dict) -> dict:
    from envelope import oracle
    a, t0, (px, py), yc = ref["arm_mm"], ref["theta0_deg"], ref["pivot_mm"], ref["motor_fit"]["yc_mm"]
    h = -py
    kz = float(g.kjc()[2])
    hl = ref["motor_fit"]["housing_mm"][1] / 2.0
    out = {}
    for flex in (0.0, 35.0, 70.0, 105.0, 142.0):
        b = math.radians(flex + t0)
        P = np.array([px, yc, kz + h])
        tip = np.array([a * math.cos(b), yc, kz - a * math.sin(b)])
        v = tip - P
        s = float(np.linalg.norm(v))
        u = v / s
        ry = math.degrees(math.atan2(u[0], u[2]))
        res = {"screw_length_mm": s}
        for name, dia, lo, hi in (("tube", TUBE_D, hl, s - ROD_LEN), ("rod", ROD_D, s - ROD_LEN, s)):
            pts = oracle.sample_shape({"type": "capsule" if name == "rod" else "cylinder", "diameter": dia, "length": hi - lo - (dia if name == "rod" else 0.0)})
            pts = oracle.pose_points(pts, np.array([*(P + u * (lo + hi) / 2.0), 0.0, ry, 0.0]))
            sd = g.knee_sd(pts, flex)
            j = int(np.argmin(sd))
            res[name] = {"margin_mm": float(sd[j]), "at_mm": [float(x) for x in pts[j]]}
        out[f"{flex:.0f}"] = res
    return out


def main() -> None:
    res = {"schema": "dg-002-knee-a4fit/1", "hip_reserve_mm": HIP_RESERVE_MM, "bodies": {}}
    print(f"{'body':26} {'dia x len':>12}  inline: stations ok | below hip reserve | best      across: stations ok | below hip reserve | best")
    for eid in BODIES:
        m = k.motor(eid)
        od, length = g.housing(m)
        e = {"housed_mm": [od, length], "inline": placement(od, length, False), "across": placement(od, length, True)}
        res["bodies"][eid] = e
        f = lambda r: "none" if r is None else f"{r[0]:.0f}..{r[1]:.0f}"
        print(f"{eid[9:]:26} {od:5.0f} x {length:4.0f}  " + "      ".join(
            f"{f(e[o]['stations_ok']):>9} | {f(e[o]['stations_ok_below_hip_reserve']):>9} | {e[o]['best_margin_mm']:5.1f} mm at {e[o]['best_station_mm']:.0f}"
            for o in ("inline", "across")))
    lever = json.loads((OUT / "a4_lever.json").read_text(encoding="utf-8"))
    ref = lever["motors"][REF]["reference"]
    res["reference_link"] = {"motor": REF, "geometry": {x: ref[x] for x in ("arm_mm", "theta0_deg", "pivot_mm", "lead_mm")}, "by_flexion": link_check(ref)}
    worst = {n: min(v[n]["margin_mm"] for v in res["reference_link"]["by_flexion"].values()) for n in ("tube", "rod")}
    res["reference_link"]["worst_margin_mm"] = worst
    print(f"reference link ({REF[9:]}): worst margin, tube {worst['tube']:.1f} mm, rod end {worst['rod']:.1f} mm; by flexion: " + "; ".join(
        f"{fx}: tube {v['tube']['margin_mm']:.1f} rod {v['rod']['margin_mm']:.1f} (screw {v['screw_length_mm']:.0f} mm)" for fx, v in res["reference_link"]["by_flexion"].items()))
    OUT.mkdir(exist_ok=True)
    (OUT / "a4_thigh_fit.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
