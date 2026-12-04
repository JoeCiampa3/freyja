"""
Helpers for the app's headless-browser tests (thread viewer brief 1); no tests of its own. Named test_ui_* so that it sits inside the brief's
test-run waiver and the --quick set with the tests that import it. A test writes a page that loads marked (from its one home), logic.js
and, when asked, app.js with window.FREYJA_TEST set (so it defines window.FreyjaUI and does not boot), then runs a script that fills
<pre id="out"> with {fails, checks, ...}.

One browser per test process (Amendment 1, AF1): the first page a process opens launches headless Edge (tests/test_roadmap_viewer.py finds
it) with the DevTools protocol on a free port; every page after that reuses it, each in a fresh browser context (its own storage and cache,
disposed after the page), under the same virtual-time budget the one-shot `--dump-dom` launcher used, so a script's sleeps cost no real
time. pytest-xdist runs a test file on one worker (--dist loadfile), so this is one launch per worker. Standard library only: the
websocket client below speaks just what the protocol needs.
"""
import atexit
import base64
import json
import os
import re
import shutil
import socket
import struct
import subprocess
import tempfile
import time

import pytest
from rmhelp import REPO
from test_roadmap_viewer import BROWSER, BROWSER_TIMEOUT_S

STATIC = REPO / "tools" / "ui" / "static"
MARKED = REPO / "tools" / "roadmap" / "viewer" / "marked.min.js"
VIRTUAL_BUDGET_MS = 20000  # as the one-shot launcher's --virtual-time-budget
# Amendment 1, AF2: a timing test in the suite asserts this many times its gate (search p95 450 ms, first paint 3 s, change poll 150 ms, and the
# same for every later timing gate); the gate itself is measured standalone at each checkpoint and reported in the memo.
SUITE_FACTOR = 3
START_TIMEOUT_S = 60  # s: the browser writes its DevTools port within this


