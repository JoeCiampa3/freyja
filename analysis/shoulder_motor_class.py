"""analysis/shoulder_motor_class.py (memo 161): does an empty arm at 221.8 deg/s in place of 331.8 change the class of motor the shoulder needs?

Every catalog actuator is put through the packaging screen's own rows and factors (shoulder_packaging.scan: adr-0009 D4, task class) on pitch and on roll,
through one open cable drive, and the smallest that passes is named. "Class" is the motor's outer diameter, what decides whether it fits (memos 152 to 157).

The cases of a screen are the design strokes of data/shoulder/demand.json (loaded: 180 deg/s with 1 kg; empty at the row's speed) and, where `runs` is on,
the simulated arm movements standing and walking (data/shoulder/arm_runs/), put on the gimbal axes by the drive map's own gimbal element.

Rules: `today` is adr-0009's (a peak that repeats is held to the rated torque); `peaks_1p6` lets it reach 1.6 times the rated torque, memo 157's trial
rule, a lever nobody has pulled (docs/levers.md). `payload_half` keeps today's rule with 0.5 kg in place of 1 kg in the design strokes (the runs were
made with 1 kg, so it is reported without them).

`slow_down` is today's rule with the strokes held to the slow-down of adr-0025 (Amendments, 2026-12-26 (5); Joe): no motor axis turns faster than SLOW times
the row's arm speed. The simulated movements stay under it at 180 and 221.8 deg/s, so they enter as they are.

Yaw sits in the upper arm and has its own screen (data/shoulder/yaw_concepts.json, analysis/yaw_concepts.py). `yaw` gives its best concept at each speed on
the design strokes, and the same concept with its peak rows raised to the runs' largest yaw torque where that is larger (those rows are proportional to it).

The drive: an open cable, ratio from the rope's least drum on the motor's radius to the largest joint wheel over that least drum, doubled by a stepped idler
(REACH, memos 152, 156 and 157: the case that favours a small motor). `one_stage` is the same without the idler. PATH_ETA is the
whole path's efficiency, assumed (no path has been measured). `rotor` adds the motor's own spinning parts, J (gear x cable ratio)^2 x the joint's
acceleration (adr-0009 D3), which the packaging screen leaves out.

No arguments: writes data/shoulder/motor_class.json (generated, tracked, banner keys, no timestamp). --figures DIR: draws memo 161's three pictures from that
file and runs no screen.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "analysis"), str(ROOT / "tools")]

import shoulder_packaging as sp  # noqa: E402

OUT = "data/shoulder/motor_class.json"
RUNS = "data/shoulder/arm_runs"
YAW = "data/shoulder/yaw_concepts.json"
DRIVE = "drives/jnt.shoulder.yaml"
WHEEL_MM = {1: 24.0, 2: 22.0}            # the largest cable wheel at the joint, pitch and roll: memo 152 (dg-016 scorecard: memo 70's disc budget and the 28.94 mm ball, less rim)
REACH = 2.0                              # a stepped idler of 2:1, memo 152
ROPE_R_MM = 12.5                         # the least wheel radius of the 2.5 mm rope: packaging.yaml's bend_ratio 10 x 2.5 / 2
PATH_ETA = (0.95, 0.90, 0.80, 0.70)      # assumed; memo 156's four
SPEEDS = (331.8, 221.8)
RUN_CASES = {331.8: ("loaded", "unloaded_332"), 221.8: ("loaded", "unloaded")}
SLOW = 1.75                              # no motor axis turns faster than this many times the row's arm speed (adr-0025 Amendments, 2026-12-26 (5); Joe)
PEAKS_TRIAL = 1.6                        # memo 157
SHOWN = ("cubemars-ake60-8-kv80", "cubemars-ake80-8-kv30", "cubemars-ak10-9-v3-kv60", "cubemars-ake90-8-kv35")


def gimbal_element():
    from drives import drivefile
    d = drivefile.load(ROOT / DRIVE, root=ROOT)
    if d.errors:
        raise ValueError(d.errors[:3])
    return d.element(d.doc["coupling"])


def run_case(el, name: str) -> dict:
    """One arm_runs file on the gimbal axes: tau and qdot (runs, 3, samples), durations."""
    from drives import elements
    doc = json.loads((ROOT / RUNS / f"{name}.json").read_text(encoding="utf-8"))
    kin = {k["id"]: k for k in doc["kinematics"]}
    tau, qd, T = [], [], []
    ok = {p["label"] for p in doc["peaks"] if p["outcome"] == "completed" and not p["broken_rules"]}
    used = [t for t in doc["trials"] if t["label"] in ok]                    # a run in which she fell measures the fall, not the movement
    for t in used:
        k = kin[t["kin"]]
        s = el.map(np.array(k["theta"]), np.array(k["omega"]), np.array(t["tau"]))
        assert isinstance(s, elements.State)
        tau.append(s.tau)
        qd.append(s.omega)
        T.append(k["T_s"])
    return {"tau": np.array(tau), "qdot": np.array(qd), "s": np.array(doc["s"]), "durations_s": np.array(T), "labels": [t["label"] for t in used], "left_out": len(doc["trials"]) - len(used)}


def hull(c, axis, inertia=0.0):
    """The case on one axis; `inertia` (kg m2 at the joint) adds the motor's own spinning parts."""
    tau, qd = c["tau"][:, axis - 1], c["qdot"][:, axis - 1]
    if inertia:
        tau = tau + inertia * np.gradient(qd, c["s"], axis=1) / np.asarray(c["durations_s"])[:, None]
    return sp.Hull(tau, qd, c["s"], c["durations_s"])


