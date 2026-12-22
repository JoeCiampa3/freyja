"""Derived sizes for the trunk rows: battery cases, cooling, harness, cable stages, spine sectors and shafts. Writes data/derived/trunk_sizes.json.
Run: python experiments/dg-012-component-list/package/scripts/trunk_sizes.py     Lengths mm, volumes l, masses kg. [A] marks an assumption of mine."""
import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import r1_cable_strength as RC
PKG = Path(__file__).resolve().parents[1]
AL, ST = 2.70e-6, 7.85e-6          # kg/mm3


def battery():
    """Molicel P50B maker sheet (fetch-summary): 21.55 mm max diameter, 70.15 mm max length, 71 g max, 18.0 Wh typical."""
    d, L, m, wh = 21.55, 70.15, 0.071, 18.0
    pitch, end, wall = d + 1.0, 5.0, 3.0           # [A] 1 mm holder web, 5 mm a cell end for strips and insulation, 3 mm printed wall
    layouts = {2: dict(brick=(2, 3, 5), one_layer=(1, 4, 7), halves=(1, 2, 7)), 3: dict(brick=(2, 4, 5), one_layer=(1, 5, 8), halves=(1, 4, 5)),
               4: dict(brick=(2, 4, 7), one_layer=(1, 6, 9), halves=(1, 4, 7))}
    out = {}
    for p, ls in layouts.items():
        n = 13 * p
        o = dict(cells=n, wh=round(n * wh), cell_mass_kg=round(n * m, 2), mass_kg=round(n * m * 1.18, 2))     # [A] +18 % for holders, strips, wires, case
        for k, (lay, a, b) in ls.items():
            packs = 2 if k == "halves" else 1
            assert lay * a * b * packs >= n, (p, k)
            box = [round(a * pitch + 2 * wall, 1), round(b * pitch + 2 * wall, 1), round(lay * (L + 2 * end) + 2 * wall, 1)]
            o[k] = dict(size=box, packs=packs, slots=lay * a * b * packs, volume_l=round(packs * math.prod(box) / 1e6, 3))
        o["current_a_max"] = 60 * p
        out[f"{p}P"] = o
        o["hours"] = {str(w): round(0.9 * n * wh / w, 1) for w in (150, 250, 400)}       # [A] 90 % of the charge used; the three powers are assumptions
    return out


def cooling():
    """Forced-air heat sink from the volumetric resistance rule, 100 cm3 K/W [A: middle of the 80 to 150 usual at about 2.5 m/s], 35 K rise [A]."""
    out = {}
    for w in (40, 70, 130):
        sink = 100.0 * w / 35.0 / 1e3
        out[str(w)] = dict(sink_l=round(sink, 3), fan_l=round(80 * 80 * 25 / 1e6, 3), total_l=round(sink + 0.16, 3), mass_kg=round(sink * 1e6 * 0.35 * AL + 0.10, 2))   # [A] 35 % metal
    return out


def harness():
    """Cable volume = conductors x length x outside area / 0.45 fill [A]. OD mm and g/m by size [A: usual silicone wire figures]."""
    W = {"8awg": (6.2, 105), "12awg": (4.5, 45), "14awg": (3.5, 29), "can": (4.5, 25), "sig": (3.0, 12)}
    runs = {"thorax": [("8awg", 2, 350), ("12awg", 4, 350), ("14awg", 18, 250), ("can", 4, 400), ("sig", 10, 300), ("14awg", 2, 300)],
            "abdomen": [("8awg", 4, 200), ("12awg", 4, 220), ("14awg", 4, 250), ("can", 4, 220), ("sig", 6, 220)],
            "pelvis": [("8awg", 2, 150), ("12awg", 4, 250), ("14awg", 12, 200), ("can", 4, 250), ("sig", 10, 200)]}
    what = {"thorax": "battery bus up, a feed to each arm, nine motor drops, two buses, ten sensor leads, computer supply", "abdomen": "battery bus, leg feeds, converter, buses, sensor leads",
            "pelvis": "bus, a feed to each leg, six motor drops, buses, ten sensor leads"}
    out = {}
    for s, rs in runs.items():
        v = sum(n * L * math.pi / 4 * W[k][0] ** 2 for k, n, L in rs) / 1e6 / 0.45
        out[s] = dict(volume_l=round(v, 3), mass_kg=round(1.15 * sum(n * L / 1e3 * W[k][1] for k, n, L in rs) / 1e3, 3), runs=what[s])   # [A] +15 % connectors
    return out


def disc(r, w, solid=0.6):       # [A] lightened aluminium disc, 60 % solid
    return dict(diameter=round(2 * r, 1), length=w, volume_l=round(math.pi * r * r * w / 1e6, 4), mass_kg=round(math.pi * r * r * w * AL * solid, 3))


