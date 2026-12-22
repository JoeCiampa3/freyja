"""dg-012, helper build: what each open answer is worth. Writes data/derived/build_decision_value.json and decision-value.md.
Run after score.py, from the repo root: python experiments/dg-012-component-list/package/scripts/build_decisions.py
A case is a set of rows with litres and kilograms per host segment; a decision's spread is the largest case less the smallest, for the whole
body and per segment. Limb segments are counted twice (both sides), so that every decision is on the same footing."""
import json
import re

import yaml

import build_common as b


def add(*maps):
    out = {}
    for m in maps:
        for k, (l, g) in m.items():
            a = out.get(k, (0.0, 0.0))
            out[k] = (a[0] + l, a[1] + g)
    return out


def sides(seg):
    return 2 if seg in b.BILATERAL else 1


def of(rows):
    return add(*[{r["segment"]: (b.litres(r) * sides(r["segment"]), b.kilos(r) * sides(r["segment"]))} for r in rows]) if rows else {}


def total(m):
    return sum(v[0] for v in m.values()), sum(v[1] for v in m.values())


def spread(cases):
    segs = sorted({s for c in cases.values() for s in c})
    per = {}
    for s in segs:
        ls, gs = [c.get(s, (0, 0))[0] for c in cases.values()], [c.get(s, (0, 0))[1] for c in cases.values()]
        per[s] = dict(litres=round(max(ls) - min(ls), 3), kg=round(max(gs) - min(gs), 3))
    t = [total(c) for c in cases.values()]
    if not t: return dict(litres=0.0, kg=0.0, segments={})
    return dict(litres=round(max(x[0] for x in t) - min(x[0] for x in t), 3), kg=round(max(x[1] for x in t) - min(x[1] for x in t), 3), segments=per)


class Book:
    def __init__(self):
        self.rows = b.load_rows()
        self.by = {r["id"]: r for r in self.rows}
        self.opts = b.load_options()
        self.score = b.load_score()
        self.out = []

    def option_rows(self, oid):
        return [r for r in self.rows if r.get("option_of") == oid]

    def file_options(self, stem):
        return [o for f, _, o in self.opts if f == stem + ".yaml"]

    def option_case(self, o):
        """The option's own rows per segment; the check ties them to the scorer's whole set."""
        own = self.option_rows(o["id"])
        extra = [self.by[i] for v in o["set"].values() if isinstance(v, list) for i in v if self.by[i].get("option_of") != o["id"]]
        s = self.score[o["id"]]
        assert abs(sum(map(b.litres, own + extra)) - s["set_volume_l"]) < 2e-3 and abs(sum(map(b.kilos, own + extra)) - s["set_mass_kg"]) < 2e-3, o["id"]
        return of(own)

    def with_case(self, *labels):
        return [r for r in self.rows if not r.get("option_of") and set(labels) & set(r.get("case") or [])]

    def decide(self, key, name, cases, passing, rows, blocked, removes, note=""):
        """cases {label: per-segment map}; passing: the labels that are live (None: all); rows: ids that appear or change."""
        live = cases if passing is None else {k: v for k, v in cases.items() if k in passing}
        sp, sl = spread(cases), spread(live)
        trunk = sum(sp["segments"].get(s, {}).get("litres", 0) for s in ("seg.thorax", "seg.pelvis"))
        self.out.append(dict(key=key, decision=name, chest_pelvis_litres=round(trunk, 3), spread=sp, spread_live_cases_only=sl, live_cases=sorted(live),
                             cases={k: dict(litres=round(total(v)[0], 3), kg=round(total(v)[1], 3), segments={s: [round(x, 3) for x in t] for s, t in sorted(v.items())}) for k, v in cases.items()},
                             rows_that_appear_or_change=len(set(rows)), row_ids=sorted(set(rows)), blocked_rows=[i for i in blocked if i in self.by],
                             answer_removes=removes, note=note))


