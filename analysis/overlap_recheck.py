"""Memo 136's shortfalls measured again (memo 148), printed only. Its runs read how deep two parts overlap on their outsides alone, so two motors about
one centre read as barely touching; memo 148 also counts the parts' middles (tools/placement/bodies.py core). A run that fits is not touched by this.

    python analysis/overlap_recheck.py score [segment ...]       the stored poses, measured both ways
    python analysis/overlap_recheck.py search pl.<id> [...]      the same contents searched again with the new measure
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement import rules as rl, runs, solve, verify  # noqa: E402


def bare():
    """[(content, its run file's document)] of memo 136's full runs that place something and do not fit."""
    rules = rl.load(ROOT)
    out = []
    for c in runs.all_contents(ROOT, rules):
        if not c.mounted:
            f = runs._have(ROOT, c, rules, runs.segment_inputs(ROOT, c.segment, rules, False), solve.Settings(), None)
            d = json.loads(f.read_text(encoding="utf-8"))
            if d["parts"] and d["slack_mm"] < 0:
                out.append((c, d))
    return rules, out


def state(problem, doc) -> list:
    X = []
    for i, p in enumerate(doc["parts"]):
        ch = next(j for j, h in enumerate(problem.choices[i]) if h.region == p["region"] and (h.names or {}) == p["shape_names"])
        X.append((Rotation.from_euler("xyz", p["rpy_deg"], degrees=True).as_matrix(), np.array(p["centre_mm"]), ch))
    return X


def main(argv) -> int:
    rules, rows = bare()
    spaces = {}
    for c, d in rows:
        if argv[0] == "score" and argv[1:] and c.segment not in argv[1:] or argv[0] == "search" and d["id"] not in argv[1:]:
            continue
        sp = spaces.setdefault(c.segment, None) or runs.load_space(ROOT, c.segment, rules, None, False)
        spaces[c.segment] = sp
        problem, _ = rl.build(c, rules, sp)
        problem.core = True
        if argv[0] == "score":
            print(d["id"], c.segment, f"stored {d['slack_mm']:+.1f}, with the parts' middles {verify.slack(verify.margins(problem, state(problem, d))):+.1f}", flush=True)
        else:
            st = solve.Settings()
            runs.solo(problem, st)
            best = max(verify.slack(verify.margins(problem, X)) for sd in runs.SEEDS for X, _ in problem.search(sd, st)[:runs.VERIFIED])
            print(d["id"], c.segment, f"stored {d['slack_mm']:+.1f}, searched again {best:+.1f}", ", ".join(c.splits), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
