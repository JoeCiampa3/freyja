"""
The sim pane's server side (docs/briefs/architecture/workbench-brief1.md, T8; tools/ui/simview.py): the run list from the summary.json
files, one run's channels, its poses at display rate and its traces decimated to each bin's minimum and maximum (G-B5), the recorded value
at a frame for the cursor, and the model the pane poses. The server reads sim/runs/*/raw.npz, gitignored, read-only, with numpy only
(tools/ui imports no mujoco), and nothing else outside the repo's tracked files. The page's side is in tests/test_workbench.py.

Run from the repo root:
    python -m pytest tests/test_ui_sim.py
"""
import hashlib
import json

import numpy as np
import pytest
from rmhelp import REPO, make

from ui import server as ui_server
from ui import simview

HOST = {"Host": "127.0.0.1:8765"}
MODEL = REPO / "sim" / "models" / "freyja.xml"
DT = 0.002  # s: 500 Hz, the model's timestep
N = 10_000  # frames in the forward fixture run: 20 s
SPIKE_K, SPIKE = 6_123, 987.0  # one frame of tau on hip_r, far above the rest


def _summary(run_id, scenario, outcome, duration_s, model_sha):
    return {"schema": "run-summary/1", "run_id": run_id, "scenario": {"name": scenario, "params": {}}, "outcome": outcome,
            "duration_s": duration_s, "timestep_s": DT, "support": "ground", "model_sha256": model_sha, "joints": {}, "contacts": {}}


def _run(root, name, summary, **raw):
    d = root / "sim" / "runs" / name
    d.mkdir(parents=True)
    (d / "summary.json").write_text(json.dumps(summary), encoding="utf-8")
    if raw:
        np.savez_compressed(d / "raw.npz", **raw)
    return d


@pytest.fixture
def repo(tmp_path):
    root = make(tmp_path / "r", {"rm.root": {"title": "Freyja walks"}})
    (root / "sim" / "models").mkdir(parents=True)
    xml = MODEL.read_bytes()
    (root / "sim" / "models" / "freyja.xml").write_bytes(xml)
    sha = hashlib.sha256(xml).hexdigest()
    t = np.arange(N) * DT
    q = np.stack([0.1 * np.sin(t), 0.2 * np.cos(t)], axis=1)
    tau = np.stack([np.sin(3 * t), np.cos(3 * t)], axis=1)
    tau[SPIKE_K, 0] = SPIKE
    qpos = np.zeros((N, 9))
    qpos[:, 2] = 1.0 + 0.01 * t
    qpos[:, 3] = 1.0
    qpos[:, 7:9] = q
    normal = np.stack([100 + t, 200 - t], axis=1)
    _run(root, "20261214-0900-walk_fwd", _summary("run.20261214-0900-walk_fwd", "walk_fwd", "completed", N * DT, sha),
         t=t, q=q, qd=np.gradient(q, DT, axis=0), tau=tau, joint_names=np.array(["hip_r", "knee_r"]), qpos=qpos,
         qpos_names=np.array(["joint0_x", "joint0_y", "joint0_z", "joint0_qw", "joint0_qx", "joint0_qy", "joint0_qz", "hip_r", "knee_r"]),
         normal_n=normal, feet=np.array(["foot_left", "foot_right"]))
    _run(root, "20261210-0800-hold_pose", _summary("run.20261210-0800-hold_pose", "hold_pose", "fell", 1.0, "0" * 64),
         t=t[:500], q=q[:500], qd=q[:500], tau=tau[:500], joint_names=np.array(["hip_r", "knee_r"]))  # before T7: no qpos; another model
    _run(root, "20261212-1000-stand_static", _summary("run.20261212-1000-stand_static", "stand_static", "completed", 0.0, sha))  # no raw.npz
    return root


def _app(root):
    return ui_server.App(root, port=8765, token="t", opener=lambda p: None)


