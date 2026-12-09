"""dg-001-hip-arch, verdict F: where the cans of a hip layout can sit inside the sculpted pelvis and thigh.

    python study_fit.py probe                 results/fit_probe.json      the skin around the hip joint centre, the joint sphere, a can on the thigh's axis
    python study_fit.py packs [--jobs N] [--only PREFIX] [--quick]
                                              results/fit_packs.json      seeded searches: the largest slack a set of cans reaches, per placement class and reservation
    python study_fit.py packs --deep --only PREFIX
                                              results/fit_packs_deep.json the same packs searched longer, for the ones the first search left within a few mm of fitting

With the spine modules ("base", "r0047") the joint sphere is left out of the reserved term (the modules overlap any joint sphere as reserved today, results/fit_probe.json): those
packs ask what the cans alone can do beside the modules.

Owners. A pelvis can is fixed in the pelvis. A thigh can is fixed in the thigh's skin: for a main unit that means the thigh's shell above the rotation unit does not turn in
internal-external rotation (the rotation hinge is a swivel lower in the thigh, a seam in the shell). A carrier can sits between the two-axis joint and the rotation hinge and assumes no
seam: the whole thigh skin turns over it by the rotation range.

A pack is a list of cans, each owned by the pelvis, the carrier or the thigh, free in position and direction (5 numbers a can), with the joint keep-out sphere at the hip joint centre. The search
maximises `fit.slack` (the least of each term minus its requirement, the skin term at 5 mm) by scipy's differential evolution from two seeds (population 8 per dimension, 45
generations, surface samples 12 mm apart, every 8th pose), then a Nelder-Mead refinement from each best point; the result is then verified at the fine sampling over all 590 poses and that verified row is what the file holds. A pack "fits" when its verified slack is >= 0.

The cans' sizes come from catalog/actuators/ (diameter x length of the listed envelope). Cables, pulleys, structure, bearings and electronics are not placed: a pack that fits says the
actuators and a joint of the stated radius have room, not that the mechanism is designed. Deterministic: seeded, sorted keys, no timestamps.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.optimize import differential_evolution, minimize

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hiparch import catalog, fit  # noqa: E402
from study_load import UNITS, dump, rnd  # noqa: E402

JOINT_RADIUS_MM = 45.0            # [design] the keep-out at the hip joint centre for the two-axis joint, its pulleys and bearings; 35 and 55 are run as a sensitivity
SEARCH_EVERY = 8                  # a search samples every 8th pose (74 of 590); the verification all of them
BOUNDS = {"pelvis": ((-115.0, 115.0), (-80.0, 95.0), (-30.0, 98.0)), "thigh": ((-110.0, 110.0), (-85.0, 95.0), (None, 40.0))}
BOUNDS["carrier"] = BOUNDS["thigh"]
_W = {}


def can_size(unit: str) -> tuple:
    u = catalog.load(UNITS[unit], 48)
    return float(u.diameter), float(u.length)


TRUNK = HERE / "data" / "trunk_shortlist.json"   # a copy of experiments/dg-003-trunk/package/data/handover/shortlist.json at the trunk goal's commit 55e2c94 (read, not written there)


def trunk_modules(arrangement: str, w: fit.World) -> list:
    """The spine modules of one of the trunk goal's shortlisted arrangements as (Part, clearance) in H, the pelvis's and the abdomen's only (a thorax module is 250 mm above
    anything here). Their frame is the envelope oracle's (x from the hip line, y from the midline, z from the neck joint's plane); the shift to H is read from the arrangement
    `committed_pelvis`, which must land on the modules `World` reads from `data/envelope/reserved/pelvis.yaml` (checked here to 0.01 mm)."""
    doc = json.loads(TRUNK.read_text(encoding="utf-8"))["shortlist"]
    mine = {p.name: np.array(p.centre) for p, _ in fit.World().reserved}
    theirs = [np.array(m["centre_mm"]) for m in doc["committed_pelvis"]["modules"]]
    shift = mine["spine_module_1"] - theirs[0]
    for k, m in enumerate(theirs):
        if np.abs(m + shift - mine[f"spine_module_{k + 1}"]).max() > 0.01:
            raise ValueError("the trunk goal's frame does not map onto the reserved modules by one shift")
    size = fit.World().reserved[0][0]
    out = []
    for k, m in enumerate(doc[arrangement]["modules"]):
        if m["body"] in ("pelvis", "abdomen"):
            out.append((fit.Part(f"{arrangement}_module_{k + 1}", "pelvis", "cylinder", size.diameter, size.length).at(np.array(m["centre_mm"]) + shift, m["axis"]), 5.0))
    return out


def world(res: str, every: int = 1, phi: float = 0.0) -> fit.World:
    """`res`: "none" (no spine modules), "base" (as reserved, hip at the base commit's 56.94 mm), "r0047" (as reserved, hip 43.47 mm ahead of the pelvis origin, adr-0047) or
    "trunk-<id>" (the pelvis modules of the trunk goal's shortlisted arrangement <id>; they are given from the skin's hip line, so adr-0047 does not move them).
    `phi`: the turn of the two main axes, which sets how a carrier part moves (fit.World.with_rotations)."""
    key = (res, every, float(phi))
    if key not in _W:
        w = fit.World(hjc_x_mm=fit.HJC_X_0047_MM if res == "r0047" else None).with_rotations(every=every, phi_deg=phi)
        if res.startswith("trunk-"):
            w.reserved = trunk_modules(res[6:], w)
        _W[key] = w
    return _W[key]


def build(x, spec) -> list:
    parts = [fit.sphere("joint", spec["joint_radius"])] if spec["joint_radius"] > 0 else []
    x = np.asarray(x, float).reshape(-1, 5)
    for i, ((owner, unit), row) in enumerate(zip(spec["cans"], x)):
        d, length = can_size(unit)
        parts.append(fit.can(f"{owner[0]}{i + 1}.{unit}", owner, d, length, row[:3], fit.axis_from_angles(row[3], row[4])))
    return parts


def bounds(spec) -> list:
    b = []
    for owner, _ in spec["cans"]:
        (x0, x1), (y0, y1), (z0, z1) = BOUNDS[owner]
        z0 = -spec.get("thigh_depth", 250.0) if z0 is None else z0
        b += [(x0, x1), (y0, y1), (z0, z1), (0.0, np.pi / 2), (0.0, 2 * np.pi)]
    return b


def _kw(spec):
    return {"use_reserved": spec["res"] != "none", "joint_reserved": False, "thigh_depth_mm": spec.get("thigh_depth", 250.0), "rom_skin_required": spec.get("rom_skin_required", 0.0)}


def _neg_slack(x, spec, every, spacing=fit.SEARCH_SPACING_MM):
    return -fit.slack(build(x, spec), world(spec["res"], every, spec.get("phi", 0.0)), spacing=spacing, **_kw(spec))


FINE_EVERY, FINE_SPACING_MM = 2, 6.0   # the second stage's sampling: every 2nd pose (295 of 590) and 6 mm on the parts' surfaces


def _verified(spec, x, seeds, search_slack) -> dict:
    parts = build(x, spec)
    kw = _kw(spec)
    rsr = kw.pop("rom_skin_required")
    v = fit.check(parts, world(spec["res"], 1, spec.get("phi", 0.0)), spacing=fit.VERIFY_SPACING_MM, **kw)
    slack = v["slack_mm"] if v["terms"]["rom_skin"] is None else min(v["slack_mm"], v["terms"]["rom_skin"] - rsr)
    return {"id": spec["id"], "spec": {k: spec[k] for k in sorted(spec) if k not in ("id",)}, "seeds": seeds, "evaluations": int(sum(a["evaluations"] for a in seeds)),
            "search_slack_mm": search_slack, "x": [float(v_) for v_ in np.asarray(x).ravel()],
            "verified": {"slack_mm": slack, "binding": v["binding"] if slack == v["slack_mm"] else "rom_skin", "m_F": v["m_F"], "terms": v["terms"], "where": v["where"]},
            "fits": bool(slack >= 0.0),
            "parts": [{"name": p.name, "owner": p.owner, "diameter": p.diameter, "length": p.length, "centre": list(p.centre), "axis": list(p.axis)} for p in parts]}


def x_of(parts: list) -> list:
    """The search vector of a stored pack: per can its centre, the polar angle of its axis from +z and the azimuth (the inverse of build())."""
    x = []
    for p in parts:
        if p["owner"] == "joint":
            continue
        a = np.asarray(p["axis"], float)
        x += list(p["centre"]) + [float(np.arccos(np.clip(a[2], -1.0, 1.0))), float(np.arctan2(a[1], a[0]) % (2 * np.pi))]
    return x


def pack_fine(spec: dict) -> dict:
    """The second stage: from the first stage's placement (spec["start"], results/fit_packs.json), a Nelder-Mead search at the finer sampling, then the same verification. The first
    stage samples every 8th pose and 12 mm, so its optimum can sit several mm worse at the verification's 590 poses and 3 mm; this stage searches closer to what is verified."""
    b = bounds(spec)
    x0 = np.asarray(spec["start"], float)
    f0 = _neg_slack(x0, spec, FINE_EVERY, FINE_SPACING_MM)
    m = minimize(_neg_slack, x0, args=(spec, FINE_EVERY, FINE_SPACING_MM), method="Nelder-Mead", options={"maxfev": spec.get("maxfev", 30 * len(b)), "xatol": 0.05, "fatol": 0.01})
    x = np.clip(m.x, [lo for lo, _ in b], [hi for _, hi in b]) if m.fun < f0 else x0
    spec = {k: v for k, v in spec.items() if k != "start"}
    return _verified(spec, x, [{"seed": "fine stage from the first stage's placement", "search_slack_mm": -float(min(m.fun, f0)), "evaluations": int(m.nfev) + 1}], -float(min(m.fun, f0)))



def pack(spec: dict) -> dict:
    b = bounds(spec)
    best, seeds = None, []
    for seed in spec.get("seeds", (1, 2)):
        r = differential_evolution(_neg_slack, b, args=(spec, SEARCH_EVERY), seed=seed, maxiter=spec.get("maxiter", 45), popsize=spec.get("popsize", 8), tol=0.0, atol=0.0,
                                   mutation=(0.4, 1.0), recombination=0.8, polish=False, updating="immediate", init="sobol")
        evals = r.nfev
        m = minimize(_neg_slack, r.x, args=(spec, SEARCH_EVERY), method="Nelder-Mead", options={"maxfev": 40 * len(b), "xatol": 0.05, "fatol": 0.01})
        x = np.clip(m.x, [lo for lo, _ in b], [hi for _, hi in b]) if m.fun < r.fun else r.x
        evals += m.nfev
        cand = {"seed": seed, "x": x, "search_slack_mm": -float(min(m.fun, r.fun)), "evaluations": int(evals)}
        seeds.append({"seed": seed, "search_slack_mm": cand["search_slack_mm"], "evaluations": int(evals)})
        if best is None or cand["search_slack_mm"] > best["search_slack_mm"]:
            best = cand
    return _verified(spec, best["x"], seeds, best["search_slack_mm"])


def specs(quick=False) -> list:
    out = []

    def add(id_, cans, res, **kw):
        out.append({"id": id_, "cans": [list(c) for c in cans], "res": res, "joint_radius": JOINT_RADIUS_MM, **kw})

    A, Y = "ake90-8", "ak80-64"
    # The rotation unit's can is the AK80-64's, 98 x 62 mm: the AK10-9 V3 has the same listed envelope, so one pack serves both.
    # 1. how many AKE90-8 cans the right half of the pelvis holds, without and with the spine modules
    for n in (1, 2, 3):
        for res in ("none", "r0047"):
            add(f"pelvis/{A}x{n}/{res}", [("pelvis", A)] * n, res)
    # 2. complete hips with two main units, by placement class, the rotation unit in the thigh.
    #    P pelvis; C carrier (no seam: the thigh's skin turns over the can); T thigh (the shell above the rotation unit does not turn: a seam)
    for cls in ("PP", "PC", "CC", "PT", "TT"):
        own = [{"P": "pelvis", "C": "carrier", "T": "thigh"}[c] for c in cls]
        add(f"hip/{A}x2+{Y}/{cls}/none", [(own[0], A), (own[1], A), ("thigh", Y)], "none", thigh_depth=250.0)
    add(f"hip/{A}x2+{Y}/PP/r0047", [("pelvis", A), ("pelvis", A), ("thigh", Y)], "r0047", thigh_depth=250.0)
    # 3. the same with the two main axes turned about the vertical (hiparch/chain.py): a carrier can then sits at another angle about the thigh's axis at each pose.
    #    -27 degrees is the turn of the uncoupled two-unit hip (results/turned_scan*.json); -25 the best turn with both units below the joint (results/turned_coupled*.json).
    add(f"hip/{A}x2+{Y}/PC/none/turn-27", [("pelvis", A), ("carrier", A), ("thigh", Y)], "none", thigh_depth=250.0, phi=-27.0)
    add(f"hip/{A}x2+{Y}/CC/none/turn-25", [("carrier", A), ("carrier", A), ("thigh", Y)], "none", thigh_depth=250.0, phi=-25.0)
    # 4. against the trunk goal's shortlisted arrangements that put a module in the pelvis (one on the midline: tp, m2p; three: p3). t3 and t3t leave the pelvis empty: "none".
    for arr in ("tp", "m2p", "p3"):
        add(f"pelvis/{A}x1/trunk-{arr}", [("pelvis", A)], f"trunk-{arr}")
    add(f"hip/{A}x2+{Y}/PC/trunk-tp/turn-27", [("pelvis", A), ("carrier", A), ("thigh", Y)], "trunk-tp", thigh_depth=250.0, phi=-27.0)
    # 5. three main units: two on the pelvis-fixed first axis and one on the second, the chain turned +15 degrees (results/trep_needed*.json)
    add(f"hip/{A}x3+{Y}/PPC/none/turn15", [("pelvis", A), ("pelvis", A), ("carrier", A), ("thigh", Y)], "none", thigh_depth=250.0, phi=15.0)
    add(f"hip/{A}x3+{Y}/PCC/none/turn15", [("pelvis", A), ("carrier", A), ("carrier", A), ("thigh", Y)], "none", thigh_depth=250.0, phi=15.0)
    # 6. the joint sphere as a sensitivity on the turned two-unit hip (35 and 55 mm against 45)
    for rj in (35.0, 55.0):
        out.append({"id": f"hip/{A}x2+{Y}/PC/none/turn-27/rj{rj:.0f}", "cans": [["pelvis", A], ["carrier", A], ["thigh", Y]], "res": "none", "joint_radius": rj, "thigh_depth": 250.0, "phi": -27.0})
    # 7. the fallback when a spine module stays on the pelvis midline (the trunk goal's `tp`): both main units below the joint
    add(f"hip/{A}x2+{Y}/CC/trunk-tp/turn-25", [("carrier", A), ("carrier", A), ("thigh", Y)], "trunk-tp", thigh_depth=250.0, phi=-25.0)
    # 8. after review 1. (a) The ticket's F as written: the recommended layout against the reservation as main has it, at the base commit's hip and at adr-0047's.
    for res in ("base", "r0047"):
        add(f"hip/{A}x2+{Y}/PC/{res}/turn-27", [("pelvis", A), ("carrier", A), ("thigh", Y)], res, thigh_depth=250.0, phi=-27.0)
    #    (b) The chart's rotation pick is a third AKE90-8: its can in the thigh in place of the 98 x 62 mm one.
    add(f"hip/{A}x2+{A}/PC/none/turn-27", [("pelvis", A), ("carrier", A), ("thigh", A)], "none", thigh_depth=250.0, phi=-27.0)
    # Not packed: the AKH70-16 and AKH70-48 (verdict L rules both out before fit matters: results/candidates.json).
    if quick:
        out = [dict(s, maxiter=8, popsize=6, seeds=(1,)) for s in out if s["id"] in ("pelvis/akh70-16x1/none", "thigh/akh70-16x1/d160")]
    assert len({s["id"] for s in out}) == len(out)
    return out


def probe_doc() -> dict:
    w = world("none")
    doc = {"frame": "H: origin the right hip joint centre, x anterior, y left, z up, mm", "y_midline_mm": w.y_mid, "pelvis_top_z_mm": w.z_top, "thigh_length_mm": w.thigh_length, "poses": len(w.R)}
    rays = {"anterior": (1, 0, 0), "posterior": (-1, 0, 0), "medial": (0, 1, 0), "lateral": (0, -1, 0)}
    doc["skin_from_the_hip_line_mm"] = {}
    r = np.arange(0.0, 300.0, 0.25)
    for z in (90, 60, 30, 0, -30, -60, -100, -150, -200, -250):
        row = {}
        for name, d in rays.items():
            sd = w.skin(r[:, None] * np.array(d, float) + np.array([0.0, 0.0, z]))
            row[name] = float(r[np.argmax(sd < 0)]) if (sd < 0).any() else None
        doc["skin_from_the_hip_line_mm"][f"z={z}"] = row
    doc["joint_sphere"] = {}
    for res in ("none", "base", "r0047", "trunk-tp", "trunk-m2p", "trunk-p3"):
        wr = world(res)
        for rj in (35.0, 45.0, 55.0, 65.0):
            c = fit.check([fit.sphere("joint", rj)], wr, use_reserved=res != "none")
            doc["joint_sphere"][f"{res}/R{rj:.0f}"] = c["terms"]
    doc["reserved_in_H"] = {res: [{"name": p.name, "centre": list(p.centre), "diameter": p.diameter, "length": p.length, "clearance": c} for p, c in world(res).reserved] for res in ("base", "r0047")}
    doc["can_on_the_thigh_axis"] = {}
    for unit in ("ake90-8", "ak80-64", "akh70-16", "akh70-48"):
        d, length = can_size(unit)
        rows = {}
        for depth in range(50, 301, 10):
            c = fit.check([fit.sphere("joint", JOINT_RADIUS_MM), fit.can("yaw", "thigh", d, length, (0, 0, -depth), (0, 0, 1))], w, use_reserved=False, spacing=4.0)
            rows[str(depth)] = {"skin": c["terms"]["skin"], "rom_skin": c["terms"]["rom_skin"], "joint": c["terms"]["pair"]}
        ok = [int(k) for k, v in rows.items() if v["skin"] >= 5.0 and v["joint"] >= 0.0 and v["rom_skin"] >= 0.0]
        doc["can_on_the_thigh_axis"][unit] = {"centre_depths_that_fit_mm": [min(ok), max(ok)] if ok else None, "by_depth": rows}
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("probe", "packs"))
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--only", default="", help="run the specs whose id starts with this, and merge them into the results file")
    ap.add_argument("--deep", action="store_true", help="the second stage: from each pack of results/fit_packs.json, a finer-sampled local search, into results/fit_packs_deep.json")
    ap.add_argument("--redo", action="store_true", help="run again the packs the results file already holds")
    ap.add_argument("--quick", action="store_true", help="a smoke run (not for results)")
    ns = ap.parse_args(argv)
    if ns.what == "probe":
        print(dump("fit_probe.json", probe_doc()))
        return 0
    name = "fit_packs_quick.json" if ns.quick else ("fit_packs_deep.json" if ns.deep else "fit_packs.json")
    path = HERE / "results" / name
    doc = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"packs": {}}
    todo = [s for s in specs(ns.quick) if s["id"].startswith(ns.only) and (ns.redo or s["id"] not in doc["packs"])]
    run = pack
    if ns.deep:
        first = json.loads((HERE / "results" / "fit_packs.json").read_text(encoding="utf-8"))["packs"]
        todo = [dict(s, start=x_of(first[s["id"]]["parts"])) for s in todo if s["id"] in first]
        run = pack_fine
    doc["note"] = "per pack: the verified row of the best of the seeded searches; fits = verified slack >= 0 (skin at 5 mm; rom_skin at its spec's requirement)"
    doc["joint_radius_mm"] = JOINT_RADIUS_MM
    with ProcessPoolExecutor(max_workers=ns.jobs) as ex:
        for r in ex.map(run, todo):
            doc["packs"][r["id"]] = r
            v = r["verified"]
            print(f"  {r['id']:44s} slack {v['slack_mm']:8.2f} ({v['binding']:9s}) m_F {v['m_F']:7.2f}  evals {r['evaluations']}", flush=True)
            dump(name, doc)
    print(dump(name, doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