def slowed(ctx, speed, payload) -> dict:
    """The strokes of one row with the slow-down: a stroke whose pitch or twist axis would pass SLOW times the arm speed is run slower as a whole, by just
    enough. The rule itself need only slow the arm inside the zone, so this is slower than it has to be there and never faster. A stroke's torque is a part
    that does not depend on speed plus one that goes with speed squared: both come from the 360 and 540 deg/s rows and are checked on this row."""
    c, lo, hi = ctx.case(speed, payload), ctx.case(360.0, payload), ctx.case(540.0, payload)
    b = (hi["tau"] - lo["tau"]) / (540.0**2 - 360.0**2)
    a = lo["tau"] - b * 360.0**2
    if np.abs(a + b * speed**2 - c["tau"]).max() > 2e-3:                     # the file prints 1e-4 N m; the fit multiplies that by at most a few
        raise ValueError(f"the strokes at {speed} deg/s are not a constant plus a square of the speed")
    k = np.minimum(1.0, SLOW * speed / np.degrees(np.abs(c["qdot"]).max((1, 2))))
    return {**c, "tau": a + b * (speed * k[:, None, None]) ** 2, "qdot": c["qdot"] * k[:, None, None], "durations_s": c["durations_s"] / k, "slowed_to": k}


def ratios(e, axis, reach=REACH):
    return np.arange(ROPE_R_MM / (e["od_mm"] / 2.0), reach * WHEEL_MM[axis] / ROPE_R_MM + 1e-9, 0.01)


def eased(e, k):
    """The entry with a repeated-peak rating of k times its rated torque, as the gearless rule reads it: peak torque capped there; the tail row is
    checked against the true peak by the caller."""
    return {**e, "ratings": [{**r, "peak_torque_nm": min(r["peak_torque_nm"], k * r["rated_torque_nm"])} if not r["missing"] else r for r in e["ratings"]]}


