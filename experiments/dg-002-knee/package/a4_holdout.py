"""dg-002-knee A4: is the reference screw drive's pass an artefact of picking the best of many geometries on the same trials? Writes
out/a4_holdout.json.

Run: python experiments/dg-002-knee/package/a4_holdout.py     (about 2 minutes; needs the envelope cache)

The 17 subjects are split in two by their sorted identifiers, alternately (group 0: 1st, 3rd, ...; group 1: 2nd, 4th, ...). For the RI85-PH,
with a4_lever.py's grid, constraints and `reference_D` rule, the geometry is picked on one group's trials only (admissible there: walking rows on
basis D pass, stairs and sit-to-stand rows pass; then the lowest worst row on basis D at the bus sag) and scored on the other group's trials,
which played no part in picking it. Both directions are run. Also reported: how many of the geometries admissible on the picking group pass
basis D on the held-out group, at the nominal bus and at the sag.
"""
from __future__ import annotations

import itertools
import json
import math

import numpy as np

import a4_lever as L
import kneegeom as g
import kneelib as k

OUT = k.HERE / "out"
MOTOR = "cubemars-ri85-ph-kv85-welded"


def subset(tr: dict, subjects: set) -> dict:
    keep = np.array([s in subjects for s in tr["subject"]])
    return {key: (v[keep] if isinstance(v, np.ndarray) and v.shape[:1] == keep.shape else v) for key, v in tr.items()}


def worst_d(m, trs, jac) -> float:
    return max(k.rows(k.map_to_port(tr, "D", m, jac, L.ETA_SCREW, j_extra=L.J_SCREW), m)["worst_u"] for tr in trs.values())


def main() -> None:
    m = k.motor(MOTOR)
    m_sag = dict(m, w_noload=m["w_noload"] * L.BUS_SAG, w_rated=m["w_rated"] * L.BUS_SAG)
    full = {sp: k.load_trials(sp) for sp in k.SIZING_SPEEDS}
    subjects = sorted(set(full["1.4"]["subject"]) | set(full["1.6"]["subject"]))
    groups = [set(subjects[0::2]), set(subjects[1::2])]
    trs = [{sp: subset(full[sp], grp) for sp in k.SIZING_SPEEDS} for grp in groups]
    wide = np.radians(np.arange(-6.0, 147.5, 0.5))
    geoms = []
    for a, t0, h, px in itertools.product(L.ARMS, L.THETA0, L.HEIGHTS, L.PXS):
        d = L.ds_dtheta(wide, a, t0, px, h)
        if (np.sign(d) != np.sign(d[0])).any() or L.lug_margin(a, t0) < 0.0 or L.motor_fit(m, a, t0, px, h)["margin_mm"] < g.SHELL_MM:
            continue
        geoms.append((a, t0, px, h))
    th = np.radians(np.arange(0.0, 142.0, 1.0))
    table = []
    for (a, t0, px, h), lead in itertools.product(geoms, sorted(L.SCREWS)):
        jac = lambda q, a=a, t0=t0, px=px, h=h, lead=lead: 2.0 * math.pi / (lead / 1000.0) * L.ds_dtheta(q, a, t0, px, h)
        cap = k.rep_torque(m) * np.abs(jac(th)) * L.ETA_SCREW
        lit_ok = k.FACTOR["recurring_peak"] * L.STAIRS_NM <= cap[40:91].min() and k.FACTOR["recurring_peak"] * L.STS_NM <= cap[85:101].min()
        table.append({"g": [a, t0, px, h, lead], "lit_ok": bool(lit_ok), "D": [worst_d(m, t, jac) for t in trs], "D_sag": [worst_d(m_sag, t, jac) for t in trs]})
    res = {"schema": "dg-002-knee-a4holdout/1", "motor": MOTOR, "groups": [sorted(x) for x in groups], "scored": len(table), "bus_sag": L.BUS_SAG, "picks": []}
    for pick, held in ((0, 1), (1, 0)):
        adm = [r for r in table if r["lit_ok"] and r["D"][pick] <= 1.0]
        best = min(adm, key=lambda r: r["D_sag"][pick])
        res["picks"].append({"picked_on_group": pick, "scored_on_group": held, "stride_limbs_picked_on": {sp: int(len(trs[pick][sp]["T"])) for sp in k.SIZING_SPEEDS},
                             "stride_limbs_scored_on": {sp: int(len(trs[held][sp]["T"])) for sp in k.SIZING_SPEEDS},
                             "geometry": best["g"], "in_sample": {"D": best["D"][pick], "D_sag": best["D_sag"][pick]},
                             "held_out": {"D": best["D"][held], "D_sag": best["D_sag"][held]}, "admissible_on_picking_group": len(adm),
                             "of_those_passing_held_out": {"D": sum(r["D"][held] <= 1.0 for r in adm), "D_sag": sum(r["D_sag"][held] <= 1.0 for r in adm)}})
    OUT.mkdir(exist_ok=True)
    (OUT / "a4_holdout.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{MOTOR[9:]}: {len(table)} geometry and lead combinations; subjects split {len(groups[0])} / {len(groups[1])}")
    for p in res["picks"]:
        gm = p["geometry"]
        print(f"picked on group {p['picked_on_group']} ({p['stride_limbs_picked_on']['1.4']} + {p['stride_limbs_picked_on']['1.6']} stride-limbs): arm {gm[0]:.0f} theta0 {gm[1]:.0f} "
              f"pivot ({gm[2]:.0f}, {-gm[3]:.0f}) lead {gm[4]:.0f}; worst row on basis D in sample {p['in_sample']['D']:.2f} (at the sag {p['in_sample']['D_sag']:.2f}); "
              f"held out on group {p['scored_on_group']}: {p['held_out']['D']:.2f} (at the sag {p['held_out']['D_sag']:.2f}); of {p['admissible_on_picking_group']} admissible "
              f"on the picking group, {p['of_those_passing_held_out']['D']} pass held out and {p['of_those_passing_held_out']['D_sag']} at the sag")


if __name__ == "__main__":
    main()
