"""The vendor's torque-speed curve of a catalog unit, read from the image in `catalog/actuators/actuator-torque-curves/` (adr-0009 D6: "the torque-speed boundary at stated voltages").

The catalog's front matter cites two speed points per voltage (rated and no-load); `catalog.Unit.t_boundary` joins them with a straight line [design, this goal]. For some units the
catalog also holds the vendor's test chart at 48 V (output power, efficiency, current and speed against output torque). This module reads the speed trace off that chart:

1. the plot's grid lines are found as the pixel columns and rows that are mostly light grey, and fitted as an arithmetic progression;
2. the calibration below says which torque the first grid column is and which speed the lowest grid row is, and the step of each (typed from the chart's axis labels, the only typed
   numbers; a wrong one shows as a curve that misses the chart's printed rated point, which the tests check);
3. the speed trace is the orange pixels inside the grid; per pixel column the trace's centre row is taken, and the result is thinned to a monotone table.

Reading a chart is accurate to about a pixel (0.4 rpm and 0.3 N m on the AKE90-8's). The chart is a test record at one voltage with the vendor's driver; adr-0009 D4 wants the
boundary at the minimum bus voltage (record 0028, not yet written), so this boundary is provisional like the two-point line it replaces.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
CHARTS = REPO / "catalog" / "actuators" / "actuator-torque-curves"
RPM = 2.0 * np.pi / 60.0
# unit id: torque of the first grid column and the step between columns (N m); speed of the lowest grid row and the step between rows (rpm); the chart's voltage
CALIB = {
    "cubemars-ake90-8-kv35": {"torque_first": 18.0, "torque_step": 18.0, "speed_lowest": 0.0, "speed_step": 18.0, "voltage": 48.0},
    "cubemars-ak10-9-v3-kv60": {"torque_first": 5.5, "torque_step": 5.5, "speed_lowest": 26.0, "speed_step": 26.0, "voltage": 48.0},
}


def _lines(count, need) -> np.ndarray:
    """Centres of the runs of indices whose grey count is at least `need`."""
    idx = np.where(count >= need)[0]
    runs = np.split(idx, np.where(np.diff(idx) > 2)[0] + 1) if len(idx) else []
    return np.array([r.mean() for r in runs])


def _progression(pos) -> tuple:
    """(origin, step) of the arithmetic progression through grid positions, some of which may be missing: position = origin + step * k, k = 0 at the first."""
    step = float(np.median(np.diff(pos)))
    k = np.round((pos - pos[0]) / step)
    a = np.polyfit(k, pos, 1)
    return float(a[1]), float(a[0])


@lru_cache(maxsize=None)
def read(unit_id: str) -> tuple:
    """((torque N m ascending), (speed rad/s)) of the chart's speed trace, about 40 points, monotone non-increasing in speed."""
    from PIL import Image
    cal = CALIB[unit_id]
    im = np.asarray(Image.open(CHARTS / f"{unit_id}.jpg").convert("RGB")).astype(int)
    R, G, B = im[..., 0], im[..., 1], im[..., 2]
    h, w = R.shape
    grey = (np.abs(R - G) < 8) & (np.abs(G - B) < 8) & (R > 200) & (R < 240)
    cols, rows_ = _lines(grey.sum(axis=0), 0.25 * h), _lines(grey.sum(axis=1), 0.2 * w)
    x0, dx = _progression(cols)
    y_low, dy = _progression(rows_[::-1])                      # from the lowest row upward: dy is negative
    orange = (R > 200) & (G > 90) & (G < 175) & (B < 80)
    T, S = [], []
    for x in range(int(np.ceil(x0 - dx)) + 4, w):               # from just right of the axis (one step left of the first grid column)
        ys = np.where(orange[int(rows_.min() - abs(dy)) - 2:int(rows_.max()) + 3, x])[0]
        if len(ys) == 0:
            continue
        y = ys.mean() + int(rows_.min() - abs(dy)) - 2
        T.append(cal["torque_first"] + (x - x0) / dx * cal["torque_step"])
        S.append(cal["speed_lowest"] + (y - y_low) / dy * cal["speed_step"])
    T, S = np.array(T), np.array(S)
    grid = np.linspace(0.0, T.max(), 41)
    s = np.interp(grid, T, S)                                   # below the first read torque the first read speed is held
    s = np.minimum.accumulate(s)
    return tuple(float(v) for v in grid), tuple(float(v * RPM) for v in s)
