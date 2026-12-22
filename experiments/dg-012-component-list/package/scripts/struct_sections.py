"""dg-012 helper struct: first-cut sections of the limb bones, clavicle, pelvis frame, waist link and foot frame.

Run: python experiments/dg-012-component-list/package/scripts/struct_sections.py     -> data/derived/struct_sections.json

Method: decisions/0019 (D1 cases each on its own, D2 factors), 0053 (4 x peak demand per actuator, all at once, worst signs), 0008 D6 / 0025 D7
(30 kN fall rating on the arm: 1.5 x 20 kN, so NO further factor is put on it), 0037 D2d. Straight prismatic members, barrel only: Kt = 1.
No joint, end fitting, hole, bond or insert is modelled; `kt_room` says how much concentration the governing metal check would still take.
Units N, mm, MPa inside; N m at the input."""
import csv, json, math, sys
from pathlib import Path
import numpy as np

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "scripts"))
REPO = PKG.parents[2]
D = PKG / "data/derived"
leg, arm, spine = (json.loads((D / f).read_text()) for f in ("leg_forces.json", "arm_forces.json", "trunk_spine_loads.json"))
char = json.loads((REPO / "data/characterization/upper_arm.json").read_text())
PI, G = math.pi, 9.81

# ---- materials. fy: Aluminum Association Table 11.1 (extruded, minimum): 35 ksi, 70 ksi (fetch-summary). E, fatigue: dg-007 fetch-extracts.
# CFRP: Easy Composites 50.3/47.5 tube: compression 600 MPa, Ex 90, Ey 19 GPa, 1.60 g/cc (fetch-summary, one maker's typical values).
# KNOCK (my choice): half of the published strength for damage, holes, warmth and scatter. That is 0.33 % strain. Shear: the maker
# publishes none for a 0/90 lay-up; 80 MPa is an estimate, halved too.
KNOCK = 0.5
MAT = {
    "6061-T6": dict(kind="metal", E=68900., fy=241., rho=2.70e-6, uts=310., se=96.5),
    "7075-T6": dict(kind="metal", E=71070., fy=483., rho=2.81e-6, uts=552., se=159.),
    "CFRP 0/90": dict(kind="cfrp", E=90000., Ey=19000., s=600. * KNOCK, t=80. * KNOCK, rho=1.60e-6),
}
REL = {"leg": 0.814, "arm": 0.868}      # Shigley reliability factors, 99 % and 95 % (recalled, not read)


def fatigue_strength(m, d, rel):        # 5e8-cycle value kept for N = 5e7 and 1e8 (conservative); machined surface, size (Shigley, recalled)
    ka = min(1., 4.51 * m["uts"] ** -0.265)
    kb = 1.24 * d ** -0.107 if d <= 51 else 1.51 * d ** -0.157
    return m["se"] * ka * kb * rel


def tube(D_, t):
    d = max(D_ - 2 * t, 0.)
    A = PI / 4 * (D_ ** 2 - d ** 2); I = PI / 64 * (D_ ** 4 - d ** 4)
    return dict(A=A, I=I, Z=2 * I / D_, W=4 * I / D_, d=d)


def util(mat, D_, t, c, L, s_list, group="leg"):
    """Worst utilisation (<= 1 passes) of one case over the stations; c: n, N, T, Ms (2 ends), Mf (2 ends), optional fatigue."""
    m, q = MAT[mat], tube(D_, t)
    x = np.asarray(s_list) / L
    M = np.hypot(c["Ms"][0] * (1 - x) + c["Ms"][1] * x, c["Mf"][0] * (1 - x) + c["Mf"][1] * x) * 1e3
    sg = c["N"] / q["A"] + M / q["Z"]; tau = c["T"] * 1e3 / q["W"]
    r = {}
    if c.get("fatigue"):
        if m["kind"] == "metal":
            r["fatigue"] = float((c["n"] * np.sqrt(sg ** 2 + 3 * tau ** 2)).max() / fatigue_strength(m, D_, REL[group]))
        return r                          # CFRP: 0019 D2 has no fatigue method for it
    if m["kind"] == "metal":
        r["stress"] = float((c["n"] * np.sqrt(sg ** 2 + 3 * tau ** 2)).max() / m["fy"]); ec = m["E"]
    else:
        r["stress"] = float((c["n"] * np.sqrt((sg / m["s"]) ** 2 + (tau / m["t"]) ** 2)).max()); ec = math.sqrt(m["E"] * m["Ey"])
    r["euler"] = c["n"] * c["N"] / (PI ** 2 * m["E"] * q["I"] / L ** 2)
    r["wall"] = float(c["n"] * sg.max() / (0.3 * ec * t / ((D_ - t) / 2)))     # 0.605 E t/r x 0.5 knock-down
    return r


def worst(mat, D_, t, cases, L, s, group):
    w = (0., "", "")
    for c in cases:
        for k, v in util(mat, D_, t, c, L, s, group).items():
            if v > w[0]: w = (v, c["name"], k)
    return w


def desc(mat, D_, t, cases, L, s, group, length):
    q = tube(D_, t); w = worst(mat, D_, t, cases, L, s, group)
    return dict(material=mat, od=round(D_, 2), wall=t, id=round(q["d"], 2), length=round(length, 1), mass_kg=round(q["A"] * length * MAT[mat]["rho"], 4),
                occupied_l=round(PI / 4 * D_ ** 2 * length / 1e6, 4), material_l=round(q["A"] * length / 1e6, 4), u=round(w[0], 3), governs=f"{w[1]}/{w[2]}",
                kt_room=round(1 / w[0], 2) if w[0] else None, EI_nm2=round(MAT[mat]["E"] * q["I"] / 1e6, 1))


WALLS = [1.5 + .5 * i for i in range(40)]   # 1.5 mm: data/design_rules wall_min


