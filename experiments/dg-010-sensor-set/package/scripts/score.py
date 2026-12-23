"""The scorer of proposal.md over the sets of data/sets.yaml: S1 to S7 and the rank.

Reads the other scripts' results (run them first: controller_reads, kin_error, contact_force, bus_load, failures, totals).
Writes data/results/score.json. Entry point: python score.py
"""
from __future__ import annotations

import sensorlib as sl


def coverage(sid, s, kin, cf, cat):
    """Per quantity the controller reads: the named source, whether an error figure for it was sourced, and whether it is covered."""
    k = kin["sets"][sid]
    rows = {}
    ja = k["joint_angle_sigma_deg"]
    no_sensor = sorted(g for g, v in ja.items() if v["sigma_deg"] is None)
    motor_only = any(v == "motor-only" for v in s["joint_angle"].values())
    rows["Q1"] = {"source": "output-side absolute encoders" if not motor_only else "motor-side encoders through the gearbox",
                  "covered": not no_sensor and not motor_only,
                  "why_not": ("no sensor on: " + ", ".join(no_sensor) + "; " if no_sensor else "") +
                             ("a motor-side encoder does not know the joint angle at power-on and no sourced homing accuracy was found" if motor_only else "")}
    sp = k["joint_speed_sigma_dps"]
    no_speed = [g for g, v in sp.items() if v["band_limited"] is None]
    rows["Q2"] = {"source": "motor-side encoders in the drives (the toe: its own encoder)", "covered": not no_speed,
                  "why_not": "no sensor on: " + ", ".join(no_speed) if no_speed else ""}
    imu = k["imu_pelvis"]
    rows["Q3"] = {"source": f"{imu['part']} rate gyro, referenced to the flat support foot through the leg encoders",
                  "covered": imu["gyro_noise_density_dps_rthz"] is not None and imu["gyro_bias_instability_dph"] is not None and rows["Q1"]["covered"],
                  "why_not": "" if imu["gyro_noise_density_dps_rthz"] is not None else "no sourced gyro noise or bias figure for this IMU; its fused tilt figure alone fails S2"}
    if not rows["Q1"]["covered"] and not rows["Q3"]["why_not"]:
        rows["Q3"]["why_not"] = "needs Q1"
    gyro_fig = imu["gyro_noise_density_dps_rthz"] if imu["gyro_noise_density_dps_rthz"] is not None else sl.fig(cat[imu["part"]], "gyro_accuracy_dps")
    rows["Q4"] = {"source": f"{imu['part']} rate gyro", "covered": gyro_fig is not None, "why_not": ""}
    foot = s["foot"]
    rows["Q7"] = {"source": {"none": "leg motor currents", "load-cells": "four load cells per foot", "six-axis": "a six-axis sensor per ankle"}[foot],
                  "covered": foot != "none",
                  "why_not": "" if foot != "none" else "no sourced torque-from-current accuracy; the 31.9 N line makes about 1 N m at the leg joints (contact_force.json)"}
    dep = rows["Q1"]["covered"] and rows["Q3"]["covered"] and rows["Q7"]["covered"]
    for q, what in (("Q5", "position"), ("Q6", "velocity")):
        rows[q] = {"source": f"leg odometry: the base {what} from the support leg's encoders, the attitude and the foot's contact",
                   "covered": dep, "why_not": "" if dep else "needs Q1, Q3 and Q7",
                   "limit": "relative to the support foot only; the place on the floor drifts with distance (reference-robots.yaml: 1.67 to 3.4 % of distance, under 5 %), and heading is not measured at all"}
    rows["Q8"] = {"source": "the computer's clock", "covered": False, "why_not": "unsourced: no clock accuracy figure was read",
                  "limit": "a quartz clock's error is parts per million; not a design risk, but the proposal asks for a sourced figure"}
    rows["Q9"] = {"source": "phase current in each drive, times the motor's torque constant and the drive's ratio", "covered": False,
                  "why_not": "sourced for a low-ratio planetary drive only (lit.katz-2018-thesis: about 10 % static error on Cheetah 3; "
                             "0.09 N m plus 4 % on a 6:1 unit); nothing read for the screw drives at the knee and ankle"}
    return rows


