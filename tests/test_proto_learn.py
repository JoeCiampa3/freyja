"""
Controller learning stage: the learned changes to a walking step (sim/controllers/wbc_learn.py) and where they enter the walk
(wbc.py, wbc_step.py, wbc_walk.py). Off without walk_learned; the standing controller and the catch steps never use them.
"""
import copy
import math

import numpy as np
import pytest
import test_proto_walk as base
import test_proto_walk_fast as fast

SPEC = {"from_mps": 1.2, "full_mps": 1.4,
        "usual": {"ahead_error_m": 0.01, "outward_error_m": 0.0, "ahead_speed_error_mps": 0.0, "outward_speed_mps": -0.1, "late_s": 0.0,
                  "miss_m": 0.0, "hip_height_m": 0.9, "roll_outward_rad": 0.0, "roll_rate_outward_radps": 0.0}}
SPEC["gains"] = {c: {s: 0.0 for s in SPEC["usual"]} for c in ("ahead_m", "outward_m", "swing_share")}
SPEC["gains"]["ahead_m"]["ahead_error_m"] = 1.0
SPEC["gains"]["swing_share"]["ahead_error_m"] = -1.5
SPEC["most"] = {"ahead_m": 0.06, "outward_m": 0.03, "swing_share": 0.10}


def learn():
    return fast._module("wbc_learn")


def _state(**over):
    return {**SPEC["usual"], **over}


# ------------------------------------------------------------------------------ the policy

def test_the_changes_are_linear_in_the_state_held_to_their_limits_and_grow_in_with_speed():
    p = learn().StepPolicy(SPEC)
    assert np.array_equal(p.changes(_state(), 1.4), np.zeros(3))                                # as usual: nothing to change
    assert np.allclose(p.changes(_state(ahead_error_m=0.04), 1.4), [0.03, 0.0, -0.045])
    assert np.allclose(p.changes(_state(ahead_error_m=0.04), 1.3), [0.015, 0.0, -0.0225])
    assert np.allclose(p.changes(_state(ahead_error_m=0.50), 1.6), [0.06, 0.0, -0.10])          # never more than `most`
    for v in (0.5, 1.2):
        assert np.array_equal(p.changes(_state(ahead_error_m=0.5), v), np.zeros(3))
    assert np.array_equal(p.changes(_state(late_s=float("nan")), 1.4), np.zeros(3))


@pytest.mark.parametrize("spoil", [lambda s: s["usual"].pop("late_s"), lambda s: s["most"].update(push=1.0), lambda s: s["gains"].pop("ahead_m"),
                                   lambda s: s.update(full_mps=1.2), lambda s: s["usual"].update(late_s=float("inf"))])
def test_an_incomplete_policy_is_refused(spoil):
    spec = copy.deepcopy(SPEC)
    spoil(spec)
    with pytest.raises((ValueError, KeyError)):
        learn().StepPolicy(spec)


def test_the_state_is_the_same_for_a_step_and_its_mirror_image():
    m, a = learn(), 0.05
    f = np.array([1.0, 0.0])

    def state(side):                                                     # leaning, drifting and off by the same amounts towards `side`
        s = 1.0 if side == "left" else -1.0
        R = np.array([[1, 0, 0], [0, math.cos(a), -s * math.sin(a)], [0, s * math.sin(a), math.cos(a)]])
        return m.step_state(xi=[0.03, s * 0.02], xi_ref=[0.0, 0.0], vcom=[1.45, s * 0.1, 0.0], speed=1.4, forward=f, outward=np.array([0.0, s]),
                            late_s=0.01, miss_m=-0.02, hip_height_m=0.9, pelvis_R=R, pelvis_rate=[s * 0.3, 0.1, 0.2])
    left, right = state("left"), state("right")
    assert left == pytest.approx(right)
    assert left == pytest.approx({"ahead_error_m": 0.03, "outward_error_m": 0.02, "ahead_speed_error_mps": 0.05, "outward_speed_mps": 0.1,
                                  "late_s": 0.01, "miss_m": -0.02, "hip_height_m": 0.9, "roll_outward_rad": a, "roll_rate_outward_radps": 0.3})


