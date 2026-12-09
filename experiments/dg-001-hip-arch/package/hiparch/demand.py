"""The hip demand as adr-0009 D1 defines it: cases, each a set of trials, each trial a time series of angle, speed and torque on the three
hip hinges sampled at the same instants.

A trial is one limb's stride of one subject (adr-0009 D3b: "a subject-stride in the gait data"); a stride of the export carries two, the right
and the left limb. Both enter as trials of the right module: the model's hinges are positive in flexion, adduction and internal rotation on both
sides (`checks/joint_polarity.yaml`; `sim/scenarios/gait/camargo_mapping.yaml`, "the model's own axes handle the left-right mirror"), so a left
trial in those signs is what the mirrored module sees (adr-0035 D7b).

Acceleration is not in the export. It is the derivative of the exported speed over the stride, taken spectrally because the retargeted cycle is
periodic and already low-passed at the spec's cutoff (6 Hz); it enters only the candidate's own inertia torque (adr-0009 D3).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

HINGES = ("hip_fe", "hip_aa", "hip_ier")
DATA = Path(__file__).resolve().parents[1] / "data"


@dataclass
class Case:
    name: str
    q: np.ndarray        # (trials, frames, 3) rad
    qd: np.ndarray       # rad/s
    qdd: np.ndarray      # rad/s^2
    tau: np.ndarray      # N m about the model hinges
    dt: np.ndarray       # (trials,) s per frame
    recurrence: str = "recurring"
    continuous: bool = True
    sizing: bool = True
    info: dict = field(default_factory=dict)

    @property
    def trials(self) -> int:
        return int(self.tau.shape[0])


def spectral_derivative(x: np.ndarray, period_s: np.ndarray) -> np.ndarray:
    """d/dt of a periodic signal sampled at F equal steps over one period, along axis 1; x is (trials, F, ...), period_s is (trials,)."""
    f = x.shape[1]
    k = np.fft.fftfreq(f, d=1.0 / f)  # cycles per period
    if f % 2 == 0:
        k[f // 2] = 0.0  # the Nyquist term has no defined derivative
    shape = (1, f) + (1,) * (x.ndim - 2)
    w = 2j * np.pi * k.reshape(shape) / np.asarray(period_s, float).reshape((-1, 1) + (1,) * (x.ndim - 2))
    return np.real(np.fft.ifft(np.fft.fft(x, axis=1) * w, axis=1))


def load_export(spec: str = "walk_treadmill", data_dir: Path | None = None) -> tuple:
    d = Path(data_dir or DATA)
    meta = json.loads((d / f"trials_{spec}.json").read_text(encoding="utf-8"))
    arr = np.load(d / f"trials_{spec}.npy")
    if list(arr.shape) != meta["shape"]:
        raise ValueError(f"trials_{spec}.npy is {arr.shape}, its json says {meta['shape']}")
    return arr.astype(np.float64), meta


def walking_cases(arr: np.ndarray, meta: dict, speeds=("1.4", "1.6"), basis: str = "a_filtered", sides=("right", "left")) -> dict:
    """One Case per speed. basis 'a_filtered': the three hinge torques of method A_filtered. basis 'dataset_direct_fe': the flexion torque
    replaced by the dataset's own moment per kg scaled to Freyja (per kg times Freyja's mass times the stride's leg-length ratio, the
    'dataset-direct' column of `sim/runs/ENVELOPE.md`); adduction and rotation stay A_filtered's."""
    if basis not in ("a_filtered", "dataset_direct_fe", "dataset_direct_all"):
        raise ValueError(basis)
    ch = meta["channels"]
    mass = float(meta["freyja_mass_kg"])
    out = {}
    for sp in speeds:
        sel = np.array([s["speed"] == sp for s in meta["strides"]])
        rows = [s for s in meta["strides"] if s["speed"] == sp]
        a = arr[sel]
        T = np.array([s["duration_s"] for s in rows], float)
        ratio = np.array([s["leg_length_ratio"] for s in rows], float)
        q, qd, tau, per, subj, side_of = [], [], [], [], [], []
        for side in sides:
            def col(kind, h):
                return a[:, :, ch.index(f"{h}_{side}.{kind}")]
            q.append(np.stack([col("q_rad", h) for h in HINGES], axis=2))
            qd.append(np.stack([col("qd_rad_s", h) for h in HINGES], axis=2))
            t = np.stack([col("tau_nm", h) for h in HINGES], axis=2)
            if basis != "a_filtered":
                dd = np.stack([col("tau_dataset_nm_per_kg", h) for h in HINGES], axis=2) * mass * ratio[:, None, None]
                if basis == "dataset_direct_fe":
                    t[:, :, 0] = dd[:, :, 0]
                else:
                    t = dd
            tau.append(t)
            per.append(T)
            subj += [s["subject"] for s in rows]
            side_of += [side] * len(rows)
        q, qd, tau, per = np.concatenate(q), np.concatenate(qd), np.concatenate(tau), np.concatenate(per)
        out[sp] = Case(name=f"walk_{sp}", q=q, qd=qd, qdd=spectral_derivative(qd, per), tau=tau, dt=per / q.shape[1],
                       sizing=sp in ("1.4", "1.6"), info={"basis": basis, "subject": subj, "side": side_of, "speed": sp})
    return out


def static_case(name: str, tau_fe_aa_ier, q_deg=(0.0, 0.0, 0.0)) -> Case:
    """A static case: one sample at zero speed (adr-0009 D1)."""
    z = np.zeros((1, 1, 3))
    return Case(name=name, q=np.radians(np.asarray(q_deg, float)).reshape(1, 1, 3), qd=z.copy(), qdd=z.copy(),
                tau=np.asarray(tau_fe_aa_ier, float).reshape(1, 1, 3), dt=np.ones(1), info={"static": True})
