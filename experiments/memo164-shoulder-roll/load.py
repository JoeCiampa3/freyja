"""The shoulder's room, loaded once and kept in a scratch file, so that each check here starts in seconds. Fields are memo 156's (spine corrected)."""
import pickle
import tempfile
from pathlib import Path

from scipy import ndimage

import frame  # noqa: F401  (sets the import paths)

CACHE = Path(tempfile.gettempdir()) / "dg016" / "memo164_room.pkl"


def load():
    if CACHE.exists():
        out = pickle.loads(CACHE.read_bytes())
        out["room"].G._nd = ndimage
        return out
    import numpy as np
    from frame import Axes, thin
    from p1_numbers import required_dirs
    from places import Room
    room = Room()
    ax = Axes(room.s)
    D = required_dirs()
    out = {"room": room, "D": D, "D12": thin(D, 12.0), "D20": thin(D, 20.0)}
    out["q"] = ax.q_of(D)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    room.G._nd = None                                        # a module does not pickle either
    spine, room.s.spine = room.s.spine, []                  # closures do not pickle; the spine is already in the lattice fields
    CACHE.write_bytes(pickle.dumps(out))
    room.s.spine, room.G._nd = spine, ndimage
    return out


if __name__ == "__main__":
    import time
    t = time.time(); d = load(); print(round(time.time() - t, 1), "s;", len(d["D"]), len(d["D12"]), len(d["D20"]))
