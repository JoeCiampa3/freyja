"""dg-012 arm: writes the arm's shortlists, component rows, room and force tables. Run after arm_entries.py and arm_map.py:
  python experiments/dg-012-component-list/package/scripts/arm_build.py
It writes the shortlists without margins, runs margins.py on each, then writes the margins back. Sizes of parts we would make (housings,
drums, mounts) follow the rules printed in data/derived/arm_sizes.json#rules; they are estimates, not designs."""
import json, math, subprocess, sys
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
import margins as M, arm_map as A, r1_cable_strength as RC
PKG, REPO = M.PKG, M.REPO
D = PKG / "data/derived"
S = json.loads((D / "arm_screen.json").read_text())
PK = json.loads((REPO / "data/shoulder/packaging.json").read_text())
FA = json.loads((REPO / "data/shoulder/fall_arc.json").read_text())
YE = json.loads((REPO / "data/shoulder/yaw_elbow_room.json").read_text())
YR = json.loads((REPO / "data/shoulder/yaw_room.json").read_text())
CAT = A.catalog(); AL, ST = 2.70e-6, 7.85e-6     # kg/mm3
ROWS = {k: [] for k in ("thorax", "upper_arm", "forearm", "hand", "head_neck")}
SZ = dict(rules=dict(
    mount="6061 plate the motor's OD across and 6 mm thick, 60 % solid (an estimate; no mount is designed)",
    housing="aluminium tube 2 mm thick round a bare motor, 10 mm longer than it, plus two 5 mm end plates",
    conduit="Aircraft Spruce B-7, 5.556 mm OD, 3.175 mm ID, taken as solid steel at 75 % (coil) ; length = chest distance to P + corridor P to the shoulder centre; two per axis per side",
    drum="aluminium, radius = drum radius + 4 mm flange, 16 mm wide a strand (two grooves, webs, clamps)", capstan="aluminium ring to r 28.94 mm, 10 mm wide a strand, half solid",
    rope="r1_cable_strength.py: 2 x motor peak pull within the breaking load; tried in order 2.5 mm, 3 mm (same 3.175 mm conduit bore; needs a 15 mm drum radius), two strands of 2.5 mm, two of 3 mm (a second pair of conduits)",
    screw_length="nut travel + nut length + 10 mm", nut="PBC BSR0802 cylindrical nut 14 x 16 mm"))
cyl = lambda d, l: dict(type="cylinder", diameter=round(d, 2), length=round(l, 2)); box = lambda *s: dict(type="box", size=list(s))
vol = lambda d, l: math.pi * d * d / 4 * l

def row(seg, slug, part, shape, mass, src, kind, count=1, status="estimated", loc="free", obtain="in-house", hm="no", note="", option="", dep=(), case=(), blocker="", volume=None, rng=None):
    r = dict(id=f"{'arm' if seg == 'thorax' else seg}.{slug}" if seg != "thorax" else f"thorax.{slug}", segment=f"seg.{seg}", part=part, count=count)
    if shape: r["shape"] = shape
    if volume is not None: r["volume_l"] = volume
    if mass is not None: r["mass_kg"] = round(mass, 4)
    if rng: r["range"] = rng
    r.update(located_by=loc, source=src, source_kind=kind, status=status)
    if blocker: r["blocker"] = blocker
    r.update(depends_unreviewed=list(dep))
    if case: r["case"] = list(case)
    if option: r["option_of"] = option
    r.update(obtain=obtain, in_harmonia=hm, note=note); ROWS[seg].append(r); return r["id"]

SRC = "sources/arm-sources.md"
URL = dict(ec30="https://www.maxongroup.com/medias/sys_master/root/9402695155742/Cataloge-Page-EN-303.pdf", gp32s="https://www.maxongroup.com/medias/sys_master/root/9407676317726/GP-32-S.pdf",
           pbc="https://pbclinear.com/products/bsr0802axru-0150-csn-nnn-nnn-n", kss="https://aperza.com/catalog/page/10008301/27269", nsk="https://www.nsk.com/engineering/6901zz-dgbb-sr.html")
DRV = {d["id"]: d for d in yaml.safe_load((PKG / "data/drivers.yaml").read_text())["drivers"]}
Z = " zone: shoulder."

def motor(seg, oid, cid, count, note="", case=()):
    e = CAT[cid]; f = f"catalog/actuators/{cid}.md"
    fm = yaml.safe_load((REPO / f).read_text().split("---")[1])
    return row(seg, f"{oid}.motor", fm["full_name"], cyl(e["od"], e["len"]), e["m"], f, "repo", count, obtain="buy-single", hm="yes" if oid in ("pitch.ak10v3-bowden", "roll.ake90-bowden", "yaw.ri30-gp32", "neck.ak60-6") else "no", option=oid, note=note, case=case)
def board(seg, oid, did, count, note="", case=()):
    b = DRV[did]
    return row(seg, f"{oid}.driver", b["name"], box(*b["box_mm"]), b["mass_g"] / 1000, b["url"], "fetch-summary", count, obtain="buy-single", option=oid, note=(note + " data/drivers.yaml#" + did).strip(), case=case)
def rotor(seg, oid, count, note=""):   # the leg helper's rotor sensor row, copied: the AKE90-8 has none
    return row(seg, f"{oid}.rotor-encoder", "Rotor angle chip, magnet and board", None, .003, "experiments/dg-010-sensor-set/package/sensor-allowances.yaml (branch origin/claude/project-thread-gw7nuv) (the MT6835 joint part, reused on the rotor)", "repo", count, option=oid, volume=.0015, dep=["memo139"], note="The unit has none. The ODrive's on-board chip only serves if the board sits on the rotor axis." + note)
def mount(seg, oid, od, count, note="", case=(), t=6):
    return row(seg, f"{oid}.mount", "Motor mount plate", cyl(od, t), vol(od, t) * AL * .6, "no mount is designed: arm_sizes.json rule `mount`", "estimate", count, option=oid, note=note, case=case)
def bearing(seg, oid, n, note, case=()):
    return row(seg, f"{oid}.bearings", "Ball bearing NSK 6901ZZ, 12 x 24 x 6 mm (Cr 3200 N, C0r 1460 N)", dict(type="ring", od=24, id=12, width=6), .010, URL["nsk"], "fetch-summary", n, obtain="buy-single", option=oid, note=note, case=case)
def derived(key, val): SZ[key] = val; return f"scripts/arm_build.py -> data/derived/arm_sizes.json#{key}"
def housing(seg, oid, cid, count, note=""):
    e = CAT[cid]; od, l = e["od"] + 4, e["len"] + 10; m = (vol(od, l) - vol(e["od"], l) + 2 * vol(od, 5) * .6) * AL
    return row(seg, f"{oid}.mount", "Motor housing and end plates (volume counts the wall only)", None, m, "no housing is designed: arm_sizes.json rule `housing`", "estimate", count, option=oid, volume=round((vol(od, l) - vol(e["od"], e["len"])) / 1e6, 4), note=f"{od:.1f} mm across, {l:.1f} mm long. " + note)

SHORT = {}
def shortlist(stem, joint, hosts, rows_key, rec, note, concept, options): SHORT[stem] = dict(joint=joint, segment_hosts=hosts, load_basis=dict(record=rec, rows=f"data/load_basis/arm.yaml#{rows_key}", note=note), concept=concept, options=options)
def opt(oid, cid, name, dt, st, obtain="buy-single", **kw): return dict(id=oid, motor=dict(name=name, catalog=CAT[cid]["path"] if cid in CAT else cid, count=1), drivetrain=dt, set=st, obtain=obtain, **kw)

def premap(stem, e, axis, fn, holdT):
    out = {}
    for c, (t, w, dt) in A.arr(fn, e, axis).items():
        p = f"data/trials/arm_{stem}_{c}.npz"; np.savez_compressed(PKG / p, torque=np.round(t, 4).astype("f4"), speed=np.round(w, 4).astype("f4"), dt=dt); out[c] = p
    p = f"data/trials/arm_{stem}_hold.npz"; np.savez_compressed(PKG / p, torque=np.array([[holdT]]), speed=np.zeros((1, 1))); out["static-hold-1kg"] = p
    return out

