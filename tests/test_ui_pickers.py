"""
The Pickers pane's server side (docs/briefs/architecture/workbench-brief1.md, T10; tools/ui/pickers.py): the landmark picker served from
its own file with a policy of its own (Joe's choice, 2026-12-15: the app's CSP with script-src 'self' plus the hash of each inline script,
and frame-ancestors 'self', on that response only), the body it is handed, and the inspect bundles in data/envelope/cache/inspect/ (the
one gitignored area the pane reads, T4), listed with whether the cache is missing or older than the committed ledgers. The page's side,
G-B8, is in tests/test_workbench.py.

Run from the repo root:
    python -m pytest tests/test_ui_pickers.py
"""
import base64
import hashlib
import json
import os
import re
import subprocess

from rmhelp import REPO, leaf, make

from roadmap import server as rmserver
from ui import pickers
from ui import server as ui_server

HOST = {"Host": "127.0.0.1:8765"}
PICKER = REPO / "tools" / "landmark-picker" / "index.html"
PICKER_BEFORE_T10 = "986add450eb7d4621e4c688f55607ee41375f17e7d665547ba66855dc696d4f0"  # sha256 of the file at 9c85212, before the hook
HOOK_START, HOOK_END = "// ---- workbench hook", "// ---- end workbench hook ----"


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _repo(tmp_path, ledgers=("thigh_R.yaml", "pelvis.yaml"), landmarks=None):
    """A git repo with the body OBJ and ledgers tracked (each ledger carries inputs_sha256_12, as fy envelope build writes them), Joe's
    reservations.yaml (no hash, not a ledger) and an untracked ledger."""
    root = make(tmp_path / "r", {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    files = {"data/makehuman/freyja-body-v3.obj": "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n",
             "data/envelope/reservations.yaml": "schema: reservations/1\n"}
    for name in ledgers:
        files[f"data/envelope/{name}"] = "inputs_sha256_12: 0123456789ab\n"
    if landmarks is not None:
        files["data/makehuman/landmarks.json"] = landmarks
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "fixture")
    (root / "data/envelope/untracked_R.yaml").write_text("inputs_sha256_12: 0123456789ab\n", encoding="utf-8")
    return root


def _bundle(root, sub=None, files=("inspect.json", "original.obj", "conformed.obj", "envelope_t5.obj", "free_thorax.obj"), at=None):
    d = root / pickers.INSPECT if sub is None else root / pickers.INSPECT / sub
    d.mkdir(parents=True, exist_ok=True)
    for name in files:
        (d / name).write_text(json.dumps({"schema": "inspect-bundle/1"}) if name.endswith(".json") else "v 0 0 0\n", encoding="utf-8", newline="\n")
        if at is not None:
            os.utime(d / name, (at, at))
    return d


def _ledgers_at(root, t):
    for p in (root / "data" / "envelope").glob("*.yaml"):
        os.utime(p, (t, t))


def _app(root):
    return ui_server.App(root, port=8765, token="t", opener=lambda p: None)


def _get(app, target):
    return app.handle("GET", target, HOST)


# ---- the picker's own response

def _hashes(csp):
    script = next(d for d in csp.split("; ") if d.startswith("script-src "))
    return re.findall(r"'sha256-([A-Za-z0-9+/=]+)'", script), script


def test_t10_the_picker_is_served_from_its_own_file_with_a_hash_for_its_inline_script(tmp_path):
    r = _get(_app(_repo(tmp_path)), "/pickers/landmark/")
    assert r.status == 200 and r.body == PICKER.read_bytes()
    assert r.headers["Content-Type"].startswith("text/html")
    inline = re.findall(r"<script>(.*?)</script>", PICKER.read_text(encoding="utf-8"), re.S)
    assert len(inline) == 1
    want = base64.b64encode(hashlib.sha256(inline[0].encode("utf-8")).digest()).decode("ascii")
    hashes, script = _hashes(r.headers["Content-Security-Policy"])
    assert hashes == [want]
    assert script == f"script-src 'self' 'sha256-{want}'"


def test_t10_the_pickers_policy_is_the_apps_with_only_script_src_and_frame_ancestors_changed(tmp_path):
    csp = _get(_app(_repo(tmp_path)), "/pickers/landmark/").headers["Content-Security-Policy"]
    app_dirs = dict(d.split(" ", 1) for d in rmserver.CSP.split("; "))
    dirs = dict(d.split(" ", 1) for d in csp.split("; "))
    assert set(dirs) == set(app_dirs)
    changed = {k for k in dirs if dirs[k] != app_dirs[k]}
    assert changed == {"script-src", "frame-ancestors"}
    assert dirs["frame-ancestors"] == "'self'"
    assert "unsafe" not in dirs["script-src"]


def test_t10_every_other_response_keeps_the_apps_policy(tmp_path):
    app = _app(_repo(tmp_path))
    for target in ("/", "/static/app.js", "/static/pickers.js", "/vendor/three.min.js", "/pickers/landmark/vendor/three.min.js", "/api/ui/pickers/inspect"):
        r = _get(app, target)
        assert r.status == 200, target
        assert r.headers["Content-Security-Policy"] == rmserver.CSP, target


def test_t10_the_picker_finds_its_vendored_three_where_it_looks_standalone(tmp_path):
    app = _app(_repo(tmp_path))
    r = _get(app, "/pickers/landmark/vendor/three.min.js")
    assert r.body == (REPO / "tools" / "landmark-picker" / "vendor" / "three.min.js").read_bytes()
    for target in ("/pickers/landmark/index.html", "/pickers/landmark/vendor/LICENSE-three", "/pickers/landmark/vendor/../index.html",
                   "/pickers/other/", "/pickers/landmark/x.js"):
        assert _get(app, target).status == 404, target
    assert _get(app, "/pickers/landmark").status == 301


def test_t10_picker_csp_hashes_every_inline_script_and_no_external_one():
    html = '<script src="a.js"></script><script>one()</script><p></p><script>\ntwo()\n</script>'
    hashes, _ = _hashes(pickers.picker_csp(html, rmserver.CSP))
    h = lambda t: base64.b64encode(hashlib.sha256(t.encode("utf-8")).digest()).decode("ascii")
    assert hashes == [h("one()"), h("\ntwo()\n")]


# ---- the hook

def test_t10_the_picker_is_its_old_file_plus_one_hook_block():
    text = PICKER.read_text(encoding="utf-8")
    assert text.count(HOOK_START) == 1 and text.count(HOOK_END) == 1
    lines = text.split("\n")
    a = next(i for i, l in enumerate(lines) if l.startswith(HOOK_START))
    b = next(i for i, l in enumerate(lines) if l.startswith(HOOK_END))
    without = "\n".join(lines[:a] + lines[b + 1:])
    assert hashlib.sha256(without.encode("utf-8")).hexdigest() == PICKER_BEFORE_T10


def test_t10_the_hook_answers_only_its_same_origin_parent_and_posts_only_to_it():
    text = PICKER.read_text(encoding="utf-8")
    hook = text[text.index(HOOK_START):text.index(HOOK_END)]
    assert hook.count('addEventListener("message"') == 1
    assert "window.parent === window" in hook  # opened standalone, nothing is listened for
    assert "e.origin !== location.origin" in hook and "e.source !== window.parent" in hook
    posts = re.findall(r"postMessage\(([^;]*)\)", hook)
    assert posts and all(p.rstrip().endswith("location.origin") for p in posts)
    assert "\"*\"" not in hook and "'*'" not in hook
    for name in ("loadObj(", "importJson(", "loadBundle(", '"landmarks/1"', "TOPOLOGY"):
        assert name in hook


# ---- the body

def test_t10_the_body_route_hands_over_the_tracked_body_and_landmarks(tmp_path):
    lm = json.dumps({"schema": "landmarks/1", "topology": 13380, "landmarks": {"ASIS_R": {"vertex": 5}}})
    root = _repo(tmp_path, landmarks=lm)
    r = _get(_app(root), "/api/ui/pickers/body")
    d = json.loads(r.body)
    assert r.status == 200
    assert d["mesh"] == "data/makehuman/freyja-body-v3.obj"
    assert d["obj"] == (root / "data/makehuman/freyja-body-v3.obj").read_text(encoding="utf-8")
    assert d["landmarks_path"] == "data/makehuman/landmarks.json" and d["landmarks"] == lm


def test_t10_without_tracked_landmarks_the_body_route_says_so(tmp_path):
    root = _repo(tmp_path)
    (root / "data/makehuman/landmarks.json").write_text("{}", encoding="utf-8")  # written by a save, not yet committed
    d = json.loads(_get(_app(root), "/api/ui/pickers/body").body)
    assert d["landmarks"] is None
    assert "not tracked" in d["landmarks_note"]


def test_t10_an_untracked_body_is_not_served(tmp_path):
    root = _repo(tmp_path)
    git(root, "rm", "-q", "--cached", "data/makehuman/freyja-body-v3.obj")
    git(root, "commit", "-q", "-m", "untrack")
    r = _get(_app(root), "/api/ui/pickers/body")
    assert r.status == 404 and "freyja-body-v3.obj" in json.loads(r.body)["error"]


# ---- the inspect bundles

def test_t10_g_b8_a_missing_cache_is_named_with_the_command_that_writes_it(tmp_path):
    d = pickers.inspect_doc(_repo(tmp_path), None)
    assert d["exists"] is False and d["bundles"] == []
    assert "fy envelope build" in d["message"] and pickers.INSPECT in d["message"]


def test_t10_g_b8_the_bundles_are_listed_with_their_files(tmp_path):
    root = _repo(tmp_path)
    _bundle(root, at=2000)
    _bundle(root, "older", files=("inspect.json", "original.obj"), at=2000)
    (root / pickers.INSPECT / "notes").mkdir()  # no inspect.json: not a bundle
    _ledgers_at(root, 1000)
    d = _get(_app(root), "/api/ui/pickers/inspect")
    doc = json.loads(d.body)
    assert doc["exists"] is True
    assert [b["id"] for b in doc["bundles"]] == [".", "older"]
    top, older = doc["bundles"]
    assert [f["name"] for f in top["files"]] == ["conformed.obj", "envelope_t5.obj", "free_thorax.obj", "inspect.json", "original.obj"]
    assert all(f["bytes"] > 0 for f in top["files"]) and top["missing"] == []
    assert older["missing"] == ["conformed.obj", "envelope_t5.obj"]


def test_t10_g_b8_a_bundle_older_than_the_committed_ledgers_is_stale(tmp_path):
    root = _repo(tmp_path)
    _bundle(root, at=1000)
    _ledgers_at(root, 2000)
    os.utime(root / "data/envelope/untracked_R.yaml", (5000, 5000))  # untracked: not a committed ledger
    os.utime(root / "data/envelope/reservations.yaml", (5000, 5000))  # tracked but no inputs hash: Joe's, not a ledger
    d = pickers.inspect_doc(root, None)
    b = d["bundles"][0]
    assert b["stale"] is True and b["behind_s"] == 1000
    assert d["ledgers"]["count"] == 2 and d["ledgers"]["newest"] in ("data/envelope/pelvis.yaml", "data/envelope/thigh_R.yaml")
    assert "older than" in b["note"] and "fy envelope build" in b["note"]


def test_t10_g_b8_a_bundle_newer_than_every_ledger_is_current(tmp_path):
    root = _repo(tmp_path)
    _bundle(root, at=3000)
    os.utime(root / pickers.INSPECT / "inspect.json", (9000, 9000))  # fy envelope free rewrites inspect.json alone: the meshes are older
    _ledgers_at(root, 2000)
    b = pickers.inspect_doc(root, None)["bundles"][0]
    assert b["stale"] is False and b["built_s"] == 3000


def test_t10_g_b8_a_bundle_whose_meshes_predate_the_ledgers_is_stale_even_when_inspect_json_is_newer(tmp_path):
    root = _repo(tmp_path)
    _bundle(root, at=1000)
    os.utime(root / pickers.INSPECT / "inspect.json", (9000, 9000))
    _ledgers_at(root, 2000)
    assert pickers.inspect_doc(root, None)["bundles"][0]["stale"] is True


def test_t10_a_bundles_file_is_served_as_bytes_and_nothing_else_is(tmp_path):
    root = _repo(tmp_path)
    _bundle(root)
    _bundle(root, "older", files=("inspect.json",))
    (root / pickers.INSPECT / "secret.txt").write_text("x", encoding="utf-8")
    app = _app(root)
    r = _get(app, "/api/ui/pickers/inspect/file?bundle=.&name=original.obj")
    assert r.status == 200 and r.body == b"v 0 0 0\n" and r.headers["Content-Type"] == "application/octet-stream"
    assert _get(app, "/api/ui/pickers/inspect/file?bundle=older&name=inspect.json").status == 200
    for q in ("bundle=.&name=secret.txt", "bundle=.&name=../../makehuman/freyja-body-v3.obj", "bundle=.&name=older/inspect.json",
              "bundle=..&name=reservations.yaml", "bundle=older/..&name=original.obj", "bundle=none&name=inspect.json", "bundle=.&name=gone.obj",
              "bundle=.", "name=original.obj", "bundle=.&name=original.obj&name=conformed.obj"):
        assert _get(app, "/api/ui/pickers/inspect/file?" + q).status in (400, 404), q


def test_t10_the_inspect_routes_answer_get_only(tmp_path):
    app = _app(_repo(tmp_path))
    for target in ("/api/ui/pickers/inspect", "/api/ui/pickers/body", "/api/ui/pickers/inspect/file?bundle=.&name=inspect.json"):
        assert app.handle("POST", target, {**HOST, "X-Roadmap-Token": "t"}).status == 405, target


def test_t10_conventions_names_the_pickers_policy_and_the_hook():
    text = (REPO / "CONVENTIONS.md").read_text(encoding="utf-8")
    ui = next(l for l in text.splitlines() if l.startswith("| `tools/ui/` |"))
    picker = next(l for l in text.splitlines() if l.startswith("| `tools/landmark-picker/` |"))
    assert "`/pickers/landmark/`" in ui and "frame-ancestors is `'self'`" in ui and "`picker_csp`" in ui
    assert "one `postMessage` hook" in picker and "opened standalone it behaves as before" in picker


def test_t10_the_module_writes_nothing_and_reads_the_one_gitignored_area():
    text = (REPO / "tools" / "ui" / "pickers.py").read_text(encoding="utf-8")
    for bad in ("write_text", "write_bytes", "open(", "unlink", "mkdir"):
        assert bad not in text, bad
    assert 'INSPECT = "data/envelope/cache/inspect"' in text
