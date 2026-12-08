"""
The tracer (test economy brief 1, T4): what one process reads, lists, probes and starts, written as it happens to a record directory.

`fy test` runs each test file in its own pytest process (tools/testkit/runner.py) and starts it with `tools/testkit/shim` first on PYTHONPATH and
FY_TRACE naming the record directories, innermost first, separated by os.pathsep. The shim's sitecustomize loads this file, under the name
`_fy_trace` and without changing sys.path, and calls `start_from_env()` before pytest imports anything. Every Python process the test starts
inherits both variables, so it traces itself into the same directories; `deps.collect` merges what they wrote.

One process per file is what makes the attribution sound. Inside one long-lived worker, a value cached by an earlier file (a module imported,
tests/foot_help.py's fixture model, sim/scripts/ankle_gain.py's arrays) is used by a later file without that file reading anything, so a
per-file window inside a shared process cannot see what the later file depends on.

What it writes, one JSON list per line, each item once per process (stdlib and venv paths are left out here; the consumer drops the rest of
what is not the repo's or external):

    ["r", path]            a file opened for reading (the `open` audit event, which covers imports; a __pycache__ .pyc stands for its .py),
                           and each model file a MuJoCo loader opens in C: the XML, its includes and its asset files (see MujocoHook)
    ["w", path]            a file opened for writing (reported, not keyed)
    ["l", path]            a directory listed (os.listdir, os.scandir; glob and os.walk list through these). The import system's own
                           listings are left out: the import probes below record what it looked for, name by name. So are pytest's
                           while it collects the named file: the conftest.py and __init__.py it looks for are probes.
    ["m", path]            a directory listed by importlib.metadata's distribution scan (every sys.path entry): keyed by its .dist-info,
                           .egg-info and .pth names only (Amendment 3, AC3)
    ["p", path, exists]    an existence probe: os.stat or os.lstat (pathlib's exists, is_file and is_dir go through them in 3.13), os.path's
                           isfile, isdir, exists, lexists, islink and isjunction (native on Windows since 3.12, so wrapped themselves; see
                           PATH_PROBES), each with whether the path exists, not with the function's answer,
                           and every place the import system would look for a module it was asked for (the name as a directory and with
                           each source, bytecode and extension suffix, in each directory it searches), so that a new file that would
                           shadow an import selects the test
    ["g", cwd, args]       a git child process: the directory it runs in (after any -C) and its arguments after `git`; deps keys it by
                           what that command reads (Amendment 2, AB5)
    ["c", name, argv]      any other child process, which the tracer cannot follow into: its executable's name (lowercase, without .exe)
                           and its whole argv. deps.record admits it only when tools/testkit/allow.py lists it for the test file (Amendment
                           2, AB4); otherwise the file is untraceable
    ["u", reason]          something the tracer cannot follow: a Python child that ignores PYTHONPATH or skips site (-I, -E, -S), a
                           network connection off this machine, or a tracer that failed to start

Nothing here imports anything outside the standard library.
"""
from __future__ import annotations

import importlib.machinery as _machinery
import json
import os
import sys
import threading

ENV = "FY_TRACE"
SHIM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shim")
EVENTS = frozenset({"open", "os.listdir", "os.scandir", "subprocess.Popen", "_winapi.CreateProcess", "os.system", "os.startfile",
                    "os.spawn", "os.exec", "os.posix_spawn", "socket.connect", "socket.getaddrinfo"})
PYTHONS = frozenset({"python", "pythonw", "python3", "py", "pyw"} | {f"python3.{n}" for n in range(6, 20)})
SUFFIXES = ("",) + tuple(_machinery.SOURCE_SUFFIXES) + tuple(_machinery.BYTECODE_SUFFIXES) + tuple(_machinery.EXTENSION_SUFFIXES)
# pytest lists a test file's directory while it collects that file. What its collection depends on there, a conftest.py or an __init__.py,
# it tests with os.stat, which the probes record; the rest of the listing does not change what one named file collects.
PYTEST_DIR = os.sep + "_pytest" + os.sep
# importlib.metadata's distribution scan lists every sys.path directory, to find .dist-info, .egg-info and .pth names: such a listing is an
# ["m", path] item, keyed by those names only (Amendment 3, AC3).
METADATA = os.sep + os.path.join("importlib", "metadata") + os.sep
LOCAL = frozenset({"127.0.0.1", "::1", "localhost", "", None, "0.0.0.0"})