# ---------------- shoulder pitch and roll in the chest by Bowden (0025), both axes as preloaded loops
FORCE = dict(cables={}); CHECK = {}
PLACED = ("pitch.ak10v3-bowden", "pitch.ake90-bowden", "pitch.ak80-8-bowden", "roll.ake90-bowden")   # pitch is searched beside the placed AKE90-8 roll unit
def shoulder_rope(t_pk, rd):
    """First of (d, strands) that closes the row, in the order of arm_sizes.json rule `rope`; the last when none does."""
    menu = [(d, n) for n in (1, 2) for d in (2.5, 3.0) if rd >= RC.MARLOW_DD * d / 2]
    return next(((d, n) for d, n in menu if RC.use(1000 * t_pk / rd, RC.MARLOW[d], n) <= 1), menu[-1])
RATIO = {2: 2.0, 4: 2.4142135624, 6: 3.0, 8: 3.6131}      # circles in a circle: 2, 4 and the harness-included 7 from packaging.yaml; 9 (8 conduits and the harness) from memory of the same tables
def corridor_spare(n):      # mm left in the clavicle's bore at c = 25 mm with n conduits and the harness, as packaging.json#corridor (n = 8 is not in it)
    q = next((c["residual_mm"] for c in PK["corridor"] if c["c_mm"] == 25 and c["conduits"] == n and c["state"] == "on"), None)
    return q if q is not None else round(13.36 - 1.5 - RATIO[n] * 3.0, 2)
def chest(axis, picks, place, corridor):
    opts = []
    for slug, cid, N, brd in picks:
        oid = f"{axis}.{slug}-bowden"; e = CAT[cid]; Pp = S["preload_N"][axis]; bend = A.BEND[axis]; cat = REPO / f"catalog/actuators/{cid}.md"
        hold = {mu: float(A.bowden(np.array([A.STATIC[axis]]), np.zeros(1), N, mu, bend, Pp)[0]) for mu in (.1, .2)}
        maps = premap(oid, e, axis, lambda T, W, Q: (A.bowden(T, W, N, .2, bend, Pp), W * N), hold[.2])
        u1, w1 = A.quick(e, A.arr(lambda T, W, Q: (A.bowden(T, W, N, .1, bend, Pp), W * N), e, axis), hold[.1]); CHECK[oid] = dict(mu010_worst=w1, mu010=u1)
        rd = A.RCAP / N; pk = max(float(np.abs(T).max()) for T, *_ in (A.joint(axis, c) for c in A.CASES))
        s = .2 * math.radians(bend); tight = Pp + pk / A.EC / (A.RCAP / 1000) / 2
        FORCE["cables"][oid] = dict(preload_N=Pp, tight_strand_at_joint_N=round(tight, 1), tight_strand_at_drum_mu020_N=round(tight * math.exp(s), 1))
        mo = motor("thorax", oid, cid, 2, "Chest, both sides." + (f" Placed by the packaging search: least room {place['fit_margin_mm']} mm (data/shoulder/packaging.json)." if oid in PLACED else " Not placed by any search."))
        l = place["distance_to_P_mm"] + corridor
        tpk_ = M.entry(f"catalog/actuators/{cid}.md")["t_pk"]; dr_, ns = shoulder_rope(tpk_, rd); mbl = RC.MARLOW[dr_]
        cab = RC.block(f"Marlow D12 DM20 {dr_:g} mm in a Bowden conduit", dr_, mbl, ns, rd, RC.MARLOW_SRC, was=dict(rope_mm=2.5, breaking_load_n=RC.MARLOW[2.5], strands=1))
        nc = {k: corridor_spare(k) for k in (2 * ns + 2, 2 * ns + 4)}
        CHECK[oid].update(rope_mm=dr_, strands=ns, conduits_per_side=2 * ns, clavicle_spare_mm={str(k): v for k, v in nc.items()}, conduit_bundle_grows_mm=round((RATIO[2 * ns] - 2.0) * 2.778, 2), conduit_margin_left_mm=round(place["conduit_margin_mm"] - (RATIO[2 * ns] - 2.0) * 2.778, 2))
        ref = derived(f"{oid}.conduit_length_mm", round(l, 1))
        co = row("thorax", f"{oid}.conduits", f"Bowden conduit (steel, 5.556 mm OD) with {dr_:g} mm Dyneema DM20 cable ({mbl/1000:.1f} kN break)", cyl(5.556, l), (vol(5.556, l) - vol(3.175, l)) * ST * .75, ref, "estimate", 4 * ns, obtain="buy-single", option=oid, note=f"{'Two strands' if ns == 1 else 'Two pairs of strands, equaliser needed,'} per side: a closed loop, so that a reversing torque never slacks it; preload {Pp:.0f} N. Diameters: data/shoulder/inputs/packaging.yaml. Mass assumes 75 % solid coil. {2*ns} conduits a side for this axis; in the clavicle at c = 25 mm " + "; ".join(f"{k} conduits and the harness leave {v} mm" for k, v in nc.items()) + (" (8 is outside packaging.json: same rule, checked here)" if 8 in nc else "") + ".")
        ref = derived(f"{oid}.drum_radius_mm", round(rd, 2))
        dr = row("thorax", f"{oid}.drum", "Cable drum on the motor output", cyl(2 * rd + 8, 16 * ns), vol(2 * rd + 8, 16 * ns) * AL, ref, "estimate", 2, option=oid)
        cp = row("thorax", f"{oid}.capstan", "Capstan at the shoulder, r 28.94 mm", dict(type="ring", od=57.87, id=40, width=10 * ns), vol(57.87, 10 * ns) * AL * .5, "data/shoulder/packaging.json#/capstan", "repo", 2, loc="axis: jnt.shoulder", option=oid, note="Radius from the repo (memo 70's ball); width 10 mm a strand assumed. Inside the joint ball." + Z)
        mt = mount("thorax", oid, e["od"], 2, "Both sides.")
        be = bearing("thorax", oid, 2, "Outboard support of the drum; both sides.")
        dv = [board("thorax", oid, brd, 2, "Both sides.")] + ([rotor("thorax", oid, 2, " Both sides.")] if "ake90" in cid else []) if brd else "none needed: CubeMars board inside the unit (its 13S limit is unchecked, notes/trunk.md)"
        opts.append(opt(oid, cid, yaml.safe_load(cat.read_text().split("---")[1])["full_name"], dict(type="cable", ratio=N, efficiency=round(A.EC * math.exp(-s), 4), premapped=maps, cable=cab, parts=f"drum r {rd:.2f} mm to capstan r 28.94 mm by a preloaded Bowden loop, {bend} deg of bend; margins at conduit friction 0.20 (unsourced upper value)"),
            dict(motor=[mo], drivetrain=[co, dr, cp], driver=dv, mount=[mt], bearings=[be])))
    return opts
P0 = np.array([e for e in FA["element"]["P-B"] if e["c_mm"] == 25 and e["i_mm"] == 0][0]["P_R_mm"]); SJ = np.array(FA["gates"]["G1"]["sjc_mm"]); COR = float(np.linalg.norm(SJ - P0))
plc = lambda a, i: PK["chest"][a]["candidates"][i]["placement"]["on"]["best"]
R25 = "decisions/0025 (accepted), drive map data/drives/jnt.shoulder.json under 0035 (accepted)"
SN = "180 deg/s with 1 kg and 331.8 deg/s unloaded, plus the 1 kg static hold taken as continuous"
shortlist("arm-shoulder-pitch-chest-bowden", "jnt.shoulder.axis1-pitch", ["seg.thorax"], "jnt.shoulder.pitch", R25, SN, "record 0025 as accepted, memo 110's unit: pitch unit in the chest, Bowden to axis 1; run as a closed loop because the torque reverses",
    chest("pitch", [("ak10v3", "cubemars-ak10-9-v3-kv60", 2.15, None), ("ake90", "cubemars-ake90-8-kv35", 1.25, "drv.odrive-pro"), ("ak80-8", "cubemars-ak80-8-kv60", 2.3, None)], plc("pitch", 1), COR))
