"""
`fy proto experiment` (sim/scripts/protoexperiment.py, controller prototype brief 1 section 8, experiments E2 and E3): each
variant changes exactly what it says and nothing else, the baseline path is the gate's own runner, and the result file's
shape. Report only: nothing here is a gate.

Every simulation here is a fraction of a second (a few control steps of a stub controller, 0.1 s of the real one, 0.3 s of
the "statue": the derived model with every hinge locked). The result file is built from stub runs. Each tolerance says why it
is that size; none was tuned until a check passed.
"""
from __future__ import annotations

import copy
import json
import re
import sys
import types
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import protoexperiment as ex  # noqa: E402
import protogate  # noqa: E402
import protometrics as pm  # noqa: E402
import protorecord  # noqa: E402
import protoresult as pr  # noqa: E402
import simrun  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
DT = float(OPTIONS["timestep_s"])
G = 9.81
NAMES = ["e2-ankle-roll-off", "e3-friction-0p6", "e3-delay-4ms", "e3-delay-4ms-told", "e3-thorax-plus-10pct"]
ANKLE_ROLL = ["ankle_ie_left", "ankle_ie_right"]
SHORT = {"id": "short", "milestone": "stand", "kind": "stand", "held_out": False, "duration_s": 24 * DT}


def _spy(command=0.5, rate_steps=8):
    """A proto/1 controller that commands `command` N m on every actuated joint and keeps the model it was given."""
    m = types.ModuleType("spy")
    m.CONTRACT, m.VERSION, m.calls = "proto/1", "test", []

    def reset(model, params):
        m.model, m.actuated = model, list(params["actuated"])
        return {"rate_hz": 1.0 / (rate_steps * params["dt"])}

    def act(obs):
        m.calls.append(obs["t"])
        return np.full(len(m.actuated), command * len(m.calls))
    m.reset, m.act = reset, act
    return m


def _model_diff(a, b) -> dict:
    """{field: largest absolute difference} over every numeric array of two compiled models that differs."""
    out = {}
    for name in dir(a):
        if name.startswith("_"):
            continue
        try:
            va, vb = getattr(a, name), getattr(b, name)
        except Exception:      # noqa: BLE001 - a binding that cannot be read is not a model array
            continue
        if isinstance(va, np.ndarray) and va.dtype.kind in "fiub" and not np.array_equal(va, vb, equal_nan=True):
            out[name] = float(np.max(np.abs(va.astype(float) - vb.astype(float)))) if va.shape == vb.shape else float("inf")
    for name in ("timestep", "impratio", "tolerance", "cone", "solver", "integrator", "iterations", "ls_iterations", "noslip_iterations"):
        if getattr(a.opt, name) != getattr(b.opt, name):
            out[f"opt.{name}"] = float("nan")
    return out


def _run(name, scenario_name="stand", controller=None, case=SHORT):
    """One short run of a variant (None: the baseline) through proto.run_case, with the stub controller unless told otherwise.
    -> (run_case's result, the variant's hook or None, the scenario dict as loaded, the copy handed in)."""
    scn = proto.load_scenario(scenario_name)
    pristine = copy.deepcopy(scn)
    v = ex.VARIANTS[name] if name else None
    hook = v.hook() if v else None
    r = proto.run_case(case, 0, v.scenario(scn) if v else scn, gates=GATES, options=OPTIONS,
                       controller=controller if controller is not None else _spy(), experiment=hook)
    return r, hook, scn, pristine


def _body(model, name):
    return simrun._body_id(model, name)


# ------------------------------------------------------------------------------ the variants

def test_the_variants_are_the_briefs_four_and_the_delay_the_controller_is_told():
    assert list(ex.VARIANTS) == NAMES
    assert [ex.VARIANTS[n].experiment for n in NAMES] == ["E2", "E3", "E3", "E3", "E3"]
    assert [n for n in NAMES if ex.VARIANTS[n].told] == ["e3-delay-4ms-told"]
    assert all(ex.VARIANTS[n].name == n and ex.VARIANTS[n].change and ex.VARIANTS[n].how for n in NAMES)


