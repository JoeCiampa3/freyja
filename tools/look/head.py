"""The figure's head: eyes, lashes, brows and hair, all built from the body's own surface. Everything here rides the head_and_neck body."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from . import geom


def _unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)


def eye(P, gaze, rings=40, segs=48):
    """An eyeball on the helper eyeball P (its vertices): (V, F, UV). A sphere with a raised cornea, looking along `gaze`; the texture is polar,
    the pupil at (0.5, 0.5), the radius growing with the angle off the gaze."""
    c = np.linalg.lstsq(np.c_[2 * P, np.ones(len(P))], (P ** 2).sum(1), rcond=None)[0][:3]
    r = float(np.linalg.norm(P - c, axis=1).mean())
    g = _unit(np.asarray(gaze, float))
    a = _unit(np.cross([0.0, 0.0, 1.0], g))
    b = np.cross(g, a)
    pol = np.linspace(0, np.pi * 0.72, rings)
    az = 2 * np.pi * np.arange(segs) / segs
    bulge = 0.045 * np.clip(1 - (pol / 0.52) ** 2, 0, 1) ** 1.2
    ring = np.cos(az)[:, None] * a + np.sin(az)[:, None] * b
    V = c + (r * (1 + bulge))[:, None, None] * (np.cos(pol)[:, None, None] * g + np.sin(pol)[:, None, None] * ring)
    R = 0.5 * pol / pol[-1]
    UV = np.stack([0.5 + R[:, None] * np.cos(az), 0.5 + R[:, None] * np.sin(az)], -1)
    idx = np.arange(rings * segs).reshape(rings, segs)
    F = np.stack([idx[:-1], idx[1:], np.roll(idx, -1, 1)[1:], np.roll(idx, -1, 1)[:-1]], -1).reshape(-1, 4)
    return V.reshape(-1, 3), F, UV.reshape(-1, 2), c, r


def eye_texture(iris_rgb, size=1024, seed=3, iris_deg=22.5, pupil_deg=8.0):
    """The polar eye texture `eye` maps: pupil, a fibrous iris with a dark rim, a warm-edged sclera."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size]
    X, Y = (x + 0.5) / size - 0.5, 0.5 - (y + 0.5) / size
    ang = np.hypot(X, Y) / 0.5 * 180 * 0.72
    phi = (np.arctan2(Y, X) / (2 * np.pi)) % 1.0
    fib = np.zeros(4096)
    for k, amp in ((90, 1.0), (170, 0.8), (330, 0.6)):
        fib += amp * np.interp(np.arange(4096) / 4096 * k % k, np.arange(k + 1), np.r_[(q := rng.random(k)), q[0]])
    fib = (fib - fib.min()) / np.ptp(fib)
    f = fib[(phi * 4096).astype(int) % 4096]
    t = np.clip((ang - pupil_deg) / (iris_deg - pupil_deg), 0, 1)
    base = np.asarray(iris_rgb, float)
    warm = np.array([0.62, 0.56, 0.42])
    iris = base * (0.62 + 0.62 * f[..., None]) * (1.12 - 0.35 * t[..., None])
    iris = iris + (warm - iris) * (0.35 * geom.smoothstep(-t, -0.38, -0.05))[..., None]
    iris *= (1 - 0.72 * geom.smoothstep(t, 0.78, 1.0))[..., None]
    scl = np.array([0.90, 0.885, 0.87]) * np.ones((size, size, 1))
    scl = scl + (np.array([0.80, 0.60, 0.55]) - scl) * (0.55 * geom.smoothstep(ang, 48, 85))[..., None]
    k = geom.smoothstep(ang, iris_deg - 1.4, iris_deg + 1.4)[..., None]
    img = iris * (1 - k) + scl * k
    p = geom.smoothstep(ang, pupil_deg - 0.7, pupil_deg + 0.7)[..., None]
    img = np.array([0.012, 0.012, 0.015]) * (1 - p) + img * p
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


def lashes(P, Q, c, seed, count, length, lift):
    """Lash hairs on one helper lash strip (vertices P, quads Q): each grows from the strip's edge nearest the eyeball's centre c, outwards."""
    rng = np.random.default_rng(seed)
    d = np.linalg.norm(P - c, axis=1)
    roots, outs = [], []
    for q in Q:
        o = np.argsort(d[q])
        roots.append(P[q[o[:2]]].mean(0)), outs.append(P[q[o[2:]]].mean(0))
    roots, outs = np.array(roots), np.array(outs)
    near = np.linalg.norm(roots - c, axis=1) < np.percentile(np.linalg.norm(roots - c, axis=1), 60)
    roots, outs = roots[near], outs[near]
    o = np.argsort(roots[:, 1])
    y = np.linspace(roots[:, 1].min(), roots[:, 1].max(), count) + rng.normal(0, 0.00012, count)
    k = np.array([np.exp(-((roots[:, 1] - v) / 0.0022) ** 2) for v in y])
    k /= k.sum(1, keepdims=True)
    A = k @ roots
    side = (y - y.mean()) / np.ptp(y)
    n = _unit(A - c)
    dirn = _unit(n * [1, 0.6, 0.35] + np.c_[np.zeros(count), 0.9 * side, np.zeros(count)])
    L = length * (0.75 + 0.35 * rng.random(count)) * (0.75 + 0.5 * np.abs(side + 0.15 * np.sign(c[1])))
    t = np.linspace(0, 1, 6)[None, :, None]
    C = A[:, None] + dirn[:, None] * (L[:, None, None] * t) + np.array([0, 0, 1.0]) * (lift * L[:, None, None] * t ** 2)
    return geom.tubes(C, 0.00016 * (1 - 0.85 * np.linspace(0, 1, 6)), sides=3)


