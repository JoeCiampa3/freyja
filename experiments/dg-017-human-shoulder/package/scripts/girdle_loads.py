"""dg-017, stage 1: the torque, speed and power to move Freyja's collarbone and everything it carries.

The collarbone is a rigid strut from the breastbone joint P to the shoulder centre, two hinges at P: elevation (a level axis square to the strut) and
retraction (a vertical axis). It follows the human path of paths.py (both sources). The arm is the model's three segments with their inertia
(sim/models/freyja.xml), straight elbow, swung from hanging along a minimum-jerk stroke at the design peak speeds (222 deg/s empty, 180 with 1 kg), or
held. The strut and what rides on it is a point mass at the shoulder centre, `ride` kg, swept 0 to 2. Newton and Euler about P, so nothing about the
drive inside the shoulder matters. Writes data/girdle_loads.json."""
import json, sys, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
from paths import P25, SJC, ROOT, PKG, h, rot, strut, human, direction
G = np.array([0, 0, -9.81]); D0 = np.array([0, 0, -1.0]); N = 241
f3 = lambda s: np.array([float(v) for v in s.split()])                               # noqa: E731


def segments(payload):
    r = ET.parse(ROOT / "sim/models/freyja.xml").getroot(); B = {b.get("name"): b for b in r.iter("body")}; o = np.zeros(3); S = []
    for n in ("upper_arm_right", "forearm_right", "hand_right"):
        i = B[n].find("inertial"); o = o + (f3(B[n].get("pos")) if n != "upper_arm_right" else 0); a = f3(i.get("fullinertia"))
        S.append((float(i.get("mass")), o + f3(i.get("pos")), np.array([[a[0], a[3], a[4]], [a[3], a[1], a[5]], [a[4], a[5], a[2]]])))
    if payload:
        S.append((payload, S[-1][1].copy(), np.zeros((3, 3))))
    return S                                                                          # kg, m from the shoulder centre with the arm hanging, kg m2


def swing(d):
    v = np.cross(D0, d); s = np.linalg.norm(v); return np.eye(3) if s < 1e-9 else rot(v, np.arctan2(s, D0 @ d))


def path(e, p, src, follow):
    """Shoulder centre (m) with the strut on the human's path, and the strut's two angles (rad)."""
    if not follow:
        return SJC / 1000, np.zeros(2)
    T = (SJC + human(h, e, p, src))[None]; _, el, re = strut(T); v = T[0] - P25; R = np.linalg.norm(SJC - P25)
    return (P25 + v * R / np.linalg.norm(v)) / 1000, np.radians([el[0], re[0]])


def run(e, p, dt, S, src="group", follow=True, ride=1.0):
    """e, p: arrays over time (deg). Moment the hinges must supply about P, split on the two hinge axes and the strut's own axis."""
    C, A = zip(*(path(a, b, src, follow) for a, b in zip(e, p))); C = np.array(C); A = np.array(A); R = np.array([swing(direction(a, b)) for a, b in zip(e, p)]); P = P25 / 1000
    dd = (lambda X: np.gradient(np.gradient(X, dt, axis=0, edge_order=2), dt, axis=0, edge_order=2)) if dt else (lambda X: np.zeros_like(X))
    M = np.zeros((len(e), 3)); F = np.zeros((len(e), 3))
    if dt:
        dR = np.gradient(R, dt, axis=0, edge_order=2); W = np.einsum("tij,tkj->tik", dR, R); w = np.c_[W[:, 2, 1], W[:, 0, 2], W[:, 1, 0]]
    for m, c, I in S:
        X = C + np.einsum("tij,j->ti", R, c); f = m * (dd(X) - G); F += f; M += np.cross(X - P, f)
        if dt:
            H = np.einsum("tij,jk,tlk,tl->ti", R, I, R, w); M += np.gradient(H, dt, axis=0, edge_order=2)
    M += np.cross(C - P, ride * (dd(C) - G))
    u = (C - P) / np.linalg.norm(C - P, axis=1)[:, None]; ax_r = np.array([0, 0, 1.0]); ax_e = np.cross(u, ax_r); ax_e /= np.linalg.norm(ax_e, axis=1)[:, None]
    V = np.gradient(A, dt, axis=0, edge_order=2) if dt else np.zeros_like(A)
    # + elevation lifts: turning about ax_e by the right-hand rule raises u; retraction: a right arm (u to -y) going back turns by + about -z... signs handled by power
    te = np.einsum("ti,ti->t", M, ax_e); tr = -(M @ ax_r); return {"te": te, "tr": tr, "tx": np.einsum("ti,ti->t", M, u), "we": V[:, 0], "wr": V[:, 1], "F": np.linalg.norm(F, axis=1), "pw": te * V[:, 0] + tr * V[:, 1]}


