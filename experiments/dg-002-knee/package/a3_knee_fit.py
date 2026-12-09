"""dg-002-knee A3: what fits on the knee axis, and what the knee's fall stroke leaves for it. Writes out/a3_knee_fit.json.

Run: python experiments/dg-002-knee/package/a3_knee_fit.py     (needs data/envelope/cache/thigh_R.npz and shank_R.npz: `fy envelope cache pull`)

1. Coaxial discs. Each candidate is a cylinder on the knee axis (its own axis along y), centred laterally where the margin is best, checked by the
   oracle's union of thigh_R and shank_R at the zero pose (tools/envelope/oracle.clearance_union). A body of revolution about the knee axis does
   not move when the knee flexes. The dimensions are the catalog entry's outer diameter and length with nothing added (no housing, no bearing,
   no reducer for a frameless kit), so each margin is an upper bound. Pass: margin >= 5 mm; the ticket's kill line is 3 mm.
2. The largest bare disc. The largest radius about the knee axis that keeps t = 5 mm, for lateral widths 20 to 80 mm, by kneegeom.radial_room over
   every direction, at the zero pose.
3. The fall stroke. adr-0037's knee row needs s_res = 55 / 28 / 14 mm at 10 / 20 / 40 kN. A knee strike arrives from the front of the straight knee
   or, on a flexed knee, from anywhere in the wedge that opens at the front (kneegeom's swept rule). The stroke sits between the inner shell and
   whatever hard part is nearest the axis in that direction, so the hard core's radius in the contact fan is at most room - s_res. Two room
   readings are given: `ray` (the inner shell along the centre ray, the reading of data/falls/room.json) and `band` (every point of a 20 mm wide
   contact band keeps 5 mm to the skin in three dimensions).
"""
from __future__ import annotations

import json

import numpy as np

import kneegeom as g
import kneelib as k

OUT = k.HERE / "out"
CANDIDATES = ["cubemars-akh70-48-v1-kv41", "cubemars-akh70-16-v1-kv41", "cubemars-ake90-8-kv35", "cubemars-ake80-8-kv30", "cubemars-ak10-9-v3-kv60",
              "cubemars-ak80-9-v3-kv100", "cubemars-ak70-10-kv100", "cubemars-ri115-ph-kv40-welded", "cubemars-ro100-kv55-lite", "cubemars-ri100-kv105",
              "cubemars-ri85-ph-kv85-welded", "cubemars-ro80-kv105-lite", "cubemars-ri70-kv95"]
S_RES = {10: 55.0, 20: 28.0, 40: 14.0}      # adr-0037 D3, knee row
ETA_STROKE = 0.6                             # adr-0037 D2(a)
E_SENS_J = 360.0                             # adr-0037 Consequences: a 0.55 m knee drop instead of 0.40 m


def s_res(energy_j: float, cap_kn: float) -> float:
    """adr-0037 D3: s_res = 1.25 E / (eta F_cap), rounded up to the next millimetre."""
    return float(np.ceil(1.25 * energy_j / (ETA_STROKE * cap_kn * 1000.0) * 1000.0 - 1e-9))
FLEX = (0, 20, 45, 70, 90, 120, 140)


def disc_margin(od: float, length: float, yc: float) -> dict:
    from envelope import oracle
    thigh, shank = g.segments()
    parts = [(thigh, np.zeros(3)), (shank, g.kjc())]
    shape = [{"type": "cylinder", "diameter": od, "length": length, "name": "disc"}]
    out = oracle.clearance_union(parts, shape, [[0.0, yc, float(g.kjc()[2]), 90.0, 0.0, 0.0]])
    return {"margin_mm": out["margin_mm"], "point_mm": out["point_mm"], "slab_overrun_mm": out["slab_overrun_mm"]}


def best_disc(od: float, length: float) -> dict:
    best = None
    for yc in np.arange(-10.0, 10.1, 1.0):
        r = disc_margin(od, length, float(yc))
        if best is None or r["margin_mm"] > best["margin_mm"]:
            best = dict(r, yc_mm=float(yc))
    return best


