"""dg-012 leg: sizes the drive parts from the mapped loads and writes the leg's component rows, shortlists, load basis and forces file.

Run from the repo root, after leg_map_hip.py, leg_map_knee.py and leg_map_ankle.py:
    python experiments/dg-012-component-list/package/scripts/leg_build.py            sizes, rows, load basis, shortlists without margins
    python experiments/dg-012-component-list/package/scripts/margins.py --only leg-... (called by this script for its own five files)
Writes data/derived/leg_parts.json, data/derived/leg_forces.json, data/components/leg-*.yaml, data/shortlists/leg-*.yaml, data/load_basis/leg.yaml.

Sizing rules (all here, none tuned): rope Marlow D12 DM20, breaking loads and sheave ratio D/d = 10 from data/shoulder/inputs/packaging.yaml; the
smallest rope that breaks at 3 or more times the largest unfactored 1.4 m/s tension AND above the unit's datasheet peak torque (0019 D1(a)); motor
drum at exactly 10 d, joint wheel = drum x ratio. Then as many parallel strands of it as stand 2 x the tension at motor peak torque (r1_cable_strength.py:
adr-0019 D1(a) and D2). Drum width = strands x (motor turns + 3 dead wraps) x 1.1 d + 4 mm of flange. Aluminium 2700, steel 7850 kg/m3.
"""
import json
import math
import subprocess
import sys

import numpy as np
import yaml

import margins as MG
import r1_cable_strength as RC
from leg_hiplib import PKG, REPO

AL, ST = 2.7e-6, 7.85e-6            # kg/mm3
H, K, A = (json.loads((PKG / f"data/derived/leg_{x}.json").read_text()) for x in ("hip", "knee", "ankle"))
pack = yaml.safe_load((REPO / "data/shoulder/inputs/packaging.yaml").read_text())["cable"]
ROPES = list(zip(pack["diameter"]["value"], [1000 * v for v in pack["breaking_load"]["value"]]))
DRV = {d["id"]: d for d in yaml.safe_load((PKG / "data/drivers.yaml").read_text())["drivers"]}
ODR = DRV["drv.odrive-pro"]
TRAVEL = {"axis1": 148.4 + 38.3, "axis2": 52.6 + 49.2, "axis3": 54.0 + 96.6}      # deg, record 0010 D1(e) (dg-001 results/turned_final_chart.json)
P, F, ROWS = {}, {}, {"thigh": [], "pelvis": [], "shank": [], "foot": []}
SEG = {k: f"seg.{k}" for k in ROWS}
M139 = "vendor/dg-010-sensor-set/sensor-list.md (memo 139; sizes marked est there)"
FX29 = "vendor/dg-010-sensor-set/data/sensors/addendum.yaml#foot.te-fx29-100lbf (memo 139)"
r3 = lambda x: round(float(x), 3)


def row(seg, slug, part, shape=None, mass=None, src="", kind="estimate", *, count=1, vol=None, at="free", status="estimated", obtain="in-house", harm="no", opt="", note="", blocker="", dep=(), rng=None):
    r = dict(id=f"{seg}.{slug}", segment=SEG[seg], part=part, count=count)
    if shape: r["shape"] = shape
    if vol is not None: r["volume_l"] = r3(vol) if vol >= 0.001 else round(vol, 5)
    if mass is not None: r["mass_kg"] = r3(mass)
    if rng: r["range"] = rng
    r.update(located_by=at, source=src, source_kind=kind, status=status, blocker=blocker, depends_unreviewed=list(dep), option_of=opt, obtain=obtain, in_harmonia=harm, note=note)
    ROWS[seg].append(r)
    return r["id"]


cyl = lambda d, l: dict(type="cylinder", diameter=r3(d), length=r3(l))
der = lambda key: f"scripts/leg_build.py -> data/derived/leg_parts.json#{key}"
vcyl = lambda d, l: math.pi / 4 * d * d * l


def cable_stage(key, axis, n, joint_peak, units=1, t_pk=170.0, seg_sum=None):
    """Rope, drum and wheel for `units` drums sharing one joint wheel."""
    turns = TRAVEL[axis] * n / 360
    for d, mbl in ROPES:
        rm = 5 * d; rj = rm * n
        t = joint_peak / units / (rj / 1000); tpk = t_pk / (rm / 1000)
        if mbl >= 3 * t and mbl > tpk: break
    ns = RC.strands_for(t_pk, rm, mbl); wide = lambda q, dd: q * (turns + 3) * 1.1 * dd + 4
    w = wide(ns, d)
    small = []
    for dd, bl in ROPES[:4]:          # every stock rope with the fewest strands (up to four, to show the smallest wheel) that closes the row
        q = RC.strands_for(t_pk, 5 * dd, bl, 4); small.append(dict(rope_mm=dd, strands=q, drum_od_mm=10 * dd, wheel_od_mm=10 * dd * n, width_mm=wide(q, dd), u=RC.use(1000 * t_pk / (5 * dd), bl, q)))
    L = 2 * ns * (150 + math.pi * 2 * rm * 3 + math.pi * rj)     # two runs a strand: 150 mm between centres [est.], three dead wraps, half the wheel
    was = wide(1, d)
    P[key] = dict(ratio=n, units=units, strands=ns, u_at_motor_peak=RC.use(tpk, mbl, ns), before=dict(strands=1, width_mm=was, u_at_motor_peak=RC.use(tpk, mbl, 1)), corner_radius_mm=math.hypot(rj, w / 2), rope_mm=d, breaking_n=mbl, drum_od_mm=2 * rm, wheel_od_mm=2 * rj, width_mm=w, tension_demand_n=t, tension_at_motor_peak_n=tpk, sf_on_demand=ns * mbl / t, sf_on_motor_peak=ns * mbl / tpk,
                  motor_turns=turns, drum_kg=vcyl(2 * rm, w) * AL, wheel_kg=0.45 * vcyl(2 * rj, w) * AL, rope_length_mm=L, rope_volume_l=vcyl(d, L) / 1e6, rope_kg=vcyl(d, L) * 0.97e-6,
                  bearing_radial_n=t * 1.2, choices=small)
    return P[key]


