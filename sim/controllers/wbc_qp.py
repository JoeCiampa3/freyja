"""
wbc_qp: the whole-body quadratic program of sim/controllers/wbc.py, solved with osqp every control step.

Unknowns x = [qdd (nv), f / force_scale (3 per contact point)]: the generalized accelerations and the world-frame forces of the
floor on each contact point (the inset corners of each foot's sole). Cost: weighted least squares of the motion tasks
(sum_i w_i |J_i qdd - b_i|^2) plus small regularisations of qdd and f. Constraints:

  - floating-base dynamics (equality): the root's six rows of M qdd + h = J_c^T f (no torque acts on the root);
  - each support foot does not accelerate (equality, 6 rows per foot; zero rows for a foot not in support, M2's swing foot);
  - per contact point: a linearised friction cone |f_x|, |f_y| <= mu f_z, and f_min <= f_z <= f_max for a point in support
    (f_z = 0, and so f = 0, for a point that is not);
  - the torque ceilings: |tau_j| <= tau_max_j with tau = (M qdd + h - J_c^T f) on the actuated rows.

The centre of pressure of each foot lies inside the polygon of its contact points by construction, so placing them inset from
the sole's corners keeps it that far inside the sole. The problem's shape is fixed (every foot's points always present), so
osqp is set up once and only its numbers change; it is warm started from the previous solution.
"""
from __future__ import annotations

import numpy as np

ROOT_DOFS = 6


class WholeBodyQP:
    def __init__(self, nv, n_points, n_feet, act_dofs, tau_max, *, mu, fz_min, fz_max, force_scale, reg_qdd, reg_f, osqp_settings):
        import osqp
        from scipy import sparse
        self.nv, self.np_, self.nfeet = int(nv), int(n_points), int(n_feet)
        self.act = np.asarray(act_dofs, dtype=int)
        self.tau_max = np.asarray(tau_max, dtype=float)
        self.mu, self.fz_min, self.fz_max, self.fs = float(mu), float(fz_min), float(fz_max), float(force_scale)
        self.nf = 3 * self.np_
        self.nx = self.nv + self.nf
        self.reg = np.concatenate([np.full(self.nv, float(reg_qdd)), np.full(self.nf, float(reg_f))])
        self.rows = {"dyn": (0, ROOT_DOFS)}
        r = ROOT_DOFS
        self.rows["feet"] = (r, r + 6 * self.nfeet)
        r += 6 * self.nfeet
        self.rows["friction"] = (r, r + 5 * self.np_)
        r += 5 * self.np_
        self.rows["torque"] = (r, r + len(self.act))
        r += len(self.act)
        self.nc = r
        # the constant part of A: the friction rows
        self.A = np.zeros((self.nc, self.nx))
        a0 = self.rows["friction"][0]
        for i in range(self.np_):
            c = self.nv + 3 * i
            rr = a0 + 5 * i
            self.A[rr + 0, [c + 0, c + 2]] = [1.0, -self.mu]
            self.A[rr + 1, [c + 0, c + 2]] = [-1.0, -self.mu]
            self.A[rr + 2, [c + 1, c + 2]] = [1.0, -self.mu]
            self.A[rr + 3, [c + 1, c + 2]] = [-1.0, -self.mu]
            self.A[rr + 4, c + 2] = 1.0
        self.l, self.u = np.zeros(self.nc), np.zeros(self.nc)
        # dense sparsity patterns, so every update keeps the pattern osqp was set up with
        P_pat = sparse.csc_matrix(np.triu(np.ones((self.nx, self.nx))))
        A_pat = sparse.csc_matrix(np.ones((self.nc, self.nx)))
        self._Pij = self._ij(P_pat)
        self._Aij = self._ij(A_pat)
        self.solver = osqp.OSQP()
        self.solver.setup(P=P_pat, q=np.zeros(self.nx), A=A_pat, l=-np.ones(self.nc), u=np.ones(self.nc), **osqp_settings)
        self.solver_ok = 0
        self.solver_fail = 0
        self.x = np.zeros(self.nx)

    @staticmethod
    def _ij(csc) -> tuple:
        rows = csc.indices
        cols = np.repeat(np.arange(csc.shape[1]), np.diff(csc.indptr))
        return rows, cols

    def solve(self, M, h, Jc, tasks, foot_eq, support) -> dict:
        """M (nv, nv), h (nv): the dynamics. Jc (3 n_points, nv): the contact points' translation Jacobians, point i in rows 3i:3i+3.
        tasks: [(J (k, nv), b (k,), w)]. foot_eq: [(J (6, nv), b (6,))] per foot, None for a foot not held. support: (n_points,)
        bool. -> {"qdd", "f" (n_points, 3), "tau" (nv,), "status"}."""
        nv, fs = self.nv, self.fs
        A, l, u = self.A, self.l, self.u
        JcT = Jc.T * fs                                     # (nv, nf): generalized force of the scaled contact forces
        # cost
        H = np.diag(self.reg).astype(float)
        g = np.zeros(self.nx)
        for J, b, w in tasks:
            H[:nv, :nv] += w * (J.T @ J)
            g[:nv] -= w * (J.T @ b)
        H *= 2.0
        g *= 2.0
        # dynamics
        r0, r1 = self.rows["dyn"]
        A[r0:r1, :nv] = M[:ROOT_DOFS]
        A[r0:r1, nv:] = -JcT[:ROOT_DOFS]
        l[r0:r1] = u[r0:r1] = -h[:ROOT_DOFS]
        # feet
        r0, _ = self.rows["feet"]
        for i, fe in enumerate(foot_eq):
            rr = r0 + 6 * i
            if fe is None:
                A[rr:rr + 6, :] = 0.0
                l[rr:rr + 6] = u[rr:rr + 6] = 0.0
            else:
                A[rr:rr + 6, :nv] = fe[0]
                A[rr:rr + 6, nv:] = 0.0
                l[rr:rr + 6] = u[rr:rr + 6] = fe[1]
        # friction and unilateral contact
        r0, _ = self.rows["friction"]
        for i in range(self.np_):
            rr = r0 + 5 * i
            l[rr:rr + 4] = -np.inf
            u[rr:rr + 4] = 0.0
            if support[i]:
                l[rr + 4], u[rr + 4] = self.fz_min / fs, self.fz_max / fs
            else:
                l[rr + 4] = u[rr + 4] = 0.0
        # torque ceilings
        r0, r1 = self.rows["torque"]
        A[r0:r1, :nv] = M[self.act]
        A[r0:r1, nv:] = -JcT[self.act]
        l[r0:r1] = -self.tau_max - h[self.act]
        u[r0:r1] = self.tau_max - h[self.act]
        self.solver.update(q=g, l=l, u=u, Px=H[self._Pij], Ax=A[self._Aij])
        res = self.solver.solve(raise_error=False)
        status = str(res.info.status)
        ok = res.x is not None and status in ("solved", "solved inaccurate") and bool(np.all(np.isfinite(res.x)))
        if ok:
            self.x = np.asarray(res.x, dtype=float).copy()
            self.solver_ok += 1
        else:
            self.solver_fail += 1
        qdd = self.x[:nv]
        f = self.x[nv:] * fs
        tau = M @ qdd + h - Jc.T @ f
        return {"qdd": qdd, "f": f.reshape(-1, 3), "tau": tau, "status": status, "ok": bool(ok), "iter": int(res.info.iter)}
