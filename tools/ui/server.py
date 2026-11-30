"""
The local app over the repo (docs/briefs/architecture/thread-viewer-brief1.md, T1). One server, one port, one process: `App` composes the
roadmap viewer's App (tools/roadmap/server.py) unchanged and adds the repo's own routes. Standard library only, as the roadmap server; the
http.server shell, the bind address (127.0.0.1) and the request gate (Host and Origin checks, the token on every POST, the
Content-Security-Policy and security headers) are the roadmap server's, reused.

    GET  /                  the app's page (tools/ui/static/index.html) with this launch's token in a <meta> tag
    GET  /static/<file>     a whitelisted file directly inside tools/ui/static/
    GET  /vendor/<file>     d3.min.js and marked.min.js from tools/roadmap/viewer/, three.min.js from tools/landmark-picker/vendor/ (their one home each)
    GET  /roadmap/...       the roadmap viewer's page and files, served by the roadmap App with the prefix stripped
    GET  /api/ui/...        the repo routes (index, file, history, commits, status, address, search, home, peek, events)
    POST /api/ui/open       ask the editor to open a tracked file (token required); the path comes from the index, never the request
    *    /api/...           every other API route passes through to the roadmap App unchanged (state, node, events, open, pins, pin, unpin)

It writes nothing to the repo. The only write any route can cause is the roadmap's own pins file, through the roadmap's routes.
"""
from __future__ import annotations

import hmac
import os
import secrets
import sys
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from roadmap import editor
from roadmap import server as rmserver

HOST = rmserver.HOST
DEFAULT_PORT = rmserver.DEFAULT_PORT
STATIC_DIR = Path(__file__).resolve().parent / "static"
REPO_TOOLS = Path(__file__).resolve().parents[1]
VENDOR = {  # name -> its one home; tools/ui/static/VENDORED.md records versions, licences and hashes
    "d3.min.js": REPO_TOOLS / "roadmap" / "viewer" / "d3.min.js",
    "marked.min.js": REPO_TOOLS / "roadmap" / "viewer" / "marked.min.js",
    "three.min.js": REPO_TOOLS / "landmark-picker" / "vendor" / "three.min.js",
}
TOKEN_PLACEHOLDER = b"__FREYJA_TOKEN__"
TOKEN_HEADER = rmserver.TOKEN_HEADER
MIME = rmserver.MIME
STATIC_NAME = rmserver.STATIC_NAME
Response = rmserver.Response
_json = rmserver._json
_error = rmserver._error
OWN_API = ("/api/ui/", "/api/thread/", "/api/library/", "/api/body")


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
        pass

    # ---- request gate and routing
    def handle(self, method, target, headers) -> Response:
        h = {str(k).lower(): v for k, v in dict(headers).items()}
        try:
            if not self.roadmap._origin_ok(h):
                r = _error(403, "forbidden: this server answers only requests addressed to it")
            else:
                r = self._route(method, target, h)
        except Exception as e:  # noqa: BLE001 - a failure is an answer, never a dropped connection
            r = _error(500, f"{e.__class__.__name__}: {e}")
        r.headers = {**rmserver.SECURITY_HEADERS, **r.headers}
        return r

    def _route(self, method, target, h) -> Response:
        parts = urlsplit(target)
        path = parts.path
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
        if path.startswith("/static/"):
            return self._static(path[len("/static/"):])
        if path.startswith("/vendor/"):
            p = VENDOR.get(path[len("/vendor/"):])
            return self._file(p, ".js") if p else _error(404, "not found")
        return _error(404, "not found")

    def _own_api(self, method, path, query, h) -> Response:
        route = self.routes.get(path)
        if route is None:
            return _error(404, "no such endpoint")
        allowed, fn = route
        if method != allowed:
            return _error(405, "method not allowed")
        if method == "POST" and not hmac.compare_digest(h.get(TOKEN_HEADER, "").encode("utf-8"), self.token.encode("utf-8")):
            return _error(403, "forbidden: missing or wrong token")
        return fn(query, h)

    def _static(self, raw) -> Response:
        name = unquote(raw)
        suffix = os.path.splitext(name)[1].lower()
        if not STATIC_NAME.match(name) or name in (".", "..") or suffix not in MIME or name == "index.html":
            return _error(404, "not found")
        p = self.static_dir / name
        if not p.is_file() or p.parent.resolve() != self.static_dir.resolve():
            return _error(404, "not found")
        return self._file(p, suffix)

    def _file(self, p, suffix, token=False) -> Response:
        body = Path(p).read_bytes()
        if token:
            body = body.replace(TOKEN_PLACEHOLDER, self.token.encode("ascii"))
        return Response(200, {"Content-Type": MIME[suffix], "Cache-Control": "no-store"}, body)


# ---- start-up

def start_url(root, port, page="home", focus=None, open_query=None) -> str:
    """The URL the browser opens. page "roadmap" opens the roadmap page, at --focus if given (resolved by the roadmap's own rules; FocusError
    as `fy roadmap serve` words it). --open takes an id, a path or an address and opens its page."""
    base = f"http://{HOST}:{port}/"
    if page == "roadmap":
        url, focus_id = rmserver.prepare(root, port, focus)
        return base + "roadmap/" + (f"#/node/{focus_id}" if focus_id else "")
    if open_query:
        return base + "#/search?q=" + quote(open_query, safe="")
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
        srv = rmserver.make_server(app, port)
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
