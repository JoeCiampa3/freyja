"""The L4/5 bench's build pack (spine pivot CAD brief 1, T6): data/spine_bench/l45_build.md, generated.

It reads the round 3 BOM and tolerance table, the spec's print row, the layout and adr-0056 (D3 fixture, D9 buy list, the accepted
bench deviations), and writes one Markdown file: the parts list filtered to L4/5 with counts, material and process, the fixture, the print
settings, the metal parts' critical features and the buy list. No prices and no CAM: toolpaths are Joe's.

Usage: python analysis/spine_pivot_build.py
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))           # testkit, for the attestation in __main__
OUT ="data/spine_bench/l45_build.md"
R3 = "experiments/dg-007-spine-column-r3/package"
BOM = f"{R3}/data/bom.json"
TOLERANCES = f"{R3}/data/tolerances.json"
SPEC = f"{R3}/spine-design-spec.md"
LAYOUT = "data/spine_bench/l45_layout.json"
ADR = "decisions/0056-spine-pivot-test-plan.md"
INPUTS = (BOM, TOLERANCES, SPEC, LAYOUT, ADR, "analysis/spine_pivot_build.py")

# [design, this session] how a column row scales to the bench: (bench units, column units). The column has 9 moving levels, 8 printed
# vertebrae (T10..L5) and 6 tendons; the bench is one level, two vertebrae (L4, L5) and the same 6 tendons, each cut short.
PER_LEVEL, PER_VERTEBRA, PER_TENDON = (1, 9), (2, 8), (1, 1)
SCALE = {0: PER_LEVEL, 1: PER_LEVEL, 2: PER_LEVEL, 3: PER_LEVEL, 4: PER_LEVEL, 5: PER_VERTEBRA,
         8: PER_VERTEBRA, 9: PER_VERTEBRA, 10: PER_LEVEL, 11: PER_LEVEL, 12: PER_LEVEL, 13: PER_LEVEL,
         14: PER_TENDON, 15: PER_TENDON, 16: PER_TENDON, 17: PER_TENDON}
FIXED = {6: (2, "one per vertebra: tube_l4 and tube_l5 (layout plates.tube_left); the column's 6 omit T10 and T11's spools")}
EXCLUDED = {7: "T10 and T11 only: their tube is milled with the plates; L4 and L5 take a bought tube (row 6)"}
EXCLUDED_GROUPS = {"5 spring units": "no sharing springs on the first prototype or this bench (adr-0056 Context; Joe, 2026-12-16)",
                   "6 twist joint": "the twist joint is out of scope (spine pivot CAD brief 1, Out of scope)"}
# group 7 counts by bom.json's own rule (its `source` text): plates 3 screws + 2 dowels each, pads 1 screw, twist 8 M3; the rows
# the rule gives none of on the bench (shoulder bolts, M4, DIN 472) serve only spring units and the twist joint
FASTENER_ROWS = (54, 56, 57)
FASTENER_NONE = {55: "spring units only (2 pins each)", 58: "twist joint only (16 M4)", 59: "twist joint only (16 M4)",
                 60: "spring units only (2 rings each)"}
BENCH_PLATES = 4    # [design, this session] L4 lower (dome), L5 upper (cup), L4 upper and L5 lower end plates (layout plates; adr-0056 D2)


def fastener_counts(plates: int, stop_pads: int, twist_m3: int) -> dict:
    """bom.json group 7's rule: a 3 mm dowel pair per plate; an M3 insert and screw for each of a plate's 3 screws and each stop pad's 1;
    the twist joint's M3 screws go into its own parts, not inserts."""
    return {54: 2 * plates, 56: 3 * plates + stop_pads, 57: 3 * plates + stop_pads + twist_m3}
# tolerances.json rows of the parts on the bench, by their `part` text
TOL_PARTS = ("dome with its end plate", "dome and cup, as a pair", "cup", "cup plate with rim", "centre tube 16 x 13 (bought stock, faced)",
             "printed vertebra", "stop pad, UHMW-PE", "stop pad backing")


def _read(root, rel):
    return (Path(root) / rel).read_text(encoding="utf-8")


def _json(root, rel):
    return json.loads(_read(root, rel))


def inputs_hash(root=ROOT) -> str:
    h = hashlib.sha256()
    for rel in INPUTS:
        h.update(rel.encode() + b"\0" + hashlib.sha256((Path(root) / rel).read_bytes()).hexdigest().encode() + b"\n")
    return h.hexdigest()[:12]


def _v(e):
    return e["value"]


