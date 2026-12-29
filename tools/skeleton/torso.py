"""The lower torso of the published-skeleton fit (memo 112): lumbar vertebrae, discs, sacrum, hip bones and femurs, joined to the memo 108 ribcage fit.

Method. The memo 108 slice warp (fit.SliceWarp, wide rule) already places C7 to L1 and the ribcage from the skin; it is not changed. Below it:
  pelvis:  hip bones and sacrum move by one PelvisMap, fixed by three of the model's joints in the mesh posture: the two hip joint centres
           (record 0047) and the lumbosacral joint (LJC). In the sagittal plane it is a similarity (one scale, one rotation) that takes the source's
           hip-centre midpoint to Freyja's and its L5/S1 disc to the LJC; sideways it scales by the ratio of the inter-HJC widths about that midpoint.
           So the pelvis keeps its shape in side view and takes the model's pelvic tilt.
  lumbar:  L2 to L5 and the discs below L1 move by a Blend of the two maps, linear in the source's height between the L1/L2 disc (all slice warp,
           so L2 meets the memo 108 L1) and the L5/S1 disc (all pelvis map, so L5 sits on the sacrum).
  femurs:  each femur moves by a FemurMap: its head centre onto the HJC, its knee centre onto the KJC, one scale, the smallest rotation. The twist
           about the shaft is the source's, not fitted.
The joints place the pelvis; the skin only checks it (skin_depth), the reverse of the ribcage, which the skin placed and the joints checked.
"""
from __future__ import annotations

import numpy as np

from . import fit

# BodyParts3D v3.0 parts added below the memo 108 set, FMA id -> (name, group). The hip bones, sacrum and femurs are already in fit.PARTS
# (group pelvis_legs); here they get their own groups. FMA's "intervertebral disk of the Nth vertebra" is the disc below it (checked by height
# against the vertebral bodies). The source has no coccyx.
_DISCS = ["FMA13900", "FMA10458", "FMA13495"] + [f"FMA{i}" for i in range(13500, 13510)] + [f"FMA{i}" for i in range(16033, 16038)]
_DISC_LABELS = ["C7/T1"] + [f"T{i}/T{i + 1}" for i in range(1, 12)] + ["T12/L1", "L1/L2", "L2/L3", "L3/L4", "L4/L5", "L5/S1"]
PARTS = {
    "FMA13073": ("second lumbar vertebra", "lumbar"), "FMA13074": ("third lumbar vertebra", "lumbar"),
    "FMA13075": ("fourth lumbar vertebra", "lumbar"), "FMA13076": ("fifth lumbar vertebra", "lumbar"),
    **{k: (f"{lab} intervertebral disc", "discs") for k, lab in zip(_DISCS, _DISC_LABELS)},
    "FMA16586": ("right hip bone", "pelvis"), "FMA16587": ("left hip bone", "pelvis"), "FMA16202": ("sacrum", "pelvis"),
    "FMA24474": ("right femur", "femurs"), "FMA24475": ("left femur", "femurs"),
}
LUMBAR_ORDER = ["FMA13072", "FMA13073", "FMA13074", "FMA13075", "FMA13076"]          # L1 (memo 108, slice warp) to L5
PARTS_DISCS = _DISCS[:13]                  # C7/T1 to T12/L1, in order: disc i lies between fit.SPINE_ORDER[i] and [i + 1]
LUMBAR_LABELS = ["L1", "L2", "L3", "L4", "L5"]
L5_S1_DISC = "FMA16037"
ABOVE_HEAD_MM = 40.0          # the ilium's landmarks are looked for above the femoral head centre plus this (the pubis and ischium sit below)
MIDLINE_MM = 15.0             # the pubic symphysis: the hip bone's points within this of the midline


