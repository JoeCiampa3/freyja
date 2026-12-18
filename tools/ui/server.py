"""
The local app over the repo (docs/briefs/architecture/thread-viewer-brief1.md, T1). One server, one port, one process: `App` composes the
roadmap viewer's App (tools/roadmap/server.py) unchanged and adds the repo's own routes. Standard library only, as the roadmap server; the
http.server shell, the bind address (127.0.0.1) and the request gate (Host and Origin checks, the token on every POST, the
Content-Security-Policy and security headers) are the roadmap server's, reused.

    GET  /                  the app's page (tools/ui/static/index.html) with this launch's token in a <meta> tag
    GET  /static/<file>     a whitelisted file directly inside tools/ui/static/
    GET  /static/fonts/<f>  a vendored font (woff2) or its licence directly inside tools/ui/static/fonts/ (T9b; static/VENDORED.md)
    GET  /vendor/<file>     d3.min.js and marked.min.js from tools/roadmap/viewer/, three.min.js from tools/landmark-picker/vendor/, xterm.js,
                            addon-fit.js, xterm.css, mujoco.js and mujoco.wasm from tools/workbench/vendor/ (their one home each)
    GET  /roadmap/...       the roadmap viewer's page and files, served by the roadmap App with the prefix stripped
    GET  /api/ui/...        the repo routes (index, file, history, commits, status, address, search, home, peek, events)
    GET  /api/ui/agents...  the Agents tab (agent team brief 2, T8; agentsview.py): the goal and audit branches (/api/ui/agents), one goal
                            (/goal?id=), a file at a goal or audit branch (/show?ref=&path=), from remote-tracking refs as they are; no fetch
    GET  /api/ui/harmonia   the Harmonia tab (body plans brief 1; harmoniaview.py): the committed bodyplan/derived/level0.json and whether it
                            is stale against the inputs now; builds nothing
    POST /api/ui/open       ask the editor to open a tracked file (token required); the path comes from the index, never the request
    GET  /api/ui/actions    the actions (workbench brief 1, T3; actions.py): the fixed list, the sets their arguments come from, the runs
    POST /api/ui/action     {name, arg?, confirmed?, body?}: start one (token and Origin required); 403 outside the list, 400 for an
                            argument outside its set or a body its schema refuses (T10), 409 while one of its group runs
    GET  /api/ui/action/<id>/events   its output as it comes (SSE: start, line, dropped, exit)
    POST /api/ui/action/<id>/stop     end it and every process under it (token and Origin required)
    GET  /api/ui/cad/parts  the CAD pane (workbench brief 1, T9; cadview.py): every tracked binding in cad/bindings/ with its sidecar as is
    GET  /pickers/landmark/ the landmark picker, tools/landmark-picker/index.html as it is, with its own policy (T10; pickers.picker_csp),
                            and the vendored three.min.js it loads from vendor/
    GET  /api/ui/pickers/...  the Pickers pane (T10; pickers.py): body (the tracked body OBJ and Joe's landmarks), inspect (the bundles in
                            data/envelope/cache/inspect/, gitignored, and whether each is older than the committed ledgers), inspect/file?bundle=&name=
    GET  /api/ui/sim/...    the sim pane (workbench brief 1, T8; simview.py): runs, run?id=, model, skin (body mesh brief 1), frames?id=&hz= (float64 poses at
                            display rate), trace?id=&ch=&bins= (each bin's minimum and maximum), value?id=&k=&ch= (the recorded value);
                            reads sim/runs/*/raw.npz, gitignored, read-only; records (T11: the tracked DIGEST.md, ENVELOPE.md, GAIT*.md paths)
    GET  /api/ui/spine/...  the Spine pane (spine-model brief 1, T5; spineview.py): model (spine_model.json, spine_skin.json, spine_diff.json and
                            the workbench body mesh, tracked), bones (the fitted bone meshes, read-only from the gitignored
                            cad/workbench/mesh/ribcage/ and cad/workbench/mesh/skeleton/), solver.js (round 3's JS solver, verbatim, wrapped)
    POST /api/thread/impact T12: {address?, edits?} as `fy thread impact --json`, one at a time (429), within 30 s (504); writes nothing
    GET  /api/thread/...    the thread (T8): graph, status, record/<id>, why/<work id>, scene (T9a: what the graph page lays out and
                            lights by beyond those), lineage?path= (T13); each says whether the generated thread is behind
    *    /api/...           every other API route passes through to the roadmap App unchanged (state, node, events, open, pins, pin, unpin)

It writes nothing to the repo itself. The writes a route can cause are the roadmap's own pins file, through the roadmap's routes, and what
the `fy` commands of actions.py's list write, each as its row says.
"""
from __future__ import annotations

