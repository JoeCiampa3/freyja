"""analysis/yaw_elbow_room.py (yaw concept brief, Amendment 1, B-E1): what a yaw concept leaves the elbow drive, off axis 3, below the yaw box.

For each start station s0 (inputs: 100 to 160 mm below the SJC in 10 mm steps, the yaw box's lower end, so any yaw length can be read off) down
to the elbow zone's upper face (data/shoulder/yaw_room.json#/ends, by address), and each diameter D (16 to 44 mm in 2 mm steps): the longest
cylinder of diameter D parallel to axis 3, anywhere in the section, lying wholly between s0 and that face; its axis's offset from axis 3
(anterior and medial, mm, the field's x and y; CAD x anterior, z lateral) and its station range. And the free volume below s0, in litres.

The room's rules are Group A's (analysis/yaw_room.py, Room and load(): t = 5, the pinhole rule, memo 65's M3 recomputed and checked against its
file, held as a hard keep-out), with the amendment's two differences: the coaxial column is not subtracted (memo 81 finding 3: it cannot follow
M3 below the box; its route past M3 is unaccounted), and the Ø6 harness is placed where it costs the cylinder least. The yaw box itself lies
wholly above s0, so it removes nothing here.

Method, on field.Section's 0.5 mm raster at 1 mm stations (Group A's step, by address): per station, the distance from each held pixel to the
nearest pixel not held, less half a pixel (the ledger's Chebyshev convention), is the largest radius a cylinder centred there may have at that
station. A centre carries a cylinder of radius r over the stations where that distance is at least r; the longest run of consecutive stations
from s0 down, over all centres, is the cylinder (ties: the run with the larger least clearance, then the first in raster order). The harness:
at every station of the run, a 3 mm radius circle must fit in the held set outside the cylinder (dilated by the harness radius); the candidates
are tried in that order until one leaves the harness room, so the harness costs the cylinder nothing when any candidate of the longest length
admits it. The free volume is the held area (pinhole rule, M3 removed) integrated over the stations by the trapezoid rule.

No arguments. Writes data/shoulder/yaw_elbow_room.json (generated, tracked, banner keys, no timestamp).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import yaw_room as yr  # noqa: E402
from envelope import field  # noqa: E402
from thread.inputs import Inputs  # noqa: E402

OUT = "data/shoulder/yaw_elbow_room.json"
INPUTS = "data/shoulder/inputs/yaw_elbow_room.yaml"
YAW_ROOM = "data/shoulder/yaw_room.json"
INPUT_KEYS = ["s0_below_sjc/from", "s0_below_sjc/to", "s0_below_sjc/step", "diameter/from", "diameter/to", "diameter/step"]
MAX_TRIES = 400                       # harness candidates tried per (s0, D) before the cylinder is reported without room for the harness

INPUTS_DECL = Inputs([f"{INPUTS}#/{k}/value" for k in INPUT_KEYS] + [f"{YAW_ROOM}#/ends/elbow_zone_upper_face_s_mm", f"{yr.INPUTS}#/box/station_step/value"],
                     []) | yr.INPUTS_DECL


def get(root, a):
    return INPUTS_DECL.get(root, a)


def inp(root, k):
    return get(root, f"{INPUTS}#/{k}/value")


def inputs_hash(root: Path = ROOT) -> str:
    return INPUTS_DECL.hash(root)


def grid(lo, hi, step):
    return [float(x) for x in np.arange(float(lo), float(hi) + 1e-9, float(step))]


def _r(x, n=2):
    return None if x is None else round(float(x), n) + 0.0


class Stack:
    """Per station: the held mask (pinhole rule, M3 removed) and its clearance map (distance to the nearest pixel not held, less half a pixel)."""

    def __init__(self, room: yr.Room, stations):
        self.room, self.s = room, list(stations)
        self.mask, self.clear = [], []
        for s in self.s:
            sec, X, Y, z, m3 = room._section(s)
            m = room.mask(s) & ~m3
            self.mask.append(m)
            self.clear.append((ndimage.distance_transform_edt(m, sampling=field.SECTION_MM) - yr.HALF_PIXEL).astype(np.float32))
            if not hasattr(self, "x"):
                self.x, self.y = sec.x, sec.y
        self.clear = np.stack(self.clear)
        self.X, self.Y = np.meshgrid(self.x, self.y, indexing="ij")

    def area_mm2(self, k) -> float:
        return float(self.mask[k].sum()) * field.SECTION_MM ** 2


def runs(clear, s, r):
    """Per pixel, its longest run of consecutive stations with clearance >= r: (length mm, first index, last index, least clearance)."""
    n = clear.shape[0]
    shape = clear.shape[1:]
    run = np.zeros(shape, np.int32)
    run_min = np.full(shape, np.inf, np.float32)
    best_len = np.full(shape, -1.0)
    best_a = np.zeros(shape, np.int32)
    best_b = np.zeros(shape, np.int32)
    best_min = np.zeros(shape, np.float32)
    s = np.asarray(s, float)
    for k in range(n):
        ok = clear[k] >= r
        run = np.where(ok, run + 1, 0)
        run_min = np.where(ok, np.minimum(np.where(run == 1, np.inf, run_min), clear[k]), np.inf)
        a = k - run + 1
        length = np.where(ok, s[k] - s[np.clip(a, 0, n - 1)], -1.0)
        better = ok & (length > best_len + 1e-9)
        best_len = np.where(better, length, best_len)
        best_a = np.where(better, a, best_a)
        best_b = np.where(better, k, best_b)
        best_min = np.where(better, run_min, best_min)
    return best_len, best_a, best_b, best_min


def harness_fits(st: Stack, ks, c, r, r_h):
    """Whether a harness of radius r_h fits beside a cylinder of radius r centred at c at every station index in ks; where it is tightest."""
    worst = None
    for k in ks:
        m = st.mask[k] & (np.hypot(st.X - c[0], st.Y - c[1]) >= r + r_h)
        if not m.any():
            return False, None
        d = ndimage.distance_transform_edt(m, sampling=field.SECTION_MM) - yr.HALF_PIXEL
        i, j = np.unravel_index(int(np.argmax(d)), d.shape)
        if d[i, j] < r_h:
            return False, None
        if worst is None or d[i, j] < worst[0]:
            worst = (float(d[i, j]), k, float(st.x[i]), float(st.y[j]))
    return True, worst


def off_axis(room: yr.Room, s_end: float, s0_list, diameters, step: float, joint_station: float = 0.0) -> dict:
    """{s0 (station): {"free_volume_l", "cylinders": [per D]}}: the longest cylinder of each diameter between s0 and s_end, off axis 3."""
    s_all = yr.samples(min(s0_list), s_end, step)
    st = Stack(room, s_all)
    r_h = room.harness_r
    out = {}
    for s0 in s0_list:
        k0 = next(k for k, s in enumerate(s_all) if s >= s0 - 1e-9)
        sub = s_all[k0:]
        areas = [st.area_mm2(k) for k in range(k0, len(s_all))]
        vol = sum(0.5 * (areas[i] + areas[i + 1]) * (sub[i + 1] - sub[i]) for i in range(len(sub) - 1))
        cyl = []
        for D in diameters:
            r = D / 2.0
            L, a, b, mn = runs(st.clear[k0:], sub, r)
            best = float(L.max())
            row = {"D_mm": float(D), "length_mm": 0.0, "s_mm": None, "centre_mm": None, "harness": None, "candidates_at_length": 0}
            if best > 0.0:
                cand = np.argwhere(L >= best - 1e-9)
                order = sorted(range(len(cand)), key=lambda i: (-float(mn[tuple(cand[i])]), i))
                row["candidates_at_length"] = int(len(cand))
                chosen, hz, tried = None, None, 0
                for i in order[:MAX_TRIES]:
                    tried += 1
                    p = tuple(cand[i])
                    c = (float(st.x[p[0]]), float(st.y[p[1]]))
                    ok, w = harness_fits(st, range(k0 + int(a[p]), k0 + int(b[p]) + 1), c, r, r_h)
                    if ok:
                        chosen, hz = p, w
                        break
                fits = chosen is not None
                if chosen is None:
                    chosen = tuple(cand[order[0]])
                p = chosen
                c = (float(st.x[p[0]]), float(st.y[p[1]]))
                sa, sb = sub[int(a[p])], sub[int(b[p])]
                row.update({"length_mm": _r(sb - sa, 3), "s_mm": [_r(sa, 3), _r(sb, 3)], "below_sjc_mm": [_r(sa - joint_station, 3), _r(sb - joint_station, 3)],
                            "centre_mm": [_r(c[0]), _r(c[1])], "offset_mm": {"anterior": _r(c[0]), "medial": _r(c[1]), "from_axis": _r(math.hypot(*c))},
                            "centre_cad_mm": [_r(v) for v in yr.to_cad([[c[0], c[1], 0.0]])[0][[0, 2]]], "least_clearance_mm": _r(float(mn[p]) - r),
                            "harness": {"fits": fits, "tried": tried,
                                        **({"tightest_station_mm": _r(sub[hz[1] - k0], 3), "room_mm": _r(hz[0] - r_h),
                                            "at_mm": [_r(hz[2]), _r(hz[3])], "side_of_axis": yr.side(math.degrees(math.atan2(hz[3], hz[2])))} if fits else {})}})
            cyl.append(row)
        out[float(s0)] = {"free_volume_l": _r(vol / 1e6, 4), "cylinders": cyl}
    return out


def build(root: Path = ROOT) -> dict:
    root = Path(root)
    c = yr.load(root)
    room, jst = c["room"], c["jst"]
    s_end = float(get(root, f"{YAW_ROOM}#/ends/elbow_zone_upper_face_s_mm"))
    if abs(s_end - c["ends"]["elbow_zone_upper_face_s_mm"]) > 1e-6:
        raise yr.StopAndAsk(f"{YAW_ROOM} is stale: its elbow zone face {s_end} is not the room's {c['ends']['elbow_zone_upper_face_s_mm']}")
    step = float(get(root, f"{yr.INPUTS}#/box/station_step/value"))
    s0_below = grid(inp(root, "s0_below_sjc/from"), inp(root, "s0_below_sjc/to"), inp(root, "s0_below_sjc/step"))
    D = grid(inp(root, "diameter/from"), inp(root, "diameter/to"), inp(root, "diameter/step"))
    res = off_axis(room, s_end, [x + jst for x in s0_below], D, step, joint_station=jst)
    rows = [{"s0_below_sjc_mm": b, "s0_station_mm": _r(b + jst, 3), **res[b + jst]} for b in s0_below]
    return {"schema": "yaw-elbow-room/1", "generated_by": "analysis/yaw_elbow_room.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
            "frame": "the upper arm field's frame (upper_arm_R: origin at the SJC, x anterior, y left (medial for the right arm), z up, mm); stations are the ledger's; "
                     "offsets are the cylinder axis's from axis 3; centre_cad_mm is (x anterior, z lateral) in the CAD frame via registry.isb_to_segment",
            "inputs_file": INPUTS, "end_below_sjc_mm": _r(s_end - jst, 3), "end_station_mm": s_end, "station_step_mm": step, "harness_d_mm": c["harness_d"],
            "rules": {"room": "Group A's: t, the pinhole rule, memo 65's M3 hard (analysis/yaw_room.py load())",
                      "column": "not subtracted below s0 (Amendment 1; memo 81 finding 3): the column's route past M3 is unaccounted",
                      "yaw_box": "lies wholly above s0: subtracts nothing here",
                      "harness": f"a {c['harness_d']} mm bundle beside the cylinder at every station of its run; candidates of the longest length tried in order of least clearance (largest first), up to {MAX_TRIES}",
                      "cylinder": "parallel to axis 3, anywhere in the section, between s0 and the elbow zone's upper face; resolved to the 1 mm stations and the 0.5 mm raster"},
            "rows": rows, "cache": c["cache"]}


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=yr._default) + "\n"


def main(argv) -> int:
    if argv:
        print("analysis/yaw_elbow_room.py takes no arguments", file=sys.stderr)
        return 2
    result = build(ROOT)
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(result))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # test economy brief 1, T12: the run attests what it wrote, for the rebuild test
    sys.exit(attest.cli(main, __file__))
