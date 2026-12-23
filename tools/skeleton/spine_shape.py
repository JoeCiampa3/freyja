"""The shape measures of the pose table (memo 130c, Joe's question of 2026-12-18): how much of the machine-against-human skin difference is
visible shape, and how much is the upper body sitting somewhere else, which the hips and legs could make up. Memo 130's vertex metric
compares the same skin vertex on both bodies, so it counts a rigid offset of the whole upper body as difference even where the outline
matches. Three measures, for each spring set and for the ideal-sharing machine:

  surface     for each machine back, waist and front vertex, the distance to the nearest point on the human's trunk surface (triangles, not
              vertices), and the reverse (each human vertex to the machine's surface); max and p95 per region, as for the vertex metric.
  matched     the whole machine body (pelvis and everything) moved by the rigid transform that best fits its thorax skin onto the human's
              (least squares over the thorax vertices, which correspond one to one: Kabsch); then the vertex metric and the surface distance
              again. The transform is named by the shift of the thorax centroid (mm, workbench axes) and the turn about it (deg, rotation
              vector in workbench axes: about x, the lateral bend axis; about y, the twist axis; about z, the flexion axis).
  silhouette  the outline of each trunk seen from the side (from her right, along z) and from behind (along x), rasterised at 0.25 mm and
              resampled as 2D curves at 1 mm; the largest gap between the two outlines along the back (side view) and along the sides
              (behind view): the larger of the two one-way maxima, from each body's measured portion to the other's whole outline.

Rules [design, fixed before results, memo 130c]:
  The trunk is memo 130's measured set (the vertices whose largest memo-127 body weight is the abdomen's or the thorax's). The silhouette
  is drawn from the quads with all four vertices in the trunk or the head and neck (which ride T1 in both bodies); the arms and legs are
  left out, because from behind the abducted arms cover the flanks (upper arm inner edge |z| 153 mm against the trunk's 187). Its cut
  (the edges of those quads used once: the arm holes and the hips) is no body outline: outline points labelled with a cut vertex are not
  measured from, nor are those labelled with a head or neck vertex. [The head and neck were added after the first results, memo 130c:
  with the trunk cut at the neck, the back outline's largest gaps sat on that false end.] The surface target is the trunk and one ring of quads past it (any vertex in the set), so that vertices at the trunk's
  edge find their true neighbourhood. Quads are split on their first diagonal (0, 1, 2), (0, 2, 3).
  An outline point takes the label of the nearest projected trunk vertex of its own body (2D). Side view: measured where that vertex is
  in memo 130's back region. Behind view: measured where it is in the flank sector, 45 to 135 deg from straight ahead about the level
  centre line at its height (memo 130's waist sector without the waist's height band) and below the armpit (the lowest arm-hole cut
  vertex at rest), and where the outline faces sideways, its outward normal within 45 deg of horizontal. [Both limits were added after
  the first results, memo 130c: the sector alone took in the shoulder tops, so at the forward bends the "side" gap was the upper back
  curling over the top; with the facing rule alone it was the sides of the neck's base.]
  The thorax for the fit: the vertices whose largest body weight is the thorax's.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
from scipy import ndimage

PIXEL_MM = 0.25            # raster pixel: each outline is placed within about half a pixel
CURVE_MM = 1.0             # the outline curves as drawn
QUERY_MM = 0.25            # spacing of the outline points measured from
DENSE_MM = 0.05            # spacing of the target outline (nearest-point error at most half of it)
PAD_PX = 8
BLUR_PX = 1.0              # Gaussian sigma before tracing, in pixels
VIEWS = {"side": {"axes": (0, 1), "portion": "back", "sideways_only": False, "what": "from her right, along z: x anterior to the right, y up"},
         "behind": {"axes": (2, 1), "portion": "flank", "sideways_only": True, "what": "from behind, along x: z (her right) to the right, y up"}}
TANGENT_MM = 2.0
SIDEWAYS_DEG = 45.0        # behind view: an outline point is on the side where its outward normal is within this of horizontal
SURFACE_WAYS = ("machine_to_human", "human_to_machine")
FIGURE_POSES = ["forward 20", "forward 40", "side 30 right", "twist 20 left", "hang lean 60", "walking peak"]
FIGURE_SETS = ["off", "stock", "couple", "ideal"]
FIGURE_LABELS = {"off": "No springs", "stock": "Stock springs", "couple": "Balanced units", "ideal": "Ideal sharing (rigid T1-T8 only)"}
HUMAN_INK, MACHINE_INK, TEXT_INK, MUTED_INK = "#f47230", "#257de0", "#191919", "#666666"    # dataviz reference slots 2 and 1, text inks


# ------------------------------------------------------------------------------------------------------------------------- surface

def triangles(quads) -> np.ndarray:
    """Each quad split on its first diagonal; triangles with a repeated vertex (a degenerate quad's half) dropped."""
    Q = np.asarray(quads, int)
    T = np.stack([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]], 1).reshape(-1, 3) if Q.shape[1] == 4 else Q
    ok = (T[:, 0] != T[:, 1]) & (T[:, 1] != T[:, 2]) & (T[:, 0] != T[:, 2])
    return T[ok]


