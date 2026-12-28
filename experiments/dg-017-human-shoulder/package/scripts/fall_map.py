"""dg-017, memo 167e: how far her hanging arm and each shoulder drive push into her ribs for every place a side fall can put the shoulder: straight in, and in with a slide forward or back round the chest.
Joint at 175.5 mm (DG017_JOINT_IN=17). The fixed drive is memo 166d's, read from data/in17/fixed-drive-166d.json. Rib depth is to 2 mm clear. A drive may turn up to 60 degrees about an upright line through the joint;
each place takes its best turn by itself, so the turn from one place to the next is not checked. Usage: fall_map.py <hinge fit name>; writes data/in17/fall_map.json."""
import json, sys
from pathlib import Path
import numpy as np
from fit import samp, SJC, ring
from motors import frame
from sidefall import solids, upright, SPH
HOME = Path(__file__).resolve().parents[1]
IN, FWD, TURN = np.arange(0, 61, 5.0), np.arange(-60, 81, 10.0), np.arange(-60, 61, 6.0)


def cyl(o, w, lo, hi, r):
    w = np.array(w) / np.linalg.norm(w); return o + ring(r, (hi - lo) / 2, 4.0) @ frame(w).T + (lo + hi) / 2 * w


def fixed_drive():
    d = json.loads((HOME / "data/in17/fixed-drive-166d.json").read_text()); c1, c2 = np.array(d["pitch_axis_mm"]), np.array(d["roll_axis_mm"])
    return np.vstack([cyl(c1, d["pitch_axis_dir"], *x) for x in d["fixed"] + d["carried"]] + [cyl(c2, d["roll_axis_dir"], *x) for x in d["roll_steps"]] + [d["R_ball"] * SPH])


def core(out, fwd, r=22.0, lo=25.0, hi=230.0):
    """The arm's hard core, `out` degrees away from her side and `fwd` degrees forward of hanging."""
    a, b = np.radians(out), np.radians(fwd); return cyl(np.zeros(3), [np.sin(b) * np.cos(a), -np.sin(a), -np.cos(b) * np.cos(a)], lo, hi, r)


def dent(P, t, s, a=0.0):
    return max(0.0, 2.0 - float(samp("wall", SJC + P @ upright(a).T + [s, t, 0]).min()))


if __name__ == "__main__":
    H = solids(sys.argv[1]); F = fixed_drive(); hinge = np.vstack([v for k, v in H.items() if k != "tube"]); out = {"in_mm": IN.tolist(), "forward_mm": FWD.tolist(), "dent_mm": {}}
    ARMS = {f"arm {o} out {f} forward": core(o, f) for o, f in ((0, 0), (8, 0), (20, 0), (0, 30), (0, 60), (0, 90), (8, 30), (0, -30))}
    for k, P in ARMS.items():
        out["dent_mm"][k] = [[round(dent(P, t, s), 1) for t in IN] for s in FWD]
    for k, P in {"fixed drive": F, "hinge drive": hinge}.items():
        A = np.array([[[dent(P, t, s, a) for a in TURN] for t in IN] for s in FWD]); out["dent_mm"][k + ", not turned"] = A[:, :, 10].round(1).tolist(); out["dent_mm"][k + ", best turn"] = A.min(2).round(1).tolist(); out[k + " best turn deg"] = TURN[A.argmin(2)].tolist()
    out["dent_mm"]["hinge tube, not turned"] = [[round(dent(H["tube"], t, s), 1) for t in IN] for s in FWD]
    (HOME / "data/in17/fall_map.json").write_text(json.dumps(out))
    for k, v in out["dent_mm"].items():
        print(k); print("fwd\\in", IN[::3].astype(int)); [print(int(s), np.array(r)[::3].round().astype(int)) for s, r in list(zip(FWD, v))[::2]]
