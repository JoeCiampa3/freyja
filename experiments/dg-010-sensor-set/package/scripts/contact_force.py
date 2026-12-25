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


def load_cells(cat, opt, design, bw, line_n, cap):
    """Four cells of capacity cap under one foot. Two readings of the maker's hysteresis: `as_specified` takes it on the full span,
    as the data sheet gives it (the scorer's reading since review 1); `scaled` takes it in proportion to the excursion, a [design]
    assumption kept for comparison."""
    cell = cat[opt["cell"]]
    adc = cat[opt["adc"]]
    n = opt["cells_per_foot"]
    hyst = sl.fig(cell, "hysteresis_pct_fs") / 100.0
    nl = sl.fig(cell, "nonlinearity_pct_fs") / 100.0
    rep = sl.fig(cell, "repeatability_pct_fs") / 100.0
    sens_v_per_n = sl.fig(cell, "output_mv_v") * 1e-3 * opt["excitation_v"] / cap
    noise_n = sl.fig(adc, "noise_uvrms_4ksps") * 1e-6 / sens_v_per_n
    peak = design["peak_foot_load_bw"] * bw
    excursion = peak / 2.0                       # one pair (heel or ball) carries the foot's peak
    spec_n = hyst * cap
    scaled_n = hyst * min(excursion, cap)
    zero_rep_n = rep * cap
    return {
        "cell": opt["cell"], "adc": opt["adc"], "cells_per_foot": n, "cell_capacity_n": cap,
        "peak_foot_load_n": peak, "peak_per_cell_n": excursion, "cell_overload_n": cap * sl.fig(cell, "overload_pct") / 100.0,
        "peak_within_cell_range": bool(excursion <= cap), "whole_peak_on_one_cell_survives": bool(peak <= cap * sl.fig(cell, "overload_pct") / 100.0),
        "sum_noise_sigma_n": noise_n * math.sqrt(n),
        "touchdown_after_swing_tare": {
            "what": "the cells are zeroed while the foot is in the air, so only noise is left when it lands",
            "error_n": noise_n * math.sqrt(n), "passes_8n": bool(noise_n * math.sqrt(n) <= 8.0)},
        "liftoff_after_stance": {
            "what": "coming down from the stance load, each cell returns to zero within its hysteresis",
            "as_specified": {"per_cell_n": spec_n, "rss_n": spec_n * math.sqrt(n), "worst_sum_n": spec_n * n,
                             "passes_8n_rss": bool(spec_n * math.sqrt(n) <= 8.0)},
            "scaled": {"per_cell_n": scaled_n, "rss_n": scaled_n * math.sqrt(n), "worst_sum_n": scaled_n * n,
                       "passes_8n_rss": bool(scaled_n * math.sqrt(n) <= 8.0)}},
        "without_tare": {
            "what": "zero repeatability of the full span, no zeroing in swing",
            "per_cell_n": zero_rep_n, "rss_n": zero_rep_n * math.sqrt(n), "passes_8n_rss": bool(zero_rep_n * math.sqrt(n) <= 8.0)},
        "total_force_at_body_weight": {
            "what": "nonlinearity and hysteresis (full span) of two cells sharing body weight",
            "error_n": math.sqrt(2) * math.hypot(nl * cap, spec_n), "share_of_body_weight": math.sqrt(2) * math.hypot(nl * cap, spec_n) / bw},
        "line_n": line_n,
    }


def cop_error(lc, bw, half_len_m, half_wid_m):
    """Centre of pressure error on a foot carrying body weight: lever times the force error over the load."""
    e = lc["liftoff_after_stance"]["as_specified"]["rss_n"]
    return {"along_mm": half_len_m * e / bw * 1000, "across_mm": half_wid_m * e / bw * 1000,
            "what": "the cells' hysteresis as specified (root sum of squares) at the sole's corners, the foot carrying body weight"}