def thinnest(mat, D_, cases, L, s, group, bore=None):
    """Thinnest wall that passes, at a fixed outside (or fixed bore)."""
    for t in WALLS:
        o = bore + 2 * t if bore else D_
        if not bore and t > o / 2: break
        if worst(mat, o, t, cases, L, s, group)[0] <= 1: return o, t
    return None


def bone(mat, room_d, cases, L, s, group, length):
    """Two answers inside the room: smallest outside with wall <= 1/4 of it (tight packing), and the lightest."""
    ods = [x for x in np.arange(16, room_d + 1e-6, 1.0)] + [room_d]
    ok = [(o, thinnest(mat, o, cases, L, s, group)) for o in ods]
    ok = [desc(mat, r[0], r[1], cases, L, s, group, length) for o, r in ok if r]
    if not ok:
        t = room_d / 2; w = worst(mat, room_d, t - 1e-9, cases, L, s, group)
        return dict(fits=False, room_d=round(room_d, 2), solid_u=round(w[0], 3), governs=f"{w[1]}/{w[2]}")
    thin = [x for x in ok if x["wall"] <= x["od"] / 4] or ok
    return dict(fits=True, room_d=round(room_d, 2), smallest=min(thin, key=lambda x: x["od"]), lightest=min(ok, key=lambda x: x["mass_kg"]))


def room(seg):
    f = [l for l in open(REPO / f"data/envelope/{seg}_sections.csv") if l[0] != "#"]
    r = list(csv.DictReader(f))
    return np.array([float(x["s_mm"]) for x in r]), np.array([float(x["cheb_r_t5_mm"]) for x in r])


def neck(seg, a, b):
    s, r = room(seg); k = (s >= a) & (s <= b)
    i = np.argmin(r[k]); return float(2 * r[k][i]), float(s[k][i])


def cased(mat, bore, cases, L, group, s0, seg, lower, act):
    """Arrangement c: a tube of this bore from s0 down to where the segment gets too thin, then the `lower` tube to the end."""
    sr, rr = room(seg); s1 = L
    got = None
    for _ in range(4):
        got = thinnest(mat, None, cases, L, np.linspace(s0, s1, 41), group, bore)
        if not got: return dict(bore=bore, fits=False)
        k = sr[(sr >= s0) & (2 * rr < got[0])]; s1n = float(min(k.min() if len(k) else L, L))
        if s1n <= s0: return dict(bore=bore, od=got[0], wall=got[1], fits=False, note=f"room {2*np.interp(s0, sr, rr):.1f} mm at station {s0} is already under the tube")
        if abs(s1n - s1) < .1: break
        s1 = s1n
    o, t = got; up = desc(mat, o, t, cases, L, np.linspace(s0, s1, 41), group, s1 - s0)
    ann = PI / 4 * (o ** 2 - bore ** 2)
    lo_len = L - s1; frac = lo_len / lower["length"] if lower else 0
    lm = lower["mass_kg"] * frac if lower else 0; lv = lower["occupied_l"] * frac if lower else 0
    return dict(fits=True, assumes=act["name"], **{k: up[k] for k in ("material", "od", "wall", "id", "u", "governs", "EI_nm2")}, from_station=s0, to_station=round(s1, 1),
                cased_mass_kg=up["mass_kg"], cased_added_l=round(ann * (s1 - s0) / 1e6, 4), lower_mass_kg=round(lm, 4), lower_l=round(lv, 4),
                mass_kg=round(up["mass_kg"] + lm, 4), added_l=round(ann * (s1 - s0) / 1e6 + lv, 4),
                over_actuator_only=dict(length=act["length"], added_l=round(ann * act["length"] / 1e6, 4), added_kg=round(ann * act["length"] * MAT[mat]["rho"], 4),
                                        housing_it_could_replace_kg=act.get("housing_kg", 0)))


# ---- demands -------------------------------------------------------------------------------------------------------------------------
kj = json.loads((PKG / "vendor/dg-002-knee/data/knee_trials.json").read_text())
fz = np.load(PKG / "vendor/dg-002-knee/data/knee_trials_1p4.npy").astype(float)[:, kj["channels"].index("fz_a_n"), :] * kj["scales"]["fz_a_n"]
FZ_MAX, FZ_P95 = float(fz.max()), float(np.percentile(fz.max(1), 95))
hx = leg["hip_mechanism_axes"]; hd = leg["hip_model_hinges"]["dataset_direct_fe"]; pk = leg["joint_torque_at_motor_peak_nm"]
# 0053 D2: the largest absolute torque over every case and variant, so the larger of the two torque bases on each axis. The dataset basis (which the
# actuators are sized on, sim/runs/ENVELOPE.md) is kept beside it and gives the sections labelled so.
def demand(b, k):
    return dict(hip1=hx["axis1"][b]["peak_max"], hip2=hx["axis2"][b]["peak_max"], hiprot=hx["axis3"][b]["peak_max"], knee=max(leg["knee"][k]["peak_max"], leg["knee"]["stairs_nm"], leg["knee"]["sit_to_stand_nm"]),
                ankle=leg["ankle"][k]["peak_max"], spine_fe=spine["fe"]["bound_x1"], spine_lat=spine["lat"]["bound_x1"], spine_twist=spine["twist"]["demand"])
