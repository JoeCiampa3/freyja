"""
Demand adapters (adr-0035 D4): a demand file in its own format enters the map through an adapter, and the file itself is never rewritten.

An adapter returns `Trials`: the sample grid `s` (t / T, shared by every trial of the case), the kinematics rows (one per distinct motion: its
`T_s`, theta and omega on the entry coordinates, shape (n, samples)), and the trials (each names its kinematics row and carries tau, shape (n,
samples)). Every coordinate of a trial is sampled at the same instants (adr-0009 D1); an adapter checks that and refuses otherwise.

    trials/1             a JSON file holding exactly that shape (tests' fixtures)
    shoulder-demand/1    data/shoulder/demand.json's D3 trials on the gimbal axes (shoulder_adapter.py)
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .elements import DriveError


@dataclass
class Trials:
    s: np.ndarray
    kinematics: list                 # [{"id", "T_s", "theta", "omega", "meta": {...}}]
    trials: list                     # [{"kin", "tau", "meta": {...}}]
    checks: dict = field(default_factory=dict)
    files: list = field(default_factory=list)       # repo files the adapter read whole


def _check(tr: Trials, n: int, where: str):
    S = len(tr.s)
    for k in tr.kinematics:
        for key in ("theta", "omega"):
            if k[key].shape != (n, S):
                raise DriveError(f"{where}: kinematics {k['id']} {key} has shape {k[key].shape}, the entry takes ({n}, {S}): coordinates not sampled together")
        if not (k["T_s"] > 0):
            raise DriveError(f"{where}: kinematics {k['id']} has no duration, so no sample spacing")
    ids = {k["id"] for k in tr.kinematics}
    for i, t in enumerate(tr.trials):
        if t["kin"] not in ids:
            raise DriveError(f"{where}: trial {i} names kinematics {t['kin']}, which is absent")
        if t["tau"].shape != (n, S):
            raise DriveError(f"{where}: trial {i} tau has shape {t['tau'].shape}, the entry takes ({n}, {S})")


def trials_v1(drive, case: dict, n: int) -> Trials:
    rel = case["trials"]["source"]
    doc = json.loads((Path(drive.root) / rel).read_text(encoding="utf-8"))
    if doc.get("schema") != "trials/1":
        raise DriveError(f"{rel}: schema {doc.get('schema')!r}, trials/1 expected")
    kin = [{"id": k["id"], "T_s": float(k["T_s"]), "theta": np.array(k["theta"], float), "omega": np.array(k["omega"], float), "meta": {}}
           for k in doc["kinematics"]]
    trials = [{"kin": t["kin"], "tau": np.array(t["tau"], float), "meta": {"label": t.get("label")}} for t in doc["trials"]]
    tr = Trials(np.array(doc["s"], float), kin, trials, files=[rel])
    _check(tr, n, rel)
    return tr


ADAPTERS = {"trials/1": trials_v1}


def load(drive, case: dict, n: int) -> Trials:
    from . import shoulder_adapter  # noqa: F401  (registers shoulder-demand/1; imported here, it imports this module)
    name = case["trials"]["adapter"]
    if name not in ADAPTERS:
        raise DriveError(f"case {case['id']}: adapter {name!r} unknown (known: {', '.join(sorted(ADAPTERS))})")
    return ADAPTERS[name](drive, case, n)
