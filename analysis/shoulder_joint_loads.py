"""analysis/shoulder_joint_loads.py (memo 165): what the bearing of each shoulder axis carries, by how far it sits from the shoulder centre.

The force F and the moment M that the arm passes to the chest at the shoulder centre are the same whatever the motor axes. This script puts them on the
drive's axes (adr-0025 D2; pitch fixed in the chest, roll carried by it, twist along the upper arm) and, per axis with unit vector a:

    moment square to a     what the bearing resists by tilting; the part along a is the motor's
    radial, axial          F square to a, F along a
    at an offset s         the bearing's centre stands s along a from the shoulder centre, and carries M - s a x F there

Cases: `hold` (1 kg held still, the worst over every direction the arm must reach, every turn of the upper arm and every elbow angle), `strokes` (the
90 degree quick start and stop strokes of data/shoulder/demand.json at the two design speeds, recomputed here) and `moves` (the controller's simulated
movements, standing and walking at 0.5 m/s: moments from data/shoulder/arm_runs/<case>.json, forces from joint_force.json). Nothing here is assumed beyond
what those files hold. LEFT OUT, because they rest on a layout or a rule and not on a simulation: the pull of the drive cables on their wheels, the
motors at full torque, falls, 1.4 m/s walking, stumbles. Memo 165 gives them, marked as estimates.

`any_axis` is the largest |M| and |F|: no choice of axis directions can ask more of a bearing at the shoulder centre, so it outlives a change of architecture.

STALENESS. `inputs` hashes the values read (`read`): the first motor axis, the model's hinge axes, the arm's masses, the design speeds and payload, and the
files the moves come from. `python analysis/shoulder_joint_loads.py --check` recomputes the hash and exits 1, naming what moved.

    python analysis/shoulder_joint_loads.py [--check]       under a minute; writes data/shoulder/joint_loads.json (generated, tracked, no timestamps)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "tools"), str(ROOT / "sim" / "scripts")]

import shoulder_demand as sd  # noqa: E402

OUT = "data/shoulder/joint_loads.json"
DRIVE = "drives/jnt.shoulder.yaml"
FORCE = "data/shoulder/arm_runs/joint_force.json"
RUNS = {c: f"data/shoulder/arm_runs/{c}.json" for c in ("loaded", "unloaded")}
AXES = ("pitch", "roll", "twist")
OFFSETS_MM = (-60, -40, -30, -20, -10, 0, 10, 20, 30, 40, 60)     # + is along the axis as adr-0025 D3 points it: pitch up, back and outward; twist toward the shoulder
DIGITS = 3


def text_sha(rel) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]


def digest(d) -> str:
    return "sha256:" + hashlib.sha256(json.dumps(d, sort_keys=True).encode()).hexdigest()[:12]


def element():
    from shoulder_motor_class import gimbal_element
    return gimbal_element()


def speeds() -> dict:
    """The design rows' (speed, payload name), where the drive file reads them."""
    from thread import inputs as ti
    rows = "data/shoulder/inputs/packaging.yaml#/speed_rows"
    return {c: (float(ti.resolve(ROOT, f"{rows}/{c}/value/0")), str(ti.resolve(ROOT, f"{rows}/{c}/value/1"))) for c in RUNS}


def read(ctx, el) -> dict:
    """Everything the numbers rest on, by value where a value is read and by hash where a file is read whole."""
    return {"pitch_axis_u1": [float(x) for x in ctx.gimbal.u1_raw], "drive_file_pitch_axis_u1": [float(x) for x in el.g.u1_raw],
            "model_hinge_axes": [[float(x) for x in e] for e in el.e], "arm_segments": ctx.arm.seg, "axial_box_deg": [float(x) for x in ctx.axial_deg],
            "elbow_deg": [float(x) for x in ctx.elbow_deg], "arm_travel_deg": {k: float(v) for k, v in ctx.rom.items()}, "payload_kg": ctx.payload_kg,
            "speed_rows": {k: list(v) for k, v in speeds().items()}, "gravity": [float(x) for x in ctx.gravity],
            "files": {p: text_sha(p) for p in (FORCE, *RUNS.values(), "analysis/shoulder_joint_loads.py", "analysis/shoulder_demand.py", "data/shoulder/inputs/demand.yaml", "data/shoulder/inputs/axis_search.yaml")}}


