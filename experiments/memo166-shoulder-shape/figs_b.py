"""Memo 166b: pictures with the joint where the sculpt has it. Needs posed.py's renders in the scratch folder."""
import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from motion import ROOT  # noqa: E402
from render_out import OUT  # noqa: E402

A = ROOT / "docs/memos/memo166-assets"; plt.rcParams.update({"font.size": 12, "text.color": "#22252a", "axes.labelcolor": "#22252a"})


def grid(rows, cols, cell, path, size, foot, note=None):
    f, ax = plt.subplots(len(rows), len(cols), figsize=size, squeeze=False)
    for i, r in enumerate(rows):
        for j, c in enumerate(cols):
            a = ax[i, j]; a.imshow(np.asarray(Image.open(OUT / f"{cell(i, j)}.png"))); a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]
            if i == 0:
                a.set_title(c, fontsize=14, weight="bold")
            if j == 0:
                a.set_ylabel(r, fontsize=14, weight="bold")
            if note and note(i, j):
                a.annotate("", note(i, j), (note(i, j)[0] - 150, note(i, j)[1] + 90), arrowprops=dict(arrowstyle="->", color="#d6451b", lw=2.5))
    f.text(.5, .006, foot, ha="center", fontsize=12); f.tight_layout(rect=(0, .025, 1, 1), h_pad=.4, w_pad=.4); f.savefig(A / path, dpi=110, pil_kwargs={"quality": 88}); plt.close(f)


if __name__ == "__main__":
    k = ["base", "slim", "ten"]  # the drive is on her right side only
    grid(["Your sculpt,\narms lowered", "Over the slimmer\ndrive", "For comparison:\n+10 mm all round"], ["Front", "Three-quarter", "Side", "Back"], lambda i, j: f"{k[i]}-hanging-{j}", "slim-hanging.jpg", (17, 13.4),
         "Shoulder joint where the sculpt has it. The slimmer drive moves the skin only at the front of the armpit (drawn on her right side only).")
    p = ["side", "overhead", "reach", "face"]
    grid(["Out to the side", "Overhead", "Reaching forward", "Hand to face"], ["Sculpt", "Over the drive", "Sculpt", "Over the drive"], lambda i, j: f"{('base', 'slim')[j % 2]}-{p[i]}-{(0, 0, 1, 1)[j] if i != 2 else (1, 1, 2, 2)[j]}", "slim-raised.jpg", (17, 17.6),
         "Skin pushed out only where a part would show, with 5 mm to cover it. The pinch at the overhead shoulder is in the drawing on both sides.")
    grid(["Sculpt", "Over the drive"], ["Front", "Three-quarter", "Side", "Back"], lambda i, j: f"{k[i]}-sculpt-{j}", "slim-sculpt-pose.jpg", (17, 9.2), "Her right arm where you sculpted it, about 37 degrees out, so the skin is not bent. The drive is on her right side only.")
    if (OUT / "v2-hanging-0.png").exists():  # memo 166d: renders v0 to v3 are posed.py hanging without and with the drive, today's joint and JOINT_IN_MM=17
        v = ["v0", "v3", "v1", "v2"]
        grid(["Joint today,\nno drive", "Joint today,\ndrive (166b)", "Joint 17 mm in,\nno drive", "Joint 17 mm in,\nrefitted drive"], ["Front", "Three-quarter", "Side", "Back"], lambda i, j: f"{v[i]}-hanging-{j}", "joint-in-hanging.jpg", (17, 17.6),
             "Arms lowered from your sculpt about each joint place. The drive is drawn on her right side only.")
