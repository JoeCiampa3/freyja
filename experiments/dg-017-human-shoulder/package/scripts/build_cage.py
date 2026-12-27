"""dg-017: the rib wall and the spine's room over the whole upper chest on her right, for cage_motors.py: room.npz stops 190 mm under the shoulder. Needs the repo and its envelope cache. 3 mm lattice, quarter
millimetres. Writes data/cage.npz."""
import sys
import numpy as np
from paths import PKG, ROOT, SJC
sys.path[:0] = [str(ROOT / p) for p in ("experiments/memo164-shoulder-roll", "experiments/dg-016-shoulder-rework/package/scripts", "experiments/memo156-shoulder-pitch", "analysis", "tools")]
import frame  # noqa: F401,E402  (sets the import paths)
from places import Room
H = 3.0; LO, HI = SJC + [-125, -10, -330], SJC + [175, 216, 60]; s = Room().s; A = [np.arange(a, b, H) for a, b in zip(LO, HI)]; P = np.stack(np.meshgrid(*A, indexing="ij"), -1).reshape(-1, 3); sh = tuple(len(a) for a in A)



def spine(P):
    """As memo 156's places.Room has it: memo 152's own reading sits 43 mm too far forward."""
    return np.minimum.reduce([f(P) - clr for f, clr in s.spine])


f = {k: np.where(np.isfinite(v), v, -120).reshape(sh) for k, v in (("wall", s.wall(P)), ("spine", spine(P)))}
np.savez_compressed(PKG / "data/cage.npz", **{k: np.round(np.clip(v, -120, 120) * 4).astype(np.int16) for k, v in f.items()}, origin=LO, h=H); print(sh, {k: (round(float(v.min()), 1), round(float(v.max()), 1)) for k, v in f.items()})
