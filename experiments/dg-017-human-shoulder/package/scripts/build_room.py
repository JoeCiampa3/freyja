"""dg-017: the shoulder's room as one small file, so that every later script here runs from the package alone. Needs the repo and its envelope cache.

Fields on a 2 mm lattice round the right shoulder joint, mm, stored in quarter millimetres: `skin` depth under the chest's skin less the 5 mm shell, `arm` the same for
the hanging upper arm, `wall` distance outside the rib wall, `spine` distance outside the spine's room, `zones` distance outside Harmonia's no-hardware zones (breast and
rib cover). Also the required arm directions (analysis/shoulder_axis_search.py), 4 degrees apart. Writes data/room.npz."""
import sys
import numpy as np
from paths import PKG, ROOT, SJC
sys.path[:0] = [str(ROOT / p) for p in ("experiments/memo164-shoulder-roll", "experiments/dg-016-shoulder-rework/package/scripts", "experiments/memo156-shoulder-pitch", "analysis", "tools")]
from scipy import ndimage
from load import load
from frame import thin
from places import NO_HARDWARE
from p1_numbers import required_dirs
r = load()["room"]; s, G, F = r.s, r.G, r.F; edt = ndimage.distance_transform_edt
_, reg = s.cage.at(G.P + s.off_T); ban = (np.isin(reg, NO_HARDWARE) & (F.wall.ravel() > 0) & (F.skin_T.ravel() > -s.t)).reshape(G.shape)
f = {"skin": G.f["thorax"], "arm": G.f["arm"], "wall": G.f["wall"], "spine": G.f["spine"], "zones": np.where(ban, -edt(ban), edt(~ban)) * G.H}
np.savez_compressed(PKG / "data/room.npz", **{k: np.round(np.clip(v, -120, 120) * 4).astype(np.int16) for k, v in f.items()}, origin=G.o, h=G.H, sjc=SJC, ball=s.R_B, uc=s.uc, dirs=thin(required_dirs(), 4.0))
print(G.shape, {k: (round(float(v.min()), 1), round(float(v.max()), 1)) for k, v in f.items()})