def stroke(e0, e1, p0, p1, peak):
    """Minimum jerk; the arm's own turning rate peaks at `peak` deg/s."""
    s = np.linspace(0, 1, N); x = 10 * s ** 3 - 15 * s ** 4 + 6 * s ** 5; e, p = e0 + (e1 - e0) * x, p0 + (p1 - p0) * x
    D = np.array([direction(a, b) for a, b in zip(e, p)]); v = np.degrees(np.linalg.norm(np.gradient(D, s, axis=0, edge_order=2), axis=1)).max(); T = v / peak; return e, p, T / (N - 1), T


STROKES = [("raise forward to level", 0, 90, 80, 80), ("raise forward overhead", 0, 150, 80, 80), ("raise sideways to level", 0, 90, 10, 10), ("raise sideways overhead", 0, 150, 10, 10), ("sweep level, side to front", 90, 90, 0, 90),
           ("lower from overhead, forward", 150, 0, 80, 80), ("lower from overhead, sideways", 150, 0, 10, 10)]


def peak(r, k):
    return round(float(np.abs(r[k]).max()), 2)


def main():
    out = {"strokes": {}, "hold": {}}
    for follow in (True, False):
        for lab, load, speed in (("empty, 222 deg/s", 0, 222.0), ("1 kg, 180 deg/s", 1.0, 180.0), ("1 kg, 90 deg/s", 1.0, 90.0)):
            S = segments(load); key = lab + (", collarbone following" if follow else ", collarbone held in neutral"); out["strokes"][key] = {}
            for n, *a in STROKES:
                e, p, dt, T = stroke(*a, speed); rr = [run(e, p, dt, S, s, follow) for s in ("group", "subject")]
                out["strokes"][key][n] = {"seconds": round(T, 2)} | {k: max(peak(r, k) for r in rr) for k in ("te", "tr", "tx", "F")} | {"speed_e_deg_s": round(max(np.degrees(peak(r, "we")) for r in rr), 0), "speed_r_deg_s": round(max(np.degrees(peak(r, "wr")) for r in rr), 0),
                    "power_W": round(max(float(r["pw"].max()) for r in rr), 1), "power_absorbed_W": round(max(float(-r["pw"].min()) for r in rr), 1)}
    E = [(e, p) for e in range(0, 151, 10) for p in range(0, 106, 15)]
    for load in (0, 1.0):
        S = segments(load)
        for follow in (True, False):
            for ride in (0.0, 1.0, 2.0):
                r = run(np.array([x[0] for x in E], float), np.array([x[1] for x in E], float), 0, S, "group", follow, ride)
                out["hold"][f"{load:g} kg, {'following' if follow else 'neutral'}, {ride:g} kg riding"] = {"te": peak(r, "te"), "te_hanging": round(float(abs(r["te"][0])), 2), "tr": peak(r, "tr"), "tx": peak(r, "tx"), "worst_pose": E[int(np.abs(r["te"]).argmax())]}
    # a shrug with the arm hanging: 25 deg of elevation and back up in the recordings' own time (peak about 50 deg/s)
    mx = {k: {q: max(v[q] for v in out["strokes"][k].values()) for q in ("te", "tr", "tx", "F", "speed_e_deg_s", "speed_r_deg_s", "power_W", "power_absorbed_W")} for k in out["strokes"]}
    out["worst"] = mx; (PKG / "data/girdle_loads.json").write_text(json.dumps(out, indent=1))
    for k, v in mx.items():
        print(k, v)
    for k, v in out["hold"].items():
        print(k, v)


if __name__ == "__main__":
    main()
