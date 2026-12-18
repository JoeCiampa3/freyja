"""The hips in the spine model (memo 130d, Joe's ask of 2026-12-18). Memo 130 to 130c pinned the pelvis, so the spine took the whole bend. In
a real forward bend the pelvis tips forward over the femurs for a large part of it (the lumbopelvic rhythm). Three settings:

  off     the pelvis fixed: memo 130 to 130c's table, unchanged (the default).
  rhythm  a total trunk flexion T against the thighs (pelvis plus spine) is split by a sourced lumbopelvic rhythm into a hip flexion H(T) and
          a spine total T - H. Human and machine take the same H; each spine takes the rest (the machine's capped at its reach, as before),
          so the spine difference stays visible on its own.
  chest   as rhythm, but the machine's pelvis takes an extra hip flexion dH, the one that turns its thorax onto the human's (what the robot's
          controller would do). dH and the chest position left over are reported.

Rules [design, fixed before any result, memo 130d]:
  The hip axis: the line through both hip joint centres, the workbench's `hjc` (the model's hip joint, zp_hjc, carried into the sculpt
  posture by the stance's pelvis tilt: `hip_axis` checks it), along z. A hip flexion H turns the pelvis and everything on it about that
  line by H, about -z (the levels' flexion sense: the trunk goes forward); the thighs and everything below stay. Forward and back bends
  only: with a side bend or a twist in the pose the hip is 0 (the pane says so).
  The skin at the hip: spine_skin.json's pelvis weight carries MakeHuman's pelvis and leg bones together (skin.py's spine rule 1). It is
  split again by those bones' own weights, the memo-127 body skin's: per vertex the fraction f = pelvis body / (pelvis + thigh, shank,
  foot and toe bodies) of the raw weights (skin.body_weights on skin_map.yaml) rides the pelvis, the rest the fixed legs. No new weight.
  f is written to 6 places and used as written.
  The rhythm (data/skeleton/inputs/lumbopelvic_rhythm.yaml): forward, Esola 1996's lumbar-to-hip ratios per 30 deg built up interval by
  interval (hip = interval / (1 + ratio)), the last held past 90 deg; backward, Tojima 2016's quadratic of lumbar on hip extension, solved
  for the hip, linear from zero below 1 deg of hip, extended past 17.1 deg. A source's lumbar angle stands for the whole T1-S1 spine.
  A hold (round 3's hang lean 30 ...) with the hips on takes its own lean as the total trunk flexion (round 2's pose_fraction inverted);
  with the hips off it is the spine total memo 130 used (its fraction of the V1 forward range).
  The chest: the sagittal (x, y) least-squares turn of the machine's thorax skin onto the human's (the 1173 vertices whose largest body
  weight is the thorax's, memo 130c), closed form. A rigid turn about z would change it by the turn alone, but the thorax vertices that
  carry some pelvis weight follow the hip only by f, so one step leaves up to 0.0004 deg (measured): dH is stepped until a step is below
  1e-6 deg, at most 8 steps (a convergence stop, chosen before the rerun). The chest offset is the distance between the two thorax
  centroids after it.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from . import spine_model as sm

INPUTS = "data/skeleton/inputs/lumbopelvic_rhythm.yaml"
PARAMS = "cad/workbench/params.json"
SETTINGS = ("off", "rhythm", "chest")
DEFAULT = "off"
LABELS = {"off": "Off: the pelvis fixed (memo 130 to 130c)", "rhythm": "Human rhythm: the hip takes its sourced share, the same for both",
          "chest": "Machine matches the chest: the rhythm, plus an extra hip flexion on the machine that turns its thorax onto the human's"}
POSES = ["hang lean 30", "hang lean 60", "forward 20", "forward 40", "forward 60", "extension 15"]
LEGS = "legs"
LEG_BODIES = ("thigh", "shank", "foot", "toe")
ROUND_F = 6


def load_inputs(root=sm.REPO) -> dict:
    import yaml
    return yaml.safe_load((Path(root) / INPUTS).read_text(encoding="utf-8"))


# ------------------------------------------------------------------------------------------------------------------------- the rhythm

class Rhythm:
    """hip(T): the hip flexion (deg, + forward) for a total trunk flexion T against the thighs."""

    def __init__(self, inputs: dict):
        f, b = inputs["forward"], inputs["backward"]
        step = float(f["interval_deg"]["value"])
        self.ratios = [float(r) for r in f["lumbar_to_hip_ratios"]["value"]]
        self.knots_T = [step * i for i in range(len(self.ratios) + 1)]
        H = [0.0]
        for r in self.ratios:
            H.append(H[-1] + step / (1.0 + r))
        self.knots_H = H
        self.beyond = 1.0 / (1.0 + self.ratios[-1])
        self.a, self.b, self.c = (float(x) for x in b["quadratic_lumbar_on_hip"]["value"])
        self.x0 = float(b["fit_from_hip_deg"]["value"])
        self.x1 = float(b["fit_to_hip_deg"]["value"])

    def _ext(self, x: float) -> float:
        """Trunk extension at hip extension x on the fit (x + lumbar)."""
        return x + self.a * x * x + self.b * x + self.c

    def hip(self, T: float) -> float:
        T = float(T)
        if T >= 0.0:
            if T <= self.knots_T[-1]:
                return float(np.interp(T, self.knots_T, self.knots_H))
            return self.knots_H[-1] + (T - self.knots_T[-1]) * self.beyond
        e, e0 = -T, self._ext(self.x0)
        if e <= e0:
            return -e * self.x0 / e0
        p = 1.0 + self.b
        return -(-p + math.sqrt(p * p - 4.0 * self.a * (self.c - e))) / (2.0 * self.a)

    def extrapolated(self, T: float) -> bool:
        """Past what the source measured: forward past its last interval, backward past its largest hip extension."""
        return T > self.knots_T[-1] + 1e-12 or T < -self._ext(self.x1) - 1e-12

    def doc(self) -> dict:
        """The rhythm as the file and the page carry it (hip_from_doc reads it)."""
        return {"forward": {"knots_trunk_deg": self.knots_T, "knots_hip_deg": self.knots_H, "beyond_slope": self.beyond,
                            "ratios": self.ratios, "rule": "hip = interval / (1 + lumbar-to-hip ratio), built up per interval; past the "
                                                          "last knot the last ratio is held [design]",
                            "source": "Esola 1996 (Spine 21:71), abstract: 1.9, 0.9, 0.4 for 0-30, 30-60, 60-90 deg"},
                "backward": {"quadratic_lumbar_on_hip": [self.a, self.b, self.c], "fit_from_hip_deg": self.x0, "fit_to_hip_deg": self.x1,
                             "rule": "trunk extension = x + a x^2 + b x + c at hip extension x, solved for x; below the fit's first point "
                                     "linear from zero; past its last extended [design]",
                             "source": "Tojima 2016 (J Hum Kinet 50:53), the backward phase's quadratic fit"},
                "measured_to_deg": {"forward": self.knots_T[-1], "backward": -self._ext(self.x1)}}


def hip_from_doc(d: dict, T: float) -> float:
    """hip(T) from the rhythm as the file carries it (the page's own rule, line for line)."""
    T = float(T)
    if T >= 0.0:
        kT, kH = d["forward"]["knots_trunk_deg"], d["forward"]["knots_hip_deg"]
        if T <= kT[-1]:
            return float(np.interp(T, kT, kH))
        return kH[-1] + (T - kT[-1]) * d["forward"]["beyond_slope"]
    a, b, c = d["backward"]["quadratic_lumbar_on_hip"]
    x0 = d["backward"]["fit_from_hip_deg"]
    e, e0 = -T, x0 + a * x0 * x0 + b * x0 + c
    if e <= e0:
        return -e * x0 / e0
    p = 1.0 + b
    return -(-p + math.sqrt(p * p - 4.0 * a * (c - e))) / (2.0 * a)


def lean_of_hold(frac: float, root=sm.REPO) -> float:
    """The trunk lean a round 3 hold stands for: round 2's pose_fraction (column.py) inverted."""
    S, B, L2, ml = sm.r3_import(root)
    import column as C   # noqa: E402  (round 2's, on the path r3_import sets)
    per = C.pose_fraction(1.0)
    return float(frac) / per


# ------------------------------------------------------------------------------------------------------------------------- the axis

def hip_axis(root=sm.REPO) -> dict:
    """The line through both hip joint centres in the spine model's frame (the sculpt posture): the workbench's hjc, along z. `check`: the
    same joint in the model's zero pose (zp_hjc) is the same distance from the lumbosacral joint, turned by the stance's pelvis tilt."""
    p = {q["name"]: q["value"] for q in json.loads((Path(root) / PARAMS).read_text(encoding="utf-8"))["parameters"]}
    h = np.array([p["hjc_x"], p["hjc_y"]])
    lj = np.array([p["ljc_x"], p["ljc_y"]])
    hz = np.array([p["zp_hjc_x"], p["zp_hjc_y"]])
    lz = np.array([p["zp_ljc_x"], p["zp_ljc_y"]])
    ang = lambda v: math.degrees(math.atan2(v[0], -v[1]))     # noqa: E731  (forward of straight down)
    return {"point_mm": [float(p["hjc_x"]), float(p["hjc_y"]), 0.0], "direction": [0.0, 0.0, 1.0],
            "hips_mm": {"right": [float(p["hjc_x"]), float(p["hjc_y"]), float(p["hjc_z"])],
                        "left": [float(p["hjc_x"]), float(p["hjc_y"]), -float(p["hjc_z"])]},
            "source": f"{PARAMS} hjc (the model's hip joint in the mesh posture, from the leg registration); zp_hjc is the same joint at q = 0",
            "check": {"ljc_to_hjc_mm": {"sculpt": float(np.linalg.norm(h - lj)), "zero_pose": float(np.linalg.norm(hz - lz))},
                      "pelvis_turn_deg": ang(hz - lz) - ang(h - lj), "stand_pelvis_tilt_deg": float(p["stand_pelvis_tilt"]),
                      "zp_hjc_mm": [float(p["zp_hjc_x"]), float(p["zp_hjc_y"]), float(p["zp_hjc_z"])]}}


def hip_turn(axis: dict, H: float) -> np.ndarray:
    """4x4: hip flexion H (deg) about the hip axis, the trunk forward (about -direction, the levels' flexion sense)."""
    return sm.about(axis["point_mm"], sm.rot(-np.asarray(axis["direction"], float), H))


def with_hips(X: dict, Xh: np.ndarray) -> dict:
    """Every bone of the pelvis-fixed chain carried by the hip turn Xh; the legs (LEGS) stay."""
    out = {k: Xh @ v for k, v in X.items()}
    out[LEGS] = np.eye(4)
    return out


# ------------------------------------------------------------------------------------------------------------------------- the skin

def pelvis_fraction(W: np.ndarray, bodies: list) -> np.ndarray:
    """Per vertex, the pelvis body's share of the pelvis and leg bodies' raw weights (1 where they have none), to ROUND_F places."""
    pel = W[:, [n == "pelvis" for n in bodies]].sum(1)
    legs = W[:, [str(n).startswith(LEG_BODIES) for n in bodies]].sum(1)
    tot = pel + legs
    f = np.where(tot > 0, pel / np.where(tot > 0, tot, 1.0), 1.0)
    return np.round(f, ROUND_F) + 0.0


def hip_skin(index: np.ndarray, weight: np.ndarray, bones: list, f: np.ndarray):
    """(index, weight, bones) with one more column: each vertex's pelvis weight w becomes w f on the pelvis and w (1 - f) on the legs."""
    pel = bones.index(sm.BASE)
    on = index == pel
    wp = np.where(on, weight, 0.0).sum(1)
    w2 = np.where(on, weight * f[:, None], weight)
    i2 = np.hstack([index, np.full((len(index), 1), len(bones))])
    w2 = np.hstack([w2, (wp * (1.0 - f))[:, None]])
    return i2, w2, list(bones) + [LEGS]


# ------------------------------------------------------------------------------------------------------------------------- the chest

CHEST_STOP_DEG = 1e-6  # [design] the chest setting's extra hip is stepped until a step is below this (a convergence stop, not a fit)
CHEST_STEPS = 8        # [design] and at most this many steps


def chest_turn(Vm: np.ndarray, Vh: np.ndarray, thorax: np.ndarray) -> float:
    """The extra hip flexion (deg) that turns the machine's thorax onto the human's in the sagittal plane: minus the least-squares 2D
    rotation (counter-clockwise in x, y) of the machine's centred thorax points onto the human's."""
    m = Vm[thorax][:, :2] - Vm[thorax][:, :2].mean(0)
    h = Vh[thorax][:, :2] - Vh[thorax][:, :2].mean(0)
    phi = math.atan2(float((m[:, 0] * h[:, 1] - m[:, 1] * h[:, 0]).sum()), float((m * h).sum()))
    return -math.degrees(phi)


def chest_numbers(Vm: np.ndarray, Vh: np.ndarray, thorax: np.ndarray) -> dict:
    d = Vh[thorax].mean(0) - Vm[thorax].mean(0)
    return {"turn_deg": chest_turn(Vm, Vh, thorax), "offset_mm": float(np.linalg.norm(d)), "offset_vector_mm": [float(c) for c in d]}


# ------------------------------------------------------------------------------------------------------------------------- the table

def holds_lean(m: dict, all_poses: list, root=sm.REPO) -> dict:
    """{hold: its lean, deg}: each round 3 hold's fraction of the V1 forward range (as memo 130 posed it) back to round 2's lean."""
    flex = m["machine"]["stop_sums_deg"]["flex"]
    return {p["name"]: lean_of_hold(p["total"]["fe"] / flex, root) for p in all_poses if p.get("loads")}


class Hipped:
    """The scene's skin with the hip split, the rhythm and the axis, once."""

    def __init__(self, scene, root=sm.REPO):
        self.scene, self.root = scene, Path(root)
        self.rhythm = Rhythm(load_inputs(root))
        self.axis = hip_axis(root)
        self.f = pelvis_fraction(scene.W, scene.bodies)
        self.index, self.weight, self.bones = hip_skin(scene.index, scene.weight, scene.bones, self.f)
        self.thorax = scene.trunk.thorax

    def skin(self, X: dict, H: float) -> np.ndarray:
        Xh = with_hips(X, hip_turn(self.axis, H))
        return self.scene.sk.spine_lbs(self.scene.rest, self.index, self.weight, [Xh[b] for b in self.bones])

    def trunk_and_hip(self, pose: dict, setting: str, lean: dict) -> tuple:
        """(T, H): the total trunk flexion and the hip's share of it, for a pose under a setting."""
        if setting == "off":
            return float(pose["total"].get("fe", 0.0)), 0.0
        T = lean[pose["name"]] if pose.get("loads") else float(pose["total"].get("fe", 0.0))
        if pose["total"].get("lb", 0.0) or pose["total"].get("ar", 0.0):
            return T, 0.0                                   # forward and back bends only
        return T, self.rhythm.hip(T)

    def row(self, pose: dict, setting: str, lean: dict) -> dict:
        from . import spine_diff as sd
        from . import spine_machine as smc
        sc, m = self.scene, self.scene.model
        T, H = self.trunk_and_hip(pose, setting, lean)
        S = T - H
        total = {"fe": S}
        human = {"spine_total_deg": S, "refused": None}
        try:
            Xs = sm.pose_human(m, total)[1]
        except sm.RangeRefused as e:
            human["refused"] = str(e)
            Xs = sd.compared_human(m, total)
        Vh = self.skin(Xs, H)
        hout = sc.trunk.outlines(Vh)
        bodies, off = {}, None
        for k in smc.SETS:
            ang, info = smc.machine_angles(m, total, pose.get("loads"), self.root, k)
            off = ang if k == smc.DEFAULT_SET else off
            bodies[k] = self.body(ang, info, H, setting, Vh, hout)
        bodies["ideal"] = self.body(sd.ideal_angles(m, off), None, H, setting, Vh, hout)
        return {"trunk_deg": T, "hip_deg": H, "rhythm_extrapolated": bool(setting != "off" and self.rhythm.extrapolated(T)), "human": human,
                "bodies": bodies}

    def body(self, ang: dict, info, H: float, setting: str, Vh: np.ndarray, hout: dict) -> dict:
        from . import spine_diff as sd
        from . import spine_shape as shp
        sc, m = self.scene, self.scene.model
        Xs = sm.pose_machine(m, ang)
        extra, Vm = 0.0, self.skin(Xs, H)
        if setting == "chest":  # thorax vertices with some pelvis weight follow the hip only in part: step until the turn stops changing
            for _ in range(CHEST_STEPS):
                step = chest_turn(Vm, Vh, self.thorax)
                extra += step
                Vm = self.skin(Xs, H + extra)
                if abs(step) < CHEST_STOP_DEG:
                    break
        mine = sc.trunk.outlines(Vm)
        return {"hip_deg": H + extra, "extra_hip_deg": extra, "spine_total_deg": sum(ang[L]["fe"] for L in sm.LEVELS),
                "reachable": None if info is None else info["fe"]["reachable"],
                "reach_limit_deg": None if info is None else info["fe"]["reach_deg"],
                "chest": chest_numbers(Vm, Vh, self.thorax), "skin": sd.displacement(Vm, Vh, sc.masks),
                "surface": sc.trunk.surface(Vm, Vh), "silhouette": {v: shp.silhouette_gap(mine[v], hout[v]) for v in shp.VIEWS}}


def section(scene, all_poses: list, root=sm.REPO) -> dict:
    """spine_diff.json's `hips` (spine-diff/4): the rules, the axis, the rhythm, the skin split, and per pose of POSES and per setting the hip,
    each body's spine total, and the vertex, surface and silhouette numbers of every spring set and the ideal machine against the human."""
    hp = Hipped(scene, root)
    lean = holds_lean(scene.model, all_poses, root)
    by = {p["name"]: p for p in all_poses}
    base = np.zeros(len(hp.f), bool)
    pel = scene.bones.index(sm.BASE)
    base[np.flatnonzero(((scene.index == pel) & (scene.weight > 0)).any(1))] = True
    keep = np.flatnonzero(base & (hp.f > 0))
    rows = [{"name": n, "loads": by[n].get("loads") is not None,
             "settings": {s: hp.row(by[n], s, lean) for s in SETTINGS}} for n in POSES]
    return {"what": "the pelvis turned about the hip axis, the thighs fixed: memo 130d, Joe's ask of 2026-12-18. Per pose and setting: the total "
                    "trunk flexion against the thighs, the hip's share, the human's spine total and, for every spring set and the ideal "
                    "machine, its hip (the chest setting's extra included), its spine total, the vertex metric, the surface distance and the "
                    "silhouettes against the human (memo 130 and 130c's measures), and its chest (the sagittal turn that would put its "
                    "thorax on the human's, and the thorax centroids' distance)",
            "rules": __doc__.split("Rules ")[1].strip(),
            "settings": {"order": list(SETTINGS), "default": DEFAULT, "labels": LABELS},
            "axis": hp.axis, "rhythm": dict(hp.rhythm.doc(), inputs=INPUTS), "holds_lean_deg": lean,
            "skin": {"rule": "spine_skin.json's pelvis weight w becomes w f on the pelvis and w (1 - f) on the fixed legs; f is the pelvis body's "
                             "share of the pelvis and leg bodies' raw MakeHuman weights (the memo-127 body skin's map); listed where w > 0 "
                             "and f > 0, else 0",
                     "pelvis_fraction": {"vertices": keep.tolist(), "fraction": hp.f[keep].tolist()},
                     "thorax_vertices": np.flatnonzero(hp.thorax).tolist()},
            "poses": rows}
