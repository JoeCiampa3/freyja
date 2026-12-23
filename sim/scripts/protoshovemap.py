"""
The shove map (controller prototype brief 1, section 7 item 4, experiment E1): `fy proto shovemap`.

For each shove direction (every DIRECTION_STEP_DEG degrees; 0 is forward, 90 to her left) it finds, by bisection, the largest
shove the controller survives:

  on_the_spot     the `stand` scenario judged by the stand gate's rules (no step allowed, back to the start, at rest), and
  with_stepping   the `step` scenario judged by the step gate's rules (at most 3 steps, at rest, the walking rules).

A shove is what the gates call one: a velocity change of the pelvis, over gates.yaml's push duration_s (0.1 s), beginning at
the published onset (5 s). "Survived" is the run's verdict under its gate's rules (every finding ok), noise seed SEED. The
bisection keeps [survived, failed] between 0 and UPPER_MPS until the interval is at most RESOLUTION_MPS wide and reports its
lower end; a direction that survives UPPER_MPS is reported as UPPER_MPS with capped = 1. It assumes that survival is
monotonic in the shove's size along a direction; every evaluation is stored, so a non-monotonic direction can be seen.
It also runs SIDEWAYS_MPS shoves to either side under both rules and stores each verdict.

Writes sim/benchmarks/proto_shove_map.json (sorted keys, floats to 7 significant digits, no timestamps or absolute paths;
`generated_by`, `inputs` as the gate result files hash them) and a polar plot (default
docs/memos/memo129-assets/shove_map.png) with both gates' shove limits drawn as ellipses. --dev writes both under
.fy-cache/proto/ instead. Nothing here is a gate.

    fy proto shovemap [--jobs N] [--out DIR] [--dev]
"""
from __future__ import annotations

import argparse
import copy
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import proto
import protoresult as pr

REPO = proto.REPO
GENERATED_BY = "fy proto shovemap"
DIRECTION_STEP_DEG = 22.5
RESOLUTION_MPS = 0.025
UPPER_MPS = 1.0            # twice the step gate's fore-aft limit (0.5 m/s)
SIDEWAYS_MPS = 0.5
SEED = 0
MODES = {"on_the_spot": "stand", "with_stepping": "step"}     # mode -> scenario and gate
JSON_NAME, PNG_NAME = "proto_shove_map.json", "shove_map.png"


def directions() -> list:
    n = int(round(360.0 / DIRECTION_STEP_DEG))
    return [i * DIRECTION_STEP_DEG for i in range(n)]


# ------------------------------------------------------------------------------ the bisection (pure)

def bisect(survives, upper=UPPER_MPS, resolution=RESOLUTION_MPS) -> dict:
    """survives(dv) -> bool. -> {"survived_mps", "failed_mps" (None when capped), "capped" (0/1), "evaluations" [[dv, 0/1]...]}.
    The largest survived shove to within `resolution`, between 0 (taken as survived) and `upper`."""
    evals = []

    def f(dv):
        ok = bool(survives(dv))
        evals.append([float(dv), int(ok)])
        return ok

    if f(upper):
        return {"survived_mps": float(upper), "failed_mps": None, "capped": 1, "evaluations": evals}
    lo, hi = 0.0, float(upper)
    while hi - lo > resolution + 1e-12:
        mid = 0.5 * (lo + hi)
        if f(mid):
            lo = mid
        else:
            hi = mid
    return {"survived_mps": lo, "failed_mps": hi, "capped": 0, "evaluations": evals}


# ------------------------------------------------------------------------------ one shove through the harness

def shove_case(milestone, direction_deg, delta_v_mps, gates) -> dict:
    """A push case as the gates define one, of a given size and direction, at the published onset."""
    p = gates["gates"][milestone]["push"]
    limit = proto.ellipse_limit(direction_deg, p["delta_v_fore_aft_mps"], p["delta_v_lateral_mps"])
    case = {"id": f"shovemap-{direction_deg:g}-{delta_v_mps:g}", "milestone": milestone, "kind": "push", "held_out": False,
            "push": {"direction_deg": float(direction_deg), "fraction": float(delta_v_mps) / limit, "limit_mps": limit,
                     "delta_v_mps": float(delta_v_mps), "onset_s": proto.PUBLISHED_ONSET_S, "duration_s": float(p["duration_s"])}}
    case["duration_s"] = proto.run_length_s(gates, milestone, proto.PUBLISHED_ONSET_S)
    return case


