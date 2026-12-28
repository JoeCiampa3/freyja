"""Memo 166d: the same room with her shoulder joint further in than the sheet has it (memo 167b: about 176 mm from the midline, not 192.5). Study only.

`place(s, mm)` stands in for the room `s` of load.py. Chest skin and ribs stay where they are. The arm is the sculpt's own arm, lowered about the new joint until the elbow is
straight below it, as today's hanging arm is lowered about today's joint: so the elbow comes in by the full distance and the top of the arm by a few mm. With JOINT_IN_MM set in the
environment, posed.py draws the body the same way. Every script that takes positions from `s.sjc` then counts from the new joint."""
import json
import os

import numpy as np

from motion import SJC, direction, rot

IN = float(os.environ.get("JOINT_IN_MM", 0))
ARM_MM = 255.4                                      # shoulder to elbow (memo 167b)
SCULPT = rot(np.array([0, 1.0, 0]), np.radians(3.57)) @ direction(37.44, 8.71)      # the sculpt's arm in the chest frame (posed.py)
DOWN = np.array([0, 0, -1.0])


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); v = np.cross(a, b); n = np.linalg.norm(v)
    return np.eye(3) if n < 1e-9 else rot(v / n, np.arctan2(n, a @ b))


class Placed:
    def __init__(self, s, mm):
        self._s, self.mm = s, mm; self.sjc = s.sjc + [0, mm, 0]; self.old = s.sjc.copy(); w = self.sjc - s.pivot; self.L_clav = float(np.linalg.norm(w)); self.uc = w / self.L_clav
        old, new = between(SCULPT, DOWN), between(SCULPT * ARM_MM - [0, mm, 0], DOWN)       # sculpt to hanging, about each joint
        self.turn = new @ old.T; self.top = new @ np.array([0, -mm, 0.0])                   # hanging today -> hanging about the new joint: x' = top + turn x

    def __getattr__(self, k):
        return getattr(object.__getattribute__(self, "_s"), k)

    def sd_arm(self, P, R=None):
        x = np.atleast_2d(P) - self.sjc
        if R is not None:
            x = x @ np.asarray(R)
        return self._s.sd_arm((x - self.top) @ self.turn + self.old)

    def ball(self, P):
        return self.R_B - np.linalg.norm(np.atleast_2d(P) - self.sjc, axis=1)


def place(s, mm=IN):
    return Placed(s, mm) if mm else s


def move(b, mm):
    """A layout's parts kept where they are in the chest while the joint goes in: the same solids counted from the new joint."""
    return b | {k: (np.array(b[k]) - [0, mm, 0]).round(2).tolist() for k in ("pitch_axis_mm", "roll_axis_mm")}
