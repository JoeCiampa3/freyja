"""
Thread viewer brief 1, T1: the composed app (tools/ui/server.py). The roadmap viewer's App runs inside the UI's App, unchanged: its API
routes pass through, and its page is served at /roadmap/ with the prefix stripped. The UI's own static files and the three vendored
scripts are served from their one home each. Driven in-process through App.handle(), as tests/test_roadmap_server.py drives the roadmap's
App: no socket (CONVENTIONS section 9).

Gates: G-A1 (composition: the roadmap's API answers byte-identically through the composed app), G-A3 (the static part of the whitelist).

Run from the repo root:
    python -m pytest tests/test_ui_server.py
"""
import hashlib
import re
from pathlib import Path

import pytest
from rmhelp import REPO, leaf, make

from roadmap import fixture
from roadmap import server as rmserver
from ui import server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}
ORIGIN = {"Origin": f"http://127.0.0.1:{PORT}"}
STATIC = REPO / "tools" / "ui" / "static"
NODES = {"rm.root": {"title": "Freyja walks"}, "rm.a": leaf("rm.root", title="Cable routed", done=True), "rm.b": leaf("rm.root", title="Elbow selected", blocked_by=["rm.a"])}


def get(app, target, headers=None):
    return app.handle("GET", target, {**HOST, **(headers or {})})


def post(app, target, headers=None, token="tok123"):
    return app.handle("POST", target, {**HOST, **ORIGIN, "X-Roadmap-Token": token, **(headers or {})})


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    root = tmp_path_factory.mktemp("ui") / "fx"
    fixture.generate(60, root, seed=3)
    return root


@pytest.fixture()
def pair(fx):
    """The composed app and a bare roadmap App on the same root, with the same token."""
    return server.App(fx, port=PORT, token="tok123", opener=lambda p: None), rmserver.App(fx, port=PORT, token="tok123", opener=lambda p: None)


# ---- G-A1: composition

def test_the_roadmap_api_answers_byte_identically_through_the_composed_app(pair, fx):
    ui, rm = pair
    ids = sorted(p.stem for p in (fx / "roadmap" / "nodes").glob("*.md"))
    targets = ["/api/state", "/api/pins", *(f"/api/node/{i}" for i in ids[:12]), "/api/node/rm.no-such-node"]
    for t in targets:
        a, b = get(ui, t), get(rm, t)
        assert (a.status, a.body) == (b.status, b.body), t
        assert a.headers["Content-Security-Policy"] == b.headers["Content-Security-Policy"] == rmserver.CSP


def test_pins_round_trip_through_the_composed_app_into_the_roadmaps_file(tmp_path):
    root = make(tmp_path / "r", NODES)
    ui = server.App(root, port=PORT, token="tok123", opener=lambda p: None)
    assert post(ui, "/api/pin/rm.b").json() == {"pins": ["rm.b"]}
    assert get(ui, "/api/pins").json() == {"pins": ["rm.b"]}
    assert post(ui, "/api/pin/rm.a", token="wrong").status == 403
    assert post(ui, "/api/unpin/rm.b").json() == {"pins": []}


def test_the_roadmap_page_is_served_at_slash_roadmap_with_the_shared_token(pair):
    ui, rm = pair
    page = get(ui, "/roadmap/")
    assert page.status == 200 and page.body == get(rm, "/").body and b'content="tok123"' in page.body
    for name in ("app.js", "d3.min.js", "marked.min.js", "VENDORED.md"):
        assert get(ui, "/roadmap/" + name).body == (rmserver.VIEWER_DIR / name).read_bytes(), name
    r = get(ui, "/roadmap")
    assert r.status == 301 and r.headers["Location"] == "/roadmap/"


def test_the_front_door_carries_the_token_and_loads_only_its_own_files(pair):
    ui, _ = pair
    page = get(ui, "/")
    assert page.status == 200 and page.headers["Content-Type"].startswith("text/html")
    assert b'name="freyja-token" content="tok123"' in page.body and b"__FREYJA_TOKEN__" not in page.body
    scripts = re.findall(r'<script[^>]*\bsrc="([^"]+)"', page.body.decode("utf-8"))
    assert scripts and all(s.startswith(("/static/", "/vendor/")) for s in scripts), scripts
    for s in scripts:
        assert get(ui, s).status == 200, s


def test_the_gate_is_the_roadmap_servers(pair):
    ui, _ = pair
    assert ui.handle("GET", "/", {"Host": "evil.example:8765"}).status == 403
    assert ui.handle("GET", "/api/ui/index", {**HOST, "Origin": "http://evil.example"}).status == 403
    assert get(ui, "/").headers["Content-Security-Policy"] == rmserver.CSP
    assert all(get(ui, "/").headers[k] == v for k, v in rmserver.SECURITY_HEADERS.items())
    assert ui.handle("POST", "/", {**HOST}).status == 405


def test_the_port_is_shared_with_the_roadmap_app(fx):
    ui = server.App(fx, port=0, token="t")
    ui.port = 9123
    assert ui.roadmap.port == 9123 and ui.handle("GET", "/api/pins", {"Host": "127.0.0.1:9123"}).status == 200


# ---- G-A3, static part

@pytest.mark.parametrize("target", ["/static/../server.py", "/static/%2e%2e/server.py", "/static/..%2fserver.py", "/static/", "/static/.", "/static/sub/x.js",
                                    "/static/missing.js", "/static/app.js/", "/static/\\app.js", "/static/app.js%00.html", "/vendor/d3.js",
                                    "/vendor/../d3.min.js", "/vendor/three.module.js", "/vendor/", "//etc/passwd", "/roadmap/../server.py",
                                    "/roadmap/%2e%2e/server.py", "/CONVENTIONS.md", "/index.html.bak", "/static/VENDORED.md/x"])
