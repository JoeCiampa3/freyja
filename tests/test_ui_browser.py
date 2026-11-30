"""
Thread viewer brief 1: the app's pages in a headless Chromium-family browser (the roadmap viewer tests' harness, tests/test_roadmap_viewer.py).
No socket: every response a page asks for is first taken from the composed App through App.handle() and written into a fetch stub, so the
page sees exactly what the server would send. Skipped, with the reason, when no browser is installed.

T1 (G-A1): the roadmap page, served at /roadmap/ by the composed app, passes the roadmap UI test's boot checks.

Run from the repo root:
    python -m pytest tests/test_ui_browser.py
"""
import json
import re

import pytest
from test_roadmap_viewer import BROWSER, dump_dom

from roadmap import fixture
from ui import server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}

pytestmark = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the UI tests need one")


def read_out(dom):
    m = re.search(r'<pre id="out">(.*?)</pre>', dom, re.S)
    assert m, "the page produced no output; DOM began: " + dom[:300]
    text = m.group(1).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
    assert text != "pending", "the test script did not run to the end"
    return json.loads(text)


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


def test_the_roadmap_page_through_the_composed_app_passes_the_roadmap_boot_checks(tmp_path):
    root = tmp_path / "fx"
    fixture.generate(80, root, seed=5)
    app = server.App(root, port=PORT, token="tok123", opener=lambda p: None)
    page = app.handle("GET", "/roadmap/", HOST)
    assert page.status == 200
    html = page.body.decode("utf-8")
    site = tmp_path / "site"
    site.mkdir()
    for name in re.findall(r'<script[^>]*\bsrc="([^"]+)"', html):  # each script exactly as the composed app serves it under /roadmap/
        r = app.handle("GET", "/roadmap/" + name, HOST)
        assert r.status == 200, name
        (site / name).write_bytes(r.body)
    ids = sorted(app.handle("GET", "/api/state", HOST).json()["nodes"])
    resp = captured(app, ["/api/state", "/api/pins", *(f"/api/node/{i}" for i in ids)])
    stub = ROADMAP_STUB.replace("__RESP__", json.dumps(resp).replace("</", "<\\/"))
    first = html.index("<script")
    html = html[:first] + stub + html[first:]
    html = html.replace("</body>", ROADMAP_BOOT + "</body>") if "</body>" in html else html + ROADMAP_BOOT
    (site / "index.html").write_text(html, encoding="utf-8")
    out = read_out(dump_dom((site / "index.html").resolve().as_uri(), tmp_path))
    assert out["fails"] == [] and out["checks"] == 5, out
