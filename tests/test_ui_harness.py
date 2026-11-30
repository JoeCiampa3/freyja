"""
Helpers for the app's headless-browser tests (thread viewer brief 1); no tests of its own. Named test_ui_* so that it sits inside the brief's
test-run waiver and the --quick set with the tests that import it. A test writes a page that loads marked (from its one home), logic.js
and, when asked, app.js with window.FREYJA_TEST set (so it defines window.FreyjaUI and does not boot), then runs a script that fills
<pre id="out"> with {fails, checks, ...}. The browser and its launcher are tests/test_roadmap_viewer.py's.
"""
import json
import re

from rmhelp import REPO
from test_roadmap_viewer import BROWSER, dump_dom

STATIC = REPO / "tools" / "ui" / "static"
MARKED = REPO / "tools" / "roadmap" / "viewer" / "marked.min.js"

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


def read_out(dom):
    m = re.search(r'<pre id="out">(.*?)</pre>', dom, re.S)
    assert m, "the page produced no output; DOM began: " + dom[:300]
    text = m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    assert text != "pending", "the test script did not run to the end"
    return json.loads(text)


def run_page(tmp_path, data, script, with_app=False):
    page = (PAGE.replace("__DATA__", json.dumps(data, sort_keys=True).replace("</", "<\\/"))
            .replace("__MARKED__", MARKED.resolve().as_uri()).replace("__LOGIC__", (STATIC / "logic.js").resolve().as_uri())
            .replace("__APP__", f'<script src="{(STATIC / "app.js").resolve().as_uri()}"></script>' if with_app else "")
            .replace("__SCRIPT__", script))
    p = tmp_path / "page.html"
    p.write_text(page, encoding="utf-8")
    return read_out(dump_dom(p.resolve().as_uri(), tmp_path))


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
  return Promise.resolve({ ok: r[0] < 400, status: r[0], headers: { get: () => null }, json: () => Promise.resolve(JSON.parse(JSON.stringify(r[1]))) });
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


def app_page(tmp_path, app, targets, script, data=None, start="#/home", host=None, pre=""):
    """Run the app's real page (index.html and its scripts as the App serves them) with every response it asks for captured beforehand from
    App.handle(targets: "GET /api/..." or "/api/..."). Returns the output of the script (which runs after boot)."""
    host = host or {"Host": "127.0.0.1:8765"}
    site = tmp_path / "site"
    site.mkdir(exist_ok=True)
    page = app.handle("GET", "/", host).body.decode("utf-8")
    for src in re.findall(r'<script[^>]*\bsrc="([^"]+)"', page):
        r = app.handle("GET", src, host)
        assert r.status == 200, src
        name = src.rsplit("/", 1)[-1]
        (site / name).write_bytes(r.body)
        page = page.replace(f'src="{src}"', f'src="{name}"')
    resp = {}
    for t in targets:
        method, url = t.split(" ", 1) if " " in t else ("GET", t)
        r = app.handle(method, url, {**host, "X-Roadmap-Token": app.token, "Origin": "http://" + host["Host"]})
        resp[f"{method} {url}"] = [r.status, json.loads(r.body.decode("utf-8")) if r.body else None]
    first = page.index("<script")
    page = page[:first] + APP_STUB.replace("__RESP__", json.dumps(resp).replace("</", "<\\/")) + \
        "<script>window.DATA = " + json.dumps(data or {}).replace("</", "<\\/") + ";" + pre + "</script>" + page[first:]
    page = page.replace("</body>", APP_TEST.replace("__SCRIPT__", script) + "</body>")
    (site / "index.html").write_text(page, encoding="utf-8")
    return read_out(dump_dom((site / "index.html").resolve().as_uri() + start, tmp_path))


def utf16(text, i):
    """The UTF-16 offset JavaScript reports for Python's code-point offset i."""
    return len(text[:i].encode("utf-16-le")) // 2


__all__ = ["BROWSER", "REPO", "STATIC", "run_page", "read_out", "utf16"]
