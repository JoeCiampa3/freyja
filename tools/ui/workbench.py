"""
`fy workbench [--build] [--port N]`: the launcher of the workbench's desktop shell (docs/briefs/architecture/workbench-brief1.md, T1).

The shell is the Tauri crate in tools/workbench/. This module finds its build, rebuilds it when one of its inputs is newer than the build
(or when asked), and starts it detached on this repo; the shell then starts `fy ui --port 0 --no-browser` itself, reads the port from the
line the server prints and opens the window. A second start for a repo whose workbench is open brings that window to the front instead
(the shell decides that, not this module). Nothing here reads or writes a repo file except the shell's own build output under
tools/workbench/target/ (gitignored), through cargo.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

CRATE = Path("tools") / "workbench"
EXE = "freyja-workbench.exe" if os.name == "nt" else "freyja-workbench"
# What the build compiles into the shell. vendor/ is served by `fy ui`, README.md is read by people and claude-tab-prompt.md by the Claude
# tab's session when it starts: none needs a rebuild. The Claude tab's command and capability are compiled in (src/claude.rs).
BUILD_INPUTS = ("Cargo.toml", "Cargo.lock", "build.rs", "tauri.conf.json", "claude-tab.json", "claude-tab-capability.json")
BUILD_DIRS = ("src", "capabilities", "icons")
DETACHED = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == "nt" else 0
BREAKAWAY = 0x01000000 if os.name == "nt" else 0  # CREATE_BREAKAWAY_FROM_JOB: leave the starting terminal's job, where it allows that


def exe_path(root) -> Path:
    return Path(root) / CRATE / "target" / "release" / EXE


def build_argv() -> list:
    """A release build of the shell with no installer (`bundle.active` is false too)."""
    return ["cargo", "tauri", "build", "--no-bundle"]


def launch_argv(root, exe, port=None) -> list:
    return [str(exe), "--root", str(root)] + (["--port", str(port)] if port is not None else [])


def _inputs(crate: Path):
    for name in BUILD_INPUTS:
        p = crate / name
        if p.is_file():
            yield p
    for d in BUILD_DIRS:
        if (crate / d).is_dir():
            yield from (p for p in (crate / d).rglob("*") if p.is_file())


def needs_build(crate, exe) -> bool:
    """True when the shell has no build, or one of its inputs changed after the build was made (by modification time)."""
    exe = Path(exe)
    if not exe.is_file():
        return True
    built = exe.stat().st_mtime_ns
    return any(p.stat().st_mtime_ns > built for p in _inputs(Path(crate)))


def start(root, crate=None, exe=None, build=False, port=None, say=print) -> int:
    root = Path(root)
    crate = Path(crate) if crate else root / CRATE
    exe = Path(exe) if exe else exe_path(root)
    if build or needs_build(crate, exe):
        if shutil.which("cargo") is None:
            say("fy workbench: the shell needs a build and cargo is not on PATH. Install Rust (rustup, MSVC toolchain) and then, once, "
                "`cargo install --locked tauri-cli --version ^2`; tools/workbench/README.md lists what the PC needs.")
            return 1
        say(f"fy workbench: building the shell in {CRATE.as_posix()}/ ({' '.join(build_argv())}); the first build takes a few minutes")
        done = subprocess.run(build_argv(), cwd=crate, check=False)
        if done.returncode != 0:
            say(f"fy workbench: the build failed (exit {done.returncode}, above). If cargo says `no such command: tauri`, install it once with "
                "`cargo install --locked tauri-cli --version ^2`.")
            return 1
        if not exe.is_file():
            say(f"fy workbench: the build finished but {exe} is not there")
            return 1
    argv = launch_argv(root, exe, port)
    try:
        subprocess.Popen(argv, cwd=root, creationflags=DETACHED | BREAKAWAY, close_fds=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:  # the terminal's job does not allow breakaway: start inside it
        subprocess.Popen(argv, cwd=root, creationflags=DETACHED, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    say("fy workbench: the window opens in a few seconds; if this repo's workbench is already open, it comes to the front instead")
    return 0


def main(argv=None, default_root=None) -> int:
    ap = argparse.ArgumentParser(prog="fy workbench", description="the workbench: the app over the repo in a desktop window (tools/workbench)")
    ap.add_argument("--build", action="store_true", help="rebuild the shell first, even when its build is newer than its inputs")
    ap.add_argument("--port", type=int, default=None, metavar="N", help="the server's port (default: a free one)")
    ns = ap.parse_args(argv)
    if ns.port is not None and not 0 <= ns.port <= 65535:
        ap.error("--port is a port number from 0 to 65535")
    return start(Path(default_root), build=ns.build, port=ns.port)