def split(F, M, A, s_mm=0.0) -> dict:
    """F, M (n, 3) at the shoulder centre and the axes A (n, 3, 3: columns pitch, roll, twist) -> per axis (n, 3) radial N, axial N, moment N m."""
    out = {}
    for i, name in enumerate(AXES):
        a = A[:, :, i]
        m = M - s_mm / 1000.0 * np.cross(a, F)
        fa, ma = np.einsum("ni,ni->n", F, a), np.einsum("ni,ni->n", m, a)
        out[name] = np.column_stack([np.linalg.norm(F - fa[:, None] * a, axis=1), np.abs(fa), np.linalg.norm(m - ma[:, None] * a, axis=1)])
    return out


def peaks(series) -> dict:
    """series: [(label, F, M, A)] -> per axis the peaks at the centre, what acts with the largest moment, and the moment by offset."""
    top = {n: {"r": 0.0, "a": 0.0, "m": (-1.0,), "by": dict.fromkeys(OFFSETS_MM, 0.0)} for n in AXES}
    f_max = m_max = 0.0
    for label, F, M, A in series:
        f_max, m_max = max(f_max, np.linalg.norm(F, axis=1).max()), max(m_max, np.linalg.norm(M, axis=1).max())
        for s in OFFSETS_MM:
            for name, x in split(F, M, A, s).items():
                t = top[name]
                t["by"][s] = max(t["by"][s], x[:, 2].max())
                if s == 0:
                    t["r"], t["a"], k = max(t["r"], x[:, 0].max()), max(t["a"], x[:, 1].max()), int(x[:, 2].argmax())
                    if x[k, 2] > t["m"][0] + 1e-9:
                        t["m"] = (float(x[k, 2]), float(x[k, 0]), float(x[k, 1]), label)
    out = {n: {"radial_max_N": _r(t["r"]), "axial_max_N": _r(t["a"]), "moment_max_Nm": _r(t["m"][0]),
               "with_the_largest_moment": {"radial_N": _r(t["m"][1]), "axial_N": _r(t["m"][2]), "where": t["m"][3]},
               "moment_max_by_offset_Nm": {str(s): _r(v) for s, v in t["by"].items()}} for n, t in top.items()}
    return {**out, "any_axis": {"force_max_N": _r(f_max), "moment_max_Nm": _r(m_max)}}


def _r(x) -> float:
    return round(float(x), DIGITS)


def hold(ctx, payload_kg) -> list:
    rs = sd.required_set(ctx)
    phi, th = (np.concatenate([rs[n][i] for n in ("A1", "A2", "A3", "B1")]) for i in (0, 1))
    A = ctx.gimbal.axes(ctx.gimbal.ik(sd.anatomical(phi, th, np.zeros(len(phi)))))
    base, F = sd.Rz(np.radians(phi)) @ sd.Rx(-np.radians(th)), np.tile(-ctx.arm.mass(payload_kg) * ctx.gravity, (len(phi), 1))
    out = []
    for e in sd.grid(*ctx.elbow_deg, 15.0):
        p = ctx.arm.first_moment(e, payload_kg)
        for psi in sd.grid(*ctx.axial_deg, 15.0):
            r = np.einsum("nij,nj->ni", base, sd.Rz(np.radians(psi - phi)) @ p)
            out.append((f"elbow {e:g} deg, upper arm turned {psi:g} deg", F, -np.cross(r, ctx.gravity), A))
    return out


def stroke_loads(st, elbow, payload_kg) -> tuple:
    """F = sum m (a - g) and the moment of a rigid arm on one of demand.json's strokes."""
    p, m = st.R @ st.ctx.arm.first_moment(elbow, payload_kg), st.ctx.arm.mass(payload_kg)
    return np.cross(st.al, p) + np.cross(st.w, np.cross(st.w, p)) - m * st.ctx.gravity, st.moment(elbow, payload_kg)