def screen(ctx, e, axis, cases, static, eta, rule="today", rotor=False, reach=REACH) -> dict:
    Ns = ratios(e, axis, reach)
    if not len(Ns):
        return {"u": None, "why": "no ratio: the motor is too small round for the rope"}
    ease = {"repeated_peak": "T_mom", "thermal_swing": False}

    def one(Ns_, inertia=0.0):
        H = {n: hull(c, axis, inertia) for n, c in cases.items()}
        if rule == "today":
            return sp.scan(e, H, static, Ns_, eta, 1.0, ctx.factors, ctx.gearless(e))
        b = sp.scan(eased(e, PEAKS_TRIAL), H, static, Ns_, eta, 1.0, {**ctx.factors, "tail": 0.0}, ease)
        real = sp.scan(e, H, static, [b["N"]], eta, 1.0, ctx.factors, ease)
        return b if real["u"]["tail"] <= b["worst_u"] else {**b, "worst_u": real["u"]["tail"], "worst_row": "tail"}
    if not rotor or not e["rotor_gcm2"] or not e["ratio"]:
        b = one(Ns)
    else:                                                   # the added torque depends on the ratio: scan it, coarser
        J = e["rotor_gcm2"] * 1e-7 * e["ratio"] ** 2
        b = min((one([N], J * N * N) for N in Ns[::5]), key=lambda x: x["worst_u"])
    return {"u": round(float(b["worst_u"]), 3), "ratio": round(float(b["N"]), 2), "row": b["worst_row"], "volts": b["voltage_v"]}


def build() -> dict:
    ctx = sp.Context(ROOT)
    el = gimbal_element()
    runs = {n: run_case(el, n) for n in ("loaded", "unloaded", "unloaded_332")}
    units = [e for e in ctx.entries if sp.rated(e) and e["od_mm"] and e["length_mm"] and e["mass_g"] and e["ratio"] and not e["frameless"]]
    demand = json.loads((ROOT / sp.DEMAND).read_text(encoding="utf-8"))
    static = {p: {a: float(demand["D4"][str(a)]["static_Nm"][p]) for a in (1, 2)} for p in ("design", "nominal")}

    def cases(speed, payload, with_runs, slow=False):
        get = (lambda w, p: slowed(ctx, w, p)) if slow else ctx.case
        c = {"loaded": get(180.0, payload), "unloaded": get(speed, "none")}
        return c | ({f"runs_{n}": runs[n] for n in RUN_CASES[speed]} if with_runs else {})
    variants = {"design_strokes": ("today", "design", False, False), "with_runs": ("today", "design", True, False), "with_runs_rotor": ("today", "design", True, True),
                "peaks_1p6": ("peaks", "design", True, False), "peaks_1p6_rotor": ("peaks", "design", True, True), "payload_half": ("today", "nominal", False, False), "one_stage": ("today", "design", True, False),
                "slow_down": ("today", "design", True, False), "slow_down_rotor": ("today", "design", True, True)}
    out = {}
    for axis in (1, 2):
        for speed in SPEEDS:
            for v, (rule, payload, wr, rotor) in variants.items():
                cs = cases(speed, payload, wr, v.startswith("slow_down"))
                for eta in PATH_ETA:
                    res = {e["id"]: screen(ctx, e, axis, cs, static[payload][axis], eta, rule, rotor, 1.0 if v == "one_stage" else REACH) for e in units if not rotor or e["id"] in SHOWN}
                    ok = sorted((e["od_mm"], e["length_mm"], e["id"]) for e in units if e["id"] in res and res[e["id"]]["u"] is not None and res[e["id"]]["u"] <= 1.0)
                    out[f"{sp.AXIS_NAME[axis]}|{speed:g}|{v}|{eta:.2f}"] = {"smallest": ok[0][2] if ok and not rotor else None, "motors": {i: res[i] for i in SHOWN}}
    peaks = {}
    for n, c in {**{f"strokes {s:g} {p}": ctx.case(s, p) for s, p in ((180.0, "design"), (221.8, "none"), (331.8, "none"))}, **{f"runs {n}": c for n, c in runs.items()}}.items():
        P = np.abs(c["tau"] * c["qdot"])
        peaks[n] = {"torque_Nm": [round(float(x), 2) for x in np.abs(c["tau"]).max((0, 2))], "speed_deg_s": [round(float(x)) for x in np.degrees(np.abs(c["qdot"]).max((0, 2)))],
                    "power_W": [round(float(x), 1) for x in P.max((0, 2))]}
        if "labels" in c:
            peaks[n]["runs"], peaks[n]["left_out_because_she_fell"] = len(c["labels"]), c["left_out"]
            for kind in ("standing", "walking"):
                m = [i for i, x in enumerate(c["labels"]) if kind in x]
                t = np.abs(c["tau"][m]).max(2)
                peaks[n][kind] = {"torque_Nm": [round(float(x), 2) for x in t.max(0)], "at": [c["labels"][m[int(i)]] for i in t.argmax(0)],
                                  "speed_deg_s": [round(float(x)) for x in np.degrees(np.abs(c["qdot"][m]).max((0, 2)))]}
    yaw = yaw_block(runs)
    return {"schema": "shoulder-motor-class/1", "generated_by": "analysis/shoulder_motor_class.py", "inputs": f"sha256:{inputs_hash()}", "axes": ["pitch", "roll", "yaw"],
            "variants": {k: dict(zip(("rule", "payload", "with_runs", "rotor"), v)) for k, v in variants.items()},
            "motors": {e["id"]: {k: e[k] for k in ("od_mm", "length_mm", "mass_g")} for e in units}, "peaks": peaks, "screens": out, "yaw": yaw}