def harness_survives(milestone, direction_deg, delta_v_mps) -> bool:
    gates = proto.load_gates()
    r = proto.run_case(shove_case(milestone, direction_deg, delta_v_mps, gates), SEED, proto.load_scenario(milestone), gates=gates)
    return bool(r["passed"])


def _direction_job(args):
    mode, direction = args
    milestone = MODES[mode]
    return mode, direction, bisect(lambda dv: harness_survives(milestone, direction, dv))


def _sideways_job(args):
    mode, side = args
    return mode, side, int(harness_survives(MODES[mode], 90.0 if side == "left" else 270.0, SIDEWAYS_MPS))


# ------------------------------------------------------------------------------ the map

def shove_map(direction_job=_direction_job, sideways_job=_sideways_job, jobs=1) -> dict:
    """-> {"on_the_spot": {dir: bisect result}, "with_stepping": {...}, "sideways": {mode: {left, right}}}. The jobs are
    injectable (tests run stubs in-process with jobs=1)."""
    work = [(m, d) for m in MODES for d in directions()]
    side = [(m, s) for m in MODES for s in ("left", "right")]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            res, sw = list(ex.map(direction_job, work)), list(ex.map(sideways_job, side))
    else:
        res, sw = [direction_job(w) for w in work], [sideways_job(s) for s in side]
    out = {m: {} for m in MODES}
    for m, d, r in res:
        out[m][_key(d)] = r
    out["sideways"] = {m: {} for m in MODES}
    for m, s, ok in sw:
        out["sideways"][m][s] = ok
    return out


def _key(direction) -> str:
    return f"{float(direction):g}"


def build_result(mapped: dict, gates: dict, controller: dict, inputs: dict) -> dict:
    lim = {MODES[m]: {"fore_aft_mps": float(gates["gates"][MODES[m]]["push"]["delta_v_fore_aft_mps"]),
                      "lateral_mps": float(gates["gates"][MODES[m]]["push"]["delta_v_lateral_mps"])} for m in MODES}
    return {"generated_by": GENERATED_BY, "inputs": inputs, "controller": controller, "seed": SEED,
            "resolution_mps": RESOLUTION_MPS, "upper_bound_mps": UPPER_MPS, "onset_s": proto.PUBLISHED_ONSET_S,
            "shove_duration_s": float(gates["gates"]["step"]["push"]["duration_s"]),
            "directions_deg": [float(d) for d in directions()], "direction_convention": "0 forward, 90 to her left",
            "gate_limits": lim, "on_the_spot": mapped["on_the_spot"], "with_stepping": mapped["with_stepping"],
            "sideways": {"delta_v_mps": SIDEWAYS_MPS, "passed": mapped["sideways"]}}


def _inputs() -> dict:
    groups = {}
    for m in MODES.values():
        scn = proto.load_scenario(m)
        for g, paths in pr.input_files(m, [scn["controller"]["name"]], REPO, scn).items():
            groups[g] = sorted(set(groups.get(g, [])) | set(paths))
    groups["harness"] = sorted(set(groups["harness"]) | {"sim/scripts/protoshovemap.py"})
    return pr.input_hashes(REPO, groups)


# ------------------------------------------------------------------------------ the plot

