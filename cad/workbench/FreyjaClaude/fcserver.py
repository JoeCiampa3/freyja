"""
The Freyja Claude add-in without Fusion: the chat, the claude process behind it, the tools it is given and the small web server the panel loads.
Standard library only, so it is tested offline (tests/test_cad_claude.py); FreyjaClaude.py does the Fusion calls.

One message is one run of `claude -p` in the clone, continued with --resume. Claude gets its own reading tools (Read, Grep, Glob) and the tools
below, which it reaches over MCP on this same server. Commands that write are on a fixed list and each run waits for Joe's press in the panel.

The server listens on 127.0.0.1 only. The panel and Claude Code each get their own random address, made at every start and never written down, and
Claude's cannot press the panel's buttons. No sign-in or key is read or stored here: claude uses the sign-in it already has on this computer.
"""
import base64
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socketserver import TCPServer

HERE = Path(__file__).resolve().parent
SERVER = "freyja_fusion"
ASK_S = 240                 # an unanswered card is a no; under Claude Code's 5-minute limit on a silent HTTP tool
READ_S = 600                # a reading command is stopped after this; a writing one is never cut off half way
OUTPUT_MAX = 20000          # characters of a command's output handed to Claude, the end kept
BODY_MAX = 1 << 20
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
INSTALL = ("Claude Code is not installed here: no claude on PATH or in ~/.local/bin. Install it in PowerShell with  irm https://claude.ai/install.ps1 | iex"
           "  then run  claude  once in a terminal to sign in.")
SIGN_IN = "To sign in, open a terminal, run  claude  and follow it; then send the message again."

# name: (arguments after `python tools/fy cad`, takes a part, what it writes or None)
FY_COMMANDS = {
    "status": (["status"], False, None),
    "validate": (["validate"], True, None),
    "drift": (["drift"], True, None),
    "workbench-check": (["workbench", "--check"], False, None),
    "push": (["push"], True, "Sets the part's inherited (in_) parameters in Fusion, and saves the document if it had no unsaved changes."),
    "pull": (["pull"], True, "Writes the part's sidecar, STL and envelope files in this clone. Nothing changes in Fusion."),
    "stamp": (["stamp"], True, "Marks the part's work item as done, in this clone's thread files."),
}
_NOTHING = {"type": "object", "properties": {}}
TOOLS = [
    {"name": "fusion_document", "inputSchema": _NOTHING,
     "description": "The active Fusion document: name, saved state, workspace, components and bodies, features with errors, and the current selection."},
    {"name": "fusion_parameters", "inputSchema": {"type": "object", "properties": {"filter": {"type": "string"}}},
     "description": "The active document's user parameters: name, expression, value with its unit, comment. `filter` keeps those whose name or comment contains it."},
    {"name": "fusion_view", "inputSchema": _NOTHING, "description": "A picture of the model as Joe sees it in Fusion now."},
    {"name": "fy_cad",
     "inputSchema": {"type": "object", "required": ["command"],
                     "properties": {"command": {"type": "string", "enum": list(FY_COMMANDS)}, "part": {"type": "string", "description": "a part id in cad/bindings"}}},
     "description": "Run `fy cad <command>` in the clone. status and workbench-check take no part, the others need one. push, pull and stamp write and wait "
                    "for Joe's press."},
]


class Refused(Exception):
    """The request is not carried out; the text says why, for Claude or for the panel."""


# ---- where things are --------------------------------------------------------------------------------------------------------------------

def find_claude():
    """The claude program as an argv prefix, looked up as the workbench's Claude tab does: PATH, then ~/.local/bin; None when neither has it."""
    name = "claude.exe" if os.name == "nt" else "claude"
    home = Path.home() / ".local" / "bin" / name
    found = shutil.which(name) or (str(home) if home.is_file() else None)
    return [found] if found else None


def python_for(repo):
    """The interpreter for tools/fy: the clone's .venv, else (in a worktree) the main clone's, else python on PATH. Never Fusion's own."""
    repo = Path(repo)
    roots, git = [repo], repo / ".git"
    if git.is_file():                       # a worktree: "gitdir: <main clone>/.git/worktrees/<name>"
        roots.append((repo / git.read_text(encoding="utf-8").partition(":")[2].strip()).resolve().parents[2])
    for r in roots:
        p = r / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if p.is_file():
            return str(p)
    return shutil.which("python") or shutil.which("python3")


