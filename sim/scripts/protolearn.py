"""
The learned changes to a fast walking step (sim/controllers/wbc_learn.py): practice walks and the fit. `fy proto learn`. Report only,
never a gate; Joe approved the learning stage on 2026-12-26.

Practice. Bodies 1000 and up walk the 1.4 m/s case of protobodies.py with the errors that self-measuring cannot take away (KINDS). At
every step at speed the landing and the swing time are changed a little at random, on top of what is learned so far, and the state at
the lift-off, the change and the state at the next lift-off are kept. Bodies 0 to 99 (the tracked sets) and 100 to 199 (the new bodies
of the final test) are never practised on; the tool refuses them.

Fit. In units of each state's own spread, next = A state + B change + c by least squares (RIDGE holds what the steps do not show near
0). Of that model the linear answer which is best in the long run for COST (scipy-free Riccati iteration), times SHARE: at full
strength the changes ran into their limits on practice bodies and she fell (memo 129q). `usual` is the mean state of the walks that ended
on her feet.

    fy proto learn [--jobs N]          two rounds of practice, then the fit -> sim/scenarios/proto/learned.yaml and
                                       sim/benchmarks/proto_learned.json (schema proto-learned/1: every practice step, the fit's quality)
    fy proto learn --fit               the fit again from the tracked practice steps

Finished walks are kept in .fy-cache/proto/learn/ under the hash of the inputs. No timestamps or absolute paths.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import numpy as np

import proto
import protobodies as pb
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-learned/1"
TASK = "walk-1p4"
KINDS = ("mass", "delay", "friction", "joint_angle", "bumps")
FIRST = 1000                                    # practice bodies start here
# (bodies, the random changes' size as a share of MOST, whether what the round before taught is used)
ROUNDS = ((48, 0.5, False), (40, 0.25, True))
QUIET = 8                                       # every so many-th body walks without random changes: how she walks by herself
MOST = {"ahead_m": 0.06, "outward_m": 0.03, "swing_share": 0.10}
FROM_MPS, FULL_MPS = 1.2, 1.4
AT_SPEED = 0.35 / 0.4                           # steps count when at least this share of the change is in use (1.375 m/s)
RIDGE = 3.0
SHARE = 0.5
# what an error costs against a change of full size, both in units of their spread; every state at least 0.01
COST = {"ahead_error_m": 1.0, "ahead_speed_error_mps": 1.0, "outward_error_m": 1.0, "outward_speed_mps": 0.3, "late_s": 0.3,
        "hip_height_m": 0.3, "roll_outward_rad": 0.2, "roll_rate_outward_radps": 0.1}
# one landing at 1.4 m/s says little about the next: what the walk itself learns from where it landed is turned down at speed. (What it
# learns from late landings is not: without that she walked 1.29 m/s for the 1.4 asked, under the gate's 1.33)
CALM = {"walk_miss_gain_fast": 0.1}
LEARNED = proto.PROTO_DIR / "learned.yaml"
RESULT = REPO / "sim" / "benchmarks" / "proto_learned.json"


def names() -> tuple:
    import importlib.util
    spec = importlib.util.spec_from_file_location("freyja_learn_names", REPO / "sim" / "controllers" / "wbc_learn.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.STATES, m.CHANGES


STATES, CHANGES = names()


# ------------------------------------------------------------------------------ practice

class Practice:
    """In the policy's place: what it says (nothing without one) plus a random change of `size` x MOST; keeps every step."""

    def __init__(self, policy, share, body: int, size: float):
        self.policy, self.share, self.size, self.rng = policy, share, float(size), np.random.default_rng([55, int(body)])
        self.steps = []

    def changes(self, state, speed) -> np.ndarray:
        most = np.array([MOST[c] for c in CHANGES])
        k = self.share(speed)
        known = np.zeros(len(CHANGES)) if self.policy is None else np.asarray(self.policy.changes(state, speed), dtype=float)
        out = np.clip(known + k * self.size * most * self.rng.uniform(-1.0, 1.0, len(CHANGES)), -most, most)
        self.steps.append([float(state[s]) for s in STATES] + [float(x) for x in out] + [float(k)])
        return out


def practise(body: int, size: float, learned: dict | None) -> dict:
    """One practice walk. learned: a walk_learned block, or None. -> {body, size, outcome, steps}."""
    if body < FIRST:
        raise proto.ProtoError(f"body {body} is kept for testing: practice bodies start at {FIRST}")
    gates, options = proto.load_gates(), proto.load_options()
    case = pb.task_cases(TASK, body, gates)[0]
    b = pb.Body(body, KINDS, 1.0)
    scn = b.scenario(proto.load_scenario(case["milestone"]))
    scn["params"] = {**scn["params"], **CALM, "walk_learned": learned or empty()}
    kept, module = [], proto.simrun.load_controller(scn["controller"])

    def hook(su, driver):
        c = module.controller()
        c.policy = Practice(c.policy if learned else None, c.policy.share, body, size)
        kept.append(c.policy)
        return b(su, driver)
    with pb.judged():
        r = proto.run_case(case, body, scn, gates=gates, options=options, controller=module, experiment=hook)
    return {"body": body, "size": size, "outcome": r["outcome"], "steps": [[round(x, 5) for x in s] for s in kept[0].steps]}


