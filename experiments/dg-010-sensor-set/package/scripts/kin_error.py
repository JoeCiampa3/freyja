"""Sensor errors pushed through the model: where the centre of mass and the capture point are over the support foot.

For three poses (standing, single support, a double-support step) and each sensor set, the one-sigma error of the centre of mass's
horizontal position over the support sole, its velocity, and the capture point, under three ways of knowing the pelvis attitude:

  ahrs   the IMU's fused roll and pitch (its dynamic accuracy), joints from the encoders;
  flat   the support foot is flat on a level floor, so the leg's encoders give the attitude (no IMU);
  gyro   the flat-foot attitude carried by the rate gyro alone for design.single_support_s.

First-order propagation with numerical Jacobians of sim/models/freyja.xml; independent errors; a maker's accuracy bound is read as a
uniform error (design.accuracy_to_sigma). Writes data/results/kin_error.json. Entry point: python kin_error.py
"""
from __future__ import annotations

import math

import numpy as np

import sensorlib as sl

DELTA = 1e-5
DEG = math.pi / 180.0


def _sole(mujoco, m, d, side):
    """(sole centre on the floor face, rotation) of a foot's box."""
    body = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, f"foot_{side}")
    g = next(i for i in range(m.ngeom) if m.geom_bodyid[i] == body)
    R = d.geom_xmat[g].reshape(3, 3)
    return d.geom_xpos[g] - R[:, 2] * m.geom_size[g][2], R


def _measure(mujoco, m, d, q, side):
    d.qpos[:] = q
    mujoco.mj_kinematics(m, d)
    mujoco.mj_comPos(m, d)
    c, R = _sole(mujoco, m, d, side)
    rel = d.subtree_com[0] - c
    return rel.copy(), (R.T @ rel).copy(), R.copy()


def _flatten(mujoco, m, d, q, h, side):
    """Turn the ankle's flexion until the sole is level front to back (bisection on the sole's forward axis's rise)."""
    adr = h[f"ankle_pdflex_{side}"][0]

    def rise(a):
        qq = q.copy()
        qq[adr] = a
        return _measure(mujoco, m, d, qq, side)[2][2, 0]

    lo, hi = -0.6, 0.6
    flo = rise(lo)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        f = rise(mid)
        if (f > 0) == (flo > 0):
            lo, flo = mid, f
        else:
            hi = mid
    q[adr] = 0.5 * (lo + hi)


def poses(mujoco, m, d, h) -> dict:
    """The three poses. [design]: standing is the model's neutral pose; the step is 0.38 m long (the human step the controller memos
    quote) with straight knees; single support is the right leg at neutral with the left hip 25 deg forward and the knee 60 deg bent."""
    q0 = m.qpos0.copy()
    out = {"stand": q0.copy()}

    def foot_x(q, side):
        d.qpos[:] = q
        mujoco.mj_kinematics(m, d)
        return _sole(mujoco, m, d, side)[0].copy()

    # the sign of hip flexion that carries the foot forward, and of knee flexion that lifts it
    probe = q0.copy()
    probe[h["hip_fe_left"][0]] += 0.1
    s_hip = 1.0 if foot_x(probe, "left")[0] > foot_x(q0, "left")[0] else -1.0
    probe = q0.copy()
    probe[h["knee_left"][0]] += 0.1
    s_knee = 1.0 if foot_x(probe, "left")[2] > foot_x(q0, "left")[2] else -1.0

    q = q0.copy()
    q[h["hip_fe_left"][0]] += s_hip * 25 * DEG
    q[h["knee_left"][0]] += s_knee * 60 * DEG
    out["single"] = q

    hip = d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "hip_fe_right")]
    d.qpos[:] = q0
    mujoco.mj_kinematics(m, d)
    leg = float(d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "hip_fe_right")][2]
                - d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "ankle_pdflex_right")][2])
    a = math.asin(0.19 / leg)
    q = q0.copy()
    q[h["hip_fe_right"][0]] += s_hip * a
    q[h["hip_fe_left"][0]] -= s_hip * a
    for side in sl.SIDES:
        _flatten(mujoco, m, d, q, h, side)
    out["step"] = q
    del hip
    return out


