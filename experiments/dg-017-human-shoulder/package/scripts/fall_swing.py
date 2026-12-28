"""dg-017, memo 167e: the shoulder going in by a swing of a collarbone that keeps its length, against one that shortens. The collarbone turns about its ball joint at the breastbone, about any axis through it, and
carries the drive round with it; the hanging arm stays upright. Also how much soft cover lies outside the hard parts on the side she lands on, and the stroke each energy and force needs.
Joint at 175.5 mm. Rib depth to 2 mm clear; deepest anywhere on the way. Usage: fall_swing.py <hinge fit name>; writes data/in17/fall_swing.json."""
import json, sys
import numpy as np
from fit import samp, SJC, TREE
from fall_map import HOME, core, dent, fixed_drive
from sidefall import solids, UC
D = json.loads((HOME / "data/in17/fixed-drive-166d.json").read_text()); W = np.array(D["sjc_rel_pivot"]); L = np.linalg.norm(W)


def rot(n, a):
    n = np.asarray(n) / np.linalg.norm(n); K = np.array([[0, -n[2], n[1]], [n[2], 0, -n[0]], [-n[1], n[0], 0]]); a = np.radians(a); return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def deep(P):
    return max(0.0, 2.0 - float(samp("wall", SJC + P).min()))


def outside(P, o):
    """Furthest the solid stands out of her skin, mm, with the arm's flesh gone along by o and the chest's left where it was."""
    X = SJC + P; v = np.maximum.reduce([samp("skin", X), samp("arm", X - o), D["R_ball"] - np.linalg.norm(P - o, axis=1)]); h = v < 0
    return float(np.minimum.reduce([TREE["skin"].query(X[h])[0], TREE["arm"].query(X[h] - o)[0], np.linalg.norm(P[h] - o, axis=1) - D["R_ball"]]).max()) if h.any() else 0.0


def axis(az):
    d = np.array([np.cos(np.radians(az)), 0, np.sin(np.radians(az))]); n = np.cross(W, d); return n / np.linalg.norm(n)


def swing(n, solidsets, arms, travels):
    """Turn about n; at each travel in, what has been deepest in the ribs on the way and how far each solid stands out there."""
    was = {k: deep(P) for k, P in (solidsets | arms).items()}; out = {"0": {"ribs_mm": {k: round(v, 1) for k, v in was.items()}, "outside_skin_mm": {k: round(outside(P, 0 * W), 1) for k, P in solidsets.items()}}}; todo = list(travels)
    for a in np.arange(1.5, 61, 1.5):
        R = rot(n, a); o = R @ W - W
        for k, P in solidsets.items():
            was[k] = max(was[k], deep(P @ R.T + o))
        for k, P in arms.items():
            was[k] = max(was[k], deep(P + o))
        while todo and o[1] >= todo[0]:
            out[str(todo.pop(0))] = {"turn_deg": float(a), "moves_mm": o.round(0).tolist(), "ribs_mm": {k: round(v, 1) for k, v in was.items()}, "outside_skin_mm": {k: round(outside(P @ R.T + o, o), 1) for k, P in solidsets.items()}}
    return out


def lever(n, yaw, a=0.0):
    """Arm of a level push about the pin, mm; positive drives the swing. Yaw 0 is straight from the side, positive when she lands more on her back (the push then points forward)."""
    f = np.array([np.sin(np.radians(yaw)), np.cos(np.radians(yaw)), 0]); return float(np.cross(rot(n, a) @ W, f) @ n)


def stroke(n, energy, cap_kN, flesh_mm, yaw=0.0):
    """Swing that takes the energy with a stop of constant twist, sized so that the push at the start is the cap. 1.25 on energy and 0.6 of the cap over the flesh's thickness, as adr-0037."""
    T = cap_kN * lever(n, 0.0); left = 1.25 * energy - 0.6 * cap_kN * flesh_mm
    if lever(n, yaw) * cap_kN < T * .999:
        return {"twist_Nm": round(T), "note": f"the push must reach {T / lever(n, yaw):.0f} kN to move it" if lever(n, yaw) > 0 else "a push from here never moves it"}
    q = max(0.0, np.degrees(left / T)); o = rot(n, q) @ W - W; return {"twist_Nm": round(T), "turn_deg": round(float(q), 1), "moves_mm": o.round(0).tolist()}


def cover(P):
    """Soft thickness from the hard part's outermost points straight out to her skin, mm: least, and the mean over the outer face."""
    out = []; Q = P[P[:, 1] < P[:, 1].min() + 12]; t = np.arange(0, 60, 1.0)
    for q in Q:
        v = samp("arm", SJC + q + np.outer(t, [0, -1.0, 0])); out.append(float(t[v >= 0].max()) if (v >= 0).any() else 0.0)
    return {"least": min(out), "mean": round(float(np.mean(out)), 1)}


if __name__ == "__main__":
    H = solids(sys.argv[1]); F = fixed_drive(); hinge = np.vstack([v for k, v in H.items() if k != "tube"]); sets = {"fixed": F, "hinge": hinge, "hinge_tube": H["tube"]}; out = {"collarbone_mm": round(float(L), 1), "swing": {}}
    print("joint from breastbone pivot", W, "skin field at joint", samp("arm", SJC[None])[0])
    out["cover_outside_mm"] = {k: cover(P) for k, P in {"arm core": core(0, 0), "fixed drive": F, "hinge drive": hinge}.items()}; print(out["cover_outside_mm"])
    A = {"arm at her side": core(0, 0), "arm 8 out": core(8, 0)}
    for az in (0, 90, 120, 135, 150, 165, 180, 195, 210, 227, 270):        # the swing's way seen from her side: 0 forward, 90 up, 180 back; 227 is the way a push straight from the side takes a free ball joint
        n = axis(az); out["swing"][az] = r = swing(n, sets, A, (15, 29, 43)); r["lever_mm"] = {y: round(lever(n, y)) for y in (-30, -15, 0, 15, 30)}
        print(az, r["lever_mm"]); [print("   ", t, r.get(t)) for t in ("0", "15", "29", "43")]
    a = {}
    for az in (165, 180):
        a[az] = {f"{e} J, {c} kN": stroke(axis(az), e, c, 13.0) for e, c in ((540, 20), (416, 20), (540, 40), (401, 40), (150, 20))} | {"416 J, 20 kN, landing 15 deg on her back": stroke(axis(az), 416, 20, 13.0, 15.0)}
        print(az, a[az])
    out["stop"] = a; (HOME / "data/in17/fall_swing.json").write_text(json.dumps(out, indent=1))
