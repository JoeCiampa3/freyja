"""dg-003-trunk approaches B2 to B4: the placement search for the three spine modules.

A search aid, not a judge: it works on coarse fields (module surface sampled at 4 mm, shifts rounded to the 2 mm voxel, centres on a 4 mm lattice) and proposes
arrangements; every number that is reported comes from `trunkfit.Trunk.score` (the repo's oracle at 1 mm sampling) in `run_candidates.py`.

Arrangements searched (mirror-symmetric about the midplane, the sculpt being symmetric):
    S1  one module on the midline (axis in the sagittal plane or lateral) and a mirrored pair
    S2  three modules on the midline
Axis directions: the 13 of `trunkfit.SYM_AXES` for the pair, the 5 mirror-symmetric ones for a midline module.

    python experiments/dg-003-trunk/package/search.py fields     -> <work>/fields_<axis>.npz, <work>/gap_<a0>_<a1>.npy      (about 6 minutes, 4 CPUs)
    python experiments/dg-003-trunk/package/search.py s1         -> package/data/search_s1.json
    python experiments/dg-003-trunk/package/search.py s2         -> package/data/search_s2.json

<work> is $DG003_WORK or the system temp directory's dg-003-work: regenerable, never committed.
"""
from __future__ import annotations

import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import trunkfit  # noqa: E402
from trunkfit import SYM_AXES, Trunk, unit  # noqa: E402

WORK = Path(os.environ.get("DG003_WORK", Path(tempfile.gettempdir()) / "dg-003-work"))
STEP = 2                     # centre lattice: every second voxel of the union field (4 mm)
DS = 4.0                     # surface sampling of the module in the coarse fields
SLACK = 3.0                  # mm the coarse gates are tightened by, against the coarse fields' optimism
GAP_HALF = 34                # the pair-gap tables cover offsets of +-34 centre steps (136 mm; two modules cannot touch beyond 121.4 mm)
MID_AXES = ("z", "x", "y", "x+z", "x-z")          # mirror-symmetric directions for a module on the midline
TUBE_R = 28.0                # [design] the spine tube of the keep-out gates: the corridor diameter of data/envelope/corridor_result.json (56 mm) / 2
MEMBER_MIN = 8.68            # adr-0025 D8(c): the member radius the decision was written around (ticket, Promising B)


def module_points(T: Trunk, axis, ds=DS) -> np.ndarray:
    """A coarse sampling of the module's surface about its centre."""
    a = unit(axis)
    e1 = np.cross(a, [1.0, 0, 0])
    if np.linalg.norm(e1) < 1e-6:
        e1 = np.cross(a, [0, 1.0, 0])
    e1 = unit(e1)
    e2 = np.cross(a, e1)
    pts = []
    nth = int(math.ceil(2 * math.pi * T.R / ds))
    for zz in np.linspace(-T.L / 2, T.L / 2, int(math.ceil(T.L / ds)) + 1):
        for th in np.linspace(0, 2 * math.pi, nth, endpoint=False):
            pts.append(zz * a + T.R * math.cos(th) * e1 + T.R * math.sin(th) * e2)
    for zz in (-T.L / 2, T.L / 2):
        for rr in np.arange(0, T.R, ds):
            for th in np.linspace(0, 2 * math.pi, max(1, int(math.ceil(2 * math.pi * rr / ds))), endpoint=False):
                pts.append(zz * a + rr * math.cos(th) * e1 + rr * math.sin(th) * e2)
    return np.array(pts)


def swept(F, shifts, step, pad_value, op=np.minimum):
    """For every centre on the [::step] lattice, the extreme of F over the centre shifted by each of `shifts` (voxels)."""
    pad = int(np.abs(shifts).max()) + 1
    S = np.pad(F, pad, constant_values=pad_value)
    nx, ny, nz = F.shape
    out = None
    for dx, dy, dz in shifts:
        v = S[pad + dx:pad + dx + nx:step, pad + dy:pad + dy + ny:step, pad + dz:pad + dz + nz:step]
        if out is None:
            out = v.copy()
        else:
            op(out, v, out=out)
    return out


def _seg_dist(P, a, b):
    ab = b - a
    t = np.clip(((P - a) @ ab) / (ab @ ab), 0.0, 1.0)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