def jacobians(mujoco, m, d, q, h, side):
    """Per hinge: d(horizontal CoM over the sole)/d(angle), attitude held (ahrs) and sole held (flat); and the CoM's height."""
    rel0, flat0, _ = _measure(mujoco, m, d, q, side)
    Ja, Jf = {}, {}
    for name, (adr, _dof) in h.items():
        qq = q.copy()
        qq[adr] += DELTA
        rel, flat, _ = _measure(mujoco, m, d, qq, side)
        Ja[name] = (rel[:2] - rel0[:2]) / DELTA
        Jf[name] = (flat[:2] - flat0[:2]) / DELTA
    return Ja, Jf, rel0


def split_choice(choice):
    """'part@figure' -> (part, figure); a bare part reads accuracy_deg."""
    part, _, figure = choice.partition("@")
    return part, figure or "accuracy_deg"


def angle_sigma_deg(part_or_mode, cat, design, backlash_deg):
    """One-sigma joint angle error (deg) of a joint sensing choice, and where it comes from."""
    k = design["accuracy_to_sigma"]
    if part_or_mode == "none":
        return None, "no sensor"
    if part_or_mode == "motor-only":
        return backlash_deg * k, "the gearbox's backlash only (catalog/actuators/cubemars-ake90-8-kv35.md, 9 arcmin); the angle at power-on is not known"
    part, figure = split_choice(part_or_mode)
    return sl.fig(cat[part], figure) * k, f"{part} {figure}" + (" as installed, uncalibrated" if figure == "accuracy_deg" else " (after the maker's calibration run)")


def speed_sigma_dps(noise_rms_deg, ratio, rate_hz, band_hz, sample_hz):
    """Joint speed noise (deg/s) from an encoder's angle noise: (a) the difference of two samples one control period apart;
    (b) white angle noise sampled at sample_hz, the speed estimate limited to band_hz: sigma_v^2 = (2 pi)^2 sigma^2 B^3 / (3 fs / 2)."""
    naive = math.sqrt(2.0) * noise_rms_deg * rate_hz / ratio
    band = 2 * math.pi * noise_rms_deg * math.sqrt(band_hz ** 3 / (3.0 * sample_hz / 2.0)) / ratio
    return naive, band


