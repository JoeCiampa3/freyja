"""
The workbench's desktop shell (docs/briefs/architecture/workbench-brief1.md).

T0, dependencies and layout: the crate in tools/workbench/ depends on exactly the crates T0 lists (Joe approved them by committing the brief;
any other is a stop-and-ask), its Cargo.lock is tracked, its build directory is ignored, and every vendored file in tools/workbench/vendor/ is
recorded in VENDORED.md with its version, licence and sha256, which this file checks against the bytes.

T1, the window: `fy workbench` builds the shell when its inputs are newer than the build and starts it; the shell starts
`fy ui --port 0 --no-browser` and reads the port from the line the server prints (G-A1 pins that form here, against the constant the shell
parses with); the page learns it is in the shell from Tauri's injected globals, in one place (app.js, `FreyjaDesktop.isDesktop()`). The
shell's own behaviour (the process tree ended on close, one window per repo, the window's size and place kept outside the repo) is tested
by `cargo test` in tools/workbench/ and checked by Joe in the window (G-A1, G-A2).

Run from the repo root:
    python -m pytest tests/test_workbench.py
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request
from unittest import mock

import pytest
import tomllib
from rmhelp import REPO, leaf, make

from fy import cli
from ui import server as ui_server
from ui import workbench

CRATE = REPO / "tools" / "workbench"
VENDOR = CRATE / "vendor"
# T0's list: the Tauri 2 crates, serde and serde_json (which Tauri already pulls in) and portable-pty, each at its major version
DEPENDENCIES = {"tauri": "2", "serde": "1", "serde_json": "1", "portable-pty": "0.9"}
BUILD_DEPENDENCIES = {"tauri-build": "2"}
# T0: xterm.js 5 with its fit addon (T6 adds @mujoco/mujoco at the version it pins)
VENDORED = {"xterm.js": ("@xterm/xterm", "5.5.0", "MIT", "LICENSE-xterm"), "xterm.css": ("@xterm/xterm", "5.5.0", "MIT", "LICENSE-xterm"),
            "addon-fit.js": ("@xterm/addon-fit", "0.10.0", "MIT", "LICENSE-addon-fit")}


def _git(*args):
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True, check=False)


def _version(spec):
    return spec if isinstance(spec, str) else spec["version"]


def test_t0_the_crate_has_the_layout_the_brief_names():
    for name in ("Cargo.toml", "Cargo.lock", "build.rs", "src/main.rs", "tauri.conf.json", "icons/icon.ico", "vendor/VENDORED.md"):
        assert (CRATE / name).is_file(), name


def test_t0_the_crate_depends_on_exactly_t0s_list():
    cargo = tomllib.loads((CRATE / "Cargo.toml").read_text(encoding="utf-8"))
    assert {k: _version(v) for k, v in cargo["dependencies"].items()} == DEPENDENCIES
    assert {k: _version(v) for k, v in cargo["build-dependencies"].items()} == BUILD_DEPENDENCIES
    assert "dev-dependencies" not in cargo and "target" not in cargo  # no test-only or platform-only crate either


def test_t0_cargo_lock_is_tracked_and_pins_tauri_2_and_portable_pty():
    assert _git("ls-files", "--error-unmatch", "tools/workbench/Cargo.lock").returncode == 0
    lock = tomllib.loads((CRATE / "Cargo.lock").read_text(encoding="utf-8"))
    versions = {}
    for p in lock["package"]:
        versions.setdefault(p["name"], []).append(p["version"])
    assert [v.split(".")[0] for v in versions["tauri"]] == ["2"] and [v.split(".")[0] for v in versions["tauri-build"]] == ["2"], versions["tauri"]
    assert [v.rsplit(".", 1)[0] for v in versions["portable-pty"]] == ["0.9"], versions["portable-pty"]


def test_t0_the_build_directory_is_ignored():
    """target/ is cargo's; gen/ holds the ACL schemas tauri-build rewrites on every build (Tauri's own template ignores them too)."""
    for path in ("tools/workbench/target/release/freyja-workbench.exe", "tools/workbench/gen/schemas/capabilities.json"):
        assert _git("check-ignore", "-q", path).returncode == 0, path
    assert _git("ls-files", "tools/workbench/target", "tools/workbench/gen").stdout == ""


def test_t0_every_vendored_file_is_recorded_with_its_version_licence_and_hash():
    text = (VENDOR / "VENDORED.md").read_text(encoding="utf-8")
    for name, (package, version, licence, licence_file) in VENDORED.items():
        row = next((l for l in text.splitlines() if l.startswith(f"| `{name}`")), None)
        assert row is not None, name
        digest = hashlib.sha256((VENDOR / name).read_bytes()).hexdigest()
        assert digest in row and f"`{package}`" in row and version in row and licence in row and f"`{licence_file}`" in row, (name, row)
        assert (VENDOR / licence_file).is_file(), licence_file
    on_disk = {p.name for p in VENDOR.iterdir() if p.is_file()}
    assert on_disk == set(VENDORED) | {v[3] for v in VENDORED.values()} | {"VENDORED.md"}, on_disk  # nothing vendored without a row


def test_t0_the_vendored_scripts_run_under_the_apps_content_security_policy():
    """script-src 'self' (the roadmap server's CSP): no eval, no Function constructor, no remote URL fetched at runtime."""
    for name in ("xterm.js", "addon-fit.js"):
        text = (VENDOR / name).read_text(encoding="utf-8")
        assert "eval(" not in text and "new Function" not in text, name
        assert not re.findall(r"https?://[^\s\"')]+", text), name


# ---- T1: the window

def _server_line_constant():
    m = re.search(r'pub const SERVER_LINE: &str = "([^"]+)";', (CRATE / "src" / "server.rs").read_text(encoding="utf-8"))
    assert m, "src/server.rs declares SERVER_LINE"
    return m.group(1)


def test_t1_g_a1_the_server_line_is_the_form_the_shell_parses(tmp_path):
    """G-A1: `fy ui --port 0 --no-browser`, started as the shell starts it, prints its address first, in the form the shell's parser reads
    (SERVER_LINE in src/server.rs, the port, a slash), and the server answers on that port."""
    root = make(tmp_path / "r", {"rm.root": {"title": "Freyja walks"}, "rm.a": leaf("rm.root")})
    prefix = _server_line_constant()
    assert prefix == "freyja app: http://127.0.0.1:"
    proc = subprocess.Popen([sys.executable, str(REPO / "tools" / "fy"), "ui", "--port", "0", "--no-browser", "--root", str(root)], cwd=REPO,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUNBUFFERED": "1"})
    try:
        line = proc.stdout.readline().decode("utf-8").rstrip("\r\n")
        m = re.fullmatch(re.escape(prefix) + r"(\d+)/\S*\s+\(Ctrl\+C to stop\)", line)
        assert m, line
        port = int(m.group(1))
        assert 0 < port < 65536
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/pins", timeout=30) as r:
            assert r.status == 200 and json.loads(r.read()) == {"pins": []}
    finally:
        proc.kill()
        proc.wait(timeout=30)


def _crate(tmp_path):
    """A crate-shaped directory: the shell's build inputs, a vendor file and a built exe, each with a chosen mtime."""
    c = tmp_path / "workbench"
    for name in ("Cargo.toml", "Cargo.lock", "build.rs", "tauri.conf.json", "src/main.rs", "src/splash/index.html", "icons/icon.ico",
                 "vendor/xterm.js", "README.md", "target/release/freyja-workbench.exe"):
        p = c / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"x")
        os.utime(p, (1_000_000, 1_000_000))
    exe = c / "target" / "release" / "freyja-workbench.exe"
    os.utime(exe, (2_000_000, 2_000_000))
    return c, exe


def test_t1_the_shell_is_rebuilt_only_when_an_input_is_newer_than_the_build(tmp_path):
    c, exe = _crate(tmp_path)
    assert workbench.needs_build(c, exe) is False
    for name in ("vendor/xterm.js", "README.md"):  # served or read by people, not compiled into the shell
        os.utime(c / name, (3_000_000, 3_000_000))
    assert workbench.needs_build(c, exe) is False
    os.utime(c / "src" / "splash" / "index.html", (3_000_000, 3_000_000))  # compiled in
    assert workbench.needs_build(c, exe) is True
    os.utime(exe, (4_000_000, 4_000_000))
    assert workbench.needs_build(c, exe) is False
    assert workbench.needs_build(c, c / "target" / "release" / "absent.exe") is True


def test_t1_the_shell_is_built_with_tauris_cli_without_an_installer():
    assert workbench.build_argv() == ["cargo", "tauri", "build", "--no-bundle"]
    assert workbench.exe_path(REPO) == CRATE / "target" / "release" / ("freyja-workbench.exe" if os.name == "nt" else "freyja-workbench")


def test_t1_the_shell_is_started_on_this_repo_with_the_port_when_given():
    exe = workbench.exe_path(REPO)
    assert workbench.launch_argv(REPO, exe) == [str(exe), "--root", str(REPO)]
    assert workbench.launch_argv(REPO, exe, port=8800) == [str(exe), "--root", str(REPO), "--port", "8800"]


def test_t1_fy_workbench_dispatches_to_the_launcher():
    with mock.patch.object(cli, "run_workbench", return_value=0) as fn:
        assert cli.main(["workbench", "--build", "--port", "9000"]) == 0
    fn.assert_called_once_with(REPO, ["--build", "--port", "9000"])


def test_t1_fy_workbench_says_how_to_get_cargo_when_it_is_missing(tmp_path, capsys):
    c, _ = _crate(tmp_path)
    absent = c / "target" / "release" / "absent.exe"
    with mock.patch.object(workbench.shutil, "which", return_value=None), mock.patch.object(workbench.subprocess, "run") as run, \
            mock.patch.object(workbench.subprocess, "Popen") as popen:
        assert workbench.start(REPO, crate=c, exe=absent, build=False, port=None) == 1
    run.assert_not_called()
    popen.assert_not_called()
    assert "cargo" in capsys.readouterr().out


def test_t1_fy_workbench_builds_when_needed_then_starts_the_shell_detached(tmp_path):
    c, exe = _crate(tmp_path)
    os.utime(c / "src" / "main.rs", (3_000_000, 3_000_000))
    calls = []

    def run(argv, **kw):
        calls.append(("run", argv, kw["cwd"]))
        return subprocess.CompletedProcess(argv, 0)

    def popen(argv, **kw):
        calls.append(("popen", argv, kw.get("creationflags", 0)))
    with mock.patch.object(workbench.shutil, "which", return_value="cargo"), mock.patch.object(workbench.subprocess, "run", side_effect=run), \
            mock.patch.object(workbench.subprocess, "Popen", side_effect=popen):
        assert workbench.start(REPO, crate=c, exe=exe, build=False, port=None) == 0
    assert calls[0] == ("run", ["cargo", "tauri", "build", "--no-bundle"], c)
    assert calls[1][:2] == ("popen", [str(exe), "--root", str(REPO)])
    if os.name == "nt":
        assert calls[1][2] & subprocess.DETACHED_PROCESS  # the window outlives the terminal that started it


def test_t1_isdesktop_is_defined_once_from_tauris_injected_globals():
    """The page learns it is in the shell from Tauri's injected globals (window.isTauri and window.__TAURI_INTERNALS__, which Tauri defines
    on every page of its webview whatever the origin) and exposes isDesktop() once, in one module: app.js."""
    static = REPO / "tools" / "ui" / "static"
    hits = {p.name: len(re.findall(r"isTauri|__TAURI", p.read_text(encoding="utf-8"))) for p in static.glob("*.js")}
    assert {k: v for k, v in hits.items() if v} == {"app.js": 2}, hits
    app = (static / "app.js").read_text(encoding="utf-8")
    assert len(re.findall(r"window\.FreyjaDesktop\s*=", app)) == 1


@pytest.mark.parametrize("desktop", [False, True])
def test_t1_the_page_knows_whether_it_is_in_the_shell(tmp_path, desktop):
    from test_ui_harness import app_page
    root = make(tmp_path / "r", {"rm.root": {"title": "Freyja walks"}})
    app = ui_server.App(root, port=8765, token="t", opener=lambda p: None)
    pre = "window.isTauri = true; window.__TAURI_INTERNALS__ = { plugins: {} };" if desktop else ""
    r = app_page(tmp_path, app, ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/commits?n=15"], r"""
extra.desktop = window.FreyjaDesktop.isDesktop();
extra.mark = document.documentElement.dataset.desktop || null;
window.fetch = () => Promise.reject(new TypeError("Failed to fetch"));
location.hash = "#/library/decisions"; await sleep(300);
extra.banners = $$(".banner").map((b) => b.textContent);
""", pre=pre)
    assert r["fails"] == [], r["fails"]
    assert r["desktop"] is desktop and r["mark"] == ("1" if desktop else None), r
    gone = [b for b in r["banners"] if "server stopped" in b]
    assert gone, r["banners"]
    assert ("fy workbench" in gone[0]) is desktop and ("fy ui" in gone[0]) is (not desktop), gone