import hmac
import json
import os
import secrets
import sys
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from roadmap import editor
from roadmap import server as rmserver

from . import actions, agentsview, body, cadview, harmoniaview, home, library, peek, pickers, repo, search, simview, spineview, testsview, threadview, trunkview, views

HOST = rmserver.HOST
DEFAULT_PORT = rmserver.DEFAULT_PORT
STATIC_DIR = Path(__file__).resolve().parent / "static"
REPO_TOOLS = Path(__file__).resolve().parents[1]
VENDOR = {  # name -> its one home; tools/ui/static/VENDORED.md records versions, licences and hashes (xterm's: tools/workbench/vendor/VENDORED.md)
    "d3.min.js": REPO_TOOLS / "roadmap" / "viewer" / "d3.min.js",
    "marked.min.js": REPO_TOOLS / "roadmap" / "viewer" / "marked.min.js",
    "three.min.js": REPO_TOOLS / "landmark-picker" / "vendor" / "three.min.js",
    # the Claude tab's terminal (workbench brief 1, T5), loaded by static/claude.js in the workbench's window only
    "xterm.js": REPO_TOOLS / "workbench" / "vendor" / "xterm.js",
    "addon-fit.js": REPO_TOOLS / "workbench" / "vendor" / "addon-fit.js",
    "xterm.css": REPO_TOOLS / "workbench" / "vendor" / "xterm.css",
    # MuJoCo's WebAssembly build (T6), imported only by static/posing-worker.js
    "mujoco.js": REPO_TOOLS / "workbench" / "vendor" / "mujoco.js",
    "mujoco.wasm": REPO_TOOLS / "workbench" / "vendor" / "mujoco.wasm",
}
TOKEN_PLACEHOLDER = b"__FREYJA_TOKEN__"
TOKEN_HEADER = rmserver.TOKEN_HEADER
MIME = {**rmserver.MIME, ".wasm": "application/wasm"}  # .wasm: mujoco.wasm, from /vendor/ (workbench brief 1, T6)
# Workbench brief 1, T6 (Joe's choice after the spike, memo 126b): MuJoCo's WebAssembly build makes its bindings with the Function
# constructor, so it runs in a module worker, and that worker's script alone is served with a script-src that adds 'wasm-unsafe-eval' and
# 'unsafe-eval'. A worker runs under the policy of its own script's response, so what it imports (mujoco.js) runs under it too; the page and
# every other response keep the app's CSP. tests/test_workbench.py checks both.
WORKERS = {"posing-worker.js"}
WORKER_CSP = rmserver.CSP.replace("script-src 'self';", "script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval';")
STATIC_NAME = rmserver.STATIC_NAME
BODY_MAX = 64 * 1024  # bytes: the largest POST body read (the impact request's edits)
IMPACT_TIMEOUT_S = 30.0  # T12: an impact request past this answers 504
FONT_MIME = {".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}  # static/fonts/: the vendored fonts and their licences (VENDORED.md)
Response = rmserver.Response
_json = rmserver._json
_error = rmserver._error
OWN_API = ("/api/ui/", "/api/thread/", "/api/library/", "/api/body")
POLL_SECONDS = 2.0  # the change poll's interval (G-A11: at most 50 ms of work per cycle on the real repo)


def _one_q(query, key) -> str:
    """A query parameter given once, else "" (the route then answers 400)."""
    vals = query.get(key) or []
    return vals[0] if len(vals) == 1 else ""


class App:
    def __init__(self, root, port=DEFAULT_PORT, token=None, opener=None, static_dir=None, roadmap_viewer_dir=None):
        self.root = Path(root)
        self.token = token or secrets.token_urlsafe(24)
        self.opener = opener if opener is not None else editor.open_file
        self.static_dir = Path(static_dir or STATIC_DIR)
        self.roadmap = rmserver.App(self.root, port=port, token=self.token, opener=self.opener, viewer_dir=roadmap_viewer_dir)
        self._port = port
        self.routes = {}  # "/api/ui/<name>" -> (method, handler(query, headers)); filled by the modules of later tasks
        self._register()

    @property
    def port(self):
        return self._port

    @port.setter
    def port(self, value):  # make_server sets the bound port; the roadmap App's gate must agree on it
        self._port = value
        self.roadmap.port = value

    def _register(self):
        self.index = repo.RepoIndex(self.root)
        self.thread = threadview.ThreadCache(self.root, lambda: self.repo().version)
        self.peeks = peek.Peeks(self)
        self.search = search.SearchIndex(self)
        self.routes.update({
            "/api/ui/search": ("GET", self._search), "/api/ui/home": ("GET", lambda q, h: _json(200, home.digest(self))),
            "/api/ui/index": ("GET", self._index), "/api/ui/file": ("GET", self._read), "/api/ui/history": ("GET", self._history),
            "/api/ui/commits": ("GET", self._commits), "/api/ui/status": ("GET", self._status), "/api/ui/open": ("POST", self._open),
            "/api/ui/events": ("GET", self._events), "/api/ui/address": ("GET", self._address), "/api/ui/peek": ("GET", self._peek),
            "/api/thread/graph": ("GET", self._thread(lambda: _json(200, threadview.graph_doc(self.thread)))),
            "/api/thread/status": ("GET", self._thread(lambda: _json(200, threadview.status_doc(self.thread)))),
            "/api/thread/scene": ("GET", self._thread(lambda: _json(200, threadview.scene_doc(self.thread)))),
            "/api/thread/lineage": ("GET", self._lineage),
            "/api/library/decisions": ("GET", lambda q, h: _json(200, library.decisions_doc(self))),
            "/api/library/memos": ("GET", lambda q, h: _json(200, library.memos_doc(self))),
            "/api/library/briefs": ("GET", lambda q, h: _json(200, library.briefs_doc(self))),
            "/api/library/schemas": ("GET", lambda q, h: _json(200, library.schemas_doc(self))),
            "/api/library/schema": ("GET", self._schema),
            "/api/library/checks": ("GET", lambda q, h: _json(200, library.checks_doc(self))),
            "/api/library/catalog": ("GET", lambda q, h: _json(200, library.catalog_doc(self))),
            "/api/library/requirements": ("GET", lambda q, h: _json(200, library.requirements_doc(self))),
            "/api/body": ("GET", lambda q, h: _json(200, body.body_doc(self))),
            "/api/ui/tools/trunk-joints": ("GET", lambda q, h: _json(*trunkview.trunk_joints_doc(self))),  # the Tools menu (record 0040, proposed)
            # the Agents tab (agent team brief 2, T8): goal and audit branches as this clone's remote-tracking refs have them; no fetch
            "/api/ui/agents": ("GET", lambda q, h: _json(200, agentsview.list_doc(self.root))),
            "/api/ui/agents/goal": ("GET", lambda q, h: _json(*agentsview.goal_doc(self.root, _one_q(q, "id")))),
            "/api/ui/agents/show": ("GET", lambda q, h: _json(*agentsview.show_doc(self.root, _one_q(q, "ref"), _one_q(q, "path")))),
            # the Harmonia tab (body plans brief 1): the committed level0.json and whether it is stale; builds nothing
            "/api/ui/harmonia": ("GET", lambda q, h: _json(*harmoniaview.board_doc(self.root))),
            # the actions (workbench brief 1, T3): the list, the sets of their arguments, this server's runs
            "/api/ui/actions": ("GET", lambda q, h: _json(200, self.actions.list_doc())),
            # the CAD pane (T9; cadview.py): the tracked bindings and their sidecars
            "/api/ui/cad/parts": ("GET", lambda q, h: _json(200, cadview.parts_doc(self.root, self.repo().paths))),
            # the Pickers pane (T10; pickers.py): the body and Joe's landmarks, tracked; the inspect bundles in the cache, read-only
            "/api/ui/pickers/body": ("GET", self._pickers(lambda q: _json(200, pickers.body_doc(self.root, self.repo().paths)))),
            "/api/ui/pickers/inspect": ("GET", self._pickers(lambda q: _json(200, pickers.inspect_doc(self.root, self.repo().paths)))),
            "/api/ui/pickers/inspect/file": ("GET", self._pickers(lambda q: self._file_bytes(pickers.inspect_file(self.root, _one_q(q, "bundle"), _one_q(q, "name"))))),
            # the sim pane (workbench brief 1, T8; simview.py): runs, one run, the model, poses at display rate, traces, the cursor's values
            "/api/ui/sim/runs": ("GET", self._sim(lambda q: self.sim.runs_doc())),
            "/api/ui/tests": ("GET", lambda q, h: _json(200, testsview.tests_doc(self.root))),  # T11: the Tools menu's Tests page; .fy-cache/, read-only
            "/api/ui/sim/records": ("GET", lambda q, h: _json(200, simview.records_doc(self.repo().paths))),  # T11: the tracked digest, envelope, gait records
            "/api/ui/sim/run": ("GET", self._sim(lambda q: self.sim.run_doc(q))),
            "/api/ui/sim/model": ("GET", self._sim(lambda q: self.sim.model_doc())),
            "/api/ui/sim/skin": ("GET", self._sim(lambda q: self.sim.skin_doc())),  # body mesh brief 1, T4
            "/api/ui/sim/frames": ("GET", self._sim(lambda q: self.sim.frames(q))),
            "/api/ui/sim/trace": ("GET", self._sim(lambda q: self.sim.trace(q))),
            "/api/ui/sim/value": ("GET", self._sim(lambda q: self.sim.value(q))),
            # the Spine pane (spine-model brief 1, T5; spineview.py): the model, skin and pose table; the gitignored bones; round 3's solver
            "/api/ui/spine/model": ("GET", self._spine(lambda q: self.spine.model_doc())),
            "/api/ui/spine/bones": ("GET", self._spine(lambda q: self.spine.bones_doc())),
            "/api/ui/spine/solver.js": ("GET", self._spine(lambda q: self.spine.solver_js())),
        })
        self.sim = simview.Sim(self.root)
        self.spine = spineview.Spine(self.root)
        self.actions = actions.Actions(self.root, lambda: self.repo().paths)
        self._impact_lock = threading.Lock()  # T12: one impact request at a time
        self.impact_timeout_s = IMPACT_TIMEOUT_S
        self.prefix_routes = {  # "/api/thread/<name>/<one id>": the rest of the path is one percent-encoded id, matched exactly
            "/api/thread/record/": ("GET", self._record),
            "/api/thread/why/": ("GET", self._why),
            "/api/library/decision/": ("GET", self._one(library.decision_doc, "decision")),
            "/api/library/memo/": ("GET", self._one(library.memo_doc, "memo")),
        }

    def _schema(self, query, h) -> Response:
        """T15: GET /api/library/schema?id=<schema id> (an id carries a slash, so it is a query, not a path segment)."""
        vals = query.get("id") or []
        d = library.schema_doc(self, vals[0]) if len(vals) == 1 else None
        return _json(200, d) if d is not None else _error(404, f"no schema {vals[0] if vals else ''!r}")

    def _one(self, fn, what):
        def handler(id):
            d = fn(self, id)
            return _json(200, d) if d is not None else _error(404, f"no {what} {id!r}")
        return handler

    # ---- T8: the thread API
    def _thread(self, fn):
        def handler(query=None, h=None):
            if not self.thread.has_thread():
                return _error(404, "this root has no thread/ directory")
            return fn()
        return handler

    def _record(self, id) -> Response:
        if not self.thread.has_thread():
            return _error(404, "this root has no thread/ directory")
        d = threadview.record_doc(self.thread, id)
        return _json(200, d) if d is not None else _error(404, f"no record {id!r}")

    def _why(self, id) -> Response:
        if not self.thread.has_thread():
            return _error(404, "this root has no thread/ directory")
        return _json(*threadview.why_doc(self.thread, id))

    # ---- T3: addresses and peeks
    def _address(self, query, h) -> Response:
        vals = query.get("a") or []
        if len(vals) != 1:
            return _error(400, "give one address: ?a=<source>#<JSON pointer>")
        if not self.thread.has_thread():
            return _json(200, {"address": vals[0], "resolves": False, "reason": "this root has no thread/ directory, so no address resolves"})
        return _json(200, threadview.resolve(self.thread.get(), vals[0]))

    # ---- T6: search
    def _search(self, query, h) -> Response:
        one = lambda k: (query.get(k) or [""])[0]
        group = one("group") or None
        if group is not None and group not in search.GROUPS:
            return _error(400, "group is one of " + ", ".join(search.GROUPS))
        return _json(200, self.search.get().query(one("q"), group=group, top=one("dir") or None))

    def _peek(self, query, h) -> Response:
        vals = query.get("id") or []
        if len(vals) != 1:
            return _error(400, "give one id: ?id=<id, path or address>")
        return _json(200, self.peeks.peek(vals[0]))

    # ---- T2: the repo index, the reader, history, commits, status, open, events
    def repo(self) -> repo.RepoIndex:
        self.index.refresh()
        return self.index

    def _entry(self, query):
        vals = query.get("path") or []
        return self.repo().lookup(vals[0]) if len(vals) == 1 else None

    def _index(self, query, h) -> Response:
        return _json(200, {**self.repo().index_doc(), "ids": self.peeks.known()})

    def _read(self, query, h) -> Response:
        e = self._entry(query)
        if e is None:
            return _error(404, "not found: not a tracked file this app serves")
        raw = query.get("raw") == ["1"]
        suffix = os.path.splitext(e.path)[1].lower()
        if raw and suffix not in repo.RAW_TYPES:
            return _error(404, "not found: raw bytes are served for images and meshes only")
        status, doc, data = self.index.read(e)
        if status != 200:
            return _json(status, doc)
        if raw:
            return Response(200, {"Content-Type": repo.RAW_TYPES[suffix], "Cache-Control": "no-store"}, data)
        doc.update(views.extras(e.path, doc, data, self.thread.get if self.thread.has_thread() else None))
        if self.thread.has_thread():
            wo = threadview.work_of_output(self.thread.get(), e.path)  # T11: a work item's output shows its work status
            if wo:
                doc["work_output"] = wo
        doc["mentions"] = self.index.mentions(e.path)
        return _json(200, doc)

    def _history(self, query, h) -> Response:
        e = self._entry(query)
        if e is None:
            return _error(404, "not found: not a tracked file this app serves")
        return _json(200, {"path": e.path, "commits": self.index.history(e)})

    def _commits(self, query, h) -> Response:
        raw = (query.get("n") or ["15"])[0]
        if not raw.isdigit() or not 1 <= int(raw) <= 100:
            return _error(400, "n is a whole number from 1 to 100")
        idx = self.repo()
        return _json(200, {"commits": idx.commits(int(raw)) if idx.is_git else []})

    def _status(self, query, h) -> Response:
        return _json(200, self.repo().status_doc())

    def _open(self, query, h) -> Response:
        e = self._entry(query)
        if e is None:
            return _error(404, "not found: not a tracked file this app serves")
        path = self.root / e.path  # the index's own string, never the request's
        try:
            self.opener(path)
        except Exception as ex:  # noqa: BLE001
            return _error(500, f"could not open the editor: {ex}")
        return _json(200, {"opened": e.path})

    def _events(self, query, h) -> Response:
        return Response(200, {"Content-Type": "text/event-stream", "Cache-Control": "no-store"}, stream=self.event_stream())

    def event_stream(self, interval=POLL_SECONDS, heartbeat_s=rmserver.HEARTBEAT_SECONDS, max_seconds=None, should_stop=None):
        """SSE: `repo-changed` when HEAD, the git index or a tracked file changed; `thread-changed` when a generated thread output changed."""
        idx = self.repo()
        seen, thread = idx.version, idx.thread_outputs_sig()
        yield b"retry: 3000\n\n"
        start = last = time.monotonic()
        while not (should_stop and should_stop()) and (max_seconds is None or time.monotonic() - start < max_seconds):
            time.sleep(interval)
            if should_stop and should_stop():
                return
            idx.refresh()
            if idx.version != seen:
                seen, last = idx.version, time.monotonic()
                yield b"event: repo-changed\ndata: " + json.dumps({"version": seen, "head": idx.head}).encode("ascii") + b"\n\n"
                t = idx.thread_outputs_sig()
                if t != thread:
                    thread = t
                    yield b"event: thread-changed\ndata: {}\n\n"
            elif time.monotonic() - last >= heartbeat_s:
                last = time.monotonic()
                yield b": ping\n\n"

    # ---- request gate and routing
    def handle(self, method, target, headers, body=b"") -> Response:
        h = {str(k).lower(): v for k, v in dict(headers).items()}
        try:
            if not self.roadmap._origin_ok(h):
                r = _error(403, "forbidden: this server answers only requests addressed to it")
            else:
                r = self._route(method, target, h, body or b"")
        except Exception as e:  # noqa: BLE001 - a failure is an answer, never a dropped connection
            r = _error(500, f"{e.__class__.__name__}: {e}")
        r.headers = {**rmserver.SECURITY_HEADERS, **r.headers}
        return r

    def _route(self, method, target, h, body=b"") -> Response:
        parts = urlsplit(target)
        path = parts.path
        if path == "/api/thread/impact":
            if method != "POST":
                return _error(405, "method not allowed")
            if not hmac.compare_digest(h.get(TOKEN_HEADER, "").encode("utf-8"), self.token.encode("utf-8")):
                return _error(403, "forbidden: missing or wrong token")
            return self._thread(lambda: self._impact(body))()
        if path == "/api/ui/action" or path.startswith("/api/ui/action/"):
            return self._action(method, path[len("/api/ui/action"):], h, body)
        if path.startswith(OWN_API):
            return self._own_api(method, path, parse_qs(parts.query, keep_blank_values=True), h)
        if path.startswith("/api/"):
            return self.roadmap.handle(method, target, h)
        if path == "/roadmap":
            return Response(301, {"Location": "/roadmap/", "Cache-Control": "no-store"}, b"")
        if path.startswith("/roadmap/"):
            rest = path[len("/roadmap"):]
            return self.roadmap.handle(method, rest + (f"?{parts.query}" if parts.query else ""), h)
        if method != "GET":
            return _error(405, "method not allowed")
        if path in ("/", "/index.html"):
            return self._file(self.static_dir / "index.html", ".html", token=True)
        if path.startswith("/static/fonts/"):
            return self._font(path[len("/static/fonts/"):])
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path.startswith("/vendor/"):
            p = VENDOR.get(path[len("/vendor/"):])
            return self._file(p, p.suffix) if p else _error(404, "not found")
        if path == "/pickers/landmark":
            return Response(301, {"Location": "/pickers/landmark/", "Cache-Control": "no-store"}, b"")
        if path.startswith("/pickers/landmark/"):
            return self._picker(path[len("/pickers/landmark/"):])
        return _error(404, "not found")

    def _own_api(self, method, path, query, h) -> Response:
        route = self.routes.get(path)
        if route is None:
            prefix = next((p for p in self.prefix_routes if path.startswith(p)), None)
            rest = unquote(path[len(prefix):]) if prefix else ""
            if not rest or "/" in rest or "\\" in rest:
                return _error(404, "no such endpoint")
            allowed, by_id = self.prefix_routes[prefix]
            if method != allowed:
                return _error(405, "method not allowed")
            return by_id(rest)
        allowed, fn = route
        if method != allowed:
            return _error(405, "method not allowed")
        if method == "POST" and not hmac.compare_digest(h.get(TOKEN_HEADER, "").encode("utf-8"), self.token.encode("utf-8")):
            return _error(403, "forbidden: missing or wrong token")
        return fn(query, h)

    def _posted_here(self, h) -> bool:
        """A POST that starts or stops a process carries this launch's token and an Origin naming this server (a missing Origin, which
        handle() admits for reads, is refused here)."""
        return (hmac.compare_digest(h.get(TOKEN_HEADER, "").encode("utf-8"), self.token.encode("utf-8"))
                and h.get("origin") in {f"http://{HOST}:{self.port}", f"http://localhost:{self.port}"})

    def _action(self, method, rest, h, body) -> Response:
        """T3 (workbench brief 1): POST "" starts an action; GET /<id>/events follows one; POST /<id>/stop ends one (actions.py)."""
        if rest == "":
            if method != "POST":
                return _error(405, "method not allowed")
            if not self._posted_here(h):
                return _error(403, "forbidden: missing or wrong token or Origin")
            try:
                req = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                return _error(400, "the body is not JSON")
            return _json(*self.actions.start(req))
        parts = rest.split("/")
        run = self.actions.get(parts[1]) if len(parts) == 3 and parts[0] == "" and parts[2] in ("events", "stop") else None
        if run is None:
            return _error(404, "no such action run")
        if parts[2] == "events":
            if method != "GET":
                return _error(405, "method not allowed")
            last = h.get("last-event-id", "")
            after = int(last) if last.isdigit() else -1
            return Response(200, {"Content-Type": "text/event-stream", "Cache-Control": "no-store"}, stream=self.actions.events(run, after))
        if method != "POST":
            return _error(405, "method not allowed")
        if not self._posted_here(h):
            return _error(403, "forbidden: missing or wrong token or Origin")
        return _json(*self.actions.stop(run))

    def _sim(self, fn):
        """A sim route (T8): a document as JSON, or (bytes, headers) as float64 frames; a refused request answers its status."""
        def handler(query, h) -> Response:
            try:
                out = fn(query)
            except simview.SimError as e:
                return _error(e.status, str(e))
            if isinstance(out, tuple):
                body, headers = out
                return Response(200, {"Content-Type": "application/octet-stream", "Cache-Control": "no-store", **headers}, body)
            return _json(200, out)
        return handler

    def _spine(self, fn):
        """A Spine route (T5 of spine-model brief 1): a document as JSON, or JavaScript text (the solver); a refused request answers its status."""
        def handler(query, h) -> Response:
            try:
                out = fn(query)
            except spineview.SpineError as e:
                return _error(e.status, str(e))
            if isinstance(out, str):
                return Response(200, {"Content-Type": "text/javascript; charset=utf-8", "Cache-Control": "no-store"}, out.encode("utf-8"))
            return _json(200, out)
        return handler

    def _pickers(self, fn):
        """A Pickers route (T10): fn's response; a refused request answers its status."""
        def handler(query, h) -> Response:
            try:
                return fn(query)
            except pickers.PickerError as e:
                return _error(e.status, str(e))
        return handler

    def _file_bytes(self, p) -> Response:
        return Response(200, {"Content-Type": "application/octet-stream", "Cache-Control": "no-store"}, Path(p).read_bytes())

    def _picker(self, rest) -> Response:
        """GET /pickers/landmark/ and the one file it loads, vendor/three.min.js (T10). The page is tools/landmark-picker/index.html as it is,
        with its own policy (pickers.picker_csp); the vendored script keeps the app's."""
        if rest == "":
            html = pickers.PICKER.read_bytes()
            return Response(200, {"Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store",
                                  "Content-Security-Policy": pickers.picker_csp(html.decode("utf-8"), rmserver.CSP)}, html)
        if rest == "vendor/three.min.js":
            return self._file(pickers.PICKER_THREE, ".js")
        return _error(404, "not found")

    def _static(self, raw) -> Response:
        name = unquote(raw)
        suffix = os.path.splitext(name)[1].lower()
        if not STATIC_NAME.match(name) or name in (".", "..") or suffix not in MIME or name == "index.html":
            return _error(404, "not found")
        p = self.static_dir / name
        if not p.is_file() or p.parent.resolve() != self.static_dir.resolve():
            return _error(404, "not found")
        r = self._file(p, suffix)
        if name in WORKERS:
            r.headers["Content-Security-Policy"] = WORKER_CSP  # the one response with its own policy (WORKER_CSP above)
        return r

    def _lineage(self, query, h) -> Response:
        """T13: GET /api/thread/lineage?path=<repo path>: upstream and downstream of a file (threadview.lineage_doc)."""
        if not self.thread.has_thread():
            return _error(404, "this root has no thread/ directory")
        p = (query.get("path") or [""])[0]
        if not p or p.startswith("/") or "\\" in p or ".." in p.split("/"):
            return _error(400, "path is a repo-relative path")
        return _json(200, threadview.lineage_doc(self.thread, p))

    def _impact(self, body: bytes) -> Response:
        """T12: POST /api/thread/impact {address?, edits?}: impact.impact and impact.whatif in process on a fresh store, as `fy thread impact
        --json` answers, plus `graph` (what the graph needs to show the what-if). One request at a time (429 while one runs); a request past
        impact_timeout_s answers 504 and keeps the slot until it ends. Nothing is written."""
        try:
            req = json.loads(body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, ValueError):
            return _error(400, "the body is not JSON")
        if not isinstance(req, dict):
            return _error(400, "the body is a JSON object {address?, edits?}")
        address, edits = req.get("address"), req.get("edits")
        if address is not None and not isinstance(address, str) or edits is not None and not (isinstance(edits, list) and all(isinstance(e, str) for e in edits)):
            return _error(400, "address is a string and edits a list of address=YAML value strings")
        if not address and not edits:
            return _error(400, "give an address, or at least one edit")
        if not self._impact_lock.acquire(blocking=False):
            return _error(429, "another impact request is running: try again when it ends")
        box = {}

        def work():
            try:
                box["doc"] = threadview.impact_doc(self.root, address or None, edits or None)
            except ValueError as e:
                box["bad"] = str(e)
            except Exception as e:  # noqa: BLE001
                box["crash"] = f"{e.__class__.__name__}: {e}"
            finally:
                self._impact_lock.release()
        t = threading.Thread(target=work, daemon=True)
        t.start()
        t.join(self.impact_timeout_s)
        if t.is_alive():
            return _error(504, f"the impact request took longer than {self.impact_timeout_s:g} s; it holds the slot until it ends")
        if "bad" in box:
            return _error(400, box["bad"])
        if "crash" in box:
            return _error(500, box["crash"])
        return _json(200, box["doc"])

    def _font(self, raw) -> Response:
        name = unquote(raw)
        suffix = os.path.splitext(name)[1].lower()
        d = self.static_dir / "fonts"
        if not STATIC_NAME.match(name) or suffix not in FONT_MIME:
            return _error(404, "not found")
        p = d / name
        if not p.is_file() or p.parent.resolve() != d.resolve():
            return _error(404, "not found")
        return Response(200, {"Content-Type": FONT_MIME[suffix], "Cache-Control": "no-store"}, p.read_bytes())

    def _file(self, p, suffix, token=False) -> Response:
        body = Path(p).read_bytes()
        if token:
            body = body.replace(TOKEN_PLACEHOLDER, self.token.encode("ascii"))
        return Response(200, {"Content-Type": MIME[suffix], "Cache-Control": "no-store"}, body)


# ---- the HTTP shell: the roadmap server's, reading a POST body (the impact request's) up to BODY_MAX

class Shell(rmserver.Shell):
    def _serve(self, method):
        body = b""
        if method == "POST":
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > BODY_MAX:
                r = _error(413, f"a request body is at most {BODY_MAX} bytes")
                r.headers = {**rmserver.SECURITY_HEADERS, **r.headers}
                self.send_response(r.status)
                for k, v in r.headers.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(r.body)))
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(r.body)
                self.close_connection = True
                return
            body = self.rfile.read(n) if n else b""
        r = self.app.handle(method, self.path, dict(self.headers.items()), body)
        self.send_response(r.status)
        for k, v in r.headers.items():
            self.send_header(k, v)
        if r.stream is not None:
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                for chunk in r.stream:
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionError, OSError):
                pass
            self.close_connection = True
            return
        out = r.body or b""
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


