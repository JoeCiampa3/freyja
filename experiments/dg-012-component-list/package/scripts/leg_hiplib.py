"""dg-012 leg: load the vendored hip code (vendor/dg-001-hip-arch) with its repo paths reset, and the 1.4 m/s cases on both torque bases.

Bases: `a_filtered` = the model's inverse dynamics; `dataset_direct_fe` = the dataset's own flexion moment, adduction and rotation from A_filtered
(record 0010's "both bases"). sim/runs/ENVELOPE.md names the dataset's own sagittal moment as the sizing basis until the ankle gain is explained.
Statics: stand_static and rom_sweep, the largest |torque| of each hinge from the earlier goal (candidates.py STATIC, from sim/runs/DIGEST.md).
"""
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
sys.path.insert(0, str(PKG / "vendor/dg-001-hip-arch"))
from hiparch import catalog, chain, curves, demand, layouts, rows  # noqa: E402

catalog.REPO, catalog.CATALOG = REPO, REPO / "catalog/actuators"
curves.REPO, curves.CHARTS = REPO, REPO / "catalog/actuators/actuator-torque-curves"

BASES = ("dataset_direct_fe", "a_filtered")
STATIC = {"stand_static": (1.31, 0.60, 0.00), "rom_sweep": (35.64, 23.42, 0.01)}
ETA = layouts.CABLE_ETA          # 0.95, the shoulder's capstan figure, a design value with no source
SPEED_MARGIN = 0.90              # record 0010: the fastest sample at or below this share of the zero-torque speed
AKE90, AK10V3 = "cubemars-ake90-8-kv35", "cubemars-ak10-9-v3-kv60"


def walk(basis):
    arr, meta = demand.load_export("walk_1p4", PKG / "vendor/dg-001-hip-arch/data")
    return demand.walking_cases(arr, meta, speeds=("1.4",), basis=basis)["1.4"]


def cases(basis):
    return [walk(basis)] + [demand.static_case(k, v) for k, v in STATIC.items()]


def turned(basis, phi):
    return [chain.to_chain(c, phi) for c in cases(basis)]


def port(case, k, n, unit, eta=ETA):
    """(torque, speed) at the unit's output for mechanism axis k (0, 1, 2) through ratio n: efficiency by power flow, then the unit's inertia."""
    lay = layouts.Layout("one", np.diag([n, n, n]), [unit] * 3, [eta] * 3, ["1", "2", "3"])
    t, w = rows.port_trials(case, lay)
    return t[:, :, k], w[:, :, k]


def score(unit, tc, k, n, eta=ETA):
    """The worst of every closing row over the cases, with the envelope row's stride share on the walk."""
    out = {}
    for c in tc:
        t, w = port(c, k, n, unit, eta)
        r = rows.unit_rows(unit, t, w, c.dt)
        for q in rows.CLOSING:
            if r[q] > out.get(q, -1):
                out[q] = r[q]
        if c.name.startswith("walk"):
            e = rows.envelope_per_trial(unit, t, w)
            out.update(share_over=float((e > 1).mean()), strides_over=int((e > 1).sum()), strides=len(e), subjects_over=len({s for s, x in zip(c.info["subject"], e) if x > 1}),
                       peak_p95=r["peak_p95_nm"], peak_max=r["peak_max_nm"], rms=r["rms_nm"], speed_share=r["u_speed"], second_worst=float(np.sort(e)[-2]), p95_of_strides=float(np.percentile(e, 95)))
    out["u"] = max(out[q] for q in rows.CLOSING)
    return out
