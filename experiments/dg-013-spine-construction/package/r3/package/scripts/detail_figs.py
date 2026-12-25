"""dg-007 detail, job 7: drawing-like figures per representative level (top view of the endplate, side view of two vertebrae).
Imported by detail.py. matplotlib, Agg backend, fixed sizes and fonts (deterministic output up to the PNG encoder)."""
from __future__ import annotations

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

import detail_geom as DG  # noqa: E402
import levels as LV  # noqa: E402

plt.rcParams.update({"font.size": 13, "axes.titlesize": 15, "axes.labelsize": 13, "svg.hashsalt": "dg007", "path.simplify": False})
COL = {"bone": "#d9d4c7", "body": "#c2b89f", "seat": "#2f6db5", "rim": "#7aa6dd", "tube": "#555555", "back": "#c0392b", "front": "#1e8449",
       "side": "#8e44ad", "boss": "#f5cba7", "pad": "#e67e22", "allow": "#999999"}


def _extent():
    g = DG.GRID
    return [DG.ML[0] - g / 2, DG.ML[-1] + g / 2, DG.AP[0] - g / 2, DG.AP[-1] + g / 2]


def top_view(ax, lev, fit_row, pos, bush_od, tube_wall, pads_d, stops_pos):
    sec = DG.level_sections()[lev]["lower"]
    c = fit_row["chosen"]
    img = np.zeros(sec["solid"].shape + (4,))
    img[sec["solid"]] = matplotlib.colors.to_rgba(COL["bone"])
    img[sec["body"]] = matplotlib.colors.to_rgba(COL["body"])
    ax.imshow(img, origin="lower", extent=_extent(), interpolation="nearest")
    # 10 mm allowance contour
    ax.contour(DG.ML, DG.AP, sec["d_out"], levels=[10.0], colors=COL["allow"], linestyles="--", linewidths=1.2)
    ap0 = c["ap_mm"]
    ax.add_patch(Circle((0, ap0), c["r_p_mm"] + c["rim_mm"], fc=COL["rim"], ec="k", lw=1.2, zorder=3))
    ax.add_patch(Circle((0, ap0), c["r_p_mm"], fc=COL["seat"], ec="k", lw=1.0, zorder=3))
    ax.add_patch(Circle((0, ap0), 8.0, fc="none", ec="white", lw=2.0, ls="--", zorder=4))
    ax.add_patch(Circle((0, ap0), 7.0, fc="white", ec="k", lw=1.0, zorder=4))
    for tn, (a, m) in pos.items():
        col = COL[tn.split("_")[0]]
        ax.add_patch(Circle((m, a), bush_od / 2 + tube_wall, fc=COL["boss"], ec=col, lw=1.0, alpha=0.9, zorder=3))
        ax.add_patch(Circle((m, a), bush_od / 2, fc=col, ec="k", lw=0.8, zorder=4))
    for lab, (a, m), d in stops_pos:
        ax.add_patch(Rectangle((m - d / 2, a - d / 2), d, d, fc=COL["pad"], ec="k", lw=0.8, alpha=0.85, zorder=4))
        if lab:
            ax.text(m, a - d / 2 - 1.0, lab, fontsize=11, ha="center", va="top", zorder=5, clip_on=True,
                    bbox=dict(fc="white", ec="none", alpha=0.7, pad=1))
    ax.plot([0], [0], "k+", ms=14, mew=2, zorder=6)
    xm = max([45.0] + [abs(m) + d / 2 + 3 for _, (a, m), d in stops_pos])
    ax.set_xlim(-xm, xm)
    ax.set_ylim(-70, 40)
    ax.set_aspect("equal")
    ax.set_xlabel("left - right, mm (from the disc centre)")
    ax.set_ylabel("back - front, mm")
    ax.grid(True, lw=0.4, alpha=0.5)
    ax.set_title(f"{lev}: top of {DG.vert_label(lev, 'lower')} (section 3 mm in)\nseat {2 * (c['r_p_mm'] + c['rim_mm']):.1f} mm at {ap0:+.2f} mm, margin {c['margin_mm']:.2f} mm")
    handles = [Circle((0, 0), 1, fc=COL[k], ec="k") for k in ("seat", "rim", "back", "front", "side", "boss", "pad")]
    ax.legend(handles, ["cup (r_p)", "metal rim", "back tube", "front tube", "side tube", "boss + print wall", "stop pad backing"],
              loc="lower left", fontsize=10, framealpha=0.9)


