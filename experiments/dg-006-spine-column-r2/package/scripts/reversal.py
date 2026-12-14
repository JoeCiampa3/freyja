"""Walking load-reversal bound for dg-006 (ticket D10, gate G2): package/data/reversal.json.

Entry point: python reversal.py  ->  package/data/reversal.json (deterministic: sorted keys, rounded floats, no timestamps).

Input: inputs/spine_gait.json (byte copy of sim/benchmarks/spine_gait.json), speed "1.4" (record 0050), modes counter_rotate,
"first_harmonic median" and hold_pitch, joints lsj_* (lumbosacral) and tj_* (thoracolumbar). Its `peak_torque_nm` holds the median, p95
and max over subject-strides of the UNSIGNED per-stride peak (|torque| maximised over each stride). There are no signed histories.

Bound. With only unsigned peaks the sign of the moment at any instant is unknown, so the only defensible statement is that the moment
may lie anywhere in [-peak, +peak]. That is the bound used here, for p95 and for max, per axis and mode. It is conservative: a moment that
in fact never changes sign (forward bend held through the stride, say) needs no reversal preload at all.

Profile along the column: spinelib.moment_at(height, lsj, tj) with both joints at their peak, both the same sign [design: an upper bound;
the two joints' peaks are not simultaneous in general and need not share a sign]. Walking has no payload (extra mass 0).
"""
from __future__ import annotations

import json

import spinelib as sl

JOINTS = ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "tj_lat", "tj_ax")
AXES = {"fe": ("lsj_fe", "tj_fe"), "lat": ("lsj_lat", "tj_lat")}


def rnd(obj, n=3):
    if isinstance(obj, float):
        return round(obj, n)
    if isinstance(obj, dict):
        return {k: rnd(v, n) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rnd(v, n) for v in obj]
    return obj


def gait_table():
    tg = sl.targets()["r2"]["loads"]
    return sl.load_json(sl.INPUTS / "spine_gait.json")["table"][tg["walk_speed"]]


def compute(first=None):
    tg = sl.targets()["r2"]
    first = first or tg["first_moving_level"]
    lvls = sl.levels(first)
    table = gait_table()
    modes = tg["loads"]["walk_modes"]
    bounds = tg["loads"]["walk_bounds"]
    out = {"schema": "dg-006-reversal/1", "speed_m_s": tg["loads"]["walk_speed"], "levels_file": sl.LEVELS.relative_to(sl.PKG.parents[2]).as_posix(),
           "first_moving_level": first, "levels": [lv["level"] for lv in lvls], "heights_mm": [lv["height"] for lv in lvls],
           "bound_rule": "the moment may lie anywhere in [-peak, +peak] of the unsigned per-stride peak (p95 or max across subject-strides)",
           "profile_rule": "spinelib.moment_at(height, lsj peak, tj peak), both joints at their peaks with the same sign [design: an upper bound]",
           "modes": {}}
    for mode in modes:
        row = table[mode]
        m = {"peak_torque_nm": {j: {b: row[j]["peak_torque_nm"][b] for b in ("median", "p95", "max")} for j in JOINTS},
             "peak_angle_deg": {"side_bend_lsj": row["lsj_lat"]["peak_angle_deg"], "flexion_lsj": row["lsj_fe"]["peak_angle_deg"],
                                "twist_lsj": row["lsj_ax"]["peak_angle_deg"], "flexion_tj": row["tj_fe"]["peak_angle_deg"]},
             "strides": row.get("strides"), "reversal": {}}
        for axis, (jl, jt) in AXES.items():
            m["reversal"][axis] = {}
            for b in bounds:
                lsj, tj = row[jl]["peak_torque_nm"][b], row[jt]["peak_torque_nm"][b]
                prof = [sl.moment_at(lv["height"], lsj, tj) for lv in lvls]
                m["reversal"][axis][b] = {"lsj_range_nm": [-lsj, lsj], "tj_range_nm": [-tj, tj], "swing_lsj_nm": 2 * lsj, "swing_tj_nm": 2 * tj,
                                          "profile_nm": prof}
        out["modes"][mode] = m
    worst = {}
    for axis in AXES:
        for b in bounds:
            mode = max(modes, key=lambda k: out["modes"][k]["reversal"][axis][b]["lsj_range_nm"][1])
            worst[f"{axis}_{b}"] = {"mode": mode, "lsj_nm": out["modes"][mode]["reversal"][axis][b]["lsj_range_nm"][1]}
    out["largest_by_axis_and_bound"] = worst
    out["signed_rerun_would_add"] = (
        "Signed per-sample histories (sim/scripts/spine_loads.py gait with signed output, on Joe's PC with the Camargo data) would give, per "
        "stride, the signed minimum and maximum of each joint moment and whether and how often it changes sign. The reversal bound would then "
        "be the signed range [min, max] (p95 across strides of each end) instead of [-peak, +peak]: where a moment stays one sign through the "
        "stride, the idle tendon needs no preload against it, and where it does reverse, the reverse swing is usually smaller than the forward "
        "peak. It would also give the simultaneous lumbosacral and thoracolumbar moments, so the per-level profile need not assume both peaks "
        "at once with the same sign.")
    return out


def main():
    out = rnd(compute())
    (sl.DATA / "reversal.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    w = out["largest_by_axis_and_bound"]
    print("reversal.json written; largest lumbosacral bound per axis: " + "; ".join(f"{k} +/-{v['lsj_nm']} N m ({v['mode']})" for k, v in sorted(w.items())))


if __name__ == "__main__":
    main()
