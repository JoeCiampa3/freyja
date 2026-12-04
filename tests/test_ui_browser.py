"""
Thread viewer brief 1: the app's pages in a headless Chromium-family browser (the roadmap viewer tests' harness, tests/test_roadmap_viewer.py).
No socket: every response a page asks for is first taken from the composed App through App.handle() and written into a fetch stub, so the
page sees exactly what the server would send. Skipped, with the reason, when no browser is installed.

T1 (G-A1): the roadmap page, served at /roadmap/ by the composed app, passes the roadmap UI test's boot checks.

Run from the repo root:
    python -m pytest tests/test_ui_browser.py
"""
import json
import os
import re

import pytest
import test_ui_harness as harness
from test_ui_harness import BROWSER, page_out, run_page

from roadmap import fixture
from ui import server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}

pytestmark = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the UI tests need one")


def captured(app, targets):
    """{target: [status, json body]} as the composed app answers each target."""
    out = {}
    for t in targets:
        r = app.handle("GET", t, HOST)
        out[t] = [r.status, json.loads(r.body.decode("utf-8")) if r.body else None]
    return out


ROADMAP_STUB = r"""
<script>
window.RESP = __RESP__;
window.errors = []; window.calls = [];
window.addEventListener("error", (e) => window.errors.push(String(e.message)));
window.addEventListener("unhandledrejection", (e) => window.errors.push("rejection: " + e.reason));
window.fetch = (url, opts) => {
  url = String(url); window.calls.push([url, (opts && opts.method) || "GET"]);
  const r = window.RESP[url];
  if (!r) return Promise.reject(new Error("unexpected fetch " + url));
  return Promise.resolve({ ok: r[0] < 400, status: r[0], headers: { get: () => "1" }, json: () => Promise.resolve(JSON.parse(JSON.stringify(r[1]))) });
};
window.EventSource = function () { window.es = this; this.addEventListener = () => {}; setTimeout(() => this.onopen && this.onopen(), 0); };
</script>
"""

ROADMAP_BOOT = r"""
<pre id="out">pending</pre>
<script>
(async () => {
  const S = window.RESP["/api/state"][1], fails = []; let checks = 0;
  const check = (name, ok, detail) => { checks++; if (!ok) fails.push(name + (detail === undefined ? "" : ": " + JSON.stringify(detail))); };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s);
  try {
    await sleep(300);
    const root = Object.keys(S.nodes).find((i) => S.nodes[i].parent === null);
    const cur = ($("#crumbs .cur") || { getAttribute: () => undefined }).getAttribute("title");
    check("no script errors at boot", window.errors.length === 0, window.errors);
    check("boots on the root", cur === S.nodes[root].title && $("#drawer").hidden === false && ($("#drawer h3") || {}).textContent === S.nodes[root].title, [cur]);
    check("problems badge counts errors and warnings", $("#badge").textContent === String(S.errors.length + S.warnings.length), $("#badge").textContent);
    check("status bar shows the node count and the live indicator", $("#statusbar").textContent.includes(S.node_count + " nodes") && $("#statusbar").textContent.includes("live"));
    check("the pins were requested at boot", window.calls.some((c) => c[0] === "/api/pins" && c[1] === "GET"));
  } catch (e) { fails.push("exception: " + e + " " + e.stack); }
  document.getElementById("out").textContent = JSON.stringify({ fails, checks });
})();
</script>
"""


def test_pages_share_one_browser_and_nothing_else(tmp_path):
    """AF1: the harness launches one browser per test process; each page gets a fresh context, so storage does not carry over."""
    a = tmp_path / "a"
    a.mkdir()
    first = run_page(a, {}, 'extra.before = localStorage.getItem("k"); localStorage.setItem("k", "set"); extra.after = localStorage.getItem("k");')
    b = tmp_path / "b"
    b.mkdir()
    second = run_page(b, {}, 'extra.before = localStorage.getItem("k");')
    assert first["fails"] == [] and second["fails"] == []
    assert first["before"] is None and first["after"] == "set" and second["before"] is None
    assert len(harness.LAUNCHES) == 1 and harness.LAUNCHES[0].alive()


@pytest.mark.skipif(os.name != "nt", reason="the msedge launcher that exits before its browser is Windows-only")
def test_closing_the_browser_ends_every_process_it_started():
    """On Windows msedge.exe is a launcher: it exits about 2 s after starting while the browser it started (about 15 processes) keeps
    running. Ending the browser by the launcher's PID therefore ended nothing, and every launch leaked a whole browser."""
    b = harness.Browser()
    try:
        assert b.alive()
        assert harness.profile_processes(b.profile) > 0
    finally:
        b.close()
    assert harness.profile_processes(b.profile) == 0


def test_a_script_that_never_finishes_fails_with_the_dom(tmp_path, monkeypatch):
    monkeypatch.setattr(harness, "BROWSER_TIMEOUT_S", 3)
    with pytest.raises(pytest.fail.Exception, match="did not run to the end"):
        run_page(tmp_path, {}, "await new Promise(() => {});")
    assert run_page(tmp_path, {}, "check('the browser still serves the next page', true);")["fails"] == []


def test_the_roadmap_page_through_the_composed_app_passes_the_roadmap_boot_checks(tmp_path):
    root = tmp_path / "fx"
    fixture.generate(80, root, seed=5)
    app = server.App(root, port=PORT, token="tok123", opener=lambda p: None)
    page = app.handle("GET", "/roadmap/", HOST)
    assert page.status == 200
    html = page.body.decode("utf-8")
    site = tmp_path / "site"
    site.mkdir()
    for name in re.findall(r'<script[^>]*\bsrc="([^"]+)"', html):  # each script exactly as the composed app serves it under /roadmap/ (T19: logic.js from /static/)
        r = app.handle("GET", name if name.startswith("/") else "/roadmap/" + name, HOST)
        assert r.status == 200, name
        (site / name.rsplit("/", 1)[-1]).write_bytes(r.body)
        html = html.replace(f'src="{name}"', f'src="{name.rsplit("/", 1)[-1]}"')
    ids = sorted(app.handle("GET", "/api/state", HOST).json()["nodes"])
    resp = captured(app, ["/api/state", "/api/pins", *(f"/api/node/{i}" for i in ids)])
    stub = ROADMAP_STUB.replace("__RESP__", json.dumps(resp).replace("</", "<\\/"))
    first = html.index("<script")
    html = html[:first] + stub + html[first:]
    html = html.replace("</body>", ROADMAP_BOOT + "</body>") if "</body>" in html else html + ROADMAP_BOOT
    (site / "index.html").write_text(html, encoding="utf-8")
    out = page_out((site / "index.html").resolve().as_uri())
    assert out["fails"] == [] and out["checks"] == 5, out