DEM = {"dataset": demand("dataset_direct_fe", "D"), "model": demand("a_filtered", "A")}
dem = {k: max(DEM["dataset"][k], DEM["model"][k]) for k in DEM["dataset"]}
C4, C4D = {k: 4 * v for k, v in dem.items()}, {k: 4 * v for k, v in DEM["dataset"].items()}
# joint torque at each shortlisted option's motor peak (0019 D1(a), 0053 D5): T_pk x count x ratio, no efficiency credited; screws at their largest ratio
import yaml
import margins as MG
SCREW = {"knee.ri85-screw4": pk["knee_ri85"], "knee.ri85-screw5": pk["knee_ri85_lead5"], "ankle.ro60x3": leg["ankle_screw"]["ro60x3"]["at_motor_peak"] * .036, "ankle.ro60x4": leg["ankle_screw"]["ro60x4"]["at_motor_peak"] * .036}
ARMC = arm["structure_ceiling_Nm"]
JOINT = {"leg-hip-axis1": ("hip1", C4["hip1"]), "leg-hip-axis2": ("hip2", C4["hip2"]), "leg-hip-rotation": ("hiprot", C4["hiprot"]), "leg-knee": ("knee", C4["knee"]), "leg-ankle": ("ankle", C4["ankle"]),
         "trunk-spine-fe": ("spine_fe", C4["spine_fe"]), "trunk-spine-lat": ("spine_lat", C4["spine_lat"]), "trunk-spine-twist": ("spine_twist", C4["spine_twist"]),
         "arm-shoulder-pitch-chest-bowden": ("pitch", ARMC["pitch"]), "arm-shoulder-pitch-direct": ("pitch", ARMC["pitch"]), "arm-shoulder-roll-chest-bowden": ("roll", ARMC["roll"]), "arm-shoulder-roll-screw": ("roll", ARMC["roll"]), "arm-shoulder-yaw": ("yaw", ARMC["yaw"]), "arm-elbow-screw": ("elbow", ARMC["elbow"])}
OVER, PKMAX = {}, {}
for stem, (jt, ceil) in JOINT.items():
    for o in yaml.safe_load((PKG / f"data/shortlists/{stem}.yaml").read_text())["options"]:
        r_ = o["drivetrain"].get("ratio") or (2 * PI / 2.0 * 30.0 if stem == "arm-shoulder-roll-screw" else None)      # roll screw: 2 mm lead on a 30 mm lever
        p_ = SCREW.get(o["id"]) or MG.entry(o["motor"]["catalog"])["t_pk"] * o["motor"].get("count", 1) * r_
        OVER[o["id"]] = dict(joint=jt, ceiling=round(ceil, 1), motor_peak=round(p_, 1), ratio_to_ceiling=round(p_ / ceil, 2), exceeds=bool(p_ > ceil))
        if p_ > PKMAX.get(jt, (0, ""))[0]: PKMAX[jt] = (p_, o["id"])
UP = lambda j, c: max(c, PKMAX[j][0])          # 0053 D5: a part is checked at the ceiling, or at the selected motor's peak where that is larger
KARM, AARM = leg["knee_screw"]["ri85"]["arm_mm"], leg["ankle_screw"]["ro60x3"]["arm_mm"]
ie = leg["ankle"]["inversion_A_unverified"]
LT, LS, LU, LF = 398.374, 407.835, 255.422, 259.627
fk = LT / (LT + LS)
front = lambda h, a: h + (a - h) * fk               # side moment at the knee: straight line between hip and ankle maxima
fr_max, fr_95 = front(hd["adduction"]["peak_max"], ie["peak_max"]), front(hd["adduction"]["peak_p95"], ie["peak_p95"])
AP3 = leg["ankle_screw"]["ro60x3"]["at_motor_peak"]; AP4 = leg["ankle_screw"]["ro60x4"]["at_motor_peak"]
KD = leg["knee"]["D"]; AD = leg["ankle"]["D"]

HD = {"dataset": hd, "model": leg["hip_model_hinges"]["a_filtered"]}; KP = {"dataset": KD, "model": leg["knee"]["A"]}; AP = {"dataset": AD, "model": leg["ankle"]["A"]}


def femur_use(b):
    h, k, d = HD[b], KP[b], DEM[b]
    return [dict(name=f"walk/stairs max, {b} basis", n=2, Ms=(h["flexion"]["peak_max"], d["knee"]), Mf=(h["adduction"]["peak_max"], fr_max), T=d["hiprot"], N=FZ_MAX + max(leg["knee_screw"]["ri85"]["stairs"], d["knee"] / KARM * 1e3 if b == "model" else 0)),
            dict(name=f"walk p95 fatigue, {b} basis", n=1.5, fatigue=True, Ms=(h["flexion"]["peak_p95"], k["peak_p95"]), Mf=(h["adduction"]["peak_p95"], fr_95), T=h["rotation"]["peak_p95"], N=FZ_P95 + k["peak_p95"] / KARM * 1e3)]
def tibia_use(b):
    k, a_, d = KP[b], AP[b], DEM[b]
    return [dict(name=f"walk/stairs max, {b} basis", n=2, Ms=(d["knee"], d["ankle"]), Mf=(fr_max, ie["peak_max"]), T=d["hiprot"], N=FZ_MAX + d["ankle"] / AARM * 1e3),
            dict(name=f"walk p95 fatigue, {b} basis", n=1.5, fatigue=True, Ms=(k["peak_p95"], a_["peak_p95"]), Mf=(fr_95, ie["peak_p95"]), T=HD[b]["rotation"]["peak_p95"], N=FZ_P95 + a_["peak_p95"] / AARM * 1e3)]
femur_ceil = lambda c, name: dict(name=name, n=2, Ms=(c["hip1"], c["knee"]), Mf=(c["hip2"], 0), T=c["hiprot"], N=c["knee"] / KARM * 1e3)
tibia_ceil = lambda c, name: dict(name=name, n=2, Ms=(c["knee"], c["ankle"]), Mf=(0, 0), T=0, N=c["ankle"] / AARM * 1e3)
femur = [femur_ceil(C4, "ceiling 0053")] + femur_use("dataset") + femur_use("model")
tibia = [tibia_ceil(C4, "ceiling 0053")] + tibia_use("dataset") + tibia_use("model")
femur_d, tibia_d = [femur_ceil(C4D, "ceiling 0053, dataset basis")] + femur_use("dataset"), [tibia_ceil(C4D, "ceiling 0053, dataset basis")] + tibia_use("dataset")
C5 = {k: UP(k, v) for k, v in C4.items()}
femur_pk, tibia_pk = [femur_ceil(C5, "larger of the ceiling and the largest shortlisted motor peak")] + femur[1:], [tibia_ceil(C5, "larger of the ceiling and the largest shortlisted motor peak")] + tibia[1:]
A4 = arm["structure_ceiling_Nm"]; ap = arm["actuator_port_peak_Nm"]
w = next(c for c in char["load_cases"]["fall"] if c["case"] == "lc.fall-hand-arm")["wrenches"]["elbow"]
MF, MF_HI, NF = abs(w["moment_nm"][2]), w["moment_band_nm"]["high"], arm["fall"]["rating_kN"] * 1e3
A5 = {k: UP(k, A4[k]) for k in ("pitch", "roll", "yaw", "elbow")}
humerus = [
    dict(name="fall 30 kN rating", n=1, Ms=(0, MF), Mf=(0, 0), T=0, N=NF),
    dict(name="ceiling 0053", n=2, Ms=(A4["pitch"], A4["elbow"]), Mf=(A4["roll"], 0), T=A4["yaw"], N=A4["elbow"] / .018),
    dict(name="arm use, fatigue", n=1.5, fatigue=True, Ms=(ap["pitch"], ap["elbow"]), Mf=(ap["roll"], 0), T=ap["yaw"], N=ap["elbow"] / .018)]