# ------------------------------------------------------------------------------ where they enter the walk

def test_the_landing_moves_by_the_learned_change_and_stays_in_the_reach_box():
    wk, st, centres, xi_plan, _, f, n = base._swing_case(0.4)
    st.change = np.zeros(3)
    plain = wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2))
    out = n * (1.0 if st.swing == "left" else -1.0)
    st.change = np.array([0.02, 0.01, 0.0])
    assert np.allclose(wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2)) - plain, 0.02 * f + 0.01 * out, atol=1e-9)
    wk.clip_reach = lambda local, swing, p: np.array([0.1, 0.1])
    r0 = centres[st.stance()][:2]
    assert np.allclose(wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2)), r0 + 0.1)       # after the change, not before it
    wk.closing = True
    wk.clip_reach = lambda local, swing, p: local
    a = wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2))
    st.change = np.zeros(3)
    assert np.array_equal(a, wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2)))           # the closing step is the plan's


def _lift(tune, **over):
    wk, st, feet = base._machine(**over)
    wk.steps_taken = 3
    st.tune = tune
    st.begin_swing(0.0, "left", np.array([0.0, 0.085, 0.0]), np.array([0.5, 0.085]), 0.0)
    return wk, st


def test_a_foot_is_asked_for_its_change_once_as_it_lifts_and_the_swing_time_follows():
    asked = []

    def tune(side):
        asked.append(side)
        return np.array([0.0, 0.0, 0.08])
    _, plain = _lift(None)
    wk, st = _lift(tune)
    assert asked == ["left"] and np.array_equal(plain.change, np.zeros(3))
    assert st.T_swing == pytest.approx(1.08 * plain.T_swing, rel=1e-12)
    wk.steps_taken = 1                                                   # the first two steps of a walk are the plan's
    st.begin_swing(0.0, "left", np.array([0.0, 0.085, 0.0]), np.array([0.5, 0.085]), 0.0)
    assert asked == ["left"] and st.T_swing == pytest.approx(plain.T_swing, rel=1e-12)


def test_she_learns_slowly_from_a_landing_at_speed_and_quickly_again_while_she_slows_down():
    def miss(v, slowing):
        wk, st, centres, xi_plan, _, f, _ = base._swing_case(0.4, walk_miss_gain=0.5, walk_miss_gain_fast=0.1, walk_miss_max_m=0.10,
                                                             walk_roll_min_mps=0.5, walk_roll_full_mps=1.2)
        wk.v = v
        wk.landing(0.0, st, xi_plan, 3.3, centres, np.eye(2))
        wk.slowing = lambda: slowing
        wk.learn(0.3, wk.td_raw - 0.04 * f, "left")
        return wk.miss
    assert miss(1.4, False) == pytest.approx(-0.004) and miss(1.4, True) == pytest.approx(-0.02)
    assert miss(0.5, False) == pytest.approx(-0.02)


def test_the_controller_asks_the_policy_only_when_the_scenario_carries_one():
    scn = copy.deepcopy(base.WALK)
    scn["params"].pop("walk_learned", None)
    scn["params"]["walk_overrides"] = {k: v for k, v in (scn["params"].get("walk_overrides") or {}).items() if k != "walk_learned"}
    _, c = base._controller(scn)
    assert c.policy is None and c.stepper.tune is None
    scn["params"]["walk_learned"] = SPEC
    su, c = base._controller(scn)
    c.act(base._obs(su, 0.0))
    wk = c.walker
    wk.path = (0.0, 0.0, 0.0)
    xi = c._sensed[0]
    wk.v, wk.last["xi_ref"] = 1.4, np.asarray(xi, dtype=float)[:2] - 0.04 * wk._axes(xi)[0]
    r = c.robot
    seen = []
    c.policy.changes = lambda state, v: seen.append((state, v)) or np.zeros(3)
    c.stepper.last_late = 0.012
    c._step_changes("left")
    state, v = seen[0]
    assert v == 1.4 and state["ahead_error_m"] == pytest.approx(0.04) and state["late_s"] == 0.012
    assert state["hip_height_m"] == pytest.approx(float(r.body_pos(r.body["pelvis"])[2]) - c._sensed[2])