def child_env(**extra):
    """The environment of a child process: without the variables Fusion sets for its own Python, and without API keys, so that a chat always uses the
    Claude sign-in on this computer and never bills a key by accident."""
    drop = {"PYTHONHOME", "PYTHONPATH", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"}
    env = {k: v for k, v in os.environ.items() if k.upper() not in drop}
    env["NO_PROXY"] = ",".join(x for x in (env.get("NO_PROXY") or env.get("no_proxy"), "127.0.0.1") if x)
    env["no_proxy"] = env["NO_PROXY"]
    return {**env, **extra}


# ---- the chat ----------------------------------------------------------------------------------------------------------------------------

class Chat:
    """What the panel shows (`items`), the claude run behind it, and the server. `read(name, args)` reads Fusion: text, or (mime type, bytes)."""

    def __init__(self, repo, read, claude=None, python=None):
        self.repo, self.read = Path(repo), read
        self.claude, self.python = claude or find_claude(), python or python_for(repo)
        self.page_token, self.mcp_token = secrets.token_urlsafe(24), secrets.token_urlsafe(24)
        self.cond = threading.Condition()   # guards everything below
        self.items, self.rev, self.chat_no, self.model = [], 0, 0, None
        self.running = self.stopping = False
        self.session, self.known, self.proc, self.live = str(uuid.uuid4()), False, None, None
        self.httpd = self.port = None

    # -- items: each change moves `rev` on, so the panel asks for what is newer than what it has, and a reloaded panel for everything

    def _touch(self, item=None, **change):
        with self.cond:
            self.rev += 1
            if item is not None:
                item.update(change, rev=self.rev)
            self.cond.notify_all()

    def _add(self, kind, text, **more):
        with self.cond:
            item = {"id": self.rev + 1, "kind": kind, "text": text, **more}
            self.items.append(item)
            self._touch(item)
            return item

    def state(self, since, wait=0.0):
        with self.cond:
            self.cond.wait_for(lambda: self.rev > since, wait)
            return {"rev": self.rev, "chat": self.chat_no, "running": self.running, "model": self.model, "repo": self.repo.name,
                    "items": [dict(i) for i in self.items if i["rev"] > since]}

    # -- what the panel can do

    def send(self, text):
        text = (text or "").strip()
        with self.cond:
            if not text:
                raise Refused("the message is empty")
            if self.running:
                raise Refused("Claude is still answering")
            self.running, self.stopping = True, False
            self._add("user", text)
        threading.Thread(target=self._run, args=(text,), daemon=True).start()

    def stop(self):
        with self.cond:
            if self.running:
                self.stopping = True
                if self.proc:
                    self.proc.kill()
                self._close_cards()

    def _close_cards(self):
        """No card outlives the run that raised it: a late press must not start anything."""
        for item in self.items:
            if item["kind"] == "ask" and item["state"] == "open":
                item.update(state="expired", rev=self.rev + 1)
        self._touch()

    def new(self):
        with self.cond:
            if self.running:
                raise Refused("Claude is still answering; press Stop first")
            self.session, self.known, self.items = str(uuid.uuid4()), False, []
            self.chat_no += 1
            self._touch()

    def answer(self, item_id, allow):
        with self.cond:
            item = next((i for i in self.items if i["kind"] == "ask" and i["id"] == item_id and i["state"] == "open"), None)
            if item is None:
                raise Refused("that question is closed")
            self._touch(item, state="allowed" if allow is True else "refused")

    # -- one message, one run of claude

    def command(self):
        config = {"mcpServers": {SERVER: {"type": "http", "url": "${FREYJA_FUSION_MCP_URL}", "timeout": 3600000}}}
        return [*self.claude, "-p", "--restricted", "--tools", "Read,Grep,Glob", "--strict-mcp-config", "--mcp-config", json.dumps(config),
                "--allowedTools", ",".join(f"mcp__{SERVER}__{t['name']}" for t in TOOLS), "--append-system-prompt-file", str(HERE / "prompt.md"),
                "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--resume" if self.known else "--session-id", self.session]

    def _run(self, text):
        try:
            self._claude(text)
        except Exception as e:
            self._add("error", f"{type(e).__name__}: {e}")
        finally:
            with self.cond:
                if self.stopping:
                    self._add("note", "Stopped.")
                self.running, self.proc, self.live = False, None, None
                if not self.known:          # it ended before claude said it has the chat: the id may be half used, so it is not offered again
                    self.session = str(uuid.uuid4())
                self._close_cards()

    def _claude(self, text):
        if not self.claude:
            self._add("error", INSTALL)
            return
        try:
            context = self.read("fusion_context", {})
        except Exception as e:
            context = f"not read: {e}"
        env = child_env(FREYJA_FUSION_MCP_URL=f"http://127.0.0.1:{self.port}/{self.mcp_token}/mcp", CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS="0")
        with tempfile.TemporaryFile() as err:
            with self.cond:
                if self.stopping:
                    return
                self.proc = proc = subprocess.Popen(self.command(), cwd=self.repo, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err,
                                                    creationflags=NO_WINDOW)
            try:
                proc.stdin.write(f"<fusion>\n{context}\n</fusion>\n\n{text}".encode("utf-8"))
                proc.stdin.close()
            except OSError:
                pass                        # it ended before reading; its error output says why
            failed = False
            for line in proc.stdout:
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                failed = self._event(event) or failed
            code = proc.wait()
            err.seek(0)
            said = err.read().decode("utf-8", "replace").strip()[-2000:]
        if "No conversation found" in said:
            with self.cond:
                self.session, self.known = str(uuid.uuid4()), False
            said = "Claude no longer has this chat. Send the message again to start a new one."
        if code and not failed and not self.stopping:
            self._add("error", said or f"claude ended with exit code {code}")

    def _event(self, e):
        """Show one line of claude's stream; True when it reported a failure."""
        kind = e.get("type")
        if kind == "system" and e.get("subtype") == "init":
            with self.cond:
                self.known, self.model = True, e.get("model")
                self._touch()
            status = {s.get("name"): s.get("status") for s in e.get("mcp_servers", [])}.get(SERVER, "missing")
            if status not in ("connected", "pending"):
                self._add("error", f"Claude could not reach the Fusion tools ({status}); it can still read the repo.")
        elif kind == "stream_event":
            ev = e.get("event", {})
            if ev.get("type") == "content_block_start" and ev.get("content_block", {}).get("type") == "text":
                self.live = self._add("claude", "")
            elif ev.get("type") == "content_block_delta" and ev.get("delta", {}).get("type") == "text_delta" and self.live:
                self._touch(self.live, text=self.live["text"] + ev["delta"]["text"])
        elif kind == "assistant":
            for block in e.get("message", {}).get("content", []):
                if block.get("type") == "text" and not e.get("error"):
                    if self.live:
                        self._touch(self.live, text=block["text"])
                    else:
                        self._add("claude", block["text"])
                    self.live = None
                elif block.get("type") == "tool_use":
                    name = block["name"].replace(f"mcp__{SERVER}__", "")
                    self._add("tool", " ".join([name, *(str(v) for v in (block.get("input") or {}).values())])[:200])
        elif kind == "result" and e.get("is_error"):
            text = str(e.get("result") or e.get("subtype"))
            if any(w in text.lower() for w in ("log in", "logged in", "login", "signed in", "authenticat")):
                text += "\n" + SIGN_IN
            self._add("error", text)
            return True
        return False

    # -- the tools

    def call(self, name, args):
        """One tool call: MCP content. Raises Refused for anything not on the lists above."""
        if name == "fy_cad":
            return [{"type": "text", "text": self._fy(args)}]
        if name not in {t["name"] for t in TOOLS}:
            raise Refused(f"no tool {name!r}")
        got = self.read(name, args)
        if isinstance(got, tuple):
            return [{"type": "image", "mimeType": got[0], "data": base64.b64encode(got[1]).decode("ascii")}]
        return [{"type": "text", "text": got}]

    def _fy(self, args):
        command, part = args.get("command"), args.get("part")
        if command not in FY_COMMANDS:
            raise Refused(f"no command {command!r}; one of {', '.join(FY_COMMANDS)}")
        argv, takes_part, writes = FY_COMMANDS[command]
        parts = sorted(p.stem for p in (self.repo / "cad" / "bindings").glob("*.yaml"))
        if takes_part and part not in parts:
            raise Refused(f"{command} needs a part, one of {', '.join(parts)}; got {part!r}")
        if not takes_part and part:
            raise Refused(f"{command} takes no part")
        if not self.python:
            raise Refused("no Python found: no .venv in the clone and no python on PATH")
        argv = [*argv, part] if takes_part else argv
        if writes:
            self._ask("fy cad " + " ".join(argv), writes)
        r = subprocess.run([self.python, str(self.repo / "tools" / "fy"), "cad", *argv], cwd=self.repo, env=child_env(PYTHONUTF8="1"),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=None if writes else READ_S,
                           creationflags=NO_WINDOW)
        return f"exit {r.returncode}\n" + r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")[-OUTPUT_MAX:]

    def _ask(self, line, writes):
        """Put the command on a card and wait. Returns only on Joe's Allow; no answer, Stop and Refuse all raise."""
        with self.cond:
            if not self.running or self.stopping:
                raise Refused("no message is being answered, so nobody can approve this")
            item = self._add("ask", line, detail=writes, state="open")
            self.cond.wait_for(lambda: item["state"] != "open", ASK_S)
            if item["state"] == "open":
                self._touch(item, state="expired")
            if item["state"] != "allowed":
                raise Refused(f"Joe refused `{line}`" if item["state"] == "refused" else f"Joe did not answer, so `{line}` did not run")

    def rpc(self, msg):
        """One MCP message: the reply, or None for a notification."""
        if not isinstance(msg, dict) or "id" not in msg:
            return None
        method, params, out = msg.get("method"), msg.get("params") or {}, {"jsonrpc": "2.0", "id": msg["id"]}
        if method == "initialize":
            return {**out, "result": {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                                      "serverInfo": {"name": SERVER, "version": "1"}}}
        if method == "ping":
            return {**out, "result": {}}
        if method == "tools/list":
            return {**out, "result": {"tools": TOOLS}}
        if method == "tools/call":
            try:
                return {**out, "result": {"content": self.call(params.get("name"), params.get("arguments") or {}), "isError": False}}
            except Exception as e:
                text = str(e) if isinstance(e, Refused) else f"{type(e).__name__}: {e}"
                return {**out, "result": {"content": [{"type": "text", "text": text}], "isError": True}}
        return {**out, "error": {"code": -32601, "message": f"no method {method!r}"}}

    # -- the server

    def start(self):
        self.httpd = _Server(("127.0.0.1", 0), _handler(self))
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, args=(0.05,), daemon=True).start()
        return f"http://127.0.0.1:{self.port}/{self.page_token}/"

    def close(self):
        self.stop()
        if self.httpd:
            self.httpd.shutdown()
            self.httpd.server_close()
            self.httpd = None


