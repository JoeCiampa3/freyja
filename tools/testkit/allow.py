"""
The children the tracer cannot follow into that a test file may still start and stay traceable (test economy brief 1, Amendment 2, AB4).

The tracer records every child process it cannot follow (not Python, not git) with its whole argv; deps.record admits it when an entry here
lists the test file and its argv matches the entry, and makes the file untraceable otherwise. An entry is admitted only when its reason
holds: the child reads nothing from the repo except what the traced test process wrote for it outside the repo, or reads no repo file at
all. A child that matches no entry, or matches but names a path inside the repo anywhere in its argv, keeps its file untraceable.

Matching: `exe` is a regular expression fullmatched against the executable's name (lowercase, without .exe); `args` is a tuple of regular
expressions, one per argument after the executable, each fullmatched, the count exact. This file is under tools/testkit, so it is in every
record's base key: an edit to it selects every file.

Not admitted, and why (memo 89):
- The UI harness's browser in the files that call run_page (tests/test_ui_bodypage.py, _browser, _files, _graph, _linker, _logic and
  _schemas): run_page's page loads tools/ui/static/logic.js, tools/ui/static/app.js and tools/roadmap/viewer/marked.min.js by file:// URI,
  so the browser reads repo files the traced process neither read nor wrote.
- dump_dom's PowerShell in tests/test_roadmap_viewer.py and tests/test_roadmap_viewer_ui.py: its page loads tools/roadmap/viewer's d3.min.js,
  marked.min.js and app.js and tools/ui/static/logic.js by file:// URI.
- tests/test_roadmap_refs_query.py's cmd and fyedit, and tests/test_thread_validate.py's `python -I`: the brief keeps them untraceable.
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
# Those of them that hand the browser only app_page's pages: no run_page, page_out, as_uri or dump_dom (tests/test_testkit.py checks it).
UI_APP_PAGE_FILES = tuple(f"tests/test_ui_{n}.py" for n in (
    "data", "home", "impact", "library", "lineage", "linked", "pages", "record", "render", "why"))
# tests/test_roadmap_viewer.py's dump_dom, used by these three.
DUMP_DOM_FILES = ("tests/test_landmark_picker.py", "tests/test_roadmap_viewer.py", "tests/test_roadmap_viewer_ui.py")

PROFILE_PS = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name='$env:FY_UI_EXE'\" | "
              "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:FY_UI_PROFILE) } | "
              "ForEach-Object { $n++; if ($env:FY_UI_KILL -eq '1') { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }; $n")

ALLOWED = (
    Child("ui-browser", UI_APP_PAGE_FILES, BROWSERS,
          ("--headless", "--disable-gpu", "--no-sandbox", "--user-data-dir=.+", "--remote-debugging-port=0", "--allow-file-access-from-files",
           r"--window-size=\d+,\d+", "--no-first-run", "--no-default-browser-check", "about:blank"),
          "the UI harness's headless browser, started on about:blank; these files only load app_page's pages, which the traced process "
          "writes to a temporary directory from App.handle's responses, so the browser reads no repo file"),
    Child("ui-profile-processes", UI_BROWSER_FILES, "powershell", ("-NoProfile", "-NonInteractive", "-Command", re.escape(PROFILE_PS)),
          "tests/test_ui_harness.py's profile_processes: lists (and may stop) the browser processes of one profile through "
          "Get-CimInstance; it opens no file"),
    Child("taskkill-by-pid", UI_BROWSER_FILES + DUMP_DOM_FILES, "taskkill", ("/F", "/T", "/PID", r"\d+"),
          "kills a process tree by its id when the headless browser hangs; it opens no file"),
    Child("dump-dom-inline-page", ("tests/test_landmark_picker.py",), "powershell",
          ("-NoProfile", "-NonInteractive", "-Command",
           r'\$p = Start-Process -FilePath "[^"]*[\\/](?:' + BROWSERS + r')(?:\.exe)?" -ArgumentList "--headless","--disable-gpu","--no-sandbox",'
           r'"--user-data-dir=[^"]+","--allow-file-access-from-files","--window-size=\d+,\d+","--virtual-time-budget=\d+","--dump-dom",'
           r'"file:///[^"]+/h\.html" -RedirectStandardOutput "[^"]+" -RedirectStandardError "[^"]+" -Wait -PassThru -NoNewWindow; '
           r'exit \$p\.ExitCode'),
          "dump_dom's launcher runs the headless browser on h.html, which the traced process wrote to its temporary directory with the "
          "picker's helper block inline (it read tools/landmark-picker/index.html itself); the page loads nothing by src or href"),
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
