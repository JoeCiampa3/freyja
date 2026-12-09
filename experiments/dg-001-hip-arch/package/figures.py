"""dg-001-hip-arch: the report's figures, drawn from the result files and the engine (no number is typed here).

    python figures.py speed      figures/torque_speed.png   what the two main units are asked for against what the AKE90-8 allows, model axes and turned axes
    python figures.py turn       figures/turn_angle.png     the pair's utilization against the turn of the two main axes, both boundaries
    python figures.py fit        figures/fit_<pack>.png     front and side silhouettes of the packs named in FIT_PACKS

Static images for a memo: the values behind every mark are in results/*.json. Colours: three categorical slots that pass the colour-vision checks on a white surface
(blue #257de0 the demand, orange #f47230 the vendor chart, aqua #00b894 the two-point line); the lines also differ by dash and carry their names.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parent / "figures"
RES = HERE / "results"

INK, INK2, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
FIT_PACKS = ()


def _style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE, "font.family": "DejaVu Sans", "font.size": 10,
        "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": GRID, "axes.linewidth": 1.0,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 1.0, "grid.linestyle": "-", "axes.spines.top": False, "axes.spines.right": False,
        "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "xtick.major.size": 0, "ytick.major.size": 0, "lines.solid_capstyle": "round",
    })
    return plt


def _save(fig, name):
    OUT.mkdir(exist_ok=True)
    path = OUT / name
    fig.savefig(path, dpi=160, bbox_inches="tight", metadata={"Software": None})
    print(path.relative_to(HERE.parent).as_posix())


def speed():
    """Four panels: the unit behind the flexion and adduction hinges (model axes), and behind the two turned axes, each at the chart scan's best ratio. Every motoring sample of
    the walking cases at 1.5 times its torque, against the vendor chart, the two-point line and the T_rep = T_cont cap."""
    plt = _style()
    from hiparch import catalog, chain, layouts, rows
    from candidates import scorer_cases
    from study_load import unit
    scan = json.loads((RES / "turned_scan_chart.json").read_text(encoding="utf-8"))["sets"]["ake90-8|t_cont"]
    phi = float(scan["best_phi_deg"])
    catalog.BOUNDARY = "chart"
    u = unit("ake90-8")
    line = catalog.load(u.id, 48, boundary="two_point")
    cs = [c for c in scorer_cases() if not c.info.get("static")]
    panels = [("Model axes: flexion unit", 0.0, 0, scan["model_axes_phi_0"]["axis"][0]), ("Model axes: adduction unit", 0.0, 1, scan["model_axes_phi_0"]["axis"][1]),
              (f"Turned {abs(phi):.0f}°: unit on axis 1", phi, 0, scan["best"]["axis"][0]), (f"Turned {abs(phi):.0f}°: unit on axis 2", phi, 1, scan["best"]["axis"][1])]
    fig, axs = plt.subplots(1, 4, figsize=(13.5, 4.4), sharey=True, sharex=True)
    for ax, (title, ph, k, best) in zip(axs, panels):
        n = best["n"]
        lay = layouts.serial([u] * 3, n=(n, n, n), eta=[layouts.CABLE_ETA] * 3)
        T, W = [], []
        for c in cs:
            tau, w = rows.port_trials(chain.to_chain(c, ph), lay)
            m = tau[:, :, k] * w[:, :, k] > 0.0
            T.append(np.abs(tau[:, :, k][m]))
            W.append(np.abs(w[:, :, k][m]))
        T, W = rows.FACTORS["envelope"] * np.concatenate(T), np.concatenate(W) / catalog.RPM
        ax.scatter(W, T, s=3, color=BLUE, alpha=0.12, linewidths=0, rasterized=True, zorder=2)
        ct, cw = np.asarray(u.curve[0]), np.asarray(u.curve[1]) / catalog.RPM
        ax.plot(cw, ct, color=ORANGE, lw=2, zorder=3)
        tt = np.array([0.0, u.t_pk])
        ax.plot(line.w_max(tt) / catalog.RPM, tt, color=AQUA, lw=2, ls=(0, (5, 3)), zorder=3)
        ax.axhline(u.t_cont, color=INK2, lw=1.2, ls=(0, (1, 2)), zorder=3)
        ax.set_title(f"{title}\nratio {n:.2f}:1, worst sample {best['u']:.2f} × allowed", fontsize=9.5)
        ax.set_xlim(0, 215)
        ax.set_ylim(0, 180)
        ax.set_xlabel("unit output speed, rpm")
    axs[0].set_ylabel("unit output torque, N m (walking × 1.5)")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", ls="", color=BLUE, markersize=5, label="walking samples at 1.4 and 1.6 m/s, torque × 1.5"),
               Line2D([], [], color=INK2, lw=1.2, ls=(0, (1, 2)), label="repeated-peak cap = continuous rating, 55 N m"),
               Line2D([], [], color=ORANGE, lw=2, label="speed limit, vendor 48 V chart"),
               Line2D([], [], color=AQUA, lw=2, ls=(0, (5, 3)), label="speed limit, two-point line (the ticket's)")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.005, 0.895), ncol=4, frameon=False, fontsize=9, handlelength=2.6, columnspacing=2.2)
    fig.suptitle("What walking asks of one AKE90-8 on each main hip axis, against what the unit allows.\nA sample passes when it lies under the cap and left of the speed limit.",
                 x=0.01, y=0.995, ha="left", va="top", fontsize=11, fontweight="bold")
    fig.subplots_adjust(left=0.05, right=0.995, top=0.70, bottom=0.13, wspace=0.06)
    _save(fig, "torque_speed.png")


def turn():
    plt = _style()
    from matplotlib.lines import Line2D
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    ends = {}
    kline = None
    for name, colour, dash, label in (("turned_scan_chart.json", ORANGE, "-", "vendor chart"), ("turned_scan.json", AQUA, (0, (5, 3)), "two-point line (the ticket's)")):
        s = json.loads((RES / name).read_text(encoding="utf-8"))["sets"]["ake90-8|t_cont"]
        rows_ = sorted((float(k), v) for k, v in s["by_phi"].items())
        x = np.array([r[0] for r in rows_])
        y = np.array([min(r[1]["pair"], 9.9) for r in rows_])
        kk = np.array([r[1]["K"]["sigma_floor"] for r in rows_])
        ax.plot(x, y, color=colour, lw=2, ls=dash, zorder=3)
        j = int(np.argmin(np.where(kk >= 0.5, y, 99.0)))
        ax.scatter([x[j]], [y[j]], s=64, color=colour, edgecolors=SURFACE, linewidths=2, zorder=4)
        ax.annotate(f"{y[j]:.2f} at {abs(x[j]):.0f}° turn", xy=(x[j], y[j]), xytext=(x[j], y[j] + (0.09 if "chart" in label else -0.14)), fontsize=9, color=INK, ha="center")
        ends[label] = Line2D([], [], color=colour, lw=2, ls=dash, label=label)
        kline = (x, kk)
    x, kk = kline
    bad = x[kk < 0.5]
    lo = bad[bad < 0].max() if (bad < 0).any() else None
    hi = bad[bad > 0].min() if (bad > 0).any() else None
    if lo is not None:
        ax.axvspan(-46, lo, color="#f2f2f2", zorder=1)
        ax.text(-45.2, 2.34, "grey: the chain comes too close to a singular\npose inside the hip's range (gate K)", fontsize=8, color=INK2, ha="left", va="top")
    if hi is not None:
        ax.axvspan(hi, 46, color="#f2f2f2", zorder=1)
    ax.axhline(1.0, color=INK2, lw=1.2, ls=(0, (1, 2)), zorder=2)
    ax.text(44.5, 0.97, "passes below 1.0", fontsize=8.5, color=INK2, ha="right", va="top")
    ax.legend(handles=list(ends.values()), loc="upper center", bbox_to_anchor=(0.6, 0.98), frameon=False, fontsize=9, handlelength=2.6, title="speed limit used", title_fontsize=9)
    ax.set_xlim(-46, 46)
    ax.set_ylim(0.6, 2.4)
    ax.set_xlabel("turn of the two main axes about the vertical, degrees (0 = the model's flexion and adduction axes;\nnegative = first axis runs from front-inside to back-outside)")
    ax.set_ylabel("worst-sample utilization of the pair")
    ax.set_title("Two AKE90-8, one per main axis, repeated-peak rating = continuous rating:\nturning the axes shares the load between the two units")
    fig.tight_layout()
    _save(fig, "turn_angle.png")


def basis():
    """The two flexion torques against the turn (vendor chart, one AKE90-8 an axis, with the speed margin): why the turn stays near -25 degrees."""
    plt = _style()
    fig, ax = plt.subplots(figsize=(7.6, 4.2))
    a = json.loads((RES / "trep_needed_chart.json").read_text(encoding="utf-8"))["units"]["ake90-8"]["turn_scan_1_plus_1"]
    b = json.loads((RES / "trep_needed_dataset_direct_fe_chart.json").read_text(encoding="utf-8"))["units"]["ake90-8"]["turn_scan_1_plus_1"]
    x = np.array(sorted(float(k) for k in set(a) & set(b)))
    ya = np.array([a[f"{v:g}"]["with_speed_margin"] for v in x])
    yb = np.array([b[f"{v:g}"]["with_speed_margin"] for v in x])
    ax.plot(x, ya, color=BLUE, lw=2, marker="o", ms=5, zorder=3, label="flexion torque from the model's inverse dynamics (A_filtered)")
    ax.plot(x, yb, color=ORANGE, lw=2, marker="o", ms=5, zorder=3, label="flexion torque from the dataset's own moment")
    w = np.maximum(ya, yb)
    j = int(np.argmin(w))
    ax.scatter([x[j]], [w[j]], s=90, facecolors="none", edgecolors=INK, linewidths=1.5, zorder=5)
    ax.annotate(f"the worse of the two is least here:\n{w[j]:.2f} at {abs(x[j]):.0f}° turn", xy=(x[j], w[j] - 0.012), xytext=(x[j] - 5.5, 1.04), fontsize=9, color=INK, ha="left",
                arrowprops={"arrowstyle": "-", "color": INK2, "lw": 1})
    ax.axhline(1.0, color=INK2, lw=1.2, ls=(0, (1, 2)), zorder=2)
    ax.text(x.max(), 0.98, "passes below 1.0", fontsize=8.5, color=INK2, ha="right", va="top")
    ax.legend(loc="upper left", frameon=False, fontsize=9, handlelength=2.6)
    ax.set_xlim(x.min() - 2, x.max() + 2)
    ax.set_ylim(0.9, 1.95)
    ax.set_xlabel("turn of the two main axes about the vertical, degrees (0 = the model's flexion and adduction axes)")
    ax.set_ylabel("worst-sample utilization of the pair")
    ax.set_title("Two AKE90-8 against the vendor chart, with the speed margin:\nthe best turn depends on which flexion torque is right")
    fig.tight_layout()
    _save(fig, "turn_basis.png")


def _outline(points2):
    from scipy.spatial import ConvexHull
    h = ConvexHull(points2)
    v = np.r_[h.vertices, h.vertices[0]]
    return points2[v, 0], points2[v, 1]


def fit_figures(ids=None):
    """Front and side silhouettes at the neutral pose: the union skin (the envelope's fields), the joint keep-out sphere, each can by its owner, and the reserved spine modules where
    the pack was searched against them. The outlines are projections, so a can that looks close to the silhouette may be clear of the skin in depth: the margins are in the title."""
    plt = _style()
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    from hiparch import fit
    import study_fit
    packs = {}
    for name in ("fit_packs.json", "fit_packs_deep.json"):
        if (RES / name).exists():
            for k, v in json.loads((RES / name).read_text(encoding="utf-8"))["packs"].items():
                if k not in packs or v["verified"]["slack_mm"] > packs[k]["verified"]["slack_mm"]:
                    packs[k] = v
    colour = {"pelvis": BLUE, "carrier": ORANGE, "thigh": AQUA}
    said = {"pelvis": "fixed in the pelvis", "carrier": "on the link below the two main axes", "thigh": "in the thigh (rotation unit)"}
    w0 = study_fit.world("none")
    step = 2.0
    gx, gy, gz = np.arange(-135, 136, step), np.arange(-95, w0.y_mid + 1e-9, step), np.arange(-300, 120, step)
    X, Y, Z = np.meshgrid(gx, gy, gz, indexing="ij")
    inside = (w0.skin(np.c_[X.ravel(), Y.ravel(), Z.ravel()]) > 0).reshape(X.shape)
    views = (("Front view of the right hip\n(the body's midline is the right edge)", 1, gy, inside.any(axis=0), "toward the midline, mm"),
             ("Side view from the right\n(front of the body to the right)", 0, gx, inside.any(axis=1), "forward, mm"))
    for pid in (ids or FIT_PACKS):
        if pid not in packs:
            print("not in the results yet:", pid)
            continue
        pk = packs[pid]
        w = study_fit.world(pk["spec"]["res"])
        parts = [fit.Part(p["name"], p["owner"], "sphere" if p["owner"] == "joint" else "cylinder", p["diameter"], p["length"]).at(p["centre"], p["axis"]) for p in pk["parts"]]
        fig, axs = plt.subplots(1, 2, figsize=(8.6, 7.4), sharey=True, gridspec_kw={"width_ratios": [w0.y_mid + 95, 270]})
        for ax, (title, h, grid, mask, xl) in zip(axs, views):
            ax.contourf(grid, gz, mask.T.astype(float), levels=[0.5, 1.5], colors=["#f2f2f2"], zorder=1)
            ax.contour(grid, gz, mask.T.astype(float), levels=[0.5], colors=["#bdbdbd"], linewidths=1.0, zorder=2)
            ax.axhline(0.0, color=INK2, lw=1.0, ls=(0, (1, 2)), zorder=2)
            for p in parts:
                pts = fit.surface(p, 4.0)[:, [h, 2]]
                ox, oz = _outline(pts)
                if p.owner == "joint":
                    ax.plot(ox, oz, color=INK2, lw=1.2, zorder=3)
                else:
                    ax.fill(ox, oz, color=colour[p.owner], alpha=0.25, zorder=3, lw=0)
                    ax.plot(ox, oz, color=colour[p.owner], lw=2, zorder=4)
            if pk["spec"]["res"] != "none":
                for m, _ in w.reserved:
                    if abs(m.centre[1]) < 60 or h == 1:
                        ox, oz = _outline(fit.surface(m, 4.0)[:, [h, 2]])
                        ax.plot(ox, oz, color=INK, lw=1.2, ls=(0, (4, 2)), zorder=5)
            ax.set_aspect("equal")
            ax.set_title(title, fontsize=9.5)
            ax.set_xlabel(xl)
            ax.set_ylim(-300, 118)
            ax.grid(False)
        axs[0].set_ylabel("height above the hip joint centre, mm")
        axs[0].set_xlim(-95, w0.y_mid)
        axs[1].set_xlim(-135, 135)
        t = pk["verified"]["terms"]
        owners = [o for o in ("pelvis", "carrier", "thigh") if any(p.owner == o for p in parts)]
        handles = [Patch(facecolor="#f2f2f2", edgecolor="#bdbdbd", label="skin (sculpted envelope), neutral pose")] + \
                  [Patch(facecolor=colour[o], alpha=0.5, edgecolor=colour[o], label="actuator can " + said[o]) for o in owners] + \
                  [Line2D([], [], color=INK2, lw=1.2, label=f"joint keep-out sphere, radius {pk['spec']['joint_radius']:.0f} mm")]
        if pk["spec"]["res"] != "none":
            handles.append(Line2D([], [], color=INK, lw=1.2, ls=(0, (4, 2)), label="reserved spine modules"))
        fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.94), ncol=2, frameon=False, fontsize=8.5)
        rs = "not checked" if t["rom_skin"] is None else f"{t['rom_skin']:+.1f} mm"
        fig.suptitle(f"{pid}\nskin margin at the neutral pose {t['skin']:.1f} mm (5 required); least gap between parts {t['pair']:+.1f} mm;\n"
                     f"skin margin over the hip's range {rs}", x=0.01, y=0.995, ha="left", va="top", fontsize=10, fontweight="bold")
        fig.subplots_adjust(left=0.09, right=0.99, top=0.78, bottom=0.07, wspace=0.04)
        _save(fig, "fit_" + pid.replace("/", "_").replace("+", "_") + ".png")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("speed", "turn", "basis", "fit"))
    ap.add_argument("ids", nargs="*", help="fit: pack ids (default FIT_PACKS)")
    ns = ap.parse_args(argv)
    {"speed": speed, "turn": turn, "basis": basis, "fit": lambda: fit_figures(ns.ids)}[ns.what]()
    return 0


if __name__ == "__main__":
    sys.exit(main())
