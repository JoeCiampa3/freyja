"""Drawings of each axis's drive and the reach chart. Writes figures/drive_*.png, figures/reach.png and figures/summary.png.

Entry point: python package/scripts/figures.py   (needs data/interface.json, score.json, room.json)
Schematic, to scale in mm in the S1 plate's own frame (forward to the right, up the plate normal); positions from room.json's fitted pair.
"""
from __future__ import annotations

import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Wedge

import drivelib as dl

FIG = dl.PKG / "figures"
INK, STEEL, CABLE, LINK, BONE, NOTE = "#1f2933", "#7b8794", "#c0392b", "#1f6fb2", "#e8dcc4", "#52606d"


NEED = {}       # motor-zone distances from score.json, filled by main


def setup(ax, title, xl, yl):
    ax.set_aspect("equal")
    ax.set_xlim(*xl)
    ax.set_ylim(*yl)
    ax.set_title(title, fontsize=11, loc="left", color=INK)
    ax.tick_params(labelsize=7, colors=NOTE)
    for s in ax.spines.values():
        s.set_color("#cbd2d9")
    ax.set_xlabel("mm", fontsize=7, color=NOTE)


def draw_fe(ax, I, Rm, Sc):
    m = I["modules"]["A1"]["fe"]
    g = Rm["pair_scan"]["A1 span 60 | hip: none"]["straight_below"]["gentlest"]
    drop = g["fb"][1]
    rb, rf = m["sector_radius_back_mm"], m["sector_radius_front_mm"]
    setup(ax, "Forward-back drive: side view (front of body to the right)", (-110, 190), (-150, 45))
    ax.add_patch(Rectangle((-48, -13), 78, 13, fc=BONE, ec=STEEL, lw=0.8))
    ax.text(-105, -9, "S1 plate\n(top of pelvis)", fontsize=7, color=NOTE)
    ax.add_patch(Circle((0, 6), 12, fc="white", ec=STEEL, lw=0.8))
    ax.text(-14, 22, "L5/S1 pivot", fontsize=7, color=NOTE, ha="right")
    c = (0.0, -drop)
    s0, s1 = m["stroke_deg"]
    ax.add_patch(Wedge(c, rb, 180 - 35 - s0, 180 + 25 - s1, fc="#d9e2ec", ec=INK, lw=1.0))          # back sector on the back-tendon side
    ax.add_patch(Wedge(c, rf, -25 - s0 + 0, 35 - s1, fc="#bcccdc", ec=INK, lw=1.0))                 # front step
    ax.add_patch(Circle(c, 21, fc="none", ec=STEEL, lw=0.8, ls="--"))
    ax.add_patch(Circle(c, 12.5, fc="white", ec=INK, lw=1.2))
    ax.add_patch(Circle(c, 8, fc="white", ec=INK, lw=0.6))
    ax.plot([-rb, -rb], [-drop, 30], color=CABLE, lw=2)
    ax.plot([rf, rf], [-drop, 30], color=CABLE, lw=2)
    ax.text(-rb - 4, 36, "back pair", fontsize=7, color=CABLE, ha="right")
    ax.text(rf + 3, 22, "front\npair", fontsize=7, color=CABLE)
    # link to a pelvis motor
    mx, my = NEED["pelvis cavity"], -drop + 25
    ax.add_patch(Circle((mx, my), 18, fc="white", ec=LINK, lw=1.2))
    ax.plot([0, mx], [-drop + rb, my + 18], color=LINK, lw=1.3)
    ax.plot([0, mx], [-drop - rb, my - 18], color=LINK, lw=1.3)
    ax.text(mx, my, "motor\ndrum", fontsize=7, ha="center", va="center", color=LINK)
    ax.annotate("", xy=(mx, -142), xytext=(0, -142), arrowprops=dict(arrowstyle="<->", color=LINK, lw=0.8))
    lim = Sc["axes"]["forward-back"]["max_distance_open_bound_mm"]
    ax.text(mx / 2, -139, f"open cable pair: up to {lim:.0f} mm (pelvis cavity is {NEED['pelvis cavity']:.0f} mm away)", fontsize=7, ha="center", color=LINK)
    ax.annotate("", xy=(-rb - 22, -drop), xytext=(-rb - 22, 0), arrowprops=dict(arrowstyle="<->", color=NOTE, lw=0.8))
    ax.text(-rb - 25, -drop / 2, f"{drop:.0f}", fontsize=7, ha="right", color=NOTE)
    sc = Sc["modules"]["A1"]["interface"]
    ax.text(60, 40, f"sector radii {rb:.1f} back, {rf:.1f} front (the L5/S1 levers)\n"
                    f"rated {sc['fe_torque_rated_nm']:.0f} N m, everyday peak {sc['fe_torque_recurring_nm']:.0f} N m\n"
                    f"stroke +{s0:.1f} / {s1:.1f} deg, {sc['fe_speed_rad_s']:.2f} rad/s\n"
                    f"25 x 16 shaft on two 6905 bearings\nplay allowed at the shaft: {Sc['links']['forward-back']['play_budget_arcmin']:.1f} arcmin",
            fontsize=7.5, va="top", color=INK)


