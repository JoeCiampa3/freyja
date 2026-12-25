"""
Builds the L4/5 bench layout document (spine pivot CAD brief 1, T2) from the plan of `tools/cad/spine_bench.plan`, inside Fusion through the MCP server.
Imports only `adsk` and the standard library.

It builds only into a new design document it created itself (`new_document`), unsaved and empty, and never saves: Joe saves the built document as
"Freyja L45 Bench" (CONVENTIONS section 9, rule 12, the bench exception). `close_scratch` closes, unsaved, only a document this module built with
`scratch=True` that was never saved: the test build, which the bench build follows.

What it builds, in the bench frame (Fusion's default Y up: x forward, y up, z right; mm in the plan, cm inside Fusion):
  parameters  every plan parameter as a user parameter, by expression with its unit, comment `fy: ... [source]`
  points      every feature point as a construction point `l45 <name>` at three hidden construction planes offset from YZ, XZ and XY by
              `l45_<name>_x`, `_y` and `_z`: each coordinate is driven by its parameter
  sketches    one per feature group on the XY plane, in a timeline group of its own with its points: the group's construction points included (3D, not
              projected), the lines between them, and the circles, whose diameters are parameter expressions
  meshes      the L4 and L5 OBJ files of the plan, in mm, as mesh bodies in one base feature
"""
import adsk.core
import adsk.fusion

ATTR_GROUP = "freyja"
ATTR_NAME = "l45_bench"


def _app():
    return adsk.core.Application.get()


def _design():
    design = adsk.fusion.Design.cast(_app().activeProduct)
    if design is None:
        raise RuntimeError("no active design")
    return design


def _vi(text):
    return adsk.core.ValueInput.createByString(text)


def _p(xyz):
    return adsk.core.Point3D.create(xyz[0] / 10.0, xyz[1] / 10.0, xyz[2] / 10.0)


def _guard_new():
    """The active document must be new (never saved), untitled and empty."""
    app = _app()
    doc = app.activeDocument
    if doc.dataFile is not None or not doc.name.startswith("Untitled"):
        raise RuntimeError(f"refusing to build into {doc.name!r}: only a new, unsaved document this module created")
    design = _design()
    root = design.rootComponent
    if design.userParameters.count or root.bRepBodies.count or root.meshBodies.count or root.sketches.count or design.timeline.count:
        raise RuntimeError("the document is not empty")
    return doc, design


def new_document():
    """Open a new design document (parametric, mm) and make it active. Returns its name."""
    app = _app()
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    design = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType"))
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    return {"name": doc.name, "saved": doc.dataFile is not None}


def _plane(root, base, expr, name):
    pi = root.constructionPlanes.createInput()
    pi.setByOffset(base, _vi(expr))
    pl = root.constructionPlanes.add(pi)
    pl.name = name
    pl.isLightBulbOn = False
    return pl


def _construction_point(root, q):
    """A construction point at the three planes offset from YZ, XZ and XY by the point's x, y and z parameters: moved by any of them."""
    planes = [_plane(root, base, q[a], f"l45 {q['name']} {a}")
              for base, a in ((root.yZConstructionPlane, "x"), (root.xZConstructionPlane, "y"), (root.xYConstructionPlane, "z"))]
    ci = root.constructionPoints.createInput()
    ci.setByThreePlanes(*planes)
    cp = root.constructionPoints.add(ci)
    cp.name = f"l45 {q['name']}"
    return cp