class _Server(ThreadingHTTPServer):
    allow_reuse_address = False             # on Windows, True would let another program take the port over

    def server_bind(self):                  # HTTPServer's own also looks the host's name up, which can hold Fusion's main thread for seconds on Windows
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], OSError):      # a panel that went away mid-reply is normal
            super().handle_error(request, client_address)


def _handler(chat):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _reply(self, status, body=b"", mime="application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode("utf-8")
            self.send_response(status)
            for k, v in (("Content-Type", mime), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("Referrer-Policy", "no-referrer"),
                         ("X-Content-Type-Options", "nosniff"),
                         ("Content-Security-Policy", "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; connect-src 'self'")):
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _allowed(self):
            here = f"127.0.0.1:{chat.port}"
            return self.headers.get("Host") == here and self.headers.get("Origin") in (None, f"http://{here}")

        def do_GET(self):
            path, _, query = self.path.partition("?")
            q = dict(x.partition("=")[::2] for x in query.split("&"))
            if not self._allowed():
                self._reply(403)
            elif path == f"/{chat.page_token}/":
                self._reply(200, (HERE / "palette.html").read_bytes(), "text/html; charset=utf-8")
            elif path == f"/{chat.page_token}/state":
                self._reply(200, chat.state(int(q.get("since") or 0), min(float(q.get("wait") or 0), 30)))
            else:
                self._reply(404)

        def do_POST(self):
            size = int(self.headers.get("Content-Length") or 0)
            if size > BODY_MAX:
                self.close_connection = True
                return self._reply(413)
            data = self.rfile.read(size)
            if not self._allowed():
                return self._reply(403)
            token, _, verb = self.path[1:].partition("/")
            if (token, verb) not in {(chat.mcp_token, "mcp"), *((chat.page_token, v) for v in ("send", "stop", "new", "answer"))}:
                return self._reply(404)
            try:
                body = json.loads(data or b"{}")
            except ValueError:
                return self._reply(400)
            if verb == "mcp":
                reply = chat.rpc(body)
                return self._reply(202) if reply is None else self._reply(200, reply)
            try:
                if verb == "send":
                    chat.send(body.get("text"))
                elif verb == "answer":
                    chat.answer(body.get("id"), body.get("allow"))
                else:
                    getattr(chat, verb)()
            except Refused as e:
                return self._reply(409, {"error": str(e)})
            return self._reply(200, {})

    return Handler
