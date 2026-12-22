"""Writes the trunk helper's component rows and the three spine shortlists; sizes come from data/derived/trunk_sizes.json, margins from
margins.py's output. Run after trunk_spine_loads.py and trunk_sizes.py:
  python experiments/dg-012-component-list/package/scripts/trunk_rows.py"""
import json, subprocess, sys
from pathlib import Path
import yaml
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import margins as MG
import r1_cable_strength as RC
S = json.loads((PKG / "data/derived/trunk_sizes.json").read_text())
SZ = "scripts/trunk_sizes.py -> data/derived/trunk_sizes.json#"
NV = "https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/jetson-thor.md"
M7, M9 = ["memo137"], ["memo139"]
ROWS = {"seg.thorax": [], "seg.abdomen": [], "seg.pelvis": []}


def row(seg, slug, part, shape=None, vol=None, mass=None, src="", kind="estimate", status="estimated", loc="free", obtain="buy-single", har="no", count=1, note="", **kw):
    r = dict(id=f"{seg}.{slug}", segment=f"seg.{seg}", part=part, count=count)
    if shape: r["shape"] = shape
    if vol is not None: r["volume_l"] = vol
    r["mass_kg"] = mass
    for k in ("range", "case", "option_of", "depends_unreviewed", "blocker"):
        if kw.get(k): r[k] = kw[k]
    r.update(located_by=loc, source=src, source_kind=kind, status=status, obtain=obtain, in_harmonia=har, note=note)
    ROWS[f"seg.{seg}"].append(r)
    return r["id"]


box = lambda *s: dict(type="box", size=list(s))
cyl = lambda d, l: dict(type="cylinder", diameter=d, length=l)
A = "bodyplan/allowances.yaml#"

# ============================================================ chest
row("thorax", "frame", "Ribcage, costal cartilage, sternum and thoracic spine at bone size, 7 mm under the skin", vol=0.98, mass=2.5, src="data/skeleton/cage_cover.json#/cover/7/volumes/t0/frame_l (0.9775)", kind="repo", status="settled",
    loc="skeleton", obtain="in-house", har="yes", note="Joe chose 2026-12-11 (bone-sized printed ribs, 7 mm of skin) and 0.98 l (memo 113c). The 2.5 kg is NOT settled: it was kept from the torso tenant list; 0.98 l of solid print at 1.0 to 1.3 kg/l is 1.0 to 1.3 kg")
row("thorax", "spine-column-block", "Spine column T1 to T9, vertebrae grown by the 10 mm route allowance", vol=0.5435, mass=0.0, src="data/skeleton/spine_column.json#/zones/cage_block/harmonia_l/thorax", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes",
    range=[dict(assumes="10 mm route allowance (Harmonia today)", volume_l=0.5435, mass_kg=0.0), dict(assumes="5 mm (lever; the whole thorax column 0.926 to 0.476 l, shared out in proportion)", volume_l=0.28, mass_kg=0.0)], note="Joe chose the skeleton column 2026-12-12 (memo 115). Mass is in thorax.frame")
