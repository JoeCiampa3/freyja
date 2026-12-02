"""
Thread viewer brief 1, T9b as Amendment 2 sets it: the thread graph drawn to the approved look (tools/ui/static/graph-render.js, graph.css
and the vendored fonts under static/fonts/).

Gates:
- G-B8 (frame budget on the 300-record fixture in both views and during the morph, at 1400 x 900: the suite asserts three times the gate,
  Amendment 1 AF2; the gate itself is measured standalone for the memo);
- G-B11 (in both views at 1400 x 900 and 900 x 700, no two drawn labels' boxes overlap and no label overlaps a disc; the hidden labels are
  counted);
- G-B13 (without WebGL the page works on the gradient sky; with reduced motion nothing moves but the fade; with the tab hidden the frame loop
  stops).
G-B12 (the look) is Joe's, by eye, on captures beside the reference.

Run from the repo root:
    python -m pytest tests/test_ui_render.py
"""
import hashlib
import json
import re

import pytest
from rmhelp import REPO
from test_ui_graph import HOST, JS, THREAD, app_for, big_fixture, make
from test_ui_harness import SUITE_FACTOR, app_page

STATIC = REPO / "tools" / "ui" / "static"
FONTS = STATIC / "fonts"
MEDIAN_GATE_MS, P95_GATE_MS = 16.7, 33  # G-B8
SIZES = [(1400, 900), (900, 700)]  # G-B11


@pytest.fixture(scope="module")
def stores(tmp_path_factory):
    return {"real": REPO, "general": make("general", tmp_path_factory.mktemp("general") / "r"), "big": big_fixture(tmp_path_factory.mktemp("big") / "r")}


# ---- the vendored fonts

def test_the_fonts_are_the_ones_vendored_md_records():
    text = (STATIC / "VENDORED.md").read_text(encoding="utf-8")
    files = sorted(p.name for p in FONTS.iterdir())
    assert files == ["OFL-cormorant-garamond.txt", "OFL-ibm-plex-mono.txt", "cormorant-garamond-italic-latin.woff2", "cormorant-garamond-normal-latin.woff2",
                     "ibm-plex-mono-400-latin.woff2"]
    for name in files:
        row = next(l for l in text.splitlines() if l.startswith(f"| `fonts/{name}`"))
        assert hashlib.sha256((FONTS / name).read_bytes()).hexdigest() in row, name
        if name.endswith(".woff2"):
            assert (FONTS / name).read_bytes()[:4] == b"wOF2" and "OFL 1.1" in row, name
        else:
            assert b"SIL Open Font License, Version 1.1" in (FONTS / name).read_bytes() and b"\r" not in (FONTS / name).read_bytes(), name
    css = (STATIC / "graph.css").read_text(encoding="utf-8")
    assert sorted(re.findall(r"url\(/static/fonts/([^)]+)\)", css)) == sorted(f for f in files if f.endswith(".woff2"))


def test_the_font_route_serves_only_the_fonts_directory():
    app = app_for(REPO)
    for p in FONTS.iterdir():
        r = app.handle("GET", "/static/fonts/" + p.name, HOST)
        assert r.status == 200 and r.body == p.read_bytes() and r.headers["Cache-Control"] == "no-store", p.name
        assert r.headers["Content-Type"] == ("font/woff2" if p.suffix == ".woff2" else "text/plain; charset=utf-8"), p.name
    for bad in ("/static/fonts/../app.js", "/static/fonts/%2e%2e/app.js", "/static/fonts/..%2fapp.js", "/static/fonts/", "/static/fonts/x.woff2",
                "/static/fonts/sub/x.woff2", "/static/fonts/OFL-ibm-plex-mono.txt/", "/static/fonts/a.woff", "/static/fonts.woff2"):
        assert app.handle("GET", bad, HOST).status == 404, bad


# ---- G-B11

