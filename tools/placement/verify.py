"""What is reported about a placement (body plans brief 2, sections 1 and 4): every rule's margin at the envelope oracle's own 1 mm samples, the
room left for the parts that only fill gaps, and the three proofs that a content cannot fit."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from envelope import occupancy, oracle

from . import bodies as bd

PROOF_MARGIN_MM = 2.0      # a field value read at 2 mm cell centres can miss the true maximum by half a cell's diagonal, 1.73 mm


def _names(p, k):
    b, _, _, i, mir = p
    return b.name + ("" if not b.side else " (left)" if mir else " (right)")


def margins(problem, X) -> list:
    """Every rule's verified margin at a state, least first: {rule, a, b, margin_mm, asks_slack}. A pair further than 30 mm apart is left out."""
    sp = problem.space
    B = problem.bodies(X)
    middle = lambda s: bd.core(s, 1.0)
    out, P, F, reach = [], [], [], []
    for k, (b, R, t, i, mir) in enumerate(B):
        sh = problem.shapes(X, B[k])
        P.append(np.vstack([np.zeros((0, 3))] + [f(s) + o for s, o in sh for f in ((oracle.sample_shape, middle) if problem.core else (oracle.sample_shape,))]) @ R.T + t)
        reach.append(b_reach(sh))
        e = bd.euler_deg(R)
        F.append([occupancy.shape_sdf(s, [*(t + R @ o), *e]) for s, o in sh])
    dist = lambda k, Q: np.min([f(Q) for f in F[k]], axis=0)
    wall = cKDTree(sp.cage.points()) if sp.cage is not None else None
    for k, (b, R, t, i, mir) in enumerate(B):
        name = _names(B[k], k)
        if i < 0 or not len(P[k]):
            continue
        region = problem.choices[i][X[i][2]].region
        base = sp.base(region)
        Q = P[k]
        add = lambda rule, m, other=None, asks=True: out.append({"rule": rule, "a": name, "b": other, "margin_mm": float(m), "asks_slack": asks})
        for what, c, piece, pose in sp.pieces(region):
            gap = min(float(occupancy.shape_sdf(piece, pose)(Q).min()), float(dist(k, oracle.pose_points(oracle.sample_shape(piece), pose)).min()))
            add("tool room" if b.air else "bone", gap - (0.0 if b.air else max(c, b.clearance)), what)
        if b.air:
            for cname, comp, pose in sp.spine_items:
                S = oracle.pose_points(oracle.sample_shape(comp.primitive), pose)
                add("tool room", min(float(occupancy.shape_sdf(comp.primitive, pose)(Q).min()), float(dist(k, S).min())), cname)
            continue
        add("skin", sp.seg.signed_distance(Q).min() - sp.shell)
        for cname, comp, pose in sp.spine_items:
            S = oracle.pose_points(oracle.sample_shape(comp.primitive), pose)
            gap = min(float(occupancy.shape_sdf(comp.primitive, pose)(Q).min()), float(dist(k, S).min()))
            add("spine", gap - comp.clearance_mm, cname)
        if wall is not None:
            est = sp.wall_field(Q) * (1 if base == "inside-cage" else -1)          # the grid says which samples can be the nearest; only they are measured
            W = Q[est <= est.min() + 4.0]
            inside, _ = sp.cage.at(W)
            d = wall.query(W, workers=1)[0]
            if base == "inside-cage":
                add("ribcage", np.where(inside, d, -d).min() - sp.rib_depth - sp.wall_mm(region, b.clearance))
            else:
                add("ribcage", np.where(inside, -d, d).min() - sp.wall_mm(region, b.clearance))
        if base != "hull":
            z0, z1 = sp.seg.z_top - sp.seg.length, sp.seg.z_top
            add("end planes", min(z1 - Q[:, 2].max(), Q[:, 2].min() - z0), None, False)
            if sp.plane_y is not None:
                add("shoulder plane", sp.plane_y - np.abs(Q[:, 1]).max(), None, False)
        add("planes and zones", sp.margin(region, b.clearance, Q)[1][0].min(), None, False)
    entry = {(e[3], e[4]): k for k, e in reversed(list(enumerate(B))) if e[3] >= 0 and not e[0].air}
    for h in held(problem, X):
        k = entry[h["mover"], h["mirrored"]]
        out.append({"rule": "held", "a": _names(B[k], k), "b": h["holder"], "margin_mm": h["reach_mm"] - h["gap_mm"], "asks_slack": False})
    for a in range(len(B)):
        for c in range(a + 1, len(B)):
            ba, bc = B[a][0], B[c][0]
            if ba.air and (bc.air or bc.room) or bc.air and ba.room or (ba.air or bc.air) and B[a][3:] == B[c][3:]:
                continue
            if B[a][3] < 0 and B[c][3] < 0 or bc.tenant in ba.ignores or ba.tenant in bc.ignores:
                continue
            near = lambda Q, k: Q[((Q - B[k][2]) ** 2).sum(1) < (reach[k] + 30.0) ** 2]
            Qa, Qc = near(P[a], c), near(P[c], a)
            if not len(Qa) or not len(Qc):
                continue
            gap = min(float(dist(c, Qa).min()), float(dist(a, Qc).min()))
            if gap < 30:
                air = ba.air or bc.air
                out.append({"rule": "tool room" if air else "part to part", "a": _names(B[a], a), "b": _names(B[c], c),
                            "margin_mm": gap - (0.0 if air else max(ba.clearance, bc.clearance)), "asks_slack": True})
    out.sort(key=lambda e: (e["margin_mm"], e["rule"], e["a"], e["b"] or ""))
    return out