YAW_ROWS = {331.8: ("basis_loaded", "info_unloaded_331p8"), 221.8: ("basis_loaded", "basis_unloaded")}
YAW_PEAK_ROWS = ("reducer_peak", "motor_peak")


def yaw_block(runs) -> dict:
    d = json.loads((ROOT / YAW).read_text(encoding="utf-8"))
    out = {}
    for speed, names in YAW_ROWS.items():
        raise_by = {n: max(1.0, float(np.abs(runs[r]["tau"][:, 2]).max()) / d["demand"]["rows"][n]["swing_peak_Nm"]) for n, r in zip(names, RUN_CASES[speed])}

        def worst(c, with_runs):
            return max((u * (raise_by[n] if with_runs and k in YAW_PEAK_ROWS else 1.0), k, n) for n in names for k, u in c["rows"][n]["u"].items() if u is not None)
        for kind in (False, True):
            c = min(d["concepts"], key=lambda x: (worst(x, kind)[0], x["box"]["D_mm"], x["motor"]))
            u, row, at = worst(c, kind)
            out[f"{speed:g}|{'with_runs' if kind else 'design_strokes'}"] = {"u": round(u, 3), "row": row, "at": at, "motor": c["motor"], "reducer": c["reducer"], "ratio": c["ratio"],
                                                                         "box_mm": c["box"]["D_mm"], "length_mm": c["length_mm"], "passing": sum(worst(x, kind)[0] <= 1.0 for x in d["concepts"])}
    return out


def inputs_hash() -> str:
    h = hashlib.sha256(sp.inputs_hash(ROOT).encode())
    for p in [*(f"{RUNS}/{n}.json" for n in ("loaded", "unloaded", "unloaded_332")), DRIVE, YAW, sp.DEMAND, "analysis/shoulder_motor_class.py", "analysis/shoulder_packaging.py",
              "tools/drives/gimbal.py"]:
        h.update((ROOT / p).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:12]


def render(doc) -> str:
    return json.dumps(doc, sort_keys=True, indent=1, ensure_ascii=False) + "\n"


# ---- the pictures (memo 161) -------------------------------------------------------------------------------------------------------------------

INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
PLOTTED = (("cubemars-ake60-8-kv80", "69 mm, 0.26 kg", "AKE60-8"), ("cubemars-ake80-8-kv30", "87 mm, 0.57 kg", "AKE80-8"),
         ("cubemars-ak10-9-v3-kv60", "98 mm, 0.94 kg", "AK10-9, placed today"))


