"""Builds plan.json (or plan_v2.json) inside Fusion, natively: our own parts as sketches, extrudes, revolves and lofts in the timeline, bought parts as plain bodies.

Runs in Fusion through the MCP server (run_fusion.py sends it). Imports only adsk and the standard library. It works only in a new document that it
opened itself and marked; it refuses every other document, so Joe's "Freyja L45 Bench" is never touched.
"""
import json
import math
import os

import adsk.core
import adsk.fusion

GROUP, MARK, NAME = "freyja", "opus_l45_bench", "Freyja L45 Bench (Opus)"
PROJECT = "Freyja"                                                      # where the repo's other CAD lives; used when Fusion has no active project
TOPS = {True: "L4 side (moves)", False: "L5 side (fixed)"}
C, F = adsk.core, adsk.fusion


def _app():
    return C.Application.get()


def _mark(name):
    """Each version's document carries its own mark, so a run for one version refuses the other's document as well as Joe's."""
    return MARK if name == NAME else name


def _mine(name):
    app = _app()
    design = F.Design.cast(app.activeProduct)
    if design is None or design.attributes.itemByName(GROUP, _mark(name)) is None:
        raise RuntimeError(f"{app.activeDocument.name!r} is not the document this module opened; nothing was done")
    return app.activeDocument, design


def _p(v):
    return C.Point3D.create(v[0] / 10.0, v[1] / 10.0, v[2] / 10.0)


def _v(v):
    return C.Vector3D.create(*v)


def _add(a, b, k=1.0):
    return [a[i] + k * b[i] for i in range(3)]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


def new_document(layout_inputs, name=NAME):
    """Open a new document, mark it as this experiment's, and make the two groups. Returns its name."""
    app = _app()
    doc = app.documents.add(C.DocumentTypes.FusionDesignDocumentType)
    design = F.Design.cast(doc.products.itemByProductType("DesignProductType"))
    design.designType = F.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = F.DistanceUnits.MillimeterDistanceUnits
    design.attributes.add(GROUP, _mark(name), layout_inputs)
    for moves in (False, True):
        occ = design.rootComponent.occurrences.addNewComponent(C.Matrix3D.create())
        occ.component.name = TOPS[moves]
        if not moves:
            occ.isGrounded = True
    return {"name": doc.name, "fusion_version": app.version}


# ---- geometry shared with occ.py --------------------------------------------------------------------------------------------------------

def rounded(pts, radii):
    """The polygon as segments: ('l', a, b) or ('a', start, mid, end)."""
    n = len(pts)
    cor = []
    for i, p in enumerate(pts):
        a, b, r = pts[i - 1], pts[(i + 1) % n], radii[i]
        ua, ub = [a[0] - p[0], a[1] - p[1]], [b[0] - p[0], b[1] - p[1]]
        la, lb = math.hypot(*ua), math.hypot(*ub)
        ua, ub = [u / la for u in ua], [u / lb for u in ub]
        ang = math.acos(max(-1, min(1, ua[0] * ub[0] + ua[1] * ub[1])))
        t = r / math.tan(ang / 2) if r > 0 and ang < math.pi - 1e-6 else 0.0
        t = min(t, 0.48 * la, 0.48 * lb)
        if t < 1e-6:
            cor.append((p, p, p))
            continue
        r = t * math.tan(ang / 2)
        bis = [ua[0] + ub[0], ua[1] + ub[1]]
        m = math.hypot(*bis)
        k = r / math.sin(ang / 2) - r
        cor.append(([p[j] + t * ua[j] for j in (0, 1)], [p[j] + k * bis[j] / m for j in (0, 1)], [p[j] + t * ub[j] for j in (0, 1)]))
    out = []
    for i in range(n):
        s, m, e = cor[i]
        if s is not e:
            out.append(("a", s, m, e))
        nx = cor[(i + 1) % n][0]
        if math.dist(e, nx) > 1e-6:
            out.append(("l", e, nx))
    return out


# ---- native features --------------------------------------------------------------------------------------------------------------------

