"""One motor for the forward-back bend, cables moved in (memo 147), worst friction, with the 1.5 factor checked against the momentary peak
and the plain bend against the repeated torque (the split proposed to Joe on 2026-12-23, not a rule). Prints a table. Not refereed.
Speeds are memo 137's x 49.3 / 55.5, memo 147's shorter stroke. fold = how much slower the fast (1 s) and the payload (2 s) bends run."""
import sys
from pathlib import Path
import repeated_peak as r
sys.path.insert(0, str(r.PKG / "scripts"))
import margins as M
SP, HOLD = 49.32 / 55.45, 125.2 * 294.2 / 252.8
def worst(e, cap, peak, R, units, V, slow_fast, slow_pay):
    import numpy as np
    tr = r.trials("fe"); top = max(t.max() for t, _ in tr); eta = 1 if R == 1 else .95; u = 0
    for i, (t, w) in enumerate(tr):
        n = np.abs(w) * SP * R / (slow_fast if i == 1 else slow_pay); n0, nr = e["w0"] * V / 48, e["w_rated"] * V / 48
        up = t * w > 0
        m = np.abs(np.where(up, t / (R * eta), t * eta / R)) / top * peak / units
        b = np.where(up, np.minimum(cap, e["t_cont"] * (n0 - n) / (n0 - nr)), np.where(n < n0, cap, 0))
        if (b <= 0).any(): return 9.9
        u = max(u, float((m / b).max()))
    return u
for f in ("cubemars-akh70-48-v1-kv41", "cubemars-ake90-8-kv35", "cubemars-ak80-64-kv80"):
    e = M.entry(f"catalog/actuators/{f}.md")
    for label, rep in (("rated", e["t_cont"]),) + ((("110 est", 110.0),) if "akh70" in f else ()):
        for V in (48, 43.2):
            for sf, sp in ((1, 1), (1.5, 1), (2, 1), (2, 1.5), (3, 1.5)):
                ok = [R / 20 for R in range(20, 201) if worst(e, rep, 207.7, R / 20, 1, V, sf, sp) <= 1 and worst(e, e["t_pk"], 294.2, R / 20, 1, V, sf, sp) <= 1 and HOLD / (R / 20 * .95) <= e["t_cont"]]
                print(f[9:], e["mass_g"], label, V, "fast bend s", sf, "payload bend s", 2 * sp, (min(ok), max(ok)) if ok else None)
