"""Fit a published skeleton (BodyParts3D) to Freyja's body mesh, slice by slice (memo 108).

Method. Heights map piecewise-linearly through three joint heights (the hip centres, T12/L1 to the TJC, C7/T1 to the CJC), extended past the ends with
the end slopes. At every 10 mm station of Freyja's height, both skins are cut and their torso loops read: the front and back of the midline and the
half-width. A bone point at that station then moves by a slice affine map: its x scales about the midline centre by the ratio of the two midline
depths and shifts to Freyja's centre (this also carries the posture's forward lean), its z scales by the ratio of the half-widths. The station values
are smoothed over a 60 mm window. Where an arm merges with the torso loop (half-width over ARM_HALFWIDTH_MM) the half-width is not the torso's, and
the lateral scale comes from one of two rules, which bracket the answer:
  narrow: hold the last scale measured below the merge;
  wide:   on BodyParts3D, the torso half-width is the bones' half-width plus the lateral soft tissue measured below the merge; on Freyja, her own
          half-width while her arms are still separate, held above that.
The joint centres are not used to place anything sideways or front-to-back, so the fitted vertebrae are an independent check of the CJC and TJC.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import geometry as g

ARM_HALFWIDTH_MM = 175.0      # a torso loop wider than this has an arm merged in (arm-free torso half-widths: Freyja <= 164, BodyParts3D <= 166 mm)
SMOOTH_STATIONS = 6           # 60 mm at 10 mm stations: about two rib spacings, so one rib's section does not set a station alone

# BodyParts3D v3.0 (20110915) parts used, FMA id -> (name, group). Groups: the cage (ribs, cartilage, sternum), the spine (C7 to L1), and context.
PARTS = {
    "BP24": ("left costal cartilage", "cartilage"), "BP28": ("right costal cartilage", "cartilage"),
    "FMA7486": ("manubrium", "sternum"), "FMA7487": ("body of sternum", "sternum"), "FMA7488": ("xiphoid process", "sternum"),
    "FMA12525": ("seventh cervical vertebra", "spine"), "FMA9165": ("first thoracic vertebra", "spine"),
    "FMA9187": ("second thoracic vertebra", "spine"), "FMA9209": ("third thoracic vertebra", "spine"),
    "FMA9248": ("fourth thoracic vertebra", "spine"), "FMA9922": ("fifth thoracic vertebra", "spine"),
    "FMA9945": ("sixth thoracic vertebra", "spine"), "FMA9968": ("seventh thoracic vertebra", "spine"),
    "FMA9991": ("eighth thoracic vertebra", "spine"), "FMA10014": ("ninth thoracic vertebra", "spine"),
    "FMA10037": ("tenth thoracic vertebra", "spine"), "FMA10059": ("eleventh thoracic vertebra", "spine"),
    "FMA10081": ("twelfth thoracic vertebra", "spine"), "FMA13072": ("first lumbar vertebra", "spine"),
    "FMA7857": ("right first rib", "ribs"), "FMA7882": ("right second rib", "ribs"), "FMA7909": ("right third rib", "ribs"),
    "FMA7957": ("right fourth rib", "ribs"), "FMA8066": ("right fifth rib", "ribs"), "FMA8175": ("right sixth rib", "ribs"),
    "FMA8229": ("right seventh rib", "ribs"), "FMA8283": ("right eighth rib", "ribs"), "FMA8364": ("right ninth rib", "ribs"),
    "FMA8445": ("right tenth rib", "ribs"), "FMA8531": ("right eleventh rib", "ribs"), "FMA8533": ("right twelfth rib", "ribs"),
    "FMA7987": ("left first rib", "ribs"), "FMA8012": ("left second rib", "ribs"), "FMA8039": ("left third rib", "ribs"),
    "FMA8148": ("left fourth rib", "ribs"), "FMA8093": ("left fifth rib", "ribs"), "FMA8202": ("left sixth rib", "ribs"),
    "FMA8256": ("left seventh rib", "ribs"), "FMA8310": ("left eighth rib", "ribs"), "FMA8391": ("left ninth rib", "ribs"),
    "FMA8472": ("left tenth rib", "ribs"), "FMA8532": ("left eleventh rib", "ribs"), "FMA8534": ("left twelfth rib", "ribs"),
    "FMA7875": ("right first costal cartilage", "cartilage"), "FMA7886": ("right second costal cartilage", "cartilage"),
    "FMA7913": ("right third costal cartilage", "cartilage"), "FMA7976": ("right fourth costal cartilage", "cartilage"),
    "FMA8070": ("right fifth costal cartilage", "cartilage"), "FMA8194": ("right sixth costal cartilage", "cartilage"),
    "FMA8248": ("right seventh costal cartilage", "cartilage"),
    "FMA8005": ("left first costal cartilage", "cartilage"), "FMA8031": ("left second costal cartilage", "cartilage"),
    "FMA8058": ("left third costal cartilage", "cartilage"), "FMA8167": ("left fourth costal cartilage", "cartilage"),
    "FMA8112": ("left fifth costal cartilage", "cartilage"), "FMA8221": ("left sixth costal cartilage", "cartilage"),
    "FMA8275": ("left seventh costal cartilage", "cartilage"),
    "FMA13322": ("right clavicle", "girdle"), "FMA13323": ("left clavicle", "girdle"),
    "FMA13395": ("right scapula", "girdle"), "FMA13396": ("left scapula", "girdle"),
    "FMA23130": ("right humerus", "arm"), "FMA23131": ("left humerus", "arm"),
    "FMA24474": ("right femur", "pelvis_legs"), "FMA24475": ("left femur", "pelvis_legs"),
    "FMA16586": ("right hip bone", "pelvis_legs"), "FMA16587": ("left hip bone", "pelvis_legs"), "FMA16202": ("sacrum", "pelvis_legs"),
    "FMA7163": ("skin", "skin"),
}
CAGE = ("ribs", "cartilage", "sternum")
FRAME = CAGE + ("spine",)
SPINE_ORDER = ["FMA12525", "FMA9165", "FMA9187", "FMA9209", "FMA9248", "FMA9922", "FMA9945", "FMA9968", "FMA9991", "FMA10014", "FMA10037",
               "FMA10059", "FMA10081", "FMA13072"]
SPINE_LABELS = ["C7"] + [f"T{i}" for i in range(1, 13)] + ["L1"]


# ---------------------------------------------------------------- landmarks on the source skeleton
def body_centre(v):
    """A vertebral body's centroid: the vertices in the front 35 % of the bone's AP extent within 25 mm of the midline."""
    x0, x1 = v[:, 0].min(), v[:, 0].max()
    B = v[(v[:, 0] > x1 - 0.35 * (x1 - x0)) & (np.abs(v[:, 2]) < 25)]
    return B.mean(0)


def head_centre(v, depth=60.0, keep_mm=2.0):
    """Centre of a long bone's proximal head (femur, humerus): a sphere through the top `depth` mm, refit five times on the points within
    `keep_mm` of the sphere (the trochanters and tubercles fall away)."""
    P = v[v[:, 1] > v[:, 1].max() - depth]
    c, r = g.sphere_fit(P[np.abs(P[:, 2]) < np.median(np.abs(P[:, 2]))])
    for _ in range(5):
        c, r = g.sphere_fit(P[np.abs(np.linalg.norm(P - c, axis=1) - r) < keep_mm])
    return c, r


def disc_centres(parts):
    """C7/T1 and T12/L1: midpoints of the adjacent vertebral body centres."""
    bc = {k: body_centre(parts[k][0]) for k in ("FMA12525", "FMA9165", "FMA10081", "FMA13072")}
    return {"c7_t1": (bc["FMA12525"] + bc["FMA9165"]) / 2, "t12_l1": (bc["FMA10081"] + bc["FMA13072"]) / 2}


# ---------------------------------------------------------------- the fit
@dataclass
class HeightMap:
    """Piecewise-linear source height (bp) -> Freyja height (fr) through matched landmarks, the end slopes carried past the ends."""
    bp: list
    fr: list

    def _map(self, y, a, b):
        a, b, y = np.asarray(a, float), np.asarray(b, float), np.asarray(y, float)
        lo = (b[1] - b[0]) / (a[1] - a[0])
        hi = (b[-1] - b[-2]) / (a[-1] - a[-2])
        return np.where(y > a[-1], b[-1] + (y - a[-1]) * hi, np.where(y < a[0], b[0] + (y - a[0]) * lo, np.interp(y, a, b)))

    def b2f(self, y):
        return self._map(y, self.bp, self.fr)

    def f2b(self, y):
        return self._map(y, self.fr, self.bp)


def stations(fr_skin, bp_skin, bp_bones, hmap, heights):
    """Per Freyja height: rows of (hf, hb, front_f, back_f, front_b, back_b, halfwidth_f, halfwidth_b, bones_halfwidth_b)."""
    rows = []
    for hf in heights:
        hb = float(hmap.f2b(hf))
        Lf, Lb = g.torso_loop(*fr_skin, hf), g.torso_loop(*bp_skin, hb)
        if Lf is None or Lb is None:
            continue
        Q = bp_bones[np.abs(bp_bones[:, 1] - hb) < 5] if len(bp_bones) else bp_bones
        rows.append([hf, hb, *g.midline_extent(Lf), *g.midline_extent(Lb), np.abs(Lf[:, 1]).max(), np.abs(Lb[:, 1]).max(),
                     np.abs(Q[:, 2]).max() if len(Q) else np.nan])
    return np.array(rows)


def _smooth(y, w):
    if w <= 1:
        return y
    yp = np.r_[np.full(w // 2, y[0]), y, np.full(w - 1 - w // 2, y[-1])]
    return np.convolve(yp, np.ones(w) / w, "valid")


def _leading_run(ok):
    """Index of the last station of the first run of valid stations (the arm-free stations from the bottom)."""
    idx = np.flatnonzero(ok)
    if not len(idx):
        raise ValueError("no arm-free station")
    first = idx[0]
    bad = np.flatnonzero(~ok[first:])
    return first + (bad[0] - 1 if len(bad) else len(ok) - 1 - first)


class SliceWarp:
    """The slice affine map from the source skeleton to Freyja (module docstring). lateral: measured | narrow | wide."""

    def __init__(self, st, hmap, czb, lateral="wide", smooth=SMOOTH_STATIONS, arm_halfwidth=ARM_HALFWIDTH_MM):
        hf, hb, ff, bf, fb, bb, hwf, hwb, bones_hw = st.T
        self.hmap, self.czb, self.hf = hmap, czb, hf
        sx, cxf, cxb = (ff - bf) / (fb - bb), (ff + bf) / 2, (fb + bb) / 2
        sz = hwf / hwb
        self.notes = {}
        if lateral != "measured":
            both = (hwf < arm_halfwidth) & (hwb < arm_halfwidth)
            last = _leading_run(both)
            i = np.arange(len(hf))
            self.notes["last_arm_free_station_mm"] = float(hf[last])
            if lateral == "narrow":
                sz = np.where(i <= last, sz, sz[last])
            elif lateral == "wide":
                lo = np.flatnonzero(both)[0]
                dlat = float(np.nanmean((hwb - bones_hw)[lo:last + 1]))
                lastf = _leading_run(hwf < arm_halfwidth)
                wide = hwf / (bones_hw + dlat)
                sz = np.where(i <= last, sz, np.where(i <= lastf, wide, wide[lastf]))
                self.notes.update(lateral_soft_tissue_source_mm=dlat, last_freyja_arm_free_station_mm=float(hf[lastf]))
            else:
                raise ValueError(lateral)
        self.s = {k: _smooth(np.asarray(v, float), smooth) for k, v in dict(sx=sx, sz=sz, cxf=cxf, cxb=cxb).items()}

    def __call__(self, v):
        v = np.asarray(v, float)
        y = self.hmap.b2f(v[:, 1])
        at = {k: np.interp(y, self.hf, s) for k, s in self.s.items()}
        return np.c_[at["cxf"] + at["sx"] * (v[:, 0] - at["cxb"]), y, at["sz"] * (v[:, 2] - self.czb)]


# ---------------------------------------------------------------- checks after the fit
def soft_tissue(skin, bone_points, heights, angles_deg=(0, 30, 60, 90, 120, 150, 180), half=4.0, cone_deg=4.0):
    """Radial skin-to-bone depth (mm) at each station and angle: the skin loop's radius minus the outermost bone point's radius in a narrow cone
    about that angle, from the loop's centroid on the midline. nan where no bone lies in the cone."""
    out = {}
    th = np.radians(angles_deg)
    for h in heights:
        L = g.torso_loop(*skin, h)
        Q = bone_points[np.abs(bone_points[:, 1] - h) < half]
        if L is None or not len(Q):
            continue
        c = np.array([L[:, 0].mean(), 0.0])
        ang, rad = np.arctan2(Q[:, 2], Q[:, 0] - c[0]), np.hypot(Q[:, 0] - c[0], Q[:, 2])
        for a, t, r in zip(angles_deg, th, g.polar(L, c, th)):
            m = np.abs(np.angle(np.exp(1j * (ang - t)))) < np.radians(cone_deg)
            out[(float(h), a)] = float(r - rad[m].max()) if m.any() else float("nan")
    return out
