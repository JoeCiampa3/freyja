"""
Workbench brief 1, T3: the app's actions (tools/ui/actions.py and the /api/ui/action routes of tools/ui/server.py).

Gates:
- G-A5: actions are gated. No token, a wrong or missing Origin, and a name outside the list give 403; an argument outside its enumerated set
  (a part with no binding, a scenario with no file, any `..`, any path), a missing or unexpected argument, and a confirm action sent without
  its confirmation give 400. In every refused case no process starts: the tests count spawns.
- G-A6: an action's output reaches its event stream line by line while it runs, then its exit code; Stop ends it and every process under it;
  a second action of the same group while one runs gives 409.
- G-A7: roadmap.validate and thread.validate leave `git status --porcelain` unchanged; runs.digest changes at most sim/runs/DIGEST.md. Run
  for real through the server's route, in a throwaway repository with its own copy of tools/.

The page's side (the log pane) is tested in tests/test_workbench.py with the headless browser.

Run from the repo root:
    python -m pytest tests/test_ui_actions.py
"""
import ctypes
import io
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from rmhelp import REPO, leaf, make

from ui import actions
from ui import server as ui_server

HOST = {"Host": "127.0.0.1:8765"}
ORIGIN = "http://127.0.0.1:8765"
# The brief's T3 list: name -> (group, argument kind, confirm). envelope.landmarks joins with T10, which writes its command.
BRIEF_LIST = {
    "roadmap.validate": ("check", None, False), "thread.validate": ("check", None, False), "bodyplan.validate": ("check", None, False),
    "cad.status": ("cad", None, False), "cad.validate": ("cad", "part", False), "cad.drift": ("cad", "part", False),
    "cad.pull": ("cad", "part", False), "cad.push": ("cad", "part", True),
    "runs.digest": ("runs", None, False), "runs.envelope": ("runs", None, False), "run": ("runs", "scenario", True),
    "view": ("view", "scenario", False), "test": ("test", None, True), "state": ("test", None, True),
    "envelope.landmarks": ("envelope", None, False),  # T10: no argument; one JSON body, validated as landmarks/1, on its stdin
    "envelope.skin": ("envelope", None, False),  # body mesh brief 1, T6 (decision 6): writes sim/models/freyja_skin.json only
    "gait.replay": ("runs", "replay", True),  # body mesh brief 1, T6: a gait spec and one of its speeds, as <spec>@<speed>
}
LANDMARKS = {"schema": "landmarks/1", "topology": 13380,
             "landmarks": {n: {"vertex": i} for i, n in enumerate(("ASIS_R", "ASIS_L", "SACRAL_MID", "EPI_MED_R", "EPI_LAT_R"))}}
ARGV = {"roadmap.validate": ["roadmap", "validate"], "cad.drift": ["cad", "drift", "part.a"], "run": ["run", "walk"], "test": ["test"]}


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _commit_all(root):
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "fixture")