def _get(app, url):
    r = app.handle("GET", url, HOST)
    return r.status, (json.loads(r.body) if r.headers.get("Content-Type", "").startswith("application/json") else r)


def test_the_run_list_is_every_run_with_raw_arrays_newest_first(repo):
    status, doc = _get(_app(repo), "/api/ui/sim/runs")
    assert status == 200, doc
    assert [r["id"] for r in doc["runs"]] == ["20261214-0900-walk_fwd", "20261210-0800-hold_pose"]
    walk = doc["runs"][0]
    assert (walk["scenario"], walk["outcome"], walk["duration_s"], walk["same_model"]) == ("walk_fwd", "completed", 20.0, True)
    assert doc["runs"][1]["same_model"] is False
    assert doc["without_raw"] == ["20261212-1000-stand_static"]  # named, not hidden


def test_a_run_says_what_it_holds(repo):
    status, doc = _get(_app(repo), "/api/ui/sim/run?id=20261214-0900-walk_fwd")
    assert status == 200, doc
    assert doc["frames"] == N and doc["recorded_hz"] == 500.0 and doc["timestep_s"] == DT
    assert doc["joints"] == ["hip_r", "knee_r"] and doc["feet"] == ["foot_left", "foot_right"]
    assert doc["root_recorded"] is True and doc["qpos_names"][:3] == ["joint0_x", "joint0_y", "joint0_z"]
    assert doc["channels"] == ["q:hip_r", "q:knee_r", "qd:hip_r", "qd:knee_r", "tau:hip_r", "tau:knee_r", "normal_n:foot_left", "normal_n:foot_right"]
    status, old = _get(_app(repo), "/api/ui/sim/run?id=20261210-0800-hold_pose")
    assert old["root_recorded"] is False and old["qpos_names"] is None and old["feet"] == []  # G-B6: the pane says so
    assert old["same_model"] is False and old["model_sha256"] == "0" * 64


def test_the_model_is_served_with_its_hash(repo):
    status, doc = _get(_app(repo), "/api/ui/sim/model")
    assert status == 200 and doc["xml"] == MODEL.read_text(encoding="utf-8")
    assert doc["sha256"] == hashlib.sha256(MODEL.read_bytes()).hexdigest() and doc["path"] == "sim/models/freyja.xml"


SKIN = REPO / "sim" / "models" / "freyja_skin.json"


def test_body_mesh_t4_the_skin_is_served_with_whether_it_was_built_on_this_model(repo):
    """Body mesh brief 1, T4: /api/ui/sim/skin serves sim/models/freyja_skin.json (tracked, generated) with the sha256 of the model the pane
    poses, so the pane can name a skin built on another model; no skin is a 404 that names the command."""
    status, doc = _get(_app(repo), "/api/ui/sim/skin")
    assert status == 404 and "fy envelope skin" in doc["error"], doc
    (repo / "sim" / "models" / "freyja_skin.json").write_bytes(SKIN.read_bytes())
    status, doc = _get(_app(repo), "/api/ui/sim/skin")
    assert status == 200, doc
    built_on = json.loads(SKIN.read_text(encoding="utf-8"))["model_sha256"]
    assert doc["path"] == "sim/models/freyja_skin.json" and doc["skin"]["schema"] == "body-skin/1"
    assert doc["model_sha256"] == hashlib.sha256(MODEL.read_bytes()).hexdigest() == doc["skin_model_sha256"] == built_on and doc["same_model"] is True
    (repo / "sim" / "models" / "freyja.xml").write_bytes(MODEL.read_bytes() + b"\n<!-- another model -->\n")
    status, doc = _get(_app(repo), "/api/ui/sim/skin")
    assert status == 200 and doc["same_model"] is False and doc["skin_model_sha256"] == built_on != doc["model_sha256"]