def six_axis(cat, design, bw):
    """Every six-axis entry of the catalogue, by the cells' own treatment: zeroed in swing (the resolution stands in for noise where
    read), and at lift-off the hysteresis on the full scale; where no hysteresis was read, the accuracy figure, said so."""
    peak = design["peak_foot_load_bw"] * bw
    out = {}
    for pid, s in sorted(cat.items()):
        if s.get("kind") != "force-torque":
            continue
        cap = sl.fig(s, "capacity_n")
        if cap is None:
            continue
        hyst, acc, res = sl.fig(s, "hysteresis_pct_fs"), sl.fig(s, "accuracy_pct_fs"), sl.fig(s, "resolution_n")
        term, name = (hyst, "hysteresis") if hyst is not None else (acc, "accuracy (no hysteresis figure read)")
        lift = None if term is None else term / 100.0 * cap
        pr = s.get("price") or {}
        out[pid] = {"capacity_n": cap, "peak_foot_load_n": peak, "peak_within_range": bool(peak <= cap),
                    "touchdown_after_swing_tare_n": res,
                    "liftoff_error_n": lift, "liftoff_term": name, "liftoff_passes_8n": None if lift is None else bool(lift <= 8.0),
                    "mass_g": s.get("mass_g"), "dims_mm": s.get("dims_mm"),
                    "price": None if pr.get("value") is None else f"{pr['value']} {pr['currency']}",
                    "buyable_singly": s.get("buyable_singly")}
    return out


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
    # What a current-based estimate is up against at the ankle, standing on one foot: the ankle holds body weight times the centre of
    # mass's lever ahead of it; a planetary drive's friction model (lit.katz-2018-thesis) on that torque is the error.
    cat = sl.catalogue()
    katz = cat["lit.katz-2018-thesis"]
    d.qpos[:] = P["stand"]
    mujoco.mj_forward(m, d)
    ank = d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "ankle_pdflex_right")]
    lever = float(d.subtree_com[0][0] - ank[0])
    hold = float(m.body_mass.sum()) * sl.G * abs(lever)
    err = sl.fig(katz, "static_friction_nm") + sl.fig(katz, "torque_dependent_friction_nm_per_nm") * hold
    out["ankle_on_one_foot"] = {"com_lever_m": lever, "holding_torque_nm": hold, "friction_error_nm": err,
                                "signal_nm": out["stand"]["ankle_pdflex"]["torque_nm"],
                                "error_over_signal": err / out["stand"]["ankle_pdflex"]["torque_nm"],
                                "ten_percent_static_error_nm": sl.fig(katz, "torque_accuracy_pct") / 100.0 * hold,
                                "what": "a 6:1 planetary drive's friction figures applied to the ankle; no figure was read for a screw drive"}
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
    opt = S["foot_options"]["load-cells"]
    lc = load_cells(cat, opt, design, bw, line, opt["cell_capacity_n"])
    lc["centre_of_pressure"] = cop_error(lc, bw, half_len, half_wid)
    lc_alt = load_cells(cat, opt, design, bw, line, opt["alternative_capacity_n"])
    sl.write("contact_force.json", {
        "thresholds": {"force_sigma_n": 8.0, "loaded_foot_n": line, "touchdown_n": reads["thresholds"]["touchdown_n"]},
        "body_weight_n": bw, "sole_half_length_m": half_len, "sole_half_width_m": half_wid,
        "load_cells": lc, "load_cells_larger_range": lc_alt,
        "six_axis": six_axis(cat, design, bw),
        "motor_current": {"line_n": line, "joint_torque_from_line": current_signal(line),
                          "note": "planetary figures from lit.katz-2018-thesis (data/sensors/addendum.yaml); nothing read for a screw drive. lit.bledt-2018-contact-fusion (reference-robots.yaml) reports 99.3 % correct contact detection without foot sensors on a quadruped with low-ratio drives"},
    }, "contact_force.py")


if __name__ == "__main__":
    main()