class _Socket:
    """A websocket client, text frames only: the DevTools protocol needs nothing more."""

    def __init__(self, port, path):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=BROWSER_TIMEOUT_S)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.s.recv(4096)
            if not chunk:
                raise ConnectionError("the browser closed the DevTools socket during the handshake")
            buf += chunk
        head, self.buf = buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise ConnectionError("the DevTools socket refused the upgrade: " + head[:200].decode("latin-1"))

    def _take(self, n):
        while len(self.buf) < n:
            chunk = self.s.recv(1 << 16)
            if not chunk:
                raise ConnectionError("the browser closed the DevTools socket")
            self.buf += chunk
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, obj):
        data = json.dumps(obj).encode("utf-8")
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else bytes([0x80 | 126]) + struct.pack(">H", n) if n < 65536
                                else bytes([0x80 | 127]) + struct.pack(">Q", n))
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self):
        parts = []
        while True:
            b1, b2 = self._take(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._take(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._take(8))[0]
            payload = self._take(n)
            op = b1 & 0x0F
            if op == 0x8:
                raise ConnectionError("the browser closed the DevTools socket")
            if op in (0x1, 0x0):
                parts.append(payload)
                if b1 & 0x80:
                    return json.loads(b"".join(parts).decode("utf-8"))
            # ping, pong and binary frames carry nothing the protocol uses here


class Browser:
    """Headless Edge, driven through the DevTools protocol's browser endpoint with flattened sessions."""

    def __init__(self):
        self.profile = tempfile.mkdtemp(prefix="fy-ui-browser-")
        self.proc = subprocess.Popen([BROWSER, "--headless", "--disable-gpu", "--no-sandbox", f"--user-data-dir={self.profile}",
                                      "--remote-debugging-port=0", "--allow-file-access-from-files", "--window-size=1500,900",
                                      "--no-first-run", "--no-default-browser-check", "about:blank"],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file = os.path.join(self.profile, "DevToolsActivePort")
        deadline = time.monotonic() + START_TIMEOUT_S
        lines = []
        while time.monotonic() < deadline:
            try:
                with open(port_file, encoding="utf-8") as f:
                    lines = f.read().split()
            except OSError:
                lines = []
            if len(lines) >= 2:
                break
            time.sleep(0.05)
        if len(lines) < 2:
            self.close()
            raise RuntimeError(f"the headless browser wrote no DevTools port within {START_TIMEOUT_S} s")
        self.ws = _Socket(int(lines[0]), lines[1])
        self.n = 0

    def call(self, method, params=None, session=None, timeout=BROWSER_TIMEOUT_S):
        self.n += 1
        msg = {"id": self.n, "method": method, "params": params or {}}
        if session:
            msg["sessionId"] = session
        self.ws.s.settimeout(timeout)
        self.ws.send(msg)
        while True:
            r = self.ws.recv()
            if r.get("id") == self.n:
                if "error" in r:
                    raise RuntimeError(f"{method}: {r['error']}")
                return r.get("result", {})

    def out(self, url, virtual=True, size=None):
        """The JSON a test page writes into <pre id="out">, read in a fresh browser context that is disposed afterwards. virtual=False runs
        the page in real time, for a timing test: under virtual time, performance.now() does not advance while a script runs. size: the
        viewport (width, height) in CSS pixels, for a gate stated at a window size."""
        ctx = self.call("Target.createBrowserContext")["browserContextId"]
        try:
            target = self.call("Target.createTarget", {"url": "about:blank", "browserContextId": ctx})["targetId"]
            s = self.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
            if size:
                self.call("Emulation.setDeviceMetricsOverride", {"width": size[0], "height": size[1], "deviceScaleFactor": 1, "mobile": False}, s)
            self.call("Page.navigate", {"url": url}, s)
            # after the navigation, not before: set on the blank page, the policy stalls the new document's load (the file URL takes another
            # renderer); set here, it also fast-forwards the timers the page has already started
            if virtual:
                self.call("Emulation.setVirtualTimePolicy", {"policy": "pauseIfNetworkFetchesPending", "budget": VIRTUAL_BUDGET_MS}, s)
            probe = '(() => { const o = document.getElementById("out"); return o ? o.textContent : null; })()'
            deadline = time.monotonic() + BROWSER_TIMEOUT_S
            text = None
            while time.monotonic() < deadline:
                text = self.call("Runtime.evaluate", {"expression": probe, "returnByValue": True}, s).get("result", {}).get("value")
                if text not in (None, "pending"):
                    break
                time.sleep(0.01)
            if text in (None, "pending"):
                begin = self.call("Runtime.evaluate", {"expression": "document.documentElement.outerHTML.slice(0, 300)", "returnByValue": True}, s)
                pytest.fail(("the test script did not run to the end" if text == "pending" else "the page produced no output") +
                            f" within {BROWSER_TIMEOUT_S} s; DOM began: " + str(begin.get("result", {}).get("value")))
            return json.loads(text)
        finally:
            try:
                self.call("Target.disposeBrowserContext", {"browserContextId": ctx}, timeout=30)
            except (OSError, RuntimeError, ConnectionError):
                pass

    def alive(self) -> bool:
        """Whether the browser still answers on its DevTools socket. Not self.proc.poll(): on Windows msedge.exe is a launcher that exits
        about 2 s after starting while the browser it started keeps running, so the launcher's exit says nothing about the browser."""
        if getattr(self, "ws", None) is None:
            return False
        try:
            self.call("Browser.getVersion", timeout=10)
            return True
        except (OSError, RuntimeError, ValueError):
            return False

    def close(self):
        """Ends the browser and every process it started, then removes its profile. The launcher's PID alone cannot do this on Windows (see
        alive), so the browser is first asked to close over DevTools, and any process still naming this profile is then killed."""
        if getattr(self, "closed", False):
            return
        self.closed = True
        ws = getattr(self, "ws", None)
        if ws is not None:
            try:
                self.call("Browser.close", timeout=10)
            except (OSError, RuntimeError, ValueError):
                pass
            try:
                ws.s.close()
            except OSError:
                pass
            self.ws = None
        if self.proc.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proc.pid)], capture_output=True)
            else:
                self.proc.kill()
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                pass
        deadline = time.monotonic() + 30
        while profile_processes(self.profile, kill=True) and time.monotonic() < deadline:
            time.sleep(0.2)
        for _ in range(20):  # the profile's files stay locked for a moment after the last process exits
            shutil.rmtree(self.profile, ignore_errors=True)
            if not os.path.exists(self.profile):
                break
            time.sleep(0.25)


