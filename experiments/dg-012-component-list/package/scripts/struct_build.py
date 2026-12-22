"""dg-012 helper struct: writes data/components/struct-<segment>.yaml from the two derived files. Run after struct_sections.py and struct_bearings.py."""
import json
from pathlib import Path
import yaml
PKG = Path(__file__).resolve().parents[1]
S = json.loads((PKG / "data/derived/struct_sections.json").read_text()); M, DE = S["members"], S["deflection_mm"]
B = json.loads((PKG / "data/derived/struct_bearings.json").read_text())
SRC = "scripts/struct_sections.py -> data/derived/struct_sections.json#members/"
rows = {}


def add(seg, slug, part, shape, mass, src, blocker="", rng=None, note="", count=1, loc="skeleton", obtain="in-house", harm="no", vol=None, kind="derived"):
    r = dict(id=f"{seg}.{slug}", segment=f"seg.{seg}", part=part, count=count)
    if shape: r["shape"] = shape
    if vol is not None: r["volume_l"] = vol
    r["mass_kg"] = round(mass, 4)
    if rng: r["range"] = rng
    r.update(located_by=loc, source=src, source_kind=kind, status="estimated", blocker=blocker, depends_unreviewed=[], option_of="", obtain=obtain, in_harmonia=harm, note=note)
    rows.setdefault(seg, []).append(r)


def sh(x): return dict(type="tube", od=x["od"], id=x["id"], length=x["length"])
def e(txt, vol, mass): return dict(assumes=txt, volume_l=round(vol, 4), mass_kg=round(mass, 4))
def tb(x): return f"{x['od']:g} mm across, {x['wall']:g} mm wall"
DB, PKT, ADV = "0053's ceilings on the dataset torque basis only (the smaller one)", "if the shortlisted motors are selected, 0053 D5", "meets the advisory 1 mm deflection (0019 D3)"
fits = lambda x: x and x.get("fits") is not False
KT = "at a stress concentration of 2 (a hole, a bond or a sharp step at the worst place)"
ALLOY = dict(al6061="6061-T6", al7075="7075-T6", cfrp="CFRP 0/90")
def kt2(m):
    """The smallest section that stands with Kt = 2, or the solid bar that does not."""
    r = []
    for k, x in m["plain"]["at_kt_2"].items():
        if x["passes"]: r.append(e(f"{ALLOY[k]} tube: {x['od_mm']:g} mm across, {x['wall_mm']:g} mm wall: {KT}", x["volume_l"], x["mass_kg"]))
        else:
            v = 3.14159265 / 4 * x["room_mm"] ** 2 * m["length"] / 1e6
            r.append(e(f"{ALLOY[k]}: NO SECTION {KT}: a solid bar at the full {x['room_mm']:g} mm is still at {x['u_of_a_solid_bar']}", v, v * {"al6061": 2.70, "al7075": 2.81, "cfrp": 1.60}[k]))
    return r
def kt2n(m):
    q = m["plain"]["at_kt_2"]
    if not any(x["passes"] for x in q.values()): return f"At Kt 2 NO material here has a passing section: solid bars at the full {q['al7075']['room_mm']:g} mm are at " + ", ".join(f"{x['u_of_a_solid_bar']} ({ALLOY[k]})" for k, x in q.items()) + ". So no hole, bond or sharp step may sit in the narrow part, or the bone needs more room there. "
    return "At Kt 2 it takes " + ", ".join(f"{x['od_mm']:g} x {x['wall_mm']:g} mm and {x['mass_kg']:.2f} kg ({ALLOY[k]})" for k, x in q.items() if x["passes"]) + ". "
def small(text, ok): return text + (" (compact: the smallest listed of its material)" if ok else " (wide)")
def extra(m, dfl=None, defl_key=None, dataset=True):
    """The labelled second sections: dataset basis, advisory 1 mm, largest shortlisted motor peak."""
    r = []
    for mat in ("7075-T6", "CFRP 0/90"):
        x = m["dataset_basis"][mat].get("smallest") if dataset else None
        if fits(x): r.append(e(f"{mat} tube: {tb(x)}: {DB}", x["occupied_l"], x["mass_kg"]))
    for mat in ("7075-T6", "CFRP 0/90"):
        x = m["stiff_1mm"].get(mat)
        if fits(x) and "od" in x: r.append(e(f"{mat} tube: {tb(x)}: {ADV}" + (f", {x['deflection_mm']} mm" if "deflection_mm" in x else ""), x["occupied_l"], x["mass_kg"]))
    for mat in ("7075-T6", "CFRP 0/90"):
        x = m["at_motor_peak"][mat].get("smallest")
        if fits(x): r.append(e(f"{mat} tube: {tb(x)}: {PKT}", x["occupied_l"], x["mass_kg"]))
    return r