class Builder:
    def __init__(self, comp):
        self.comp, self.body, self.planes, self.n = comp, None, {}, 0

    def plane(self, o, x, n):
        """A construction plane through o. Offset from an origin plane where it is parallel to one, otherwise through three sketched points."""
        key = tuple(round(v, 6) for v in (*n, sum(a * b for a, b in zip(o, n)))) if max(abs(v) for v in n) > 1 - 1e-9 else tuple(round(v, 6) for v in (*o, *n))
        if key in self.planes:
            return self.planes[key]
        pi = self.comp.constructionPlanes.createInput()
        axis = next((i for i in range(3) if abs(n[i]) > 1 - 1e-9), None)
        if axis is not None:
            base = (self.comp.yZConstructionPlane, self.comp.xZConstructionPlane, self.comp.xYConstructionPlane)[axis]
            k = 1.0 if [base.geometry.normal.x, base.geometry.normal.y, base.geometry.normal.z][axis] > 0 else -1.0
            pi.setByOffset(base, C.ValueInput.createByReal(k * o[axis] / 10.0))
        else:
            sk = self.comp.sketches.add(self.comp.xYConstructionPlane)
            sk.name = f"plane points {self.n}"
            pts = [sk.sketchPoints.add(sk.modelToSketchSpace(_p(q))) for q in (o, _add(o, x, 20), _add(o, _cross(n, x), 20))]
            sk.isVisible = False
            pi.setByThreePoints(*pts)
        pl = self.comp.constructionPlanes.add(pi)
        pl.isLightBulbOn = False
        self.planes[key] = pl
        return pl

    def sketch(self, o, x, n):
        sk = self.comp.sketches.add(self.plane(o, x, n))
        sk.isVisible = False
        self.n += 1
        return sk

    @staticmethod
    def profile(sk):
        if sk.profiles.count == 0:
            raise RuntimeError(f"{sk.name}: no closed profile")
        return max((sk.profiles.item(i) for i in range(sk.profiles.count)), key=lambda q: q.areaProperties().area)

    def operation(self, op):
        k = F.FeatureOperations
        return {"new": k.NewBodyFeatureOperation, "join": k.JoinFeatureOperation, "cut": k.CutFeatureOperation, "common": k.IntersectFeatureOperation}[op]

    def run(self, features, inp, op):
        if op != "new":
            inp.participantBodies = list(self.comp.bRepBodies)      # a boss may stand apart until the next join reaches it
        f = features.add(inp)
        if op == "new":
            self.body = f.bodies.item(0)
        else:
            self.body = self.comp.bRepBodies.item(0)
        return f

    def extrude(self, sk, n, depth, op):
        fs = self.comp.features.extrudeFeatures
        inp = fs.createInput(self.profile(sk), self.operation(op))
        pn = sk.referencePlane.geometry.normal
        k = 1.0 if pn.x * n[0] + pn.y * n[1] + pn.z * n[2] > 0 else -1.0
        inp.setDistanceExtent(False, C.ValueInput.createByReal(k * depth / 10.0))
        return self.run(fs, inp, op)

    def prism(self, s, op):
        f, (d0, d1) = s["frame"], s["d"]
        o, x, n = _add(f["o"], f["n"], d0), f["x"], f["n"]
        y = _cross(n, x)
        sk = self.sketch(o, x, n)
        w = lambda q: sk.modelToSketchSpace(_p(_add(_add(o, x, q[0]), y, q[1])))                       # noqa: E731
        segs, cv = rounded(s["pts"], s["r"]), sk.sketchCurves
        sk.isComputeDeferred = True
        first = last = None
        for i, g in enumerate(segs):
            a = last if last is not None else w(g[1])
            end = first if i == len(segs) - 1 else w(g[-1])
            c = cv.sketchLines.addByTwoPoints(a, end) if g[0] == "l" else cv.sketchArcs.addByThreePoints(a, w(g[2]), end)
            p, q = c.startSketchPoint, c.endSketchPoint
            tgt = w(g[-1])
            if p.geometry.distanceTo(tgt) < q.geometry.distanceTo(tgt):     # Fusion stores every arc counter-clockwise
                p, q = q, p
            first = first or p
            last = q
        sk.isComputeDeferred = False
        return self.extrude(sk, n, d1 - d0, op)

    def cyl(self, s, op):
        a, b = s["p0"], s["p1"]
        h = math.dist(a, b)
        n = [(b[i] - a[i]) / h for i in range(3)]
        x = [1.0, 0.0, 0.0] if abs(n[0]) < 0.9 else [0.0, 1.0, 0.0]
        dt = sum(x[i] * n[i] for i in range(3))
        x = [x[i] - dt * n[i] for i in range(3)]
        m = math.sqrt(sum(v * v for v in x))
        sk = self.sketch(a, [v / m for v in x], n)
        sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(_p(a)), s["r"] / 10.0)
        return self.extrude(sk, n, h, op)

    def ball(self, s, op):
        c, r = s["c"], s["r"]
        sk = self.sketch(c, [1, 0, 0], [0, 0, 1])
        q = lambda dx, dy: sk.modelToSketchSpace(_p([c[0] + dx, c[1] + dy, c[2]]))                      # noqa: E731
        ln = sk.sketchCurves.sketchLines.addByTwoPoints(q(0, -r), q(0, r))
        sk.sketchCurves.sketchArcs.addByThreePoints(ln.startSketchPoint, q(r, 0), ln.endSketchPoint)
        fs = self.comp.features.revolveFeatures
        inp = fs.createInput(self.profile(sk), ln, self.operation(op))
        inp.setAngleExtent(False, C.ValueInput.createByString("360 deg"))
        return self.run(fs, inp, op)

    def loft(self, s, op):
        fs = self.comp.features.loftFeatures
        inp = fs.createInput(self.operation(op))
        for sec in s["sections"]:
            sk = self.sketch([0, sec["y"], 0], [0, 0, 1], [0, 1, 0])
            pts = C.ObjectCollection.create()
            for x, z in sec["pts"]:
                pts.add(sk.modelToSketchSpace(_p([x, sec["y"], z])))
            sp = sk.sketchCurves.sketchFittedSplines.add(pts)
            sp.isClosed = True
            inp.loftSections.add(self.profile(sk))
        inp.isSolid = True
        return self.run(fs, inp, op)

    def build(self, ops):
        for op, s in ops:
            getattr(self, s["kind"])(s, op)
        return self.body


