"""
The map generator (adr-0035 D1, D4, D6(b), D7(c)): a drive file and its demand cases in, `drive-map/1` out.

Per case the demand enters at the hinges, or at the coupling's output when the drive file says the coupling reproduces it from hinge-axis states
(adr-0035 D4; `entry: coupling` names the test that admits it). Every element's output is kept, sample by sample: theta and omega once per
kinematics row (they depend on the motion only), tau per trial, and per friction variant from the first element with friction onward (adr-0035
D6(b)). The element's input is its upstream node's output, named in `chain`. A summary gives each element's ratio range and eta range over the
samples, and each port's torque and speed range; the map holds no statistic that depends on a candidate (adr-0009 D3).

`checks.power_balance` is G1 on every mapped sample: |P_out - P_in / eta| (driving) or |P_out - eta P_in| (driven) over max(|expected|, G1_ABS).
An element whose losses are not a single eta (a preloaded `bowden`) gives its expected output power itself, `expected_power`, by a route other than
its map's (the strand-by-strand tension chain against the map's closed form).

The output is deterministic: sorted keys, LF, no timestamps, numbers rounded as ROUND states.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from . import adapters, elements

MAP_SCHEMA_PATH = "docs/schemas/drive-map-1.schema.json"
VARIANTS = ("nominal", "bound")
G1_ABS = 1e-12            # W: the floor where both powers are numerically zero (a static hold, a zero torque)
ROUND = {"theta": 9,      # decimals kept in the file: rad (1e-9 rad), well below the demand's own 1e-4 rounding of its samples
         "omega": 7,      # rad/s
         "tau": 7,        # N m
         "extra": 5,      # N (cable tensions)
         "summary": 9}


def _rows(a, decimals):
    a = np.round(np.asarray(a, float), decimals) + 0.0          # + 0.0 turns -0.0 into 0.0
    return a.tolist()


def _range(a):
    a = np.asarray(a, float)
    return [float(np.min(a)), float(np.max(a))]


def _rnd(x, d=ROUND["summary"]):
    if isinstance(x, (list, tuple)):
        return [_rnd(v, d) for v in x]
    return float(np.round(float(x), d)) + 0.0


def residual(el, s_in, s_out, variant) -> float:
    p_in = np.einsum("is,is->s", s_in.tau, s_in.omega)
    p_out = np.einsum("is,is->s", s_out.tau, s_out.omega)
    expected = el.expected_power(s_in, variant) if hasattr(el, "expected_power") else None
    if expected is None:
        eta = el.efficiency(s_in.theta, variant)
        expected = np.where(p_in >= 0.0, p_in / eta, p_in * eta)
    return float(np.max(np.abs(p_out - expected) / np.maximum(np.abs(expected), G1_ABS)))


class Plan:
    """The drive file's chain as element instances, with each actuator's input row on the coupling's output."""

    def __init__(self, drive, side="right"):
        doc = drive.doc
        self.coupling = drive.element(doc["coupling"], side)
        c = doc["coupling"]
        self.outputs = list(c.get("outputs") or [c["id"]])
        if len(self.outputs) != self.coupling.n_out:
            raise elements.DriveError(f"{c['id']}: {len(self.outputs)} outputs named, the type has {self.coupling.n_out}")
        self.actuators = []
        for a in doc["actuators"]:
            if a["input"] not in self.outputs:
                raise elements.DriveError(f"actuator {a['id']}: input {a['input']!r} is not an output of {c['id']} ({self.outputs})")
            if a["port"] != a["chain"][-1]["id"]:
                raise elements.DriveError(f"actuator {a['id']}: the port {a['port']!r} is not the chain's last element")
            self.actuators.append((a, self.outputs.index(a["input"]), [drive.element(e, side) for e in a["chain"]]))