def rotation_between(a, b):
    """The smallest proper rotation taking direction a onto direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -1 + 1e-12:                                   # opposite: half a turn about any axis perpendicular to a
        p = np.eye(3)[np.argmin(np.abs(a))]
        k = np.cross(a, p)
        k /= np.linalg.norm(k)
        return 2 * np.outer(k, k) - np.eye(3)
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + K + K @ K / (1 + c)


class PelvisMap:
    """Sagittal similarity plus lateral scale (module docstring). Frame: ISB, x anterior, y up, z right."""

    def __init__(self, c_src, c_dst, scale_sagittal, tilt_deg, scale_lateral):
        self.c_src, self.c_dst = np.asarray(c_src, float), np.asarray(c_dst, float)
        self.scale_sagittal, self.tilt_deg, self.scale_lateral = float(scale_sagittal), float(tilt_deg), float(scale_lateral)
        t = np.radians(tilt_deg)
        self._R = np.array([[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]])

    @classmethod
    def from_anchors(cls, src, dst):
        """src, dst: {hjc_r, hjc_l, ljc} points. Positive tilt turns the top of the pelvis backward (counter-clockwise seen from the right)."""
        cs, cd = (src["hjc_r"] + src["hjc_l"]) / 2, (dst["hjc_r"] + dst["hjc_l"]) / 2
        us, ud = (src["ljc"] - cs)[:2], (dst["ljc"] - cd)[:2]
        tilt = np.degrees(np.arctan2(us[0] * ud[1] - us[1] * ud[0], us @ ud))
        lat = abs(dst["hjc_r"][2] - dst["hjc_l"][2]) / abs(src["hjc_r"][2] - src["hjc_l"][2])
        return cls(cs, cd, np.linalg.norm(ud) / np.linalg.norm(us), tilt, lat)

    def __call__(self, v):
        v = np.asarray(v, float)
        xy = self.c_dst[:2] + self.scale_sagittal * (v[:, :2] - self.c_src[:2]) @ self._R.T
        return np.c_[xy, self.c_dst[2] + self.scale_lateral * (v[:, 2] - self.c_src[2])]


class Blend:
    """upper(v) above y_top, lower(v) below y_bottom, and between them the two mixed linearly in the source height.

    column = (x at y_top, x at y_bottom): the source column's line on the midline. Given it, the heights are then evened out: the column's
    points get heights linear in the source height from upper's top to lower's bottom, and every point keeps the mixed map's height offset
    from the column point at its source height. Plain mixing bunches the height change where the two maps differ most."""

    def __init__(self, upper, lower, y_top, y_bottom, column=None):
        self.upper, self.lower, self.y_top, self.y_bottom = upper, lower, float(y_top), float(y_bottom)
        self.column = column
        if column is not None:
            self._h_top = float(upper(np.array([[column[0], y_top, 0.0]]))[0, 1])
            self._h_bottom = float(lower(np.array([[column[1], y_bottom, 0.0]]))[0, 1])

    def weight(self, y):
        return np.clip((self.y_top - np.asarray(y, float)) / (self.y_top - self.y_bottom), 0.0, 1.0)

    def _mix(self, v):
        w = self.weight(v[:, 1])[:, None]
        return (1 - w) * self.upper(v) + w * self.lower(v)

    def __call__(self, v):
        v = np.asarray(v, float)
        out = self._mix(v)
        if self.column is None:
            return out
        w = self.weight(v[:, 1])
        c = np.c_[self.column[0] + w * (self.column[1] - self.column[0]), v[:, 1], np.zeros(len(v))]
        inside = (w > 0) & (w < 1)
        out[inside, 1] += (self._h_top + w * (self._h_bottom - self._h_top) - self._mix(c)[:, 1])[inside]
        return out


class FemurMap:
    """Head centre onto the HJC and knee centre onto the KJC: one scale, the smallest rotation."""

    def __init__(self, head, knee, hjc, kjc):
        self.head, self.hjc = np.asarray(head, float), np.asarray(hjc, float)
        self.R = rotation_between(np.asarray(knee, float) - self.head, np.asarray(kjc, float) - self.hjc)
        self.scale = float(np.linalg.norm(np.asarray(kjc) - self.hjc) / np.linalg.norm(np.asarray(knee) - self.head))

    def __call__(self, v):
        return self.hjc + self.scale * (np.asarray(v, float) - self.head) @ self.R.T


# ---------------------------------------------------------------- landmarks on the source bones
def knee_centre(v, slab_mm=40.0):
    """A femur's knee centre: the middle of the bounding box of its lowest `slab_mm` (the two condyles)."""
    B = v[v[:, 1] < v[:, 1].min() + slab_mm]
    return (B.min(0) + B.max(0)) / 2


