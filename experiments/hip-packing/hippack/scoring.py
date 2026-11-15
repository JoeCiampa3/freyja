"""The score: the sum over the hard terms of each violation in mm (zero is feasible), with the binding item of each term.

Terms (the brief's numbering):
  skin          1  every part's skin margin at neutral >= T_SHELL_MM, in the union of the pelvis and thigh bodies (envelope.py), plus any slab overrun
  self          2  every pair of the candidate's parts not joined by design keeps the larger of the two clearances: same level static, different levels over the hip sweep
  reserved      3  every part against the three reserved spine modules (their 5 mm clearance), over the sweep for parts not on the pelvis;
                   off by Joe's ruling of 2026-11-15 (SPINE_RESERVATION below), so it is zero in the search
  left_hip      4  the pelvis-fixed parts against their own mirror image across y = 0, at the parts' clearance
  wall          5  every housing wall and member section >= WALL_MIN_MM
  rom           6  the sweep covers the model's limits (kinematics.py; asserted by test) and every drive stays inside its own travel (family limits)
  conditioning  7  coupled drives only: floor over the sweep of sigma_min(M E^-1) >= SIGMA_FLOOR, scaled by COND_SCALE_MM
  transmission  8  the family-authored transmission limits (D/d, ratio >= 1, ...)

Distances between parts are sampled surfaces against the other part's analytic signed distance, both ways, as `occupancy.component_margins` does, at FINE_MM rather than
the oracle's 1 mm; poses and pairs that bounding spheres or a COARSE_MM pass prove clear (with the samples' cover radius as the bound) are not refined, which never changes a
violation. The skin uses the cached fields with the oracle's trilinear interpolation.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import json

import numpy as np

from . import candidate as cd
from . import envelope, kinematics

TERMS = ("skin", "self", "reserved", "left_hip", "wall", "rom", "conditioning", "transmission")
T_SHELL_MM = 5.0            # adr-0007 D4: the default shell t
WALL_MIN_MM = 3.0           # the brief: minimum wall [design, provisional for this experiment, Joe]
SIGMA_FLOOR = 0.5           # the brief: conditioning floor [design, from Joe's anteromedial-axis differential, 0.500]
COND_SCALE_MM = 100.0       # [design] 0.01 of sigma below the floor costs 1 mm: a 0.1 shortfall weighs like a 10 mm clash, the size of a member section
HIP_ZONE_MM = 25.0          # adr-0007 D5: the joint zone half-height h; a binding skin point this close to the hip plane is registration-sensitive
FINE_MM = 2.0               # surrogate sample spacing: cover 1.41 mm, under the 2 mm voxel the agreement gate allows
COARSE_MM = 6.0             # the screening pass; its cover (4.24 mm) is subtracted before a pose is declared clear
CHUNK = 48                  # sweep rotations per vectorized batch (memory: 48 x 10k samples x 3 doubles = 11 MB)
MIRROR = np.diag([1.0, -1.0, 1.0])
# Joe, 2026-11-15 (memo 2): the spine's actuation is further down the line and may sit in the abdomen or thorax; ignore the reservation of
# data/envelope/reserved/pelvis.yaml in the search. The reserved term stays (with no modules it is zero); Context.load(spine=True) restores them.
SPINE_RESERVATION = False


@lru_cache(maxsize=4096)
def _samples(shape_key: str, s: float) -> np.ndarray:
    return cd.sample_local(json.loads(shape_key), s)


def samples(part: cd.Part, s: float) -> np.ndarray:
    """World samples (pelvis frame, neutral) of a part at spacing s."""
    return _samples(json.dumps(part.shape, sort_keys=True), float(s)) @ part.R.T + part.t


@dataclass
class Context:
    kin: kinematics.Hip
    env: envelope.Envelope
    spine: list

    @classmethod
    def load(cls, spine: bool | None = None):
        kin = kinematics.Hip()
        use = SPINE_RESERVATION if spine is None else spine
        return cls(kin=kin, env=envelope.Envelope(), spine=envelope.spine_parts() if use else [])


# ---- distances ----------------------------------------------------------------------------------------------------------------------------------------------------

def _sdf_world(part: cd.Part, mirror=False):
    f = part.sdf_local()
    if mirror:
        return lambda X: f((X @ MIRROR - part.t) @ part.R)
    return lambda X: f((X - part.t) @ part.R)


def _unique_rotations(Rrel):
    key = np.round(Rrel.reshape(len(Rrel), 9), 10)
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return Rrel[first], first, inv.ravel()


SPHERES_MAX = 24            # cells per part in its sphere cover (a lower bound only: its size changes speed, never a result)
REFINE_BATCH = 4            # poses refined at FINE_MM per batch (speed only)


@lru_cache(maxsize=4096)
def _sphere_cover(shape_key: str):
    """(centres (k, 3), radius): spheres covering the whole surface of a centred shape. The shape's bounding box is cut into cubic cells of side g; a cell is kept when its
    centre is within g sqrt(3)/2 of the solid (then every surface point of the cell is inside its sphere)."""
    from tools.envelope import occupancy
    shape = json.loads(shape_key)
    if shape["type"] == "box":
        ext = np.asarray(shape["half"], float)
    else:
        r = float(shape["radius"]) if "radius" in shape else float(shape["diameter"]) / 2
        ext = np.array([r, r, shape["length"] / 2 + (r if shape["type"] == "capsule" else 0.0)])
    g = max(float(np.prod(2 * ext) / SPHERES_MAX) ** (1 / 3), 1e-3)
    n = np.maximum(1, np.ceil(2 * ext / g)).astype(int)
    g = float(np.max(2 * ext / n))
    axes = [(-ext[i] + (np.arange(n[i]) + 0.5) * (2 * ext[i] / n[i])) for i in range(3)]
    C = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    cell = 2 * ext / n
    rad = float(np.linalg.norm(cell) / 2)
    keep = occupancy.shape_sdf(shape)(C) <= rad
    return C[keep], rad


def spheres(part: cd.Part, mirror=False):
    C, r = _sphere_cover(json.dumps(part.shape, sort_keys=True))
    W = C @ part.R.T + part.t
    return (W @ MIRROR if mirror else W), r


def pair_distance(A: cd.Part, B: cd.Part, Rrel, hjc, clr: float, exact=False, mirror_b=False) -> dict:
    """Least surface distance between A and B (B mirrored across y = 0 when mirror_b) over the relative rotations Rrel (n, 3, 3), each a rotation of A about the HJC in B's
    neutral frame: the least over poses of the FINE_MM sampled distance (as `occupancy.component_margins`, both ways). Branch and bound, exact to that: poses are taken in
    order of a sphere-cover lower bound; a pose whose bound (spheres, then the COARSE_MM minimum less its cover) cannot beat the best fine value so far, or the clearance in
    score mode, is not refined. exact=True drops the clearance cut, so the distance is the full least even when it is above clr (the agreement gate); in score mode a
    distance at or above clr is a bound (`bounded`). Returns distance_mm, sweep_index, point_mm (B's neutral frame) and bounded."""
    Rrel = np.asarray(Rrel, float).reshape(-1, 3, 3)
    U, first, _ = _unique_rotations(Rrel)
    fB = _sdf_world(B, mirror_b)
    fA = _sdf_world(A)
    cut = np.inf if exact else clr
    cB = MIRROR @ B.t if mirror_b else B.t
    cA = hjc + (A.t - hjc) @ np.transpose(U, (0, 2, 1))
    lb = np.linalg.norm(cA - cB, axis=1) - A.radius_bound - B.radius_bound      # one bounding sphere each: the first, cheapest bound
    near = np.flatnonzero(lb < cut)
    if len(near):
        SA, ra = spheres(A)
        SB, rb = spheres(B, mirror_b)
        SAr = hjc + (SA - hjc) @ np.swapaxes(U[near], 1, 2)                   # (u, kA, 3)
        b2 = (SB * SB).sum(1)
        for c0 in range(0, len(near), 512):
            X = SAr[c0:c0 + 512]
            d2 = (X * X).sum(-1)[:, :, None] + b2[None, None, :] - 2 * (X @ SB.T)
            lb[near[c0:c0 + 512]] = np.sqrt(np.maximum(d2.min(axis=(1, 2)), 0.0)) - ra - rb
    # disjoint covers bound the separation from below; overlapping ones bound nothing about how deep the overlap is, but a signed distance is never below minus the
    # inradius of either solid, and the bounding radius is larger
    lb = np.where(lb < 0.0, -max(A.radius_bound, B.radius_bound), lb)
    order = np.argsort(lb, kind="stable")
    best = {"distance_mm": float(lb[order[0]]), "sweep_index": int(first[order[0]]), "point_mm": None, "bounded": True}
    if lb[order[0]] >= cut:
        return best
    bestv, bestk, bestpt = np.inf, None, None
    cc = cd.cover(COARSE_MM)

    def run(idx, s):
        XA = samples(A, s) - hjc
        XB = samples(B, s)
        if mirror_b:
            XB = XB @ MIRROR
        XB = XB - hjc
        out = np.empty(len(idx))
        pts = [None] * len(idx)
        for c0 in range(0, len(idx), CHUNK):
            sl = idx[c0:c0 + CHUNK]
            Us = U[sl]
            PA = hjc + XA @ np.swapaxes(Us, 1, 2)                  # A's samples rotated into B's neutral frame (row form of U x)
            PB = hjc + XB @ Us                                     # B's samples rotated into A's neutral frame (row form of U^T x)
            d1 = fB(PA.reshape(-1, 3)).reshape(len(sl), -1)
            d2 = fA(PB.reshape(-1, 3)).reshape(len(sl), -1)
            j1, j2 = d1.argmin(axis=1), d2.argmin(axis=1)
            m1, m2 = d1[np.arange(len(sl)), j1], d2[np.arange(len(sl)), j2]
            out[c0:c0 + len(sl)] = np.minimum(m1, m2)
            for k in range(len(sl)):
                # report the point in B's neutral frame: A's sample, or B's own sample
                pts[c0 + k] = PA[k, j1[k]] if m1[k] <= m2[k] else hjc + XB[j2[k]]
        return out, pts

    pos = 0
    lowest = np.inf                       # the least lower bound among poses passed over without refinement
    while pos < len(order):
        thr = min(bestv, cut)
        if lb[order[pos]] >= thr:
            break
        idx = order[pos:pos + CHUNK]
        idx = idx[lb[idx] < thr]
        pos += CHUNK
        dc, _ = run(idx, COARSE_MM)
        thr = min(bestv, cut)
        keep = dc - cc < thr
        if (~keep).any():
            lowest = min(lowest, float((dc[~keep] - cc).min()))
        idx, dc = idx[keep], dc[keep]
        if not len(idx):
            continue
        srt = np.argsort(dc, kind="stable")                    # most promising first; each refinement batch can tighten the threshold for the next
        for b0 in range(0, len(srt), REFINE_BATCH):
            ks = srt[b0:b0 + REFINE_BATCH]
            go = dc[ks] - cc < min(bestv, cut)
            if (~go).any():
                lowest = min(lowest, float((dc[ks[~go]] - cc).min()))
            ks = ks[go]
            if not len(ks):
                break
            df, pts = run(idx[ks], FINE_MM)
            j = int(np.argmin(df))
            if df[j] < bestv:
                bestv, bestk, bestpt = float(df[j]), int(idx[ks[j]]), pts[j]
    if bestk is None:
        lo = min(lowest, float(lb[order[pos]]) if pos < len(order) else np.inf)
        return {"distance_mm": float(max(lo, cut)) if not exact else float(lo), "sweep_index": best["sweep_index"], "point_mm": None, "bounded": True}
    return {"distance_mm": bestv, "sweep_index": int(first[bestk]), "point_mm": [float(x) for x in bestpt], "bounded": bool(bestv >= cut)}


def skin_margin(part: cd.Part, ctx: Context, spacing=FINE_MM) -> dict:
    X = samples(part, spacing)
    first = "pelvis" if part.level == 0 else "thigh"
    P = X if first == "pelvis" else X - ctx.kin.hjc
    sd, gap = ctx.env.skin(P, first)
    j = int(np.argmin(sd))
    zrel = float(X[j, 2] - ctx.kin.hjc[2])
    return {"margin_mm": float(sd[j]), "overrun_mm": float(gap.max()), "point_mm": [float(x) for x in P[j]], "frame": first,
            "above_hip_plane_mm": zrel, "registration_sensitive": bool(abs(zrel) <= HIP_ZONE_MM)}


# ---- the score ------------------------------------------------------------------------------------------------------------------------------------------------------

def _rel(chain, i, j):
    """Rotations of level i in level j's neutral frame over the sweep: R_j^T R_i."""
    if i == j:
        return np.eye(3)[None]
    return np.einsum("sji,sjk->sik", chain.R[j], chain.R[i])


def _term(items, key="violation"):
    items = sorted(items, key=lambda e: -e[key])
    v = float(sum(e[key] for e in items))
    return {"violation": v, "binding": items[0] if items and items[0][key] > 0 else None, "items": [e for e in items if e[key] > 0][:10]}


def jacobian_floor(cand: cd.Candidate, chain) -> dict:
    M = chain.M
    if cand.coupling is None:
        sig = chain.sigma_M
    else:
        J = M @ np.linalg.inv(np.asarray(cand.coupling, float))
        sig = np.linalg.svd(J, compute_uv=False)[:, -1]
    k = int(np.argmin(sig))
    return {"sigma_floor": float(sig[k]), "sweep_index": k}


def score(cand: cd.Candidate, ctx: Context, disabled=(), exact=False, relax=None, mask=None) -> dict:
    """`relax` replaces one limit for G-P2's relaxations, everything else held: {"t": shell mm, "wall": minimum wall mm, "clearance": part-to-part clearance mm (self and
    left hip; not the spine's), "sigma_floor": conditioning floor, "limits": {substring of a limit name: new minimum}}. `mask` restricts the sweep (a reduced range of motion)."""
    relax = relax or {}
    kin = ctx.kin
    chain = kin.chain(cand.axes)
    if mask is not None:
        chain = chain.subset(mask)
    hjc = kin.hjc
    T = float(relax.get("t", T_SHELL_MM))
    pair_clr = (lambda A, B: float(relax["clearance"])) if "clearance" in relax else (lambda A, B: max(A.clearance_mm, B.clearance_mm))
    terms = {}

    # 1 skin
    items = []
    min_margin = np.inf
    for p in cand.parts:
        m = skin_margin(p, ctx)
        min_margin = min(min_margin, m["margin_mm"])
        items.append({"part": p.name, "violation": max(0.0, T - m["margin_mm"]) + m["overrun_mm"], **m})
    terms["skin"] = _term(items)
    worst_skin = min(items, key=lambda e: e["margin_mm"]) if items else None

    # 2 self-interference
    items = []
    P = cand.parts
    for a in range(len(P)):
        for b in range(a + 1, len(P)):
            A, B = P[a], P[b]
            if cand.joined(A.name, B.name):
                continue
            clr = pair_clr(A, B)
            d = pair_distance(A, B, _rel(chain, A.level, B.level), hjc, clr, exact)
            items.append({"pair": [A.name, B.name], "levels": [A.level, B.level], "clearance_mm": clr, "violation": max(0.0, clr - d["distance_mm"]), **d})
    terms["self"] = _term(items)

    # 3 reserved space
    items = []
    for A in P:
        for S in ctx.spine:
            clr = max(A.clearance_mm, S.clearance_mm)
            d = pair_distance(A, S, _rel(chain, A.level, 0), hjc, clr, exact)
            items.append({"pair": [A.name, S.name], "clearance_mm": clr, "violation": max(0.0, clr - d["distance_mm"]), **d})
    terms["reserved"] = _term(items)

    # 4 the left hip: pelvis-fixed parts against the mirror of every pelvis-fixed part, itself included
    items = []
    P0 = [p for p in P if p.level == 0]
    for a in range(len(P0)):
        for b in range(a, len(P0)):
            A, B = P0[a], P0[b]
            clr = pair_clr(A, B)
            d = pair_distance(A, B, np.eye(3)[None], hjc, clr, exact, mirror_b=True)
            items.append({"pair": [A.name, B.name + "(mirror)"], "clearance_mm": clr, "violation": max(0.0, clr - d["distance_mm"]), **d})
    terms["left_hip"] = _term(items)

    # 5 to 8: walls, travel, conditioning, transmission
    wmin = float(relax.get("wall", WALL_MIN_MM))
    lim = [cd.Limit("wall", f"{p.name} wall", p.wall_mm, wmin, 1.0, "brief: minimum wall 3.0 mm [design, provisional]") for p in P if p.wall_mm is not None]
    for l in cand.limits:
        new = next((v for k, v in relax.get("limits", {}).items() if k in l.name), None)
        lim.append(l if new is None else cd.Limit(l.term, l.name, l.value, float(new), l.scale_mm, l.source + " (relaxed)"))
    for t in ("wall", "rom", "transmission"):
        terms[t] = _term([{"limit": l.name, "value": l.value, "minimum": l.minimum, "scale_mm": l.scale_mm, "violation": l.violation, "source": l.source} for l in lim if l.term == t])
    jf = jacobian_floor(cand, chain)
    cv = max(0.0, float(relax.get("sigma_floor", SIGMA_FLOOR)) - jf["sigma_floor"]) * COND_SCALE_MM if cand.coupling is not None else 0.0
    terms["conditioning"] = {"violation": cv, "binding": ({"sigma_floor": jf["sigma_floor"], "sweep_index": jf["sweep_index"]} if cv > 0 else None), "items": [],
                             "coupled": cand.coupling is not None, **jf}

    for t in TERMS:
        terms[t]["disabled"] = t in disabled
    total = float(sum(terms[t]["violation"] for t in TERMS if t not in disabled))
    binding = sorted([t for t in TERMS if t not in disabled and terms[t]["violation"] > 0], key=lambda t: -terms[t]["violation"])
    return {"score": total, "terms": terms, "binding_terms": binding, "binding_term": binding[0] if binding else None,
            "skin_margin_mm": float(min_margin), "skin_binding": worst_skin,
            "registration_sensitive": bool(worst_skin and worst_skin["registration_sensitive"])}
