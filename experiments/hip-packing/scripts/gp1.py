"""Gate G-P1's numbers for the memo: the mutation candidates' violations with each term on and off, and the 20 perturbations of (d). The pass/fail is the test suite's;
this records what the tests measured. Writes <out>/gp1.json (deterministic)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXP / "tests"), str(EXP), str(EXP.parents[1])]

import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

from hippack import scoring  # noqa: E402
import test_soundness as ts  # noqa: E402


def main():
    ctx = scoring.Context.load()
    ctx_spine = scoring.Context(kin=ctx.kin, env=ctx.env, spine=scoring.envelope.spine_parts())     # the reserved term's own test keeps the modules (memo 2)
    out = {"feasible_score": scoring.score(ts.feasible(ctx), ctx)["score"], "mutation": {}}
    for t in scoring.TERMS:
        cx = ctx_spine if t == "reserved" else ctx
        c = ts.only(t, cx)
        on, off = scoring.score(c, cx), scoring.score(c, cx, disabled=(t,))
        out["mutation"][t] = {"violation_mm": round(on["terms"][t]["violation"], 4), "score_on": round(on["score"], 4), "score_off": round(off["score"], 4),
                              "binding_terms": on["binding_terms"]}
    base = scoring.score(ts.near_boundary(ctx), ctx)
    s0 = base["score"]
    rng = np.random.default_rng(20261115)
    ch = []
    for i in range(20):
        c = ts.near_boundary(ctx)
        part = c.parts[i % 2]
        if i % 4 < 2:
            d = rng.normal(size=3)
            part.t = part.t + 0.5 * d / np.linalg.norm(d)
            kind = "translate 0.5 mm"
        else:
            ax = rng.normal(size=3)
            part.R = Rotation.from_rotvec(np.radians(0.5) * ax / np.linalg.norm(ax)).as_matrix() @ part.R
            kind = "rotate 0.5 deg"
        ch.append({"i": i, "part": part.name, "kind": kind, "delta_score_mm": round(scoring.score(c, ctx)["score"] - s0, 4)})
    out["perturbation"] = {"base_score": round(s0, 4), "base_terms": {t: round(v["violation"], 4) for t, v in base["terms"].items() if v["violation"] > 0},
                           "max_abs_delta_mm": max(abs(e["delta_score_mm"]) for e in ch), "voxel_mm": ctx.env.voxel_mm, "rows": ch}
    p = EXP / "results" / "gp1.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: v for k, v in out.items() if k != "perturbation"}, indent=1))
    print("perturbation:", {k: v for k, v in out["perturbation"].items() if k != "rows"})


if __name__ == "__main__":
    main()
