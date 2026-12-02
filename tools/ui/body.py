"""
The body at q = 0 (thread viewer brief 1, T17): each body's world pose composed from the model XML as tools/thread/store.Model reads it (pos and
quat as written), each hinge's anchor and axis in the world, and what the body page draws on it, each read from the library that owns it:

- the segment and joint records bound to the bodies and hinges, their mass budgets, work statuses and fall cases, from the tools/thread build;
- each CAD part from its sidecar (mesh, owner, side, component entry), placed on its housing segment's body on the sidecar's side;
- each characterization file's anchors and interface frames, converted from the CAD (ISB) frame to the owner body frame only through
  tools/envelope/registry.isb_to_segment (CONVENTIONS, CAD frame), never a second copy of that rotation (G-C9).

MuJoCo is not imported: tests/test_ui_body.py checks the composition against MuJoCo's own kinematics (G-C7). An orientation attribute other
than quat is reported, not converted.
"""
from __future__ import annotations

import json
import math

from thread import store as st

CHAR_SCHEMA = "segment-characterization/1"
SIDECARS = "cad/sidecars/"
CHAR_DIR = "data/characterization/"


def qmul(a, b):
    w1, x1, y1, z1 = a
    w2, x2, y2, z2 = b
    return (w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2, w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
            w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2)


def qnorm(q):
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q) if n else (1.0, 0.0, 0.0, 0.0)


def qrot(q, v):
    """v rotated by the unit quaternion q (w x y z)."""
    w, x, y, z = q
    vx, vy, vz = v
    tx, ty, tz = 2 * (y * vz - z * vy), 2 * (z * vx - x * vz), 2 * (x * vy - y * vx)
    return (vx + w * tx + (y * tz - z * ty), vy + w * ty + (z * tx - x * tz), vz + w * tz + (x * ty - y * tx))


def add(a, b):
    return tuple(p + q for p, q in zip(a, b))


def world_poses(model) -> dict:
    """{body: (world pos, world quat)} at q = 0: each pose composed onto its parent's, parents first (the XML's order)."""
    out = {}
    for name, parent in model.bodies.items():
        pos = model.pos.get(name) or (0.0, 0.0, 0.0)
        quat = qnorm(model.quat.get(name) or (1.0, 0.0, 0.0, 0.0))
        if parent is None:
            out[name] = (tuple(pos), quat)
        else:
            pp, pq = out[parent]
            out[name] = (add(pp, qrot(pq, pos)), qnorm(qmul(pq, quat)))
    return out


def hinge_doc(model, poses, name) -> dict:
    body = model.hinges[name]
    bp, bq = poses[body]
    anchor, axis = model.anchors[name], model.axes[name]
    aw = qrot(bq, axis)
    n = math.sqrt(sum(c * c for c in aw)) or 1.0
    return {"name": name, "body": body, "anchor": list(anchor), "axis": list(axis), "anchor_world": list(add(bp, qrot(bq, anchor))),
            "axis_world": [c / n for c in aw]}


def _model(app):
    p = app.root / st.MODEL_PATH
    if not p.is_file():
        return None, f"{st.MODEL_PATH} is missing (run `fy build`)"
    try:
        return st.Model.parse(p.read_bytes()), None
    except Exception as e:  # noqa: BLE001 - a model that does not read is a problem shown on the page
        return None, f"{st.MODEL_PATH} does not read: {e}"


