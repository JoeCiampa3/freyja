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

T2, room for new tabs: the panes (CAD, Sim, Claude, Pickers) are a second tab group in the app's top bar and the roadmap page's, each
opened by g plus a free letter, and the bar holds them without overflowing at 1280, 1440 and 1920 CSS px. In a plain browser the Claude tab
says in one line that it needs `fy workbench` (G-A4).

T3, actions: the log pane (Tools menu, or the ` key) starts an action of tools/ui/actions.py's list and shows its command line, its lines as
they come, Stop and the exit (G-A6's page side; the server's side and G-A5 and G-A7 are tests/test_ui_actions.py). T4: the CONVENTIONS rows
for tools/ui and tools/workbench.

T5, the Claude tab (G-B1, and G-B2's page side): the session's argv is decision 3's command, from one tracked file the shell compiles in;
the shell's only capability grants the server's origin (its port filled in at launch) exactly the tab's four commands; the page starts the
session when the window opens, with the terminal's size and its output channel and nothing else, keeps one terminal across tab switches,
refits it, sends what is typed, and says how to install Claude Code when the shell finds none. The Rust side's own tests are in
tools/workbench/src/claude.rs (`cargo test`); Joe checks the session's refusals in the window (G-B2).

T6, MuJoCo in the page: its WebAssembly build needs eval, so it runs in a module worker whose script alone carries the relaxed policy;
G-B4 compares its forward kinematics with Python MuJoCo's. T8, the sim pane's page (static/sim.js) on a real server over a fixture repo:
the run list, play, pause, scrub and speed (G-B3), a one-frame spike drawn on screen and the rates stated (G-B5), the readout as the
recorded value, the root replayed from qpos or held under a banner (G-B6), and the pane mounted into the element it is given (G-B9).
The server's side is tests/test_ui_sim.py. T9, the CAD pane's page (static/cad.js) on the repo itself (G-B7): every binding, the STL's
triangles and the bridge's canonical mesh hash recomputed from the served bytes against the sidecar, drift and work status as the thread
derived them, the parameters by class, the cad group's buttons and, with Fusion not reachable, the bridge's own error and nothing else. The
server's side is tests/test_ui_cad.py.

Run from the repo root:
    python -m pytest tests/test_workbench.py
"""
import hashlib
import json
import os
import re
import shutil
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
            "addon-fit.js": ("@xterm/addon-fit", "0.10.0", "MIT", "LICENSE-addon-fit"),
            # T6: MuJoCo's own WebAssembly build, single-threaded (Joe chose 4.1.0: every published README calls Windows "experimental")
            "mujoco.js": ("@mujoco/mujoco", "4.1.0", "Apache-2.0", "LICENSE-mujoco"),
            "mujoco.wasm": ("@mujoco/mujoco", "4.1.0", "Apache-2.0", "LICENSE-mujoco")}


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
    for path in ("tools/workbench/target/release/freyja-workbench.exe", "tools/workbench/gen/schemas/capabilities.json",
                 "tools/workbench/permissions/autogenerated/claude_start.toml"):  # T5: written from build.rs's app manifest
        assert _git("check-ignore", "-q", path).returncode == 0, path
    assert _git("ls-files", "tools/workbench/target", "tools/workbench/gen", "tools/workbench/permissions").stdout == ""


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


# ---- T2: room for new tabs --------------------------------------------------------------------------------------------------------------
# The workbench's panes are a second tab group after the eight sections and the Tools menu, each opened by g plus a letter that no tab takes
# (the digits stay as they are: 1 to 8, and 9 for Tools). The group sits outside <nav>: the app's #nav holds the eight sections, which
# tests/test_ui_static.py and tests/test_ui_linked.py pin (G-A3 keeps them unchanged), and the roadmap page's `#appbar nav` mirrors them.
PANES = [("CAD", "#/cad", "c"), ("Sim", "#/sim", "s"), ("Claude", "#/claude", "k"), ("Pickers", "#/pickers", "p"),
         ("Spine", "#/spine", "v")]  # spine-model brief 1, T5 (memo 130)
TAKEN = set("hrtblfamo")  # memo 122's letters: home, roadmap, thread, body, library, files, agents, harmonia, tools


def _panes_group(html):
    group = html.split('<div id="panes" role="navigation" aria-label="Workbench">', 1)[1].split("</div>", 1)[0]
    return re.findall(r'<a href="([^"]+)"[^>]*>([A-Za-z]+)</a>', group)


def _fixture_app(tmp_path):
    root = make(tmp_path / "r", {"rm.root": {"title": "Freyja walks"}, "rm.a": leaf("rm.root")})
    return ui_server.App(root, port=8765, token="t", opener=lambda p: None)


APP_TARGETS = ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/commits?n=15"]


def test_t2_the_panes_are_a_second_group_with_letters_no_tab_takes():
    letters = [k for _, _, k in PANES]
    assert len(set(letters)) == len(letters) and not set(letters) & TAKEN, letters
    app = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    assert _panes_group(app) == [(href, label) for label, href, _ in PANES]
    assert app.index('<div id="panes"') > app.index("</nav>")  # after the sections and the Tools menu
    roadmap = (REPO / "tools" / "roadmap" / "viewer" / "index.html").read_text(encoding="utf-8")
    assert _panes_group(roadmap) == [("/" + href, label) for label, href, _ in PANES]  # the same group, leading into the app
    for label, _, k in PANES:
        assert f"<tr><td><kbd>g</kbd> <kbd>{k}</kbd></td><td>{label}" in app, label  # the ? list names each pane's keys


def test_t2_g_and_a_letter_open_each_pane_and_the_bar_marks_it(tmp_path):
    from test_ui_harness import app_page
    want = json.dumps([[k, href] for _, href, k in PANES])
    r = app_page(tmp_path, _fixture_app(tmp_path), APP_TARGETS, r"""
await sleep(200);
extra.went = [];
for (const [k, href] of __WANT__) {
  location.hash = "#/home"; await sleep(80);
  key("g"); key(k); await sleep(150);
  extra.went.push([location.hash, $$("#panes a[aria-current=page]").map((a) => a.getAttribute("href")), $$("#nav a[aria-current=page]").length]);
}
extra.titles = $$("#panes a").map((a) => a.title);
key("1"); await sleep(100);
extra.home = [location.hash, $$("#panes a[aria-current=page]").length];
""".replace("__WANT__", want))
    assert r["fails"] == [], r["fails"]
    assert r["went"] == [[href, [href], 0] for _, href, _ in PANES], r["went"]
    assert r["titles"] == [f"{label}: g {k}" for label, _, k in PANES], r["titles"]
    assert r["home"] == ["#/home", 0], r["home"]


@pytest.mark.parametrize("desktop", [False, True])
def test_t2_g_a4_the_claude_tab_needs_the_workbench_and_says_so_in_one_line(tmp_path, desktop):
    """G-A4: in a plain browser each shell-only pane (the Claude tab: its terminal lives in the shell) shows one line saying it needs
    `fy workbench`; the other panes do not, and in the shell the Claude tab does not say it."""
    from test_ui_harness import app_page
    pre = "window.isTauri = true; window.__TAURI_INTERNALS__ = { plugins: {} };" if desktop else ""
    r = app_page(tmp_path, _fixture_app(tmp_path), APP_TARGETS, r"""
extra.needs = {};
for (const p of ["cad", "sim", "claude", "pickers", "spine"]) {
  location.hash = "#/" + p; await sleep(150);
  extra.needs[p] = $$("#main .needshell").map((e) => e.textContent);
}
""", pre=pre)
    assert r["fails"] == [], r["fails"]
    claude = r["needs"].pop("claude")
    assert all(v == [] for v in r["needs"].values()), r["needs"]
    if desktop:
        assert claude == [], claude
    else:
        assert len(claude) == 1 and "python tools/fy workbench" in claude[0] and "\n" not in claude[0].strip(), claude


def test_t2_the_roadmap_page_carries_the_panes_and_their_keys_with_the_map_open(tmp_path):
    from test_ui_harness import app_page
    r = app_page(tmp_path, _fixture_app(tmp_path), ["/api/state", "/api/pins", "/api/ui/index"], r"""
await sleep(300);
const went = []; window.FreyjaLeave = (u) => went.push(u);
for (const k of ["c", "s", "k", "p", "v"]) { key("g"); key(k); }
extra.went = went;
extra.titles = $$("#appbar #panes a").map((a) => a.title);
key("m"); await sleep(200);
const bar = $("#appbar"), a = $$("#appbar #panes a").pop(), b = a.getBoundingClientRect();
extra.open = !$("#map").hidden;
extra.reach = bar.contains(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2));
extra.over = bar.scrollWidth - bar.clientWidth;
""", page_path="/roadmap/", start="#/", size=(1280, 900))
    assert r["fails"] == [], r["fails"]
    assert r["went"] == ["/" + href for _, href, _ in PANES], r["went"]
    assert r["titles"] == [f"{label}: g {k}" for label, _, k in PANES], r["titles"]
    assert r["open"] and r["reach"] and r["over"] <= 0, r


@pytest.mark.parametrize("width", [1100, 1280, 1440, 1920])
def test_t2_the_top_bar_has_room_for_the_panes(tmp_path, width):
    """Without crowding: at half a 4K screen at 150 % (1280 CSS px), the shell's first window (1440) and a full HD screen, with the rework
    pill showing, nothing in the top bar overflows or overlaps, and the search box keeps a usable width (150 px; 120 px below 1180, where
    the brand's word and the live label give way to the mark and the dot)."""
    from test_ui_harness import app_page
    r = app_page(tmp_path, _fixture_app(tmp_path), APP_TARGETS, r"""
await sleep(200);
const rw = $("#rework"); rw.hidden = false; rw.className = "some"; rw.textContent = "rework 12";
await sleep(50);
const bar = $("#topbar");
extra.over = bar.scrollWidth - bar.clientWidth;
const boxes = Array.from(bar.children).filter((k) => !k.hidden && getComputedStyle(k).display !== "none").map((k) => [k.id || k.className, k.getBoundingClientRect()]);
extra.overlap = boxes.filter(([, b], i) => i && b.left < boxes[i - 1][1].right - 0.5).map(([n]) => n);
extra.out = [...$$("#nav > a"), ...$$("#panes a"), $("#q")].filter((el) => { const b = el.getBoundingClientRect(); return b.right > innerWidth + 0.5 || b.width < 1; }).map((el) => el.textContent || el.id);
extra.q = Math.round($("#q").getBoundingClientRect().width);
""", size=(width, 900))
    assert r["fails"] == [], r["fails"]
    assert r["over"] <= 0 and r["overlap"] == [] and r["out"] == [] and r["q"] >= (150 if width > 1180 else 120), r


# ---- T4: CONVENTIONS (lands with T3) ---------------------------------------------------------------------------------------------------

def test_t4_conventions_has_the_workbench_row_and_the_amended_tools_ui_row():
    lines = (REPO / "CONVENTIONS.md").read_text(encoding="utf-8").splitlines()
    rows = {l.split("|")[1].strip(): l for l in lines if l.startswith("| `tools/")}
    ui, wb = rows["`tools/ui/`"], rows["`tools/workbench/`"]
    assert "`actions.py`" in ui and "`sim/runs/*/raw.npz`" in ui and "`data/envelope/cache/inspect/**`" in ui and "read-only" in ui
    assert "writes nothing to the repo" in ui and "shell=False" in ui
    assert wb.rstrip().endswith("| authored |") and "Tauri 2" in wb and "`target/`" in wb and "gitignored" in wb and "`fy workbench`" in wb
    assert lines.index(wb) == lines.index(ui) + 1  # beside the app it hosts


# ---- T3: the actions' log pane (the server's side is tests/test_ui_actions.py) -----------------------------------------------------------

def test_t3_g_a6_the_log_pane_starts_an_action_and_shows_its_lines_as_they_come_then_its_exit(tmp_path, monkeypatch):
    """The pane opens from the Tools menu, offers exactly the list with each argument's set, starts an action through POST /api/ui/action,
    and shows its command line, each line as its event arrives, Stop while it runs, then the exit; an action that asks for confirmation asks
    in the pane before any request; the pane docks at the right and closes with the ` key."""
    from test_ui_actions import FakeProc, _repo
    from test_ui_harness import app_page
    from ui import actions
    ids = iter(["run1", "run2"])
    monkeypatch.setattr(actions.secrets, "token_hex", lambda n: next(ids))
    app = ui_server.App(_repo(tmp_path), port=8765, token="t", opener=lambda p: None)
    procs = []
    app.actions.popen = lambda argv, **kw: procs.append(FakeProc(9000 + len(procs))) or procs[-1]
    app.actions.kill = lambda p: p.finish(1)
    targets = APP_TARGETS + ["/api/ui/actions", ("POST /api/ui/action", json.dumps({"name": "cad.drift", "arg": "part.a"}).encode()),
                             ("POST /api/ui/action/run1/stop", b"")]
    r = app_page(tmp_path, app, targets, r"""
await sleep(200);
const ESs = [];
window.EventSource = function (url) { this.url = url; this.listeners = {}; this.addEventListener = (n, f) => { this.listeners[n] = f; }; this.close = () => { this.closed = true; }; ESs.push(this); };
const posts = [], f0 = window.fetch;
window.fetch = (u, o) => { if (o && o.method === "POST") posts.push([String(u), (o && o.body) || null]); return f0(u, o); };
click($("#dockopen")); await sleep(200);
extra.open = !$("#dock").hidden;
extra.options = $$("#actpick option").map((o) => o.value);
const pick = $("#actpick");
pick.value = "cad.drift"; pick.dispatchEvent(new Event("change")); await sleep(50);
extra.parts = $$("#actarg option").map((o) => o.value);
$("#actarg").value = "part.a";
click($("#actrun")); await sleep(200);
const es = ESs[0];
extra.esUrl = es ? es.url : null;
const fire = (n, d) => es.listeners[n]({ data: JSON.stringify(d) });
fire("line", { text: "drift: 0 parameters differ" }); await sleep(30);
extra.one = [$("#actview pre.out").textContent, $("#actview .runhead .cmd").textContent, $("#actview .exit").textContent, !!$("#actview .stop")];
fire("line", { text: "second" }); await sleep(30);
extra.two = $("#actview pre.out").textContent;
click($("#actview .stop")); await sleep(120);
fire("exit", { code: 1, stopped: true }); await sleep(50);
extra.done = [$("#actview .exit").textContent, !!$("#actview .stop"), es.closed === true, $$("#actruns button").map((b) => [b.textContent, b.className])];
extra.head = Array.from($("#actview .runhead").childNodes).map((n) => n.textContent);
pick.value = "test"; pick.dispatchEvent(new Event("change")); await sleep(30);
const before = posts.length;
click($("#actrun")); await sleep(80);
extra.asked = [posts.length - before, $("#actconfirm").hidden, $("#actconfirm").textContent];
click($("#actconfirm .go")); await sleep(150);
extra.posts = posts;
extra.before = before;
click($("#dockside")); await sleep(50);
extra.right = [document.body.classList.contains("dock-right"), parseFloat(getComputedStyle($("#main")).marginRight), $("#dock").getBoundingClientRect().left > innerWidth / 2];
click($("#dockside")); await sleep(50);
key("`"); await sleep(50);
extra.closedByKey = $("#dock").hidden;
try { for (const k of ["dock", "dockside", "dockw", "dockh"]) localStorage.removeItem("freyja." + k); } catch (e) {}
""")
    assert r["fails"] == [], r["fails"]
    assert r["open"] and r["options"] == [a.name for a in actions.ACTIONS] and r["parts"] == ["part.a", "part.b"], r
    assert r["esUrl"] == "/api/ui/action/run1/events", r["esUrl"]
    out, cmd, state, stop = r["one"]
    assert out == "drift: 0 parameters differ\n" and cmd == "fy cad drift part.a" and state.startswith("running") and stop, r["one"]
    assert r["two"] == "drift: 0 parameters differ\nsecond\n", r["two"]
    state, stop, closed, runs = r["done"]
    assert state.startswith("stopped · exit 1") and not stop and closed and runs == [["cad.drift part.a", "st-stopped"]], r["done"]
    assert r["head"][:2] == ["fy cad drift part.a", "writes nothing"] and len(r["head"]) == 3, r["head"]  # command, writes, exit; no Stop
    asked, hidden, text = r["asked"]
    assert asked == 0 and not hidden and "fy test writes .fy-cache/." in text, r["asked"]
    posts = [(u, json.loads(b) if b else None) for u, b in r["posts"]]
    assert posts[:r["before"]] == [("/api/ui/action", {"name": "cad.drift", "arg": "part.a"}), ("/api/ui/action/run1/stop", None)], posts
    assert posts[r["before"]:] == [("/api/ui/action", {"name": "test", "confirmed": True})], posts
    assert r["right"] == [True, 520.0, True] and r["closedByKey"], r


# ---- T5: the Claude tab ------------------------------------------------------------------------------------------------------------------
# Decision 3's command, as the brief settles it: the session's whole tool set is Read, Grep and Glob, with no MCP server and no settings file.
CLAUDE_COMMAND = ("claude --restricted --tools Read,Grep,Glob --strict-mcp-config --append-system-prompt-file "
                  "tools/workbench/claude-tab-prompt.md")
# T5's prompt text, as the brief gives it
CLAUDE_PROMPT = (
    "You are the Claude tab of the Freyja workbench: a read-only session over this repo, opened by Joe from the app.\n\n"
    "What you can do: read and search the repo's files (Read, Grep, Glob). That is all. You have no tool that edits or creates files, runs a "
    "command or reaches an outside service; they are absent from this session, not merely discouraged, so do not offer to use them.\n\n"
    "What this tab is for: questions about the repo and short read-only tasks (where a number comes from, what a memo or decision says, what "
    "a roadmap node waits on, what a test checks).\n\n"
    "When a request needs a change (an edit, a commit, a test run, a build), do not attempt it. Say what you would change, in which file, and "
    "why, and tell Joe to make it in VS Code or the Claude desktop app, where edits get reviewed.\n\n"
    "CLAUDE.md's session rules about tests, commits, memos and the reading order are for sessions that change the repo; they do not apply "
    "here. Read only what the question needs.\n")
CLAUDE_COMMANDS = ["claude_start", "claude_write", "claude_resize", "claude_stop"]


def test_t5_g_b1_the_claude_tabs_argv_is_decision_3s_command_from_one_tracked_file():
    cfg = json.loads((CRATE / "claude-tab.json").read_text(encoding="utf-8"))
    assert set(cfg) == {"about", "program", "args", "fallback"}, cfg
    assert [cfg["program"], *cfg["args"]] == CLAUDE_COMMAND.split(" ")
    assert cfg["fallback"] == "~/.local/bin/claude.exe"  # after PATH, as T5 says
    assert _git("ls-files", "--error-unmatch", "tools/workbench/claude-tab.json").returncode == 0
    src = (CRATE / "src" / "claude.rs").read_text(encoding="utf-8")
    assert src.count('include_str!("../claude-tab.json")') == 1  # compiled in: the one source of the program and its arguments
    assert "claude-tab.json" in workbench.BUILD_INPUTS  # so an edit to it rebuilds the shell


def test_t5_the_prompt_file_holds_the_briefs_text():
    assert (CRATE / "claude-tab-prompt.md").read_bytes().decode("utf-8") == CLAUDE_PROMPT
    # claude reads it at start, from the repo, so it is not compiled into the shell
    assert "claude-tab-prompt.md" not in workbench.BUILD_INPUTS


def test_t5_g_b1_the_capability_grants_exactly_the_servers_origin_and_the_four_commands():
    cap = json.loads((CRATE / "claude-tab-capability.json").read_text(encoding="utf-8"))
    assert set(cap) == {"identifier", "description", "local", "windows", "remote", "permissions"}, cap
    assert cap["remote"] == {"urls": ["http://127.0.0.1:{port}"]}  # the shell fills in the port fy ui printed, at launch
    assert cap["local"] is False and cap["windows"] == ["main"]
    assert cap["permissions"] == ["allow-" + c.replace("_", "-") for c in CLAUDE_COMMANDS]
    assert "claude-tab-capability.json" in workbench.BUILD_INPUTS
    # the app manifest defines these four commands' permissions and no other, and the shell registers exactly these four
    assert re.findall(r'"(claude_\w+)"', (CRATE / "build.rs").read_text(encoding="utf-8")) == CLAUDE_COMMANDS
    main = (CRATE / "src" / "main.rs").read_text(encoding="utf-8")
    handler = re.search(r"generate_handler!\[([^\]]*)\]", main).group(1)
    assert [h.strip().split("::")[-1] for h in handler.split(",") if h.strip()] == CLAUDE_COMMANDS
    assert main.count("generate_handler!") == 1
    # no capability is compiled in at build time: the shell's only one is this, added at launch
    assert not (CRATE / "capabilities").exists() or not any((CRATE / "capabilities").iterdir())
    conf = json.loads((CRATE / "tauri.conf.json").read_text(encoding="utf-8"))
    assert "capabilities" not in conf["app"]["security"], conf["app"]["security"]


def test_t5_the_server_serves_xterm_from_its_one_home(tmp_path):
    app = _fixture_app(tmp_path)
    host = {"Host": "127.0.0.1:8765"}
    for name, mime in (("xterm.js", "text/javascript"), ("addon-fit.js", "text/javascript"), ("xterm.css", "text/css")):
        r = app.handle("GET", "/vendor/" + name, host)
        assert r.status == 200 and r.headers["Content-Type"].startswith(mime), (name, r.status, r.headers)
        assert r.body == (VENDOR / name).read_bytes(), name
    for name in ("LICENSE-xterm", "VENDORED.md", "../claude-tab.json"):
        assert app.handle("GET", "/vendor/" + name, host).status == 404, name


# A stand-in for what Tauri injects: invoke records each call and answers from window.answers; transformCallback and runCallback are
# Tauri's own pair (window.__TAURI_INTERNALS__ in tauri 2.13's core.js), through which a Channel's messages reach the page.
CLAUDE_PRE = r"""
window.isTauri = true;
window.ipc = []; window.cbs = new Map(); let nextCb = 1;
window.answers = { claude_start: { state: "started", command: "claude --restricted --tools Read,Grep,Glob" } };
window.__TAURI_INTERNALS__ = { plugins: {},
  transformCallback: (fn) => { const id = nextCb++; cbs.set(id, fn); return id; },
  runCallback: (id, d) => { const f = cbs.get(id); if (f) f(d); },
  unregisterCallback: (id) => { cbs.delete(id); },
  invoke: (cmd, args) => { ipc.push([cmd, JSON.parse(JSON.stringify(args === undefined ? null : args))]);
    return Promise.resolve(answers[cmd] === undefined ? null : answers[cmd]); } };
window.send = (call, message, index) => __TAURI_INTERNALS__.runCallback(Number(call[1].output.split(":")[1]), { message, index: index || 0 });
"""


def _claude_site(tmp_path):
    site = tmp_path / "site" / "vendor"
    site.mkdir(parents=True)
    for name in ("xterm.js", "addon-fit.js", "xterm.css"):  # the page loads xterm on demand, from vendor/ beside it (as the server serves it)
        shutil.copy(VENDOR / name, site / name)


def test_t5_g_b2_the_tab_runs_one_session_from_the_window_opening_and_keeps_its_terminal(tmp_path):
    from test_ui_harness import app_page
    _claude_site(tmp_path)
    r = app_page(tmp_path, _fixture_app(tmp_path), APP_TARGETS, r"""
await sleep(600);
const starts = () => ipc.filter((c) => c[0] === "claude_start");
extra.atBoot = ipc.map((c) => c[0]);  // before the tab is visited
const first = starts()[0];
extra.args = first && [Object.keys(first[1]).sort(), Object.keys(first[1].size).sort(), /^__CHANNEL__:\d+$/.test(first[1].output)];
send(first, { kind: "data", text: "hello from the session\r\n" }, 0);
location.hash = "#/claude"; await sleep(500);
const C = window.FreyjaClaude, term = C.term();
const line = (n) => term.buffer.active.getLine(n).translateToString(true);
extra.line0 = line(0);
extra.mounted = [!!$("#main .claude-host .xterm"), $$(".claude-host").length];
extra.status = $("#main .claude-status").textContent;
// what is typed goes to the session, and the app's keys stay out of the terminal (g h would go home; Escape would blur)
ipc.length = 0;
term.input("ls\r");
const ta = $("#main .xterm-helper-textarea"); ta.focus();
for (const [k, code] of [["g", 71], ["h", 72], ["Escape", 27], ["`", 192]]) ta.dispatchEvent(new KeyboardEvent("keydown", { key: k, keyCode: code, bubbles: true, cancelable: true }));
await sleep(100);
extra.writes = ipc.filter((c) => c[0] === "claude_write").map((c) => c[1]);
extra.stayed = [location.hash, document.activeElement === ta, $("#dock").hidden];
// the terminal refits when its room changes, and the session is told the new size
ipc.length = 0;
const cols = term.cols;
$("main").style.width = "520px"; await sleep(400);
extra.resized = [term.cols < cols, ipc.filter((c) => c[0] === "claude_resize").map((c) => c[1].size.cols).pop() === term.cols];
$("main").style.width = ""; await sleep(300);
// switching tabs keeps the session and its terminal: no new start, the same lines
term.mark = "same";
location.hash = "#/home"; await sleep(200);
extra.away = $$(".claude-host").length;
location.hash = "#/claude"; await sleep(300);
extra.back = [C.term().mark, line(0), starts().length, !!$("#main .claude-host .xterm")];
// the terminal takes the app's colours, and follows a change of theme
extra.bg = [term.options.theme.background, getComputedStyle(document.documentElement).getPropertyValue("--bg").trim()];
document.documentElement.dataset.theme = "black"; await sleep(150);
extra.bg2 = [term.options.theme.background, getComputedStyle(document.documentElement).getPropertyValue("--bg").trim()];
// New session ends this one and starts another, on a new channel, with a clean terminal
ipc.length = 0;
$("#main .claude-new").click(); await sleep(300);
extra.renew = ipc.map((c) => c[0]);
const second = starts()[0];
extra.newChannel = second && second[1].output !== first[1].output;
extra.cleared = line(0);
send(first, { kind: "data", text: "late output of the old session" }, 1);  // the old channel is closed: nothing reaches the terminal
send(second, { kind: "data", text: "second\r\n" }, 0);
await sleep(100);
extra.second = [line(0), line(1)];
send(second, { kind: "exit", code: 0 }, 1); await sleep(100);
extra.ended = $("#main .claude-status").textContent;
""", pre=CLAUDE_PRE, size=(1440, 900), virtual=False)  # real time: the refit waits on frames, which virtual time does not draw
    assert r["fails"] == [], r["fails"]
    assert r["atBoot"] == ["claude_start"], r["atBoot"]
    assert r["args"] == [["output", "size"], ["cols", "rows"], True], r["args"]  # the terminal's size and its output channel, nothing else
    assert r["line0"] == "hello from the session" and r["mounted"] == [True, 1], r
    assert "claude --restricted" in r["status"], r["status"]
    assert r["writes"] == [{"data": "ls\r"}, {"data": "g"}, {"data": "h"}, {"data": "\x1b"}, {"data": "`"}], r["writes"]
    assert r["stayed"] == ["#/claude", True, True], r["stayed"]
    assert r["resized"] == [True, True], r["resized"]
    assert r["away"] == 0 and r["back"] == ["same", "hello from the session", 0, True], r  # 0: no start since the list was cleared
    assert r["bg"][0] == r["bg"][1] and r["bg2"][0] == r["bg2"][1] == "#000000", r
    assert r["renew"] == ["claude_stop", "claude_start"] and r["newChannel"] and r["cleared"] == "", r
    assert r["second"] == ["second", ""], r["second"]
    assert "ended" in r["ended"] and "New session" in r["ended"], r["ended"]


def test_t5_g_b2_with_no_claude_the_tab_says_how_to_install_it(tmp_path):
    from test_ui_harness import app_page
    _claude_site(tmp_path)
    install = "Install Claude Code in PowerShell: irm https://claude.ai/install.ps1 | iex"
    pre = CLAUDE_PRE + "window.answers.claude_start = " + json.dumps({"state": "missing", "install": install}) + ";"
    r = app_page(tmp_path, _fixture_app(tmp_path), APP_TARGETS, r"""
await sleep(500);
location.hash = "#/claude"; await sleep(300);
extra.text = $("#main .claude-missing") && $("#main .claude-missing").textContent;
extra.term = !!$("#main .claude-host .xterm");
ipc.length = 0;
$("#main .claude-new").click(); await sleep(200);
extra.retry = ipc.map((c) => c[0]);
""", pre=pre)
    assert r["fails"] == [], r["fails"]
    assert install in r["text"] and not r["term"], r
    assert r["retry"] == ["claude_stop", "claude_start"], r["retry"]


# ---- T6: MuJoCo in the page (Joe's choice after the spike: a worker) ---------------------------------------------------------------------
# MuJoCo's WebAssembly build makes its bindings with the Function constructor (embind's craftInvokerFunction), which no 'wasm-unsafe-eval'
# admits. Joe chose to run it in a module worker: the page's CSP is unchanged, and the worker script's response alone carries a policy whose
# script-src adds 'wasm-unsafe-eval' and 'unsafe-eval'. A worker runs under the policy of its own script's response, so mujoco.js, which the
# worker imports, runs under it too while its own response keeps the app's.
WORKER = "posing-worker.js"


def test_t6_mujoco_needs_eval_which_is_why_it_runs_in_a_worker():
    text = (VENDOR / "mujoco.js").read_text(encoding="utf-8")
    assert "new Function" in text  # if a later build drops it, the worker's exception can go
    # no URL is fetched at runtime but the wasm beside it; the one URL in the file is a link in an error message
    assert [u for u in re.findall(r"https?://[^\s\"'`)]+", text) if not u.startswith("https://emscripten.org/docs/")] == []
    assert 'new URL("mujoco.wasm",import.meta.url)' in text


def test_t6_only_the_workers_script_carries_the_relaxed_policy(tmp_path):
    from roadmap import server as rmserver
    app = _fixture_app(tmp_path)
    host = {"Host": "127.0.0.1:8765"}
    w = app.handle("GET", "/static/" + WORKER, host)
    want = rmserver.CSP.replace("script-src 'self';", "script-src 'self' 'wasm-unsafe-eval' 'unsafe-eval';")
    assert want != rmserver.CSP
    assert w.status == 200 and w.headers["Content-Security-Policy"] == want, w.headers
    assert ui_server.WORKER_CSP == want and ui_server.WORKERS == {WORKER}
    for path in ("/", "/static/app.js", "/static/posing.js", "/static/claude.js", "/vendor/mujoco.js", "/vendor/mujoco.wasm", "/vendor/xterm.js",
                 "/api/ui/index", "/roadmap/", "/static/missing.js"):
        r = app.handle("GET", path, host)
        assert r.headers.get("Content-Security-Policy") == rmserver.CSP, (path, r.status, r.headers)
    wasm = app.handle("GET", "/vendor/mujoco.wasm", host)
    assert wasm.status == 200 and wasm.headers["Content-Type"] == "application/wasm" and wasm.body == (VENDOR / "mujoco.wasm").read_bytes()
    assert app.handle("GET", "/vendor/mujoco.js", host).headers["Content-Type"].startswith("text/javascript")
    src = (REPO / "tools" / "ui" / "static" / WORKER).read_text(encoding="utf-8")
    assert 'from "/vendor/mujoco.js"' in src and "eval(" not in src and "new Function" not in src  # it evaluates nothing itself


# A page and its script served by the real App on a port, under the app's own CSP, so the worker meets the headers it will meet in the window
G_B4_PAGE = ('<!doctype html><html><head></head><body><pre id="out">pending</pre><script src="/static/posing.js"></script>'
             '<script src="/t6.js"></script></body></html>')
G_B4_JS = r"""
(async () => {
  const out = document.getElementById("out");
  let pageEval = "blocked";
  try { new Function("return 1")(); pageEval = "allowed"; } catch (e) { /* the page's CSP holds */ }
  try {
    const F = await (await fetch("/t6-frames.json")).json();
    const xml = (await (await fetch("/api/ui/file?path=sim%2Fmodels%2Ffreyja.xml")).json()).content;
    const t0 = performance.now();
    const poser = await window.FreyjaPosing.open(xml);
    const loadMs = performance.now() - t0;
    const poses = await poser.pose(F.frames.map((f) => f.qpos));
    let worst = 0;
    poses.forEach((p, f) => { for (let i = 0; i < F.frames[f].xpos.length; i++) worst = Math.max(worst, Math.abs(p.xpos[i] - F.frames[f].xpos[i])); });
    const i = poser.info;
    poser.close();
    out.textContent = JSON.stringify({ ok: true, pageEval, loadMs, worstM: worst, nq: i.nq, nbody: i.nbody, ngeom: i.ngeom, bodies: i.bodies,
      geoms: i.geoms.length, joints: i.joints.map((j) => [j.name, j.type, j.qposadr]), lens: poses.map((p) => [p.xpos.length, p.xquat.length, p.geom_xpos.length, p.geom_xmat.length]) });
  } catch (e) { out.textContent = JSON.stringify({ ok: false, error: String(e && e.stack || e), pageEval }); }
})();
"""


def _frames(model_path):
    """Three poses of the model: its initial one and two with every joint set (seeded): the free root moved and turned, each hinge within
    its range. Python MuJoCo's mj_kinematics gives each body's world position."""
    import mujoco
    import numpy as np
    m = mujoco.MjModel.from_xml_path(str(model_path))
    d = mujoco.MjData(m)
    rng = np.random.default_rng(7)
    frames = []
    for k in range(3):
        q = m.qpos0.copy()
        for j in range(m.njnt if k else 0):
            a, t = m.jnt_qposadr[j], m.jnt_type[j]
            if t == mujoco.mjtJoint.mjJNT_FREE:
                q[a:a + 3] += rng.normal(0, 0.1, 3)
                quat = rng.normal(0, 1, 4)
                q[a + 3:a + 7] = quat / np.linalg.norm(quat)
            elif t == mujoco.mjtJoint.mjJNT_BALL:
                quat = rng.normal(0, 1, 4)
                q[a:a + 4] = quat / np.linalg.norm(quat)
            else:
                lo, hi = m.jnt_range[j] if m.jnt_limited[j] else (-1.0, 1.0)
                q[a] = rng.uniform(lo, hi)
        d.qpos[:] = q
        mujoco.mj_kinematics(m, d)
        frames.append({"qpos": q.tolist(), "xpos": d.xpos.ravel().tolist()})
    names = [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, b) for b in range(m.nbody)]
    return frames, m, names


