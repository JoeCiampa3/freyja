"""
The app's actions (docs/briefs/architecture/workbench-brief1.md, T3): the one list of `fy` commands the app may start, and the runs this
server has started.

The list is fixed here; adding a command to it is a stop-and-ask (the brief). Every action runs `python tools/fy <argv>` with an argv list,
shell=False, the repo root as its working directory and no stdin. An argument is never the request's own text: it must equal a member of a
set the server reads from the repo's tracked files (a CAD binding's part id, a scenario's file stem), and the argv carries the set's own
string. One set is read from those files' content: gait.replay's (body mesh brief 1, T6), each tracked gait spec's stem and one of its
speeds_mps as <spec>@<speed>, which becomes the argv's `<spec> --speed <speed>`. The one exception to "no stdin" is an action with a body (T10's envelope.landmarks): the request's body must validate as the
action's schema here, and then goes to the command's stdin as JSON, which validates it again; it never reaches the argv. A refused request
starts nothing.

One action per group runs at a time. A run keeps its last KEEP_LINES lines of output (stdout and stderr merged) and says how many it
dropped. Its event stream gives `start`, then each line as it comes (`line`, its number the event id, so that EventSource resumes after a
reconnect), then `exit` with the code. Stop ends the run's whole process tree: the venv's python.exe is a launcher whose child is the
interpreter, so ending only the process started here would leave fy running.
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import secrets
import signal
import subprocess
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from envelope import landmarks

ARG = "<arg>"  # where an action's one argument goes in its argv
KEEP_LINES = 20000  # lines of output a run keeps (its last); the stream says how many it dropped
KEEP_RUNS = 50  # finished runs kept for the log pane
HEARTBEAT_S = 15.0
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")  # a set member: a file stem that cannot read as a flag or a path
SETS = {"part": "cad/bindings/", "scenario": "sim/scenarios/"}  # the directory whose tracked <stem>.yaml files make the set
GAIT_SPECS = "sim/scenarios/gait/"  # body mesh brief 1, T6: the replay set, <spec>@<speed>, from each tracked gait spec's speeds_mps
SPEED = re.compile(r"[0-9]+(\.[0-9]+)?")
SET_TEXT = {"part": "the stem of a tracked cad/bindings/<part>.yaml", "scenario": "the stem of a tracked sim/scenarios/<scenario>.yaml",
            "replay": "<spec>@<speed>: the stem of a tracked sim/scenarios/gait/<spec>.yaml and one of its speeds_mps"}
EXPAND = {"replay": lambda m: [m.split("@")[0], "--speed", m.split("@")[1]]}  # a member that is more than one argv string


@dataclass(frozen=True)
class Action:
    name: str
    argv: tuple  # after `fy`; ARG marks the argument
    group: str  # one action of a group runs at a time
    writes: str  # what the command writes, as the brief's T3 table says
    arg: str | None = None  # the set the argument comes from (SETS), or None
    confirm: bool = False  # the page asks first, and the request says confirmed: true
    body: str | None = None  # the schema of the one JSON body the action takes on stdin (BODIES validates it first), or None

    def command(self) -> str:
        return "fy " + " ".join(f"<{self.arg}>" if a == ARG else a for a in self.argv)


# The brief's T3 list. envelope.landmarks (T10) takes one JSON body, validated here as landmarks/1 before the command starts; the command
# validates it again.
ACTIONS = (
    Action("roadmap.validate", ("roadmap", "validate"), "check", "nothing"),
    Action("thread.validate", ("thread", "validate"), "check", "nothing"),
    Action("bodyplan.validate", ("bodyplan", "validate"), "check", "nothing"),
    Action("cad.status", ("cad", "status"), "cad", "nothing"),
    Action("cad.validate", ("cad", "validate", ARG), "cad", "nothing", arg="part"),
    Action("cad.drift", ("cad", "drift", ARG), "cad", "nothing", arg="part"),
    Action("cad.pull", ("cad", "pull", ARG), "cad", "the part's sidecar, exports and CAD registry", arg="part"),
    Action("cad.push", ("cad", "push", ARG), "cad", "the Fusion document only", arg="part", confirm=True),
    Action("runs.digest", ("runs", "digest"), "runs", "sim/runs/DIGEST.md"),
    Action("runs.envelope", ("runs", "envelope"), "runs", "sim/runs/ENVELOPE.md"),
    Action("run", ("run", ARG), "runs", "one new run directory", arg="scenario", confirm=True),
    Action("gait.replay", ("gait", "replay", ARG), "runs", "one replay file pair in sim/gait/<record>/replay/ (gitignored)", arg="replay", confirm=True),
    Action("view", ("view", ARG), "view", "nothing; opens MuJoCo's native viewer", arg="scenario"),
    Action("test", ("test",), "test", ".fy-cache/", confirm=True),
    Action("state", ("state",), "test", ".fy-cache/ and docs/STATE.md", confirm=True),
    Action("envelope.landmarks", ("envelope", "landmarks", "--write"), "envelope", "data/makehuman/landmarks.json", body="landmarks/1"),
    Action("envelope.skin", ("envelope", "skin"), "envelope", "sim/models/freyja_skin.json"),  # body mesh brief 1, T6 (decision 6), as gait.replay
)
BODIES = {"landmarks/1": landmarks.validate}  # schema -> its validator: a list of problems, empty when valid
BY_NAME = {a.name: a for a in ACTIONS}

if os.name == "nt":  # no console window for the command; its own process group, so a Ctrl+C at the server's console is not its
    SPAWN = {"creationflags": 0x08000000 | subprocess.CREATE_NEW_PROCESS_GROUP}  # CREATE_NO_WINDOW
else:
    SPAWN = {"start_new_session": True}  # its own process group, which Stop ends


def sets(paths) -> dict:
    """{kind: sorted stems}: the tracked <stem>.yaml files directly in each SETS directory whose stem is a NAME."""
    out = {}
    for kind, d in SETS.items():
        out[kind] = sorted(p[len(d):-len(".yaml")] for p in paths
                           if p.startswith(d) and p.endswith(".yaml") and NAME.fullmatch(p[len(d):-len(".yaml")]))
    return out


def replay_set(root, paths) -> list:
    """T6: sorted <spec>@<speed> for each tracked sim/scenarios/gait/<spec>.yaml (directly there, its stem a NAME) and each speed its
    speeds_mps lists, as the spec writes it. A spec that does not parse, or has no speeds, adds nothing."""
    import yaml
    out = []
    for p in paths:
        stem = p[len(GAIT_SPECS):-len(".yaml")] if p.startswith(GAIT_SPECS) and p.endswith(".yaml") else ""
        if not NAME.fullmatch(stem):
            continue
        try:
            speeds = (yaml.safe_load((Path(root) / p).read_text(encoding="utf-8")) or {}).get("speeds_mps")
        except (OSError, ValueError, AttributeError, yaml.YAMLError):
            continue
        for s in speeds if isinstance(speeds, list) else []:
            if isinstance(s, (int, float)) and not isinstance(s, bool) and SPEED.fullmatch(str(s)):
                out.append(f"{stem}@{s}")
    return sorted(out)


def _event(name, data, id=None) -> bytes:
    head = f"id: {id}\n" if id is not None else ""
    return (head + f"event: {name}\ndata: " + json.dumps(data, ensure_ascii=False, sort_keys=True) + "\n\n").encode("utf-8")


class Run:
    """One started action: its output, its exit code, whether Stop ended it."""

    def __init__(self, action: Action, arg, argv):
        self.id = secrets.token_hex(6)
        self.action, self.arg, self.argv = action, arg, argv  # argv as shown: ["fy", ...]
        self.proc = None
        self.lines = []
        self.first = 0  # the number of the first kept line
        self.code = None
        self.stopped = False
        self.t0, self.t1 = time.monotonic(), None
        self.cond = threading.Condition()

    def add(self, text):
        with self.cond:
            self.lines.append(text)
            over = len(self.lines) - KEEP_LINES
            if over > 0:
                del self.lines[:over]
                self.first += over
            self.cond.notify_all()

    def end(self, code):
        with self.cond:
            self.code, self.t1 = code, time.monotonic()
            self.cond.notify_all()

    def text(self) -> list:
        with self.cond:
            return list(self.lines)

    def head(self) -> dict:
        a = self.action
        return {"id": self.id, "name": a.name, "arg": self.arg, "argv": self.argv, "group": a.group, "writes": a.writes}

    def doc(self) -> dict:
        with self.cond:
            return {**self.head(), "code": self.code, "stopped": self.stopped, "lines": self.first + len(self.lines),
                    "seconds": round((self.t1 or time.monotonic()) - self.t0, 1)}


class Actions:
    """The runs of one server. `paths` gives the repo's tracked paths now (the app's index); popen and kill are seams for the tests."""

    def __init__(self, root, paths):
        self.root = Path(root)
        self.paths = paths
        self.python = sys.executable
        self.popen = subprocess.Popen
        self.kill = kill_tree
        self.lock = threading.Lock()
        self.runs = {}  # id -> Run, oldest first
        self.busy = {}  # group -> its running Run

    def get(self, run_id):
        return self.runs.get(run_id)

    def list_doc(self) -> dict:
        acts = [{"name": a.name, "command": a.command(), "group": a.group, "writes": a.writes, "arg": a.arg, "confirm": a.confirm, "body": a.body} for a in ACTIONS]
        return {"actions": acts, "sets": self.sets_now(), "runs": [r.doc() for r in reversed(list(self.runs.values()))]}

    def sets_now(self) -> dict:
        paths = self.paths()
        return {**sets(paths), "replay": replay_set(self.root, paths)}

    def start(self, req):
        """(status, doc) for a request {name, arg?, confirmed?, body?}: 403 for a name outside the list, 400 for anything else wrong with it, 409
        while its group runs, else 200 with the run. Nothing starts unless it answers 200."""
        if not isinstance(req, dict):
            return 400, {"error": "the body is a JSON object {name, arg?, confirmed?, body?}"}
        name = req.get("name")
        a = BY_NAME.get(name) if isinstance(name, str) else None
        if a is None:
            return 403, {"error": f"forbidden: {name!r} is not an action of tools/ui/actions.py"}
        extra = sorted(set(req) - {"name", "arg", "confirmed", "body"})
        if extra:
            return 400, {"error": f"unexpected fields {extra}: a request is {{name, arg?, confirmed?, body?}}"}
        data = None
        if a.body is None:
            if "body" in req:
                return 400, {"error": f"{a.name} takes no body"}
        else:
            doc = req.get("body")
            problems = BODIES[a.body](doc) if isinstance(doc, dict) else [f"the body is one {a.body} JSON object"]
            if problems:
                return 400, {"error": f"{a.name} refused: not {a.body}: " + "; ".join(problems)}
            data = json.dumps(doc).encode("utf-8")
        arg = req.get("arg")
        if a.arg is None:
            if arg is not None:
                return 400, {"error": f"{a.name} takes no argument"}
        else:
            members = self.sets_now()[a.arg]
            if not isinstance(arg, str) or arg not in members:
                return 400, {"error": f"{a.name} takes one {a.arg}: {SET_TEXT[a.arg]}; {arg!r} is not one"}
            arg = members[members.index(arg)]  # the set's own string
        confirmed = req.get("confirmed", False)
        if not isinstance(confirmed, bool):
            return 400, {"error": "confirmed is true or false"}
        if a.confirm and not confirmed:
            return 400, {"error": f"{a.name} asks for confirmation: {a.command()} writes {a.writes}"}
        argv = [y for x in a.argv for y in ((EXPAND.get(a.arg, lambda m: [m])(arg)) if x == ARG else [x])]
        with self.lock:
            other = self.busy.get(a.group)
            if other is not None:
                return 409, {"error": f"{other.action.name} is running in the {a.group} group: stop it or wait for it to end"}
            run = Run(a, arg, ["fy", *argv])
            env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
            try:
                run.proc = self.popen([self.python, str(self.root / "tools" / "fy"), *argv], cwd=self.root,
                                      stdin=subprocess.DEVNULL if data is None else subprocess.PIPE,
                                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=False, env=env, **SPAWN)
            except OSError as e:
                return 500, {"error": f"could not start {' '.join(run.argv)}: {e}"}
            self.busy[a.group] = run
            self.runs[run.id] = run
            done = [k for k, r in self.runs.items() if r.code is not None]
            for k in done[:max(0, len(self.runs) - KEEP_RUNS)]:
                del self.runs[k]
        threading.Thread(target=self._follow, args=(run, data), daemon=True, name=f"action {a.name}").start()
        return 200, run.doc()

    def _follow(self, run, data=None):
        if data is not None:  # the validated body, then EOF
            try:
                run.proc.stdin.write(data)
                run.proc.stdin.close()
            except (OSError, ValueError):
                pass
        try:
            for raw in run.proc.stdout:
                run.add(raw.decode("utf-8", "replace").rstrip("\r\n"))
        except (OSError, ValueError):
            pass
        code = run.proc.wait()
        with self.lock:
            if self.busy.get(run.action.group) is run:
                del self.busy[run.action.group]  # the group is free before the code shows, so a page that saw the code can start the next
        run.end(code)

    def stop(self, run):
        """End a run and every process under it; a run that has ended is left as it is."""
        if run.code is None:
            with run.cond:
                run.stopped = True
            self.kill(run.proc)
        return 200, run.doc()

    def stop_all(self):
        for run in list(self.runs.values()):
            if run.code is None:
                self.stop(run)

    def events(self, run, after=-1, heartbeat_s=HEARTBEAT_S):
        """SSE: `start`, then `line` for each line after the line numbered `after` (`dropped` first when some of those are no longer kept),
        then `exit` {code, stopped}; a comment every heartbeat_s while nothing comes."""
        yield b"retry: 3000\n\n"
        yield _event("start", run.head())
        n = after + 1
        while True:
            with run.cond:
                if n >= run.first + len(run.lines) and run.code is None:
                    run.cond.wait(heartbeat_s)
                first = run.first
                at = max(n, first)
                lines = run.lines[at - first:]
                code, stopped = run.code, run.stopped
            if at > n:
                yield _event("dropped", {"lines": at - n})
            for i, text in enumerate(lines):
                yield _event("line", {"text": text}, id=at + i)
            n = at + len(lines)
            if code is not None:  # end() runs after the last add(), so these were all the lines
                yield _event("exit", {"code": code, "stopped": stopped})
                return
            if not lines:
                yield b": ping\n\n"


# ---- ending a process tree -------------------------------------------------------------------------------------------------------------

def kill_tree(proc) -> None:
    """End proc and every process under it. On Windows: the processes whose parent chain leads to proc, read from a Toolhelp snapshot taken
    before anything is ended, each ended with TerminateProcess (taskkill /T's walk, without starting a process); then again for any child a
    dying process started meanwhile. The snapshot comes first because the venv's launcher keeps the interpreter in a job of its own: ending
    the launcher ends the interpreter at once, and the interpreter's children, whose parent is then gone, could no longer be found.
    Elsewhere: the process group start() gave it."""
    if os.name != "nt":
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except OSError:
            pass
        return
    doomed = set()
    for _ in range(4):
        parents = _parents()
        found = {proc.pid} - doomed
        grew = True
        while grew:
            more = {pid for pid, ppid in parents.items() if (ppid in found or ppid in doomed) and pid not in found and pid not in doomed}
            found |= more
            grew = bool(more)
        if not found:
            break
        if proc.pid in found:
            try:
                proc.kill()  # by its handle, which keeps its pid from being reused
            except OSError:
                pass
        for pid in found - {proc.pid}:
            _terminate(pid)
        doomed |= found
        time.sleep(0.05)


if os.name == "nt":
    from ctypes import wintypes

    class _Entry(ctypes.Structure):  # PROCESSENTRY32W
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    _k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    _k32.CreateToolhelp32Snapshot.argtypes = (wintypes.DWORD, wintypes.DWORD)
    _k32.Process32FirstW.argtypes = _k32.Process32NextW.argtypes = (wintypes.HANDLE, ctypes.POINTER(_Entry))
    _k32.OpenProcess.restype = wintypes.HANDLE
    _k32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    _k32.TerminateProcess.argtypes = (wintypes.HANDLE, wintypes.UINT)
    _k32.CloseHandle.argtypes = (wintypes.HANDLE,)
    _INVALID = wintypes.HANDLE(-1).value

    def _parents() -> dict:
        """{pid: parent pid} for every process now."""
        snap = _k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
        if not snap or snap == _INVALID:
            return {}
        out = {}
        try:
            e = _Entry()
            e.dwSize = ctypes.sizeof(_Entry)
            ok = _k32.Process32FirstW(snap, ctypes.byref(e))
            while ok:
                out[e.th32ProcessID] = e.th32ParentProcessID
                ok = _k32.Process32NextW(snap, ctypes.byref(e))
        finally:
            _k32.CloseHandle(snap)
        return out

    def _terminate(pid) -> None:
        h = _k32.OpenProcess(0x0001, False, pid)  # PROCESS_TERMINATE
        if h:
            _k32.TerminateProcess(h, 1)
            _k32.CloseHandle(h)
