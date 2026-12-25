"""
Recordings of the controller prototype's cases (controller prototype brief 1, section 7): `fy proto record`.

    fy proto record <milestone> <case-id> [--seed K] [--view side|front] [--out DIR] [--replay-dir DIR] [--held-out-seed HEX]

Re-simulates the case (runs are deterministic) and writes, named <milestone>_<case>_s<seed>[_<view>]:
  - an animated WebP, 640 x 480 at FPS frames a second of simulated time, at most MAX_WEBP_BYTES, from a camera that
    tracks the pelvis, with a ground grid and overlays drawn into the scene: each loaded foot's centre of pressure (red
    right, blue left), the capture point (green; CoM + CoM velocity / references.lipm_omega_per_s), the outline of the
    support area (the convex hull of the soles in contact), the shove arrow while it acts (orange, pointing at the pelvis
    origin), and, as text, the time and the commanded and actual forward speed (the CoM's). The camera frames the whole
    body and the floor around the feet (CAMERA); the feet and shanks are drawn see-through (SEE_THROUGH_ALPHA) so the markers
    under them show, and a top-down map in the corner (MAP_*) repeats the soles, the support outline, each foot's centre of
    pressure, the CoM, the capture point and the shove, oriented as the camera sees them. A long run that cannot fit
    MAX_WEBP_BYTES at the lowest quality keeps every n-th frame and shows each n times as long (still real time);
  - a strip of eight still frames as one PNG (4 x 2 frames at half size), each labelled with its time: for a shove case
    around the shove (STRIP_SHOVE_S after its onset: just before, during, and through the recovery), otherwise evenly spaced;
  - a replay file (.npz: t, the full model's 40-entry qpos at REPLAY_HZ as float32, qpos_names) for `fy view --replay`.
None of the camera, grid or overlays is in the model. Needs an OpenGL context: MUJOCO_GL=egl on a headless machine.
Defaults: --out docs/memos/memo129-assets/, --replay-dir sim/benchmarks/proto_replays/.
"""
from __future__ import annotations

import argparse
import io
import math
import sys
from pathlib import Path

import numpy as np


import proto

FPS = 25
WIDTH, HEIGHT = 640, 480
MAX_WEBP_BYTES = 4_000_000     # "at most 4 MB" (brief section 7), read as decimal megabytes: the stricter reading
WEBP_QUALITIES = (70, 55, 40, 25)     # tried in turn until the file fits
REPLAY_HZ = 100
GRID_STEP_M, GRID_HALF_M = 0.25, 2.5
VIEWS = {"side": 90.0, "front": 180.0}     # camera azimuth, degrees: side looks along +y (she walks to the right), front along -x
COLORS = {"right": (0.9, 0.15, 0.15, 1.0), "left": (0.15, 0.35, 0.95, 1.0), "cp": (0.1, 0.8, 0.2, 1.0), "support": (0.95, 0.85, 0.1, 1.0),
          "shove": (1.0, 0.55, 0.0, 1.0), "load": (0.25, 0.25, 0.3, 1.0), "grid": (0.55, 0.55, 0.55, 1.0)}
# the camera: it looks at LOOKAT_Z_M above the pelvis's floor point from DISTANCE_M, ELEVATION_DEG down (MuJoCo's default 45 deg
# vertical field of view): about 2.2 m of height in view, the whole body and about 0.6 m of floor in front of the feet
CAMERA = {"distance_m": 2.7, "elevation_deg": -12.0, "lookat_z_m": 0.88}
SEE_THROUGH = ("foot", "toe", "shank")       # bodies drawn see-through, so the floor markers under them show
SEE_THROUGH_ALPHA = 0.35
MAP_PX, MAP_HALF_M, MAP_MARGIN_PX = 210, 0.2, 8   # the top-down map: MAP_PX square, MAP_HALF_M either side of the feet's midpoint
STRIP_COUNT = 8
STRIP_SHOVE_S = (-0.5, 0.04, 0.2, 0.4, 0.7, 1.2, 2.0, 3.5)   # a shove case's strip: these times after the shove begins
WEBP_STRIDES = (1, 2, 3, 4, 6, 8)   # a run too long for MAX_WEBP_BYTES keeps every n-th frame, each shown n times as long