def profile_processes(profile, kill=False) -> int:
    """How many browser processes name `profile` (a Browser's --user-data-dir) on their command line; kill=True also ends them. The browser
    and every helper it starts carry that flag, so this finds them whatever their parentage. Windows only: elsewhere the launcher is the
    browser and close() ends it by PID."""
    if os.name != "nt":
        return 0
    ps = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name='$env:FY_UI_EXE'\" | "
          "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:FY_UI_PROFILE) } | "
          "ForEach-Object { $n++; if ($env:FY_UI_KILL -eq '1') { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }; $n")
    env = dict(os.environ, FY_UI_EXE=os.path.basename(BROWSER), FY_UI_PROFILE=os.path.basename(profile), FY_UI_KILL="1" if kill else "0")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, env=env,
                       stdin=subprocess.DEVNULL, timeout=60)
    return int(r.stdout.strip() or 0)


LAUNCHES = []  # every Browser this process started: one, unless a browser died and was replaced
_BROWSER = None


def browser() -> Browser:
    global _BROWSER
    if _BROWSER is not None and not _BROWSER.alive():
        _BROWSER.close()
        _BROWSER = None  # it died: the next page launches a new one
    if _BROWSER is None:
        _BROWSER = Browser()
        LAUNCHES.append(_BROWSER)
        atexit.register(_BROWSER.close)
    return _BROWSER


def page_out(url, virtual=True, size=None):
    return browser().out(url, virtual=virtual, size=size)

PAGE = r"""<!doctype html><meta charset="utf-8"><title>ui logic</title>
<script>window.FREYJA_TEST = true; window.DATA = __DATA__;
window.addEventListener("error", (e) => { const o = document.getElementById("out"); if (o && o.textContent === "pending") o.textContent = JSON.stringify({ fails: ["page error: " + e.message + " line " + e.lineno], checks: 0 }); });</script>
<script src="__MARKED__"></script><script src="__LOGIC__"></script>__APP__
<body><pre id="out">pending</pre>
<script>
(async () => {
const L = window.FreyjaLogic, D = window.DATA, fails = []; let checks = 0; const extra = {};
const check = (name, ok, detail) => { checks++; if (!ok) fails.push(name + (detail === undefined ? "" : ": " + JSON.stringify(detail))); };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);
try {
__SCRIPT__
} catch (e) { fails.push("exception: " + e + " " + (e.stack || "")); }
document.getElementById("out").textContent = JSON.stringify(Object.assign({ fails, checks }, extra));
})();
</script></body>
"""


def run_page(tmp_path, data, script, with_app=False):
    page = (PAGE.replace("__DATA__", json.dumps(data, sort_keys=True).replace("</", "<\\/"))
            .replace("__MARKED__", MARKED.resolve().as_uri()).replace("__LOGIC__", (STATIC / "logic.js").resolve().as_uri())
            .replace("__APP__", f'<script src="{(STATIC / "app.js").resolve().as_uri()}"></script>' if with_app else "")
            .replace("__SCRIPT__", script))
    p = tmp_path / "page.html"
    p.write_text(page, encoding="utf-8")
    return page_out(p.resolve().as_uri())


APP_STUB = r"""
<script>
window.RESP = __RESP__;
window.errors = []; window.calls = []; window.uncaptured = [];
window.addEventListener("error", (e) => window.errors.push(String(e.message)));
window.addEventListener("unhandledrejection", (e) => window.errors.push("rejection: " + e.reason));
window.fetch = (url, opts) => {
  url = String(url); const method = (opts && opts.method) || "GET"; window.calls.push([url, method]);
  const r = window.RESP[method + " " + url];
  if (!r) { window.uncaptured.push(method + " " + url); return Promise.resolve({ ok: false, status: 599, headers: { get: () => null }, json: () => Promise.resolve({ error: "not captured: " + url }) }); }
  const bytes = () => { const s = atob(r[1]); const b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return b.buffer; };
  return Promise.resolve({ ok: r[0] < 400, status: r[0], headers: { get: () => null }, arrayBuffer: () => Promise.resolve(r[2] === "b64" ? bytes() : new ArrayBuffer(0)),
    json: () => Promise.resolve(r[2] === "b64" ? null : JSON.parse(JSON.stringify(r[1]))) });
};
window.EventSource = function () { window.es = this; this.listeners = {}; this.addEventListener = (n, f) => { this.listeners[n] = f; }; setTimeout(() => this.onopen && this.onopen(), 0); };
</script>
"""