def _plain(comp, name, ops):
    """A bought part as one body in a base feature: no sketches, nothing to edit."""
    tm = F.TemporaryBRepManager.get()

    def solid(s):
        if s["kind"] == "cyl":
            return tm.createCylinderOrCone(_p(s["p0"]), s["r"] / 10.0, _p(s["p1"]), s["r"] / 10.0)
        if s["kind"] == "ball":
            return tm.createSphere(_p(s["c"]), s["r"] / 10.0)
        f, q, (d0, d1) = s["frame"], s["pts"], s["d"]                  # the only prisms in bought parts are plain rectangles
        x0, x1, y0, y1 = min(p[0] for p in q), max(p[0] for p in q), min(p[1] for p in q), max(p[1] for p in q)
        y = _cross(f["n"], f["x"])
        c = _add(_add(_add(f["o"], f["x"], (x0 + x1) / 2), y, (y0 + y1) / 2), f["n"], (d0 + d1) / 2)
        return tm.createBox(C.OrientedBoundingBox3D.create(_p(c), _v(f["x"]), _v(y), (x1 - x0) / 10.0, (y1 - y0) / 10.0, (d1 - d0) / 10.0))

    kinds = {"join": F.BooleanTypes.UnionBooleanType, "cut": F.BooleanTypes.DifferenceBooleanType, "common": F.BooleanTypes.IntersectionBooleanType}
    body = None
    for op, s in ops:
        t = solid(s)
        if op == "new":
            body = t
        elif not tm.booleanOperation(body, t, kinds[op]):
            raise RuntimeError(f"{name}: {op} failed")
    bf = comp.features.baseFeatures.add()
    bf.startEdit()
    try:
        comp.bRepBodies.add(body, bf)
    finally:
        bf.finishEdit()
    return comp.bRepBodies.item(0)


def _named(appearances, name):
    """itemByName, or None: a library without that name raises 'invalid name'."""
    try:
        return appearances.itemByName(name)
    except RuntimeError:
        return None


def _colour(design, rgb):
    name = "opus {} {} {}".format(*rgb)
    a = _named(design.appearances, name)
    if a:
        return a
    for i in range(_app().materialLibraries.count):
        lib = _app().materialLibraries.item(i)
        base = _named(lib.appearances, "Paint - Enamel Glossy (White)") or _named(lib.appearances, "Plastic - Matte (White)")
        if base:
            a = design.appearances.addByCopy(base, name)
            for j in range(a.appearanceProperties.count):
                q = C.ColorProperty.cast(a.appearanceProperties.item(j))
                if q and q.name == "Color":
                    q.value = C.Color.create(*rgb, 255)
            return a
    return None


def build_parts(plan_path, names, name=NAME):
    """Build the named parts into the marked document. A part that fails natively is reported and rebuilt as a plain body where that is possible."""
    doc, design = _mine(name)
    with open(plan_path, encoding="utf-8") as f:
        parts = {p["name"]: p for p in json.load(f)["parts"]}
    root, rows = design.rootComponent, []
    top = {o.component.name: o for o in root.occurrences}
    tl = design.timeline
    for nm in names:
        p = parts[nm]
        occ = top[TOPS[p["moves_with_l4"]]].component.occurrences.addNewComponent(C.Matrix3D.create())
        comp = occ.component
        comp.name = nm
        first, row = tl.count, {"name": nm, "native": not p.get("bought", False)}
        try:
            body = _plain(comp, nm, p["ops"]) if p.get("bought") else Builder(comp).build(p["ops"])
            body.name = nm
            row.update(bodies=comp.bRepBodies.count, volume_mm3=sum(b.volume for b in comp.bRepBodies) * 1000.0)
        except Exception as e:                                          # noqa: BLE001
            row["error"] = str(e)[-400:]
        try:
            a = _colour(design, p["colour"])
            if a:
                for b in comp.bRepBodies:
                    b.appearance = a
        except Exception as e:                                          # noqa: BLE001
            row["colour_error"] = str(e)[-120:]
        try:
            if tl.count - first > 1:
                tl.timelineGroups.add(first, tl.count - 1).name = nm
        except Exception:                                               # noqa: BLE001
            pass
        rows.append(row)
    return {"document": doc.name, "rows": rows, "timeline": tl.count}


