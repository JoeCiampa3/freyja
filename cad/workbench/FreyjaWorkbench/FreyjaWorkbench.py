"""
Freyja Workbench: a Fusion add-in that keeps the user parameters of one document in step with the repo's cad/workbench/params.json.

Install once: Utilities > Add-Ins > Scripts and Add-Ins > Add-Ins tab > the green + > choose this folder (cad/workbench/FreyjaWorkbench in your
clone) > Run, and tick Run on Startup. It reads ../params.json beside this folder, so it follows whatever branch the clone has checked out.

What it does: every POLL_S seconds a background thread checks the file's hash and the active document. When the file changed, or the document
named in the file (its version suffix ignored) became active, it applies the file on Fusion's main thread: creates missing parameters, sets the
expression of owned ones that differ, reports conflicts and orphans (wbsync.py). The Sync Workbench button in Utilities > Add-Ins does the same now.
It never saves, never deletes a parameter, never touches a parameter whose comment lacks the owner tag, and never assigns a value, only expressions.
It logs to the Text Commands palette (File > View > Show Text Commands).
"""
import importlib
import os
import sys
import threading
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import wbsync  # noqa: E402

importlib.reload(wbsync)

PARAMS = os.path.normpath(os.path.join(HERE, "..", "params.json"))
POLL_S = 2.0
EVENT_ID = "freyja_workbench_poll"
CMD_ID = "freyja_workbench_sync"
PANEL_ID = "SolidScriptsAddinsPanel"

_app = None
_handlers = []
_stop = threading.Event()
_state = {"applied": {}}     # {document base name: sha of params.json last applied to it}


def _log(msg):
    text = f"[Freyja Workbench] {msg}"
    try:
        _app.log(text)
    except Exception:
        try:
            pal = _app.userInterface.palettes.itemById("TextCommands")
            if pal:
                pal.writeText(text)
        except Exception:
            pass


def _existing(design):
    out = {}
    ups = design.userParameters
    for i in range(ups.count):
        p = ups.item(i)
        out[p.name] = {"expression": p.expression, "unit": p.unit, "comment": p.comment}
    return out


def sync(force=False):
    """Apply params.json to the active document if it is the workbench document. Returns a one-line report."""
    doc = _app.activeDocument
    if doc is None:
        return "no active document"
    if not os.path.isfile(PARAMS):
        return f"no params file at {PARAMS}; run `python tools/fy cad workbench` in the clone"
    sha, data = wbsync.read_params(PARAMS)
    target = data["document"]
    if not wbsync.doc_matches(doc.name, target):
        return f"active document {doc.name!r} is not {target!r}; nothing done"
    key = wbsync.base_name(doc.name)
    if not force and _state["applied"].get(key) == sha:
        return ""
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    if design is None:
        return f"{doc.name!r} has no design"
    actions = wbsync.plan(_existing(design), data["parameters"], data["owner_tag"])
    ups = design.userParameters
    failed = []
    for a in actions:
        try:
            if a["op"] == "create":
                ups.add(a["name"], adsk.core.ValueInput.createByString(a["expression"]), a["unit"], a["comment"])
            elif a["op"] == "update":
                p = ups.itemByName(a["name"])
                if "expression" in a:
                    p.expression = a["expression"]
                if "comment" in a:
                    p.comment = a["comment"]
            elif a["op"] in ("conflict", "orphan"):
                _log(f"{a['op']}: {a['name']}: {a['why']}")
        except Exception as e:
            failed.append(a["name"])
            _log(f"failed: {a['op']} {a['name']}: {e}")
            break           # later parameters may depend on this one; stop rather than cascade
    if not failed:
        _state["applied"][key] = sha
    report = f"{key}: {wbsync.summary(actions)} (inputs {data.get('inputs')})" + (f"; STOPPED at {failed[0]}" if failed else "")
    _log(report)
    return report


class _PollHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        try:
            sync()
        except Exception:
            _log("sync error:\n" + traceback.format_exc())


class _CmdCreated(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        h = _CmdExecute()
        args.command.execute.add(h)
        _handlers.append(h)


class _CmdExecute(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            report = sync(force=True)
            _app.userInterface.messageBox(report or "up to date", "Freyja Workbench")
        except Exception:
            _app.userInterface.messageBox(traceback.format_exc(), "Freyja Workbench")


def _poll():
    while not _stop.wait(POLL_S):
        try:
            _app.fireCustomEvent(EVENT_ID, "")
        except Exception:
            pass


def run(context):
    global _app
    _app = adsk.core.Application.get()
    _stop.clear()
    try:
        _app.unregisterCustomEvent(EVENT_ID)
    except Exception:
        pass
    ev = _app.registerCustomEvent(EVENT_ID)
    h = _PollHandler()
    ev.add(h)
    _handlers.append(h)
    ui = _app.userInterface
    cmd = ui.commandDefinitions.itemById(CMD_ID) or ui.commandDefinitions.addButtonDefinition(
        CMD_ID, "Sync Workbench", "Apply the repo's cad/workbench/params.json to the Freyja Workbench document now")
    c = _CmdCreated()
    cmd.commandCreated.add(c)
    _handlers.append(c)
    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    if panel and not panel.controls.itemById(CMD_ID):
        panel.controls.addCommand(cmd)
    threading.Thread(target=_poll, daemon=True).start()
    _log(f"watching {PARAMS} every {POLL_S:g} s")


def stop(context):
    _stop.set()
    try:
        ui = _app.userInterface
        panel = ui.allToolbarPanels.itemById(PANEL_ID)
        ctl = panel.controls.itemById(CMD_ID) if panel else None
        if ctl:
            ctl.deleteMe()
        cmd = ui.commandDefinitions.itemById(CMD_ID)
        if cmd:
            cmd.deleteMe()
        _app.unregisterCustomEvent(EVENT_ID)
    except Exception:
        pass
    _handlers.clear()
