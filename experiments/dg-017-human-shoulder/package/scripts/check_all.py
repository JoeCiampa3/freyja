"""dg-017: the fits, which were searched on 72 arm directions, on all 799 required ones; and the hinge layout with its base locked but its axes where they are, as the arm goes everywhere. Writes data/check_all.json."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from fit import Fit, PKG


def one(a):
    name, moving = a; v = np.array(json.loads((PKG / f"data/fit/{name}.json").read_text())["v"]); r = Fit(moving, deg=1.0).evaluate(v, full=True)
    return name + (" (base locked)" if name[0] == "h" and not moving else ""), {k: r[k] for k in ("directions", "skin_out_worst_mm", "skin_out_hanging_mm", "skin_static_worst_mm", "directions_lost_pct", "rib_dent_worst_mm", "least_angle_arm_to_pitch_axis_deg")}


if __name__ == "__main__":
    N = [(p.stem, p.stem[0] == "h") for p in sorted((PKG / "data/fit").glob("*.json"))] + [(f"hinge-free-10-0-40x52x26-{s}", False) for s in (1, 2, 3, 4)]
    with ProcessPoolExecutor(4) as ex:
        out = dict(ex.map(one, N))
    (PKG / "data/check_all.json").write_text(json.dumps(out, indent=1)); [print(k, list(v.values())) for k, v in out.items()]