shortlist("arm-shoulder-roll-chest-bowden", "jnt.shoulder.axis2-roll", ["seg.thorax"], "jnt.shoulder.roll", R25, SN, "record 0025 as accepted, memo 110's unit: roll unit in the chest, Bowden through the pitch bore",
    chest("roll", [("ake90", "cubemars-ake90-8-kv35", 1.4083, "drv.odrive-pro"), ("ak60-39", "cubemars-ak60-39-v3-kv80", 1.65, None), ("akh70-16", "cubemars-akh70-16-v1-kv41", 1.95, None)], plc("roll", 0), COR))

# ---------------- pitch direct (variant b)
sphere = 85.04
o = []
for slug, cid, brd in (("ake80", "cubemars-ake80-8-kv30", "drv.solo-pico"), ("ak10v3", "cubemars-ak10-9-v3-kv60", None), ("ake90", "cubemars-ake90-8-kv35", "drv.odrive-pro")):
    oid = f"pitch.{slug}-direct"; e = CAT[cid]
    CHECK[oid] = dict(over_axis1_disc_radius_mm=round(e["od"] / 2 - 27.4, 1), over_free_sphere_diameter_mm=round(math.hypot(e["od"], e["len"]) - sphere, 1))
    mo = motor("thorax", oid, cid, 2, f"On axis 1 at the shoulder, both sides. Radius {e['od']/2:.1f} mm against 27.4 mm of disc room about axis 1 (memo 70): {e['od']/2-27.4:.1f} mm over." + Z)
    o.append(opt(oid, cid, yaml.safe_load((REPO / f"catalog/actuators/{cid}.md").read_text().split('---')[1])["full_name"], dict(type="direct", ratio=1.0, efficiency=1.0, parts="unit output is the pitch stage"),
        dict(motor=[mo], drivetrain="none needed: the unit turns the pitch stage itself", driver=[board("thorax", oid, brd, 2, "Both sides.")] + ([rotor("thorax", oid, 2, " Both sides." + Z)] if "ake90" in cid else []) if brd else "none needed: CubeMars board inside the unit", mount=[mount("thorax", oid, e["od"], 2, "Both sides." + Z)], bearings="none needed: the unit's own output bearing carries the drive torque; the main shoulder bearings are sized by the structure helper")))
shortlist("arm-shoulder-pitch-direct", "jnt.shoulder.axis1-pitch", ["seg.thorax"], "jnt.shoulder.pitch", R25, SN, "variant b (Joe, 2026-12-15, not decided): pitch motor on the joint, in the shoulder zone", o)

# ---------------- roll by frameless motor and ball screw (variant c)
g = S["roll_screw_geometry"]; L, ES, LH = 2.0, .9, 24.0
hold = A.STATIC["roll"] / (2 * math.pi / L * LH * ES)
def rfn(T, W, Q):
    _, ds = A.screw_geom(g["sg"] * Q, 30, g["d"], g["b0"]); J = 2 * math.pi / L * ds
    return np.where(T * W >= 0, T / (J * ES), T * ES / J), W * J
g_max = 30.0   # largest lever, mm per rad
sl = round(g["travel"] + 16 + 10, 1); ref = derived("roll_screw_length_mm", sl); life = lambda Ca, F, rev: round((Ca / F) ** 3 * 1e6 / rev)
o = []
for slug, cid, brd in (("k044100", "parker-k044100-7y", "drv.solo-pico"), ("ri60", "cubemars-ri60-kv120", "drv.odrive-pro"), ("ro60", "cubemars-ro60-kv115-lite", "drv.odrive-pro")):
    oid = f"roll.{slug}-screw"; e = CAT[cid]; maps = premap(oid, e, "roll", rfn, hold)
    lbody = e["len"] + 10 + sl; CHECK[oid] = dict(overall_length_mm=round(lbody, 1), diameter_mm=e["od"] + 4, motor_rpm_max=round(max(float(np.abs(np.load(PKG / maps[c])["speed"]).max()) for c in A.CASES) * 60 / 2 / math.pi))
    mo = motor("thorax", oid, cid, 2, "Both sides. Where the unit sits is open: 0025 D4(g) rules out riding on the pitch stage." + Z)
    sc = row("thorax", f"{oid}.screw", "Ball screw, 8 mm, lead 2 mm, with nut (KSS SG0802 C5: Ca 2400 N; or PBC BSR0802: Ca 1320 N, 131 USD)", cyl(14, sl), .10, ref, "estimate", 2, obtain="buy-single", option=oid, note=f"Diameter is the PBC nut's 14 mm. Travel {g['travel']} mm over the trials' {S['roll_q2_trials_deg']} deg; the required span is 128 deg. Mass estimated (a 150 mm PBC assembly is about 0.14 kg)." + Z)
    lv = row("thorax", f"{oid}.lever", "Roll lever, 30 mm, with clevis pins", box(45, 14, 10), 45 * 14 * 10 * AL + .015, "arm from the concept (30 mm); section guessed for 574 N", "estimate", 2, loc="axis: jnt.shoulder", option=oid, note=Z.strip())
    be = bearing("thorax", oid, 4, f"Two per screw, both sides; thrust {g['force']} N against C0r 1460 N radial: an angular-contact pair is the proper choice.")
    o.append(opt(oid, cid, yaml.safe_load((REPO / f"catalog/actuators/{cid}.md").read_text().split('---')[1])["full_name"] + (" on 48 V (speed derived)" if "parker" in cid else ""), dict(type="screw", ratio=None, efficiency=ES, premapped=maps, parts=f"screw lead 2 mm on a 30 mm lever, far pivot at {g['d']} mm; peak nut force {g['force']} N; static hold taken at a 24 mm effective lever"),
        dict(motor=[mo], drivetrain=[sc, lv], driver=[board("thorax", oid, brd, 2, "Both sides." + Z)], mount=[housing("thorax", oid, cid, 2, "Both sides." + Z)], bearings=[be])))
FORCE["roll_screw"] = dict(peak_nut_force_N=g["force"], lever_mm=30, least_effective_lever_mm=g["least_lever"], pin_to_pivot_max_mm=g["s_max"], travel_mm=g["travel"], life_arm_swings_at_peak_KSS=life(2400, g["force"], 2 * g["travel"] / L))
shortlist("arm-shoulder-roll-screw", "jnt.shoulder.axis2-roll", ["seg.thorax"], "jnt.shoulder.roll", R25, SN, "variant c (Joe, 2026-12-15, not decided): frameless motor and ball screw on a lever at the shoulder. Conflicts with 0025 D4(b) (roll by cable) unless amended", o)