def test_poses_at_display_rate_say_their_stride(repo):
    status, r = _get(_app(repo), "/api/ui/sim/frames?id=20261214-0900-walk_fwd&hz=60")
    assert status == 200 and r.headers["Content-Type"] == "application/octet-stream"
    stride = int(r.headers["X-Sim-Stride"])
    assert stride == 8 and float(r.headers["X-Sim-Shown-Hz"]) == 62.5  # 500 Hz / 8: the nearest whole stride to 60 Hz
    rows, cols = map(int, r.headers["X-Sim-Shape"].split(","))
    assert r.headers["X-Sim-Columns"] == "qpos:9,normal_n:2"
    ks = list(range(0, N, stride))
    assert rows == len(ks) and cols == 11 and len(r.body) == rows * cols * 8
    m = np.frombuffer(r.body, dtype="<f8").reshape(rows, cols)
    with np.load(repo / "sim" / "runs" / "20261214-0900-walk_fwd" / "raw.npz") as z:
        np.testing.assert_array_equal(m[:, :9], z["qpos"][ks])  # the recorded frames themselves, every stride-th
        np.testing.assert_array_equal(m[:, 9:], z["normal_n"][ks])
    status, old = _get(_app(repo), "/api/ui/sim/frames?id=20261210-0800-hold_pose&hz=60")
    assert old.headers["X-Sim-Columns"] == "q:2"  # no qpos: the hinges only, by name (the run doc's joints)


def test_g_b5_a_trace_keeps_each_bins_minimum_and_maximum_so_a_one_frame_spike_shows(repo):
    status, doc = _get(_app(repo), "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:hip_r&bins=300")
    assert status == 200, doc
    assert doc["bins"] == 300 and len(doc["min"]) == len(doc["max"]) == len(doc["k0"]) == 300
    assert doc["recorded_hz"] == 500.0 and doc["decimated"] is True
    assert doc["shown_hz"] == pytest.approx(300 / 20.0)  # 300 bins over 20 s
    b = max(i for i, k in enumerate(doc["k0"]) if k <= SPIKE_K)
    assert doc["max"][b] == SPIKE and max(doc["max"]) == SPIKE  # the one frame, in its bin
    with np.load(repo / "sim" / "runs" / "20261214-0900-walk_fwd" / "raw.npz") as z:
        tau = z["tau"][:, 0]
    edges = doc["k0"] + [N]
    for i in range(300):  # every bin: exactly its frames' extremes
        seg = tau[edges[i]:edges[i + 1]]
        assert (doc["min"][i], doc["max"][i]) == (seg.min(), seg.max()), i
    status, full = _get(_app(repo), "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:hip_r&bins=300&k0=6000&k1=6200")
    assert full["decimated"] is False and full["bins"] == 200 and full["min"] == full["max"]  # fewer frames than bins: each frame itself
    assert full["max"][SPIKE_K - 6000] == SPIKE


def test_the_cursor_reads_the_recorded_value_at_its_frame(repo):
    status, doc = _get(_app(repo), f"/api/ui/sim/value?id=20261214-0900-walk_fwd&k={SPIKE_K}&ch=tau:hip_r&ch=normal_n:foot_right&ch=q:knee_r")
    assert status == 200, doc
    with np.load(repo / "sim" / "runs" / "20261214-0900-walk_fwd" / "raw.npz") as z:
        assert doc["values"] == {"tau:hip_r": SPIKE, "normal_n:foot_right": float(z["normal_n"][SPIKE_K, 1]), "q:knee_r": float(z["q"][SPIKE_K, 1])}
    assert doc["k"] == SPIKE_K and doc["t"] == pytest.approx(SPIKE_K * DT)


