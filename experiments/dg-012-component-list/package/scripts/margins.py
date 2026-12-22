"""dg-012 shared margin script: adr-0009 D4 rows for every shortlist option, written to data/derived/margins/<shortlist file stem>.json.

Run: python experiments/dg-012-component-list/package/scripts/margins.py [--only <joint-file-stem>]

One script for every helper, so that every margin in the package is computed the same way.

Rules implemented (adr-0009 with its 2026-12-03 amendment, adr-0046; the ticket's frozen items):
- Factors by class (D4): balance 1.5 / 1.5 / 1.0 / 1.25, task 1.25 / 1.25 / 1.0 / 1.25 on envelope / recurring peak / tail / thermal.
- T_cont = the catalog entry's rated torque. T_mom = its peak torque. T_rep = T_cont for a geared unit (no repeated-peak credit, D6 default
  and the ticket's freeze); T_rep = T_mom for a gearless frameless kit (adr-0046), whose thermal row then carries every case as continuous.
- Boundary: the straight line through the entry's (0, no-load speed) and (rated torque, rated speed) at 48 V (or the entry's only
  voltage), extended to the row's torque cap; in the braking quadrants the cap alone, up to the no-load speed. Provisional until 0028.
  A sample faster than the boundary allows at any torque has u = inf.
- The map (D2c): actuator torque = joint torque / (R eta) when the actuator drives, x eta / R when the joint drives; speed x R.
  `motor.count` equal units on one shaft share the torque equally. A pose-dependent chain is supplied `premapped` (trials already in the
  actuator's output coordinates, written by the helper's own script).
- D3: the candidate's own inertia torque is added per sample when the trial has a time step and the entry gives a rotor inertia
  (output-referred: rotor inertia x gear ratio^2).
- Statistics: recurring peak = 95th percentile of trial peaks (max beside it); tail = the max of every trial, rare cases included;
  thermal = pooled time-weighted RMS of the governing continuous case; life is reported unrated (no entry cites a life rating).
- A case given only as rows (single peaks, D1) is one one-sample trial per row; it closes envelope, peak and tail. Its thermal row uses
  `rms_torque` when the load basis gives one, else it does not close (u null, with the reason).
"""
import argparse, json, math, re, sys
from pathlib import Path
import numpy as np
import yaml

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
FACT = {"balance": dict(envelope=1.5, recurring_peak=1.5, tail=1.0, thermal=1.25),
        "task": dict(envelope=1.25, recurring_peak=1.25, tail=1.0, thermal=1.25)}
RPM = 2 * math.pi / 60


def entry(path):
    """Catalog front matter -> the numbers used. `path` is repo-relative, or package-relative for an entry added under sources/."""
    p = REPO / path if (REPO / path).is_file() else PKG / path
    fm = yaml.safe_load(re.split(r"^---\s*$", p.read_text(), flags=re.M)[1])
    rs = fm.get("ratings") or []
    r = next((x for x in rs if x.get("voltage_v") == 48), rs[-1])
    gear = (fm.get("mechanical") or {}).get("reduction_ratio") or 1
    j = (fm.get("motor") or {}).get("rotor_inertia_gcm2")
    return dict(id=fm.get("id"), voltage=r.get("voltage_v"), t_cont=float(r["rated_torque_nm"]), t_pk=float(r["peak_torque_nm"]),
                w_rated=float(r["rated_speed_rpm"]) * RPM if r.get("rated_speed_rpm") else None,
                w0=float(r["no_load_speed_rpm"]) * RPM if r.get("no_load_speed_rpm") else None,
                gear=float(gear), frameless=bool(fm.get("frameless")) and float(gear) == 1.0,
                j_out=(float(j) * 1e-7 * float(gear) ** 2) if j else None,
                km=(fm.get("motor") or {}).get("km_nm_per_sqrt_w"), mass_g=(fm.get("physical") or {}).get("mass_g"))


def cap_at_speed(e, w, cap):
    """Largest torque the boundary allows at |speed| w in a driving quadrant, capped."""
    if e["w0"] is None or e["w_rated"] is None:
        return np.full_like(w, np.nan)
    slope = (e["w0"] - e["w_rated"]) / e["t_cont"]          # rad/s lost per N m
    t = (e["w0"] - w) / slope if slope > 0 else np.where(w <= e["w0"], np.inf, 0.0)
    return np.clip(np.minimum(t, cap), 0.0, None)


def load_case(case):
    """-> list of (torque[n], speed[n], dt or None) per trial, at the joint."""
    out = []
    if case.get("trials"):
        z = np.load(PKG / case["trials"], allow_pickle=False)
        dt = float(z["dt"]) if "dt" in z else None
        for t, w in zip(z["torque"], z["speed"]):
            ok = np.isfinite(t) & np.isfinite(w)
            out.append((np.asarray(t[ok], float), np.asarray(w[ok], float), dt))
    for r in case.get("rows") or []:
        out.append((np.array([float(r["torque"])]), np.array([float(r.get("speed", 0.0))]), None))
    return out


def to_actuator(t, w, dt, dtv, e, n_units):
    R, eta = float(dtv.get("ratio", 1.0)), float(dtv.get("efficiency", 1.0))
    wa = w * R
    drive = t * w >= 0
    ta = np.where(drive, t / (R * eta), t * eta / R)
    if dt and e["j_out"] and len(wa) > 2:
        ta = ta + n_units * e["j_out"] * np.gradient(wa, dt)   # all units accelerate; shared below
    return ta / n_units, wa


