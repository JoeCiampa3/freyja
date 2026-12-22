"""The look on the MuJoCo model: freyja.xml read as it is, with the figure added as skins, the primitive geoms moved to a hidden group, and a studio
round it. Skins, geom groups, lights, textures and the floor's material are drawing only: nothing here enters the dynamics
(tests/test_look.py steps both models and compares them bit for bit). `freyja.xml` itself is never written."""
from __future__ import annotations

import hashlib
import pickle
from pathlib import Path

import numpy as np
import yaml

from . import body, figure as human, mannequin

REPO = body.REPO
STYLE = REPO / "sim/models/look.yaml"
MODEL = REPO / "sim/models/freyja.xml"
CACHE = REPO / ".fy-cache/look"
FIGURES = {"human": (human, STYLE, "figure-look/1"), "shapes": (mannequin, REPO / "sim/models/mannequin.yaml", "mannequin-look/1")}
HIDDEN_GROUP = 3                                                   # MuJoCo's viewer hides groups 3 to 5 until their key is pressed
FLOOR = "floor"


class LookError(ValueError):
    pass


def _figure(name) -> tuple:
    if name not in FIGURES:
        raise LookError(f"no figure {name!r}; there are {', '.join(FIGURES)}")
    return FIGURES[name]


def load_style(path=None, figure="human") -> dict:
    _, default, schema = _figure(figure)
    path = path or default
    doc = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if doc.get("schema") != schema:
        raise LookError(f"{path}: schema is {doc.get('schema')!r}, not {schema}")
    return doc


def inputs(style_path=STYLE) -> list:
    from envelope import skin
    return [Path(style_path), MODEL, body.BODY_OBJ, body.HELPERS, body.BASE, skin.MESH, skin.PARAMS, skin.WEIGHTS, skin.MAP, human.SKIN_TEXTURE,
            Path(skin.__file__), *sorted(Path(__file__).parent.glob("*.py"))]


def parts(detail=1, style_path=None, cache=CACHE, figure="human") -> list:
    """The parts of the figure "human" (the clothed person) or "shapes" (the mannequin), from the cache when no input has changed since they were
    built (a build takes about 10 s)."""
    module, default, _ = _figure(figure)
    style_path = style_path or default
    h = hashlib.sha256(f"{detail} {np.__version__}".encode())
    for p in inputs(style_path):
        h.update(hashlib.sha256(Path(p).read_bytes()).digest())
    f = Path(cache) / f"{figure}-{detail}-{h.hexdigest()[:16]}.pkl" if cache else None
    if f and f.exists():
        return pickle.loads(f.read_bytes())
    out = module.build(load_style(style_path, figure), detail)
    if f:
        f.parent.mkdir(parents=True, exist_ok=True)
        for old in f.parent.glob(f"{figure}-{detail}-*.pkl"):
            old.unlink()
        tmp = f.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(out, protocol=5))
        tmp.replace(f)
    return out


def _texture(spec, name, img):
    import mujoco as mj
    t = spec.add_texture(name=name)
    t.type, (t.height, t.width, t.nchannel) = mj.mjtTexture.mjTEXTURE_2D, img.shape
    t.data = np.ascontiguousarray(img).tobytes()
    return t


def dress(spec, figure_parts) -> None:
    """Add the figure to a model spec as skins and hide the primitive geoms (group HIDDEN_GROUP: key 3 in MuJoCo's viewer shows them)."""
    import mujoco as mj
    names, bind = [], []
    from envelope import skin
    for n, o in skin.body_origins():
        names.append(n), bind.append(o)
    bind = np.array(bind)
    for p in figure_parts:
        m = spec.add_material(name=f"look_{p.name}")
        m.specular, m.shininess, m.emission, m.rgba = p.specular, p.shininess, p.emission, p.rgba
        if p.image is not None:
            _texture(spec, f"look_{p.name}", p.image)
            tex = [""] * int(mj.mjtTextureRole.mjNTEXROLE)
            tex[int(mj.mjtTextureRole.mjTEXROLE_RGB)] = f"look_{p.name}"
            m.textures = tex
        s = spec.add_skin(name=f"look_{p.name}")
        s.material = f"look_{p.name}"
        s.vert = p.V.astype(np.float32).ravel().tolist()
        s.face = p.T.astype(np.int32).ravel().tolist()
        if p.uv is not None:
            s.texcoord = (p.uv * [1, -1] + [0, 1]).astype(np.float32).ravel().tolist()            # MuJoCo's row 0 is v = 0
        use = np.flatnonzero((p.W > 1e-4).any(0))
        s.bodyname = [names[j] for j in use]
        s.bindpos = bind[use].ravel().tolist()
        s.bindquat = np.tile([1.0, 0, 0, 0], len(use)).tolist()
        ids = [np.flatnonzero(p.W[:, j] > 1e-4) for j in use]
        s.vertid = [i.tolist() for i in ids]
        s.vertweight = [p.W[i, j].tolist() for i, j in zip(ids, use)]
    for g in spec.geoms:
        if g.name != FLOOR:
            g.group = HIDDEN_GROUP
    for t in spec.sites:
        t.group = HIDDEN_GROUP


