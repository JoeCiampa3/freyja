"""hiploads.py (dg-015): the hip's walking demand at 1.4 m/s carried to a hip whose axes run in another order, and the rows of
adr-0009 D4 for each drive of the concept.

The model's hip is flexion (fixed in the pelvis), then adduction, then rotation about the thigh. The concept's hip is turn (about the
vertical, fixed in the pelvis), then side swing (adduction), then flexion, carried by both: the order "YRP". Both are three hinges through
the hip centre, so the same orientation has other angles, and rates and torques map by the pose's own matrix (virtual work), as
vendor/dg-001-hip-arch/hiparch/chain.py does for a turn about the vertical.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/hiploads.py
Writes package/data/hip_loads.json.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(PKG / "vendor/dg-001-hip-arch"))
from hiparch import catalog, chain, curves, demand, layouts, rows  # noqa: E402

catalog.REPO, catalog.CATALOG = REPO, REPO / "catalog/actuators"
curves.REPO, curves.CHARTS = REPO, REPO / "catalog/actuators/actuator-torque-curves"

BASES = ("dataset_direct_fe", "a_filtered")
STATIC = {"stand_static": (1.31, 0.60, 0.00), "rom_sweep": (35.64, 23.42, 0.01)}       # as dg-012's leg_hiplib.py (sim/runs/DIGEST.md)
ETA_CABLE = layouts.CABLE_ETA                 # 0.95 [design], as dg-001 and dg-012
ETA_SCREW = 0.90                              # [design]: a rolled ball screw with its nut and thrust bearings; makers quote 0.90 and up
SPEED_MARGIN = 0.90                           # record 0010 (proposed): the fastest sample at or below this share of the zero-torque speed
AKE90, RI85, RO60 = "cubemars-ake90-8-kv35", "cubemars-ri85-ph-kv85-welded", "cubemars-ro60-kv115-lite"
ORDERS = {"FAR": (chain.A1, chain.A2, chain.A3), "YRP": (chain.A3, chain.A2, chain.A1)}
NAMES = {"FAR": ("flexion", "adduction", "rotation"), "YRP": ("turn", "side swing", "flexion")}


def walk(basis):
    arr, meta = demand.load_export("walk_1p4", PKG / "vendor/dg-001-hip-arch/data")
    return demand.walking_cases(arr, meta, speeds=("1.4",), basis=basis)["1.4"]


def cases(basis):
    return [walk(basis)] + [demand.static_case(k, v) for k, v in STATIC.items()]


def _angles(R, b):
    """The three angles of R = Rot(b1, p1) Rot(b2, p2) Rot(b3, p3) for mutually perpendicular unit axes b (found numerically, exact)."""
    b1, b2, b3 = b
    t = R @ b3                                                    # the last axis as the first two leave it
    s = float(np.cross(b1, b2) @ b3)                              # b1 x b2 = +-b3
    # Rot(b1, p1) Rot(b2, p2) b3 = cos p2 (Rot(b1, p1) b3) + sin p2 (Rot(b1,p1) (b2 x b3)); b2 x b3 = s b1
    p2 = np.arcsin(np.clip(s * (t @ b1), -1.0, 1.0))
    n = np.cross(b1, b3)
    p1 = np.arctan2(t @ n, t @ b3)
    Q = chain.rot(b1, p1) @ chain.rot(b2, p2)
    R3 = np.swapaxes(Q, -1, -2) @ R
    x = b1                                                        # any vector across b3
    p3 = np.arctan2((R3 @ x) @ np.cross(b3, x), (R3 @ x) @ x)
    return np.stack([p1, p2, p3], axis=-1), Q


def to_order(case, order: str):
    """The case in the coordinates of a hip with its hinges in `order`."""
    if order == "FAR":
        return case
    b1, b2, b3 = ORDERS[order]
    q = case.q
    R1, R2 = chain.rot(chain.A1, q[..., 0]), chain.rot(chain.A2, q[..., 1])
    R12 = R1 @ R2
    R = R12 @ chain.rot(chain.A3, q[..., 2])
    p, Q = _angles(R, (b1, b2, b3))
    back = chain.rot(b1, p[..., 0]) @ chain.rot(b2, p[..., 1]) @ chain.rot(b3, p[..., 2])
    assert np.abs(back - R).max() < 1e-9, "the angles do not give the orientation back"
    A = np.stack([np.broadcast_to(chain.A1, q.shape), R1 @ chain.A2, R12 @ chain.A3], axis=-1)
    B = np.stack([np.broadcast_to(b1, q.shape), chain.rot(b1, p[..., 0]) @ b2, Q @ b3], axis=-1)
    M = np.linalg.solve(B, A)
    pd = np.einsum("...ij,...j->...i", M, case.qd)
    tau = np.einsum("...ji,...j->...i", np.linalg.inv(M), case.tau)
    assert np.abs((tau * pd).sum(-1) - (case.tau * case.qd).sum(-1)).max() < 1e-6, "power is not kept"
    static = bool(case.info.get("static"))
    pdd = np.zeros_like(pd) if static else demand.spectral_derivative(pd, case.dt * q.shape[1])
    return replace(case, q=p, qd=pd, qdd=pdd, tau=tau, info=dict(case.info, order=order))


def stats(case, k) -> dict:
    t, w, q = case.tau[:, :, k], case.qd[:, :, k], np.degrees(case.q[:, :, k])
    wt = np.broadcast_to(case.dt[:, None], t.shape)
    return {"peak_nm": round(float(np.abs(t).max()), 1), "peak_pos_nm": round(float(t.max()), 1), "peak_neg_nm": round(float(t.min()), 1),
            "p95_of_stride_peaks_nm": round(float(np.percentile(np.abs(t).max(axis=1), 95)), 1),
            "rms_nm": round(float(np.sqrt((t ** 2 * wt).sum() / wt.sum())), 1), "speed_max_rad_s": round(float(np.abs(w).max()), 2),
            "angle_deg": [round(float(q.min()), 1), round(float(q.max()), 1)], "power_max_w": round(float((t * w).max()), 0)}


# ---- a wheel on a rope: a constant ratio
def wheel_rows(unit, tc, k, n, eta=ETA_CABLE) -> dict:
    out = {}
    for c in tc:
        lay = layouts.Layout("one", np.diag([n, n, n]), [unit] * 3, [eta] * 3, ["1", "2", "3"])
        t, w = rows.port_trials(c, lay)
        r = rows.unit_rows(unit, t[:, :, k], w[:, :, k], c.dt)
        for row in rows.CLOSING:
            out[row] = max(out.get(row, -1.0), r[row])
        if c.name.startswith("walk"):
            out["u_speed"] = r["u_speed"]
    out["u"] = max(out[row] for row in rows.CLOSING)
    return {a: round(float(b), 4) for a, b in out.items()}


def pick_ratio(unit, tc, k) -> float:
    """dg-012's rule: the largest ratio that keeps the walk's fastest sample at or below SPEED_MARGIN of the zero-torque speed, down to 0.05."""
    wmax = float(np.abs(tc[0].qd[:, :, k]).max())
    return float(np.floor(SPEED_MARGIN * unit.w_free / wmax / 0.05) * 0.05)


# ---- a screw on a crank: the ratio moves with the angle
def screw_port(c, k, unit, arm_mm, lead_mm, zero_deg=0.0, eta=ETA_SCREW):
    """(torque, speed) at the motor for mechanism axis k driven through a crank of `arm_mm` whose arm is full at `zero_deg` and falls as the
    cosine of the angle from there, and a screw of `lead_mm` a turn. Efficiency by the direction of power, then the rotor's inertia."""
    th = c.q[:, :, k] - np.radians(zero_deg)
    arm = arm_mm * 1e-3 * np.cos(th)                               # m: the screw's speed per joint rate
    g = 2 * np.pi / (lead_mm * 1e-3) * arm                         # motor rate per joint rate
    w = g * c.qd[:, :, k]
    static = bool(c.info.get("static"))
    wd = np.zeros_like(w) if static else demand.spectral_derivative(w, c.dt * c.q.shape[1])
    t = c.tau[:, :, k] / g
    t = np.where(t * w > 0, t / eta, t * eta) + unit.inertia * wd + unit.friction * np.sign(w)
    force = c.tau[:, :, k] / arm
    return t, w, force


