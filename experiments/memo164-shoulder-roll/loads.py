"""Memo 164, loads: how hard each motor works at a given straight wheel-to-wheel ratio (no stepped idler), with 1 kg, walking, 222 deg/s empty and
the slow-down. Every row goes through memo 161's own screen (analysis/shoulder_motor_class.py). Writes data/loads.json. usage: loads.py"""
import json

import numpy as np

from frame import HERE, ROOT
import shoulder_motor_class as mc
import shoulder_packaging as sp

G9 = 9.81
ETAS = (0.95, 0.90, 0.80)
RATIOS = (1.0, 1.5, 1.76, 1.92, 2.13, 2.5, 2.7, 2.93, 3.07, 3.2, 3.5, 4.0)


def setup():
    ctx = sp.Context(ROOT)
    el = mc.gimbal_element()
    cs = {"loaded": mc.slowed(ctx, 180.0, "design"), "unloaded": mc.slowed(ctx, 221.8, "none")} | {f"runs_{n}": mc.run_case(el, n) for n in ("loaded", "unloaded")}
    static = {a: float(ctx.dem.static[a]) for a in (1, 2)}
    return ctx, cs, static


def util(ctx, cs, static, unit, axis, N, eta):
    e = next(e for e in ctx.entries if e["id"] == unit)
    H = {n: mc.hull(c, axis, 0.0) for n, c in cs.items()}
    b = sp.scan(e, H, static[axis], [N], eta, 1.0, ctx.factors, ctx.gearless(e))
    return round(float(b["worst_u"]), 3), b["worst_row"]


def with_rider(cs, static, mass, arm_mm, own_inertia):
    """Pitch must also swing a mass that rides on the pitch segment. Gravity is taken at its worst angle always, and with the arm's torque's sign:
    an upper bound."""
    Tg, J = mass * G9 * arm_mm / 1e3, mass * (arm_mm / 1e3) ** 2 + own_inertia
    out, peak_in = {}, 0.0
    for n, c in cs.items():
        qdd = np.gradient(c["qdot"][:, 0], c["s"], axis=1) / np.asarray(c["durations_s"])[:, None]
        t = c["tau"].copy()
        t[:, 0] = t[:, 0] + np.sign(t[:, 0]) * Tg + J * qdd
        peak_in = max(peak_in, float(np.abs(J * qdd).max()))
        out[n] = {**c, "tau": t}
    return out, {**static, 1: static[1] + Tg}, {"gravity_Nm": round(Tg, 3), "inertia_peak_Nm": round(peak_in, 3)}


if __name__ == "__main__":
    ctx, cs, static = setup()
    out = {"peaks_Nm": {n: np.abs(c["tau"]).max((0, 2)).round(2).tolist() for n, c in cs.items()},
           "peak_speed_deg_s": {n: np.degrees(np.abs(c["qdot"]).max((0, 2))).round(0).tolist() for n, c in cs.items()}, "static_Nm": static, "u": {}}
    for unit, axis in (("cubemars-ake60-8-kv80", 1), ("cubemars-ake80-8-kv30", 1), ("cubemars-ake80-8-kv30", 2), ("cubemars-ake60-8-kv80", 2)):
        for eta in ETAS:
            out["u"][f"{unit[9:16]}|{'pitch' if axis == 1 else 'roll'}|{eta}"] = {str(N): util(ctx, cs, static, unit, axis, N, eta) for N in RATIOS}
    # the riding roll motor: 0.57 kg, and 0.72 kg with a bracket [design, +0.15 kg], its middle 41 to 44 mm off the pitch axis (rider.py)
    out["rider"] = {}
    out["pitch_alone_at_3.07"] = {str(eta): util(ctx, cs, static, "cubemars-ake60-8-kv80", 1, 3.07, eta) for eta in ETAS}
    for arm in (41.0, 44.0):                               # on the roll axis; geared 3:1 (data/rider-AKE80-8-real-0.json)
        J0 = 0.72 * (3 * 0.0435 ** 2 + 0.032 ** 2) / 12
        c2, s2, info = with_rider(cs, static, 0.72, arm, J0)
        out["rider"][f"{arm:g} mm"] = info | {f"pitch AKE60-8 at 3.07:1, {eta}": util(ctx, c2, s2, "cubemars-ake60-8-kv80", 1, 3.07, eta) for eta in ETAS}
    (HERE / "data/loads.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out["u"].items():
        print(k, {a: b[0] for a, b in v.items()})
    print({k: v for k, v in out.items() if k != "u"})
