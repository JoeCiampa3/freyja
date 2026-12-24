"""final.py (dg-015): the corrections after the referee's second round, and the fit at memo 153's hip joint sizes. NOT refereed.

1. The AKE90-8 with its plate and 25 mm drum drawn as three cylinders (can 107.5 x 43.5, plate 113.5 x 6, drum 30 x 25) in place of one
   cylinder of the plate's diameter, in the pelvis and in the thigh.
2. Each spine screw drive alone, and both together, by a random-restart climb over shaft place, direction, arc and motor place, each form
   with the motor size its load row needs.
Joint rooms: 53.3 mm (memo 148), 55 and 60 (memo 153, bearings only, 7075 and 6061), 58 and 66 (memo 153, the wheel hung beside them).
Fixed seeds and counts, so a rerun gives the same numbers; a climb is a search and not a proof. Margins are read on the 4 mm room field.

Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/final.py [stack|alone|pair|picture]   (no word: the first three)
Writes package/data/final_<part>.json; picture writes package/figures/best.png.
"""
from __future__ import annotations

import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fitlib as f  # noqa: E402
import roomfield as rf  # noqa: E402
import cases as c  # noqa: E402
import pairs  # noqa: E402

ROOMS, FLOOR = (53.3, 55.0, 58.0, 60.0, 66.0), "perineum"
# form: kind, arc radii, motor places, motor size, shaft-set, the load row it stands on
FORMS = {
    "forward-back, belt 2:1, two RO60 lite, 4 mm lead": ("fe", (50.0,), ("out", "left", "right"), (80.0, 48.0)),
    "forward-back, in line, two RO60 lite, 2 mm lead (no sourced screw)": ("fe", (40.0, 50.0), ("inline",), (80.0, 48.0)),
    "forward-back, in line, one RI85, 2.5 mm lead (no sourced screw)": ("fe", (40.0, 50.0), ("inline",), (91.0, 56.0)),
    "side, in line, two RO60 lite, 4 mm lead": ("side", (45.0, 50.0), ("inline",), (80.0, 48.0)),
    "side, belt 2:1, one RO60 lite, 4 mm lead": ("side", (45.0, 50.0), ("out", "fore", "aft"), (80.0, 30.0)),
    "side, in line, one RO60 lite, 2 mm lead (no sourced screw)": ("side", (45.0, 50.0), ("inline",), (80.0, 30.0)),
}


def layout(form, q):
    kind, Rs, ms, motor = FORMS[form]
    x, z, ang, y0, R, m, at, e = q
    if kind == "fe":
        return c.fe_band((x, 0, z), ang, y0, e, m, R=R, motor=motor, at=at, arc="shared")[0]
    return c.side_band((x, 0, z), ang, 1 if y0 >= 0 else -1, e, m, R=R, motor=motor, at=at)[0]


def start(rng, form):
    kind, Rs, ms, _ = FORMS[form]
    return (float(rng.uniform(-70, 60)), float(rng.uniform(-100, -20)), float(rng.uniform(0, 360)), float(rng.uniform(-12, 12)),
            Rs[rng.integers(len(Rs))], ms[rng.integers(len(ms))], ("radial", "beside")[rng.integers(2)], (1, -1)[rng.integers(2)])


def step(rng, q, s):
    x, z, ang, y0, R, m, at, e = q
    return (x + rng.normal(0, 8 * s), float(np.clip(z + rng.normal(0, 8 * s), -110, 0)), (ang + rng.normal(0, 20 * s)) % 360,
            float(np.clip(y0 + rng.normal(0, 4 * s), -20, 20)), R, m, at, e)


def score(form, q, r, bound=-np.inf):
    p = layout(form, q)
    v = c.room(p, rf.cached_M, r, FLOOR, bound=bound)[0]
    if v > bound and c.self_gap(p) < c.SELF_GAP:
        v = -99.0
    return v, p


def climb_alone(job):
    form, r, seed = job
    rf.cached_M = rf.cached()["M"]
    rng = np.random.default_rng(seed)
    pool = sorted(((score(form, q, r, -45.0)[0], q) for q in (start(rng, form) for _ in range(350))), key=lambda t: -t[0])[:5]
    best = (-np.inf, None)
    for v, q in pool:
        for k in range(130):
            q2 = step(rng, q, 1.0 if k < 50 else 0.3 if k < 100 else 0.08)
            v2 = score(form, q2, r, v)[0]
            if v2 > v:
                v, q = v2, q2
        if v > best[0]:
            best = (v, q)
    return form, r, best


