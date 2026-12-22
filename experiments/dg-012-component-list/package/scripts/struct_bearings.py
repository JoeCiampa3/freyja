"""dg-012 helper struct: main joint bearings. Run after struct_sections.py -> data/derived/struct_bearings.json

Loads. A cable, rod or screw drive pulls on its joint, so the drive force at the joint's lever arm is a real bearing load; the ground force
(largest vertical force of the 1.4 m/s strides, method A, foot weight not taken off) is the body weight share. The torques of the other axes
cross a hinge as a couple on the bearing pair: M / spacing. No joint contact force is in the repo; these are the sums below, all peaks at once.
Static: 0053 ceilings, s0 = C0 / P0 >= 1.5 (my choice: 0019 gives no bearing factor; 0037 D2d uses 1.0 for falls, THK 1 to 2 for normal load).
Where a shortlisted motor's peak is above the ceiling (the hip), s0 >= 1.5 is asked at that peak too. Knee and ankle bores are held at 20 mm
or more: a 12 mm pin would be overstressed in bending.
Life: ISO 281, a1 0.25 at 99 % (legs, pelvis), 0.64 at 95 % (arm) from 0019 D2; N = 5e7 strides, 5e7 arm swings, 1e6 lifts; the turning is
summed from the strides themselves. Rolling bearings that only rock wear in ways ISO 281 does not cover. Falls bypass the bearings (0037 D5).
"""
import json, math
from pathlib import Path
import numpy as np
PKG = Path(__file__).resolve().parents[1]
S = json.loads((PKG / "data/derived/struct_sections.json").read_text())
arm = json.loads((PKG / "data/derived/arm_forces.json").read_text()); leg = json.loads((PKG / "data/derived/leg_forces.json").read_text())
C4, DM = S["ceilings_nm"], S["demands_dataset_basis_nm"]; FZ = S["ground_force_n"]["max"]; PK = leg["joint_torque_at_motor_peak_nm"]
# name: d, D, B, C, C0 [kN], mass kg (None: not published, estimated as 65 % solid steel ring), family, source
CAT = {
    "6806": (30, 42, 7, 5.2, 3.65, .024, "ball", "NSK, data/maker-extracts/spine-r4/bearings.md B2"), "6905": (25, 42, 9, 7.75, 4.55, .042, "ball", "NSK, bearings.md B2"),
    "6906": (30, 47, 9, 7.95, 5.0, .052, "ball", "NSK, bearings.md B2"), "6908": (40, 62, 12, 15.0, 10.0, .112, "ball", "NSK page"), "6008": (40, 68, 15, 18.4, 11.5, .19, "ball", "NSK page"),
    "6910": (50, 72, 12, 16.0, 11.7, .135, "ball", "NSK sheet at RS"), "32006 X": (30, 55, 17, 40.5, 44., None, "roller", "SKF at RS 506-220"), "32008 X": (40, 68, 19, 60., 71., None, "roller", "SKF at RS 506-769"),
    "NKI 12/16": (12, 24, 16, 11.7, 15.3, None, "roller", "SKF at RS 207-8733"), "NKI 20/16": (20, 32, 16, 15.4, 24.5, None, "roller", "SKF at RS 207-8734"), "NKI 25/20": (25, 38, 20, 24.6, 42.5, None, "roller", "SKF at RS 209-2397"),
    "RB3010": (30, 55, 10, 7.35, 8.36, .12, "crossed", "THK catalogue"), "RB3510": (35, 60, 10, 7.64, 9.12, .13, "crossed", "THK catalogue"), "RB4010": (40, 65, 10, 8.33, 10.6, .16, "crossed", "THK catalogue"),
    "RB5013": (50, 80, 13, 16.7, 20.9, .27, "crossed", "THK catalogue"), "RU42": (20, 70, 12, 7.35, 8.35, .29, "crossed", "THK catalogue"), "RU66": (35, 95, 15, 17.5, 22.3, .62, "crossed", "THK catalogue"), "RU85": (55, 120, 15, 20.3, 29.5, 1.0, "crossed", "THK catalogue")}
DP = {"RB3010": 41.5, "RB3510": 46.5, "RB4010": 51.5, "RB5013": 64, "RU42": 41.5, "RU66": 66, "RU85": 85}


def shape(npz, ratio):
    z = np.load(PKG / "data/trials" / npz); t = np.abs(z["torque"]); w = np.abs(z["speed"])
    return float((np.nanmean(t ** 3)) ** (1 / 3) / np.nanmax(t)), float(np.nanmean(np.nansum(w, 1)) * float(z["dt"]) / ratio / (2 * math.pi))
