"""dg-004-ankle: checks of the package's own machinery. Run: python -m pytest experiments/dg-004-ankle/tests -q

The trials are checked against sim/runs/ENVELOPE.md by parsing its tracked rows (not by copying numbers here), and against the source json's
stride counts when git can read the source commit; the maps are checked on synthetic trials."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
ROOT = PKG.parents[2]
sys.path.insert(0, str(PKG))

import anklelib as al  # noqa: E402

ENVELOPE = ROOT / "sim" / "runs" / "ENVELOPE.md"
SPEEDS = ("0.5", "1.4", "1.6")
ATOL = 0.06  # the table's 0.1 N m rounding (0.05) plus the int16 step of 0.01 N m


def _cells(line: str) -> list:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def envelope_rows() -> dict:
    """{(joint, speed): {"A": (p95, max)} or {"D": (mean, p95, max)}} for the ankle_pdflex rows of the two gait tables."""
    out: dict = {}
    for line in ENVELOPE.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| gait") or "ankle_pdflex_" not in line:
            continue
        c = _cells(line)
        speed = c[2].split()[0]
        if c[0] == "gait" and c[3] == "A_filtered":
            out.setdefault((c[1], speed), {})["A"] = (float(c[5]), float(c[6]))
        elif c[0] == "gait dataset-direct":
            out.setdefault((c[1], speed), {})["D"] = tuple(float(v) for v in re.split(r"\s*/\s*", c[3]))
    return out


def _source_stride_counts():
    try:
        raw = subprocess.run(["git", "show", "38013596ade61a933993807146d7bfa1112bd43f:experiments/dg-001-hip-arch/package/data/trials_walk_treadmill.json"],
                             cwd=ROOT, capture_output=True, check=True).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    strides = json.loads(raw)["strides"]
    return {sp: sum(s["speed"] == sp for s in strides) for sp in SPEEDS}


def test_trial_counts():
    """Two stride-limbs per subject-stride; against the source json when git can read it, else against the package json's own record."""
    meta = json.loads((PKG / "data" / "ankle_trials.json").read_text(encoding="utf-8"))
    src = _source_stride_counts() or {sp: meta["speeds"][sp]["subject_strides"] for sp in SPEEDS}
    for sp in SPEEDS:
        assert len(al.load_trials(sp)["T"]) == 2 * src[sp] == meta["speeds"][sp]["stride_limbs"]


def test_file_hashes():
    meta = json.loads((PKG / "data" / "ankle_trials.json").read_text(encoding="utf-8"))
    for sp in SPEEDS:
        e = meta["speeds"][sp]
        assert hashlib.sha256((PKG / "data" / e["file"]).read_bytes()).hexdigest() == e["sha256"]


def test_trials_reproduce_the_tracked_envelope_rows():
    """ENVELOPE.md's ankle_pdflex rows per side and speed: A_filtered |peak| p95 / max; dataset-direct |peak| mean / p95 / max."""
    env = envelope_rows()
    assert len(env) == 6 and all(set(v) == {"A", "D"} for v in env.values())
    for sp in SPEEDS:
        t = al.load_trials(sp)
        for side in ("right", "left"):
            r = t["side"] == side
            want = env[(f"ankle_pdflex_{side}", sp)]
            assert np.allclose(al.p95_max(al.trial_peaks(t["tau_pf_a"][r])), want["A"], atol=ATOL), (sp, side)
            d = al.trial_peaks(t["tau_pf_d"][r])
            assert np.allclose((d.mean(),) + al.p95_max(d), want["D"], atol=ATOL), (sp, side)


# ---------------------------------------------------------------------------------------------------------------- the maps, synthetic

def _trial(seed=0, n=3):
    rng = np.random.default_rng(seed)
    ph = np.linspace(0, 2 * np.pi, 100, endpoint=False)
    f = lambda a: a * np.sin(ph[None, :] * rng.integers(1, 4, (n, 1)) + rng.uniform(0, 6, (n, 1))) + rng.normal(0, 0.1 * a, (n, 100))  # noqa: E731
    return {"q_pf": f(0.3), "qd_pf": f(4.0), "tau_pf_a": f(100.0), "tau_pf_d": f(90.0), "q_ie": f(0.2), "qd_ie": f(3.0), "tau_ie": f(30.0),
            "T": rng.uniform(0.8, 1.2, n)}


MOT = {"J_output": 2e-3}


def test_map_2dof_diagonal_is_two_1dof_maps():
    tr, N, s = _trial(), 12.0, 0.7
    ports = al.map_2dof(tr, "A", s, (MOT, MOT), [[N, 0.0], [0.0, N]], 0.85, (1e-3, 5e-4))
    one = al.map_1dof(tr, "A", MOT, N, 0.85, 1e-3)
    tr_ie = {"q_pf": tr["q_ie"], "qd_pf": tr["qd_ie"], "tau_pf_a": s * tr["tau_ie"], "T": tr["T"]}
    two = al.map_1dof(tr_ie, "A", MOT, N, 0.85, 5e-4)
    for p, q in ((ports[0], one), (ports[1], two)):
        for key in ("torque", "load", "inertia", "omega", "motoring"):
            assert np.allclose(p[key], q[key]), key


def test_map_2dof_conserves_power_when_lossless():
    tr, s = _trial(1), 0.6
    jac = lambda qp, qi: np.stack([np.stack([20 + 5 * np.sin(qp), 3 + qi], -1), np.stack([-4 + np.cos(qi), 18 - 2 * qp], -1)], -2)  # noqa: E731
    m0 = {"J_output": 0.0}
    ports = al.map_2dof(tr, "D", s, (m0, m0), jac, 1.0)
    assert ports[0]["Jfull"].shape == tr["q_pf"].shape + (2, 2)
    p_act = sum(p["torque"] * p["omega"] for p in ports)
    assert np.allclose(p_act, tr["tau_pf_d"] * tr["qd_pf"] + s * tr["tau_ie"] * tr["qd_ie"])


def test_map_2dof_symmetric_differential():
    tr, a, b, s = _trial(2), 15.0, 9.0, 1.0
    m0 = {"J_output": 0.0}
    ports = al.map_2dof(tr, "A", s, (m0, m0), np.array([[a, b], [a, -b]]), 1.0)
    assert np.allclose(ports[0]["torque"], tr["tau_pf_a"] / (2 * a) + tr["tau_ie"] / (2 * b))
    assert np.allclose(ports[1]["torque"], tr["tau_pf_a"] / (2 * a) - tr["tau_ie"] / (2 * b))
    assert np.allclose(ports[0]["omega"], a * tr["qd_pf"] + b * tr["qd_ie"])


def test_map_2dof_efficiency_by_each_actuators_power_flow():
    """One actuator driving and the other driven at the same sample: the first's load is divided by eta, the second's multiplied."""
    tr = {"q_pf": np.zeros((1, 100)), "q_ie": np.zeros((1, 100)), "qd_pf": np.ones((1, 100)), "qd_ie": np.ones((1, 100)),
          "tau_pf_a": np.full((1, 100), 10.0), "tau_ie": np.full((1, 100), -30.0), "T": np.array([1.0])}
    m0 = {"J_output": 0.0}
    ports = al.map_2dof(tr, "A", 1.0, (m0, m0), np.eye(2), 0.8)
    assert np.allclose(ports[0]["torque"], 10.0 / 0.8) and np.allclose(ports[1]["torque"], -30.0 * 0.8)