def closest_points(P, A, B, C) -> np.ndarray:
    """The closest point on triangle (A[i], B[i], C[i]) to P[i] (Ericson, Real-Time Collision Detection 5.1.5, by Voronoi region)."""
    ab, ac, ap = B - A, C - A, P - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = P - B
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = P - C
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    out = np.empty_like(P)
    done = np.zeros(len(P), bool)

    def put(m, q):
        m = m & ~done
        out[m] = q[m]
        done[m] = True

    with np.errstate(divide="ignore", invalid="ignore"):
        put((d1 <= 0) & (d2 <= 0), A)
        put((d3 >= 0) & (d4 <= d3), B)
        put((d6 >= 0) & (d5 <= d6), C)
        put((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + (d1 / (d1 - d3))[:, None] * ab)
        put((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + (d2 / (d2 - d6))[:, None] * ac)
        put((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), B + ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None] * (C - B))
        den = 1.0 / (va + vb + vc)
        put(np.ones(len(P), bool), A + (vb * den)[:, None] * ab + (vc * den)[:, None] * ac)
    return out


def surface_distance(P, V, T) -> np.ndarray:
    """Distance from each point P[i] to the surface of triangles T over vertices V. Exact: the candidates are every triangle whose centroid
    lies within (nearest vertex distance + the largest centroid-to-corner radius) of the point, which contains the nearest triangle."""
    from scipy.spatial import cKDTree
    P = np.asarray(P, float)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    cen = (A + B + C) / 3.0
    rad = max(float(np.linalg.norm(X - cen, axis=1).max()) for X in (A, B, C))
    dv, _ = cKDTree(V[np.unique(T)]).query(P)
    lists = cKDTree(cen).query_ball_point(P, dv + rad + 1e-9)
    qi = np.concatenate([np.full(len(c), i) for i, c in enumerate(lists)])
    ti = np.concatenate([np.asarray(c, int) for c in lists])
    d = np.linalg.norm(closest_points(P[qi], A[ti], B[ti], C[ti]) - P[qi], axis=1)
    out = np.full(len(P), np.inf)
    np.minimum.at(out, qi, d)
    return out


def stats(d: np.ndarray, masks: dict) -> dict:
    """{region: {max_mm, p95_mm, vertices}} of the per-vertex values d (memo 130's form)."""
    out = {}
    for k, m in masks.items():
        out[k] = {"max_mm": float(d[m].max()) if m.any() else 0.0, "p95_mm": float(np.percentile(d[m], 95)) if m.any() else 0.0,
                  "vertices": int(m.sum())}
    return out


# ------------------------------------------------------------------------------------------------------------------------- the thorax fit

def rigid_fit(A: np.ndarray, B: np.ndarray) -> dict:
    """The rotation R and centroids that best carry the points A onto their partners B in least squares (Kabsch): p -> R (p - ca) + cb."""
    ca, cb = A.mean(0), B.mean(0)
    U, _, Wt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1.0, 1.0, float(np.sign(np.linalg.det(Wt.T @ U.T)))])
    return {"R": Wt.T @ D @ U.T, "ca": ca, "cb": cb}


def apply_fit(fit: dict, X: np.ndarray) -> np.ndarray:
    return (X - fit["ca"]) @ fit["R"].T + fit["cb"]