forearm = [
    dict(name="fall 30 kN rating", n=1, Ms=(MF, 0), Mf=(0, 0), T=0, N=NF),
    dict(name="ceiling 0053", n=2, Ms=(A4["elbow"], 0), Mf=(0, 0), T=A4["yaw"], N=0),
    dict(name="arm use, fatigue", n=1.5, fatigue=True, Ms=(ap["elbow"], 0), Mf=(0, 0), T=ap["yaw"], N=0)]

swap = lambda cases, new: [new if c["name"].startswith("ceiling") else c for c in cases]
humerus_pk = swap(humerus, dict(name="largest shortlisted motor peak", n=2, Ms=(A5["pitch"], A5["elbow"]), Mf=(A5["roll"], 0), T=A5["yaw"], N=A5["elbow"] / .018))
forearm_pk = swap(forearm, dict(name="largest shortlisted motor peak", n=2, Ms=(A5["elbow"], 0), Mf=(0, 0), T=A5["yaw"], N=0))
rd_ = lambda d: {k: round(v, 2) for k, v in d.items()}
out = dict(note="barrel only, Kt = 1; see script header", basis="0053 D2: the larger of the dataset and the model torque on each axis; the dataset-basis sections are kept under members/*/dataset_basis",
           demands_nm=rd_(dem), demands_dataset_basis_nm=rd_(DEM["dataset"]), demands_model_basis_nm=rd_(DEM["model"]), ceilings_nm={k: round(v, 1) for k, v in C4.items()}, ceilings_dataset_basis_nm={k: round(v, 1) for k, v in C4D.items()},
           ground_force_n=dict(max=round(FZ_MAX, 1), p95=round(FZ_P95, 1), body_weights=round(FZ_MAX / (64.935 * G), 3), source="vendor/dg-002-knee knee_trials fz_a_n, 938 stride-limbs"),
           ceiling_against_shortlisted_motor_peak=OVER, largest_shortlisted_motor_peak={k: dict(nm=round(v[0], 1), option=v[1]) for k, v in PKMAX.items()},
           section_torques_if_the_shortlist_is_selected_nm={k: round(v, 1) for k, v in {**C5, **A5}.items()})
mem = out["members"] = {}


def member(name, cases, L, group, room_d, acts, seg, s0, length=None, pkcase=None, dcase=None):
    s = np.linspace(0, L, 41); length = length or L
    r = dict(length=L, narrowest=dict(diameter=round(room_d[0], 2), station=room_d[1]), a={m: bone(m, room_d[0], cases, L, s, group, length) for m in ("6061-T6", "7075-T6")},
             b=bone("CFRP 0/90", room_d[0], cases, L, s, group, length), c={})
    low = r["a"]["7075-T6"].get("smallest")
    for a in acts:
        for m in ("6061-T6", "7075-T6", "CFRP 0/90"): r["c"].setdefault(a["id"], {})[m] = cased(m, a["bore"], cases, L, group, s0, seg, low, a)
    r["with_kt_2"] = {m: bone(m, room_d[0], [dict(c, n=2 * c["n"]) for c in cases], L, s, group, length) for m in MAT}
    if pkcase:
        r["at_motor_peak"] = {m: bone(m, room_d[0], pkcase, L, s, group, length) for m in MAT}
    if dcase: r["dataset_basis"] = {m: bone(m, room_d[0], dcase, L, s, group, length) for m in MAT}
    mem[name] = r


member("femur", femur, LT, "leg", neck("thigh_R", 40, 398.4), [
    dict(id="knee-ri85", name="bore on the RI85 knee kit, 85 mm; screw and nut inside", bore=85., length=31.5, housing_kg=.27),
    dict(id="hiprot-ake90", name="bore on the AKE90-8 hip rotation motor, 107.5 mm", bore=107.5, length=41.)], "thigh_R", 45, pkcase=femur_pk, dcase=femur_d)
member("tibia", tibia, LS, "leg", neck("shank_R", 0, 408), [
    dict(id="ankle-ro60", name="bore on the RO60 ankle kits, 70.5 mm; three kits 77 mm long housed", bore=70.5, length=77., housing_kg=.41)], "shank_R", 20, pkcase=tibia_pk, dcase=tibia_d)
member("humerus", humerus, LU, "arm", (45.2, 60.), [
    dict(id="elbow-ri30", name="bore on the RI30 elbow screw unit, 38 mm", bore=38., length=112.8, housing_kg=.0387),
    dict(id="elbow-k044", name="bore on the Parker K044050 elbow screw unit, 44.5 mm", bore=44.5, length=137.2, housing_kg=.0681),
    dict(id="elbow-eci30", name="bore on the maxon EC-i 30 with GP 32 S, 32 mm", bore=32., length=170.1, housing_kg=.0147)], "upper_arm_R", 80, pkcase=humerus_pk)