def ake90_cable(seg, slug, opt, key, axis, n, peak, units, count, nm, wheel_at, motor_harm="yes"):
    """Whole set for AKE90-8 through a cable stage. count = how many of each per listed segment (2 in the midline pelvis)."""
    c = cable_stage(key, axis, n, peak, units)
    u = units * count
    ids = {}
    ids["motor"] = [row(seg, f"{slug}.motor", f"{nm}, CubeMars AKE90-8 KV35", cyl(107.5, 43.5), 1.4, "catalog/actuators/cubemars-ake90-8-kv35.md", "repo", count=u, obtain="buy-single", harm=motor_harm, opt=opt,
                        note="483.90 USD for one. No driver, no encoder. Heat at 1.4 m/s is small (thermal row about 0.2)")]
    ax1 = axis == "axis1"           # Harmonia carries one lump for the axis 1 stage
    hs, lump = ("volume-only", ". Harmonia carries it only inside its 0.6 l, 0.6 kg `cable-stages` lump (bodyplan/splits/jnt.hip.yaml)") if ax1 else ("no", "")
    ids["drivetrain"] = [
        row(seg, f"{slug}.drum", f"Motor drum {c['drum_od_mm']:.0f} mm, aluminium", cyl(c["drum_od_mm"], c["width_mm"]), c["drum_kg"], der(f"{key}/drum_od_mm"), count=u, at=f"neighbour: {seg}.{slug}.motor", opt=opt, harm=hs, note=f"10 x the {c['rope_mm']} mm rope, grooved for {c['strands']} strands side by side" + lump),
        row(seg, f"{slug}.wheel", f"Joint wheel {c['wheel_od_mm']:.0f} mm, {n}:1", cyl(c["wheel_od_mm"], c["width_mm"]), c["wheel_kg"], der(f"{key}/wheel_od_mm"), count=count, at="axis: jnt.hip", opt=opt, harm=hs,
            note=f"A full disc is listed; a sector covering the travel would do on axes 1 and 2. Mass at 45 % fill [est.]. Not placed. The earlier fit kept a ball of 45 mm RADIUS free at the joint, with 4.1 mm to spare, and found no place for a 55 mm one (1.9 mm short); no search has held a wheel. This wheel's radius is {c['wheel_od_mm']/2:.1f} mm and its rim corner is {c['corner_radius_mm']:.1f} mm from the joint centre" + lump,
            rng=[dict(assumes=f"{x['strands']} x {x['rope_mm']} mm rope, drum {x['drum_od_mm']:.0f} mm, wheel radius {x['wheel_od_mm']/2:.1f} mm, {x['width_mm']:.0f} mm wide: 2 x motor peak takes {x['u']:.2f} of the break", volume_l=r3(vcyl(x["wheel_od_mm"], x["width_mm"]) / 1e6), mass_kg=r3(0.45 * vcyl(x["wheel_od_mm"], x["width_mm"]) * AL)) for x in c["choices"]]),
        row(seg, f"{slug}.rope", f"Rope pair, {c['strands']} strands a side, Marlow D12 DM20 {c['rope_mm']} mm", None, c["rope_kg"], der(f"{key}/rope_volume_l"), vol=c["rope_volume_l"], count=u, at=f"neighbour: {seg}.{slug}.drum", obtain="buy-single", opt=opt, harm=hs,
            note=f"Tension {c['tension_demand_n']:.0f} N at the 1.4 m/s peak, {c['tension_at_motor_peak_n']:.0f} N at motor peak torque, against {c['breaking_n']:.0f} N a strand; 2 x that is {c['u_at_motor_peak']:.2f} of the break ({c['before']['u_at_motor_peak']:.2f} with the single strand first listed). The strands need an equaliser. Length assumes 150 mm between centres. Creep and bend life not checked" + lump)]
    ids["bearings"] = [row(seg, f"{slug}.drum-bearing", "Outboard drum bearing 6905 (25 x 42 x 9)", dict(type="ring", od=42, id=25, width=9), 0.042, "data/maker-extracts/spine-r4/bearings.md", "repo", count=u, at=f"neighbour: {seg}.{slug}.drum", obtain="buy-single", opt=opt, harm=hs,
                           note=f"C0 4.55 kN against about {c['bearing_radial_n']:.0f} N on the drum (tension x 1.2 for preload, est.); the unit's own 6810 carries the other end. At motor peak torque the drum pulls {c['tension_at_motor_peak_n']/1000:.1f} kN: half of it on this bearing is {c['tension_at_motor_peak_n']/2000:.1f} kN, {'over' if c['tension_at_motor_peak_n']/2 > 4550 else 'under'} its C0. Not resized" + lump)]
    ids["mount"] = [row(seg, f"{slug}.mount", "Motor plate and outboard bearing arm, aluminium", None, 0.15, "scaled from the unit: a 6 mm plate 117.5 mm across, 60 % left, plus a 0.05 kg arm", "estimate", vol=0.056, count=u, at=f"neighbour: {seg}.{slug}.motor", opt=opt)]
    ids["driver"] = driver(seg, slug, opt, u, "21 A rated, 72 A peak")
    ids["driver"].append(row(seg, f"{slug}.rotor-encoder", "Rotor angle chip, magnet and board", None, 0.003, M139 + " (the MT6835 joint part, reused on the rotor)", "estimate", vol=0.0015, count=u, dep=["memo139"], opt=opt, note="The unit has none. The ODrive's on-board chip only serves if the board sits on the rotor axis"))
    return ids


def driver(seg, slug, opt, count, cur):
    return [row(seg, f"{slug}.driver", "Driver board, ODrive Pro with case and spreader", dict(type="box", size=ODR["box_mm"]), 0.140, ODR["url"], "fetch-summary", count=count, obtain="buy-single", opt=opt,
                note=f"Motor {cur}. 15 to 58 V, 70 A cooled, 229 USD. Read by the trunk helper (data/drivers.yaml). Needs a cooled face")]


def m(u, derived, script="scripts/margins.py"):
    return dict(u=r3(u) if u < 1e5 else u, script=script, derived=derived)