def test_ankle_roll_off_zeroes_the_torque_at_the_plant_while_the_controller_still_commands_it():
    spy = _spy()
    r, hook, _, _ = _run("e2-ankle-roll-off", controller=spy)
    base, _, _, _ = _run(None)
    tr, joints = r["trace"], r["trace"]["joints"]
    cols = [joints.index(j) for j in ANKLE_ROLL]
    others = [joints.index(j) for j in r["setup"].actuated if j not in ANKLE_ROLL]
    assert len(tr["t"]) == 24 and len(spy.calls) == 3
    assert np.all(tr["tau"][:, cols] == 0.0)                                        # what reached the plant
    held = hook.driver.inner.held                                                   # the harness driver's own held command
    assert held.shape == (len(spy.actuated),) and np.all(held == 1.5)               # ... which the controller still gave
    assert [spy.actuated.index(j) for j in ANKLE_ROLL] == list(hook.driver.index)
    assert np.array_equal(tr["tau"][:, others], base["trace"]["tau"][:, others])   # every other joint gets what the baseline gets
    assert np.all(base["trace"]["tau"][:, cols] != 0.0)
    assert hook.changed["zeroed_joints"] == ANKLE_ROLL and hook.changed["torque_at_plant_nm"]["after"] == 0.0
    eff = hook.effect(tr)
    assert {j: (v["command_peak_nm"], v["applied_peak_nm"]) for j, v in eff.items()} == {j: (1.5, 0.0) for j in ANKLE_ROLL}
    assert _model_diff(r["setup"].derived.model, base["setup"].derived.model) == {}
    assert _model_diff(spy.model, base["setup"].derived.model) == {}                # the controller's copy too
    assert hook.driver.rate_hz == hook.driver.inner.rate_hz


def test_friction_0p6_changes_the_sliding_friction_of_the_floor_and_the_feet_and_nothing_else():
    import mujoco as mj
    spy = _spy()
    r, hook, _, _ = _run("e3-friction-0p6", controller=spy)
    base, _, _, _ = _run(None)
    m, m0 = r["setup"].derived.model, base["setup"].derived.model
    assert set(_model_diff(m, m0)) == {"geom_friction"}
    feet = {g for g in range(m.ngeom) if (mj.mj_id2name(m, mj.mjtObj.mjOBJ_BODY, m.geom_bodyid[g]) or "").split("_")[0] in ("foot", "toe")}
    floor = {g for g in range(m.ngeom) if m.geom_type[g] == mj.mjtGeom.mjGEOM_PLANE}
    assert len(feet) == 4 and len(floor) == 1
    for g in range(m.ngeom):
        want = [0.6 if g in feet | floor else m0.geom_friction[g][0], *m0.geom_friction[g][1:]]     # torsional and rolling untouched
        assert list(m.geom_friction[g]) == want, g
    assert np.all(m0.geom_friction[:, 0] == 1.0) and np.all(m.geom_priority == 0) and m.npair == 0
    # what MuJoCo itself gives the foot-floor contacts (it takes the larger of the two geoms' values at equal priority)
    for model, data, mu in ((m, r["setup"].data, 0.6), (m0, base["setup"].data, 1.0)):
        got = [float(data.contact[i].friction[0]) for i in range(data.ncon)
               if {int(data.contact[i].geom[0]), int(data.contact[i].geom[1])} & floor]
        assert got and all(x == mu for x in got)
    assert ex.foot_floor_friction(m) == [0.6] * 4 and ex.foot_floor_friction(m0) == [1.0] * 4
    c = hook.changed
    assert c["effective_foot_floor_sliding_friction"] == {"before": 1.0, "after": 0.6}
    assert c["floor_geom_sliding_friction"] == {"before": 1.0, "after": 0.6}
    assert c["foot_and_toe_geoms_sliding_friction"] == {"before": 1.0, "after": 0.6, "bodies": ["foot_left", "foot_right", "toe_left", "toe_right"]}
    assert c["contact_sliding_friction_at_start"] == {"before": 1.0, "after": 0.6}
    assert _model_diff(spy.model, m0) == {}                                          # the controller's copy keeps the gate's floor