def scalar_fields(T: Trunk) -> dict:
    """The scalar fields on the union lattice whose extreme over a module's surface is a gate or a score."""
    U = T.U
    C = [U.centres(i) for i in range(3)]
    X, Y, Z = np.meshgrid(*C, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    shp = U.sd.shape
    out = {"skin": np.where(U.region, U.sd, -50.0).astype(np.float32)}
    ch = np.full(len(P), np.inf)
    mb = np.full(len(P), np.inf)
    for s in (1.0, -1.0):
        m = np.array([1.0, s, 1.0])
        ch = np.minimum(ch, _seg_dist(P, T.sjc * m, T.channel_end * m) - T.R_B)
        mb = np.minimum(mb, _seg_dist(P, T.node * m, T.sjc * m))
    out["chan"] = ch.reshape(shp).astype(np.float32)
    out["member"] = mb.reshape(shp).astype(np.float32)
    out["lumbar"] = _seg_dist(P, T.stack["ljc"], T.stack["tjc"]).reshape(shp).astype(np.float32)
    out["line"] = np.minimum(out["lumbar"], _seg_dist(P, T.stack["tjc"], T.stack["cjc"]).reshape(shp).astype(np.float32))
    lo, hi = T.band["thorax"]
    cap = P[:, 0] - (T.cap_x(P[:, 2]) - trunkfit.SHELL_MM)
    out["cap"] = np.where((P[:, 2] >= lo) & (P[:, 2] <= hi), cap, -1e3).reshape(shp).astype(np.float32)
    return out


def lattice(T: Trunk):
    return [T.U.centres(i)[::STEP] for i in range(3)]


def build_fields(T: Trunk):
    WORK.mkdir(parents=True, exist_ok=True)
    F = scalar_fields(T)
    h = T.U.h
    for name, ax in SYM_AXES.items():
        t0 = time.time()
        sh = np.unique(np.round(module_points(T, ax) / h).astype(int), axis=0)
        out = {"skin": swept(F["skin"], sh, STEP, -50.0)}
        for k in ("chan", "member", "lumbar", "line"):
            out[k] = swept(F[k], sh, STEP, 1e3)
        out["cap"] = swept(F["cap"], sh, STEP, -1e3, op=np.maximum)
        np.savez(WORK / f"fields_{name}.npz", **out)
        print(f"fields {name}: {len(sh)} shifts, {time.time() - t0:.1f} s", flush=True)
    # pair-gap tables: G[a0][a1][d] = least distance from module a1 centred at d (4 mm steps) to module a0 at the origin
    n = GAP_HALF
    reach = int(math.ceil((n * STEP * h + 62) / h))
    g = h * np.arange(-reach, reach + 1)
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
    for a0 in MID_AXES:
        t0 = time.time()
        F0 = T.sdf(np.zeros(3), SYM_AXES[a0])(P).reshape(X.shape).astype(np.float32)
        for a1, ax in SYM_AXES.items():
            sh = np.unique(np.round(module_points(T, ax) / h).astype(int), axis=0)
            pad = int(np.abs(sh).max())
            c = reach - n * STEP                                   # index of the first table offset in F0
            assert c - pad >= 0
            G = None
            for dx, dy, dz in sh:
                v = F0[c + dx:c + dx + 2 * n * STEP + 1:STEP, c + dy:c + dy + 2 * n * STEP + 1:STEP, c + dz:c + dz + 2 * n * STEP + 1:STEP]
                G = v.copy() if G is None else np.minimum(G, v, out=G)
            np.save(WORK / f"gap_{a0}_{a1}.npy", G)
        print(f"gap tables {a0}: {time.time() - t0:.1f} s", flush=True)


def load(name):
    z = np.load(WORK / f"fields_{name}.npz")
    return {k: z[k] for k in z.files}


def extents(T: Trunk, axis):
    a = unit(axis)
    hz = T.L / 2 * abs(a[2]) + T.R * math.sqrt(max(0.0, 1 - a[2] ** 2))
    hy = T.L / 2 * abs(a[1]) + T.R * math.sqrt(max(0.0, 1 - a[1] ** 2))
    return hz, hy


GATES = ("g0_ticket", "g1_cap_member", "g2_lumbar_tube", "g3_full_tube")


def masks(T: Trunk, name, F, cz):
    """Per centre: the coarse gate masks of one module with axis `name`, and the body its centre is in (0 thorax, 1 abdomen, 2 pelvis, -1 none)."""
    hz, _ = extents(T, SYM_AXES[name])
    lsj = T.band["abdomen"][0]
    Z = cz[None, None, :]
    cross_lsj = (Z - hz < lsj) & (lsj < Z + hz)
    base = (F["skin"] >= trunkfit.SHELL_MM) & (F["chan"] >= T.clearance + SLACK) & ~cross_lsj
    g1 = base & (F["cap"] <= -SLACK) & (F["member"] - T.clearance >= MEMBER_MIN + SLACK)
    g2 = g1 & (F["lumbar"] - T.clearance >= TUBE_R + SLACK)
    g3 = g1 & (F["line"] - T.clearance >= TUBE_R + SLACK)
    body = np.full(len(cz), -1)
    for i, n in enumerate(trunkfit.BODIES):
        lo, hi = T.band[n]
        body[(cz >= lo) & (cz <= hi)] = i
    return dict(zip(GATES, (base, g1, g2, g3))), body


def search_s1(T: Trunk) -> dict:
    cx, cy, cz = lattice(T)
    jmid = int(np.argmin(np.abs(cy)))
    need = T.clearance + SLACK
    best = {}
    Fp = {a: load(a) for a in SYM_AXES}
    for a0 in MID_AXES:
        F0 = Fp[a0]
        m0, body = masks(T, a0, F0, cz)
        for a1 in SYM_AXES:
            F1 = Fp[a1]
            m1, _ = masks(T, a1, F1, cz)
            G = np.load(WORK / f"gap_{a0}_{a1}.npy")
            _, hy = extents(T, SYM_AXES[a1])
            jok = np.flatnonzero(-cy - hy >= need / 2)                     # the mirrored pair clears itself: 2 (|y| - reach) >= clearance
            jok = jok[jok < jmid]
            for gate in GATES:
                I0, K0 = np.nonzero(m0[gate][:, jmid, :])
                M0 = F0["skin"][I0, jmid, K0]
                sub = m1[gate][:, jok, :]
                I1, J1, K1 = np.nonzero(sub)
                J1 = jok[J1]
                M1 = F1["skin"][I1, J1, K1]
                for b0 in range(3):
                    s0 = np.flatnonzero(body[K0] == b0)
                    if not len(s0):
                        continue
                    s0 = s0[np.argsort(-M0[s0])]
                    for b1 in range(3):
                        if b1 == 1:
                            continue                                      # two modules in the abdomen outweigh its sheet mass (ticket, Disproven B)
                        s1 = np.flatnonzero(body[K1] == b1)
                        if not len(s1):
                            continue
                        s1 = s1[np.argsort(-M1[s1])]
                        top, arg = 0.0, None
                        for q in s0:
                            if M0[q] <= top:
                                break
                            cand = s1[: int(np.searchsorted(-M1[s1], -top))]      # pairs whose margin beats the best so far
                            if not len(cand):
                                break
                            di, dj, dk = I1[cand] - I0[q] + GAP_HALF, J1[cand] - jmid + GAP_HALF, K1[cand] - K0[q] + GAP_HALF
                            far = (di < 0) | (di > 2 * GAP_HALF) | (dj < 0) | (dj > 2 * GAP_HALF) | (dk < 0) | (dk > 2 * GAP_HALF)
                            gap = np.where(far, 1e3, G[np.clip(di, 0, 2 * GAP_HALF), np.clip(dj, 0, 2 * GAP_HALF), np.clip(dk, 0, 2 * GAP_HALF)])
                            ok = np.flatnonzero(gap >= need)
                            if len(ok):
                                p = cand[ok[0]]
                                v = float(min(M0[q], M1[p]))
                                if v > top:
                                    top, arg = v, (int(q), int(p))
                        if arg is not None:
                            q, p = arg
                            key = f"{gate}|{trunkfit.BODIES[b0]}|{trunkfit.BODIES[b1]}|{a0}|{a1}"
                            best[key] = {"coarse_margin_mm": round(top, 1), "mid": {"axis": a0, "centre_mm": [float(cx[I0[q]]), 0.0, float(cz[K0[q]])]},
                                         "pair": {"axis": a1, "centre_mm": [float(cx[I1[p]]), float(cy[J1[p]]), float(cz[K1[p]])]}}
            print(f"s1 {a0} {a1}: {len(best)} entries", flush=True)
    return best


def search_s2(T: Trunk) -> dict:
    """Three modules on the midline: per gate and per multiset of bodies, the triple with the largest least coarse margin (8 mm lattice)."""
    cx, cy, cz = lattice(T)
    jmid = int(np.argmin(np.abs(cy)))
    need = T.clearance + SLACK
    Fp = {a: load(a) for a in MID_AXES}
    Gt = {(a0, a1): np.load(WORK / f"gap_{a0}_{a1}.npy") for a0 in MID_AXES for a1 in MID_AXES}
    best = {}
    for gate in GATES:
        ax, I, K, M, B = [], [], [], [], []
        for ai, a in enumerate(MID_AXES):
            m, body = masks(T, a, Fp[a], cz)
            sel = m[gate][:, jmid, :].copy()
            sel[1::2, :] = False
            sel[:, 1::2] = False
            i, k = np.nonzero(sel)
            ax.append(np.full(len(i), ai)); I.append(i); K.append(k); M.append(Fp[a]["skin"][i, jmid, k]); B.append(body[k])
        ax, I, K, M, B = (np.concatenate(v) for v in (ax, I, K, M, B))
        n = len(I)
        if n < 3:
            continue
        C = np.zeros((n, n), bool)
        for a0i, a0 in enumerate(MID_AXES):
            r = np.flatnonzero(ax == a0i)
            for a1i, a1 in enumerate(MID_AXES):
                c = np.flatnonzero(ax == a1i)
                if not len(r) or not len(c):
                    continue
                di = I[c][None, :] - I[r][:, None] + GAP_HALF
                dk = K[c][None, :] - K[r][:, None] + GAP_HALF
                far = (di < 0) | (di > 2 * GAP_HALF) | (dk < 0) | (dk > 2 * GAP_HALF)
                g = np.where(far, 1e3, Gt[(a0, a1)][np.clip(di, 0, 2 * GAP_HALF), GAP_HALF, np.clip(dk, 0, 2 * GAP_HALF)])
                C[np.ix_(r, c)] = g >= need
        C &= C.T
        np.fill_diagonal(C, False)
        patterns = [(0, 0, 0), (0, 0, 1), (0, 0, 2), (0, 1, 2), (0, 2, 2), (1, 2, 2), (2, 2, 2)]
        for pat in patterns:
            sel = np.flatnonzero(np.isin(B, pat))
            if len(sel) < 3:
                continue
            order = sel[np.argsort(-M[sel])]
            levels = np.unique(np.round(M[order], 1))[::-1]

            def triple(t):
                s = order[M[order] >= t]
                if len(s) < 3:
                    return None
                for b_first in sorted(set(pat)):
                    pass
                sub = C[np.ix_(s, s)].astype(np.float32)
                bs = B[s]
                # a triple with bodies exactly `pat`: try each assignment of the pattern to (u, v, w) with u-v, v-w, u-w compatible
                p0, p1, p2 = pat
                U0, U1, U2 = (bs == p0).astype(np.float32), (bs == p1).astype(np.float32), (bs == p2).astype(np.float32)
                A01 = sub * U0[:, None] * U1[None, :]
                A12 = sub * U1[:, None] * U2[None, :]
                A02 = sub * U0[:, None] * U2[None, :]
                paths = (A01 @ A12) * A02
                if paths.max() <= 0:
                    return None
                u, w = np.unravel_index(int(np.argmax(paths)), paths.shape)
                v = int(np.flatnonzero((A01[u] > 0) & (A12[:, w] > 0))[0])
                return [int(s[u]), int(s[v]), int(s[w])]

            lo, hi, found = 0, len(levels) - 1, None
            if triple(levels[hi]) is None:
                continue
            while lo < hi:                                               # the highest level at which a triple exists
                mid = (lo + hi) // 2
                if triple(levels[mid]) is not None:
                    hi = mid
                else:
                    lo = mid + 1
            found = triple(levels[lo])
            key = f"{gate}|" + "+".join(trunkfit.BODIES[b] for b in pat)
            best[key] = {"coarse_margin_mm": float(levels[lo]),
                         "modules": [{"axis": MID_AXES[ax[q]], "centre_mm": [float(cx[I[q]]), 0.0, float(cz[K[q]])]} for q in found]}
            print(f"s2 {key}: {best[key]['coarse_margin_mm']}", flush=True)
    return best


def main(argv) -> int:
    T = Trunk()
    what = argv[1] if len(argv) > 1 else "fields"
    if what == "fields":
        build_fields(T)
    elif what == "s1":
        trunkfit.dump(HERE / "data" / "search_s1.json", {"slack_mm": SLACK, "tube_radius_mm": TUBE_R, "member_min_mm": MEMBER_MIN, "best": search_s1(T)})
    elif what == "s2":
        trunkfit.dump(HERE / "data" / "search_s2.json", {"slack_mm": SLACK, "tube_radius_mm": TUBE_R, "member_min_mm": MEMBER_MIN, "best": search_s2(T)})
    else:
        raise SystemExit(f"unknown step {what!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
