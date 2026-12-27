"""Memo 164, hollow joint: how long do the roll ropes last? Two patents' bend tests on coated Dyneema at D/d 10, scaled as in memo 163 (an estimate):
200,000 bends at 5.2 % of the breaking load, life falling with the 2.5th power of the pull. Appends to data/wear.json."""
import json

from frame import HERE, ROOT

BREAK = {1.0: 1.91e3, 1.5: 2.26e3, 2.5: 8.2e3}
rms = json.loads((ROOT / "data/shoulder/demand.json").read_text())["D3"]["rms_Nm"]
out = {"roll_rms_Nm": {"empty, 222 deg/s": rms["221.8|none"][1], "1 kg, 180 deg/s": rms["180|design"][1]}, "rows": []}
for rope, r, n in ((1.5, 23.0, 2), (1.5, 15.0, 2), (1.5, 15.0, 4), (1.0, 11.0, 4)):
    for name, tau in out["roll_rms_Nm"].items():
        peak_pre = 17.4 / (r / 1e3) / 2                     # the pull held in the loop: half the peak, so that neither side goes slack
        F = (tau / (r / 1e3) / 2 + peak_pre) / n            # tight side
        s = F / BREAK[rope]
        N = 200e3 * (0.052 / s) ** 2.5
        out["rows"].append({"rope_mm": rope, "wheel_radius_mm": r, "ropes_each_way": n, "load": name, "pull_per_rope_N": round(F), "share_of_break": round(s, 3), "bends": round(N), "bends_in_the_path_per_movement": 3,
                            "days_at_200_movements": round(N / 600), "peak_pull_per_rope_N": round(2 * peak_pre / n), "times_under_break_at_peak": round(BREAK[rope] / (2 * peak_pre / n), 1)})
(HERE / "data/wear.json").write_text(json.dumps(out, indent=1) + "\n")
print(out["roll_rms_Nm"])
for r in out["rows"]:
    print(r)