# humerus stations: s of the envelope file is joint + 38 mm; redo the cased zone in joint coordinates
sr, rr = room("upper_arm_R")
for aid, d in mem["humerus"]["c"].items():
    for m, bore in ((m, {"elbow-ri30": 38., "elbow-k044": 44.5, "elbow-eci30": 32.}[aid]) for m in MAT):
        o, t = thinnest(m, None, humerus, LU, np.linspace(0, LU, 41), "arm", bore)
        ok = sr[(2 * rr >= o) & (sr >= 38)]; q = tube(o, t)
        lo, hi = float(ok.min()), float(ok.max()); act = {"elbow-ri30": 112.8, "elbow-k044": 137.2, "elbow-eci30": 170.1}[aid]
        dd = desc(m, o, t, humerus, LU, np.linspace(0, LU, 41), "arm", LU)
        d[m] = dict(fits=True, material=m, od=o, wall=t, id=bore, u=dd["u"], governs=dd["governs"], EI_nm2=dd["EI_nm2"], room_from_joint_mm=[lo - 38, hi - 38],
                    mass_kg=dd["mass_kg"], added_l=dd["material_l"], over_actuator_only=dict(length=act, added_l=round(q["A"] * act / 1e6, 4), added_kg=round(q["A"] * act * MAT[m]["rho"], 4)))

# tibia neck, if the ankle rod carries the ankle couple (rod 36 mm behind, parallel): the bone keeps the rod force and the shear only
nk = {}
for m in MAT:
    for st in (260., 300., 360.):
        c = [dict(name="ceiling, rod takes the couple", n=2, Ms=((C4["knee"] + C4["ankle"]) * (1 - st / LS),) * 2, Mf=(0, 0), T=0, N=C4["ankle"] / AARM * 1e3)] + [dict(tibia_use("model")[0], Ms=((dem["knee"] + dem["ankle"]) * (1 - st / LS),) * 2)]
        b = bone(m, 2 * np.interp(st, *room("shank_R")), c, LS, np.array([st]), "leg", 100.)
        nk.setdefault(m, {})[str(int(st))] = b.get("smallest") or b
mem["tibia"]["neck_if_rod_takes_the_couple"] = nk

# forearm: the wrist end is 22.5 mm; size a straight tube to the station where it still fits, then the taper below it
srf, rrf = room("forearm_R"); fa = {}
for m in MAT:
    best = None
    for o in np.arange(22, 53, 1.):
        k = srf[(srf >= 20) & (2 * rrf < o)]; s1 = float(k.min()) if len(k) else LF
        # upper tube over 0..s1
        g = thinnest(m, o, forearm, LF, np.linspace(0, s1, 21), "arm")
        if not g or g[1] > o / 4: continue
        # lower tube over s1..L at the wrist room, 22.5 mm
        h = thinnest(m, 22.5, forearm, LF, np.linspace(s1, LF, 21), "arm") if s1 < LF else (22.5, 0)
        if not h: continue
        u, l = tube(o, g[1]), tube(22.5, h[1]) if h[1] else None
        mass = (u["A"] * s1 + (l["A"] if l else 0) * (LF - s1)) * MAT[m]["rho"]; vol = (PI / 4 * o * o * s1 + PI / 4 * 22.5 ** 2 * (LF - s1)) / 1e6
        x = dict(material=m, upper=dict(od=float(o), wall=g[1], to_station=round(s1, 1)), wrist=dict(od=22.5, wall=h[1]), mass_kg=round(mass, 4), occupied_l=round(vol, 4),
                 material_l=round(mass / MAT[m]["rho"] / 1e6, 4), u_upper=round(worst(m, o, g[1], forearm, LF, np.linspace(0, s1, 21), "arm")[0], 3),
                 u_wrist=round(worst(m, 22.5, h[1], forearm, LF, np.linspace(s1, LF, 21), "arm")[0], 3) if h[1] else None, governs=forearm[0]["name"], EI_nm2=round(MAT[m]["E"] * u["I"] / 1e6, 1))
        if best is None or x["occupied_l"] < best["occupied_l"]: best = x
    fa[m] = best or dict(fits=False)
one = {m: bone(m, 22.5, forearm, LF, np.linspace(0, LF, 41), "arm", LF) for m in MAT}
mem["forearm"] = dict(at_motor_peak={m: bone(m, 22.5, forearm_pk, LF, np.linspace(0, LF, 41), "arm", LF) for m in MAT}, length=LF, narrowest=dict(diameter=22.5, station=259.6), stepped=fa, one_straight_tube_22p5=one, c="no actuator is housed in the forearm in v1; the v2 wrist and finger motors were never sized")

# fall moment at the high edge of the 7 mm elbow bar
hi = [dict(humerus[0], name="fall, elbow bar high", Ms=(0, MF_HI))]
mem["humerus"]["sized_at_high_elbow_moment"] = {m: bone(m, 45.2, humerus + hi, LU, np.linspace(0, LU, 41), "arm", LU) for m in MAT}
for m in ("6061-T6", "7075-T6"):
    s_ = mem["humerus"]["a"][m]["smallest"]; mem["humerus"].setdefault("u_at_high_elbow_moment", {})[m] = round(worst(m, s_["od"], s_["wall"], hi, LU, np.linspace(0, LU, 41), "arm")[0], 3)

# ---- deflection (0019 D3, advisory) ---------------------------------------------------------------------------------------------------
def defl(M0, M1, L, EI, lever):           # cantilever at 0 with a linear moment; EI N m2 -> mm at a point `lever` past the end
    th = (M0 + M1) / 2 * L / 1e3 / EI; dl = (M0 / 2 + (M1 - M0) / 6) * (L / 1e3) ** 2 / EI
    return (dl + th * lever / 1e3) * 1e3