# ---------------- yaw in the upper arm
GP = yaml.safe_load((REPO / "catalog/reducers/maxon-gp-32-hp.yaml").read_text()); gp = next(r for r in GP["ratings"] if r["ratio"]["value"] == 51)
BR = yaml.safe_load((REPO / "catalog/brakes/kendrion-servo-slim-line-04-500.yaml").read_text())
Ng, eg = gp["absolute_ratio"]["value"], gp["efficiency"]["value"]
ypk = max(float(np.abs(A.joint("yaw", c)[0]).max()) for c in A.CASES); ywm = max(float(np.abs(A.joint("yaw", c)[1]).max()) for c in A.CASES)
boxes = {b["D_mm"]: b["overall"]["length_mm"] for b in YR["a2"]["baseline"]}
CHECK["yaw.gp32hp-51"] = dict(reducer_peak_u=round(1.25 * ypk / gp["rated_torque_nm"]["value"], 4), reducer_hold_u=round(1.25 * A.STATIC["yaw"] / gp["rated_torque_nm"]["value"], 4), input_speed_u=round(ywm * Ng * 60 / 2 / math.pi / 8000, 4), brake_hold_u=round(1.25 * A.STATIC["yaw"] / Ng / BR["holding_torque_nm"]["value"], 4), hold_without_brake_motor_Nm=round(1.25 * A.STATIC["yaw"] / (Ng * eg), 4))
o = []; ylen = {}
for slug, cid, brd in (("ri30", "cubemars-ri30-kv260", "drv.maxon-epos4-50-5"), ("k032100", "parker-k032100-7y", "drv.maxon-epos4-50-5")):
    oid = f"yaw.{slug}-gp32"; e = CAT[cid]; tot = e["len"] + 55 + 8 + 17; D_ = 38; ylen[oid] = tot
    CHECK[oid] = dict(length_mm=round(tot, 1), diameter_mm=38, box_length_38_mm=boxes[38.0], spare_mm=round(boxes[38.0] - tot, 1), motor_hold_without_brake_u=round(CHECK["yaw.gp32hp-51"]["hold_without_brake_motor_Nm"] / e["t_cont"], 3))
    mo = motor("upper_arm", oid, cid, 1, "On the arm axis, above the reducer." + (" Data sheet is 24 V only; 48 V is not credited." if slug == "ri30" else " 48 V speed derived, not Parker's."))
    gr = row("upper_arm", f"{oid}.reducer", "maxon GP 32 HP planetary, 51:1", cyl(32, 55), .213, "catalog/reducers/maxon-gp-32-hp.yaml", "repo", obtain="buy-single", hm="yes", option=oid, loc="axis: jnt.shoulder")
    bk = row("upper_arm", f"{oid}.brake", "Kendrion Servo Slim Line 04 holding brake", cyl(38, 17), .120, "catalog/brakes/kendrion-servo-slim-line-04-500.yaml", "repo", obtain="unknown", hm="yes", option=oid, note="No price published; whether Kendrion sells one is not known. Without it the static hold overloads the motor.")
    nm = yaml.safe_load((REPO / f"catalog/actuators/{cid}.md").read_text().split('---')[1])["full_name"]
    o.append(opt(oid, cid, nm + (" (24 V rating)" if slug == "ri30" else " on 48 V (speed derived)"), dict(type="gear", ratio=Ng, efficiency=eg, parts="GP 32 HP 51:1 and a holding brake, in line on the arm axis"),
        dict(motor=[mo], drivetrain=[gr, bk], driver=[board("upper_arm", oid, brd, 1, "Supply limit 50 V nominal, 56 V absolute: marginal on a full 13S pack.")], mount=[housing("upper_arm", oid, cid, 1)], bearings=[bearing("upper_arm", oid, 2, "Carry the bare motor's rotor and the reducer input.")]), obtain="unknown"))
cid = "cubemars-ak45-36-v3-kv80"; oid = "yaw.ak45-36"; e = CAT[cid]; ylen[oid] = e["len"]
CHECK[oid] = dict(length_mm=e["len"], diameter_mm=e["od"], over_44_box_mm=round(e["od"] - 44, 1), hold_u=round(1.25 * A.STATIC["yaw"] / e["t_cont"], 3))
o.append(opt(oid, cid, "AK45-36 V3.0 KV80 (24 V)", dict(type="direct", ratio=1.0, efficiency=1.0, parts="housed 36:1 unit on the arm axis"),
    dict(motor=[motor("upper_arm", oid, cid, 1, "55 mm across; the coaxial room is 44 mm, so 11 mm over.")], drivetrain="none needed: 36:1 gearbox inside the unit", driver="none needed: CubeMars board inside the unit; needs a 24 V supply", mount=[mount("upper_arm", oid, 55, 1)], bearings="none needed: the unit's own output bearing")))
shortlist("arm-shoulder-yaw", "jnt.shoulder.axis3-yaw", ["seg.upper_arm"], "jnt.shoulder.yaw.brake-held", R25 + "; no yaw concept is accepted", "as pitch and roll, but the static hold is carried by the brake (memo 85's S-H ruling), checked in data/derived/arm_checks.json", "0025 D4(c) and variant d (Joe, 2026-12-15): yaw on the arm axis in the upper arm, elbow drive below it", o)

# ---------------- elbow: screw pulls a cable pair on a pulley (posterior side of the distal upper arm)
TRV = math.radians(161.7); o = []; EL = {}
RUNWAY = {d: next((c["length_mm"] for c in YE["rows"][0]["cylinders"] if c["D_mm"] == d), None) for d in (20, 30, 38, 44)}
Fpk = lambda rp: 6.34 / (rp / 1000) / .95
def elbow(oid, name, cid, rp, lead, es, gear, brd, Ca, mainlen, dia, parts, lifeCa):
    R = rp / (lead / (2 * math.pi)) * gear; trav = rp * TRV; F = Fpk(rp); revs = 2 * trav / lead
    total = mainlen + trav + 16 + 10
    EL[oid] = total; CHECK[oid] = dict(nut_travel_mm=round(trav, 1), cable_force_peak_N=round(F, 1), cable_force_hold_N=round(5.0042 / (rp / 1000) / .95, 1), length_mm=round(total, 1), diameter_mm=dia, elbow_cycles_at_peak_load=life(lifeCa, F, revs) if lifeCa else None)
    FORCE["cables"][oid] = dict(cable_peak_N=round(F, 1), pulley_radius_mm=rp)
    return dict(type="screw", ratio=round(R, 4), efficiency=round(es * .95, 4), cable=RC.block("Marlow D12 DM20 2.5 mm pair to the elbow pulley", 2.5, RC.MARLOW[2.5], 1, rp, RC.MARLOW_SRC, ratio=R), parts=parts)
def elparts(oid, rp, screwpart, ref_len, src, kind, dia, mass, note):
    sc = row("upper_arm", f"{oid}.screw", screwpart, cyl(dia, ref_len), mass, src, kind, obtain="buy-single", option=oid, note=note)
    pl = row("upper_arm", f"{oid}.pulley", f"Elbow pulley, r {rp} mm, on the forearm", dict(type="ring", od=2 * rp + 3, id=12, width=8), vol(2 * rp + 3, 8) * AL * .6, "radius chosen for travel against force; width guessed", "estimate", loc="axis: jnt.elbow", option=oid)
    cb = row("upper_arm", f"{oid}.cable", "Cable pair, 2.5 mm Dyneema DM20, with nut carriage and end clamps", None, .020, "cable: data/shoulder/inputs/packaging.yaml#/cable; carriage guessed", "estimate", obtain="buy-single", option=oid, volume=.006, note="8.2 kN break; least pulley radius 12.5 mm (10 cable diameters).")
    return [sc, pl, cb]
