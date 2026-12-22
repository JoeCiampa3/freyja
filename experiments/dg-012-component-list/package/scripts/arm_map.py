"""dg-012 arm: load basis, trial arrays and pose-dependent maps for the shoulder, elbow and neck; screens the catalog; writes
data/load_basis/arm.yaml, data/trials/arm_*.npz and data/derived/arm_screen.json.
Joint-side trials: data/drives/jnt.shoulder.json (gimbal torque and rate, 94 trials per case, uniform dt per case). Static hold: data/shoulder/
demand.json D4 (1 kg). Bowden loop: adr-0035 D5/D6 as tools/drives/cable.py (preloaded loop), checked here against the committed roll port.
Inertia (adr-0009 D3) of the candidate's rotor is added in the maps. Run: python .../scripts/arm_map.py"""
import json, math, re, sys
from pathlib import Path
import numpy as np, yaml
sys.path.insert(0, str(Path(__file__).resolve().parent))
import margins as M
PKG, REPO = M.PKG, M.REPO
TR = PKG / "data/trials"
CASES = ("loaded", "unloaded")
AX = {"pitch": 0, "roll": 1, "yaw": 2}
RCAP, EC = 28.936, 0.95
BEND = {"pitch": 273.8, "roll": 129.52}
DRV = json.loads((REPO / "data/drives/jnt.shoulder.json").read_text())
DEM = json.loads((REPO / "data/shoulder/demand.json").read_text())["D4"]
STATIC = {a: DEM[str(i + 1)]["static_Nm"]["design"] for a, i in AX.items()}

def joint(axis, case, what="tau"):
    c = DRV["cases"][case]; kin = {k["id"]: k for k in c["kinematics"]}; i = AX[axis]
    T = np.array([t["tau"]["gimbal"][i] for t in c["trials"]], float)
    W = np.array([kin[t["kin"]]["omega"]["gimbal"][i] for t in c["trials"]], float)
    Q = np.array([kin[t["kin"]]["theta"]["gimbal"][i] for t in c["trials"]], float)
    return T, W, Q, float(c["kinematics"][0]["dt_s"])

def bowden(tau, om, N, mu, bend, P=None):
    """drum torque; P = joint-side mean tension of a preloaded loop (N), None = one strand."""
    s = mu * math.radians(bend); rd = RCAP / N / 1000
    drive = tau * om >= 0
    ideal = np.where(drive, tau / EC, tau * EC) / N
    single = np.where(drive, ideal * math.exp(s), ideal * math.exp(-s))
    if P is None: return single
    sg = np.where(drive, np.sign(tau), -np.sign(tau)); sg = np.where(sg == 0, np.where(om == 0, 1, np.sign(om)), sg)
    full = ideal * math.cosh(s) + sg * 2 * P * rd * math.sinh(s)
    return np.where(np.abs(ideal / rd) / 2 <= P, full, single)

def preload(axis):
    f = max(float(np.abs(np.where(T * W >= 0, T / EC, T * EC)).max()) for T, W, _, _ in (joint(axis, c) for c in CASES))
    return math.ceil(max(f, STATIC[axis] / EC) / (RCAP / 1000) / 2 / 10) * 10.0

def save(stem, fn, ent, axis):
    """fn(tau, om, q) -> (tau_act, om_act). Writes one npz per case; adds rotor inertia."""
    out = {}
    j = (ent or {}).get("j_out") or 0.0
    for c in CASES:
        T, W, Q, dt = joint(axis, c)
        t, w = fn(T, W, Q)
        t = t + j * np.gradient(w, dt, axis=1)
        p = f"data/trials/arm_{stem}_{c}.npz"; np.savez_compressed(PKG / p, torque=np.round(t, 6), speed=np.round(w, 6), dt=dt); out[c] = p
    return out, 

def arr(fn, ent, axis):
    j = (ent or {}).get("j_out") or 0.0; r = {}
    for c in CASES:
        T, W, Q, dt = joint(axis, c); t, w = fn(T, W, Q); r[c] = (t + j * np.gradient(w, dt, axis=1), w, dt)
    return r