def main() -> None:
    res = {"schema": "dg-002-knee-a3/1", "shell_mm": g.SHELL_MM, "kjc_mm": [float(x) for x in g.kjc()], "coaxial": {}, "largest_disc": {}, "fall": {}}
    for eid in CANDIDATES:
        m = k.motor(eid)
        b = best_disc(m["od_mm"], m["length_mm"])
        res["coaxial"][eid] = {"od_mm": m["od_mm"], "length_mm": m["length_mm"], "gearless": m["gearless"], **b,
                               "pass_5mm": b["margin_mm"] >= 5.0, "above_kill_3mm": b["margin_mm"] >= 3.0}
    m85 = k.motor("cubemars-ri85-ph-kv85-welded")
    res["ri85_beside_a_reducer"] = {}
    for w in (0.0, 10.0, 20.0, 30.0):      # the bare disc pushed sideways from its best centre to leave w mm beside it on the axis
        y0 = res["coaxial"]["cubemars-ri85-ph-kv85-welded"]["yc_mm"]
        res["ri85_beside_a_reducer"][f"{w:.0f}"] = max(disc_margin(m85["od_mm"], m85["length_mm"], y0 + sgn * w / 2.0)["margin_mm"] for sgn in (-1.0, 1.0))
    betas = np.arange(-180.0, 180.0, 3.0)
    for w in (20.0, 40.0, 60.0, 80.0):
        best = None
        for yc in np.arange(-8.0, 8.1, 2.0):
            rooms = [g.radial_room(float(b), 0.0, yc - w / 2, yc + w / 2, step=0.5) for b in betas]
            i = int(np.argmin(rooms))
            if best is None or rooms[i] > best["radius_mm"]:
                best = {"radius_mm": float(rooms[i]), "yc_mm": float(yc), "binding_beta_deg": float(betas[i])}
        res["largest_disc"][f"{w:.0f}"] = best
    fan = {}
    for flex in FLEX:
        bs = np.arange(-30.0, flex + 30.0 + 1e-9, 5.0)
        ray = [g.radial_room(float(b), float(flex), 0.0, 0.0, step=0.25) for b in bs]
        band = [g.radial_room(float(b), float(flex), -10.0, 10.0, step=0.25) for b in bs]
        fan[str(flex)] = {"beta_deg": [float(b) for b in bs], "ray_mm": ray, "band_mm": band, "ray_min_mm": float(min(ray)), "band_min_mm": float(min(band)),
                          "ray_min_at_beta": float(bs[int(np.argmin(ray))]), "band_min_at_beta": float(bs[int(np.argmin(band))])}
    ray_min = min(v["ray_min_mm"] for v in fan.values())
    band_min = min(v["band_min_mm"] for v in fan.values())
    res["fall"] = {"s_res_mm": {str(c): s for c, s in S_RES.items()}, "fan": fan, "room_ray_mm": ray_min, "room_band_mm": band_min,
                   "anterior_ray_zero_pose_mm": g.radial_room(0.0, 0.0, 0.0, 0.0, step=0.01),
                   "hard_core_radius_mm": {str(c): {"ray": ray_min - s, "band": band_min - s} for c, s in S_RES.items()},
                   "s_res_formula_check_mm": {str(c): s_res(260.0, c) for c in S_RES},
                   "drop_0p55_m": {"energy_j": E_SENS_J, "s_res_mm": {str(c): s_res(E_SENS_J, c) for c in S_RES},
                                   "hard_core_radius_mm": {str(c): {"ray": ray_min - s_res(E_SENS_J, c), "band": band_min - s_res(E_SENS_J, c)} for c in S_RES}}}
    OUT.mkdir(exist_ok=True)
    (OUT / "a3_knee_fit.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print("coaxial discs at the knee, bare catalog dimensions, best lateral centre (margin to the skin; 5 mm passes, under 3 mm is the kill line):")
    for eid, r in res["coaxial"].items():
        print(f"   {eid[9:]:28} dia {r['od_mm']:6.1f} x {r['length_mm']:5.1f}  margin {r['margin_mm']:6.2f} mm at yc {r['yc_mm']:+.0f}  "
              f"{'pass' if r['pass_5mm'] else 'above kill line' if r['above_kill_3mm'] else 'below kill line'}")
    print("RI85-PH bare disc pushed sideways to leave room beside it on the axis (mm left: margin): " +
          ", ".join(f"{w}: {v:.2f}" for w, v in res["ri85_beside_a_reducer"].items()))
    print("largest bare disc about the knee axis at t = 5 mm, by lateral width:")
    for w, r in res["largest_disc"].items():
        print(f"   width {w:>2} mm: radius {r['radius_mm']:.1f} mm (dia {2 * r['radius_mm']:.0f}), binding at beta {r['binding_beta_deg']:.0f} deg, yc {r['yc_mm']:+.0f}")
    f = res["fall"]
    print(f"fall contact fan (beta -30 deg to flexion + 30 deg): room to the inner shell, ray {f['room_ray_mm']:.2f} mm, 20 mm band {f['room_band_mm']:.2f} mm; "
          f"anterior ray at the zero pose {f['anterior_ray_zero_pose_mm']:.2f} mm")
    for flex, v in fan.items():
        print(f"   flexion {flex:>3}: ray min {v['ray_min_mm']:.2f} at beta {v['ray_min_at_beta']:.0f}; band min {v['band_min_mm']:.2f} at beta {v['band_min_at_beta']:.0f}")
    for c, v in f["hard_core_radius_mm"].items():
        print(f"   cap {c} kN, stroke {S_RES[int(c)]:.0f} mm: hard core radius in the fan at most {v['ray']:.1f} mm (ray) / {v['band']:.1f} mm (band)")

    d = f["drop_0p55_m"]
    print(f"sensitivity, a 0.55 m drop ({d['energy_j']:.0f} J): strokes " + " / ".join(f"{v:.0f}" for v in d["s_res_mm"].values()) + " mm; hard core radius at most " +
          ", ".join(f"{c} kN: {v['ray']:.1f} (ray) / {v['band']:.1f} (band)" for c, v in d["hard_core_radius_mm"].items()))


if __name__ == "__main__":
    main()