BACKDROP = np.array([0.80, 0.83, 0.86])


def studio(spec, tile_m=0.5) -> None:
    """A plain light studio: a matt floor with a fine metric grid that fades into the backdrop, a key light with a shadow, a soft fill and a rim."""
    import mujoco as mj
    for t in spec.textures:
        if t.type == mj.mjtTexture.mjTEXTURE_SKYBOX:
            t.rgb1, t.rgb2, t.mark = BACKDROP, BACKDROP * [0.80, 0.86, 0.93], mj.mjtMark.mjMARK_NONE
    for li in spec.lights:
        li.active = False
    n = 512
    img = np.full((n, n, 3), 0.70) * [0.97, 0.99, 1.0]
    img[:3], img[-2:], img[:, :3], img[:, -2:] = (np.array([0.52, 0.55, 0.58]),) * 4
    _texture(spec, "look_floor", human.rgb8(img))
    m = spec.add_material(name="look_floor")
    tex = [""] * int(mj.mjtTextureRole.mjNTEXROLE)
    tex[int(mj.mjtTextureRole.mjTEXROLE_RGB)] = "look_floor"
    m.textures, m.texrepeat, m.texuniform, m.specular, m.reflectance = tex, [1 / tile_m, 1 / tile_m], True, 0.05, 0.0
    floor = spec.geom(FLOOR)
    floor.material, floor.rgba = "look_floor", [1, 1, 1, 1]
    for pos, diffuse, specular, shadow in (([2.6, -2.2, 3.6], 0.62, 0.30, True), ([2.4, 3.0, 2.2], 0.20, 0.08, False), ([-3.0, 1.0, 3.0], 0.28, 0.25, False)):
        d = -np.array(pos, float) + [0, 0, 0.9]
        li = spec.worldbody.add_light(pos=pos, dir=(d / np.linalg.norm(d)).tolist())
        li.type, li.castshadow = mj.mjtLightType.mjLIGHT_DIRECTIONAL, shadow
        li.diffuse, li.specular, li.ambient = [diffuse] * 3, [specular] * 3, [0.0] * 3
        li.mode = mj.mjtCamLight.mjCAMLIGHT_FIXED
    v = spec.visual
    v.headlight.ambient, v.headlight.diffuse, v.headlight.specular = [0.34] * 3, [0.10] * 3, [0.02] * 3
    v.quality.shadowsize, v.quality.offsamples = 4096, 4
    v.global_.offwidth, v.global_.offheight = 3840, 2160
    v.rgba.haze = [*BACKDROP, 1]
    v.map.haze, v.map.shadowclip = 0.4, 2.0                            # at 1 the floor speckles with its own shadow 2 m from her
    v.map.znear = 0.005


def display_spec(detail=1, stage=True, style_path=None, model_path=MODEL, figure_parts=None, figure="human"):
    import mujoco as mj
    spec = mj.MjSpec.from_file(str(model_path))
    dress(spec, figure_parts if figure_parts is not None else parts(detail, style_path, figure=figure))
    if stage:
        studio(spec)
    return spec


def display_model(detail=1, stage=True, **kw):
    """freyja.xml compiled with the look: same bodies, joints, masses, contacts and state layout as the plain model, so any qpos plays on it."""
    return display_spec(detail, stage, **kw).compile()