class Skull:
    """The scalp as a radius over directions from a centre inside the head, with the ears left out."""

    def __init__(self, P, centre):
        self.c = np.asarray(centre, float)
        d = P - self.c
        ear = (np.abs(P[:, 1]) > 0.066) & (P[:, 0] > -0.045) & (P[:, 0] < 0.012) & (P[:, 2] < self.c[2] + 0.022)
        d = d[~ear]
        self.r = np.linalg.norm(d, axis=1)
        self.tree = cKDTree(d / self.r[:, None])

    def radius(self, u, k=10):
        dist, i = self.tree.query(u, k=k)
        w = np.exp(-(dist / 0.07) ** 2) + 1e-9
        return (self.r[i] * w).sum(-1) / w.sum(-1)

    def point(self, u, lift=0.0):
        u = _unit(u)
        return self.c + u * (self.radius(u) + lift)[..., None]


def angles(u):
    """(degrees round from the face, 0 to 180 either way; degrees above the centre's level)."""
    return np.degrees(np.arctan2(u[..., 1], u[..., 0])), np.degrees(np.arcsin(np.clip(u[..., 2], -1, 1)))


HAIRLINE = np.array([[0, 41], [16, 42], [32, 38], [46, 27], [58, 16], [68, 3], [78, -4], [86, 4], [96, 9], [104, -4], [113, -24], [128, -36], [150, -42], [180, -44]], float)


def hairline(phi):
    return np.interp(np.abs(phi), HAIRLINE[:, 0], HAIRLINE[:, 1])


def _directions(rng, n):
    u = _unit(rng.normal(size=(n, 3)))
    phi, el = angles(u)
    return u, el - hairline(phi)


def slerp(a, b, t):
    w = np.arccos(np.clip((a * b).sum(-1), -1, 1))[:, None]
    s = np.sin(w)
    return (np.sin((1 - t) * w) / s)[..., None] * a[:, None] + (np.sin(t * w) / s)[..., None] * b[:, None]