PM = S["largest_shortlisted_motor_peak"]; C4_ = S["ceilings_nm"]
over = lambda js: "; ".join(f"{j} {PM[j]['nm']:.0f} N m ({PM[j]['option']}) against {c:.0f}" for j, c in js if PM[j]["nm"] > c)
def ab(m):
    r = []
    for mat in ("6061-T6", "7075-T6"):
        if not m["a"][mat]["fits"]: continue
        for w in ("smallest", "lightest"): r.append(e(f"(a) {mat} tube, {w}: {tb(m['a'][mat][w])}; nothing inside", m["a"][mat][w]["occupied_l"], m["a"][mat][w]["mass_kg"]))
    for w in ("smallest", "lightest"): r.append(e(f"(b) CFRP 0/90 tube, {w}: {tb(m['b'][w])}; nothing inside; bonded ends not designed", m["b"][w]["occupied_l"], m["b"][w]["mass_kg"]))
    return r
def cc(m, ids):
    r = []
    for i, t in ids:
        for mat in ("7075-T6", "CFRP 0/90"):
            x = m["c"][i][mat]; r.append(e(f"(c) {mat} tube round {t}: bore {x['id']:g} mm, wall {x['wall']:g} mm. Volume is ADDED volume, the wall plus any thinner tube below", x["added_l"], x["mass_kg"]))
    return r


