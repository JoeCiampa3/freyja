"""The pytest plugin tools/testkit/runner.py loads into each test file's process (`-p fy_result`; this directory is on that process's
PYTHONPATH): it writes the file's outcomes to the path FY_RESULT names, for the runner, which alone writes .fy-cache (test economy brief 1,
T5). The variable is popped at start, so a pytest this process starts (a fixture repo's run) does not write over the outcomes."""
import json
import os

ENV = "FY_RESULT"
_path = os.environ.pop(ENV, None)
_outcomes, _seconds = {}, {}


def pytest_collectreport(report):
    if _path and report.failed:
        _outcomes[report.nodeid or "<collection>"] = "error"


def pytest_runtest_logreport(report):
    if not _path:
        return
    old = _outcomes.get(report.nodeid)
    xfail = hasattr(report, "wasxfail")
    if report.when == "setup":
        new = "error" if report.failed else ("xfailed" if xfail else "skipped") if report.skipped else None
    elif report.when == "call":
        new = "failed" if report.failed else ("xfailed" if xfail else "skipped") if report.skipped else ("xpassed" if xfail else "passed")
    else:
        new = "error" if report.failed else None
    if new is not None and old not in ("error", "failed"):
        _outcomes[report.nodeid] = new
    _seconds[report.nodeid] = _seconds.get(report.nodeid, 0.0) + float(getattr(report, "duration", 0.0) or 0.0)


def pytest_sessionfinish(session, exitstatus):
    if not _path:
        return
    opt = session.config.option
    narrowed = any((getattr(opt, "keyword", ""), getattr(opt, "markexpr", ""), getattr(opt, "deselect", None),
                    getattr(opt, "collectonly", False), getattr(opt, "lf", False), getattr(opt, "failedfirst", False)))
    data = {"outcomes": dict(sorted(_outcomes.items())), "seconds": round(sum(_seconds.values()), 3), "exitstatus": int(exitstatus),
            "stopped": bool(session.shouldstop or session.shouldfail), "narrowed": bool(narrowed)}
    with open(_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=1) + "\n")