def convex_hull(points) -> np.ndarray:
    """Andrew's monotone chain on (n, 2) points -> the hull's vertices counter-clockwise (no repeat of the first)."""
    pts = sorted(map(tuple, np.asarray(points, dtype=float)))
    if len(pts) <= 2:
        return np.array(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def capture_point(com_xy, com_vel_xy, omega) -> np.ndarray:
    return np.asarray(com_xy) + np.asarray(com_vel_xy) / float(omega)


def names(milestone, case_id, seed, view=None, variant=None) -> str:
    return (f"{variant}_" if variant else "") + f"{milestone}_{case_id}_s{seed}" + (f"_{view}" if view else "")


class Overlay:
    """Draws the ground grid and the overlays of row k into a renderer's scene."""

    def __init__(self, omega, loaded=()):
        import mujoco as mj
        self.mj, self.omega, self.loaded = mj, float(omega), tuple(loaded)

    def _geom(self, scene):
        if scene.ngeom >= scene.maxgeom:
            return None
        g = scene.geoms[scene.ngeom]
        scene.ngeom += 1
        return g

    def line(self, scene, a, b, rgba, width=2.0):
        g = self._geom(scene)
        if g is not None:
            self.mj.mjv_initGeom(g, self.mj.mjtGeom.mjGEOM_LINE, np.zeros(3), np.zeros(3), np.eye(3).ravel(), np.array(rgba, dtype=np.float32))
            self.mj.mjv_connector(g, self.mj.mjtGeom.mjGEOM_LINE, width, np.asarray(a, float), np.asarray(b, float))

    def arrow(self, scene, a, b, rgba, width=0.02):
        g = self._geom(scene)
        if g is not None:
            self.mj.mjv_initGeom(g, self.mj.mjtGeom.mjGEOM_ARROW, np.zeros(3), np.zeros(3), np.eye(3).ravel(), np.array(rgba, dtype=np.float32))
            self.mj.mjv_connector(g, self.mj.mjtGeom.mjGEOM_ARROW, width, np.asarray(a, float), np.asarray(b, float))

    def sphere(self, scene, p, r, rgba):
        g = self._geom(scene)
        if g is not None:
            self.mj.mjv_initGeom(g, self.mj.mjtGeom.mjGEOM_SPHERE, np.array([r, r, r]), np.asarray(p, float), np.eye(3).ravel(), np.array(rgba, dtype=np.float32))

    def items(self, model, data, rec, k) -> dict:
        """The overlay's contents at row k, world frame: each sole's corners, each loaded foot's centre of pressure, the support
        outline, the CoM, the capture point and the shove force (zero when none acts)."""
        tr = rec.tr
        out = {"soles": {}, "cop": {}, "hull": None, "com": np.asarray(tr["com_xy"][k]).copy(), "shove": np.asarray(tr["shove_n"][k]).copy(),
               "pelvis": data.xpos[rec.pelvis].copy()}
        corners = []
        for s in proto.SIDES:
            sole = proto.sole_corners_world(model, data, s)
            out["soles"][s] = sole[:, :2]
            f = rec.feet[s]
            if f["fz"][k] > proto.pm.CONTACT_BW * rec.weight:
                g = rec.sole[s]
                R = data.geom_xmat[g].reshape(3, 3)
                hz = model.geom_size[g][2]
                out["cop"][s] = (data.geom_xpos[g] + R @ np.array([f["cop_sole"][k][0], f["cop_sole"][k][1], -hz]))[:2]
                corners += list(sole[:, :2])
        if corners:
            out["hull"] = convex_hull(corners)
        out["cp"] = capture_point(tr["com_xy"][k], tr["com_vel_xy"][k], self.omega)
        return out

    def draw(self, scene, model, data, rec, k) -> dict:
        tr = rec.tr
        c = np.round(tr["pelvis_xy"][k] / GRID_STEP_M) * GRID_STEP_M
        z = 0.0005
        for v in np.arange(-GRID_HALF_M, GRID_HALF_M + 1e-9, GRID_STEP_M):
            self.line(scene, (c[0] + v, c[1] - GRID_HALF_M, z), (c[0] + v, c[1] + GRID_HALF_M, z), COLORS["grid"], 1.0)
            self.line(scene, (c[0] - GRID_HALF_M, c[1] + v, z), (c[0] + GRID_HALF_M, c[1] + v, z), COLORS["grid"], 1.0)
        it = self.items(model, data, rec, k)
        for s, p in it["cop"].items():
            self.sphere(scene, (p[0], p[1], 0.006), 0.02, COLORS[s])
        if it["hull"] is not None:
            hull = it["hull"]
            for i in range(len(hull)):
                a, b = hull[i], hull[(i + 1) % len(hull)]
                self.line(scene, (a[0], a[1], 0.003), (b[0], b[1], 0.003), COLORS["support"], 4.0)
        cp = it["cp"]
        self.sphere(scene, (cp[0], cp[1], 0.008), 0.024, COLORS["cp"])
        for side in self.loaded:                                             # M6: the weight she carries, the size of 1 kg of steel
            self.sphere(scene, data.xipos[self.mj.mj_name2id(model, self.mj.mjtObj.mjOBJ_BODY, f"hand_{side}")], 0.031, COLORS["load"])
        f = it["shove"]
        if np.any(f):
            p = it["pelvis"]
            u = f / np.linalg.norm(f)
            self.arrow(scene, p - 0.5 * u, p - 0.05 * u, COLORS["shove"], 0.03)
        return it


def see_through(scene, model, alpha=SEE_THROUGH_ALPHA):
    """Make the scene's geoms of the SEE_THROUGH bodies translucent (rendering only; the model is untouched)."""
    import mujoco as mj
    names = [mj.mj_id2name(model, mj.mjtObj.mjOBJ_BODY, b) or "" for b in range(model.nbody)]
    want = {b for b, n in enumerate(names) if n.split("_")[0] in SEE_THROUGH}
    for i in range(scene.ngeom):
        g = scene.geoms[i]
        if g.objtype == int(mj.mjtObj.mjOBJ_GEOM) and 0 <= g.objid < model.ngeom and int(model.geom_bodyid[g.objid]) in want:
            g.rgba[3] = alpha


def view_axes(view) -> tuple:
    """(right, away) horizontal unit vectors of the camera of a view: the image's right and the direction it looks."""
    a = math.radians(VIEWS[view])
    return np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:        # Pillow before 10.1: the fixed bitmap font
        return ImageFont.load_default()


def draw_map(img, items, view, centre):
    """The top-down map in the image's lower right corner, oriented as the camera sees the floor (its right is the image's
    right, the direction it looks is up)."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    right, away = view_axes(view)
    x0, y0 = img.width - MAP_PX - MAP_MARGIN_PX, img.height - MAP_PX - MAP_MARGIN_PX
    scale = MAP_PX / (2 * MAP_HALF_M)

    def px(p):
        v = np.asarray(p, dtype=float)[:2] - centre
        return (x0 + MAP_PX / 2 + scale * float(v @ right), y0 + MAP_PX / 2 - scale * float(v @ away))
    d.rectangle([x0, y0, x0 + MAP_PX, y0 + MAP_PX], fill=(255, 255, 255), outline=(60, 60, 60), width=2)
    rgb = {k: tuple(int(255 * c) for c in v[:3]) for k, v in COLORS.items()}
    for s, sole in items["soles"].items():
        d.polygon([px(p) for p in sole], fill=(225, 225, 225), outline=rgb[s], width=2)
    if items["hull"] is not None:
        h = [px(p) for p in items["hull"]]
        d.line(h + h[:1], fill=(200, 160, 0), width=2)
    for s, p in items["cop"].items():
        x, y = px(p)
        d.ellipse([x - 5, y - 5, x + 5, y + 5], fill=rgb[s], outline=(0, 0, 0))
    x, y = px(items["com"])
    d.line([x - 6, y, x + 6, y], fill=(0, 0, 0), width=2)
    d.line([x, y - 6, x, y + 6], fill=(0, 0, 0), width=2)
    x, y = px(items["cp"])
    d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=rgb["cp"], outline=(0, 0, 0))
    f = items["shove"]
    if np.any(f):
        u = f[:2] / np.linalg.norm(f[:2])
        a, b = px(items["com"] - 0.15 * u), px(items["com"] - 0.03 * u)
        d.line([a, b], fill=rgb["shove"], width=5)
        d.ellipse([b[0] - 5, b[1] - 5, b[0] + 5, b[1] + 5], fill=rgb["shove"])
    f10 = _font(11)
    d.text((x0 + 4, y0 + 3), "top view: + CoM  o capture pt", fill=(0, 0, 0), font=f10)
    d.text((x0 + 4, y0 + MAP_PX - 15), "CoP right/left (red/blue)", fill=(0, 0, 0), font=f10)


def _text(img, lines, size=16):
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    font = _font(size)
    y = 6
    for ln in lines:
        box = d.textbbox((6, y), ln, font=font)
        d.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill=(255, 255, 255))
        d.text((6, y), ln, fill=(0, 0, 0), font=font)
        y += size + 6


def save_webp(frames, path, fps=FPS) -> tuple:
    """-> (bytes, quality, stride): the first (stride, quality) in WEBP_STRIDES x WEBP_QUALITIES order that fits MAX_WEBP_BYTES
    (the last one if none does). A stride n keeps every n-th frame and shows each n / fps s, so the playback stays real time."""
    for stride in WEBP_STRIDES:
        kept = frames[::stride]
        for q in WEBP_QUALITIES:
            buf = io.BytesIO()
            kept[0].save(buf, format="WEBP", save_all=True, append_images=kept[1:], duration=int(round(1000 * stride / fps)), loop=0, quality=q, method=4)
            if buf.tell() <= MAX_WEBP_BYTES or (q == WEBP_QUALITIES[-1] and stride == WEBP_STRIDES[-1]):
                Path(path).write_bytes(buf.getvalue())
                return buf.tell(), q, stride
    raise AssertionError("unreachable")


def strip_indices(times, shove_onset_s=None, count=STRIP_COUNT) -> list:
    """The frames of the strip: nearest to STRIP_SHOVE_S after the shove's onset for a shove case (those past the end dropped
    for evenly spaced ones), otherwise evenly spaced over the run."""
    times = np.asarray(times, dtype=float)
    if shove_onset_s is None:
        return list(np.linspace(0, len(times) - 1, count).round().astype(int))
    want = [shove_onset_s + d for d in STRIP_SHOVE_S if shove_onset_s + d <= times[-1] + 1e-9]
    idx = [int(np.argmin(np.abs(times - w))) for w in want]
    if len(idx) < count:
        idx = sorted(idx + list(np.linspace(0, len(times) - 1, count - len(idx)).round().astype(int)))
    return idx


def save_strip(frames, path, idx, times, shove_onset_s=None, cols=4) -> Path:
    """The frames idx as a strip at half size, each labelled with its time (and with the time since the shove began)."""
    from PIL import Image, ImageDraw
    w, h = frames[0].width // 2, frames[0].height // 2
    rows = int(math.ceil(len(idx) / cols))
    strip = Image.new("RGB", (cols * w, rows * h), (255, 255, 255))
    font = _font(18)
    for n, i in enumerate(idx):
        tile = frames[i].resize((w, h))
        d = ImageDraw.Draw(tile)
        label = f"t {times[i]:.2f} s" + ("" if shove_onset_s is None else f"  ({times[i] - shove_onset_s:+.2f} s)")
        box = d.textbbox((6, h - 26), label, font=font)
        d.rectangle([box[0] - 3, box[1] - 2, box[2] + 3, box[3] + 2], fill=(255, 255, 160))
        d.text((6, h - 26), label, fill=(0, 0, 0), font=font)
        d.rectangle([0, 0, w - 1, h - 1], outline=(80, 80, 80))
        strip.paste(tile, ((n % cols) * w, (n // cols) * h))
    strip.save(path, format="PNG", optimize=True)
    return Path(path)


def save_replay(path, t, qpos_full, qpos_names) -> Path:
    np.savez_compressed(path, t=np.asarray(t, dtype=np.float64), qpos=np.asarray(qpos_full, dtype=np.float32), qpos_names=np.array(qpos_names))
    return Path(path)


def record(milestone, case_id, seed=0, *, view="side", out_dir=None, replay_dir=None, held_out_seed=None, gates=None, options=None,
           variant=None) -> dict:
    """-> {"files": [webp, strip, replay], "webp_bytes", "quality", "frames", "outcome", "passed"}.
    variant: a report-only experiment's variant (protoexperiment.Variant: name, scenario(), hook()), applied to the run and named
    in the overlay text and at the front of the file names; None records the case as the gate runs it."""
    import mujoco as mj
    from PIL import Image
    import protogate
    if view not in VIEWS:
        raise proto.ProtoError(f"view must be one of {sorted(VIEWS)}")
    gates = gates or proto.load_gates()
    case, scenario = protogate.resolve_case(milestone, case_id, held_out_seed, gates)
    tag = None
    if variant is not None:
        tag, scenario = variant.name, variant.scenario(scenario)
    out_dir = Path(out_dir or protogate.MEMO_ASSETS)
    replay_dir = Path(replay_dir or protogate.REPLAY_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)
    replay_dir.mkdir(parents=True, exist_ok=True)
    opts = options if options is not None else proto.load_options()
    dt = float(opts["timestep_s"])
    stride = max(1, int(round(1.0 / (FPS * dt))))
    keep = max(1, int(round(1.0 / (REPLAY_HZ * dt))))
    overlay = Overlay(gates["references"]["lipm_omega_per_s"], (case.get("arms") or {}).get("loaded_hands", ()))
    state = {"renderer": None, "frames": [], "times": []}
    cam = mj.MjvCamera()
    cam.type = mj.mjtCamera.mjCAMERA_FREE
    cam.distance, cam.elevation, cam.azimuth = CAMERA["distance_m"], CAMERA["elevation_deg"], VIEWS[view]
    push = case.get("push") if case.get("kind") == "push" else None

    def on_row(k, model, data, rec):
        if k % stride:
            return
        if state["renderer"] is None:
            model.vis.global_.offwidth, model.vis.global_.offheight = max(WIDTH, model.vis.global_.offwidth), max(HEIGHT, model.vis.global_.offheight)
            state["renderer"] = mj.Renderer(model, HEIGHT, WIDTH, max_geom=4000)
        r = state["renderer"]
        p = rec.tr["pelvis_xy"][k]
        cam.lookat[:] = (p[0], p[1], CAMERA["lookat_z_m"])
        r.update_scene(data, cam)
        see_through(r.scene, model)
        items = overlay.draw(r.scene, model, data, rec, k)
        img = Image.fromarray(r.render())
        cmd, act = rec.tr["command"][k][0], rec.tr["com_vel_xy"][k][0]
        if case.get("kind") == "turn":                                       # forward is where the pelvis points
            a = rec.tr["pelvis_yaw"][k]
            act = float(rec.tr["com_vel_xy"][k] @ (np.cos(a), np.sin(a)))
        lines = [f"{milestone} {case_id} seed {seed}   t {k * dt:6.2f} s", f"forward speed: command {cmd:5.2f}  actual {act:5.2f} m/s"]
        if case.get("kind") == "turn":
            lines.append(f"turn rate: command {np.degrees(rec.tr['command'][k][2]):4.0f} deg/s   heading {np.degrees(a):5.0f} deg")
        if tag:
            lines.append(f"experiment {tag}")
        if case.get("arms"):
            lines.append(f"carrying {case['arms']['kg']:g} kg in {' and '.join(case['arms']['loaded_hands'])} hand (she is not told)")
        if push is not None:
            lines.append(f"shove {push['delta_v_mps']:.3f} m/s toward {push['direction_deg']:.0f} deg at {push['onset_s']:.2f} s"
                         + ("   << SHOVE" if np.any(items["shove"]) else ""))
        _text(img, lines)
        feet_mid = np.mean([s.mean(axis=0) for s in items["soles"].values()], axis=0)
        draw_map(img, items, view, feet_mid)
        state["frames"].append(img)
        state["times"].append(k * dt)

    try:
        res = proto.run_case(case, seed, scenario, gates=gates, options=opts, on_row=on_row, keep_qpos_every=keep,
                             experiment=variant.hook() if variant is not None else None)
    finally:
        if state["renderer"] is not None:
            state["renderer"].close()
    frames = state["frames"]
    if not frames:
        raise proto.ProtoError("no frame was rendered")
    base = names(milestone, case_id, seed, view, tag)
    webp = out_dir / f"{base}.webp"
    size, q, kept_every = save_webp(frames, webp)
    onset = push["onset_s"] if push is not None else None
    idx = strip_indices(state["times"], onset)
    strip = save_strip(frames, out_dir / f"{base}_strip.png", idx, state["times"], onset)
    sim, derived = res["sim"], res["setup"].derived
    replay = save_replay(replay_dir / f"{names(milestone, case_id, seed, None, tag)}.npz", sim.qpos_t, derived.expand(sim.qpos), derived.names)
    return {"files": [webp, strip, replay], "webp_bytes": int(size), "quality": q, "frames": len(frames), "webp_every": kept_every,
            "strip_s": [round(state["times"][i], 3) for i in idx], "outcome": res["outcome"], "passed": res["passed"]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto record", description="Re-simulate a case and write its recording, frame strip and replay file.")
    ap.add_argument("milestone")
    ap.add_argument("case_id")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--view", choices=sorted(VIEWS), default="side")
    ap.add_argument("--out", help="directory for the WebP and the strip (default docs/memos/memo129-assets/)")
    ap.add_argument("--replay-dir", help="directory for the replay file (default sim/benchmarks/proto_replays/)")
    ap.add_argument("--held-out-seed")
    args = ap.parse_args(argv)
    try:
        r = record(args.milestone, args.case_id, args.seed, view=args.view, out_dir=args.out, replay_dir=args.replay_dir, held_out_seed=args.held_out_seed)
    except (proto.ProtoError, proto.ModelHashError) as e:
        print(f"proto record: {e}", file=sys.stderr)
        return 2
    print(f"{args.milestone} {args.case_id} seed {args.seed}: {r['outcome']}, {'PASS' if r['passed'] else 'FAIL'}; {r['frames']} frames, "
          f"WebP {r['webp_bytes'] / 1e6:.2f} MB at quality {r['quality']}, every {r['webp_every']} frame(s); strip at {r['strip_s']} s")
    for f in r["files"]:
        print(f"  {f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