def screw_rows(unit, tc, k, arm_mm, lead_mm, zero_deg=0.0) -> dict:
    out, fmax, travel = {}, 0.0, None
    for c in tc:
        t, w, f = screw_port(c, k, unit, arm_mm, lead_mm, zero_deg)
        r = rows.unit_rows(unit, t, w, c.dt)
        for row in rows.CLOSING:
            out[row] = max(out.get(row, -1.0), r[row])
        fmax = max(fmax, float(np.abs(f).max()))
        if c.name.startswith("walk"):
            out["u_speed"] = r["u_speed"]
            out["motor_rpm_max"] = float(np.abs(w).max()) * 60 / (2 * np.pi)
    out["u"] = max(out[row] for row in rows.CLOSING)
    out["screw_force_walk_max_n"] = fmax
    return {a: round(float(b), 4) for a, b in out.items()}


def main() -> int:
    doc = {"schema": "dg-015-hip-loads/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/hiploads.py",
           "factors": rows.FACTORS, "eta": {"cable": ETA_CABLE, "screw": ETA_SCREW}, "demand": {}, "drives": {}}
    ake = {v: slow(catalog.load(AKE90, 48, "chart"), v) for v in (48.0, 43.2)}
    kits = {name: {v: slow(catalog.load(uid, 48, "two_point").with_trep(catalog.load(uid, 48, "two_point").t_pk, "adr-0046: a gearless kit, T_rep = T_mom"), v)
                   for v in (48.0, 43.2)} for name, uid in (("RI85", RI85), ("RO60 lite", RO60))}
    for order in ORDERS:
        doc["demand"][order] = {}
        for basis in BASES:
            w = to_order(walk(basis), order)
            doc["demand"][order][basis] = {NAMES[order][k]: stats(w, k) for k in range(3)}
    # the concept's drives, order YRP
    k_turn, k_swing, k_flex = 0, 1, 2
    geo = json.loads((PKG / "data/screw_geometry.json").read_text(encoding="utf-8"))
    for basis in BASES:
        tc = [to_order(c, "YRP") for c in cases(basis)]
        d = doc["drives"][basis] = {}
        n = pick_ratio(ake[48.0], tc, k_flex)
        d["flexion: AKE90-8 on a rope wheel"] = {"ratio_by_rule": n, "at_48V": wheel_rows(ake[48.0], tc, k_flex, n), "at_43V2": wheel_rows(ake[43.2], tc, k_flex, n),
                                                  "window_48V": window(ake[48.0], tc, k_flex), "window_43V2": window(ake[43.2], tc, k_flex)}
        tm = [chain.to_chain(c, 0.0) for c in cases(basis)]
        d["reference: flexion first (the model's order), AKE90-8"] = {"ratio_by_rule": pick_ratio(ake[48.0], tm, 0), "at_48V": wheel_rows(ake[48.0], tm, 0, pick_ratio(ake[48.0], tm, 0))}
        for axis, k in (("turn", k_turn), ("side swing", k_swing)):
            g = geo[axis]
            for kit in kits:
                d[f"{axis}: {kit} on a {g['lead_mm']} mm screw, crank {g['arm_mm']} mm"] = {
                    "at_48V": screw_rows(kits[kit][48.0], tc, k, g["arm_mm"], g["lead_mm"], g["zero_deg"]),
                    "at_43V2": screw_rows(kits[kit][43.2], tc, k, g["arm_mm"], g["lead_mm"], g["zero_deg"])}
    doc["units"] = {"AKE90-8": {"t_rep": ake[48.0].t_rep, "t_mom": ake[48.0].t_mom, "w_free_rad_s": round(ake[48.0].w_free, 2)},
                    **{k: {"t_rep": v[48.0].t_rep, "t_cont": v[48.0].t_cont, "w_free_rad_s": round(v[48.0].w_free, 1), "inertia_kgm2": v[48.0].inertia} for k, v in kits.items()}}
    (PKG / "data/hip_loads.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for order in ORDERS:
        for basis in BASES:
            for nm, s in doc["demand"][order][basis].items():
                print(f"{order} {basis:18s} {nm:11s} peak {s['peak_nm']:6.1f} p95 {s['p95_of_stride_peaks_nm']:6.1f} rms {s['rms_nm']:5.1f} speed {s['speed_max_rad_s']:5.2f} angle {s['angle_deg']}")
    for basis in BASES:
        for nm, r in doc["drives"][basis].items():
            a = r["at_48V"]
            b = r.get("at_43V2", {})
            print(f"{basis:18s} {nm:58s} u48 {a['u']:7.3f} u43 {b.get('u', float('nan')):7.3f}  {r.get('ratio_by_rule', '')} {r.get('window_48V', '')} {r.get('window_43V2', '')}")
    return 0


def slow(u, v):
    """The unit at a lower bus: every speed of its boundary scaled by v / 48 (dg-012's sensitivity; record 0028 has not fixed the minimum bus)."""
    if abs(v - 48.0) < 1e-9:
        return u
    f = v / 48.0
    return replace(u, w_noload=u.w_noload * f, w_rated=u.w_rated * f, curve=None if u.curve is None else (u.curve[0], tuple(f * w for w in u.curve[1])))


def window(unit, tc, k, lo=1.5, hi=8.0) -> list | None:
    ok = [round(n, 2) for n in np.arange(lo, hi + 1e-9, 0.05) if wheel_rows(unit, tc, k, float(n))["u"] <= 1.0]
    return [ok[0], ok[-1]] if ok else None


if __name__ == "__main__":
    sys.exit(main())
