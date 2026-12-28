"""The chosen layout's chest-fixed parts as surface points in the fits' frame."""
import json
import os

import numpy as np

from mech import A2, HERE, U, ring  # first: it sets the import path
from load import load
from joint import IN, place

d = load(); s = place(d["room"].s); b = json.loads((HERE / "data" / os.environ.get("LAYOUT", "slim-0-25-0-1.json")).read_text()); c1, c2 = np.array(b["pitch_axis_mm"]), np.array(b["roll_axis_mm"]); S = b["fixed"] + b["carried"]


def pts(lo, hi, r):
    k = ring(r, (hi - lo) / 2, 4.0); return c1 + k[:, :1] * A2 + k[:, 1:2] * np.cross(U, A2) + (k[:, 2:] + (lo + hi) / 2) * U


P = np.vstack([pts(*x) for x in b["fixed"]])
