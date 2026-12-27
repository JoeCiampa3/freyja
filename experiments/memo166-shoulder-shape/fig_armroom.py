"""Memo 166b: what the pitch wheel takes out of the upper arm. Reads data/arm-room.json."""
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from motion import HERE, ROOT  # noqa: E402

r = json.loads((HERE / "data/arm-room.json").read_text()); Z, A = np.array(r["down_the_arm_mm"]), np.radians(r["angle_deg_from_inward_to_forward"]); S, W, H = (np.array(r[k]) for k in ("skin_radius_mm", "swept_to_radius_mm", "hanging_radius_mm"))
ORANGE, SKIN, INK, GREY = "#eb6834", "#f4e3d6", "#22252a", "#6b7078"; plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY})
f, (a, b) = plt.subplots(1, 2, figsize=(14, 6.6), gridspec_kw={"width_ratios": [1, 1.15]}); k = int(np.flatnonzero(Z == 40)[0]); x = lambda ang, rad: (-rad * np.cos(ang), rad * np.sin(ang))      # noqa: E731
c = np.r_[np.arange(len(A)), 0]; a.fill(*x(A[c], S[k][c]), fc=SKIN, ec="#b08a6d", lw=2)
for j in range(len(A)):
    if W[k, j] < S[k, j]:
        t = np.linspace(A[j] - np.radians(7.5), A[j] + np.radians(7.5), 6); a.fill(np.r_[x(t, W[k, j])[0], x(t[::-1], S[k, j])[0]], np.r_[x(t, W[k, j])[1], x(t[::-1], S[k, j])[1]], fc=ORANGE, ec="none", alpha=.75)
t = np.linspace(0, 2 * np.pi, 200); R = W[k].min(); a.plot(*x(t, R), color=INK, lw=1.6, ls="--"); a.text(0, 0, f"{2 * R:.0f} mm round\nclear all the way", ha="center", va="center"); a.set_aspect("equal"); a.set_xlim(-64, 64); a.set_ylim(-60, 62)
a.set_title("Upper arm cut across, 40 mm below the shoulder", fontsize=13, weight="bold"); a.text(0, 57, "front", ha="center", color=GREY); a.text(0, -58, "back", ha="center", color=GREY); a.text(-62, 0, "chest\nside", va="center", color=GREY); a.text(62, 0, "outside", ha="right", va="center", color=GREY)
j = int(W[k].argmin()); o = (j + len(A) // 2) % len(A); ok = S[:, j] > 0; b.fill_betweenx(Z[ok], -S[ok, j], S[ok, o], fc=SKIN, ec="#b08a6d", lw=2)
zz = np.linspace(20, 70, 101); w = np.interp(zz, Z, W[:, j]); s = np.interp(zz, Z[ok], S[ok, j]); b.fill_betweenx(zz, -s, -np.minimum(w, s), fc=ORANGE, alpha=.75); b.plot([0, 0], [0, 130], color=INK, lw=1, ls="-."); b.set_ylim(130, 10); b.set_xlim(-64, 64); b.set_aspect("equal")
b.set_title("Cut along the arm, through that spot", fontsize=13, weight="bold"); b.set_ylabel("mm below the shoulder joint"); b.set_xlabel("mm from the arm's axis"); [b.spines[q].set_visible(False) for q in ("top", "right")]; a.axis("off")
b.text(0, 92, "the full arm is free\nfrom about 70 mm down", color=INK, ha="center", bbox=dict(fc=SKIN, ec="none")); f.text(.5, .015, "Orange: swept by the pitch wheel in some arm direction, 2 mm of clearance included. Most of it only when the arm reaches low and forward across her front.", ha="center"); f.tight_layout(rect=(0, .05, 1, 1)); f.savefig(ROOT / "docs/memos/memo166-assets/arm-room.png", dpi=110)
