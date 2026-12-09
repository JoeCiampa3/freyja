"""dg-003-trunk approaches B2 to B4: exact scores of the search's proposals.

Takes the best coarse arrangement of every (gate set, body family) from `data/search_s1.json` and `data/search_s2.json`, polishes each by a coordinate search on the
exact oracle margin under the exact gates, and scores it with `trunkfit.Trunk.score` (ticket scorer B). Also scores the two committed placements and the
joint-coaxial pair (a module pair on the model's lateral axis through the sculpt-stance LJC).

    python experiments/dg-003-trunk/package/run_candidates.py [--workers N]   -> package/data/candidates.json

Gate sets (each includes the one before):
    g0_ticket       the ticket's feasibility: skin at the 5 mm shell, 5 mm between modules, 5 mm from the shoulder's axial channel, no module across the LSJ plane
    g1_cap_member   and: nothing forward of the breast cap [design]; the clavicle member keeps at least 8.68 mm of radius (adr-0025 D8(c))
    g2_lumbar_tube  and: a tube of radius 28 mm [design] along the sculpt-stance joint line stays free from the LJC to the TJC
    g3_full_tube    and: the same tube stays free up to the CJC
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import trunkfit  # noqa: E402
from trunkfit import REPO, SYM_AXES, Trunk, unit  # noqa: E402

GATES = ("g0_ticket", "g1_cap_member", "g2_lumbar_tube", "g3_full_tube")
TUBE_R = 28.0
MEMBER_MIN = 8.68
_T = None


def trunk() -> Trunk:
    global _T
    if _T is None:
        _T = Trunk()
    return _T


def mirror(c, a):
    return (np.array([c[0], -c[1], c[2]]), np.array([a[0], -a[1], a[2]]))


def expand(cand) -> list:
    """The module list (centre, axis) of a candidate in either form: {'mid':..., 'pair':...} or {'modules': [...]}; the pair is mirrored about y = 0."""
    if "modules" in cand:
        return [(np.asarray(m["centre_mm"], float), unit(SYM_AXES[m["axis"]] if isinstance(m["axis"], str) else m["axis"])) for m in cand["modules"]]
    mid = (np.asarray(cand["mid"]["centre_mm"], float), unit(SYM_AXES[cand["mid"]["axis"]]))
    p = (np.asarray(cand["pair"]["centre_mm"], float), unit(SYM_AXES[cand["pair"]["axis"]]))
    return [mid, p, mirror(*p)]


def light(T: Trunk, mods, gate: str) -> tuple:
    """(objective, ok): the least exact skin margin, and whether the exact gates of `gate` hold."""
    s = T.score(mods, None, heavy=False)
    ok = s["feasible"]
    gate, _, r = gate.partition("@")                       # "g3_full_tube@20": the same gate with another tube radius (run_tube.py)
    tube_r = float(r) if r else TUBE_R
    gi = GATES.index(gate)
    if ok and gi >= 1:
        ok = (not s["cap_crossed"]) and T.member_radius(mods) >= MEMBER_MIN
    if ok and gi >= 2:
        tb = T.tube(mods)
        ok = tb["module_radius_lumbar_mm"] >= tube_r and (gi < 3 or tb["module_radius_full_mm"] >= tube_r)
    return s["s1_skin_margin_mm"], bool(ok)


def polish(T: Trunk, cand, gate: str) -> tuple:
    """Coordinate search (2, 1, 0.5 mm) on the centres, keeping the arrangement's symmetry and axes. Returns (candidate, objective, ok, evaluations)."""
    sym = "mid" in cand
    if sym:
        x = np.array([cand["mid"]["centre_mm"][0], cand["mid"]["centre_mm"][2], *cand["pair"]["centre_mm"]], float)

        def build(v):
            return {"mid": {"axis": cand["mid"]["axis"], "centre_mm": [float(v[0]), 0.0, float(v[1])]},
                    "pair": {"axis": cand["pair"]["axis"], "centre_mm": [float(v[2]), float(v[3]), float(v[4])]}}
    else:
        x = np.array([c for m in cand["modules"] for c in (m["centre_mm"][0], m["centre_mm"][2])], float)

        def build(v):
            return {"modules": [{"axis": m["axis"], "centre_mm": [float(v[2 * i]), 0.0, float(v[2 * i + 1])]} for i, m in enumerate(cand["modules"])]}
    best, ok = light(T, expand(build(x)), gate)
    n = 1
    for step in (2.0, 1.0, 0.5):
        moved = True
        while moved:
            moved = False
            for i in range(len(x)):
                for sg in (1.0, -1.0):
                    y = x.copy()
                    y[i] += sg * step
                    v, o = light(T, expand(build(y)), gate)
                    n += 1
                    if o and (not ok or v > best + 1e-3):
                        x, best, ok, moved = y, v, True, True
    return build(x), best, ok, n


