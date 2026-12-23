"""dg-014, gate G4: the treatment options tried on variants of the model built in memory. The template and freyja.xml are not edited.

One entry point:
    python experiments/dg-014-shoulder-adduction-map/package/scripts/treatments.py [--map FILE] [--out DIR]

Variants (right arm; the left is the mirror):
  T0  the model as committed (shoulder_aa upper stop 0).
  T1  the upper stop of shoulder_aa moved to the sourced joint end, nothing else.
  T3a T1 with the contact the model already has (its primitive geoms collide: contype and conaffinity are 1 on every geom).
  T3b fixed tendons. Not simulated: two or more tendon ranges intersect, so they can only cut a convex region of (fe, aa), and the region under
      the map is not convex (the limit is lowest at the hanging arm and rises to both sides). The numbers that show it are computed here.
  T3c T1 with the upper stop of shoulder_aa set from the map's short table at every step (a few lines in a runner, no template change).

The test is the same for each simulated variant: gravity off, every coordinate but the right shoulder_aa put back on its prescribed value
after each step (so only shoulder_aa is dynamic), a constant 5 N m adduction torque on shoulder_aa with 2 N m s/rad of damping, 1.5 s; then a
slow sweep of flexion from 120 down to -40 degrees in 8 s under the same torque. It reports where the arm comes to rest against the map's free line, and the time per step.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import adduction_map as am  # noqa: E402

MODEL = am.cm.MODEL
TORQUE_NM = 5.0
HOLD_S = 1.5
AA_DAMP = 2.0                   # N m s/rad on shoulder_aa, so the arm settles on its stop inside the hold
FE_TESTS = (-40.0, -20.0, 0.0, 20.0, 45.0, 60.0, 90.0, 120.0, 150.0)


def variant_xml(upper_deg=None):
    xml = MODEL.read_text(encoding="utf-8")
    if upper_deg is not None:
        xml, n = re.subn(r'(<joint name="shoulder_aa_(?:right|left)"[^>]*range="-?[0-9.]+ )[-0-9.]+(")', lambda m: f"{m.group(1)}{upper_deg}{m.group(2)}", xml)
        assert n == 2, n
    return xml


def build(upper_deg=None, contacts=True):
    import mujoco
    m = mujoco.MjModel.from_xml_string(variant_xml(upper_deg))
    m.opt.gravity[:] = 0.0
    if not contacts:
        m.opt.disableflags |= mujoco.mjtDisableBit.mjDSBL_CONTACT
    return m


def table_fn(doc):
    rows = doc["table"]["rows"]
    tx = np.array([r["fe_deg"] for r in rows]); ty = np.array([r["free_deg"] for r in rows])
    steps = [tuple(s) for s in doc["table"]["steps_free"]]
    return lambda f: float(am.table_value(tx, ty, steps, f)[0])


def run(m, fe_path, limit_fn=None, seconds=HOLD_S):
    """Hold everything at the pose fe_path(t) gives for the right shoulder flexion, push shoulder_aa toward adduction; returns (t, fe, aa) arrays and seconds per step."""
    import mujoco
    d = mujoco.MjData(m)
    jid = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, n)
    aa_j, fe_j = jid("shoulder_aa_right"), jid("shoulder_fe_right")
    aa_q, fe_q = m.jnt_qposadr[aa_j], m.jnt_qposadr[fe_j]
    aa_v, fe_v = m.jnt_dofadr[aa_j], m.jnt_dofadr[fe_j]
    d.qpos[:] = m.qpos0
    d.qpos[fe_q] = np.radians(fe_path(0.0))
    d.qpos[aa_q] = np.radians(-20.0)              # start clear, 20 degrees abducted
    q_hold = d.qpos.copy()
    n = int(round(seconds / m.opt.timestep))
    out = np.zeros((n, 3))
    t0 = time.perf_counter()
    for k in range(n):
        t = k * m.opt.timestep
        d.qfrc_applied[:] = 0.0
        d.qfrc_applied[aa_v] = TORQUE_NM - AA_DAMP * d.qvel[aa_v]
        if limit_fn is not None:
            m.jnt_range[aa_j, 1] = np.radians(limit_fn(float(np.degrees(d.qpos[fe_q]))))
        mujoco.mj_step(m, d)
        a_pos, a_vel = d.qpos[aa_q], d.qvel[aa_v]   # every coordinate but shoulder_aa is put back on its prescribed path: only shoulder_aa is dynamic
        d.qpos[:] = q_hold
        d.qpos[fe_q] = np.radians(fe_path(t + m.opt.timestep))
        d.qvel[:] = 0.0
        d.qpos[aa_q], d.qvel[aa_v] = a_pos, a_vel
        out[k] = (t, np.degrees(d.qpos[fe_q]), np.degrees(d.qpos[aa_q]))
    return out, (time.perf_counter() - t0) / n


def convexity(doc):
    """Why tendon cuts fail: the largest region under the free line that a set of straight cuts can keep, if the arm swing at aa = 0 must stay legal."""
    fe = np.array([r["fe_deg"] for r in doc["map"]]); free = np.array([r["free_deg"] for r in doc["map"]])
    i0 = int(np.argmin(np.abs(fe)))
    back = float(free[0]); front = float(np.nanmax(free)); f_front = float(fe[int(np.nanargmax(free))])
    # a straight cut aa <= c + k fe that stays under the free line at its lowest point and reaches the front maximum
    k = (front - float(free[i0])) / (f_front - float(fe[i0]))
    return {"free_at_back_end_deg": round(back, 1), "free_at_hanging_arm_deg": round(float(free[i0]), 2), "free_maximum_deg": round(front, 1), "free_maximum_at_fe_deg": f_front,
            "cut_through_hanging_arm_to_front_maximum_slope": round(k, 3),
            "that_cut_at_fe_minus_20_deg": round(float(free[i0]) + k * (-20.0 - float(fe[i0])), 1),
            "reading": "a cut steep enough to follow the front of the map forbids aa = 0 at 20 degrees of extension, which the arm swing uses; a flat cut is today's box"}


def sweep_torque(upper_deg):
    """Static gravity torque on shoulder_aa_right along rom_sweep's leg (every other joint at neutral, the model's own gravity):
    the largest on the abduction side, which the committed sweep already makes, against the adduction end a box at `upper_deg` would add."""
    import mujoco
    m = mujoco.MjModel.from_xml_string(variant_xml(upper_deg))
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT)   # as sim/scripts/simrun.py does for a gantry run
    d = mujoco.MjData(m)
    j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, "shoulder_aa_right")
    q, dof = int(m.jnt_qposadr[j]), int(m.jnt_dofadr[j])
    lo, hi = np.degrees(m.jnt_range[j]) * 0.99
    q0 = d.qpos.copy()

    def tau(deg):
        d.qpos[:] = q0
        d.qpos[q] = np.radians(deg)
        d.qvel[:] = 0.0
        d.qacc[:] = 0.0
        mujoco.mj_inverse(m, d)
        return float(d.qfrc_inverse[dof])
    ab = [(abs(tau(x)), float(x)) for x in np.arange(lo, 0.0 + 1e-9, 0.5)]
    worst = max(ab)
    return {"abduction_side_largest_static_torque_nm": round(worst[0], 2), "at_aa_deg": round(worst[1], 1),
            "adduction_end_deg": round(float(hi), 2), "adduction_end_static_torque_nm": round(abs(tau(hi)), 2),
            "committed_envelope_worst_nm": 6.45,
            "note": "static torque, contacts off as in the runner's gantry runs, every other joint at neutral as in rom_sweep; 6.45 is sim/runs/ENVELOPE.md's shoulder_aa worst case, from the committed sweep's abduction leg"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--map", default=str(am.PACKAGE / "data" / "adduction_map.json"))
    ap.add_argument("--out", default=str(am.PACKAGE / "data"))
    a = ap.parse_args(argv)
    doc = json.loads(Path(a.map).read_text(encoding="utf-8"))
    J = doc["joint"]["value_deg"]
    free_at = table_fn(doc)
    mfe = np.array([r_["fe_deg"] for r_ in doc["map"]]); mfree = np.array([r_["free_deg"] for r_ in doc["map"]])
    computed = lambda f: float(np.interp(f, mfe, mfree))          # the free line of the reference grid itself, not the short table
    variants = {"T0_box_today": dict(upper=None, contacts=False, limit=None),
                "T1_box_joint_end": dict(upper=J, contacts=False, limit=None),
                "T3a_primitive_contact": dict(upper=J, contacts=True, limit=None),
                "T3c_stop_from_table": dict(upper=J, contacts=False, limit=free_at)}
    res = {}
    for name, v in variants.items():
        rows, per_step = [], []
        for f in FE_TESTS:
            m = build(v["upper"], v["contacts"])
            tr, dt = run(m, lambda t, f=f: f, v["limit"])
            rest = float(tr[-200:, 2].mean())
            rows.append({"fe_deg": f, "rest_aa_deg": round(rest, 2), "free_line_deg": round(free_at(f), 2), "past_free_line_deg": round(rest - free_at(f), 2),
                         "computed_free_line_deg": round(computed(f), 2), "past_computed_free_line_deg": round(rest - computed(f), 2)})
            per_step.append(dt)
        m = build(v["upper"], v["contacts"])
        tr, dt = run(m, lambda t: 120.0 - 160.0 * min(t / 8.0, 1.0), v["limit"], seconds=8.0)
        past = tr[len(tr) // 8:, 2] - np.array([free_at(x) for x in tr[len(tr) // 8:, 1]])
        past_c = tr[len(tr) // 8:, 2] - np.array([computed(x) for x in tr[len(tr) // 8:, 1]])
        res[name] = {"hold": rows, "largest_past_free_line_deg": round(max(r["past_free_line_deg"] for r in rows), 2),
                     "largest_past_computed_free_line_deg": round(max(abs(r["past_computed_free_line_deg"]) for r in rows), 2) if name.startswith("T3c") else round(max(r["past_computed_free_line_deg"] for r in rows), 2),
                     "sweep_largest_distance_from_computed_free_line_deg": round(float(np.abs(past_c).max()), 2) if name.startswith("T3c") else round(float(past_c.max()), 2),
                     "sweep_120_to_minus_40": {"largest_past_free_line_deg": round(float(past.max()), 2), "mean_past_free_line_deg": round(float(past.mean()), 2)},
                     "microseconds_per_step": round(1e6 * float(np.median(per_step)), 1)}
    base = res["T0_box_today"]["microseconds_per_step"]
    for name in res:
        res[name]["step_time_ratio_to_T0"] = round(res[name]["microseconds_per_step"] / base, 2)
    out = {"schema": "dg-014-treatments/1", "generated_by": am.rel(__file__), "map": am.rel(a.map), "torque_nm": TORQUE_NM, "hold_s": HOLD_S,
           "contacts": "off in T0, T1 and T3c (mjDSBL_CONTACT), on in T3a: the first three show the joint stop alone",
           "timing_note": "microseconds per step are wall clock on the machine that ran this and are not reproducible to the digit; the ratio is the result",
           "variants": res, "T3b_fixed_tendons": convexity(doc), "rom_sweep_static_torque": sweep_torque(doc["joint"]["value_deg"])}
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "treatments.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    for name, r_ in res.items():
        print(f"{name:26s} hold past free line max {r_['largest_past_free_line_deg']:7.2f}  sweep max {r_['sweep_120_to_minus_40']['largest_past_free_line_deg']:7.2f}  "
              f"step x{r_['step_time_ratio_to_T0']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
