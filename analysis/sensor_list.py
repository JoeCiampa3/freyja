"""The living sensor list (memo 148): data/sensors/sensor-list.md and data/sensors/sensor-allowances.yaml from the parts lists in data/sensors/sets.yaml and
the catalogue in data/sensors/catalogue/. The arithmetic and the wording are dg-010-sensor-set's (memo 139, package/scripts/totals.py and deliverables.py),
which is read-only; this is the copy that is edited from now on.

    python analysis/sensor_list.py

Every mass, volume and price is the catalogue's, or an estimate of sets.yaml marked so. The rows of sensor-allowances.yaml are per side on a bilateral
segment; the fit-outs of bodyplan/ carry them (tests/test_sensor_list.py keeps the two in step)."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from envelope import ledger  # noqa: E402
HOME = ROOT / "data/sensors"
LEDGER = {"seg.head_neck": "head_neck", "seg.forearm": "forearm_R", "seg.pelvis": "pelvis", "seg.thigh": "thigh_R", "seg.shank": "shank_R", "seg.foot": "foot_R", "seg.thorax": "thorax",
          "seg.abdomen": "abdomen", "seg.upper_arm": "upper_arm_R"}
SET = "R"                     # the recommended set of draft record 0027
BILATERAL = ("seg.foot", "seg.shank", "seg.thigh", "seg.forearm", "seg.upper_arm")
ORDER = ("seg.head_neck", "seg.thorax", "seg.abdomen", "seg.pelvis", "seg.upper_arm", "seg.forearm", "seg.thigh", "seg.shank", "seg.foot")
WHAT = {
    "encoder.rls-aksim-2-mb029": "Ring encoder on the joint (RLS AksIM-2, 29 mm ring)",
    "encoder.magntek-mt6835": "Magnet-and-chip encoder on the joint (MagnTek MT6835)",
    "imu.xsens-mti-3": "Motion sensor (Xsens MTi-3)",
    "foot.te-fx29": "Button load cell (TE FX29, 100 lbf)",
    "foot.ti-ads131m04": "Load-cell converter board (TI ADS131M04), to be made",
    "encoder-reader-board": "Reader board for the locked joints' chips, to be made",
}
STOCK = {"encoder.magntek-mt6835": "chip out of stock at the one seller read; no board read",
         "encoder-reader-board": "to be made"}
JOINTS = {
    ("encoder.rls-aksim-2-mb029", "seg.pelvis"): "hips (3 each side) and the lumbosacral joint (3)",
    ("encoder.rls-aksim-2-mb029", "seg.thigh"): "knees",
    ("encoder.rls-aksim-2-mb029", "seg.shank"): "ankles (2 each side)",
    ("encoder.magntek-mt6835", "seg.thorax"): "shoulders (3 each side) and the locked thoracic joint (3)",
    ("encoder.magntek-mt6835", "seg.head_neck"): "the locked neck joint (3)",
    ("encoder.magntek-mt6835", "seg.upper_arm"): "elbows",
    ("encoder.magntek-mt6835", "seg.forearm"): "the locked wrists",
    ("encoder.magntek-mt6835", "seg.foot"): "toes, two chips per toe",
}


def confidence(line: dict) -> str:
    froms = (line["mass_from"], line["volume_from"], line["price_from"])
    return "estimate" if any(f == "estimate" for f in froms) else "catalogue"



def volume_cm3(e):
    d, shape = e.get("dims_mm"), e.get("shape", "box")
    if not d or any(v is None for v in d):
        return None
    if shape == "ring":
        return math.pi / 4 * (d[0] ** 2 - d[1] ** 2) * d[2] / 1000
    if shape == "cylinder":
        return math.pi / 4 * d[0] ** 2 * d[2] / 1000
    return d[0] * d[1] * d[2] / 1000


def line(cat, est, fx, part, count, place, role, priced_as=None):
    e = cat[part]
    x = est.get(part, {})
    mass, msrc = (e.get("mass_g"), "catalogue") if e.get("mass_g") is not None else (x.get("mass_g"), "estimate")
    vol = volume_cm3(e)
    vsrc = "catalogue dimensions"
    if x.get("volume_cm3") is not None:
        vol, vsrc = x["volume_cm3"], "estimate"
    pe = cat[priced_as] if priced_as else e
    if vol is None and priced_as:
        vol, vsrc = volume_cm3(pe), f"catalogue dimensions of {priced_as}"
    pr = pe.get("price") or {}
    usd, psrc = None, None
    if pr.get("value") is not None:
        usd, psrc = pr["value"] * fx[pr["currency"]], f"{pr['value']} {pr['currency']}, {pr.get('seller')}, read {pr.get('read_date')}"
    elif x.get("price_usd") is not None:
        usd, psrc = x["price_usd"], "estimate"
    return {"part": part, "priced_as": priced_as or part, "count": count, "place": place, "role": role,
            "mass_g_each": mass, "mass_from": msrc, "volume_cm3_each": vol, "volume_from": vsrc,
            "price_usd_each": usd, "price_from": psrc, "stock": pr.get("stock"),
            "to_be_made": bool(x.get("to_be_made")),
            "has_dated_price_and_stock": bool(pr.get("value") is not None and pr.get("stock")) and not x.get("to_be_made")}


def parts(sid, s, S, cat):
    est, fx, groups = S["estimates"], S["design"]["currency_to_usd"], S["joint_groups"]
    rows = []
    by = {}
    for g in ("leg", "spine", "arm", "toe", "locked"):
        choice = s["joint_angle"][g].partition("@")[0]
        if choice in ("none", "motor-only"):
            continue
        for stem in groups[g]:
            sides = 1 if stem.startswith(("lsj", "tj", "cj")) else 2
            if g == "toe":
                sides *= s.get("toe_encoders", 1)
            key = (choice, S["encoder_places"][stem])
            by[key] = by.get(key, 0) + sides
    for (part, place), n in sorted(by.items()):
        rows.append(line(cat, est, fx, part, n, place, "joint angle"))
    rows.append(line(cat, est, fx, s["imu_pelvis"], 1, "seg.pelvis", "pelvis attitude and rate"))
    rows.append(line(cat, est, fx, s["imu_l1"], 1, "seg.abdomen", "L1 attitude and rate (the spine's lumbar bend)"))
    for x in s["imu_extra"]:
        rows.append(line(cat, est, fx, x["part"], x["count"], x["place"], "foot attitude and landing shock"))
    fo = S["foot_options"][s["foot"]]
    if s["foot"] == "load-cells":
        rows.append(line(cat, est, fx, fo["cell"], 2 * fo["cells_per_foot"], "seg.foot", "floor force", fo.get("priced_as")))
        rows.append(line(cat, est, fx, fo["adc"], 2 * s.get("converters_per_foot", 1), "seg.foot", "load-cell converter"))
    elif s["foot"] == "six-axis":
        rows.append(line(cat, est, fx, fo["sensor"], 2 * fo["per_foot"], "seg.foot", "floor force and moment"))
    for rb in s.get("reader_boards", []):
        x = est["encoder-reader-board"]
        rows.append({"part": "encoder-reader-board", "priced_as": "encoder-reader-board", "count": rb["count"], "place": rb["place"],
                     "role": "reads the locked joints' chips", "mass_g_each": x["mass_g"], "mass_from": "estimate",
                     "volume_cm3_each": x["volume_cm3"], "volume_from": "estimate", "price_usd_each": None, "price_from": None,
                     "stock": None, "to_be_made": True, "has_dated_price_and_stock": False})
    return rows


def rnd(x, n=6):
    return round(float(x), n)


def read(name) -> dict:
    return yaml.safe_load((HOME / name).read_text(encoding="utf-8"))


def totals(S, cat) -> dict:
    """The set's lines and what they add up to, whole body and per segment."""
    s = S["sets"][SET]
    rows, plates = parts(SET, s, S, cat), S["estimates"]["cell-plates"]
    per_seg = {}
    for r in rows:
        p = per_seg.setdefault(r["place"], {"count": 0, "mass_g": 0.0, "volume_cm3": 0.0})
        p["count"] += r["count"]
        p["mass_g"] += (r["mass_g_each"] or 0) * r["count"]
        p["volume_cm3"] += (r["volume_cm3_each"] or 0) * r["count"]
    for seg, p in per_seg.items():
        inner = yaml.safe_load((ROOT / "data/envelope" / f"{LEDGER[seg]}.yaml").read_text(encoding="utf-8"))["inner_volume_l"][ledger.INNER]
        p["share_of_inner_volume"] = p["volume_cm3"] / 1000 / (inner * (2 if seg in BILATERAL else 1))
    return {"lines": rows, "items": sum(r["count"] for r in rows), "volume_cm3": sum(p["volume_cm3"] for p in per_seg.values()),
            "mass_g": sum(p["mass_g"] for p in per_seg.values()) + (2 * plates["mass_g"] if s["foot"] == "load-cells" else 0),
            "price_usd": sum((r["price_usd_each"] or 0) * r["count"] for r in rows),
            "availability_share": sum(r["has_dated_price_and_stock"] for r in rows) / len(rows), "per_segment": per_seg}