def quick(e, trials, hold, brake=False):
    """worst u over the four adr-0009 rows, same formulas as margins.py (used to scan; the reported margins come from margins.py)."""
    trep = e["t_pk"] if e["frameless"] else e["t_cont"]; u = dict(envelope=0, tail=0, thermal=0, recurring_peak=0); pk = []
    items = list(trials.items()) + ([] if brake else [("hold", (np.array([[hold]]), np.zeros((1, 1)), None))])
    for c, (t, w, _) in items:
        a, v = np.abs(t), np.abs(w); dr = t * w >= 0
        for k, f, cap in (("envelope", 1.25, trep), ("tail", 1.0, e["t_pk"])):
            lim = np.where(dr, M.cap_at_speed(e, v, cap), np.where(v <= e["w0"], cap, 0))
            with np.errstate(divide="ignore", invalid="ignore"): x = np.where(a > 0, f * a / lim, 0)
            u[k] = max(u[k], float(x.max()))
        pk += list(a.max(axis=1)); u["thermal"] = max(u["thermal"], 1.25 * math.sqrt(float((a ** 2).mean())) / e["t_cont"])
    u["recurring_peak"] = 1.25 * float(np.percentile(pk, 95)) / trep
    return {k: round(min(v, 9999.0), 3) for k, v in u.items()}, round(min(max(u.values()), 9999.0), 3)

def catalog():
    r = {}
    for f in sorted((REPO / "catalog/actuators").glob("[cp]*-*.md")):
        p = PKG / "sources" / f"arm-{f.stem.replace('-7y', '-48v')}.md"
        path = str(p.relative_to(PKG)) if p.is_file() else str(f.relative_to(REPO))
        if f.stem.startswith("parker") and not p.is_file(): continue
        e = M.entry(path)
        fm = yaml.safe_load(re.split(r"^---\s*$", (p if p.is_file() else f).read_text(), flags=re.M)[1])
        e.update(path=path, od=fm["physical"]["outer_diameter_mm"], len=fm["physical"]["length_mm"], m=(fm["physical"]["mass_g"] or 0) / 1000)
        r[f.stem] = e
    return r

# ---- roll screw: hinge, lever a, screw between a trunnion far pivot and the lever pin (tools/drives/ballscrew.py's plane geometry)
def screw_geom(q, a, d, b0):
    b = q + b0; s = np.sqrt(a * a + d * d - 2 * a * d * np.cos(b)); return s, a * d * np.sin(b) / s   # length, ds/dq (mm/rad)

