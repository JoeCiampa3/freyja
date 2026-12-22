"""dg-012 shared margin script: adr-0009 D4 rows for every shortlist option, written to data/derived/margins/<shortlist file stem>.json.

Run: python experiments/dg-012-component-list/package/scripts/margins.py [--only <joint-file-stem>]

One script for every helper, so that every margin in the package is computed the same way.

Rules implemented (adr-0009 with its 2026-12-03 amendment, adr-0046; the ticket's frozen items):
- Factors by class (D4): balance 1.5 / 1.5 / 1.0 / 1.25, task 1.25 / 1.25 / 1.0 / 1.25 on envelope / recurring peak / tail / thermal.
- T_cont = the catalog entry's rated torque. T_mom = its peak torque. T_rep = T_cont for a geared unit (no repeated-peak credit, D6 default
  and the ticket's freeze); T_rep = T_mom for a gearless frameless kit (adr-0046), whose thermal row then guards every case.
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
- Thermal (adr-0009 D5(a)): "Every case is continuous", and a case is intermittent "only when its load-basis record gives a bounded duration
  and rest and the catalog entry cites a thermal model". No entry cites one, so every recurring case enters the thermal row, whatever its
  `continuous` flag says (the flag stays in the load basis as information; adr-0046 D2 makes this row the guard of a frameless kit).
  A case given only as single peaks (rows, or one-sample trials) enters with `rms_torque` when the load basis gives one, else with its largest
  peak as the RMS: an upper bound, said in the row's `note`. A rare case stays out (D5(c): it "enters only the tail row"); what the row would
  read with the rare cases in is reported as `u_with_rare_cases`.
- Bus voltage (reported, not a row): `envelope_at` rescales the entry's no-load and rated speeds by V / 48 at constant torque (T_cont and T_pk
  unchanged) and runs the envelope row again. A 24 V entry runs from its own 24 V supply and is not rescaled. Written for every option to
  data/derived/voltage_sensitivity.json; the hip options' values come from the vendor chart (leg_map_hip.py, leg_hip.json#voltage_sensitivity).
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
VOLTS = (48, 43.2, 39)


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


def at_voltage(e, v):
    """The entry on a bus of v volts: speeds scale with voltage, torques do not. An entry rated below v keeps its own supply voltage."""
    k = min(1.0, v / e["voltage"]) if e.get("voltage") else 1.0
    return dict(e, **{q: e[q] * k if e[q] is not None else None for q in ("w0", "w_rated")})


def envelope_at(option, basis, stem=""):
    """The `voltage_sensitivity` block of one option: the envelope u at 48 V, 43.2 V and 39 V (13S empty). 9999 = a sample past the no-load speed."""
    if stem.startswith("leg-hip"):
        return json.loads((PKG / "data/derived/leg_hip.json").read_text())["voltage_sensitivity"][option["id"]]
    r = {f"u_{str(v).replace('.', 'p')}v": rows_for(option, basis, v)["envelope"].get("u") for v in VOLTS}
    v0 = entry(option["motor"]["catalog"])["voltage"]
    r["rule"] = ("no-load and rated speeds x V/48 at constant torque, two-point line" if v0 == 48 else f"not rescaled: the entry is rated at {v0} V and runs from its own {v0} V supply")
    return r


def reported_voltage(oid):
    """-> (the option's `voltage_sensitivity` block, the sentence for its note), read from data/derived/voltage_sensitivity.json."""
    v = json.loads((PKG / "data/derived/voltage_sensitivity.json").read_text())[oid]
    t = lambda x: "past the motor's top speed" if x is None or x >= 9999 else f"{x:.2f}"
    b = dict(u_envelope_48v=v["u_48v"], u_envelope_43p2v=v["u_43p2v"], u_envelope_39v=v["u_39v"], gates=False, rule=v["rule"], script="scripts/margins.py", derived=f"data/derived/voltage_sensitivity.json#{oid}")
    if v["rule"].startswith("not rescaled"): s = f"Envelope row on the unit's own supply ({v['rule'].split(': ')[1]}), "
    else: s = f"Envelope row at 48 V ({t(v['u_48v'])}); {t(v['u_43p2v'])} at 43.2 V and {t(v['u_39v'])} at 39 V (13S empty), "
    return b, s + "provisional until record 0028 sets the minimum bus voltage (adr-0009 D4)."


def rows_for(option, basis, volts=None):
    e = entry(option["motor"]["catalog"])
    if volts: e = at_voltage(e, volts)
    n = int(option["motor"].get("count", 1))
    dtv = option.get("drivetrain") or {}
    f = FACT[basis["class"]]
    t_rep = e["t_pk"] if e["frameless"] else e["t_cont"]
    res = {k: dict(u=None) for k in ("envelope", "recurring_peak", "tail", "thermal", "life")}
    res["life"] = dict(u=None, why="no life rating in the catalog entry (adr-0009 D6: reported unrated)")
    env_u, env_case, peaks_rec, tail_u, tail_case, rms_all, peak_as_rms = 0.0, None, [], 0.0, None, [], []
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
        # thermal: every case, `continuous` flag or not (adr-0009 D5(a)); single peaks enter at their peak
        if case.get("rms_torque") is not None and not dtv.get("premapped"):
            R, eta = float(dtv.get("ratio", 1.0)), float(dtv.get("efficiency", 1.0))
            rms = float(case["rms_torque"]) / (R * eta) / n
        elif trials and max(len(t) for t, _ in trials) > 1:
            rms = float(np.sqrt(np.mean(np.concatenate([t for t, _ in trials]) ** 2)))
        elif trials:
            rms = max(float(np.abs(t).max()) for t, _ in trials); peak_as_rms.append(case["name"])
        else: continue
        rms_all.append((rms, case["name"], rec))
    res["envelope"] = dict(u=round(env_u, 4) if math.isfinite(env_u) else 9999.0, case=env_case, cap=t_rep)
    if e["w0"] is None or e["w_rated"] is None:   # no boundary cited: the row does not close (adr-0009 D6)
        res["envelope"] = dict(u=None, why="the catalog entry cites no speed points, so there is no boundary (adr-0009 D6)")
    if peaks_rec:
        p95, mx = float(np.percentile(peaks_rec, 95)), float(max(peaks_rec))
        res["recurring_peak"] = dict(u=round(f["recurring_peak"] * p95 / t_rep, 4), p95=round(p95, 3), max=round(mx, 3), trials=len(peaks_rec))
    else:
        res["recurring_peak"] = dict(u=None, why="no recurring case in the load basis")
    res["tail"] = dict(u=round(tail_u, 4) if math.isfinite(tail_u) else 9999.0, case=tail_case, cap=e["t_pk"])
    uth = lambda x: round(f["thermal"] * x / e["t_cont"], 4)
    if any(r for _, _, r in rms_all):
        rms_best, rms_case, _ = max(x for x in rms_all if x[2])
        res["thermal"] = dict(u=uth(rms_best), rms=round(rms_best, 3), case=rms_case, copper_w=round(rms_best ** 2 / (e["km"] * e["gear"]) ** 2, 1) if e["km"] else None,
                              by_case={c: uth(x) for x, c, r in rms_all if r}, u_with_rare_cases=uth(max(x for x, _, _ in rms_all)))
        if peak_as_rms: res["thermal"]["note"] = "every case is continuous (adr-0009 D5(a)); entered with the single peak as the RMS, an upper bound: " + ", ".join(peak_as_rms)
    else:
        res["thermal"] = dict(u=None, why="no recurring case in the load basis")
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
    vf = PKG / "data/derived/voltage_sensitivity.json"
    volt = json.loads(vf.read_text()) if vf.is_file() else {}
    for f in sorted((PKG / "data/shortlists").glob("*.yaml")):
        if a.only and f.stem != a.only: continue
        d = yaml.safe_load(f.read_text())
        key = d["load_basis"]["rows"].split("#", 1)[1]
        out = {}
        for o in d.get("options") or []:
            out[o["id"]] = r = rows_for(o, basis[key])
            volt[o["id"]] = envelope_at(o, basis[key], f.stem)
            print(f"{o['id']:40s} env {r['envelope'].get('u')} peak {r['recurring_peak'].get('u')} tail {r['tail']['u']} thermal {r['thermal'].get('u')}")
        (PKG / f"data/derived/margins/{f.stem}.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    live = {o["id"] for f in (PKG / "data/shortlists").glob("*.yaml") for o in yaml.safe_load(f.read_text()).get("options") or []}
    vf.write_text(json.dumps({k: v for k, v in volt.items() if k in live}, indent=1, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
