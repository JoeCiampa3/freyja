"""dg-002-knee A2: every catalog actuator entry against the knee's walking rows with a free fixed ratio. Writes out/a2_screen.json.

Run: python experiments/dg-002-knee/package/a2_screen.py
For each entry: the external ratio N (joint revolutions to entry-output revolutions; N = 1 is the entry on the knee axis) that minimises the
worst closable adr-0009 D4 row (envelope, recurring peak, tail, thermal) over both sizing speeds, on basis A and on basis D. Three variants:
    real      one external stage with efficiency ETA_STAGE [est.] (no stage, efficiency 1, at N = 1);
    lossless  the same with efficiency 1 for every N: nothing built can do better with a fixed ratio;
    cvt       an ideal variable ratio, per sample, lossless and with no inertia torque: sample (tau, omega) passes if some N puts
              (1.5 tau / N, omega N) inside the boundary. Nothing can beat this bound on the envelope row.
    linkage   the same, but N may depend on the knee angle only (one N per 2 degree bin, serving every sample in the bin): the bound for any
              one-degree-of-freedom linkage, whose ratio is a function of angle.
`trep_peak` repeats `real` with T_rep = the datasheet peak for the geared entries too. adr-0009 D6 sets T_rep = T_cont for them; the variant is a
sensitivity, not a ruling.
"""
from __future__ import annotations

import json

import numpy as np

import kneelib as k

OUT = k.HERE / "out"
ETA_STAGE = 0.90   # [est.] one external stage (a screw, a cable or a gear pair) between the entry's output and the knee
RATIOS = np.geomspace(0.2, 150.0, 111)
BIN_DEG = 2.0  # the linkage bound's angle bins


def best_ratio(m: dict, basis: str, eta_of) -> dict:
    best = None
    for N in RATIOS:
        r = k.worst_over_speeds(m, basis, float(N), eta_of(N))
        if best is None or r["worst_u"] < best["u"]:
            best = {"u": r["worst_u"], "N": float(N), "row": r["worst_row"], "rows": {x: r[x] for x in ("envelope", "recurring_peak", "tail", "thermal")}}
    return best


def bounds(m: dict, basis: str) -> dict:
    """cvt: max over samples of 1.5 |tau| / max_N [N x available(|omega| N)]. linkage: max over angle bins of min_N max over the bin's samples
    of 1.5 |tau| / (N x available(|omega| N)). Motoring samples on the line, braking samples on the cap; both sizing speeds pooled."""
    T_rep = k.rep_torque(m)
    N = np.geomspace(0.05, 2000.0, 400)
    trs = [k.load_trials(sp) for sp in k.SIZING_SPEEDS]
    key = "tau_a" if basis == "A" else "tau_d"
    tau = np.concatenate([t[key].ravel() for t in trs])
    qd = np.concatenate([t["qd"].ravel() for t in trs])
    q = np.degrees(np.concatenate([t["q"].ravel() for t in trs]))
    mot, w = tau * qd >= 0, np.abs(qd)
    need = k.FACTOR["envelope"] * np.abs(tau)
    cvt, link = 0.0, 0.0
    bins = np.floor(q / BIN_DEG).astype(int)
    for b in np.unique(bins):
        sl = bins == b
        cap = k.torque_available(m, w[sl, None] * N[None, :], T_rep, mot[sl, None]) * N[None, :]   # joint torque each N can give each sample
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.where(cap > 0, need[sl, None] / cap, np.inf)
        cvt = max(cvt, float(u.min(axis=1).max()))
        link = max(link, float(u.max(axis=0).min()))
    return {"cvt": cvt, "linkage": link}


def main() -> None:
    res = {"schema": "dg-002-knee-a2/1", "eta_stage": ETA_STAGE, "entries": {}}
    for eid in k.catalog_ids():
        try:
            m = k.motor(eid)
        except ValueError:
            continue
        if None in (m["T_cont"], m["T_peak"], m["w_rated"], m["w_noload"], m["J_rotor"]) or m["w_noload"] <= m["w_rated"]:
            res["entries"][eid] = {"skipped": "an input the rows need is not cited at or below 48 V"}
            continue
        e = {"category": m["category"], "gearless": m["gearless"], "mass_kg": m["mass_kg"], "od_mm": m["od_mm"], "length_mm": m["length_mm"],
             "price_usd": m["price_usd"], "T_cont": m["T_cont"], "T_peak": m["T_peak"], "N_internal": m["N_internal"],
             "corner_power_w": m["T_cont"] * m["w_rated"]}
        for basis in ("A", "D"):
            e[basis] = {"real": best_ratio(m, basis, lambda N: 1.0 if abs(N - 1.0) < 1e-9 else ETA_STAGE),
                        "lossless": best_ratio(m, basis, lambda N: 1.0), **bounds(m, basis)}
            if not m["gearless"]:
                m2 = dict(m, gearless=True)  # rep_torque then returns the datasheet peak
                e[basis]["trep_peak"] = best_ratio(m2, basis, lambda N: 1.0 if abs(N - 1.0) < 1e-9 else ETA_STAGE)
        res["entries"][eid] = e
    OUT.mkdir(exist_ok=True)
    (OUT / "a2_screen.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    ok = {i: e for i, e in res["entries"].items() if "skipped" not in e}
    print(f"{len(ok)} entries scored, {len(res['entries']) - len(ok)} skipped; eta of the external stage {ETA_STAGE}")
    print(f"{'entry':40} {'kind':9} {'kg':>5} {'OD':>5}  A: u_real  N    row        u_ideal  link   cvt | D: u_real  N    row        u_ideal  link   cvt | Trep=peak A/D")
    for i, e in sorted(ok.items(), key=lambda kv: kv[1]["D"]["real"]["u"]):
        s = f"{i[9:]:40} {'gearless' if e['gearless'] else 'geared':9} {e['mass_kg'] or 0:5.2f} {e['od_mm'] or 0:5.0f} "
        for b in ("A", "D"):
            r = e[b]
            s += f" {r['real']['u']:7.2f} {r['real']['N']:5.1f} {r['real']['row'][:9]:9} {r['lossless']['u']:7.2f} {r['linkage']:5.2f} {r['cvt']:5.2f} |"
        if not e["gearless"]:
            s += f" {e['A']['trep_peak']['u']:.2f}/{e['D']['trep_peak']['u']:.2f}"
        print(s)
    geared = [e for e in ok.values() if not e["gearless"]]
    print("geared entries: min u_real A %.2f D %.2f; min lossless A %.2f D %.2f; min linkage bound A %.2f D %.2f; min cvt bound A %.2f D %.2f; min with T_rep = peak A %.2f D %.2f" % (
        min(e["A"]["real"]["u"] for e in geared), min(e["D"]["real"]["u"] for e in geared),
        min(e["A"]["lossless"]["u"] for e in geared), min(e["D"]["lossless"]["u"] for e in geared),
        min(e["A"]["linkage"] for e in geared), min(e["D"]["linkage"] for e in geared),
        min(e["A"]["cvt"] for e in geared), min(e["D"]["cvt"] for e in geared),
        min(e["A"]["trep_peak"]["u"] for e in geared), min(e["D"]["trep_peak"]["u"] for e in geared)))


if __name__ == "__main__":
    main()