# ------------------------------------------------------------------------------ practice and fit (sim/scripts/protolearn.py)

import json  # noqa: E402

import proto  # noqa: E402
import protolearn as pl  # noqa: E402


def _walks(A, B, n=60, steps=30, seed=0):
    """Made-up practice walks of a known step model in plain units of each state (spread about 1) and full-size changes."""
    rng, most = np.random.default_rng(seed), np.array([pl.MOST[c] for c in pl.CHANGES])
    out = []
    for b in range(n):
        x, rows = 0.1 * rng.normal(size=len(pl.STATES)), []
        for _ in range(steps):
            u = 0.5 * rng.uniform(-1, 1, len(pl.CHANGES))
            rows.append([*x, *(u * most), 1.0])
            x = A @ x + B @ u + 0.05 * rng.normal(size=len(x))
        out.append({"body": pl.FIRST + b, "size": 0.5, "outcome": "completed", "steps": rows})
    return out


def test_the_fit_finds_a_known_step_model_and_answers_an_error_with_the_change_that_shrinks_it():
    n, k = len(pl.STATES), len(pl.CHANGES)
    A, B = 0.5 * np.eye(n), np.zeros((n, k))
    A[0, 0], B[0, 0], B[1, 1] = 1.2, -0.5, 0.4                          # the error ahead grows by itself; landing further ahead shrinks it
    block, q = pl.fit(_walks(A, B, steps=12))
    e = q["effect_of_a_full_change"]
    assert e["ahead_m"]["ahead_error_m"] == pytest.approx(-0.5, abs=0.03) and e["outward_m"]["outward_error_m"] == pytest.approx(0.4, abs=0.03)
    assert q["growth_per_step_alone"] == pytest.approx(1.2, abs=0.02) and q["growth_per_step_learned"] < q["growth_per_step_alone"]
    assert block["gains"]["ahead_m"]["ahead_error_m"] > 0.0 > block["gains"]["outward_m"]["outward_error_m"]
    learn().StepPolicy(block)                                            # and the controller takes the block


def test_steps_below_speed_and_the_last_step_of_a_fall_teach_nothing():
    row = lambda x, share: [x] * len(pl.STATES) + [0.0] * len(pl.CHANGES) + [share]  # noqa: E731
    walk = {"outcome": "completed", "steps": [row(0, 0.5), row(1, 1.0), row(2, 1.0), row(3, 1.0), row(4, 0.8)]}
    X, U, Y = pl.pairs([walk])
    assert X[:, 0].tolist() == [1, 2] and Y[:, 0].tolist() == [2, 3] and U.shape == (2, len(pl.CHANGES))
    assert pl.pairs([{**walk, "outcome": "fell", "steps": walk["steps"][:4]}])[0][:, 0].tolist() == [1]


def test_a_body_kept_for_testing_is_never_practised_on():
    for b in (0, 99, 100, 199, 999):
        with pytest.raises(proto.ProtoError, match="kept for testing"):
            pl.practise(b, 0.5, None)