def test_static_routes_serve_only_whitelisted_files(pair, target):
    assert get(pair[0], target).status == 404, target


def test_every_static_file_is_served_with_its_type(pair):
    ui, _ = pair
    for p in sorted(STATIC.iterdir()):
        if p.is_file() and p.name != "index.html":  # the page is served at / with its token, and only there
            r = get(ui, "/static/" + p.name)
            assert r.status == 200 and r.body == p.read_bytes() and r.headers["Cache-Control"] == "no-store", p.name


# ---- the vendored files: served from their one home each

VENDOR_HOMES = {"d3.min.js": ("tools/roadmap/viewer", "7.9.0", "ISC"), "marked.min.js": ("tools/roadmap/viewer", "12.0.2", "MIT"),
                "three.min.js": ("tools/landmark-picker/vendor", "r160", "MIT")}


def test_vendored_md_records_the_three_files_at_their_homes_with_their_hashes():
    text = (STATIC / "VENDORED.md").read_text(encoding="utf-8")
    for name, (home, version, licence) in VENDOR_HOMES.items():
        digest = hashlib.sha256((REPO / home / name).read_bytes()).hexdigest()
        row = next(l for l in text.splitlines() if l.startswith(f"| `{name}`"))
        assert digest in row and version in row and licence in row and f"`{home}/`" in row, name
    assert not any(p.suffix == ".js" and p.name in VENDOR_HOMES for p in STATIC.iterdir())  # no second copy


def test_the_vendor_route_serves_each_file_from_its_home(pair):
    ui, _ = pair
    for name, (home, _, _) in VENDOR_HOMES.items():
        r = get(ui, "/vendor/" + name)
        assert r.status == 200 and r.body == (REPO / home / name).read_bytes() and r.headers["Content-Type"].startswith("text/javascript"), name
    assert re.search(r'const \w="160"', (REPO / "tools/landmark-picker/vendor/three.min.js").read_text(encoding="utf-8")[:4000])


# ---- the package's rules

def test_tools_ui_imports_neither_mujoco_nor_adsk():
    for p in (REPO / "tools" / "ui").rglob("*.py"):
        src = p.read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(mujoco|adsk)\b", src, re.M), p.name


def test_the_server_binds_loopback_only():
    src = (REPO / "tools" / "ui" / "server.py").read_text(encoding="utf-8")
    assert "0.0.0.0" not in src and server.HOST == "127.0.0.1" and "rmserver.Server((HOST, port)" in src  # T12: its own shell reads POST bodies
    srv = server.make_server(server.App(REPO, port=0, token="t"), 0)
    try:
        assert srv.server_address[0] == "127.0.0.1"
    finally:
        srv.server_close()


def test_the_roadmap_library_does_not_import_tools_ui():
    for p in (REPO / "tools" / "roadmap").rglob("*.py"):
        assert not re.search(r"^\s*(import|from)\s+ui\b", p.read_text(encoding="utf-8"), re.M), p.name


def test_conventions_has_the_tools_ui_row():
    text = (REPO / "CONVENTIONS.md").read_text(encoding="utf-8")
    row = next(l for l in text.splitlines() if l.startswith("| `tools/ui/`"))
    assert "writes nothing to the repo" in row and "`fy ui`" in row and "git ls-files" in row
    assert "served inside `tools/ui`" in next(l for l in text.splitlines() if l.startswith("| `tools/roadmap/`"))


# ---- fy ui and fy roadmap serve

def test_fy_ui_and_roadmap_serve_start_the_same_server(monkeypatch):
    import fy.cli as fy
    calls = []
    monkeypatch.setattr(server, "serve", lambda root, **kw: calls.append(kw) or 0)
    assert fy.main(["ui", "--no-browser", "--port", "8799"]) == 0
    assert fy.main(["ui", "--open", "rm.v1", "--no-browser"]) == 0
    assert fy.main(["roadmap", "serve", "--focus", "viewer", "--no-browser"]) == 0
    assert calls[0] == {"port": 8799, "open_query": None, "browser": False, "page": "home", "focus": None}
    assert calls[1]["open_query"] == "rm.v1" and calls[1]["port"] == server.DEFAULT_PORT == rmserver.DEFAULT_PORT
    assert calls[2] == {"port": server.DEFAULT_PORT, "open_query": None, "browser": False, "page": "roadmap", "focus": "viewer"}


def test_other_roadmap_commands_still_go_to_the_roadmap_cli(monkeypatch):
    import fy.cli as fy
    monkeypatch.setattr(server, "serve", lambda root, **kw: pytest.fail("serve was called"))
    assert fy.main(["roadmap", "validate", "--root", str(REPO)]) in (0, 1)


def test_prepare_opens_the_roadmap_page_at_its_focus(fx):
    ids = sorted(p.stem for p in (fx / "roadmap" / "nodes").glob("*.md"))
    url = server.start_url(fx, 8765, page="roadmap", focus=ids[3])
    assert url == f"http://127.0.0.1:8765/roadmap/#/node/{ids[3]}"
    assert server.start_url(fx, 8765) == "http://127.0.0.1:8765/#/home"
    with pytest.raises(rmserver.FocusError):
        server.start_url(fx, 8765, page="roadmap", focus="zzzz-no-such")
