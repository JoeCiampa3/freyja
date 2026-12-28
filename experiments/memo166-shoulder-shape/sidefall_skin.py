"""Memo 166c: how far the drive pushes the sculpt's skin (arm hanging, not moved by the fall) as it goes in and turns. Display mesh, 5 mm of cover counted."""
import json
import os

import numpy as np

from posed import HERE, LEAN, Pose, bodymod, fg, lm, measure, rot, solids

from free_parts import s as room  # noqa: E402

b = json.loads((HERE / "data/slim-0-25-0-1.json").read_text()); S, D = solids(b, LEAN @ np.array([0, 0, -1.0])); pose = Pose("hanging", D); got, plain = {}, bodymod.load


def load(*a, **k):
    got["B"] = plain(*a, **{**k, "shoulders": False}); return got["B"]


bodymod.load = load; fg.figure.build(lm.load_style(), 1); X = got["B"]; Vp = pose(X.V, X.W); out = []
for deg, t in ((0, 0), (15, 15), (28, 29), (28, 45), (28, 57)):
    R = rot(LEAN.T @ np.array([0, 0, -1.0]), np.radians(deg)); out.append({"turn_deg": deg, "travel_mm": t, **measure(Vp, X.F, [(R @ q[0] - t * (LEAN.T @ room.uc), R @ q[1], *q[2:]) for q in S])}); print(out[-1], flush=True)
(HERE / "data/sidefall-skin.json").write_text(json.dumps(out, indent=1) + "\n"); os._exit(0)
