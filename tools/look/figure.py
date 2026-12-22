"""The whole figure as a list of parts, each a MuJoCo skin: body, eyes, lashes, brows, hair, top, leggings, trainers. Imports no mujoco."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter

from . import body as bodymod, clothes, geom, head

SKIN_TEXTURE = bodymod.REPO / "data/makehuman/textures/young_lightskinned_female_diffuse2.png"


HAIR = {1: {"strands": 2400, "tail": 1000, "steps": 10, "sides": 3, "width": 1.45}, 2: {"strands": 9000, "tail": 3200, "steps": 12, "sides": 3, "width": 0.8}}


@dataclass
class Part:
    name: str
    V: np.ndarray                                                  # (n, 3) m, world at q = 0
    T: np.ndarray                                                  # (t, 3)
    W: np.ndarray                                                  # (n, bodies)
    uv: np.ndarray = None                                          # (n, 2), v up
    image: np.ndarray = None                                       # (h, w, 3) uint8, row 0 at v = 1
    rgba: tuple = (1.0, 1.0, 1.0, 1.0)
    specular: float = 0.1
    shininess: float = 0.3
    emission: float = 0.0


def rgb8(img):
    return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def noise(shape, sigma, seed):
    x = gaussian_filter(np.random.default_rng(seed).normal(size=shape), sigma, mode="wrap")
    return x / x.std()


def rigid(n, B, name):
    W = np.zeros((n, len(B.bodies)))
    W[:, B.col(name)] = 1.0
    return W


def field(name, V, arm, style, B):
    """How far inside a garment's edges each point lies (m, zero pose; negative outside). `bare` is the skin that stays: it runs a little under the
    collar and the cuffs."""
    x, z = V[:, 0], V[:, 2]
    cuff = B.joint("hand_right")[2] + 0.014
    collar = style["collar_m"] - 0.22 * x - z
    if name == "top":
        return np.where(arm, z - cuff, np.minimum(z - style["hem_m"], collar))
    if name == "leggings":
        return np.where(arm, -1.0, np.minimum(style["waist_m"] - z, z - 0.070))
    return np.where(arm, cuff + 0.02 - z, 0.007 - collar)


def of_faces(F, m):
    return m[F].all(1)


def build(style, detail=1) -> list:
    """The figure's parts. `detail` 1 is for the live viewer (about a third of a million triangles), 2 for film: one more subdivision step on the
    bare skin and three times the hair."""
    from PIL import Image
    B = bodymod.load({int(k): v for k, v in style["finger_curl_deg"].items()}, spread=style["finger_spread"], lids_deg=style["upper_lid_deg"])
    V, F, W = B.V, B.F, B.W
    arm = B.weight("upper_arm", "forearm", "hand") > 0.5
    Z = {k: field(k, V, arm, style, B) for k in ("top", "leggings", "bare")}
    parts = []

    # the bare skin
    f, w, v = F, W, V
    ft, vt = B.FT, B.VT
    keep = of_faces(F, Z["bare"] > -0.005)
    for _ in range(detail):
        f, S = geom.catmull_clark(f, len(v))
        ft, L = geom.linear_split(ft, len(vt))
        v, w, vt = S @ v, S @ w, L @ vt
        keep = np.repeat(keep, 4)
    skull = head.Skull(V[B.weight("head_and_neck") > 0.95], [-0.012, 0.0, 1.588])
    f, ft = f[keep], ft[keep]
    img = np.asarray(Image.open(SKIN_TEXTURE).convert("RGB")).astype(float) / 255
    img = paint_skin(img, B, skull, style)
    g, iv, it = geom.weld_uv(f, ft)
    parts.append(Part("skin", v[iv], geom.triangles(g), w[iv], vt[it], rgb8(img), specular=0.13, shininess=0.25))

    # clothes
    off = np.where(arm, 0.0035, 0.0065 + 0.0035 * geom.smoothstep(-V[:, 2], -style["hem_m"] - 0.06, -style["hem_m"]))   # the hem hangs a little clear
    parts.append(garment("top", B, Z, off, style, 24, 0.016, taut=0.026))
    parts.append(garment("leggings", B, Z, np.full(len(V), 0.0022), style, 12, 0.006))
    for side in ("right", "left"):
        P = V[(B.weight("foot", "toe") > 0.35) & (np.sign(V[:, 1]) == (-1 if side == "right" else 1))]
        S = clothes.shoe(P, B.joint(f"foot_{side}"), B.joint(f"toe_{side}")[0], len(B.bodies), B.col(f"foot_{side}"), B.col(f"toe_{side}"))
        sv, sq, sw, extra = S["upper"]
        parts.append(Part(f"shoe_{side}", sv, geom.triangles(sq), sw, rgba=(*style["shoe_rgb"], 1), specular=0.15, shininess=0.3))
        sv, sq, sw, h = S["sole"]
        parts.append(Part(f"sole_{side}", sv, geom.triangles(sq), sw, rgba=(*style["sole_rgb"], 1), specular=0.1))
        lv, lt, lw, _ = S["laces"]
        parts.append(Part(f"laces_{side}", lv, lt, lw, rgba=(*style["lace_rgb"], 1), specular=0.05))

    # the head
    tex = head.eye_texture(style["iris_rgb"])
    face = front_surface(V, F, B)
    for s in ("r", "l"):
        P, _ = B.helpers[f"helper-{s}-eye"]
        ev, ef, euv, c, r = head.eye(P, style["gaze"])
        parts.append(Part(f"eye_{s}", ev, geom.triangles(ef), rigid(len(ev), B, "head_and_neck"), euv, tex, specular=0.9, shininess=0.95))
        for k, (n, length, lift) in {"2": (120, 0.0078, 0.55), "1": (70, 0.0042, -0.35)}.items():
            lp, lq = B.helpers[f"helper-{s}-eyelashes-{k}"]
            lv, lt, _, _ = head.lashes(lp, lq, c, 5, n, length, lift)
            parts.append(Part(f"lashes_{s}{k}", lv, lt, rigid(len(lv), B, "head_and_neck"), rgba=(*style["lash_rgb"], 1), specular=0.05))
        bv, bt, _, _ = head.brows(face, c, 9)
        parts.append(Part(f"brow_{s}", bv, bt, rigid(len(bv), B, "head_and_neck"), rgba=(*style["brow_rgb"], 1), specular=0.1))
    for g in ("helper-upper-teeth", "helper-lower-teeth"):
        tp, tq = B.helpers[g]
        parts.append(Part(g[7:].replace("-", "_"), tp, geom.triangles(tq), rigid(len(tp), B, "head_and_neck"), rgba=(0.9, 0.88, 0.82, 1)))
    himg = hair_texture(style["hair_rgb"])
    cap, tail, tie = head.ponytail_hair(skull, **HAIR[min(detail, 2)])
    for name, (hv, ht, strand, frac) in (("hair", cap), ("tail", tail), ("baby_hair", head.baby_hairs(skull))):
        u = np.random.default_rng(21).random(strand.max() + 1)[strand]
        base = {"hair": 0.0, "tail": 0.45, "baby_hair": 0.0}[name]
        parts.append(Part(name, hv, ht, rigid(len(hv), B, "head_and_neck"), np.c_[u, np.clip(base + 0.5 * frac, 0.005, 0.995)], himg, specular=0.30, shininess=0.45, emission=0.10))
    rv, rt, _, _ = geom.tubes(tie[None], np.full(len(tie), 0.0042), sides=10)
    parts.append(Part("hair_tie", rv, rt, rigid(len(rv), B, "head_and_neck"), rgba=(*style["tie_rgb"], 1), specular=0.05))
    return parts


def front_surface(V, F, B):
    """(y, z) -> (x, unit normal) on the front of the face, by interpolating the forward-facing vertices."""
    from scipy.interpolate import LinearNDInterpolator
    n = geom.normals(V, F)
    m = (B.weight("head_and_neck") > 0.9) & (n[:, 0] > 0.15) & (V[:, 0] > 0.02) & (V[:, 2] > 1.588)
    c = V[m]
    m[np.flatnonzero(m)[np.linalg.norm(np.abs(c) - [0.0551, 0.030, 1.5824], axis=1) < 0.0175]] = False
    fx = LinearNDInterpolator(V[m][:, 1:], np.c_[V[m][:, 0], n[m]])

    def at(y, z):
        r = fx(np.c_[y, z])
        bad = np.isnan(r[:, 0])
        if bad.any():
            from scipy.spatial import cKDTree
            _, i = cKDTree(V[m][:, 1:]).query(np.c_[y, z][bad])
            r[bad] = np.c_[V[m][i, 0], n[m][i]]
        return r[:, 0], head._unit(r[:, 1:])
    return at


def paint_skin(img, B, skull, style):
    """The skin texture with the scalp under the hair tinted to the hair's own colour."""
    size = img.shape[0]
    hw = B.weight("head_and_neck")
    fm = of_faces(B.F, hw > 0.6)
    val = np.concatenate([B.V, hw[:, None]], 1)[B.F[fm]]
    pos, mask = geom.raster(B.VT[B.FT[fm]], val, size, samples=40)
    u = head._unit(pos[..., :3] - skull.c)
    phi, el = head.angles(u)
    over = el - head.hairline(phi)
    scalp = np.where(mask, geom.smoothstep(over, -1.5, 5.0), 0.0)
    tint = np.asarray(style["hair_rgb"]["root"]) * 0.9
    near = np.where(mask & (over > -14), geom.smoothstep(over, -14, -5), 0.0) * (1 - scalp)       # the shaved shadow below the new hairline
    lum = gaussian_filter(img, (6, 6, 0))
    fore = np.array(style["forehead_rgb"])
    img = img + (fore * (0.7 + 0.3 * img / np.maximum(lum, 1e-3)) - img) * (0.85 * near * (np.abs(phi) < 80))[..., None]
    img = img * (1 - scalp[..., None]) + tint * (0.85 + 0.15 * img / np.maximum(lum, 1e-3)) * scalp[..., None]
    return img * np.asarray(style["skin_gain"])


