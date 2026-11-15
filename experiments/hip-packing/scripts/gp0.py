"""Gate G-P0: oracle and surrogate speed on 10-part candidates with the 590-pose sweep, and the surrogate's agreement with the oracle on 50 random candidates.

    python experiments/hip-packing/scripts/gp0.py [--n 50] [--seed 20261115] [--out experiments/hip-packing/results]

Writes <out>/gp0.json (the margins and differences: deterministic) and <out>/gp0_timing.json (durations; they vary run to run). A candidate is five pelvis parts above the hip
plane and five thigh parts below it, random primitives within about 90 mm of the HJC, so most pairs come within reach over the sweep and many overlap: the agreement is tested
where it is hardest, not only near zero.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
import time
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXP), str(EXP.parents[1])]

import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

from hippack import candidate as cd  # noqa: E402
from hippack import oracle_bridge, scoring  # noqa: E402


def random_candidate(rng, ctx, i) -> cd.Candidate:
    h = ctx.kin.hjc
    parts = []
    for k in range(10):
        level = 0 if k < 5 else 3
        kind = ["cylinder", "capsule", "box"][int(rng.integers(0, 3))]
        if kind == "box":
            shape = {"type": "box", "half": [float(v) for v in rng.uniform(5, 25, 3).round(3)]}
        else:
            shape = {"type": kind, "radius": float(round(rng.uniform(5, 25), 3)), "length": float(round(rng.uniform(10, 60), 3))}
        off = rng.uniform([-70, -60, 5], [70, 40, 90]) if level == 0 else rng.uniform([-60, -50, -180], [60, 50, -10])
        R = Rotation.from_rotvec(rng.normal(size=3)).as_matrix()
        parts.append(cd.Part(name=f"c{i}_{'p' if level == 0 else 't'}{k}", level=level, shape=shape, R=R, t=h + off, clearance_mm=2.0, role="test"))
    return cd.Candidate(parts=parts, axes=ctx.kin.model_axes)


def surrogate_pairs(c, ctx, v):
    chain = ctx.kin.chain(c.axes)
    out = []
    spine = {s.name: s for s in ctx.spine}
    for e in v["pairs"]:
        A = c.part(e["pair"][0])
        if e["term"] == "self":
            B, mirror = c.part(e["pair"][1]), False
        elif e["term"] == "reserved":
            B, mirror = spine[e["pair"][1]], False
        else:
            B, mirror = c.part(e["pair"][1][: -len("_mirror")]), True
        clr = max(A.clearance_mm, B.clearance_mm)
        rel = np.eye(3)[None] if mirror else scoring._rel(chain, A.level, B.level)
        d = scoring.pair_distance(A, B, rel, ctx.kin.hjc, clr, exact=True, mirror_b=mirror)
        out.append({**e, "surrogate_margin_mm": d["distance_mm"] - clr, "diff_mm": d["distance_mm"] - clr - e["oracle_margin_mm"]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=20261115)
    ap.add_argument("--out", default=str(EXP / "results"))
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    ctx = scoring.Context.load()
    rng = np.random.default_rng(a.seed)
    rows, timing = [], []
    for i in range(a.n):
        c = random_candidate(rng, ctx, i)
        t0 = time.perf_counter()
        s = scoring.score(c, ctx)
        t1 = time.perf_counter()
        with tempfile.TemporaryDirectory() as td:
            v = oracle_bridge.verify(c, ctx, td)
        t2 = time.perf_counter()
        pairs = surrogate_pairs(c, ctx, v)
        t3 = time.perf_counter()
        skin = [{**k, "diff_mm": k["surrogate_margin_mm"] - k["oracle_margin_mm"]} for k in v["skin"]]
        worst = max([abs(k["diff_mm"]) for k in skin] + [abs(p["diff_mm"]) for p in pairs])
        rows.append({"candidate": i, "score": round(s["score"], 4), "oracle_feasible": v["feasible"], "max_abs_diff_mm": round(worst, 4),
                     "skin": [{k2: (round(v2, 4) if isinstance(v2, float) else v2) for k2, v2 in k.items()} for k in skin],
                     "pairs": [{k2: (round(v2, 4) if isinstance(v2, float) else v2) for k2, v2 in p.items()} for p in pairs]})
        timing.append({"candidate": i, "surrogate_score_s": t1 - t0, "oracle_s": t2 - t1, "surrogate_exact_pairs_s": t3 - t2})
        print(f"candidate {i}: score {s['score']:.1f}, oracle {t2 - t1:.1f} s, surrogate {t1 - t0:.2f} s (exact pairs {t3 - t2:.1f} s), max |diff| {worst:.3f} mm", flush=True)
    allskin = [k["diff_mm"] for r in rows for k in r["skin"]]
    allpair = [p["diff_mm"] for r in rows for p in r["pairs"]]
    summary = {"candidates": a.n, "seed": a.seed, "voxel_mm": ctx.env.voxel_mm, "sweep_poses": int(len(ctx.kin.angles_deg)),
               "skin_margins": len(allskin), "pair_margins": len(allpair),
               "max_abs_diff_skin_mm": round(float(np.max(np.abs(allskin))), 4), "max_abs_diff_pairs_mm": round(float(np.max(np.abs(allpair))), 4),
               "signed_diff_range_mm": [round(float(min(allskin + allpair)), 4), round(float(max(allskin + allpair)), 4)],
               "all_within_voxel": bool(max(np.max(np.abs(allskin)), np.max(np.abs(allpair))) <= ctx.env.voxel_mm)}
    (out / "gp0.json").write_text(json.dumps({"summary": summary, "rows": rows}, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    tsum = {k: {"median": float(np.median([t[k] for t in timing])), "max": float(np.max([t[k] for t in timing]))} for k in ("surrogate_score_s", "oracle_s", "surrogate_exact_pairs_s")}
    (out / "gp0_timing.json").write_text(json.dumps({"summary": tsum, "rows": timing}, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, indent=1))
    print(json.dumps(tsum, indent=1))
    return 0 if summary["all_within_voxel"] else 1


if __name__ == "__main__":
    sys.exit(main())
