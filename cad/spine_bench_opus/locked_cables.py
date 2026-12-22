"""How far the bench level can turn on six locked cables before one reaches its breaking load, and what side bend asks of a left and right pair.

    python cad/spine_bench_opus/locked_cables.py

Reads the layout and its predictions (rope stiffness, seat to seat lengths). Linear rope, preload included, rigid parts.
"""
import json
import math
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[2] / "data/spine_bench"
LAYOUT = json.loads((DATA / "l45_layout.json").read_text())["tendons"]
PRED = json.loads((DATA / "l45_predictions.json").read_text())["tendons"]
EA, MBL = PRED["rope"]["ea_n"]["value"], 1000 * LAYOUT["rope_mbl_kn"]["value"]
PRE = {"back": 470.5, "front": 700.0, "side": 300.0}                     # N a cable, record 0056 D4
NAMES = list(PRED["seat_to_seat_mm"])


def length(t, fwd, side):
    a, b = -math.radians(fwd), math.radians(side)
    r = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array(
        [[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    p = LAYOUT["paths"][t]
    return np.linalg.norm(r @ np.array(p["l4_mouth"]["value"]) - np.array(p["l5_mouth"]["value"]))


def tension(t, fwd, side, e=1.0):
    return PRE[t.split("_")[0]] + e * EA / PRED["seat_to_seat_mm"][t]["value"] * (length(t, fwd, side) - length(t, 0, 0))


for name, pose in (("forward", lambda q: (q, 0)), ("back", lambda q: (-q, 0)), ("side", lambda q: (0, q))):
    for e in (0.7, 1.0, 1.3):
        q = next(q for q in np.arange(0, 15, 0.005) if max(tension(t, *pose(q), e) for t in NAMES) > MBL)
        print(f"{name}: rope modulus x {e}: {max(NAMES, key=lambda t: tension(t, *pose(q), e))} reaches {MBL:.0f} N at {q:.2f} deg")
print("side bend 4.3 deg, change in length (mm):", {t: round(float(length(t, 0, 4.3) - length(t, 0, 0)), 2) for t in NAMES})
