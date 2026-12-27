"""dg-017: do three AKE80-8 motors carry the hinge layout? Loads from gimbal_loads.json, ratings from the catalog (12 N m and 150 rpm rated, 30 N m peak, 195 rpm no load). Rope drives, wheel over drum; the path
efficiencies are ESTIMATES (three, four and one turning wheels at 0.97 each and 0.95 for the drum), no path has been measured. Writes data/drive_check.json."""
import json, sys
from paths import PKG
RATED, RPM, PEAK = 12.0, 150.0, 30.0
DRIVE = {"pitch": (48, 24, 0.95 * 0.97 ** 3), "roll": (48, 24, 0.95 * 0.97 ** 4), "hinge": (60, 18, 0.95 * 0.97)}         # wheel and drum, mm; efficiency
out = {}
for name, t in json.loads((PKG / "data/gimbal_loads.json").read_text()).items():
    row = {}
    for ax, (w, d, eta) in DRIVE.items():
        n = w / d; q = {k: t[k][ax] for k in t if k[0] in "e1"}; short = max(t[k][ax]["torque_Nm"] for k in t if k[0] == "s"); pk = max(v["torque_Nm"] for v in q.values()); rms = max(v["torque_rms_Nm"] for v in q.values()); v = max(x["speed_deg_s"] for x in q.values())
        row[ax] = {"ratio": round(n, 2), "motor_peak_Nm": round(pk / n / eta, 1), "motor_rms_Nm": round(rms / n / eta, 1), "motor_rpm": round(v * n / 6), "peak_over_rated_pct": round(100 * pk / n / eta / RATED), "speed_over_rated_pct": round(100 * v * n / 6 / RPM), "rope_pull_peak_N": round(pk / (w / 2000)), "short_strokes_peak_Nm": round(short / n / eta, 1), "short_strokes_over_rated_pct": round(100 * short / n / eta / RATED), "short_strokes_over_peak_pct": round(100 * short / n / eta / PEAK), "hold_1kg_motor_Nm": round(t["hold 1 kg, every direction"][ax] / n / eta, 1)}
    out[name] = row; print(name); [print("  ", k, v) for k, v in row.items()]
(PKG / "data/drive_check.json").write_text(json.dumps(out, indent=1))