def hair_texture(c, w=256, h=256):
    """u: one shade per strand; v: root to tip."""
    rng = np.random.default_rng(2)
    v = (np.arange(h) + 0.5)[::-1] / h
    ramp = np.stack([np.interp(v, [0, 0.35, 1], [c["root"][i], c["mid"][i], c["tip"][i]]) for i in range(3)], 1)
    shade = 1 + 0.20 * rng.normal(size=(1, w, 1)).clip(-1.8, 1.8)
    warm = 1 + 0.03 * rng.normal(size=(1, w, 1)) * np.array([1, 0, -1.5])
    return rgb8(ramp[:, None] * shade * warm)


def garment(name, B, Z, off, style, iters, soften, taut=None, subdiv=1):
    """Grow the garment a little past its edges, subdivide, paint, then cut it to `Z[name]`'s field (positive inside) and fold the hems."""
    near = Z[name] > -0.03
    keep = of_faces(B.F, near)
    V = B.V
    if name == "top":                                              # a close sports top presses the chest flatter than the body under it
        x, z = V[:, 0], V[:, 2]
        c = geom.smoothstep(z, 1.10, 1.20) * geom.smoothstep(-z, -1.375, -1.31) * geom.smoothstep(x, 0.0, 0.055) * (B.weight("thorax") > 0.5)
        g, used = geom.submesh(B.F, keep)
        V = V.copy()
        V[used] += (style["press"] * c[used])[:, None] * (clothes.blur(V[used], g, 0.034) @ V[used] - V[used])
    v, f, w = clothes.shell(V, B.F, B.W, keep, off, iters=iters, soften=soften, taut=taut, subdiv=subdiv)
    ft, used = geom.submesh(B.FT, keep)
    vt = B.VT[used]
    for _ in range(subdiv):
        ft, L = geom.linear_split(ft, len(vt))
        vt = L @ vt
    arm = w[:, [i for i, b in enumerate(B.bodies) if b.startswith(("upper_arm", "forearm", "hand"))]].sum(1)
    size = style["cloth_texture_px"]
    pos, covered = geom.raster(vt[ft], np.c_[v, arm][f], size, samples=14)
    img = geom.fill_holes(PAINT[name](pos, style, B), covered)
    g, iv, it = geom.weld_uv(f, ft)
    v, w, vt = v[iv], w[iv], vt[it]
    T, S, cut = clothes.clip(geom.triangles(g), field(name, v, arm[iv] > 0.5, style, B))
    v, w, vt = S @ v, S @ w, S @ vt
    v, T, src = clothes.hem(v, T, cut)
    return Part(name, v, T, w[src], vt[src], rgb8(img), specular=style[f"{name}_specular"], shininess=0.2)


