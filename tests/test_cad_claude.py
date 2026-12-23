"""
The Freyja Claude add-in (cad/workbench/FreyjaClaude/, memo 150): the chat server (fcserver.py) with a stand-in for the claude program, its MCP tools,
the approval of commands that write, and the add-in itself (FreyjaClaude.py) against a stand-in for Fusion's API that refuses calls off the main
thread. No Fusion, no network and no Claude account needed.

    python -m pytest tests/test_cad_claude.py
"""
import ast
import http.client
import importlib
import json
import queue
import sys
import threading
import time
import types
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
ADDIN = REPO / "cad" / "workbench" / "FreyjaClaude"
sys.path.insert(0, str(ADDIN))
sys.path.insert(0, str(REPO / "cad" / "fusion_addin"))

import fcserver as fc  # noqa: E402

# The stand-in for the claude program: it records its arguments, environment and prompt, then plays the script the test wrote. A step is a line to
# print, {"call": [tool, arguments]} to call one of the add-in's MCP tools as Claude Code would, or {"sleep": seconds}.
FAKE_CLAUDE = r'''
import json, os, sys, time, urllib.request
here = os.path.dirname(os.path.abspath(__file__))
prompt = sys.stdin.buffer.read().decode("utf-8")
def log(row):
    with open(os.path.join(here, "calls.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
log({"argv": sys.argv[1:], "prompt": prompt, "cwd": os.getcwd(), "env": dict(os.environ)})
for step in json.load(open(os.path.join(here, "script.json"), encoding="utf-8")):
    if "sleep" in step:
        time.sleep(step["sleep"])
    elif "call" in step:
        body = {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": step["call"][0], "arguments": step["call"][1]}}
        req = urllib.request.Request(os.environ["FREYJA_FUSION_MCP_URL"], json.dumps(body).encode(), {"Content-Type": "application/json"})
        log({"result": json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=20))["result"]})
    elif "stderr" in step:
        sys.stderr.write(step["stderr"]); sys.exit(1)
    else:
        print(json.dumps(step), flush=True)
'''
INIT = {"type": "system", "subtype": "init", "model": "claude-test", "mcp_servers": [{"name": fc.SERVER, "status": "connected"}]}
DONE = {"type": "result", "subtype": "success", "is_error": False, "result": "ok"}


