"""dg-013, after review 1: what round2.json means in litres, against the skin, and for the ears. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/frontier.py     -> package/data/frontier.json   (after round2.py; about 2 min)

1. shell: the volume between 10 mm and A mm from the bone over the column (T8 to the top 70 mm of the sacrum, within 80 mm of the
   mid-line; conlib.field), for A = 11 .. 14. This is what Harmonia loses if the whole spine allowance is raised to A. The boss volume
   beyond 10 mm (round2.json) is what it loses if only the bosses are let through.
2. round 3 with the bell: round 3's layout measured with each mouth grown by its bell, the same way round2.py measures the others.
3. skin: least gap from the boss surfaces, mouths grown by the largest bell, to the posed skin at the eleven poses, for the picks.
4. ears: ears.py's arm and screw count on the pick with a bush (HOLE_KEEP = the ear's own radius).
Picks: PICKS below, from spacing.json (after review 2). Ears and screws are counted on EAR_PICK.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import ears as E  # noqa: E402
import layouts as LY  # noqa: E402
import mouths as M  # noqa: E402
import round2 as R2  # noqa: E402

# After review 2 the picks come from spacing.json (every back spacing joined), not round2.json.
PICKS = {"thin_bushed_10": ("bush50", 10.0), "bushless_10": ("liner40r", 10.0), "bushed_trimmed_11": ("bush55", 11.0),
         "sturdy_12": ("bush55r", 12.0), "printed_12": ("print55", 12.0)}
EAR_PICK = "sturdy_12"


def lay_of(rec, kind):
    lv = rec["levers_mm"]
    return cl.make_layout(kind, lv["back"], lv["front"], lv["side"], front_ml=lv["front_pair_half_spacing"], back_ml=lv["back_pair_half_spacing"])


def run():
    cl.check_meshes()
    r2 = json.loads((cl.DATA / "spacing.json").read_text(encoding="utf-8"))
    lo, d = cl.field()
    vox = cl.VOX ** 3
    shell = {f"{a:g}": float(((d > 10.0) & (d <= a)).sum() * vox / 1e6) for a in (11.0, 12.0, 13.0, 14.0)}
    shell["within_10mm_l"] = float(((d > 0.25) & (d <= 10.0)).sum() * vox / 1e6)
    # round 3 with the bell
    lay3 = json.loads((cl.DATA / "layouts.json").read_text(encoding="utf-8"))["candidates"]["r3"]
    mo3 = M.one(lay3)
    L3 = cl.r3_layout("print55")
    bell3, wb3 = R2.bell_reach(L3, "print55", mo3["rows"], 50.0)
    out = {"schema": "dg-013-frontier/1", "generated_by": "package/scripts/frontier.py", "shell_volume_l": shell,
           "round3_with_bell": {"worst_reach_mm": max(bell3.values()), "largest_bell_mm": wb3, "by_vertebra_mm": bell3}, "picks": {}}
    for name, (kind, A) in PICKS.items():
        rec = r2["kinds"][kind]["by_allowance"][f"{A:g}"]["pick"]
        L = lay_of(rec, kind)
        K = dict(cl.KINDS[kind])
        K["r_end"] = K["r_end"] + rec["largest_bell_mm"]
        if K["ear"] > 1e6:
            K["ear"] = 6.0
        sk = cl.skin(L, K)
        least = min((min(v.values()), key[0], key[1], min(v, key=v.get)) for key, v in sk.items())
        p = {"kind": kind, "allowance_mm": A, "skin_least_gap_mm": least[0], "skin_least_at": {"vertebra": least[1], "tendon": least[2], "pose": least[3]},
             "skin_pass": bool(least[0] >= cl.SHELL)}
        for k in ("rho", "worst_reach_mm", "least_canal_gap_mm", "cable_factor_min", "least_forward_back_kept", "least_side_kept", "forward_back_kept", "side_kept",
                  "flares_short_half_rule", "pads_overlapping", "pad_largest_overlap_mm", "worst_reach_with_bell_mm", "largest_bell_mm",
                  "boss_volume_beyond_10mm_l", "reach_by_vertebra_mm", "levers_mm", "largest_kink_deg", "nod", "spacing"):
            p[k] = rec[k]
        out["picks"][name] = p
    E.SOURCE = PICKS[EAR_PICK]
    E.HOLE_KEEP = cl.KINDS[PICKS[EAR_PICK][0]]["r_end"]
    E.ARM_REACH = PICKS[EAR_PICK][1] - 2.0        # the arm's edge keeps 2 mm of the pick's own allowance spare
    e = E.compute()
    E.ARM_REACH = PICKS[EAR_PICK][1]              # or uses all of it
    e2 = E.compute()
    out["ears_bushed"] = {"by_group": e["by_group"], "by_group_at_full_allowance": e2["by_group"], "least_m3_positions": e["least_m3_positions"],
                          "plates_under_4_m3": e["plates_under_4_m3"], "n_plates": len(e["plates"]), "hole_keep_mm": E.HOLE_KEEP, "pick": EAR_PICK, "arm_reach_mm": [PICKS[EAR_PICK][1] - 2.0, PICKS[EAR_PICK][1]],
                          "m3_note": "greedy count, a lower bound (review 1 found 4 where this finds 3 on one face)"}
    cl.dump(cl.DATA / "frontier.json", out)
    print(shell)
    print("r3 bell", round(max(bell3.values()), 2), round(wb3, 2))
    for n, p in out["picks"].items():
        print(n, "skin", round(p["skin_least_gap_mm"], 1), p["skin_least_at"])
    print(json.dumps(out["ears_bushed"], default=float)[:900])


if __name__ == "__main__":
    run()