def parts(root=ROOT) -> list:
    """The bench's parts: the BOM rows that apply, scaled to one level, then the fixture of adr-0056 D3."""
    bom = _json(root, BOM)["bom"]
    lay = _json(root, LAYOUT)
    narrow = lay["stops"]["spinous"]["proposal_narrow_pad"]
    ml, ap = _v(narrow["size_ml_ap"])
    spinous_note = (f"the spinous pad pair is {ml:.1f} x {ap:.2f} mm (the round pad's area), both stacks {_v(narrow['height_move_down']):.2f} mm "
                    "lower (adr-0056 Amendments 2026-12-19, accepted at 0.96 mm clearance; layout stops.spinous.proposal_narrow_pad)")
    col = fastener_counts(plates=2 * 9, stop_pads=bom[11]["count"], twist_m3=8)
    if col != {i: bom[i]["count"] for i in FASTENER_ROWS}:
        raise ValueError(f"bom.json group 7: the rule gives {col}, the file {[bom[i]['count'] for i in FASTENER_ROWS]}")
    bench_fasteners = fastener_counts(plates=BENCH_PLATES, stop_pads=bom[11]["count"] * SCALE[11][0] // SCALE[11][1], twist_m3=0)
    rows = []
    for i, r in enumerate(bom):
        if i in EXCLUDED or i in FASTENER_NONE or r["group"] in EXCLUDED_GROUPS:
            continue
        if i in FASTENER_ROWS:
            count, note, per = bench_fasteners[i], f"bom.json's rule on {BENCH_PLATES} plates and the bench's stop pads", None
        elif i in FIXED:
            count, note = FIXED[i]
            per = {"bench": count, "of_column": r["count"]}
        else:
            b, c = SCALE[i]
            if (r["count"] * b) % c:
                raise ValueError(f"bom[{i}] {r['item']!r}: {r['count']} x {b} / {c} is not a whole count")
            count, note, per = r["count"] * b // c, "", {"bench": b, "of_column": c}
        if i in (10, 11):
            note = spinous_note
        rows.append({"bom_index": i, "group": r["group"], "item": r["item"], "count": count, "per": per, "material": r["material"],
                     "process": r["process"], "make_or_buy": r["make_or_buy"], "note": note, "source": f"{BOM}#/bom/{i}"})
    tie = lay["centre_tie"]
    fx = lay["fixture"]
    fixture = [
        ("L4 upper end plate, 5 mm 6061-T6 (the column's L3/4 cup plate position, no cup)", 1,
         "carries the lever mount and the centre tie's top seat; the adjusters seat on L4's top [design, this session: the bench has one pivot]"),
        ("L5 lower end plate, 5 mm 6061-T6 (the column's L5/S1 dome plate position, no dome)", 1,
         "the L5 adapter bolts here [design, this session]"),
        ("base plate on the load cell", 1, f"{_v(fx['load_cell'])}"),
        ("L5 adapter, bolted to L5's lower end plate", 1, f"takes up L5/S1's tilt of {_v(fx['load_cell_tilt_deg']):.2f} deg to the bench y"),
        ("250 mm lever with a weight hanger, on L4's upper end plate", 1, f"lever arm {_v(fx['lever_arm']):.0f} mm; turned for forward-back, each side and twist"),
        ("lever mount on L4's upper end plate", 1, "at the plate's outer face centre (layout fixture.lever_mount)"),
        (f"centre tie, {_v(tie['rope_d']):.0f} mm 7x19 AISI 316 wire rope through the 14 mm bore (phase A only)", 1,
         f"least clearance to the bores {_v(tie['least_clearance_to_bores']):.2f} mm over the range"),
        ("centre tie disc-spring stack with a spherical seat on L4's upper plate (phase A only)", 1, "stack not yet chosen [design, open]"),
        ("centre tie spherical seat under L5's lower plate (phase A only)", 1, "on the bore axis (layout centre_tie.bottom_anchor)"),
    ]
    on_hand = [("dial indicator (0.0001 in) on a height stand, reading the lever at 250 mm", 1, f"one count {_v(fx['indicator_count_deg'])} deg")]
    for (item, count, note), how in [(f, "custom") for f in fixture] + [(f, "on hand") for f in on_hand]:
        rows.append({"bom_index": None, "group": "fixture", "item": item, "count": count, "per": None, "material": "-",
                     "process": "Joe's fixture design (not in the round 3 package)" if how == "custom" else "on hand (adr-0056 D9)",
                     "make_or_buy": how, "note": note, "source": f"{ADR} D3, D9; {LAYOUT}"})
    return rows


def excluded(root=ROOT) -> list:
    bom = _json(root, BOM)["bom"]
    return [{"bom_index": i, "item": r["item"], "reason": EXCLUDED.get(i) or FASTENER_NONE.get(i) or EXCLUDED_GROUPS[r["group"]]}
            for i, r in enumerate(bom) if i in EXCLUDED or i in FASTENER_NONE or r["group"] in EXCLUDED_GROUPS]


def tolerances(root=ROOT) -> list:
    rows = _json(root, TOLERANCES)["rows"]
    return [dict(r, index=i) for i, r in enumerate(rows) if r["part"] in TOL_PARTS]


def print_row(root=ROOT) -> str:
    for line in _read(root, SPEC).splitlines():
        if line.startswith("| Printed vertebra"):
            return line
    raise ValueError(f"{SPEC}: no 'Printed vertebra' row")


def buy_list(root=ROOT) -> list:
    text = _read(root, ADR)
    block = text.split("**D9 Instruments.**", 1)[1].split("\n\n", 1)[0]
    return [ln[2:].rstrip(";.") for ln in block.splitlines() if ln.startswith("- ")]


def _mm(x):
    return "-" if x is None else f"{x:g}"


def _cell(s):
    return str(s).replace("|", "/").replace("\n", " ")


def render(root=ROOT) -> str:
    rows, tol = parts(root), tolerances(root)
    pr = [c.strip() for c in print_row(root).strip("|").split("|")]
    out = [f"<!-- GENERATED by analysis/spine_pivot_build.py from {', '.join(INPUTS[:-1])} (inputs sha256:{inputs_hash(root)}). "
           "Do not edit; change the inputs and rebuild. -->", "",
           "# L4/5 bench build pack (adr-0056; spine pivot CAD brief 1, T6)", "",
           "One level of the round 3 column, L4 on L5, with its fixture. Counts are the round 3 BOM scaled to the bench (per level 1/9, per "
           "printed vertebra 2/8, per tendon 1/1). No costs are carried here, and there is no CAM: toolpaths are Joe's.", "",
           "## Parts", "",
           "| # | Group | Item | Count | Material | Process | Make or buy | Note |", "|---|---|---|---|---|---|---|---|"]
    for n, r in enumerate(rows, 1):
        out.append(f"| {n} | {_cell(r['group'])} | {_cell(r['item'])} | {r['count']} | {_cell(r['material'])} | {_cell(r['process'])} | "
                   f"{r['make_or_buy']} | {_cell(r['note'])} |")
    out += ["", "Not on the bench:", ""]
    out += [f"- bom[{e['bom_index']}] {e['item']}: {e['reason']}" for e in excluded(root) if e["bom_index"] == 7 or e["bom_index"] in FASTENER_NONE]
    for g, why in EXCLUDED_GROUPS.items():
        k = sum(1 for e in excluded(root) if e["reason"] == why)
        out.append(f"- group {g} ({k} rows): {why}")
    out += ["", "## Print settings", "",
            f"From the spec's parts table ({SPEC}): {pr[0]}; process {pr[2]}; waits on {pr[3]}. "
            "The spec gives no layer height, wall count or temperatures; those wait on the printing qualification.", "",
            "## Critical features", "",
            f"From {TOLERANCES} (rows {tol[0]['index']} to {tol[-1]['index']}, the bench's parts). Shop now and after qualification are the "
            "capability classes' bands, in mm.", "",
            "| Part | Feature | Need | Class | Shop now | After qualification | G1 | Verdict |", "|---|---|---|---|---|---|---|---|"]
    for r in tol:
        verdict = r["verdict"]
        if r["feature"] == "cup pocket depth (pivot height)":
            verdict += "; the bench uses adr-0056 D2's placeholder band +/-0.05 mm until the DMC2 qualification"
        out.append(f"| {_cell(r['part'])} | {_cell(r['feature'])} | {_cell(r['need'])} | {r['class']} | {_mm(r['shop_now_mm'])} | "
                   f"{_mm(r['after_qualification_mm'])} | {'ok' if r['g1_ok'] else 'FAIL'} | {_cell(verdict)} |")
    out += ["", "## Buy list", "", f"Instruments to buy under adr-0056 D9 ({ADR}):", ""]
    out += [f"- {b}" for b in buy_list(root)]
    out += ["", "Bought parts from the parts list above:", ""]
    out += [f"- {r['count']} x {r['item']} ({r['material']})" for r in rows if r["make_or_buy"] == "bought"]
    return "\n".join(out) + "\n"


def main(argv) -> int:
    if argv:
        print("usage: analysis/spine_pivot_build.py", file=sys.stderr)
        return 2
    out = ROOT / OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(ROOT))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # the run attests what it wrote, for the rebuild test (test economy brief 1, T12)
    sys.exit(attest.cli(main, __file__))