def fit_numbers(fit: dict) -> dict:
    """The transform by name: the thorax centroid's shift (mm) and the turn about it (deg; rotation vector in workbench axes)."""
    from scipy.spatial.transform import Rotation
    rv = Rotation.from_matrix(fit["R"]).as_rotvec(degrees=True)
    s = fit["cb"] - fit["ca"]
    return {"shift_mm": [float(c) for c in s], "shift_norm_mm": float(np.linalg.norm(s)), "rotation_vector_deg": [float(c) for c in rv],
            "rotation_deg": float(np.linalg.norm(rv))}


# ------------------------------------------------------------------------------------------------------------------------- the silhouette

def resample(c: np.ndarray, step: float) -> np.ndarray:
    """Points every `step` mm of arc length along the polyline c (n, 2)."""
    s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
    k = np.arange(0.0, s[-1], step)
    return np.stack([np.interp(k, s, c[:, 0]), np.interp(k, s, c[:, 1])], 1)


def fill(Q: np.ndarray, T: np.ndarray, shape: tuple, chunk: int = 256) -> np.ndarray:
    """A boolean image (rows: axis 1, columns: axis 0) of the pixels whose centre (i, j) lies in any 2D triangle Q[T] (pixel units), edges
    included, so triangles sharing an edge leave no seam. Triangles with no area (edge-on) cover nothing."""
    img = np.zeros(shape[::-1], bool)
    A, B, C = Q[T[:, 0]], Q[T[:, 1]], Q[T[:, 2]]
    area = (B[:, 0] - A[:, 0]) * (C[:, 1] - A[:, 1]) - (B[:, 1] - A[:, 1]) * (C[:, 0] - A[:, 0])
    flip = area < 0
    B, C = np.where(flip[:, None], C, B), np.where(flip[:, None], B, C)
    ok = np.abs(area) > 1e-12
    A, B, C = A[ok], B[ok], C[ok]
    lo = np.floor(np.minimum(np.minimum(A, B), C)).astype(int)
    hi = np.ceil(np.maximum(np.maximum(A, B), C)).astype(int)
    size = (hi - lo).max(1)
    order = np.argsort(size, kind="stable")                    # chunks of like size: each is padded only to its own largest box
    A, B, C, lo, size = A[order], B[order], C[order], lo[order], size[order]
    for s in range(0, len(A), chunk):
        a, b, c, l0 = A[s:s + chunk], B[s:s + chunk], C[s:s + chunk], lo[s:s + chunk]
        w = int(size[s:s + chunk].max()) + 1
        g = np.arange(w)
        x = (l0[:, 0, None, None] + g[None, None, :]).astype(float)          # (k, 1, w)
        y = (l0[:, 1, None, None] + g[None, :, None]).astype(float)          # (k, w, 1)
        inside = np.ones((len(a), w, w), bool)
        for p, q in ((a, b), (b, c), (c, a)):
            e = (q[:, 0, None, None] - p[:, 0, None, None]) * (y - p[:, 1, None, None]) \
                - (q[:, 1, None, None] - p[:, 1, None, None]) * (x - p[:, 0, None, None])
            inside &= e >= -1e-9
        k, jj, ii = np.nonzero(inside)
        X, Y = l0[k, 0] + ii, l0[k, 1] + jj
        good = (X >= 0) & (X < shape[0]) & (Y >= 0) & (Y < shape[1])
        img[Y[good], X[good]] = True
    return img


def raster_outline(P: np.ndarray, T: np.ndarray, px: float = PIXEL_MM) -> np.ndarray:
    """The outer outline (closed polyline, mm) of the union of the 2D triangles P[T]: pixel centres tested exactly at `px`, traced at the
    half level, so the outline lies within half a pixel of the true edge."""
    import contourpy
    used = np.unique(T)
    lo = P[used].min(0) - PAD_PX * px
    n = np.ceil((P[used].max(0) + PAD_PX * px - lo) / px).astype(int)
    Q = (P - lo) / px - 0.5                    # pixel i's centre at lo + (i + 0.5) px
    img = fill(Q, T, (int(n[0]), int(n[1])))
    # a one-pixel Gaussian before tracing: the binary image's staircase would run the curve about 5 % long (a circle: 663 against 628 mm);
    # the blur keeps a straight edge's half level where it was and rounds corners within about a pixel
    z = ndimage.gaussian_filter(img.astype(float), BLUR_PX, mode="constant")
    lines = contourpy.contour_generator(z=z, line_type="Separate").lines(0.5)

    def area(c):
        return 0.5 * abs(float(np.dot(c[:, 0], np.roll(c[:, 1], 1)) - np.dot(c[:, 1], np.roll(c[:, 0], 1))))

    c = max(lines, key=area)
    return lo + (c + 0.5) * px


