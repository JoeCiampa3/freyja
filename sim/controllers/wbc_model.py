"""
wbc_model: the whole-body controller's private view of the robot (sim/controllers/wbc.py). A copy of the derived model the
harness hands to reset(), its own MjData, and the kinematic and dynamic quantities the QP needs at one state: the joint-space
mass matrix, the bias forces, the whole-body centre of mass and its Jacobian, and point and body Jacobians with their time
derivatives. Nothing here reads a file or knows a gate; it imports only numpy and mujoco.

Conventions: world frame z up, x forward at the start; every Jacobian is (rows, nv) and maps qvel to a world-frame velocity.
"""
from __future__ import annotations

import numpy as np

SIDES = ("right", "left")


def centroidal_angular_momentum(mj, model, data, body) -> np.ndarray:
    """The angular momentum (3,), kg m^2 / s, world axes, of `body` and everything below it in the tree about that subtree's own
    centre of mass (M3 pass 5), at the state in `data`: its positions and velocities as mj_kinematics, mj_comPos and mj_comVel
    leave them (Robot.update)."""
    mj.mj_subtreeVel(model, data)
    return data.subtree_angmom[body].copy()


class Robot:
    """The model and one state. update(qpos, qvel) recomputes everything the controller reads; the rest are queries on it."""

    def __init__(self, model, actuated):
        import mujoco as mj
        self.mj, self.m = mj, model
        self.d = mj.MjData(model)
        self.nv, self.nq = model.nv, model.nq
        name = lambda kind, i: mj.mj_id2name(model, kind, i)  # noqa: E731
        self.body = {name(mj.mjtObj.mjOBJ_BODY, b): b for b in range(model.nbody)}
        hinge = {name(mj.mjtObj.mjOBJ_JOINT, j): j for j in range(model.njnt) if model.jnt_type[j] == mj.mjtJoint.mjJNT_HINGE}
        self.actuated = list(actuated)
        missing = [n for n in self.actuated if n not in hinge]
        if missing:
            raise ValueError(f"wbc: the model has no hinges {missing}")
        self.act_dofs = np.array([model.jnt_dofadr[hinge[n]] for n in self.actuated], dtype=int)
        self.act_qadr = np.array([model.jnt_qposadr[hinge[n]] for n in self.actuated], dtype=int)
        # each actuated joint's range (lower, upper), rad; (-inf, inf) for an unlimited one
        self.act_range = np.array([model.jnt_range[hinge[n]] if model.jnt_limited[hinge[n]] else (-np.inf, np.inf) for n in self.actuated],
                                  dtype=float)
        self.hinge_dofs = np.array([model.jnt_dofadr[j] for j in hinge.values()], dtype=int)
        self.hinge_qadr = np.array([model.jnt_qposadr[j] for j in hinge.values()], dtype=int)
        self.hinge_names = list(hinge)
        self.passive_dofs = np.array(sorted(set(self.hinge_dofs) - set(self.act_dofs)), dtype=int)
        self.mass = float(model.body_mass.sum())
        self.g = float(-model.opt.gravity[2])
        self.root = self.body["pelvis"]
        self.sole = {s: self._sole_geom(f"foot_{s}") for s in SIDES}
        self.foot = {s: self.body[f"foot_{s}"] for s in SIDES}
        # the passive toes (M2 session 2: a foot rolling on its ball stands on its toe box)
        self.toe = {s: self.body[f"toe_{s}"] for s in SIDES}
        self.toe_sole = {s: self._sole_geom(f"toe_{s}") for s in SIDES}
        self.M = np.zeros((self.nv, self.nv))
        self.h = np.zeros(self.nv)
        self._jp, self._jr = np.zeros((3, self.nv)), np.zeros((3, self.nv))

    def _sole_geom(self, body_name) -> int:
        mj, m = self.mj, self.m
        b = self.body[body_name]
        boxes = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and m.geom_type[g] == mj.mjtGeom.mjGEOM_BOX]
        if len(boxes) != 1:
            raise ValueError(f"wbc: {body_name} needs exactly one box geom (its sole), has {len(boxes)}")
        return boxes[0]

    # ------------------------------------------------------------------ the state
    def update(self, qpos, qvel):
        """Positions, velocities, mass matrix and bias forces (Coriolis, centrifugal, gravity, minus the passive springs and
        dampers, so that M qdd + h = applied + contact)."""
        mj, m, d = self.mj, self.m, self.d
        d.qpos[:] = qpos
        d.qvel[:] = qvel
        mj.mj_kinematics(m, d)
        mj.mj_comPos(m, d)
        mj.mj_crb(m, d)
        mj.mj_comVel(m, d)
        mj.mj_passive(m, d)
        mj.mj_rne(m, d, 0, self.h)
        self.h -= d.qfrc_passive
        mj.mj_fullM(m, d, self.M)

    def set_hand_load(self, side, kg, was=0.0):
        """M6: a point mass of kg at the centre of mass of a hand, in place of one of `was` kg, in this model only. The subtree masses
        up to the root go with it (mj_comPos reads them)."""
        m, b, d = self.m, self.body[f"hand_{side}"], float(kg) - float(was)
        m.body_mass[b] += d
        while True:
            m.body_subtreemass[b] += d
            if b == 0:
                break
            b = int(m.body_parentid[b])
        self.mass += d

    @property
    def qpos(self):
        return self.d.qpos

    @property
    def qvel(self):
        return self.d.qvel

    # ------------------------------------------------------------------ queries
    def com(self) -> np.ndarray:
        return self.d.subtree_com[self.root].copy()

    def angular_momentum(self) -> np.ndarray:
        """The whole body's angular momentum about its centre of mass (3,), world axes (centroidal_angular_momentum)."""
        return centroidal_angular_momentum(self.mj, self.m, self.d, self.root)

    def jac_com(self) -> np.ndarray:
        j = np.zeros((3, self.nv))
        self.mj.mj_jacSubtreeCom(self.m, self.d, j, self.root)
        return j

    def jac_point(self, body, point) -> tuple:
        """(J_translation at a world point fixed to the body, J_rotation of the body), each (3, nv)."""
        jp, jr = np.zeros((3, self.nv)), np.zeros((3, self.nv))
        self.mj.mj_jac(self.m, self.d, jp, jr, np.asarray(point, dtype=float), int(body))
        return jp, jr

    def jacdot_point(self, body, point) -> tuple:
        jp, jr = np.zeros((3, self.nv)), np.zeros((3, self.nv))
        self.mj.mj_jacDot(self.m, self.d, jp, jr, np.asarray(point, dtype=float), int(body))
        return jp, jr

    def body_rot(self, body) -> np.ndarray:
        return self.d.xmat[body].reshape(3, 3).copy()

    def body_pos(self, body) -> np.ndarray:
        return self.d.xpos[body].copy()

    def sole_frame(self, side) -> tuple:
        """(centre of the sole face, rotation of the foot box): the sole is the box's bottom face."""
        g = self.sole[side]
        R = self.d.geom_xmat[g].reshape(3, 3).copy()
        hz = self.m.geom_size[g][2]
        return self.d.geom_xpos[g] - R[:, 2] * hz, R

    def sole_half(self, side) -> np.ndarray:
        return self.m.geom_size[self.sole[side]][:2].copy()

    def toe_frame(self, side) -> tuple:
        """(centre of the toe box's bottom face, rotation of the toe box)."""
        g = self.toe_sole[side]
        R = self.d.geom_xmat[g].reshape(3, 3).copy()
        return self.d.geom_xpos[g] - R[:, 2] * self.m.geom_size[g][2], R

    def toe_half(self, side) -> np.ndarray:
        return self.m.geom_size[self.toe_sole[side]][:2].copy()

    def sole_points(self, side, inset_m=0.0, front_inset_m=None) -> np.ndarray:
        """(4, 3) world points of the sole rectangle's corners, moved inward by inset_m along each sole axis (the two front
        corners by front_inset_m along the foot, when given)."""
        c, R = self.sole_frame(side)
        hx, hy = self.sole_half(side)
        back, front = -hx + inset_m, hx - (inset_m if front_inset_m is None else front_inset_m)
        hy = hy - inset_m
        local = np.array([[back, -hy, 0.0], [front, -hy, 0.0], [front, hy, 0.0], [back, hy, 0.0]])
        return c + local @ R.T
