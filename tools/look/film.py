"""Stills and films of the look, offscreen.

Each picture is the average of `samples` renders. Between them the camera moves by part of a pixel (smooth edges), the key light by a little (soft
shadow edges), and a second shadowed light takes the next direction of a dome over the figure, which adds up to the soft shade of an open sky. All of
it is MuJoCo's own renderer; more samples cost time in proportion."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import model as lookmodel

VIEWS = {"front": 180.0, "three-quarter": 145.0, "side": 90.0, "back": 0.0, "back-quarter": 35.0}
FRAMES = {"body": (0.90, 2.75, -5.0), "bust": (1.47, 0.95, -3.0), "face": (1.575, 0.55, -1.0), "feet": (0.10, 0.75, -14.0), "wide": (0.90, 4.2, -8.0)}
KEY, DOME = 1, 2                                                   # which of the studio's lights take the two shadows (scene order, after the headlight)


def _halton(i, b):
    f, r = 1.0, 0.0
    while i:
        f /= b
        r += f * (i % b)
        i //= b
    return r


class Camera:
    """A film camera: looks at a point, from an azimuth, elevation and distance (MuJoCo's conventions, degrees and m)."""

    def __init__(self, lookat, distance, azimuth, elevation, fovy=None):
        self.lookat, self.distance, self.azimuth, self.elevation = np.asarray(lookat, float), distance, azimuth, elevation


class Studio:
    def __init__(self, width=1280, height=720, detail=2, samples=16, fovy=28.0, spec=None, grade=True):
        import mujoco as mj
        self.mj = mj
        spec = spec or lookmodel.display_spec(detail)
        spec.visual.global_.fovy = fovy
        spec.visual.global_.offwidth, spec.visual.global_.offheight = max(width, 640), max(height, 480)
        spec.visual.quality.offsamples = 0 if samples > 4 else 4
        self.model = spec.compile()
        self.model.geom_size[self.model.geom(lookmodel.FLOOR).id, :2] = 0                         # drawn without an edge: a film can walk past the model's 10 m
        self.data = mj.MjData(self.model)
        self.fov_scale = np.tan(np.radians(22.5)) / np.tan(np.radians(fovy / 2))                  # FRAMES' distances are for a 45 degree lens
        self.size, self.samples, self.grade = (width, height), samples, grade
        self.r = mj.Renderer(self.model, height, width, max_geom=4000)
        self.r.scene.flags[mj.mjtRndFlag.mjRND_HAZE] = 1

    def close(self):
        self.r.close()

    def pose(self, qpos=None):
        self.data.qpos[:] = self.model.qpos0 if qpos is None else qpos
        self.mj.mj_kinematics(self.model, self.data)
        self.mj.mj_comPos(self.model, self.data)
        self.mj.mj_camlight(self.model, self.data)

    def shot(self, cam: Camera, overlay=None) -> np.ndarray:
        """The picture (h, w, 3) uint8 of the posed model. `overlay(scene)` may add geoms to every sample's scene."""
        mj, scene = self.mj, self.r.scene
        c = mj.MjvCamera()
        c.lookat[:], c.distance, c.azimuth, c.elevation = cam.lookat, cam.distance * self.fov_scale, cam.azimuth, cam.elevation
        self.r.update_scene(self.data, c)
        if overlay:
            overlay(scene)
        eye = [(np.array(g.pos), np.array(g.forward), np.array(g.up)) for g in scene.camera]
        key, dome = scene.lights[KEY], scene.lights[DOME]
        k0 = np.array(key.dir)
        centre = np.array([cam.lookat[0], cam.lookat[1], 0.9])
        n = self.samples
        acc = np.zeros((self.size[1], self.size[0], 3), np.float32)
        px = 2 * scene.camera[0].frustum_top / scene.camera[0].frustum_near / self.size[1]
        for i in range(n):
            h = np.array([_halton(i + 1, b) for b in (2, 3, 5, 7)])
            if n > 1:
                for g, (_, fw, up) in zip(scene.camera, eye):
                    right = np.cross(fw, up)
                    f2 = fw + px * ((h[0] - 0.5) * right + (h[1] - 0.5) * up)
                    g.forward[:] = f2 / np.linalg.norm(f2)
                d = k0 + 0.10 * (np.array([h[2], h[3], _halton(i + 1, 11)]) - 0.5)
                key.dir[:] = d / np.linalg.norm(d)
                z = np.sqrt(0.06 + 0.94 * h[2])                                                   # a cosine-weighted dome, a little above the horizon
                a = 2 * np.pi * h[3]
                dome.dir[:] = [-np.cos(a) * np.sqrt(1 - z * z), -np.sin(a) * np.sqrt(1 - z * z), -z]
                dome.castshadow = 1
                dome.diffuse[:], dome.specular[:] = [0.40] * 3, [0.06] * 3
            for li in (key, dome):
                li.pos[:] = centre - 4.0 * np.array(li.dir)
            acc += self.r.render()
        for g, (_, fw, _) in zip(scene.camera, eye):
            g.forward[:] = fw
        img = acc / n / 255.0
        if self.grade:
            img = np.clip(img, 0, 1)
            img = img + 0.10 * (img * img * (3 - 2 * img) - img)                                  # a light contrast curve
        return (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)


def still_camera(frame, azimuth, at=(0.0, 0.0)) -> Camera:
    z, dist, el = FRAMES[frame]
    return Camera([at[0], at[1], z], dist, azimuth, el)


def load_motion(path, model) -> tuple:
    """(t, qpos (n, nq)) of a run, a gait replay or a controller replay (.npz with `t` and `qpos`)."""
    with np.load(path, allow_pickle=False) as z:
        if not {"t", "qpos"} <= set(z.files):
            raise lookmodel.LookError(f"{Path(path).name}: no t and qpos; found {', '.join(sorted(z.files))}")
        t, q = np.asarray(z["t"], float), np.asarray(z["qpos"], float)
    if q.ndim != 2 or q.shape[1] != model.nq or len(q) != len(t):
        raise lookmodel.LookError(f"{Path(path).name}: qpos {q.shape} does not fit the model ({model.nq} coordinates)")
    return t, q


def frame_times(t, fps, speed=1.0, start=None, stop=None) -> np.ndarray:
    a, b = t[0] if start is None else max(t[0], start), t[-1] if stop is None else min(t[-1], stop)
    return a + np.arange(int(np.floor((b - a) * fps / speed + 1e-9)) + 1) * speed / fps


def follow(t, xy, times, smooth_s=0.6) -> np.ndarray:
    """The camera's floor point: the pelvis's own path, averaged over `smooth_s`, so the picture does not bob with each step."""
    from scipy.ndimage import gaussian_filter1d
    g = np.linspace(t[0], t[-1], max(2, int((t[-1] - t[0]) * 100)))
    p = np.stack([np.interp(g, t, xy[:, i]) for i in (0, 1)], 1)
    p = gaussian_filter1d(p, smooth_s * 100 / 2, axis=0, mode="nearest") if len(g) > 5 else p
    return np.stack([np.interp(times, g, p[:, i]) for i in (0, 1)], 1)


class Writer:
    """Frames to .mp4 (H.264 through ffmpeg) or, without ffmpeg or by name, animated .webp."""

    def __init__(self, path, size, fps, crf=17):
        self.path, self.fps, self.frames, self.proc = Path(path), fps, [], None
        if self.path.suffix == ".mp4":
            exe = shutil.which("ffmpeg")
            if not exe:
                raise lookmodel.LookError("ffmpeg is not on the PATH; install it or name a .webp file")
            self.proc = subprocess.Popen([exe, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-",
                                          "-c:v", "libx264", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(self.path)], stdin=subprocess.PIPE)
        elif self.path.suffix != ".webp":
            raise lookmodel.LookError(f"{self.path.name}: name a .mp4 or a .webp file")

    def add(self, img):
        if self.proc:
            self.proc.stdin.write(img.tobytes())
        else:
            from PIL import Image
            self.frames.append(Image.fromarray(img))

    def close(self):
        if self.proc:
            self.proc.stdin.close()
            if self.proc.wait():
                raise lookmodel.LookError("ffmpeg failed; its message is above")
        elif self.frames:
            self.frames[0].save(self.path, save_all=True, append_images=self.frames[1:], duration=round(1000 / self.fps), loop=0, quality=80, method=4)


def film(studio, motion, out, frame="body", azimuth=90.0, fps=30, speed=1.0, orbit_dps=0.0, start=None, stop=None, progress=None) -> int:
    """Render a motion file to `out`. The camera follows the pelvis; `orbit_dps` turns it slowly round her. Returns the number of frames."""
    t, q = load_motion(motion, studio.model)
    times = frame_times(t, fps, speed, start, stop)
    path = follow(t, q[:, :2], times)
    w = Writer(out, studio.size, fps)
    for i, (s, at) in enumerate(zip(times, path)):
        studio.pose(q[min(np.searchsorted(t, s + 1e-9, side="right"), len(t)) - 1])
        w.add(studio.shot(still_camera(frame, azimuth + orbit_dps * i / fps, at)))
        if progress:
            progress(i + 1, len(times))
    w.close()
    return len(times)