def _statue_travel_mm(variant, force_bw, seconds=0.3) -> float:
    """The statue pushed forward at sole height with force_bw body weights for `seconds`: how far its soles travel."""
    su = proto.setup(proto.load_scenario("harness"), 0, gates=GATES, options=OPTIONS, lock_all=True)
    if variant:
        ex.VARIANTS[variant].hook()(su, None)
    m = su.derived.model
    w = float(m.body_mass.sum()) * G
    pelvis = _body(m, "pelvis")
    on = int(round(0.05 / DT))

    def disturb(k, model, data):
        if k >= on:   # at 85 mm: the height test_proto_harness pushes its sliding statue at, so that it does not pitch
            f = np.array([force_bw * w, 0.0, 0.0])
            data.xfrc_applied[pelvis, :3] += f
            data.xfrc_applied[pelvis, 3:] += np.cross(np.array([data.subtree_com[0][0], data.subtree_com[0][1], 0.085]) - data.xipos[pelvis], f)
    tr = proto.simulate(su, None, duration_s=0.05 + seconds, disturb=disturb).trace
    return max(float(np.linalg.norm(tr["feet"][s]["centre_xy"][-1] - tr["feet"][s]["centre_xy"][on])) for s in proto.SIDES) * 1000.0


def test_the_statue_slides_under_0p7_body_weights_only_on_the_0p6_floor_and_holds_under_0p5_on_both():
    # a rigid body on a floor of friction mu pushed with F: at rest while F < mu W, else it accelerates at (F / W - mu) g.
    # 0.7 W for 0.3 s on mu 0.6: 0.5 x 0.1 x 9.81 x 0.3^2 = 44 mm. The band 30 to 60 mm is +/- a third: the statue rocks on its
    # box corners while it slides (test_proto_harness says so), which a point mass does not; 0.7 W on mu 1.0 and 0.5 W on
    # either must stay under 2 mm (the elliptic cone's creep: options.yaml measured 0.21 mm in 2 s under a small push)
    assert 30.0 < _statue_travel_mm("e3-friction-0p6", 0.7) < 60.0
    assert _statue_travel_mm(None, 0.7) < 2.0
    assert _statue_travel_mm("e3-friction-0p6", 0.5) < 2.0


def test_the_delay_is_16_steps_of_torque_and_the_scenario_is_the_only_thing_changed():
    spy = _spy(rate_steps=8)
    r, hook, scn, pristine = _run("e3-delay-4ms", controller=spy)
    base, _, _, _ = _run(None)
    v = ex.VARIANTS["e3-delay-4ms"]
    assert v.scenario(scn)["delay_s"] == 0.004 and "delay_s" not in scn and scn == pristine
    assert hook.driver.delay == 16 and hook.driver.period == 8 and hook.changed["delay_steps"] == {"before": 0, "after": 16}
    assert hook.changed["delay_s"] == {"before": 0.0, "after": 0.004} and hook.changed["timestep_s"] == DT
    tr = r["trace"]
    col = tr["joints"].index(r["setup"].actuated[0])
    # act() still runs on the present state at steps 0, 8, 16 (the observation is not delayed); its output arrives 16 steps later
    assert spy.calls == pytest.approx([0.0, 8 * DT, 16 * DT])
    assert list(tr["tau"][:, col]) == [0.0] * 16 + [0.5] * 8
    assert list(base["trace"]["tau"][:, col]) == [0.5] * 8 + [1.0] * 8 + [1.5] * 8
    assert _model_diff(r["setup"].derived.model, base["setup"].derived.model) == {}


