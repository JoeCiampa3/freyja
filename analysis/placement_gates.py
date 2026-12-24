"""Gates P3, P4 and P7 of body plans brief 2 (memo 136), printed only: the two research placements re-scored with level 1's rules on today's
envelope beside what the search found, and the ribcage wall's volume on the oracle's grid. Needs the envelope cache.

    python analysis/placement_gates.py [shank|pelvis|cage]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement import bodies as bd, rules as rl, runs, solve, verify  # noqa: E402

HJC_R = np.array([0.0, -87.8, -97.754])
# record 0016 (PR 104, dg-004-ankle), shank frame: motor centre and axis, pointing down at the heel
SHANK = {"sp.ankle.ro60-stack-4": ([-18.25, -9.0, -90.0], [-0.173, -0.044, -0.984]), "sp.ankle.ro60-stack-3": ([-16.75, -8.25, -80.0], [-0.174, -0.027, -0.984])}
# record 0010 (dg-001-hip-arch, best packs), right hip frame at the hip centre: the pelvis unit's centre and axis
PELVIS = {"best pack": ([-25.132, 30.2646, 68.2361], [-0.0375, 0.0586, 0.9976]), "with an AKE90-8 rotation unit": ([-16.8828, 21.4542, 68.943], [0.0266, 0.0717, 0.9971])}


def found(content, rules, variant, st):
    f = runs._have(ROOT, content, rules, runs.segment_inputs(ROOT, content.segment, rules, content.mounted), st, variant)
    if not f.is_file():                                # the content's own run, where the search chose that shape itself
        f = runs._have(ROOT, content, rules, runs.segment_inputs(ROOT, content.segment, rules, content.mounted), solve.Settings(), None)
        d = json.loads(f.read_text(encoding="utf-8"))
        return f"{d['slack_mm']} (its own run, shapes {[p['shape_names'] for p in d['parts']]})"
    return json.loads(f.read_text(encoding="utf-8"))["slack_mm"]


def shank(rules, contents):
    sp = runs.load_space(ROOT, "seg.shank", rules, None, False)
    for c in contents:
        for split, (t, u) in SHANK.items():
            if c.segment == "seg.shank" and split in c.splits:
                p, _ = rl.build(c, rules, sp)
                for k, ch in enumerate(p.choices[0]):
                    rows = verify.margins(p, [(bd.rotation_to(u), np.array(t), k)])
                    v = {"shape": ["ankle-screw", ch.names["ankle-screw"]]}
                    print(f"P3 {split}, {ch.names['ankle-screw']}: record's pose {verify.slack(rows):+.2f} mm ({rows[0]['rule']}), search {found(c, rules, v, runs.PROBE)}")
                p.choices[0][0].shapes = p.choices[0][0].shapes[:1]
                print(f"   motor alone at the record's pose {verify.slack(verify.margins(p, [(bd.rotation_to(u), np.array(t), 0)])):+.2f} mm")


def pelvis(rules, contents):
    sp = runs.load_space(ROOT, "seg.pelvis", rules, None, False)
    c = next(c for c in contents if c.segment == "seg.pelvis" and not any("spine" in s for s in c.splits))
    v = {"without": "cable-stages"}                    # the record placed no cable stage
    p, _ = rl.build(c, rules, sp, v)
    for name, (t, u) in PELVIS.items():
        rows = verify.margins(p, [(bd.rotation_to(u), HJC_R + t, 0)])
        print(f"P4 {name}: record's pose {verify.slack(rows):+.2f} mm ({rows[0]['rule']}: {rows[0]['a']}, {rows[0]['b']}), search {found(c, rules, v, runs.PROBE)}")


def cage(rules, contents):
    sp = runs.load_space(ROOT, rules["cage"]["segment"], rules, None, False)
    want = json.loads((ROOT / rules["cage"]["file"]).read_text(encoding="utf-8"))["check"]["cage_cover_enclosure_l"]
    got = sp.litres(sp.inside & (sp.seg.sd >= sp.shell))
    print(f"P7 inside the cage wall: {got:.3f} l against cage_cover's {want} l ({100 * (got / want - 1):+.2f} %)")


if __name__ == "__main__":
    rules_ = rl.load(ROOT)
    for name in sys.argv[1:] or ["shank", "pelvis", "cage"]:
        {"shank": shank, "pelvis": pelvis, "cage": cage}[name](rules_, runs.all_contents(ROOT, rules_))
