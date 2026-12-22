"""dg-012, helper build: writes harmonia-rows.proposed.yaml, rows in Harmonia's own tenant format. PROPOSED: nothing under bodyplan/ is touched.
Run from the repo root: python experiments/dg-012-component-list/package/scripts/build_harmonia_rows.py"""
import json
import math
import re

import yaml

import build_common as b

SELF = "experiments/dg-012-component-list/package/data/components/"
# which Harmonia subject each shortlist file's options would sit under, and the segments that subject involves
SUBJECT = {
    "arm-elbow-screw.yaml": ("jnt.elbow", ["seg.upper_arm", "seg.forearm"]),
    "arm-neck.yaml": ("jnt.cervicothoracic", ["seg.thorax", "seg.head_neck"]),
    "arm-shoulder-pitch-chest-bowden.yaml": ("jnt.shoulder", ["seg.thorax", "seg.upper_arm"]),
    "arm-shoulder-pitch-direct.yaml": ("jnt.shoulder", ["seg.thorax", "seg.upper_arm"]),
    "arm-shoulder-roll-chest-bowden.yaml": ("jnt.shoulder", ["seg.thorax", "seg.upper_arm"]),
    "arm-shoulder-roll-screw.yaml": ("jnt.shoulder", ["seg.thorax", "seg.upper_arm"]),
    "arm-shoulder-yaw.yaml": ("jnt.shoulder", ["seg.thorax", "seg.upper_arm"]),
    "leg-ankle.yaml": ("jnt.ankle", ["seg.shank", "seg.foot"]),
    "leg-hip-axis1.yaml": ("jnt.hip", ["seg.pelvis", "seg.thigh"]),
    "leg-hip-axis2.yaml": ("jnt.hip", ["seg.pelvis", "seg.thigh"]),
    "leg-hip-rotation.yaml": ("jnt.hip", ["seg.pelvis", "seg.thigh"]),
    "leg-knee.yaml": ("jnt.knee", ["seg.thigh", "seg.shank"]),
    "trunk-spine-fe.yaml": ("sys.spine", ["seg.pelvis"]),
    "trunk-spine-lat.yaml": ("sys.spine", ["seg.pelvis"]),
    "trunk-spine-twist.yaml": ("sys.spine", ["seg.thorax"]),
}
CASE_SUBJECT = {"battery": "sys.battery", "compute": "sys.compute", "neck": "jnt.cervicothoracic"}
# Rows Harmonia does not carry by name, but whose room or mass is already inside another row: left out, with the reason.
NO_ROOM = {"abdomen.spine-tendons": "runs inside the spine column's 10 mm route allowance, which is already counted: mass only"}

# Existing Harmonia tenants against the rows that now stand for them. (file, split id or segment, tenant id): [(choice, [row ids])].
# A name ending in * takes every row that starts with it. Rows that do not exist (yet) are reported, not guessed.
A, S = "allowances.yaml", "splits/"
HIP = ["sp.hip.two-ake90-turned", "sp.hip.two-ake90-turned-ake90-rotation"]
SPINE = ["pelvis.spine-fe-shaft", "pelvis.spine-fe-sector", "pelvis.spine-fe-bearings", "pelvis.spine-lat-shaft", "pelvis.spine-lat-sector",
         "pelvis.spine-lat-bearings", "pelvis.spine-lat-guides", "pelvis.spine-hubs", "thorax.spine-twist-sector", "abdomen.spine-tendons"]
SCREW_K = ["screw", "nut", "rod-end", "screw-bearings"]
SCREW_A = ["screw", "nut", "rod", "guide", "rod-ends", "screw-bearings"]