def test_the_told_delay_is_the_same_delay_and_one_parameter_of_the_controller():
    scn = proto.load_scenario("stand")
    pristine = copy.deepcopy(scn)
    told, untold = (ex.VARIANTS[n].scenario(scn) for n in ("e3-delay-4ms-told", "e3-delay-4ms"))
    assert told["delay_s"] == untold["delay_s"] == 0.004 and scn == pristine
    assert untold["params"]["torque_delay_s"] == 0.0 and told["params"]["torque_delay_s"] == 0.004
    told["params"]["torque_delay_s"] = 0.0
    assert told == untold


def test_thorax_plus_10pct_adds_exactly_a_tenth_of_the_thorax_bodys_mass_and_the_controllers_model_stays_nominal():
    spy = _spy()
    r, hook, _, _ = _run("e3-thorax-plus-10pct", controller=spy)
    base, _, _, _ = _run(None)
    m, m0 = r["setup"].derived.model, base["setup"].derived.model
    t = _body(m, "thorax")
    dm = m.body_mass - m0.body_mass
    assert m0.body_mass[t] == 17.095 and dm[t] == pytest.approx(1.7095, abs=1e-12) and np.all(np.delete(dm, t) == 0.0)
    assert m.body_mass.sum() - m0.body_mass.sum() == pytest.approx(0.1 * m0.body_mass[t], abs=1e-12)
    di = m.body_inertia - m0.body_inertia
    assert np.allclose(m.body_inertia[t], 1.1 * m0.body_inertia[t], rtol=1e-14, atol=0) and np.all(np.delete(di, t, axis=0) == 0.0)
    # nothing moves: no position, frame, geometry or joint array differs; only the masses and the constants MuJoCo derives from them
    changed = set(_model_diff(m, m0))
    assert {"body_mass", "body_inertia", "body_subtreemass"} <= changed
    assert changed <= {"body_mass", "body_inertia", "body_subtreemass", "dof_M0", "dof_invweight0", "body_invweight0", "light_poscom0"}
    assert _model_diff(spy.model, m0) == {}                                          # the controller's own model: the nominal robot
    c = hook.changed
    assert c["body"] == "thorax" and c["scale"] == 1.1
    assert c["body_mass_kg"] == {"before": 17.095, "after": pytest.approx(18.8045)}
    assert c["total_mass_kg"] == {"before": pytest.approx(64.935), "after": pytest.approx(66.6445)}
    # the run itself sees the heavier body: the weight the trace carries is the plant's
    assert r["trace"]["weight_n"] == pytest.approx(66.6445 * G) and base["trace"]["weight_n"] == pytest.approx(64.935 * G)


def test_the_thorax_edit_in_memory_is_the_model_a_file_with_the_heavier_thorax_compiles_to():
    import mujoco as mj
    spec = mj.MjSpec.from_file(str(simrun.MODEL_FILE))
    b = spec.body("thorax")
    b.mass = b.mass * 1.1
    b.fullinertia = np.asarray(b.fullinertia) * 1.1
    ref = spec.compile()
    m = mj.MjModel.from_xml_path(str(simrun.MODEL_FILE))
    ex.scale_body_mass(m, "thorax", 1.1)
    # 1e-12: round-off of the principal-axes inertia (compiled from 1.1 x the full inertia against 1.1 x the compiled one)
    assert all(v < 1e-12 for v in _model_diff(m, ref).values()), _model_diff(m, ref)


@pytest.mark.parametrize("name", NAMES)
def test_no_variant_changes_the_model_file_the_scenario_dict_or_the_gates(name):
    before = proto.sha256_lf(simrun.MODEL_FILE), proto.sha256_lf(proto.GATES_FILE), proto.sha256_lf(proto.PROTO_DIR / "stand.yaml")
    gates = copy.deepcopy(GATES)
    _, _, scn, pristine = _run(name)
    assert scn == pristine and GATES == gates
    assert (proto.sha256_lf(simrun.MODEL_FILE), proto.sha256_lf(proto.GATES_FILE), proto.sha256_lf(proto.PROTO_DIR / "stand.yaml")) == before
    fresh = proto.setup(scn, 0, gates=GATES, options=OPTIONS)          # the next setup is the nominal robot again
    assert fresh.derived.model.body_mass.sum() == pytest.approx(64.935) and ex.foot_floor_friction(fresh.derived.model) == [1.0] * 4