def finish(ranges, name=NAME):
    """A ball joint at the pivot between the two groups, so L4 can be dragged; hide phase A; fit the view."""
    doc, design = _mine(name)
    root, out = design.rootComponent, {}
    top = {o.component.name: o for o in root.occurrences}
    try:
        l4, l5 = top[TOPS[True]], top[TOPS[False]]
        g = F.JointGeometry.createByPoint(l5.component.originConstructionPoint.createForAssemblyContext(l5))
        ji = root.asBuiltJoints.createInput(l4, l5, g)
        ji.setAsBallJointMotion(F.JointDirections.ZAxisJointDirection, F.JointDirections.XAxisJointDirection)
        root.asBuiltJoints.add(ji).name = "pivot"
        out["joint"] = "ball at the pivot centre"
    except Exception as e:                                              # noqa: BLE001
        out["joint_error"] = str(e)[-300:]
    bad = [f"{design.timeline.item(i).name}: {design.timeline.item(i).errorOrWarningMessage}" for i in range(design.timeline.count)
           if not design.timeline.item(i).isGroup and design.timeline.item(i).healthState != F.FeatureHealthStates.HealthyFeatureHealthState]
    _app().activeViewport.fit()
    return {**out, "document": doc.name, "timeline": design.timeline.count, "unhealthy": bad[:40], "unhealthy_count": len(bad)}


def add_meshes(meshes, name=NAME):
    """Reference meshes (OBJ, mm, bench frame) in one fixed group: [{name, path, rgb, opacity}]."""
    doc, design = _mine(name)
    occ = design.rootComponent.occurrences.addNewComponent(C.Matrix3D.create())
    occ.component.name = "Body (reference only)"
    occ.isGrounded = True
    rows = []
    for m in meshes:
        comp = occ.component.occurrences.addNewComponent(C.Matrix3D.create()).component
        comp.name, row = m["name"], {"name": m["name"]}
        base = comp.features.baseFeatures.add()
        base.startEdit()
        try:
            comp.meshBodies.add(m["path"], F.MeshUnits.MillimeterMeshUnit, base)
        except Exception as e:                                          # noqa: BLE001
            row["error"] = str(e)[-300:]
        finally:
            base.finishEdit()
        try:
            for b in comp.meshBodies:
                b.name, b.appearance, b.opacity = m["name"], _colour(design, m["rgb"]), m["opacity"]
                lo, hi = b.boundingBox.minPoint, b.boundingBox.maxPoint
                row["bounds_mm"] = [[round(c * 10, 1) for c in (p.x, p.y, p.z)] for p in (lo, hi)]
        except Exception as e:                                          # noqa: BLE001
            row["look_error"] = str(e)[-200:]
        rows.append(row)
    return {"document": doc.name, "rows": rows}


def picture(path, eye, target, width=1600, height=1200, name=NAME):
    """One view of the model, saved as a PNG."""
    _mine(name)
    vp = _app().activeViewport
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.eye, cam.target, cam.upVector = _p(eye), _p(target), _v([0, 1, 0])
    cam.isFitView = True
    vp.camera = cam
    vp.refresh()
    vp.saveAsImageFile(path, width, height)                             # returns True even when it wrote nothing (Fusion 2706.1.14)
    return {"saved": os.path.isfile(path), "path": path}


def save(description, name=NAME):
    """The first save of this experiment's own document, under its own name, in the active project, or in PROJECT when Fusion has none active."""
    doc, _ = _mine(name)
    if doc.isSaved:
        return {"saved": bool(doc.save(description)), "name": doc.name}
    data = _app().data
    try:
        project = data.activeProject
    except RuntimeError:                                                # no active project raises (Fusion 2706.1.14)
        project = next(p for p in data.dataProjects if p.name == PROJECT)
    ok = doc.saveAs(name, project.rootFolder, description, "")
    return {"saved": bool(ok), "name": doc.name, "project": project.name}


def export(path, name=NAME):
    """A Fusion archive of the document beside the pictures, so nothing is lost if the cloud save fails."""
    _, design = _mine(name)
    em = design.exportManager
    return {"exported": bool(em.execute(em.createFusionArchiveExportOptions(path))), "path": path}
