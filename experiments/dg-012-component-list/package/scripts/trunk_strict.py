"""Two side checks on the reducer options: the kit scored as a geared unit (T_rep = T_cont), and the wave generator's inertia added.
Writes data/derived/trunk_strict.json."""
import json, sys
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
import margins as m
B = yaml.safe_load((m.PKG / "data/load_basis/trunk.yaml").read_text())
CAT = "catalog/actuators/cubemars-ro100-kv55-lite.md"
base, out = m.entry(CAT), {}
JIN = {"jnt.spine.fe": 1.96e-4, "jnt.spine.lat": 0.413e-4}      # CSG-32 and CSG-25 input inertia, kg m2, maker PDF (fetch-summary)
for ax in JIN:
    for eta in (0.70, 0.60):
        for strict in (False, True):
            m.entry = lambda p, ax=ax, strict=strict: dict(base, frameless=not strict, j_out=base["j_out"] + JIN[ax])
            r = m.rows_for(dict(motor=dict(catalog=CAT, count=1), drivetrain=dict(ratio=100, efficiency=eta)), B[ax])
            out[f"{ax} eta {eta} {'T_rep=T_cont' if strict else 'T_rep=T_mom'}"] = {k: r[k]["u"] for k in ("envelope", "recurring_peak", "tail", "thermal")}
(m.PKG / "data/derived/trunk_strict.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
for k, v in out.items(): print(k, v)