LABELS = JS + r"""
await sleep(300);
const g = window.FreyjaGraph;
const measure = () => {
  const lb = g.labels(), F = g.frame();
  const boxes = lb.placed.map((b) => ({ x0: b.x, y0: b.y, x1: b.x + b.w, y1: b.y + b.h, key: b.key }));
  const discs = F.nodes.filter((n) => n.vis > 0.3 && !n.stacked && n.r > 0).map((n) => ({ x: n.x, y: n.y, r: n.r, id: n.id }));
  if (F.s > 0.5) for (const s of F.thr.stations) { discs.push({ x: s.x, y: s.y, r: s.r, id: "station " + s.name }); if (s.stack) discs.push({ x: s.stack[0], y: s.stack[1], r: 11 * Math.max(0.8, F.k), id: "stack " + s.name }); }
  const bad = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i], b = boxes[j];
    if (a.x0 < b.x1 && b.x0 < a.x1 && a.y0 < b.y1 && b.y0 < a.y1) bad.push(["labels", a.key, b.key]);
  }
  for (const a of boxes) for (const d of discs) {
    const cx = Math.max(a.x0, Math.min(d.x, a.x1)), cy = Math.max(a.y0, Math.min(d.y, a.y1));
    if (Math.hypot(cx - d.x, cy - d.y) < d.r) bad.push(["disc", a.key, d.id]);
  }
  return { placed: boxes.length, hidden: lb.hidden.length, bad };
};
extra.orrery = measure();
g.setFocus("__FOCUS__"); await sleep(100);
extra.focused = measure();
g.setFocus(null); g.setView("thread", true); await sleep(150);
extra.thread = measure();
extra.view = g.state().view;
"""