def test_a_practice_walk_is_the_shipped_walk_on_a_wrong_body_with_the_practice_in_the_policys_place(monkeypatch):
    seen = {}

    def run_case(case, seed, scn, *, controller, experiment, **_):
        su = proto.setup(scn, seed, gates=proto.load_gates(), options=proto.load_options())
        experiment(su, proto.make_driver(controller, su, scn["params"], float(scn.get("delay_s", 0.0))))
        seen.update(case=case["id"], policy=controller.controller().policy)
        seen["policy"].changes({s: 0.0 for s in pl.STATES}, 1.4)
        return {"outcome": "completed"}
    monkeypatch.setattr(proto, "run_case", run_case)
    r = pl.practise(pl.FIRST + 1, 0.5, None)
    assert seen["case"] == "walk-1p4" and isinstance(seen["policy"], pl.Practice) and seen["policy"].policy is None
    row = np.array(r["steps"][0])
    most = np.array([pl.MOST[c] for c in pl.CHANGES])
    assert len(row) == len(pl.STATES) + len(pl.CHANGES) + 1 and row[-1] == 1.0
    assert np.all(np.abs(row[len(pl.STATES):-1]) <= 0.5 * most) and np.any(row[len(pl.STATES):-1] != 0.0)
    pl.practise(pl.FIRST + 1, 0.5, SPEC)
    assert seen["policy"].policy is not None


def test_the_second_round_builds_on_the_first_and_a_stored_walk_is_not_walked_again(tmp_path, monkeypatch):
    A, B = 0.5 * np.eye(len(pl.STATES)), np.zeros((len(pl.STATES), len(pl.CHANGES)))
    A[0, 0], B[0, 0] = 1.1, -0.5
    made = {w["body"]: w for w in _walks(A, B, n=24)}
    monkeypatch.setattr(pl, "ROUNDS", ((16, 0.5, False), (8, 0.25, True)))
    asked = []

    def one(body, size, learned):
        asked.append((body, size, learned is not None))
        return made[body]
    store = tmp_path / "walks.jsonl"
    walks = pl.practice_rounds(jobs=1, store=store, one=one)
    assert [w["body"] for w in walks] == list(range(pl.FIRST, pl.FIRST + 24))
    assert [s for _, s, _ in asked] == [0.0 if i % 8 == 0 else 0.5 for i in range(16)] + [0.0 if i % 8 == 0 else 0.25 for i in range(8)]
    assert [u for *_, u in asked] == [False] * 16 + [True] * 8
    assert pl.practice_rounds(jobs=1, store=store, one=lambda *a: pytest.fail("walked again")) == walks


def test_a_scenario_takes_over_the_parameters_of_the_file_it_names_and_never_sets_one_twice(tmp_path):
    (tmp_path / "more.yaml").write_text("params:\n  b: 2\n", encoding="utf-8")
    s = {"name": "x", "params": {"a": 1, "param_file": "more.yaml"}}
    assert proto.take_over(s, "x.yaml", tmp_path)["params"] == {"a": 1, "b": 2, "param_file": "more.yaml"} and "b" not in s["params"]
    with pytest.raises(proto.ProtoError, match="b set here and in more.yaml"):
        proto.take_over({"name": "x", "params": {"b": 1, "param_file": "more.yaml"}}, "x.yaml", tmp_path)


def test_the_learned_files_text_reads_back_as_the_block_it_was_made_from():
    import yaml
    params = yaml.safe_load(pl.learned_yaml(SPEC))["params"]
    assert params == {**pl.CALM, "walk_learned": SPEC}


# ------------------------------------------------------------------------------ the tracked numbers

def test_the_controllers_numbers_are_the_fit_of_the_tracked_practice_steps():
    d = json.loads(pl.RESULT.read_text(encoding="utf-8"))
    block, quality = pl.fit(pl.from_text(d["walks"]))
    for part in ("usual", *pl.CHANGES):                                 # solved on another machine the last digit may differ
        a, b = (x["usual"] if part == "usual" else x["gains"][part] for x in (block, d["learned"]))
        assert a == pytest.approx(b, rel=2e-3, abs=1e-6), part
    assert quality["steps"] == d["quality"]["steps"]
    assert pl.LEARNED.read_text(encoding="utf-8") == pl.learned_yaml(d["learned"])
    assert min(w["body"] for w in d["walks"]) >= pl.FIRST
    assert proto.load_scenario("walk-1p4")["params"]["walk_learned"] == d["learned"]
