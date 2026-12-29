"""
wbc_qp: the whole-body quadratic program of sim/controllers/wbc.py, solved every control step: with the exact active-set
solver of wbc_dual.py (qp_solver: dual, memo 129t), or with osqp (the default without that parameter, as before memo 129t).

Unknowns x = [qdd (nv), f / force_scale (3 per contact point)]: the generalized accelerations and the world-frame forces of the
floor on each contact point (the inset corners of each foot's sole). Cost: weighted least squares of the motion tasks
(sum_i w_i |J_i qdd - b_i|^2) plus small regularisations of qdd and f. Constraints:

  - floating-base dynamics (equality): the root's six rows of M qdd + h = J_c^T f (no torque acts on the root);
  - each support foot does not accelerate (equality, 6 rows per foot; zero rows for a foot not in support, M2's swing foot);
  - per contact point: a linearised friction cone |f_x|, |f_y| <= mu f_z, and f_min <= f_z <= f_max for a point in support
    (f_z = 0, and so f = 0, for a point that is not);
  - the torque ceilings: |tau_j| <= tau_max_j with tau = (M qdd + h - J_c^T f) on the actuated rows;
  - the passive joints (the toes, which keep the model's own spring) carry no torque: tau_j = 0 on their rows (equality); or,
    where the controller says so (a toe on its flexion limit, which the limit holds), a given acceleration with the torque free;
  - bounds on each actuated joint's acceleration (qdd_bounds), which the controller sets to keep the joints inside their ranges;
  - per foot, its total normal force between foot_min_load (M2: a support foot keeps a minimum share of her weight) and
    foot_max_load (M2: an unloading foot's load falls linearly to zero); the minimum wins where they cross;
  - n_extra rows lo <= acc qdd + tau torque <= hi, given anew at every solve (the arms' limits, wbc_arms); none without them.

A point that is not in support has its force fixed at zero, and the returned forces of such points are set to exactly zero (the
solver's answer is zero to its tolerance only). Each point's normal-force ceiling can be scaled (fz_max_scale): a swing foot
unloading before lift-off, a landed foot taking its load.

The centre of pressure of each foot lies inside the polygon of its contact points by construction, so placing them inset from
the sole's corners keeps it that far inside the sole. The problem's shape is fixed (every foot's points always present), so
osqp is set up once and only its numbers change. Both solvers start from the previous answer.
"""
from __future__ import annotations

import numpy as np

ROOT_DOFS = 6