def scr(oid, k, trav): return derived(f"{oid}.screw_length_mm", round(trav + 26, 1))
sm = lambda l: vol(8, l) * ST + (vol(14, 16) - vol(8, 16)) * ST
# RI30, lead 1
oid = "elbow.ri30-screw"; cid = "cubemars-ri30-kv260"; e = CAT[cid]; dt = elbow(oid, "", cid, 18, 1.0, .85, 1, "", 780, e["len"] + 10 + 12, 42, "KSS SG0801 screw (8 mm, lead 1 mm) driven directly; cable pair on an 18 mm pulley; screw 0.85, cable 0.95 efficiency, both assumed", 780); sl_ = 18 * TRV + 26
o.append(opt(oid, cid, "RI30 KV260 (24 V rating)", dt, dict(motor=[motor("upper_arm", oid, cid, 1, "Bare kit round the screw's end. 24 V rating only.")], drivetrain=elparts(oid, 18, "Ball screw KSS SG0801, 8 mm, lead 1 mm (Ca 780 N, C5)", sl_, scr(oid, "", 18 * TRV), "estimate", 14, sm(sl_), "Ratings: " + URL["kss"] + " (fetch-summary). KSS prints 100 to 210 mm strokes; nut size taken from PBC's 8 x 2."), driver=[board("upper_arm", oid, "drv.maxon-epos4-50-5", 1, "Marginal on a full 13S pack.")], mount=[housing("upper_arm", oid, cid, 1)], bearings=[bearing("upper_arm", oid, 2, "Screw support; an angular-contact pair is the proper choice for thrust.")])))
oid = "elbow.k044050-screw"; cid = "parker-k044050-7y"; e = CAT[cid]; dt = elbow(oid, "", cid, 18, 2.0, .9, 1, "", 2400, e["len"] + 10 + 12, 48.5, "KSS SG0802 or PBC BSR0802 screw (8 mm, lead 2 mm) driven directly; cable pair on an 18 mm pulley", 2400)
o.append(opt(oid, cid, "Parker K044050 on 48 V (speed derived)", dt, dict(motor=[motor("upper_arm", oid, cid, 1, "44.48 mm bare, 48.5 mm housed; the elbow's off-axis room is 44 mm across at most.")], drivetrain=elparts(oid, 18, "Ball screw PBC BSR0802, 8 mm, lead 2 mm (Ca 1320 N, 131 USD) or KSS SG0802 (Ca 2400 N)", sl_, scr(oid, "", 18 * TRV), "estimate", 14, sm(sl_), "Nut 14 x 16 mm: " + URL["pbc"] + " (fetch-summary)."), driver=[board("upper_arm", oid, "drv.solo-pico", 1, "57 mm wide: does not lie across the upper arm (52 mm).")], mount=[housing("upper_arm", oid, cid, 1)], bearings=[bearing("upper_arm", oid, 2, "Screw support; an angular-contact pair is the proper choice for thrust.")]), obtain="unknown"))
oid = "elbow.eci30-gp32s"; dt = elbow(oid, "", None, 18, 2.0, .75, 26 / 7, "", None, 93.3, 32, "maxon GP 32 S 3.7:1 with a 10 mm, lead 2 mm ball screw (0.75 efficiency, maker); cable pair on an 18 mm pulley", None)
CHECK[oid].update(feed_force_u_vs_continuous_474N=round(1.25 * Fpk(18) / 474, 4), feed_speed_u=round(18 * 2.95 / 72, 4))
mo = row("upper_arm", f"{oid}.motor", "maxon EC-i 30, 45 W, 48 V (539484)", cyl(30, 42.3), .156, URL["ec30"], "fetch-summary", obtain="buy-single", option=oid, note="Length: 93.3 mm combination less the 51.0 mm GP 32 S.")
gs = row("upper_arm", f"{oid}.gear", "maxon GP 32 S 3.7:1 gearhead part (363971)", cyl(32, 51), .304, URL["gp32s"], "fetch-summary", obtain="buy-single", option=oid, note="Mass includes the standard 200.8 mm spindle. 474 N continuous, 1255 N intermittent, 72 mm/s.")
ds = elparts(oid, 18, "GP 32 S spindle, 10 mm, lead 2 mm, beyond the gearhead", sl_, scr(oid, "", 18 * TRV), "estimate", 20, 0.0, "Mass counted in the gearhead row. Nut diameter 20 mm assumed; maxon's page gave none.")
hs = row("upper_arm", f"{oid}.mount", "Clamp for the maxon drive", cyl(40, 12), (vol(40, 12) - vol(32, 12)) * AL, "no mount is designed: a 4 mm wall clamp, 12 mm long", "estimate", option=oid)
o.append(dict(id=oid, motor=dict(name="maxon EC-i 30, 45 W, 48 V (539484)", catalog="sources/arm-maxon-eci30-45w-48v.md", count=1), drivetrain=dt, set=dict(motor=[mo], drivetrain=[gs] + ds, driver=[board("upper_arm", oid, "drv.maxon-epos4-50-5", 1, "Marginal on a full 13S pack.")], mount=[hs], bearings="none needed: the screw's thrust bearing is inside the GP 32 S"), obtain="buy-single"))
shortlist("arm-elbow-screw", "jnt.elbow", ["seg.upper_arm"], "jnt.elbow", "decisions/0008 (accepted)", "D7's static and swing rows; 0053's 6.34 N m peak. Rows only, no trajectory", "Joe's leaning (not decided): ball screw in the upper arm pulling a cable pair on an elbow pulley", o)

# ---------------- neck moves
o = []; NC = ["neck-moves"]
for slug, cid, R, brd in (("ak45-36", "cubemars-ak45-36-v3-kv80", 2.0, None), ("ake60", "cubemars-ake60-8-kv80", 2.0, "drv.solo-pico"), ("ak60-6", "cubemars-ak60-6-v3-kv80", 2.0, None)):
    oid = f"neck.{slug}"; e = CAT[cid]; CHECK[oid] = dict(head_speed_at_no_load_deg_s=round(math.degrees(e["w0"] / R)))
    nm = yaml.safe_load((REPO / f"catalog/actuators/{cid}.md").read_text().split('---')[1])["full_name"]
    mo = motor("thorax", oid, cid, 3, "One per neck axis, top of the chest (Harmonia's place for them)." + (" Harmonia's placeholder." if slug == "ak60-6" else ""), NC)
    cb = row("thorax", f"{oid}.cables", "Neck cable pair with a 2:1 drum and pulley", cyl(60, 10), .06, "no neck drive exists; 30 mm pulley, 15 mm drum assumed", "estimate", 3, option=oid, case=NC, blocker="no neck concept exists")
    o.append(opt(oid, cid, nm, dict(type="cable", ratio=R, efficiency=.9, cable=RC.block("Marlow D12 DM20 2.5 mm (assumed: no neck concept exists)", 2.5, RC.MARLOW[2.5], 1, 15.0, RC.MARLOW_SRC), parts="2:1 cable pair per axis (assumed: no neck concept exists)"), dict(motor=[mo], drivetrain=[cb], driver=[board("thorax", oid, brd, 3, "24 V motor on a 48 V bus: the board must limit current.", NC)] if brd else "none needed: CubeMars board inside the unit", mount=[mount("thorax", oid, e["od"], 3, case=NC)], bearings=[bearing("thorax", oid, 6, "Two per cable pulley.", NC)]), **(dict(note="A 24 V unit, as yaw.ak45-36 says: it cannot run from the 48 V bus directly. The 24 V supply for three neck motors is not sized: no converter row exists for it, and nobody checked it against abdomen.dcdc-24v (200 W), which also feeds the computer") if slug == "ak45-36" else {})))
shortlist("arm-neck", "jnt.cervicothoracic (each of 3 axes)", ["seg.thorax", "seg.head_neck"], "jnt.cervicothoracic.neck-moves", "none exists; STAND-IN: static head moment with the neck horizontal", "No head speed is set, so only torque is checked. Every axis is loaded with the full moment, which overstates turning the head", "case neck-moves; with the neck rigid (what the roadmap says) none of these exist", o)

# ---------------- rooms
CHECK["room"] = dict(yaw_box_from_sjc_mm=43.94, coaxial_box_length_by_diameter_mm=boxes, elbow_zone_top_below_sjc_mm=YE["end_below_sjc_mm"], elbow_room_below_100mm={str(k): v for k, v in RUNWAY.items()}, upper_arm_sjc_to_elbow_mm=255.42)
ser = {}
for y in ylen:
    ends = 43.94 + ylen[y]; slim = None; rowy = min(YE["rows"], key=lambda r: abs(r["s0_below_sjc_mm"] - math.ceil(ends / 10) * 10)); avail = YE["end_below_sjc_mm"] - ends
    for k in EL:
        need = next((c["length_mm"] for c in rowy["cylinders"] if c["D_mm"] >= min(CHECK[k]["diameter_mm"], 44)), 0)
        slim = next(c["length_mm"] for c in rowy["cylinders"] if c["D_mm"] == 20)
        ser[f"{y}+{k}"] = dict(measured_room_20mm_across_mm=slim, over_measured_room_by_mm=round(EL[k] - slim, 1), measured_room_starts_below_sjc_mm=rowy["s0_below_sjc_mm"], yaw_mm=round(ylen[y], 1), elbow_mm=round(EL[k], 1), sum_mm=round(ylen[y] + EL[k], 1), straight_room_below_yaw_mm=round(avail, 1), over_by_mm=round(EL[k] - avail, 1), room_at_the_drive_diameter_mm=need)