def held(problem, X) -> list:
    """How far each held part's grip is from what holds it, measured on the holder: {mover, mirrored, holder, gap_mm, reach_mm}."""
    out = []
    for i, mir, Q in problem.held(X, 1.0):
        ch = problem.choices[i][X[i][2]]
        gaps = [(float(f(Q).min()), name) for name, f in problem.space.holders(ch.region)]
        gap, name = min(gaps)
        out.append({"mover": i, "mirrored": mir, "holder": name, "gap_mm": gap, "reach_mm": ch.reach_mm})
    return out


ZONE_TOL_MM = 1.0          # the zone and side masks are 2 mm cells, so their own-side margin is known to half a cell; end planes are exact


def slack(rows) -> float:
    """The verified slack: the least margin of the rules that ask for slack; a plane broken by more than it can be resolved to counts too."""
    soft = min((r["margin_mm"] for r in rows if r["asks_slack"]), default=np.inf)
    hard = min((r["margin_mm"] + (ZONE_TOL_MM if r["rule"] in ("planes and zones", "held") else 0.05) for r in rows if not r["asks_slack"]), default=0.0)
    return float(min(soft, hard) if hard < 0 else soft)


def binding(rows, within=0.75) -> list:
    """The rules that hold the slack down: every row within `within` mm of the least, and every plane a part rests on."""
    s = slack(rows)
    return [r for r in rows if r["margin_mm"] <= (s + within if r["asks_slack"] else min(s, 0.0) + 0.1)]


# ---- the room left ----------------------------------------------------------------------------------------------------------------------