def _chain_states(chain, s0: elements.State):
    """Each element's output, per variant where friction has entered: [(element, {variant or None: (State in, State out)})]."""
    out, cur, varied = [], {None: s0}, False
    for el in chain:
        if el.friction and not varied:
            cur = {v: cur[None] for v in VARIANTS}
            varied = True
        step = {}
        for v, s in cur.items():
            o = el.map(s.theta, s.omega, s.tau, variant=v or "nominal")
            step[v] = (s, o)
        out.append((el, step))
        cur = {v: io[1] for v, io in step.items()}
    return out


def decade(worst: float) -> float:
    """The power of ten at or above a residual (0 stays 0), as the map writes `power_balance.max_relative` (memo 111): the residual itself is
    floating-point noise that differs between a Windows and a Linux build (1.25e-12 against 4.4e-12 for jnt.shoulder), its decade does not."""
    if worst <= 0.0:
        return 0.0
    return float(f"1e{int(np.ceil(np.log10(worst) - 1e-12)):d}")


def build(drive) -> dict:
    if drive.errors:
        raise elements.DriveError(f"{drive.rel} is not valid: " + "; ".join(drive.errors[:5]))
    doc = drive.doc
    plan = Plan(drive)
    c = doc["coupling"]
    n_hinges = len(doc["hinges"])
    worst = {"max_relative": 0.0, "at": None}
    summary: dict = {}
    ports: dict = {a["id"]: {"element": a["port"], "chain": [e["id"] for e in a["chain"]], "input": a["input"], "cases": {}} for a, _, _ in plan.actuators}
    cases, files, case_checks = {}, set(), {}

    def note_residual(el, s_in, s_out, v, where):
        r = residual(el, s_in, s_out, v or "nominal")
        if r > worst["max_relative"]:
            worst.update(max_relative=r, at=f"{where}/{el.id}" + (f"/{v}" if v else ""))

    def note_summary(el, J, eta_by_variant):
        s = summary.setdefault(el.id, {"type": el.type, "ratio": [], "eta": {}})
        if el.n_in == 1 and el.n_out == 1:
            s["ratio"].append(el.ratio(J))
        for v, e in eta_by_variant.items():
            s["eta"].setdefault(v, []).append(np.broadcast_to(np.asarray(e, float), (J.shape[0],)))

    for case in doc["cases"]:
        entry = case["entry"]
        n_entry = n_hinges if entry == "hinges" else plan.coupling.n_out
        tr = adapters.load(drive, case, n_entry)
        files.update(tr.files)
        case_checks[case["id"]] = tr.checks
        S = len(tr.s)
        kin_by_id = {k["id"]: k for k in tr.kinematics}
        kin_out, trial_out = {}, []
        for k in tr.kinematics:
            kin_out[k["id"]] = {"id": k["id"], "T_s": _rnd(k["T_s"]), "dt_s": _rnd(k["T_s"] / (S - 1)), **k.get("meta", {}), "theta": {}, "omega": {}}
        port_acc = {a["id"]: {} for a, _, _ in plan.actuators}
        for i, t in enumerate(tr.trials):
            k = kin_by_id[t["kin"]]
            ko = kin_out[t["kin"]]
            rec = {"index": i, "kin": t["kin"], **t.get("meta", {}), "tau": {}, "extras": {}}
            s_entry = elements.State(k["theta"], k["omega"], t["tau"])
            if entry == "hinges":
                s_c = plan.coupling.map(s_entry.theta, s_entry.omega, s_entry.tau)
                note_residual(plan.coupling, s_entry, s_c, None, f"{case['id']}/{i}")
                note_summary(plan.coupling, plan.coupling.jacobian(s_entry.theta), {"nominal": plan.coupling.efficiency(s_entry.theta)})
                ko["theta"]["hinges"], ko["omega"]["hinges"] = _rows(k["theta"], ROUND["theta"]), _rows(k["omega"], ROUND["omega"])
                rec["tau"]["hinges"] = _rows(t["tau"], ROUND["tau"])
            else:
                s_c = s_entry
            ko["theta"][c["id"]], ko["omega"][c["id"]] = _rows(s_c.theta, ROUND["theta"]), _rows(s_c.omega, ROUND["omega"])
            rec["tau"][c["id"]] = _rows(s_c.tau, ROUND["tau"])
            for a, row, chain in plan.actuators:
                s0 = elements.State(s_c.theta[row:row + 1], s_c.omega[row:row + 1], s_c.tau[row:row + 1])
                for el, step in _chain_states(chain, s0):
                    any_out = next(iter(step.values()))[1]
                    ko["theta"][el.id], ko["omega"][el.id] = _rows(any_out.theta, ROUND["theta"]), _rows(any_out.omega, ROUND["omega"])
                    taus, extras = {}, {}
                    for v, (s_in, s_out) in step.items():
                        note_residual(el, s_in, s_out, v, f"{case['id']}/{i}")
                        taus[v] = _rows(s_out.tau, ROUND["tau"])
                        for name, ch in s_out.extras.items():
                            extras.setdefault(name, {})[v] = _rows(ch, ROUND["extra"])
                    J = el.jacobian(next(iter(step.values()))[0].theta)
                    note_summary(el, J, {(v or "nominal"): el.efficiency(io[0].theta, v or "nominal") for v, io in step.items()})
                    rec["tau"][el.id] = taus[None] if None in taus else taus
                    if extras:
                        rec["extras"][el.id] = {n: (e[None] if None in e else e) for n, e in extras.items()}
                    if el.id == a["port"]:
                        acc = port_acc[a["id"]]
                        for v, (_, s_out) in step.items():
                            b = acc.setdefault(v or "nominal", {"tau": [np.inf, -np.inf], "omega": [np.inf, -np.inf]})
                            b["tau"] = [min(b["tau"][0], float(s_out.tau.min())), max(b["tau"][1], float(s_out.tau.max()))]
                            b["omega"] = [min(b["omega"][0], float(s_out.omega.min())), max(b["omega"][1], float(s_out.omega.max()))]
            if not rec["extras"]:
                del rec["extras"]
            trial_out.append(rec)
        for aid, acc in port_acc.items():
            ports[aid]["cases"][case["id"]] = {v: {"tau_Nm": _rnd(b["tau"]), "omega_rad_s": _rnd(b["omega"])} for v, b in acc.items()}
        cases[case["id"]] = {"recurrence": case["recurrence"], "entry": entry, "trials_from": case["trials"], "s": _rows(tr.s, ROUND["theta"]),
                             "n_trials": len(trial_out), "n_kinematics": len(kin_out),
                             "kinematics": [kin_out[k] for k in sorted(kin_out)], "trials": trial_out}
        if case.get("selection_note"):
            cases[case["id"]]["selection_note"] = case["selection_note"]

    summ = {}
    for eid, s in summary.items():
        e = {"type": s["type"], "eta_range": {v: _rnd(_range(np.concatenate(x))) for v, x in s["eta"].items()}}
        if s["ratio"]:
            e["ratio_range"] = _rnd(_range(np.concatenate(s["ratio"])))
        summ[eid] = e
    for el in [plan.coupling] + [e for _, _, ch in plan.actuators for e in ch]:
        extra = getattr(el, "summary_extra", None)
        if extra:
            summ.setdefault(el.id, {"type": el.type, "eta_range": {}}).update(extra)

    result = {
        "schema": "drive-map/1", "generated_by": f"tools/drives (fy drive map {doc['joint']})", "joint": doc["joint"],
        "drive_file": drive.rel, "hinges": doc["hinges"],
        "sides": {"authored": doc["authored_side"], "mirrored": [s for s in doc["sides"] if s != doc["authored_side"]],
                  "rule": "the left map equals the right one: adr-0025 D3's y-mirror with clinical senses preserved (adr-0035 D7(b)); G8 tests it"},
        "chain": _chain_doc(drive, plan), "cases": cases, "summary": summ, "ports": ports,
        "checks": {"power_balance": {"max_relative": decade(worst["max_relative"]), "at": worst["at"], "floor_W": G1_ABS, "rule": "adr-0035 D1, D8(a)"},
                   "adapter": case_checks},
        "rounding_decimals": dict(ROUND),
        "consumes": sorted(drive.read),
    }
    if hasattr(plan.coupling, "map_checks"):
        result["checks"].update(plan.coupling.map_checks(cases))
    for _, _, ch in plan.actuators:
        for el in ch:
            if hasattr(el, "map_checks"):
                result["checks"].update(el.map_checks(cases, doc))
    result["inputs"] = f"sha256:{inputs_hash(drive, sorted(files))}"
    return result