def side_section(lev):
    """Sagittal sections (ml = 0) of the two vertebrae at a level, in the level frame: raster over (ap, n)."""
    g = DG.level_geo()[lev]
    nn, ap, ml = g["frame"]
    frame = (ml, ap, nn)
    out = {}
    for side in ("upper", "lower"):
        lab = DG.vert_label(lev, side)
        v, f = DG.meshes()[LV.VERTEBRA_OBJECTS[lab]]
        sec = LV.section_solid(v, f, g["c"], frame)
        out[side] = sec[0] if sec is not None else None
    return out


def side_view(ax, lev, fit_row, lay_row, plate_t, bush_len, rt_level):
    g = DG.level_geo()[lev]
    s = side_section(lev)
    ext = _extent()                       # rows: ap (AP axis), cols: n (ML axis of the raster)
    for side, col in (("upper", "#cfc6b0"), ("lower", "#bfb59a")):
        if s[side] is None:
            continue
        img = np.zeros(s[side].shape + (4,))
        img[s[side]] = matplotlib.colors.to_rgba(col)
        ax.imshow(np.transpose(img, (1, 0, 2)), origin="lower", extent=[ext[2], ext[3], ext[0], ext[1]], interpolation="nearest")
    c = fit_row["chosen"]
    rp, ap0, t = c["r_p_mm"], c["ap_mm"], g["t"]
    zp = -c.get("pivot_drop_mm", 0.0)
    th = np.linspace(math.pi, 2 * math.pi, 100)
    ax.fill_between(ap0 + rp * np.cos(th), zp + rp * np.sin(th), t / 2, color=COL["seat"], alpha=0.85, zorder=3, label="dome (6061)")
    ax.plot(ap0 + (rp + 3) * np.cos(th), zp + (rp + 3) * np.sin(th), color="#e5e8e8", lw=5, zorder=2, label="POM cup 3 mm")
    ax.add_patch(Rectangle((ap0 - rp, t / 2), 2 * rp, plate_t, fc="#7f8c8d", ec="k", zorder=3, label=f"plates {plate_t:g} mm"))
    cup_bot = zp - (rp + 3)
    ax.add_patch(Rectangle((ap0 - rp - c["rim_mm"], cup_bot - plate_t), 2 * (rp + c["rim_mm"]), plate_t, fc="#7f8c8d", ec="k", zorder=3))
    ax.add_patch(Rectangle((ap0 - 8, t / 2 + plate_t), 16, 20, fc="#aab7b8", ec="k", zorder=2, label="16 x 13 tube"))
    ax.add_patch(Rectangle((ap0 - 8, cup_bot - plate_t - 20), 16, 20, fc="#aab7b8", ec="k", zorder=2))
    ax.add_patch(Rectangle((ap0 - 6.5, -40), 13, 80, fc="white", ec="none", alpha=0.5, zorder=2))
    for grp, a in (("back", ap0 - lay_row["back_new_mm"]), ("front", ap0 + lay_row["front_new_mm"])):
        ax.plot([a, a], [-40, 40], color=COL[grp], lw=2.5, zorder=5, label=f"{grp} tendon")
        for zz in (t / 2, -t / 2):
            ax.add_patch(Rectangle((a - 4, zz if zz > 0 else zz - bush_len), 8, bush_len, fc=COL["boss"], ec=COL[grp], zorder=4))
    ax.plot([ap0], [zp], "k+", ms=14, mew=2, zorder=6)
    ax.axhline(t / 2, color="k", lw=0.6, ls=":")
    ax.axhline(-t / 2, color="k", lw=0.6, ls=":")
    ax.set_xlim(-65, 45)
    ax.set_ylim(-35, 35)
    ax.set_aspect("equal")
    ax.set_xlabel("back - front, mm (from the disc centre)")
    ax.set_ylabel("along the disc normal, mm")
    ax.grid(True, lw=0.4, alpha=0.5)
    ax.set_title(f"{lev}: side view at the mid-line\nback lever {lay_row['back_new_mm']:.1f}, front {lay_row['front_new_mm']:.1f} mm (0.57)")
    ax.legend(loc="lower left", fontsize=10, framealpha=0.9)


def figure(path, lev, fit_row, pos, lay_row, plate_t, bush, tube_wall, stops_pos, rt_level):
    fig, axs = plt.subplots(1, 2, figsize=(17, 8.5), dpi=110)
    top_view(axs[0], lev, fit_row, pos, bush["od_mm"], tube_wall, None, stops_pos)
    side_view(axs[1], lev, fit_row, lay_row, plate_t, bush["length_mm"], rt_level)
    fig.suptitle(f"Freyja spine column, lead L2 detail at {lev} (dg-007 detail.py; 10 mm allowance dashed)", fontsize=16)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)