def say(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


class Rig:
    """A chat over a small repo, with the stand-in claude and a stand-in fy that prints its arguments."""

    def __init__(self, tmp):
        self.root = tmp / "repo"
        (self.root / "cad" / "bindings").mkdir(parents=True)
        (self.root / "cad" / "bindings" / "part.a.yaml").write_text("x: 1\n", encoding="utf-8")
        (self.root / "tools" / "fy").mkdir(parents=True)
        (self.root / "tools" / "fy" / "__main__.py").write_text("import sys\nprint('fy ran', *sys.argv[1:])\n", encoding="utf-8")
        self.bin = tmp / "bin"
        self.bin.mkdir()
        (self.bin / "claude.py").write_text(FAKE_CLAUDE, encoding="utf-8")
        self.reads = []
        self.chat = fc.Chat(self.root, self.read, claude=[sys.executable, str(self.bin / "claude.py")], python=sys.executable)

    def read(self, name, args):
        self.reads.append(name)
        return ("image/png", b"\x89PNG") if name == "fusion_view" else f"{name} {json.dumps(args)}"

    def play(self, *steps):
        (self.bin / "script.json").write_text(json.dumps(steps), encoding="utf-8")

    def calls(self):
        f = self.bin / "calls.jsonl"
        return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines()] if f.exists() else []

    def items(self, kind=None):
        return [i for i in self.chat.state(0)["items"] if kind in (None, i["kind"])]

    def until(self, what, seconds=20):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            got = what()
            if got:
                return got
            time.sleep(0.02)
        raise AssertionError(f"not within {seconds} s; items {self.items()}")

    def done(self):
        self.until(lambda: not self.chat.state(0)["running"])

    def request(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.chat.port, timeout=20)
        c.request(method, path, None if body is None else json.dumps(body), headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, dict(r.getheaders()), data


@pytest.fixture
def rig(tmp_path):
    r = Rig(tmp_path)
    r.chat.start()
    yield r
    r.chat.close()


# ---- the session ---------------------------------------------------------------------------------------------------------------------------

def test_the_command_gives_claude_reading_tools_and_the_add_ins_own_and_nothing_else(rig):
    argv = rig.chat.command()[2:]
    assert "--restricted" in argv and "--strict-mcp-config" in argv
    assert argv[argv.index("--tools") + 1] == "Read,Grep,Glob"
    assert argv[argv.index("--allowedTools") + 1].split(",") == [f"mcp__{fc.SERVER}__{t['name']}" for t in fc.TOOLS]
    config = json.loads(argv[argv.index("--mcp-config") + 1])["mcpServers"]
    assert list(config) == [fc.SERVER] and config[fc.SERVER]["url"] == "${FREYJA_FUSION_MCP_URL}"
    assert not any("dangerously" in a or "bypass" in a for a in argv)
    assert rig.chat.mcp_token not in " ".join(argv) and rig.chat.page_token not in " ".join(argv)


def test_a_message_reaches_claude_with_what_fusion_shows_and_the_answer_comes_back(rig):
    rig.play(INIT, {"type": "stream_event", "event": {"type": "content_block_start", "content_block": {"type": "text", "text": ""}}},
             {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Hel"}}},
             {"type": "stream_event", "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "lo"}}},
             say("Hello"), {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Read", "input": {"file_path": "docs/a.md"}}]}},
             say("Second"), DONE)
    rig.chat.send("what is `this` \u00e9?")
    rig.done()
    call = rig.calls()[0]
    assert call["prompt"].startswith("<fusion>\nfusion_context {}\n</fusion>\n\n") and call["prompt"].endswith("what is `this` \u00e9?")
    assert Path(call["cwd"]) == rig.root
    assert [(i["kind"], i["text"]) for i in rig.items()] == [("user", "what is `this` \u00e9?"), ("claude", "Hello"), ("tool", "Read docs/a.md"),
                                                             ("claude", "Second")]
    assert rig.chat.state(0)["model"] == "claude-test"


def test_the_second_message_continues_the_chat_and_a_new_chat_does_not(rig):
    rig.play(INIT, DONE)
    for _ in range(2):
        rig.chat.send("x")
        rig.done()
    rig.chat.new()
    assert rig.items() == []
    rig.chat.send("x")
    rig.done()
    a, b, c = (r["argv"] for r in rig.calls())
    first = a[a.index("--session-id") + 1]
    assert b[b.index("--resume") + 1] == first and "--session-id" not in b
    assert "--resume" not in c and c[c.index("--session-id") + 1] != first


def test_the_child_environment_drops_fusions_python_and_api_keys(monkeypatch):
    for k in ("PYTHONHOME", "PYTHONPATH", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.setenv(k, "x")
    child = fc.child_env()
    assert not {"PYTHONHOME", "PYTHONPATH", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"} & set(child)
    assert "127.0.0.1" in child["NO_PROXY"].split(",")


def test_failures_are_said_plainly(rig):
    rig.play(INIT, {"type": "result", "is_error": True, "result": "Not logged in \u00b7 Please run /login"})
    rig.chat.send("x")
    rig.done()
    assert "sign in" in rig.items("error")[0]["text"]
    rig.play({"stderr": "error: unknown option '--restricted'"})
    rig.chat.send("x")
    rig.done()
    assert "unknown option" in rig.items("error")[-1]["text"]
    rig.play({**INIT, "mcp_servers": [{"name": fc.SERVER, "status": "failed"}]}, DONE)
    rig.chat.send("x")
    rig.done()
    assert "failed" in rig.items("error")[-1]["text"]
    rig.chat.claude = None
    rig.chat.send("x")
    rig.done()
    assert "not installed" in rig.items("error")[-1]["text"]


def test_a_chat_claude_no_longer_has_starts_again_instead_of_failing_for_good(rig):
    rig.play(INIT, DONE)
    rig.chat.send("x")
    rig.done()
    rig.play({"stderr": "No conversation found with session ID: abc"})
    rig.chat.send("x")
    rig.done()
    rig.play(INIT, DONE)
    rig.chat.send("x")
    rig.done()
    assert "--resume" in rig.calls()[1]["argv"] and "--resume" not in rig.calls()[2]["argv"]


def test_a_run_that_ends_before_claude_has_the_chat_does_not_leave_its_id_behind(rig):
    rig.play({"stderr": "boom"})
    for _ in range(2):
        rig.chat.send("x")
        rig.done()
    a, b = (r["argv"] for r in rig.calls())
    assert "--session-id" in b and a[a.index("--session-id") + 1] != b[b.index("--session-id") + 1]


def test_one_message_at_a_time_and_stop_ends_it(rig):
    rig.play(INIT, {"sleep": 60}, DONE)
    rig.chat.send("x")
    with pytest.raises(fc.Refused, match="still answering"):
        rig.chat.send("y")
    rig.until(lambda: rig.chat.state(0)["model"])
    t = time.monotonic()
    rig.chat.stop()
    rig.done()
    assert time.monotonic() - t < 10 and rig.items("note")[-1]["text"] == "Stopped."


# ---- the tools -----------------------------------------------------------------------------------------------------------------------------

def rpc(rig, method, params=None):
    status, _, data = rig.request("POST", f"/{rig.chat.mcp_token}/mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}})
    assert status == 200
    return json.loads(data)


def tool(rig, name, **args):
    r = rpc(rig, "tools/call", {"name": name, "arguments": args})["result"]
    return r["isError"], r["content"][0]


def test_the_mcp_server_speaks_the_protocol(rig):
    assert rpc(rig, "initialize", {"protocolVersion": "2025-06-18"})["result"]["protocolVersion"] == "2025-06-18"
    assert [t["name"] for t in rpc(rig, "tools/list")["result"]["tools"]] == ["fusion_document", "fusion_parameters", "fusion_view", "fy_cad"]
    assert rpc(rig, "nope")["error"]["code"] == -32601
    status, _, _ = rig.request("POST", f"/{rig.chat.mcp_token}/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert status == 202


def test_fusion_is_read_through_the_add_in(rig):
    assert tool(rig, "fusion_parameters", filter="hjc") == (False, {"type": "text", "text": 'fusion_parameters {"filter": "hjc"}'})
    err, image = tool(rig, "fusion_view")
    assert not err and image == {"type": "image", "mimeType": "image/png", "data": "iVBORw=="}
    assert tool(rig, "fusion_context")[0] and tool(rig, "nope")[0]


def test_a_command_that_only_reads_runs_without_asking(rig):
    err, r = tool(rig, "fy_cad", command="drift", part="part.a")
    assert not err and r["text"] == "exit 0\nfy ran cad drift part.a\n"
    assert tool(rig, "fy_cad", command="status")[1]["text"] == "exit 0\nfy ran cad status\n"
    assert rig.items("ask") == []


@pytest.mark.parametrize("args", [{"command": "rm"}, {"command": "drift"}, {"command": "drift", "part": "../x"}, {"command": "drift", "part": "--root"},
                                  {"command": "status", "part": "part.a"}, {"command": "push", "part": "part.b"}, {}])
def test_anything_off_the_list_is_refused_and_never_asked(rig, args):
    err, r = tool(rig, "fy_cad", **args)
    assert err and "fy ran" not in r["text"] and rig.items("ask") == []


@pytest.mark.parametrize("command", ["push", "pull", "stamp"])
def test_a_command_that_writes_waits_for_joes_press(rig, command):
    rig.play(INIT, {"call": ["fy_cad", {"command": command, "part": "part.a"}]}, {"call": ["fy_cad", {"command": command, "part": "part.a"}]}, DONE)
    rig.chat.send("x")
    ask = rig.until(lambda: rig.items("ask"))[0]
    assert ask["text"] == f"fy cad {command} part.a" and ask["state"] == "open" and ask["detail"]
    time.sleep(0.2)
    assert len(rig.calls()) == 1                                   # nothing has run
    rig.chat.answer(ask["id"], False)
    second = rig.until(lambda: rig.items("ask")[1:])[0]            # a yes or no covers one run, never the next
    with pytest.raises(fc.Refused):
        rig.chat.answer(ask["id"], True)                           # and an answer is final
    rig.chat.answer(second["id"], True)
    rig.done()
    no, yes = (r["result"] for r in rig.calls()[1:])
    assert no["isError"] and "Joe refused" in no["content"][0]["text"]
    assert not yes["isError"] and yes["content"][0]["text"] == f"exit 0\nfy ran cad {command} part.a\n"
    assert [i["state"] for i in rig.items("ask")] == ["refused", "allowed"]


def test_no_answer_and_stop_both_mean_no(rig, monkeypatch):
    monkeypatch.setattr(fc, "ASK_S", 0.3)
    rig.play(INIT, {"call": ["fy_cad", {"command": "push", "part": "part.a"}]}, DONE)
    rig.chat.send("x")
    rig.done()
    assert rig.items("ask")[0]["state"] == "expired" and rig.calls()[1]["result"]["isError"]
    monkeypatch.setattr(fc, "ASK_S", 60)
    rig.chat.send("x")
    rig.until(lambda: [i for i in rig.items("ask") if i["state"] == "open"])
    rig.chat.stop()
    rig.done()
    rig.until(lambda: rig.items("ask")[-1]["state"] == "expired")


def test_a_write_outside_a_running_message_is_refused(rig):
    err, r = tool(rig, "fy_cad", command="push", part="part.a")
    assert err and rig.items("ask") == []


# ---- the page and its door -------------------------------------------------------------------------------------------------------------------

def test_the_server_answers_only_on_loopback_and_only_with_the_right_token(rig):
    assert rig.chat.httpd.server_address[0] == "127.0.0.1"
    page = f"/{rig.chat.page_token}/"
    status, headers, body = rig.request("GET", page)
    assert status == 200 and b"<title>" in body and headers["Content-Security-Policy"].startswith("default-src 'none'")
    for path in ("/", "/x/", "/x/state", f"/{rig.chat.mcp_token}/", f"/{rig.chat.page_token}/mcp"):
        assert rig.request("GET", path)[0] == 404, path
        assert rig.request("POST", path, {})[0] == 404, path
    # the token Claude Code is given cannot press Joe's buttons
    assert rig.request("POST", f"/{rig.chat.mcp_token}/answer", {"id": 1, "allow": True})[0] == 404
    assert rig.request("GET", page, headers={"Host": "evil.example"})[0] == 403
    assert rig.request("POST", page + "send", {"text": "x"}, {"Origin": "http://evil.example"})[0] == 403
    assert rig.calls() == []


def test_the_page_drives_the_chat_and_replays_it_after_a_reload(rig):
    page = f"/{rig.chat.page_token}/"
    rig.play(INIT, say("hi"), DONE)
    assert rig.request("POST", page + "send", {"text": "  "})[0] == 409
    assert rig.request("POST", page + "send", {"text": "hello"})[0] == 200
    rig.done()
    s = json.loads(rig.request("GET", page + "state?since=0")[2])
    assert [i["text"] for i in s["items"]] == ["hello", "hi"] and s["running"] is False
    assert json.loads(rig.request("GET", page + f"state?since={s['rev']}&wait=0")[2])["items"] == []
    assert rig.request("POST", page + "new", {})[0] == 200
    assert rig.request("POST", page + "answer", {"id": 1, "allow": True})[0] == 409


def test_the_page_never_builds_html_from_text():
    page = (ADDIN / "palette.html").read_text(encoding="utf-8")
    assert not any(w in page for w in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "http://", "https://"))


# ---- where things are ------------------------------------------------------------------------------------------------------------------------

def test_a_worktree_without_a_venv_uses_the_main_clones(tmp_path):
    rel = Path("Scripts/python.exe") if sys.platform == "win32" else Path("bin/python")
    main, wt = tmp_path / "freyja", tmp_path / "freyja-cad"
    (main / ".venv" / rel).parent.mkdir(parents=True)
    (main / ".venv" / rel).write_text("x", encoding="utf-8")
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {(main / '.git' / 'worktrees' / 'freyja-cad').as_posix()}\n", encoding="utf-8")
    assert Path(fc.python_for(wt)) == main / ".venv" / rel
    assert Path(fc.python_for(main)) == main / ".venv" / rel


def test_every_fy_command_offered_exists_and_the_writers_are_the_ones_that_ask():
    sys.path.insert(0, str(REPO / "tools"))
    from cad import cli
    for name, (argv, _, writes) in fc.FY_COMMANDS.items():
        cli.build_parser().parse_args(argv + (["part.a"] if fc.FY_COMMANDS[name][1] else []))
        assert bool(writes) == (name in ("push", "pull", "stamp")), name


# ---- the add-in, against a stand-in for Fusion -------------------------------------------------------------------------------------------------

class Api:
    """An API object of the stand-in: plain attributes, readable and callable on the main thread only, as Autodesk's threading page requires."""
    offences = []

    def __init__(self, **kw):
        self.__dict__.update(kw)

    def __getattribute__(self, name):
        if not name.startswith("__") and name != "fireCustomEvent" and threading.current_thread() is not threading.main_thread():
            Api.offences.append(name)
            raise RuntimeError(f"{name}: Fusion API used off the main thread")
        return object.__getattribute__(self, name)


class Items(list):
    count = property(len)

    def item(self, i):
        return self[i]

    def itemById(self, i):
        return next((x for x in self if x.id == i), None)

    itemByName = itemById


class Event(Api):
    def __init__(self):
        super().__init__(handlers=[])

    def add(self, h):
        self.handlers.append(h)
        return True


class FakeApp(Api):
    def __init__(self):
        self.__dict__["fired"] = queue.Queue()
        self.__dict__["logs"] = []
        controls, defs, palettes = Items(), Items(), Items()

        def add_command(cmd):
            controls.append(Api(id=cmd.id, deleteMe=lambda: controls.remove(controls.itemById(cmd.id))))

        def add_button(cid, name, tip):
            defs.append(Api(id=cid, commandCreated=Event(), deleteMe=lambda: defs.remove(defs.itemById(cid))))
            return defs[-1]

        def add_palette(pid, name, url, visible, close, resizable, width, height, new_browser):
            palettes.append(Api(id=pid, url=url, isVisible=visible, dockingState=None, deleteMe=lambda: palettes.remove(palettes.itemById(pid))))
            return palettes[-1]

        controls.addCommand = add_command
        defs.addButtonDefinition = add_button
        palettes.add = add_palette
        um = Api(defaultLengthUnits="mm", formatInternalValue=lambda v, u, show: f"{v * 10:.2f} {u}")
        params = [Api(name="hjc_x", expression="leg + 21 mm", value=4.333, unit="mm", comment="fy: hip centre"),
                  Api(name="my_gap", expression="3 mm", value=0.3, unit="mm", comment=""),
                  Api(name="my_label", expression="'L4'", unit="", comment="")]                        # a text parameter: reading .value fails
        body = Api(name="Body1", volume=2.0, objectType="adsk::fusion::BRepBody")
        face = Api(objectType="adsk::fusion::BRepFace", area=1.5, body=body)
        comp = Api(name="L4", bRepBodies=Items([body]), meshBodies=Items())
        design = Api(userParameters=Items(params), unitsManager=um, designType=1, allComponents=Items([comp]), timeline=Items(
            [Api(name="Extrude1", healthState=0, errorOrWarningMessage=""), Api(name="Fillet1", healthState=2, errorOrWarningMessage="edge lost")]))

        def save(path, w, h):
            Path(path).write_bytes(b"\x89PNGdata")
            return True

        ui = Api(palettes=palettes, commandDefinitions=defs, allToolbarPanels=Items([Api(id="SolidScriptsAddinsPanel", controls=controls)]),
                 activeSelections=Items([Api(entity=face)]), activeWorkspace=Api(name="Design"), messageBox=lambda *a: self.logs.append(a))
        super().__init__(userInterface=ui, activeProduct=design, version="test", activeViewport=Api(width=1600, height=800, saveAsImageFile=save),
                         activeDocument=Api(name="Bench v3", isSaved=True, isModified=True), log=lambda t: self.logs.append(t),
                         registerCustomEvent=self._register, unregisterCustomEvent=lambda i: True)

    def _register(self, name):
        self.__dict__["event"] = Event()
        return self.event

    def fireCustomEvent(self, name, info=""):
        object.__getattribute__(self, "__dict__")["fired"].put(info)
        return True

    def pump(self, until, seconds=20):
        """Fusion's event loop: deliver fired events on this, the main, thread."""
        end = time.monotonic() + seconds
        while not until():
            assert time.monotonic() < end, self.logs
            try:
                self.fired.get(timeout=0.02)
            except queue.Empty:
                continue
            for h in self.event.handlers:
                h.notify(None)


@pytest.fixture
def addin(monkeypatch):
    core, fusion, adsk = types.ModuleType("adsk.core"), types.ModuleType("adsk.fusion"), types.ModuleType("adsk")
    app = FakeApp()
    core.Application = types.SimpleNamespace(get=lambda: app)
    for n in ("CustomEventHandler", "CommandCreatedEventHandler", "CommandEventHandler"):
        setattr(core, n, type(n, (), {}))
    core.PaletteDockingStates = types.SimpleNamespace(PaletteDockStateRight="right")
    fusion.Design = types.SimpleNamespace(cast=lambda x: x)
    fusion.DesignTypes = types.SimpleNamespace(ParametricDesignType=1)
    fusion.FeatureHealthStates = types.SimpleNamespace(HealthyFeatureHealthState=0)
    fusion.CalculationAccuracy = types.SimpleNamespace(**{f"{a}CalculationAccuracy": 0 for a in ("Low", "Medium", "High", "VeryHigh")})
    adsk.core, adsk.fusion = core, fusion
    for n, m in (("adsk", adsk), ("adsk.core", core), ("adsk.fusion", fusion)):
        monkeypatch.setitem(sys.modules, n, m)
    for n in ("bridge", "FreyjaClaude"):
        monkeypatch.delitem(sys.modules, n, raising=False)
    Api.offences.clear()
    mod = importlib.import_module("FreyjaClaude")
    mod.run(None)
    yield mod, app
    mod.stop(None)
    sys.modules.pop("FreyjaClaude", None)
    sys.modules.pop("bridge", None)


def press(app):
    cmd = app.userInterface.commandDefinitions.itemById("freyja_claude_open")
    command = Api(execute=Event())
    cmd.commandCreated.handlers[0].notify(Api(command=command))
    command.execute.handlers[0].notify(None)
    return app.userInterface.palettes.itemById("freyja_claude")


def ask_addin(mod, app, name, **args):
    """Call a tool as Claude Code does, over HTTP from another thread, while the main thread runs Fusion's loop."""
    out = []

    def go():
        c = http.client.HTTPConnection("127.0.0.1", mod._chat.port, timeout=20)
        c.request("POST", f"/{mod._chat.mcp_token}/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                                                    "params": {"name": name, "arguments": args}}))
        out.append(json.loads(c.getresponse().read())["result"])
        c.close()

    threading.Thread(target=go, daemon=True).start()
    app.pump(lambda: out)
    return out[0]["isError"], out[0]["content"][0]


def test_the_button_opens_the_panel_on_the_chat_page_and_opens_it_again(addin):
    mod, app = addin
    pal = press(app)
    assert pal.url == f"http://127.0.0.1:{mod._chat.port}/{mod._chat.page_token}/" and pal.isVisible and pal.dockingState == "right"
    pal.isVisible = False                                   # Joe closed it: the same panel comes back
    assert press(app) is pal and pal.isVisible
    pal.deleteMe()                                          # Fusion deletes palettes on a workspace switch: a new one on the same chat
    assert press(app).url == pal.url


def test_the_add_in_reads_fusion_on_the_main_thread_only(addin):
    mod, app = addin
    press(app)
    err, r = ask_addin(mod, app, "fusion_document")
    doc = json.loads(r["text"])
    assert not err and doc["document"] == "Bench v3" and doc["unsaved_changes"] is True and doc["workspace"] == "Design"
    assert doc["timeline"] == {"features": 2, "unhealthy": [{"name": "Fillet1", "message": "edge lost"}]}
    assert doc["components"] == [{"name": "L4", "bodies": ["Body1"], "mesh_bodies": 0}]
    assert doc["selection"] == [{"type": "BRepFace", "body": "Body1", "area": "15.00 mm^2"}]
    err, r = ask_addin(mod, app, "fusion_parameters", filter="HJC")
    assert not err and r["text"].splitlines() == ["1 of 3 user parameters", "hjc_x = leg + 21 mm  [43.33 mm]  # fy: hip centre"]
    assert ask_addin(mod, app, "fusion_parameters", filter="my_")[1]["text"].splitlines()[1:] == ["my_gap = 3 mm  [3.00 mm]", "my_label = 'L4'"]
    err, r = ask_addin(mod, app, "fusion_view")
    assert not err and r["type"] == "image"
    assert Api.offences == []


def test_a_size_fusion_will_not_format_does_not_cost_the_reading(addin):
    mod, app = addin
    press(app)

    def refuse(value, unit, show):
        raise RuntimeError("bad unit")

    app.activeProduct.unitsManager.formatInternalValue = refuse
    err, r = ask_addin(mod, app, "fusion_document")
    assert not err and json.loads(r["text"])["selection"] == [{"type": "BRepFace", "body": "Body1"}]


def test_a_busy_or_empty_fusion_is_reported_not_waited_for(addin, monkeypatch):
    mod, app = addin
    press(app)
    app.activeDocument = None
    err, r = ask_addin(mod, app, "fusion_document")
    assert err and "no active document" in r["text"]
    monkeypatch.setattr(mod, "MAIN_S", 0.2)
    with pytest.raises(fc.Refused, match="busy"):
        mod._on_main(lambda: 1)                             # nobody runs the loop
    ran = []
    monkeypatch.setattr(mod, "MAIN_S", 0.0)
    with pytest.raises(fc.Refused):
        mod._on_main(lambda: ran.append(1))
    mod._drain()
    assert ran == []                                        # a call given up on never runs late


def test_stop_takes_everything_away(addin):
    mod, app = addin
    press(app)
    port = mod._chat.port
    mod.stop(None)
    ui = app.userInterface
    assert ui.palettes == [] and ui.commandDefinitions == [] and ui.allToolbarPanels[0].controls == []
    with pytest.raises(OSError):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        c.request("GET", "/")
        c.getresponse()


def test_the_add_in_cannot_change_a_document():
    """Static: it assigns only a panel's own attributes, calls no writing verb of the bridge, and imports only adsk, the standard library and two repo modules."""
    imports, assigned, called = set(), set(), set()
    for name in ("FreyjaClaude.py", "fcserver.py"):
        tree = ast.parse((ADDIN / name).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                imports.add(n.module.split(".")[0])
            elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
                called.add(n.func.attr)
            elif isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and name == "FreyjaClaude.py" and not (
                    isinstance(n.value, ast.Name) and n.value.id == "self"):
                assigned.add(n.attr)
    assert imports <= set(sys.stdlib_module_names) | {"adsk", "fcserver", "bridge"}
    assert assigned <= {"isVisible", "dockingState"}
    assert not called & {"set_expressions", "restore", "save_document", "save", "saveAs", "createByString", "export_stl", "export_step", "executeTextCommand"}