@pytest.mark.parametrize("url", [
    "/api/ui/sim/run?id=../../roadmap", "/api/ui/sim/run?id=20261212-1000-stand_static", "/api/ui/sim/run?id=nope",
    "/api/ui/sim/run", "/api/ui/sim/frames?id=20261214-0900-walk_fwd&hz=0", "/api/ui/sim/frames?id=20261214-0900-walk_fwd&hz=x",
    "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:nope&bins=10", "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=com:x&bins=10",
    "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:hip_r&bins=0", "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:hip_r&bins=100000",
    "/api/ui/sim/trace?id=20261214-0900-walk_fwd&ch=tau:hip_r&bins=10&k0=9000&k1=100",
    "/api/ui/sim/value?id=20261214-0900-walk_fwd&k=10000&ch=tau:hip_r", "/api/ui/sim/value?id=20261214-0900-walk_fwd&k=-1&ch=tau:hip_r",
])
def test_requests_outside_the_runs_and_their_channels_are_refused(repo, url):
    status, doc = _get(_app(repo), url)
    assert status in (400, 404), (url, status, doc)


def test_t11_records_lists_the_tracked_digest_envelope_and_gait_records_newest_first():
    paths = ["sim/runs/DIGEST.md", "sim/runs/20261010-1712-hold_pose/summary.json",
             "sim/gait/20261011-1413-walk_treadmill/GAIT.md", "sim/gait/20261011-1413-walk_treadmill/gait.json",
             "sim/gait/20261207-1127-walk_treadmill_sculpt/GAIT.md", "sim/gait/20261207-1127-walk_treadmill_sculpt/GAIT-0p5.md",
             "sim/gait/README.md", "sim/gait/x/y/GAIT.md"]
    d = simview.records_doc(paths)
    assert d["digest"] == "sim/runs/DIGEST.md" and d["envelope"] is None  # ENVELOPE.md not tracked here
    assert d["gait"] == [{"id": "20261207-1127-walk_treadmill_sculpt", "files": ["sim/gait/20261207-1127-walk_treadmill_sculpt/GAIT.md",
                                                                                 "sim/gait/20261207-1127-walk_treadmill_sculpt/GAIT-0p5.md"]},
                         {"id": "20261011-1413-walk_treadmill", "files": ["sim/gait/20261011-1413-walk_treadmill/GAIT.md"]}]


def test_t11_records_route_reads_the_repo_index(repo):
    status, doc = _get(_app(repo), "/api/ui/sim/records")
    assert status == 200 and doc == {"digest": None, "envelope": None, "gait": []}  # the fixture is not a git repo: nothing is tracked


def test_the_server_reads_no_other_gitignored_file(repo):
    """T4's exception names sim/runs/*/raw.npz: an npz anywhere else, or by another name in a run's directory, is never opened."""
    d = repo / "sim" / "runs" / "20261214-0900-walk_fwd"
    (d / "other.npz").write_bytes((d / "raw.npz").read_bytes())
    opened = []
    real = np.load
    simview.np.load = lambda p, *a, **k: (opened.append(str(p)), real(p, *a, **k))[1]
    try:
        _get(_app(repo), "/api/ui/sim/runs")
        _get(_app(repo), "/api/ui/sim/frames?id=20261214-0900-walk_fwd&hz=60")
    finally:
        simview.np.load = real
    assert opened and all(p.replace("\\", "/").endswith("/raw.npz") and "/sim/runs/" in p.replace("\\", "/") for p in opened), opened


# ---- Body mesh brief 1, T6: gait replays beside the runs (decision 6: the server reads sim/gait/*/replay/** read-only)

REPLAY_GAIT, REPLAY_STEM = "20261212-1436-walk_treadmill", "1p4-AB16-s18"
REPLAY_ID = REPLAY_GAIT + ".replay." + REPLAY_STEM
REPLAY_N = 600  # frames: 3 strides of 0.4 s at 500 Hz
LABEL = "gait replay: kinematics only, no contact forces"