def tenant_map():
    m = [
        (A, "seg.thorax", "harness", [("", ["thorax.harness"])]),
        (A, "seg.thorax", "comms-imu", [("", ["thorax.comms-hub", "thorax.imu"])]),
        (A, "seg.thorax", "frame", [("", ["thorax.frame"])]),
        (A, "seg.thorax", "back-fall-zone", [("", ["thorax.back-fall-zone"])]),
        (A, "seg.thorax", "catch-rig-hardpoint", [("", ["thorax.catch-rig-hardpoint"])]),
        (A, "seg.abdomen", "waist-link", [("", ["abdomen.struct-waist-link"])]),
        (A, "seg.abdomen", "harness", [("", ["abdomen.harness"])]),
        (A, "seg.abdomen", "power-distribution", [("", ["abdomen.contactor", "abdomen.estop-relay", "abdomen.fuses", "abdomen.dcdc-24v", "abdomen.brake-resistor"])]),
        (A, "seg.pelvis", "torque-box", [("", ["pelvis.struct-frame"])]),
        (A, "seg.pelvis", "fall-zones", [("", ["pelvis.fall-zones-buttock", "pelvis.fall-zones-hip"])]),
        (A, "seg.pelvis", "harness", [("", ["pelvis.harness"])]),
        (A, "seg.pelvis", "comms-imu", [("", ["pelvis.comms-hub", "pelvis.imu"])]),
        (A, "seg.thigh", "knee-fall-zone", [("", ["thigh.knee-fall-absorber"])]),
        (S + "sys.battery.yaml", "sp.battery.abdomen", "battery-pack", [("700 Wh", ["abdomen.battery-700"])]),
        (S + "sys.battery.yaml", "sp.battery.thorax", "battery-pack", [("700 Wh", ["abdomen.battery-700"])]),
        (S + "sys.compute.yaml", "sp.compute.carrier-thorax", "compute", [("", ["thorax.compute-module"])]),
        (S + "sys.compute.yaml", "sp.compute.carrier-thorax", "cooling", [("", ["thorax.compute-cooling"])]),
        (S + "sys.compute.yaml", "sp.compute.devkit-thorax", "devkit", [("", ["thorax.compute-devkit"])]),
        (S + "jnt.shoulder.yaml", "sp.shoulder.chest-bowden", "fall-sweep", [("upper value", ["thorax.clavicle-fall-sweep"])]),
        (S + "jnt.shoulder.yaml", "sp.shoulder.chest-bowden", "pitch-unit", [("AK10-9 V3", ["thorax.pitch.ak10v3-bowden.motor"])]),
        (S + "jnt.shoulder.yaml", "sp.shoulder.chest-bowden", "roll-unit", [("AKE90-8", ["thorax.roll.ake90-bowden.motor"]), ("AK60-39", ["thorax.roll.ak60-39-bowden.motor"])]),
        (S + "jnt.shoulder.yaml", "sp.shoulder.chest-bowden", "yaw-unit", [("RI30 whole set without its board", ["upper_arm.yaw.ri30-gp32." + k for k in ("motor", "reducer", "brake", "mount", "bearings")])]),
        (S + "jnt.elbow.yaml", "sp.elbow.upper-arm-room", "elbow-drive", [(o, [f"upper_arm.elbow.{o}.*"]) for o in ("ri30-screw", "k044050-screw", "eci30-gp32s")]),
        (S + "jnt.knee.yaml", "sp.knee.ri85-screw-crank", "knee-motor", [("4 mm lead", ["thigh.knee.motor", "thigh.knee.housing"]), ("5 mm lead", ["thigh.kneel5.motor", "thigh.kneel5.housing"])]),
        (S + "jnt.knee.yaml", "sp.knee.ri85-screw-crank", "knee-screw", [("4 mm lead", ["thigh.knee." + k for k in SCREW_K] + ["shank.knee.crank"]), ("5 mm lead", ["thigh.kneel5." + k for k in SCREW_K] + ["shank.kneel5.crank"])]),
        (S + "jnt.knee.yaml", "sp.knee.ake90-rod", "knee-rod", [("", ["thigh.kneerod.linkage", "thigh.kneerod.rod-ends"])]),
        (S + "jnt.cervicothoracic.yaml", "sp.cervicothoracic.three-units-thorax", "neck-unit", [("AK45-36", ["thorax.neck.ak45-36.motor"]), ("AKE60-8", ["thorax.neck.ake60.motor"]), ("AK60-6", ["thorax.neck.ak60-6.motor"])]),
    ]
    for n in (3, 4):
        sp = f"sp.ankle.ro60-stack-{n}"
        m += [(S + "jnt.ankle.yaml", sp, "ankle-motor", [("", [f"shank.ankle{n}.motor", f"shank.ankle{n}.housing"])]),
              (S + "jnt.ankle.yaml", sp, "ankle-screw", [("", [f"shank.ankle{n}.{k}" for k in SCREW_A])])]
    for sp in HIP:
        m += [(S + "jnt.hip.yaml", sp, "cable-stages", [("one unit a side", ["pelvis.hip1." + k for k in ("drum", "wheel", "rope", "drum-bearing")])]),
              (S + "jnt.hip.yaml", sp, "joint-spheres", [("room only; bearings are listed apart", ["pelvis.hip-joint-room"])])]
    m += [(S + "jnt.hip.yaml", HIP[0], "rotation-unit", [("AK10-9 V3 with its 6:1 stage and mount", ["thigh.hiprotak10.*"])]),
          (S + "jnt.hip.yaml", HIP[1], "rotation-unit", [("AKE90-8 with its 3:1 stage, mount and board", ["thigh.hiprot.*"])]),
          (S + "sys.spine.yaml", "sp.spine.all-pelvis", "spine-drivetrain", [("shafts, sectors, bearings, guides, hubs, tendons", SPINE)]),
          (S + "sys.spine.yaml", "sp.spine.all-pelvis", "spine-actuator",
           [(o, [p + "*"]) for o, p in (("forward-back a, strain wave", "pelvis.fe-a-"), ("forward-back b, one AKE90-8", "pelvis.fe-b-"), ("forward-back c, two AKE90-8", "pelvis.fe-c-"),
                                       ("side a, strain wave", "pelvis.lat-a-"), ("side b, AK80-64", "pelvis.lat-b-"), ("side c, AKE90-8", "pelvis.lat-c-"),
                                       ("twist a, AK60-39", "thorax.twist-a-"), ("twist b, AK80-64", "thorax.twist-b-"), ("twist c, AKE90-8", "thorax.twist-c-"))])]
    return m


