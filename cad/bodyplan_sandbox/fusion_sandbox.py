"""Runs inside Fusion (run_fusion.py sends it): builds plan.json into a new document of its own. Imports only adsk and the standard library.

It works only in a document it opened and marked; it refuses every other one, so none of Joe's documents is touched.
"""
import json
import math
import os

import adsk.core
import adsk.fusion

C, F = adsk.core, adsk.fusion
GROUP, MARK, NAME = "freyja", "bodyplan_sandbox", "Freyja Body Plan Sandbox"
PROJECT = "Freyja"
SKIN = "Body skin"


def _app():
    return C.Application.get()


def _design(activate=True):
    for i in range(_app().documents.count):
        doc = _app().documents.item(i)
        d = F.Design.cast(doc.products.itemByProductType("DesignProductType"))
        if d and d.attributes.itemByName(GROUP, MARK):
            if activate and _app().activeDocument != doc:
                doc.activate()
            return doc, d
    raise RuntimeError("the sandbox document is not open; nothing was done")


def _plan(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _p(v):
    return C.Point3D.create(v[0] / 10.0, v[1] / 10.0, v[2] / 10.0)


def _unit(v):
    m = math.sqrt(sum(x * x for x in v))
    return [x / m for x in v]


def _place(R, at):
    """A placement: the local axes are the columns of R."""
    m = C.Matrix3D.create()
    ax = [C.Vector3D.create(R[0][k], R[1][k], R[2][k]) for k in range(3)]
    m.setWithCoordinateSystem(_p(at), *ax)
    return m


def _colour(design, rgb):
    name = "sandbox {} {} {}".format(*rgb)
    for i in range(design.appearances.count):
        if design.appearances.item(i).name == name:
            return design.appearances.item(i)
    for i in range(_app().materialLibraries.count):
        lib = _app().materialLibraries.item(i)
        for want in ("Paint - Enamel Glossy (White)", "Plastic - Matte (White)"):
            try:
                base = lib.appearances.itemByName(want)
            except RuntimeError:
                base = None
            if base:
                a = design.appearances.addByCopy(base, name)
                for j in range(a.appearanceProperties.count):
                    q = C.ColorProperty.cast(a.appearanceProperties.item(j))
                    if q and q.name == "Color":
                        q.value = C.Color.create(*rgb, 255)
                return a
    return None


def _top(design, name, ground=False):
    for o in design.rootComponent.occurrences:
        if o.component.name == name:
            return o
    o = design.rootComponent.occurrences.addNewComponent(C.Matrix3D.create())
    o.component.name = name
    if ground:
        o.isGrounded = True
    return o


def new_document():
    for i in range(_app().documents.count):
        d = F.Design.cast(_app().documents.item(i).products.itemByProductType("DesignProductType"))
        if d and d.attributes.itemByName(GROUP, MARK):
            raise RuntimeError("a sandbox document is already open; close it first")
    doc = _app().documents.add(C.DocumentTypes.FusionDesignDocumentType)
    d = F.Design.cast(doc.products.itemByProductType("DesignProductType"))
    d.designType = F.DesignTypes.ParametricDesignType
    d.fusionUnitsManager.distanceDisplayUnits = F.DistanceUnits.MillimeterDistanceUnits
    d.attributes.add(GROUP, MARK, "1")
    return {"name": doc.name, "version": _app().version}


def discard():
    """Close a build that was never saved. A saved document is Joe's and is left alone."""
    doc, _ = _design()
    if doc.isSaved:
        raise RuntimeError("the document is saved; it stays")
    return {"closed": bool(doc.close(False))}


def _native(comp, s):
    """One sketch with dimensions and one extrude, so a size is changed by editing the sketch or the extrude."""
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.name = "size"
    o, dims, side = sk.originPoint, sk.sketchDimensions, F.DimensionOrientations
    if s["type"] == "cylinder":
        c = sk.sketchCurves.sketchCircles.addByCenterRadius(o, s["diameter"] / 20.0)
        dims.addDiameterDimension(c, C.Point3D.create(s["diameter"] / 20.0, s["diameter"] / 20.0, 0))
        depth = s["length"]
    else:
        x, y, depth = s["size"]
        cv, con = sk.sketchCurves.sketchLines, sk.geometricConstraints
        q = [C.Point3D.create(i * x / 20.0, j * y / 20.0, 0) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ln = [cv.addByTwoPoints(q[0], q[1])]
        ln.append(cv.addByTwoPoints(ln[0].endSketchPoint, q[2]))
        ln.append(cv.addByTwoPoints(ln[1].endSketchPoint, q[3]))
        ln.append(cv.addByTwoPoints(ln[2].endSketchPoint, ln[0].startSketchPoint))
        for i, g in enumerate(ln):
            (con.addVertical if i % 2 else con.addHorizontal)(g)
        mid = cv.addByTwoPoints(ln[0].startSketchPoint, ln[1].endSketchPoint)
        mid.isConstruction = True
        con.addMidPoint(o, mid)
        dims.addDistanceDimension(ln[0].startSketchPoint, ln[0].endSketchPoint, side.HorizontalDimensionOrientation, C.Point3D.create(0, -y / 20.0 - 1, 0))
        dims.addDistanceDimension(ln[1].startSketchPoint, ln[1].endSketchPoint, side.VerticalDimensionOrientation, C.Point3D.create(x / 20.0 + 1, 0, 0))
    sk.isVisible = False
    ex = comp.features.extrudeFeatures
    inp = ex.createInput(sk.profiles.item(0), F.FeatureOperations.NewBodyFeatureOperation)
    inp.setSymmetricExtent(C.ValueInput.createByReal(depth / 10.0), True)
    ex.add(inp)


def _solid(tm, s):
    """A temporary body in the component's frame: `at` and `axis` place it, or `z` along the local z axis."""
    at = s.get("at") or [0, 0, s.get("z", 0.0)]
    n = _unit(s.get("axis") or [0, 0, 1])
    end = lambda k: _p([at[i] + k * n[i] for i in range(3)])                              # noqa: E731
    if s["type"] == "capsule":
        r, h = s["radius"] / 10.0, s["length"] / 2.0
        b = tm.createSphere(end(-h), r)
        if h > 0:
            for t in (tm.createCylinderOrCone(end(-h), r, end(h), r), tm.createSphere(end(h), r)):
                tm.booleanOperation(b, t, F.BooleanTypes.UnionBooleanType)
        return b
    if s["type"] == "box":
        x, y, z = s["size"]
        if s.get("axis"):                                                                  # z along the axis, y across the body
            v = _unit([n[1] * 0 - n[2] * 0, 0, 1.0]) if abs(n[2]) < 0.9 else [0, 1.0, 0]
            k = sum(a * b for a, b in zip(v, n))
            v = _unit([a - k * b for a, b in zip(v, n)])
            u = [v[1] * n[2] - v[2] * n[1], v[2] * n[0] - v[0] * n[2], v[0] * n[1] - v[1] * n[0]]
            return tm.createBox(C.OrientedBoundingBox3D.create(_p(at), C.Vector3D.create(*u), C.Vector3D.create(*v), x / 10.0, y / 10.0, z / 10.0))
        return tm.createBox(C.OrientedBoundingBox3D.create(_p(at), C.Vector3D.create(1, 0, 0), C.Vector3D.create(0, 1, 0), x / 10.0, y / 10.0, z / 10.0))
    r = s["radius"] if s["type"] == "half disc" else s["diameter"] / 2.0
    b = tm.createCylinderOrCone(end(-s["length"] / 2.0), r / 10.0, end(s["length"] / 2.0), r / 10.0)
    if s["type"] == "half disc":
        cut = tm.createBox(C.OrientedBoundingBox3D.create(_p([-r, 0, at[2]]), C.Vector3D.create(1, 0, 0), C.Vector3D.create(0, 1, 0), 2 * r / 10.0, 2.2 * r / 10.0, 2 * s["length"] / 10.0))
        tm.booleanOperation(b, cut, F.BooleanTypes.DifferenceBooleanType)
    return b


def _fixed(comp, solids, join=False):
    tm = F.TemporaryBRepManager.get()
    bodies = [_solid(tm, s) for s in solids]
    if join:
        for b in bodies[1:]:
            tm.booleanOperation(bodies[0], b, F.BooleanTypes.UnionBooleanType)
        bodies = bodies[:1]
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    try:
        for b in bodies:
            comp.bRepBodies.add(b, bf)
    finally:
        bf.finishEdit()


def _dress(comp, a, opacity=1.0):
    for b in list(comp.bRepBodies) + list(comp.meshBodies):
        if a:
            b.appearance = a
        b.opacity = opacity


def parts(plan, names):
    _, d = _design()
    doc, rows = _plan(plan), []
    for p in doc["parts"]:
        if p["name"] not in names:
            continue
        top = _top(d, p["group"] + (" parts" if p["group"] not in ("Other choices", "Loose cells") else ""))
        holder = top.component.occurrences
        first = holder.addNewComponent(_place(p["R"], p["at"][0]))
        comp = first.component
        comp.name = p["name"]
        comp.description = f"{p['confidence']}: {p['source']}"[:250]
        if len(p["solids"]) == 1:
            _native(comp, p["solids"][0])
        else:
            _fixed(comp, p["solids"], join=True)
        _dress(comp, _colour(d, doc["rgb"][p["kind"]]))
        for at in p["at"][1:]:
            holder.addExistingComponent(comp, _place(p["R"], at))
        rows.append({"name": p["name"], "actual": comp.name, "bodies": comp.bRepBodies.count, "volume_mm3": sum(b.volume for b in comp.bRepBodies) * 1000.0})
    for top in d.rootComponent.occurrences:                                # Fusion pins the first component of a group to it: a move would snap back
        if top.component.name.endswith(" parts") or top.component.name in ("Other choices", "Loose cells"):
            for o in top.childOccurrences:
                o.isGroundToParent = False
    return rows


def meshes(items):
    """[{top, name, path, rgb, opacity, on}] : OBJ in mm in the workbench frame, fixed in place."""
    _, d = _design()
    rows = []
    for m in items:
        top = _top(d, m["top"], ground=True)
        comp = top.component if m["name"] == m["top"] else top.component.occurrences.addNewComponent(C.Matrix3D.create()).component
        comp.name = m["name"]
        bf = comp.features.baseFeatures.add()
        bf.startEdit()
        try:
            comp.meshBodies.add(m["path"], F.MeshUnits.MillimeterMeshUnit, bf)
        finally:
            bf.finishEdit()
        _dress(comp, _colour(d, m["rgb"]), m["opacity"])
        for b in comp.meshBodies:
            b.isSelectable = m["name"] != SKIN                              # clicks go through the skin to the parts inside
        bb = [b.boundingBox for b in comp.meshBodies]
        lo = [round(min(getattr(b.minPoint, k) for b in bb) * 10, 1) for k in "xyz"]
        hi = [round(max(getattr(b.maxPoint, k) for b in bb) * 10, 1) for k in "xyz"]
        rows.append({"name": comp.name, "meshes": comp.meshBodies.count, "lo": lo, "hi": hi})
        if not m["on"]:
            for o in top.component.occurrences:
                if o.component == comp:
                    o.isLightBulbOn = False
    return rows


def rooms(plan):
    _, d = _design()
    doc, out = _plan(plan), []
    rgb = doc["rgb"]

    def sub(top, name, solids, kind, opacity, on=True, join=False, names=None):
        o = top.component.occurrences.addNewComponent(C.Matrix3D.create())
        o.component.name = name
        _fixed(o.component, solids, join)
        for i, n in enumerate(names or []):
            o.component.bRepBodies.item(i).name = n
        _dress(o.component, _colour(d, rgb[kind]), opacity)
        o.isLightBulbOn = on
        out.append([name, o.component.bRepBodies.count])
    top = _top(d, "Spine room", ground=True)
    sr = doc["spine_room"]
    sub(top, f"Spine with {sr['allowance_mm']:.0f} mm cable margin, T1 to L5", sr["full"], "spine", 0.3, names=[s["name"] for s in sr["full"]])
    sub(top, "Slim rigid upper spine, T1 to T8 ~est", sr["slim"], "spine", 0.6, on=False, names=[s["name"] for s in sr["slim"]])
    top = _top(d, "Keep clear and fixed parts", ground=True)
    for k in doc["keep"]:
        sub(top, k["name"] + " ~est", k["pieces"], k["kind"], 0.3 if k["kind"] == "keep" else 1.0)
    top = _top(d, "Limb tubes", ground=True)
    for k in doc["tubes"]:
        sub(top, k["name"], k["pieces"], "tube", 0.6, on=False, names=[s["name"] for s in k["pieces"]])
    top = _top(d, "Joint centres and axes", ground=True)
    pts = list(doc["joints"].items())
    sub(top, "Joint centres", [{"type": "capsule", "radius": 4.0, "length": 0.0, "at": p} for _, p in pts], "joint", 1.0, names=[n for n, _ in pts])
    sub(top, "Joint axes", [{"type": "cylinder", "diameter": 2.0, "length": 240.0, "at": a["at"], "axis": a["axis"]} for a in doc["axes"]], "joint", 1.0, names=[a["name"] for a in doc["axes"]])
    return out


def swap_skin(path, rgb, opacity=0.15):
    """Replace the skin's mesh by another OBJ (mm, workbench frame). The old one is removed only after the new one loaded."""
    doc, d = _design()
    comp = _top(d, SKIN).component
    old = list(comp.meshBodies)
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    try:
        comp.meshBodies.add(path, F.MeshUnits.MillimeterMeshUnit, bf)
    finally:
        bf.finishEdit()
    if comp.meshBodies.count <= len(old):
        raise RuntimeError("the new skin did not load; the old one is still there")
    for b in old:
        b.deleteMe()
    _dress(comp, _colour(d, rgb), opacity)
    comp.meshBodies.item(0).isSelectable = False
    b = comp.meshBodies.item(0).boundingBox
    return {"meshes": comp.meshBodies.count, "lo": [round(getattr(b.minPoint, k) * 10, 1) for k in "xyz"], "hi": [round(getattr(b.maxPoint, k) * 10, 1) for k in "xyz"]}


def check():
    doc, d = _design()
    bad = [d.timeline.item(i).name for i in range(d.timeline.count) if not d.timeline.item(i).isGroup and d.timeline.item(i).healthState != F.FeatureHealthStates.HealthyFeatureHealthState]
    rows = []
    for o in d.rootComponent.allOccurrences:
        t = o.transform2.translation
        rows.append([o.fullPathName, [round(v * 10, 2) for v in (t.x, t.y, t.z)], o.isGroundToParent])
    return {"document": doc.name, "saved": doc.isSaved, "unhealthy": bad, "timeline": d.timeline.count, "tops": [o.component.name for o in d.rootComponent.occurrences], "occurrences": rows}


def show(name, on):
    _, d = _design()
    for o in d.rootComponent.occurrences:
        if o.component.name == name:
            o.isLightBulbOn = on
    return on


def picture(path, eye, target, width=1800, height=1200, extent=None):
    _design()
    vp = _app().activeViewport
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.eye, cam.target, cam.upVector = _p(eye), _p(target), C.Vector3D.create(0, 1, 0)
    if extent:
        cam.viewExtents = extent / 10.0
    else:
        cam.isFitView = True
    vp.camera = cam
    vp.refresh()
    adsk.doEvents()
    vp.saveAsImageFile(path, width, height)
    return {"saved": os.path.isfile(path)}


def save(description):
    doc, _ = _design()
    if doc.isSaved:
        return {"saved": bool(doc.save(description)), "name": doc.name}
    project = next(p for p in _app().data.dataProjects if p.name == PROJECT)
    for i in range(project.rootFolder.dataFiles.count):
        if project.rootFolder.dataFiles.item(i).name == NAME:
            raise RuntimeError(f"{PROJECT} already holds a document named {NAME!r}; not saved")
    return {"saved": bool(doc.saveAs(NAME, project.rootFolder, description, "")), "name": doc.name, "project": project.name}