def hip_bone_landmarks(v, head_y):
    """ASIS, PSIS, pubic symphysis (front top of the pubis at the midline), iliac crest top and its most lateral point, from one hip bone in
    a near-upright pose: the ilium's points are those above the femoral head centre plus ABOVE_HEAD_MM."""
    il = v[v[:, 1] > head_y + ABOVE_HEAD_MM]
    mid = v[np.abs(v[:, 2]) < MIDLINE_MM]
    return {"asis": il[np.argmax(il[:, 0])], "psis": il[np.argmin(il[:, 0])], "symphysis": mid[np.argmax(mid[:, 0])],
            "crest_top": v[np.argmax(v[:, 1])], "crest_lateral": il[np.argmax(np.abs(il[:, 2]))]}


def greater_trochanter(v, top_mm=100.0):
    """The most lateral point of a femur's top `top_mm`."""
    T = v[v[:, 1] > v[:, 1].max() - top_mm]
    return T[np.argmax(np.abs(T[:, 2]))]


def height_ratio(src, dst):
    """Fitted over source vertical extent of one part."""
    return float(np.ptp(dst[:, 1]) / np.ptp(src[:, 1]))


# ---------------------------------------------------------------- skin checks
def _inside(V, F, p, d=np.array([0.5773, 0.5774, 0.5775])):
    """Parity of ray crossings from p along an oblique direction (Moller-Trumbore over every triangle)."""
    T = V[F]
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    h = np.cross(d, e2)
    a = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(a) > 1e-12
    f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = p - T[:, 0]
    u = f * np.einsum("ij,ij->i", s, h)
    q = np.cross(s, e1)
    w = f * (q @ d)
    t = f * np.einsum("ij,ij->i", e2, q)
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0)
    return bool(hit.sum() % 2)


def _point_triangle(p, A, B, C):
    """Distance from p to each triangle (A, B, C), the closest-point regions of Ericson, Real-Time Collision Detection 5.1.5."""
    ab, ac, ap = B - A, C - A, p - A
    d1, d2 = np.einsum("ij,ij->i", ab, ap), np.einsum("ij,ij->i", ac, ap)
    bp = p - B
    d3, d4 = np.einsum("ij,ij->i", ab, bp), np.einsum("ij,ij->i", ac, bp)
    cp = p - C
    d5, d6 = np.einsum("ij,ij->i", ab, cp), np.einsum("ij,ij->i", ac, cp)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = np.where(va + vb + vc == 0, 1e-30, va + vb + vc)
    v, w = vb / den, vc / den
    Q = A + ab * v[:, None] + ac * w[:, None]                                         # interior
    with np.errstate(divide="ignore", invalid="ignore"):
        cases = [
            ((d1 <= 0) & (d2 <= 0), A),
            ((d3 >= 0) & (d4 <= d3), B),
            ((d6 >= 0) & (d5 <= d6), C),
            ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + ab * (d1 / (d1 - d3))[:, None]),
            ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + ac * (d2 / (d2 - d6))[:, None]),
            ((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), B + (C - B) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None]),
        ]
    done = np.zeros(len(A), bool)          # the first matching region wins, as in the reference's if-chain
    out = Q.copy()
    for m, P in cases:
        m = m & ~done
        out[m] = P[m]
        done |= m
    return np.linalg.norm(out - p, axis=1)


def skin_depth(V, F, points, search_mm=80.0):
    """Signed distance from each point to the closed skin mesh (V, F): positive inside (the soft tissue over a bone landmark), negative outside."""
    V, F = np.asarray(V, float), np.asarray(F)
    cen = V[F].mean(1)
    out = []
    for p in np.asarray(points, float):
        near = np.linalg.norm(cen - p, axis=1) < search_mm
        r = search_mm
        while not near.any():
            r *= 2
            near = np.linalg.norm(cen - p, axis=1) < r
        d = float(_point_triangle(p, *(V[F[near]][:, k] for k in range(3))).min())
        out.append(d if _inside(V, F, p) else -d)
    return np.array(out)


# ---------------------------------------------------------------- memo 112b: three estimates of T12/L1's height that do not use the TJC
def t12_l1_from_rib10(tenth_rib_mm, src_offset_mm, scale):
    """The tenth rib's lowest point (ANSUR II tenth-rib height on her) plus the source's height from that point up to its T12/L1 disc, scaled."""
    return float(tenth_rib_mm + src_offset_mm * scale)