def _repo(tmp_path):
    """Tracked bindings part.a and part.b (and one a level down), scenarios walk (and one a level down, and the README); one untracked
    scenario."""
    root = make(tmp_path / "r", {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    (root / "CONVENTIONS.md").write_text("marker\n", encoding="utf-8")
    for rel in ("cad/bindings/part.a.yaml", "cad/bindings/part.b.yaml", "cad/bindings/old/part.c.yaml", "sim/scenarios/walk.yaml",
                "sim/scenarios/gait/stride.yaml", "sim/scenarios/README.md"):
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text("x: 1\n", encoding="utf-8")
    # body mesh brief 1, T6: gait specs, whose speeds make the replay set; stride.yaml above has none
    (root / "sim" / "scenarios" / "gait" / "walk_treadmill.yaml").write_text("name: walk_treadmill\nspeeds_mps: [0.5, 1.4, 1.6]\n", encoding="utf-8")
    (root / "sim" / "scenarios" / "gait" / "walk_sculpt.yaml").write_text("name: walk_sculpt\nspeeds_mps: [1.4]\n", encoding="utf-8")
    _commit_all(root)
    (root / "sim" / "scenarios" / "gait" / "loose_gait.yaml").write_text("name: loose_gait\nspeeds_mps: [2.0]\n", encoding="utf-8")  # untracked
    (root / "sim" / "scenarios" / "loose.yaml").write_text("x: 1\n", encoding="utf-8")  # untracked: not the repo's
    return root


class _Sink(io.BytesIO):
    """A fake process's stdin: keeps what was written when it is closed."""
    data = None

    def close(self):
        self.data = self.getvalue()
        super().close()


class FakeProc:
    """A started action that prints what the test says and ends when the test (or Stop) ends it."""

    def __init__(self, pid):
        self.pid = pid
        self.stdin = _Sink()
        r, self._w = os.pipe()
        self.stdout = os.fdopen(r, "rb")
        self.returncode = None
        self._done = threading.Event()

    def say(self, text):
        os.write(self._w, text.encode("utf-8") + b"\n")

    def finish(self, code):
        self.returncode = code
        os.close(self._w)
        self._done.set()

    def wait(self, timeout=None):
        self._done.wait(timeout)
        return self.returncode

    def poll(self):
        return self.returncode


@pytest.fixture
def gated(tmp_path):
    """An app whose actions start fake processes, counted, and whose Stop ends them."""
    app = ui_server.App(_repo(tmp_path), port=8765, token="t", opener=lambda p: None)
    spawned, killed = [], []

    def popen(argv, **kw):
        p = FakeProc(50000 + len(spawned))
        spawned.append((argv, kw, p))
        return p

    def kill(proc):
        killed.append(proc.pid)
        proc.finish(1)
    app.actions.popen, app.actions.kill = popen, kill
    return app, spawned, killed


def post(app, path, body, token="t", origin=ORIGIN):
    h = dict(HOST)
    if token is not None:
        h["X-Roadmap-Token"] = token
    if origin is not None:
        h["Origin"] = origin
    raw = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    return app.handle("POST", path, h, raw)


def _wait(cond, timeout=20.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(0.02)
    return False


# ---- the list -----------------------------------------------------------------------------------------------------------------------------

def test_the_list_is_the_briefs_and_every_action_runs_fy_with_an_argv_list():
    assert {a.name: (a.group, a.arg, a.confirm) for a in actions.ACTIONS} == BRIEF_LIST
    for a in actions.ACTIONS:
        assert all(isinstance(x, str) for x in a.argv) and a.argv.count(actions.ARG) == (1 if a.arg else 0), a
        assert a.writes, a


def test_the_list_route_gives_each_action_and_the_sets_its_argument_comes_from(gated):
    app, spawned, _ = gated
    r = app.handle("GET", "/api/ui/actions", HOST)
    assert r.status == 200
    doc = r.json()
    assert [a["name"] for a in doc["actions"]] == [a.name for a in actions.ACTIONS]
    drift = next(a for a in doc["actions"] if a["name"] == "cad.drift")
    assert drift["command"] == "fy cad drift <part>" and drift["group"] == "cad" and drift["arg"] == "part"
    # the sets come from tracked files directly in their directory: no subdirectory, no README, nothing untracked
    assert doc["sets"] == {"part": ["part.a", "part.b"], "scenario": ["walk"],
                           "replay": ["walk_sculpt@1.4", "walk_treadmill@0.5", "walk_treadmill@1.4", "walk_treadmill@1.6"]}
    assert doc["runs"] == [] and spawned == []


# ---- G-A5: refused requests start nothing -----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("why,body,token,origin,status", [
    ("no token", {"name": "roadmap.validate"}, None, ORIGIN, 403),
    ("a wrong token", {"name": "roadmap.validate"}, "nope", ORIGIN, 403),
    ("a wrong Origin", {"name": "roadmap.validate"}, "t", "http://evil.example", 403),
    ("no Origin", {"name": "roadmap.validate"}, "t", None, 403),
    ("a name outside the list", {"name": "cad.stamp", "arg": "part.a"}, "t", ORIGIN, 403),
    ("a command line for a name", {"name": "roadmap validate --fix"}, "t", ORIGIN, 403),
    ("no name", {"arg": "part.a"}, "t", ORIGIN, 403),
    ("a part with no binding", {"name": "cad.drift", "arg": "part.z"}, "t", ORIGIN, 400),
    ("a binding below the bindings directory", {"name": "cad.drift", "arg": "old/part.c"}, "t", ORIGIN, 400),
    ("a part given as a path", {"name": "cad.drift", "arg": "cad/bindings/part.a.yaml"}, "t", ORIGIN, 400),
    ("a part with ..", {"name": "cad.drift", "arg": "../bindings/part.a"}, "t", ORIGIN, 400),
    ("a Windows path", {"name": "cad.validate", "arg": "C:\\repo\\cad\\bindings\\part.a"}, "t", ORIGIN, 400),
    ("a scenario with no file", {"name": "view", "arg": "fly"}, "t", ORIGIN, 400),
    ("an untracked scenario", {"name": "view", "arg": "loose"}, "t", ORIGIN, 400),
    ("a scenario a level down", {"name": "view", "arg": "gait/stride"}, "t", ORIGIN, 400),
    ("a flag for an argument", {"name": "view", "arg": "--speed"}, "t", ORIGIN, 400),
    ("an argument as a list", {"name": "cad.drift", "arg": ["part.a"]}, "t", ORIGIN, 400),
    ("no argument where one is needed", {"name": "cad.drift"}, "t", ORIGIN, 400),
    ("an argument where none is taken", {"name": "roadmap.validate", "arg": "part.a"}, "t", ORIGIN, 400),
    ("an extra field", {"name": "roadmap.validate", "args": ["--all"]}, "t", ORIGIN, 400),
    ("a confirm action not confirmed", {"name": "test"}, "t", ORIGIN, 400),
    ("a confirm action confirmed with a string", {"name": "test", "confirmed": "yes"}, "t", ORIGIN, 400),
    ("a body that is not JSON", b"name=roadmap.validate", "t", ORIGIN, 400),
    ("a body that is a list", ["roadmap.validate"], "t", ORIGIN, 400),
    # T10: envelope.landmarks takes one JSON body, landmarks/1, and nothing else; no other action takes a body
    ("landmarks with no body", {"name": "envelope.landmarks"}, "t", ORIGIN, 400),
    ("landmarks on another topology", {"name": "envelope.landmarks", "body": {**LANDMARKS, "topology": 13381}}, "t", ORIGIN, 400),
    ("landmarks of another schema", {"name": "envelope.landmarks", "body": {**LANDMARKS, "schema": "landmarks/2"}}, "t", ORIGIN, 400),
    ("landmarks with a vertex off the body", {"name": "envelope.landmarks", "body": {**LANDMARKS, "landmarks": {"ASIS_R": {"vertex": 13380}}}}, "t", ORIGIN, 400),
    ("landmarks as text", {"name": "envelope.landmarks", "body": json.dumps(LANDMARKS)}, "t", ORIGIN, 400),
    ("landmarks with an argument", {"name": "envelope.landmarks", "arg": "part.a", "body": LANDMARKS}, "t", ORIGIN, 400),
    ("a body for an action that takes none", {"name": "roadmap.validate", "body": LANDMARKS}, "t", ORIGIN, 400),
    # body mesh brief 1, T6: gait.replay takes one member of the replay set, a tracked spec's stem and one of its speeds
    ("a replay not confirmed", {"name": "gait.replay", "arg": "walk_treadmill@1.4"}, "t", ORIGIN, 400),
    ("a replay at a speed the spec lacks", {"name": "gait.replay", "arg": "walk_treadmill@2.0", "confirmed": True}, "t", ORIGIN, 400),
    ("a replay of an untracked spec", {"name": "gait.replay", "arg": "loose_gait@2.0", "confirmed": True}, "t", ORIGIN, 400),
    ("a replay of a spec with no speeds", {"name": "gait.replay", "arg": "stride@1.4", "confirmed": True}, "t", ORIGIN, 400),
    ("a replay with a flag smuggled in", {"name": "gait.replay", "arg": "walk_treadmill@1.4 --subject AB06", "confirmed": True}, "t", ORIGIN, 400),
    ("a replay as a spec alone", {"name": "gait.replay", "arg": "walk_treadmill", "confirmed": True}, "t", ORIGIN, 400),
    ("the skin with an argument", {"name": "envelope.skin", "arg": "part.a"}, "t", ORIGIN, 400),
])
def test_g_a5_a_refused_request_starts_nothing(gated, why, body, token, origin, status):
    app, spawned, _ = gated
    r = post(app, "/api/ui/action", body, token=token, origin=origin)
    assert r.status == status, (why, r.status, r.body)
    assert spawned == [], why


def test_g_a5_an_accepted_request_starts_fy_with_the_sets_own_string(gated):
    app, spawned, _ = gated
    r = post(app, "/api/ui/action", {"name": "cad.drift", "arg": "part.a"})
    assert r.status == 200, r.body
    doc = r.json()
    assert doc["name"] == "cad.drift" and doc["argv"] == ["fy", "cad", "drift", "part.a"] and doc["group"] == "cad" and doc["id"]
    (argv, kw, _), = spawned
    assert argv == [sys.executable, str(app.root / "tools" / "fy"), "cad", "drift", "part.a"]
    assert kw["cwd"] == app.root and kw.get("shell", False) is False and kw["stdin"] == subprocess.DEVNULL
    assert kw["stdout"] == subprocess.PIPE and kw["stderr"] == subprocess.STDOUT
    r = post(app, "/api/ui/action", {"name": "test", "confirmed": True})
    assert r.status == 200 and spawned[1][0][2:] == ["test"]


def test_body_mesh_t6_gait_replay_starts_fy_gait_replay_with_the_spec_and_its_speed_and_envelope_skin_takes_nothing(gated):
    """T6: the replay set's member <spec>@<speed> becomes the argv's spec and --speed, both the set's own strings; envelope.skin runs with no
    argument."""
    app, spawned, _ = gated
    r = post(app, "/api/ui/action", {"name": "gait.replay", "arg": "walk_treadmill@1.4", "confirmed": True})
    assert r.status == 200, r.body
    assert r.json()["argv"] == ["fy", "gait", "replay", "walk_treadmill", "--speed", "1.4"]
    assert spawned[0][0][2:] == ["gait", "replay", "walk_treadmill", "--speed", "1.4"]
    r = post(app, "/api/ui/action", {"name": "envelope.skin"})
    assert r.status == 200, r.body
    assert spawned[1][0][2:] == ["envelope", "skin"]
    doc = app.handle("GET", "/api/ui/actions", HOST).json()
    rows = {a["name"]: a for a in doc["actions"]}
    assert rows["gait.replay"]["command"] == "fy gait replay <replay>" and "sim/gait/" in rows["gait.replay"]["writes"]
    assert rows["envelope.skin"]["writes"] == "sim/models/freyja_skin.json"


def test_t10_landmarks_starts_its_command_with_the_validated_body_on_stdin(gated):
    app, spawned, _ = gated
    r = post(app, "/api/ui/action", {"name": "envelope.landmarks", "body": LANDMARKS})
    assert r.status == 200, r.body
    assert r.json()["argv"] == ["fy", "envelope", "landmarks", "--write"]
    (argv, kw, p), = spawned
    assert argv[2:] == ["envelope", "landmarks", "--write"] and kw["stdin"] == subprocess.PIPE and kw.get("shell", False) is False
    assert _wait(lambda: p.stdin.data is not None)
    assert json.loads(p.stdin.data.decode("utf-8")) == LANDMARKS  # the body, as JSON, then stdin closed
    doc = app.handle("GET", "/api/ui/actions", HOST).json()
    assert next(a for a in doc["actions"] if a["name"] == "envelope.landmarks")["body"] == "landmarks/1"
    p.finish(0)


def test_g_a5_stop_needs_the_token_and_an_id_this_server_started(gated):
    app, spawned, killed = gated
    run = post(app, "/api/ui/action", {"name": "cad.status"}).json()
    assert post(app, f"/api/ui/action/{run['id']}/stop", b"", token=None).status == 403
    assert post(app, f"/api/ui/action/{run['id']}/stop", b"", origin="http://evil.example").status == 403
    assert post(app, "/api/ui/action/nope/stop", b"").status == 404
    assert post(app, "/api/ui/action/" + run["id"] + "/../x/stop", b"").status == 404
    assert killed == []
    assert post(app, f"/api/ui/action/{run['id']}/stop", b"").status == 200 and killed == [spawned[0][2].pid]


# ---- G-A6: one per group, output line by line, Stop ---------------------------------------------------------------------------------

def test_g_a6_a_second_action_of_a_running_group_gives_409_and_another_group_starts(gated):
    app, spawned, killed = gated
    first = post(app, "/api/ui/action", {"name": "cad.drift", "arg": "part.a"}).json()
    r = post(app, "/api/ui/action", {"name": "cad.status"})
    assert r.status == 409 and "cad.drift" in r.json()["error"], r.body
    assert len(spawned) == 1
    assert post(app, "/api/ui/action", {"name": "roadmap.validate"}).status == 200 and len(spawned) == 2  # the check group is free
    spawned[0][2].finish(0)
    assert _wait(lambda: app.actions.get(first["id"]).code == 0)
    assert post(app, "/api/ui/action", {"name": "cad.status"}).status == 200 and len(spawned) == 3


def _events(app, run_id, last=None):
    h = dict(HOST)
    if last is not None:
        h["Last-Event-ID"] = str(last)
    r = app.handle("GET", f"/api/ui/action/{run_id}/events", h)
    assert r.status == 200 and r.headers["Content-Type"] == "text/event-stream", r.body
    return r.stream


def _parse(chunk):
    out = {}
    for line in chunk.decode("utf-8").splitlines():
        k, _, v = line.partition(": ")
        if k in ("event", "data", "id"):
            out[k] = v
    return out


def test_g_a6_the_stream_gives_each_line_as_it_comes_then_the_exit_code(gated):
    app, spawned, _ = gated
    run = post(app, "/api/ui/action", {"name": "runs.digest"}).json()
    proc = spawned[0][2]
    stream = _events(app, run["id"])
    got = []
    box = {}

    def read():
        for chunk in stream:
            e = _parse(chunk)
            if e.get("event"):
                got.append(e)
            if e.get("event") == "exit":
                return
    t = threading.Thread(target=read, daemon=True)
    t.start()
    assert _wait(lambda: any(e["event"] == "start" for e in got))
    proc.say("first line")
    assert _wait(lambda: any(e["event"] == "line" for e in got)), got
    box["running_at_first"] = app.actions.get(run["id"]).code is None  # the line arrived while the action ran
    proc.say("second line")
    proc.finish(3)
    t.join(10)
    assert not t.is_alive()
    start = json.loads(got[0]["data"])
    assert got[0]["event"] == "start" and start["argv"] == ["fy", "runs", "digest"] and start["writes"] == "sim/runs/DIGEST.md"
    lines = [(e["id"], json.loads(e["data"])["text"]) for e in got if e["event"] == "line"]
    assert lines == [("0", "first line"), ("1", "second line")] and box["running_at_first"]
    assert got[-1]["event"] == "exit" and json.loads(got[-1]["data"]) == {"code": 3, "stopped": False}
    # a reconnecting stream (EventSource's Last-Event-ID) gets only what it has not had, then the exit
    again = [_parse(c) for c in _events(app, run["id"], last=0)]
    assert [json.loads(e["data"])["text"] for e in again if e.get("event") == "line"] == ["second line"] and again[-1]["event"] == "exit"
    assert app.handle("GET", "/api/ui/action/nope/events", HOST).status == 404


def test_g_a6_a_long_output_keeps_its_last_lines_and_says_how_many_it_dropped(gated, monkeypatch):
    monkeypatch.setattr(actions, "KEEP_LINES", 5)
    app, spawned, _ = gated
    run = post(app, "/api/ui/action", {"name": "runs.envelope"}).json()
    proc = spawned[0][2]
    for i in range(12):
        proc.say(f"line {i}")
    proc.finish(0)
    assert _wait(lambda: app.actions.get(run["id"]).code == 0)
    evs = [_parse(c) for c in _events(app, run["id"])]
    assert [json.loads(e["data"]) for e in evs if e.get("event") == "dropped"] == [{"lines": 7}]
    assert [json.loads(e["data"])["text"] for e in evs if e.get("event") == "line"] == [f"line {i}" for i in range(7, 12)]


def _alive(pid):
    if os.name == "nt":
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        code = ctypes.c_ulong()
        k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


SCRIPT = r'''
import subprocess, sys, time
if sys.argv[1] == "tree":
    c = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"])
    print("child", c.pid, flush=True)
    time.sleep(120)
else:
    for i in range(3):
        print("line", i, flush=True)
        time.sleep(0.3)
    sys.exit(3)
'''


@pytest.fixture
def real(tmp_path):
    """An app whose actions start a real Python script in place of fy (the argv is recorded), so that the stream and Stop meet real
    processes."""
    app = ui_server.App(_repo(tmp_path), port=8765, token="t", opener=lambda p: None)
    script = tmp_path / "act.py"
    script.write_text(SCRIPT, encoding="utf-8")
    mode = {"m": "lines"}
    seen = []
    started = []

    def popen(argv, **kw):
        seen.append(argv)
        p = subprocess.Popen([sys.executable, str(script), mode["m"]], **kw)
        started.append(p)
        return p
    app.actions.popen = popen
    yield app, mode, seen
    for p in started:
        if p.poll() is None:
            actions.kill_tree(p)


def test_g_a6_a_real_process_streams_its_lines_and_its_exit_code(real):
    app, mode, seen = real
    run = post(app, "/api/ui/action", {"name": "roadmap.validate"}).json()
    evs = [_parse(c) for c in _events(app, run["id"])]
    lines = [json.loads(e["data"])["text"] for e in evs if e.get("event") == "line"]
    assert lines == ["line 0", "line 1", "line 2"] and json.loads(evs[-1]["data"]) == {"code": 3, "stopped": False}
    assert seen[0][2:] == ["roadmap", "validate"]


def test_g_a6_stop_ends_the_action_and_its_children(real):
    app, mode, seen = real
    mode["m"] = "tree"
    run = post(app, "/api/ui/action", {"name": "runs.digest"}).json()
    r = app.actions.get(run["id"])
    assert _wait(lambda: any(t.startswith("child ") for t in r.text())), r.text()
    child = int(next(t for t in r.text() if t.startswith("child ")).split()[1])
    parent = r.proc.pid
    assert _alive(parent) and _alive(child)
    assert post(app, f"/api/ui/action/{run['id']}/stop", b"").status == 200
    assert _wait(lambda: r.code is not None)
    assert _wait(lambda: not _alive(parent) and not _alive(child)), (parent, child)
    evs = [_parse(c) for c in _events(app, run["id"])]
    assert json.loads(evs[-1]["data"])["stopped"] is True
    assert post(app, "/api/ui/action", {"name": "runs.envelope"}).status == 200  # the group is free again


# ---- G-A7: what the commands write, run for real ----------------------------------------------------------------------------------------

def _tools_ignore(d, names):
    """The copy of tools/ leaves out the bytecode caches and the desktop shell's gitignored build output (as tests/test_thread_hook.py)."""
    skip = {"__pycache__"} | ({"target", "gen"} if Path(d) == REPO / "tools" / "workbench" else set())
    return [n for n in names if n in skip]


@pytest.fixture
def throwaway(tmp_path):
    """A repository with its own tools/, the thread fixture's model, snapshot and records, a valid roadmap, two runs and the tracked digest."""
    from thread_help import make_root
    root = tmp_path / "r"
    make_root(root)
    (root / "CONVENTIONS.md").write_text("marker\n", encoding="utf-8")
    shutil.copytree(REPO / "tools", root / "tools", ignore=_tools_ignore)
    shutil.copytree(REPO / "docs" / "schemas", root / "docs" / "schemas")
    (root / "sim" / "scripts").mkdir(parents=True, exist_ok=True)
    for name in ("pre_processor.py", "runs_report.py", "runrecord.py"):
        shutil.copy(REPO / "sim" / "scripts" / name, root / "sim" / "scripts" / name)
    for run in ("20261010-1712-hold_pose", "20261010-2017-stand_static"):
        (root / "sim" / "runs" / run).mkdir(parents=True)
        shutil.copy(REPO / "sim" / "runs" / run / "summary.json", root / "sim" / "runs" / run / "summary.json")
    shutil.copy(REPO / "sim" / "runs" / "DIGEST.md", root / "sim" / "runs" / "DIGEST.md")
    shutil.copy(REPO / ".gitignore", root / ".gitignore")
    make(root, {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    _commit_all(root)
    return root


def _run(app, name, timeout=120.0):
    r = post(app, "/api/ui/action", {"name": name})
    assert r.status == 200, r.body
    run = app.actions.get(r.json()["id"])
    assert _wait(lambda: run.code is not None, timeout), (name, run.text()[-20:])
    return run


def test_g_a7_the_validate_actions_write_nothing_and_the_digest_only_its_file(throwaway):
    app = ui_server.App(throwaway, port=8765, token="t", opener=lambda p: None)
    before = git(throwaway, "status", "--porcelain")
    assert before == ""
    for name in ("roadmap.validate", "thread.validate"):
        run = _run(app, name)
        assert run.code == 0, (name, run.text()[-20:])
        assert git(throwaway, "status", "--porcelain") == before, name
    run = _run(app, "runs.digest")
    assert run.code == 0, run.text()[-20:]
    changed = {line[3:] for line in git(throwaway, "status", "--porcelain", "--untracked-files=all").splitlines()}
    assert changed <= {"sim/runs/DIGEST.md"}, changed
    print("G-A7: after runs.digest, changed:", sorted(changed) or "nothing")