def empty() -> dict:
    """A walk_learned block that changes nothing."""
    return {"from_mps": FROM_MPS, "full_mps": FULL_MPS, "most": dict(MOST), "usual": {s: 0.0 for s in STATES},
            "gains": {c: {s: 0.0 for s in STATES} for c in CHANGES}}


# ------------------------------------------------------------------------------ the fit

def pairs(walks: list) -> tuple:
    """(state, change as a share of MOST, next state) of every step at speed that was followed by another; a fall's last step is left
    out (she is down before the foot lands)."""
    n, k = len(STATES), len(STATES) + len(CHANGES)
    most = np.array([MOST[c] for c in CHANGES])
    X, U, Y = [], [], []
    for w in walks:
        s = np.array(w["steps"], dtype=float).reshape(-1, k + 1)
        ok = np.flatnonzero((s[:-1, k] >= AT_SPEED) & (s[1:, k] >= AT_SPEED)) if len(s) > 1 else np.array([], dtype=int)
        if w["outcome"] != "completed":
            ok = ok[ok < len(s) - 2]
        X.append(s[ok, :n]), U.append(s[ok, n:k] / most), Y.append(s[ok + 1, :n])
    return np.vstack(X), np.vstack(U), np.vstack(Y)


def riccati(A, B, Q, R, rounds=2000) -> np.ndarray:
    """The best constant K of change = K state for next = A state + B change and the cost state'Q state + change'R change."""
    P = Q.copy()
    for _ in range(rounds):
        K = -np.linalg.solve(R + B.T @ P @ B, B.T @ P @ A)
        new = Q + A.T @ P @ (A + B @ K)
        if np.max(np.abs(new - P)) < 1e-12 * np.max(np.abs(new)):
            return K
        P = new
    raise proto.ProtoError("the fit's best answer did not settle: these steps do not show how to hold her")


def fit(walks: list) -> tuple:
    """-> (the walk_learned block, {how good the step model is})."""
    X, U, Y = pairs(walks)
    n = len(STATES)
    if len(X) < 20 * (n + len(CHANGES)):
        raise proto.ProtoError(f"only {len(X)} practice steps: too few to fit {n + len(CHANGES)} numbers per state")
    mean, sd = X.mean(axis=0), X.std(axis=0)
    x, y = (X - mean) / sd, (Y - mean) / sd
    Z = np.column_stack([x, U, np.ones(len(x))])
    lam = RIDGE * np.eye(Z.shape[1])
    lam[-1, -1] = 0.0
    W = np.linalg.solve(Z.T @ Z + lam, Z.T @ y).T
    A, B = W[:, :n], W[:, n:n + len(CHANGES)]
    K = riccati(A, B, np.diag([COST.get(s, 0.0) + 0.01 for s in STATES]), np.eye(len(CHANGES)))
    k = n + len(CHANGES)
    good = [np.array(w["steps"])[4:] for w in walks if w["outcome"] == "completed"]
    good = np.vstack([g[g[:, k] >= AT_SPEED, :n] for g in good])
    usual = good.mean(axis=0)
    most = np.array([MOST[c] for c in CHANGES])
    gains = SHARE * (most[:, None] * K / sd[None, :])
    num = lambda v: float(f"{v:.4g}")  # noqa: E731
    block = {**empty(), "usual": {s: num(usual[i]) for i, s in enumerate(STATES)},
             "gains": {c: {s: num(gains[j, i]) for i, s in enumerate(STATES)} for j, c in enumerate(CHANGES)}}
    eig = lambda M: num(np.max(np.abs(np.linalg.eigvals(M))))  # noqa: E731
    quality = {"steps": len(X), "explained": {s: num(v) for s, v in zip(STATES, 1.0 - (y - Z @ W.T).var(axis=0) / y.var(axis=0))},
               "growth_per_step_alone": eig(A), "growth_per_step_learned": eig(A + SHARE * B @ K),
               "effect_of_a_full_change": {c: {s: num(B[i, j] * sd[i]) for i, s in enumerate(STATES)} for j, c in enumerate(CHANGES)}}
    return block, quality


# ------------------------------------------------------------------------------ the two rounds, the files