def _chain_doc(drive, plan) -> list:
    out = []
    doc = drive.doc
    specs = [(doc["coupling"], None)] + [(e, a["id"]) for a in doc["actuators"] for e in a["chain"]]
    for spec, aid in specs:
        if aid is None:
            upstream = "hinges"
        else:
            a = next(x for x in doc["actuators"] if x["id"] == aid)
            ids = [e["id"] for e in a["chain"]]
            k = ids.index(spec["id"])
            upstream = f"{doc['coupling']['id']}/{a['input']}" if k == 0 else ids[k - 1]
        params = {}
        for name, p in spec.get("params", {}).items():
            if set(p) == {"nominal", "bound"}:
                params[name] = {b: _param_doc(drive, p[b]) for b in ("nominal", "bound")}
            else:
                params[name] = _param_doc(drive, p)
        d = {"id": spec["id"], "type": spec["type"], "actuator": aid, "input": upstream, "params": params}
        for key in ("provisional", "note", "omits", "outputs"):
            if key in spec:
                d[key] = spec[key]
        out.append(d)
    return out


def _param_doc(drive, p) -> dict:
    d = {"unit": p["unit"], "value": drive.value(p)}
    for key in ("address", "source", "source_needed", "note"):
        if key in p:
            d[key] = p[key]
    return d