def test_t6_g_b4_the_page_poses_the_model_as_python_mujoco_does(tmp_path):
    """G-B4: for three poses, every body's position as the page computes it (MuJoCo's WebAssembly build in its worker) equals Python
    MuJoCo's mj_kinematics on the same qpos within 0.01 mm; and the model loads in under 3 s. The page itself still refuses eval."""
    import threading
    from roadmap import server as rmserver
    from test_ui_harness import page_out
    frames, m, names = _frames(REPO / "sim" / "models" / "freyja.xml")
    app = ui_server.App(REPO, port=0, token="t", opener=lambda p: None)
    extra = {"/t6.html": (G_B4_PAGE.encode(), "text/html; charset=utf-8"), "/t6.js": (G_B4_JS.encode(), "text/javascript; charset=utf-8"),
             "/t6-frames.json": (json.dumps({"frames": frames}).encode(), "application/json")}
    handle = app.handle

    def handle_with_page(method, path, headers, body=None):
        if path in extra:
            b, mime = extra[path]
            return rmserver.Response(200, {**rmserver.SECURITY_HEADERS, "Content-Type": mime, "Cache-Control": "no-store"}, b)
        return handle(method, path, headers) if body is None else handle(method, path, headers, body)
    app.handle = handle_with_page
    srv = ui_server.make_server(app, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r = page_out(f"http://127.0.0.1:{app.port}/t6.html", virtual=False)
    finally:
        srv.shutdown()
        srv.server_close()
    assert r["ok"], r
    assert r["pageEval"] == "blocked"  # the page's own CSP is the app's: no eval there
    assert r["worstM"] * 1000 < 0.01, r["worstM"]  # G-B4: 0.01 mm
    assert r["loadMs"] < 3000, r["loadMs"]
    assert (r["nq"], r["nbody"], r["ngeom"]) == (m.nq, m.nbody, m.ngeom) == (40, 19, 27)
    assert r["bodies"] == names and r["geoms"] == m.ngeom
    # an unnamed object's name is "" (T8 found mj_id2name answering the unnamed free joint with "emsc"; the worker reads the name table)
    assert r["joints"] == [[m.joint(j).name, int(m.jnt_type[j]), int(m.jnt_qposadr[j])] for j in range(m.njnt)], r["joints"][:3]
    assert r["joints"][0][0] == ""
    assert r["lens"] == [[3 * m.nbody, 4 * m.nbody, 3 * m.ngeom, 9 * m.ngeom]] * 3, r["lens"]


def _serve(app, extra, path):
    """Serve `app` on a real port (a worker and a module import need http, not file://) with the test's own pages added, and read `path`'s
    <pre id="out"> in real time."""
    import threading
    from roadmap import server as rmserver
    from test_ui_harness import page_out
    handle = app.handle

    def handle_with_pages(method, path_, headers, body=None):
        if path_ in extra:
            b, mime = extra[path_]
            return rmserver.Response(200, {**rmserver.SECURITY_HEADERS, "Content-Type": mime, "Cache-Control": "no-store"}, b)
        return handle(method, path_, headers) if body is None else handle(method, path_, headers, body)
    app.handle = handle_with_pages
    srv = ui_server.make_server(app, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        return page_out(f"http://127.0.0.1:{app.port}{path}", virtual=False, size=(1400, 900))
    finally:
        srv.shutdown()
        srv.server_close()


# T8: the sim pane on a fixture repo with the real model. Run 1 records the root (T7's qpos); run 2 was recorded before T7 (q only); run 3
# has no raw.npz. 5000 frames at 500 Hz; one frame of hip_fe_right's torque spikes far above the rest.
T8_DT, T8_N = 0.002, 5000
T8_SPIKE_K, T8_SPIKE = 3123, 987.0
T8_RUNS = ("20261214-0900-walk_fwd", "20261210-0800-stand_static", "20261209-0700-hold_pose")
T8_SEEK = 390  # a display frame: recorded frame 390 * 8 = 3120 at 62.5 Hz shown from 500 Hz
T8_PAGE = ('<!doctype html><html><head></head><body><pre id="out">pending</pre><div id="main" style="height:820px"></div>'
           '<script src="/vendor/marked.min.js"></script><script src="/static/logic.js"></script><script src="/static/posing.js"></script>'
           '<script src="/static/sim.js"></script><script src="/t8.js"></script></body></html>')
T8_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = { acts: [] };
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  const kit = { h, add,
    api: async (url, opts) => {
      if (url === "/api/ui/actions") return { ok: true, status: 200, body: { actions: [], sets: { scenario: ["walk_fwd"] }, runs: [] } };
      const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; } return { ok: r.ok, status: r.status, body };
    },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t),
    act: (name, arg) => R.acts.push([name, arg]) };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 20000)) { const v = f(); if (v) return v; await sleep(40); } throw new Error("timed out: " + what); }
  const texts = (sel) => [...main.querySelectorAll(sel)].map((e) => e.textContent.trim());
  try {
    let live1 = true;
    await window.FreyjaSim.render(main, { name: "sim", id: "RUN1" }, () => live1, kit);
    const V = await until(() => window.FreyjaSimView && window.FreyjaSimView.state().ready && window.FreyjaSimView, "run 1 ready");
    R.list = [...main.querySelectorAll("[data-run]")].map((e) => [e.dataset.run, e.textContent.trim()]);
    R.current = texts("[data-run][aria-current]");
    R.without = texts(".sim-without");
    await until(() => main.querySelector(".sim-records"), "the records");
    R.records = main.querySelector(".sim-records").textContent;
    R.rate = texts(".sim-rate");
    await until(() => V.traceStats(), "traces drawn");
    R.trate = texts(".sim-trate");
    R.speeds = [...main.querySelectorAll("select.sim-speed option")].map((o) => Number(o.value));
    R.banners1 = texts(".banner");
    R.start = V.state();
    V.seek(SEEK);
    const s1 = await until(() => { const s = V.state(); return s.posedI === SEEK && s.readoutK === s.k && s; }, "seek posed and read");
    R.seek = { i: s1.i, k: s1.k, stride: s1.stride, pelvis: s1.pelvis, readout: s1.readout, readoutText: texts(".sim-readout td") };
    R.traces = V.traceStats();
    const cv = main.querySelector("canvas.sim-traces"), g = cv.getContext("2d");
    R.spikePixel = R.traces.strips.filter((s) => s.kind === "tau").map((s) => s.channels.map((c) => [c.channel, c.max, Array.from(g.getImageData(c.maxAt[0], c.maxAt[1], 1, 1).data)]));
    V.speed(4); V.play();
    const i0 = V.state().i;
    await sleep(800);
    const i1 = V.state().i, playK = V.state().readoutK;
    V.pause();
    await sleep(300);
    const i2 = V.state().i; await sleep(300); const i3 = V.state().i;
    R.play = { i0, i1, i2, i3, playK, endK: V.state().readoutK, speed: V.state().speed, shownHz: V.state().shownHz };
    main.querySelector("button.sim-view").click();
    R.viewDisabled = main.querySelector("button.sim-view").disabled;
    live1 = false;
    main.replaceChildren();
    let live2 = true;
    await window.FreyjaSim.render(main, { name: "sim", id: "RUN2" }, () => live2, kit);
    const V2 = await until(() => window.FreyjaSimView && window.FreyjaSimView !== V && window.FreyjaSimView.state().ready && window.FreyjaSimView, "run 2 ready");
    V2.seek(10);
    const s2 = await until(() => { const s = V2.state(); return s.posedI === 10 && s; }, "run 2 posed");
    R.run2 = { pelvis: s2.pelvis, rootRecorded: s2.rootRecorded, banners: texts(".banner"), view: main.querySelector("button.sim-view").disabled,
      viewTitle: main.querySelector("button.sim-view").title, oneMain: document.querySelectorAll(".sec-sim").length, outside: document.body.children.length };
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


@pytest.fixture(scope="module")
def t8(tmp_path_factory):
    """The sim pane's page on the fixture repo, read once: the run list, a seek, the traces, play and pause, then run 2."""
    import mujoco
    import numpy as np
    sys.path.insert(0, str(REPO / "sim" / "scripts"))
    import simrun
    tmp = tmp_path_factory.mktemp("t8")
    root = make(tmp / "r", {"rm.root": {"title": "Freyja walks"}})
    (root / "sim" / "models").mkdir(parents=True)
    xml = (REPO / "sim" / "models" / "freyja.xml").read_bytes()
    (root / "sim" / "models" / "freyja.xml").write_bytes(xml)
    sha = hashlib.sha256(xml).hexdigest()
    m = mujoco.MjModel.from_xml_path(str(REPO / "sim" / "models" / "freyja.xml"))
    names = simrun.qpos_names(m)
    t = np.arange(T8_N) * T8_DT
    qpos = np.tile(m.qpos0, (T8_N, 1))
    qpos[:, 0] = 0.3 * t  # the root walks forward and bobs
    qpos[:, 2] = m.qpos0[2] + 0.01 * np.sin(2 * np.pi * t)
    hip, knee = names.index("hip_fe_right"), names.index("knee_right")
    qpos[:, hip], qpos[:, knee] = 0.3 * np.sin(t), -0.5 * (1 - np.cos(t))
    joints = ["hip_fe_right", "knee_right"]
    q = qpos[:, [hip, knee]]
    tau = np.stack([np.sin(3 * t), np.cos(3 * t)], axis=1)
    tau[T8_SPIKE_K, 0] = T8_SPIKE
    normal = np.stack([300 + 100 * np.sin(t), 300 - 100 * np.sin(t)], axis=1)

    def run(name, scenario, raw):
        d = root / "sim" / "runs" / name
        d.mkdir(parents=True)
        (d / "summary.json").write_text(json.dumps({"schema": "run-summary/1", "run_id": "run." + name, "scenario": {"name": scenario, "params": {}},
                                                    "outcome": "completed", "duration_s": T8_N * T8_DT, "timestep_s": T8_DT, "support": "ground",
                                                    "model_sha256": sha}), encoding="utf-8")
        if raw:
            np.savez_compressed(d / "raw.npz", **raw)
    common = dict(t=t, q=q, qd=np.gradient(q, T8_DT, axis=0), tau=tau, joint_names=np.array(joints), normal_n=normal, feet=np.array(["foot_left", "foot_right"]))
    run(T8_RUNS[0], "walk_fwd", {**common, "qpos": qpos, "qpos_names": np.array(names)})
    run(T8_RUNS[1], "stand_static", common)
    run(T8_RUNS[2], "hold_pose", None)
    app = ui_server.App(root, port=0, token="t", opener=lambda p: None)
    js = T8_JS.replace("RUN1", T8_RUNS[0]).replace("RUN2", T8_RUNS[1]).replace("SEEK", str(T8_SEEK))
    r = _serve(app, {"/t8.html": (T8_PAGE.encode(), "text/html; charset=utf-8"), "/t8.js": (js.encode(), "text/javascript; charset=utf-8")}, "/t8.html")
    assert r["ok"], r.get("error")
    return r, {"qpos": qpos, "tau": tau, "q": q, "qd": common["qd"], "normal": normal, "qpos0": m.qpos0.copy()}


def test_t8_g_b3_the_pane_lists_the_runs_with_raw_newest_first_and_names_the_rest(t8):
    r, _ = t8
    assert [x[0] for x in r["list"]] == list(T8_RUNS[:2])
    assert "walk_fwd" in r["list"][0][1] and "completed" in r["list"][0][1] and "10 s" in r["list"][0][1], r["list"][0]
    assert r["current"] and "walk_fwd" in r["current"][0]
    assert any(T8_RUNS[2] in w for w in r["without"]), r["without"]  # named, not hidden
    assert r["records"] == "RecordsNo digest, envelope or gait record is tracked."  # T11: the fixture is no git repo, so none is


def test_t11_the_records_link_to_the_file_view():
    sim = (REPO / "tools" / "ui" / "static" / "sim.js").read_text(encoding="utf-8")
    assert 'api("/api/ui/sim/records")' in sim and 'L.routeFormat({ name: "files", path: p })' in sim


def test_t8_g_b3_play_pause_scrub_and_speed_from_a_tenth_to_four(t8):
    r, _ = t8
    assert r["speeds"][0] == 0.1 and r["speeds"][-1] == 4 and r["speeds"] == sorted(r["speeds"])
    assert r["start"]["i"] == 0 and not r["start"]["playing"]
    assert (r["seek"]["i"], r["seek"]["k"], r["seek"]["stride"]) == (T8_SEEK, T8_SEEK * 8, 8)
    p = r["play"]
    assert p["speed"] == 4 and p["shownHz"] == 62.5
    # 0.8 s at 4x is 3.2 s of run, 200 display frames; a slow headless frame loop gets less, never none and never more
    assert 20 <= p["i1"] - p["i0"] <= 210, p
    assert p["i2"] == p["i3"], p  # paused holds
    assert p["playK"] > T8_SEEK * 8, p  # the readout follows the cursor while it plays (the window showed it stuck at frame 0)
    assert p["endK"] == p["i3"] * 8, p  # and, paused, reads the frame the cursor stopped on
    assert r["acts"] == [["view", "walk_fwd"]] and not r["viewDisabled"]


def test_t8_g_b5_the_traces_keep_a_one_frame_spike_and_state_their_rates(t8):
    r, d = t8
    assert r["rate"] and "shown at 62.5 Hz from 500 Hz" in r["rate"][0], r["rate"]
    assert r["trate"] and re.search(r"shown at [0-9.]+ Hz from 500 Hz", r["trate"][0]) and "min and max" in r["trate"][0], r["trate"]
    (tau,) = r["spikePixel"]
    hip = [c for c in tau if c[0] == "tau:hip_fe_right"]
    assert hip and hip[0][1] == T8_SPIKE, tau  # the bin holding the one-frame spike draws it at full height
    assert hip[0][2][3] > 0, hip  # and that pixel is drawn
    strips = {s["kind"]: s for s in r["traces"]["strips"]}
    assert strips["tau"]["decimated"] and strips["tau"]["bins"] < T8_N


def test_t8_g_b5_the_readout_is_the_recorded_value_at_the_cursors_frame(t8):
    r, d = t8
    k = r["seek"]["k"]
    ro = r["seek"]["readout"]
    assert ro["tau:hip_fe_right"] == d["tau"][k, 0] and ro["q:knee_right"] == d["q"][k, 1] and ro["qd:hip_fe_right"] == d["qd"][k, 0], ro
    assert ro["normal_n:foot_left"] == d["normal"][k, 0]


def test_t8_g_b6_a_run_with_qpos_replays_its_root_one_without_holds_it_with_a_banner(t8):
    r, d = t8
    k = r["seek"]["k"]
    assert max(abs(a - b) for a, b in zip(r["seek"]["pelvis"], d["qpos"][k, :3])) < 1e-9, (r["seek"]["pelvis"], d["qpos"][k, :3])
    assert not any("root was not recorded" in b for b in r["banners1"]), r["banners1"]
    two = r["run2"]
    assert two["rootRecorded"] is False
    assert any("root was not recorded" in b for b in two["banners"]), two["banners"]
    assert max(abs(a - b) for a, b in zip(two["pelvis"], d["qpos0"][:3])) < 1e-9, two["pelvis"]
    # stand_static is not in the scenario set the page was given: the button says why instead of failing at the server
    assert two["view"] and "stand_static" in two["viewTitle"]


def test_t8_g_b9_the_pane_mounts_into_the_element_it_is_given(t8):
    r, _ = t8
    assert r["run2"]["oneMain"] == 1
    assert r["run2"]["outside"] == 7  # the page's own: out, main and its five scripts; the pane added nothing to the body


# T9: the CAD pane on the repo itself (read-only): its bindings, sidecars, exports and thread as committed. The kit's act() records what the
# buttons start; for cad.pull it answers as the bridge does when Fusion is not reachable, and the pane must show that and nothing else.
T9_BRIDGE = ["fy cad pull part.arm.upper_member: refused: cannot reach the Fusion MCP server at http://127.0.0.1:27182/mcp: "
             "<urlopen error [WinError 10061] No connection could be made because the target machine actively refused it>"]
T9_PAGE = T8_PAGE.replace('<script src="/static/posing.js"></script><script src="/static/sim.js"></script><script src="/t8.js"></script>',
                          '<script src="/static/cad.js"></script><script src="/t9.js"></script>')
T9_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = { acts: [] };
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  const kit = { h, add,
    api: async (url, opts) => { const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; } return { ok: r.ok, status: r.status, body }; },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t),
    act: (name, arg, onExit) => { R.acts.push([name, arg]); if (name === "cad.pull") setTimeout(() => onExit({ code: 1, stopped: false, lines: BRIDGE, command: ["fy", "cad", "pull", arg] }), 50);
      if (name === "cad.validate" && R.refuse) setTimeout(() => onExit({ error: "cad.validate is running already" }), 30); } };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 20000)) { const v = f(); if (v) return v; await sleep(40); } throw new Error("timed out: " + what); }
  try {
    await window.FreyjaCad.render(main, { name: "cad" }, () => true, kit);
    const V = await until(() => window.FreyjaCadView && window.FreyjaCadView.state().ready && window.FreyjaCadView, "ready");
    R.state = V.state();
    R.list = [...main.querySelectorAll("[data-part]")].map((e) => e.dataset.part);
    R.params = [...main.querySelectorAll(".cad-params tbody tr")].map((tr) => [...tr.children].map((td) => td.textContent.trim()));
    R.inLinks = [...main.querySelectorAll(".cad-params a[href^='#/address/']")].map((a) => a.getAttribute("href"));
    R.work = main.querySelector(".cad-work") && main.querySelector(".cad-work").textContent;
    R.columns = [...main.querySelector(".cad-grid").children].map((c) => [c.className, [...c.querySelectorAll("h3")].map((x) => x.textContent)]);
    R.buttons = [...main.querySelectorAll("button[data-action]")].map((b) => b.dataset.action);
    for (const b of main.querySelectorAll("button[data-action]")) b.click();
    await until(() => main.querySelector(".cad-result pre"), "the bridge's answer");
    R.result = main.querySelector(".cad-result pre").textContent;
    R.resultAll = main.querySelector(".cad-result").textContent;
    // the live refresh mounts the pane again after a pull rewrites tracked files: the answer stays
    main.replaceChildren();
    await window.FreyjaCad.render(main, { name: "cad" }, () => true, kit);
    R.resultAfter = main.querySelector(".cad-result pre") && main.querySelector(".cad-result pre").textContent;
    // a refused start (the server's 409 or 400): the refusal alone
    R.refuse = true;
    main.querySelector("button[data-action='cad.validate']").click();
    await until(() => main.querySelector(".cad-result").textContent.includes("refused"), "the refusal");
    R.refused = main.querySelector(".cad-result").textContent;
    R.acts.pop();
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


@pytest.fixture(scope="module")
def t9():
    app = ui_server.App(REPO, port=0, token="t", opener=lambda p: None)
    js = T9_JS.replace("BRIDGE", json.dumps(T9_BRIDGE))
    r = _serve(app, {"/t9.html": (T9_PAGE.encode(), "text/html; charset=utf-8"), "/t9.js": (js.encode(), "text/javascript; charset=utf-8")}, "/t9.html")
    assert r["ok"], r.get("error")
    return r


def test_t9_g_b7_the_pane_lists_every_binding(t9):
    bindings = sorted(p.stem for p in (REPO / "cad" / "bindings").glob("*.yaml"))
    assert t9["list"] == bindings and bindings


def test_t9_g_b7_the_stl_drawn_has_the_sidecars_triangles_and_hash(t9):
    part = t9["state"]["part"]
    side = json.loads((REPO / "cad" / "sidecars" / f"{part}.json").read_text(encoding="utf-8"))["exports"]["stl"]
    from cad import mesh
    stl = t9["state"]["stl"]
    # The sidecar's sha256 is the canonical mesh hash (docs/schemas/cad-sidecar-1.schema.json), not the file's byte hash: memo 126b's
    # finding, and Joe's choice that the page recomputes the bridge's hash from the served bytes and shows the byte hash beside it.
    assert stl["triangles"] == side["triangles"]
    assert stl["meshSha256"] == side["sha256"] == mesh.hash_stl_file(REPO / side["path"])
    assert stl["byteSha256"] == hashlib.sha256((REPO / side["path"]).read_bytes()).hexdigest() != side["sha256"]
    assert stl["ok"] is True


def test_t9_g_b7_drift_and_work_status_come_from_the_thread(t9):
    part = t9["state"]["part"]
    derived = json.loads((REPO / "thread" / "derived" / f"{part}.json").read_text(encoding="utf-8"))
    (owner,) = [w for w in derived["work"] if "owns" in w["role"]]
    work = json.loads((REPO / "thread" / "derived" / f"{owner['id']}.json").read_text(encoding="utf-8"))["work"]
    s = t9["state"]["work"]
    assert (s["id"], s["status"], s["stamp"]) == (owner["id"], work["status"], work["stamp"])
    assert s["moved"] == [m["address"] for m in work["moved"]]
    assert work["status"] in t9["work"] and all(m["address"] in t9["work"] for m in work["moved"])


def test_t9_the_facts_sit_in_one_column_beside_the_part(t9):
    # the window showed Mass and Parameters split from their tables by a misplaced bracket
    assert t9["columns"] == [["cad-left", []], ["cad-facts", ["Thread", "Mass", "Parameters"]]]


def test_t9_g_b7_parameters_by_class_with_each_in_address_a_link(t9):
    classes = [row[1] for row in t9["params"]]
    assert classes == sorted(classes, key=["in", "dv", "dr"].index), classes  # grouped by class: in, then dv, then dr
    assert t9["inLinks"] == ["#/address/snapshot%23%2Fupper_arm_right_length"]


def test_t9_g_b7_the_cad_groups_actions_run_from_the_pane_and_fusion_down_shows_the_bridges_error_only(t9):
    part = t9["state"]["part"]
    assert t9["buttons"] == ["cad.status", "cad.validate", "cad.drift", "cad.pull", "cad.push"]
    # push goes through the same act(): the app's startAction asks Joe first, as the T3 list marks it (tests/test_ui_actions.py)
    assert t9["acts"] == [["cad.status", None], ["cad.validate", part], ["cad.drift", part], ["cad.pull", part], ["cad.push", part]]
    assert t9["result"] == "\n".join(T9_BRIDGE)  # the bridge's own words, and nothing else
    assert t9["resultAfter"] == t9["result"]  # and they survive the pane being mounted again (the window lost them after a real pull)
    assert t9["refused"] == "refused: cad.validate is running already"  # no stray "null" (the Pickers pane showed one in the window, T10)
    assert "Fusion" not in t9["resultAll"].replace(t9["result"], "")


# T10: the Pickers pane on a fixture repo: the real body and Joe's five picks tracked, one committed ledger, and a small inspect bundle in
# the cache whose meshes predate that ledger. act() is stubbed (the action and its refusals are tests/test_ui_actions.py's and
# tests/test_envelope_landmarks.py's); the picker runs in its frame under its own policy, as in the window.
T10_PICKS = {"ASIS_R": 4120, "ASIS_L": 10530, "SACRAL_MID": 1880, "EPI_MED_R": 11500, "EPI_LAT_R": 11620}
T10_PAGE = T8_PAGE.replace('<script src="/static/posing.js"></script><script src="/static/sim.js"></script><script src="/t8.js"></script>',
                           '<script src="/static/pickers.js"></script><script src="/t10.js"></script>')
T10_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = { acts: [] };
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  const kit = { h, add,
    api: async (url, opts) => { const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; } return { ok: r.ok, status: r.status, body }; },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t),
    act: (name, arg, onExit, body) => { R.acts.push([name, arg === undefined ? null : arg, body]);
      setTimeout(() => onExit(R.acts.length > 1 ? { error: "envelope.landmarks refused: not landmarks/1: ASIS_R: missing" }
        : { code: 0, stopped: false, lines: ["wrote data/makehuman/landmarks.json"], command: ["fy", "envelope", "landmarks", "--write"] }), 30); } };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 20000)) { const v = f(); if (v) return v; await sleep(40); } throw new Error("timed out: " + what); }
  try {
    await window.FreyjaPickers.render(main, { name: "pickers" }, () => true, kit);
    const V = window.FreyjaPickersView;
    await until(() => V.state().ready && V.state().bodySent, "the body handed over");
    const frame = main.querySelector("iframe.pick-frame");
    const F = () => frame.contentDocument;
    R.src = frame.getAttribute("src");
    await until(() => F().getElementById("info").textContent.startsWith("Loaded"), "the picker loaded the body");
    R.info = F().getElementById("info").textContent;
    R.warn = F().getElementById("warn").textContent;
    R.drop = F().getElementById("drop").style.display;
    R.done = [...F().querySelectorAll("#list li")].map((li) => li.classList.contains("done"));
    R.bodyRow = main.querySelector(".pick-bodyrow").textContent;
    R.fileInputs = main.querySelectorAll("input[type=file]").length;
    main.querySelector("button.pick-save").click();
    await until(() => main.querySelector(".pick-result pre"), "the save's answer");
    R.result = main.querySelector(".pick-result").textContent;
    main.querySelector("button.pick-save").click();  // the server refuses the second (the stub): the refusal alone, no stray text
    await until(() => main.querySelector(".pick-result").textContent.includes("refused"), "the refusal");
    R.refused = main.querySelector(".pick-result").textContent;
    R.bundles = [...main.querySelectorAll("[data-bundle]")].map((li) => [li.dataset.bundle, li.textContent]);
    main.querySelector("button[data-open='.']").click();
    await until(() => F().getElementById("info").textContent.startsWith("Inspect bundle"), "the picker in Inspect mode", 30000);
    R.inspectInfo = F().getElementById("info").textContent;
    R.layers = [...F().querySelectorAll("#layers label")].map((l) => l.textContent.trim());
    R.status = main.querySelector(".pick-status").textContent;
    R.state = V.state();
    // the frame ignores a message from anything but its parent on this origin: a script in the frame posts a body to the frame itself,
    // which changes nothing (a message the parent's own script posts has the parent as its source, so it must come from another window)
    const s = F().createElement("script");
    s.src = "/t10-foreign.js";
    F().body.append(s);
    await until(() => F().body.dataset.foreignPosted, "the frame's own message");
    await sleep(300);
    R.afterForeign = F().getElementById("info").textContent;
    // back to picking: the body again
    main.querySelector("button.pick-load").click();
    await until(() => F().getElementById("info").textContent.startsWith("Loaded"), "the body again");
    R.layersAfter = F().querySelectorAll("#layers label").length;
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


def _t10_bundle(d):
    tri = "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n"
    plane = {"name": "HJC plane", "y_dm": 0.5, "frame": "original"}
    insp = {"schema": "inspect-bundle/1", "meshes": {"original": "original.obj", "conformed": "conformed.obj", "envelope": "envelope_t5.obj", "shell_mm": 5.0},
            "joint_centres": {"original": {"hjc": [0, 0.9, 0]}, "conformed": {"hjc": [0, 0.9, 0]}},
            "axes": {"original": {"thigh": [[0, 0.9, 0], [0, 0.5, 0]]}, "conformed": {"thigh": [[0, 0.9, 0], [0, 0.5, 0]]}},
            "cut_planes": {"original": [plane], "conformed": [plane]}, "hip_zone": {f: {"y_top_dm": 0.9, "y_bottom_dm": 0.5} for f in ("original", "conformed")},
            "feature_levels": {"original": [plane]}, "ansur_slabs": {f: [{"name": "crotch", "y_lo_dm": 0.7, "y_hi_dm": 0.8}] for f in ("original", "conformed")},
            "oracle_shapes": [], "registration": {"stretch": {"thigh": 1.01, "shank": 1.02, "foot": 1.0}}, "free_space": {}}
    d.mkdir(parents=True)
    for name in ("original.obj", "conformed.obj", "envelope_t5.obj"):
        (d / name).write_text(tri, encoding="utf-8", newline="\n")
    (d / "inspect.json").write_text(json.dumps(insp), encoding="utf-8", newline="\n")
    for f in d.iterdir():
        os.utime(f, (1_000_000, 1_000_000))


@pytest.fixture(scope="module")
def t10(tmp_path_factory):
    root = make(tmp_path_factory.mktemp("t10") / "r", {"rm.root": {"title": "Freyja walks"}})
    (root / "data" / "makehuman").mkdir(parents=True)
    shutil.copyfile(REPO / "data" / "makehuman" / "freyja-body-v3.obj", root / "data" / "makehuman" / "freyja-body-v3.obj")
    lm = {"schema": "landmarks/1", "topology": 13380, "landmarks": {k: {"vertex": v} for k, v in T10_PICKS.items()}}
    (root / "data" / "makehuman" / "landmarks.json").write_text(json.dumps(lm, indent=2) + "\n", encoding="utf-8", newline="\n")
    (root / "data" / "envelope").mkdir(parents=True)
    (root / "data" / "envelope" / "thigh_R.yaml").write_text("inputs_sha256_12: 0123456789ab\n", encoding="utf-8", newline="\n")
    for args in (("init", "-q"), ("config", "user.email", "t@example.com"), ("config", "user.name", "t"), ("config", "core.autocrlf", "false"),
                 ("add", "data", "roadmap"), ("commit", "-q", "-m", "fixture")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    os.utime(root / "data" / "envelope" / "thigh_R.yaml", (2_000_000, 2_000_000))
    _t10_bundle(root / "data" / "envelope" / "cache" / "inspect")
    app = ui_server.App(root, port=0, token="t", opener=lambda p: None)
    foreign = b'window.postMessage({ type: "body", obj: "v 0 0 0\\n" }, location.origin); document.body.dataset.foreignPosted = "1";'
    r = _serve(app, {"/t10.html": (T10_PAGE.encode(), "text/html; charset=utf-8"), "/t10.js": (T10_JS.encode(), "text/javascript; charset=utf-8"),
                     "/t10-foreign.js": (foreign, "text/javascript; charset=utf-8")}, "/t10.html")
    assert r["ok"], r.get("error")
    return r


def test_t10_g_b8_the_picker_opens_in_the_pane_on_the_repos_body_with_no_file_dialog(t10):
    assert t10["src"] == "/pickers/landmark/"
    assert t10["info"].startswith("Loaded 13380 vertices") and t10["warn"] == "" and t10["drop"] == "none"
    assert t10["fileInputs"] == 0
    assert "data/makehuman/freyja-body-v3.obj, 13380 vertices" in t10["bodyRow"]
    assert t10["done"] == [True] * 5  # Joe's tracked picks, handed over with the body


def test_t10_g_b8_save_hands_the_pickers_own_document_to_the_landmarks_action(t10):
    (name, arg, body), second = t10["acts"]
    assert second == t10["acts"][0]
    assert t10["refused"] == "refused: envelope.landmarks refused: not landmarks/1: ASIS_R: missing"  # the window showed "null" after it
    assert (name, arg) == ("envelope.landmarks", None)
    assert body == {"schema": "landmarks/1", "topology": 13380, "landmarks": {k: {"vertex": v} for k, v in T10_PICKS.items()}}
    assert "fy envelope landmarks --write" in t10["result"] and "exit 0" in t10["result"] and "wrote data/makehuman/landmarks.json" in t10["result"]


def test_t10_g_b8_the_inspect_pane_lists_the_bundle_and_says_it_is_older_than_the_ledgers(t10):
    ((bid, text),) = t10["bundles"]
    assert bid == "."
    assert "data/envelope/cache/inspect/" in text and "4 files" in text
    assert "Stale: older than the committed ledgers" in text and "data/envelope/thigh_R.yaml" in text and "fy envelope build" in text


def test_t10_g_b8_a_bundle_loads_into_the_pickers_inspect_mode_from_the_cache(t10):
    assert t10["inspectInfo"].startswith("Inspect bundle: stretch thigh 1.0100, shank 1.0200, foot 1.0000")
    assert t10["layers"][:3] == ["original mesh", "conformed mesh", "envelope, shell 5 mm (thigh, shank, foot)"]
    assert t10["state"]["loaded"] == {"kind": "bundle", "id": ".", "files": 4, "stale": True}
    assert "stale" in t10["status"]
    assert t10["afterForeign"] == t10["inspectInfo"]  # a message not from its parent is ignored
    assert t10["layersAfter"] == 0  # the body again: Inspect mode cleared, picking back


def test_t10_g_b9_the_pane_mounts_into_the_element_it_is_given(t10):
    assert t10["state"]["errors"] == []


# T11: the Tools menu's Tests page over a fixture .fy-cache/ (tests/test_ui_testsview.py's), act() stubbed.
T11_PAGE = T8_PAGE.replace('<script src="/static/posing.js"></script><script src="/static/sim.js"></script><script src="/t8.js"></script>',
                           '<script src="/static/tools.js"></script><script src="/t11.js"></script>')
T11_JS = T10_JS.split("  try {", 1)[0].replace("R.acts.push([name, arg === undefined ? null : arg, body]);", "R.acts.push([name, arg === undefined ? null : arg]); return;") + r"""
  try {
    await window.FreyjaTools.render(main, { name: "tools", tool: "tests" }, () => true, kit);
    await until(() => main.querySelector(".tests-table"), "the table");
    R.head = main.querySelector(".sec-tools h1").textContent;
    R.summary = main.querySelector(".tests-summary").textContent;
    R.rows = [...main.querySelectorAll(".tests-table tbody tr")].map((tr) => [tr.className, [...tr.children].map((td) => td.textContent.trim())]);
    R.lastAll = main.querySelector(".tests-last").textContent;
    R.holes = main.querySelector(".tests-holes") && main.querySelector(".tests-holes").textContent;
    main.querySelector("button.tests-run").click();
    await window.FreyjaTools.render(main.appendChild(document.createElement("div")), { name: "tools" }, () => true, kit);
    R.list = [...main.querySelectorAll(".tlist a")].map((a) => a.getAttribute("href"));
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


@pytest.fixture(scope="module")
def t11(tmp_path_factory):
    from test_ui_testsview import _root
    root = _root(tmp_path_factory.mktemp("t11"), holes="TRACE HOLE tests/test_x.py::a: its file's record held\n")
    app = ui_server.App(root, port=0, token="t", opener=lambda p: None)
    r = _serve(app, {"/t11.html": (T11_PAGE.encode(), "text/html; charset=utf-8"), "/t11.js": (T11_JS.encode(), "text/javascript; charset=utf-8")}, "/t11.html")
    assert r["ok"], r.get("error")
    return r


def test_t11_the_tests_page_lists_each_files_last_outcome_failing_first(t11):
    assert t11["head"] == "Tests"
    files = [cells[0] for _, cells in t11["rows"]]
    assert files == ["tests/test_broken.py", "tests/test_shell.py", "tests/test_slow.py", "tests/test_browser.py", "tests/test_fast.py"]
    cls, broken = t11["rows"][0]
    assert "tests-bad" in cls and broken[1:5] == ["1", "2", "0", "3.0"]  # passed, failed and error, skipped, wall
    assert "child process: cmd" in t11["rows"][1][1][5] and "ui-browser" in t11["rows"][3][1][5]
    assert "5 files, 9 tests: 5 passed, 2 failed, 1 skipped, 1 xfailed" in t11["summary"] and "1 file the tracer cannot follow" in t11["summary"]


def test_t11_the_tests_page_names_the_last_full_run_and_its_holes_and_starts_only_the_test_action(t11):
    assert "fy test --all at e591e856d780: 3 tests, 1 failed" in t11["lastAll"]
    assert "TRACE HOLE tests/test_x.py::a" in t11["holes"]
    assert t11["acts"] == [["test", None]]  # the T3 action; the app asks first, as the list marks it
    assert "#/tools/tests" in t11["list"]


# ---- Body mesh brief 1, T4: the MakeHuman body skinned in the sim pane (G-A6, G-A9)
# A fixture repo with the real model and the real skin file, one run of three poses recorded at 62.5 Hz (stride 1): the model's initial pose and
# two with every joint set (seeded, as G-B4's). The page renders the pane three times: with the skin served as it is, with the skin said to be
# built on another model, and with no skin.

SKIN_IDX_N = 20
SKIN_PAGE = T8_PAGE.replace("/t8.js", "/skin.js")
SKIN_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = {};
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  let skinMode = "served";
  const kit = { h, add,
    api: async (url, opts) => {
      if (url === "/api/ui/actions") return { ok: true, status: 200, body: { actions: [], sets: { scenario: [] }, runs: [] } };
      const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; }
      if (url === "/api/ui/sim/skin" && skinMode === "other" && body) body = { ...body, same_model: false, model_sha256: "f".repeat(64) };
      if (url === "/api/ui/sim/skin" && skinMode === "none") return { ok: false, status: 404, body: { error: "not found: sim/models/freyja_skin.json; run `fy envelope skin`" } };
      return { ok: r.ok, status: r.status, body };
    },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t),
    act: () => {} };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 20000)) { const v = f(); if (v) return v; await sleep(40); } throw new Error("timed out: " + what); }
  const texts = (sel) => [...main.querySelectorAll(sel)].map((e) => e.textContent.trim());
  const IDX = INDICES;
  try {
    let live = true;
    await window.FreyjaSim.render(main, { name: "sim", id: "RUN" }, () => live, kit);
    const V = await until(() => window.FreyjaSimView && window.FreyjaSimView.state().ready && window.FreyjaSimView, "ready");
    R.start = V.state();
    R.options = [...main.querySelectorAll("select.sim-bodysel option")].map((o) => [o.value, o.disabled]);
    V.body("mesh");
    R.frames = [];
    for (let i = 0; i < 3; i++) {
      V.seek(i);
      await until(() => V.state().posedI === i, "posed " + i);
      R.frames.push(V.skinVertices(IDX));
    }
    R.mesh = V.state();
    V.body("both");
    R.both = V.state();
    R.banners = texts(".banner");
    live = false; main.replaceChildren();
    skinMode = "other";
    let live2 = true;
    await window.FreyjaSim.render(main, { name: "sim", id: "RUN" }, () => live2, kit);
    const V2 = await until(() => window.FreyjaSimView && window.FreyjaSimView !== V && window.FreyjaSimView.state().ready && window.FreyjaSimView, "ready 2");
    R.other = { banners: texts(".banner"), state: V2.state() };
    live2 = false; main.replaceChildren();
    skinMode = "none";
    let live3 = true;
    await window.FreyjaSim.render(main, { name: "sim", id: "RUN" }, () => live3, kit);
    const V3 = await until(() => window.FreyjaSimView && window.FreyjaSimView !== V2 && window.FreyjaSimView.state().ready && window.FreyjaSimView, "ready 3");
    R.none = { options: [...main.querySelectorAll("select.sim-bodysel option")].map((o) => [o.value, o.disabled, o.title || ""]), state: V3.state() };
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""


@pytest.fixture(scope="module")
def skin_page(tmp_path_factory):
    import mujoco
    import numpy as np
    sys.path.insert(0, str(REPO / "sim" / "scripts"))
    import simrun
    tmp = tmp_path_factory.mktemp("skin")
    root = make(tmp / "r", {"rm.root": {"title": "Freyja walks"}})
    (root / "sim" / "models").mkdir(parents=True)
    xml = (REPO / "sim" / "models" / "freyja.xml").read_bytes()
    (root / "sim" / "models" / "freyja.xml").write_bytes(xml)
    (root / "sim" / "models" / "freyja_skin.json").write_bytes((REPO / "sim" / "models" / "freyja_skin.json").read_bytes())
    frames, m, _ = _frames(REPO / "sim" / "models" / "freyja.xml")
    qpos = np.array([f["qpos"] for f in frames])
    names = simrun.qpos_names(m)
    dt = 0.016  # 62.5 Hz recorded, so the pane's 60 Hz is every frame (stride 1)
    t = np.arange(3) * dt
    hinges = [n for n in names if not n.startswith("joint0")]
    q = qpos[:, [names.index(n) for n in hinges]]
    run_id = "20261216-0900-skin_fixture"
    d = root / "sim" / "runs" / run_id
    d.mkdir(parents=True)
    (d / "summary.json").write_text(json.dumps({"schema": "run-summary/1", "run_id": "run." + run_id, "scenario": {"name": "skin_fixture", "params": {}},
                                                "outcome": "completed", "duration_s": 3 * dt, "timestep_s": dt, "support": "ground",
                                                "model_sha256": hashlib.sha256(xml).hexdigest()}), encoding="utf-8")
    np.savez_compressed(d / "raw.npz", t=t, q=q, qd=np.zeros_like(q), tau=np.zeros_like(q), joint_names=np.array(hinges), qpos=qpos, qpos_names=np.array(names))
    skin = json.loads((REPO / "sim" / "models" / "freyja_skin.json").read_text(encoding="utf-8"))
    idx = np.random.default_rng(11).choice(skin["vertices"], SKIN_IDX_N, replace=False).tolist()
    app = ui_server.App(root, port=0, token="t", opener=lambda p: None)
    js = SKIN_JS.replace("RUN", run_id).replace("INDICES", json.dumps(idx))
    r = _serve(app, {"/skin.html": (SKIN_PAGE.encode(), "text/html; charset=utf-8"), "/skin.js": (js.encode(), "text/javascript; charset=utf-8")}, "/skin.html")
    assert r["ok"], r.get("error")
    return r, qpos, idx, skin, m


def _reference_skin(skin, m, qpos, idx):
    """Linear blend skinning in Python from the skin file and Python MuJoCo's body poses: v = sum_j w_j (xpos_b + R_b (rest - bind_b))."""
    import mujoco
    import numpy as np
    d = mujoco.MjData(m)
    d.qpos[:] = qpos
    mujoco.mj_kinematics(m, d)
    rest = np.array(skin["rest_m"]).reshape(-1, 3)
    si, sw = np.array(skin["skin_index"]).reshape(-1, 4), np.array(skin["skin_weight"]).reshape(-1, 4)
    out = []
    for v in idx:
        p = np.zeros(3)
        for j in range(4):
            if sw[v, j] > 0:
                b = si[v, j] + 1  # the file's bodies are MuJoCo's after the world body (G-A5)
                R = np.zeros(9)
                mujoco.mju_quat2Mat(R, d.xquat[b])
                p += sw[v, j] * (d.xpos[b] + R.reshape(3, 3) @ (rest[v] - np.array(skin["bodies"][si[v, j]]["bind_m"])))
        out.append(p)
    return np.array(out)


def test_body_mesh_g_a6_the_pane_skins_the_mesh_as_the_python_reference_does(skin_page):
    """G-A6: for three frames, 20 seeded vertices as the pane skins them (three.js's SkinnedMesh on the worker's body poses) equal linear blend
    skinning in Python from the skin file and Python MuJoCo's xpos and xquat on the same qpos, within 0.01 mm (G-B4's tolerance: chosen for
    display, three orders below what is visible; both sides float64 except the mesh's float32 attributes, about 1e-7 m)."""
    import numpy as np
    r, qpos, idx, skin, m = skin_page
    worst = 0.0
    for f in range(3):
        want = _reference_skin(skin, m, qpos[f], idx)
        got = np.array(r["frames"][f])
        worst = max(worst, float(np.abs(got - want).max()))
    print(f"G-A6: worst component difference {worst * 1000:.6f} mm over 3 frames x {len(idx)} vertices")
    assert worst < 1e-5, worst
    assert r["mesh"]["skinned"] and r["mesh"]["body"] == "mesh" and r["mesh"]["drawn"]


def test_body_mesh_g_a9_the_pane_opens_in_primitives_and_offers_mesh_and_both(skin_page):
    r = skin_page[0]
    assert r["start"]["body"] == "primitives"
    assert r["options"] == [["primitives", False], ["mesh", False], ["both", False]]
    assert r["both"]["body"] == "both"
    assert not any("skin" in b for b in r["banners"]), r["banners"]  # the skin was built on this model: no banner


def test_body_mesh_t4_a_skin_built_on_another_model_is_named_and_still_drawn(skin_page):
    o = skin_page[0]["other"]
    assert any("fy envelope skin" in b and "ffffffffffff" in b for b in o["banners"]), o["banners"]
    assert o["state"]["skinned"]


def test_body_mesh_t4_with_no_skin_mesh_and_both_are_disabled_and_say_why(skin_page):
    n = skin_page[0]["none"]
    assert [o[:2] for o in n["options"]] == [["primitives", False], ["mesh", True], ["both", True]]
    assert all("fy envelope skin" in o[2] for o in n["options"][1:]), n["options"]
    assert n["state"]["body"] == "primitives" and not n["state"]["skinned"]


# ---- Body mesh brief 1, T6: gait replays in the pane (G-B2's pane half, G-B3's pane half)
# A fixture repo with the real model and skin, one run and one replay pair as `fy gait replay` writes it: 3 strides of 0.4 s at 500 Hz, the
# root walking +x at 1.4 m/s, the right hip and knee swinging. The page opens the replay, reads the run list and the banners, plays at 4x
# and watches the cursor pass the last frame and come round to the first while still playing.

REPLAY_JS = r"""
(async () => {
  const out = document.getElementById("out"), main = document.getElementById("main");
  const R = {};
  function add(p, ...kids) { for (const c of kids.flat(Infinity)) if (c !== null && c !== undefined && c !== false) p.append(c.nodeType ? c : document.createTextNode(String(c))); return p; }
  function h(tag, attrs, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (v === null || v === undefined || v === false) continue;
      if (k.startsWith("on") && typeof v === "function") e.addEventListener(k.slice(2), v); else e.setAttribute(k, v === true ? "" : v);
    }
    return add(e, ...kids);
  }
  const kit = { h, add,
    api: async (url, opts) => {
      if (url === "/api/ui/actions") return { ok: true, status: 200, body: { actions: [], sets: { scenario: [] }, runs: [] } };
      const r = await fetch(url, opts); let body = null; try { body = await r.json(); } catch (e) { body = null; }
      return { ok: r.ok, status: r.status, body };
    },
    section: (cls, ...k) => h("div", { class: "page " + cls }, ...k),
    pageHead: (t, sub, ...x) => h("header", null, h("h1", null, t), sub ? h("div", { class: "sub" }, sub) : null, ...x),
    banner: (t, info) => h("div", { class: "banner" + (info ? " info" : "") }, t),
    act: () => {} };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(f, what, ms) { const t0 = performance.now(); while (performance.now() - t0 < (ms || 20000)) { const v = f(); if (v) return v; await sleep(20); } throw new Error("timed out: " + what); }
  const texts = (sel) => [...main.querySelectorAll(sel)].map((e) => e.textContent.trim());
  try {
    await window.FreyjaSim.render(main, { name: "sim", id: "REPLAY" }, () => true, kit);
    const V = await until(() => window.FreyjaSimView && window.FreyjaSimView.state().ready && window.FreyjaSimView, "ready");
    R.start = V.state();
    R.runs = [...main.querySelectorAll(".sim-runs > ol a[data-run]")].map((a) => a.dataset.run);
    R.replays = [...main.querySelectorAll(".sim-replays a[data-run]")].map((a) => [a.dataset.run, a.textContent.trim(), a.getAttribute("aria-current")]);
    R.banners = texts(".banner");
    V.body("mesh");
    V.speed(4);
    V.play();
    await until(() => V.state().i >= V.state().n - 4, "near the end", 20000);
    await until(() => V.state().i < 8, "round to the start", 20000);
    R.looped = V.state();
    V.pause();
    R.ok = true;
  } catch (e) { R.ok = false; R.error = String(e && e.stack || e); }
  out.textContent = JSON.stringify(R);
})();
"""
REPLAY_PAGE = T8_PAGE.replace("/t8.js", "/replay.js")


@pytest.fixture(scope="module")
def replay_page(tmp_path_factory):
    import numpy as np
    sys.path.insert(0, str(REPO / "sim" / "scripts"))
    import mujoco
    import simrun
    tmp = tmp_path_factory.mktemp("replay")
    root = make(tmp / "r", {"rm.root": {"title": "Freyja walks"}})
    (root / "sim" / "models").mkdir(parents=True)
    xml = (REPO / "sim" / "models" / "freyja.xml").read_bytes()
    (root / "sim" / "models" / "freyja.xml").write_bytes(xml)
    (root / "sim" / "models" / "freyja_skin.json").write_bytes((REPO / "sim" / "models" / "freyja_skin.json").read_bytes())
    m = mujoco.MjModel.from_xml_path(str(REPO / "sim" / "models" / "freyja.xml"))
    names = simrun.qpos_names(m)
    sha = hashlib.sha256(xml).hexdigest()
    n, dt = 600, 0.002
    t = np.arange(n) * dt
    qpos = np.tile(m.qpos0, (n, 1))
    qpos[:, 0] += 1.4 * t
    qpos[:, names.index("hip_fe_right")] = 0.4 * np.sin(2 * np.pi * t / 0.4)
    qpos[:, names.index("knee_right")] = 0.5 + 0.5 * np.sin(2 * np.pi * t / 0.4)
    hinges = [x for x in names if not x.startswith("joint0")]
    q = qpos[:, [names.index(x) for x in hinges]]
    d = root / "sim" / "gait" / "20261212-1436-walk_treadmill" / "replay"
    d.mkdir(parents=True)
    np.savez_compressed(d / "1p4-AB16-s18.npz", t=t, qpos=qpos, qpos_names=np.array(names), joint_names=np.array(hinges), q=q, qd=np.gradient(q, dt, axis=0))
    label = "gait replay: kinematics only, no contact forces"
    (d / "1p4-AB16-s18.json").write_text(json.dumps({
        "schema": "gait-replay/1", "spec": "walk_treadmill", "gait_id": "gait.20261212-1436-walk_treadmill", "speed_mps": 1.4, "subject": "AB16",
        "stride_index": 18, "strides": 3, "stride_s": 0.4, "timestep_s": dt, "frames": n, "duration_s": n * dt, "model_sha256": sha,
        "kinematics_only": True, "label": label, "note": [label + ": no contact solver ran and no contact forces were recorded",
                                                          "treadmill: the cycle has no forward progression, so the replay adds speed times t (1.4 m/s) to the root's x"],
        "attribution": "Data: Camargo, Ramanathan, Flanagan & Young (2021), CC BY 4.0."}), encoding="utf-8")
    run_id = "20261216-0900-stand_fixture"
    rd = root / "sim" / "runs" / run_id
    rd.mkdir(parents=True)
    (rd / "summary.json").write_text(json.dumps({"schema": "run-summary/1", "run_id": "run." + run_id, "scenario": {"name": "stand_fixture", "params": {}},
                                                 "outcome": "completed", "duration_s": 3 * dt, "timestep_s": dt, "support": "ground", "model_sha256": sha}), encoding="utf-8")
    np.savez_compressed(rd / "raw.npz", t=t[:3], q=q[:3], qd=np.zeros_like(q[:3]), tau=np.zeros_like(q[:3]), joint_names=np.array(hinges), qpos=qpos[:3], qpos_names=np.array(names))
    app = ui_server.App(root, port=0, token="t", opener=lambda p: None)
    js = REPLAY_JS.replace("REPLAY", "20261212-1436-walk_treadmill.replay.1p4-AB16-s18")
    r = _serve(app, {"/replay.html": (REPLAY_PAGE.encode(), "text/html; charset=utf-8"), "/replay.js": (js.encode(), "text/javascript; charset=utf-8")}, "/replay.html")
    assert r["ok"], r.get("error")
    return r


def test_body_mesh_t6_g_b2_the_pane_lists_replays_beside_the_runs_and_says_kinematics_only(replay_page):
    r = replay_page
    rid = "20261212-1436-walk_treadmill.replay.1p4-AB16-s18"
    assert r["runs"] == ["20261216-0900-stand_fixture"]
    (got, text, current), = r["replays"]
    assert got == rid and current == "page" and "walk_treadmill" in text and "1.4 m/s" in text and "AB16" in text
    assert "kinematics only, no contact forces" in text
    assert any("gait replay: kinematics only, no contact forces" in b and "no contact solver ran" in b for b in r["banners"]), r["banners"]
    assert not any("root was not recorded" in b for b in r["banners"])
    assert r["start"]["id"] == rid and r["start"]["n"] == 75 and r["start"]["stride"] == 8 and r["start"]["rootRecorded"] is True


def test_body_mesh_t6_g_b3_the_pane_loops_a_replay(replay_page):
    """G-B3's pane half: played, a replay comes round from its last frame to its first and keeps playing; the mesh is drawn over it."""
    s = replay_page["looped"]
    assert s["playing"] is True and s["i"] < 8 and s["loop"] is True and s["body"] == "mesh" and s["skinned"] is True