def figures(out_dir: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK, "axes.labelcolor": MUTED, "xtick.color": MUTED, "ytick.color": INK})
    d = json.loads((ROOT / OUT).read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)

    def frame(ax):
        for s in ("top", "right", "left", "bottom"):
            ax.spines[s].set_visible(False)
        ax.tick_params(length=0)
        ax.set_axisbelow(True)

    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=200)
    for i, (mid, size, name) in enumerate(PLOTTED):
        for speed, variant, colour, dy in ((331.8, "with_runs", ORANGE, 0.25), (221.8, "with_runs", BLUE, 0.0), (221.8, "slow_down", AQUA, -0.25)):
            lo, hi = (100 * d["screens"][f"pitch|{speed:g}|{variant}|{eta}"]["motors"][mid]["u"] for eta in ("0.90", "0.80"))
            ax.plot([lo, hi], [-i + dy] * 2, color=colour, lw=9, solid_capstyle="butt", zorder=3)
            side = (hi + 3, "left") if hi > 100 else (lo - 3, "right")          # never across the limit line
            ax.text(side[0], -i + dy, f"{lo:.0f} to {hi:.0f} %", ha=side[1], va="center", fontsize=10, color=INK)
    ax.axvline(100, color=INK, lw=1.2, zorder=2)
    ax.text(101.5, 0.62, "limit", fontsize=10, color=INK, va="center")
    ax.set_yticks([0, -1, -2], [f"{n}\n{s}" for _, s, n in PLOTTED])
    ax.set_ylim(-2.55, 0.8)
    ax.set_xlim(0, 205)
    ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f} %")
    ax.grid(axis="x", color=GRID, lw=0.8)
    frame(ax)
    for colour, label in ((ORANGE, "332 deg/s empty arm"), (BLUE, "222 deg/s empty arm"), (AQUA, "222 with the slow-down")):
        ax.plot([], [], color=colour, lw=7, solid_capstyle="round", label=label)
    ax.legend(loc="lower right", frameon=False, fontsize=10.5)
    ax.set_title("Pitch motor load as a share of its rating", loc="left", fontsize=13, pad=22)
    ax.text(0, 1.03, "Each bar runs from a cable path that passes on 90 % of the power to one that passes on 80 %", transform=ax.transAxes, fontsize=10, color=MUTED)
    fig.tight_layout()
    fig.savefig(out_dir / "pitch-motor-load.png", facecolor="white", metadata={"Software": None})
    plt.close(fig)

    p = d["peaks"]
    rows = (("Design strokes", ORANGE, p["strokes 180 design"]["torque_Nm"]), ("Simulated, standing", BLUE, p["runs loaded"]["standing"]["torque_Nm"]),
            ("Simulated, walking", AQUA, p["runs loaded"]["walking"]["torque_Nm"]))
    fig, ax = plt.subplots(figsize=(9, 4.2), dpi=200)
    for j, (label, colour, v) in enumerate(rows):
        x = np.arange(3) + (j - 1) * 0.27
        ax.bar(x, v, width=0.25, color=colour, label=label, zorder=3)
        for xi, vi in zip(x, v):
            ax.text(xi, vi + 0.25, f"{vi:.1f}", ha="center", fontsize=10)
    ax.set_xticks(range(3), ["Pitch (swing fore and aft)", "Roll (lift to the side)", "Twist (along the upper arm)"])
    ax.tick_params(axis="x", labelcolor=INK)
    ax.set_ylabel("Peak torque, N\u00b7m")
    ax.set_ylim(0, 20)
    ax.set_yticks(range(0, 21, 5))
    ax.grid(axis="y", color=GRID, lw=0.8)
    frame(ax)
    ax.legend(loc="upper right", frameon=False, fontsize=10.5)
    ax.set_title("Torque on each shoulder motor axis, 1 kg at 180 deg/s", loc="left", fontsize=13)
    fig.tight_layout()
    fig.savefig(out_dir / "axis-torque.png", facecolor="white", metadata={"Software": None})
    plt.close(fig)