def _weave(size, seed):
    return 1 + 0.016 * noise((size, size), 0.8, seed)[..., None] + 0.005 * noise((size, size), 9, seed + 1)[..., None]


def _line(d, half, soft=0.0007):
    return 1 - geom.smoothstep(np.abs(d), half, half + soft)


def paint_top(p, style, B):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a = np.abs(y)
    base = np.asarray(style["top_rgb"], float) * np.ones((*p.shape[:2], 3))
    side = np.asarray(style["accent_rgb"], float)
    line = np.asarray(style["line_rgb"], float)
    sj = B.joint("upper_arm_right")
    torso = p[..., 3] < 0.4
    # a dark side panel from the armpit to the hem, a shoulder yoke seam and a line down the sleeve
    d = np.abs(x - 0.004) - 0.042                                                                 # half the side panel's width, front to back
    k = np.where(torso & (z < 1.30) & (a > 0.05), 1 - geom.smoothstep(d, 0, 0.0008), 0.0)
    base = base + (side - base) * k[..., None]
    seam = np.where(torso & (z < 1.30), _line(d, 0.0010) * (a > 0.05), 0.0)
    yoke = _line(z - (sj[2] + 0.018 - 1.1 * a ** 2 + 0.005), 0.0010) * torso
    sleeve = np.where(~torso, _line(x - 0.014, 0.0030) * (y ** 2 > 0.192 ** 2), 0.0)
    cuff = np.where(~torso, _line(z - (B.joint("hand_right")[2] + 0.034), 0.0010), 0.0)
    for m, c in ((seam, line), (yoke, base.mean((0, 1)) * 0.6), (sleeve, line), (cuff, base.mean((0, 1)) * 0.6)):
        base = base + (c - base) * m[..., None]
    return base * _weave(p.shape[0], 31)


def paint_leggings(p, style, B):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    base = np.asarray(style["leggings_rgb"], float) * np.ones((*p.shape[:2], 3))
    line = np.asarray(style["line_rgb"], float)
    a = np.abs(y)
    m = _line(x - 0.030 + 0.03 * geom.smoothstep(z, 0.2, 0.9), 0.0022) * (a > 0.0878) * (z < 0.92)
    return (base + (line - base) * m[..., None]) * _weave(p.shape[0], 47)


PAINT = {"top": paint_top, "leggings": paint_leggings}