def climb_pair(job):
    fa, fb, r, seed = job
    rf.cached_M = rf.cached()["M"]
    rng = np.random.default_rng(seed)
    A = sorted(((score(fa, q, r, -30.0)[0], q) for q in (start(rng, fa) for _ in range(500))), key=lambda t: -t[0])[:25]
    B = sorted(((score(fb, q, r, -30.0)[0], q) for q in (start(rng, fb) for _ in range(500))), key=lambda t: -t[0])[:25]

    def both(qa, qb, bound):
        va, pa = score(fa, qa, r, bound)
        if va <= bound:
            return va
        vb, pb = score(fb, qb, r, bound)
        return min(va, vb) if vb <= bound else min(va, vb, pairs.gap(pa, pb, bound)[0])

    st = sorted(((both(a[1], b[1], -45.0), a[1], b[1]) for a, b in itertools.product(A, B)), key=lambda t: -t[0])[:3]
    best = (-np.inf, None, None)
    for v, qa, qb in st:
        for k in range(420):
            s = 1.0 if k < 180 else 0.35 if k < 320 else 0.1
            w = rng.integers(3)
            na, nb = (step(rng, qa, s) if w != 1 else qa), (step(rng, qb, s) if w != 0 else qb)
            v2 = both(na, nb, v)
            if v2 > v:
                v, qa, qb = v2, na, nb
        if v > best[0]:
            best = (v, qa, qb)
    return fa, fb, r, best


def stack_points(axis, sign, drum):
    """Surface points of the three cylinders, the middle of the can's back face at the origin, the stack along sign x axis."""
    ax = np.array(axis, float) * sign
    out = []
    for d, L, at in ((107.5, 43.5, 21.75), (113.5, 6.0, 46.5), drum):
        out.append(f.Part("s", "pelvis", {"type": "cylinder", "diameter": d, "length": L}, tuple(ax * at), axis=tuple(np.abs(ax))).surface())
    return np.vstack(out)


def stack(job):
    where, r, aname, sign, dname = job
    F = rf.cached()
    drum = {"25 mm drum": (30.0, 25.0, 62.0), "35.3 mm drum": (44.0, 35.3, 67.15)}[dname]
    S = stack_points(rf.AXES[aname], sign, drum)
    pelvis = where == "pelvis"

    def m(C):
        P = (np.asarray(C)[:, None, :] + S[None]).reshape(-1, 3)
        v = rf.sample(F["M"], P) if pelvis else rf.sample(F["T"], P, rf.TZ)
        v = np.minimum(v, rf.ball(P, r) if pelvis else np.linalg.norm(P - f.HJC, axis=1) - r - f.CLEAR)
        if pelvis:
            v = np.minimum(v, rf.floor(P, FLOOR))
        return v.reshape(len(C), -1).min(axis=1)

    g = (np.arange(-90, 91, 9.0), np.arange(-90, 91, 9.0), np.arange(-130, 61, 9.0)) if pelvis else \
        (np.arange(-50, 41, 8.0), np.arange(-150, -30, 8.0), np.arange(-300, -130, 8.0))
    C = np.array(list(itertools.product(*g)))
    v = np.concatenate([m(C[i:i + 200]) for i in range(0, len(C), 200)])
    best = (-np.inf, None)
    for i in np.argsort(-v)[:6]:
        p, b = C[i], v[i]
        for h in (3.0, 1.0, 0.33):
            for _ in range(4):
                N = p + h * np.array(list(itertools.product((-1, 0, 1), repeat=3)))
                w = m(N)
                k = int(np.argmax(w))
                if w[k] <= b:
                    break
                p, b = N[k], w[k]
        if b > best[0]:
            best = (float(b), p)
    return where, r, aname, dname, best