_rec = None


def _norm(p: str) -> str:
    return os.path.normcase(p)


class Recorder:
    def __init__(self, dirs):
        self.dirs = [d for d in dirs if d]
        self.out = None
        self.seen = set()
        self.lock = threading.RLock()
        self.busy = False
        self.popen = set()
        skip ={sys.prefix, sys.base_prefix, sys.exec_prefix}
        self.skip = tuple(sorted({_norm(os.path.abspath(p)).rstrip("\\/") + os.sep for p in skip if p}))
        self.real_stat, self.real_lstat = os.stat, os.lstat

    # ---- output ----

    def _open(self):
        self.out = []
        name = f"{os.getpid()}-{id(self):x}.jsonl"
        for d in self.dirs:
            try:
                os.makedirs(d, exist_ok=True)
                self.out.append(open(os.path.join(d, name), "a", encoding="utf-8", buffering=1))
            except OSError:
                pass

    def emit(self, item):
        key = tuple(item[:2]) if item[0] not in ("c", "g") else json.dumps(item)  # a child is the same child only with the same argv
        if key in self.seen:
            return
        self.seen.add(key)
        if self.out is None:
            self._open()
        line = json.dumps(item) + "\n"
        for f in self.out:
            try:
                f.write(line)
            except (OSError, ValueError):
                pass

    def forked(self):
        """In a forked child: write to a file named by this process (the parent's handles stay the parent's), dedupe afresh, and drop a
        lock another thread of the parent may have held at the fork."""
        self.out, self.seen, self.lock, self.busy = None, set(), threading.RLock(), False

    def close(self):
        for f in self.out or ():
            try:
                f.close()
            except OSError:
                pass

    # ---- paths ----

    def path(self, p):
        """The absolute path of an event's path argument, or None for a descriptor, a stdlib or venv path, or something not a path."""
        if isinstance(p, int) or p is None:
            return None
        try:
            p = os.fsdecode(os.fspath(p))
        except TypeError:
            return None
        a = os.path.abspath(p)
        n = _norm(a) + os.sep
        if any(n.startswith(s) for s in self.skip):
            return None
        return a

    # ---- the audit hook ----

    def hook(self, event, args):
        if event not in EVENTS:
            return
        with self.lock:
            if self.busy:
                return
            self.busy = True
            try:
                self._event(event, args)
            except Exception:  # a tracer must never change what the traced code sees
                pass
            finally:
                self.busy = False

    def _event(self, event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None))[:3]
            a = self.path(path)
            if a is None:
                return
            if mode is not None:
                reading = str(mode).startswith("r") or ("r" in str(mode) and "+" in str(mode))
            else:
                acc = (flags or 0) & 3
                reading = acc != 1 and not (flags or 0) & (getattr(os, "O_TRUNC", 0) | getattr(os, "O_EXCL", 0))
            if reading:
                head, tail = os.path.split(a)
                if tail.endswith(".pyc") and os.path.basename(head) == "__pycache__":
                    a = os.path.join(os.path.dirname(head), tail.split(".")[0] + ".py")
                self.emit(["r", a])
            else:
                self.emit(["w", a])
        elif event in ("os.listdir", "os.scandir"):
            frame = sys._getframe(2)  # 0 this method, 1 hook, 2 the caller of listdir
            name = frame.f_code.co_filename if frame is not None else ""
            if name.startswith("<frozen importlib") or PYTEST_DIR in _norm(name):
                return  # the import system's listing (the import probes cover it) or pytest's collection of a directory (see PYTEST_DIR)
            p = args[0] if args else None
            a = self.path(os.getcwd() if p is None or p in ("", b"") else p)
            if a is not None:
                self.emit(["m" if METADATA in _norm(name) else "l", a])
        elif event == "subprocess.Popen":
            executable, cmd, cwd, env = (tuple(args) + (None,) * 4)[:4]
            if isinstance(env, dict):
                inject(env)
            if isinstance(cmd, (list, tuple)):
                argv = [os.fsdecode(a) for a in cmd]
            else:
                argv = split_windows(os.fsdecode(cmd)) if os.name == "nt" else [os.fsdecode(cmd)]
            self.child(executable or (argv[0] if argv else ""), argv, cwd)
            if os.name == "nt":
                self.popen.add(threading.get_ident())  # on Windows the CreateProcess event that follows is this child's
        elif event == "_winapi.CreateProcess":
            # CPython 3.11 passes a garbled command line to this event, so a child started through subprocess is classified at its
            # subprocess.Popen event above. A direct call (multiprocessing on Windows) names its program as the application name.
            if threading.get_ident() in self.popen:
                self.popen.discard(threading.get_ident())
                return
            app, _cmd, cwd = (tuple(args) + (None,) * 3)[:3]
            if app:
                self.child(app, [app], cwd)
            else:
                self.emit(["u", "child process started without a program name"])
        elif event in ("os.spawn", "os.exec", "os.posix_spawn"):
            path = args[1] if event == "os.spawn" else args[0]
            argv = list(args[2] if event == "os.spawn" else args[1])
            self.child(os.fsdecode(path), [os.fsdecode(a) for a in argv], None)
        elif event in ("os.system", "os.startfile"):
            self.emit(["u", f"{event}: {str(args[0])[:80]}"])
        elif event == "socket.connect":
            addr = args[1] if len(args) > 1 else None
            host = addr[0] if isinstance(addr, tuple) and addr else addr
            if isinstance(host, str) and host not in LOCAL:
                self.emit(["u", f"network: {host}"])
        elif event == "socket.getaddrinfo":
            host = args[0] if args else None
            if isinstance(host, bytes):
                host = host.decode("ascii", "replace")
            if host not in LOCAL:
                self.emit(["u", f"network: {host}"])

    def child(self, exe, argv, cwd):
        base = os.path.basename(str(exe or "")).lower()
        stem = base[:-4] if base.endswith(".exe") else base
        cwd = os.path.abspath(os.fsdecode(cwd)) if cwd else os.getcwd()
        if stem in PYTHONS or _norm(str(exe)) in {_norm(sys.executable), _norm(getattr(sys, "_base_executable", "") or sys.executable)}:
            for t in argv[1:]:
                if t in ("-c", "-m") or not t.startswith("-") or t.startswith("--"):
                    break
                if any(c in t[1:] for c in "IES"):
                    self.emit(["u", f"python child with {t}: it ignores PYTHONPATH or skips site, so it cannot trace itself"])
                    break
            return
        if stem == "git":
            for i, t in enumerate(argv[1:-1], 1):
                if t == "-C":
                    cwd = os.path.join(cwd, argv[i + 1])
            self.emit(["g", os.path.abspath(cwd), [str(a) for a in argv[1:]]])
            return
        if stem == "cmd" and [t.lower() for t in argv[1:]] == ["/c", "ver"]:
            return  # platform's Windows version query (importing mujoco runs it): it reads no file
        self.emit(["c", stem or "?", [str(a) for a in argv]])

    # ---- existence probes ----

    def probe(self, path, dir_fd, exists):
        if dir_fd is not None:
            return
        with self.lock:
            if self.busy:
                return
            self.busy = True
            try:
                a = self.path(path)
                if a is not None:
                    self.emit(["p", a, exists])
            except Exception:
                pass
            finally:
                self.busy = False

    def path_probe(self, path, answer, follow):
        """An os.path existence function's call (see PATH_PROBES): recorded with whether the path exists, as an os.stat probe is, and not
        with the function's own answer. Every one of them answers True only for a path that exists; on False, the real stat (or lstat for
        the functions that do not follow a link) decides."""
        if isinstance(path, int):
            return  # a descriptor (os.path.exists takes one) is not a path
        with self.lock:
            if self.busy:
                return
            self.busy = True
            try:
                a = self.path(path)
                if a is not None:
                    exists = True if answer else self._exists(path, follow)
                    self.emit(["p", a, exists])
            except Exception:
                pass
            finally:
                self.busy = False

    def _exists(self, p, follow) -> bool:
        try:
            (self.real_stat if follow else self.real_lstat)(p)
            return True
        except (OSError, ValueError):
            return False

    def model_load(self, path, xml):
        """Record what a MuJoCo load of `path` reads (see model_files); `xml` is False for a compiled .mjb, which reads only itself."""
        with self.lock:
            if self.busy:
                return
            self.busy = True
            try:
                a = self.path(path)
                if a is None:
                    return
                reads, probes = model_files(a, self.exists) if xml else ([a], {})
                for p, e in probes.items():
                    if self.path(p) is not None:
                        self.emit(["p", p, e])
                for p in reads:
                    if self.path(p) is not None:
                        self.emit(["r", p])
            except Exception:
                self.emit(["u", f"the model files a MuJoCo load of {path!r} reads could not be recorded"])
            finally:
                self.busy = False

    def exists(self, p) -> bool:
        try:
            self.real_stat(p)
            return True
        except OSError:
            return False