def strokes(ctx, speed, payload) -> list:
    starts, amp = sd.stroke_starts(ctx)
    out = []
    for fam in sd.FAMILIES:
        for s0 in starts[fam]:
            st = sd.Stroke(ctx, fam, s0, amp, speed)
            for e in ctx.inp["swing"]["elbow"]["value"]:
                out.append((f"{fam} from {s0:g} deg, elbow {e:g} deg", *stroke_loads(st, float(e), ctx.payload_kg[payload]), st.A))
    return out


def moves(el, case) -> list:
    doc = json.loads((ROOT / RUNS[case]).read_text(encoding="utf-8"))
    force = json.loads((ROOT / FORCE).read_text(encoding="utf-8"))["cases"][case]
    kin, out = {k["id"]: k for k in doc["kinematics"]}, []
    for t, f in zip(doc["trials"], force):
        if t["label"] != f["label"]:
            raise SystemExit(f"{FORCE} and {RUNS[case]} do not hold the same runs: rerun analysis/shoulder_joint_force.py")
        th = np.array(kin[t["kin"]]["theta"])
        M = np.linalg.solve(np.swapaxes(el.hinge_matrix(th), 1, 2), np.array(t["tau"]).T[..., None])[..., 0]
        out.append((t["label"], np.array(f["force_N"]).T, M, el.gimbal_axes(el.h(th))))
    return out


def build() -> dict:
    ctx, el = sd.Context.load(ROOT), element()
    what = read(ctx, el)
    if what["pitch_axis_u1"] != what["drive_file_pitch_axis_u1"]:
        raise SystemExit("the drive file and the demand inputs name different pitch axes")
    A0 = ctx.gimbal.axes(np.zeros((1, 3)))[0]
    cases = {"hold_1kg": peaks(hold(ctx, ctx.payload_kg["design"]))}
    for c, (speed, payload) in speeds().items():
        cases[f"strokes_{c}"] = peaks(strokes(ctx, speed, payload))
        m = moves(el, c)
        cases[f"moves_{c}_standing"] = peaks([x for x in m if "standing" in x[0]])
        cases[f"moves_{c}_walking"] = peaks([x for x in m if "walking" in x[0]])
    worst = {}
    for name in AXES:
        rows = {k: v[name] for k, v in cases.items()}
        top = {k: max(rows, key=lambda c: rows[c][k]) for k in ("radial_max_N", "axial_max_N", "moment_max_Nm")}
        worst[name] = {**{k: rows[c][k] for k, c in top.items()}, "case": top,
                       "moment_max_by_offset_Nm": {str(s): max(r["moment_max_by_offset_Nm"][str(s)] for r in rows.values()) for s in OFFSETS_MM}}
    worst["any_axis"] = {k: max(v["any_axis"][k] for v in cases.values()) for k in ("force_max_N", "moment_max_Nm")}
    return {"schema": "shoulder-joint-loads/1", "generated_by": "analysis/shoulder_joint_loads.py", "inputs": digest(what), "read": what,
            "frame": "thorax model frame, right arm; offsets in mm along each axis from the shoulder centre, + as adr-0025 D3 points the axis",
            "axes_at_rest": {n: [round(float(x), 9) for x in A0[:, i]] for i, n in enumerate(AXES)},
            "left_out": ["drive cable pull", "motors at full torque", "falls", "walking faster than 0.5 m/s", "stumbles"], "worst": worst, "cases": cases}


def stale(doc: dict) -> list:
    """The names of what was read that no longer has the recorded value."""
    now, was, out = read(sd.Context.load(ROOT), element()), doc["read"], []
    now = json.loads(json.dumps(now))
    for k in sorted(set(now) | set(was)):
        if k == "files":
            out += [p for p in sorted(set(now[k]) | set(was.get(k, {}))) if now[k].get(p) != was.get(k, {}).get(p)]
        elif now.get(k) != was.get(k):
            out.append(k)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The shoulder bearings' loads on each motor axis.")
    ap.add_argument("--check", action="store_true", help="say whether the committed file is stale and write nothing")
    a = ap.parse_args(argv)
    if a.check:
        moved = stale(json.loads((ROOT / OUT).read_text(encoding="utf-8")))
        print(f"{OUT} is {'STALE: ' + ', '.join(moved) + ' changed' if moved else 'current'}")
        return 1 if moved else 0
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(build(), sort_keys=True, indent=1) + "\n")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