def stage(r_out, ratio, bend, units, rated_nm, d_cable, was, t_pk, recurring_nm, eta):
    """`was` = cables a strand before the motor-peak row; now the fewest, from that count up, that stand 2 x the unit's peak pull (r1_cable_strength.py).
    Width [A]: bend stages 4 mm pitch, both strands side by side, 8 mm of webs; twist stages 3 mm pitch, 4 mm of webs."""
    r_in = r_out / ratio; mbl = RC.LOOS[d_cable]
    width = lambda c: 8 * c + 8 if bend else 6 * c + 4
    cables = max(was, RC.strands_for(t_pk, r_in, mbl)); w = width(cables); t = 1000 * t_pk / r_in
    f = rated_nm * 1e3 / r_out / units
    return dict(cables=cables, cables_before=was, width_before=width(was), rope_mm=d_cable, breaking_load_n=mbl, pull_at_motor_peak_n=round(t), u_at_motor_peak=round(RC.use(t, mbl, cables), 4), u_before=round(RC.use(t, mbl, was), 4),
                out=disc(r_out + 2, w), drum=disc(r_in + 2, w, 1.0), r_in=round(r_in, 1), force_rated_n=round(f), factor_rated=round(cables * mbl / f, 2),
                factor_recurring=round(cables * mbl / (recurring_nm * 1e3 / r_out / units), 2), drum_D_over_d=round(2 * r_in / d_cable, 1), eta=eta)


def spine():
    ld = json.loads((PKG / "data/derived/trunk_spine_loads.json").read_text())
    fe, lat, tw = ld["fe"], ld["lat"], ld["twist"]
    o = {}
    # stages: 7x19 stainless, 3.18 mm 7829 N and 2.38 mm 4092 N (Loos). Each motor has its own drum, so the pull is one unit's peak
    o["fe_ake90x1"] = stage(104.0, 5.2, True, 1, fe["rated"], 3.18, 2, 170, fe["demand"], 0.95)
    o["fe_ake90x2"] = stage(57.2, 2.6, True, 2, fe["rated"], 3.18, 2, 170, fe["demand"], 0.95)
    o["lat_ak80"] = stage(84.0, 4.2, True, 1, lat["rated"], 3.18, 1, 120, lat["demand"], 0.95)
    o["lat_ake90"] = stage(100.0, 5.0, True, 1, lat["rated"], 3.18, 1, 170, lat["demand"], 0.95)
    o["twist_ak60"] = stage(50.0, 50 / 18, False, 1, tw["rated"], 2.38, 1, 72, tw["demand"], 0.72)
    o["twist_ak80"] = stage(50.0, 2.0, False, 1, tw["rated"], 2.38, 1, 120, tw["demand"], 0.72)
    o["twist_ake90"] = stage(50.0, 1.25, False, 1, tw["rated"], 2.38, 1, 170, tw["demand"], 0.72)
    # shafts 25 x 16 steel: bearings at 69 mm centres for the 60 mm gap (memo 137 C12) + bearing 9 + clamp hub 25 + ends 7
    L = 110
    o["shaft"] = dict(length=L, volume_l=round(math.pi * 12.5 ** 2 * L / 1e6, 4), mass_kg=round(math.pi / 4 * (25 ** 2 - 16 ** 2) * L * ST, 3))
    o["sector_fe"] = disc(45.4 + 2, 30, 0.45)      # swept as a full disc; the front sector (25.9 mm) lies inside it
    o["sector_lat"] = disc(33.35 + 2, 12, 0.6)
    for c in (1, 2, 3): o[f"sector_twist_{c}"] = disc(52, 6 * c + 4, 0.5)      # as wide as the drum for c cables a side
    o["tendons"] = dict(mass_kg=round(6 * 0.55 * 0.062, 3), volume_l=round(6 * 550 * math.pi * 4 / 1e6, 3))      # six 4 mm 7x19, 550 mm each, 62 g/m [A]
    # the frameless kit's housing: 5 mm aluminium wall outside the 108.3 x 28 mm kit. Its own volume is the outside less the kit, which has its own row
    o["ro100_housing"] = dict(outside_mm=[118, 34], outside_l=round(math.pi / 4 * 118 ** 2 * 34 / 1e6, 4), kit_l=round(math.pi / 4 * 108.3 ** 2 * 28 / 1e6, 4), volume_l=round(math.pi / 4 * (118 ** 2 * 34 - 108.3 ** 2 * 28) / 1e6, 4))
    # play at the shaft from the actuator's own backlash (catalog, arcmin at its output), against memo 137's budget
    bl = {"cubemars-ake90-8": 9, "cubemars-ak80-64": 10.8, "cubemars-ak60-39": 15, "cubemars-akh70-48": 12}
    o["play_arcmin"] = {"fe_ake90x1": round(9 / 5.2, 2), "fe_ake90x2": round(9 / 2.6, 2), "fe_budget": 2.2, "lat_ak80": round(10.8 / 4.2, 2), "lat_ake90": round(9 / 5.0, 2), "lat_akh70_48_at_2p7": round(12 / 2.7, 2),
                        "lat_budget": 1.9, "twist_ak60": round(15 / (50 / 18), 2), "twist_ak80": round(10.8 / 2, 2), "twist_ake90": round(9 / 1.25, 2), "twist_budget": 12, "catalog_backlash": bl}
    return o


def mounts():
    """[A] a motor or reducer mount = two 6 mm aluminium plates 10 mm wider than the unit, 50 % solid."""
    out = {}
    for k, od in {"ake90": 107.5, "ak80": 98, "ak60": 79, "csg32": 138, "csg25": 107}.items():
        out[k] = dict(diameter=od + 10, length=12, volume_l=round(math.pi * ((od + 10) / 2) ** 2 * 12 / 1e6, 4), mass_kg=round(math.pi * ((od + 10) / 2) ** 2 * 12 * AL * 0.5, 3))
    return out


if __name__ == "__main__":
    out = dict(battery=battery(), cooling=cooling(), harness=harness(), spine=spine(), mounts=mounts())
    (PKG / "data/derived/trunk_sizes.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=None)[:6000])
