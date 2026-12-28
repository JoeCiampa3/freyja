"""dg-017, stage 2: which freedoms of a human's shoulder girdle does a machine need, so that the arm's top end goes where a human's does?

The human's shoulder centre is taken from memo 166's two sources (12 people, Zhang 2020; one recorded person), already in Freyja's chest frame and size, so the
numbers compare one to one with memo 166's 36, 53 and 77 mm. Mechanisms are compared with every motor at its best setting in each pose: what is left is what the
mechanism cannot do. `strut` = a rigid collarbone turning about one point at the breastbone. Writes data/paths.json."""
import json, os, sys
from pathlib import Path
import numpy as np
from scipy.optimize import minimize, differential_evolution
HERE = Path(__file__).resolve().parent; PKG = HERE.parent; ROOT = HERE.parents[3]
sys.path[:0] = [str(PKG / "vendor")]
from motion import AX, Human, POSES, direction, human, robot, SJC, NOTCH  # noqa: E402
if os.environ.get("DG017_JOINT_IN"):                                    # memo 167c: her joint this many mm further in; every script then reads and writes $DG017_VIEW, a folder move_joint.py makes
    SJC = SJC + np.array([0, float(os.environ["DG017_JOINT_IN"]), 0]); PKG = Path(os.environ["DG017_VIEW"])
P25 = next(np.array(r["node_mm"]) for r in json.loads((ROOT / "data/shoulder/room.json").read_text())["m4"]["rows"] if r["c_mm"] == 25.0)
h = Human(); GRID = [(e, p) for e in range(0, 151, 15) for p in (0, 30, 60, 90)]


def rot(a, t):
    a = a / np.linalg.norm(a); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def targets(src, poses):
    return np.array([SJC + human(h, e, p, src) for e, p in poses])


def strut(T, P=P25, C=SJC):
    """Two freedoms: the nearest point of a sphere about the breastbone joint. Returns the miss, elevation and retraction (deg, from rest)."""
    v = T - P; R = np.linalg.norm(C - P); L = np.linalg.norm(v, axis=1); f = lambda w: (np.degrees(np.arcsin(w[..., 2] / np.linalg.norm(w, axis=-1))), np.degrees(np.arctan2(-w[..., 0], -w[..., 1])))   # noqa: E731
    e, r = f(v); e0, r0 = f(C - P); return abs(L - R), e - e0, r - r0


def hinge_err(ax, T, P=P25, C=SJC):
    """One freedom: a hinge through the breastbone joint about axis `ax`; the best angle in each pose."""
    ax = ax / np.linalg.norm(ax); w = C - P; par = (w @ ax) * ax; a = w - par; b = np.cross(ax, a); v = T - P - par
    t = np.arctan2(v @ b, v @ a); X = np.cos(t)[:, None] * a + np.sin(t)[:, None] * b; return np.linalg.norm(v - X, axis=1), np.degrees(t)


def main():
    out = {"pivot_mm": P25.tolist(), "strut_mm": float(np.linalg.norm(SJC - P25)), "rows": {}}
    names = [n for n, *_ in POSES]; pp = [(e, p) for _, e, p in POSES]
    TG = {s: targets(s, GRID) for s in ("group", "subject")}
    f = lambda a: sum(hinge_err(np.array([np.sin(a[0]) * np.cos(a[1]), np.sin(a[0]) * np.sin(a[1]), np.cos(a[0])]), TG[s])[0].mean() for s in TG)   # noqa: E731
    a = differential_evolution(f, [(0, np.pi), (0, np.pi)], seed=0).x; ax1 = np.array([np.sin(a[0]) * np.cos(a[1]), np.sin(a[0]) * np.sin(a[1]), np.cos(a[0])])
    out["one_hinge_axis"] = ax1.round(3).tolist()
    m166 = json.loads((HERE.parent / "vendor/data/mech-7-1-0.json").read_text()); c1, c2 = np.array(m166["pitch_axis_mm"]), np.array(m166["roll_axis_mm"])
    for s in TG:
        T = targets(s, pp); H = T - SJC
        rows = {"fixed (today)": np.linalg.norm(H, axis=1), "memo 166 layout": np.array([np.linalg.norm(robot(direction(e, p), c1, c2) - x) for (e, p), x in zip(pp, H)])}
        rows["collarbone, elevation hinge only"] = hinge_err(np.array([1., 0, 0]), T)[0]; rows["collarbone, one tilted hinge"] = hinge_err(ax1, T)[0]
        d, e, r = strut(T); rows["collarbone, two hinges"] = d
        z = np.array([robot(direction(a_, b_), c1, c2) for a_, b_ in pp]); rows["memo 166 layout on a two-hinge collarbone"] = strut(T - z)[0]
        out["rows"][s] = {k: dict(zip(names, np.round(v, 1).tolist())) for k, v in rows.items()}
        ge, gr = strut(TG[s])[1:]; out["rows"][s]["mean over the grid"] = {"fixed": round(float(np.linalg.norm(TG[s] - SJC, axis=1).mean()), 1), "one tilted hinge": round(float(hinge_err(ax1, TG[s])[0].mean()), 1), "two hinges": round(float(strut(TG[s])[0].mean()), 1), "two hinges worst": round(float(strut(TG[s])[0].max()), 1)}
        out["rows"][s]["strut angles deg (elevation, retraction)"] = {n: [round(float(x), 1), round(float(y), 1)] for n, x, y in zip(names, e, r)}
        out["rows"][s]["strut range deg"] = {"elevation": [round(float(ge.min()), 1), round(float(ge.max()), 1)], "retraction": [round(float(gr.min()), 1), round(float(gr.max()), 1)]}
    (PKG / "data/paths.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