def draw_side(ax, I, Rm, Sc):
    m = I["modules"]["A1"]["side"]
    g = Rm["pair_scan"]["A1 span 60 | hip: none"]["straight_below"]["gentlest"]
    drop = g["side"][1]
    r = m["sector_radius_mm"]
    st = m["stroke_each_way_deg"]
    setup(ax, "Side-bend drive: front view (her right is to the right)", (-110, 190), (-190, 45))
    ax.add_patch(Rectangle((-30, -13), 60, 13, fc=BONE, ec=STEEL, lw=0.8))
    ax.add_patch(Circle((0, 6), 12, fc="white", ec=STEEL, lw=0.8))
    c = (0.0, -drop)
    ax.add_patch(Wedge(c, r, 90 - 90 - st - 10, 90 + 90 + st + 10, fc="#d9e2ec", ec=INK, lw=1.0))
    ax.add_patch(Circle(c, 10, fc="white", ec=INK, lw=1.2))
    for sgn in (-1, 1):
        ax.plot([sgn * r, sgn * r], [-drop, 30], color=CABLE, lw=2)
    ax.text(-r - 4, 34, "side tendons", fontsize=7, color=CABLE, ha="right")
    ax.add_patch(Circle((0, -g["fb"][1]), 12.5, fc="#f0f4f8", ec=STEEL, lw=0.8, ls="--"))
    ax.text(16, -g["fb"][1], "forward-back shaft (end on is across; shown for height)", fontsize=6.5, color=NOTE, va="center")
    mx, my = NEED["pelvis cavity"], -drop + 30
    ax.add_patch(Circle((mx, my), 16, fc="white", ec=LINK, lw=1.2))
    ax.plot([0, mx], [-drop + r, my + 16], color=LINK, lw=1.3)
    ax.plot([0, mx], [-drop - r, my - 16], color=LINK, lw=1.3)
    ax.text(mx, my, "motor\ndrum", fontsize=7, ha="center", va="center", color=LINK)
    sc = Sc["modules"]["A1"]["interface"]
    lim = Sc["axes"]["side"]["max_distance_open_bound_mm"]
    ax.text(60, 40, f"sector radius {r:.2f} (the L5/S1 side lever)\nrated {sc['side_torque_rated_nm']:.0f} N m, everyday peak {sc['side_torque_recurring_nm']:.0f} N m\n"
                    f"stroke +/-{st:.1f} deg, {sc['side_speed_rad_s']:.2f} rad/s\n25 × 16 shaft on two 6905, fore-aft, {drop:.0f} mm below and {g['side'][0]:.0f} mm forward\nof the pivot; the side tendons turn {g['turn_side_deg']:.0f} deg to reach it\n"
                    f"play allowed: {Sc['links']['side']['play_budget_arcmin']:.1f} arcmin; open cable up to {lim:.0f} mm", fontsize=7.5, va="top", color=INK)


def draw_twist(ax, I, Rm, Sc):
    tw = I["twist"]
    setup(ax, "Twist drive at T8/9: top view (front of body up)", (-110, 190), (-70, 125))
    ax.add_patch(Circle((0, 0), 23.5, fc=BONE, ec=STEEL, lw=0.8))
    ax.add_patch(Circle((0, 0), 12.5, fc="white", ec=INK, lw=1.2))
    ax.add_patch(Circle((0, 0), 8, fc="white", ec=INK, lw=0.6))
    R = 50.0
    half = tw["stop_deg"] + 5
    ax.add_patch(Wedge((0, 0), R, 90 - half, 90 + half, width=R - 23.5, fc="#d9e2ec", ec=INK, lw=1.0))
    ax.text(0, -34, "25 x 16 shaft, two 6905,\nhousing in the chest block", fontsize=7, ha="center", color=NOTE)
    mx, my = 120.0, 85.0
    ax.add_patch(Circle((mx, my), 16, fc="white", ec=LINK, lw=1.2))
    a = math.radians(90 - half)
    ax.plot([R * math.cos(a), mx], [R * math.sin(a), my - 16], color=LINK, lw=1.3)
    ax.plot([-R * math.cos(a), -60, mx], [R * math.sin(a), 105, my + 16], color=LINK, lw=1.3)
    ax.add_patch(Circle((-60, 105), 6, fc="white", ec=LINK, lw=1.0))
    ax.text(mx, my, "motor\ndrum", fontsize=7, ha="center", va="center", color=LINK)
    s = tw["sectors"]["R50"]
    z = Sc["axes"]["twist"]["zones"]["chest"]
    ax.text(60, 40, f"sector R 50 on the lower piece, front\nrated {tw['rated_nm']:.1f} N m ({s['force_rated_n']:.0f} N on the cable)\n"
                    f"sizing set {tw['torque_nm']['sizing_x1']:.1f} N m, corner {tw['torque_nm']['corner_check_x1']:.1f} N m\n"
                    f"+/-{tw['stroke_each_way_deg']:.1f} deg, {tw['speed_rad_s']:.2f} rad/s, {s['travel_each_way_mm']:.0f} mm of cable\n"
                    f"clear of ribs by {s['ribs_mm']:.1f} mm\nplay allowed: {Sc['links']['twist']['play_budget_arcmin']:.0f} arcmin\n"
                    f"motor anywhere in the chest block:\nopen cable {z['open_4_idlers_bound_mm'] / 1000:.1f} m, conduit with 180 deg of bend {z['bowden_180_bound_mm']:.0f} mm",
            fontsize=7.5, va="top", color=INK)


