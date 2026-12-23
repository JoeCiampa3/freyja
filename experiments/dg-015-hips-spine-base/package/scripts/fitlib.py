"""fitlib.py (dg-015): one concept's parts checked on the real outline over the hip's and the spine's motion.

Frame E: the pelvis's oracle frame, mm, x forward, y left, z up, origin at the LJC plane on the hip line. The right hip joint centre is
HJC = (0, -87.8, -97.754). A concept is the RIGHT half plus the midline parts; the left half is the image in y = 0.

Rules (each is named in claims.md; [design] marks a choice of this goal):
  skin      every part point keeps SHELL mm inside the skin. At the neutral pose the skin is the union of the pelvis, belly and thigh grids
            (docs/agents/frozen.md, D5 of record 0007). At another hip pose it is the union of the pelvis and belly grids as they stand and the
            thigh grid turned with the thigh, each grid with its own margin of about 40 mm past its end plane [design].
  clear     two solid parts that are not declared `mates` keep CLEAR mm apart at every sampled pose of the links they ride on.
  column    a pelvis-fixed part keeps CLEAR mm from the reserved lumbar column (data/skeleton/spine_column.json, allowance included) at the
            upright pose and at the stops of L1/2 to L5/S1 together: forward, back, either side, and the four corners.
  planes    a pelvis-fixed part above the pelvis's top stays under the chest's lower face at the full bends (bodyplan/placement.yaml, the
            belly's "on the pelvis" planes).
  reserve   no solid part enters a fall room (bodyplan/placement.yaml seg.pelvis/fall-zones, seg.thigh knee-fall-zone).
  tool      the tool room in front of a mounting face (TOOL mm) holds no solid part at the neutral pose; skin may cross it.
  held      every part that is not frame touches (within REACH mm) a frame part of its own link.
The slack of a concept is the smallest of all these margins, as Harmonia's is: 0 or more fits.
"""
from __future__ import annotations

import itertools
import json
import sys
from dataclasses import dataclass, field as dc_field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import field  # noqa: E402
from placement import bodies as pb  # noqa: E402

SHELL, CLEAR, TOOL, REACH = 5.0, 5.0, 20.0, 25.0          # bodyplan/policy.yaml (shell, clearance); memo 148 (tool room, reach)
HJC = np.array([0.0, -87.8, -97.754])
MIRROR = np.array([1.0, -1.0, 1.0])
HIP_RANGE = {"fe": (-31.0, 133.8), "aa": (-40.5, 25.6), "ier": (-44.2, 44.4)}        # sim/models/freyja.xml, deg
BELLY_PLANES = [[0.6697, 0.0, 0.7427, 17.87], [-0.1849, 0.0, 0.9828, 4.53], [-0.0082, -0.3091, 0.951, 4.23], [-0.0082, 0.3091, 0.951, 4.23]]
FALL = [  # reserve boxes, frame E (bodyplan/placement.yaml seg.pelvis/fall-zones; right side, the left is the image)
    {"name": "buttock fall room", "half": [14.5, 29.36, 29.36], "at": [-114.41, -46.74, -70.71]},
    {"name": "hip fall room", "half": [29.36, 14.5, 29.36], "at": [-4.96, -143.76, -88.49]},
]
KNEE_FALL = {"name": "knee fall room", "half": [7.8, 40.0, 40.0], "at": [43.6, 0.0, -358.4]}     # thigh frame (placement.yaml knee-fall-zone 15.6 x 80 x 80)
STEP = 4.0


def rot(axis, deg) -> np.ndarray:
    return pb.rotation(np.asarray(axis, float) / np.linalg.norm(axis) * np.radians(deg))


def hip_R(fe, aa, ier, upto=3) -> np.ndarray:
    """The rotation of a hip link at (flexion, adduction, internal rotation) deg: the model's order, flexion fixed in the pelvis
    (sim/models/freyja.xml right hip: axes (0,-1,0), (1,0,0), (0,0,1)). upto = 1: after flexion; 2: after adduction; 3: the thigh."""
    R = rot([0, -1, 0], fe)
    if upto >= 2:
        R = R @ rot([1, 0, 0], aa)
    if upto >= 3:
        R = R @ rot([0, 0, 1], ier)
    return R


