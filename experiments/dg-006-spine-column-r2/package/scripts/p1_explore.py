"""P1 exploration for dg-006 (not a claim script): lumped antagonistic-preload model on round 1's data.

Frozen-share virtual work: every level turns by its share s_i of a total nod theta (s_i = flexion range share, round 1's even-motion
shape), so the column is one joint with lever b = sum(s_i b_i), f = sum(s_i f_i), moment M = sum(s_i M_i). Shafts held. Back and front
tendon pairs of stiffness k (N/mm) each; two side tendons on the bend axis; joint axial stiffness ka (all levels in series).
  dTb = k (b th - d), dTf = k (-f th - d), dTs = -ks d (each of 2), ka d = dTb + dTf + 2 dTs, M = b dTb - f dTf.
A tendon that reaches zero goes slack and the model switches to the one-sided system.
"""
import json, math
from pathlib import Path
R1 = Path(__file__).resolve().parents[3] / "dg-005-spine-column" / "package" / "data"
c = json.loads((R1 / "candidates.json").read_text())
lv = c["K2b"]["levels"]
flex = [x["flex_deg"] for x in lv]; s = [x / sum(flex) for x in flex]
b = sum(si * x["back_lever_mm"] for si, x in zip(s, lv)); f = sum(si * x["front_lever_mm"] for si, x in zip(s, lv))
EA = 47.5e3 * math.pi * 4 ** 2 / 4          # N, one 4 mm 7x19 (round 1 targets)
L = 300.0                                    # mm, round 1's tendon length [design]
k = 2 * EA / L; ks = EA / L
squash = c["K1"]["share_matched_set"]["squash_mm"]          # mm under 2854 N, round 1 share-matched disc set
KA = {"D disc (r1 share-matched set)": 2854 / squash, "B/K rigid joint on PETG print": 3100 / 0.53, "B/K on PA12-CF": 3100 / 0.32}
print(f"levers b={b:.1f} f={f:.1f} mm, pair stiffness {k:.0f} N/mm")

def solve(ka, M_nm, Tb0, Tf0, Ts0):
    """Piecewise-linear: returns nod deg, final tensions, squeeze, moment at which a tendon went slack (or None)."""
    M = M_nm * 1000.0; th = 0.0; Tb, Tf, Ts = Tb0, Tf0, Ts0; done = 0.0; slack_at = None; act = {"b": True, "f": True, "s": True}
    for _ in range(8):
        kb, kf, kss = (k if act["b"] else 0), (k if act["f"] else 0), (ks if act["s"] else 0)
        # d = (kb b - kf f) th / (ka + kb + kf + 2 kss)
        g = (kb * b - kf * f) / (ka + kb + kf + 2 * kss)
        dTb, dTf, dTs = kb * (b - g), kf * (-f - g), -kss * g           # per rad
        K = b * dTb - f * dTf                                           # N mm / rad
        sgn = 1 if M >= 0 else -1
        dead = [n for T, dT, n in ((Tb, dTb, "b"), (Tf, dTf, "f"), (Ts, dTs, "s")) if act[n] and T <= 1e-9 and dT * sgn < 0]
        if dead:
            for n in dead: act[n] = False
            continue
        rem = M - done
        step = rem / K
        # largest step before a tendon reaches zero
        lim = [(-T / dT, n) for T, dT, n in ((Tb, dTb, "b"), (Tf, dTf, "f"), (Ts, dTs, "s")) if act[n] and dT * sgn < 0 and T > 0]
        lim = [(x * sgn, n) for x, n in lim]
        lim = [(x, n) for x, n in lim if 0 < x < abs(step)]
        if not lim:
            th += step; Tb += dTb * step; Tf += dTf * step; Ts += dTs * step; break
        x, n = min(lim); x *= sgn
        th += x; Tb += dTb * x; Tf += dTf * x; Ts += dTs * x; done += K * x; act[n] = False
        if slack_at is None: slack_at = (n, done / 1000)
    return math.degrees(th), Tb, Tf, Ts, Tb + Tf + 2 * Ts, slack_at

# generalised governing moment: share-weighted over round 1's governing profile is not stored per level here; use the base moment as the
# upper bound and 0.404x at the top (C2) linearly in level index [P1 approximation]
Mi = [142.7 * (0.404 + (1 - 0.404) * i / 8) for i in range(9)]
Mg = sum(si * m for si, m in zip(s, Mi))
print(f"generalised governing moment {Mg:.1f} N m (base 142.7)")
REV = {"flexion p95 (counter/first)": 85.8, "flexion p95 hold_pitch": 41.4}
for name, ka in KA.items():
    print(f"\n== {name}: ka = {ka:.0f} N/mm")
    for Tf0 in (200, 600, 1000, 1500, 2000, 2500):
        Tb0 = Tf0 * f / b                       # zero net moment at rest (standing moment ignored in P1)
        for Ts0 in (0.0, 600.0):
            nod, Tb, Tf, Ts, N, sl_ = solve(ka, Mg, Tb0, Tf0, Ts0)
            nodw, *_ , slw = solve(ka, 85.8 * Mg / 142.7, Tb0, Tf0, Ts0)
            _, _, _, _, _, sle = solve(ka, -85.8 * Mg / 142.7, Tb0, Tf0, Ts0)
            print(f"  Tf0 {Tf0:5.0f} Tb0 {Tb0:5.0f} Ts0 {Ts0:4.0f} standing squeeze {Tb0+Tf0+2*Ts0:5.0f} | governing: nod {nod:5.2f} deg, Tb {Tb:5.0f}, squeeze {N:5.0f}, slack {sl_} | walk p95 fwd nod {nodw:4.2f} slack {slw} | reversed slack {sle}")
