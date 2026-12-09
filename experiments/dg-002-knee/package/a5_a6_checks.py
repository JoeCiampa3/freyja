"""dg-002-knee A5, A6 and the mass roll-up: arithmetic on the other scripts' outputs and on cited values. Writes out/a5_a6_checks.json.

Run: python experiments/dg-002-knee/package/a5_a6_checks.py     (after a1_demand.py, a2_screen.py, a3_knee_fit.py, a4_lever.py)

A5 (a tendon over a round knee pulley). A cable can only pull, and pulling extends the knee only from the front of the pulley, so the loaded
cable and its pulley sit in the fall contact fan: the pulley is the hard core there and its radius is at most room - s_res (a3_knee_fit.py, ray
reading). Tension = 1.5 x the 95th-percentile extension moment / radius (adr-0009's recurring-peak row at the joint, before any preload).

A6 (a rotary reducer in the thigh). The repo's reducer catalog holds nothing of the knee's class, so one cited strain-wave unit stands in
(sources.md): its repeated-peak limit against 1.5 x p95, its average-torque limit against 1.25 x pooled RMS, its mass.

Legacy (the pre-repo knee as the project's notes give it, not a repo file: RI70, a 2 mm lead, a 25 mm crank, "about 71:1"). 78.5 = 2 pi 25 / 2 is
the crank's best angle, so the speeds at 78.5 are an upper bound; the bound that needs no geometry is the largest ratio the RI70's no-load speed
allows at walking's fastest sample, set against the stated 71.

Mass roll-up of the reference screw drive: cited masses where a source exists, [est.] where it does not; each line says which.
"""
from __future__ import annotations

import json
import math

import kneelib as k

OUT = k.HERE / "out"
CSG25_50 = {"repeated_peak_nm": 127.0, "average_nm": 72.0, "momentary_nm": 242.0, "mass_kg_lw_unit": 1.1}     # sources.md
STEEL = 7850.0