def _replay(root, gait_id=REPLAY_GAIT, stem=REPLAY_STEM, with_json=True, model_sha=None):
    """A replay pair as `fy gait replay` writes it: the run format without tau, and its gait-replay/1 json."""
    d = root / "sim" / "gait" / gait_id / "replay"
    d.mkdir(parents=True, exist_ok=True)
    t = np.arange(REPLAY_N) * DT
    q = np.stack([0.3 * np.sin(2 * np.pi * t / 0.4), 0.5 * np.cos(2 * np.pi * t / 0.4)], axis=1)
    qpos = np.zeros((REPLAY_N, 9))
    qpos[:, 0] = 1.4 * t
    qpos[:, 2] = 0.95
    qpos[:, 3] = 1.0
    qpos[:, 7:9] = q
    np.savez_compressed(d / f"{stem}.npz", t=t, qpos=qpos, q=q, qd=np.gradient(q, DT, axis=0), joint_names=np.array(["hip_r", "knee_r"]),
                        qpos_names=np.array(["joint0_x", "joint0_y", "joint0_z", "joint0_qw", "joint0_qx", "joint0_qy", "joint0_qz", "hip_r", "knee_r"]))
    if with_json:
        sha = model_sha or hashlib.sha256((root / "sim" / "models" / "freyja.xml").read_bytes()).hexdigest()
        (d / f"{stem}.json").write_text(json.dumps({
            "schema": "gait-replay/1", "spec": "walk_treadmill", "gait_id": "gait." + gait_id, "speed_mps": 1.4, "subject": "AB16", "stride_index": 18,
            "strides": 3, "stride_s": 0.4, "timestep_s": DT, "frames": REPLAY_N, "duration_s": REPLAY_N * DT, "model_sha256": sha,
            "kinematics_only": True, "label": LABEL, "note": [LABEL + ": the dataset's retargeted kinematics posed on the model; no contact solver ran"],
            "attribution": "Data: Camargo et al. 2021, CC BY 4.0."}), encoding="utf-8")
    return d


def test_body_mesh_t6_replays_are_listed_beside_the_runs_and_say_kinematics_only(repo):
    """T6, G-B2's pane half: the run list gains the replays (each with its json), newest record first, each saying it is kinematics only;
    the runs are listed as before. A replay without its json, or outside a record's replay/ folder, is not listed."""
    _replay(repo)
    _replay(repo, gait_id="20261208-2230-walk_treadmill_sculpt", stem="0p5-AB06-s02", model_sha="0" * 64)
    _replay(repo, stem="1p6-AB07-s00", with_json=False)
    (repo / "sim" / "gait" / REPLAY_GAIT / "stray.npz").write_bytes(b"not read")
    status, doc = _get(_app(repo), "/api/ui/sim/runs")
    assert status == 200, doc
    assert [r["id"] for r in doc["runs"]] == ["20261214-0900-walk_fwd", "20261210-0800-hold_pose"]
    assert [r["id"] for r in doc["replays"]] == [REPLAY_ID, "20261208-2230-walk_treadmill_sculpt.replay.0p5-AB06-s02"]
    r = doc["replays"][0]
    assert (r["spec"], r["speed_mps"], r["subject"], r["stride_index"], r["strides"], r["duration_s"], r["label"], r["same_model"]) == (
        "walk_treadmill", 1.4, "AB16", 18, 3, 1.2, LABEL, True)
    assert doc["replays"][1]["same_model"] is False


