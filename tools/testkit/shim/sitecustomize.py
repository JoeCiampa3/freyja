"""tools/testkit's tracer shim (test economy brief 1, T4). Python imports `sitecustomize` at start-up from sys.path, and `fy test` puts this
directory first on PYTHONPATH for every test file's process; children inherit it. When FY_TRACE is set, it loads ../trace.py as `_fy_trace`,
without adding anything to sys.path, and starts it before anything else is imported. Without FY_TRACE it does nothing."""
import os

if os.environ.get("FY_TRACE"):
    import sys

    try:
        import importlib.util as _util

        _spec = _util.spec_from_file_location("_fy_trace", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trace.py"))
        _mod = _util.module_from_spec(_spec)
        sys.modules["_fy_trace"] = _mod
        _spec.loader.exec_module(_mod)
        _mod.start_from_env()
    except Exception as _e:  # the file is then marked untraceable, never silently untraced
        sys.stderr.write(f"fy trace: the tracer did not start: {_e!r}\n")
        for _d in os.environ["FY_TRACE"].split(os.pathsep):
            try:
                with open(os.path.join(_d, f"{os.getpid()}-failed.jsonl"), "a", encoding="utf-8") as _f:
                    _f.write('["u", "tracer failed to start"]\n')
            except OSError:
                pass
