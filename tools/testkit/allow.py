"""
The children the tracer cannot follow into that a test file may still start and stay traceable (test economy brief 1, Amendment 2, AB4).

The tracer records every child process it cannot follow (not Python, not git) with its whole argv; deps.record admits it when an entry here
lists the test file and its argv matches the entry, and makes the file untraceable otherwise. An entry is admitted only when its reason
holds: the child reads nothing from the repo except what the traced test process wrote for it outside the repo, or reads no repo file at
all. A child that matches no entry, or matches but names a path inside the repo anywhere in its argv, keeps its file untraceable.

Matching: `exe` is a regular expression fullmatched against the executable's name (lowercase, without .exe); `args` is a tuple of regular
expressions, one per argument after the executable, each fullmatched, the count exact. This file is under tools/testkit, so it is in every
record's base key: an edit to it selects every file.

Since Amendment 3, AC1, run_page (tests/test_ui_harness.py) and the viewers' dump_dom pages (tests/test_roadmap_viewer.py and
tests/test_roadmap_viewer_ui.py) inline the repo scripts the traced process reads, so every browser page is a temporary file and the browser
entries cover all of these files (memo 89 finding 1 had kept 9 of them out). tests/test_testkit.py checks that no file of an entry turns a repo
path into a file:// URI.

tests/test_workbench.py (workbench brief 1, memo 126 decision 2) has an entry of its own, ui-browser-served: besides app_page's temporary
pages, its browser loads pages a server in the traced process serves on 127.0.0.1, so the traced process reads every repo file the browser
sees. tests/test_testkit.py checks that its pages come only from there.

Not admitted: tests/test_roadmap_refs_query.py's cmd and fyedit, and tests/test_thread_validate.py's `python -I` (AB4 item 5).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path


@dataclass(frozen=True)
class Child:
    name: str
    files: tuple    # repo-relative POSIX paths of the test files the entry covers (fnmatch patterns)
    exe: str        # regular expression over the executable's name
    args: tuple     # one regular expression per argument
    reason: str     # one line


BROWSERS = r"msedge|chrome|chromium|chromium-browser|google-chrome|google-chrome-stable"

# Every file that starts tests/test_ui_harness.py's browser (its records before AB4 named msedge as a child).
UI_BROWSER_FILES = tuple(f"tests/test_ui_{n}.py" for n in (
    "bodypage", "browser", "data", "files", "graph", "home", "impact", "library", "lineage", "linked", "linker", "logic", "pages", "record",
    "render", "schemas", "why"))
# tests/test_roadmap_viewer.py's dump_dom, used by these three.
DUMP_DOM_FILES = ("tests/test_landmark_picker.py", "tests/test_roadmap_viewer.py", "tests/test_roadmap_viewer_ui.py")
# The harness's browser pointed also at a server in the traced process (workbench brief 1; memo 126, decision 2).
SERVED_BROWSER_FILES = ("tests/test_workbench.py",)
BROWSER_ARGS = ("--headless", "--disable-gpu", "--no-sandbox", "--user-data-dir=.+", "--remote-debugging-port=0", "--allow-file-access-from-files",
                r"--window-size=\d+,\d+", "--no-first-run", "--no-default-browser-check", "about:blank")

PROFILE_PS = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name='$env:FY_UI_EXE'\" | "
              "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:FY_UI_PROFILE) } | "
              "ForEach-Object { $n++; if ($env:FY_UI_KILL -eq '1') { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }; $n")

ALLOWED = (
    Child("ui-browser", UI_BROWSER_FILES, BROWSERS, BROWSER_ARGS,
          "the UI harness's headless browser, started on about:blank; it loads only pages the traced process writes to a temporary "
          "directory (app_page from App.handle's responses, run_page with the repo scripts inline), so it reads no repo file"),
    Child("ui-browser-served", SERVED_BROWSER_FILES, BROWSERS, BROWSER_ARGS,
          "the same browser, also pointed at http://127.0.0.1 where the traced process serves App.handle itself (tests/test_workbench.py's "
          "_serve), so every repo file it sees was read by the traced process; it opens no repo file"),
    Child("ui-profile-processes", UI_BROWSER_FILES + SERVED_BROWSER_FILES, "powershell", ("-NoProfile", "-NonInteractive", "-Command", re.escape(PROFILE_PS)),
          "tests/test_ui_harness.py's profile_processes: lists (and may stop) the browser processes of one profile through "
          "Get-CimInstance; it opens no file"),
    Child("taskkill-by-pid", UI_BROWSER_FILES + DUMP_DOM_FILES + SERVED_BROWSER_FILES, "taskkill", ("/F", "/T", "/PID", r"\d+"),
          "kills a process tree by its id when the headless browser hangs; it opens no file"),
    Child("dump-dom-inline-page", DUMP_DOM_FILES, "powershell",
          ("-NoProfile", "-NonInteractive", "-Command",
           r'\$p = Start-Process -FilePath "[^"]*[\\/](?:' + BROWSERS + r')(?:\.exe)?" -ArgumentList "--headless","--disable-gpu","--no-sandbox",'
           r'"--user-data-dir=[^"]+","--allow-file-access-from-files","--window-size=\d+,\d+","--virtual-time-budget=\d+","--dump-dom",'
           r'"file:///[^"]+/(?:h|harness|ui)\.html" -RedirectStandardOutput "[^"]+" -RedirectStandardError "[^"]+" -Wait -PassThru '
           r'-NoNewWindow; exit \$p\.ExitCode'),
          "dump_dom's launcher runs the headless browser on a page the traced process wrote to its temporary directory with every repo "
          "script inline (the picker's helper block, or the viewer's scripts through inline_script); the page loads nothing by src or href"),
)


def _names_repo(argv, root) -> bool:
    """Whether any argument names a path inside the repo, as a path or as a file:// URI (compared without case on Windows)."""
    r = os.path.normcase(os.path.abspath(str(root)))
    uri = Path(os.path.abspath(str(root))).as_uri()
    uri = uri.lower() if os.name == "nt" else uri
    for a in argv:
        if r in os.path.normcase(a) or uri in (a.lower() if os.name == "nt" else a):
            return True
    return False


def admitted(own: str, name: str, argv, root):
    """The entry that admits this child of the test file `own` (repo-relative POSIX), or None."""
    args = list(argv[1:])
    for e in ALLOWED:
        if not any(fnmatchcase(own, f) for f in e.files):
            continue
        if not re.fullmatch(e.exe, name) or len(args) != len(e.args):
            continue
        if all(re.fullmatch(p, a, re.S) for p, a in zip(e.args, args)) and not _names_repo(args, root):
            return e
    return None
