"""The female torso, collarbones, shoulder blades and upper arms placed inside Freyja's inner skin (memo 172), and her shoulder joint read off them.

Source: the Visible Human Female's CT bones on BodyParts3D's triangles (data/skeleton/ATTRIBUTION.md), one STL per part id, already in the workbench axes
(x forward, y up, z right, mm). Right side only for the paired bones here; the caller mirrors them.

Torso: heights are linear through her T12/L1 and C7/T1 discs. A bone point's x moves with the ratio of the two midline depths, as in fit.SliceWarp. Sideways
the cage keeps the height map's scale, her own proportions, unless Freyja's torso is too narrow: then the ribs stop MUSCLE_MM + COVER_MM inside the skin. The
arms hide the torso's width above the last arm-free height, where the scale is held.

Shoulder: the collarbone turns about the breastbone's joint, the shoulder blade hangs on the collarbone's outer end, the ball keeps its place in the shoulder
blade's socket. Seven numbers (two rotations and one scale) come from a least-squares fit that keeps every point under the regional cover and clear of the
ribs, and otherwise stays near the scan's scale and pose turned by the arm's extra lift. The arm's own flesh is not in the fit: how far the ball lands from the arm's middle
line is a check.
"""
from __future__ import annotations

import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from . import fit, geometry as g

MUSCLE_MM = 8.0          # the muscle over her side ribs in the CT, 8 to 10 mm between 1145 and 1235 mm of the scan; the fat beyond it is not carried over
COVER_MM = 7.0           # Joe's cover over the ribs (skin-depths.csv, side_ribs)
CLAVICLE, SCAPULA, HUMERUS, MANUBRIUM = "FMA13322", "FMA13395", "FMA23130", "FMA7486"
END_MM = 8.0             # a collarbone end is the mean of its last 8 mm
GRID_MM = 4.0            # the margin field is read from a grid of this step while fitting; the result is checked exactly
RIB_GAP_MM = 3.0         # bone to rib, both shoulder bones: they may not touch; the muscle between them is reference only
CROWN_MM = 60.0          # the top three ribs, where the cage curves in over the lungs
SOLVED_MM = 1.0          # short by less than this is left to the tuck (skin) or accepted (rib)
WORST, ROUNDS = 60, 3    # after each fit the WORST points of every vertex join the sample, up to ROUNDS times
SKIN_SLACK_MM = 1.0      # the fit aims this far inside the cover, to absorb the grid's error
POSE = {"clavicle_deg": (18.0, 0.0, 0.0), "clavicle_sd": (20.0, 10.0, 10.0), "scapula_deg": (7.0, 0.0, 0.0), "scapula_sd": (12.0, 12.0, 12.0), "scale_sd": 0.03}
# The pose the fit is drawn to, as turns about x, y, z from the scan. Her arms lie 16 degrees from her sides, Freyja's mesh holds them at 37: a third of the
# difference turns the shoulder blade (7). The scan's shoulders are shrugged: her collarbone rises 25 degrees outward, a standing one 5 to 10, so it drops by 18.


class TorsoWarp(fit.SliceWarp):
    """fit.SliceWarp with the sideways rule of the module docstring."""

    def __init__(self, st, hmap, czb, scale_max):
        hf, hb, ff, bf, fb, bb, hwf, _, bones = st.T
        self.hmap, self.czb, self.hf = hmap, czb, hf
        ok = ~np.isnan(bones)
        bones = np.interp(hf, hf[ok], bones[ok])
        last = fit._leading_run(hwf < fit.ARM_HALFWIDTH_MM)
        sz = np.minimum((hwf - MUSCLE_MM - COVER_MM) / bones, scale_max)
        sz[last + 1:] = sz[last]
        self.notes = {"last_arm_free_station_mm": float(hf[last]), "scale_max": float(scale_max)}
        self.s = {k: fit._smooth(np.asarray(v, float), fit.SMOOTH_STATIONS) for k, v in dict(sx=(ff - bf) / (fb - bb), sz=sz, cxf=(ff + bf) / 2, cxb=(fb + bb) / 2).items()}


def normals(v, f):
    t = v[f]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    out = np.zeros_like(v)
    for i in range(3):
        np.add.at(out, f[:, i], n)
    return out / (np.linalg.norm(out, axis=1)[:, None] + 1e-12)


def ends(clav):
    """(inner end, outer end) of a right collarbone."""
    z = clav[:, 2]
    return clav[z < z.min() + END_MM].mean(0), clav[z > z.max() - END_MM].mean(0)


def tuck(v, margin, sigma=12.0, goal=0.05, rounds=60, limit=6.0):
    """v moved in by the least smooth push that leaves margin >= 0 everywhere, and the largest move. ValueError when `limit` mm do not do."""
    v0, v = v, v.copy()
    m = margin(v)
    for _ in range(rounds):
        bad = m < goal / 2
        if not bad.any():
            break
        p = v[bad]
        e = np.eye(3) * 0.5
        grad = np.stack([margin(p + e[i]) - margin(p - e[i]) for i in range(3)], axis=1)
        grad /= np.linalg.norm(grad, axis=1)[:, None] + 1e-9
        push = grad * (goal - m[bad])[:, None]
        d, j = cKDTree(p).query(v, distance_upper_bound=3 * sigma)
        k = np.isfinite(d)
        step = np.exp(-0.5 * (d[k] / sigma) ** 2)[:, None] * push[j[k]]
        v[k] += step
        m[k] -= np.linalg.norm(step, axis=1)                                      # the margin falls by at most the move: only points this could bring short are measured again
        again = m < goal / 2
        m[again] = margin(v[again])
    moved = float(np.linalg.norm(v - v0, axis=1).max())
    if margin(v).min() < 0 or moved > limit:
        raise ValueError(f"tuck: {moved:.1f} mm moved, margin {margin(v).min():.2f} mm")
    return v, moved