def save(name, doc):
    doc = {"schema": "dg-015-final/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/final.py", "refereed": False, **doc}
    (f.PKG / f"data/final_{name}.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def picture():
    """The best pair on the sourced screw at 53.3 mm joint rooms, with the flexion motor in the thigh where it has most room."""
    T = json.loads((f.PKG / "data/final_pair.json").read_text(encoding="utf-8"))["together"]
    k = max((k for k in T if "no sourced screw" not in k and k.endswith("53.3")), key=lambda k: T[k]["slack_mm"])
    fa, fb = k.split(" | ")[0].split(" + ")
    parts = layout(fa, T[k]["forward_back"]) + layout(fb, T[k]["side"])
    S = json.loads((f.PKG / "data/final_stack.json").read_text(encoding="utf-8"))["one_motor"]["thigh | 25 mm drum | axis across the body | joint room 53.3"]
    y = np.array([0, 1.0, 0])
    back = np.array(S["back_of_the_can_at"])
    sign = 1.0 if back[1] < f.HJC[1] else -1.0                      # the drum end lies toward the thigh's middle
    cyl = lambda n, d, L, at: f.Part(n, "thigh", {"type": "cylinder", "diameter": d, "length": L}, at, axis=(0, 1, 0))      # noqa: E731
    drum = back + sign * 62.0 * y
    parts += [cyl("flex.can", 107.5, 43.5, back + sign * 21.75 * y), cyl("flex.plate", 113.5, 6.0, back + sign * 46.5 * y), cyl("flex.drum", 30.0, 25.0, drum),
              cyl("flex.wheel", 99.0, 25.0, np.array([f.HJC[0], drum[1], f.HJC[2]]))]
    parts.append(f.Part("hip.joint-room", "pelvis", {"type": "capsule", "radius": 53.3, "length": 0.2}, f.HJC, kind="sweep"))
    f.picture(f.Concept("best", parts), f.World(), f.PKG / "figures/best.png",
              f"The closest layout found. The two spine drives together miss by {-T[k]['slack_mm']:.1f} mm. The hip joint, its turn and side swing drives and the knee's parts are not drawn.\n"
              f"red: spine forward-back    blue: spine side bend    green: hip flexion motor and wheel ({S['slack_mm']:+.0f} mm)    grey: room at each hip joint",
              {"fe": "#c0392b", "side": "#2874a6", "hip": "#7f8c8d", "flex": "#27ae60"}, zlim=(-330, 150))


def main() -> int:
    if "picture" in sys.argv:
        picture()
        return 0
    want = [a for a in sys.argv[1:] if a in ("stack", "alone", "pair")] or ["stack", "alone", "pair"]
    rl = lambda q: [round(v, 1) if isinstance(v, float) else v for v in q]                              # noqa: E731
    with Pool(4) as pool:
        if "stack" in want:
            jobs = [("pelvis", r, a, s, "25 mm drum") for r in ROOMS for a in rf.AXES for s in (1, -1)] + \
                   [("thigh", r, "across the body", s, d) for r in ROOMS for s in (1, -1) for d in ("25 mm drum", "35.3 mm drum")]
            out = {}
            for w, r, a, d, (v, p) in pool.imap_unordered(stack, jobs):
                k = f"{w} | {d} | axis {a} | joint room {r}"
                if k not in out or v > out[k]["slack_mm"]:
                    out[k] = {"slack_mm": round(v, 2), "back_of_the_can_at": [round(float(t), 1) for t in p]}
            save("stack", {"one_motor": out})
            for k in sorted(out):
                print(f"{k:75s} {out[k]['slack_mm']:+6.2f}")
        if "alone" in want:
            out = {}
            for form, r, (v, q) in pool.imap_unordered(climb_alone, [(n, r, s) for n in FORMS for r in ROOMS for s in range(4)]):
                k = f"{form} | joint room {r}"
                if k not in out or v > out[k]["slack_mm"]:
                    out[k] = {"slack_mm": round(float(v), 1), "x_z_angle_y0_arc_motor_screw_end": rl(q)}
            save("alone", {"alone": out})
            for k in sorted(out):
                print(f"{k:90s} {out[k]['slack_mm']:+6.1f}  {out[k]['x_z_angle_y0_arc_motor_screw_end']}")
        if "pair" in want:
            n = list(FORMS)
            combos = [(n[0], n[4], r) for r in (53.3, 58.0)] + [(n[1], n[5], r) for r in (53.3, 58.0)] + [(n[1], n[3], 53.3), (n[0], n[3], 53.3)]
            out = {}
            for a, b, r, (v, qa, qb) in pool.imap_unordered(climb_pair, [(a, b, r, s) for a, b, r in combos for s in range(6)]):
                k = f"{a} + {b} | joint room {r}"
                if k not in out or v > out[k]["slack_mm"]:
                    out[k] = {"slack_mm": round(float(v), 1), "forward_back": rl(qa), "side": rl(qb)}
            save("pair", {"together": out})
            for k in sorted(out):
                print(f"{k:140s} {out[k]['slack_mm']:+6.1f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
