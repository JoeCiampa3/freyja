"""The load at the spine's twist joint (T8/9), recomputed independently of round 3's twist_design.py.

    python experiments/dg-008-spine-drive/package/scripts/twist_loads.py   -> package/data/twist_loads.json

Method. The thorax body of sim/models/freyja.xml is cut in two at the joint point. The upper piece (with the neck, head and both arms) hangs
from the lower one by six collocated joints at that point: three slides, the twist hinge on the joint axis and two hinges normal to it. MuJoCo's
inverse dynamics (sim/scripts/dynamics.py) of the cut model then returns the joint wrench directly as six rows: the force and moment the lower
piece applies to everything above. Poses, rates and payloads are record 0049's own (sim/scripts/spine_loads.py, imported). No code or number
of dg-007's twist_design.py is imported; its results are read from inputs/r3/twist_t89.json for the comparison only.

Frames. The axis is given in mesh mm (x anterior, y up, z right, the mesh posture). The thorax body frame of the model has its origin at the
cervicothoracic joint, z along the line from the thoracolumbar to the cervicothoracic joint, x anterior, y left. The map puts the mesh's
tjc -> cjc line (data/skeleton/spine_column.json) on the body's z axis and mesh -z on y.

Mass split (split "box", the headline). The model gives the thorax only a mass, a centre and an inertia. The thorax is taken as the uniform solid
parallelepiped with that same mass, centre and full inertia, cut by the plane through the joint point normal to the trunk line. It has no free
parameter; the two pieces recombine to the model's thorax exactly. The other splits are sensitivities:
  line    a linear mass density along the trunk line with the model's mass and centre height (the assumption round 3 made)
  tilted  the box cut by the plane normal to the joint axis instead (numerical, 60^3 cells)
  whole   the whole thorax above the joint;   none   no thorax mass above it
Neither whole nor none is a bound by itself: the lower thorax's weight can add to or subtract from the arms' moment.

Where the axis is carried ("carry").
  thorax  the pose is the record's; the axis turns with the thorax body. The model has no T8/9 joint, so its lumbosacral twist turns the
          thorax and the joint axis with it.
  joint   the twist of the pose is made at the T8/9 joint itself and the lumbosacral twist is zero, so the axis stays with the
          pelvis side and only the upper piece turns. This is what the built spine does. The full 38.5 deg is used, beyond the joint's 30.9.
"""
from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
REPO = HERE.parents[4]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
import dynamics  # noqa: E402
import spine_loads as sl  # noqa: E402

OUT = PKG / "data" / "twist_loads.json"
R3 = PKG / "inputs" / "r3" / "twist_t89.json"
SKELETON = REPO / "data" / "skeleton" / "spine_column.json"
SPLITS = ("box", "line", "tilted", "whole", "none")
ROWS = ("fx", "fy", "fz", "twist", "bend_a", "bend_b")   # names of the six rows; fz is along the joint axis
TINY = 1e-9                                              # kg: MuJoCo needs a mass on every moving body
WALK_SPEED = "1.4"