def spread(problem, X, needs: dict) -> dict:
    """needs: zone id or "segment" -> litres of the tenants that only fill gaps. The room left in each zone inside the shell, outside every part
    grown by its clearance, the spine column and the cage wall. Zones hold their own; the segment's figure is what is left after them."""
    sp = problem.space
    seg = sp.seg
    ii = np.unravel_index(sp.idx, sp.shape)
    ok = seg.region[ii] & (seg.sd[ii] >= sp.shell)
    w = seg.zweight[ii[2]] * sp.h ** 3 / 1e6
    P = sp.P
    for b, R, t, i, mir in problem.bodies(X):
        if b.air:
            continue
        sh = problem.shapes(X, (b, R, t, i, mir))
        near = np.linalg.norm(P - t, axis=1) < b_reach(sh) + b.clearance
        k = np.flatnonzero(near & ok)
        for s, o in sh:
            d, _ = bd.sdf(s, (P[k] - t) @ R - o)
            ok[k[d < b.clearance]] = False
    for piece, pose in {repr(p): p for ch in problem.choices for c in ch for _, _, *p in sp.pieces(c.region)}.values():
        ok &= occupancy.shape_sdf(piece, pose)(P) > 0
    if sp.spine_sd is not None:
        for _, comp, pose in sp.spine_items:
            ok &= occupancy.shape_sdf(comp.primitive, pose)(P) > 0
    zones = {"segment": ok}
    if sp.cage is not None:
        inside, wall = sp.inside[ii], sp.wall[ii]
        ok &= ~(inside & (wall < sp.rib_depth))
        for code, name in {**sp.cage.codes, "in": "inside-cage"}.items():
            zones[name] = ok & inside if code == "in" else ok & ~inside & (sp.region_letter[ii] == code)
    out = {}
    used = 0.0
    for z, need in sorted(needs.items(), key=lambda e: (e[0] == "segment", e[0])):
        have = float(w[zones[z.replace("rib-cover", "rib_cover")]].sum()) - (used if z == "segment" else 0.0)
        used += need if z != "segment" else 0.0
        out[z] = {"need_l": round(need, 3), "left_l": round(have, 3), "ok": bool(have >= need)}
    return out


def b_reach(shapes) -> float:
    return max((float(np.linalg.norm(o)) + bd.reach_mm(s) for s, o in shapes), default=0.0)


# ---- proofs -----------------------------------------------------------------------------------------------------------------------------

def proofs(problem) -> list:
    """Reasons a content cannot fit, each a sentence with its numbers; empty when none is proved."""
    sp, out = problem.space, []
    for i, b in enumerate(problem.movers):
        tops = []
        for c, ch in enumerate(problem.choices[i]):
            F = np.minimum(sp.soft(ch.region, b.clearance), sp.hard(ch.region)).ravel()[sp.idx]
            ball = max(bd.ball_mm(s) for s, _ in ch.shapes)
            tops.append((float(F.max()) + PROOF_MARGIN_MM - ball, float(F.max()), ball, ch.region))
        if max(tops)[0] < 0:
            t = max(tops)
            out.append(f"{b.name}: the largest ball inside it has radius {t[2]:.1f} mm and the largest free ball in its room ({t[3]}) {t[1]:.1f} mm")
        if b.free == "slide":
            best = -np.inf
            for c in range(len(problem.choices[i])):
                for a in np.arange(b.slide[0], b.slide[1] + 0.5, 1.0):
                    best = max(best, solo_slack(problem, i, (b.R0, b.point + a * b.line, c)))
            if best + PROOF_MARGIN_MM / 2 < 0:
                out.append(f"{b.name}: nowhere on its line does it clear the skin, the spine, the cage and the fixed rooms; the best is {best:.1f} mm")
    need = sum(min(sum(bd.volume_mm3(s) for s, _ in ch.shapes) for ch in problem.choices[i]) * (2 if b.side else 1) for i, b in enumerate(problem.movers)
               if all(sp.base(ch.region) != "hull" for ch in problem.choices[i])) / 1e6
    room = sp.litres((sp.skin >= 0) & (sp.hard("any") >= -sp.h))
    if need > room:
        out.append(f"the parts' bare volume is {need:.2f} l and the room is {room:.2f} l")
    return out


def solo_slack(problem, i, pose) -> float:
    """The sampled slack of one mover at a pose with only the fixed things around it."""
    return type(problem)(problem.space, [problem.movers[i]], [problem.choices[i]], problem.statics).slack([pose])
