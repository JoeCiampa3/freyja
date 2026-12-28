"""dg-017, memo 167c: a working copy of data/ with her shoulder joint moved in. The sculpt's raised arm is lowered about the new joint instead of the old one, so the arm's skin goes with it: the hanging elbow
moves in by the whole step, the top of the arm only by part of it, and down. Chest skin, ribs and spine stay. The arm's field is resampled from room.npz, not rebuilt from the mesh.
Usage: move_joint.py <mm in> <new folder>. Then set DG017_JOINT_IN and DG017_VIEW to the same two and run hinge.py 110, rhythm.py, fit.py as before."""
import shutil, sys
from pathlib import Path
import numpy as np
from scipy import ndimage
from paths import PKG, SJC, rot
S0, ELBOW = np.array([15.5197, -192.4701, 1349.2604]), np.array([25.4512, -345.8044, 1145.5618]); LEAN = rot(np.array([0, 1.0, 0]), np.radians(3.57))   # mesh frame x forward, y left, z up (arm_bodies.json); mesh to chest frame (memo 166b)


def lower(s):
    """The turn that takes the sculpt's arm, from joint s to the elbow, straight down."""
    u = LEAN @ (ELBOW - s); u /= np.linalg.norm(u); a = np.cross(u, [0, 0, -1.0]); return rot(a, np.arcsin(np.linalg.norm(a)))


if __name__ == "__main__":
    d, out = float(sys.argv[1]), Path(sys.argv[2]) / "data"; out.mkdir(parents=True, exist_ok=True); step = np.array([0, d, 0]); Z = dict(np.load(PKG / "data/room.npz")); H = float(Z["h"]); O = Z["origin"]
    R0, R1 = lower(S0), lower(S0 + step); G = np.stack(np.meshgrid(*[np.arange(n) for n in Z["arm"].shape], indexing="ij"), -1).reshape(-1, 3) * H + O
    X = (G - SJC - step) @ R1 @ R0.T + step @ R0.T                       # a point of the arm hung from the new joint, seen in the arm hung from the old one, from the old joint
    a = ndimage.map_coordinates(Z["arm"].astype(np.float32), ((X + SJC - O) / H).T, order=1, mode="nearest").reshape(Z["arm"].shape); Z["arm"] = np.round(a).astype(np.int16); Z["sjc"] = SJC + step
    np.savez_compressed(out / "room.npz", **Z)
    for f in ("recordings.json", "cage.npz", "u1.json"):
        shutil.copy(PKG / "data" / f, out)
    print("the old joint's flesh moves by", (R1 @ (-step) + step).round(1), "the elbow by", (step + (np.linalg.norm(ELBOW - S0) - np.linalg.norm(ELBOW - S0 - step)) * np.array([0, 0, 1.0])).round(1))