def read(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


# ------------------------------------------------------------------------------ frames

def mesh_to_thorax():
    """(R, cj): rows of R are the thorax body axes in mesh coordinates; cj is the thorax body origin in mesh mm."""
    j = read(SKELETON)["model_joints_xy_mm"]
    tj, cj = (np.array([*j[k], 0.0]) for k in ("tjc", "cjc"))
    z, y = unit(cj - tj), np.array([0.0, 0.0, -1.0])
    return np.stack([np.cross(y, z), y, z]), cj


def joint_in_thorax():
    """(point m, unit axis) of the T8/9 joint in the thorax body frame."""
    d = read(R3)
    R, cj = mesh_to_thorax()
    return R @ (np.array(d["axis_point_mm"]) - cj) / 1000.0, unit(R @ np.array(d["axis_dir"]))


def frame_check(stand):
    """The model's joint centres in its standing pose beside the mesh's (mm, relative to the lumbosacral joint: forward, up)."""
    m = mujoco.MjModel.from_xml_path(str(sl.MODEL_FILE))
    d = mujoco.MjData(m)
    d.qpos[:] = stand
    mujoco.mj_forward(m, d)
    model = {"ljc": d.xanchor[sl._jid(m, "lsj_fe")], "tjc": d.xanchor[sl._jid(m, "tj_fe")], "cjc": d.xpos[sl._bid(m, "thorax")]}
    mesh = read(SKELETON)["model_joints_xy_mm"]
    out = {}
    for k in ("ljc", "tjc", "cjc"):
        a = (model[k] - model["ljc"]) * 1000
        b = np.array(mesh[k]) - np.array(mesh["ljc"])
        out[k] = {"model_height_mm": model[k][2] * 1000, "mesh_height_mm": mesh[k][1], "model_forward_up_from_ljc_mm": [a[0], a[2]],
                  "mesh_forward_up_from_ljc_mm": b}
    Rt = d.xmat[sl._bid(m, "thorax")].reshape(3, 3)
    P, n = joint_in_thorax()
    nw = Rt @ n
    seg = lambda a, b: float(np.linalg.norm(np.array(mesh[a]) - np.array(mesh[b])))
    out["segment_length_mm"] = {"ljc_tjc": {"model": 1000 * np.linalg.norm(model["tjc"] - model["ljc"]), "mesh": seg("tjc", "ljc")},
                                "tjc_cjc": {"model": 1000 * np.linalg.norm(model["cjc"] - model["tjc"]), "mesh": seg("cjc", "tjc")}}
    out["axis_from_vertical_deg"] = {"mesh": np.degrees(np.arccos(unit(read(R3)["axis_dir"])[1])), "model_standing": np.degrees(np.arccos(nw[2]))}
    out["axis_from_trunk_line_deg"] = np.degrees(np.arccos(n[2]))
    out["trunk_line_from_vertical_deg"] = {"mesh": np.degrees(np.arccos(mesh_to_thorax()[0][2, 1])), "model_standing": np.degrees(np.arccos(Rt[2, 2]))}
    return out


# ------------------------------------------------------------------------------ mass split

def thorax_mass_props():
    """mass, centre and second central moment matrix C = integral of r r^T dm (kg m^2) of the model's thorax body."""
    m = mujoco.MjModel.from_xml_path(str(sl.MODEL_FILE))
    b = sl._bid(m, "thorax")
    R = np.zeros(9)
    mujoco.mju_quat2Mat(R, m.body_iquat[b])
    R = R.reshape(3, 3)
    inertia = R @ np.diag(m.body_inertia[b]) @ R.T
    return float(m.body_mass[b]), m.body_ipos[b].copy(), 0.5 * np.trace(inertia) * np.eye(3) - inertia


def split_thorax(kind, P, n):
    """((mass, centre, C) upper, (mass, centre, C) lower)."""
    M, c, C = thorax_mass_props()
    if kind == "whole":
        return (M, c, C), (0.0, c, 0 * C)
    if kind == "none":
        return (0.0, c, 0 * C), (M, c, C)
    if kind == "line":  # density a + b s along the trunk line, s from tj; the inertia the line does not hold is shared by mass
        L = float(np.linalg.norm([a - b for a, b in zip(*(read(SKELETON)["model_joints_xy_mm"][k] for k in ("cjc", "tjc")))])) / 1000
        a, b = np.linalg.solve([[L, L**2 / 2], [L**2 / 2, L**3 / 3]], [M, M * (c[2] + L)])
        mom = lambda k, lo, hi: a * (hi**(k + 1) - lo**(k + 1)) / (k + 1) + b * (hi**(k + 2) - lo**(k + 2)) / (k + 2)

        def zz(lo, hi):
            m0, m1, m2 = (mom(k, lo, hi) for k in range(3))
            return m0, m1 / m0, m2 - m1**2 / m0
        rem = C.copy()
        rem[2, 2] -= zz(0, L)[2]
        out = []
        for lo, hi in ((P[2] + L, L), (0.0, P[2] + L)):
            m0, s, v = zz(lo, hi)
            out.append((m0, np.array([c[0], c[1], s - L]), rem * m0 / M + np.diag([0, 0, v])))
        return tuple(out)
    # the uniform parallelepiped c + A u, u in [-1, 1]^3, with C = M A A^T / 3 and u3 along the trunk line's coordinate alone
    J = np.eye(3)[::-1]
    A = J @ np.linalg.cholesky(J @ (3 * C / M) @ J) @ J      # upper triangular
    if kind == "box":
        k = (P[2] - c[2]) / A[2, 2]
        if not -1 < k < 1:
            raise ValueError("the joint point is outside the box")
        out = []
        for lo, hi in ((k, 1.0), (-1.0, k)):
            m = M * (hi - lo) / 2
            out.append((m, c + A @ np.array([0, 0, (lo + hi) / 2]), m * A @ np.diag([1 / 3, 1 / 3, (hi - lo)**2 / 12]) @ A.T))
        return tuple(out)
    if kind == "tilted":
        g = (np.arange(60) + 0.5) / 30 - 1
        x = c + np.stack(np.meshgrid(g, g, g, indexing="ij"), -1).reshape(-1, 3) @ A.T
        up = (x - P) @ n > 0
        out = []
        for sel in (up, ~up):
            y, dm = x[sel], M / len(x)
            r = y - y.mean(0)
            out.append((dm * len(y), y.mean(0), dm * r.T @ r))
        return tuple(out)
    raise ValueError(kind)


# ------------------------------------------------------------------------------ the cut model

def _f(v):
    return " ".join(repr(float(x)) for x in np.atleast_1d(v))


def cut_model(kind, hands=()):
    """The model with the thorax cut at the T8/9 joint, with the payload at the named hands."""
    P, n = joint_in_thorax()
    e = unit(np.cross([0.0, 1.0, 0.0], n))
    axes = (e, np.cross(n, e), n)                        # x forward, y left, z the joint axis
    tree = ET.parse(sl.MODEL_FILE)
    th = next(b for b in tree.iter("body") if b.get("name") == "thorax")
    up = ET.Element("body", name="thorax_upper", pos="0 0 0")
    for child in list(th):
        if child.tag == "body":
            th.remove(child)
            up.append(child)
    for g in list(th.findall("geom")):
        th.remove(g)                                     # massless pictures
    for body, (m, c, C) in zip((up, th), split_thorax(kind, P, n)):
        old = body.find("inertial")
        if old is not None:
            body.remove(old)
        inertia = np.trace(C) * np.eye(3) - C
        if m < TINY:
            m, inertia = TINY, TINY * np.eye(3)
        full = [inertia[i, j] for i, j in ((0, 0), (1, 1), (2, 2), (0, 1), (0, 2), (1, 2))]
        body.insert(0, ET.Element("inertial", pos=_f(c), mass=repr(float(m)), fullinertia=_f(full)))
    for i, (name, kind_j, ax) in enumerate((("fx", "slide", axes[0]), ("fy", "slide", axes[1]), ("fz", "slide", axes[2]),
                                            ("twist", "hinge", axes[2]), ("bend_a", "hinge", axes[0]), ("bend_b", "hinge", axes[1]))):
        up.insert(1 + i, ET.Element("joint", name="t89_" + name, type=kind_j, pos=_f(P), axis=_f(ax)))
    th.append(up)
    m = mujoco.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    for h in hands:
        m.body_mass[sl._bid(m, h)] += sl.PAYLOAD_KG
    return m


class Cut:
    """A cut model with the index maps from the record's model."""

    def __init__(self, base, kind, hands):
        self.m = cut_model(kind, hands)
        qa, qb, va, vb = [], [], [], []
        for j in range(base.njnt):
            k = sl._jid(self.m, mujoco.mj_id2name(base, mujoco.mjtObj.mjOBJ_JOINT, j)) if j else 0
            nq, nv = (7, 6) if base.jnt_type[j] == mujoco.mjtJoint.mjJNT_FREE else (1, 1)
            qa += range(base.jnt_qposadr[j], base.jnt_qposadr[j] + nq)
            qb += range(self.m.jnt_qposadr[k], self.m.jnt_qposadr[k] + nq)
            va += range(base.jnt_dofadr[j], base.jnt_dofadr[j] + nv)
            vb += range(self.m.jnt_dofadr[k], self.m.jnt_dofadr[k] + nv)
        self.qa, self.qb, self.va, self.vb = qa, qb, va, vb
        self.t89 = [sl._adr(self.m, "t89_" + r) for r in ROWS]
        self.ax = sl._adr(self.m, "lsj_ax")

    def wrench(self, q, qd, qdd, carry="thorax"):
        Q, V, A = np.zeros(self.m.nq), np.zeros(self.m.nv), np.zeros(self.m.nv)
        Q[self.qb], V[self.vb], A[self.vb] = q[self.qa], qd[self.va], qdd[self.va]
        if carry == "joint":
            (a, b), (c, d) = self.ax, self.t89[3]
            Q[c], V[d], A[d] = Q[a], V[b], A[b]
            Q[a] = V[b] = A[b] = 0.0
        f = dynamics.inverse_frame(self.m, Q, V, A)
        r = [f[v] for _, v in self.t89]
        tj = [f[sl._adr(self.m, j)[1]] for j in ("tj_fe", "tj_lat", "tj_ax")]
        lsj = [f[sl._adr(self.m, j)[1]] for j in sl.SPINE]
        return {"twist_nm": r[3], "bend_nm": float(np.hypot(r[4], r[5])), "axial_n": r[2], "shear_n": float(np.hypot(r[0], r[1])),
                "tj_nm": tj, "lsj_nm": lsj}


HANDS = {"hang": (), "reach": sl.HANDS, "side": ("hand_right",)}


# ------------------------------------------------------------------------------ cases

def hold_cases(arts):
    for arms in sl.ARMS:
        L, A = arts[arms].lim["L"], arts[arms].lim["A"]
        for th in sl.THETA_DEG:
            for lat in (-L, 0.0, L):
                for ax in (-A, 0.0, A):
                    yield ({"theta_deg": th, "lat_deg": sl._r(lat, 2), "ax_deg": sl._r(ax, 2), "arms": arms}, arts[arms].frame(th, lat, ax, arms))


def move_cases(arts, step=1):
    tau = np.linspace(0.0, 1.0, sl.MOVE_FRAMES)
    s, ds, dds = sl.minimum_jerk(tau)
    for sp in sl.SPEEDS:
        art, T = arts[sp["arms"]], sp["duration_s"]
        for name, a, b in sl.MOVES:
            for label, p, q in ((name, a, b), (name + " (return)", b, a)):
                p, q = np.array(art.resolve(p)), np.array(art.resolve(q))
                for k in range(0, sl.MOVE_FRAMES, step):
                    yield ({"move": label, "speed": sp["name"], "arms": sp["arms"], "t_s": float(tau[k] * T)},
                           art.frame(*(p + s[k] * (q - p)), sp["arms"], *((q - p) * ds[k] / T), *((q - p) * dds[k] / T**2)))


def single_axis(case):
    return sum(case[k] != 0 for k in ("theta_deg", "lat_deg", "ax_deg")) <= 1


def run(cuts, cases, carry, dof):
    out = []
    for case, (q, qd, qdd) in cases:
        w = cuts[case["arms"]].wrench(q, qd, qdd, carry)
        out.append({"case": case, "speed_rad_s": float(qd[dof]), **w})
    return out


def peak(rows, key="twist_nm"):
    r = max(rows, key=lambda x: abs(x[key]) if not isinstance(key, tuple) else abs(x[key[0]][key[1]]))
    return {"twist_nm": r["twist_nm"], "bend_nm": r["bend_nm"], "axial_n": r["axial_n"], "shear_n": r["shear_n"],
            "tj_ax_nm": r["tj_nm"][2], "speed_rad_s": r["speed_rad_s"], "case": r["case"]}


def reproduction(holds, moves):
    """Largest absolute difference (N m) from sim/benchmarks/spine_articulation.json, tj and lsj rows."""
    ref = read(sl.ARTICULATION_FILE)
    by = {tuple(c[k] for k in ("theta_deg", "lat_deg", "ax_deg", "arms")): c["torque_nm"] for c in ref["static"]["cases"]}
    names = [(k, i, f"{p}_{a}") for k, p in (("tj_nm", "tj"), ("lsj_nm", "lsj")) for i, a in enumerate(("fe", "lat", "ax"))]
    d = {j: 0.0 for _, _, j in names}
    for r in holds:
        t = by[tuple(r["case"][k] for k in ("theta_deg", "lat_deg", "ax_deg", "arms"))]
        for k, i, j in names:
            d[j] = max(d[j], abs(r[k][i] - t[j]))
    out = {"holds": len(holds), "max_abs_diff_nm": max(d.values()), "by_joint_nm": d}
    if moves:
        pk = {}
        for r in moves:
            p = pk.setdefault((r["case"]["move"], r["case"]["speed"]), {j: 0.0 for j in d})
            for k, i, j in names:
                p[j] = max(p[j], abs(r[k][i]))
        out["moves"] = len(pk)
        out["moves_peak_max_abs_diff_nm"] = max(abs(pk[(m["move"], m["speed"])][j] - m["peak_torque_nm"][j]) for m in ref["moves"]["rows"] for j in d)
    return out


def walking(holds):
    """The bound: |M . n| <= |n_y| |tj_fe| + |n_x| |tj_lat| + |n_z| |tj_ax|, with each row's own peak (they need not coincide). It is for the
    moment about the line through T12/L1 parallel to the joint axis. The step to the T8/9 point is not in the gait file; it is measured on the holds."""
    P, n = joint_in_thorax()
    c = np.abs(n)[[1, 0, 2]]
    table = read(sl.GAIT_SIGNED_FILE)["table"][WALK_SPEED]
    per = {}
    for v, row in table.items():
        t = {s: np.array([row[j]["abs_peak_nm"][s] for j in ("tj_fe", "tj_lat", "tj_ax")]) for s in ("p95", "max")}
        per[v] = {s: {"bound_nm": float(c @ t[s]), "terms_fe_lat_ax_nm": c * t[s], "tj_ax_alone_nm": t[s][2]} for s in t}
    L = -mujoco.MjModel.from_xml_path(str(sl.MODEL_FILE)).jnt_pos[sl._jid(mujoco.MjModel.from_xml_path(str(sl.MODEL_FILE)), "tj_ax")][2]
    r = P - np.array([0, 0, -L])
    step = [abs(h["twist_nm"] - float(n[[1, 0, 2]] @ np.array(h["tj_nm"]))) for h in holds]
    k = int(np.argmax(step))
    return {"kind": "bound, not a computation: the gait arrays are not in the repo", "speed_mps": float(WALK_SPEED), "variants": per,
            "worst_p95_nm": max(p["p95"]["bound_nm"] for p in per.values()), "worst_max_nm": max(p["max"]["bound_nm"] for p in per.values()),
            "axis_shares_fe_lat_ax": c, "not_included": "the moment of the lower thorax and the step from T12/L1 to T8/9",
            "distance_between_the_parallel_lines_mm": 1000 * float(np.linalg.norm(np.cross(r, n))),
            "step_on_holds_max_nm": step[k], "step_on_holds_case": holds[k]["case"]}


def rounded(x):
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [rounded(v) for v in x]
    if isinstance(x, (bool, str, int)) or x is None:
        return x
    x = float(x)
    return float(f"{x:.3g}") + 0.0 if abs(x) < 1e-3 else round(x, 4) + 0.0


def summary(holds, moves):
    out = {"holds_single_axis": peak([r for r in holds if single_axis(r["case"])]), "holds_all": peak(holds)}
    if moves:
        out["moves"] = peak(moves)
    return out


def main():
    arts = sl._articulators()
    dof = sl._adr(arts["hang"].model, "lsj_ax")[1]
    H, V = list(hold_cases(arts)), list(move_cases(arts))
    P, n = joint_in_thorax()
    res, splits = {}, {}
    for kind in SPLITS:
        cuts = {a: Cut(arts[a].model, kind, HANDS[a]) for a in sl.ARMS}
        (mu, cu, _), _ = split_thorax(kind, P, n)
        splits[kind] = {"thorax_mass_above_kg": mu, "its_centre_from_joint_m_forward_left_up": (cu - P) if mu else None}
        for carry in ("thorax", "joint"):
            res[kind, carry] = (run(cuts, H, carry, dof), run(cuts, V, carry, dof))
    holds, moves = res["box", "thorax"]
    jh, jm = res["box", "joint"]

    # motion: the twisting frames only (the model's lsj_ax speed stands for the joint)
    def motion(rows):
        top = max(abs(r["speed_rad_s"]) for r in rows)
        fast = [r for r in rows if abs(r["speed_rad_s"]) > top - 1e-9]
        turning = [r for r in rows if "twist" in r["case"]["move"]]
        power = max(rows, key=lambda r: abs(r["twist_nm"] * r["speed_rad_s"]))
        per = {}
        for sp in sl.SPEEDS:
            t = [r for r in turning if r["case"]["speed"] == sp["name"]]
            v = max(abs(r["speed_rad_s"]) for r in t)
            per[sp["name"]] = {"peak_speed_rad_s": v, "largest_twist_at_peak_speed_nm": max(abs(r["twist_nm"]) for r in t if abs(r["speed_rad_s"]) > v - 1e-9),
                               "peak_twist": peak(t), "peak_power_w": max(abs(r["twist_nm"] * r["speed_rad_s"]) for r in t)}
        return {"peak_speed_rad_s": top, "at_peak_speed": peak(fast), "speed_at_peak_torque_rad_s": peak(rows)["speed_rad_s"],
                "peak_power_w": abs(power["twist_nm"] * power["speed_rad_s"]), "at_peak_power": peak([power]), "twisting_moves": per}

    r3 = read(R3)["loads_unfactored"]
    line_h, line_m = res["line", "thorax"]
    everything = holds + moves
    head = max(abs(peak(holds)["twist_nm"]), abs(peak(moves)["twist_nm"]))
    out = {
        "generated_by": "package/scripts/twist_loads.py",
        "units": "N m, N, rad/s, W; unfactored. Twist: moment of the lower piece on the upper about the joint axis (up). Bend: resultant normal to it. "
                 "Axial: + is compression. Shear: resultant",
        "headline": {"twist_nm": head, "single_axis_hold_nm": abs(peak([r for r in holds if single_axis(r["case"])])["twist_nm"]),
                     "all_holds_nm": abs(peak(holds)["twist_nm"]), "moves_nm": abs(peak(moves)["twist_nm"]), "split": "box", "carry": "thorax",
                     "r3_twist_nm": r3["twist_nm"], "difference_nm": head - r3["twist_nm"]},
        "joint": {"point_in_thorax_m": P, "axis_in_thorax": n},
        "frame_check": frame_check(arts["hang"].stand),
        "splits": splits,
        "peaks": {k: {c: summary(*res[k, c]) for c in ("thorax", "joint")} for k in SPLITS},
        "largest_bend": {"holds": peak(holds, "bend_nm"), "moves": peak(moves, "bend_nm")},
        "motion": {"thorax": motion(moves), "joint": motion(jm)},
        "trunk_axis_at_t12_l1": {
            "tj_ax": {"holds_single_axis": peak([r for r in holds if single_axis(r["case"])], ("tj_nm", 2)), "holds_all": peak(holds, ("tj_nm", 2)),
                      "moves": peak(moves, ("tj_nm", 2))},
            "lsj_ax_peak_nm": {"holds_single_axis": max(abs(r["lsj_nm"][2]) for r in holds if single_axis(r["case"])),
                               "holds_all": max(abs(r["lsj_nm"][2]) for r in holds), "moves": max(abs(r["lsj_nm"][2]) for r in moves)}},
        "ratio_to_tj_ax_all_cases": head / max(abs(r["tj_nm"][2]) for r in everything),
        "reproduction": reproduction(holds, moves),
        "walking": walking(holds),
        "difference_from_r3_nm": {
            "r3": r3["twist_nm"],
            "line_split_same_cases_as_r3": max(abs(peak(line_h)["twist_nm"]), abs(peak(line_m)["twist_nm"])),
            "mass_split_box_minus_line": head - max(abs(peak(line_h)["twist_nm"]), abs(peak(line_m)["twist_nm"])),
            "axis_carried_by_pelvis_side": max(abs(peak(jh)["twist_nm"]), abs(peak(jm)["twist_nm"])) - head,
            "single_axis_holds_only": abs(peak([r for r in holds if single_axis(r["case"])])["twist_nm"]) - head,
            "single_axis_holds_and_moves": max(abs(peak([r for r in holds if single_axis(r["case"])])["twist_nm"]), abs(peak(moves)["twist_nm"])) - head},
    }
    OUT.write_text(json.dumps(rounded(out), indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    print(json.dumps(rounded(main()["headline"]), indent=1))
