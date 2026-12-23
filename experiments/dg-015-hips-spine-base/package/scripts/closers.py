"""closers.py (dg-015): the smallest change that closes each tangent-screw drive's miss, one change at a time, motor in line, at the best
in-line shaft place of data/refined.json. Changes to a part only: the motor housing's diameter or length (both `[estimate]` in this
package) and the room at the hip joints. Each drive alone. 5 degree steps, spread over 4 processes.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/closers.py
Writes package/data/closers.json.
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402
import cases as c  # noqa: E402

BASE = {"fe": (80.0, 48.0), "side": (80.0, 30.0)}


def one(job):
    kind, name, shaft, r, motor = job
    F = rf.cached()["M"]
    kw = dict(y0s=(-10, -5, 0, 5, 10), arc="shared") if kind == "fe" else {}
    b = c.best_band(kind, shaft, F, r, "perineum", (40.0,) if kind == "fe" else (35.0, 45.0), ("inline",), step=5, motor=motor, **kw)
    return kind, name, {"slack_mm": round(float(b[0]), 1), "binds": list(b[1]), "joint_room_mm": r, "motor_mm": list(motor)}


def main() -> int:
    A = json.loads((f.PKG / "data/refined.json").read_text(encoding="utf-8"))["at_the_best_shaft_place_for_the_in_line_motor"]
    jobs = []
    for kind, sh in (("fe", A["forward_back_shaft"]), ("side", A["side_shaft"])):
        d, L = BASE[kind]
        for name, r, m in [("as is", 53.3, (d, L)), ("motor housing 74 across", 53.3, (74.0, L)), ("motor housing 70 across", 53.3, (70.0, L)),
                           ("motor 10 mm shorter", 53.3, (d, L - 10)), ("joint rooms 45", 45.0, (d, L)), ("joint rooms 35", 35.0, (d, L)),
                           ("no joint rooms", 0.0, (d, L)), ("motor 74 across and joint rooms 45", 45.0, (74.0, L))]:
            jobs.append((kind, name, tuple(sh), r, m))
    with Pool(4) as pool:
        res = pool.map(one, jobs, chunksize=1)
    doc = {"schema": "dg-015-closers/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/closers.py",
           "shafts": {"fe": A["forward_back_shaft"], "side": A["side_shaft"]}, "fe": {}, "side": {}}
    for kind, name, v in res:
        doc[kind][name] = v
        print(f"{kind:5s} {name:38s} {v['slack_mm']:+6.1f}  {v['binds']}")
    (f.PKG / "data/closers.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