def slug(s):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", str(s).lower())).strip("-")


def tenant(r, drop=""):
    """One component row as a Harmonia tenant. `drop`: the id prefix the tenant id does not repeat."""
    t = {"id": slug(r["id"][len(drop):] if drop and r["id"].startswith(drop) else r["id"].split(".", 1)[1]), "name": r["part"]}
    s, k = r.get("shape") or {}, (r.get("shape") or {}).get("type")
    if r["id"] in NO_ROOM: t["volume_l"] = 0.0
    elif k == "cylinder": t["primitive"] = {"type": "cylinder", "diameter": s["diameter"], "length": s["length"]}
    elif k == "tube": t["primitive"] = {"type": "cylinder", "diameter": s["od"], "length": s["length"]}
    elif k == "ring": t["primitive"] = {"type": "cylinder", "diameter": s["od"], "length": s["width"]}
    elif k == "box": t["primitive"] = {"type": "box", "half": [round(v / 2, 4) for v in s["size"]]}
    else: t["volume_l"] = r["volume_l"]
    if b.count(r) != 1: t["count"] = b.count(r)
    t["mass_kg"] = r.get("mass_kg") or 0.0
    # known: the size is a catalogue entry's or Joe's decision; everything else stays an estimate
    t["confidence"] = "known" if r["status"] == "settled" or str(r.get("source", "")).startswith("catalog/") else "estimate"
    t["source"] = f"dg-012 row {r['id']} ({r['_file']}; {r['source_kind']})" + (f"; {NO_ROOM[r['id']]}" if r["id"] in NO_ROOM else "")
    if b.group(r) == b.SHOULDER: t["zone"] = "shoulder"
    return t