def slow_map(out_dir: Path) -> None:
    """Where the slow-down can act: how many times faster than the arm a motor axis can turn, over the directions the right upper arm can point in, with the
    simulated movements (standing, empty) drawn on it. 1 / sin(angle to axis 1), adr-0025 D2(b)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK})
    u1 = np.array(json.loads((ROOT / "data/shoulder/axis_search.json").read_text(encoding="utf-8"))["basins"][1]["u1"], float)
    u1 /= np.linalg.norm(u1)
    az, el = np.meshgrid(np.radians(np.linspace(0, 360, 721)), np.linspace(0, 180, 361))         # az 0 = front, 90 = the arm's own side
    e = np.radians(el)
    d = np.stack([np.sin(e) * np.cos(az), -np.sin(e) * np.sin(az), -np.cos(e)], -1)
    gain = 1.0 / np.maximum(np.sqrt(np.maximum(1.0 - (d @ u1) ** 2, 0.0)), 1e-3)
    fig, ax = plt.subplots(figsize=(8.4, 7.2), dpi=200, subplot_kw={"projection": "polar"})
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.contourf(az, el, gain, levels=[SLOW, 1e9], colors=["#fbd3bd"])
    ax.contour(az, el, gain, levels=[SLOW], colors=[ORANGE], linewidths=1.6)
    gim = gimbal_element()
    doc = json.loads((ROOT / RUNS / "unloaded.json").read_text(encoding="utf-8"))
    kin = {k["id"]: k for k in doc["kinematics"]}
    names = {"reach": "", "side": "side lift", "face": "reach, hand to face", "overhead": "overhead", "wave": "wave"}
    for t in doc["trials"]:
        move, _, how = t["label"].partition(", ")
        if how != "standing":
            continue
        k = kin[t["kin"]]
        st = gim.map(np.array(k["theta"]), np.array(k["omega"]), np.array(t["tau"]))
        v = -gim.gimbal_axes(st.theta)[:, :, 2]                                      # axis 3 points up the humerus
        a, r = np.unwrap(np.arctan2(-v[:, 1], v[:, 0])), np.degrees(np.arccos(np.clip(-v[:, 2], -1, 1)))
        ax.plot(a, r, color=BLUE, lw=2.4, zorder=4)
        i = int(np.argmax(r))
        ax.annotate(names[move], (a[i], r[i]), xytext=(-4, 9) if move == "side" else (7, 5), textcoords="offset points", fontsize=10, zorder=5)
    ax.set_ylim(0, 180)
    ax.set_yticks([45, 90, 135], ["45\u00b0", "90\u00b0", "135\u00b0"], color=MUTED, fontsize=9)
    ax.set_rlabel_position(200)
    ax.set_xticks(np.radians([0, 90, 180, 270]), ["forward", "out to\nthe side", "back", "across\nthe body"])
    ax.tick_params(axis="x", pad=16)
    ax.grid(color=GRID, lw=0.8)
    ax.spines["polar"].set_color(GRID)
    ax.legend(handles=[Line2D([], [], color="#fbd3bd", lw=9, label="the slow-down can act here"), Line2D([], [], color=BLUE, lw=2.4, label="simulated movements")],
              loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False)
    ax.set_title("Where the right upper arm points: hanging at the centre, straight up at the rim", fontsize=12, pad=16)
    fig.tight_layout()
    fig.savefig(out_dir / "slow-down-map.png", facecolor="white", metadata={"Software": None})
    plt.close(fig)


def main() -> int:
    if sys.argv[1:2] == ["--figures"]:
        slow_map(Path(sys.argv[2]))
        figures(Path(sys.argv[2]))
        return 0
    doc = build()
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(doc))
    print(f"wrote {OUT}: {len(doc['screens'])} screens of {len(doc['motors'])} motors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
