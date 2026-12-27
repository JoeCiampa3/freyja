"""Memo 156: memo 152's best layouts against the spine where it really is. Writes data/spine_check.json.

`old` is the least clearance of each motor (with its mounts) to the spine column as memo 152 read it, `new` with the registry read in its own frame.
"""
import json

import numpy as np

from places import HERE, ROOT, Room, SIZES, sc

DATA = ROOT / "experiments/dg-016-shoulder-rework/package/data"


def main():
    room = Room()
    s = room.s
    lay = json.loads((DATA / "layout.json").read_text())["inside"]["layout"]
    parts = [("inside the ribs, pitch", "B", lay["pitch_centre_mm"], lay["pitch_axis"]), ("inside the ribs, roll", "B", lay["roll_centre_mm"], lay["roll_axis"])]
    for r in json.loads((DATA / "refined_fits.json").read_text())["rows"]:
        if r["place"] == "beside_the_fall" and r["with_mounts"] and not r["joint_at_the_mesh_shoulder"]:
            parts.append((f"behind the shoulder, ribs in {r['ribs_moved_in_mm']:g} mm", "S" if "ake60" in r["unit"] else "B", r["centre_mm"], r["axis_vector"]))
    out = []
    for name, u, c, w in parts:
        X = s.cylinder_points(np.array(c), np.array(w), SIZES[u][0] / 2 + sc.MOUNT_R, SIZES[u][1] + sc.MOUNT_END, step=3.0)
        new = min(float((f(X) - clr).min()) for f, clr in s.spine)
        out.append({"part": name, "motor_mm": SIZES[u][0], "old_mm": round(float(s.spine_sd(X).min()), 1), "new_mm": round(new, 1)})
        print(out[-1])
    (HERE / "data/spine_check.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