def main() -> None:
    S, cat = sl.sets(), sl.catalogue()
    kin, cf, bus, fail, tot = (sl.read(n) for n in ("kin_error.json", "contact_force.json", "bus_load.json", "failures.json", "totals.json"))
    out = {"sets": {}}
    for sid, s in S["sets"].items():
        cov = coverage(sid, s, kin, cf, cat)
        s1 = sum(1 for r in cov.values() if r["covered"]) / len(cov)
        k = kin["sets"][sid]
        modes = [m for m in ("flat", "gyro") if all(m in row for row in k["poses"].values())]
        com_ok = len(modes) == 2 and all(row[m]["com_passes"] for row in k["poses"].values() for m in modes)
        cap_ok = len(modes) == 2 and all(row[m]["capture_passes"] for row in k["poses"].values() for m in modes)
        worst_com = max(row[m]["com_3sigma_mm"] for row in k["poses"].values() for m in modes) if modes else None
        worst_cap = max(row[m]["capture_3sigma_mm"] for row in k["poses"].values() for m in modes) if modes else None
        ja = k["joint_angle_sigma_deg"]
        angle_fail = sorted(g for g, v in ja.items() if not v["passes_0p25deg"])
        if s["foot"] == "load-cells":
            lc = cf["load_cells"]
            force_ok = lc["touchdown_after_swing_tare"]["passes_8n"] and lc["liftoff_after_stance"]["as_specified"]["passes_8n_rss"]
            force_n = lc["liftoff_after_stance"]["as_specified"]["rss_n"]
        elif s["foot"] == "six-axis":
            sx = cf["six_axis"][S["foot_options"]["six-axis"]["sensor"]]
            force_ok = bool(sx["liftoff_passes_8n"])
            force_n = sx["liftoff_error_n"]
        else:
            force_ok, force_n = False, None
        s2 = {"com_passes": com_ok, "worst_com_3sigma_mm": worst_com, "capture_passes": cap_ok, "worst_capture_3sigma_mm": worst_cap,
              "attitude_modes_with_sourced_figures": modes, "joint_angle_groups_over_0p25deg": angle_fail,
              "force_passes": force_ok, "force_error_n": force_n,
              "passes": bool(com_ok and cap_ok and force_ok and not angle_fail)}
        b = bus["sets"][sid]
        f = fail["sets"][sid]
        t = tot["sets"][sid]
        fits = t["toe_encoder_fit"] is None or t["toe_encoder_fit"]["fits"]
        reads = [q for q in cov if q != "Q9"]
        s1_reads = sum(1 for q in reads if cov[q]["covered"]) / len(reads)
        # the proposal's rule as written (S1 over Q1 to Q9 must be 1.0), and the same rule over what the controller reads with the
        # clock taken as given (Q1 to Q7), which is the ticket's "promising" line
        eligible = bool(s1 == 1.0 and s2["passes"] and b["passes_on_can_fd"] and fits)
        q17 = all(cov[q]["covered"] for q in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7"))
        eligible_reads = bool(q17 and s2["passes"] and b["passes_on_can_fd"] and fits)
        out["sets"][sid] = {
            "title": s["title"], "S1_coverage": s1, "S1_rows": cov, "S2": s2,
            "S3_single_failures_losing_a_read_quantity": f["single_failures_that_lose_a_quantity_the_controller_reads"],
            "S4_bus": {"passes_can_fd": b["passes_on_can_fd"], "passes_classic_can": b["passes_on_classic_can"],
                       "worst_can_fd_load": max(r["can_fd_load"] for r in b["buses"].values())},
            "S5_mass_g": t["mass_g"], "S6_volume_cm3": t["volume_cm3"], "S7_price_usd": t["price_usd"],
            "S7_availability_share": t["availability_share"], "items": t["items"], "eligible": eligible,
            "S1_coverage_of_read_quantities": s1_reads, "S6_toe_encoder_fits": fits,
            "eligible_on_q1_to_q7": eligible_reads}
    ranked = sorted((sid for sid, r in out["sets"].items() if r["eligible"]),
                    key=lambda sid: (out["sets"][sid]["S3_single_failures_losing_a_read_quantity"], out["sets"][sid]["S7_price_usd"], out["sets"][sid]["S5_mass_g"]))
    out["rank"] = ranked
    out["rank_on_q1_to_q7"] = sorted(
        (sid for sid, r in out["sets"].items() if r["eligible_on_q1_to_q7"]),
        key=lambda sid: (out["sets"][sid]["S3_single_failures_losing_a_read_quantity"], out["sets"][sid]["S7_price_usd"], out["sets"][sid]["S5_mass_g"]))
    out["not_eligible"] = {sid: [k for k, ok in (("S1", r["S1_coverage"] == 1.0), ("S2", r["S2"]["passes"]), ("S4", r["S4_bus"]["passes_can_fd"]), ("fit", r["S6_toe_encoder_fits"])) if not ok]
                           for sid, r in out["sets"].items() if not r["eligible"]}
    sl.write("score.json", out, "score.py")


if __name__ == "__main__":
    main()
