"""VENDORED from experiments/memo166-shoulder-shape/motion.py, unchanged but for the two path lines, so that the package runs alone."""
"""Memo 166, part 1: where a human's upper arm and elbow go, where today's single fixed shoulder centre puts Freyja's, and what offsets between the axes do.

Frame: thorax model frame, right arm, mm: x forward, y left, z up. Every position is the arm's top end (the point the upper arm turns about when she hangs
her arm) relative to where it is with the arm hanging. The robot points its upper arm the way the human does, so the elbow is off by the same vector.

Human path, first source: Zhang et al. 2020 (Sensors 20:3713), 12 people, the shoulder's centre against arm elevation, averaged over 16 planes, as a fraction
of the sternal-notch-to-shoulder distance. The planes differ, so the plane term comes from the second source.
Second source: arm raising recorded by Belli et al. (rmr-solver, one man, 3 repeats each forward and sideways), run through Seth's shoulder-blade model.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(HERE))
from frame import Axes, rot  # noqa: E402


class S:
    u1 = np.array(json.loads((ROOT / "data/shoulder/axis_search.json").read_text())["basins"][1]["u1"], float)


S.u1 = S.u1 / np.linalg.norm(S.u1)
AX = Axes(S)
SJC = np.array(json.loads((ROOT / "data/shoulder/room.json").read_text())["gates"]["G-B1"]["sjc_mm"])


def direction(elev, plane):
    """Upper arm direction from ISB elevation and plane (0 = out to the side, 90 = forward), right arm."""
    e, p = np.radians(elev), np.radians(plane)
    return np.array([np.sin(e) * np.sin(p), -np.sin(e) * np.cos(p), -np.cos(e)])


# ---- the human
def zhang(t, phase="raise"):
    """(medial-lateral, forward, up) fractions as printed (eq. 12 raising, 14 raising and lowering). Their x is lateral for the right arm, y forward, z up."""
    c = {"raise": ([-1.279e-8, -1.404e-7, -1.416e-3, -0.001883], [-1.095e-9, 4.275e-7, -5.57e-5, 1.352e-3, -0.009944], [-7.088e-8, 1.623e-5, 1.819e-3, 0.007573]),
         "both": ([-3.749e-8, 7.817e-6, -2.005e-3, -0.004244], [2.487e-8, -4.634e-6, -1.046e-3, 0.001629], [-1.091e-7, 2.518e-5, 1.122e-3, 0.005731])}[phase]
    return np.array([np.polyval(k, t) - np.polyval(k, 0) for k in c])


def _notch():
    """The sternal notch in the thorax frame: the pivot search's Dumas SUP landmark, on the midline."""
    r = json.loads((ROOT / "data/shoulder/room.json").read_text())["m4"]["rows"]
    p = min(r, key=lambda k: k["c_mm"])["node_mm"]
    return np.array([p[0], 0.0, p[2]])


NOTCH = _notch()
NOTCH_TO_SHOULDER = float(np.linalg.norm(SJC - NOTCH))


class Human:
    def __init__(self, tsm=HERE / "data/subject_paths.json"):
        d = json.loads(Path(tsm).read_text()); self.t = np.array(d["elevation_deg"], float)
        self.F, self.A = np.array(d["forward_mm"]), np.array(d["sideways_mm"])            # (n, 3), model frame, already scaled to her size

    def subject(self, elev, plane):
        """One person: interpolate sideways to forward with the plane angle (held outside 0 to 90)."""
        w = np.clip(plane, 0, 90) / 90.0; e = abs(elev)
        f = [np.interp(e, self.t, self.F[:, i]) for i in range(3)]; a = [np.interp(e, self.t, self.A[:, i]) for i in range(3)]
        return w * np.array(f) + (1 - w) * np.array(a)

    def group(self, elev, plane, phase="raise"):
        """Twelve people's average path plus this person's difference between planes."""
        z = zhang(elev, phase) * NOTCH_TO_SHOULDER
        mean = np.array([z[1], -z[0], z[2]])
        return mean + self.subject(elev, plane) - 0.5 * (self.subject(elev, 0) + self.subject(elev, 90))


# ---- the robot
def robot(d, c1, c2):
    """Displacement of the arm's top end. c1: a point on the pitch axis, c2: a point on the roll axis, both from today's centre with the arm hanging."""
    q1, q2 = AX.q_of(d); q1, q2 = float(q1[0]), float(q2[0])
    R1 = AX.Rp(q1); a2 = rot(AX.a2, q2)
    return c1 + R1 @ ((c2 - c1) + a2 @ (-c2))


POSES = [  # name, elevation, plane, source
    ("arm hanging", 0, 45), ("walking, arm back", 20, -90), ("walking, arm forward", 15, 90), ("reaching forward", 90, 80),
    ("hand to face", 60, 70), ("out to the side", 90, 10), ("overhead", 150, 45)]


def human(h, elev, plane, src="group"):
    if plane < 0:
        return np.zeros(3)                                    # behind the body: neither source covers it; a few mm at 20 degrees
    return getattr(h, src)(elev, plane)