def hip_poses(n=(7, 4, 3)) -> list:
    """The sampled hip poses: the box of the three ranges, each with its ends and 0."""
    def grid(lo, hi, k):
        return sorted(set(np.round(np.linspace(lo, hi, k), 3).tolist() + [0.0]))
    return [(f, a, r) for f in grid(*HIP_RANGE["fe"], n[0]) for a in grid(*HIP_RANGE["aa"], n[1]) for r in grid(*HIP_RANGE["ier"], n[2])]


@dataclass
class Part:
    name: str
    link: str                         # pelvis | L1 | L2 | thigh | fe | side | a free name with its own poses
    shape: dict                       # oracle shape: cylinder {diameter, length}, box {half}, capsule {radius, length}
    at: tuple                         # centre in E at the neutral pose
    axis: tuple = (0, 0, 1)           # the shape's z axis in E at the neutral pose
    spin: float = 0.0                 # deg about that axis (boxes)
    kind: str = "solid"               # solid | frame | air | sweep (sweep: room a moving thing needs, a solid for every check)
    mates: tuple = ()                 # names (or prefixes ending in *) it may touch
    mirror: bool = True               # False: a midline part with no image
    clear: float = CLEAR
    note: str = ""
    R: np.ndarray = dc_field(init=False)

    def __post_init__(self):
        self.R = pb.rotation_to(self.axis) @ rot([0, 0, 1], self.spin)
        self.at = np.asarray(self.at, float)

    def surface(self) -> np.ndarray:
        return np.vstack([pb.samples(self.shape, STEP), pb.core(self.shape, STEP)]) @ self.R.T + self.at

    def sdf(self, P) -> np.ndarray:
        return pb.sdf(self.shape, (P - self.at) @ self.R)[0]

    def reach(self) -> float:
        return pb.reach_mm(self.shape)

    def mated(self, other: "Part") -> bool:
        def hit(pats, n):
            return any(n == p or (p.endswith("*") and n.startswith(p[:-1])) for p in pats)
        return hit(self.mates, other.name) or hit(other.mates, self.name)


class World:
    def __init__(self):
        c = ROOT / "data/envelope/cache"
        self.seg = {n: field.Segment.load(c / f"{n}.npz") for n in ("pelvis", "abdomen", "thigh_R")}
        o = {n: np.asarray(s.meta["origin_xyz"], float) for n, s in self.seg.items()}
        self.off = {n: o[n] - o["pelvis"] for n in o}                      # a segment's origin in E
        assert np.allclose(self.off["thigh_R"], HJC, atol=0.01), self.off
        self.base = json.loads((PKG / "data/spine_base.json").read_text(encoding="utf-8"))
        self._column = None

    # ---- skin
    def _sd(self, name, P):
        return self.seg[name].signed_distance(P - self.off[name])

    def trunk_sd(self, P) -> np.ndarray:
        return np.maximum(self._sd("pelvis", P), self._sd("abdomen", P))

    def thigh_sd(self, P, R=np.eye(3)) -> np.ndarray:
        """The thigh's skin at points P in E, the thigh turned by R about the hip centre."""
        return self.seg["thigh_R"].signed_distance((P - HJC) @ R)

    def skin(self, P, R=np.eye(3)) -> np.ndarray:
        Q = np.where(P[:, 1:2] > 0, P * MIRROR, P)                         # the left side reads the right thigh's image
        return np.maximum(self.trunk_sd(P), self.thigh_sd(Q, R))

    # ---- the lumbar column over its bends
    def column(self) -> list:
        """[(pose name, [(level, bottom, top, radius)])]: the reserved cylinders at the upright pose and at the stops."""
        if self._column is not None:
            return self._column
        lv = {e["name"]: e for e in self.base["levels"]}
        order = ["L5/S1", "L4/5", "L3/4", "L2/3", "L1/2"]                 # from the pelvis upward
        above = {"L5/S1": "L5", "L4/5": "L4", "L3/4": "L3", "L2/3": "L2", "L1/2": "L1"}
        cyl = {e["level"]: e for e in self.base["column"]}
        poses = {"upright": (0, 0), "forward": (1, 0), "back": (-1, 0), "left": (0, 1), "right": (0, -1),
                 "forward-left": (1, 1), "forward-right": (1, -1), "back-left": (-1, 1), "back-right": (-1, -1)}
        out = []
        for pname, (sf, sl) in poses.items():
            R, t = np.eye(3), np.zeros(3)                                  # the transform of everything above the current joint
            items = []
            for j in order:
                e = lv[j]
                st = e["stops_deg"]
                a_f = st["flex"] if sf > 0 else (-st["ext"] if sf < 0 else 0.0)
                Rj = rot(e["ml"], -a_f) @ rot(e["ap"], sl * st["lb"])       # forward bend: about -ml (ml points left); side: about ap
                p = R @ np.array(e["pivot_mm"]) + t                        # the pivot where the lower stack has carried it
                Rn = R @ Rj @ R.T                                          # the joint's turn in E
                R, t = Rn @ R, Rn @ (t - p) + p
                c = cyl[above[j]]
                items.append((above[j], R @ np.array(c["bottom_mm"]) + t, R @ np.array(c["top_mm"]) + t, c["diameter_mm"] / 2))
            out.append((pname, items))
        self._column = out
        return out

    def column_margin(self, P) -> tuple:
        """(smallest distance of points P to the column over its poses, the pose and level that bind)."""
        best, who = np.inf, ""
        for pname, items in self.column():
            for level, a, b, r in items:
                ax = (b - a) / np.linalg.norm(b - a)
                h = np.linalg.norm(b - a) / 2
                Rc = pb.rotation_to(ax)
                d = pb.sdf({"type": "cylinder", "diameter": 2 * r, "length": 2 * h}, (P - (a + b) / 2) @ Rc)[0].min()
                if d < best:
                    best, who = float(d), f"{level} {pname}"
        return best, who


