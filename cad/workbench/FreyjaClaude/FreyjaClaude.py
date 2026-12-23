"""
Freyja Claude: a Fusion add-in that puts a Claude Code session, running in the freyja clone this folder is in, in a panel beside the model.

Install once: Utilities > Add-Ins > Scripts and Add-Ins > Add-Ins tab > the green + > choose this folder > Run. Then press **Ask Claude** in
Utilities > Add-Ins. See cad/workbench/README.md.

This file does the Fusion half: the button, the panel, and reading the active document. It never changes a document. The chat, the claude process and
the tools are in fcserver.py, whose threads reach Fusion only through _on_main: a call is queued, a custom event is fired, and Fusion runs it on its
main thread, the only one allowed to use the API.
"""
import importlib
import json
import os
import queue
import sys
import tempfile
import threading
import traceback

import adsk.core
import adsk.fusion

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
for _p in (HERE, os.path.join(REPO, "cad", "fusion_addin")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import bridge  # noqa: E402
import fcserver  # noqa: E402

importlib.reload(fcserver)

EVENT_ID = "freyja_claude_main"
CMD_ID = "freyja_claude_open"
PALETTE_ID = "freyja_claude"
PANEL_ID = "SolidScriptsAddinsPanel"
MAIN_S = 15.0               # how long a read waits for Fusion's main thread
LIST_MAX = 200              # components, bodies per component and selected items named at most
VIEW_PX = 1280

_app = None
_chat = None
_url = None
_handlers = []
_calls = queue.Queue()


def _log(msg):
    try:
        _app.log(f"[Freyja Claude] {msg}")
    except Exception:
        pass


# ---- the main thread ---------------------------------------------------------------------------------------------------------------------

def _on_main(fn):
    """Run fn on Fusion's main thread from another thread and return its result."""
    call = {"fn": fn, "done": threading.Event(), "lock": threading.Lock(), "taken": False}
    _calls.put(call)
    _app.fireCustomEvent(EVENT_ID, "")
    if not call["done"].wait(MAIN_S):
        with call["lock"]:
            given_up = not call["taken"]
            call["taken"] = True            # if Fusion gets to it later, it is skipped
        if given_up or not call["done"].wait(MAIN_S):
            raise fcserver.Refused("Fusion is busy; finish or cancel the open command and try again")
    if "error" in call:
        raise call["error"]
    return call["result"]


def _drain():
    while True:
        try:
            call = _calls.get_nowait()
        except queue.Empty:
            return
        with call["lock"]:
            if call["taken"]:
                continue
            call["taken"] = True
        try:
            call["result"] = call["fn"]()
        except Exception as e:
            call["error"] = e
        call["done"].set()


class _MainHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        _drain()


# ---- reading the document ------------------------------------------------------------------------------------------------------------------

def _get(obj, *names):
    """obj.a.b..., or None where Fusion has no such property or refuses it."""
    for n in names:
        try:
            obj = getattr(obj, n)
        except Exception:
            return None
        if obj is None:
            return None
    return obj


def _list(collection):
    return [collection.item(i) for i in range(min(collection.count, LIST_MAX))]


def _selected(entity, units):
    row = {"type": (_get(entity, "objectType") or "?").split("::")[-1], "name": _get(entity, "name"), "body": _get(entity, "body", "name"),
           "component": _get(entity, "parentComponent", "name"), "in": _get(entity, "assemblyContext", "fullPathName")}
    for quantity, unit in (("length", "mm"), ("area", "mm^2"), ("volume", "mm^3")):
        value = _get(entity, quantity)
        if isinstance(value, (int, float)):
            try:
                row[quantity] = units.formatInternalValue(value, unit, True)
            except Exception:
                pass                        # a missing size must not cost the rest of the reading
    return {k: v for k, v in row.items() if v is not None}


def _context():
    """What goes with every message: the document, the workspace and the selection."""
    doc = _app.activeDocument
    if doc is None:
        raise fcserver.Refused("no active document")
    out = {"document": doc.name, "unsaved_changes": bool(doc.isModified), "workspace": _get(_app.userInterface, "activeWorkspace", "name")}
    design = adsk.fusion.Design.cast(_app.activeProduct)
    if design is not None:
        out["selection"] = [_selected(s.entity, design.unitsManager) for s in _list(_app.userInterface.activeSelections)]
    return out


def _design():
    out, design = _context(), adsk.fusion.Design.cast(_app.activeProduct)
    if design is None:
        raise fcserver.Refused(f"{out['document']!r} is not showing a design; switch to the Design workspace")
    return out, design


def _document():
    out, design = _design()
    comps = design.allComponents
    out["units"] = design.unitsManager.defaultLengthUnits
    out["user_parameters"] = design.userParameters.count
    out["component_count"] = comps.count
    out["components"] = [{"name": c.name, "bodies": [b.name for b in _list(c.bRepBodies)], "mesh_bodies": _get(c, "meshBodies", "count")} for c in _list(comps)]
    if design.designType == adsk.fusion.DesignTypes.ParametricDesignType:
        items = bridge.timeline_health()["items"]
        out["timeline"] = {"features": len(items), "unhealthy": [{"name": i["name"], "message": i["message"]} for i in items if not i["healthy"]]}
    return out


def _parameters(wanted):
    _, design = _design()
    ups, units, rows = design.userParameters, design.unitsManager, []
    for i in range(ups.count):
        p = ups.item(i)
        if wanted.lower() in f"{p.name} {p.comment}".lower():
            value = _get(p, "value")        # a text parameter has none
            shown = units.formatInternalValue(value, p.unit, True) if p.unit and value is not None else value
            rows.append(f"{p.name} = {p.expression}" + ("" if shown is None else f"  [{shown}]") + (f"  # {p.comment}" if p.comment else ""))
    return "\n".join([f"{len(rows)} of {ups.count} user parameters", *rows])


def _view():
    v = _app.activeViewport
    fd, path = tempfile.mkstemp(suffix=".png", prefix="freyja-claude-")
    os.close(fd)
    try:
        if not v.saveAsImageFile(path, VIEW_PX, round(VIEW_PX * v.height / v.width)):
            raise fcserver.Refused("Fusion did not give a picture of the view")
        with open(path, "rb") as f:
            return "image/png", f.read()
    finally:
        os.remove(path)


def _read(name, args):
    """fcserver's way into Fusion; called from its threads."""
    if name == "fusion_view":
        return _on_main(_view)
    if name == "fusion_parameters":
        return _on_main(lambda: _parameters(str(args.get("filter") or "")))
    return json.dumps(_on_main({"fusion_context": _context, "fusion_document": _document}[name]), ensure_ascii=False)


# ---- the button and the panel ---------------------------------------------------------------------------------------------------------------

def _open():
    global _chat, _url
    if _chat is None:
        chat = fcserver.Chat(REPO, _read)
        _url = chat.start()
        _chat = chat
        _log(f"clone {REPO}; claude {_chat.claude}; python {_chat.python}")
        _log(f"if the panel stays blank, this address shows the same chat in a browser on this computer until Fusion closes: {_url}")
    palettes = _app.userInterface.palettes
    pal = palettes.itemById(PALETTE_ID)
    if pal is None:                         # Fusion deletes panels on a workspace switch; the chat is in fcserver, so nothing is lost
        pal = palettes.add(PALETTE_ID, "Claude", _url, True, True, True, 420, 700, True)
        pal.dockingState = adsk.core.PaletteDockingStates.PaletteDockStateRight
    pal.isVisible = True


class _Created(adsk.core.CommandCreatedEventHandler):
    def notify(self, args):
        h = _Execute()
        args.command.execute.add(h)
        _handlers.append(h)


class _Execute(adsk.core.CommandEventHandler):
    def notify(self, args):
        try:
            _open()
        except Exception:
            _app.userInterface.messageBox(traceback.format_exc(), "Freyja Claude")


def run(context):
    global _app
    _app = adsk.core.Application.get()
    ui = _app.userInterface
    try:
        _app.unregisterCustomEvent(EVENT_ID)
    except Exception:
        pass
    main, created = _MainHandler(), _Created()
    _app.registerCustomEvent(EVENT_ID).add(main)
    cmd = ui.commandDefinitions.itemById(CMD_ID) or ui.commandDefinitions.addButtonDefinition(
        CMD_ID, "Ask Claude", "Open a Claude Code session in the freyja clone, beside the model")
    cmd.commandCreated.add(created)
    _handlers.extend((main, created))
    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    if panel and not panel.controls.itemById(CMD_ID):
        panel.controls.addCommand(cmd)


def stop(context):
    global _chat
    if _chat is not None:
        _chat.close()
        _chat = None
    ui = _app.userInterface
    panel = ui.allToolbarPanels.itemById(PANEL_ID)
    for thing in (ui.palettes.itemById(PALETTE_ID), panel.controls.itemById(CMD_ID) if panel else None, ui.commandDefinitions.itemById(CMD_ID)):
        try:
            if thing:
                thing.deleteMe()
        except Exception:
            _log(traceback.format_exc())
    _app.unregisterCustomEvent(EVENT_ID)
    _handlers.clear()