def table(h, c1, c2, src="group"):
    return {n: robot(direction(e, p), c1, c2) - human(h, e, p, src) for n, e, p in POSES}


BASE_N = AX.n                                                 # the direction of a pitch-to-roll offset: square to both axes, turns with pitch
H0 = np.array([0, 0, -1.0]); OUT = np.cross(H0, AX.a2)        # the direction of a roll-to-twist offset with the arm hanging


def layout(path):
    """The pose table of a layout found by mech.py, both human sources, and how far the arm's top end moves from today's."""
    L = json.loads(Path(path).read_text()); c1, c2 = np.array(L["pitch_axis_mm"]), np.array(L["roll_axis_mm"]); h = Human()
    return {**{t: {k: round(float(np.linalg.norm(v)), 1) for k, v in table(h, c1, c2, t).items()} for t in ("group", "subject")}, "moved": {n: robot(direction(e, p), c1, c2).round(0).tolist() for n, e, p in POSES}}


def main():
    h = Human(); rng = {}
    print("notch", NOTCH.round(1), "distance", round(NOTCH_TO_SHOULDER, 1), "n", BASE_N.round(2), "a2", AX.a2.round(2), "out", OUT.round(2))
    for src in ("group", "subject"):
        print(src); [print(f"  {n:22s} fwd/left/up {human(h, e, p, src).round(0)}  |{np.linalg.norm(human(h, e, p, src)):.0f}|  q {np.degrees(np.r_[AX.q_of(direction(e, p))].ravel()).round(0)}") for n, e, p in POSES]
    R = {"today": {s: {k: v.round(1).tolist() for k, v in table(h, np.zeros(3), np.zeros(3), s).items()} for s in ("group", "subject")}, "offsets": []}
    for kind, vec in (("pitch-roll", BASE_N), ("roll-twist", OUT)):
        for a in (-20, -15, -10, -5, 5, 10, 15, 20):
            # the arm's top end stays where it is with the arm hanging; the axes move away from it
            c1, c2 = (a * vec, np.zeros(3)) if kind == "pitch-roll" else (a * vec, a * vec)
            row = {"kind": kind, "mm": a}
            for s in ("group", "subject"):
                T = table(h, c1, c2, s); row[s] = {k: round(float(np.linalg.norm(v)), 1) for k, v in T.items()}
            row["moved_by_offset"] = {n: round(float(np.linalg.norm(robot(direction(e, p), c1, c2))), 1) for n, e, p in POSES}
            R["offsets"].append(row)
    # best use of both offsets, each axis at most L from the arm's top end; the shift is linear in the two offsets, so this is a small convex fit
    X = [(e, p) for e in range(0, 151, 15) for p in range(0, 106, 15)]
    W = np.array([1.0 if e <= 108 else 0.5 for e, _ in X]); W /= W.sum()             # daily tasks stay under 108 degrees (Gates 2016)
    a1, b1 = np.linalg.svd(AX.u1[None])[2][1:], np.linalg.svd(AX.a2[None])[2][1:]
    A = np.array([np.c_[np.array([robot(direction(*x), v, np.zeros(3)) for v in a1]).T, np.array([robot(direction(*x), np.zeros(3), v) for v in b1]).T] for x in X])
    HH = {s: np.array([human(h, *x, s) for x in X]) for s in ("group", "subject")}
    err = lambda v, s: float(W @ np.linalg.norm(A @ v - HH[s], axis=1))             # noqa: E731
    R["best"] = {"mean_today_mm": {s: round(err(np.zeros(4), s), 1) for s in HH}}
    for L in (5, 10, 15, 20, 30, 45):
        lim = [{"type": "ineq", "fun": lambda v, i=i: L**2 - v[i] @ v[i]} for i in (slice(0, 2), slice(2, 4))]
        v = minimize(lambda v: err(v, "group") + err(v, "subject"), np.full(4, 0.1), constraints=lim, method="SLSQP", options={"maxiter": 300}).x
        c1, c2 = v[:2] @ a1, v[2:] @ b1
        R["best"][str(L)] = {"pitch_axis_mm": c1.round(1).tolist(), "roll_axis_mm": c2.round(1).tolist(), "axes_apart_mm": round(float((c2 - c1) @ AX.n), 1),
                             "mean_mm": {s: round(err(v, s), 1) for s in HH}, **{t: {k: round(float(np.linalg.norm(e)), 1) for k, e in table(h, c1, c2, t).items()} for t in HH}}
    # how many of the 16 single offsets bring each pose nearer the human's
    R["nearer"] = {s: {n: int(sum(r[s][n] < np.linalg.norm(R["today"][s][n]) - 0.05 for r in R["offsets"])) for n, *_ in POSES} for s in HH}
    (HERE / "data/motion.json").write_text(json.dumps(R, indent=1))
    print("today", {k: round(float(np.linalg.norm(v))) for k, v in R["today"]["group"].items()})
    for r in R["offsets"]:
        print(r["kind"], r["mm"], r["group"], "| moved", r["moved_by_offset"])
    print(R["nearer"]); [print(k, v) for k, v in R["best"].items()]

if __name__ == "__main__":
    main()