@dataclass
class Concept:
    name: str
    parts: list
    poses: dict = dc_field(default_factory=dict)      # link -> [(label, R, pivot)] beyond the hip links
    notes: dict = dc_field(default_factory=dict)

    def part(self, name) -> Part:
        return next(p for p in self.parts if p.name == name)


def link_poses(c: Concept, link: str, hp: list) -> list:
    """[(label, R, pivot)] of a link over its motion."""
    if link in ("L1", "L2", "thigh"):
        k = {"L1": 1, "L2": 2, "thigh": 3}[link]
        seen, out = set(), []
        for q in hp:
            key = q[:k]
            if key not in seen:
                seen.add(key)
                out.append((q[:k] + (0.0,) * (3 - k), hip_R(*q, upto=k), HJC))
        return out
    return c.poses.get(link, [("fixed", np.eye(3), np.zeros(3))])


def posed(P, R, pivot):
    return (P - pivot) @ R.T + pivot


def check(c: Concept, w: World, hp: list | None = None, verbose=False) -> dict:
    """Every margin of a concept, mm, and its slack."""
    hp = hp or hip_poses()
    rows = []
    add = lambda rule, what, mm, at="": rows.append({"rule": rule, "what": what, "mm": round(float(mm), 2), "at": at})
    solids = [p for p in c.parts if p.kind != "air"]
    S = {p.name: p.surface() for p in c.parts}
    LP = {l: link_poses(c, l, hp) for l in {p.link for p in c.parts}}

    # skin
    for p in solids:
        if p.link in ("L1", "L2", "thigh"):
            k = {"L1": 1, "L2": 2, "thigh": 3}[p.link]
            worst, at = np.inf, ""
            for q in hp:
                d = w.skin(posed(S[p.name], hip_R(*q, upto=k), HJC), hip_R(*q)).min() - SHELL
                if d < worst:
                    worst, at = d, f"hip {q}"
            if p.link == "thigh":                                           # rigid with its own skin: the neutral value is the value
                worst, at = w.skin(S[p.name]).min() - SHELL, "neutral"
            add("skin", p.name, worst, at)
        else:
            worst, at = np.inf, ""
            for lab, R, piv in LP[p.link]:
                d = w.skin(posed(S[p.name], R, piv)).min() - SHELL
                if d < worst:
                    worst, at = d, str(lab)
            add("skin", p.name, worst, at)

    # column, planes, reserves (pelvis-fixed and shaft-borne parts)
    for p in solids:
        if p.link in ("L1", "L2", "thigh"):
            if p.link == "thigh":
                kf = Part(KNEE_FALL["name"], "thigh", {"type": "box", "half": KNEE_FALL["half"]}, HJC + np.array(KNEE_FALL["at"]))
                add("reserve", f"{p.name} | {kf.name}", kf.sdf(S[p.name]).min(), "neutral")
            continue
        worst = (np.inf, "")
        for lab, R, piv in LP[p.link]:
            P = posed(S[p.name], R, piv)
            if "column" not in p.mates:
                d, who = w.column_margin(P)
                if d - p.clear < worst[0]:
                    worst = (d - p.clear, who)
            up = P[P[:, 2] > 0.0]
            if len(up):
                A = up - w.off["abdomen"]
                for i, (nx, ny, nz, dd) in enumerate(BELLY_PLANES):
                    add("planes", f"{p.name} | plane {i}", (dd - (A @ np.array([nx, ny, nz]))).min(), str(lab))
            for fz in FALL:
                for s in (1, -1):
                    f = Part(fz["name"], "pelvis", {"type": "box", "half": fz["half"]}, np.array(fz["at"]) * [1, s, 1])
                    add("reserve", f"{p.name} | {fz['name']}{' (left)' if s < 0 else ''}", f.sdf(P).min(), str(lab))
        if np.isfinite(worst[0]):
            add("column", p.name, worst[0], worst[1])

    # clearance between solids, over the poses of both links; the left half is the image, taken at the image pose and at neutral
    def copies(p):
        out = [(p.name, lambda P: P, 1)]
        if p.mirror:
            out.append((p.name + " (left)", lambda P: P * MIRROR, -1))
        return out

    hipl = ("L1", "L2", "thigh")
    for a, b in itertools.combinations_with_replacement(solids, 2):
        for (na, fa, sa), (nb, fb, sb) in itertools.product(copies(a), copies(b)):
            if (a is b and sa == sb) or (sa == -1 and sb == 1) or (sa == -1 and sb == -1):
                continue                                                    # right-right and right-left cover every pair once by symmetry
            if sa == sb and (a.mated(b) or (a.link == b.link)):
                if a.link == b.link and not a.mated(b):
                    d = min(b.sdf(S[a.name]).min(), a.sdf(S[b.name]).min())
                    if d < 40:
                        add("clear", f"{na} | {nb}", d - max(a.clear, b.clear), "same link")
                continue
            if sa != sb and a.link == b.link == "pelvis" and a is not b:
                d = min(b.sdf(fb(S[a.name])).min(), a.sdf(fb(S[b.name])).min())
                if d < 40:
                    add("clear", f"{na} | {nb}", d - max(a.clear, b.clear), "fixed")
                continue
            pa, pbs = LP[a.link], LP[b.link]
            if a.link in hipl and b.link in hipl and sa == sb:
                # one leg: both ride the same hip pose
                combos = []
                for q in hp:
                    ka, kb = ({"L1": 1, "L2": 2, "thigh": 3}[l] for l in (a.link, b.link))
                    combos.append((q, hip_R(*q, upto=ka), HJC, hip_R(*q, upto=kb), HJC))
            elif a.link in hipl and b.link in hipl:
                # the two legs: the image pose, and each leg moving against the other at rest
                combos = [(la, Ra, va, Ra, va) for la, Ra, va in pa] + [(la, Ra, va, np.eye(3), HJC) for la, Ra, va in pa] + \
                         [(lb, np.eye(3), HJC, Rb, vb) for lb, Rb, vb in pbs]
            else:
                combos = [((la, lb), Ra, va, Rb, vb) for (la, Ra, va) in pa for (lb, Rb, vb) in pbs]
            # a quick bound: the two reach balls
            worst, at = np.inf, ""
            for lab, Ra, va, Rb, vb in combos:
                ca, cb = posed(a.at[None], Ra, va)[0], fb(posed(b.at[None], Rb, vb))[0]
                if np.linalg.norm(ca - cb) - a.reach() - b.reach() > 40:
                    continue
                Pa = posed(S[a.name], Ra, va)                               # a's points in E
                Qb = posed(fb(Pa), Rb.T, vb)                                # ... seen from b's neutral frame (the image for a left b)
                d1 = b.sdf(Qb).min()
                Pb = fb(posed(S[b.name], Rb, vb))
                d2 = a.sdf(posed(Pb, Ra.T, va)).min()
                d = min(d1, d2)
                if d < worst:
                    worst, at = d, str(lab)
            if worst < 40:
                add("clear", f"{na} | {nb}", worst - max(a.clear, b.clear), at)

    # tool room (neutral): air against solids that are not its owner
    for t in [p for p in c.parts if p.kind == "air"]:
        for p in solids:
            if t.mated(p):
                continue
            for (nb, fb, sb) in copies(p):
                d = min(t.sdf(fb(S[p.name])).min(), p.sdf(fb(S[t.name])).min())
                if d < 20:
                    add("tool", f"{t.name} | {nb}", d, "neutral")

    # held
    frames = [p for p in c.parts if p.kind == "frame"]
    for p in solids:
        if p.kind in ("frame", "sweep"):
            continue
        ds = [f.sdf(S[p.name]).min() for f in frames if f.link == p.link]
        add("held", p.name, REACH - (min(ds) if ds else 1e3), "nearest frame part of its link")

    rows.sort(key=lambda r: r["mm"])
    out = {"concept": c.name, "slack_mm": rows[0]["mm"], "binding": rows[:12], "rows": rows, "poses": len(hp)}
    if verbose:
        print(f"{c.name}: slack {out['slack_mm']:+.1f} mm over {len(hp)} hip poses")
        for r in rows[:12]:
            print(f"   {r['mm']:+7.1f}  {r['rule']:7s} {r['what']}  [{r['at']}]")
    return out