def work(job):
    T = trunk()
    masses, ipos = trunkfit.model_masses()
    com = T.body_com(ipos)
    name, gate, cand, do_polish = job
    evals = 0
    if do_polish:
        cand, _, _, evals = polish(T, cand, gate)
    mods = expand(cand)
    s = T.score(mods, masses, com=com)
    s["tube_adr0047_predicted"] = T.tube(mods, T.stack_for(43.47))
    s["name"], s["gate_searched"], s["polish_evaluations"] = name, gate, evals
    s["axes"] = [m["axis"] if isinstance(m["axis"], str) else None for m in cand["modules"]] if "modules" in cand else [cand["mid"]["axis"], cand["pair"]["axis"], cand["pair"]["axis"]]
    mr = T.member_radius(mods)
    tb = s["tube"]
    s["gates_exact"] = {"g0_ticket": s["feasible"],
                        "g1_cap_member": bool(s["feasible"] and not s["cap_crossed"] and mr >= MEMBER_MIN)}
    s["gates_exact"]["g2_lumbar_tube"] = bool(s["gates_exact"]["g1_cap_member"] and tb["module_radius_lumbar_mm"] >= TUBE_R)
    s["gates_exact"]["g3_full_tube"] = bool(s["gates_exact"]["g2_lumbar_tube"] and tb["module_radius_full_mm"] >= TUBE_R)
    s["workbench_mm"] = [[round(float(v), 2) for v in T.to_workbench(c)] for c, _ in mods]
    return s


def jobs(T: Trunk) -> list:
    out = []
    s1 = json.loads((HERE / "data" / "search_s1.json").read_text(encoding="utf-8"))["best"]
    fam = {}
    for k, v in s1.items():
        g, b0, b1, a0, a1 = k.split("|")
        key = (g, b0, b1)
        if key not in fam or v["coarse_margin_mm"] > fam[key][1]["coarse_margin_mm"]:
            fam[key] = (f"S1 {b0} mid + {b1} pair, axes {a0}/{a1}", v)
    for (g, b0, b1), (name, v) in sorted(fam.items()):
        out.append((f"{name} [{g}]", g, {"mid": v["mid"], "pair": v["pair"]}, True))
    s2 = json.loads((HERE / "data" / "search_s2.json").read_text(encoding="utf-8"))["best"]
    for k, v in sorted(s2.items()):
        g, pat = k.split("|")
        out.append((f"S2 midline {pat}, axes {'/'.join(m['axis'] for m in v['modules'])} [{g}]", g, {"modules": v["modules"]}, True))
    for n in ("pelvis", "thorax"):
        mods = trunkfit.registry_modules(T, REPO / "data" / "envelope" / "reserved" / f"{n}.yaml")
        out.append((f"committed {n} (fy envelope reserve)", "g0_ticket", {"modules": [{"axis": [0, 0, 1], "centre_mm": [float(x) for x in c]} for c, _ in mods]}, False))
    for tag, st in (("snapshot HJC x", T.stack), ("adr-0047 HJC x, predicted", T.stack_for(43.47))):
        c = st["ljc"]
        half = T.L / 2 + T.clearance / 2
        out.append((f"joint-coaxial pair on the lateral axis through the stance LJC ({tag})", "g0_ticket",
                    {"modules": [{"axis": [0, 1, 0], "centre_mm": [float(c[0]), -half, float(c[2])]}, {"axis": [0, 1, 0], "centre_mm": [float(c[0]), half, float(c[2])]}]}, False))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(argv)
    T = trunk()
    J = jobs(T)
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        res = list(ex.map(work, J))
    doc = {"generated_by": "experiments/dg-003-trunk/package/run_candidates.py", "frame": "oracle: x anterior from the mesh hip line, y left, z up from the zero-pose CJC plane, mm",
           "tube_radius_mm": TUBE_R, "member_min_mm": MEMBER_MIN, "hjc_x_mm": T.hjc_x, "cjc_z_mm": T.cjc_z,
           "workbench": "oracle + (hjc_x, 0, cjc_z): the zero-pose world of cad/workbench, origin on the floor under the LJC", "candidates": res}
    trunkfit.dump(HERE / "data" / "candidates.json", doc)
    for s in res:
        d = s.get("s2_density", {})
        dens = " ".join(f"{n[0].upper()}{d[n]['density_rest_kg_per_l']:.2f}" for n in trunkfit.BODIES) if d else ""
        print(f"{s['name'][:78]:78s} s1 {s['s1_skin_margin_mm']:6.2f} gates {''.join('Y' if s['gates_exact'][g] else '-' for g in GATES)} chan {s['channel_gap_min_mm']:6.1f} "
              f"memb {s['s3_member_radius_mm']:5.2f} tubeL {s['tube']['module_radius_lumbar_mm']:6.1f} tubeF {s['tube']['module_radius_full_mm']:6.1f} col {s['s4_column']['best_min_diameter_mm']:5.1f} {dens}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