def draw_reach(ax, Sc):
    rows = []
    for axn in ("forward-back", "side", "twist"):
        lm = Sc["links"][axn]["L_max_by_route"]
        for route in ("open, 2 idlers", "open, 4 idlers", "bowden, 45 deg of bend", "bowden, 90 deg of bend", "bowden, 180 deg of bend"):
            rows.append((f"{axn}: {route.replace('bowden', 'conduit')}", lm[route]["bound"]["L_max_mm"], lm[route]["nominal"]["L_max_mm"]))
    rows = rows[::-1]
    y = range(len(rows))
    cap = 700.0
    ax.barh(list(y), [min(r[2], cap) for r in rows], color="#d9e2ec", height=0.7, label="expected friction")
    ax.barh(list(y), [min(r[1], cap) for r in rows], color=LINK, height=0.4, label="worst-case friction")
    for i, r in enumerate(rows):
        ax.text(min(r[2], cap) + 6, i, f"{r[1]:.0f} to {r[2]:.0f}" + (" (off the chart)" if r[2] > cap else ""), fontsize=6.5, va="center", color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels([r[0] for r in rows], fontsize=7)
    nd = Sc["links"]["forward-back"]["needed_mm"]
    for i, (d, lab) in enumerate(((nd["pelvis cavity"], "pelvis cavity"), (nd["abdomen, on a frame carried by the pelvis"], "abdomen frame"), (nd["chest (bend axes)"], "chest"))):
        ax.axvline(d, color=CABLE, lw=0.9, ls="--")
        ax.text(d + (3 if i else -3), -1.15, f"{lab} {d:.0f} mm", fontsize=6.5, color=CABLE, ha="left" if i else "right", va="center")
    ax.set_xlim(0, cap + 130)
    ax.set_ylim(-1.6, len(rows) - 0.4)
    ax.set_xlabel("longest cable run that keeps the slack-free bar, mm", fontsize=8, color=NOTE)
    ax.set_title("How far the motor may sit, by route", fontsize=11, loc="left", color=INK)
    ax.tick_params(labelsize=7, colors=NOTE)
    ax.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False)
    for s in ax.spines.values():
        s.set_color("#cbd2d9")


def main():
    I = dl.load(dl.DATA / "interface.json")
    Rm = dl.load(dl.DATA / "room.json")
    Sc = dl.load(dl.DATA / "score.json")
    NEED.update(Sc["links"]["forward-back"]["needed_mm"])
    FIG.mkdir(exist_ok=True)
    for name, fn in (("drive_forward_back", draw_fe), ("drive_side", draw_side), ("drive_twist", draw_twist)):
        fig, ax = plt.subplots(figsize=(8, 5.4), dpi=150)
        fn(ax, I, Rm, Sc)
        fig.tight_layout()
        fig.savefig(FIG / f"{name}.png", metadata={"Software": None})
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(8, 5.4), dpi=150)
    draw_reach(ax, Sc)
    fig.tight_layout()
    fig.savefig(FIG / "reach.png", metadata={"Software": None})
    plt.close(fig)
    fig, axs = plt.subplots(2, 2, figsize=(15, 10.4), dpi=120)
    draw_fe(axs[0][0], I, Rm, Sc)
    draw_side(axs[0][1], I, Rm, Sc)
    draw_twist(axs[1][0], I, Rm, Sc)
    draw_reach(axs[1][1], Sc)
    fig.suptitle("Spine drive interface (dg-008, memo 137): one shaft per axis, motor on a cable pair", fontsize=13, color=INK, x=0.02, ha="left")
    fig.tight_layout()
    fig.savefig(FIG / "summary.png", metadata={"Software": None})
    plt.close(fig)
    print("figures written:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
