"""The summary picture: where the recommended set's sensors sit on the body, and how the sets compare on price.

Reads data/results/totals.json and score.json. Writes figures/summary.png. Entry point: python figure.py
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import sensorlib as sl

INK, MUTED, BLUE, ORANGE, AQUA, GREY = "#191919", "#666666", "#257de0", "#f47230", "#00b894", "#c9c9c9"


def main() -> None:
    mujoco, m, d = sl.load_model()
    mujoco.mj_forward(m, d)
    score, tot = sl.read("score.json"), sl.read("totals.json")
    pick = score["rank"][0]

    def anchor(j):
        p = d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)]
        return float(p[1]), float(p[2])

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 6.2), gridspec_kw={"width_ratios": [1.0, 1.15]}, dpi=150)
    # the body, seen from the front, as lines between joint centres
    chains = [["ankle_pdflex_right", "knee_right", "hip_fe_right", "lsj_fe", "tj_fe", "cj_fe"],
              ["ankle_pdflex_left", "knee_left", "hip_fe_left", "lsj_fe"],
              ["tj_fe", "shoulder_fe_right", "elbow_right", "wrist_right"], ["tj_fe", "shoulder_fe_left", "elbow_left", "wrist_left"]]
    for ch in chains:
        pts = [anchor(j) for j in ch]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=GREY, lw=7, solid_capstyle="round", zorder=1)
    hy, hz = anchor("cj_fe")
    ax.add_patch(plt.Circle((hy, hz + 0.11), 0.085, color=GREY, zorder=1))
    for side in ("right", "left"):
        ay, az = anchor(f"ankle_pdflex_{side}")
        ax.plot([ay, ay], [az, 0.0], color=GREY, lw=7, solid_capstyle="round", zorder=1)
    enc = ["hip_fe", "knee", "ankle_pdflex", "shoulder_fe", "elbow"]
    for j in enc:
        for side in ("right", "left"):
            y, z = anchor(f"{j}_{side}")
            ax.scatter([y], [z], s=70, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
    ly, lz = anchor("lsj_fe")
    ty, tz = anchor("tj_fe")
    ax.scatter([ly], [lz - 0.03], s=70, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.scatter([ly + 0.035], [lz - 0.005], s=110, marker="s", color=ORANGE, edgecolor="white", linewidth=1.5, zorder=4)
    ax.scatter([ly + 0.035], [lz + 0.45 * (tz - lz)], s=110, marker="s", color=ORANGE, edgecolor="white", linewidth=1.5, zorder=4)
    for side in ("right", "left"):
        ay, _ = anchor(f"ankle_pdflex_{side}")
        ax.scatter([ay], [0.0], s=120, marker="^", color=AQUA, edgecolor="white", linewidth=1.5, zorder=4)
    lab = dict(fontsize=9.5, color=INK, va="center")
    ax.annotate("2 motion sensors (IMU):\npelvis and L1 of the spine", (ly + 0.045, lz + 0.1), xytext=(0.33, lz + 0.12), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), **lab)
    ky, kz = anchor("knee_left")
    ax.annotate("25 angle sensors (ring encoders):\none at every driven joint\n(3 at each hip and shoulder,\n2 at each ankle, 3 on the spine drive)\nand one at each toe", (ky + 0.01, kz), xytext=(0.33, kz + 0.02), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), **lab)
    fy, _ = anchor("ankle_pdflex_left")
    ax.annotate("8 load cells:\n4 under each foot", (fy + 0.012, 0.0), xytext=(0.33, 0.06), arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), **lab)
    ax.set_xlim(-0.42, 0.95)
    ax.set_ylim(-0.08, 1.78)
    ax.set_aspect("equal")
    ax.axis("off")
    t = tot["sets"][pick]
    ax.set_title(f"The set that passes every check: {t['items']} sensors,\nabout {t['mass_g'] / 1000:.2f} kg and ${t['price_usd'] / 1000:.1f}k", fontsize=11.5, color=INK, loc="left")

    order = ["A1", "A2", "A2b", "A2c", "A4", "A3"]
    names = {"A1": "Lean: motor sensors only,\nno foot sensor", "A2": "Core: ring encoders on legs\nand spine, load cells",
             "A2b": "Core, each foot's cells\nsplit over two boards", "A2c": "Core, split boards, ring\nencoders on every joint",
             "A4": "Core plus a motion\nsensor in each foot", "A3": "Six-axis force sensors\nat the ankles"}
    why = {"A1": "fails: cannot sense the floor force\nor know joint angles at power-on",
           "A2": "fails: arm and toe encoders too coarse", "A2b": "fails: arm and toe encoders too coarse",
           "A2c": "passes every check", "A4": "fails: arm and toe encoders too coarse",
           "A3": "fails: force sensor too coarse at lift-off;\ntakes half the height under the ankle"}
    ys = list(range(len(order)))[::-1]
    for y, sid in zip(ys, order):
        r = score["sets"][sid]
        ok = r["eligible"]
        bx.barh(y, r["S7_price_usd"], height=0.5, color=BLUE if ok else GREY, zorder=2)
        bx.text(r["S7_price_usd"] + 250, y + 0.08, f"${r['S7_price_usd']:,.0f}", va="center", fontsize=10, color=INK)
        bx.text(r["S7_price_usd"] + 250, y - 0.22, ("✓ " if ok else "✗ ") + why[sid], va="center", fontsize=8.2, color=INK if ok else MUTED)
    bx.set_yticks(ys)
    bx.set_yticklabels([names[s] for s in order], fontsize=9, color=INK)
    bx.set_xlim(0, 24000)
    bx.set_xlabel("price of the sensors, bought as single units (US dollars, December 2026)", fontsize=9, color=MUTED)
    for sp in ("top", "right", "left"):
        bx.spines[sp].set_visible(False)
    bx.spines["bottom"].set_color(GREY)
    bx.tick_params(axis="x", colors=MUTED, labelsize=8.5)
    bx.tick_params(axis="y", length=0)
    bx.grid(axis="x", color="#ededed", zorder=0)
    bx.set_title("The six sets compared", fontsize=11.5, color=INK, loc="left")
    fig.tight_layout()
    out = sl.PKG / "figures" / "summary.png"
    fig.savefig(out, metadata={"Software": None})
    print(out)


if __name__ == "__main__":
    main()