CHECK["series"] = ser
WREQ = {"pitch": 13.21875453, "yaw": 13.21875453, "roll": 5.791002458}
for i_, n_ in (("1", "pitch"), ("2", "roll"), ("3", "yaw")): WREQ[n_] = A.DEM[i_]["D1_peak_speed_rad_s"]["331.8"]
for d in SHORT.values():
    ax = d["joint"].rsplit("-", 1)[-1]
    if ax not in WREQ: continue
    for q in d["options"]:
        e_ = M.entry(q["motor"]["catalog"]); R_ = q["drivetrain"]["ratio"] or 2 * math.pi / L * g_max
        CHECK.setdefault(q["id"], {}).update(required_set_speed_u=round(WREQ[ax] * R_ / e_["w0"], 4), arm_speed_at_no_load_deg_s=round(331.8 * e_["w0"] / (WREQ[ax] * R_), 1), arm_speed_at_no_load_away_from_singular_line_deg_s=round(math.degrees(e_["w0"] / R_), 1))
json.dump(CHECK, open(D / "arm_checks.json", "w"), indent=1, sort_keys=True)

# ---------------- clavicle hardware, fall sweep, joint parts
th = math.radians(15.3); Lc, Rb, Rm = COR, FA["R_B_mm"], 13.36
zz, rr = np.meshgrid(np.arange(-80, 260, .5) + .25, np.arange(0, 140, .5) + .25, indexing="ij")
ang = np.arctan2(rr, zz); rad = np.hypot(rr, zz)
cap = np.where(ang <= th, np.abs(rad - Lc), np.hypot(rr - Lc * math.sin(th), zz - Lc * math.cos(th)))
axs = np.hypot(rr, np.maximum(np.maximum(Lc - 60 - zz, zz - Lc), 0))
t_ = np.clip(rr * math.sin(th) + zz * math.cos(th), 0, Lc); cone = np.where((ang <= th) & (rad <= Lc), 0, np.hypot(rr - t_ * math.sin(th), zz - t_ * math.cos(th)))
cone = np.where((ang <= th) & (rad > Lc), rad - Lc, cone)
wgt = 2 * math.pi * rr * .25 / 1e6; V = lambda m: float(wgt[m].sum())
rest = (np.hypot(rr, zz - Lc) <= Rb) | (np.hypot(rr, zz - np.clip(zz, 0, Lc)) <= Rm)
sw = (cap <= Rb) | (axs <= Rb) | (cone <= Rm)
ref = derived("fall_sweep_volume_l", round(V(sw), 3)); SZ["fall_module_at_rest_volume_l"] = round(V(rest), 3)
row("thorax", "clavicle-fall-sweep", "Room the shoulder module and clavicle sweep in a fall (kept empty)", None, 0.0, ref, "derived", 2, volume=round(V(sw), 3), obtain="n/a", hm="stand-in", note=f"Joint ball r {Rb} mm and member r {Rm} mm swung 15.3 deg every way about the sternal pivot, and the ball 60 mm inward (0025 D7(c), D8(b)). Counts the parts at rest ({V(rest):.2f} l) and the share outside the chest skin. Overlaps the shoulder parts listed on their own ({V(rest):.2f} l a side): do not add both. Harmonia carries 0.6 l and 0.4 kg." + Z)
row("thorax", "clavicle-sternal-joint", "Sternal ball joint of the clavicle with spin lock", cyl(26.72, 26.72), vol(26.72, 26.72) * 2 / 3 * ST, "data/shoulder/fall_arc.json#/element/P-A/3/on/node_ball_radius_mm", "repo", 2, loc="axis: sternal pivot (0025 D6(b))", note="Largest ball the skin allows; steel assumed. Must carry 30 kN (0025 D7(e)); no part is designed." + Z)
row("thorax", "clavicle-absorber-lateral", "Fall absorber, shoulder first (540 J, 20 kN, 60 mm along the clavicle)", cyl(23.7, 40), .15, "decisions/0025-shoulder-actuation-concept.md#D7(h)", "repo", 2, loc="neighbour: clavicle", obtain="unknown", note="Mass and 40 mm height from the record. Diameter is the clavicle's inside (13.36 mm less a 1.5 mm wall), mine. No element is chosen." + Z)
row("thorax", "clavicle-absorber-arm", "Fall absorber, hand and arm (430 J, 20 kN, 45 mm)", cyl(23.7, 30), .10, "decisions/0025-shoulder-actuation-concept.md#D7(h)", "repo", 2, loc="neighbour: clavicle", obtain="unknown", note="As the lateral absorber; the record allows one element to serve both." + Z)
row("thorax", "shoulder-gimbal", "Pitch and roll stage inside the joint ball", cyl(57.88, 38.6), vol(57.88, 38.6) * .3 * AL, "data/shoulder/fall_arc.json#/R_B_mm", "repo", 2, loc="axis: jnt.shoulder", note="The ball's own volume (r 28.94 mm); 30 % solid aluminium assumed. Holds the main bearings and capstans, which are listed apart." + Z)
row("thorax", "shoulder-torque-limiters", "Slip clutch or torque limiter, one per shoulder axis", None, None, "decisions/0025-shoulder-actuation-concept.md#D6(e)", "none", 6, status="unknown", obtain="unknown", blocker="0025 D6(e) asks for one per axis; no element, slip torque or place is chosen", note=Z.strip())
row("thorax", "shoulder-overload-bypass", "Contact that carries a fall past the shoulder bearings", None, None, "decisions/0025-shoulder-actuation-concept.md#D6(e)", "none", 2, status="unknown", obtain="unknown", blocker="0025 indicates a spherical contact round the joint ball but does not decide it; 30 kN", note=Z.strip())
row("thorax", "shoulder-encoders", "Joint angle chip and magnet, 3 per shoulder (MT6835)", None, .003, "experiments/dg-010-sensor-set/package/sensor-list.md (branch origin/claude/project-thread-gw7nuv)", "repo", 6, volume=.0015, dep=["memo139"], obtain="in-house", loc="axis: jnt.shoulder", note="Yaw's chip may sit in the upper arm. Board to be made." + Z)
row("thorax", "shoulder-ball-socket", "Ball and socket shoulder with cable drive (parked idea)", None, None, "Joe's notes of 2026-12-15; no repo product", "none", 2, status="unknown", obtain="unknown", blocker="parked: no geometry, cable count or load map exists for it", note=Z.strip())

UA = "bodyplan/allowances.yaml#seg."
def common(seg, skin, harv, harm):
    row(seg, "shell-skin", "Shell and skin (outside the inner volume)", None, skin, UA + f"{seg}/shell-skin", "repo", volume=0.0, loc="skeleton", obtain="in-house", hm="yes"); row(seg, "harness", "Harness", None, harm, UA + f"{seg}/harness", "repo", volume=harv, obtain="in-house", hm="yes", note="A first guess in Harmonia.")