class Shoulder:
    """The right shoulder's bones in the scan, and the fit that hangs them on the placed cage."""

    def __init__(self, src, placed, skin, cover, seed=0):
        """src, placed: {part: vertices} in the scan and on Freyja (cage and breastbone); skin: (V, F); cover: envelope.cover.Cover."""
        rng = np.random.default_rng(seed)
        take = lambda v, n: v[np.sort(rng.choice(len(v), min(len(v), n), replace=False))]
        self.src = src
        self.sc0, self.ac0 = ends(src[CLAVICLE])
        self.ball0, self.radius0 = fit.head_centre(src[HUMERUS], depth=45.0, keep_mm=2.5)
        self.c, self.s = take(src[CLAVICLE], 350), take(src[SCAPULA], 900)
        u = rng.normal(size=(300, 3))
        u /= np.linalg.norm(u, axis=1)[:, None]
        self.u = u[u[:, 1] > -0.3]                                               # the head's upper part; the rest is the neck's
        m = src[MANUBRIUM]
        A = np.linalg.lstsq(np.c_[m, np.ones(len(m))], placed[MANUBRIUM], rcond=None)[0]
        self.sc1 = np.r_[self.sc0, 1.0] @ A                                       # the joint moves with the breastbone's own best affine map
        right = [k for k in placed if fit.PARTS[k][1] == "ribs" and fit.PARTS[k][0].startswith("right")]
        self.ribs = np.vstack([placed[k] for k in right])
        self.rib_tree = cKDTree(self.ribs)
        self.mid_x = float(np.median(self.ribs[:, 0]))
        self.sided = float(self.ribs[:, 1].max()) - CROWN_MM
        lo = np.array([-120.0, 1100.0, -6.0])
        shape = (68, 98, 72)
        q = np.stack(np.meshgrid(*[np.arange(n) for n in shape], indexing="ij"), -1).reshape(-1, 3) * GRID_MM + lo
        ins = g.voxel_inside(*skin, lo - GRID_MM / 2, GRID_MM, shape).reshape(-1)
        self.grid, self.lo = cover.margin(q, inside=ins).reshape(shape), lo

    def margin(self, p):
        return map_coordinates(self.grid, ((p - self.lo) / GRID_MM).T, order=1, mode="nearest")

    def rib_gap(self, p):
        """Distance to the right ribs, negative on their inner side. Within CROWN_MM of its top the cage closes over and "inner" has no sideways meaning: plain distance."""
        d, j = self.rib_tree.query(p)
        q = self.ribs[j]
        out = (p[:, 0] - q[:, 0]) * (p[:, 0] - self.mid_x) + (p[:, 2] - q[:, 2]) * p[:, 2]
        return np.where((out < 0) & (p[:, 1] < self.sided), -d, d)

    def maps(self, x):
        """(collarbone map, shoulder blade and ball map, scale) for the seven numbers."""
        rc, rs, s = Rotation.from_rotvec(x[:3]).as_matrix(), Rotation.from_rotvec(x[3:6]).as_matrix(), x[6]
        clav = lambda p: self.sc1 + s * (p - self.sc0) @ rc.T
        ac = clav(self.ac0[None])[0]
        return clav, (lambda p: ac + s * (p - self.ac0) @ rs.T), s

    def residuals(self, x, scale, gap, pose):
        clav, scap, s = self.maps(x)
        pc, ps = clav(self.c), scap(self.s)
        head = scap(self.ball0[None])[0] + self.u * self.radius0 * s
        short = lambda v, w: np.minimum(v, 0.0) * w
        return np.r_[short(self.margin(pc) - SKIN_SLACK_MM, .5), short(self.margin(ps) - SKIN_SLACK_MM, .5), short(self.margin(head) - SKIN_SLACK_MM, .5),
                     short(self.rib_gap(ps) - gap, .3), short(self.rib_tree.query(pc)[0] - gap, .3),
                     (np.degrees(x[:3]) - pose["clavicle_deg"]) / pose["clavicle_sd"], (np.degrees(x[3:6]) - pose["scapula_deg"]) / pose["scapula_sd"],
                     (s - scale) / pose["scale_sd"]]

    def solve(self, scale, gap=RIB_GAP_MM, pose=POSE, starts=((.3, 0, 0, .1, 0, 0), (.5, 0, .1, .3, 0, 0))):
        """(the seven numbers, cost). The sample starts as drawn; vertices the fit left short join it and the fit is repeated from where it stood."""
        fit_from = lambda x0: least_squares(self.residuals, x0, diff_step=2e-3, max_nfev=40, args=(scale, gap, pose))
        c, s = self.c, self.s
        best = min((fit_from(np.r_[x0, scale]) for x0 in starts), key=lambda q: q.cost)
        for _ in range(ROUNDS):
            clav, scap, _ = self.maps(best.x)
            pc, ps = clav(self.src[CLAVICLE]), scap(self.src[SCAPULA])
            mc, ms = np.minimum(self.rib_tree.query(pc)[0] - gap, self.margin(pc)), np.minimum(self.rib_gap(ps) - gap, self.margin(ps))
            if min(mc.min(), ms.min()) > -SOLVED_MM:
                break
            pick = lambda v, m: v[np.argsort(m)[:WORST]]
            self.c, self.s = np.vstack([self.c, pick(self.src[CLAVICLE], mc)]), np.vstack([self.s, pick(self.src[SCAPULA], ms)])
            best = fit_from(best.x)
        self.c, self.s = c, s
        return best.x, float(best.cost)

    def ball(self, x):
        _, scap, s = self.maps(x)
        return scap(self.ball0[None])[0], self.radius0 * s