# ---- pictures: the skin's outline and the parts, from the front and from the right side
def picture(c: Concept, w: World, out: Path, title: str = "", colours: dict | None = None, zlim=(-330, 150)):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from scipy.spatial import ConvexHull
    colours = colours or {}
    fig, axs = plt.subplots(1, 2, figsize=(13, 8.2), dpi=110)
    views = [("from the front", 1, lambda P: -P[:, 1]), ("from the right side", 0, lambda P: P[:, 0])]
    g = np.arange(-170, 171, 3.0)
    z = np.arange(zlim[0], zlim[1] + 1, 3.0)
    for ax, (vname, hax, hmap) in zip(axs, views):
        # the silhouette: any point inside the skin along the line of sight
        if hax == 1:
            Y, Z, X = np.meshgrid(g, z, np.arange(-150, 131, 6.0), indexing="ij")
        else:
            X, Z, Y = np.meshgrid(g, z, np.arange(-170, 1, 6.0), indexing="ij")
        P = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
        inside = (w.skin(P) > 0).reshape(X.shape).any(axis=2)
        inner = (w.skin(P) > SHELL).reshape(X.shape).any(axis=2)
        hx = -g if hax == 1 else g
        ax.contourf(hx, z, inside.T.astype(float), levels=[0.5, 1.5], colors=["#f3e9e2"])
        ax.contour(hx, z, inside.T.astype(float), levels=[0.5], colors=["#8a6f5e"], linewidths=1.2)
        ax.contour(hx, z, inner.T.astype(float), levels=[0.5], colors=["#c9b3a6"], linewidths=0.7, linestyles="dashed")
        for p in sorted(c.parts, key=lambda p: (p.kind == "air", -p.at[hax])):
            for s in ((1, -1) if (p.mirror and hax == 1) else (1,)):
                Q = p.surface() * [1, s, 1]
                H = np.column_stack([hmap(Q), Q[:, 2]])
                try:
                    hull = H[ConvexHull(H).vertices]
                except Exception:
                    continue
                col = colours.get(p.name.split(".")[0], "#7a7a7a")
                if p.kind == "air":
                    ax.fill(hull[:, 0], hull[:, 1], facecolor="none", edgecolor=col, linewidth=0.6, linestyle=":")
                elif p.kind == "sweep":
                    ax.fill(hull[:, 0], hull[:, 1], facecolor=col, edgecolor=col, alpha=0.18, linewidth=0.6, linestyle="--")
                else:
                    ax.fill(hull[:, 0], hull[:, 1], facecolor=col, edgecolor="#222222", alpha=0.55 if p.kind == "frame" else 0.8, linewidth=0.6)
        for lev, a, b, r in w.column()[0][1]:
            m = (a + b) / 2
            hm = hmap(m[None])[0]
            ax.add_patch(plt.Rectangle((hm - r, a[2]), 2 * r, b[2] - a[2], facecolor="none", edgecolor="#5b7a99", linewidth=0.8, linestyle="--"))
        for s in ((1, -1) if hax == 1 else (1,)):
            ax.plot(hmap((HJC * [1, s, 1])[None]), [HJC[2]], "k+", ms=9)
        ax.axhline(0, color="#999999", lw=0.5, ls=":")
        ax.axhline(HJC[2], color="#999999", lw=0.5, ls=":")
        ax.set_aspect("equal")
        ax.set_xlim(-175, 175)
        ax.set_ylim(*zlim)
        ax.set_title(vname, fontsize=11)
        ax.set_xlabel("mm, her right is on the left of the picture" if hax == 1 else "mm, front to the right")
    fig.suptitle(title or c.name, fontsize=10.5)
    fig.tight_layout()
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
