"""
The sim pane's data (docs/briefs/architecture/workbench-brief1.md, T8). numpy only: tools/ui imports no mujoco; the page poses the model
with MuJoCo's own WebAssembly build (static/posing.js).

    runs_doc   the runs in sim/runs/ that have a raw.npz, newest first, from their summary.json; the ones without, by name; and the gait
               replays (body mesh brief 1, T6), each sim/gait/<record>/replay/<stem>.npz with its .json, newest record first, as
               <record>.replay.<stem>, each saying it is kinematics only
    run_doc    one run: frames, recorded rate, joints, feet, channels, whether its root was recorded (raw.npz's qpos, T7) and whether it was
               recorded on the model the pane poses
    model_doc  sim/models/freyja.xml and its sha256
    skin_doc   the body skin, sim/models/freyja_skin.json (body mesh brief 1, T4), and whether it was built on that model
    frames     poses at display rate: every stride-th recorded frame (never an interpolated one) of qpos, or of q when the run has no
               qpos, then the feet's normal force; float64, with the stride and the rate shown against the rate recorded
    trace      one channel over a frame range in at most `bins` bins, each bin's minimum and maximum, so decimation hides no peak (G-B5)
    value      the recorded values at one frame, for the cursor's readout
    records_doc  T11: the tracked result records beside the runs, read as text by the app's file view: sim/runs/DIGEST.md and
               ENVELOPE.md (`fy runs digest`, `fy runs envelope`) and each gait run's GAIT*.md in sim/gait/<id>/, newest first

The gitignored files read are sim/runs/<run>/raw.npz (T4's exception) and the gait replays, sim/gait/<record>/replay/<stem>.npz and .json
(body mesh brief 1, decision 6), all read-only, the arrays cached for the last two runs. A replay is served by the same routes as a run.
"""
import hashlib
import json
import re
import threading
from collections import OrderedDict
from pathlib import Path

import numpy as np

RUNS = Path("sim") / "runs"
MODEL = Path("sim") / "models" / "freyja.xml"
SKIN = Path("sim") / "models" / "freyja_skin.json"
RAW = "raw.npz"
RUN_ID = re.compile(r"^[0-9]{8}-[0-9]{4}-[A-Za-z0-9_.-]+$")
GAIT = Path("sim") / "gait"
REPLAY_ID = re.compile(r"^([0-9]{8}-[0-9]{4}-[A-Za-z0-9_-]+)\.replay\.([A-Za-z0-9][A-Za-z0-9_-]*)$")  # <record>.replay.<stem>
JOINT_KINDS = ("q", "qd", "tau")
UNITS = {"q": "rad", "qd": "rad/s", "tau": "N m", "normal_n": "N"}
MAX_BINS = 4000
MAX_HZ = 1000.0
CACHE_RUNS = 2