def build(plan, scratch=False):
    """Parameters, sketches and meshes of the plan into the active new document. Returns a summary with the read-back of every point."""
    doc, design = _guard_new()
    if design.fusionUnitsManager.distanceDisplayUnits != adsk.fusion.DistanceUnits.MillimeterDistanceUnits:
        raise RuntimeError("the bench document is built in mm")
    design.attributes.add(ATTR_GROUP, ATTR_NAME, "scratch" if scratch else "bench")
    root = design.rootComponent
    up = design.userParameters
    for p in plan["parameters"]:
        up.add(p["name"], _vi(p["expression"]), "" if p["unit"] == "unitless" else p["unit"], p["comment"])

    tl = design.timeline
    worst, n_dims, n_points, problems = 0.0, 0, 0, []
    for s in plan["sketches"]:
        first = tl.count
        cps = {q["name"]: _construction_point(root, q) for q in s["points"]}
        n_points += len(cps)
        sk = root.sketches.add(root.xYConstructionPlane)
        sk.name = s["name"]
        pts = {"o": sk.originPoint}
        for name, cp in cps.items():
            got = sk.include(cp)
            pts[name] = got.item(0)
        for ln in s["lines"]:
            sk.sketchCurves.sketchLines.addByTwoPoints(pts[ln["from"]], pts[ln["to"]])
        for c in s["circles"]:
            centre = pts[c["centre"]]
            circ = sk.sketchCurves.sketchCircles.addByCenterRadius(centre, c["d_mm"] / 20.0)
            cx, cy, cz = c["centre_xyz"]
            d = sk.sketchDimensions.addDiameterDimension(circ, _p((cx + c["d_mm"] / 2.0 + 2.0, cy + c["d_mm"] / 2.0 + 2.0, cz)))
            d.parameter.expression = c["d"]
            n_dims += 1
        if tl.count - 1 > first:
            tl.timelineGroups.add(first, tl.count - 1).name = s["name"]
        for q in s["points"]:
            for label, g in (("point", cps[q["name"]].geometry), ("sketch", pts[q["name"]].worldGeometry)):
                err = max(abs(g.x * 10.0 - q["xyz"][0]), abs(g.y * 10.0 - q["xyz"][1]), abs(g.z * 10.0 - q["xyz"][2]))
                worst = max(worst, err)
                if err > 1e-3:
                    problems.append(f"{s['name']}/{q['name']} ({label}): {err:.4f} mm off")

    meshes = []
    if plan.get("mesh_paths"):
        bf = root.features.baseFeatures.add()
        bf.name = "bone meshes (bench frame)"
        bf.startEdit()
        for m, path in zip(plan["meshes"], plan["mesh_paths"]):
            got = root.meshBodies.add(path, adsk.fusion.MeshUnits.MillimeterMeshUnit, bf)
            body = got.item(0)
            body.name = m["name"]
            meshes.append({"name": body.name, "triangles": body.displayMesh.triangleCount})
        bf.finishEdit()

    unhealthy = []
    for i in range(tl.count):
        item = tl.item(i)
        if item.isGroup or item.healthState == adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            continue
        ent = item.entity
        unhealthy.append(f"{getattr(ent, 'name', '?')}: state {item.healthState}: {item.errorOrWarningMessage}")
    bad = len(unhealthy)
    return {"document": doc.name, "saved": doc.dataFile is not None, "parameters": up.count, "sketches": root.sketches.count, "points": n_points,
            "dimensions": n_dims, "worst_point_error_mm": worst, "problems": problems, "meshes": meshes, "timeline": design.timeline.count,
            "unhealthy": bad, "unhealthy_items": unhealthy}


def info():
    """Name, saved state, the module's marker, and counts of the active document. Reads only."""
    doc = _app().activeDocument
    design = _design()
    a = design.attributes.itemByName(ATTR_GROUP, ATTR_NAME)
    root = design.rootComponent
    l45 = [design.userParameters.item(i) for i in range(design.userParameters.count)]
    return {"name": doc.name, "saved": doc.dataFile is not None, "marker": a.value if a else None, "sketches": root.sketches.count,
            "meshes": root.meshBodies.count, "l45_parameters": sum(1 for p in l45 if p.name.startswith("l45_"))}


def set_expression(name, expression):
    """Set one l45_ parameter of the active scratch build (the drive test). Returns the read-back value in Fusion's internal unit."""
    design = _design()
    a = design.attributes.itemByName(ATTR_GROUP, ATTR_NAME)
    if a is None or a.value != "scratch" or _app().activeDocument.dataFile is not None:
        raise RuntimeError("only the unsaved scratch build is edited")
    p = design.userParameters.itemByName(name)
    if p is None or not name.startswith("l45_"):
        raise RuntimeError(f"no l45_ parameter {name!r}")
    p.expression = expression
    return {"value": p.value}


def point(name):
    """Position (mm) of the construction point `l45 <name>`. Reads only."""
    g = _design().rootComponent.constructionPoints.itemByName(f"l45 {name}").geometry
    return {"xyz": [g.x * 10.0, g.y * 10.0, g.z * 10.0]}


def close_scratch():
    """Close the active document without saving, only if it is the unsaved scratch build of this module, or a new, untitled, empty document (what a
    failed build leaves: Fusion rolls the script back)."""
    app = _app()
    doc = app.activeDocument
    design = _design()
    a = design.attributes.itemByName(ATTR_GROUP, ATTR_NAME)
    root = design.rootComponent
    empty = not (design.userParameters.count or root.sketches.count or root.bRepBodies.count or root.meshBodies.count or design.timeline.count)
    scratch = a is not None and a.value == "scratch"
    if doc.dataFile is not None or not doc.name.startswith("Untitled") or not (scratch or (a is None and empty)):
        raise RuntimeError(f"refusing to close {doc.name!r}: not the unsaved scratch build or an empty new document")
    name = doc.name
    ok = doc.close(False)
    return {"closed": bool(ok), "name": name}