def driver_votes(k):
    """Which driver boards and options hang on the pack's full voltage: 54.6 V at 13 cells, 50.4 V at 12."""
    drv = yaml.safe_load((b.PKG / "data/drivers.yaml").read_text())
    boards = {d["id"]: d for d in drv["drivers"]}
    alias = {"ODrive Pro": "drv.odrive-pro", "SOLO PICO": "drv.solo-pico", "EPOS4 Module 50/5": "drv.maxon-epos4-50-5"}
    inside, marginal, fine, other, rows, on24 = [], [], [], [], [], []  # on24: the AK45-36, a 24 V unit fed through a converter
    for _, _, o in k.opts:
        d = o["set"].get("driver")
        if isinstance(d, str):
            (on24 if "AK45-36" in o["motor"]["name"] else inside if re.search(r"inside|built in", d) else other).append(o["id"])
            continue
        for i in d:
            m = [v for a, v in alias.items() if a in k.by[i]["part"]]
            if not m: continue  # the rotor-encoder rows the leg lists under driver
            rows.append(i)
            (fine if boards[m[0]]["ok_13s"] is True else marginal).append(o["id"])
    # boards a full pack can feed at each cell count, by the maker's upper supply limit (the marginal one has 56 V absolute, 50 V nominal)
    cat = {n: sorted(i for i, d in boards.items() if (d["supply_v"] or [0, 0])[1] >= v) for n, v in (("13S", 54.6), ("12S", 50.4))}
    return dict(options_board_inside_unit=inside, options_marginal_board=marginal, options_24v_unit=on24, options_13s_board=fine, unclassified=other, driver_rows=rows,
                boards_in_catalogue=len(boards), boards_ok_by_cells=cat, boards=boards, alias=alias)