def tenant_l(t, clearance=0.0):
    """Litres of one tenant times its count; with a clearance, the way Harmonia's level 0 grows a primitive (volume rows already include it)."""
    n, p = t.get("count", 1), t.get("primitive")
    if not p: return t["volume_l"] * n * t.get("inside_fraction", 1)
    if p["type"] == "box": v = math.prod(2 * h + 2 * clearance for h in p["half"])
    else: v = math.pi * (p["diameter"] / 2 + clearance) ** 2 * (p["length"] + 2 * clearance)
    return v * n * t.get("inside_fraction", 1) / 1e6


def split(sid, subject, summary, source, segs, rows, drop=None):
    hosts = {s: [] for s in segs}
    for r in rows:
        hosts.setdefault(r["segment"], []).append(tenant(r, (drop or {}).get(r["id"], "")))
    return dict(subject=subject, id=sid, status="proposed", summary=summary, source=source, hosts=hosts)


def main():
    rows = b.load_rows()
    by_id = {r["id"]: r for r in rows}
    dropped = {d: (k, why) for k, d, why in b.DOUBLE_COUNTED if k in by_id and d in by_id}
    segs = [s for s, _ in b.ORDER if s != b.SHOULDER]

    allow, left_out = {s: [] for s in segs}, []
    for r in rows:
        if not b.is_common(r) or r["in_harmonia"] not in ("no", "volume-only"): continue
        if r["id"] in dropped: left_out.append({"row": r["id"], "why": f"counted twice: {dropped[r['id']][1]} ({dropped[r['id']][0]})"})
        elif not b.has_size(r): left_out.append({"row": r["id"], "why": f"no size: {r.get('blocker')}"})
        else: allow[r["segment"]].append(tenant(r))

    splits = []
    for f, d, o in b.load_options():
        subject, hosts = SUBJECT.get(f, (None, d["segment_hosts"]))
        if subject is None: subject = ".".join(str(d["joint"]).split(".")[:2])
        own = [r for r in rows if r.get("option_of") == o["id"]]
        pre = {r["id"]: r["id"][:r["id"].rfind(".") + 1] for r in own}
        verdict = ("loads pass" if o["passes"] else f"loads do not pass: {o.get('miss')}") + "; room: " + b.room(o)
        splits.append(split(f"sp.{subject.split('.')[1]}.{slug(o['id'])}", subject, f"{d['joint']}: {o['motor'].get('count', 1)} x {o['motor']['name']}, {o['drivetrain']['type']} drive; {verdict}",
                            f"dg-012 data/shortlists/{f}#{o['id']}", hosts, own, pre))
    cases = {}
    for r in rows:
        if not r.get("option_of"):
            for c in r.get("case") or []: cases.setdefault(c, []).append(r)
    for c in sorted(cases):
        subject = CASE_SUBJECT.get(c.split("-")[0], "sys." + c.split("-")[0])
        own = [r for r in cases[c] if b.has_size(r)]
        extra = " Belly shown; the chest can host the same pack." if subject == "sys.battery" else ""
        if own: splits.append(split(f"sp.{subject.split('.')[1]}.{slug(c)}", subject, f"The parts that exist only in the case {c}.{extra}", f"dg-012 rows with case {c}", [], own))

    changes, missing = [], []
    for file, where, tid, choices in tenant_map():
        doc = yaml.safe_load((b.REPO / "bodyplan" / file).read_text())
        if file == A: found = [(where, t) for t in doc["segments"][where] if t["id"] == tid]
        else: found = [(seg, t) for sp in doc["splits"] if sp["id"] == where for seg, ts in sp["hosts"].items() for t in ts if t["id"] == tid]
        if not found: raise SystemExit(f"Harmonia tenant not found: {file} {where} {tid}")
        seg, t = found[0]
        old = (tenant_l(t), t["mass_kg"] * t.get("count", 1) * t.get("inside_fraction", 1))
        one = tid == "spine-actuator"  # Harmonia counts three stand-ins; compare one axis with one
        if one: old = (old[0] / t["count"], old[1] / t["count"])
        for choice, names in choices:
            got = [r for r in rows for n in names if r["id"] == n or (n.endswith("*") and r["id"].startswith(n[:-1]))]
            if not got: missing.append({"tenant": f"bodyplan/{file}#{where}/{tid}", "waits_for": names}); continue
            got = [r for r in got if b.has_size(r)]
            new = (sum(0 if r["id"] in NO_ROOM else b.litres(r) for r in got), sum(map(b.kilos, got)))
            if all(abs(n - v) <= 0.005 for n, v in zip(new, old)): continue
            c = {"tenant": f"bodyplan/{file}#{where}/{tid}", "segment": seg}
            if one: c["per"] = "axis"
            if choice: c["choice"] = choice
            c.update(old={"volume_l": round(old[0], 4), "mass_kg": round(old[1], 4)}, new={"volume_l": round(new[0], 4), "mass_kg": round(new[1], 4)}, source_rows=[r["id"] for r in got])
            other = sorted({r["segment"] for r in got} - {seg})
            if other: c["note"] = "some of the new rows sit in " + ", ".join(other)
            changes.append(c)

    head = """# PROPOSED ONLY. Generated by scripts/build_harmonia_rows.py from data/; do not edit. Nothing under bodyplan/ was changed.
# Tenant rows are in the format of bodyplan/allowances.yaml and bodyplan/splits/*.yaml (count is per side in a limb segment, both sides in the trunk).
# Volumes are bare parts, summed over the whole count in `changes`. Harmonia adds 5 mm all round every row that has a primitive, so small parts count for far more
# there than here: lump the small ones before copying them in.
# Before copying: (1) an allowance that itemises a lump Harmonia already carries (see `changes`) replaces that lump, it does not sit beside it;
# (2) Harmonia picks one split per subject. The hip (axis 1, axis 2, rotation), shoulder (pitch, roll, yaw) and spine (forward-back, side, twist) splits
# here are one axis each and must be combined first; (3) the spine column and the shoulder's fall sweep stay as they are in the existing splits.
"""
    out = dict(schema="dg-012-harmonia-proposal/1", status="proposed", allowances={"segments": {s: allow[s] for s in segs if allow[s]}}, splits=splits, changes=changes,
               waiting=missing, left_out=left_out)

    class D(yaml.SafeDumper):
        def ignore_aliases(self, data): return True

        def increase_indent(self, flow=False, indentless=False): return super().increase_indent(flow, False)

    class Flow(dict): pass
    D.add_representer(Flow, lambda d, v: d.represent_mapping("tag:yaml.org,2002:map", v.items(), flow_style=True))
    for ts in list(out["allowances"]["segments"].values()) + [t for s in splits for t in s["hosts"].values()]:
        ts[:] = [Flow(t) for t in ts]
    for c in changes: c["old"], c["new"] = Flow(c["old"]), Flow(c["new"])
    (b.PKG / "harmonia-rows.proposed.yaml").write_text(head + yaml.dump(out, Dumper=D, sort_keys=False, width=10000, allow_unicode=True))

    lv = json.loads((b.REPO / "bodyplan/derived/level0.json").read_text())
    clear = lv["policy"]["clearance_mm"]
    print(f"harmonia-rows.proposed.yaml: {sum(map(len, allow.values()))} allowance rows, {len(splits)} splits, {len(changes)} changes, {len(missing)} waiting, {len(left_out)} left out")
    print(f"(a) allowances against the inner volume ({lv['policy']['shell']} shell, usable_l of level0.json); 'grown' adds Harmonia's {clear:g} mm round each primitive")
    for s in segs:
        u = lv["segments"][s]["usable_l"]
        v, g = sum(map(tenant_l, allow[s])), sum(tenant_l(t, clear) for t in allow[s])
        print(f"  {s:14s} {v:7.3f} l ({100 * v / u:4.1f} %)   grown {g:7.3f} l ({100 * g / u:4.1f} %)   of {u:7.3f} l")


if __name__ == "__main__":
    main()
