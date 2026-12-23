"""Place version 2 of the Opus bench rig in the body mesh and measure the room round it.

usage: python body_fit.py STL_DIR SKELETON_DIR [out.json [plan_v3.json]]

The body mesh and the fitted bones share the CAD workbench frame (mm). They are moved into the bench frame
with the layout's own rotation and pivot, so nothing here is placed by eye. Fixture parts are left out.
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkImplicitPolyDataDistance

sys.path.insert(0, str(Path(__file__).resolve().parent))
import body_mesh                                                        # noqa: E402
from body_mesh import HERE, SKIN, kept                                  # noqa: E402


def read_obj(path):
    """{object name: mesh in the bench frame}."""
    v, objects = body_mesh.read_obj(path)
    return {n: trimesh.Trimesh(v, f, process=True) for n, f in objects.items()}


def load(stl_dir, skel_dir, name="plan_v2.json"):
    plan = json.loads((HERE / name).read_text(encoding="utf-8"))
    parts = {p["name"]: trimesh.load(Path(stl_dir) / (p["name"].replace(" ", "_") + ".stl")) for p in plan["parts"] if kept(p)}
    skin = trimesh.util.concatenate(list(read_obj(SKIN).values()))
    bones = {}
    for f in ("lumbar", "pelvis"):
        bones.update(read_obj(Path(skel_dir) / f"freyja-skeleton-{f}.obj"))
    return plan, parts, skin, bones


def signed(mesh):
    """Signed distance to a closed mesh, mm: positive inside it, negative outside."""
    pd = vtkPolyData()
    pts = vtkPoints()
    pts.SetData(numpy_to_vtk(np.asarray(mesh.vertices, float), deep=True))
    pd.SetPoints(pts)
    cells = vtkCellArray()
    f = np.asarray(mesh.faces)
    cells.ImportLegacyFormat(numpy_to_vtkIdTypeArray(np.c_[np.full(len(f), 3), f].ravel().astype(np.int64), deep=True))
    pd.SetPolys(cells)
    d = vtkImplicitPolyDataDistance()
    d.SetInput(pd)
    return lambda p: -np.array([d.EvaluateFunction(*x) for x in np.asarray(p, float)])


def sample(mesh, step=2.0):
    """Points spread over a mesh's surface about `step` mm apart, with its vertices."""
    n = int(min(6000, max(200, mesh.area / step ** 2)))
    return np.vstack([mesh.vertices[:: max(1, len(mesh.vertices) // 3000)], trimesh.sample.sample_surface_even(mesh, n, seed=1)[0]])


def main():
    plan, parts, skin, bones = load(sys.argv[1], sys.argv[2], *sys.argv[4:5])
    to_skin = signed(skin)
    spine = {n: signed(bones[n]) for n in ("third_lumbar_vertebra", "fourth_lumbar_vertebra", "fifth_lumbar_vertebra", "sacrum_(NIH_3D_female)")}

    def row(p, m):
        d = to_skin(p)
        i = int(np.argmin(d))
        return {"to_skin_mm": round(float(d[i]), 1), "at": np.round(p[i], 1).tolist(), "bounds": np.round(m.bounds, 1).tolist()}

    out = {"skin_watertight": bool(skin.is_watertight), "note": "to_skin_mm is negative where a part comes out through the skin", "parts": {}, "bones": {}}
    for n, m in parts.items():
        p = sample(m)
        out["parts"][n] = row(p, m)
        b = -np.max([f(p) for f in spine.values()], axis=0)
        i = int(np.argmax(b))
        out["parts"][n].update(beyond_bone_mm=round(float(b[i]), 1), beyond_at=np.round(p[i], 1).tolist())
    for n in spine:
        out["bones"][n] = row(bones[n].vertices, bones[n])
    back = {}
    for y in range(-50, 51, 5):
        hit = skin.ray.intersects_location([[0.0, y, 0.0]], [[-1.0, 0, 0]], multiple_hits=True)[0]
        back[y] = round(float(hit[:, 0].max()), 1)
    out["back_skin_x_midline"] = back
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out


if __name__ == "__main__":
    o = main()
    for key, sign in (("to_skin_mm", 1), ("beyond_bone_mm", -1)):
        print(key)
        for n, r in sorted(o["parts"].items(), key=lambda t: sign * t[1][key])[:16]:
            print(f"{r[key]:7.1f}  {n:32s} at {r['at' if sign > 0 else 'beyond_at']}  x from {r['bounds'][0][0]}")
    for n, r in o["bones"].items():
        print(n, r)
    print(o["back_skin_x_midline"])