def test_body_mesh_t6_a_replay_is_served_as_a_run_is(repo):
    """T6: the run, frames, trace and value routes take a replay's id; its doc says it is a replay, kinematics only, with its note and
    attribution, and has angle and speed channels and no torque."""
    _replay(repo)
    app = _app(repo)
    status, doc = _get(app, "/api/ui/sim/run?id=" + REPLAY_ID)
    assert status == 200, doc
    assert doc["frames"] == REPLAY_N and doc["recorded_hz"] == 500.0 and doc["root_recorded"] is True and doc["same_model"] is True
    assert doc["channels"] == ["q:hip_r", "q:knee_r", "qd:hip_r", "qd:knee_r"] and doc["feet"] == [] and doc["scenario"] is None
    rp = doc["replay"]
    assert rp["label"] == LABEL and rp["kinematics_only"] is True and rp["note"][0].startswith(LABEL) and "CC BY 4.0" in rp["attribution"]
    assert (rp["spec"], rp["speed_mps"], rp["subject"], rp["stride_index"], rp["strides"], rp["stride_s"]) == ("walk_treadmill", 1.4, "AB16", 18, 3, 0.4)
    status, r = _get(app, "/api/ui/sim/frames?id=" + REPLAY_ID + "&hz=60")
    assert status == 200 and r.headers["X-Sim-Stride"] == "8" and r.headers["X-Sim-Columns"] == "qpos:9"
    m = np.frombuffer(r.body, dtype="<f8").reshape(-1, 9)
    with np.load(repo / "sim" / "gait" / REPLAY_GAIT / "replay" / f"{REPLAY_STEM}.npz") as z:
        np.testing.assert_array_equal(m, z["qpos"][::8])
    status, tr = _get(app, "/api/ui/sim/trace?id=" + REPLAY_ID + "&ch=q:knee_r&bins=50")
    assert status == 200 and tr["bins"] == 50 and tr["unit"] == "rad"
    status, v = _get(app, "/api/ui/sim/value?id=" + REPLAY_ID + "&k=100&ch=q:hip_r")
    assert status == 200 and v["t"] == pytest.approx(0.2)
    status, _ = _get(app, "/api/ui/sim/trace?id=" + REPLAY_ID + "&ch=tau:hip_r&bins=10")
    assert status == 400  # no torque in a replay


@pytest.mark.parametrize("rid", [
    REPLAY_GAIT + ".replay.1p6-AB07-s00",  # no json
    REPLAY_GAIT + ".replay.nope", "nope.replay." + REPLAY_STEM, REPLAY_GAIT + ".replay.../../runs/x",
    REPLAY_GAIT + ".replay." + REPLAY_STEM + "/..", "../" + REPLAY_ID, REPLAY_GAIT + ".replay.",
])
def test_body_mesh_t6_ids_outside_the_replays_are_refused(repo, rid):
    _replay(repo)
    _replay(repo, stem="1p6-AB07-s00", with_json=False)
    status, doc = _get(_app(repo), "/api/ui/sim/run?id=" + rid)
    assert status == 404, (rid, status, doc)


def test_body_mesh_t6_the_server_reads_the_replays_and_no_other_gitignored_file(repo):
    """Decision 6: beside sim/runs/*/raw.npz, the server opens only sim/gait/<record>/replay/<stem>.npz (and reads its .json); a stray npz in
    a record's own folder is never opened."""
    _replay(repo)
    (repo / "sim" / "gait" / REPLAY_GAIT / "stray.npz").write_bytes((repo / "sim" / "gait" / REPLAY_GAIT / "replay" / f"{REPLAY_STEM}.npz").read_bytes())
    opened = []
    real = np.load
    simview.np.load = lambda p, *a, **k: (opened.append(str(p).replace("\\", "/")), real(p, *a, **k))[1]
    try:
        _get(_app(repo), "/api/ui/sim/runs")
        _get(_app(repo), "/api/ui/sim/frames?id=" + REPLAY_ID + "&hz=60")
        _get(_app(repo), "/api/ui/sim/frames?id=20261214-0900-walk_fwd&hz=60")
    finally:
        simview.np.load = real
    assert any(p.endswith(f"/sim/gait/{REPLAY_GAIT}/replay/{REPLAY_STEM}.npz") for p in opened), opened
    assert all(p.endswith(f"/sim/gait/{REPLAY_GAIT}/replay/{REPLAY_STEM}.npz") or (p.endswith("/raw.npz") and "/sim/runs/" in p) for p in opened), opened