def vend(n, f, tau, sp):
    j = json.loads((PKG / f"vendor/{n}/data/{f}_trials.json").read_text()); a = np.load(PKG / f"vendor/{n}/data/{f}_trials_1p4.npy").astype(float); c = j["channels"]
    g = lambda k: np.abs(a[:, c.index(k)] * j["scales"][k]); t = g(tau); rows = next(iter([v for v in [j["speeds"]["1.4"]["rows"]]]))
    T = np.array([r["duration_s"] for r in rows]); w = g(sp)
    return float(np.mean(t ** 3) ** (1 / 3) / t.max()), float(np.mean(w.mean(1) * T) / (2 * math.pi)), g
s1, r1 = shape("leg_hip_axis1_walk_d.npz", 3.35); s2, r2 = shape("leg_hip_axis2_walk_d.npz", 4.2); s3, r3 = shape("leg_hip_rot_cable3_walk_d.npz", 3.0)
sk, rk, gk = vend("dg-002-knee", "knee", "tau_d_nm", "speed_rad_s"); sa, ra, ga = vend("dg-004-ankle", "ankle", "pf_tau_d_nm", "pf_speed_rad_s")
fzcm = float(np.mean(gk("fz_a_n") ** 3) ** (1 / 3)); iecm = float(np.mean(ga("ie_tau_a_nm") ** 3) ** (1 / 3))
A4, SH, HOLD = arm["structure_ceiling_Nm"], arm["actuator_port_peak_Nm"], arm["static_hold_Nm"]
H = math.hypot
cable = leg["cable_tension_n"]; rw = {k: cable[v]["wheel_od_mm"] / 2 for k, v in (("hip1", "hip1_cable"), ("hip2", "hip2_cable"), ("hiprot", "hiprot_cable"))}
fk = 398.374 / (398.374 + 407.835); iemax = leg["ankle"]["inversion_A_unverified"]["peak_max"]; addmax = leg["hip_model_hinges"]["dataset_direct_fe"]["adduction"]["peak_max"]
Mkn = addmax + (iemax - addmax) * fk; addcm = leg["hip_model_hinges"]["dataset_direct_fe"]["adduction"]["rms"] * 1.25   # cubic mean from rms, 1.25 is an estimate
LF_ = 259.627 / 515.049
# position: spacing b, static (F radial N, M N m, Fa N), motor-peak static, life blocks [(F, M, million turns)], reliability, least bore, most outside, notes
POS = {
  "hip-axis1": dict(seg="pelvis", b=50, st=(C4["hip1"] * 1e3 / rw["hip1"] + FZ, H(C4["hip2"], C4["hiprot"]), 0), pk=(PK["hip_axis1"] * 1e3 / rw["hip1"] + FZ, H(PK["hip_axis2"], PK["hip_rotation_cable3"])),
      life=[(s1 * DM["hip1"] * 1e3 / rw["hip1"] + fzcm, H(s2 * DM["hip2"], s3 * DM["hiprot"]), 50 * r1)], a1=.25, bore=20, od=70),
  "hip-axis2": dict(seg="thigh", b=50, st=(C4["hip2"] * 1e3 / rw["hip2"] + FZ, H(C4["hip1"], C4["hiprot"]), 0), pk=(PK["hip_axis2"] * 1e3 / rw["hip2"] + FZ, H(PK["hip_axis1"], PK["hip_rotation_cable3"])),
      life=[(s2 * DM["hip2"] * 1e3 / rw["hip2"] + fzcm, H(s1 * DM["hip1"], s3 * DM["hiprot"]), 50 * r2)], a1=.25, bore=20, od=70),
  "hip-rotation": dict(seg="thigh", b=60, st=(C4["hiprot"] * 1e3 / rw["hiprot"], H(C4["hip1"], C4["hip2"]), FZ), pk=(PK["hip_rotation_cable3"] * 1e3 / rw["hiprot"], H(PK["hip_axis1"], PK["hip_axis2"])),
      life=[(s3 * DM["hiprot"] * 1e3 / rw["hiprot"], H(s1 * DM["hip1"], s2 * DM["hip2"]), 50 * r3)], a1=.25, bore=20, od=80),
  "knee": dict(seg="thigh", b=65, st=(C4["knee"] / .030 + FZ, Mkn, 0), pk=(leg["knee_screw"]["ri85"]["at_motor_peak"] + FZ, Mkn), life=[(sk * leg["knee"]["D"]["peak_max"] / .030 + fzcm, addcm, 50 * rk)], a1=.25, bore=20, od=50),
  "ankle": dict(seg="shank", b=28, st=(C4["ankle"] / .036 + FZ, iemax, 0), pk=(leg["ankle_screw"]["ro60x3"]["at_motor_peak"] + FZ, iemax), life=[(sa * DM["ankle"] / .036 + fzcm, iecm, 50 * ra)], a1=.25, bore=20, od=42),
  "shoulder-pitch": dict(seg="thorax", b=28, st=(A4["pitch"] / .02894 + 190, H(A4["roll"], A4["yaw"]), 0), life=[(SH["pitch"] / .02894 + 190, H(SH["roll"], SH["yaw"]), 1 * 300 / 360), (HOLD["pitch"] / .02894 + 190, HOLD["roll"], 50 * 60 / 360)], a1=.64, bore=18, od=57.9),
  "shoulder-roll": dict(seg="thorax", b=28, st=(A4["roll"] / .02894 + 290, H(A4["pitch"], A4["yaw"]), 0), life=[(SH["roll"] / .02894 + 290, H(SH["pitch"], SH["yaw"]), 1 * 300 / 360), (HOLD["roll"] / .02894 + 290, HOLD["pitch"], 50 * 60 / 360)], a1=.64, bore=10, od=57.9),
  "shoulder-yaw": dict(seg="upper_arm", b=30, st=(0, H(A4["pitch"], A4["roll"]), 35), life=[(0, H(SH["pitch"], SH["roll"]), 1 * 300 / 360), (0, H(HOLD["pitch"], HOLD["roll"]), 50 * 60 / 360)], a1=.64, bore=20, od=57),
  "elbow": dict(seg="upper_arm", b=25, st=(A4["elbow"] / .018, H(A4["yaw"], A4["roll"] * LF_), 0), life=[(SH["elbow"] / .018, H(SH["yaw"], SH["roll"] * LF_), 1 * 300 / 360), (HOLD["elbow"] / .018, HOLD["roll"] * LF_, 50 * 60 / 360)], a1=.64, bore=10, od=40)}