def inputs() -> dict:
    """What the practice depends on. The learned file itself is not among them: it is what comes out."""
    scn = copy.deepcopy(proto.load_scenario(TASK))
    groups = pr.input_files(TASK, [scn["controller"]["name"]], REPO, None)
    groups["harness"] = sorted(set(groups["harness"]) | {"sim/scripts/protobodies.py", "sim/scripts/protoexperiment.py", "sim/scripts/protolearn.py"})
    return pr.input_hashes(REPO, groups)


def practice_rounds(*, jobs=4, store=None, say=None, one=practise) -> list:
    rows = {}
    if store is not None and Path(store).is_file():
        rows = {r["body"]: r for r in map(json.loads, Path(store).read_text(encoding="utf-8").splitlines())}
    first, walks = FIRST, []

    def keep(r):
        rows[r["body"]] = r
        if store is not None:
            Path(store).parent.mkdir(parents=True, exist_ok=True)
            with open(store, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(r) + "\n")
        if say:
            say(f"  {r['body']} {r['outcome']:<9} {len(r['steps'])} steps")
    for count, size, use in ROUNDS:
        learned = fit(walks)[0] if use else None
        todo = [(b, size if (b - first) % QUIET else 0.0, learned) for b in range(first, first + count) if b not in rows]
        if jobs > 1 and len(todo) > 1:
            with ProcessPoolExecutor(max_workers=jobs) as pool:
                for f in as_completed([pool.submit(one, *w) for w in todo]):
                    keep(f.result())
        else:
            for w in todo:
                keep(one(*w))
        walks += [rows[b] for b in range(first, first + count)]
        first += count
    return walks


def as_text(walks: list) -> list:
    """The walks with each step as one line of numbers, for the tracked file."""
    return [{**w, "steps": [" ".join(f"{x:.5g}" for x in s) for s in w["steps"]]} for w in walks]


def from_text(walks: list) -> list:
    return [{**w, "steps": [[float(x) for x in s.split()] for s in w["steps"]]} for w in walks]


def learned_yaml(block: dict) -> str:
    """learned.yaml's text: the parameters every scenario takes over through params.param_file."""
    lines = ["# GENERATED by `fy proto learn` (sim/scripts/protolearn.py) from sim/benchmarks/proto_learned.json; do not edit.",
             "# What she learned on practice walks at 1.4 m/s (sim/controllers/wbc_learn.py). A scenario takes these parameters over with",
             "# params.param_file; without that line she is the controller she was before.", "params:"]
    lines += [f"  {k}: {v}" for k, v in CALM.items()] + ["  walk_learned:", f"    from_mps: {block['from_mps']}", f"    full_mps: {block['full_mps']}"]
    lines += ["    most: {" + ", ".join(f"{c}: {block['most'][c]}" for c in CHANGES) + "}", "    usual:"]
    lines += [f"      {s}: {block['usual'][s]!r}" for s in STATES] + ["    gains:"]
    for c in CHANGES:
        lines += [f"      {c}:"] + [f"        {s}: {block['gains'][c][s]!r}" for s in STATES]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto learn", description="Practice walks and the fit of the learned changes to a step (report only, never a gate).")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--fit", action="store_true", help="the fit again from the tracked practice steps")
    a = ap.parse_args(argv)
    say = lambda m: print(m, flush=True)  # noqa: E731
    try:
        if a.fit:
            old = json.loads(RESULT.read_text(encoding="utf-8"))
            walks, hashed = from_text(old["walks"]), old["inputs"]
        else:
            hashed = inputs()
            h = hashlib.sha256(json.dumps(hashed, sort_keys=True).encode()).hexdigest()[:12]
            walks = practice_rounds(jobs=a.jobs, store=REPO / ".fy-cache" / "proto" / "learn" / f"{h}.jsonl", say=say)
        walks = from_text(as_text(walks))      # the fit sees what the tracked file holds, so that --fit gives the same numbers
        block, quality = fit(walks)
        stayed = {f"round_{i + 1}": [sum(w["outcome"] == "completed" for w in part), len(part)] for i, part in enumerate(
            (walks[:ROUNDS[0][0]], walks[ROUNDS[0][0]:]))}
        pr.write({"schema": SCHEMA, "generated_by": "fy proto learn", "inputs": hashed, "columns": [*STATES, *CHANGES, "share_in_use"],
                  "stayed_up": stayed, "quality": quality, "learned": block, "walks": as_text(walks)}, RESULT)
        LEARNED.write_text(learned_yaml(block), encoding="utf-8", newline="\n")
        say(f"  {quality['steps']} steps; an error grows {quality['growth_per_step_alone']} times per step alone, {quality['growth_per_step_learned']} with what she learned")
        return 0
    except proto.ProtoError as e:
        print(f"fy proto learn: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