def arm_defl(EIu, EIf):
    P = [(LU + LF, 1.325 * G)]; mom = 1.325 * G * .0573      # payload and hand at the hand's centre of mass, moved to the wrist
    Mx = lambda x: mom + 1.325 * G * (LU + LF - x) / 1e3 + (.845 * G * (LU + 106.7 - x) / 1e3 if x < LU + 106.7 else 0) + (1.43 * G * (116 - x) / 1e3 if x < 116 else 0)
    xs = np.linspace(0, LU + LF, 2001); y = np.array([Mx(x) * (LU + LF - x) / 1e3 / (EIu if x < LU else EIf) for x in xs])
    return float(((y[1:] + y[:-1]) / 2 * np.diff(xs) / 1e3).sum() * 1e3)
def femur_dfl(ei): return max(defl(HD[b]["flexion"]["peak_p95"], KP[b]["peak_p95"], LT, ei, LS) for b in HD), defl(hd["adduction"]["peak_p95"], fr_95, LT, ei, LS)
def tibia_dfl(ei): return max(defl(KP[b]["peak_p95"], AP[b]["peak_p95"], LS, ei, 0) for b in KP)
de = out["deflection_mm"] = dict(limit="advisory: leg 1 mm per member at the ankle, arm 1 mm at the wrist (0019 D3), at p95 walking loads, worse of the two torque bases")
for m in MAT:
    f = mem["femur"]["a"].get(m) or mem["femur"]["b"]; t = mem["tibia"]["a"].get(m) or mem["tibia"]["b"]; h = mem["humerus"]["a"].get(m) or mem["humerus"]["b"]
    de[m] = dict(
        femur_sagittal={k: round(femur_dfl(f[k]["EI_nm2"])[0], 2) for k in ("smallest", "lightest")} if f["fits"] else None,
        femur_frontal={k: round(defl(hd["adduction"]["peak_p95"], fr_95, LT, f[k]["EI_nm2"], LS), 2) for k in ("smallest", "lightest")} if f["fits"] else None,
        tibia_sagittal={k: round(tibia_dfl(t[k]["EI_nm2"]), 2) for k in ("smallest", "lightest")} if t["fits"] else None,
        arm_at_wrist=round(arm_defl(h["smallest"]["EI_nm2"], fa[m]["EI_nm2"]), 2) if h["fits"] and "EI_nm2" in fa[m] else None)

# smallest outside that is strong enough and also within the advisory 1 mm, wall at most a quarter of the outside
for nme, cases, L, rd in (("femur", femur, LT, mem["femur"]["narrowest"]["diameter"]), ("tibia", tibia, LS, 39.5)):
    mem[nme]["stiff_1mm"] = {}
    for m in MAT:
        for share in (.25, .5):              # a wall over a quarter of the outside only when nothing thinner does it
            for o in np.arange(20, rd + .01, .5):
                for t in [t for t in WALLS if t <= o * share]:
                    ei = MAT[m]["E"] * tube(o, t)["I"] / 1e6
                    dfl = max(femur_dfl(ei)) if nme == "femur" else tibia_dfl(ei)
                    if dfl <= 1 and worst(m, o, t, cases, L, np.linspace(0, L, 41), "leg")[0] <= 1:
                        mem[nme]["stiff_1mm"][m] = dict(desc(m, o, t, cases, L, np.linspace(0, L, 41), "leg", L), deflection_mm=round(dfl, 2)); break
                if m in mem[nme]["stiff_1mm"]: break
            if m in mem[nme]["stiff_1mm"]: break
        if m not in mem[nme]["stiff_1mm"]:
            ei = MAT[m]["E"] * tube(rd, rd / 2)["I"] / 1e6
            mem[nme]["stiff_1mm"][m] = dict(fits=False, room_d=rd, solid_bar_deflection_mm=round(max(femur_dfl(ei)) if nme == "femur" else tibia_dfl(ei), 2), solid_bar_u=round(worst(m, rd, rd / 2 - 1e-9, cases, L, np.linspace(0, L, 41), "leg")[0], 2))

# arm: the humerus that would hold 1 mm at the wrist with the forearm member as sized (the 22.5 mm wrist leaves the forearm no larger tube)
mem["humerus"]["stiff_1mm"] = {}; mem["forearm"]["stiff_1mm"] = {}
for m in MAT:
    if "EI_nm2" not in fa[m]: continue
    got = next((desc(m, o, t, humerus, LU, np.linspace(0, LU, 41), "arm", LU) for o in np.arange(20, 45.3, .5) for t in WALLS if t <= o / 4 and arm_defl(MAT[m]["E"] * tube(o, t)["I"] / 1e6, fa[m]["EI_nm2"]) <= 1 and worst(m, o, t, humerus, LU, np.linspace(0, LU, 41), "arm")[0] <= 1), None)
    big = tube(45.2, 11.); lim = MAT[m]["E"] * big["I"] / 1e6
    mem["humerus"]["stiff_1mm"][m] = got or dict(fits=False, wrist_deflection_with_the_stiffest_humerus_mm=round(arm_defl(lim, fa[m]["EI_nm2"]), 2), wrist_deflection_from_the_forearm_alone_mm=round(arm_defl(1e12, fa[m]["EI_nm2"]), 2))
    mem["forearm"]["stiff_1mm"][m] = dict(wrist_deflection_from_the_forearm_alone_mm=round(arm_defl(1e12, fa[m]["EI_nm2"]), 2), solid_22p5_bar_alone_mm=round(arm_defl(1e12, MAT[m]["E"] * tube(22.5, 11.25)["I"] / 1e6), 2))

# ---- clavicle -------------------------------------------------------------------------------------------------------------------------
LC, RC = arm["fall"]["clavicle_member_length_mm"], arm["fall"]["clavicle_max_radius_mm"]
MS = arm["fall"]["service_moment_at_sternal_pivot_Nm"]; reach = (LU + LF) / 1e3
Mj = math.sqrt(A4["pitch"] ** 2 + A4["roll"] ** 2 + A4["yaw"] ** 2); Mc = Mj * (1 + LC / 1e3 / reach)   # couple plus its reaction at the wrist, on the clavicle
lev = max(max(c["lever_mm"]) for c in arm["fall"]["cases"].values())
strut = [dict(name="fall 30 kN along the member", n=1, Ms=(0, 0), Mf=(0, 0), T=0, N=NF), dict(name="service 140 N m", n=2, Ms=(MS, 0), Mf=(0, 0), T=0, N=0),
         dict(name="ceiling 0053", n=2, Ms=(Mc, Mj), Mf=(0, 0), T=0, N=0)]