def main() -> None:
    mujoco, m, d = sl.load_model()
    h = sl.hinges(mujoco, m)
    cat = sl.catalogue()
    S = sl.sets()
    design, groups = S["design"], S["joint_groups"]
    reads = sl.read("controller_reads.json")
    omega = reads["thresholds"]["lipm_omega_per_s"]
    backlash_deg = 9.0 / 60.0
    motor_enc = cat["encoder.ams-as5047p"]            # [design]: the class of on-axis chip a driver board carries
    inl_deg = sl.fig(motor_enc, "accuracy_deg")       # its nonlinearity, uncompensated (review 2: carried into the capture point)
    motor_noise = sl.fig(motor_enc, "noise_rms_deg")
    driver_sample_hz = 10000.0                         # [design]: the motor encoder read at 10 kHz or faster by the driver
    P = poses(mujoco, m, d, h)
    out = {"design": design, "omega_per_s": omega, "poses": {}, "sets": {}, "sensitivity_mm_per_0p1deg": {},
           "thresholds": {"com_3sigma_mm": 5.0, "capture_3sigma_mm": 15.0, "joint_angle_deg": 0.25},
           "assumptions": {"motor_encoder": "encoder.ams-as5047p", "motor_encoder_noise_rms_deg": motor_noise,
                           "driver_sample_hz": driver_sample_hz, "backlash_deg": backlash_deg}}
    J = {}
    for pname, q in P.items():
        Ja, Jf, rel0 = jacobians(mujoco, m, d, q, h, "right")
        J[pname] = (Ja, Jf, rel0)
        out["poses"][pname] = {"com_over_right_sole_m": rel0, "com_height_m": float(rel0[2])}
        top = sorted(h, key=lambda n: -float(np.linalg.norm(Jf[n])))[:8]
        out["sensitivity_mm_per_0p1deg"][pname] = {n: float(np.linalg.norm(Jf[n]) * 0.1 * DEG * 1000) for n in top}

    for sid, s in S["sets"].items():
        res = {"joint_angle_sigma_deg": {}, "joint_speed_sigma_dps": {}, "poses": {}}
        sig_q, sig_qd = {}, {}
        for name in h:
            g = sl.joint_group(name, groups)
            choice = s["joint_angle"][g]
            sg, why = angle_sigma_deg(choice, cat, design, backlash_deg)
            sig_q[name] = sg
            res["joint_angle_sigma_deg"][g] = {"sigma_deg": sg, "bound_deg": None if sg is None else sg / design["accuracy_to_sigma"],
                                               "from": why, "passes_0p25deg": None if sg is None else bool(sg / design["accuracy_to_sigma"] <= 0.25)}
            if g in ("toe", "locked"):
                # no motor on a passive toe or on a locked joint (review 2): speed from the joint's own sensor, or nothing
                if choice == "none":
                    sig_qd[name] = None
                else:
                    tpart = split_choice(choice)[0]
                    toe_noise = sl.fig(cat[tpart], "noise_rms_deg")
                    if toe_noise is None:
                        # no noise figure read for this encoder: its quantisation step only (LSB / sqrt(12)), a lower bound
                        toe_noise = 360.0 / 2 ** sl.fig(cat[tpart], "resolution_bits") / math.sqrt(12.0)
                    sig_qd[name] = speed_sigma_dps(toe_noise, 1.0, design["control_rate_hz"],
                                                   design["gyro_bandwidth_hz"], driver_sample_hz)[1]
            elif g == "locked" and choice == "none":
                sig_qd[name] = None
            else:
                sig_qd[name] = speed_sigma_dps(motor_noise, S["motor_ratio"][g], design["control_rate_hz"],
                                               design["gyro_bandwidth_hz"], driver_sample_hz)[1]
            res["joint_speed_sigma_dps"][g] = {
                "band_limited": sig_qd[name],
                "naive_difference_at_control_rate": None if g in ("toe", "locked") else speed_sigma_dps(
                    motor_noise, S["motor_ratio"][g], design["control_rate_hz"], design["gyro_bandwidth_hz"], driver_sample_hz)[0]}
        imu = cat[s["imu_pelvis"]]
        att = sl.fig(imu, "roll_pitch_dynamic_deg")
        dens = sl.fig(imu, "gyro_noise_density_dps_rthz")
        bias_dph = sl.fig(imu, "gyro_bias_instability_dph")
        T = design["single_support_s"]
        for pname in P:
            Ja, Jf, rel0 = J[pname]
            hgt = float(rel0[2])

            def rss(Jm, sig):
                tot = np.zeros(2)
                missing = []
                for n in h:
                    if sig[n] is None:
                        missing.append(n)
                        continue
                    tot += (Jm[n] * sig[n] * DEG) ** 2
                return np.sqrt(tot), missing

            pa, miss = rss(Ja, sig_q)
            pf, _ = rss(Jf, sig_q)
            va, vmiss = rss(Ja, sig_qd)
            vf, _ = rss(Jf, sig_qd)
            modes = {}
            # ahrs
            if att is not None:
                p = np.sqrt(pa ** 2 + (hgt * att * DEG) ** 2)
                v = None if dens is None else np.sqrt(va ** 2 + (hgt * dens * math.sqrt(design["gyro_bandwidth_hz"]) * DEG) ** 2)
                modes["ahrs"] = (p, v)
            modes["flat"] = (pf, vf)
            if dens is not None and bias_dph is not None:
                drift_deg = math.sqrt((bias_dph / 3600.0 * T) ** 2 + (dens * math.sqrt(T)) ** 2)
                p = np.sqrt(pf ** 2 + (hgt * drift_deg * DEG) ** 2)
                v = np.sqrt(va ** 2 + (hgt * dens * math.sqrt(design["gyro_bandwidth_hz"]) * DEG) ** 2)
                modes["gyro"] = (p, v)
            row = {}
            for mode, (p, v) in modes.items():
                com = float(np.max(p) * 1000)
                vel = None if v is None else float(np.max(v) * 1000)
                cp = None if v is None else float(math.sqrt(np.max(p) ** 2 + (np.max(v) / omega) ** 2) * 1000)
                # Review 2: the checks above take the larger of the two horizontal axes, because the controller's margin shrinks
                # the support rectangle edge by edge (gates: cop_margin_mm). The radial figure (both axes, root sum) is beside it.
                radial = float(np.linalg.norm(p) * 1000)
                # and the capture point with the motor encoder's uncompensated once-per-turn error on the support ankle's
                # pitch joint moving at 60 deg/s (a sinusoid: rms = amplitude / sqrt 2), which the budget above leaves out
                cp_ripple = None
                if v is not None and inl_deg is not None:
                    extra = np.abs(Jf["ankle_pdflex_right"]) * inl_deg * DEG * 60.0 * DEG / math.sqrt(2.0)
                    vr = np.sqrt(v ** 2 + extra ** 2)
                    cp_ripple = float(3 * math.sqrt(np.max(p) ** 2 + (np.max(vr) / omega) ** 2) * 1000)
                row[mode] = {"com_sigma_mm": com, "com_3sigma_mm": 3 * com, "com_passes": bool(3 * com <= 5.0),
                             "com_3sigma_radial_mm": 3 * radial, "com_radial_passes": bool(3 * radial <= 5.0),
                             "capture_3sigma_mm_with_encoder_ripple_at_60dps": cp_ripple,
                             "velocity_sigma_mm_s": vel, "capture_sigma_mm": cp,
                             "capture_3sigma_mm": None if cp is None else 3 * cp,
                             "capture_passes": None if cp is None else bool(3 * cp <= 15.0)}
            row["joints_without_a_sensor"] = sorted(set(miss) | set(vmiss))
            res["poses"][pname] = row
        res["imu_pelvis"] = {"part": s["imu_pelvis"], "roll_pitch_dynamic_deg": att, "gyro_noise_density_dps_rthz": dens,
                             "gyro_bias_instability_dph": bias_dph,
                             "tilt_one_sigma_needed_for_com_deg": float(5.0 / 3.0 / 1000.0 / J["stand"][2][2] / DEG)}
        out["sets"][sid] = res
    # Review 1: the motor encoder's once-per-turn error. An angle error of amplitude A (deg) at the motor is A / N at the joint and
    # turns at N times the joint's rate, so the joint speed error's amplitude is A (in radians) times the joint speed, whatever N.
    inl = sl.fig(motor_enc, "accuracy_deg")
    out["speed_ripple_from_motor_encoder_inl"] = {
        "inl_deg": inl, "what": "amplitude of the joint speed error at one cycle per motor turn, uncompensated",
        "at_joint_speed_dps": {str(w): inl * DEG * w for w in (60, 120, 200)}}
    # The torque a speed error asks for through the controller's own damping: mass matrix diagonal times gain times the error.
    params = sl.controller_yaml("stand.yaml")["params"]
    d.qpos[:] = P["stand"]
    mujoco.mj_forward(m, d)
    M = np.zeros((m.nv, m.nv))
    mujoco.mj_fullM(m, d, M)
    gates = sl.controller_yaml("gates.yaml")["common"]["torque_sanity_nm"]
    rip = {}
    band = speed_sigma_dps(motor_noise, 8, design["control_rate_hz"], design["gyro_bandwidth_hz"], driver_sample_hz)[1]
    for stem, gain in (("hip_fe", params["posture_kd"]), ("knee", params["knee_kd"]), ("ankle_pdflex", params["posture_kd"])):
        dof = h[f"{stem}_right"][1]
        inertia = float(M[dof, dof])
        rip[stem] = {"inertia_kg_m2": inertia, "gain_per_s": gain,
                     "torque_sigma_nm_from_white_noise": inertia * gain * band * DEG,
                     "torque_amplitude_nm_from_inl_at_120dps": inertia * gain * inl * DEG * 120 * DEG,
                     "gate_torque_sanity_nm": gates[stem]}
    out["torque_ripple_through_damping"] = {
        "what": "first order: the joint's own inertia (mass matrix diagonal, standing, the whole body beyond it) times the gain; no threshold (proposal S2)",
        "joints": rip}
    sl.write("kin_error.json", out, "kin_error.py")


if __name__ == "__main__":
    main()