def split_windows(cmdline: str) -> list:
    """A Windows command line split by the C runtime's rules, which subprocess.list2cmdline writes for: 2n backslashes before a quote are n
    backslashes and the quote opens or closes; 2n+1 are n and a literal quote; backslashes before anything else are literal. The allow-list
    matches whole arguments, so this must give back the list subprocess joined (Amendment 3; memo 90)."""
    out, cur, quoted, any_ = [], [], False, False
    i, n = 0, len(cmdline)
    while i < n:
        ch = cmdline[i]
        if ch == "\\":
            j = i
            while j < n and cmdline[j] == "\\":
                j += 1
            k = j - i
            if j < n and cmdline[j] == '"':
                cur.append("\\" * (k // 2))
                if k % 2:
                    cur.append('"')
                else:
                    quoted, any_ = not quoted, True
                i = j + 1
            else:
                cur.append("\\" * k)
                i = j
            continue
        if ch == '"':
            quoted, any_ = not quoted, True
        elif ch in " \t" and not quoted:
            if cur or any_:
                out.append("".join(cur))
            cur, any_ = [], False
        else:
            cur.append(ch)
        i += 1
    if cur or any_:
        out.append("".join(cur))
    return out


def inject(env: dict):
    """Give an explicit child environment the tracer's two variables, as an inherited one would have them."""
    if os.environ.get(ENV) and not env.get(ENV):
        env[ENV] = os.environ[ENV]
    path = env.get("PYTHONPATH", "")
    if SHIM not in path.split(os.pathsep):
        env["PYTHONPATH"] = SHIM + (os.pathsep + path if path else "")


class ImportProbe:
    """First on sys.meta_path: records where the import system will look for each module it is asked for, and finds nothing itself."""

    @staticmethod
    def find_spec(fullname, path=None, target=None):
        r = _rec
        if r is None or r.busy:
            return None
        name = fullname.rpartition(".")[2]
        suffixes = SUFFIXES
        with r.lock:
            r.busy = True
            try:
                for d in list(sys.path if path is None else path):
                    if not isinstance(d, str):
                        continue
                    a = r.path(d or os.getcwd())
                    if a is None:
                        continue
                    for s in suffixes:
                        p = os.path.join(a, name + s)
                        r.emit(["p", p, r.exists(p)])
            except Exception:
                pass
            finally:
                r.busy = False
        return None

    @staticmethod
    def invalidate_caches():
        pass


# ---- model files MuJoCo opens in C ----
# mujoco.MjModel.from_xml_path and mujoco.MjSpec.from_file open the XML, its <include>s and its asset files from C, where the `open` audit
# event does not fire (the trace hole of 2026-12-06: a model change left ~25 files' passes reused). The tracer wraps those loaders, and
# MjModel.from_binary_path, once mujoco is imported, and records what a load would read by parsing the XML here: every place MuJoCo may
# look for an included or asset file (the directory its compiler names for that kind, the asset directory, the model's directory and the
# including file's directory) is probed, and each that exists is a read. Over-recording reruns a file more often; it never reuses a stale one.

MJ_LOADERS = (("MjModel", "from_xml_path", True), ("MjSpec", "from_file", True), ("MjModel", "from_binary_path", False))
MJ_DIRS = {"mesh": "meshdir", "skin": "meshdir", "texture": "texturedir", "hfield": "assetdir", "model": "assetdir"}


def model_files(xml_path, exists=os.path.exists):
    """(reads, probes) of a MuJoCo XML load: the files that exist among the places MuJoCo may look, and every place looked, with whether
    it exists. Parsing uses only the standard library; a file that does not parse is still a read, and its references are not followed."""
    import xml.etree.ElementTree as ET

    top = os.path.abspath(os.fsdecode(os.fspath(xml_path)))
    base = os.path.dirname(top)
    reads, probes, todo, dirs = [top], {}, [top], {}

    def place(rel, extra):
        if os.path.isabs(rel):
            cands = [rel]
        else:
            cands = list(dict.fromkeys(os.path.abspath(os.path.join(d, rel)) for d in extra if d is not None))
        found = []
        for c in cands:
            e = probes.setdefault(c, exists(c))
            if e:
                found.append(c)
        return found

    seen = set()
    while todo:
        f = todo.pop(0)
        if f in seen:
            continue
        seen.add(f)
        try:
            root = ET.parse(f).getroot()
        except (OSError, ET.ParseError):
            continue
        here = os.path.dirname(f)
        for el in root.iter("compiler"):
            for k in ("meshdir", "texturedir", "assetdir"):
                if el.get(k) is not None:
                    dirs[k] = el.get(k)
        for el in root.iter("include"):
            if el.get("file"):
                for c in place(el.get("file"), (base, here)):
                    reads.append(c)
                    todo.append(c)
        for kind, key in MJ_DIRS.items():
            for el in root.iter(kind):
                for attr, rel in el.attrib.items():
                    if attr.startswith("file") and rel:
                        sub = [os.path.join(base, dirs[k]) for k in (key, "assetdir") if dirs.get(k)]
                        reads.extend(place(rel, sub + [base, here]))
    return list(dict.fromkeys(reads)), probes


def _mj_wrap(real, rec, xml):
    def load(path, *args, **kw):
        rec.model_load(path, xml)
        return real(path, *args, **kw)
    load.__name__, load.__doc__, load.__wrapped__ = getattr(real, "__name__", "load"), getattr(real, "__doc__", None), real
    return staticmethod(load)


def patch_mujoco(module, rec):
    for cls, name, xml in MJ_LOADERS:
        owner = getattr(module, cls, None)
        real = getattr(owner, name, None)
        if real is None or hasattr(real, "__wrapped__"):
            continue
        try:
            setattr(owner, name, _mj_wrap(real, rec, xml))
        except (AttributeError, TypeError):
            rec.emit(["u", f"could not wrap mujoco.{cls}.{name}: the model files it reads are not recorded"])


class _MujocoLoader:
    """Delegates to mujoco's own loader and wraps its model loaders once the module has run."""

    def __init__(self, real, rec):
        self._real, self._rec = real, rec

    def create_module(self, spec):
        return self._real.create_module(spec)

    def exec_module(self, module):
        self._real.exec_module(module)
        patch_mujoco(module, self._rec)

    def __getattr__(self, name):
        return getattr(self._real, name)


class MujocoHook:
    """On sys.meta_path: finds mujoco through the other finders and hands back its spec with a loader that patches it after import."""
    active = False

    @classmethod
    def find_spec(cls, fullname, path=None, target=None):
        r = _rec
        if fullname != "mujoco" or r is None or cls.active:
            return None
        cls.active = True
        try:
            import importlib.util
            spec = importlib.util.find_spec(fullname)
        except Exception:
            return None
        finally:
            cls.active = False
        if spec is None or spec.loader is None:
            return spec
        spec.loader = _MujocoLoader(spec.loader, r)
        return spec

    @staticmethod
    def invalidate_caches():
        pass


def _wrap(real, rec):
    def stat(path, *, dir_fd=None, **kw):  # os.stat takes follow_symlinks, os.lstat does not
        try:
            out = real(path, dir_fd=dir_fd, **kw)
        except OSError:
            rec.probe(path, dir_fd, False)
            raise
        rec.probe(path, dir_fd, True)
        return out
    stat.__name__, stat.__doc__, stat.__wrapped__ = real.__name__, real.__doc__, real
    return stat


# os.path's existence functions (tracer probes brief 1, T1). Since Python 3.12, Windows' ntpath answers these in C (nt._path_isfile and the
# others) without calling os.stat, so the stat wrappers above never see them, nor the pathlib methods that call them (is_junction in 3.13;
# exists, is_file, is_dir and is_symlink from 3.14). The value is True when the function follows a link (stat) and False when it looks at
# the link itself (lstat), which decides what "exists" means when its answer is False.
PATH_PROBES = {"isfile": True, "isdir": True, "exists": True, "lexists": False, "islink": False, "isjunction": False}


def _wrap_path(real, rec, follow):
    def probe(path, *args, **kw):
        out = real(path, *args, **kw)
        rec.path_probe(path, out, follow)
        return out
    probe.__name__, probe.__doc__, probe.__wrapped__ = getattr(real, "__name__", "probe"), getattr(real, "__doc__", None), real
    return probe


def patch_os_path(rec):
    """Wrap PATH_PROBES on os.path and on both ntpath and posixpath, wherever the function exists (isjunction from 3.12). A module that
    imports one of them after this (`from os.path import isfile`) gets the wrapper; one bound before the tracer started keeps the real one,
    and at the shim's start no module but ntpath and posixpath holds one (memo 99)."""
    import ntpath
    import posixpath
    mods = []
    for m in (os.path, ntpath, posixpath):
        if all(m is not k for k in mods):
            mods.append(m)
    for m in mods:
        for name, follow in PATH_PROBES.items():
            real = getattr(m, name, None)
            if real is None or hasattr(real, "__wrapped__"):
                continue
            setattr(m, name, _wrap_path(real, rec, follow))


def start(dirs):
    """Install the tracer in this process: the audit hook, the stat and os.path wrappers and the import probe. Once per process."""
    global _rec
    if _rec is not None:
        return _rec
    rec = Recorder(dirs)
    _rec = rec
    sys.addaudithook(rec.hook)
    os.stat = _wrap(rec.real_stat, rec)
    os.lstat = _wrap(rec.real_lstat, rec)
    sys.meta_path.insert(0, ImportProbe)
    sys.meta_path.insert(1, MujocoHook)
    patch_os_path(rec)  # after the import probe, so that its own imports are probed like any other
    inject(os.environ)
    import atexit
    atexit.register(rec.close)
    if hasattr(os, "register_at_fork"):  # POSIX: a forked child (multiprocessing's default on Linux) starts no shim, so it keeps this
        os.register_at_fork(after_in_child=rec.forked)  # recorder; it gets a file of its own, as a spawned child does on Windows
    return rec


def start_from_env():
    value = os.environ.get(ENV)
    if value:
        return start(value.split(os.pathsep))
    return None


def fail(reason: str):
    """Called by the shim when the tracer could not start: every record directory gets the reason, so the file is untraceable."""
    for d in (os.environ.get(ENV) or "").split(os.pathsep):
        if d:
            try:
                with open(os.path.join(d, f"{os.getpid()}-failed.jsonl"), "a", encoding="utf-8") as f:
                    f.write(json.dumps(["u", f"tracer failed to start: {reason}"]) + "\n")
            except OSError:
                pass