def main():
    for k in ("axis1", "axis2"): assert H[k]["design"]["worst_of_bases"]["chart"]["u"] < 9999
    worst = lambda ax, b=("a_filtered", "dataset_direct_fe"): max(H["demand"][ax][x]["peak_max"] for x in b)
    sets = {}
    n1, n2 = H["axis1"]["n"], H["axis2"]["n"]
    f1, f2 = H["axis1"]["fallback_2plus1_turn15"]["n"], H["axis2"]["fallback_2plus1_turn15"]["n"]
    sets["hip1.ake90-cable"] = ake90_cable("pelvis", "hip1", "hip1.ake90-cable", "hip1_cable", "axis1", n1, worst("axis1"), 1, 2, "Hip unit 1", "axis1")
    pk15 = {a: H[a]["fallback_2plus1_turn15"]["chart"] for a in ("axis1", "axis2")}
    j15 = {a: max(v["peak_max"] for v in pk15[a].values()) * n * 0.95 for a, n in (("axis1", f1), ("axis2", f2))}    # unit torque back to the joint
    sets["hip1.2xake90-cable"] = ake90_cable("pelvis", "hip1x2", "hip1.2xake90-cable", "hip1x2_cable", "axis1", f1, j15["axis1"], 2, 2, "Hip unit 1a and 1b", "axis1")
    row("pelvis", "hip-joint-room", "Room kept round the two hip joint centres", None, 0.0, "bodyplan/splits/jnt.hip.yaml#hosts/seg.pelvis/joint-spheres", "estimate", vol=0.3, at="axis: jnt.hip", obtain="n/a", harm="yes",
        note="Half of a ball of 45 mm radius each side, both sides together. Its mass (0.4 kg in Harmonia) is the main joint bearings, which the structure helper sizes. The cable wheels of axes 1 and 2 reach past the ball")
    row("pelvis", "hip-encoders", "Hip joint angle rings, 3 a side (RLS AksIM-2, 29 mm)", None, 0.012, M139, "estimate", vol=0.003, count=6, at="axis: jnt.hip", dep=["memo139"], obtain="buy-single", note="Same six as in memo 139's pelvis total of nine; count once")
    # ---- thigh: axis 2, rotation
    sets["hip2.ake90-cable"] = ake90_cable("thigh", "hip2", "hip2.ake90-cable", "hip2_cable", "axis2", n2, worst("axis2"), 1, 1, "Hip unit 2", "axis2")
    sets["hip2.ake90-cable-turn15"] = ake90_cable("thigh", "hip2t15", "hip2.ake90-cable-turn15", "hip2t15_cable", "axis2", f2, j15["axis2"], 1, 1, "Hip unit 2 (three-unit hip)", "axis2")
    s = sets["hiprot.ake90-cable3"] = ake90_cable("thigh", "hiprot", "hiprot.ake90-cable3", "hiprot_cable", "axis3", 3.0, worst("axis3"), 1, 1, "Hip rotation unit", "axis3")
    s["drivetrain"].append(row("thigh", "hiprot.idlers", "Two idler sheaves turning the rope 90 deg", cyl(P["hiprot_cable"]["drum_od_mm"], P["hiprot_cable"]["rope_mm"] * 2 + 4), 0.03, der("hiprot_cable/drum_od_mm"), count=2, at="neighbour: thigh.hiprot.drum", opt="hiprot.ake90-cable3",
                                note="Needed because motor and wheel do not fit side by side: see the notes"))
    s["bearings"].append(row("thigh", "hiprot.idler-bearings", "Idler bearings 6805 (25 x 37 x 7)", dict(type="ring", od=37, id=25, width=7), 0.021, "data/maker-extracts/spine-r4/bearings.md", "repo", count=2, at="neighbour: thigh.hiprot.idlers", obtain="buy-single", opt="hiprot.ake90-cable3"))
    o = "hiprot.ake90-ple080"
    sets[o] = dict(motor=[row("thigh", "hiprotple.motor", "Hip rotation unit, CubeMars AKE90-8 KV35", cyl(107.5, 43.5), 1.4, "catalog/actuators/cubemars-ake90-8-kv35.md", "repo", at="axis: jnt.hip", obtain="buy-single", harm="yes", opt=o)],
                   drivetrain=[row("thigh", "hiprotple.gearbox", "Neugart PLE080 planetary, 4:1", cyl(80, 133.5), 2.15, "https://cdn.neugart.com/fileadmin/user_upload/Downloads/Catalog_Chapters/11_2025/PLE/PLE_2025_11_TR.pdf", "fetch-summary", at="axis: jnt.hip", obtain="unknown", opt=o,
                                   note="Continuous 82 N m, largest 140 N m, 98 %, under 7 arcmin. Length includes the input clamp and output shaft. No single-piece price read")],
                   driver=driver("thigh", "hiprotple", o, 1, "21 A rated, 72 A peak") + [row("thigh", "hiprotple.rotor-encoder", "Rotor angle chip, magnet and board", None, 0.003, M139 + " (the MT6835 joint part, reused on the rotor)", "estimate", vol=0.0015, dep=["memo139"], opt=o, note="The unit has none. The ODrive's on-board chip only serves if the board sits on the rotor axis")], bearings="none needed: the gearbox carries its own output bearings",
                   mount=[row("thigh", "hiprotple.mount", "Adapter ring, unit to gearbox, and gearbox flange", None, 0.2, "scaled from two 8 mm aluminium flanges, 107.5 and 80 mm across, 60 % left", "estimate", vol=0.068, at="neighbour: thigh.hiprotple.motor", opt=o)])
    o = "hiprot.ak10v3-cable6"
    c = cable_stage("hiprotak10_cable", "axis3", 6.0, worst("axis3"), 1, 53.0)
    sets[o] = dict(motor=[row("thigh", "hiprotak10.motor", "Hip rotation unit, CubeMars AK10-9 V3.0 KV60", cyl(98, 61.7), 0.94, "catalog/actuators/cubemars-ak10-9-v3-kv60.md", "repo", obtain="buy-single", harm="yes", opt=o, note="Driver and two encoders inside")],
                   drivetrain=[row("thigh", "hiprotak10.drum", f"Motor drum {c['drum_od_mm']:.0f} mm", cyl(c["drum_od_mm"], c["width_mm"]), c["drum_kg"], der("hiprotak10_cable/drum_od_mm"), at="neighbour: thigh.hiprotak10.motor", opt=o),
                               row("thigh", "hiprotak10.wheel", f"Joint wheel {c['wheel_od_mm']:.0f} mm, 6:1", cyl(c["wheel_od_mm"], c["width_mm"]), c["wheel_kg"], der("hiprotak10_cable/wheel_od_mm"), at="axis: jnt.hip", opt=o),
                               row("thigh", "hiprotak10.rope", f"Rope pair, {c['strands']} strands a side, Marlow D12 DM20 {c['rope_mm']} mm", None, c["rope_kg"], der("hiprotak10_cable/rope_volume_l"), vol=c["rope_volume_l"], at="neighbour: thigh.hiprotak10.drum", obtain="buy-single", opt=o)],
                   driver="none needed: the driver is inside the unit (its 13S voltage limit is not confirmed, notes/trunk.md)",
                   bearings=[row("thigh", "hiprotak10.drum-bearing", "Outboard drum bearing 6905", dict(type="ring", od=42, id=25, width=9), 0.042, "data/maker-extracts/spine-r4/bearings.md", "repo", at="neighbour: thigh.hiprotak10.drum", obtain="buy-single", opt=o)],
                   mount=[row("thigh", "hiprotak10.mount", "Motor plate and bearing arm", None, 0.13, "scaled from the AKE90-8's plate by diameter squared", "estimate", vol=0.048, at="neighbour: thigh.hiprotak10.motor", opt=o)])
    # ---- knee
    for tag, opt, lead, nutpart, nut, nutkg, nutsrc, nutkind, nutobt, nutnote in (
            ("ri85", "knee.ri85-screw4", 4, "Ball nut 16 x 4, 4 circuits, Steinmeyer 1416", cyl(28, 53), 0.15, "https://www.steinmeyer.com/fileadmin/media/downloads/en/Steinmeyer_Catalogue_Large_Ball_Screws_16-125_EN.pdf", "fetch-summary", "unknown",
             "C 11.4 kN, C0 15.2 kN. No single-piece price found; mass is dg-002's estimate. Flange about 48 mm (dg-002)"),
            ("ri85l5", "knee.ri85-screw5", 5, "Ball nut 16 x 5, Bosch Rexroth R150201063 (FEM-E-B)", cyl(28, 38), 0.259, "https://buyrexroth.com/product/R150201063", "fetch-summary", "buy-single", "C 14.8 kN, C0 16.1 kN, flange 48 mm, 396.30 USD each, 33 in stock when read")):
        k = K["options"][tag]; sl = "knee" if tag == "ri85" else "kneel5"
        Fpk = k["nut_force_at_motor_peak_n"]; Ls = k["stroke_mm"] + nut["length"] + 40; Lt = k["stroke_mm"] + 40
        arm = k["geometry"]["a"]; w = 8.0
        # crank: two lugs in bending at the axis, force at motor peak, 7075 at 300 MPa with 1.5
        hh = math.sqrt(6 * Fpk * 1.5 * arm / 2 / w / 300)
        pin = math.sqrt(4 * Fpk * 1.5 / 2 / math.pi / 300)      # double shear, steel 300 MPa
        P[sl] = dict(screw_length_mm=Ls, screw_kg=vcyl(16, Ls) * ST, tube_length_mm=Lt, tube_volume_l=vcyl(24, Lt) / 1e6, tube_kg=(vcyl(24, Lt) - vcyl(19, Lt)) * AL, tube_stress_mpa=Fpk / (vcyl(24, 1) - vcyl(19, 1)), crank_depth_mm=hh, crank_volume_l=2 * w * (hh + 6) * (arm + 26) / 1e6,
                     crank_kg=2 * w * (hh + 6) * (arm + 26) * AL + vcyl(12, 40) * ST, pin_min_mm=pin, housing_volume_l=(vcyl(91, 55.5) - vcyl(85, 31.5)) / 1e6, screw_support_axial_n=Fpk)
        p = P[sl]
        life = k["D"]["life"]["Steinmeyer 1416 16x4, 4 circuits" if lead == 4 else "Bosch Rexroth R150201063 16x5"]
        sup = 0.57 * life["cubic_mean_force_n"]; p["support_bearing"] = dict(P_n=sup, required_c_n=sup * (5e7 * life["revs_per_stride"] / 1e6) ** (1 / 3), c_n=8150, u_life=sup * (5e7 * life["revs_per_stride"] / 1e6) ** (1 / 3) / 8150, u_static=0.26 * Fpk / 3750)
        sets[opt] = dict(
            motor=[row("thigh", f"{sl}.motor", "Knee motor, CubeMars RI85-PH KV85 frameless kit", cyl(85, 31.5), 0.411, "catalog/actuators/cubemars-ri85-ph-kv85-welded.md", "repo", obtain="unknown", harm="yes", opt=opt, note="No price in the catalog entry")],
            drivetrain=[row("thigh", f"{sl}.screw", f"Ball screw shaft, 16 mm, {lead} mm lead", cyl(16, Ls), p["screw_kg"], der(f"{sl}/screw_length_mm"), at=f"neighbour: thigh.{sl}.motor", obtain=nutobt if nutobt != "buy-single" else "buy-single", harm="volume-only", opt=opt, note="Stroke + nut + 40 mm of journals [est.]. Bought with the nut; end machining in house"),
                        row("thigh", f"{sl}.nut", nutpart, nut, nutkg, nutsrc, nutkind, at=f"neighbour: thigh.{sl}.screw", obtain=nutobt, harm="volume-only", opt=opt, note=nutnote),
                        row("thigh", f"{sl}.push-tube", "Nut tube, 24 x 19 mm aluminium", cyl(24, Lt), p["tube_kg"], der(f"{sl}/tube_length_mm"), at=f"neighbour: thigh.{sl}.nut", opt=opt, note=f"{p['tube_stress_mpa']:.0f} MPa at motor peak torque"),
                        row("thigh", f"{sl}.rod-end", "Rod end, female M10, 10 mm bore (LDK, RS 185-2469)", dict(type="box", size=[26, 14, 56]), 0.075, "https://uk.rs-online.com/web/p/rod-ends/1852469", "fetch-summary", at=f"neighbour: thigh.{sl}.push-tube", obtain="buy-single", harm="volume-only", opt=opt, note="Static 16.6 kN, 10.39 GBP for one. Ball width taken as 14 mm from SKF's SIKB M10; mass is an estimate"),
                        row("shank", f"{sl}.crank", f"Knee crank, {arm:.0f} mm arm, two lugs and a pin", None, p["crank_kg"], der(f"{sl}/crank_volume_l"), vol=p["crank_volume_l"], at="axis: jnt.knee", opt=opt, note="Behind the knee axis, on the shank. Sized at motor peak torque x 1.5")],
            driver=driver("thigh", sl, opt, 1, "16 A rated, 44 A peak") + [row("thigh", f"{sl}.rotor-encoder", "Rotor angle chip, magnet and board", None, 0.003, M139 + " (the MT6835 joint part, reused on the rotor)", "estimate", vol=0.0015, dep=["memo139"], opt=opt)],
            bearings=[row("thigh", f"{sl}.screw-bearings", "Screw support, two NSK 7201B (12 x 32 x 10)", dict(type="ring", od=32, id=12, width=10), 0.038, "https://www.nsk.com/my-en/engineering/7201bwp6-apn.html", "fetch-summary", count=2, at=f"neighbour: thigh.{sl}.screw", obtain="buy-single", harm="volume-only", opt=opt, note="C 8.15 kN, C0 3.75 kN. One carries the whole push; the check is in leg_parts.json. NSK's page rates the 7201BWP6; RS lists NTN's 7201B (722-579), whose rating was not read"),
                      row("thigh", f"{sl}.trunnion-bearings", "Trunnion bearings, two 6905 (25 x 42 x 9)", dict(type="ring", od=42, id=25, width=9), 0.042, "data/maker-extracts/spine-r4/bearings.md", "repo", count=2, at=f"neighbour: thigh.{sl}.motor", obtain="buy-single", opt=opt, note=f"C0 4.55 kN each against {Fpk/2:.0f} N each at motor peak")],
            mount=[row("thigh", f"{sl}.housing", "Motor housing with trunnions, 91 x 55.5 mm outside", None, 0.27, der(f"{sl}/housing_volume_l"), vol=p["housing_volume_l"], at=f"neighbour: thigh.{sl}.motor", harm="yes", opt=opt, note="Volume is the housed cylinder less the kit. Mass: dg-002's 0.35 kg estimate less the bearings listed apart")])
    o, kr = "knee.ake90-rod", K["options"]["ake90_rod"]
    sets[o] = dict(motor=[row("thigh", "kneerod.motor", "Knee unit, CubeMars AKE90-8 KV35, across the thigh", cyl(107.5, 43.5), 1.4, "catalog/actuators/cubemars-ake90-8-kv35.md", "repo", obtain="buy-single", harm="yes", opt=o)],
                   drivetrain=[row("thigh", "kneerod.linkage", "Crank 18 mm, rod, knee crank 45 mm (2.45:1)", None, 0.25, "scaled from the screw drive's crank and tube; Harmonia guesses 0.05 l, 0.15 kg", "estimate", vol=0.05, at="axis: jnt.knee", harm="volume-only", opt=o)],
                   driver=driver("thigh", "kneerod", o, 1, "21 A rated, 72 A peak") + [row("thigh", "kneerod.rotor-encoder", "Rotor angle chip, magnet and board", None, 0.003, M139 + " (the MT6835 joint part, reused on the rotor)", "estimate", vol=0.0015, dep=["memo139"], opt=o)],
                   bearings=[row("thigh", "kneerod.rod-ends", "Two rod ends, female M10, 10 mm bore (LDK, RS 185-2469)", dict(type="box", size=[26, 14, 56]), 0.075, "https://uk.rs-online.com/web/p/rod-ends/1852469", "fetch-summary", count=2, at="neighbour: thigh.kneerod.linkage", obtain="buy-single", opt=o)],
                   mount=[row("thigh", "kneerod.mount", "Motor plate, aluminium", None, 0.15, "the hip units' plate estimate", "estimate", vol=0.056, at="neighbour: thigh.kneerod.motor", opt=o)])
    # ---- thigh, not drives
    al = "bodyplan/allowances.yaml#seg."
    row("thigh", "knee-fall-absorber", "Knee fall absorber and its stroke, front of the knee", None, 0.4, al + "thigh/knee-fall-zone", "estimate", vol=0.1, at="axis: jnt.knee", harm="yes", note="Mass from adr-0037 D7 (40 kN element). Volume is Harmonia's guess: 14 mm of stroke over 80 x 80 mm plus the element. The absorber is not designed",
        rng=[dict(assumes="40 kN cap, 14 mm stroke, 80 x 80 mm pad, no element depth", volume_l=0.09, mass_kg=0.4), dict(assumes="20 kN cap, 28 mm stroke, 80 x 80 mm", volume_l=0.179, mass_kg=0.4)])
    row("thigh", "harness", "Harness", None, 0.08, al + "thigh/harness", "estimate", vol=0.03, harm="yes", note="Harmonia's first guess. It now has to carry four motor power runs in the hip and knee")
    row("thigh", "shell-skin", "Shell and skin (outside the inner volume)", None, 0.909, al + "thigh/shell-skin", "estimate", vol=0.0, at="skeleton", harm="yes")
    row("thigh", "knee-encoder", "Knee joint angle ring (RLS AksIM-2, 29 mm)", None, 0.012, M139, "estimate", vol=0.003, at="axis: jnt.knee", obtain="buy-single", dep=["memo139"], note="239 USD")
    # ---- ankle
    for tag, opt, nk in (("ro60x3", "ankle.ro60x3", 3), ("ro60x4", "ankle.ro60x4", 4)):
        a = A["options"][tag]; sl = f"ankle{nk}"; lh = 24 + 15 * nk + 4 * (nk - 1); Ls = a["stroke_mm"] + 38 + 40; Lr = a["rod_length_mm"]
        Fpk = a["nut_force_at_motor_peak_n"]; life = a["D"]["life"]["Bosch Rexroth R150201063 16x5"]
        sup = 0.57 * life["cubic_mean_force_n"]; rq = sup * (life["required_ca_n"] / life["cubic_mean_force_n"])
        P[sl] = dict(housing_length_mm=lh, housing_volume_l=(vcyl(80.5, lh) - nk * vcyl(70.5, 15)) / 1e6, housing_kg=0.35 * lh / 55.5 - 0.076, screw_length_mm=Ls, screw_kg=vcyl(16, Ls) * ST, rod_length_mm=Lr, rod_kg=vcyl(10, Lr) * ST,
                     rod_stress_mpa=Fpk * 1.04 / vcyl(10, 1), rod_buckling_n=math.pi ** 2 * 206000 * math.pi / 64 * 1e4 / Lr ** 2, support_bearing=dict(P_n=sup, required_c_n=rq, c_n=8150, u_life=rq / 8150, u_static=0.26 * Fpk / 3750))
        p = P[sl]
        sets[opt] = dict(
            motor=[row("shank", f"{sl}.motor", "Ankle motor kit, CubeMars RO60 KV115 lite", cyl(70.5, 15), 0.195, "catalog/actuators/cubemars-ro60-kv115-lite.md", "repo", count=nk, obtain="unknown", harm="yes", opt=opt, note="All on one shaft. No price in the catalog entry")],
            drivetrain=[row("shank", f"{sl}.screw", "Ball screw shaft, 16 mm, 5 mm lead", cyl(16, Ls), p["screw_kg"], der(f"{sl}/screw_length_mm"), at=f"neighbour: shank.{sl}.motor", obtain="buy-single", harm="volume-only", opt=opt),
                        row("shank", f"{sl}.nut", "Ball nut 16 x 5, Bosch Rexroth R150201063 (FEM-E-B)", cyl(28, 38), 0.259, "https://buyrexroth.com/product/R150201063", "fetch-summary", at=f"neighbour: shank.{sl}.screw", obtain="buy-single", harm="volume-only", opt=opt, note="C 14.8 kN closes the life row the earlier goal left open (it used 10.1 kN). Flange 48 mm; the earlier fit assumed a 30 mm carrier"),
                        row("shank", f"{sl}.rod", "Connecting rod, 10 mm steel", cyl(10, Lr), p["rod_kg"], der(f"{sl}/rod_length_mm"), "derived", at=f"neighbour: shank.{sl}.nut", harm="volume-only", opt=opt, note=f"{p['rod_stress_mpa']:.0f} MPa at motor peak torque; buckles at {p['rod_buckling_n']/1000:.0f} kN"),
                        row("shank", f"{sl}.guide", "Linear guide for the nut", None, 0.15, "record 0016's estimate (no part chosen); volume from a 12 mm rail 110 mm long with one block", "estimate", vol=0.03, at=f"neighbour: shank.{sl}.nut", obtain="unknown", harm="volume-only", opt=opt, note=f"Carries {a['D']['nut_side_force_max_n']:.0f} N sideways"),
                        row("shank", f"{sl}.rod-ends", "Two rod ends, female M10, 10 mm bore (LDK, RS 185-2469)", dict(type="box", size=[26, 14, 56]), 0.075, "https://uk.rs-online.com/web/p/rod-ends/1852469", "fetch-summary", count=2, at=f"neighbour: shank.{sl}.rod", obtain="buy-single", harm="volume-only", opt=opt, note="Static 16.6 kN. One sits in the heel")],
            driver=[row("shank", f"{sl}.driver", "Driver board, ODrive Pro with case and spreader, one per kit", dict(type="box", size=ODR["box_mm"]), 0.140, ODR["url"], "fetch-summary", count=nk, obtain="buy-single", opt=opt, note="Kit 8.5 A rated, 40 A peak. Whether kits can share a board is not known; one shared board is the optimistic case",
                        rng=[dict(assumes="one board per kit", volume_l=0.05712, mass_kg=0.14), dict(assumes=f"one board for all {nk} kits, unproven: each kit's share", volume_l=round(0.05712 / nk, 5), mass_kg=round(0.14 / nk, 4))]),
                    row("shank", f"{sl}.rotor-encoder", "Rotor angle chip, magnet and board", None, 0.003, M139 + " (the MT6835 joint part, reused on the rotor)", "estimate", vol=0.0015, dep=["memo139"], opt=opt)],
            bearings=[row("shank", f"{sl}.screw-bearings", "Screw support, two NSK 7201B (12 x 32 x 10)", dict(type="ring", od=32, id=12, width=10), 0.038, "https://www.nsk.com/my-en/engineering/7201bwp6-apn.html", "fetch-summary", count=2, at=f"neighbour: shank.{sl}.screw", obtain="buy-single", harm="volume-only", opt=opt)],
            mount=[row("shank", f"{sl}.housing", f"Motor housing, 80.5 x {lh} mm outside", None, p["housing_kg"], der(f"{sl}/housing_volume_l"), vol=p["housing_volume_l"], at=f"neighbour: shank.{sl}.motor", harm="yes", opt=opt, note="Volume is the housed cylinder less the kits; mass by record 0016's length rule less the bearings")])
    row("shank", "ankle-encoders", "Ankle joint angle rings, two (RLS AksIM-2, 29 mm)", None, 0.012, M139, "estimate", vol=0.003, count=2, at="axis: jnt.ankle", obtain="buy-single", dep=["memo139"])
    row("shank", "harness", "Harness", None, 0.05, al + "shank/harness", "estimate", vol=0.02, harm="yes")
    row("shank", "shell-skin", "Shell and skin (outside the inner volume)", None, 0.571, al + "shank/shell-skin", "estimate", vol=0.0, at="skeleton", harm="yes")
    row("foot", "heel-pin", "Heel pin and its lug, 36 mm behind the ankle axis", None, 0.03, "scaled from the knee crank's pin: 12 mm steel, 24 mm long, with a small aluminium lug", "estimate", vol=0.006, at="axis: jnt.ankle")
    row("foot", "inversion-hinge", "Side-tilt hinge: spring, stops and pivot parts", None, None, "", "none", at="axis: jnt.ankle", status="unknown", obtain="unknown", blocker="No spring rate, range or stop load is set (record 0016 D1 leaves them open), and the only moment (47 N m p95, 113 N m peak) is unverified")
    row("foot", "toe-hinge", "Passive toe hinge: spring, damper, stops, bearing", None, None, "decisions/0001-toe-joint.md", "none", at="neighbour: foot.struct-frame", status="unknown", obtain="unknown", blocker="Stiffness is an open sweep (0.1 to 0.7 N m/deg) and damping has no source (decisions/0001)")
    row("foot", "load-cells", "Button load cell, TE FX29, 100 lbf", None, 0.006, FX29, "fetch-summary", vol=0.00151, count=4, at="neighbour: foot.struct-frame", obtain="buy-single", dep=["memo139"], note="44 USD each")
    row("foot", "load-cell-boards", "Load-cell converter board (TI ADS131M04)", None, 0.004, M139, "estimate", vol=0.003, count=2, dep=["memo139"], note="To be made")
    row("foot", "load-cell-plates", "Plates the cells sit between", None, 0.040, M139 + "; volume as aluminium", "estimate", vol=0.015, at="neighbour: foot.load-cells", dep=["memo139"])
    row("foot", "toe-encoders", "Toe angle chips, two", None, 0.003, M139, "estimate", vol=0.0015, count=2, dep=["memo139"])
    row("foot", "harness", "Harness", None, 0.02, al + "foot/harness", "estimate", vol=0.01, harm="yes")
    row("foot", "shell-skin", "Shell and skin (outside the inner volume)", None, 0.213, al + "foot/shell-skin", "estimate", vol=0.0, at="skeleton", harm="yes")

    # ---- forces for the structure helper
    F.update(note="1.4 m/s walk only, unfactored. D = the dataset's own sagittal moment (sizes); A = the model's (A_filtered). N, N m. Joint contact forces are NOT in the vendored data.",
             hip_mechanism_axes=H["demand"], knee=dict(D=K["demand_D"], A=K["demand_A"], stairs_nm=102.6, sit_to_stand_nm=64.9), ankle=dict(D=A["demand_D"], A=A["demand_A"], inversion_A_unverified=A["demand_inversion_A_unverified"]),
             hip_model_hinges={}, cable_tension_n={k: dict(demand=P[k]["tension_demand_n"], at_motor_peak=P[k]["tension_at_motor_peak_n"], wheel_od_mm=P[k]["wheel_od_mm"]) for k in P if k.endswith("cable")},
             joint_torque_at_motor_peak_nm=dict(hip_axis1=170 * n1, hip_axis2=170 * n2, hip_rotation_cable3=170 * 3.0, knee_ri85=K["options"]["ri85"]["joint_torque_at_motor_peak_nm"], knee_ri85_lead5=K["options"]["ri85l5"]["joint_torque_at_motor_peak_nm"]),
             knee_screw={t: dict(nut_force_max_D=K["options"][t]["D"]["nut_force_max_n"], nut_force_max_A=K["options"][t]["A"]["nut_force_max_n"], stairs=K["options"][t]["stairs"]["nut_force_n"], at_motor_peak=K["options"][t]["nut_force_at_motor_peak_n"], arm_mm=K["options"][t]["geometry"]["a"]) for t in ("ri85", "ri85l5")},
             ankle_screw={t: dict(rod_force_max_D=A["options"][t]["D"]["rod_force_max_n"], rod_force_max_A=A["options"][t]["A"]["rod_force_max_n"], nut_side_force_max_D=A["options"][t]["D"]["nut_side_force_max_n"], at_motor_peak=A["options"][t]["nut_force_at_motor_peak_n"], arm_mm=36) for t in ("ro60x3", "ro60x4")})
    from leg_hiplib import BASES, walk
    for b in BASES:
        w = walk(b); F["hip_model_hinges"][b] = {h: dict(peak_p95=np.percentile(np.abs(w.tau[:, :, i]).max(1), 95), peak_max=np.abs(w.tau[:, :, i]).max(), rms=np.sqrt((w.tau[:, :, i] ** 2).mean())) for i, h in enumerate(("flexion", "adduction", "rotation"))}

    def rnd(x):
        if isinstance(x, dict): return {k: rnd(v) for k, v in x.items()}
        if isinstance(x, list): return [rnd(v) for v in x]
        return x if isinstance(x, (str, int, type(None))) else round(float(x), 4)
    (PKG / "data/derived/leg_forces.json").write_text(json.dumps(rnd(F), indent=1, sort_keys=True) + "\n")
    dump = lambda d, head: head + yaml.safe_dump(d, sort_keys=False, width=160, allow_unicode=True)
    for s_, rs in ROWS.items():
        (PKG / f"data/components/leg-{s_}.yaml").write_text(dump(rs, "# Generated by scripts/leg_build.py; edit that and rerun. Counts: per side in thigh, shank and foot; both sides in the pelvis.\n"))

    # ---- load basis
    tail = "Camargo et al. 2021 through vendor/{}; 1.4 m/s only (0050); dataset's own sagittal moment, the sizing basis of sim/runs/ENVELOPE.md"
    axis = lambda k: dict([("class", "balance"), ("cases", [dict(name="walk-1p4", recurrence="recurring", continuous=True, trials=None, source=tail.format("dg-001-hip-arch") + f"; mapped by scripts/leg_map_hip.py; {k}")] +
                           [dict(name=n, recurrence="recurring", continuous=True, trials=None, source="sim/runs/DIGEST.md through dg-001 candidates.py: the largest hinge torques, one sample") for n in ("stand-static", "rom-sweep")])])
    lb = {"jnt.hip.axis1": axis("turned -27 deg"), "jnt.hip.axis2": axis("turned -27 deg"), "jnt.hip.rotation": axis("rotation torque is A_filtered in both bases (ENVELOPE.md: outside its band, provisional)"),
          "jnt.knee": dict([("class", "balance"), ("cases", [dict(name="walk-1p4", recurrence="recurring", continuous=True, trials=None, source=tail.format("dg-002-knee")),
                            dict(name="stairs", recurrence="recurring", continuous=False, trials=None, source="102.6 N m, 40 to 90 deg: Whatling and Holt 2010, mean + 1.645 SD; vendor/dg-002-knee/sources.md (a design choice)"),
                            dict(name="sit-to-stand", recurrence="recurring", continuous=False, trials=None, source="64.9 N m, 85 to 100 deg: inside Yoshioka 2007's range; vendor/dg-002-knee/sources.md (a design choice)")])]),
          "jnt.ankle.pf": dict([("class", "balance"), ("cases", [dict(name="walk-1p4", recurrence="recurring", continuous=True, trials=None, source=tail.format("dg-004-ankle")), dict(name="stand-static", recurrence="recurring", continuous=True, trials=None, source="0.30 N m, record 0016 D6 (stand_static)")])])}
    for d in lb.values():
        for c in d["cases"]: c.pop("trials")
    (PKG / "data/load_basis/leg.yaml").write_text(dump(lb, "# Generated by scripts/leg_build.py. Every option is pose-dependent, so each shortlist gives its mapped trials (`premapped`). No stairs or sit-to-stand source exists for the hip or ankle.\n# `continuous: false` is information only: margins.py treats every recurring case as continuous (adr-0009 D5(a)), because no case here gives a bounded duration and rest and no catalog entry cites a thermal model.\n"))

    # ---- shortlists
    hipf = lambda t: {"walk-1p4": f"data/trials/leg_{t}_walk_d.npz", "stand-static": f"data/trials/leg_{t}_stand_static.npz", "rom-sweep": f"data/trials/leg_{t}_rom_sweep.npz"}
    kneef = lambda t: {"walk-1p4": f"data/trials/leg_knee_{t}_walk_d.npz", "stairs": f"data/trials/leg_knee_{t}_stairs.npz", "sit-to-stand": f"data/trials/leg_knee_{t}_sts.npz"}
    anf = lambda t: {"walk-1p4": f"data/trials/leg_ankle_{t}_walk_d.npz", "stand-static": f"data/trials/leg_ankle_{t}_stand.npz"}
    AK9, RI, RO, AK10 = [dict(name=n, catalog=f"catalog/actuators/{c}.md", count=1) for n, c in (("CubeMars AKE90-8 KV35", "cubemars-ake90-8-kv35"), ("CubeMars RI85-PH KV85", "cubemars-ri85-ph-kv85-welded"), ("CubeMars RO60 KV115 lite", "cubemars-ro60-kv115-lite"), ("CubeMars AK10-9 V3.0 KV60", "cubemars-ak10-9-v3-kv60"))]
    x2 = lambda mo, n: dict(mo, count=n)
    def cb(key):
        c = P[key]
        return RC.block(f"Marlow D12 DM20 {c['rope_mm']} mm", c["rope_mm"], c["breaking_n"], c["strands"], c["drum_od_mm"] / 2, RC.MARLOW_SRC, was=dict(rope_mm=c["rope_mm"], breaking_load_n=c["breaking_n"], strands=1))
    h = lambda ax, *k: H[ax] if not k else None
    chart = lambda ref: ("scripts/leg_map_hip.py", f"data/derived/leg_hip.json#{ref}/worst_of_bases/chart/u_envelope")
    o1, o2, r_ = H["axis1"], H["axis2"], H["rotation"]
    unl = "no life rating in the catalog entry (adr-0009 D6: reported unrated); CubeMars's 2026-12-11 answer names a 1,000 h endurance test at rated torque"
    txt = lambda o, n: (f"Ratio {n}. Chart envelope, dataset's own moment {o['chart']['dataset_direct_fe']['u_envelope']}, model's {o['chart']['a_filtered']['u_envelope']}; two-point line the same or lower ({o['worst_of_bases']['two_point']['u_envelope']}). "
                        "The envelope row is the chart's, from leg_map_hip.py: margins.py has only the line through the two sheet points, and the chart is slower below 43 N m, where the hip is fastest. ")
    hrec = "decisions/0010-hip-actuation-architecture.md (proposed, origin/claude/project-thread-tvkasd)"
    FP = json.loads((PKG / "vendor/dg-001-hip-arch/results/fit_packs.json").read_text())["packs"]
    pk = "hip/ake90-8x2+ak80-64/PC/none/turn-27"
    s45, s55 = FP[pk]["verified"]["slack_mm"], FP[pk + "/rj55"]["verified"]["slack_mm"]
    P["hip_fit"] = dict(ball_mm=45.0, spare_mm=s45, largest_radius_that_placement_allows_mm=45 + s45, spare_at_55_mm=s55, source="vendor/dg-001-hip-arch/results/fit_packs.json#packs/hip~1ake90-8x2+ak80-64~1PC~1none~1turn-27",
                        wheels={k_: dict(radius_mm=P[k_]["wheel_od_mm"] / 2, over_mm=P[k_]["wheel_od_mm"] / 2 - 45 - s45, corner_mm=P[k_]["corner_radius_mm"], corner_over_mm=P[k_]["corner_radius_mm"] - 45 - s45) for k_ in ("hip1_cable", "hip2_cable", "hip1x2_cable", "hip2t15_cable")})
    # Room at the hip (review 2). A free ball is SUFFICIENT for a wheel inside it, not necessary: a wheel is a disc, so one larger than the ball is
    # undecided. `does-not-fit` is kept for a part that is larger than a measured room; a search that found no place is not that either.
    q55 = FP[pk + "/rj55"]["verified"]
    BALL = (f"The earlier search kept a ball of 45 mm radius free at the joint with {s45:.2f} mm to spare, so {45+s45:.1f} mm; that search had no wheel, drum, rope or board in it, and a disc is not a ball. ")
    B55 = (f"At 55 mm the same search (two seeds) came out {-s55:.2f} mm short, where the two pelvis motors meet at the midline ({-q55['terms']['pair']:.2f} mm short between the ball and the pelvis motor). That shows only that those two seeds found no place for a 55 mm BALL with these motors: "
           "not that a disc of this radius hits anything, and not a bound on other placements. ")
    def hfit(key):
        c, w = P[key], P["hip_fit"]["wheels"][key]; rj = w["radius_mm"]
        best = min(c["choices"], key=lambda x: x["wheel_od_mm"])
        assert w["over_mm"] > 0
        return dict(fit="not-placed", fsrc=P["hip_fit"]["source"] + f"/verified/slack_mm (45 mm ball, {s45:.2f} mm to spare, the pelvis motor against the ball) and .../rj55 (55 mm ball, {s55:.2f} mm)",
                    fitnote=f"The joint wheel is {rj:.2f} mm in radius and {c['width_mm']:.0f} mm wide (rim corner {w['corner_mm']:.1f} mm from the joint centre): {w['over_mm']:.1f} mm over the ball that is known to fit ({w['corner_over_mm']:.1f} mm at the corner). " + BALL
                            + (B55 if rj > 55 else "") + "Undecided until a search holds the wheel itself; the axis 1 and axis 2 wheels also share the one joint centre",
                    lever=f"{best['strands']} strands of {best['rope_mm']} mm rope a side: wheel radius {best['wheel_od_mm']/2:.1f} mm, {best['width_mm']:.0f} mm wide ({'inside' if best['wheel_od_mm']/2 <= 45 + s45 else 'still over'} {45+s45:.1f} mm on the radius); a rope maker's word for a bend under 10 x the diameter; a sector instead of a disc; a smaller ratio ({'its load window starts at ' + str(o1['window_chart'][0]) + ', where this rope gives a ' + format(P[key]['drum_od_mm'] / 2 * o1['window_chart'][0], '.1f') + ' mm wheel' if key == 'hip1_cable' else 'not here: 4.2 is already the low end of its load window'}); or a mechanical slip clutch below the unit's 170 N m peak (no current limit is credited, adr-0019 D1(a))")
    k3 = "hip/ake90-8x3+ak80-64/PPC/none/turn15"; q3 = FP[k3]["verified"]
    F3 = dict(fit="not-placed", fsrc=f"vendor/dg-001-hip-arch/results/fit_packs.json#packs/{k3.replace('/', '~1')}/verified/slack_mm ({q3['slack_mm']:.2f} mm, the 45 mm ball against the motor below the joint)")
    N3 = (f"Not shown to fit, and not shown not to: the best place two seeds found for the three motors is {-q3['slack_mm']:.1f} mm short (record 0010 D5(d) says 'not shown to fit'). It is the 45 mm ball that touches the motor below the joint, and the thigh's skin is {-q3['terms']['rom_skin']:.1f} mm short over the range; "
          "a best-found miss of a few millimetres is not a bound, and no search used a smaller ball or a wheel. The turn is +15 deg. ")
    # the two rotation options are held against measured room: the thigh's own sections, and the knee motor's place
    tr = [l for l in (REPO / "data/envelope/thigh_R_sections.csv").read_text().splitlines() if not l.startswith("#")]
    hd_ = tr[0].split(","); sec = [(float(v[hd_.index("s_mm")]), 2 * float(v[hd_.index("cheb_r_t5_mm")])) for v in (l.split(",") for l in tr[1:]) if v[hd_.index("cheb_r_t5_mm")]]
    wide = lambda s: float(np.interp(s, [a for a, _ in sec], [b_ for _, b_ in sec]))
    wr = P["hiprotak10_cable"]["wheel_od_mm"]; last = max(s for s in np.arange(0, 200, .5) if wide(s) >= wr)
    top = json.loads((PKG / "vendor/dg-002-knee/out/a4_lever.json").read_text())["motors"]["cubemars-ri85-ph-kv85-welded"]["reference_D"]["motor_fit"]["top_station_mm"]; inline = 43.5 + 133.5
    P["hip_fit"].update(rotation=dict(wheel_od_mm=wr, thigh_width_at_80_mm=wide(80), thigh_width_at_110_mm=wide(110), last_station_that_takes_the_wheel_mm=float(last), inline_length_mm=inline, knee_motor_top_mm=top), three_motor_search_mm=q3["slack_mm"])
    rope = lambda key: f"Rope: {P[key]['strands']} x {P[key]['rope_mm']} mm a side stands the unit's {P[key]['tension_at_motor_peak_n']/1000:.1f} kN peak pull at {P[key]['u_at_motor_peak']:.2f}; the single strand first listed did not ({P[key]['before']['u_at_motor_peak']:.2f}). "
    def loso(o):
        q = o["leave_one_subject_out"]
        return f"Leaving one subject out of the ratio rule, {q['folds_that_fail']} of {q['folds']} folds fail" + (f" ({', '.join(q['failing_subjects'])}'s strides run past the chart's top speed). " if q["folds_that_fail"] else ". ")
    BIG = K["larger_motor_screen"]; big = lambda e: BIG["kits"]["cubemars-" + e]; r115, r100, two = big("ri115-ph-kv40-welded"), big("ro100-kv55-lite"), big("ri85-ph-kv85-welded x2")
    def kthermal(tag):
        a_, b_ = K["options"][tag]["stairs"]["screw_nm"], K["options"][tag]["sit_to_stand"]["screw_nm"]; tc = big("ri85-ph-kv85-welded")["t_cont"]
        other = [100 * tc / (1.25 * K["options"][x]["stairs"]["screw_nm"]) for x in ("ri85", "ri85l5")]
        return f"Thermal, every case continuous (adr-0009 D5(a)): stairs {1.25*a_/tc:.2f}, sit-to-stand {1.25*b_/tc:.2f}. Each enters at its single peak, an upper bound: no trajectory, duration or rest is sourced (a sourced stairs trajectory would close the row by itself if its RMS is under {100*tc/(1.25*a_):.1f} % of its peak; the closing figure is {other[0]:.1f} % for the 4 mm lead and {other[1]:.1f} % for the 5 mm)"
    klev = (f"A sourced duration and rest for stairs and sit-to-stand in the load basis AND a thermal model in the catalog entry (a bench record): adr-0009 D5(a) asks for both. Or a larger motor: no single 48 V frameless kit in the catalog closes every row at 4 to 10 mm leads. The nearest is the RI115-PH ({r115['worst_u']:.2f}; "
            f"115 mm across, {r115['housed_mm'][0]:.0f} mm housed, {r115['best_housed_margin_mm']:.1f} mm from the thigh's inner outline where the shell needs 5), then the RO100 lite ({r100['worst_u']:.2f}; {r100['housed_mm'][0]:.0f} mm housed, {r100['best_housed_margin_mm']:.1f} mm). Two RI85-PH kits on one screw shaft close it at {two['worst_u']:.2f} "
            f"({two['crank_mm']:.0f} mm crank, {two['lead_mm']:.0f} mm lead): 85 mm across, {two['length_mm']:.0f} mm of kits instead of 31.5, not placed")
    lists = {
        "leg-hip-axis1": dict(joint="jnt.hip.axis1", hosts=["seg.pelvis"], rec=hrec, options=[
            dict(id="hip1.ake90-cable", motor=AK9, dt=dict(type="cable", ratio=n1, efficiency=0.95, premapped=hipf("hip_axis1"), cable=cb("hip1_cable")), env=chart("axis1/design"), passes=True, obtain="buy-single",
                 **hfit("hip1_cable"), note=txt(o1["design"], n1) + rope("hip1_cable") + loso(o1) + f"At record 0010's old ratio {o1['record_ratio']['n']} it is still {o1['record_ratio']['worst_of_bases']['chart']['u_envelope']} with {100*o1['record_ratio']['worst_of_bases']['chart']['share_over']:.1f} % of strides over: the ratio was held down by the 1.6 m/s samples. The bigger ratio makes a bigger joint wheel: `passes` is about load only. Set counts are both sides."),
            dict(id="hip1.2xake90-cable", motor=x2(AK9, 2), dt=dict(type="cable", ratio=f1, efficiency=0.95, premapped=hipf("hip_axis1_t15"), cable=cb("hip1x2_cable")), env=chart("axis1/fallback_2plus1_turn15"), passes=True, obtain="buy-single", **F3,
                 fitnote=N3 + f"Its wheel is {P['hip1x2_cable']['wheel_od_mm']/2:.1f} mm in radius, inside the 45 mm ball (rim corner {P['hip1x2_cable']['corner_radius_mm']:.1f} mm)", lever="A smaller joint ball, or drop it: the single unit now closes", note=rope("hip1x2_cable") + f"Loads close ({o1['fallback_2plus1_turn15']['worst_of_bases']['chart']['u']}). Set counts are both sides (four units)")]),
        "leg-hip-axis2": dict(joint="jnt.hip.axis2", hosts=["seg.thigh"], rec=hrec, options=[
            dict(id="hip2.ake90-cable", motor=AK9, dt=dict(type="cable", ratio=n2, efficiency=0.95, premapped=hipf("hip_axis2"), cable=cb("hip2_cable")), env=chart("axis2/design"), passes=True, obtain="buy-single",
                 **hfit("hip2_cable"), note=txt(o2["design"], n2) + rope("hip2_cable") + loso(o2) + f"At record 0010's old ratio {o2['record_ratio']['n']} it is {o2['record_ratio']['worst_of_bases']['chart']['u_envelope']}. Thin: 0.90 cable efficiency instead of 0.95 gives {o2['sensitivity_chart_worst_basis']['cable efficiency 0.90']} (`passes` is about load only)."),
            dict(id="hip2.ake90-cable-turn15", motor=AK9, dt=dict(type="cable", ratio=f2, efficiency=0.95, premapped=hipf("hip_axis2_t15"), cable=cb("hip2t15_cable")), env=chart("axis2/fallback_2plus1_turn15"), passes=True, obtain="buy-single", **F3,
                 fitnote="It exists only beside the two-unit axis 1. " + N3 + f"Its wheel is {P['hip2t15_cable']['wheel_od_mm']/2:.0f} mm in radius, {P['hip2t15_cable']['wheel_od_mm']/2-45-s45:.1f} mm over the ball that is known to fit in the two-motor layout. " + B55, lever="As for that option", note=rope("hip2t15_cable") + f"Loads close ({o2['fallback_2plus1_turn15']['worst_of_bases']['chart']['u']})")]),
        "leg-hip-rotation": dict(joint="jnt.hip.rotation", hosts=["seg.thigh"], rec=hrec, options=[
            dict(id="hiprot.ake90-cable3", motor=AK9, dt=dict(type="cable", ratio=3.0, efficiency=0.95, premapped=hipf("hip_rot_cable3"), cable=cb("hiprot_cable")), env=chart("rotation/ake90 cable 3.0"), passes=True, obtain="buy-single",
                 note=rope("hiprot_cable") + "Any ratio from 1.6 to 4.2 closes. Motor and wheel side by side need about 159 mm across; the thigh has 130 mm inside the shell at 110 mm down. So the motor lies across the thigh and two idlers turn the rope. Not placed; `passes` is about load only."),
            dict(id="hiprot.ake90-ple080", motor=AK9, dt=dict(type="gear", ratio=4.0, efficiency=0.97, premapped=hipf("hip_rot_ple4")), env=chart("rotation/ake90 PLE080 4:1"), passes=True, fit="does-not-fit", obtain="unknown",
                 fsrc="vendor/dg-002-knee/out/a4_lever.json#motors/cubemars-ri85-ph-kv85-welded/reference_D/motor_fit/top_station_mm",
                 fitmiss=f"Too long: {inline:.0f} mm in line, and the knee motor's housing starts {top:.0f} mm below the hip centre where the knee search placed it. That is {inline-top:.0f} mm over even with nothing at all at the hip joint, and {inline-top+45:.0f} mm over below the 45 mm ball. The miss rests on that place for the knee motor, not on the ball. 3.75 kg with driver", lever="A short in-house planetary, or the knee motor lower", note="Torque rows close with a stock box"),
            dict(id="hiprot.ak10v3-cable6", motor=AK10, dt=dict(type="cable", ratio=6.0, efficiency=0.95, premapped=hipf("hip_rot_ak10"), cable=cb("hiprotak10_cable")), env=chart("rotation/ak10-9 V3 cable 6.0"), passes=True, fit="does-not-fit", obtain="buy-single",
                 fsrc="data/envelope/thigh_R_sections.csv (cheb_r_t5_mm: the largest circle inside a 5 mm shell)",
                 fitmiss=f"The 6:1 wheel is {wr:.0f} mm across. The thigh's measured section takes a circle that wide only down to {last:.0f} mm below the hip centre, where the hip joint and the unit below it are; at 80 mm, where record 0010 D3(a) starts the rotation unit, it is {wide(80):.0f} mm ({wr-wide(80):.0f} over), and at 110 mm {wide(110):.0f} mm ({wr-wide(110):.0f} over)", lever="A two-step stage, or a rope that takes a tighter bend than 10 x its diameter", note=rope("hiprotak10_cable") + "Loads close only from 5.7 to 6.0:1 on the chart; no stock planetary has that ratio (5:1 gives 1.07, 7:1 runs past the chart's top speed)")]),
        "leg-knee": dict(joint="jnt.knee", hosts=["seg.thigh", "seg.shank"], rec="decisions/0014-knee-actuation-concept.md and 0003 (both proposed, origin/claude/project-thread-tpodhk)", options=[
            dict(id="knee.ri85-screw4", motor=RI, dt=dict(type="screw", ratio=None, efficiency=0.90, premapped=kneef("ri85")), life="options/ri85/D/life/Steinmeyer 1416 16x4, 4 circuits/u", passes=False, miss=kthermal("ri85"), lever=klev, fit="fits-checked",
                 fsrc="vendor/dg-002-knee/out/a4_lever.json#motors/cubemars-ri85-ph-kv85-welded/reference_D/motor_fit (30 mm crank, 4 mm lead: the housed motor, 91 x 55.5 mm, has 14.4 mm to spare). The driver board is not placed", obtain="unknown",
                 note="Record 0014's reference: 4 mm lead, 30 mm crank. The binding rows are stairs and sit-to-stand, literature stand-ins. On the model's torque the walk is 1.52 (1.0 % of strides over). No single-piece source found for the 16 x 4 nut"),
            dict(id="knee.ri85-screw5", motor=RI, dt=dict(type="screw", ratio=None, efficiency=0.90, premapped=kneef("ri85l5")), life="options/ri85l5/D/life/Bosch Rexroth R150201063 16x5/u", passes=False, miss=kthermal("ri85l5"), lever=klev, obtain="buy-single",
                 note="The same drive re-geared for a nut that is in stock: 5 mm lead, 36 mm crank. The earlier goal placed the 30 mm crank only: the fit at 36 mm was not re-run. Model's torque 1.62. The RI85's own price is not in the catalog"),
            dict(id="knee.ake90-rod", motor=AK9, dt=dict(type="mixed", ratio=2.45, efficiency=0.90, premapped=kneef("ake90")), passes=False, obtain="buy-single",
                 miss=f"Stairs 1.27 on the peak rows and {1.25*102.6/(2.45*0.90)/55:.2f} thermal; walking 1.08 on the vendor chart at its best ratio (0.4 % of strides over)", lever="A repeated-peak rating (CubeMars says none exists), or accept fewer stairs", note="Record 0014's fallback")]),
        "leg-ankle": dict(joint="jnt.ankle.pf", hosts=["seg.shank", "seg.foot"], rec="decisions/0016-ankle-actuation-concept.md (proposed, origin/claude/project-thread-tpodhk)", options=[
            dict(id="ankle.ro60x3", motor=x2(RO, 3), dt=dict(type="screw", ratio=None, efficiency=0.90, premapped=anf("ro60x3")), life="options/ro60x3/D/life/Bosch Rexroth R150201063 16x5/u", passes=True, obtain="unknown",
                 note=f"At 1.4 m/s three kits also pass on the model's torque: {A['options']['ro60x3']['A']['worst_u']} (was 1.049). Equal current sharing assumed"),
            dict(id="ankle.ro60x4", motor=x2(RO, 4), dt=dict(type="screw", ratio=None, efficiency=0.90, premapped=anf("ro60x4")), life="options/ro60x4/D/life/Bosch Rexroth R150201063 16x5/u", passes=True, obtain="unknown",
                 note=f"Model's torque {A['options']['ro60x4']['A']['worst_u']} (was 0.828). One more kit and board than the load now needs")]),
    }
    (PKG / "data/derived/leg_parts.json").write_text(json.dumps(rnd(P), indent=1, sort_keys=True) + "\n")
    why = {"leg-hip-axis1": unl, "leg-hip-axis2": unl, "leg-hip-rotation": unl}
    for stage in (0, 1):
        for stem, L in lists.items():
            key = L["joint"]; mj = PKG / f"data/derived/margins/{stem}.json"
            M = json.loads(mj.read_text()) if stage else {}
            d = dict(joint=key, segment_hosts=L["hosts"], load_basis=dict(record=L["rec"], rows=f"data/load_basis/leg.yaml#{key}", note="1.4 m/s only (0050). The dataset's own sagittal moment governs (sim/runs/ENVELOPE.md); the model's is in the notes"), concept="", options=[])
            for op in L["options"]:
                e = dict(id=op["id"], motor=op["motor"], drivetrain={k: v for k, v in op["dt"].items() if v is not None})
                mg = {}
                for rr in ("envelope", "recurring_peak", "tail", "thermal"):
                    if stage: mg[rr] = m(M[op["id"]][rr]["u"], f"data/derived/margins/{stem}.json#{op['id']}/{rr}/u")
                if stage and "env" in op:
                    s_, ref = op["env"]; v = H
                    for q in ref.split("#")[1].split("/"): v = v[q]
                    mg["envelope"] = m(v, ref, s_)
                if "cable" in op["dt"] and stage:
                    ref = f"data/derived/cable_strength.json#options/{op['id']}/u"
                    mg["cable_strength_at_motor_peak"] = m(json.loads((PKG / "data/derived/cable_strength.json").read_text())["options"][op["id"]]["u"], ref, "scripts/r1_cable_strength.py")
                if "life" in op:
                    f = "knee" if "knee" in stem else "ankle"; v = K if f == "knee" else A
                    for q in op["life"].split("/"): v = v[q]
                    mg["life"] = m(v, f"data/derived/leg_{f}.json#{op['life']}", f"scripts/leg_map_{f}.py")
                else: mg["life"] = dict(u=None, why=unl)
                e.update(margins=mg, set=sets[op["id"]], passes=op["passes"])
                if stage:
                    wu = max(v["u"] for v in mg.values() if v["u"] is not None)
                    assert op["passes"] == (wu <= 1.0), (op["id"], wu)
                # passes is load only; room is fit_state
                fs = op.get("fit", "not-placed"); e["fit_state"] = fs
                if "fsrc" in op: e["fit_source"] = op["fsrc"]
                if fs == "does-not-fit": e["fit_miss"] = op["fitmiss"]
                if "fitnote" in op: e["fit_note"] = op["fitnote"]
                if not op["passes"]: e["miss"] = op["miss"]
                if "lever" in op: e["lever"] = op["lever"]
                e.update(obtain=op["obtain"], note=op["note"])
                if stage:
                    e["voltage_sensitivity"], t_ = MG.reported_voltage(op["id"]); e["note"] = (op["note"].strip() + ("" if op["note"].strip()[-1:] == "." or not op["note"] else ".") + " " + t_).strip()
                d["options"].append(e)
            (PKG / f"data/shortlists/{stem}.yaml").write_text(dump(d, "# Generated by scripts/leg_build.py; edit that and rerun.\n"))
            if not stage: subprocess.run([sys.executable, str(PKG / "scripts/margins.py"), "--only", stem], check=True); subprocess.run([sys.executable, str(PKG / "scripts/r1_cable_strength.py"), "--only", stem], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    yaml.SafeDumper.ignore_aliases = lambda *a: True
    main()
