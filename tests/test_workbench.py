"""
The workbench's desktop shell (docs/briefs/architecture/workbench-brief1.md).

T0, dependencies and layout: the crate in tools/workbench/ depends on exactly the crates T0 lists (Joe approved them by committing the brief;
any other is a stop-and-ask), its Cargo.lock is tracked, its build directory is ignored, and every vendored file in tools/workbench/vendor/ is
recorded in VENDORED.md with its version, licence and sha256, which this file checks against the bytes.

Run from the repo root:
    python -m pytest tests/test_workbench.py
"""
import hashlib
import re
import subprocess
import tomllib

from rmhelp import REPO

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