def inputs_hash(drive, extra_files=()) -> str:
    from thread import addr
    root = Path(drive.root)
    code = sorted(p.relative_to(root).as_posix() for p in (root / "tools" / "drives").glob("*.py"))
    files = sorted(set([drive.rel, *extra_files, *code, *getattr(drive, "code_files", [])]))
    digest = {"addresses": {a: addr.hash_value(v) for a, v in sorted(drive.read.items())},
              "files": {f: hashlib.sha256((root / f).read_bytes().replace(b"\r\n", b"\n")).hexdigest() for f in files}}
    return hashlib.sha256(addr.canonical(digest).encode("utf-8")).hexdigest()[:12]


def schema_errors(result: dict) -> list:
    import jsonschema
    root = Path(__file__).resolve().parents[2]
    schema = json.loads((root / MAP_SCHEMA_PATH).read_text(encoding="utf-8"))
    v = jsonschema.Draft202012Validator(schema)
    return [f"{'/'.join(str(x) for x in e.absolute_path) or '/'}: {e.message}" for e in v.iter_errors(json.loads(json.dumps(result)))]


def render(result: dict) -> str:
    """indent=1 JSON, except that each kinematics row and each trial is written on one line (size and diffs)."""
    r = json.loads(json.dumps(result))
    compact = {}
    for cid, case in r["cases"].items():
        for tag, lst in (("k", case["kinematics"]), ("t", case["trials"])):
            for i, v in enumerate(lst):
                key = f"@@{cid}{tag}{i}@@"
                compact[key] = json.dumps(v, sort_keys=True, separators=(",", ":"))
                lst[i] = key
    text = json.dumps(r, indent=1, sort_keys=True)
    for key, v in compact.items():
        text = text.replace(f'"{key}"', v, 1)
    return text + "\n"
