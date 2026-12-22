"""dg-012: does every rope, cable and tendon stand the motor's peak torque? Writes data/derived/cable_strength.json.

Run: python experiments/dg-012-component-list/package/scripts/r1_cable_strength.py     (after a shortlist's `drivetrain.cable` blocks are written;
the builders call it themselves and then read the row `cable_strength_at_motor_peak`)

Rule. adr-0019 D1(a): the actuators apply their datasheet peak torque T_pk and the distal chain cannot move; no current limit is credited
(adr-0036). D2 static: "The factor on yield is 2 [design]". A rope has no yield point, so the 2 is put on its breaking load (spliced or catalog):
a reading, not a quotation, and the lenient one, because a rope creeps and wears before it breaks.
    tension at motor peak = T_pk x units on the drum x (ratio between unit and drum) / drum radius       no stage efficiency credited
    u = 2 x tension / (breaking load x parallel strands on the pulling side)
Not in the number: unequal sharing between strands (an equaliser is needed for two or more), the strength lost over the drum at the stated D/d,
creep, wear. A preloaded loop's tight strand at motor peak is max(tension, preload + tension / 2) = tension once the loop's slack side is empty.

Resizing (one rule, set before the numbers were read): keep the drum, the ratio and the rope, and add parallel strands, at most three (memo 137 C18's
count for a spine link), until u <= 1. In the shoulder's conduits a thicker rope through the same bore comes before a second pair of conduits.
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
FACTOR, MOST = 2.0, 3
_c = yaml.safe_load((REPO / "data/shoulder/inputs/packaging.yaml").read_text())["cable"]
MARLOW = {float(d): 1000.0 * b for d, b in zip(_c["diameter"]["value"], _c["breaking_load"]["value"])}   # D12 DM20 12x1 Dyneema, spliced
MARLOW_DD = float(_c["bend_ratio"]["value"])
MARLOW_SRC = "Marlow D12 DM20, 12 x 1 Dyneema: diameters, spliced breaking loads and D/d = 10 in data/shoulder/inputs/packaging.yaml#/cable"
LOOS = {2.38: 4092.0, 3.18: 7829.0}
LOOS_SRC = "Loos 7x19 stainless: data/maker-extracts/spine-r4/cable.md C3 (no bend figure on its page; memo 137 used 12.6 D/d on its drums)"
TENDON = dict(breaking_load_n=8340.0, rope="4 mm 7x19 steel, memo 137's tendon (C13: breaking load carried, computed from a 3 mm row)", fe_back=(45.4, 2), fe_front=(25.88, 2), side=(33.35, 1))


def use(tension, mbl, strands):
    return FACTOR * tension / (mbl * strands)


def strands_for(t_pk, r_mm, mbl, most=MOST):
    """Fewest parallel strands that close the row, or `most` when none does."""
    t = 1000.0 * t_pk / r_mm
    return next((n for n in range(1, most + 1) if use(t, mbl, n) <= 1.0), most)


def block(rope, d, mbl, strands, r_mm, src, units=1, ratio=1.0, was=None, sharing=""):
    """The `cable` block an option carries in its drivetrain; this script reads it back."""
    b = dict(rope=rope, rope_mm=d, breaking_load_n=mbl, strands=strands, drum_radius_mm=round(float(r_mm), 3), drum_D_over_d=round(2 * float(r_mm) / d, 1), units_on_drum=units, ratio_unit_to_drum=round(float(ratio), 4), source=src)
    if was: b["was"] = was
    if strands > 1: b["sharing"] = sharing or "equal sharing assumed: an equaliser between the strands is needed and not designed"
    return b


def t_pk(catalog):
    sys.path.insert(0, str(PKG / "scripts"))
    import margins
    return margins.entry(catalog)["t_pk"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); a = ap.parse_args()
    f = PKG / "data/derived/cable_strength.json"
    old = json.loads(f.read_text()) if f.is_file() and a.only else {}
    opts, tendons, live = dict(old.get("options", {})), dict(old.get("spine_tendons", {})), set()
    done = []
    for p in sorted((PKG / "data/shortlists").glob("*.yaml")):
        d = yaml.safe_load(p.read_text())
        for o in d.get("options") or []:
            live.add(o["id"])
            if a.only and p.stem != a.only: continue
            T, dt = t_pk(o["motor"]["catalog"]), o["drivetrain"]
            if dt.get("type") == "cable" and not dt.get("cable"): raise SystemExit(f"{o['id']}: a cable stage without a `cable` block")
            c = dt.get("cable")
            if c:
                t = 1000.0 * T * c["units_on_drum"] * c["ratio_unit_to_drum"] / c["drum_radius_mm"]
                r = dict(t_pk_nm=T, tension_n=round(t, 1), breaking_load_n=c["breaking_load_n"], strands=c["strands"], rope=c["rope"], drum_radius_mm=c["drum_radius_mm"], factor=FACTOR, u=round(use(t, c["breaking_load_n"], c["strands"]), 4))
                w = c.get("was")
                if w: r["before"] = dict(w, u=round(use(1000.0 * T * c["units_on_drum"] * c["ratio_unit_to_drum"] / w.get("drum_radius_mm", c["drum_radius_mm"]), w["breaking_load_n"], w["strands"]), 4))
                opts[o["id"]] = r; done.append(o["id"])
            if p.stem in ("trunk-spine-fe", "trunk-spine-lat"):      # the common tendons downstream of the shaft: not an option's own part, so not its row
                M = T * o["motor"].get("count", 1) * dt["ratio"]
                q = {}
                for side, (r_s, n) in ({"back pair": TENDON["fe_back"], "front pair": TENDON["fe_front"]} if p.stem.endswith("fe") else {"side tendon": TENDON["side"]}).items():
                    t = 1000.0 * M / r_s
                    q[side] = dict(sector_radius_mm=r_s, tendons=n, tension_n=round(t), u=round(use(t, TENDON["breaking_load_n"], n), 2), tendons_needed=int(-(-FACTOR * t // TENDON["breaking_load_n"])))
                tendons[o["id"]] = dict(shaft_torque_at_motor_peak_nm=round(M, 1), tendons=q)
    out = dict(rule="u = 2 x tension at motor peak / (breaking load x strands); adr-0019 D1(a) and D2 (its factor 2 on yield, put on breaking load); see the script's head",
               options={k: v for k, v in opts.items() if k in live},
               spine_tendons_note=TENDON["rope"] + "; common part (abdomen.spine-tendons), so reported, not a row of the options. No efficiency credited", spine_tendons={k: v for k, v in tendons.items() if k in live})
    f.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for k, v in out["options"].items() if not a.only else [(k, opts[k]) for k in done]: print(f"{k:34s} {v['tension_n']:8.0f} N  {v['strands']} x {v['breaking_load_n']:.0f} N  u {v['u']}  before {v.get('before', {}).get('u')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