APP_TEST = r"""
<pre id="out">pending</pre>
<script>
(async () => {
  const D = window.DATA, fails = []; let checks = 0; const extra = {};
  const check = (name, ok, detail) => { checks++; if (!ok) fails.push(name + (detail === undefined ? "" : ": " + JSON.stringify(detail))); };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const go = async (hash, ms) => { location.hash = hash; await sleep(ms || 250); };
  const key = (k, target) => (target || document.body).dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true }));
  const click = (el) => el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true }));
  try {
    await sleep(400);
__SCRIPT__
    check("no script errors", window.errors.length === 0, window.errors);
  } catch (e) { fails.push("exception: " + e + " " + (e.stack || "")); }
  extra.uncaptured = window.uncaptured;
  document.getElementById("out").textContent = JSON.stringify(Object.assign({ fails, checks }, extra));
})();
</script>
"""


def app_page(tmp_path, app, targets, script, data=None, start="#/home", host=None, pre="", virtual=True, size=None, page_path="/"):
    """Run the app's real page (index.html and its scripts as the App serves them) with every response it asks for captured beforehand from
    App.handle(targets: "GET /api/..." or "/api/..."). Returns the output of the script (which runs after boot). page_path: "/roadmap/" runs
    the roadmap page as the composed app serves it (T19), its relative scripts resolved against that path."""
    host = host or {"Host": "127.0.0.1:8765"}
    site = tmp_path / "site"
    site.mkdir(exist_ok=True)
    page = app.handle("GET", page_path, host).body.decode("utf-8")
    for src in re.findall(r'<script[^>]*\bsrc="([^"]+)"', page):
        r = app.handle("GET", src if src.startswith("/") else page_path + src, host)
        assert r.status == 200, src
        name = src.rsplit("/", 1)[-1]
        (site / name).write_bytes(r.body)
        page = page.replace(f'src="{src}"', f'src="{name}"')
    for href in re.findall(r'<link[^>]*\bhref="([^"]+)"', page):  # a stylesheet the app serves; its fonts stay unresolved, so text falls back
        r = app.handle("GET", href, host)
        assert r.status == 200, href
        name = href.rsplit("/", 1)[-1]
        (site / name).write_bytes(r.body)
        page = page.replace(f'href="{href}"', f'href="{name}"')
    resp = {}
    for t in targets:  # "GET /api/...", "/api/...", or ("POST /api/...", body bytes) for a request with a body
        t, body = t if isinstance(t, tuple) else (t, None)
        method, url = t.split(" ", 1) if " " in t else ("GET", t)
        hdr = {**host, "X-Roadmap-Token": app.token, "Origin": "http://" + host["Host"]}
        r = app.handle(method, url, hdr, body) if body is not None else app.handle(method, url, hdr)
        if r.status == 200 and not r.headers.get("Content-Type", "").startswith("application/json"):  # a raw file (an STL for the body page): base64
            resp[f"{method} {url}"] = [r.status, base64.b64encode(r.body).decode("ascii"), "b64"]
            continue
        resp[f"{method} {url}"] = [r.status, json.loads(r.body.decode("utf-8")) if r.body else None]
    first = page.index("<script")
    page = page[:first] + APP_STUB.replace("__RESP__", json.dumps(resp).replace("</", "<\\/")) + \
        "<script>window.DATA = " + json.dumps(data or {}).replace("</", "<\\/") + ";" + pre + "</script>" + page[first:]
    page = page.replace("</body>", APP_TEST.replace("__SCRIPT__", script) + "</body>")
    (site / "index.html").write_text(page, encoding="utf-8")
    return page_out((site / "index.html").resolve().as_uri() + start, virtual=virtual, size=size)


def utf16(text, i):
    """The UTF-16 offset JavaScript reports for Python's code-point offset i."""
    return len(text[:i].encode("utf-16-le")) // 2


__all__ = ["BROWSER", "LAUNCHES", "REPO", "STATIC", "app_page", "browser", "page_out", "profile_processes", "run_page", "utf16"]