common("upper_arm", .296, .02, .05); common("forearm", .216, .02, .05); common("hand", .146, .01, .02); common("head_neck", .879, .05, .1)
S139 = "experiments/dg-010-sensor-set/package/sensor-list.md (branch origin/claude/project-thread-gw7nuv)"
row("upper_arm", "elbow-encoder", "Elbow angle chip and magnet (MT6835)", None, .003, S139, "repo", volume=.0015, dep=["memo139"], loc="axis: jnt.elbow", note="Board to be made; the maker's part has no seller read.")
row("upper_arm", "motor-encoders", "Motor-side angle chip and magnet for each bare motor (yaw, elbow)", None, .003, S139 + "; same chip as the joint's", "repo", 2, volume=.0015, dep=["memo139"], loc="neighbour: motors", note="Only for the bare-motor options; memo 139 leaves these inside the drives.")
row("upper_arm", "elbow-extension-stop", "Elbow straight-arm stop faces (30 kN)", None, None, "decisions/0008-elbow-load-basis.md#D6(f)", "none", status="unknown", obtain="in-house", loc="axis: jnt.elbow", blocker="sized with the bone and elbow joint by the structure helper: 30 kN along the arm and 320 N m at the stop")
for s_, n in (("forearm", "wrist lock"),): row(s_, "wrist-encoder", "Wrist angle chip and magnet (locked wrist)", None, .003, S139, "repo", volume=.0015, dep=["memo139"], loc="axis: jnt.wrist"); row(s_, "sensor-reader", "Reader board for the locked joints' chips", None, .004, S139, "repo", volume=.003, dep=["memo139"], note="To be made.")
row("forearm", "wrist-lock", "Rigid wrist interface to the hand dummy", cyl(22.5, 15), vol(22.5, 15) * AL * .6, "forearm section at the wrist, data/envelope/forearm_R_sections.csv (r 11.25 mm inside a 5 mm shell); 15 mm length guessed", "estimate", loc="axis: jnt.wrist")
row("forearm", "v2-wrist-finger-motors", "Room kept for v2 wrist and finger motors", None, None, "bodyplan/STATUS.md", "none", status="unknown", obtain="n/a", blocker="nobody has sized wrist or finger drives (memo 110 finding 8); the forearm holds 0.426 l inside a 5 mm shell, 26 mm radius at the elbow end and 11 mm at the wrist", note="No elbow part here uses this room: the elbow drive sits in the upper arm.")
hv = .1189; row("hand", "mass-dummy", "Hand mass dummy on the wrist interface", None, .325 - .146 - .02, "decisions/0008-elbow-load-basis.md#D2 (hand 0.325 kg)", "repo", volume=round((.325 - .166) / 2.7, 4), loc="axis: jnt.wrist", note="v1 carries a dummy (roadmap rm.v1-forearm-structure). 0.325 kg budget less skin and harness, as aluminium.")
row("hand", "v2-finger-parts", "Room kept for v2 finger joints, tendons and touch sensors", None, None, "bodyplan/STATUS.md", "none", status="unknown", obtain="n/a", blocker=f"no hand design exists; the hand holds {hv} l inside a 5 mm shell")
row("head_neck", "mass-dummy", "Head ballast to the sheet's mass", None, 4.355 - .879 - .1 - .013, "params/snapshot.csv head_neck_mass 4.355 kg", "estimate", volume=round(3.363 / 7.85, 3), loc="skeleton", note="v1 head is a mass on its final mount, no vision (roadmap rm.v1-head-structure). 4.355 kg less skin, harness and sensors, taken as steel; neck structure comes out of it.")
row("head_neck", "neck-encoders", "Neck angle chips and magnets (3)", None, .003, S139, "repo", 3, volume=.0015, dep=["memo139"], loc="axis: jnt.cervicothoracic"); row("head_neck", "sensor-reader", "Reader board for the neck's chips", None, .004, S139, "repo", volume=.003, dep=["memo139"], note="To be made.")
row("head_neck", "neck-lock", "Rigid neck joint", cyl(80, 20), vol(80, 20) * AL * .5, "neck section, data/envelope/head_neck_sections.csv (r 40 mm inside a 5 mm shell); 20 mm height guessed", "estimate", loc="axis: jnt.cervicothoracic", case=["neck-rigid"])
row("head_neck", "v2-face-motors-cameras", "Room kept for v2 face motors, cameras and microphones", None, None, "bodyplan/STATUS.md", "none", status="unknown", obtain="n/a", blocker="face drives never sized; memo 139 left cameras and microphones as placeholders. The head and neck hold 2.97 l inside a 5 mm shell", dep=["memo139"])
for s_, rs in ROWS.items(): (PKG / f"data/components/arm-{s_}.yaml").write_text(f"# dg-012 arm rows for seg.{s_}; generated by scripts/arm_build.py. Chest rows count both sides; limb rows are per side.\n" + yaml.safe_dump(rs, sort_keys=False, width=170))
json.dump(SZ, open(D / "arm_sizes.json", "w"), indent=1, sort_keys=True)

pk = {a: max(float(np.abs(A.joint(a, c)[0]).max()) for c in A.CASES) for a in A.AX}
FORCE.update(joint_peak_Nm=dict({a: round(v, 3) for a, v in pk.items()}, elbow=6.34), actuator_port_peak_Nm=dict(pitch=15.992, roll=18.304, yaw=6.016, elbow=6.34, source="data/drives/jnt.shoulder.json, 0053"),
    structure_ceiling_Nm=dict(pitch=64.0, roll=73.2, yaw=24.1, elbow=25.4, source="decisions/0053"), static_hold_Nm=dict({a: round(v, 3) for a, v in A.STATIC.items()}, elbow=5.004), head=S["head"],
    fall=dict(cap_kN=20, rating_kN=30, source="decisions/0025 D7", clavicle_member_length_mm=round(COR, 1), clavicle_max_radius_mm=13.36, sternal_pivot_mm=[float(x) for x in P0], shoulder_centre_mm=[float(x) for x in SJ],
        cases={f: dict(axial_share=[min(q["a"] for q in FA["rows"] if q["family"] == f and q["c_mm"] == 25 and q["i_mm"] == 0), max(q["a"] for q in FA["rows"] if q["family"] == f and q["c_mm"] == 25 and q["i_mm"] == 0)], lever_mm=[min(q["lever_mm"] for q in FA["rows"] if q["family"] == f and q["c_mm"] == 25 and q["i_mm"] == 0), max(q["lever_mm"] for q in FA["rows"] if q["family"] == f and q["c_mm"] == 25 and q["i_mm"] == 0)], energy_J=540 if f == "lateral" else 430) for f in ("forward", "backward", "sideways", "lateral")},
        elbow_stop_axial_kN=30, elbow_stop_moment_Nm=320, service_moment_at_sternal_pivot_Nm=140))
json.dump(FORCE, open(D / "arm_forces.json", "w"), indent=1, sort_keys=True)

# ---------------- margins
LEV = {
 "pitch.ak80-8-bowden": "A lighter arm, a slower loaded swing, or a measured conduit friction near 0.05 to 0.10; or Joe's variant b, which has no conduit loss",
 "pitch.ake80-direct": "About 8 % less loaded-swing torque (a slower or lighter loaded row)",
 "yaw.ri30-gp32": "A CubeMars statement that the RI30 may run at 48 V, or an unloaded limit of 320 deg/s, or a speed limit only near the gimbal's singular line", "yaw.k032100-gp32": "See the length check", "yaw.ak45-36": "11 mm more coaxial room (Joe's girth lever) and an arm speed below 137 deg/s everywhere; a speed limit only near the gimbal's singular line still leaves the unloaded row 6 % too fast",
 "neck.ak60-6": "A stronger unit, more reduction (about 2.8:1), or a tilt limit well short of horizontal"}