def plot(result: dict, path) -> Path:
    import math

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ink, ink2 = "#191919", "#666666"
    colour = {"on_the_spot": "#257de0", "with_stepping": "#f47230"}      # categorical slots 1 and 2 (validated defaults)
    label = {"on_the_spot": "survived on the spot (stand rules, no step)", "with_stepping": "survived with stepping (step rules)"}
    gate_label = {"on_the_spot": "stand gate's shove limit", "with_stepping": "step gate's shove limit"}
    fig = plt.figure(figsize=(7.5, 7.8), dpi=120)
    ax = fig.add_subplot(projection="polar")
    ax.set_theta_zero_location("N")          # forward is up
    ax.set_theta_direction(1)                # counter-clockwise: her left is to the left of the plot
    dirs = result["directions_deg"]
    th = [math.radians(d) for d in dirs] + [math.radians(dirs[0])]
    fine = [i * 2.0 for i in range(181)]
    for m in MODES:
        g = result["gate_limits"][MODES[m]]
        r = [proto.ellipse_limit(d, g["fore_aft_mps"], g["lateral_mps"]) for d in fine]
        ax.plot([math.radians(d) for d in fine], r, color=colour[m], lw=1.2, ls=(0, (4, 3)), label=gate_label[m])
    for m in MODES:
        v = [result[m][_key(d)]["survived_mps"] for d in dirs]
        ax.plot(th, v + v[:1], color=colour[m], lw=2.0, label=label[m])
        ax.plot(th[:-1], v, ls="none", marker="o", ms=4.5, color=colour[m], markeredgecolor="white", markeredgewidth=1.0)
    ax.set_rlim(0, result["upper_bound_mps"])
    ax.set_rlabel_position(112.5)
    ax.tick_params(colors=ink2, labelsize=8)
    ax.set_xticks([math.radians(d) for d in range(0, 360, 45)])
    ax.set_xticklabels(["forward", "", "left", "", "back", "", "right", ""], color=ink, fontsize=9)
    ax.grid(color="#dddddd", lw=0.6)
    ax.spines["polar"].set_color("#cccccc")
    ax.set_title("Largest shove survived, by direction (velocity change at the pelvis, m/s)", color=ink, fontsize=10.5, pad=18)
    sw = result["sideways"]["passed"]
    note = (f"Seed {result['seed']}, resolution {result['resolution_mps']} m/s, upper bound {result['upper_bound_mps']} m/s, "
            f"shove {result['shove_duration_s']} s at {result['onset_s']} s.  Sideways {result['sideways']['delta_v_mps']} m/s: "
            + "; ".join(f"{'on the spot' if m == 'on_the_spot' else 'stepping'} left {'pass' if sw[m]['left'] else 'fail'}, "
                        f"right {'pass' if sw[m]['right'] else 'fail'}" for m in MODES))
    fig.text(0.5, 0.02, note, ha="center", va="bottom", fontsize=7.5, color=ink2, wrap=True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False, fontsize=8, labelcolor=ink)
    fig.subplots_adjust(bottom=0.2)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
    return path


# ------------------------------------------------------------------------------ command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto shovemap", description=__doc__.strip().splitlines()[0])
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", help=f"directory for the plot (default docs/memos/memo129-assets/, or .fy-cache/proto/ with --dev)")
    ap.add_argument("--dev", action="store_true", help="write the result and the plot under .fy-cache/proto/")
    a = ap.parse_args(argv)
    dev_dir = REPO / ".fy-cache" / "proto"
    json_path = (dev_dir if a.dev else REPO / "sim" / "benchmarks") / JSON_NAME
    png_dir = Path(a.out) if a.out else (dev_dir if a.dev else REPO / "docs" / "memos" / "memo129-assets")
    t0 = time.perf_counter()
    gates = proto.load_gates()
    mod = proto.simrun.load_controller(proto.load_scenario("step")["controller"])
    controller = {"name": proto.load_scenario("step")["controller"]["name"], "version": str(getattr(mod, "VERSION", ""))}
    mapped = shove_map(jobs=max(1, int(a.jobs)))
    result = build_result(mapped, gates, controller, _inputs())
    pr.write(result, json_path)
    png = plot(pr.read(json_path), png_dir / PNG_NAME)
    print(f"proto shovemap: {sum(len(v['evaluations']) for m in MODES for v in result[m].values()) + 4} runs in "
          f"{time.perf_counter() - t0:.0f} s -> {_rel(json_path)}, {_rel(png)}")
    for m in MODES:
        print(f"  {m:<14} " + " ".join(f"{d:g}:{result[m][_key(d)]['survived_mps']:.3f}" for d in directions()))
    print(f"  sideways {SIDEWAYS_MPS} m/s: {result['sideways']['passed']}")
    return 0


def _rel(p) -> str:
    p = Path(p).resolve()
    try:
        return p.relative_to(REPO).as_posix()
    except ValueError:
        return p.as_posix()


if __name__ == "__main__":
    import sys
    sys.exit(main())