canti = strut + [dict(name="fall 30 kN across, held at the sternum", n=1, Ms=(NF * lev / 1e3, 0), Mf=(0, 0), T=0, N=0)]
cl = mem["clavicle"] = dict(length=LC, room_d=2 * RC, moment_if_held_at_sternum_nm=round(NF * lev / 1e3, 1), ceiling_moment_nm=round(Mc, 1),
    strut={m: bone(m, 2 * RC, strut, LC, np.linspace(0, LC, 21), "arm", LC) for m in MAT}, cantilever={m: bone(m, 2 * RC, canti, LC, np.linspace(0, LC, 21), "arm", LC) for m in MAT}, element_offset_mm={})
cl["strut_thin"] = {m: (lambda g: desc(m, g[0], g[1], strut, LC, np.linspace(0, LC, 21), "arm", LC) if g else None)(thinnest(m, 2 * RC, strut, LC, np.linspace(0, LC, 21), "arm")) for m in MAT}
Mj5 = math.sqrt(A5["pitch"] ** 2 + A5["roll"] ** 2 + A5["yaw"] ** 2); Mc5 = Mj5 * (1 + LC / 1e3 / reach)
sp5 = swap(strut, dict(name="largest shortlisted motor peak", n=2, Ms=(Mc5, Mj5), Mf=(0, 0), T=0, N=0))
cl["at_motor_peak"] = dict(moment_nm=round(Mc5, 1), thinnest_wall_at_full_diameter={m: (lambda g: desc(m, g[0], g[1], sp5, LC, np.linspace(0, LC, 21), "arm", LC) if g else dict(fits=False, solid_u=round(worst(m, 2 * RC, RC - 1e-9, sp5, LC, np.linspace(0, LC, 21), "arm")[0], 2)))(thinnest(m, 2 * RC, sp5, LC, np.linspace(0, LC, 21), "arm")) for m in MAT})
cl["strut_17p4_room"] = {m: bone(m, 17.4, strut, LC, np.linspace(0, LC, 21), "arm", LC) for m in MAT}
for m in ("6061-T6", "7075-T6"):          # how far from the joint centre the yielding element may sit: M = 30 kN x offset
    q = tube(2 * RC, RC); cl["element_offset_mm"][m] = dict(solid=round(MAT[m]["fy"] * q["Z"] / NF, 1), wall_4mm=round(MAT[m]["fy"] * tube(2 * RC, 4)["Z"] / NF, 1))

# ---- pelvis frame, waist link ---------------------------------------------------------------------------------------------------------
def box_util(m, b, h, t, c, L):            # b fore-aft, h vertical; axis lateral. Mx bends in the frontal plane (h), Mz about vertical (b), T about the axis
    q = MAT[m]; bi, hi_ = b - 2 * t, h - 2 * t; A = b * h - bi * hi_
    Zx = (b * h ** 3 - bi * hi_ ** 3) / (6 * h); Zz = (h * b ** 3 - hi_ * bi ** 3) / (6 * b); Am = (b - t) * (h - t)
    s = c["Mx"] * 1e3 / Zx + c["Mz"] * 1e3 / Zz + c.get("N", 0) / A; tau = c["T"] * 1e3 / (2 * Am * t) + c.get("V", 0) / (2 * h * t)
    vm = c["n"] * math.sqrt(s * s + 3 * tau * tau)
    if c.get("fatigue"): return {"fatigue": vm / fatigue_strength(q, max(b, h), REL["leg"])}
    k = PI ** 2 * q["E"] / (12 * (1 - .33 ** 2)) * (t / (max(b, h) - t)) ** 2
    return {"stress": vm / q["fy"], "plate": c["n"] * (s / (4 * k) + (tau / (5.34 * k)) ** 2 * c["n"])}
SPAN = 175.6
half = SPAN / 2e3
def pelvis_cases(c, bases, tag):
    M = math.hypot(c["hip1"], c["hip2"])
    q = [dict(name=f"hip {tag}, vector at {a} deg", n=2, Mx=M * abs(math.cos(math.radians(a))) + FZ_MAX * half, T=M * abs(math.sin(math.radians(a))), Mz=c["hiprot"], V=FZ_MAX) for a in range(0, 91, 15)]
    q.append(dict(name=f"spine {tag} through one hip side", n=2, Mx=c["spine_lat"], T=c["spine_fe"], Mz=c["spine_twist"], V=FZ_MAX))
    return q + [dict(name=f"walk p95 fatigue, spine row at its peak, {b} basis", n=1.5, fatigue=True, Mx=max(HD[b]["adduction"]["peak_p95"] + FZ_P95 * half, spine["lat"]["demand"]), T=max(HD[b]["flexion"]["peak_p95"], spine["fe"]["demand"]), Mz=spine["twist"]["demand"], V=FZ_P95) for b in bases]
hipM = math.hypot(C4["hip1"], C4["hip2"])
pc, pcd, pcp = pelvis_cases(C4, ("dataset", "model"), "ceilings"), pelvis_cases(C4D, ("dataset",), "ceilings, dataset basis"), pelvis_cases(C5, ("dataset", "model"), "at the largest shortlisted motor peak")
def box(m, b, h, cases, L):
    for t in WALLS[:20]:
        r = max(((v, c["name"], k) for c in cases for k, v in box_util(m, b, h, t, c, L).items()))
        if r[0] <= 1:
            A = b * h - (b - 2 * t) * (h - 2 * t); return dict(material=m, section=[b, h], wall=t, length=round(L, 1), mass_kg=round(A * L * MAT[m]["rho"], 4), material_l=round(A * L / 1e6, 4), occupied_l=round(b * h * L / 1e6, 4), u=round(r[0], 3), governs=f"{r[1]}/{r[2]}")
    return dict(material=m, section=[b, h], fits=False)