# ------------------------------------------------------------------------------ the baseline path and the cases

def test_the_baseline_path_gives_the_gate_runners_findings_and_ankle_roll_off_reports_what_it_discarded():
    """0.1 s of the real controller under a shove: the tool's job with no variant against protogate's own job."""
    scn = proto.load_scenario("stand")
    case = {"id": "short-push", "milestone": "stand", "kind": "push", "held_out": False, "duration_s": 0.1,
            "push": {"direction_deg": 90.0, "fraction": 1.0, "limit_mps": 0.2, "delta_v_mps": 0.2, "onset_s": 0.02, "duration_s": 0.05}}
    gate = protogate._job((case, 0, scn, OPTIONS, 1.0))
    mine = ex._job((case, 0, scn, OPTIONS, None))
    for k in ("case", "seed", "outcome", "passed", "findings", "report", "simulated_s", "steps", "controller", "numerics", "locked", "lock_method"):
        assert mine[k] == gate[k], k
    assert mine["variant"] is None and mine["changed"] is None and mine["effect"] is None
    assert any(f["value"] not in (None, 0.0) for f in mine["findings"])              # the comparison is of measured numbers
    e2 = ex._job((case, 0, scn, OPTIONS, "e2-ankle-roll-off"))
    assert e2["variant"] == "e2-ankle-roll-off" and set(e2["effect"]) == set(ANKLE_ROLL)
    assert all(v["command_peak_nm"] > 0.01 and v["applied_peak_nm"] == 0.0 for v in e2["effect"].values())
    assert e2["findings"] != mine["findings"]                                        # the variant reached the plant


def test_the_default_cases_are_m1s_published_shoves_and_m3s_walk():
    cases = ex.experiment_cases(GATES)
    assert [c["milestone"] for c in cases] == ["stand"] * 16 + ["walk-0p5"]
    assert all(c["kind"] == "push" and not c["held_out"] for c in cases[:16]) and cases[-1]["id"] == "walk-0p5"
    assert [c["id"] for c in cases[:16]] == [c["id"] for c in proto.gate_cases(GATES, "stand") if c["kind"] == "push"]
    assert cases[-1] == proto.gate_cases(GATES, "walk-0p5")[0]
    some = ex.experiment_cases(GATES, ["walk-0p5", "push-090-1p00"])
    assert [c["id"] for c in some] == ["push-090-1p00", "walk-0p5"]
    assert [c["id"] for c in ex.experiment_cases(GATES, ["quiet"])] == ["quiet"]      # a published stand case, on request
    with pytest.raises(proto.ProtoError):
        ex.experiment_cases(GATES, ["held-1"])


# ------------------------------------------------------------------------------ the result file, from stub runs

def _stub_job(args) -> dict:
    case, seed, scenario, options, variant = args
    walk = case["kind"] == "walk"
    hit = variant is not None and (walk or case["id"].endswith("1p00"))      # the variant hurts the walk and the full-size shoves
    if walk:
        speed = 0.5 - 0.01 * seed - (0.08 if hit else 0.0)
        findings = [pm.finding("fall", not hit, int(hit), 0, "fell", 7.5 if hit else None), pm.finding("foot_slip", True, 2.0 + seed, 10, "mm", 3.0, "left"),
                    pm.finding("mean_speed", 0.45 <= speed <= 0.55, None if hit else speed, [0.45, 0.55], "m/s")]
    else:
        margin = 12.0 - seed - (9.0 if hit else 1.0 if variant else 0.0)
        findings = [pm.finding("fall", True, 0, 0, "fell"), pm.finding("cop_margin", margin >= 5, margin, 5, "mm", 5.2, "right"),
                    pm.finding("recover_speed", True, 0.004, 0.02, "m/s", 8.0)]
    return {"case": case["id"], "seed": seed, "outcome": "fell" if walk and hit else "completed", "passed": all(f["ok"] for f in findings),
            "findings": findings, "report": [pm.finding("arm_body_contact", True, 0, None, "steps")], "simulated_s": 9.0, "wall_s": 1.0 / 3.0,
            "steps": 36000, "controller": {"name": "wbc", "version": "2", "rate_hz": 500.0}, "numerics": {"timestep_s": DT},
            "locked": ["tj_fe"], "lock_method": "stub", "variant": variant,
            "changed": None if variant is None else {"total_mass_kg": {"before": 64.935, "after": 66.6445}},
            "effect": None if variant != "e2-ankle-roll-off" else {"ankle_ie_left": {"command_peak_nm": 20.0 / 3.0, "applied_peak_nm": 0.0}}}