for stem, d in SHORT.items():
    f = PKG / f"data/shortlists/{stem}.yaml"; f.write_text(yaml.safe_dump(d, sort_keys=False, width=170))
    subprocess.run([sys.executable, str(PKG / "scripts/margins.py"), "--only", stem], check=True); subprocess.run([sys.executable, str(PKG / "scripts/r1_cable_strength.py"), "--only", stem], check=True, stdout=subprocess.DEVNULL)
    CS = json.loads((D / "cable_strength.json").read_text())["options"]
    mj = json.loads((D / f"margins/{stem}.json").read_text())
    for op in d["options"]:
        r = mj[op["id"]]; mm = {}
        for k in ("envelope", "recurring_peak", "tail", "thermal", "life"):
            u = r[k].get("u"); mm[k] = dict(u=u, script="scripts/margins.py", derived=f"data/derived/margins/{stem}.json#{op['id']}/{k}/u") if u is not None else dict(u=None, why=r[k].get("why", "not closed"))
        c = CHECK.get(op["id"], {})
        if op["id"] in CS: mm["cable_strength_at_motor_peak"] = dict(u=CS[op["id"]]["u"], script="scripts/r1_cable_strength.py", derived=f"data/derived/cable_strength.json#options/{op['id']}/u")
        if "mu010_worst" in c: mm["worst_at_friction_0.10"] = dict(u=c["mu010_worst"], script="scripts/arm_build.py", derived=f"data/derived/arm_checks.json#{op['id']}/mu010_worst")
        if "required_set_speed_u" in c: mm["speed_over_required_set"] = dict(u=c["required_set_speed_u"], script="scripts/arm_build.py", derived=f"data/derived/arm_checks.json#{op['id']}/required_set_speed_u")
        bad = {k: v["u"] for k, v in mm.items() if v.get("u") is not None and v["u"] > 1 and not k.startswith("worst")}
        st = op.pop("set"); ob = op.pop("obtain"); op["margins"] = mm; op["set"] = st
        fit = ""
        i = op["id"]
        if i.startswith("pitch") and i.endswith("direct"): fit = f"Does not fit on axis 1: radius {c['over_axis1_disc_radius_mm']} mm over the 27.4 mm of room (memo 70); as a block, {c['over_free_sphere_diameter_mm']} mm larger than the biggest free sphere (85 mm, 149 mm from the joint)."
        if i in ("yaw.ri30-gp32", "yaw.k032100-gp32") and c["spare_mm"] < 0: fit = f"Does not fit with its brake: {c['length_mm']} mm long against {c['box_length_38_mm']} mm of 38 mm room, {-c['spare_mm']} mm over."
        if i == "yaw.ak45-36": fit = "Does not fit: 55 mm across against 44 mm."
        if i.startswith("elbow"):
            x = ser["yaw.ri30-gp32+" + i]; fit = f"Does not fit below the RI30 yaw unit: {x['elbow_mm']} mm long against {x['measured_room_20mm_across_mm']} mm of measured room (20 mm across, off axis, from {x['measured_room_starts_below_sjc_mm']} mm below the shoulder), {x['over_measured_room_by_mm']} mm over; {x['over_by_mm']} mm over even on a straight line to the elbow."
        # memo 86 had this unit 11.24 mm short beside the roll unit; the regenerated data/shoulder/packaging.json places it (8.14 mm to spare)
        op["passes"] = not bad        # load only; room is fit_state
        src = ""
        if i in PLACED: src = f"data/shoulder/packaging.json#/chest/{i.split('.')[0]}/candidates (placement/on: motor cylinder and conduits, spine and reservations kept; pitch beside the AKE90-8 roll unit). Drum, mount, driver board, battery and computer are not in that search" + (f". That search ran a pair of conduits; the {c['conduits_per_side']} this option now needs make the bundle {c['conduit_bundle_grows_mm']} mm larger in radius, which leaves {c['conduit_margin_left_mm']} mm" if c.get("strands", 1) > 1 else "")
        if i == "yaw.ri30-gp32": src = f"data/derived/arm_checks.json#yaw.ri30-gp32/spare_mm ({c['length_mm']} mm long, {c['spare_mm']} mm to spare in the 38 mm room; the 42 mm motor housing has 102.06 mm of room). The driver board is not placed"
        op["fit_state"] = "does-not-fit" if fit else "fits-checked" if src else "not-placed"
        if src and not fit: op["fit_source"] = src
        if fit: op["fit_miss"] = fit
        VOC, ps = M.reported_voltage(i)
        if "required_set_speed_u" in c:      # the shoulder's required-speed row on a sagging bus: speeds x V / rated voltage
            v0 = M.entry(op["motor"]["catalog"])["voltage"]
            VOC.update({f"u_required_speed_{str(v).replace('.', 'p')}v": round(c["required_set_speed_u"] / min(1.0, v / v0), 4) for v in (43.2, 39)})
        th = mj[i]["thermal"]
        if (th.get("u") or 0) > 1 and th.get("note"): LEV[i] = f"A sourced trajectory for the {th['case']} case: its RMS replaces the peak, and the row closes under {100/th['u']:.0f} % of the peak; or a bounded duration and rest with a thermal model in the catalog entry (adr-0009 D5(a) asks for both); or a larger motor"
        if c.get("strands"):
            q = CS[i]; ps = f"Rope: {c['strands']} x {c['rope_mm']:g} mm a side stands the unit's {q['tension_n']/1000:.1f} kN peak pull at {q['u']:.2f}" + (f"; the single 2.5 mm strand first listed did not ({q['before']['u']:.2f})" if q["before"]["u"] > 1 else "") + ". " + ps
        op["note"] = (op.get("note", "").rstrip() + ("" if op.get("note", ".").rstrip()[-1:] == "." else ".") + " " + ps).strip(); op["voltage_sensitivity"] = VOC
        parts = [f"{k} {u} ({(u-1)*100:.0f} % over)" if u < 9999 else f"{k}: faster than the motor's no-load speed" for k, u in bad.items()]
        if parts: op["miss"] = "; ".join(parts)
        if parts or fit: op["lever"] = LEV.get(i, "") or ("Arm length is fixed; a shorter yaw unit, or the elbow motor beside the screw (Joe rejected side by side), or a wider arm (girth lever)" if i.startswith("elbow") else "Room at the shoulder: another place or a smaller unit")
        if i == "yaw.k032100-gp32" and fit: op["lever"] = "A holding means at most 2 mm long in the 32 mm bore (no brake read is that short), or a longer coaxial room"
        op["fit"] = fit or ("fits, see fit_source" if src else "nobody has checked the room" + (" beside the pitch unit; the motor and its conduits alone have a place in data/shoulder/packaging.json" if i.startswith("roll") and i.endswith("bowden") else "")); op["obtain"] = ob
    f.write_text("# Generated by scripts/arm_build.py. `passes` is load only; room is `fit_state`.\n" + yaml.safe_dump(d, sort_keys=False, width=170))
# every yaw and elbow pair: length, room, and whether both members close their load rows
PASS = {op["id"]: op["passes"] for d in SHORT.values() for op in d["options"]}
for k, v in ser.items(): y, e_ = k.split("+"); v.update(yaw_passes_load=PASS[y], elbow_passes_load=PASS[e_], both_pass_load=PASS[y] and PASS[e_])
short = lambda ks: (lambda k: dict(pair=k, sum_mm=ser[k]["sum_mm"], elbow_mm=ser[k]["elbow_mm"], room_mm=ser[k]["measured_room_20mm_across_mm"], over_by_mm=ser[k]["over_measured_room_by_mm"]))(min(ks, key=lambda k: ser[k]["sum_mm"])) if ks else None
CHECK["series_summary"] = dict(shortest_of_any_kind=short(list(ser)), shortest_whose_members_both_pass_load=short([k for k in ser if ser[k]["both_pass_load"]]), pairs=len(ser), pairs_that_fit=sum(v["over_measured_room_by_mm"] <= 0 for v in ser.values()),
    note="sum_mm = yaw stack plus elbow drive; room_mm = the measured clear length 20 mm across below the yaw stack's end; over_by_mm = elbow drive less room. The AK45-36 yaw unit is 55 mm across against 44 mm of room, so its pairs miss on width as well")
json.dump(CHECK, open(D / "arm_checks.json", "w"), indent=1, sort_keys=True)