def make_server(app, port):
    shell = type("BoundShell", (Shell,), {"app": app})
    srv = rmserver.Server((HOST, port), shell)
    srv.daemon_threads = True
    app.port = srv.server_address[1]
    return srv


# ---- start-up

def start_url(root, port, page="home", focus=None, open_query=None) -> str:
    """The URL the browser opens. page "roadmap" opens the roadmap page, at --focus if given (resolved by the roadmap's own rules; FocusError
    as `fy roadmap serve` words it). --open takes an id, a path or an address and opens its page."""
    base = f"http://{HOST}:{port}/"
    if page == "roadmap":
        url, focus_id = rmserver.prepare(root, port, focus)
        return base + "roadmap/" + (f"#/node/{focus_id}" if focus_id else "")
    if open_query:
        href = App(root, port=port, token="-").peeks.peek(open_query)["href"]  # the peek's page; a name that names nothing opens a search for it
        return base + (href[1:] if href.startswith("/") else href)
    return base + "#/home"


def serve(root, port=DEFAULT_PORT, open_query=None, browser=True, page="home", focus=None, say=print, opener=None) -> int:
    root = Path(root)
    try:
        url = start_url(root, port, page=page, focus=focus, open_query=open_query)
    except rmserver.FocusError as e:
        say(f"serve: {e}")
        return 1
    app = App(root, port=port, opener=opener)
    try:
        srv = make_server(app, port)
    except OSError as e:
        say(f"serve: cannot listen on {HOST}:{port}: {e.strerror or e}. Try --port.")
        return 1
    if app.port != port:  # --port 0 picked a free port
        url = url.replace(f":{port}/", f":{app.port}/")
    app.roadmap.backend.refresh()  # compute once now, so the first request is served from the cache
    say(f"freyja app: {url}   (Ctrl+C to stop)")
    sys.stdout.flush()
    if browser:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.actions.stop_all()  # an action outlives no server (the workbench's job object also ends them with the window)
        srv.server_close()
    return 0