@pytest.mark.parametrize("size", SIZES, ids=["1400x900", "900x700"])
@pytest.mark.parametrize("name,focus", [("real", "seg.upper_arm"), ("general", "seg.thigh"), ("big", "seg.thigh")])
def test_g_b11_labels_never_overlap(tmp_path, stores, name, focus, size):
    r = app_page(tmp_path, app_for(stores[name]), THREAD, LABELS.replace("__FOCUS__", focus), start="#/thread", size=size, virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["view"] == "thread"
    for k in ("orrery", "focused", "thread"):
        assert r[k]["bad"] == [], (k, r[k]["bad"][:6])
        assert r[k]["placed"] > 0, k
    print(f"G-B11 {name} {size[0]}x{size[1]}: placed/hidden orrery {r['orrery']['placed']}/{r['orrery']['hidden']}, focused "
          f"{r['focused']['placed']}/{r['focused']['hidden']}, thread {r['thread']['placed']}/{r['thread']['hidden']}")


# ---- G-B13

NO_WEBGL = ("const __gc = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (t, o) "
            "{ return /webgl/.test(String(t)) ? null : __gc.call(this, t, o); };")
REDUCED = ("const __mm = window.matchMedia.bind(window); window.matchMedia = (q) => /prefers-reduced-motion:\\s*reduce/.test(q) "
           "? { matches: true, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} } : __mm(q);")
HIDDEN = ("let __hid = false; Object.defineProperty(document, 'hidden', { get: () => __hid }); Object.defineProperty(document, 'visibilityState', "
          "{ get: () => (__hid ? 'hidden' : 'visible') }); window.__setHidden = (v) => { __hid = v; document.dispatchEvent(new Event('visibilitychange')); };")
INK = "(() => { const c = $('.gscene'), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0; for (let i = 3; i < d.length; i += 4) if (d[i] > 0) n++; return n; })()"


def test_g_b13_without_webgl_the_sky_is_the_gradient(tmp_path):
    r = app_page(tmp_path, app_for(REPO), THREAD, JS + r"""
await sleep(400);
const g = window.FreyjaGraph, sky = $(".gsky");
extra.nogl = sky.classList.contains("nogl"); extra.gl = g.scene.out.gl;
extra.bg = getComputedStyle(sky).backgroundImage;
extra.frames = g.stats().frames;
extra.ink = """ + INK + r""";
extra.labels = g.labels().placed.length;
g.setView("thread", true); await sleep(100);
extra.view = g.state().view;
""", start="#/thread", pre=NO_WEBGL, size=(1400, 900), virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["nogl"] is True and r["gl"] is False and r["bg"].startswith("radial-gradient"), r
    assert r["frames"] > 5 and r["ink"] > 10000 and r["labels"] > 10 and r["view"] == "thread", r


def test_g_b13_reduced_motion_moves_nothing_but_the_fade(tmp_path):
    r = app_page(tmp_path, app_for(REPO), THREAD, JS + r"""
await sleep(600);
const g = window.FreyjaGraph, st = g.state();
extra.reduce = st.reduce;
const f0 = g.stats().frames; await sleep(500); extra.idle = g.stats().frames - f0;
const p0 = JSON.stringify(g.frame().P["seg.thorax"]);
g.setView("thread");
await sleep(300); const a = g.frame(); extra.early = { s: a.s, alpha: a.alpha, same: JSON.stringify(a.P["seg.thorax"]) === p0 };
await sleep(600); const b = g.frame(); extra.late = { s: b.s, alpha: b.alpha };
await sleep(700); const f1 = g.stats().frames; await sleep(500); extra.after = g.stats().frames - f1; extra.morph = g.state().morph;
""", start="#/thread", pre=REDUCED, size=(1400, 900), virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["reduce"] is True
    assert r["idle"] == 0, r  # nothing drawn while nothing changes
    assert r["early"]["s"] == 0 and r["early"]["same"] and 0 < r["early"]["alpha"] < 1, r  # fading out in place
    assert r["late"]["s"] == 1 and 0 < r["late"]["alpha"] < 1, r  # fading in at the new places
    assert r["after"] == 0 and r["morph"] is None, r


def test_g_b13_a_hidden_tab_stops_the_frame_loop(tmp_path):
    r = app_page(tmp_path, app_for(REPO), THREAD, JS + r"""
await sleep(500);
const g = window.FreyjaGraph;
let f = g.stats().frames; await sleep(300); extra.running = g.stats().frames - f;
window.__setHidden(true); await sleep(50);
f = g.stats().frames; await sleep(500); extra.hidden = g.stats().frames - f;
window.__setHidden(false);
f = g.stats().frames; await sleep(300); extra.back = g.stats().frames - f;
""", start="#/thread", pre=HIDDEN, size=(1400, 900), virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["running"] > 5 and r["hidden"] == 0 and r["back"] > 5, r


# ---- G-B8, in the suite at three times the gate

TIMING = JS + r"""
await sleep(700);
const g = window.FreyjaGraph;
const q = (a, f) => { a = a.slice().sort((x, y) => x - y); return a.length ? a[Math.min(a.length - 1, Math.floor(f * (a.length - 1)))] : null; };
const span = async (ms) => { const s0 = g.stats(); await sleep(ms); const s1 = g.stats(); const w = s1.work.slice(-(s1.frames - s0.frames)), t = s1.times.slice(-(s1.frames - s0.frames) + 1);
  return { frames: s1.frames - s0.frames, work: [q(w, 0.5), q(w, 0.95)], interval: [q(t, 0.5), q(t, 0.95)] }; };
extra.orrery = await span(700);
const m0 = g.stats(); g.setView("thread"); await sleep(1250); const m1 = g.stats();
const n = m1.frames - m0.frames; extra.morph = { frames: n, work: [q(m1.work.slice(-n), 0.5), q(m1.work.slice(-n), 0.95)], interval: [q(m1.times.slice(-n + 1), 0.5), q(m1.times.slice(-n + 1), 0.95)] };
await sleep(100);
extra.thread = await span(700);
extra.paint = Number($(".gscene").dataset.paintMs);
extra.n = Object.keys(g.model().nodes).length;
"""


def test_g_b8_frames_at_300_records(tmp_path, stores):
    r = app_page(tmp_path, app_for(stores["big"]), THREAD, TIMING, start="#/thread", size=(1400, 900), virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["n"] == 300
    print("G-B8 (suite, three times the gate):", json.dumps({k: r[k] for k in ("orrery", "morph", "thread", "paint")}))
    for k in ("orrery", "morph", "thread"):
        assert r[k]["frames"] >= 10, (k, r[k])
        for what in ("work", "interval"):
            med, p95 = r[k][what]
            assert med <= SUITE_FACTOR * MEDIAN_GATE_MS and p95 <= SUITE_FACTOR * P95_GATE_MS, (k, what, r[k])