def _results(names=("e2-ankle-roll-off", "e3-thorax-plus-10pct"), seeds=(0, 1, 2), dev=False):
    cases = ex.experiment_cases(GATES, ["push-000-0p50", "push-000-1p00", "walk-0p5"])
    return ex.run_experiments(list(names), cases, list(seeds), jobs=1, job=_stub_job, gates=GATES, options=OPTIONS, dev=dev)


def test_one_baseline_serves_every_variant_of_a_call():
    calls = []

    def job(args):
        calls.append((args[0]["id"], args[1], args[4]))
        return _stub_job(args)
    cases = ex.experiment_cases(GATES, ["push-000-0p50", "walk-0p5"])
    out = ex.run_experiments(NAMES, cases, [0, 1], jobs=1, job=job, gates=GATES, options=OPTIONS, dev=True)
    assert list(out) == NAMES
    assert len(calls) == len(set(calls)) == 2 * 2 * (len(NAMES) + 1) and sum(1 for c in calls if c[2] is None) == 4


def test_the_result_carries_the_variant_every_finding_and_a_summary_beside_the_baseline():
    r = _results()["e2-ankle-roll-off"]
    assert r["schema"] == "proto-experiment/1" and r["generated_by"] == "fy proto experiment e2-ankle-roll-off" and r["dev"] == 0
    assert r["experiment"] == "E2" and r["seeds"] == [0, 1, 2] and r["complete"] == 0          # three of the seventeen cases
    v = r["variant"]
    assert v["name"] == "e2-ankle-roll-off" and v["change"] and v["how"] and v["changed"] == {"total_mass_kg": {"before": 64.935, "after": 66.6445}}
    assert set(r["inputs"]) == {"controllers", "gates", "harness", "metrics", "model", "scenarios"}
    assert "sim/scripts/protoexperiment.py" in r["inputs"]["harness"] and "sim/scripts/proto.py" in r["inputs"]["harness"]
    assert {"sim/scenarios/proto/stand.yaml", "sim/scenarios/proto/walk-0p5.yaml"} <= set(r["inputs"]["scenarios"])
    assert all(re.fullmatch(r"[0-9a-f]{16}", h) for g in r["inputs"].values() for h in g.values())
    assert r["controller"] == {"name": "wbc", "version": "2", "rate_hz": 500.0} and r["numerics"] == {"timestep_s": DT}
    assert [(c["id"], c["milestone"], c["verdict"], c["baseline"]["verdict"]) for c in r["cases"]] == [
        ("push-000-0p50", "stand", 1, 1), ("push-000-1p00", "stand", 0, 1), ("walk-0p5", "walk-0p5", 0, 1)]
    shove = r["cases"][1]
    assert [x["seed"] for x in shove["runs"]] == [0, 1, 2] == [x["seed"] for x in shove["baseline"]["runs"]]
    assert shove["failed_metrics"] == ["cop_margin"] and shove["baseline"]["failed_metrics"] == []
    run = shove["runs"][2]
    assert set(run) == {"seed", "outcome", "passed", "simulated_s", "findings", "report", "effect"}
    assert run["passed"] == 0 and run["effect"]["ankle_ie_left"]["applied_peak_nm"] == 0.0
    assert [f["metric"] for f in run["findings"]] == ["fall", "cop_margin", "recover_speed"] and run["findings"][1]["value"] == 1.0
    assert all(set(f) == {"metric", "ok", "value", "limit", "unit", "at_s", "detail"} for c in r["cases"] for x in c["runs"] for f in x["findings"])
    s = r["summary"]
    assert s["passed"] == 0 and s["baseline_passed"] == 1
    assert s["milestones"]["stand"]["cases"] == {"run": 2, "passed": 1, "baseline_passed": 2}
    assert s["milestones"]["stand"]["runs"] == {"run": 6, "passed": 3, "baseline_passed": 6}
    assert s["milestones"]["walk-0p5"]["cases"] == {"run": 1, "passed": 0, "baseline_passed": 1}
    worst = s["milestones"]["stand"]["worst"]
    assert list(worst) == ["cop_margin", "fall", "recover_speed"]
    assert worst["cop_margin"] == {"case": "push-000-1p00", "seed": 2, "ok": False, "value": 1.0, "limit": 5, "unit": "mm", "at_s": 5.2,
                                   "margin": -4.0, "baseline_value": 10.0, "baseline_ok": True}
    w = s["milestones"]["walk-0p5"]["worst"]
    # a failed finding with no value (she fell before the section ended) is worse than any measured one
    assert w["mean_speed"]["ok"] is False and w["mean_speed"]["value"] is None and w["mean_speed"]["margin"] is None
    assert w["mean_speed"]["seed"] == 0 and w["mean_speed"]["baseline_value"] == 0.5 and w["mean_speed"]["baseline_ok"] is True
    assert w["fall"]["value"] == 1.0 and w["fall"]["baseline_value"] == 0.0 and w["foot_slip"] == {
        "case": "walk-0p5", "seed": 2, "ok": True, "value": 4.0, "limit": 10, "unit": "mm", "at_s": 3.0, "margin": 6.0,
        "baseline_value": 4.0, "baseline_ok": True}