class Outline:
    """One body's trunk seen in one view: the outline, its points measured from (labelled by the nearest projected trunk vertex: in the
    view's portion and not on the cut) and the dense outline others are measured to."""

    def __init__(self, V: np.ndarray, T: np.ndarray, view: str, keep: np.ndarray, cut: np.ndarray):
        from scipy.spatial import cKDTree
        ax = list(VIEWS[view]["axes"])
        P = np.asarray(V, float)[:, ax]
        self.view = view
        self.curve = raster_outline(P, T)
        self.dense = resample(self.curve, DENSE_MM)
        self.tree = cKDTree(self.dense)
        q = resample(self.curve, QUERY_MM)
        used = np.unique(T)
        _, k = cKDTree(P[used]).query(q)
        vid = used[k]
        m = keep[vid] & ~cut[vid]
        if VIEWS[view]["sideways_only"]:
            h = int(round(TANGENT_MM / QUERY_MM))                 # the tangent over a chord of 2 TANGENT_MM (pixel wobble turns a short one)
            t = np.roll(q, -h, 0) - np.roll(q, h, 0)             # the normal is it turned, so |n_h| = |t_v|, |n_v| = |t_h|
            m &= np.abs(t[:, 1]) >= np.abs(t[:, 0]) * np.tan(np.radians(90.0 - SIDEWAYS_DEG))
        self.query, self.measured = q, m

    def at(self, step: float = CURVE_MM) -> np.ndarray:
        return resample(self.curve, step)

    def distance(self, Q: np.ndarray) -> np.ndarray:
        return self.tree.query(Q)[0] if len(Q) else np.zeros(0)


GAP_DECIMALS = 4                 # the pose table's rounding of mm (spine_diff._r): a gap that is 0 at it is no gap


def silhouette_gap(a: Outline, b: Outline) -> dict:
    """The largest gap between two outlines over their measured portions: a (the machine) to b's whole outline and b (the human) to a's;
    the gap is the larger, placed where it occurs. A gap of 0 has no place (at_mm and on are None): float noise would pick the point."""
    qa, qb = a.query[a.measured], b.query[b.measured]
    da, db = b.distance(qa), a.distance(qb)
    ma = float(da.max()) if len(da) else 0.0
    mb = float(db.max()) if len(db) else 0.0
    if round(max(ma, mb), GAP_DECIMALS) == 0.0:
        at, on = None, None
    elif ma >= mb:
        at, on = qa[int(np.argmax(da))], "machine"
    else:
        at, on = qb[int(np.argmax(db))], "human"
    return {"gap_mm": max(ma, mb), "machine_to_human_mm": ma, "human_to_machine_mm": mb,
            "at_mm": None if at is None else [float(c) for c in at], "on": on, "points": [int(len(qa)), int(len(qb))]}


# ------------------------------------------------------------------------------------------------------------------------- the trunk