def build() -> dict:
    """{file name: text}."""
    S = read("sets.yaml")
    cat = {e["id"]: e for f in sorted((HOME / "catalogue").glob("*.yaml")) for e in yaml.safe_load(f.read_text(encoding="utf-8"))["entries"]}
    rec = totals(S, cat)
    lines = sorted(rec["lines"], key=lambda ln: (ORDER.index(ln["place"]), ln["part"]))
    md = [
        "# Sensor list (living), recommended set R",
        "",
        "Generated by `analysis/sensor_list.py`; edit `data/sensors/sets.yaml` or the catalogue beside it and rerun, not this file.",
        "Counts are for the whole body. Mass and volume marked `est` are memo 139's estimates, not a maker's figure.",
        "A converter board's price is its chip's only; the MT6835's is a guess for a small board. The MTi-3 needs a carrier, not priced.",
        "Prices are for one piece, converted at the approximate rates in `sets.yaml` (`design.currency_to_usd`), read 2026-12-22.",
        "The ring encoder's price is one seller's set price; the page does not say which ring sizes share it.",
        "Not in this list: the motor-side encoders and current sensing (inside the 23 drives, counted with the drives), the harness,",
        "and head sensors (cameras, microphones) and hand or skin touch, which memo 139 leaves as placeholders.",
        "",
        "| Place | Sensor | For | Count | Mass each (g) | Volume each (cm3) | Price each (USD) | Stock when read |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for ln in lines:
        est_m = " est" if ln["mass_from"] == "estimate" else ""
        est_v = " est" if ln["volume_from"] == "estimate" else ""
        est_p = " est" if ln["price_from"] == "estimate" else ""
        what = WHAT.get(ln["part"], ln["part"])
        price = "none" if ln["price_usd_each"] is None else f"{ln['price_usd_each']:.0f}"
        use = JOINTS.get((ln["part"], ln["place"]), ln["role"])
        md.append(
            f"| {ln['place'][4:]} | {what} | {use} | {ln['count']} | {ln['mass_g_each']:.1f}{est_m} | {ln['volume_cm3_each']:.2f}{est_v} | "
            f"{price}{est_p} | {ln['stock'] or STOCK.get(ln['part'], 'not read')} |"
        )
    plates = S["estimates"]["cell-plates"]
    md.append(f"| foot | Plates the load cells sit between (not a sensor) | carries the cells | 2 sets | {plates['mass_g']:.1f} est | not estimated | none | to be made |")
    md += [
        "",
        f"Whole set: {rec['items']} parts (the reader boards included), {rec['mass_g']:.0f} g with the plates, {rec['volume_cm3']:.0f} cm3, {rec['price_usd']:.0f} USD for the lines that have a price. "
        f"{rec['availability_share'] * 100:.0f} % of the part lines are a bought part with a dated price and a stock figure.",
        "",
        "| Segment (both sides together) | Sensors | Mass (g) | Volume (cm3) | Share of the segment's inner volume |",
        "|---|---|---|---|---|",
    ]
    for seg in ORDER:
        row = rec["per_segment"].get(seg)
        if row:
            md.append(f"| {seg[4:]} | {row['count']} | {row['mass_g']:.1f} | {row['volume_cm3']:.1f} | {row['share_of_inner_volume'] * 100:.2f} % |")
    out = [
        "# Generated by analysis/sensor_list.py from data/sensors/sets.yaml: one `sensors` tenant per segment for the recommended set, per side on a bilateral",
        "# segment. bodyplan/'s fit-outs carry these rows. Harness is not included.",
        "schema: allowances/1",
        "segments:",
    ]
    for seg in ORDER:
        row = rec["per_segment"].get(seg)
        if not row:
            continue
        side = 2.0 if seg in BILATERAL else 1.0
        seg_lines = [ln for ln in lines if ln["place"] == seg]
        conf = "estimate"      # review 3: even a catalogue module needs a carrier that is not counted
        plate = "; the plates the cells sit between" if seg == "seg.foot" else ""
        names = "; ".join(f"{int(ln['count'] / side)} x {WHAT.get(ln['part'], ln['part'])}" for ln in seg_lines)
        per = " (per side)" if side == 2.0 else ""
        names += plate
        out.append(f"  {seg}:")
        out.append(
            f"    - {{id: sensors, name: \"Sensors{per}: {names}\", volume_l: {rnd(row['volume_cm3'] / side / 1000.0)}, "
            f"mass_kg: {rnd((row['mass_g'] / side + (plates['mass_g'] if seg == 'seg.foot' else 0.0)) / 1000.0)}, confidence: {conf}, "
            f"source: \"data/sensors/sensor-list.md (memo 139, set {SET})\"}}"
        )
    return {"sensor-list.md": "\n".join(md) + "\n", "sensor-allowances.yaml": "\n".join(out) + "\n"}


def main() -> int:
    for name, text in build().items():
        (HOME / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote data/sensors/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