row("thorax", "spine-column-junction", "Spine column T10 to L1, vertebrae grown by the 10 mm route allowance", vol=0.3219, mass=0.0, src="data/skeleton/spine_column.json#/zones/junction/harmonia_l/thorax", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes", note="as spine-column-block")
row("thorax", "spine-column-lumbar", "Spine column, top of L2 above the TJC plane", vol=0.0609, mass=0.02, src="data/skeleton/spine_column.json#/zones/lumbar/harmonia_l/thorax", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes")
row("thorax", "breast-padding", "Breast padding, silicone; also the chest's fall stroke", vol=0.8, mass=0.8, src=A + "seg.thorax/breast-padding (Joe, 2026-11-28; zone data/skeleton/cage_cover.json)", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes")
row("thorax", "chest-fall-zone", "Chest fall absorber, housed in the breast padding", vol=0.0, mass=0.4, src=A + "seg.thorax/chest-fall-zone (adr-0044 D1, D6)", kind="repo", loc="neighbour: thorax.breast-padding", obtain="unknown", har="yes",
    note="place settled (Joe, 2026-12-12: about 39 mm usable against 29 mm at 40 kN); the force cap is not set (adr-0044 D2), so the element and its mass are not")
row("thorax", "back-fall-zone", "Back fall stroke: two pads over the shoulder blades, 103 x 100 x 29 mm each", shape=box(29, 103.4, 100), count=2, mass=0.2, src="bodyplan/placement.yaml#seg.thorax/back-fall-zone (29 mm = 540 J at 40 kN, docs/levers.md)", kind="repo",
    loc="skeleton", obtain="in-house", har="yes", range=[dict(assumes="kept, both pads (0.60 l together)", volume_l=0.3, mass_kg=0.2), dict(assumes="the buttock zone takes backward falls (open lever)", volume_l=0.0, mass_kg=0.0)], note="the back zone holds only 0.28 l (levers.md)")
row("thorax", "catch-rig-hardpoint", "Catch-rig mount in the back", vol=0.05, mass=0.1, src=A + "seg.thorax/catch-rig-hardpoint", kind="estimate", loc="free", obtain="in-house", har="yes",
    range=[dict(assumes="mount kept", volume_l=0.05, mass_kg=0.1), dict(assumes="external harness (memo 136: Joe, 12 December)", volume_l=0.0, mass_kg=0.0)], note="memo 136 decision 3 recommends zero and quotes Joe that the rig is an external harness; the allowances file still carries it. Joe's one-word answer closes the row")
row("thorax", "shell-skin", "Shell and skin outside the inner volume", vol=0.0, mass=1.5, src=A + "seg.thorax/shell-skin", kind="estimate", loc="skeleton", obtain="in-house", har="yes", note="outside the inner volume; mass from the tenant list")
h = S["harness"]["thorax"]
row("thorax", "harness", "Cable harness", vol=h["volume_l"], mass=h["mass_kg"], src=SZ + "harness/thorax/volume_l", kind="estimate", obtain="in-house", har="yes", note=f"{h['runs']}; counted run by run with assumed lengths and 45 % fill. Harmonia carries 0.15 l and 0.3 kg")
row("thorax", "comms-hub", "Two bus hubs (CAN FD, computer to buses)", shape=box(60, 40, 15), count=2, mass=0.03, src="estimate: a small four-channel CAN FD board with connectors; no board chosen", har="volume-only", note="Harmonia's comms-imu row is 0.05 l for hub and IMU together. Blocked on the bus choice: ODrive Pro speaks CAN FD, the CubeMars and maxon boards classic CAN at 1 Mbit/s")
row("thorax", "joint-encoders", "Joint encoder, magnet and chip (MT6835): locked thoracic joint, 3", vol=0.0015, count=3, mass=0.003, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml#seg.thorax (origin/claude/project-thread-gw7nuv)", kind="repo", loc="neighbour: each joint", har="no", depends_unreviewed=M9,
    note="memo 139 counts nine in the chest; the other six, at the shoulders, are thorax.shoulder-encoders. A board must be made or sourced; the chip was out of stock at the one seller read")
row("thorax", "sensor-reader", "Reader board for the locked joints' chips, to be made", vol=0.003, mass=0.004, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml#seg.thorax (origin/claude/project-thread-gw7nuv)", kind="repo", obtain="in-house", depends_unreviewed=M9, note="its outline is memo 139's estimate")
row("thorax", "imu", "Chest motion sensor (Xsens MTi-3 on a small carrier)", shape=box(25, 25, 8), mass=0.006, src="estimate: the carrier is not chosen, and it sets the size; the module alone is 12 x 12 mm (memo 139)", har="volume-only", depends_unreviewed=M9, note="memo 139's recommended set has motion sensors in the belly and pelvis and NONE in the chest; Harmonia's comms-imu row assumes one here. Drop this row if set R stands")
# computer, two cases
row("thorax", "compute-module", "Jetson T5000 on an Auvidea X242 carrier", shape=box(125, 104.6, 45), mass=0.6, src="https://www.cnx-software.com/2025/12/23/auvidea-x242-an-nvidia-jetson-thor-t5000-industrial-carrier-board-with-dual-10gbe-pcie-x16-csi-2-camera-support/", kind="fetch-summary", case=["compute-carrier"], har="stand-in",
    note="carrier 125 x 104.6 mm (EUR 599 to 799), module 100 x 87 mm (NVIDIA). Height 45 mm and mass 0.6 kg are Harmonia's estimates: neither maker page read gives them. 19 % larger than Harmonia's 110 x 100 x 45. X242 takes 24 to 48 V: a 13S pack (54.6 V) is over it, so it needs the converter")
row("thorax", "compute-devkit", "Jetson AGX Thor developer kit as sold, its cooler included", shape=box(243.19, 112.4, 56.88), mass=1.6, src=NV, kind="fetch-summary", case=["compute-devkit"], har="yes", note="size NVIDIA; mass still an estimate (not on the page). Needs free air at both ends")
c = S["cooling"]["130"]
row("thorax", "compute-cooling", "Heat sink and 80 mm fan for the T5000's transfer plate", vol=c["total_l"], mass=c["mass_kg"], src=SZ + "cooling/130/total_l", kind="estimate", case=["compute-carrier"], har="yes",
    range=[dict(assumes="130 W (NVIDIA's top power)", volume_l=c["total_l"], mass_kg=c["mass_kg"]), dict(assumes="capped at 70 W", volume_l=S["cooling"]["70"]["total_l"], mass_kg=S["cooling"]["70"]["mass_kg"]), dict(assumes="40 W floor", volume_l=S["cooling"]["40"]["total_l"], mass_kg=S["cooling"]["40"]["mass_kg"])],
    note="NVIDIA: 40 to 130 W. Heat sink from a rule of thumb (100 cm3 K/W forced air, 35 K rise): both are my assumptions. The air path through a closed chest is not in it. Harmonia: 0.6 l")

# ============================================================ belly
row("abdomen", "spine-column-lumbar", "Spine column L2 to L5, vertebrae grown by the 10 mm route allowance", vol=0.6201, mass=0.22, src="data/skeleton/spine_column.json#/zones/lumbar/harmonia_l/abdomen", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes",
    range=[dict(assumes="10 mm route allowance", volume_l=0.6201, mass_kg=0.22), dict(assumes="5 mm (lever)", volume_l=0.4, mass_kg=0.22)], note="Joe chose the skeleton column 2026-12-12")
row("abdomen", "spine-tendons", "Six 4 mm 7x19 steel tendons with swaged ends, T9 to S1", vol=0.0, mass=S["spine"]["tendons"]["mass_kg"], src=SZ + "spine/tendons/mass_kg", kind="estimate", loc="neighbour: abdomen.spine-column-lumbar", har="volume-only", depends_unreviewed=M7, note=f"volume 0: their room is the route allowance of abdomen.spine-column-lumbar, already counted there (the tendons themselves are {S['spine']['tendons']['volume_l']:.3f} l); mass kept. Length 550 mm each is my estimate. Harmonia's 0.5 l spine-drivetrain row (chest or pelvis) is the only thing that stands for them")
row("abdomen", "lower-ribs", "Lower ribs and costal margin below the TJC plane", vol=0.01, mass=0.02, src="data/skeleton/ribcage_fit.json#/fits/wide/volumes/abdomen (ribs_t0_l + cartilage_t0_l = 0.0110)", kind="repo", status="settled", loc="skeleton", obtain="in-house", har="yes", note="Joe chose bone size 2026-12-11")
row("abdomen", "shell-skin", "Shell and skin outside the inner volume", vol=0.0, mass=0.4, src=A + "seg.abdomen/shell-skin", loc="skeleton", obtain="in-house", har="yes")
h = S["harness"]["abdomen"]
row("abdomen", "harness", "Cable harness", vol=h["volume_l"], mass=h["mass_kg"], src=SZ + "harness/abdomen/volume_l", kind="estimate", obtain="in-house", har="yes", note=f"{h['runs']}. Harmonia: 0.1 l, 0.2 kg")
row("abdomen", "imu", "Motion sensor at L1 (Xsens MTi-3)", vol=0.000373, mass=0.0006, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml#seg.abdomen (origin/claude/project-thread-gw7nuv)", kind="repo", depends_unreviewed=M9, note="bare module; a carrier board adds about 5 ml (estimate)")
for p, name in (("2P", "470"), ("3P", "700"), ("4P", "940")):
    b = S["battery"][p]; big = b["one_layer"]
    row("abdomen", f"battery-{name}", f"Battery 13S{p}, {b['cells']} Molicel P50B cells, {b['wh']} Wh", shape=box(*big["size"]), mass=b["mass_kg"], src=SZ + f"battery/{p}/one_layer/volume_l", kind="estimate", case=[f"battery-{name}"], obtain="buy-single", har="yes" if p == "3P" else "no",
        range=[dict(assumes=f"one layer standing, {big['size']} mm", volume_l=big["volume_l"], mass_kg=b["mass_kg"]), dict(assumes=f"brick, two layers, {b['brick']['size']} mm", volume_l=b["brick"]["volume_l"], mass_kg=b["mass_kg"]), dict(assumes=f"two half packs, {b['halves']['size']} mm each", volume_l=b["halves"]["volume_l"], mass_kg=round(b["mass_kg"] * 1.05, 2))],
        note=f"belly or chest (sys.battery). Cells bought singly, pack built in house. Cell 21.55 x 70.15 mm, 71 g (maker sheet, maxima); 1 mm webs, 5 mm at each cell end, 3 mm wall and +18 % mass are my allowances. BMS not inside. {b['current_a_max']} A continuous by the cell sheet"
             + (". Harmonia carries 1.6 l and 3.3 kg for this case: the volume is 19 % low" if p == "3P" else ""))
row("abdomen", "bms", "Battery management board, 13S, 100 A class", shape=box(130, 65, 15), mass=0.2, src="estimate: common 13S 100 A boards; the one product page tried held no data", loc="neighbour: abdomen battery", har="no", note="follows the battery if it moves. No board chosen: the size is a guess to about 40 %")
row("abdomen", "contactor", "Main contactor, sealed, 50 A continuous (Sensata Gigavac P105, 48 V coil)", shape=box(78.74, 69.3, 45.97), count=1, mass=0.1, src="https://www.evwest.com/support/p105.pdf", kind="fetch-summary", har="volume-only",
    note="outline assembled from drawing figures the fetch did not label: check. Bus assumption (mine): 48 V, 1 kW steady, 3 kW peak = 64 A at 46.8 V for seconds; 50 A continuous covers 2.3 kW. The coil takes at most 64 V, 2.2 W")
row("abdomen", "estop-relay", "Emergency-stop relay, two channels, breaking the contactor coil", shape=box(60, 45, 20), mass=0.05, src="estimate: two PCB safety relays and terminals; no part chosen", har="volume-only", note="blocked on the e-stop architecture (rm.v1-power-architecture): does it cut the motor bus only, or the computer too")
row("abdomen", "fuses", "Main fuse 80 A and six branch fuses in a holder block", shape=box(90, 50, 25), mass=0.12, src="estimate: automotive bolt-down fuse and blade fuses rated 58 V or more; no part chosen", har="volume-only")
row("abdomen", "dcdc-24v", "Converter 48 V to 24 V, 200 W (MEAN WELL RSD-200C-24)", shape=box(191, 86.1, 39.9), mass=0.6, src="https://bravoelectro.com/rsd-200c-24.html", kind="fetch-summary", har="volume-only",
    range=[dict(assumes="enclosed unit as sold, USD 116", volume_l=0.656, mass_kg=0.6), dict(assumes="a 200 W board-mount brick on a small in-house board and heat sink (estimate, no part chosen)", volume_l=0.15, mass_kg=0.2)],
    note="33.6 to 62.4 V in, so it takes the whole 13S range. Mass is an estimate (not on the part of the page read). Feeds the computer (130 W) and the small loads. By itself it is 1.6 times Harmonia's whole power-distribution row")
row("abdomen", "brake-resistor", "Braking resistor, 100 W aluminium-housed, and its switch", shape=box(66, 48, 60), mass=0.2, src="estimate: 100 W housed wirewound class, about 66 x 48 x 26 mm (page not read), plus the switch board", har="volume-only", note="needed: the only high-current boards that take 13S (ODrive Pro 58 V, Flipsky 60 V) leave 3.4 to 5.4 V of headroom and have no brake chopper of their own (ODrive Pro)")
row("abdomen", "bus-capacitor", "Precharge and bus capacitors at the distribution point", shape=box(50, 40, 40), mass=0.08, src="estimate: about 2 mF at 63 to 80 V", har="no")

# ============================================================ pelvis
h = S["harness"]["pelvis"]
row("pelvis", "fall-zones-buttock", "Buttock fall pads", shape=box(29, 58.7, 58.7), count=2, mass=0.1, src="bodyplan/placement.yaml#seg.pelvis/fall-zones (0.1 l a pad)", kind="repo", loc="skeleton", obtain="in-house", har="yes", note="29 mm stroke at 40 kN (lc.fall-buttock-backward); cap not set (adr-0044)")
row("pelvis", "fall-zones-hip", "Hip side fall pads", shape=box(58.7, 29, 58.7), count=2, mass=0.1, src="bodyplan/placement.yaml#seg.pelvis/fall-zones (0.1 l a pad)", kind="repo", loc="skeleton", obtain="in-house", har="yes", note="lc.fall-hip-lateral")
row("pelvis", "shell-skin", "Shell and skin outside the inner volume", vol=0.0, mass=0.6, src=A + "seg.pelvis/shell-skin", loc="skeleton", obtain="in-house", har="yes")
row("pelvis", "harness", "Cable harness", vol=h["volume_l"], mass=h["mass_kg"], src=SZ + "harness/pelvis/volume_l", kind="estimate", obtain="in-house", har="yes", note=f"{h['runs']}. Harmonia: 0.05 l and 0.1 kg, so a third of this count")
row("pelvis", "comms-hub", "Bus hub (CAN FD)", shape=box(60, 40, 15), mass=0.03, src="estimate: as thorax.comms-hub", har="volume-only", note="Harmonia's comms-imu row: 0.05 l")
row("pelvis", "joint-encoders", "Joint ring encoder (RLS AksIM-2, 29 mm ring): lumbosacral joint, 3", vol=0.003, count=3, mass=0.012, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml#seg.pelvis (origin/claude/project-thread-gw7nuv)", kind="repo", loc="neighbour: each joint", depends_unreviewed=M9,
    note="memo 139 counts nine in the pelvis; the other six, at the hips, are pelvis.hip-encoders. The lumbosacral three assume a single three-axis joint; the no-springs column has nine levels, so what they measure is open. USD 239 each; body size is memo 139's estimate")
row("pelvis", "imu", "Pelvis motion sensor (Xsens MTi-3)", vol=0.000373, mass=0.0006, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml#seg.pelvis (origin/claude/project-thread-gw7nuv)", kind="repo", har="volume-only", depends_unreviewed=M9, note="bare module; a carrier adds about 5 ml (estimate)")
# spine shaft hardware (memo 137), common to every bend option
sp = S["spine"]; UP = "memo 137 claims "
row("pelvis", "spine-fe-shaft", "Forward-back drive shaft, 25 x 16 mm hardened", shape=dict(type="tube", od=25, id=16, length=110), mass=sp["shaft"]["mass_kg"], src=SZ + "spine/shaft/volume_l", kind="derived", loc="axis: spine forward-back, 65 mm below L5/S1", har="volume-only", depends_unreviewed=M7, note=UP + "C9, C12. Stock Misumi SPJ25. Length is mine: 60 mm bearing gap, two bearings, hub. At 0.77 to 0.91 of its allowable stress at the rating")
row("pelvis", "spine-fe-sector", "Forward-back tendon sectors, 45.4 mm back and 25.9 mm front, 30 mm wide", shape=cyl(sp["sector_fe"]["diameter"], 30), mass=sp["sector_fe"]["mass_kg"], src=SZ + "spine/sector_fe/volume_l", kind="estimate", loc="neighbour: pelvis.spine-fe-shaft", obtain="in-house", har="volume-only", depends_unreviewed=M7, note=UP + "C9. Room taken is the swept disc (+55.5 / -18.8 deg and the cable wrap)")
row("pelvis", "spine-fe-bearings", "Forward-back shaft bearings, need 11.5 kN static with a stage, 4.8 kN with the drive on the shaft", shape=dict(type="ring", od=62, id=25, width=17), count=2, mass=0.23, src="estimate: 25 x 62 x 17 mm (6305 envelope); rating not read from a maker", loc="neighbour: pelvis.spine-fe-shaft", har="volume-only", depends_unreviewed=M7,
    range=[dict(assumes="a pull from a cable stage adds to the tendons'", volume_l=0.051, mass_kg=0.23), dict(assumes="drive directly on the shaft: 30 x 47 x 9 mm (6906, C0 5.0 kN, NSK row in data/maker-extracts/spine-r4/bearings.md), 30 mm shaft end", volume_l=0.0156, mass_kg=0.052)], note=UP + "C12: the 6905 pair (C0 4.55 kN) fails everywhere, 0.6 to 1.42 against 1.5")
row("pelvis", "spine-lat-shaft", "Side-bend drive shaft, 25 x 16 mm hardened", shape=dict(type="tube", od=25, id=16, length=110), mass=sp["shaft"]["mass_kg"], src=SZ + "spine/shaft/volume_l", kind="derived", loc="axis: spine side bend; 50 mm below and 70 forward, or 120 below and 20 forward with the drive on the shaft", har="volume-only", depends_unreviewed=M7, note=UP + "C11, C12")
row("pelvis", "spine-lat-sector", "Side tendon sector, 33.35 mm, 12 mm wide", shape=cyl(sp["sector_lat"]["diameter"], 12), mass=sp["sector_lat"]["mass_kg"], src=SZ + "spine/sector_lat/volume_l", kind="estimate", loc="neighbour: pelvis.spine-lat-shaft", obtain="in-house", har="volume-only", depends_unreviewed=M7, note="two tendons a side (which memo 137 C13 and C23 ask for) would widen it to about 20 mm")
row("pelvis", "spine-lat-bearings", "Side shaft bearings, need 8.0 kN static with a stage, 5.3 kN with the drive on the shaft", shape=dict(type="ring", od=52, id=25, width=15), count=2, mass=0.13, src="estimate: 25 x 52 x 15 mm (6205 envelope); rating not read from a maker", loc="neighbour: pelvis.spine-lat-shaft", har="volume-only", depends_unreviewed=M7, note=UP + "C12. 6906 (5.0 kN) misses 5.3 kN by 6 %")
row("pelvis", "spine-lat-guides", "Side tendon guide pulleys, two a tendon", shape=cyl(44.6, 10), count=4, mass=0.03, src="estimate: MS20220-1 class, 1.755 in across, 500 lb (seller's row read by dg-008); width and mass mine", loc="neighbour: pelvis.spine-lat-sector", har="no", depends_unreviewed=M7,
    range=[dict(assumes="drive on the shaft: tendon turns 10.6 deg, 1.0 kN rated on a guide", volume_l=0.0156, mass_kg=0.03), dict(assumes="shaft 70 mm forward: 62 deg, 5.5 kN rated: MS20220-2 class, 3.005 in, 1680 lb", volume_l=0.0915, mass_kg=0.12)], note=UP + "C11: not designed and not placed")
row("pelvis", "spine-hubs", "Keyless clamp hub on each bend shaft, 390 to 443 N m", shape=cyl(45, 47.6), count=2, mass=0.35, src="https://uk.rs-online.com/p/locking-bushes/7542570", kind="fetch-summary", loc="neighbour: the shafts", har="no", depends_unreviewed=M7, note="Trantorque GT 25 mm, 390 N m, 45 x 47.6 mm, GBP 65.42 (RS page read by dg-008: sources/trunk-sources.md); mass is mine")
row("thorax", "spine-twist-sector", "Twist sector, 50 mm radius, on the lower piece's front at T8/9", shape=cyl(sp["sector_twist_3"]["diameter"], sp["sector_twist_3"]["length"]), mass=sp["sector_twist_3"]["mass_kg"], src=SZ + "spine/sector_twist_3/volume_l", kind="estimate", loc="axis: spine twist, T8/9", obtain="in-house", har="volume-only", depends_unreviewed=M7, note=UP + "C22: clears the ribs by 10.8 mm; left and right hit rib 9. Collar and anchors not designed. Volume is the full disc. Width follows the cables a side that stand the motor's peak pull: three with the AK80-64 or AKE90-8, two with the AK60-39; the axial room was checked for a narrower sector only",
    range=[dict(assumes=f"{c_} cable{'s' if c_ > 1 else ''} a side, {sp[f'sector_twist_{c_}']['length']} mm wide{', as first listed: stands no motor here at its peak' if c_ == 1 else ''}", volume_l=sp[f"sector_twist_{c_}"]["volume_l"], mass_kg=sp[f"sector_twist_{c_}"]["mass_kg"]) for c_ in (1, 2, 3)])

# ---------------------------------------------------------------------------------------------------- shortlists
CAT = "catalog/actuators/"
DUM = dict(u=None, why="not run yet")
HD = "https://harmonicdrive.de/fileadmin/user_upload/2014_12_ED_1019642_CSG_2UH.pdf"
DRV = "https://docs.odriverobotics.com/v/latest/hardware/pro-datasheet.html"


def motor(seg, oid, slug, name, d, l, kg, cat, n=1, har="stand-in"):
    return row(seg, slug, name, shape=cyl(d, l), count=n, mass=kg, src=CAT + cat + "#physical", kind="repo", loc="free", har=har, option_of=oid, depends_unreviewed=M7, note="catalog entry (maker page)")


def odrive(seg, oid, slug, n=1):
    return row(seg, slug, "ODrive Pro driver board with heat spreader", shape=box(64, 51, 17.5), count=n, mass=0.14, src=DRV, kind="fetch-summary", option_of=oid, depends_unreviewed=M7, note="data/drivers.yaml drv.odrive-pro: 58 V, 100 A peak; needs cooling above 20 A")


def rotor(seg, oid, slug, n=1):
    """The leg helper's rotor sensor row, copied: the AKE90-8 has none."""
    return row(seg, slug, "Rotor angle chip, magnet and board", vol=0.0015, count=n, mass=0.003, src="experiments/dg-010-sensor-set/package/sensor-allowances.yaml (branch origin/claude/project-thread-gw7nuv) (the MT6835 joint part, reused on the rotor)", kind="repo", obtain="in-house",
               option_of=oid, depends_unreviewed=M9, note="The unit has none. The ODrive's on-board chip only serves if the board sits on the rotor axis")


def mount(seg, oid, slug, key, n=1):
    m = S["mounts"][key]
    return row(seg, slug, "Mount: two 6 mm aluminium plates", shape=cyl(m["diameter"], 12), count=n, mass=m["mass_kg"], src=SZ + f"mounts/{key}/volume_l", kind="estimate", obtain="in-house", option_of=oid, depends_unreviewed=M7, note="estimate scaled from the unit's diameter (+10 mm, half solid): not a design")


def cable(seg, oid, slug, key, n=1, extra=""):
    s = sp[key]
    a = row(seg, slug + "-wheel", f"Cable stage output wheel, {s['out']['diameter']:g} mm", shape=cyl(s["out"]["diameter"], s["out"]["length"]), mass=s["out"]["mass_kg"], src=SZ + f"spine/{key}/out/volume_l", kind="estimate", obtain="in-house", option_of=oid, depends_unreviewed=M7, note="room counted as a full disc; only a sector turns under cable. " + extra)
    b = row(seg, slug + "-drum", f"Cable stage drum, {s['drum']['diameter']:g} mm, its two support bearings inside", shape=cyl(s["drum"]["diameter"], s["drum"]["length"]), count=n, mass=s["drum"]["mass_kg"], src=SZ + f"spine/{key}/drum/volume_l", kind="estimate", obtain="in-house", option_of=oid, depends_unreviewed=M7,
            note=f"{s['cables']} cables of {s['rope_mm']} mm a strand (equaliser needed), D/d {s['drum_D_over_d']}, {s['force_rated_n']} N rated on a strand, cable factor {s['factor_recurring']} recurring and {s['factor_rated']} rated before preload. At motor peak torque the pull is {s['pull_at_motor_peak_n']} N; 2 x that is {s['u_at_motor_peak']:.2f} of the break" + (f" ({s['u_before']:.2f} with the {s['cables_before']} first listed)" if s["cables"] != s["cables_before"] else ""))
    return [a, b]


def cab(key):
    q = sp[key]
    return RC.block(f"Loos 7x19 stainless {q['rope_mm']} mm", q["rope_mm"], q["breaking_load_n"], q["cables"], q["r_in"], RC.LOOS_SRC, was=dict(rope_mm=q["rope_mm"], breaking_load_n=q["breaking_load_n"], strands=q["cables_before"]))


PLAY = {"spine-fe.ake90-cable5": ("fe_ake90x1", "fe"), "spine-fe.2xake90-cable2.6": ("fe_ake90x2", "fe"), "spine-lat.ak80-64-cable4": ("lat_ak80", "lat"), "spine-lat.ake90-cable5": ("lat_ake90", "lat"),
        "spine-twist.ak60-39-cable2.8": ("twist_ak60", "twist"), "spine-twist.ak80-64-cable2": ("twist_ak80", "twist"), "spine-twist.ake90-cable1.25": ("twist_ake90", "twist"), "spine-fe.ro100-csg32": (None, "fe"), "spine-lat.ro100-csg25": (None, "lat")}


def play(oid):
    k, ax = PLAY[oid]; b = sp["play_arcmin"][ax + "_budget"]; v = sp["play_arcmin"][k] if k else 0.0
    return dict(value=v, proposed_budget=b, over=v > b, gates=False, source=("the unit's catalog backlash / stage ratio: scripts/trunk_sizes.py -> data/derived/trunk_sizes.json#spine/play_arcmin/" + k if k else "a strain wave gear has no backlash by its principle; its wind-up and hysteresis were not read") + "; budget: memo 137 C16 [design, unreviewed]")


def option(oid, name, cat, n, dt, sets, ok, miss="", lever="", note="", obtain="buy-single", fit="nobody has checked the room"):
    o = dict(id=oid, motor=dict(name=name, catalog=CAT + cat, count=n), drivetrain=dt, margins={k: dict(DUM) for k in ("envelope", "recurring_peak", "tail", "thermal", "life")}, set=sets, passes=ok, fit_state="not-placed", fit=fit, obtain=obtain, note=note, play_arcmin=play(oid))
    if miss: o.update(miss=miss, lever=lever)
    return o


def csg(seg, oid, slug, size, od, L, kg, note):
    return row(seg, slug, f"Strain wave gear unit Harmonic Drive CSG-{size}-100-2UH, cross roller output", shape=cyl(od, L), mass=kg, src=f"estimate, because the length ({L} mm) is from memory of the drawing, which no page read here gives; diameter from the maker's flange table; mass and torques {HD} (fetch-summary)", option_of=oid, obtain="unknown", depends_unreviewed=M7, note=note)


B1, B2, B3 = "spine-fe.ro100-csg32", "spine-fe.ake90-cable5", "spine-fe.2xake90-cable2.6"
fe = [option(B1, "CubeMars RO100 KV55 lite", "cubemars-ro100-kv55-lite.md", 1, dict(type="gear", ratio=100, efficiency=0.70, parts="CSG-32-100-2UH strain wave unit on the shaft; efficiency an estimate (maker gives graphs only)"),
             dict(motor=[motor("pelvis", B1, "fe-a-motor", "CubeMars RO100 KV55 lite frameless kit", 108.3, 28, 0.525, "cubemars-ro100-kv55-lite.md")],
                  drivetrain=[csg("pelvis", B1, "fe-a-reducer", 32, 138, 62, 3.2, "gear check (trunk_spine_screen.json): rated load 253 against 433 N m repeated peak = 0.58; hold x 1.25 against 281 average = 0.56; no play")],
                  driver=[odrive("pelvis", B1, "fe-a-driver")],
                  mount=[mount("pelvis", B1, "fe-a-mount", "csg32"), row("pelvis", "fe-a-housing", "Motor housing and motor-side encoder for the frameless kit", vol=sp["ro100_housing"]["volume_l"], mass=0.35, src="estimate: 5 mm aluminium wall round the 108.3 x 28 mm kit, 118 x 34 mm outside; trunk_sizes.json spine/ro100_housing", obtain="in-house", option_of=B1, depends_unreviewed=M7, note=f"volume is the housing less the kit it encloses ({sp['ro100_housing']['outside_l']:.2f} l outside less {sp['ro100_housing']['kit_l']:.2f} l), which has its own row")],
                  bearings="none needed: the unit's cross roller bearing (25 kN static) carries that end of the shaft; the far bearing is pelvis.spine-fe-bearings"), True,
             obtain="unknown", note="the only option with no play at the shaft. T_rep = T_mom for the kit (adr-0046); the stricter reading (T_rep = T_cont for a kit behind a gear) is in notes/trunk.md. No single-unit price of the gear was read"),
      option(B2, "CubeMars AKE90-8 KV35", "cubemars-ake90-8-kv35.md", 1, dict(type="cable", ratio=5.2, efficiency=0.95, cable=cab("fe_ake90x1"), parts=f"3.18 mm 7x19 steel, {sp['fe_ake90x1']['cables']} cables a strand; efficiency memo 137 C20, four idlers, worst case"),
             dict(motor=[motor("pelvis", B2, "fe-b-motor", "CubeMars AKE90-8 KV35", 107.5, 43.5, 1.4, "cubemars-ake90-8-kv35.md")], drivetrain=cable("pelvis", B2, "fe-b-stage", "fe_ake90x1", extra="212 mm across: larger than any free place in the pelvis is likely to be"),
                  driver=[odrive("pelvis", B2, "fe-b-driver"), rotor("pelvis", B2, "fe-b-rotor-encoder")], mount=[mount("pelvis", B2, "fe-b-mount", "ake90")], bearings="none needed: beyond pelvis.spine-fe-bearings (sized for a stage's pull) and the drum's own"), True,
             fit="212 mm wheel, room not checked: the trunk helper expects no fit; no number in the package measures the pelvis against it", note="ratio window 4.9 to 8.35"),
      option(B3, "CubeMars AKE90-8 KV35", "cubemars-ake90-8-kv35.md", 2, dict(type="cable", ratio=2.6, efficiency=0.95, cable=cab("fe_ake90x2"), parts=f"3.18 mm 7x19 steel, {sp['fe_ake90x2']['cables']} cables a strand, one drum a motor on a common wheel"),
             dict(motor=[motor("pelvis", B3, "fe-c-motor", "CubeMars AKE90-8 KV35", 107.5, 43.5, 1.4, "cubemars-ake90-8-kv35.md", 2)], drivetrain=cable("pelvis", B3, "fe-c-stage", "fe_ake90x2", 2),
                  driver=[odrive("pelvis", B3, "fe-c-driver", 2), rotor("pelvis", B3, "fe-c-rotor-encoder", 2)], mount=[mount("pelvis", B3, "fe-c-mount", "ake90", 2)], bearings="none needed: as option b"), True,
             note="the play falls to nothing if the two motors are wound against each other")]
L1, L2, L3 = "spine-lat.ro100-csg25", "spine-lat.ak80-64-cable4", "spine-lat.ake90-cable5"
lat = [option(L1, "CubeMars RO100 KV55 lite", "cubemars-ro100-kv55-lite.md", 1, dict(type="gear", ratio=100, efficiency=0.70, parts="CSG-25-100-2UH strain wave unit on the shaft; efficiency an estimate"),
              dict(motor=[motor("pelvis", L1, "lat-a-motor", "CubeMars RO100 KV55 lite frameless kit", 108.3, 28, 0.525, "cubemars-ro100-kv55-lite.md")],
                   drivetrain=[csg("pelvis", L1, "lat-a-reducer", 25, 107, 52, 1.5, "gear check: 179 against 204 N m repeated peak = 0.88; hold x 1.25 against 140 average = 0.60; no play")], driver=[odrive("pelvis", L1, "lat-a-driver")],
                   mount=[mount("pelvis", L1, "lat-a-mount", "csg25"), row("pelvis", "lat-a-housing", "Motor housing and motor-side encoder for the frameless kit", vol=sp["ro100_housing"]["volume_l"], mass=0.35, src="estimate: 5 mm aluminium wall round the 108.3 x 28 mm kit, 118 x 34 mm outside; trunk_sizes.json spine/ro100_housing", obtain="in-house", option_of=L1, depends_unreviewed=M7, note=f"volume is the housing less the kit it encloses ({sp['ro100_housing']['outside_l']:.2f} l outside less {sp['ro100_housing']['kit_l']:.2f} l), which has its own row")],
                   bearings="none needed: the unit's cross roller bearing (15.1 kN static) carries that end; the far bearing is pelvis.spine-lat-bearings"), True, obtain="unknown", note="a RO80 lite kit (0.265 kg) also passes under adr-0046, at ratios 92 to 160"),
       option(L2, "CubeMars AK80-64 KV80", "cubemars-ak80-64-kv80.md", 1, dict(type="cable", ratio=4.2, efficiency=0.95, cable=cab("lat_ak80"), parts=f"3.18 mm 7x19 steel, {sp['lat_ak80']['cables']} cables a strand"),
              dict(motor=[motor("pelvis", L2, "lat-b-motor", "CubeMars AK80-64 KV80, driver built in", 98, 61.9, 0.85, "cubemars-ak80-64-kv80.md")], drivetrain=cable("pelvis", L2, "lat-b-stage", "lat_ak80"),
                   driver="none needed: built in (but the CubeMars boards read stop at 52 V: a full 13S pack is over)", mount=[mount("pelvis", L2, "lat-b-mount", "ak80")], bearings="none needed: beyond pelvis.spine-lat-bearings and the drum's own"), True,
              note="lightest geared unit but one (AK60-39 V3 needs 8 to 9.75:1)"),
       option(L3, "CubeMars AKE90-8 KV35", "cubemars-ake90-8-kv35.md", 1, dict(type="cable", ratio=5.0, efficiency=0.95, cable=cab("lat_ake90"), parts=f"3.18 mm 7x19 steel, {sp['lat_ake90']['cables']} cables a strand"),
              dict(motor=[motor("pelvis", L3, "lat-c-motor", "CubeMars AKE90-8 KV35", 107.5, 43.5, 1.4, "cubemars-ake90-8-kv35.md")], drivetrain=cable("pelvis", L3, "lat-c-stage", "lat_ake90"),
                   driver=[odrive("pelvis", L3, "lat-c-driver"), rotor("pelvis", L3, "lat-c-rotor-encoder")], mount=[mount("pelvis", L3, "lat-c-mount", "ake90")], bearings="none needed: as option b"), True, fit="204 mm wheel, room not checked: the trunk helper expects no fit; no number in the package measures the pelvis against it", note="passes from 3.45:1; 5:1 is what brings the motor's play to 1.8 of the 1.9 arcmin budget, and makes the wheel 204 mm")]
SECT = "; the twist sector (thorax.spine-twist-sector) is common to all three options and not in this set"
T1, T2, T3 = "spine-twist.ak60-39-cable2.8", "spine-twist.ak80-64-cable2", "spine-twist.ake90-cable1.25"
tw = [option(T1, "CubeMars AK60-39 V3.0 KV80", "cubemars-ak60-39-v3-kv80.md", 1, dict(type="cable", ratio=2.7778, efficiency=0.72, cable=cab("twist_ak60"), parts=f"{sp['twist_ak60']['cables']} cables of 2.38 mm 7x19 steel a side, a conduit each, 90 deg of bend, worst case (memo 137 C20); 18 mm drum on the 50 mm sector" + SECT),
             dict(motor=[motor("thorax", T1, "twist-a-motor", "CubeMars AK60-39 V3.0 KV80, driver built in", 79, 67, 0.75, "cubemars-ak60-39-v3-kv80.md")], drivetrain=[row("thorax", "twist-a-drum", "Drum, 40 mm across", shape=cyl(40, sp["twist_ak60"]["drum"]["length"]), mass=sp["twist_ak60"]["drum"]["mass_kg"], src=SZ + "spine/twist_ak60/drum/volume_l", kind="estimate", obtain="in-house", option_of=T1, depends_unreviewed=M7), row("thorax", "twist-a-conduit", f"{2 * sp['twist_ak60']['cables']} conduits with 2.38 mm cable, 200 mm", shape=box(200, 12, 6 * sp["twist_ak60"]["cables"]), mass=0.05 * sp["twist_ak60"]["cables"], src="estimate: 6 mm conduit; memo 137's longest run is 434 mm at 90 deg of bend", option_of=T1, depends_unreviewed=M7)],
                  driver="none needed: built in (52 V limit on the two CubeMars manuals read)", mount=[mount("thorax", T1, "twist-a-mount", "ak60")], bearings="none needed: the twist joint's own 6905 pair (dg-007)"), True, note="about 60 % of the mass of today's stand-in"),
      option(T2, "CubeMars AK80-64 KV80", "cubemars-ak80-64-kv80.md", 1, dict(type="cable", ratio=2.0, efficiency=0.72, cable=cab("twist_ak80"), parts=f"{sp['twist_ak80']['cables']} cables a side as above, 25 mm drum" + SECT),
             dict(motor=[motor("thorax", T2, "twist-b-motor", "CubeMars AK80-64 KV80, driver built in", 98, 61.9, 0.85, "cubemars-ak80-64-kv80.md")], drivetrain=[row("thorax", "twist-b-drum", "Drum, 54 mm across, and conduits", shape=cyl(54, sp["twist_ak80"]["drum"]["length"] + 6 * sp["twist_ak80"]["cables"]), mass=round(sp["twist_ak80"]["drum"]["mass_kg"] + 0.05 * sp["twist_ak80"]["cables"], 3), src="estimate: trunk_sizes.json spine/twist_ak80/drum plus 0.05 kg of conduits a cable pair", obtain="in-house", option_of=T2, depends_unreviewed=M7)],
                  driver="none needed: built in (as option a)", mount=[mount("thorax", T2, "twist-b-mount", "ak80")], bearings="none needed: as option a"), True),
      option(T3, "CubeMars AKE90-8 KV35", "cubemars-ake90-8-kv35.md", 1, dict(type="cable", ratio=1.25, efficiency=0.72, cable=cab("twist_ake90"), parts=f"{sp['twist_ake90']['cables']} cables a side as above, 40 mm drum" + SECT),
             dict(motor=[motor("thorax", T3, "twist-c-motor", "CubeMars AKE90-8 KV35", 107.5, 43.5, 1.4, "cubemars-ake90-8-kv35.md")], drivetrain=[row("thorax", "twist-c-drum", "Drum, 84 mm across, and conduits", shape=cyl(84, sp["twist_ake90"]["drum"]["length"] + 2 * sp["twist_ake90"]["cables"]), mass=round(sp["twist_ake90"]["drum"]["mass_kg"] + 0.05 * sp["twist_ake90"]["cables"], 3), src="estimate: trunk_sizes.json spine/twist_ake90/drum plus 0.05 kg of conduits a cable pair", obtain="in-house", option_of=T3, depends_unreviewed=M7)],
                  driver=[odrive("thorax", T3, "twist-c-driver"), rotor("thorax", T3, "twist-c-rotor-encoder")], mount=[mount("thorax", T3, "twist-c-mount", "ake90")], bearings="none needed: as option a"), True, note="the one twist option whose driver takes a full 13S pack; 43.5 mm long")]


def dump(p, d, head): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(head + yaml.safe_dump(d, sort_keys=False, width=220, allow_unicode=True))


def main():
    H = "# Written by scripts/trunk_rows.py; do not edit. dg-012, trunk helper.\n"
    for s, rs in ROWS.items(): dump(PKG / f"data/components/trunk-{s[4:]}.yaml", rs, H)
    for stem, joint, key, opts in (("trunk-spine-fe", "spine forward-back shaft", "jnt.spine.fe", fe), ("trunk-spine-lat", "spine side-bend shaft", "jnt.spine.lat", lat), ("trunk-spine-twist", "spine twist, T8/9", "jnt.spine.twist", tw)):
        d = dict(joint=key, segment_hosts=["seg.thorax"] if key.endswith("twist") else ["seg.pelvis"],
                 load_basis=dict(record="decisions/0049-spine-load-basis.md (accepted); shaft mapping: memo 137, draft 0057 (proposed, unreviewed, origin/claude/project-thread-he1d85)", rows=f"data/load_basis/trunk.yaml#{key}",
                                 note=f"{joint}. 1.4 m/s only (0050). Demand is memo 137's rated torque / 1.5; margins.py puts the 1.5 back, once. depends_unreviewed: [memo137]"), depends_unreviewed=M7, concept="", options=opts)
        p = PKG / f"data/shortlists/{stem}.yaml"
        dump(p, d, H)
        subprocess.run([sys.executable, str(PKG / "scripts/margins.py"), "--only", stem], check=True)
        subprocess.run([sys.executable, str(PKG / "scripts/r1_cable_strength.py"), "--only", stem], check=True)
        CSJ = json.loads((PKG / "data/derived/cable_strength.json").read_text())["options"]
        res = json.loads((PKG / f"data/derived/margins/{stem}.json").read_text())
        for o in opts:
            r = res[o["id"]]
            for k in o["margins"]:
                o["margins"][k] = dict(u=r[k]["u"], script="scripts/margins.py", derived=f"data/derived/margins/{stem}.json#{o['id']}/{k}/u") if r[k].get("u") is not None else dict(u=None, why=r[k]["why"])
            if o["id"] in CSJ: o["margins"]["cable_strength_at_motor_peak"] = dict(u=CSJ[o["id"]]["u"], script="scripts/r1_cable_strength.py", derived=f"data/derived/cable_strength.json#options/{o['id']}/u")
            us = [q["u"] for q in o["margins"].values() if q.get("u") is not None]
            o["voltage_sensitivity"], t = MG.reported_voltage(o["id"]); pl = o["play_arcmin"]
            t = (f"Rope: {CSJ[o['id']]['strands']} cables a strand stand the unit's {CSJ[o['id']]['tension_n']/1000:.1f} kN peak pull at {CSJ[o['id']]['u']:.2f}" + (f" ({CSJ[o['id']]['before']['strands']} first listed: {CSJ[o['id']]['before']['u']:.2f})" if CSJ[o['id']]['before']['strands'] != CSJ[o['id']]['strands'] else "") + ". " if o["id"] in CSJ else "") \
                + f"Play at the shaft {pl['value']} arcmin, {'OVER' if pl['over'] else 'inside'} memo 137's proposed {pl['proposed_budget']} (unreviewed, so it does not gate). " + t
            o["note"] = (o["note"].rstrip() + ("" if o["note"].rstrip()[-1:] in ("", ".") else ".") + " " + t).strip()
            if o["passes"] != (max(us) <= 1): raise SystemExit(f"{o['id']}: typed passes {o['passes']} but worst u {max(us)}")
        dump(p, d, H)
    # what Harmonia does not carry
    tot = {}
    for s, rs in ROWS.items():
        for flag in ("no", "volume-only"):
            sel = [r for r in rs if r["in_harmonia"] == flag and not r.get("option_of")]
            tot.setdefault(s, {})[flag] = dict(rows=len(sel), mass_kg=round(sum(r["count"] * r["mass_kg"] for r in sel if not r.get("case")), 3), volume_l=round(sum(r["count"] * vol(r) for r in sel if not r.get("case")), 3), ids=[r["id"] for r in sel])
    for key, opts in (("fe", fe), ("lat", lat), ("twist", tw)):
        for o in opts:
            ids = [i for v in o["set"].values() if isinstance(v, list) for i in v]
            sel = [r for rs in ROWS.values() for r in rs if r["id"] in ids]
            tot.setdefault("options", {})[o["id"]] = dict(volume_l=round(sum(r["count"] * vol(r) for r in sel), 3), mass_kg=round(sum(r["count"] * r["mass_kg"] for r in sel), 3))
    (PKG / "data/derived/trunk_totals.json").write_text(json.dumps(tot, indent=1, sort_keys=True) + "\n")
    print(json.dumps(tot, indent=None))


def vol(r):
    sys.path.insert(0, str(PKG / "scripts")); import score
    return score.volume_l(r) or 0.0


if __name__ == "__main__":
    main()