def rows_for(option, basis):
    e = entry(option["motor"]["catalog"])
    n = int(option["motor"].get("count", 1))
    dtv = option.get("drivetrain") or {}
    f = FACT[basis["class"]]
    t_rep = e["t_pk"] if e["frameless"] else e["t_cont"]
    res = {k: dict(u=None) for k in ("envelope", "recurring_peak", "tail", "thermal", "life")}
    res["life"] = dict(u=None, why="no life rating in the catalog entry (adr-0009 D6: reported unrated)")
    env_u, env_case, peaks_rec, tail_u, tail_case, rms_best, rms_case, no_thermal = 0.0, None, [], 0.0, None, None, None, []
    for case in basis["cases"]:
        if dtv.get("premapped"):
            z = np.load(PKG / dtv["premapped"][case["name"]], allow_pickle=False)
            dt = float(z["dt"]) if "dt" in z else None
            trials = [(np.asarray(t[np.isfinite(t)], float) / n, np.asarray(w[np.isfinite(t)], float)) for t, w in zip(z["torque"], z["speed"])]
        else:
            raw = load_case(case)
            dt = raw[0][2] if raw else None
            trials = [to_actuator(t, w, d, dtv, e, n) for t, w, d in raw]
        rec = case.get("recurrence", "recurring") == "recurring"
        for ta, wa in trials:
            a, w = np.abs(ta), np.abs(wa)
            drive = ta * wa >= 0
            if rec:   # envelope: factor x torque inside the boundary capped at T_rep
                cap = np.where(drive, cap_at_speed(e, w, t_rep), np.where(w <= (e["w0"] or np.inf), t_rep, 0.0))
                with np.errstate(divide="ignore", invalid="ignore"):
                    u = np.where(a > 0, f["envelope"] * a / cap, 0.0)
                m = float(np.nanmax(u)) if len(u) else 0.0
                if m > env_u: env_u, env_case = m, case["name"]
                peaks_rec.append(float(a.max()))
            capm = np.where(drive, cap_at_speed(e, w, e["t_pk"]), np.where(w <= (e["w0"] or np.inf), e["t_pk"], 0.0))
            with np.errstate(divide="ignore", invalid="ignore"):
                um = np.where(a > 0, f["tail"] * a / capm, 0.0)
            m = float(np.nanmax(um)) if len(um) else 0.0
            if m > tail_u: tail_u, tail_case = m, case["name"]
        if case.get("continuous", True):
            if case.get("trials") or dtv.get("premapped"):
                allt = np.concatenate([t for t, _ in trials])
                rms = float(np.sqrt(np.mean(allt ** 2)))
            elif case.get("rms_torque") is not None:
                R, eta = float(dtv.get("ratio", 1.0)), float(dtv.get("efficiency", 1.0))
                rms = float(case["rms_torque"]) / (R * eta) / n
            else:
                rms = None; no_thermal.append(case["name"])
            if rms is not None and (rms_best is None or rms > rms_best): rms_best, rms_case = rms, case["name"]
    res["envelope"] = dict(u=round(env_u, 4) if math.isfinite(env_u) else 9999.0, case=env_case, cap=t_rep)
    if e["w0"] is None or e["w_rated"] is None:   # no boundary cited: the row does not close (adr-0009 D6)
        res["envelope"] = dict(u=None, why="the catalog entry cites no speed points, so there is no boundary (adr-0009 D6)")
    if peaks_rec:
        p95, mx = float(np.percentile(peaks_rec, 95)), float(max(peaks_rec))
        res["recurring_peak"] = dict(u=round(f["recurring_peak"] * p95 / t_rep, 4), p95=round(p95, 3), max=round(mx, 3), trials=len(peaks_rec))
    else:
        res["recurring_peak"] = dict(u=None, why="no recurring case in the load basis")
    res["tail"] = dict(u=round(tail_u, 4) if math.isfinite(tail_u) else 9999.0, case=tail_case, cap=e["t_pk"])
    if rms_best is not None:
        res["thermal"] = dict(u=round(f["thermal"] * rms_best / e["t_cont"], 4), rms=round(rms_best, 3), case=rms_case,
                              copper_w=round(rms_best ** 2 / (e["km"] * e["gear"]) ** 2, 1) if e["km"] else None)
        if no_thermal: res["thermal"]["not_closed_for"] = no_thermal
    else:
        res["thermal"] = dict(u=None, why="the load basis gives single peaks only, no trajectory or RMS (adr-0009 D1): " + ", ".join(no_thermal))
    res["_entry"] = dict(id=e["id"], t_cont=e["t_cont"], t_pk=e["t_pk"], t_rep=t_rep, voltage=e["voltage"], units=n,
                         ratio=dtv.get("ratio"), efficiency=dtv.get("efficiency"), premapped=bool(dtv.get("premapped")), klass=basis["class"])
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    a = ap.parse_args()
    basis = {}
    for b in sorted((PKG / "data/load_basis").glob("*.yaml")):   # one file per helper, merged
        basis.update(yaml.safe_load(b.read_text()) or {})
    (PKG / "data/derived/margins").mkdir(parents=True, exist_ok=True)
    for f in sorted((PKG / "data/shortlists").glob("*.yaml")):
        if a.only and f.stem != a.only: continue
        d = yaml.safe_load(f.read_text())
        key = d["load_basis"]["rows"].split("#", 1)[1]
        out = {}
        for o in d.get("options") or []:
            out[o["id"]] = r = rows_for(o, basis[key])
            print(f"{o['id']:40s} env {r['envelope'].get('u')} peak {r['recurring_peak'].get('u')} tail {r['tail']['u']} thermal {r['thermal'].get('u')}")
        (PKG / f"data/derived/margins/{f.stem}.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