def t12_l1_from_proportion(ljc_y, cjc_y, src_ljc_y, src_t12_y, src_cjc_y):
    """T12/L1 at the source's own fraction of the way from L5/S1 up to C7/T1."""
    return float(ljc_y + (cjc_y - ljc_y) * (src_t12_y - src_ljc_y) / (src_cjc_y - src_ljc_y))


def t12_l1_from_lumbar_length(ljc_y, length_mm, lean_deg):
    """The LJC plus the vertical share of a lumbar column `length_mm` long (L5/S1 to T12/L1) leaning `lean_deg` from vertical."""
    return float(ljc_y + length_mm * np.cos(np.radians(lean_deg)))


# ---------------------------------------------------------------- memo 112c: the NIH 3D female pelvis
# Joe's female pelvis (NIH 3D, Visible Human female, one ASCII STL of four pieces) replaces BodyParts3D's male hip bones and sacrum. It is
# registered onto BodyParts3D's pelvis (tools/skeleton/register.py: any orientation), its hip centres and L5/S1 carried over by a local match
# (register.transfer) and the hip centres refit on its own socket surface (sphere_refine); then the PelvisMap above places it on the model's
# joints exactly as it placed the male.
NIH_PIECES = ["hip_r", "hip_l", "sacrum", "coccyx"]
NIH_PARTS = {"NIH:hip_r": ("right hip bone (NIH 3D female)", "pelvis"), "NIH:hip_l": ("left hip bone (NIH 3D female)", "pelvis"),
             "NIH:sacrum": ("sacrum (NIH 3D female)", "pelvis"), "NIH:coccyx": ("coccyx (NIH 3D female)", "pelvis")}
LANDMARK_WINDOW_MM = 45.0     # the surface matched around a landmark: about a hip socket's span; the result moves <= 3 mm over 30 to 60 mm
SPHERE_KEEP_MM = 3.0          # the socket refit keeps the points within this of the current sphere


def nih_pieces(v, f, to_bp):
    """The NIH file's four connected pieces by size (two hip bones, sacrum, coccyx), carried into BodyParts3D's frame by `to_bp`; the hip
    bones are named by side there (ISB z is right)."""
    from skeleton import geometry as g
    comps = g.components(v, f)
    if len(comps) != 4:
        raise ValueError(f"expected 4 pieces (2 hip bones, sacrum, coccyx), found {len(comps)}")
    moved = [(to_bp(cv), cf) for cv, cf in comps]
    hips = sorted(moved[:2], key=lambda p: -p[0].mean(0)[2])
    return dict(zip(NIH_PIECES, hips + moved[2:]))


def sphere_refine(P, c, r, keep=SPHERE_KEEP_MM, iters=15):
    """A socket's sphere from a starting guess: refit on the points within `keep` mm of the current sphere, `iters` times."""
    from skeleton import geometry as g
    for _ in range(iters):
        sel = P[np.abs(np.linalg.norm(P - c, axis=1) - r) < keep]
        c, r = g.sphere_fit(sel)
    return np.asarray(c), float(r)


class HipSquare:
    """The smallest turn, about the hip-centre midpoint, that puts the right-to-left hip axis along ISB z (lateral). The PelvisMap turns only
    in the side view and the model's HJCs are mirror images, so a second-source pelvis whose sockets are not level and square (its own
    asymmetry, or a yaw left by the registration) is squared first. yaw_deg is the turn about the vertical, roll_deg about the forward axis."""

    def __init__(self, hjc_r, hjc_l):
        self.c = (np.asarray(hjc_r, float) + np.asarray(hjc_l, float)) / 2
        d = np.asarray(hjc_r, float) - np.asarray(hjc_l, float)
        self.R = rotation_between(d, np.array([0.0, 0.0, 1.0]))
        self.yaw_deg = float(np.degrees(np.arctan2(d[0], d[2])))
        self.roll_deg = float(np.degrees(np.arctan2(d[1], np.hypot(d[0], d[2]))))

    def __call__(self, v):
        return (np.asarray(v, float) - self.c) @ self.R.T + self.c


def depth_behind(v) -> float:
    """How far a vertebra reaches behind its body's centre, mm: the length of its arch and spinous process."""
    return float(fit.body_centre(v)[0] - np.asarray(v)[:, 0].min())
