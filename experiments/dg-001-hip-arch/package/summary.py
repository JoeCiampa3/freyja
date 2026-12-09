"""dg-001-hip-arch: every headline number of the results files on one screen (reads results/*.json, computes nothing).

    python summary.py            all sections
    python summary.py load fit   the named sections (load, needed, candidates, coupled, holdout, fit)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

RES = Path(__file__).resolve().parent / "results"
TAGS = (("", "two-point line (the ticket's boundary)"), ("_chart", "vendor chart"))


def _get(name):
    p = RES / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def load():
    for tag, said in TAGS:
        scan = _get(f"turned_scan{tag}.json")
        if not scan:
            continue
        print(f"\n== turned scan, {said}: pair utilization at the best turn (axis 1 / axis 2 / axis 3) and on the model's axes")
        for key, s in scan["sets"].items():
            b, m = s["best"], s["model_axes_phi_0"]
            print(f"  {key:18s} turn {s['best_phi_deg']:6.1f} K {b['K']['sigma_floor']:.3f}  u " + " / ".join(f"{a['u']:.3f}" for a in b["axis"])
                  + "  n " + " / ".join(f"{a['n']:.3f}" for a in b["axis"]) + "   | model axes u " + " / ".join(f"{a['u']:.3f}" for a in m["axis"])
                  + "  n " + " / ".join(f"{a['n']:.3f}" for a in m["axis"]))
        for rule, name in (("T_rep = T_cont", f"turned_final{tag}.json"), ("what-if T_rep = T_pk", f"turned_final_t_pk{tag}.json")):
            f = _get(name)
            if not f:
                continue
            d = f["design"]
            print(f"\n== turned final, {said}, {rule}: turn {d['phi_deg']}, n {d['n']}, pair {f['u_L_pair']:.3f} ({f['binding_pair']}), with rotation unit {f['u_L']:.3f}")
            print(f"   rotation pick {f['rotation_pick']['unit']} u {f['rotation_pick']['u_best']:.3f} at n {f['rotation_pick']['n_best']} (direct {f['rotation_pick']['u_direct']:.3f})")
            print("   rotation menu (u at best ratio / direct / mass): " + "; ".join(
                f"{k.replace('cubemars-', '')} {v['u_best']:.2f}/{min(v['u_direct'], 99):.2f}/{v['mass_kg']:.2f}" for k, v in sorted(f["rotation_menu"].items(), key=lambda kv: kv[1]["u_best"])[:9]))
            for port, r in f["rows"].items():
                for c, row in r["cases"].items():
                    print(f"   {port} n {r['n']:.3f} {c:12s} env {row['u_envelope']:.3f} rep {row['u_recurring_peak']:.3f} tail {row['u_tail_peak']:.3f} tailb {row['u_tail_boundary']:.3f} "
                          f"therm {row['u_thermal']:.3f} speed {row['u_speed']:.3f} strides out {row['envelope_trials_outside_fraction']:.4f} p95 {row['peak_p95_nm']:.1f} rms {row['rms_nm']:.1f}")
            if "margin_design" in f:
                m = f["margin_design"]
                print(f"   margin design (fastest sample at {m['speed_margin']} of the zero-torque speed): n {[round(x, 3) for x in m['n']]} pair {m['u_L_pair']:.3f} ({m['binding_pair']}) strides outside {m['strides_outside']}")
                sv = f["sensitivity_u_L_pair"]
                for k, v in sv["held"].items():
                    a, am = sv["again"].get(k), sv["again_with_margin"].get(k)
                    print(f"      held {v:7.3f}  again {a['u'] if a else float('nan'):7.3f}  again with margin {am['u'] if am else float('nan'):7.3f}   {k}")
            print("   reported:", json.dumps(f["reported"])[:900])


def needed():
    for name in sorted(RES.glob("trep_needed*.json")):
        d = json.loads(name.read_text(encoding="utf-8"))
        print(f"\n== {name.name} ({d['boundary']}, basis {d['demand_basis']}): u at T_cont | closes at (x T_cont) | u at T_pk || the same with the speed margin")
        for unit, rec in d["units"].items():
            print(f"  {unit}: T_cont {rec['t_cont_nm']} T_pk {rec['t_pk_nm']}  three-unit turn scan {rec.get('turn_scan_2_plus_1')}")
            for label, r in rec["layouts"].items():
                m = r.get("with_speed_margin", {})
                print(f"    {label:48s} {r['u_at_t_cont']:6.3f} | {r['closes_at']} | {r['u_at_t_pk']:6.3f} || {m.get('u_at_t_cont', float('nan')):6.3f} | {m.get('closes_at')} | {m.get('u_at_t_pk', float('nan')):6.3f}"
                      f"   n {[round(x, 2) for x in r['n_at_t_cont']]}")
    # the robust turn: per boundary, the two-unit hip's utilization at each turn on both flexion bases, and the turn with the least worse-of-the-two
    for tag, said in TAGS:
        a, b = _get(f"trep_needed{tag}.json"), _get(f"trep_needed_dataset_direct_fe{tag}.json")
        for unit in ("ake90-8",):
            sa = (a or {}).get("units", {}).get(unit, {}).get("turn_scan_1_plus_1")
            sb = (b or {}).get("units", {}).get(unit, {}).get("turn_scan_1_plus_1")
            if not sa or not sb:
                continue
            print(f"\n== robust turn, {said}, {unit}, one unit an axis: turn | a_filtered bare, margin | dataset_direct_fe bare, margin | worse of the two bare, margin")
            worst = {}
            for phi in sorted(set(sa) & set(sb), key=float):
                worst[phi] = (max(sa[phi]["bare"], sb[phi]["bare"]), max(sa[phi]["with_speed_margin"], sb[phi]["with_speed_margin"]))
                print(f"   {float(phi):6.1f} | {sa[phi]['bare']:.3f} {sa[phi]['with_speed_margin']:.3f} | {sb[phi]['bare']:.3f} {sb[phi]['with_speed_margin']:.3f} | {worst[phi][0]:.3f} {worst[phi][1]:.3f}")
            for j, word in ((0, "bare"), (1, "with the speed margin")):
                best = min(worst, key=lambda q: worst[q][j])
                print(f"   least worse-of-the-two, {word}: {worst[best][j]:.3f} at {best} deg")


def candidates():
    for tag, said in TAGS:
        d = _get(f"candidates{tag}.json")
        if not d:
            continue
        print(f"\n== candidates, {said}: frozen u_L (binding) | T_pk what-if | mass of the pair")
        for key, v in d["pairs"].items():
            f, w = v["frozen"], v["what_if_t_pk"]
            print(f"  {key:40s} {min(f['u_L'], 9999):9.3f} ({f['binding']['row']}, {f['binding']['port']}) | {min(w['u_L'], 9999):9.3f} | {f.get('mass_kg', '')}")
        print("  rotation menu:", {k: (round(v["direct"]["u_L"], 2), round(v["cable"]["u_L"], 2), v["cable"]["n"]) for k, v in d["rotation_menu"].items()})


def coupled():
    for name in sorted(RES.glob("turned_coupled*.json")):
        d = json.loads(name.read_text(encoding="utf-8"))
        print(f"\n== {name.name} ({d['boundary']}, {d['t_rep_rule']})")
        for phi, r in d["by_phi"].items():
            print(f"  turn {phi:>4s}: " + "   ".join(f"{k} {v['u']:.3f} (K {v['sigma_floor']:.2f}, p {[round(x, 2) for x in v['params']]})" for k, v in r.items() if isinstance(v, dict)))


def holdout():
    for tag, said in TAGS:
        d = _get(f"turned_holdout{tag}.json")
        if not d:
            continue
        print(f"\n== hold-out by subject, {said}: " + json.dumps({k: v for k, v in d.items() if k not in ("folds", "note")}))
        for s, f in d["folds"].items():
            print(f"  {s}: turn {f['chosen_phi_deg']} n {f['n1']:.2f}/{f['n2']:.2f} fit {f['u_pair_on_the_fitting_subjects']:.3f} held {f.get('u_pair_on_the_held_out_subject', float('nan')):.3f}")


def fit():
    for name in ("fit_packs.json", "fit_packs_deep.json"):
        d = _get(name)
        if not d:
            continue
        print(f"\n== {name}: verified slack (binding) | terms | evaluations")
        for k, v in d["packs"].items():
            t = v["verified"]["terms"]
            print(f"  {k:44s} {v['verified']['slack_mm']:7.2f} ({v['verified']['binding']:9s}) " + " ".join(f"{a} {('%.1f' % b) if b is not None else '-'}" for a, b in t.items()) + f"  evals {v['evaluations']}")
    p = _get("fit_probe.json")
    if p:
        print("\n== probe: joint sphere terms", {k: {a: round(b, 1) for a, b in v.items() if b is not None} for k, v in p["joint_sphere"].items()})
        print("   yaw can on the thigh axis:", {k: v["centre_depths_that_fit_mm"] for k, v in p["can_on_the_thigh_axis"].items()})


if __name__ == "__main__":
    todo = sys.argv[1:] or ["load", "needed", "candidates", "coupled", "holdout", "fit"]
    for t in todo:
        {"load": load, "needed": needed, "candidates": candidates, "coupled": coupled, "holdout": holdout, "fit": fit}[t]()