HP = dict(volume_l=.8, mass_kg=1.5); HW = dict(volume_l=.3, mass_kg=.5)
secs = [(40, 40), (50, 50), (60, 60), (60, 80), (80, 80)]
mem["pelvis_frame"] = dict(span=SPAN, hip_resultant_nm=round(hipM, 1), boxes={m: [box(m, b, h, pc, SPAN) for b, h in secs] for m in ("6061-T6", "7075-T6")},
    dataset_basis={m: [box(m, b, h, pcd, SPAN) for b, h in secs] for m in ("6061-T6", "7075-T6")}, at_motor_peak={m: [box(m, b, h, pcp, SPAN) for b, h in secs] for m in ("6061-T6", "7075-T6")}, harmonia=HP,
    fall_what_if={str(c): dict(rating_kn=1.5 * c, axial_area_6061_mm2=round(1500 * c / 241, 0), bending_at_60mm_standoff_nm=90 * c) for c in (10, 20, 40)})
LW = 127.19
wc = [dict(name="spine ceilings 0053", n=2, Ms=(C4["spine_fe"],) * 2, Mf=(C4["spine_lat"],) * 2, T=C4["spine_twist"], N=(17.095 + 4.355 + 2 * 2.6 + 2.665 + 2) * G),
      dict(name="spine rows, fatigue", n=1.5, fatigue=True, Ms=(spine["fe"]["demand"],) * 2, Mf=(spine["lat"]["demand"],) * 2, T=spine["twist"]["demand"], N=31.3 * G)]
wcp = swap([dict(wc[0], name="ceiling")] + wc[1:], dict(wc[0], name="largest shortlisted spine motor peaks", Ms=(C5["spine_fe"],) * 2, Mf=(C5["spine_lat"],) * 2, T=C5["spine_twist"]))
mem["waist_link"] = dict(at_motor_peak={m: {str(o): (lambda g: desc(m, o, g[1], wcp, LW, np.array([0.]), "leg", LW) if g else None)(thinnest(m, float(o), wcp, LW, np.array([0.]), "leg")) for o in (30, 40, 50, 60, 80)} for m in MAT}, length=LW, tubes={m: {str(o): (lambda g: desc(m, o, g[1], wc, LW, np.array([0.]), "leg", LW) if g else None)(thinnest(m, float(o), wc, LW, np.array([0.]), "leg")) for o in (30, 40, 50, 60, 80)} for m in MAT}, harmonia=HW)

# ---- foot frame: two ribs from the heel pin past the ankle to the toe hinge, moment falling to zero at the toe hinge ---------------------------
LTOE = 128.08; foot = mem["foot_frame"] = dict(ceiling_nm=round(C4["ankle"], 1), toe_reaction_n=round(C4["ankle"] / LTOE * 1e3, 0), heel_pin_n=round(C4["ankle"] / AARM * 1e3, 0), ribs={})
for m in ("6061-T6", "7075-T6"):
    b = 16.; hs = math.sqrt(6 * 2 * C4["ankle"] * 1e3 / MAT[m]["fy"] / b); se = fatigue_strength(MAT[m], hs, REL["leg"]); hf = math.sqrt(6 * 1.5 * max(v["peak_p95"] for v in AP.values()) * 1e3 / se / b)
    h = math.ceil(max(hs, hf)); vr = b * h * (LTOE * 2 / 3 + AARM); vp = 190 * 50 * 3.
    foot["ribs"][m] = dict(rib_total_width=b, height_at_ankle=h, governs="ceiling 0053" if hs > hf else "fatigue", u=round((max(hs, hf) / h) ** 2, 3), material_l=round((vr + vp) / 1e6, 4), mass_kg=round((vr + vp) * MAT[m]["rho"], 4), envelope_l=round((LTOE + AARM) * 50 * h * .6 / 1e6, 4))

# ---- the numbers the claims quote, under plain keys (review 2). Nothing is computed here: each is read from the entries above.
KEY = {"6061-T6": "al6061", "7075-T6": "al7075", "CFRP 0/90": "cfrp"}
sect = lambda x: dict(passes=True, od_mm=x["smallest"]["od"], wall_mm=x["smallest"]["wall"], mass_kg=x["smallest"]["mass_kg"], volume_l=x["smallest"]["occupied_l"], u=x["smallest"]["u"]) if x["fits"] else dict(passes=False, room_mm=x["room_d"], u_of_a_solid_bar=x["solid_u"])
for nme in ("femur", "tibia", "humerus"):
    q = mem[nme]
    q["plain"] = dict(at_kt_1={KEY[m]: sect(q["a"].get(m) or q["b"]) for m in MAT}, at_kt_2={KEY[m]: sect(q["with_kt_2"][m]) for m in MAT},
                      tube_round_actuator={a: {KEY[m]: dict(wall_mm=x["wall"], bore_mm=x["id"], added_l=x["added_l"], mass_kg=x["mass_kg"]) for m, x in c.items()} for a, c in q["c"].items()})
mem["humerus"]["plain"]["at_high_elbow_moment"] = dict(moment_nm=MF_HI, moment_sized_on_nm=MF, u_of_the_listed_section={KEY[m]: u for m, u in mem["humerus"]["u_at_high_elbow_moment"].items()},
                                                       sized_for_it={KEY[m]: sect(x) for m, x in mem["humerus"]["sized_at_high_elbow_moment"].items()})

(D / "struct_sections.json").write_text(json.dumps(out, indent=1) + "\n")
if __name__ == "__main__":
    print(json.dumps({k: out[k] for k in ("demands_nm", "ceilings_nm", "ground_force_n", "ceiling_against_shortlisted_motor_peak", "deflection_mm")}, default=str))
