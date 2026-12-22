"""dg-012 helper struct: writes data/components/struct-<segment>.yaml from the two derived files. Run after struct_sections.py and struct_bearings.py."""
import json
from pathlib import Path
import yaml
PKG = Path(__file__).resolve().parents[1]
S = json.loads((PKG / "data/derived/struct_sections.json").read_text()); M, DE = S["members"], S["deflection_mm"]
B = json.loads((PKG / "data/derived/struct_bearings.json").read_text())
SRC = "scripts/struct_sections.py -> data/derived/struct_sections.json#members/"
rows = {}


def add(seg, slug, part, shape, mass, src, blocker="", rng=None, note="", count=1, loc="skeleton", obtain="in-house", harm="no", vol=None):
    r = dict(id=f"{seg}.{slug}", segment=f"seg.{seg}", part=part, count=count)
    if shape: r["shape"] = shape
    if vol is not None: r["volume_l"] = vol
    r["mass_kg"] = round(mass, 4)
    if rng: r["range"] = rng
    r.update(located_by=loc, source=src, source_kind="derived", status="estimated", blocker=blocker, depends_unreviewed=[], option_of="", obtain=obtain, in_harmonia=harm, note=note)
    rows.setdefault(seg, []).append(r)


def sh(x): return dict(type="tube", od=x["od"], id=x["id"], length=x["length"])
def e(txt, vol, mass): return dict(assumes=txt, volume_l=round(vol, 4), mass_kg=round(mass, 4))
def tb(x): return f"{x['od']:g} mm across, {x['wall']:g} mm wall"
def ab(m):
    r = []
    for mat in ("6061-T6", "7075-T6"):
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
f = M["femur"]
add("thigh", "bone", "Femur, joint centre to joint centre", sh(f["a"]["7075-T6"]["smallest"]), f["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "femur/a/7075-T6/smallest/od",
    STUM + " The knee fall zone has no force cap (0037, 0044), and no fall load on the femur is in the repo.", ab(f) + cc(f, [("knee-ri85", "the RI85 knee kit, screw and nut"), ("hiprot-ake90", "the AKE90-8 hip rotation motor")]),
    f"Shape is (a) 7075, smallest outside. Barrel only, no end fittings. The advisory 1 mm (0019 D3) is missed: {DE['7075-T6']['femur_frontal']['smallest']} mm; 1 mm needs {tb(f['stiff_1mm']['CFRP 0/90'])} in CFRP. (c) round the knee kit needs the motor fixed in the bone: today's design swings it on trunnions. At the shortlisted hip motors' peak: {tb(f['at_motor_peak']['7075-T6']['smallest'])} in 7075.")
t = M["tibia"]
add("shank", "bone", "Tibia, joint centre to joint centre", sh(t["a"]["7075-T6"]["smallest"]), t["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "tibia/a/7075-T6/smallest/od",
    STUM + " The side moment at the ankle (113 N m) is unverified.", ab(t) + cc(t, [("ankle-ro60", "three RO60 ankle kits")]),
    f"Shape is (a) 7075, smallest outside. The narrowest place is 39.5 mm across, 360 mm down; the ankle rod and harness must pass beside. If the rod takes the ankle couple the bone can neck down there to {tb(t['neck_if_rod_takes_the_couple']['7075-T6']['360'])}. Advisory deflection {DE['7075-T6']['tibia_sagittal']['smallest']} mm against 1.")
fr = M["foot_frame"]["ribs"]["7075-T6"]; fr6 = M["foot_frame"]["ribs"]["6061-T6"]
add("foot", "struct-frame", "Foot frame: two ribs from heel pin to toe hinge, with a 3 mm sole plate", None, fr["mass_kg"], SRC + "foot_frame/ribs/7075-T6/height_at_ankle",
    "Waits on the side-tilt and toe hinges, which have no loads or design (see foot.inversion-hinge, foot.toe-hinge).", [e(f"7075-T6 ribs, {fr['height_at_ankle']} mm high at the ankle", fr["envelope_l"], fr["mass_kg"]), e(f"6061-T6 ribs, {fr6['height_at_ankle']} mm high", fr6["envelope_l"], fr6["mass_kg"])],
    "The one foot frame row (the leg helper's unsized foot.frame was removed; its blocker: waits on the structure script's foot section, now done here, and on the side-tilt and toe hinges, still open). Forward-back ankle moment only.", vol=fr["envelope_l"])
h = M["humerus"]
add("upper_arm", "bone", "Humerus, joint centre to joint centre", sh(h["a"]["7075-T6"]["smallest"]), h["a"]["7075-T6"]["smallest"]["mass_kg"], SRC + "humerus/a/7075-T6/smallest/od",
    "The moment on the shoulder mounts in a fall is open (0008 D6(h)), so the top end is not sized.", ab(h) + cc(h, [("elbow-ri30", "the RI30 elbow screw unit"), ("elbow-k044", "the Parker elbow screw unit"), ("elbow-eci30", "the maxon elbow screw unit")]),
    f"Governed by the 30 kN fall rating with 317 N m at the elbow stop. At the elbow's 7 mm position bar the moment is 423 N m and this section is {round((h['u_at_high_elbow_moment']['7075-T6'] - 1) * 100)} % over. The yaw joint splits this member; the split is not modelled.")
g = M["forearm"]; x7, x6, xc = (g["stepped"][k] for k in ("7075-T6", "6061-T6", "CFRP 0/90")); s7 = g["one_straight_tube_22p5"]["7075-T6"]["smallest"]
two = lambda x: f"{x['upper']['od']:g} mm x {x['upper']['wall']:g} mm to {x['upper']['to_station']:g} mm down, then 22.5 x {x['wrist']['wall']:g}"
add("forearm", "bone", "Forearm member, elbow to wrist", sh(s7), s7["mass_kg"], SRC + "forearm/one_straight_tube_22p5/7075-T6/smallest/od", "The 20 kN arm cap rests on 0025's shoulder stroke; the wrist interface has no design.",
    [e(f"(a) 7075-T6 straight tube: {tb(s7)}; nothing inside", s7["occupied_l"], s7["mass_kg"]), e(f"(a) 6061-T6, two diameters: {two(x6)}", x6["occupied_l"], x6["mass_kg"]), e(f"(b) CFRP 0/90, two diameters: {two(xc)}", xc["occupied_l"], xc["mass_kg"])],
    "No arrangement (c): v1 houses no actuator here and the v2 motors were never sized. Straight 6061 and CFRP tubes do not pass inside the 22.5 mm wrist.")
c = M["clavicle"]; ct = c["strut_thin"]
add("thorax", "clavicle", "Clavicle member, sternal pivot to shoulder centre", sh(ct["7075-T6"]), ct["7075-T6"]["mass_kg"], SRC + "clavicle/strut_thin/7075-T6/wall",
    "Where the yielding element acts is not decided (0025 D6(c), D7(d)). The size holds only if it holds the shoulder end.", [e(f"{'(b)' if k[0] == 'C' else '(a)'} {k} strut at the full {c['room_d']} mm: wall {ct[k]['wall']:g} mm, bore {ct[k]['id']:g} mm for cables", ct[k]["occupied_l"], ct[k]["mass_kg"]) for k in ct],
    f"As a beam held at the sternum it would see {c['moment_if_held_at_sternum_nm']:.0f} N m, {c['cantilever']['7075-T6']['solid_u']:.1f} times what a solid 7075 bar carries. In 7075 the element may sit at most {c['element_offset_mm']['7075-T6']['solid']} mm from the joint centre. The 60 mm telescoping stroke is not modelled. zone: shoulder.", count=2, harm="volume-only")
p = M["pelvis_frame"]; bx = p["boxes"]["6061-T6"]
b6 = bx[2]
add("pelvis", "struct-frame", "Pelvis frame, hip to hip (Harmonia's two-ring torque box)", dict(type="box", size=[b6["section"][0], b6["length"], b6["section"][1]]), b6["mass_kg"], SRC + "pelvis_frame/boxes/6061-T6/2/wall",
    STUM + " The hip and buttock fall zones have no force cap, and a 40 kN cap would put 60 kN through this frame.",
    [e(f"{m} closed box {x['section'][0]} x {x['section'][1]} mm, {x['wall']:g} mm wall", x["occupied_l"], x["mass_kg"]) for m in p["boxes"] for x in p["boxes"][m] if x.get("fits", True) and x["section"] in ([50, 50], [60, 60], [60, 80])],
    "One straight box over the 175.6 mm between the hips. Hip hubs, spine shaft seats, cut-outs, motor mounts and the rings' shape are not in it, so the mass is a floor, not a forecast. Harmonia: 0.8 l, 1.5 kg.", harm="yes", loc="axis: jnt.hip")
wl = M["waist_link"]["tubes"]; w5 = wl["6061-T6"]["50"]
add("abdomen", "struct-waist-link", "Waist link, one rigid tube from the waist joint to the thorax", sh(w5), w5["mass_kg"], SRC + "waist_link/tubes/6061-T6/50/wall", "",
    [e(f"{m}, {tb(wl[m][o])}", wl[m][o]["occupied_l"], wl[m][o]["mass_kg"]) for m in wl for o in ("40", "50", "60") if wl[m][o]],
    "Only for a rigid spine. Joe's jointed skeleton column (abdomen.spine-column-lumbar) takes its place, and then this row goes. Ends not modelled. Harmonia: 0.3 l, 0.5 kg.", harm="yes", loc="axis: waist joint")
NAME = {"hip-axis1": "Hip axis 1 (cable, pelvis side)", "hip-axis2": "Hip axis 2 (cable)", "hip-rotation": "Hip rotation", "knee": "Knee hinge", "ankle": "Ankle pitch hinge", "shoulder-pitch": "Shoulder pitch", "shoulder-roll": "Shoulder roll", "shoulder-yaw": "Shoulder yaw", "elbow": "Elbow hinge"}
JN = lambda k: "jnt." + k.split("-")[0]
for k, r in B.items():
    q = r["pick"]; both = 2 if r["segment"] in ("pelvis", "thorax") else 1
    n = f"Static safety {q['s0']} at 0053's ceilings" + (f", {q['s0_at_motor_peak']} at the shortlisted motor's peak" if "s0_at_motor_peak" in q else "") + f"; life used {q['life_used']:.3f}. Bearings {r['spacing_mm']} mm apart, assumed."
    if q["bearing"].startswith("NKI"): n += " Needles carry no end load: thrust washers are needed."
    if q["mass_note"]: n += " Mass estimated (65 % solid steel ring)."
    if r["segment"] == "thorax": n += " Both sides counted. zone: shoulder."
    if r["segment"] == "pelvis": n += " Both sides counted. Sits in pelvis.hip-joint-room."
    alt = [x for x in r["others"] if x["passes"]][:2]
    add(r["segment"], "main-bearing-" + k, f"{NAME[k]} bearing, {q['bearing']}" + (", one of a pair" if q["count"] == 2 else ", crossed roller"), dict(type="ring", od=q["D"], id=q["d"], width=q["B"]), q["mass_kg"],
        f"scripts/struct_bearings.py -> data/derived/struct_bearings.json#{k}/pick/s0", "", [e(f"{x['bearing']}, {x['d']} x {x['D']} x {x['B']} mm, static safety {x['s0']}", x["volume_l"] / x["count"], x["mass_kg"]) for x in [q] + alt], n, count=q["count"] * both, loc="axis: " + JN(k), obtain="unknown" if q["bearing"].startswith("RB") else "buy-single")
class D(yaml.SafeDumper): pass
D.ignore_aliases = lambda *a: True
for s, r in rows.items():
    (PKG / f"data/components/struct-{s}.yaml").write_text("# Generated by scripts/struct_build.py; edit that and rerun. Counts: per side in limbs; both sides in pelvis and thorax.\n" + yaml.dump(r, Dumper=D, sort_keys=False, allow_unicode=True, width=150))
print({s: len(r) for s, r in rows.items()})
