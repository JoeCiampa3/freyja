"""`fy look`: stills, films and a live view of the human-looking figure (memo 142). Display only; it reads the model and writes only --out."""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

SHEET = (("body", "front"), ("body", "three-quarter"), ("body", "side"), ("body", "back"), ("bust", "front"), ("bust", "three-quarter"), ("bust", "side"),
         ("feet", "three-quarter"))


def _size(s):
    try:
        w, h = (int(x) for x in s.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{s!r}: give WIDTHxHEIGHT, such as 1920x1080") from None
    if min(w, h) < 16 or w % 2 or h % 2:
        raise argparse.ArgumentTypeError(f"{s!r}: both sides must be even and at least 16")
    return w, h


def _angle(s):
    from .film import VIEWS
    if s in VIEWS:
        return VIEWS[s]
    try:
        return float(s)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{s!r}: give one of {', '.join(VIEWS)} or an azimuth in degrees") from None


def build_parser() -> argparse.ArgumentParser:
    from .film import FRAMES
    ap = argparse.ArgumentParser(prog="fy look", description=__doc__)
    sub = ap.add_subparsers(dest="command", required=True)
    p = sub.add_parser("still", help="one picture")
    p.add_argument("--out", required=True)
    p.add_argument("--frame", choices=sorted(FRAMES), default="body")
    p.add_argument("--view", type=_angle, default=145.0, help="front, three-quarter, side, back, back-quarter or an azimuth in degrees")
    p.add_argument("--motion", metavar="FILE", help="pose her from a run or replay (.npz with t and qpos); default: standing")
    p.add_argument("--at", type=float, default=0.0, metavar="S", help="the time in that file")
    p.add_argument("--size", type=_size, default=(1600, 1600))
    p.add_argument("--samples", type=int, default=64)
    p = sub.add_parser("sheet", help="one picture of eight views, for review")
    p.add_argument("--out", required=True)
    p.add_argument("--samples", type=int, default=16)
    p = sub.add_parser("film", help="a video of a run, a gait replay or a controller replay")
    p.add_argument("motion", metavar="FILE", help=".npz with t and qpos")
    p.add_argument("--out", required=True, help=".mp4 (needs ffmpeg) or .webp")
    p.add_argument("--frame", choices=sorted(FRAMES), default="body")
    p.add_argument("--view", type=_angle, default=100.0)
    p.add_argument("--orbit", type=float, default=0.0, metavar="DEG_PER_S", help="turn the camera round her as it plays")
    p.add_argument("--size", type=_size, default=(1280, 720))
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--speed", type=float, default=1.0, help="0.5 plays at half speed")
    p.add_argument("--start", type=float), p.add_argument("--stop", type=float)
    p.add_argument("--samples", type=int, default=12, help="renders averaged per frame: 1 is a quick draft, 32 is smooth")
    p.add_argument("--detail", type=int, choices=(1, 2), default=1, help="2 is the finer mesh (3 times the triangles, for close-ups); default 1")
    p = sub.add_parser("play", help="watch live in MuJoCo's viewer (key 3 shows the primitive geoms)")
    p.add_argument("motion", nargs="?", metavar="FILE", help=".npz with t and qpos; without it she stands")
    p.add_argument("--speed", type=float, default=1.0)
    for p in sub.choices.values():
        p.add_argument("--figure", choices=("human", "shapes"), default="human", help="human: the clothed person; shapes: the jointed mannequin")
    return ap


def play(motion, speed, figure="human") -> int:
    import mujoco as mj
    import mujoco.viewer

    from . import film, model
    m = model.display_model(detail=1, figure=figure)
    d = mj.MjData(m)
    t, q = film.load_motion(motion, m) if motion else ([0.0], [m.qpos0])
    start = time.perf_counter()
    with mujoco.viewer.launch_passive(m, d) as v:
        while v.is_running():
            s = (time.perf_counter() - start) * speed
            s = t[0] + (s % (t[-1] - t[0]) if t[-1] > t[0] else 0.0)
            import numpy as np
            d.qpos[:] = q[max(0, int(np.searchsorted(t, s, side="right")) - 1)]
            mj.mj_forward(m, d)
            v.sync()
            time.sleep(0.01)
    return 0


def main(argv=None, default_root=None) -> int:
    a = build_parser().parse_args(argv)
    if sys.platform.startswith("linux") and a.command != "play":                                  # drawn offscreen, so no display is needed
        os.environ.setdefault("MUJOCO_GL", "egl")
    from . import film, model
    try:
        if a.command == "play":
            return play(a.motion, a.speed, a.figure)
        if a.samples < 1:
            raise model.LookError("--samples must be at least 1")
        from PIL import Image
        Path(a.out).resolve().parent.mkdir(parents=True, exist_ok=True)
        size = a.size if a.command != "sheet" else (600, 750)
        S = film.Studio(*size, samples=a.samples, spec=model.display_spec(getattr(a, "detail", 2), figure=a.figure))
        try:
            if a.command == "film":
                t0 = time.time()

                def progress(i, n):
                    if i == 1 or i % 30 == 0 or i == n:
                        print(f"fy look: frame {i} of {n}, {time.time() - t0:.0f} s", flush=True)
                n = film.film(S, a.motion, a.out, a.frame, a.view, a.fps, a.speed, a.orbit, a.start, a.stop, progress)
                print(f"fy look: {n} frames to {a.out}")
            elif a.command == "still":
                at, q = (0.0, 0.0), None
                if a.motion:
                    import numpy as np
                    t, Q = film.load_motion(a.motion, S.model)
                    q = Q[max(0, int(np.searchsorted(t, a.at + 1e-9, side="right")) - 1)]
                    at = q[:2]
                S.pose(q)
                Image.fromarray(S.shot(film.still_camera(a.frame, a.view, at))).save(a.out)
                print(f"fy look: wrote {a.out}")
            else:
                S.pose()
                tiles = [Image.fromarray(S.shot(film.still_camera(f, film.VIEWS[v]))) for f, v in SHEET]
                out = Image.new("RGB", (4 * size[0], 2 * size[1]))
                for i, im in enumerate(tiles):
                    out.paste(im, ((i % 4) * size[0], (i // 4) * size[1]))
                out.save(a.out)
                print(f"fy look: wrote {a.out}")
        finally:
            S.close()
    except (model.LookError, OSError) as e:
        print(f"fy look: {e}", file=sys.stderr)
        return 2
    return 0