STUM = "The stumble load (0019 D1(c), 3 to 5 body weights) has no source and no line of action."
f = M["femur"]; RK = f["plain"]["tube_round_actuator"]["knee-ri85"]
add("thigh", "bone", "Femur, joint centre to joint centre", sh(f["a"]["7075-T6"]["smallest"]), f["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "femur/a/7075-T6/smallest/od",
    STUM + " The knee fall zone has no force cap (0037, 0044), and no fall load on the femur is in the repo.", ab(f) + extra(f) + kt2(f) + cc(f, [("knee-ri85", "the RI85 knee kit, screw and nut"), ("hiprot-ake90", "the AKE90-8 hip rotation motor")]),
    f"Shape is (a) 7075, smallest outside, at 0053's ceilings on the larger torque basis (hip {C4_['hip1']:.0f} and {C4_['hip2']:.0f} N m, knee {C4_['knee']:.0f}). Barrel only, no end fittings. Deflection of this section: {max(DE['7075-T6']['femur_frontal']['smallest'], DE['7075-T6']['femur_sagittal']['smallest'])} mm against the advisory 1 mm (0019 D3); 1 mm needs {tb(f['stiff_1mm']['7075-T6'])} in 7075 ({f['stiff_1mm']['7075-T6']['mass_kg']:.2f} kg) or {tb(f['stiff_1mm']['CFRP 0/90'])} in CFRP ({f['stiff_1mm']['CFRP 0/90']['mass_kg']:.2f} kg). " + kt2n(f) +
    f"(c) round the RI85 knee kit is {RK['cfrp']['wall_mm']:g} mm of wall and {RK['cfrp']['added_l']:.2f} l added in CFRP, {RK['al7075']['wall_mm']:g} mm and {RK['al7075']['added_l']:.2f} l in 7075; it needs the motor fixed in the bone: today's design swings it on trunnions. "
    f"Shortlisted motors past their ceiling: {over([(j, C4_[j]) for j in ('hip1', 'hip2', 'hiprot', 'knee')])}.")
t = M["tibia"]
st7, stc = t["stiff_1mm"]["7075-T6"], t["stiff_1mm"]["CFRP 0/90"]
stiffT = "1 mm needs " + " or ".join(f"{tb(x)} in {n} ({x['mass_kg']:.2f} kg)" if "od" in x else f"more than the 39.5 mm there is in {n} (a solid bar gives {x['solid_bar_deflection_mm']} mm)" for n, x in (("7075", st7), ("CFRP", stc)))
add("shank", "bone", "Tibia, joint centre to joint centre", sh(t["a"]["7075-T6"]["smallest"]), t["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "tibia/a/7075-T6/smallest/od",
    STUM + " The side moment at the ankle (113 N m) is unverified.", ab(t) + extra(t) + kt2(t) + cc(t, [("ankle-ro60", "three RO60 ankle kits")]),
    f"Shape is (a) 7075, smallest outside, at 0053's ceilings on the larger torque basis (knee {C4_['knee']:.0f}, ankle {C4_['ankle']:.0f} N m). In 6061 nothing fits: a solid bar at 39.5 mm is at {t['a']['6061-T6'].get('solid_u')}. The narrowest place is 39.5 mm across, 360 mm down; the ankle rod and harness must pass beside. If the rod takes the ankle couple the bone can neck down there to {tb(t['neck_if_rod_takes_the_couple']['7075-T6']['360'])}. Deflection of this section: {DE['7075-T6']['tibia_sagittal']['smallest']} mm against the advisory 1 mm; {stiffT}. " + kt2n(t) + "No shortlisted knee or ankle motor reaches its ceiling.")
fr = M["foot_frame"]["ribs"]["7075-T6"]; fr6 = M["foot_frame"]["ribs"]["6061-T6"]
add("foot", "struct-frame", "Foot frame: two ribs from heel pin to toe hinge, with a 3 mm sole plate", None, fr["mass_kg"], SRC + "foot_frame/ribs/7075-T6/height_at_ankle",
    "Waits on the side-tilt and toe hinges, which have no loads or design (see foot.inversion-hinge, foot.toe-hinge).", [e(f"7075-T6 ribs, {fr['height_at_ankle']} mm high at the ankle", fr["envelope_l"], fr["mass_kg"]), e(f"6061-T6 ribs, {fr6['height_at_ankle']} mm high", fr6["envelope_l"], fr6["mass_kg"])],
    "The one foot frame row (the leg helper's unsized foot.frame was removed; its blocker: waits on the structure script's foot section, now done here, and on the side-tilt and toe hinges, still open). Forward-back ankle moment only, at 0053's ceiling on the larger torque basis. Two ribs 16 mm wide together, 50 mm apart, 60 % of the block they span, and a 3 mm sole are my layout.", vol=fr["envelope_l"], kind="estimate")
h = M["humerus"]; hp = h["plain"]["at_high_elbow_moment"]
hiM = [e(f"{ALLOY[k]} tube: {x['od_mm']:g} mm across, {x['wall_mm']:g} mm wall: at the high edge of the fall moment on the elbow bar ({hp['moment_nm']:.0f} N m)", x["volume_l"], x["mass_kg"]) for k, x in hp["sized_for_it"].items() if x["passes"]]
add("upper_arm", "bone", "Humerus, joint centre to joint centre", sh(h["a"]["7075-T6"]["smallest"]), h["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "humerus/a/7075-T6/smallest/od",
    "The moment on the shoulder mounts in a fall is open (0008 D6(h)), so the top end is not sized.", ab(h) + extra(h, dataset=False) + kt2(h) + hiM + cc(h, [("elbow-ri30", "the RI30 elbow screw unit"), ("elbow-k044", "the Parker elbow screw unit"), ("elbow-eci30", "the maxon elbow screw unit")]),
    f"Governed by the 30 kN fall rating with 317 N m at the elbow stop. At the high edge of the elbow's 7 mm position bar the moment is {hp['moment_nm']:.0f} N m and this section is at u {hp['u_of_the_listed_section']['al7075']} (7075; the 6061 one {hp['u_of_the_listed_section']['al6061']}): it does not stand; " + "; ".join(f"{ALLOY[k]} needs {x['od_mm']:g} x {x['wall_mm']:g} mm, {x['mass_kg']:.2f} kg" for k, x in hp["sized_for_it"].items() if x["passes"]) + ". " + kt2n(h) + f"The yaw joint splits this member; the split is not modelled. The arm's deflection at the wrist is {DE['7075-T6']['arm_at_wrist']} mm with this section and the 7075 two-diameter forearm, against the advisory 1 mm; the 1 mm entry is the humerus that brings it there with that forearm unchanged. Shortlisted motors past their ceiling: {over([(j, c) for j, c in (('pitch', 64.0), ('roll', 73.2), ('yaw', 24.1), ('elbow', 25.4))])}.")
g = M["forearm"]; x7, x6, xc = (g["stepped"][k] for k in ("7075-T6", "6061-T6", "CFRP 0/90")); s7 = g["one_straight_tube_22p5"]["7075-T6"]["smallest"]
two = lambda x: f"{x['upper']['od']:g} mm x {x['upper']['wall']:g} mm to {x['upper']['to_station']:g} mm down, then 22.5 x {x['wrist']['wall']:g}"
add("forearm", "bone", "Forearm member, elbow to wrist", sh(s7), s7["mass_kg"], SRC + "forearm/one_straight_tube_22p5/7075-T6/smallest/od", "The 20 kN arm cap rests on 0025's shoulder stroke; the wrist interface has no design.",
    [e(f"(a) 7075-T6 straight tube: {tb(s7)}; nothing inside", s7["occupied_l"], s7["mass_kg"]), e(f"(a) 6061-T6, two diameters: {two(x6)}", x6["occupied_l"], x6["mass_kg"]), e(f"(b) CFRP 0/90, two diameters: {two(xc)}", xc["occupied_l"], xc["mass_kg"]),
     e(f"7075-T6 tube: {tb(g['at_motor_peak']['7075-T6']['smallest'])}: {PKT} (the elbow motor's {PM['elbow']['nm']} N m against 25.4 changes nothing: the fall governs)", g["at_motor_peak"]["7075-T6"]["smallest"]["occupied_l"], g["at_motor_peak"]["7075-T6"]["smallest"]["mass_kg"])],
    "No arrangement (c): v1 houses no actuator here and the v2 motors were never sized. Straight 6061 and CFRP tubes do not pass inside the 22.5 mm wrist. The two-diameter 7075 forearm alone gives {} mm at the wrist of the advisory 1 mm.".format(g["stiff_1mm"]["7075-T6"]["wrist_deflection_from_the_forearm_alone_mm"]))
c = M["clavicle"]; ct = c["strut_thin"]
add("thorax", "clavicle", "Clavicle member, sternal pivot to shoulder centre", sh(ct["7075-T6"]), ct["7075-T6"]["mass_kg"], SRC + "clavicle/strut_thin/7075-T6/wall",
    "Where the yielding element acts is not decided (0025 D6(c), D7(d)). The size holds only if it holds the shoulder end.", [e(f"{'(b)' if k[0] == 'C' else '(a)'} {k} strut at the full {c['room_d']} mm: wall {ct[k]['wall']:g} mm, bore {ct[k]['id']:g} mm for cables", ct[k]["occupied_l"], ct[k]["mass_kg"]) for k in ct] + [e(f"{k} strut at the full {c['room_d']} mm: wall {x['wall']:g} mm: {PKT} (shoulder motors; the bore for cables falls to {x['id']:g} mm)", x["occupied_l"], x["mass_kg"]) for k, x in c["at_motor_peak"]["thinnest_wall_at_full_diameter"].items() if fits(x)],
    f"As a beam held at the sternum it would see {c['moment_if_held_at_sternum_nm']:.0f} N m, {c['cantilever']['7075-T6']['solid_u']:.1f} times what a solid 7075 bar carries. In 7075 the element may sit at most {c['element_offset_mm']['7075-T6']['solid']} mm from the joint centre. The 60 mm telescoping stroke is not modelled. zone: shoulder.", count=2, harm="volume-only")
p = M["pelvis_frame"]; bx = p["boxes"]["6061-T6"]
b6 = bx[2]
add("pelvis", "struct-frame", "Pelvis frame, hip to hip (Harmonia's two-ring torque box)", dict(type="box", size=[b6["section"][0], b6["length"], b6["section"][1]]), b6["mass_kg"], SRC + "pelvis_frame/boxes/6061-T6/2/wall",
    STUM + " The hip and buttock fall zones have no force cap, and a 40 kN cap would put 60 kN through this frame.",
    [e(small(f"{m} closed box {x['section'][0]} x {x['section'][1]} mm, {x['wall']:g} mm wall", x["section"] == [50, 50]), x["occupied_l"], x["mass_kg"]) for m in p["boxes"] for x in p["boxes"][m] if x.get("fits", True) and x["section"] in ([50, 50], [60, 60], [60, 80])]
    + [e(f"6061-T6 closed box {x['section'][0]} x {x['section'][1]} mm, {x['wall']:g} mm wall: {lab}", x["occupied_l"], x["mass_kg"]) for lab, k in ((DB, "dataset_basis"), ("if the shortlisted hip and spine motors are selected, 0053 D5", "at_motor_peak")) for x in p[k]["6061-T6"] if x.get("fits", True) and x["section"] == [60, 60]],
    "One straight box over the 175.6 mm between the hips. Hip hubs, spine shaft seats, cut-outs, motor mounts and the rings' shape are not in it, so the mass is a floor, not a forecast. Harmonia: 0.8 l, 1.5 kg. Shortlisted motors past their ceiling: " + over([(j, C4_[j]) for j in ("hip1", "hip2", "hiprot", "spine_fe", "spine_lat", "spine_twist")]) + ".", harm="yes", loc="axis: jnt.hip")
wl = M["waist_link"]["tubes"]; w5 = wl["6061-T6"]["50"]
add("abdomen", "struct-waist-link", "Waist link, one rigid tube from the waist joint to the thorax", sh(w5), w5["mass_kg"], SRC + "waist_link/tubes/6061-T6/50/wall", "",
    [e(small(f"{m}, {tb(wl[m][o])}", o == min(k for k in ("40", "50", "60") if wl[m][k])), wl[m][o]["occupied_l"], wl[m][o]["mass_kg"]) for m in wl for o in ("40", "50", "60") if wl[m][o]]
    + [e(f"{m}, {tb(x)}: if the shortlisted spine motors are selected, 0053 D5", x["occupied_l"], x["mass_kg"]) for m in wl for x in [M["waist_link"]["at_motor_peak"][m]["60"]] if x],
    "Only for a rigid spine. Joe's jointed skeleton column (abdomen.spine-column-lumbar) takes its place, and then this row goes. Ends not modelled. Harmonia: 0.3 l, 0.5 kg. Shortlisted spine motors past their ceiling: " + over([(j, C4_[j]) for j in ("spine_fe", "spine_lat", "spine_twist")]) + ". At those peaks no 50 mm tube stands in 6061.", harm="yes", loc="axis: waist joint")
NAME = {"hip-axis1": "Hip axis 1 (cable, pelvis side)", "hip-axis2": "Hip axis 2 (cable)", "hip-rotation": "Hip rotation", "knee": "Knee hinge", "ankle": "Ankle pitch hinge", "shoulder-pitch": "Shoulder pitch", "shoulder-roll": "Shoulder roll", "shoulder-yaw": "Shoulder yaw", "elbow": "Elbow hinge"}
JN = lambda k: "jnt." + k.split("-")[0]
for k, r in B.items():
    q = r["pick"]; both = 2 if r["segment"] in ("pelvis", "thorax") else 1
    n = f"Static safety {q['s0']} at 0053's ceilings" + (f", {q['s0_at_motor_peak']} at the shortlisted motor's peak" if "s0_at_motor_peak" in q else "") + f"; life used {q['life_used']:.3f}. Bearings {r['spacing_mm']} mm apart, assumed."
    if "ball_6008_static_safety" in r: n += f" The deep-groove ball bearing 6008 (40 x 68 x 15) gives only {r['ball_6008_static_safety']['at_ceilings']} at the ceilings and {r['ball_6008_static_safety']['at_motor_peak']} at the motor's peak, against 1.5."
    if q["bearing"].startswith("NKI"): n += " Needles carry no end load: thrust washers are needed."
    if q["mass_note"]: n += " Mass estimated (65 % solid steel ring)."
    if r["segment"] == "thorax": n += " Both sides counted. zone: shoulder."
    if r["segment"] == "pelvis": n += " Both sides counted. Sits in pelvis.hip-joint-room."
    alt = [x for x in r["others"] if x["passes"]][:2]
    add(r["segment"], "main-bearing-" + k, f"{NAME[k]} bearing, {q['bearing']}" + (", one of a pair" if q["count"] == 2 else ", crossed roller"), dict(type="ring", od=q["D"], id=q["d"], width=q["B"]), q["mass_kg"],
        f"scripts/struct_bearings.py -> data/derived/struct_bearings.json#{k}/pick/size_mm", "", [e(f"{x['bearing']}, {x['d']} x {x['D']} x {x['B']} mm, static safety {x['s0']}", x["volume_l"] / x["count"], x["mass_kg"]) for x in [q] + alt], n, count=q["count"] * both, loc="axis: " + JN(k), obtain="unknown" if q["bearing"].startswith("RB") else "buy-single")
class D(yaml.SafeDumper): pass
D.ignore_aliases = lambda *a: True
for s, r in rows.items():
    (PKG / f"data/components/struct-{s}.yaml").write_text("# Generated by scripts/struct_build.py; edit that and rerun. Counts: per side in limbs; both sides in pelvis and thorax.\n" + yaml.dump(r, Dumper=D, sort_keys=False, allow_unicode=True, width=150))
print({s: len(r) for s, r in rows.items()})
