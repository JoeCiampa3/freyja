"""
wbc_ground: what the whole-body controller (sim/controllers/wbc.py) feels of the floor through its feet while it walks. Pure numpy; no
MuJoCo, no files.

Up to memo 129t she took the floor for level, at one height and with the grip her plan counts on. On a bumpy floor that brought her
down: the toe of a leaving foot counts as off the floor once its tip is 5 mm above it, and under a tilted footprint the tip was above
the floor she believed in while it still carried 200 to 300 N. Now each loaded sole tells her the slope and the height it lies on, and
the 5 mm count from the floor under that toe. The soles are still turned to level: turning them to the felt slope brought her down on
a circle over 9 mm bumps, and gained nothing on a straight line.

On a slippery floor she counted on more grip (friction_mu) than there was. Counting on less at all times costs balance on bumps, so
she does it from the first time a loaded foot slides, for the rest of that walk. In the slow walk the feet slide a few millimetres at a
time on such floors and she stays up; there only a longer slide counts (walk_slip_slow_m).
"""
from __future__ import annotations

import numpy as np

UP = np.array([0.0, 0.0, 1.0])


class Ground:
    """params: walk_ground_s (a sole that carries walk_ground_bw of her weight or more is believed with this time constant; none or 0:
    the floor is level, as before), walk_slip_mps, walk_slip_steps, walk_slip_settle_s (a foot slides when it moves along the floor
    faster than this for so many control steps, not counting the first moments after its touchdown), walk_slip_slow_m (and, in the slow
    walk, this far), walk_slippery_mu (the grip the
    plan counts on from then on)."""

    def __init__(self, params, sides, weight_n, rate_hz, grip):
        self.p, self.rate_hz, self.grip = params, float(rate_hz), float(grip)
        self.T = float(params.get("walk_ground_s", 0.0))
        self.full = float(params.get("walk_ground_bw", 0.3)) * float(weight_n)
        self.normal = {s: UP.copy() for s in sides}
        self.over = {s: (0.0, None) for s in sides}               # the sole centre's height over the floor she started on; where, or None
        self.slides = {s: 0 for s in sides}                       # control steps this slide has lasted ...
        self.slid = {s: 0.0 for s in sides}                       # ... and how far it has gone, m
        self.slippery = False

    def touched(self, side):
        """A foot has landed: what is under it is not known yet."""
        self.normal[side], self.over[side], self.slides[side] = UP.copy(), (0.0, None), 0

    def feel(self, side, load_n, R, centre, floor_z):
        """One control step of a sole that lies on the floor (attitude R, centre (3,)) and carries load_n."""
        if self.T <= 0.0:
            return
        a = min(max(float(load_n) / self.full, 0.0), 1.0) / (self.rate_hz * self.T)
        n = self.normal[side] + a * (R[:, 2] - self.normal[side])
        z, _ = self.over[side]
        self.normal[side] = n / np.linalg.norm(n)
        self.over[side] = (z + a * (float(centre[2]) - float(floor_z) - z), np.array(centre[:2], dtype=float))

    def height(self, side, xy) -> float:
        """How high the floor under this foot is at xy, over the floor she started on."""
        z, at = self.over[side]
        if at is None:
            return 0.0
        n = self.normal[side]
        return z - float(n[:2] @ (np.asarray(xy, dtype=float)[:2] - at)) / float(n[2])

    def slide(self, side, force, speed_mps, since_touchdown_s, slow=0.0):
        """One control step of a foot in support: the floor's force on it (3,) and how fast its sole moves along the floor. slow: 1 in
        the slow walk, 0 in the fast one."""
        least = self.p.get("walk_slip_mps")
        if least is None or self.slippery:
            return
        f = np.asarray(force, dtype=float)
        loaded = f[2] >= self.full and since_touchdown_s >= float(self.p["walk_slip_settle_s"])
        self.slides[side] = self.slides[side] + 1 if loaded and speed_mps > float(least) else 0
        self.slid[side] = (self.slid[side] if self.slides[side] > 1 else 0.0) + float(speed_mps) / self.rate_hz
        far = self.slid[side] >= float(slow) * float(self.p["walk_slip_slow_m"])
        # a foot that slides although it is held by more than the plan counts on is no news about the floor
        if self.slides[side] >= int(self.p["walk_slip_steps"]) and far and float(np.linalg.norm(f[:2])) < self.grip * f[2]:
            self.slippery = True

    def grip_share(self) -> float:
        """The share of friction_mu that the plan may use."""
        return min(1.0, float(self.p["walk_slippery_mu"]) / self.grip) if self.slippery else 1.0