def main(argv=None, default_root=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(prog="fy ui", description="the local app over the repo (127.0.0.1 only)")
    ap.add_argument("--root", help="a repo-shaped directory (default: the repo root)")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--open", dest="open_query", metavar="QUERY", help="an id, a path or an address: open its page")
    ap.add_argument("--no-browser", action="store_true")
    ns = ap.parse_args(argv)
    root = Path(ns.root or default_root)
    return serve(root, port=ns.port, open_query=ns.open_query, browser=not ns.no_browser, page="home", focus=None)


def roadmap_serve_main(argv=None, default_root=None) -> int:
    """`fy roadmap serve [--port N] [--focus QUERY] [--no-browser] [--root DIR]`: the same composed server, opened at the roadmap page."""
    import argparse
    ap = argparse.ArgumentParser(prog="fy roadmap serve", description="the roadmap page of the local app (127.0.0.1 only)")
    ap.add_argument("--root", help="a repo-shaped directory (default: the repo root)")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT)
    ap.add_argument("--focus", metavar="QUERY", help="open the roadmap at this node (the roadmap's query rules)")
    ap.add_argument("--no-browser", action="store_true")
    ns = ap.parse_args(argv)
    return serve(Path(ns.root or default_root), port=ns.port, open_query=None, browser=not ns.no_browser, page="roadmap", focus=ns.focus)
