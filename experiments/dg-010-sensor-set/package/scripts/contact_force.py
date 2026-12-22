"""The floor force under a foot: what each way of sensing it can resolve, against the controller's lines.

Three ways: four load cells per foot, a six-axis sensor at the ankle, and motor current alone. For the first two, the error of the
vertical force near zero load (the touchdown and lift-off lines) and of the centre of pressure; for the third, how large a torque the
line's force makes at each leg joint, which is what a current-based estimate would have to resolve.

Writes data/results/contact_force.json. Entry point: python contact_force.py
"""
from __future__ import annotations

import math

import numpy as np

import sensorlib as sl


def load_cells(cat, opt, design, bw, line_n):
    cell = cat[opt["cell"]]
    adc = cat[opt["adc"]]
    n = opt["cells_per_foot"]
    cap = opt["cell_capacity_n"]
    hyst = sl.fig(cell, "hysteresis_pct_fs") / 100.0
    nl = sl.fig(cell, "nonlinearity_pct_fs") / 100.0
    rep = sl.fig(cell, "repeatability_pct_fs") / 100.0
    sens_v_per_n = sl.fig(cell, "output_mv_v") * 1e-3 * opt["excitation_v"] / cap
    noise_n = sl.fig(adc, "noise_uvrms_4ksps") * 1e-6 / sens_v_per_n
    peak = design["peak_foot_load_bw"] * bw
    # the excursion a cell sees when one pair (heel or ball) carries the foot's peak
    excursion = peak / 2.0
    # [design]: hysteresis taken in proportion to the excursion (the maker gives it for the full span)
    hyst_n = hyst * excursion
    zero_rep_n = rep * cap
    return {
        "cell": opt["cell"], "adc": opt["adc"], "cells_per_foot": n, "cell_capacity_n": cap,
        "peak_foot_load_n": peak, "peak_per_cell_n": excursion, "cell_overload_n": cap * sl.fig(cell, "overload_pct") / 100.0,
        "peak_within_cell_range": bool(excursion <= cap),
        "sum_noise_sigma_n": noise_n * math.sqrt(n),
        "touchdown_after_swing_tare": {
            "what": "the cells are zeroed while the foot is in the air, so only noise is left when it lands",
            "error_n": noise_n * math.sqrt(n), "passes_8n": bool(noise_n * math.sqrt(n) <= 8.0)},
        "liftoff_after_stance": {
            "what": "coming down from the stance load, each cell returns to zero within its hysteresis",
            "per_cell_n": hyst_n, "rss_n": hyst_n * math.sqrt(n), "worst_sum_n": hyst_n * n,
            "passes_8n_rss": bool(hyst_n * math.sqrt(n) <= 8.0), "passes_8n_worst": bool(hyst_n * n <= 8.0)},
        "without_tare": {
            "what": "zero repeatability of the full span, no zeroing in swing",
            "per_cell_n": zero_rep_n, "rss_n": zero_rep_n * math.sqrt(n), "passes_8n_rss": bool(zero_rep_n * math.sqrt(n) <= 8.0)},
        "total_force_at_body_weight": {
            "what": "nonlinearity of two cells sharing body weight, and hysteresis",
            "error_n": math.sqrt(2) * math.hypot(nl * cap, hyst_n), "share_of_body_weight": math.sqrt(2) * math.hypot(nl * cap, hyst_n) / bw},
        "line_n": line_n,
    }


def cop_error(lc, bw, half_len_m, half_wid_m):
    """Centre of pressure error on a foot carrying body weight: lever times the force error over the load."""
    e = lc["liftoff_after_stance"]["rss_n"]
    return {"along_mm": half_len_m * e / bw * 1000, "across_mm": half_wid_m * e / bw * 1000,
            "what": "the cells' hysteresis (root sum of squares) at the sole's corners, the foot carrying body weight"}


def six_axis(cat, opt, design, bw):
    s = cat[opt["sensor"]]
    cap = sl.fig(s, "capacity_n")
    acc = sl.fig(s, "accuracy_pct_fs")
    res = sl.fig(s, "resolution_n")
    peak = design["peak_foot_load_bw"] * bw
    # the same two cases as the load cells. No hysteresis figure was read for this sensor, so its accuracy figure stands in for it,
    # taken in proportion to the excursion exactly as the cells' hysteresis is.
    lift = None if acc is None else acc / 100.0 * peak
    return {"sensor": opt["sensor"], "capacity_n": cap, "peak_foot_load_n": peak, "peak_within_range": bool(peak <= cap),
            "accuracy_full_scale_n": None if acc is None else acc / 100.0 * cap,
            "touchdown_after_swing_tare": {"error_n": res, "passes_8n": None if res is None else bool(res <= 8.0),
                                           "what": "zeroed in swing; the resolution stands in for the noise, which was not read"},
            "liftoff_after_stance": {"error_n": lift, "passes_8n": None if lift is None else bool(lift <= 8.0),
                                     "what": "the accuracy figure (no hysteresis figure was read) in proportion to the peak load"}}


def current_signal(line_n):
    """The torque each right-leg joint sees from a vertical force of line_n at the sole's centre, standing and in the single-support
    pose: tau = J^T f. A current-based contact estimate has to resolve these against friction and inertia."""
    import kin_error as ke
    mujoco, m, d = sl.load_model()
    h = sl.hinges(mujoco, m)
    P = ke.poses(mujoco, m, d, h)
    gates = sl.controller_yaml("gates.yaml")
    sanity = gates["common"]["torque_sanity_nm"]
    out = {}
    body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "foot_right")
    for pname in ("stand", "step"):
        d.qpos[:] = P[pname]
        mujoco.mj_forward(m, d)
        c, _ = ke._sole(mujoco, m, d, "right")
        jp, jr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        mujoco.mj_jac(m, d, jp, jr, c, body)
        tau = jp.T @ np.array([0.0, 0.0, line_n])
        row = {}
        for stem in ("hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie"):
            t = float(abs(tau[h[f"{stem}_right"][1]]))
            ref = sanity[stem] / 2.0                       # the human reference peak the gates double
            row[stem] = {"torque_nm": t, "share_of_reference_peak": t / ref, "reference_peak_nm": ref}
        out[pname] = row
    return out


def main() -> None:
    cat = sl.catalogue()
    S = sl.sets()
    design = S["design"]
    reads = sl.read("controller_reads.json")
    bw = reads["model"]["body_weight_n"]
    line = reads["thresholds"]["loaded_foot_n"]
    mujoco, m, d = sl.load_model()
    body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, "foot_right")
    g = next(i for i in range(m.ngeom) if m.geom_bodyid[i] == body)
    half_len, half_wid = float(m.geom_size[g][0]), float(m.geom_size[g][1])
    lc = load_cells(cat, S["foot_options"]["load-cells"], design, bw, line)
    lc["centre_of_pressure"] = cop_error(lc, bw, half_len, half_wid)
    sl.write("contact_force.json", {
        "thresholds": {"force_sigma_n": 8.0, "loaded_foot_n": line, "touchdown_n": reads["thresholds"]["touchdown_n"]},
        "body_weight_n": bw, "sole_half_length_m": half_len, "sole_half_width_m": half_wid,
        "load_cells": lc,
        "six_axis": six_axis(cat, S["foot_options"]["six-axis"], design, bw),
        "motor_current": {"line_n": line, "joint_torque_from_line": current_signal(line),
                          "note": "no sourced torque-from-current accuracy was found (data/sensors/drivers.yaml, the lit. entries are empty)"},
    }, "contact_force.py")


if __name__ == "__main__":
    main()