def main():
    k = Book()
    R = k.by
    ids = lambda rs: [r["id"] for r in rs]
    live = lambda os: {o["id"] for o in os if b.usable(o)}

    # 1 neck
    os = k.file_options("arm-neck")
    rigid = [r for r in k.rows if "neck-rigid" in (r.get("case") or [])]
    cases = {"neck rigid": of(rigid), **{o["id"]: k.option_case(o) for o in os}}
    k.decide("neck", "Does the neck move in v1", cases, {"neck rigid"} | live(os), ids(rigid) + [i for o in os for i in ids(k.option_rows(o["id"]))],
             ["head_neck.mass-dummy", "head_neck.neck-encoders", "head_neck.sensor-reader", "thorax.harness"],
             "Rigid takes the three neck motors, their cables, mounts and boards out of the chest, and with them three options nobody has a load or a concept for.")

    # 2 battery: each run time in each of its arrangements
    cases, rs = {}, []
    for c in ("battery-470", "battery-700", "battery-940"):
        for r in k.with_case(c):
            rs.append(r["id"])
            for a, l, g in b.range_totals(r) or [("as listed", b.litres(r), b.kilos(r))]:
                cases[f"{c}, {a.split(',')[0]}"] = {r["segment"]: (l, g)}
    k.decide("battery", "How long a charge lasts (470, 700 or 940 Wh)", cases, None, rs,
             ["abdomen.bms", "abdomen.contactor", "abdomen.fuses", "abdomen.harness", "abdomen.dcdc-24v"],
             "One run time leaves one pack to place instead of three, each in three shapes, and fixes the fuse, contactor and battery-board sizes. The rows list the pack in the belly; in the chest "
             f"the same {spread(cases)['litres']:.2f} l would land there.",
             "The rows list the pack in the belly. If the pack goes to the chest, the whole spread moves there and this line rises.")

    # 3 computer
    cases = {}
    mod, dev = k.with_case("compute-carrier"), k.with_case("compute-devkit")
    cool = [r for r in mod if r.get("range")]
    cases["carrier board and its cooler, as listed"] = of(mod)
    cap = max([b.litres(r) - min(x[1] for x in b.range_totals(r)) for r in cool] or [0])
    cases["developer kit as sold"] = of(dev)
    k.decide("compute", "Computer: carrier board or developer kit", cases, None, ids(mod + dev), ["abdomen.dcdc-24v", "thorax.harness", "thorax.comms-hub"],
             f"The carrier board takes the 243 mm long developer kit off the table; capping the computer's power on top would save up to {cap:.2f} l more of cooler.")

    # 4 shoulder concept: pitch and roll together, every pairing inside a concept
    concepts = {"chest Bowden": ("arm-shoulder-pitch-chest-bowden", "arm-shoulder-roll-chest-bowden"),
                "pitch on the joint, roll by screw": ("arm-shoulder-pitch-direct", "arm-shoulder-roll-screw")}
    cases, ok, rs = {}, set(), []
    for c, (p, q) in concepts.items():
        for o in k.file_options(p) + k.file_options(q): rs += ids(k.option_rows(o["id"]))
        for o in k.file_options(p):
            for w in k.file_options(q):
                n = f"{c}: {o['id']} + {w['id']}"
                cases[n] = add(k.option_case(o), k.option_case(w))
                if b.usable(o) and b.usable(w): ok.add(n)
    k.decide("shoulder", "Shoulder concept: pitch and roll from the chest, or on the joint", cases, ok, rs,
             ["thorax.shoulder-torque-limiters", "thorax.shoulder-overload-bypass", "thorax.shoulder-ball-socket", "thorax.shoulder-gimbal", "thorax.clavicle-fall-sweep", "thorax.harness"],
             "Picking the chest cables drops six of twelve options; picking the joint drops the other six, but today no forward-and-back motor fits on the joint.",
             "No pairing with pitch on the joint is live: every pitch motor there is too wide. The live spread is the choice of motors inside the chest-cable concept.")

    # 5 elbow, 6 hip rotation, 8 knee, 9 ankle: one shortlist each
    def one(key, name, stem, blocked, removes, note=""):
        os = k.file_options(stem)
        k.decide(key, name, {o["id"]: k.option_case(o) for o in os}, live(os), [i for o in os for i in ids(k.option_rows(o["id"]))], blocked, removes, note)
    one("elbow", "Elbow drive", "arm-elbow-screw", ["upper_arm.elbow-extension-stop", "upper_arm.motor-encoders"],
        "A choice here would remove two of three drives, but none of the three fits below the yaw motor: what is needed first is an answer on arm room or on where yaw sits.",
        "No live case: all three are too long.")
    one("hip-rotation", "Hip rotation motor and its gearing", "leg-hip-rotation", ["thigh.harness", "pelvis.hip-joint-room"],
        "Accepting the AKE90-8 with a 3:1 cable stage drops the two options that do not fit, and lets the thigh be laid out.")

    # 7 spine bends, per axis and together: on the shaft or through a cable stage, with the rows that change with it
    b_fe, g_lat = R.get("pelvis.spine-fe-bearings"), R.get("pelvis.spine-lat-guides")

    def pick(r, word):
        got = [(l, g) for a, l, g in b.range_totals(r) if word in a]
        assert len(got) == 1, (r["id"], word)
        return {r["segment"]: got[0]}
    fe, lat = {}, {}
    for o in k.file_options("trunk-spine-fe"):
        direct = o["drivetrain"]["type"] == "gear"
        fe[o["id"]] = add(k.option_case(o), pick(b_fe, "directly on the shaft" if direct else "cable stage"))
    for o in k.file_options("trunk-spine-lat"):
        direct = o["drivetrain"]["type"] == "gear"
        lat[o["id"]] = add(k.option_case(o), pick(g_lat, "drive on the shaft" if direct else "70 mm forward"))
    both = {f"{x} + {y}": add(fe[x], lat[y]) for x in fe for y in lat}
    fo, lo = k.file_options("trunk-spine-fe"), k.file_options("trunk-spine-lat")
    rs = [i for o in fo + lo for i in ids(k.option_rows(o["id"]))] + ["pelvis.spine-fe-bearings", "pelvis.spine-lat-guides"]
    k.decide("spine-bend", "Spine bends: motor and gear on the shaft, or a motor with a cable stage", both, {f"{x['id']} + {y['id']}" for x in fo for y in lo if b.usable(x) and b.usable(y)}, rs,
             ["pelvis.spine-fe-shaft", "pelvis.spine-lat-shaft", "pelvis.spine-lat-bearings", "pelvis.spine-hubs"],
             "Gears on the shaft remove the 118 to 212 mm cable wheels and let the shaft bearings and guide pulleys shrink; cable stages remove two gear units with no price or seller on record.",
             "Counts what changes with the form: small shaft bearings and light guide pulleys with the drive on the shaft, large ones with a stage.")
    k.out[-1]["per_axis"] = {"forward-back": spread(fe), "side": spread(lat), "cases": {n: [round(x, 3) for x in total(v)] for n, v in {**fe, **lat}.items()}}

    one("knee", "Knee drive", "leg-knee", ["thigh.harness"],
        "No knee drive passes load now: with stairs and sit-to-stand taken as continuous the two screws miss on heat. Dropping the rod drive leaves one motor and two screws that differ by 6 mm of crank; the 5 mm lead is the one whose nut is in stock.")

    os = k.file_options("leg-ankle")
    cases = {}
    for o in os:
        c = k.option_case(o)
        cases[f"{o['id']}, one board per kit"] = c
        for i in o["set"]["driver"]:
            if R[i].get("range"):
                l, g = min((l, g) for _, l, g in b.range_totals(R[i]))
                cases[f"{o['id']}, one shared board (unproven)"] = add(c, {"seg.shank": (2 * (l - b.litres(R[i])), 2 * (g - b.kilos(R[i])))})
    k.decide("ankle", "Ankle: three motor kits or four", cases, {c for c in cases if "one board per kit" in c}, [i for o in os for i in ids(k.option_rows(o["id"]))], ["foot.heel-pin", "shank.harness"],
             "Three kits drop one motor and one board a leg; they still pass. Whether kits can share a board is a question for the maker, not for Joe.")

    # 10 bones: litres a bone ADDS to its segment. A tube with nothing inside, arrangements (a) and (b), adds its whole outside volume; a tube round an
    # actuator, (c), adds its wall (and any thinner tube below it), because the actuator is counted in its own row. Only the compact section of each
    # material at its strength limit and the (c) entries are compared. Wide thin tubes and entries that hold under a stated condition are left out
    # and reported on their own. Bearings are not bones: which bearing is taken is not this answer.
    BONES = ["thigh.bone", "shank.bone", "upper_arm.bone", "forearm.bone", "thorax.clavicle", "pelvis.struct-frame", "abdomen.struct-waist-link", "foot.struct-frame"]
    COND = ("dataset torque basis", "advisory 1 mm", "0053 D5", "stress concentration of 2", "high edge of the fall moment")
    kind = lambda a: "conditional" if any(w in a for w in COND) else "cased" if a.startswith("(c)") else "wide" if "lightest" in a or "(wide)" in a else "compact"
    bones, per_bone = [R[i] for i in BONES], {}

    def bone_cases(keep):
        lo_, hi = {}, {}
        for r in bones:
            t = [x for x in b.range_totals(r) if kind(x[0]) in keep and "NO SECTION" not in x[0]]
            n = sides(r["segment"])
            lo_ = add(lo_, {r["segment"]: (n * min(x[1] for x in t), n * min(x[2] for x in t))})
            hi = add(hi, {r["segment"]: (n * max(x[1] for x in t), n * max(x[2] for x in t))})
        return {"smallest of every bone": lo_, "largest of every bone": hi}
    for r in bones:
        t, n = [x for x in b.range_totals(r) if kind(x[0]) in ("compact", "cased")], sides(r["segment"])
        lo_, hi = min(t, key=lambda x: x[1]), max(t, key=lambda x: x[1])
        per_bone[r["id"]] = dict(both_sides=n == 2, smallest=dict(litres=round(n * lo_[1], 3), assumes=lo_[0]), largest=dict(litres=round(n * hi[1], 3), assumes=hi[0]), spread_litres=round(n * (hi[1] - lo_[1]), 3),
                                 spread_kg=round(n * (max(x[2] for x in t) - min(x[2] for x in t)), 3), entries={q: sum(kind(x[0]) == q for x in b.range_totals(r)) for q in ("compact", "cased", "wide", "conditional")})
    k.decide("bones", "Bone arrangement: what each bone houses and is made of", bone_cases(("compact", "cased")), None, BONES,
             ["foot.struct-frame", "upper_arm.elbow-extension-stop", "thorax.shoulder-overload-bypass"],
             "Choosing the arrangement turns each bone's range into one size.", "Litres added to the segment, compact strength-limit sections and tubes round an actuator only. Smallest volume and smallest mass of a bone can come from different arrangements, so this is an upper value of the spread.")
    wide_, cond_ = spread(bone_cases(("compact", "cased", "wide"))), spread(bone_cases(("compact", "cased", "conditional")))
    k.out[-1].update(per_bone=per_bone, left_out=dict(with_wide_thin_tubes=wide_, with_conditional_entries=cond_, conditional="dataset torque basis, 1 mm deflection, shortlisted motors' peak (0053 D5), stress concentration of 2, high fall moment at the elbow"))

    # 11 bus voltage
    v = driver_votes(k)
    boards = v.pop("boards")
    alias = v.pop("alias")
    ref = {}
    for f, _, o in k.opts:  # the smallest option of each shortlist file that passes, or the smallest of all where none does; one file per joint axis
        if f in ("arm-shoulder-pitch-direct.yaml", "arm-shoulder-roll-screw.yaml", "arm-neck.yaml"): continue
        key = (not b.usable(o), k.score[o["id"]]["set_volume_l"])
        if f not in ref or key < ref[f][0]: ref[f] = (key, o)
    x1 = boards["drv.moteus-x1"]
    small = (x1["box_mm"][0] * x1["box_mm"][1] * x1["box_mm"][2] / 1e6, x1["mass_g"] / 1000)
    now, then, swap = {}, {}, []
    for _, o in ref.values():
        for i in (o["set"]["driver"] if isinstance(o["set"]["driver"], list) else []):
            r = R[i]
            if not any(a in r["part"] for a in alias): continue
            n = b.count(r) * sides(r["segment"])
            now = add(now, of([r]))
            use = small if "ODrive Pro" in r["part"] else (b.volume_l(r), r["mass_kg"])
            then = add(then, {r["segment"]: (n * use[0], n * use[1])})
            if "ODrive Pro" in r["part"]: swap.append(i)
    pack = k.with_case("battery-700")
    cases = {"13 cells in series (702 Wh pack)": add(now, of(pack)), "12 cells in series (648 Wh pack), small boards": add(then, {s: (l * 12 / 13, g * 12 / 13) for s, (l, g) in of(pack).items()})}
    n_in, n_mar = len(v["options_board_inside_unit"]), len(v["options_marginal_board"])
    k.decide("bus-voltage", "Battery of 13 or 12 cells in series", cases, None, v["driver_rows"] + ids(pack),
             ["abdomen.bms", "abdomen.contactor", "abdomen.brake-resistor", "abdomen.dcdc-24v", "thorax.compute-module"],
             f"A full 13-cell pack is above the supply limit of the boards in {n_in + n_mar} of {len(k.opts)} options. 12 cells clear the {n_in} with the maker's board inside (limit assumed to be 52 V) and leave the {n_mar} "
             "on a 50 V board 0.4 V over its nominal limit, but every speed margin must be redone; "
             "13 cells need a written answer from CubeMars on its built-in boards.",
             "Litres and kilograms: driver boards of one reference set (smallest passing option per joint, chest-cable shoulder, rigid neck) and the pack. 12 cells: ODrive Pro swapped for the moteus x1 "
             "(56 x 56 x 10 mm, 25 A continuous; the hip's 21 A motor on it is not checked for heat), pack scaled 12/13.")
    k.out[-1]["voltage"] = dict(v, reference_options=sorted(o["id"] for _, o in ref.values()), swapped_rows=sorted(swap))

    done = [d for d in k.out if "spread" in d]
    done.sort(key=lambda d: (-d["chest_pelvis_litres"], -d["spread"]["kg"]))
    wait = [d for d in k.out if "spread" not in d]
    for i, d in enumerate(done, 1): d["rank"] = i
    (b.PKG / "data/derived/build_decision_value.json").write_text(json.dumps(done + wait, indent=1, sort_keys=True) + "\n")

    f = lambda x: f"{x:.2f}"
    L = ["# What each open answer is worth", "",
         "Generated by `scripts/build_decisions.py`; do not edit. Ranked by litres in the chest and pelvis, where no body plan fits today, then by kilograms. The spread is the largest "
         "case less the smallest, both body sides. \"Live\" leaves out options that miss a load or do not fit. Rows: parts that appear or change with the answer.", "",
         "| Rank | Open answer | Chest and pelvis, l | Whole body, l | Whole body, kg | Live cases only, l / kg | Where, l | Rows | Rows waiting on it |", "|---|---|---|---|---|---|---|---|---|"]
    for d in done:
        s, lv = d["spread"], d["spread_live_cases_only"]
        where = ", ".join(f"{b.NAME[g].lower()} {f(x['litres'])}" for g, x in s["segments"].items() if x["litres"] >= 0.005) or "none"
        lt = "no live case" if not d["live_cases"] else "one live case" if len(d["live_cases"]) == 1 else f"{f(lv['litres'])} / {f(lv['kg'])}"
        L.append(f"| {d['rank']} | {d['decision']} | {f(d['chest_pelvis_litres'])} | {f(s['litres'])} | {f(s['kg'])} | {lt} | {where} | {d['rows_that_appear_or_change']} | "
                 f"{', '.join(f'`{i}`' for i in d['blocked_rows'])} |")
    L += [""] + [f"{d['rank']}. **{d['decision']}.** {d['answer_removes']}" for d in done]
    lo = next(d for d in done if d["key"] == "bones")["left_out"]
    trunk = lambda s: sum(s["segments"].get(g, {}).get("litres", 0) for g in ("seg.thorax", "seg.pelvis"))
    L += ["", "Bones, left out of the line above. " + " ".join(f"With {n} counted in, the spread would be {f(s['litres'])} l and {f(s['kg'])} kg ({f(trunk(s))} l of it in the chest and pelvis)." for n, s in
          (("the wide thin tubes", lo["with_wide_thin_tubes"]), ("the conditional sections (smaller torque basis, 1 mm of bending, the shortlisted motors' peak, a stress concentration of 2, the high fall moment at the elbow)", lo["with_conditional_entries"])))]
    for d in wait: L += ["", f"Not computed: {d['decision'].lower()} ({d['waiting']})."]
    (b.PKG / "decision-value.md").write_text("\n".join(L) + "\n")
    print(f"decision-value.md: {len(done)} decisions, {len(wait)} waiting")


if __name__ == "__main__":
    main()