def check(n, p):
    d, D, B, C, C0, mk, fam, src = CAT[n]; one = fam == "crossed"
    if d < p["bore"] or D > p["od"] or (fam == "roller" and n.startswith("NKI") and p["st"][2] > 0): return None
    if one: load = lambda F, M: F + 2e3 * M / DP[n]
    else:
        if B > p["b"]: return None
        load = lambda F, M: F / 2 + M * 1e3 / p["b"]
    P0 = load(p["st"][0], p["st"][1]) + .44 * p["st"][2]; q = 3 if fam == "ball" else 10 / 3
    use = sum(t / (p["a1"] * (C * 1e3 / load(F, M)) ** q) for F, M, t in p["life"]); k = 1 if one else 2
    m = mk if mk else round(.65 * math.pi / 4 * (D * D - d * d) * B * 7.85e-6, 3)
    r = dict(bearing=n, count=k, d=d, D=D, B=B, size_mm=dict(bore=d, outside=D, width=B), C_kn=C, C0_kn=C0, mass_kg=m, mass_note="" if mk else "not published on the page read; 65 % solid steel ring", source=src, P0_n=round(P0), s0=round(C0 * 1e3 / P0, 2),
             life_used=round(use, 3), volume_l=round(k * math.pi / 4 * D * D * B / 1e6, 4), passes=bool(C0 * 1e3 / P0 >= 1.5 and use <= 1))
    if "pk" in p: r["s0_at_motor_peak"] = round(C0 * 1e3 / (load(*p["pk"]) + .44 * p["st"][2]), 2); r["passes"] = r["passes"] and r["s0_at_motor_peak"] >= 1.5
    if not one: r["pin_stress_mpa_solid"] = round(P0 * (B / 2 + 4) / (math.pi / 32 * d ** 3), 1)      # pin held 4 mm past the bearing's face
    return r


res = {}
for k, p in POS.items():
    al = sorted([x for x in (check(n, p) for n in CAT) if x], key=lambda x: x["volume_l"]); ok = [x for x in al if x["passes"]]
    res[k] = dict(segment=p["seg"], spacing_mm=p["b"], static=dict(radial_n=round(p["st"][0]), moment_nm=round(p["st"][1], 1), axial_n=round(p["st"][2])), life_blocks=[dict(radial_n=round(F), moment_nm=round(M, 1), million_turns=round(t, 2)) for F, M, t in p["life"]],
                  pick=ok[0] if ok else None, others=[x for x in al if not ok or x is not ok[0]])
    b8 = next((x for x in al if x["bearing"] == "6008"), None)      # the largest deep-groove ball bearing tried at the hip, plainly (review 2)
    if k.startswith("hip") and b8: res[k]["ball_6008_static_safety"] = dict(at_ceilings=b8["s0"], at_motor_peak=b8["s0_at_motor_peak"], needed=1.5)
(PKG / "data/derived/struct_bearings.json").write_text(json.dumps(res, indent=1) + "\n")
if __name__ == "__main__":
    for k, r in res.items():
        print(k, r["static"], r["life_blocks"]); print("   PICK", r["pick"] and {a: r["pick"][a] for a in ("bearing", "count", "P0_n", "s0", "life_used", "volume_l", "mass_kg")}, r["pick"] and r["pick"].get("s0_at_motor_peak"))
        for x in r["others"]: print("    ", x["bearing"], x["s0"], x["life_used"], x["passes"])