class WholeBodyQP:
    def __init__(self, nv, n_points, n_feet, act_dofs, tau_max, *, mu, fz_min, fz_max, force_scale, reg_qdd, reg_f, osqp_settings,
                 passive_dofs=(), n_extra=0, dual=None):
        self.nv, self.np_, self.nfeet = int(nv), int(n_points), int(n_feet)
        self.act = np.asarray(act_dofs, dtype=int)
        self.passive = np.asarray(passive_dofs, dtype=int)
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
        self.rows["passive"] = (r, r + len(self.passive))
        r += len(self.passive)
        self.rows["qdd"] = (r, r + len(self.act))
        r += len(self.act)
        self.rows["load"] = (r, r + self.nfeet)
        r += self.nfeet
        self.rows["extra"] = (r, r + int(n_extra))
        r += int(n_extra)
        self.nc = r
        # the constant part of A: the friction rows
        self.A = np.zeros((self.nc, self.nx))
        self._diag = np.diag_indices(self.nx)
        a0 = self.rows["friction"][0]
        for i in range(self.np_):
            c = self.nv + 3 * i
            rr = a0 + 5 * i
            self.A[rr + 0, [c + 0, c + 2]] = [1.0, -self.mu]
            self.A[rr + 1, [c + 0, c + 2]] = [-1.0, -self.mu]
            self.A[rr + 2, [c + 1, c + 2]] = [1.0, -self.mu]
            self.A[rr + 3, [c + 1, c + 2]] = [-1.0, -self.mu]
            self.A[rr + 4, c + 2] = 1.0
        self._cone = (a0 + (5 * np.arange(self.np_)[:, None] + np.arange(4)).ravel(), np.repeat(self.nv + 3 * np.arange(self.np_) + 2, 4))
        a0 = self.rows["qdd"][0]
        self.A[a0 + np.arange(len(self.act)), self.act] = 1.0
        a0 = self.rows["load"][0]
        self.per_foot = self.np_ // self.nfeet
        for i in range(self.nfeet):
            for k in range(self.per_foot):
                self.A[a0 + i, self.nv + 3 * (self.per_foot * i + k) + 2] = 1.0
        self.l, self.u = np.zeros(self.nc), np.zeros(self.nc)
        self.dual, self.active = dual, []                   # wbc_dual, or None for osqp; the active rows of the last answer
        self.eps = [float(osqp_settings.get(k, 1.0e-3)) for k in ("eps_abs", "eps_rel")]        # osqp's own defaults
        if dual is None:
            self._setup_osqp(osqp_settings)
        self.solver_ok = 0
        self.solver_fail = 0
        self.x = np.zeros(self.nx)

    def _setup_osqp(self, settings) -> None:
        import osqp
        from scipy import sparse
        # dense sparsity patterns, so every update keeps the pattern osqp was set up with
        P_pat = sparse.csc_matrix(np.triu(np.ones((self.nx, self.nx))))
        A_pat = sparse.csc_matrix(np.ones((self.nc, self.nx)))
        self._Pij = self._ij(P_pat)
        self._Aij = self._ij(A_pat)
        self.solver = osqp.OSQP()
        self.solver.setup(P=P_pat, q=np.zeros(self.nx), A=A_pat, l=-np.ones(self.nc), u=np.ones(self.nc), **settings)

    def _solve_osqp(self, H, g) -> tuple:
        self.solver.update(q=g, l=self.l, u=self.u, Px=H[self._Pij], Ax=self.A[self._Aij])
        res = self.solver.solve(raise_error=False)
        status = str(res.info.status)
        ok = res.x is not None and status in ("solved", "solved inaccurate") and bool(np.all(np.isfinite(res.x)))
        return res.x if ok else None, status, int(res.info.iter)

    def _solve_dual(self, H, g, support) -> tuple:
        """wbc_dual on the problem without the points that carry nothing (their forces are zero) and the rows that ask nothing. Its answer
        breaks rows that cannot all be met as little as it can; it counts as a solution where osqp would have called it one, by osqp's
        own measure of the largest broken row (eps_abs + eps_rel x the largest row value)."""
        A, l, u = self.A, self.l, self.u
        col, row = np.ones(self.nx, dtype=bool), np.isfinite(l) | np.isfinite(u)
        col[self.nv:] = np.repeat(support, 3)
        a, b = self.rows["friction"]
        row[a:b] &= np.repeat(support, 5)
        row &= A[:, col].any(axis=1)
        c, r = np.flatnonzero(col), np.flatnonzero(row)
        at = np.full(self.nc, -1)
        at[r] = np.arange(len(r))
        Ar, lr, ur = A[r[:, None], c], l[r], u[r]
        ans = self.dual.solve(H[c[:, None], c], g[c], Ar, lr, ur, [(int(at[i]), s) for i, s in self.active if at[i] >= 0])
        if ans["x"] is None or not np.all(np.isfinite(ans["x"])):
            self.active = []
            return None, ans["status"], ans["iter"]
        self.active = [(int(r[i]), s) for i, s in ans["active"]]
        v = Ar @ ans["x"]
        z = np.minimum(np.maximum(v, lr), ur)
        if np.abs(v - z).max() > self.eps[0] + self.eps[1] * max(np.abs(v).max(), np.abs(z).max()):
            return None, "primal infeasible", ans["iter"]
        x = np.zeros(self.nx)
        x[c] = ans["x"]
        return x, ans["status"], ans["iter"]

    @staticmethod
    def _ij(csc) -> tuple:
        rows = csc.indices
        cols = np.repeat(np.arange(csc.shape[1]), np.diff(csc.indptr))
        return rows, cols

    def solve(self, M, h, Jc, tasks, foot_eq, support, fz_max_scale=None, qdd_bounds=None, foot_min_load=None,
              foot_max_load=None, fz_min_scale=None, passive_acc=None, mu_scale=None, reg_t=None, lean=None, extra=None) -> dict:
        """M (nv, nv), h (nv): the dynamics. Jc (3 n_points, nv): the contact points' translation Jacobians, point i in rows 3i:3i+3.
        tasks: [(J (k, nv), b (k,), w)]. foot_eq: [(J (6, nv), b (6,))] per foot, None for a foot not held. support: (n_points,)
        bool. fz_max_scale: (n_points,) shares of fz_max (default 1); below 1 the per-point minimum fz_min falls with it too (an
        unloading foot ends with no force at all). qdd_bounds: (lower, upper), each (n_actuated,), on the actuated joints'
        accelerations (default none). foot_min_load: (n_feet,) N, the least total normal force each foot carries (default 0;
        consecutive n_points / n_feet points are one foot). foot_max_load: (n_feet,) N, the most (default inf; never below that
        foot's minimum). fz_min_scale: (n_points,) a further cap on each point's share of fz_min (default none; M2 session 2:
        0 on a rolling foot's toe points, which carry only what the toe's spring puts on them). passive_acc: (n_passive,) per passive
        joint nan (its torque is zero, the default) or the acceleration it is given instead, its torque then free (M2 session 3
        pass 5: a toe on its flexion limit, which the limit holds). mu_scale: (n_points,) each point's share of the friction
        coefficient (default 1; M2 session 3 pass 6: a swing toe's tip is not a support). reg_t: (n_points,) extra cost weights on
        each point's two tangential (scaled) forces (default none; M2 session 3 pass 9, kept in pass 10: a light foot is asked for
        little friction). lean: per foot None or (weight, slope (2,)): the cost weight x |the foot's tangential force - slope x its
        normal force|^2, scaled forces summed over its points (M4: the floor's push along the leg, whichever way the points share
        it). extra: {"acc" (n_extra, nv), "tau" (n_extra, nv), "lo", "hi"}, the extra rows (default: none holds).
        -> {"qdd", "f" (n_points, 3), "tau" (nv,), "status"}."""
        scale = np.ones(self.np_) if fz_max_scale is None else np.asarray(fz_max_scale, dtype=float)
        mins = None if fz_min_scale is None else np.asarray(fz_min_scale, dtype=float)
        nv, fs = self.nv, self.fs
        A, l, u = self.A, self.l, self.u
        JcT = Jc.T * fs                                     # (nv, nf): generalized force of the scaled contact forces
        # cost
        H = np.zeros((self.nx, self.nx))
        H[self._diag] = self.reg
        g = np.zeros(self.nx)
        if tasks:
            J = np.concatenate([t[0] for t in tasks])
            wJ = J * np.concatenate([np.full(len(t[1]), float(t[2])) for t in tasks])[:, None]
            H[:nv, :nv] += J.T @ wJ
            g[:nv] -= wJ.T @ np.concatenate([t[1] for t in tasks])
        if reg_t is not None:
            ii = nv + 3 * np.arange(self.np_)
            H[ii, ii] += np.asarray(reg_t, dtype=float)
            H[ii + 1, ii + 1] += np.asarray(reg_t, dtype=float)
        if lean is not None:
            k = self.np_ // self.nfeet
            for i, (w, slope) in ((i, x) for i, x in enumerate(lean) if x is not None):
                at = nv + 3 * k * i
                sx, sy = float(slope[0]), float(slope[1])
                H[at:at + 3 * k, at:at + 3 * k] += np.tile(w * np.array([[1.0, 0.0, -sx], [0.0, 1.0, -sy], [-sx, -sy, sx * sx + sy * sy]]), (k, k))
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
        sup = np.asarray(support, dtype=bool)
        mu = np.full(self.np_, self.mu) if mu_scale is None else self.mu * np.asarray(mu_scale, dtype=float)
        A[self._cone] = np.repeat(-mu, 4)
        share = np.minimum(1.0, np.maximum(0.0, scale))
        if mins is not None:
            share = np.minimum(share, np.maximum(0.0, mins))
        lo = self.fz_min * share
        lf, uf = l[r0:r0 + 5 * self.np_].reshape(-1, 5), u[r0:r0 + 5 * self.np_].reshape(-1, 5)
        lf[:, :4], uf[:, :4] = -np.inf, 0.0
        lf[:, 4] = np.where(sup, lo / fs, 0.0)
        uf[:, 4] = np.where(sup, np.maximum(lo, self.fz_max * scale) / fs, 0.0)
        # torque ceilings
        r0, r1 = self.rows["torque"]
        A[r0:r1, :nv] = M[self.act]
        A[r0:r1, nv:] = -JcT[self.act]
        l[r0:r1] = -self.tau_max - h[self.act]
        u[r0:r1] = self.tau_max - h[self.act]
        # passive joints: no torque
        r0, r1 = self.rows["passive"]
        if r1 > r0:
            A[r0:r1, :nv] = M[self.passive]
            A[r0:r1, nv:] = -JcT[self.passive]
            l[r0:r1] = u[r0:r1] = -h[self.passive]
            if passive_acc is not None:
                for i, a in enumerate(np.asarray(passive_acc, dtype=float)):
                    if np.isfinite(a):
                        A[r0 + i, :] = 0.0
                        A[r0 + i, self.passive[i]] = 1.0
                        l[r0 + i] = u[r0 + i] = a
        # joint accelerations
        r0, r1 = self.rows["qdd"]
        if qdd_bounds is None:
            l[r0:r1], u[r0:r1] = -np.inf, np.inf
        else:
            l[r0:r1], u[r0:r1] = qdd_bounds
        # each foot's least and most total load
        r0, r1 = self.rows["load"]
        l[r0:r1] = (np.zeros(self.nfeet) if foot_min_load is None else np.asarray(foot_min_load, dtype=float)) / fs
        u[r0:r1] = np.inf if foot_max_load is None else np.maximum(np.asarray(foot_max_load, dtype=float) / fs, l[r0:r1])
        r0, r1 = self.rows["extra"]
        if r1 > r0:
            if extra is None:
                l[r0:r1], u[r0:r1] = -np.inf, np.inf
            else:
                A[r0:r1, :nv] = extra["acc"] + extra["tau"] @ M
                A[r0:r1, nv:] = -extra["tau"] @ JcT
                shift = extra["tau"] @ h
                l[r0:r1], u[r0:r1] = extra["lo"] - shift, extra["hi"] - shift
        x, status, it = self._solve_osqp(H, g) if self.dual is None else self._solve_dual(H, g, sup)
        ok = x is not None
        if ok:
            self.x = np.array(x, dtype=float)
            self.solver_ok += 1
        else:
            self.solver_fail += 1
        qdd = self.x[:nv]
        f = self.x[nv:] * fs
        f.reshape(-1, 3)[~sup] = 0.0
        tau = M @ qdd + h - Jc.T @ f
        return {"qdd": qdd, "f": f.reshape(-1, 3), "tau": tau, "status": status, "ok": ok, "iter": it}