def main():
    cat = catalog(); out = dict(preload_N={}, static_Nm=STATIC, screen={})
    # self-test: the committed roll port
    T, W, _, _ = joint("roll", "loaded"); port = DRV["cases"]["loaded"]["trials"]
    mine = bowden(T, W, DRV["summary"]["roll_bowden"]["ratio_range"][0], .1, BEND["roll"], 280.0)
    ref = np.array([t["tau"]["roll_bowden"]["nominal"][0] for t in port]); out["selftest_roll_port_max_abs_diff_Nm"] = round(float(np.abs(mine - ref).max()), 5)
    T, W, _, _ = joint("pitch", "loaded"); mine = bowden(T, W, DRV["summary"]["pitch_bowden"]["ratio_range"][0], .2, BEND["pitch"])
    ref = np.array([t["tau"]["pitch_bowden"]["bound"][0] for t in port]); out["selftest_pitch_port_max_abs_diff_Nm"] = round(float(np.abs(mine - ref).max()), 5)
    basis = {}
    for a in AX:
        for c in CASES:
            T, W, Q, dt = joint(a, c); np.savez_compressed(TR / f"arm_shoulder_{a}_{c}.npz", torque=np.round(T, 5).astype("f4"), speed=np.round(W, 5).astype("f4"), dt=dt)
        cs = [dict(name=c, recurrence="recurring", continuous=True, trials=f"data/trials/arm_shoulder_{a}_{c}.npz",
                   source=f"data/drives/jnt.shoulder.json cases/{c}/trials/*/tau/gimbal[{AX[a]}] (94 trials; " + ("180 deg/s with 1 kg [design]" if c == "loaded" else "331.8 deg/s, no payload [sourced floor]") + ")") for c in CASES]
        hold = dict(name="static-hold-1kg", recurrence="recurring", continuous=True, rows=[dict(torque=round(STATIC[a], 4), speed=0.0)], rms_torque=round(STATIC[a], 4),
                    source=f"data/shoulder/demand.json#/D4/{AX[a]+1}/static_Nm/design; the hold taken as continuous (the map leaves static holds unmapped)")
        basis[f"jnt.shoulder.{a}"] = {"class": "task", "cases": cs + [hold]}
        if a == "yaw": basis["jnt.shoulder.yaw.brake-held"] = {"class": "task", "cases": cs}
    src8 = "decisions/0008-elbow-load-basis.md D7 with the 2026-12-12 amendment"
    basis["jnt.elbow"] = {"class": "task", "cases": [
        dict(name="static-1kg", recurrence="recurring", continuous=True, rows=[dict(torque=5.0042, speed=0.0)], rms_torque=5.0042, source=src8 + "; hold taken as continuous"),
        dict(name="swing", recurrence="recurring", continuous=False, rows=[dict(torque=2.32, speed=2.95, note="S1 1.90 + 0.42"), dict(torque=5.34, speed=1.47, note="S2"), dict(torque=6.34, speed=2.95, note="S3; adr-0053's 6.34. Peak torque and peak speed taken together: conservative")], source=src8)]}
    xml = (REPO / "sim/models/freyja.xml").read_text().split('name="head_and_neck"')[1]
    pos = [float(x) for x in re.search(r'inertial pos="([^"]+)"', xml).group(1).split()]; mass = float(re.search(r'mass="([^"]+)"', xml).group(1))
    lever = math.sqrt(pos[0] ** 2 + pos[2] ** 2); hm = mass * 9.81 * lever
    out["head"] = dict(mass_kg=mass, com_lever_m=round(lever, 5), static_moment_horizontal_Nm=round(hm, 4), moment_at_30deg_Nm=round(hm * .5, 4), moment_at_45deg_Nm=round(hm * math.sin(math.pi / 4), 4), fullinertia_note="sim/models/freyja.xml head_and_neck inertial")
    basis["jnt.cervicothoracic.neck-moves"] = {"class": "task", "cases": [dict(name="head-horizontal", recurrence="recurring", continuous=True, rows=[dict(torque=round(hm, 4), speed=0.0)], rms_torque=round(hm, 4),
        source="STAND-IN, no neck load basis exists: static moment of the model's head and neck (sim/models/freyja.xml) with the neck horizontal, scripts/arm_map.py -> data/derived/arm_screen.json#head. No speed row: nobody has set a head speed")]}
    (PKG / "data/load_basis").mkdir(exist_ok=True)
    (PKG / "data/load_basis/arm.yaml").write_text("# dg-012 load basis, arm and neck. Generated by scripts/arm_map.py.\n" + yaml.safe_dump(basis, sort_keys=False, width=180))
    # screens
    grid = np.round(np.arange(.6, 2.3149, .05), 3)
    for a in ("pitch", "roll"):
        P = preload(a); out["preload_N"][a] = P
        tj = {c: joint(a, c) for c in CASES}
        for loop, pl in (("loop", P), ("single", None)):
            for mu in (.1, .2):
                res = []
                for k, e in cat.items():
                    best = None
                    for N in grid:
                        fn = lambda T, W, Q, N=N: (bowden(T, W, N, mu, BEND[a], pl), W * N)
                        h = float(bowden(np.array([STATIC[a]]), np.array([0.0]), N, mu, BEND[a], pl)[0])
                        u, w = quick(e, arr(fn, e, a), h)
                        if best is None or w < best["worst"]: best = dict(id=k, N=float(N), worst=w, u=u, od=e["od"], len=e["len"], m=e["m"])
                    res.append(best)
                res.sort(key=lambda r: r["worst"]); out["screen"][f"{a}-chest-{loop}-mu{mu}"] = dict(passing=sum(r["worst"] <= 1 for r in res), of=len(res), top=res[:9])
    for a in AX:
        res = []
        for k, e in cat.items():
            u, w = quick(e, arr(lambda T, W, Q: (T, W), e, a), STATIC[a]); res.append(dict(id=k, N=1.0, worst=w, u=u, od=e["od"], len=e["len"], m=e["m"]))
        res.sort(key=lambda r: r["worst"]); out["screen"][f"{a}-direct"] = dict(passing=sum(r["worst"] <= 1 for r in res), of=len(res), top=res[:9])
    # housed units with a further stage at the elbow and neck (constant ratio scan)
    def rowscan(rows, rms, eta, Rs, brake=False):
        res = []
        for k, e in cat.items():
            best = None
            for R in Rs:
                t = np.array([[r[0] / (R * eta)] for r in rows]); w = np.array([[r[1] * R] for r in rows])
                u, wst = quick(e, {"rows": (t * 1.0, w, None)}, rms / (R * eta)); u["thermal"] = round(1.25 * rms / (R * eta) / e["t_cont"], 3); wst = max(u.values())
                if best is None or wst < best["worst"]: best = dict(id=k, N=float(R), worst=wst, u=u, od=e["od"], len=e["len"], m=e["m"])
            res.append(best)
        res.sort(key=lambda r: r["worst"]); return res
    er = [(5.0042, 0), (2.32, 2.95), (5.34, 1.47), (6.34, 2.95)]
    r = rowscan(er, 5.0042, 1.0, [1.0]); r = [x for x in r if cat[x["id"]]["gear"] > 1]
    out["screen"]["elbow-geared-direct"] = dict(passing=sum(x["worst"] <= 1 for x in r), of=len(r), top=r[:9], narrowest=sorted(({k: x[k] for k in ("id", "od", "len", "worst")} for x in r), key=lambda x: x["od"])[:6],
        passing_44mm=[x["id"] for x in r if x["worst"] <= 1 and x["od"] <= 44], least_od_passing=min((x["od"] for x in r if x["worst"] <= 1), default=None))
    r = rowscan([(hm, 0)], hm, .9, [1.0, 1.5, 2.0]); r = [x for x in r if cat[x["id"]]["gear"] > 1]
    out["screen"]["neck-cable-1-to-2"] = dict(passing=sum(x["worst"] <= 1 for x in r), of=len(r), lightest_passing=sorted((x for x in r if x["worst"] <= 1), key=lambda x: x["m"])[:6])
    # elbow screw scan: pulley radius r, screw lead L
    out["screen"]["elbow-screw"] = {}
    for rp in (15, 18):
        for L, es in ((1, .85), (2, .9)):
            R = rp / (L / (2 * math.pi)); x = [q for q in rowscan(er, 5.0042, es * .95, [R]) if cat[q["id"]]["gear"] == 1 and q["od"] <= 60]
            out["screen"]["elbow-screw"][f"pulley{rp}-lead{L}"] = dict(ratio=round(R, 2), eta=round(es * .95, 4), top=x[:7])
    # roll screw geometry scan
    allq = np.concatenate([joint("roll", c)[2].ravel() for c in CASES]); qlo, qhi = float(allq.min()), float(allq.max())
    out["roll_q2_trials_deg"] = [round(math.degrees(qlo), 2), round(math.degrees(qhi), 2)]
    best = None
    for d in (100, 120, 140, 160):
        for b0 in np.radians(np.arange(20, 161, 2)):
            for sg in (1, -1):
                f = 0; ok = True
                for c in CASES:
                    T, W, Q, _ = joint("roll", c); s, ds = screw_geom(sg * Q, 30, d, b0)
                    if np.abs(ds).min() < 8 or (ds.min() < 0 < ds.max()): ok = False; break
                    f = max(f, float(np.abs(T / ds * 1000).max()))
                if ok and (best is None or f < best["force"]): s, ds = screw_geom(sg * np.linspace(qlo, qhi, 200), 30, d, b0); best = dict(force=round(f, 1), d=d, b0=round(float(b0), 5), sg=sg, travel=round(float(s.max() - s.min()), 2), least_lever=round(float(np.abs(ds).min()), 2), s_max=round(float(s.max()), 1))
    out["roll_screw_geometry"] = best
    if best:
        g = best; T, W, Q, _ = joint("roll", "loaded")
        for L, es in ((2, .9), (4, .9), (5, .9)):
            res = []
            for k, e in cat.items():
                if e["gear"] != 1: continue
                def fn(T, W, Q):
                    _, ds = screw_geom(g["sg"] * Q, 30, g["d"], g["b0"]); J = 2 * math.pi / L * ds; dr = T * W >= 0
                    return np.where(dr, T / (J * es), T * es / J), W * J
                _, ds = screw_geom(g["sg"] * Q, 30, g["d"], g["b0"]); mid = 30.0 * .8
                u, w = quick(e, arr(fn, e, "roll"), STATIC["roll"] / (2 * math.pi / L * mid * es)); res.append(dict(id=k, N=None, worst=w, u=u, od=e["od"], len=e["len"], m=e["m"]))
            res.sort(key=lambda r: r["worst"]); out["screen"][f"roll-screw-lead{L}"] = dict(passing=sum(r["worst"] <= 1 for r in res), of=len(res), top=res[:12])
    (PKG / "data/derived/arm_screen.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    for k, v in out["screen"].items():
        if k == "elbow-screw":
            for kk, vv in v.items(): print(kk, vv["ratio"], [(t["id"], t["worst"], t["u"]["thermal"]) for t in vv["top"]])
        else: print(k, v.get("passing"), v["of"], [(t["id"], t["N"], t["worst"], t["od"], t["m"]) for t in (v.get("top") or v["lightest_passing"])[:7]])
    print({k: v for k, v in out.items() if k != "screen"})

if __name__ == "__main__": main()