class SimError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def _sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def _summary(d: Path) -> dict:
    try:
        return json.loads((d / "summary.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


class Source:
    """A run or a gait replay as the routes read it: its id, its arrays' file and its summary (a replay's built from its json)."""

    def __init__(self, id_, raw: Path, summary: dict):
        self.id, self.raw, self.summary = id_, raw, summary


REPLAY_KEYS = ("spec", "gait_id", "speed_mps", "subject", "stride_index", "strides", "stride_s", "kinematics_only", "label", "note", "attribution")


def _replay_json(p: Path) -> dict:
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _replay_summary(j: dict) -> dict:
    """A replay's json as a run summary: no scenario (nothing for `fy view` to open), no outcome, its replay keys under `replay`."""
    return {"run_id": None, "scenario": None, "outcome": None, "support": "none: kinematics only, no contact solver ran",
            "duration_s": j.get("duration_s"), "timestep_s": j.get("timestep_s"), "model_sha256": j.get("model_sha256"),
            "replay": {k: j.get(k) for k in REPLAY_KEYS}}


def _num(x):
    x = float(x)
    return x if np.isfinite(x) else None


class Sim:
    def __init__(self, root):
        self.root = Path(root)
        self._lock = threading.Lock()
        self._cache = OrderedDict()  # (path, mtime_ns, size) -> {key: array}

    # ---- the runs
    def runs_doc(self) -> dict:
        base = self.root / RUNS
        model_sha = _sha(self.root / MODEL)
        runs, without = [], []
        for d in sorted((p for p in base.iterdir() if p.is_dir() and RUN_ID.match(p.name)), key=lambda p: p.name, reverse=True) if base.is_dir() else []:
            if not (d / "summary.json").is_file():
                continue
            if not (d / RAW).is_file():
                without.append(d.name)
                continue
            s = _summary(d)
            runs.append({"id": d.name, "run_id": s.get("run_id"), "scenario": (s.get("scenario") or {}).get("name"), "outcome": s.get("outcome"),
                         "duration_s": s.get("duration_s"), "support": s.get("support"), "same_model": s.get("model_sha256") == model_sha})
        return {"runs": runs, "without_raw": without, "replays": self._replays(model_sha), "model_sha256": model_sha}

    def _replays(self, model_sha) -> list:
        """T6: every sim/gait/<record>/replay/<stem>.npz with its .json, newest record first, then by stem."""
        base, out = self.root / GAIT, []
        for g in sorted((p for p in base.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True) if base.is_dir() else []:
            d = g / "replay"
            for npz in sorted(d.glob("*.npz")) if d.is_dir() else []:
                rid = f"{g.name}.replay.{npz.stem}"
                if not REPLAY_ID.match(rid) or not npz.with_suffix(".json").is_file():
                    continue
                j = _replay_json(npz.with_suffix(".json"))
                out.append({"id": rid, "spec": j.get("spec"), "speed_mps": j.get("speed_mps"), "subject": j.get("subject"),
                            "stride_index": j.get("stride_index"), "strides": j.get("strides"), "duration_s": j.get("duration_s"),
                            "label": j.get("label"), "gait_id": j.get("gait_id"), "same_model": j.get("model_sha256") == model_sha})
        return out

    def _dir(self, query) -> "Source":
        """The run or replay the query's id names: (id, its arrays' file, its summary)."""
        ids = query.get("id") or []
        if len(ids) != 1 or ".." in ids[0]:
            raise SimError(404, "not found: no such run")
        m = REPLAY_ID.match(ids[0])
        if m:
            npz = self.root / GAIT / m.group(1) / "replay" / f"{m.group(2)}.npz"
            if not npz.is_file() or not npz.with_suffix(".json").is_file():
                raise SimError(404, f"not found: no gait replay {ids[0]}")
            return Source(ids[0], npz, _replay_summary(_replay_json(npz.with_suffix(".json"))))
        if not RUN_ID.match(ids[0]):
            raise SimError(404, "not found: no such run")
        d = self.root / RUNS / ids[0]
        if not (d / RAW).is_file() or not (d / "summary.json").is_file():
            raise SimError(404, f"not found: run {ids[0]} has no raw.npz")
        return Source(d.name, d / RAW, _summary(d))

    def _arrays(self, d: "Source") -> dict:
        p = d.raw
        st = p.stat()
        key = (str(p), st.st_mtime_ns, st.st_size)
        with self._lock:
            if key in self._cache:
                self._cache.move_to_end(key)
                return self._cache[key]
        with np.load(p, allow_pickle=False) as z:
            arrays = {k: z[k] for k in z.files}
        with self._lock:
            self._cache[key] = arrays
            while len(self._cache) > CACHE_RUNS:
                self._cache.popitem(last=False)
        return arrays

    def _meta(self, d: "Source"):
        s, a = d.summary, self._arrays(d)
        dt = float(s.get("timestep_s") or 0.0)
        hz = round(1.0 / dt, 9) if dt > 0 else None
        joints = [str(x) for x in a.get("joint_names", [])]
        feet = [str(x) for x in a["feet"]] if "normal_n" in a and "feet" in a else []
        n = int(a["q"].shape[0]) if "q" in a else 0
        return s, a, dt, hz, joints, feet, n

    def run_doc(self, query) -> dict:
        d = self._dir(query)
        s, a, dt, hz, joints, feet, n = self._meta(d)
        channels = [f"{k}:{j}" for k in JOINT_KINDS if k in a for j in joints] + [f"normal_n:{f}" for f in feet]
        model_sha = _sha(self.root / MODEL)
        return {"id": d.id, "run_id": s.get("run_id"), "scenario": (s.get("scenario") or {}).get("name"), "outcome": s.get("outcome"),
                "support": s.get("support"), "duration_s": s.get("duration_s"), "timestep_s": dt, "recorded_hz": hz, "frames": n,
                "joints": joints, "feet": feet, "channels": channels, "root_recorded": "qpos" in a,
                "qpos_names": [str(x) for x in a["qpos_names"]] if "qpos_names" in a else None,
                "model_sha256": s.get("model_sha256"), "same_model": s.get("model_sha256") == model_sha, "findings": s.get("findings", []),
                "replay": s.get("replay")}

    def model_doc(self) -> dict:
        p = self.root / MODEL
        if not p.is_file():
            raise SimError(404, f"not found: {MODEL.as_posix()}")
        return {"path": MODEL.as_posix(), "xml": p.read_text(encoding="utf-8"), "sha256": _sha(p)}

    def skin_doc(self) -> dict:
        """Body mesh brief 1, T4: the body skin (sim/models/freyja_skin.json, tracked, `fy envelope skin`) and whether it was built on the
        model the pane poses."""
        p = self.root / SKIN
        if not p.is_file():
            raise SimError(404, f"not found: {SKIN.as_posix()}; run `fy envelope skin`")
        skin = json.loads(p.read_text(encoding="utf-8"))
        model_sha = _sha(self.root / MODEL)
        return {"path": SKIN.as_posix(), "skin": skin, "model_sha256": model_sha, "skin_model_sha256": skin.get("model_sha256"),
                "same_model": skin.get("model_sha256") == model_sha}

    # ---- poses and traces
    def frames(self, query):
        """(bytes, headers): every stride-th frame of qpos (or q) and normal_n, little-endian float64, rows by columns."""
        d = self._dir(query)
        _, a, _, hz, _, _, n = self._meta(d)
        want = _float(query, "hz")
        if want is None or not 0 < want <= MAX_HZ or not hz:
            raise SimError(400, f"hz must be a rate above 0 and at most {MAX_HZ:g}")
        stride = max(1, int(round(hz / want)))
        ks = np.arange(0, n, stride)
        parts = [("qpos", a["qpos"]) if "qpos" in a else ("q", a["q"])]
        if "normal_n" in a and "feet" in a:
            parts.append(("normal_n", a["normal_n"]))
        m = np.hstack([p[ks].reshape(len(ks), -1) for _, p in parts]).astype("<f8")
        headers = {"X-Sim-Stride": str(stride), "X-Sim-Shown-Hz": f"{hz / stride:g}", "X-Sim-Recorded-Hz": f"{hz:g}",
                   "X-Sim-Shape": f"{m.shape[0]},{m.shape[1]}", "X-Sim-Columns": ",".join(f"{k}:{p.reshape(n, -1).shape[1]}" for k, p in parts)}
        return m.tobytes(), headers

    def _channel(self, ch, a, joints, feet):
        kind, _, name = ch.partition(":")
        if kind in JOINT_KINDS and kind in a and name in joints:
            return kind, a[kind][:, joints.index(name)]
        if kind == "normal_n" and name in feet:
            return kind, a["normal_n"][:, feet.index(name)]
        raise SimError(400, f"no channel {ch!r} in this run")

    def trace(self, query) -> dict:
        d = self._dir(query)
        _, a, _, hz, joints, feet, n = self._meta(d)
        ch = (query.get("ch") or [""])[0]
        kind, series = self._channel(ch, a, joints, feet)
        bins = _int(query, "bins")
        k0, k1 = _int(query, "k0", 0), _int(query, "k1", n)
        if bins is None or not 1 <= bins <= MAX_BINS:
            raise SimError(400, f"bins must be from 1 to {MAX_BINS}")
        if k0 is None or k1 is None or not 0 <= k0 < k1 <= n:
            raise SimError(400, f"the frame range must lie within 0..{n} and not be empty")
        seg = series[k0:k1]
        m = k1 - k0
        if m <= bins:
            starts, lo, hi, decimated = np.arange(m), seg, seg, False
        else:
            starts = np.linspace(0, m, bins + 1).astype(np.int64)[:-1]
            lo, hi, decimated = np.fmin.reduceat(seg, starts), np.fmax.reduceat(seg, starts), True
        shown = len(starts) / (m / hz) if hz else None
        return {"channel": ch, "unit": UNITS[kind], "k0": [int(k0 + s) for s in starts], "min": [_num(x) for x in lo], "max": [_num(x) for x in hi],
                "bins": len(starts), "decimated": decimated, "recorded_hz": hz, "shown_hz": shown, "frames": n}

    def value(self, query) -> dict:
        d = self._dir(query)
        _, a, _, hz, joints, feet, n = self._meta(d)
        k = _int(query, "k")
        if k is None or not 0 <= k < n:
            raise SimError(400, f"k must be a frame from 0 to {n - 1}")
        values = {ch: _num(self._channel(ch, a, joints, feet)[1][k]) for ch in query.get("ch", [])}
        t = float(a["t"][k]) if "t" in a else (k / hz if hz else 0.0)
        return {"k": k, "t": t, "values": values}


DIGEST, ENVELOPE, GAIT = "sim/runs/DIGEST.md", "sim/runs/ENVELOPE.md", "sim/gait/"


def records_doc(paths) -> dict:
    """T11: from the tracked paths only; reads no file."""
    tracked = set(paths)
    gait = {}
    for p in tracked:
        parts = p[len(GAIT):].split("/") if p.startswith(GAIT) else []
        if len(parts) == 2 and parts[1].startswith("GAIT") and parts[1].endswith(".md"):
            gait.setdefault(parts[0], []).append(p)
    return {"digest": DIGEST if DIGEST in tracked else None, "envelope": ENVELOPE if ENVELOPE in tracked else None,
            "gait": [{"id": g, "files": sorted(gait[g], key=lambda p: (not p.endswith("/GAIT.md"), p))} for g in sorted(gait, reverse=True)]}


def _int(query, name, default=None):
    v = query.get(name)
    if not v:
        return default
    try:
        return int(v[0])
    except ValueError:
        return None


def _float(query, name):
    v = query.get(name)
    try:
        return float(v[0]) if v else None
    except ValueError:
        return None