class Trunk:
    """The trunk's meshes and labels, once: the silhouette triangles, the surface target, the cut, the thorax, the portions."""

    def __init__(self, quads, measured: np.ndarray, thorax: np.ndarray, masks: dict, flank: np.ndarray, head: np.ndarray,
                 arm: np.ndarray, rest: np.ndarray):
        Q = np.asarray(quads, int)
        inside = Q[(measured | head)[Q].all(1)]
        self.sil = triangles(inside)
        self.target = triangles(Q[measured[Q].any(1)])
        edges = Counter()
        for q in inside:
            for a, b in zip(q, np.roll(q, -1)):
                edges[(min(a, b), max(a, b))] += 1
        self.cut = np.zeros(len(measured), bool)
        for (a, b), c in edges.items():
            if c == 1:
                self.cut[[a, b]] = True
        self.idx = np.flatnonzero(measured)
        self.masks = masks
        self.masks_idx = {k: m[self.idx] for k, m in masks.items()}
        self.thorax = thorax
        # the armpit: the lowest arm-hole cut vertex at rest (a cut vertex sharing a quad with an upper-arm vertex); the flank ends there
        hole = np.zeros(len(measured), bool)
        near = Q[arm[Q].any(1)]
        hole[near.ravel()] = True
        hole &= self.cut
        self.armpit_mm = float(rest[hole, 1].min())
        self.keep = {"side": masks["back"], "behind": flank & (rest[:, 1] < self.armpit_mm)}
        self.counts = {"silhouette_quads": int(len(inside)), "silhouette_triangles": int(len(self.sil)),
                       "target_triangles": int(len(self.target)), "cut_vertices": int(self.cut.sum()),
                       "thorax_vertices": int(thorax.sum()), "flank_vertices": int(flank.sum()), "head_and_neck_vertices": int(head.sum()),
                       "armpit_height_mm": self.armpit_mm, "flank_below_armpit_vertices": int(self.keep["behind"].sum())}

    def outlines(self, V: np.ndarray) -> dict:
        return {v: Outline(V, self.sil, v, self.keep[v], self.cut) for v in VIEWS}

    def surface(self, Vm: np.ndarray, Vh: np.ndarray) -> dict:
        return {"machine_to_human": stats(surface_distance(Vm[self.idx], Vh, self.target), self.masks_idx),
                "human_to_machine": stats(surface_distance(Vh[self.idx], Vm, self.target), self.masks_idx)}

    def block(self, Vm: np.ndarray, Vh: np.ndarray, human: dict) -> dict:
        """The three measures for one machine skin Vm against the human skin Vh (whose outlines are `human`)."""
        fit = rigid_fit(Vm[self.thorax], Vh[self.thorax])
        Vf = apply_fit(fit, Vm)
        rms = lambda X: float(np.sqrt((np.linalg.norm(X[self.thorax] - Vh[self.thorax], axis=1) ** 2).mean()))  # noqa: E731
        mine = self.outlines(Vm)
        return {"surface": self.surface(Vm, Vh),
                "matched_chest": {"transform": fit_numbers(fit), "thorax_rms_mm": {"before": rms(Vm), "after": rms(Vf)},
                                  "skin": stats(np.linalg.norm(Vf - Vh, axis=1), self.masks), "surface": self.surface(Vf, Vh)},
                "silhouette": {v: silhouette_gap(mine[v], human[v]) for v in VIEWS}}


MEASURES = {
    "surface": {"what": "each machine back, waist and front vertex to the nearest point on the human's trunk surface (machine_to_human), "
                        "and each human vertex to the machine's (human_to_machine); max and p95 per region",
                "target": "the quads with any vertex in the measured set (the trunk and one ring past it), split on their first diagonal"},
    "matched_chest": {"what": "the whole machine body moved by the least-squares rigid fit (Kabsch) of its thorax vertices onto the human's, "
                              "then the vertex metric (skin) and the surface distance again",
                      "transform": "p -> R (p - machine thorax centroid) + human thorax centroid: shift_mm is the centroid's shift, "
                                   "rotation_vector_deg the turn about it (workbench x, y, z: lateral bend, twist, flexion axes)"},
    "silhouette": {"what": "the trunk's outline from the side (portion: back) and from behind (portion: the flanks); gap_mm is the larger of "
                           "the two one-way maxima from a body's measured outline points to the other's whole outline",
                   "views": {k: v["what"] for k, v in VIEWS.items()}, "pixel_mm": PIXEL_MM, "curve_step_mm": CURVE_MM,
                   "query_step_mm": QUERY_MM, "dense_step_mm": DENSE_MM,
                   "mesh": "the quads with every vertex in the trunk or the head and neck; the arms and legs left out",
                   "portions": "an outline point takes the label of the nearest projected silhouette vertex of its own body; side: memo 130's "
                               "back region; behind: the flank sector 45 to 135 deg from straight ahead below the armpit, where the outline's "
                               "outward normal is within 45 deg of horizontal; never a cut, head or neck vertex",
                   "sideways_deg": SIDEWAYS_DEG},
}