def main() -> None:
    a1 = json.loads((OUT / "a1_demand.json").read_text(encoding="utf-8"))
    a2 = json.loads((OUT / "a2_screen.json").read_text(encoding="utf-8"))
    a3 = json.loads((OUT / "a3_knee_fit.json").read_text(encoding="utf-8"))
    a4 = json.loads((OUT / "a4_lever.json").read_text(encoding="utf-8"))
    p95 = {b: max(a1["speeds"][s][b]["extension_peak_p95_max"][0] for s in k.SIZING_SPEEDS) for b in ("A", "D")}
    mx = {b: max(a1["speeds"][s][b]["extension_peak_p95_max"][1] for s in k.SIZING_SPEEDS) for b in ("A", "D")}
    rms = {b: max(a1["speeds"][s][b]["rms"] for s in k.SIZING_SPEEDS) for b in ("A", "D")}
    res = {"schema": "dg-002-knee-a5a6/1", "extension_p95_nm": p95, "extension_max_nm": mx, "rms_nm": rms, "a5": {}, "a6": {}, "rollup": {}}
    for cap, v in a3["fall"]["hard_core_radius_mm"].items():
        R = v["ray"]
        if R <= 0:
            res["a5"][cap] = {"pulley_radius_mm": R, "note": "no stroke home at this cap"}
            continue
        res["a5"][cap] = {"pulley_radius_mm": R,
                          "tension_recurring_n": {b: k.FACTOR["recurring_peak"] * p95[b] / (R / 1000.0) for b in ("A", "D")},
                          "tension_tail_n": {b: mx[b] / (R / 1000.0) for b in ("A", "D")},
                          "lead_for_N48_mm": 2.0 * math.pi * R / 48.0}
    res["a6"] = {"unit": "Harmonic Drive CSG-25-50 (LW unit)", **CSG25_50,
                 "u_repeated_peak": {b: k.FACTOR["recurring_peak"] * p95[b] / CSG25_50["repeated_peak_nm"] for b in ("A", "D")},
                 "u_average": {b: k.FACTOR["thermal"] * rms[b] / CSG25_50["average_nm"] for b in ("A", "D")},
                 "u_momentary": {b: mx[b] / CSG25_50["momentary_nm"] for b in ("A", "D")}}
    e = a2["entries"]
    res["integrated"] = {i: {"mass_kg": e[i]["mass_kg"], "u_as_written": {b: e[i][b]["real"]["u"] for b in ("A", "D")}, "N": e[i]["D"]["real"]["N"],
                             "u_linkage_bound": {b: e[i][b]["linkage"] for b in ("A", "D")}, "u_T_rep_peak": {b: e[i][b]["trep_peak"]["u"] for b in ("A", "D")}}
                         for i in ("cubemars-ake90-8-kv35", "cubemars-ak10-9-v3-kv60", "cubemars-akh70-16-v1-kv41", "cubemars-akh70-48-v1-kv41")}
    ri70 = k.motor("cubemars-ri70-kv95")
    N_leg = 2.0 * math.pi * 25.0 / 2.0
    wmax = max(a1["speeds"][s]["speed_peak_p95_max"][1] for s in k.SIZING_SPEEDS)
    wp95 = max(a1["speeds"][s]["speed_peak_p95_max"][0] for s in k.SIZING_SPEEDS)
    res["legacy"] = {"N": N_leg, "N_stated": 71.0, "largest_N_at_fastest_sample": {"p95": ri70["w_noload"] / wp95, "max": ri70["w_noload"] / wmax}, "motor_speed_needed_rad_s": {"p95": wp95 * N_leg, "max": wmax * N_leg}, "no_load_rad_s": ri70["w_noload"],
                     "worst_u": {b: k.worst_over_speeds(ri70, b, N_leg, 0.90)["worst_u"] for b in ("A", "D")},
                     "best_fixed_ratio_u": {b: a2["entries"]["cubemars-ri70-kv95"][b]["real"]["u"] for b in ("A", "D")}}
    ref = a4["motors"]["cubemars-ri85-ph-kv85-welded"]["reference_D"]
    m = k.motor("cubemars-ri85-ph-kv85-welded")
    screw_len = ref["stroke_mm"] + 54.0 + 40.0        # stroke + the cited nut's length + [est.] 40 mm of journals
    lines = [("motor, RI85-PH frameless kit", m["mass_kg"], "catalog"),
             ("screw, 16 mm steel, %.0f mm" % screw_len, math.pi / 4.0 * 0.016 ** 2 * screw_len / 1000.0 * STEEL, "derived from the cited diameter, solid"),
             ("ball nut", 0.15, "[est.]"), ("motor housing, two bearings, trunnion", 0.35, "[est.]"), ("nut tube, rod end, crank pin and lug", 0.20, "[est.]")]
    res["rollup"] = {"lines": [{"item": a, "kg": b, "basis": c} for a, b, c in lines], "total_kg": sum(b for _, b, _ in lines),
                     "screw_length_mm": screw_len, "compare_kg": {"AKE90-8 alone": e["cubemars-ake90-8-kv35"]["mass_kg"],
                                                                  "AKH70-48 alone": e["cubemars-akh70-48-v1-kv41"]["mass_kg"],
                                                                  "RI85-PH + CSG-25-50 LW unit, no housing": m["mass_kg"] + CSG25_50["mass_kg_lw_unit"],
                                                                  "RI85-PH + screw + nut, no housing": sum(b for _, b, _ in lines[:3])}}
    OUT.mkdir(exist_ok=True)
    (OUT / "a5_a6_checks.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"joint demand used: extension p95 A {p95['A']:.1f} D {p95['D']:.1f} N m, max A {mx['A']:.1f} D {mx['D']:.1f}, rms A {rms['A']:.1f} D {rms['D']:.1f}")
    for cap, v in res["a5"].items():
        if "note" in v:
            print(f"A5 cap {cap} kN: {v['note']} (radius {v['pulley_radius_mm']:.1f} mm)")
        else:
            print(f"A5 cap {cap} kN: pulley radius at most {v['pulley_radius_mm']:.1f} mm; cable tension at 1.5 x p95: A {v['tension_recurring_n']['A']:.0f} N, "
                  f"D {v['tension_recurring_n']['D']:.0f} N; at the maximum: A {v['tension_tail_n']['A']:.0f} N, D {v['tension_tail_n']['D']:.0f} N; "
                  f"lead for N = 48: {v['lead_for_N48_mm']:.2f} mm")
    a6 = res["a6"]
    print(f"A6 {a6['unit']}: repeated peak u A {a6['u_repeated_peak']['A']:.2f} D {a6['u_repeated_peak']['D']:.2f}; average u A {a6['u_average']['A']:.2f} "
          f"D {a6['u_average']['D']:.2f}; momentary u A {a6['u_momentary']['A']:.2f} D {a6['u_momentary']['D']:.2f}; {a6['mass_kg_lw_unit']} kg")
    for i, v in res["integrated"].items():
        print(f"integrated {i[9:]:20} {v['mass_kg']:.2f} kg: as written A {v['u_as_written']['A']:.2f} D {v['u_as_written']['D']:.2f} (external ratio {v['N']:.1f}); "
              f"ideal linkage bound A {v['u_linkage_bound']['A']:.2f} D {v['u_linkage_bound']['D']:.2f}; with T_rep = peak A {v['u_T_rep_peak']['A']:.2f} "
              f"D {v['u_T_rep_peak']['D']:.2f}")
    lg = res["legacy"]
    print(f"legacy RI70: the no-load speed allows N <= {lg['largest_N_at_fastest_sample']['max']:.1f} at walking's fastest sample "
          f"({lg['largest_N_at_fastest_sample']['p95']:.1f} at the p95 peak speed); the notes state about {lg['N_stated']:.0f}")
    print(f"legacy RI70, N = {lg['N']:.1f}: motor speed needed {lg['motor_speed_needed_rad_s']['p95']:.0f} (p95) to {lg['motor_speed_needed_rad_s']['max']:.0f} rad/s "
          f"against a no-load speed of {lg['no_load_rad_s']:.0f} rad/s; worst row A {lg['worst_u']['A']:.2f} D {lg['worst_u']['D']:.2f}; the RI70 at its best fixed "
          f"ratio: A {lg['best_fixed_ratio_u']['A']:.2f} D {lg['best_fixed_ratio_u']['D']:.2f}")
    print("mass roll-up of the reference screw drive: " + "; ".join(f"{l['item']} {l['kg']:.2f} ({l['basis']})" for l in res["rollup"]["lines"]) +
          f"; total {res['rollup']['total_kg']:.2f} kg. Compare: " + ", ".join(f"{a} {b:.2f} kg" for a, b in res["rollup"]["compare_kg"].items()))


if __name__ == "__main__":
    main()
