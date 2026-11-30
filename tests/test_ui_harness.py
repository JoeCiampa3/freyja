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


def utf16(text, i):
    """The UTF-16 offset JavaScript reports for Python's code-point offset i."""
    return len(text[:i].encode("utf-16-le")) // 2


__all__ = ["BROWSER", "REPO", "STATIC", "run_page", "read_out", "utf16"]