@pytest.mark.parametrize("f, want", [
    (pm.finding("foot_slip", True, 4.0, 10, "mm"), 6.0), (pm.finding("cop_margin", False, 1.0, 5, "mm"), -4.0),
    (pm.finding("mean_speed", True, 0.47, [0.45, 0.55], "m/s"), 0.02), (pm.finding("mean_speed", False, 0.6, [0.45, 0.55], "m/s"), -0.05),
    (pm.finding("scuff", True, None, 0.1, "s"), None), (pm.finding("cadence", True, 80.0, None, "steps/min"), None)])
def test_a_findings_margin_is_its_distance_inside_the_limit(f, want):
    assert ex.margin(f) == (want if want is None else pytest.approx(want))


def test_the_file_is_deterministic_rounded_and_free_of_paths_and_times(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    ex.write(_results()["e2-ankle-roll-off"], a)
    ex.write(_results()["e2-ankle-roll-off"], b)
    text = a.read_text(encoding="utf-8")
    assert a.read_bytes() == b.read_bytes() and text == pr.dumps(json.loads(text))            # sorted keys, rounded, stable
    assert "6.666667" in text and "0.3333333" not in text                                      # 7 significant digits; no wall time
    assert str(REPO) not in text and "/home/" not in text and "/tmp/" not in text and ":\\\\" not in text
    assert not re.search(r"20\d\d-\d\d-\d\d|\d\d:\d\d:\d\d|wall_s|timestamp", text)
    assert json.loads(text)["complete"] == 0


def test_a_run_of_every_default_case_and_gate_seed_is_complete_and_a_dev_run_says_so():
    cases = ex.experiment_cases(GATES)
    full = ex.run_experiments(["e3-delay-4ms"], cases, [0, 1, 2], jobs=1, job=_stub_job, gates=GATES, options=OPTIONS, dev=False)["e3-delay-4ms"]
    assert full["complete"] == 1 and len(full["cases"]) == 17 and full["summary"]["milestones"]["stand"]["cases"]["run"] == 16
    dev = _results(("e3-delay-4ms",), seeds=(0,), dev=True)["e3-delay-4ms"]
    assert dev["dev"] == 1 and dev["complete"] == 0 and dev["generated_by"] == "fy proto experiment e3-delay-4ms --dev" and dev["seeds"] == [0]


def test_where_the_result_goes():
    assert ex.result_path("e3-delay-4ms", False) == REPO / "sim" / "benchmarks" / "proto_experiment_e3-delay-4ms.json"
    assert ex.result_path("e3-delay-4ms", True) == REPO / ".fy-cache" / "proto" / "proto_experiment_e3-delay-4ms.json"
    assert ex.result_path("e3-delay-4ms", False, "x") == Path("x") / "proto_experiment_e3-delay-4ms.json"


def test_an_experiment_file_is_not_taken_for_a_gate_result(tmp_path):
    """sim/benchmarks/proto_experiment_<name>.json matches proto_*.json but is no gate's result: `fy proto status` skips it."""
    for n in NAMES[:2]:
        ex.write(_results((n,))[n], ex.result_path(n, False, tmp_path / "sim" / "benchmarks"))
    assert len(list((tmp_path / "sim" / "benchmarks").glob("proto_*.json"))) == 2
    said = []
    assert protogate.status(tmp_path, say=said.append) == 0
    assert said == ["proto: no result files yet"] and protogate.result_files(tmp_path) == []


# ------------------------------------------------------------------------------ the command line and the recording

def test_fy_proto_experiment_is_wired_into_the_proto_command_line(capsys):
    assert "fy proto experiment" in protogate.__doc__
    with pytest.raises(SystemExit) as e:
        protogate.main(["experiment", "--help"])
    assert e.value.code == 0
    assert protogate.main(["experiment", "e9-nothing"]) == 2 and "e9-nothing" in capsys.readouterr().err


def test_a_partial_run_is_refused_the_tracked_file(capsys):
    assert ex.main(["e3-delay-4ms", "--cases", "walk-0p5"]) == 2
    assert ex.main(["e3-delay-4ms", "--seeds", "0"]) == 2
    assert "--dev" in capsys.readouterr().err


def test_a_recording_runs_the_variant_and_carries_its_name(monkeypatch, tmp_path):
    """protorecord.record with a variant: the run gets the variant's scenario and hook, and the files its name (no rendering here:
    the stand-in for proto.run_case stops the recording where the simulation would start)."""
    seen = {}

    class Stop(Exception):
        pass

    def fake(case, seed, scenario, **kw):
        seen.update(case=case, seed=seed, scenario=scenario, kw=kw)
        raise Stop
    monkeypatch.setattr(proto, "run_case", fake)
    v = ex.VARIANTS["e3-delay-4ms"]
    with pytest.raises(Stop):
        protorecord.record("walk-0p5", "walk-0p5", 1, view="front", out_dir=tmp_path, replay_dir=tmp_path, gates=GATES, options=OPTIONS, variant=v)
    assert seen["scenario"]["delay_s"] == 0.004 and seen["seed"] == 1 and seen["case"]["id"] == "walk-0p5"
    assert isinstance(seen["kw"]["experiment"], ex.Applied) and seen["kw"]["experiment"].variant is v
    with pytest.raises(Stop):
        protorecord.record("walk-0p5", "walk-0p5", 1, out_dir=tmp_path, replay_dir=tmp_path, gates=GATES, options=OPTIONS)
    assert "delay_s" not in seen["scenario"] and seen["kw"]["experiment"] is None        # without a variant: the gate's run
    assert protorecord.names("walk-0p5", "walk-0p5", 1, "front", v.name) == "e3-delay-4ms_walk-0p5_walk-0p5_s1_front"
    assert protorecord.names("walk-0p5", "walk-0p5", 1, "front") == "walk-0p5_walk-0p5_s1_front"
    assert ex.record_case("walk-0p5", GATES)[0] == "walk-0p5" and ex.record_case("push-090-1p00", GATES)[0] == "stand"