def _json_file(app, path):
    try:
        return json.loads((app.root / path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def body_doc(app) -> dict:
    problems = []
    model, err = _model(app)
    b = app.thread.get() if app.thread.has_thread() else None
    if b is None:
        problems.append("this root has no thread/ directory: no records are bound to the bodies")
    elif b.errors:
        problems.append(f"the thread build has {len(b.errors)} error(s): the records shown may be incomplete")
    if model is None:
        problems.append(err)
        return {"model": st.MODEL_PATH, "bodies": [], "joints": [], "other_hinges": [], "segments": [], "parts": [], "characterization": [],
                "problems": problems}
    for name, form in sorted(model.orientation_forms.items()):
        if form != "quat":
            problems.append(f"body {name} carries `{form}`: only quat is read, so its pose and everything below it are shown unrotated")
    if model.defaults:
        problems.append("the model has a <default> element, which could set an orientation or an axis this reading does not see")
    poses = world_poses(model)
    recs = b.store.records if b else {}
    docs = b.docs if b else {}
    seg_ids = sorted(i for i, r in recs.items() if r.get("kind") == "segment")
    jnt_ids = sorted(i for i, r in recs.items() if r.get("kind") == "joint")
    owner = {}
    segments = []
    for sid in seg_ids:
        d = docs.get(sid) or {}
        for bn in d.get("bound_bodies", []):
            owner[bn] = sid
        segments.append({"id": sid, "body": recs[sid].get("body"), "sides": recs[sid].get("sides") or [], "status": recs[sid].get("status"),
                         "bodies": d.get("bound_bodies", []), "mass_budget": (d.get("budgets") or {}).get("mass"),
                         "work": [{"id": w["id"], "status": b.work[w["id"]]["status"]} for w in d.get("work", []) if w["id"] in b.work],
                         "fall_cases": d.get("fall_cases", []), "fall_contacts": d.get("fall_contacts", [])})
    bodies = [{"name": n, "parent": p, "pos": list(model.pos.get(n) or ()), "quat": list(model.quat.get(n) or ()), "world_pos": list(poses[n][0]),
               "world_quat": list(poses[n][1]), "segment": owner.get(n), "orientation": model.orientation_forms.get(n)} for n, p in model.bodies.items()]
    bound = set()
    joints = []
    for jid in jnt_ids:
        d = docs.get(jid) or {}
        hs = [hinge_doc(model, poses, h) for h in d.get("bound_hinges", []) if h in model.hinges]
        bound.update(h["name"] for h in hs)
        joints.append({"id": jid, "status": recs[jid].get("status"), "hinges": hs, "parent_segments": d.get("parent_segments", []),
                       "child_segments": d.get("child_segments", [])})
    other = [hinge_doc(model, poses, h) for h in model.hinges if h not in bound]
    return {"model": st.MODEL_PATH, "model_sha256": model.sha, "bodies": bodies, "joints": joints, "other_hinges": other, "segments": segments,
            "parts": _parts(app, recs, problems), "characterization": _characterization(app, recs, problems), "problems": problems}


def _parts(app, recs, problems) -> list:
    out = []
    for path in sorted(p for p in app.repo().paths if p.startswith(SIDECARS) and p.endswith(".json") and p.count("/") == 2):
        sc = _json_file(app, path)
        if not isinstance(sc, dict) or not isinstance(sc.get("identity"), dict):
            problems.append(f"{path} does not read as a sidecar")
            continue
        pid, side = sc["identity"].get("part"), sc["identity"].get("side")
        comp = sc.get("component") or {}
        rec = recs.get(pid) or {}
        seg = recs.get(rec.get("housed_in")) or {}
        body = f"{seg['body']}_{side}" if seg.get("body") and side else None
        if body is None:
            problems.append(f"{pid}: no housing segment body on side {side!r}, so its mesh is not placed")
        out.append({"id": pid, "sidecar": path, "mesh": comp.get("mesh"), "owner": comp.get("owner"), "side": side, "sides": rec.get("sides") or [side],
                    "body": body, "housed_in": rec.get("housed_in"), "status": rec.get("status"), "component": comp, "mass_kg": (sc.get("mass_properties") or {}).get("mass_kg")})
    return out


def _characterization(app, recs, problems) -> list:
    from envelope import registry
    out = []
    for path in sorted(p for p in app.repo().paths if p.startswith(CHAR_DIR) and p.endswith(".json") and p.count("/") == 2):
        doc = _json_file(app, path)
        if not isinstance(doc, dict) or doc.get("schema") != CHAR_SCHEMA:
            continue
        sid, side = doc.get("segment"), doc.get("side")
        seg = recs.get(sid) or {}
        body = f"{seg['body']}_{side}" if seg.get("body") and side else None
        item = {"path": path, "segment": sid, "side": side, "body": body, "anchors": [], "frames": []}
        if side != "right":
            problems.append(f"{path}: side {side!r}; the ISB to segment rotation is defined for the right side only, so nothing is converted")
            out.append(item)
            continue
        for name, a in (doc.get("anchors") or {}).items():
            mm = (a.get("position") or {}).get("mm")
            if mm:
                item["anchors"].append({"name": name, "isb_mm": mm, "body_m": (registry.isb_to_segment(mm)[0] / 1000.0).tolist(),
                                        "bar_mm": ((a.get("position") or {}).get("bar") or {}).get("value_mm"), "definition": a.get("definition")})
        for name, itf in (doc.get("interfaces") or {}).items():
            fr = itf.get("frame") or {}
            o, axes = (fr.get("origin") or {}).get("mm"), fr.get("axes")
            if o and axes:
                item["frames"].append({"interface": name, "origin_isb_mm": o, "origin_body_m": (registry.isb_to_segment(o)[0] / 1000.0).tolist(),
                                       "axes_isb": axes, "axes_body": registry.isb_to_segment(axes).tolist(),
                                       "bar_mm": ((fr.get("origin") or {}).get("bar") or {}).get("value_mm")})
        out.append(item)
    return out