def ponytail_hair(skull, seed=7, strands=5200, tail=2600, tie=(-1.0, 0.0, 0.30), length=0.27, steps=14, sides=4, width=1.0):
    """Hair drawn back over the skull to a tie, then a tail that hangs behind the neck. Returns [(V, T, strand, fraction)] for the drawn-back hair,
    the tail and the short hairs along the hairline, and the tie's own curve."""
    rng = np.random.default_rng(seed)
    knot = _unit(np.asarray(tie, float))
    u, over = _directions(rng, strands * 6)
    keep = np.flatnonzero(over > 0)[:strands]
    u, over = u[keep], over[keep]
    t = np.linspace(0, 1, steps)
    path = _unit(slerp(u, np.broadcast_to(knot, u.shape), np.broadcast_to(t, (len(u), steps))) + 0.012 * np.cumsum(rng.normal(size=(len(u), steps, 3)), 1) / steps ** 0.5 * np.sin(np.pi * t)[:, None])
    layer = rng.random(len(u))[:, None]
    lift = 0.0012 + (0.0042 + 0.0036 * layer) * geom.smoothstep(t, 0.0, 0.25) + 0.006 * t ** 3
    P = skull.point(path.reshape(-1, 3), np.broadcast_to(lift, (len(u), steps)).ravel()).reshape(len(u), steps, 3)
    root = skull.point(knot[None], 0.012)[0]
    ang, rad = 2 * np.pi * rng.random(len(u)), 0.009 * np.sqrt(rng.random(len(u)))
    disk = root + rad[:, None] * (np.cos(ang)[:, None] * np.array([0, 1.0, 0]) + np.sin(ang)[:, None] * np.array([0.3, 0, 0.95]))
    pull = geom.smoothstep(t, 0.72, 1.0)[None, :, None]
    P = P * (1 - pull) + disk[:, None] * pull
    out_dir = _unit(P - skull.c)
    r = width * 0.00085 * np.r_[0.35, 0.8, np.ones(steps - 2)]
    cap = geom.tubes(P, r * (0.8 + 0.5 * rng.random((len(u), 1))), sides=sides, flat=0.45, side_dir=out_dir)

    m = 22
    q = np.linspace(0, 1, m)
    spine = root + np.stack([-0.058 * (1 - np.exp(-9.0 * q)) * np.exp(-1.0 * q ** 1.5), 0 * q,
                             0.014 * np.sin(np.pi * np.clip(q * 5, 0, 1)) - length * np.clip(q - 0.06, 0, 1) ** 1.12], 1)
    body = np.interp(q, [0, 0.05, 0.16, 0.45, 0.8, 1.0], [0.008, 0.010, 0.0185, 0.021, 0.014, 0.003])
    ang, rad = 2 * np.pi * rng.random(tail), np.sqrt(rng.random(tail))
    end = 0.78 + 0.22 * rng.random(tail)
    qq = end[:, None] * q
    S = np.stack([np.interp(qq, q, spine[:, i]) for i in range(3)], -1)
    b = np.interp(qq, q, body) * rad[:, None]
    wave = 0.0022 * np.sin(2 * np.pi * (qq * 2.2 + 0.12 * rng.random((tail, 1)) + 0.15 * np.sin(ang)[:, None])) * geom.smoothstep(qq, 0.1, 0.5)
    S[..., 1] += b * np.cos(ang)[:, None] + wave
    S[..., 0] += b * np.sin(ang)[:, None] * 0.85
    out = np.stack([np.sin(ang), np.cos(ang), 0 * ang], 1)
    r = width * 0.00095 * np.interp(q, [0, 0.1, 0.8, 1], [0.8, 1, 0.8, 0.15])
    hang = geom.tubes(S, r * (0.8 + 0.5 * rng.random((tail, 1))), sides=sides, flat=0.5, side_dir=np.broadcast_to(out[:, None], S.shape))

    a = np.linspace(0, 2 * np.pi, 40)
    ring = root + np.array([-0.006, 0, 0.002]) + 0.0105 * (np.cos(a)[:, None] * np.array([0, 1.0, 0]) + np.sin(a)[:, None] * np.array([0.35, 0, 0.93]))
    return cap, hang, ring


def baby_hairs(skull, seed=11, count=900):
    """Fine short hairs along the front hairline, so it does not start as an edge."""
    rng = np.random.default_rng(seed)
    phi = rng.uniform(-105, 105, count)
    el = hairline(phi) + rng.normal(-0.6, 1.3, count)
    f, e = np.radians(phi), np.radians(el)
    u = np.stack([np.cos(e) * np.cos(f), np.cos(e) * np.sin(f), np.sin(e)], 1)
    back = _unit(np.array([-1.0, 0, 0.35]) - u * (u @ np.array([-1.0, 0, 0.35]))[:, None])
    t = np.linspace(0, 1, 6)
    L = rng.uniform(0.08, 0.22, count)[:, None]
    path = _unit(u[:, None] + back[:, None] * (L * t)[..., None] + rng.normal(0, 0.02, (count, 1, 3)) * t[None, :, None])
    P = skull.point(path.reshape(-1, 3), np.tile(0.0003 + 0.0035 * t, count)).reshape(count, 6, 3)
    return geom.tubes(P, 0.00033 * (1 - 0.6 * t), sides=3)


def brows(front, eye_c, seed, count=330):
    """One brow over the eye at eye_c: short hairs lying on the face. front(y, z) -> (x, normal) is the face's front surface."""
    rng = np.random.default_rng(seed)
    side = np.sign(eye_c[1])
    s = rng.beta(1.15, 1.25, count)
    y = side * (0.0115 + 0.0395 * s)
    arch = np.interp(s, [0, 0.35, 0.66, 1.0], [0.0165, 0.0205, 0.0222, 0.0150])
    thick = np.interp(s, [0, 0.12, 0.5, 1.0], [0.0016, 0.0022, 0.0018, 0.0005])
    z = eye_c[2] + arch + thick * rng.uniform(-1, 1, count)
    slope = np.interp(s, [0, 0.3, 0.7, 1.0], [1.15, 0.5, 0.05, -0.45]) + rng.normal(0, 0.13, count)
    L = rng.uniform(0.0055, 0.0090, count)
    t = np.linspace(0, 1, 5)
    dy, dz = side * np.cos(slope) * L, np.sin(slope) * L
    Y, Z = y[:, None] + dy[:, None] * t, z[:, None] + dz[:, None] * t - 0.0006 * t ** 2
    x, n = front(Y.ravel(), Z.ravel())
    P = np.c_[x, Y.ravel(), Z.ravel()] + n * np.tile(0.00015 + 0.0009 * np.sin(np.pi * t * 0.75), count)[:, None]
    return geom.tubes(P.reshape(count, 5, 3), 0.00017 * np.array([0.8, 1, 0.9, 0.6, 0.15]), sides=3)
