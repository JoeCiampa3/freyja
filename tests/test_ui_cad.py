"""
The CAD pane's server side (docs/briefs/architecture/workbench-brief1.md, T9; tools/ui/cadview.py): every tracked binding in
cad/bindings/ with its sidecar as the bridge wrote it, read from tracked files only and re-deriving nothing. The thread's view of each part
(work status, moved addresses, stamps, the segment's budget) is the thread routes' (tests/test_ui_server.py); the page's side, G-B7, is in
tests/test_workbench.py.

Run from the repo root:
    python -m pytest tests/test_ui_cad.py
"""
import json
import subprocess

from rmhelp import leaf, make

from ui import cadview
from ui import server as ui_server

HOST = {"Host": "127.0.0.1:8765"}
SIDECAR = {"schema": "cad-sidecar/1", "exports": {"stl": {"path": "cad/exports/part.a.stl", "sha256": "ab" * 32, "triangles": 12}}}


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=True).stdout


def _repo(tmp_path):
    """Tracked: bindings part.a (with its sidecar), part.b (none yet), part.bad (not YAML), one a level down; one untracked binding."""
    root = make(tmp_path / "r", {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    files = {"cad/bindings/part.a.yaml": "schema: cad-binding/1\npart: part.a\nrevision: p1\nparameters:\n  - {name: dv_x, class: dv, unit: mm}\n",
             "cad/bindings/part.b.yaml": "schema: cad-binding/1\npart: part.b\nrevision: p0\n",
             "cad/bindings/part.bad.yaml": "schema: [unclosed\n",
             "cad/bindings/old/part.c.yaml": "part: part.c\n",
             "cad/sidecars/part.a.json": json.dumps(SIDECAR)}
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "fixture")
    (root / "cad" / "bindings" / "part.loose.yaml").write_text("part: part.loose\n", encoding="utf-8")  # untracked: not the repo's
    return root


def _get(app, url):
    r = app.handle("GET", url, HOST)
    return r.status, json.loads(r.body)


def test_t9_every_tracked_binding_is_listed_with_its_sidecar(tmp_path):
    root = _repo(tmp_path)
    paths = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, check=True).stdout.split()
    d = cadview.parts_doc(root, paths)
    assert [p["part"] for p in d["parts"]] == ["part.a", "part.b", "part.bad"]  # directly in cad/bindings/, tracked
    a, b, bad = d["parts"]
    assert a["binding"]["revision"] == "p1" and a["binding"]["parameters"][0]["name"] == "dv_x" and a["error"] is None
    assert a["sidecar"] == SIDECAR and a["sidecar_file"] == "cad/sidecars/part.a.json"
    assert a["stl"] == {"path": "cad/exports/part.a.stl", "tracked": False}
    assert b["sidecar"] is None and b["stl"] is None and b["binding_file"] == "cad/bindings/part.b.yaml"
    assert bad["binding"] is None and bad["error"] and "part.bad.yaml" in bad["error"]  # named, not dropped


def test_t9_the_route_serves_the_list(tmp_path):
    root = _repo(tmp_path)
    app = ui_server.App(root, port=8765, token="t", opener=lambda p: None)
    status, d = _get(app, "/api/ui/cad/parts")
    assert status == 200 and [p["part"] for p in d["parts"]] == ["part.a", "part.b", "part.bad"]


def test_t9_the_cad_view_imports_neither_mujoco_nor_adsk_nor_the_bridge():
    import re
    text = (ui_server.Path(cadview.__file__)).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(mujoco|adsk|cad)\b", text, re.M)
